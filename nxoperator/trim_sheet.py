"""Objects for the NX 2606 **Trim Sheet** dialog.

``op.open_trim_sheet()`` returns a :class:`TrimSheetDialog` that wraps the
NX 2606 ``Trim Sheet`` command (Surface tab -> Combine -> Trim Sheet, or the
Ctrl+Space command search).  Everything is real UI automation: OCR finds the
labels, pointer/keyboard performs the actions.  No NX SDK is imported.

Observed dialog layout (docked at the right edge of a 1832x1026 screen)::

    Target
      Select Sheet Body (n)            sheet bodies to trim
    Boundary
      Select Object (n)                trimming object (curves, faces, edges, ...)
      Allow Target Edges as Tool Objects    checkbox
    Projection Direction
      Projection Direction             Normal to Face / Normal to Curve Plane /
                                       Along Vector
      Specify Vector (n)               only with Along Vector
      Project Both Sides               only with Along Vector
    Region
      Select Region (n)                region to keep/discard
      Keep / Discard                   radio buttons
    Settings
      Keep Target                      checkbox
      Output Exact Geometry            checkbox
      Extend Boundary Object to Target Edges   checkbox (default ON)
      Tolerance                        value, default 0.010 mm
    Show Result  OK  Apply  Cancel
    Title bar: gear (Trim Sheet (Less) / (More), Save Favorite,
    Save Favorite As..., Collapse Dialog, Reset, Help (F1)), Help "?", Close "X"
    Viewport HUD while picking a boundary: face rule (Single Face / Tangent
    Faces / Adjacent Faces / Feature Faces / Body Faces / Region Faces /
    Tangent Region Faces), curve rule (Single Curve / Connected Curves /
    Tangent Curves / Feature Curves / Face Edges / Sheet Edges / Curves in
    Group / Infer Curves) and the ``...`` Options window (Chain Between,
    Tangent Angle (Degrees), Close).

The dialog itself is a top-level NX window titled ``Trim Sheet``; while its
secondary dialogs (``Vector``, ``Save Favorite As``, ``Options``) are open the
same window is reused with the new title.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimFold,
    TrimMenu,
    TrimOptionsDialog,
    TrimSelection,
    TrimValue,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "TRIM_SHEET_TITLE",
    "TRIM_SHEET_PROJECTION_DIRECTIONS",
    "TRIM_SHEET_FACE_RULES",
    "TRIM_SHEET_CURVE_RULES",
    "TRIM_SHEET_REGION_MODES",
    "TRIM_SHEET_SETTINGS",
    "TRIM_SHEET_GEAR_ITEMS",
    "TRIM_SHEET_STYLES",
    "TRIM_SHEET_VECTOR_TYPES",
    "TRIM_SHEET_VALIDATION_ALERT",
    "TrimSheetDialog",
    "TrimSheetSelection",
    "TrimSheetCheck",
    "TrimSheetRadio",
    "TrimSheetFold",
    "TrimSheetSettings",
    "TrimSheetButton",
    "TrimSheetVector",
    "TrimSheetVectorDialog",
    "TrimSheetVectorType",
    "TrimSheetHud",
    "TrimSheetFooter",
    "TrimSheetDialogOptions",
]

TRIM_SHEET_TITLE = "Trim Sheet"

#: Projection Direction dropdown values, in NX 2606 order.
TRIM_SHEET_PROJECTION_DIRECTIONS = (
    "Normal to Face",
    "Normal to Curve Plane",
    "Along Vector",
)

#: Face rules of the viewport selection HUD (observed on NX 2606).
TRIM_SHEET_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: Curve rules of the viewport selection HUD.
TRIM_SHEET_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Sheet Edges",
    "Curves in Group",
    "Infer Curves",
)

#: Region radio values.
TRIM_SHEET_REGION_MODES = ("Keep", "Discard")

#: Settings rows, top to bottom (Tolerance is the only numeric one).
TRIM_SHEET_SETTINGS = (
    "Keep Target",
    "Output Exact Geometry",
    "Extend Boundary Object to Target Edges",
    "Tolerance",
)

#: Title-bar gear menu entries, in NX 2606 order.
TRIM_SHEET_GEAR_ITEMS = (
    "Trim Sheet (Less)",
    "Trim Sheet (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: Dialog styles offered by the gear menu.
TRIM_SHEET_STYLES = ("Less", "More")

#: Vector dialog types, in NX 2606 order.
TRIM_SHEET_VECTOR_TYPES = (
    "Inferred Vector",
    "Two Points",
    "At Angle to XC",
    "Curve/Axis Vector",
    "On Curve Vector",
    "Face/Plane Normal",
    "XC-axis",
    "YC-axis",
    "ZC-axis",
    "-XC-axis",
    "-YC-axis",
    "-ZC-axis",
    "View Direction",
    "By Coefficients",
    "By Expression",
)

#: Modal alert shown when a boundary object does not trim the target.
TRIM_SHEET_VALIDATION_ALERT = (
    "One or more boundary objects do not trim the selected target sheet body."
)


class TrimSheetSelection(TrimSelection):
    """A ``Select Sheet Body (n)`` / ``Select Object (n)`` / ``Select Region (n)`` row."""

    def __init__(self, dialog: "TrimSheetDialog", label: str, prefix: str) -> None:
        super().__init__(dialog, label, prefix)

    def clear(self) -> None:
        """Click the clear X at the left edge of the row (when it is drawn)."""
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        elif line.text.strip().startswith(("X ", "× ", "✕ ")):
            self.op.click(line.x + 3, self._row_y(line))
        else:
            # The X sits ~40 px left of the row label when drawn.
            self.op.click(line.x - 12, self._row_y(line))
        self.op.wait(0.6)


class TrimSheetCheck(TrimCheck):
    """A checkbox of the Trim Sheet dialog (settings and Allow Target Edges).

    NX 2606 draws the check mark inside the 14 px box left of the label with a
    dark teal fill; the generic :class:`TrimCheck` brightness heuristic misses
    that colour, so the box interior is sampled directly here.
    """

    def checked(self) -> bool:
        line = self.line()
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        if shot is None:
            return super().checked()
        hits = 0
        # The 14 px box sits at the line's left, its border 1 px around the
        # interior; stay strictly inside (x-13..x-6, y+3..y+12) so the dark
        # border of an unchecked box is never counted as a check mark.
        y_end = min(int(line.y) + 13, int(line.y + line.height) - 3)
        for y in range(int(line.y) + 3, y_end):
            for x in range(int(line.x) - 13, int(line.x) - 5):
                try:
                    r, g, b = shot.pixel(int(x) - shot.rect.x, int(y) - shot.rect.y)
                except Exception:
                    continue
                if ((r < 200 and g < 200)
                        or (b > r + 40 and b > 110 and r < 230)
                        or (g > 120 and g > r + 30)):
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        """Click the centre of the 14 px box (not its border)."""
        line = self.line()
        self.window.focus()
        self.op.click(int(line.x) - 8, int(line.y) + 7)
        self.op.wait(0.5)


class TrimSheetButton:
    """A push button identified by its OCR label (Show Result)."""

    def __init__(self, dialog: "TrimSheetDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def line(self) -> "OcrLine":
        return self.dialog.find(self.label)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def click(self) -> None:
        line = self.line()
        self.op.click(*line.center)
        self.op.wait(1.0)


class TrimSheetRadio:
    """The **Keep / Discard** radio pair of the Region group."""

    def __init__(self, dialog: "TrimSheetDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def line(self, name: str, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.dialog.read_lines() if lines is None else list(lines)
        wanted = _label_key(name)
        rows = [item for item in source if wanted in _label_key(item.text)]
        rows.sort(key=lambda item: (item.y, item.x))
        if not rows:
            raise LookupError("Trim Sheet radio %r not found" % name)
        return rows[0]

    def _on(self, line: "OcrLine") -> bool:
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        hits = 0
        for y in range(int(line.y) + 3, int(line.y + line.height), 2):
            for x in range(int(line.x) - 16, int(line.x) - 1, 1):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(int(x) - shot.rect.x, int(y) - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(int(x), int(y))
                except Exception:
                    continue
                if b > 100 and b > r + 35 and g > 80:
                    hits += 1
        return hits >= 2

    def mode(self) -> str | None:
        lines = self.dialog.read_lines()
        for name in TRIM_SHEET_REGION_MODES:
            try:
                line = self.line(name, lines=lines)
            except LookupError:
                continue
            if self._on(line):
                return name
        return None

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, TRIM_SHEET_REGION_MODES)
        if canonical is None:
            raise ValueError("unknown Trim Sheet region mode: %r" % name)
        if self.mode() == canonical:
            return
        line = self.line(canonical)
        self.window.focus()
        self.op.click(int(line.x) - 7, line.y + max(4, line.height // 2))
        self.op.wait(0.5)

    set = set_mode


class TrimSheetFold(TrimFold):
    """A collapsible group of the Trim Sheet dialog."""

    def __init__(self, dialog: "TrimSheetDialog", label: str,
                 children: Sequence[str] = ()) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children) or (label,)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self.children}
        return any(
            header.y < item.y <= header.y + 360
            and any(key in _label_key(item.text) for key in keys)
            and item.x <= header.x + 40
            for item in lines
        )

    def click(self) -> None:
        self.window.focus()
        header = self.header()
        self.op.click(header.x + 8, header.y + max(4, header.height // 2))
        self.op.wait(0.8)


class TrimSheetVectorType:
    """The type dropdown of the secondary **Vector** dialog."""

    def __init__(self, dialog: "TrimSheetVectorDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.dialog.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in TRIM_SHEET_VECTOR_TYPES}
        rows = [item for item in source
                if item.y <= self.window.rect.y + 75
                and _label_key(item.text) in keys]
        rows.sort(key=lambda item: (item.y, item.x))
        if not rows:
            raise LookupError("Vector type row not found")
        return rows[0]

    def value(self) -> str | None:
        raw = self.line().text
        canonical = _canonical(raw, TRIM_SHEET_VECTOR_TYPES)
        return canonical if canonical is not None else raw.strip()

    def mode(self) -> str | None:
        return self.value()

    def open_menu(self) -> list[str]:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 160, line.y + max(4, line.height // 2))
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        rows = [item for item in full
                if self.window.rect.x - 40 <= item.x <= self.window.rect.x + 330
                and line.y <= item.y <= line.y + 380]
        return [item.text for item in rows]

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, TRIM_SHEET_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown Vector type: %r" % name)
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 160, line.y + max(4, line.height // 2))
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        wanted = "".join(canonical.split()).lower()
        is_negative = wanted.startswith("-")
        hit = None
        for item in full:
            if not (self.window.rect.x - 40 <= item.x <= self.window.rect.x + 330
                    and line.y <= item.y <= line.y + 380):
                continue
            seen = "".join(item.text.split()).lower()
            if not seen.endswith(wanted):
                continue
            # The axis items are OCR'd with their icon prefix ("xC XC-axis").
            # A positive axis must not match a leading minus variant.
            if not is_negative and "-" in seen.split(wanted)[0]:
                continue
            hit = item
            break
        if hit is None:
            raise LookupError("Vector type %r not found in the dropdown" % canonical)
        self.op.click(*hit.center)
        self.op.wait(0.7)
        self.dialog.refresh()

    set = set_mode


class TrimSheetVectorDialog:
    """The secondary **Vector** dialog opened by ``Specify Vector (n)``."""

    TITLE = "Vector"

    def __init__(self, dialog: "TrimSheetDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window
        self.type = TrimSheetVectorType(self)
        self.object = TrimSheetSelection(self, "Select Object", "SelectObject")
        self.reverse_direction = TrimSheetButton(self, "Reverse Direction")

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        found = next((w for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip() == self.TITLE), None)
        if found is not None:
            self.window = found

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for attempt in range(3 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if len(matches) > index or lines is not None or attempt == 2:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Vector label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def ok(self) -> None:
        for _attempt in range(4):
            try:
                line = self.find("OK")
            except LookupError:
                self.op.wait(0.4)
                continue
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.5)
            for _wait in range(12):
                if not self.exists():
                    self.dialog.refresh()
                    return
                self.op.wait(0.25)
        raise RuntimeError("Trim Sheet Vector dialog did not close after OK")

    def cancel(self) -> None:
        self._click("Cancel")
        self.op.wait(0.8)
        self.dialog.refresh()

    def _click(self, label: str) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)


class TrimSheetVector(TrimSelection):
    """The ``Specify Vector`` row that appears with Along Vector."""

    def __init__(self, dialog: "TrimSheetDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window
        self.label = "Specify Vector"
        self.prefix = "SpecifyVector"

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        """1 when the row shows its green check (a vector is defined)."""
        try:
            line = self.row()
        except LookupError:
            return 0
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        if shot is None:
            return 0
        hits = 0
        for y in range(int(line.y), int(line.y + line.height)):
            for x in range(int(line.x) - 18, int(line.x) - 2):
                try:
                    r, g, b = shot.pixel(int(x) - shot.rect.x, int(y) - shot.rect.y)
                except Exception:
                    continue
                if g > 150 and g > r + 40 and g > b + 40:
                    hits += 1
        return 1 if hits >= 2 else 0

    def direction(self) -> str | None:
        """Read the status bar text, e.g. ``XC-axis`` after XC-axis."""
        try:
            full = self.op.ocr(full_screen=True)
        except Exception:
            return None
        for item in full:
            if ("vector direction" in item.text.lower()
                    and item.y > self.window.rect.y + self.window.rect.height):
                head = item.text.split("-")[0].strip()
                return head or None
        return None

    def value(self) -> str | None:
        return self.direction()

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(line.x + 40, line.y + max(4, line.height // 2))
        self.op.wait(0.6)

    def clear(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 225, line.y + max(4, line.height // 2))
        self.op.wait(0.6)

    def open_dialog(self) -> TrimSheetVectorDialog:
        """Click the ``...`` button of the row and return the Vector dialog."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 252, line.y + max(4, line.height // 2))
        deadline = time.time() + 8.0
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe" and w.title.strip() == "Vector"), None)
            if found is not None:
                found.focus()
                self.op.wait(0.3)
                return TrimSheetVectorDialog(self.dialog, found)
            self.op.wait(0.25)
        raise RuntimeError("Trim Sheet Vector dialog did not appear")

    def set_axis(self, axis: str) -> None:
        """Set one of the axis vector types through the Vector dialog."""
        canonical = _canonical(axis, TRIM_SHEET_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown Vector type: %r" % axis)
        vd = self.open_dialog()
        try:
            vd.type.set_mode(canonical)
            try:
                vd.ok()
            except Exception:
                if vd.exists():
                    raise
        except Exception:
            try:
                if vd.exists():
                    vd.cancel()
            except Exception:
                pass
            raise
        # The Trim Sheet window takes a moment to come back after the Vector
        # dialog closes; wait so the next lookup does not read the transition.
        deadline = time.time() + 8.0
        while time.time() < deadline:
            try:
                self.dialog._find_window(timeout=0.2)
                break
            except LookupError:
                self.op.wait(0.25)
        self.op.wait(0.4)
        self.dialog.refresh()


class TrimSheetSettings:
    """The **Settings** group."""

    def __init__(self, dialog: "TrimSheetDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = TrimSheetFold(dialog, "Settings", ("Keep Target",))
        self.keep_target = TrimSheetCheck(dialog, "Keep Target")
        self.output_exact_geometry = TrimSheetCheck(dialog, "Output Exact Geometry")
        self.extend_boundary = TrimSheetCheck(dialog, "Extend Boundary Object to Target Edges")
        self.tolerance = TrimValue(dialog, "Tolerance")
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict[str, object]:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {
            "keep_target": safe(self.keep_target.checked),
            "output_exact_geometry": safe(self.output_exact_geometry.checked),
            "extend_boundary": safe(self.extend_boundary.checked),
            "tolerance": safe(self.tolerance.value),
        }


class TrimSheetHud:
    """The viewport selection HUD: face rule, curve rule and ``...`` Options."""

    def __init__(self, dialog: "TrimSheetDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.op.ocr(full_screen=True)

    def _rule_line(self, rules: Sequence[str]) -> "OcrLine":
        keys = {_label_key(name) for name in rules}
        hits = [item for item in self._lines()
                if _label_key(item.text) in keys
                and 500 <= item.x <= 1250 and 150 <= item.y <= 380]
        if not hits:
            raise LookupError("Trim Sheet selection HUD not found")
        hits.sort(key=lambda item: (item.x, item.y))
        return hits[0]

    def face_rule_line(self) -> "OcrLine":
        return self._rule_line(TRIM_SHEET_FACE_RULES)

    def curve_rule_line(self) -> "OcrLine":
        return self._rule_line(TRIM_SHEET_CURVE_RULES)

    def visible(self) -> bool:
        try:
            self.face_rule_line()
            return True
        except LookupError:
            return False

    def face_rule(self) -> str | None:
        raw = self.face_rule_line().text
        return _canonical(raw, TRIM_SHEET_FACE_RULES) or raw.strip()

    def curve_rule(self) -> str | None:
        raw = self.curve_rule_line().text
        return _canonical(raw, TRIM_SHEET_CURVE_RULES) or raw.strip()

    def _open_rule_menu(self, line: "OcrLine", rules: Sequence[str]) -> list[str]:
        self.op.click(*line.center)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        rows = [item for item in full
                if line.x - 60 <= item.x <= line.x + 330
                and line.y - 20 <= item.y <= line.y + 360]
        self._menu_line = line
        self._menu_candidates = rows
        return [item.text for item in rows]

    def open_face_rule_menu(self) -> list[str]:
        return self._open_rule_menu(self.face_rule_line(), TRIM_SHEET_FACE_RULES)

    def open_curve_rule_menu(self) -> list[str]:
        return self._open_rule_menu(self.curve_rule_line(), TRIM_SHEET_CURVE_RULES)

    def _choose_rule(self, rules: Sequence[str], name: str) -> None:
        canonical = _canonical(name, rules)
        if canonical is None:
            raise ValueError("unknown Trim Sheet rule: %r" % name)
        self._open_rule_menu(self._rule_line(rules), rules)
        wanted = _label_key(canonical)
        hit = next((item for item in self._menu_candidates
                    if _label_key(item.text) == wanted), None)
        if hit is None:
            raise LookupError("rule %r not found in the HUD menu" % canonical)
        self.op.click(*hit.center)
        self.op.wait(0.6)

    def set_face_rule(self, name: str) -> None:
        self._choose_rule(TRIM_SHEET_FACE_RULES, name)

    def set_curve_rule(self, name: str) -> None:
        self._choose_rule(TRIM_SHEET_CURVE_RULES, name)

    def open_options(self) -> TrimOptionsDialog:
        """Click the HUD ``...`` button and return the Options window."""
        line = self.curve_rule_line()
        self.op.click(line.x + 227, line.y + max(4, line.height // 2))
        deadline = time.time() + 8.0
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe" and w.title.strip() == "Options"), None)
            if found is not None:
                found.focus()
                self.op.wait(0.3)
                return TrimOptionsDialog(self, found)
            self.op.wait(0.25)
        raise RuntimeError("Trim Sheet HUD Options window did not appear")


class TrimSheetFooter(TrimFooter):
    """Footer: Show Result button, OK, Apply, Cancel."""


class TrimSheetDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Reset, Help and Close."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in TRIM_SHEET_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 260
                 and window.rect.y + 20 <= item.y <= window.rect.y + 420
                 and (_label_key(item.text) in known
                      or "less" in _label_key(item.text)
                      or "more" in _label_key(item.text))]
        if not popup:
            raise LookupError("Trim Sheet Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if _label_key("Continuity") in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(style, TRIM_SHEET_STYLES)
        if match is None:
            raise ValueError("unknown Trim Sheet dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Trim Sheet (%s)" % match)
        except LookupError:
            menu.close()
            window = self.dialog.window
            y = window.rect.y + (32 if match == "Less" else 58)
            self.op.click(window.rect.x + 80, y)
        self.op.wait(0.9)
        self.dialog.refresh()

    def save_favorite_as(self) -> TrimFavoriteDialog:
        self.open_menu().choose("Save Favorite As...")
        deadline = time.time() + 8.0
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == TrimFavoriteDialog.TITLE), None)
            if found is not None:
                return TrimFavoriteDialog(self.dialog, found)
            self.op.wait(0.25)
        raise RuntimeError("Save Favorite As dialog did not appear")


class TrimSheetDialog(TrimDialog):
    """The whole NX Trim Sheet dialog and its group objects."""

    TITLE = TRIM_SHEET_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else self._find_window(timeout=2.0)
        self.target_group = TrimSheetFold(self, "Target", ("Select Sheet Body",))
        self.target = TrimSheetSelection(self, "Select Sheet Body", "SelectSheetBody")
        self.boundary_group = TrimSheetFold(self, "Boundary", ("Select Object",))
        self.boundary = TrimSheetSelection(self, "Select Object", "SelectObject")
        self.allow_target_edges = TrimSheetCheck(self, "Allow Target Edges as Tool Objects")
        self.projection_group = TrimSheetFold(
            self, "Projection Direction", ("Projection Direction",))
        self.projection = TrimChoice(self, "Projection Direction",
                                     TRIM_SHEET_PROJECTION_DIRECTIONS,
                                     occurrence=1, y_span=260, x_frac=0.45)
        self.vector = TrimSheetVector(self)
        self.project_both_sides = TrimSheetCheck(self, "Project Both Sides")
        self.region_group = TrimSheetFold(self, "Region", ("Select Region",))
        self.region = TrimSheetSelection(self, "Select Region", "SelectRegion")
        self.region_mode = TrimSheetRadio(self)
        self.settings = TrimSheetSettings(self)
        self.show_result = TrimSheetButton(self, "Show Result")
        self.footer = TrimSheetFooter(self)
        self.dialog_options = TrimSheetDialogOptions(self)
        self.hud = TrimSheetHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def _find_window(cls, *, timeout: float = 2.0) -> Window:
        deadline = time.time() + timeout
        while True:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == cls.TITLE), None)
            if found is None:
                found = next((w for w in windows(include_hidden=True)
                              if w.process == "ugraf.exe"
                              and w.title.strip() == cls.TITLE), None)
            if found is not None:
                return found
            if time.time() >= deadline:
                raise LookupError("Trim Sheet dialog window not found")
            time.sleep(0.15)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "TrimSheetDialog":
        """Return the open Trim Sheet dialog, opening the command if needed."""
        try:
            existing = cls._find_window(timeout=0.2)
        except LookupError:
            existing = None
        if existing is None:
            op.focus()
            for attempt in range(2):
                try:
                    op.invoke_search_command("Trim Sheet")
                    break
                except Exception:
                    if attempt == 1:
                        raise
                    op.wait(0.8)
                    op.focus()
            existing = cls._find_window(timeout=max(timeout, 20.0))
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        try:
            found = self._find_window(timeout=0.2)
        except LookupError:
            found = None
        if found is not None:
            self.window = found

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    # ------------------------------------------------------------- helpers
    def alert(self) -> str:
        """Text of the modal Alerts message box, if one is open."""
        for win in windows():
            if win.process == "ugraf.exe" and win.title.strip() == "Alerts":
                return " ".join(item.text for item in self.op.ocr(window=win))
        return ""

    def dismiss_alert(self) -> bool:
        """Close an Alerts message box; returns True when one was closed."""
        for win in windows():
            if win.process == "ugraf.exe" and win.title.strip() == "Alerts":
                try:
                    close = next((item for item in self.op.ocr(window=win)
                                  if item.text.strip() in ("OK", "Close")), None)
                    if close is not None:
                        self.op.click(*close.center)
                    else:
                        win.focus()
                        self.op.chord("enter")
                except Exception:
                    pass
                self.op.wait(0.6)
                return True
        return False

    def show_result(self) -> None:
        self.show_result.click()

    def values(self) -> dict[str, object]:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {
            "target": safe(self.target.count),
            "boundary": safe(self.boundary.count),
            "region": safe(self.region.count),
            "projection": safe(self.projection.mode),
            "vector": safe(self.vector.value),
            "project_both_sides": safe(self.project_both_sides.checked),
            "allow_target_edges": safe(self.allow_target_edges.checked),
            "region_mode": safe(self.region_mode.mode),
            "settings": self.settings.values(),
        }
