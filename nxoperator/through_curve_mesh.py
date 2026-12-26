"""Objects for the NX 2606 **Through Curve Mesh** dialog.

``op.open_through_curve_mesh()`` returns a :class:`ThroughCurveMeshDialog`
that wraps the NX 2606 ``Through Curve Mesh`` command (Command Search names
it ``Through Curve Mesh``; the Surface > Base group shows the same button).
Everything is real UI automation: OCR finds the labels, pointer/keyboard
performs the actions.  No NX SDK is imported.

Observed dialog layout (docked at the right edge)::

    Primary Curves
      Select Curve or Point (n)   picker row + clear X / options "..."/ filter
      Specify Origin Curve
      Add New Primary Curve       (+) at the right of the row
      Primary Curve List          expandable list of the picked strings
    Cross Curves
      Select Curve (n)
      Specify Origin Curve
      Add New Cross Curve         (+)
      Cross Curve List
    Continuity
      Apply to All                checkbox
      First Primary               G0 (Position) / G1 (Tangent) / G2 (Curvature)
      Last Primary
      First Cross
      Last Cross
      Select Face (n)             appears below a row set to G1/G2
    Spine
      Select Spine (n)            appears once at least two primary strings exist
    Output Surface Options
      Emphasis                    Both / Primary / Cross
      Construction                Normal / Spline Points / Simple
    Settings
      Body Type                   Solid / Sheet
      Split Output along Boundary Curves   checkbox
      Primary / Cross             split direction tabs
      Rebuild                     None / Degree and Tolerance / Auto Fit
      Tolerance                   Intersection / G0 / G1 / G2 values
    Preview (checkbox)  Show Result  OK  Apply  Cancel
    Title bar: gear (Dialog Options), Reset, Help, Close

The command remembers its settings between invocations (for example a G1
continuity stays selected after Cancel and re-open).
"""

from __future__ import annotations

import dataclasses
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
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "THROUGH_CURVE_MESH_GEAR_ITEMS",
    "THROUGH_CURVE_MESH_STYLES",
    "THROUGH_CURVE_MESH_CONTINUITY",
    "THROUGH_CURVE_MESH_EMPHASIS",
    "THROUGH_CURVE_MESH_CONSTRUCTIONS",
    "THROUGH_CURVE_MESH_BODY_TYPES",
    "THROUGH_CURVE_MESH_REBUILD",
    "THROUGH_CURVE_MESH_SPLIT_DIRECTIONS",
    "THROUGH_CURVE_MESH_TOLERANCES",
    "ThroughCurveMeshDialog",
    "ThroughCurveMeshPrimary",
    "ThroughCurveMeshCross",
    "ThroughCurveMeshSelection",
    "ThroughCurveMeshOriginCurve",
    "ThroughCurveMeshContinuity",
    "ThroughCurveMeshContinuityRow",
    "ThroughCurveMeshSpine",
    "ThroughCurveMeshOutput",
    "ThroughCurveMeshSettings",
    "ThroughCurveMeshTolerance",
    "ThroughCurveMeshHud",
    "ThroughCurveMeshRowButton",
    "ThroughCurveMeshCheck",
    "ThroughCurveMeshChoice",
    "ThroughCurveMeshValue",
    "ThroughCurveMeshFold",
    "ThroughCurveMeshFooter",
    "ThroughCurveMeshDialogOptions",
    "ThroughCurveMeshFavoriteDialog",
]

#: Items of the title-bar gear menu, in the order NX 2606 shows them.
THROUGH_CURVE_MESH_GEAR_ITEMS = (
    "Through Curve Mesh (Less)",
    "Through Curve Mesh (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

THROUGH_CURVE_MESH_STYLES = ("Less", "More")

#: Continuity options of First/Last Primary and First/Last Cross.
THROUGH_CURVE_MESH_CONTINUITY = ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)")

#: Emphasis options of Output Surface Options.
THROUGH_CURVE_MESH_EMPHASIS = ("Both", "Primary", "Cross")

#: Construction options of Output Surface Options.
THROUGH_CURVE_MESH_CONSTRUCTIONS = ("Normal", "Spline Points", "Simple")

#: Body Type options of Settings.
THROUGH_CURVE_MESH_BODY_TYPES = ("Solid", "Sheet")

#: Rebuild options of Settings.
THROUGH_CURVE_MESH_REBUILD = ("None", "Degree and Tolerance", "Auto Fit")

#: Split Output along Boundary Curves directions.
THROUGH_CURVE_MESH_SPLIT_DIRECTIONS = ("Primary", "Cross")

#: The four tolerance rows of Settings.
THROUGH_CURVE_MESH_TOLERANCES = (
    "Intersection",
    "G0 (Position)",
    "G1 (Tangent)",
    "G2 (Curvature)",
)


def _normalize_go(text: str) -> str:
    """Normalize the frequent OCR ``GO`` misread of ``G0``."""
    for broken, fixed in (
        ("GO (Position)", "G0 (Position)"),
        ("Go (Position)", "G0 (Position)"),
        ("GO(Position)", "G0(Position)"),
    ):
        text = text.replace(broken, fixed)
    return text


def _compact(text: str) -> str:
    return "".join(text.split()).lower()


class ThroughCurveMeshSelection(TrimSelection):
    """A picker row of the dialog: primary ``Select Curve or Point`` or cross
    ``Select Curve``.

    NX switches the label from ``Select Curve or Point (n)`` to ``Select Curve
    (n)`` as soon as the first curve is picked.  The primary and cross rows are
    the first and second ``Select Curve`` rows of the dialog.
    """

    def __init__(self, dialog: "ThroughCurveMeshDialog", kind: str) -> None:
        super().__init__(dialog, "Select Curve", "SelectCurve")
        self.kind = kind

    def candidates(self, *, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        rows = [item for item in source
                if "selectcurve" in _label_key(item.text)
                and re.search(r"\(\d+\)", item.text)]
        rows.sort(key=lambda item: (item.y, item.x))
        return rows

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        rows = self.candidates(lines=lines)
        index = 0 if self.kind == "primary" else 1
        if len(rows) <= index:
            raise LookupError("Through Curve Mesh %s picker row not found" % self.kind)
        return rows[index]

    def count(self) -> int:
        match = re.search(r"\((\d+)\)", self.row().text)
        return int(match.group(1)) if match else 0

    def activate(self) -> None:
        """Click the left part of the picker row so this picker is active."""
        row = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 80,
                      row.y + max(4, row.height // 2))
        self.op.wait(0.8)

    def clear(self) -> None:
        lines = self.lines()
        row = self.row(lines=lines)
        self.window.focus()
        # the clear X sits right of the row label
        self.op.click(self.window.rect.x + 245,
                      row.y + max(4, row.height // 2))
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.2))
        value = self.count()
        for _attempt in range(8):
            if value != before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value


class ThroughCurveMeshRowButton(TrimRowButton):
    """A clickable row of the dialog."""


class ThroughCurveMeshOriginCurve(TrimRowButton):
    """The ``Specify Origin Curve`` row (one per primary/cross section)."""

    def __init__(self, dialog: "ThroughCurveMeshDialog", kind: str) -> None:
        super().__init__(dialog, "Specify Origin Curve")
        self.kind = kind

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        rows = [item for item in source if _label_key(item.text) == _label_key(self.label)]
        rows.sort(key=lambda item: (item.y, item.x))
        index = 0 if self.kind == "primary" else 1
        if len(rows) <= index:
            raise LookupError("Through Curve Mesh %s Specify Origin Curve row not found" % self.kind)
        return rows[index]


class ThroughCurveMeshCheck(TrimCheck):
    """A checkbox of the Through Curve Mesh dialog."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        try:
            return self.dialog.find(self.label, index=self.occurrence,
                                    contains=self.contains, lines=lines)
        except LookupError:
            # NX sometimes merges the checkbox glyph into the label, which
            # defeats the exact label match (for example "□Preview").
            try:
                return self.dialog.find(self.label, index=self.occurrence,
                                        contains=True, lines=lines)
            except LookupError:
                if self.label == "Preview":
                    # With many groups expanded the footer's Preview row can
                    # be covered by the Windows watermark and OCR drops it.
                    # It sits directly above the OK button.
                    from .operator import OcrLine
                    ok = self.dialog.find("OK")
                    return OcrLine(text="Preview",
                                   x=self.window.rect.x + 12,
                                   y=max(self.window.rect.y + 4, ok.y - 34),
                                   width=60, height=16, score=0.0)
                raise

    def checked(self) -> bool:
        """Return whether the box shows the teal check mark.

        The dialog draws a focus border around a checkbox when its group is
        expanded; only the interior is sampled so that border is not counted.
        """
        from .trim import _CHECK_MARKS
        line = self.line()
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 11)
        x1 = min(rect.x + rect.width - 1, line.x - 4)
        y0 = max(rect.y, line.y + 3)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 3)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if r < 120 and g < 180 and b < 200 and (g > r + 20 or b > r + 20):
                    hits += 1
        return hits >= 2


class ThroughCurveMeshValue(TrimValue):
    """A numeric field of the Through Curve Mesh dialog."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.dialog.find(self.label, index=self.occurrence,
                                contains=self.contains, lines=lines)


class ThroughCurveMeshFold(TrimFold):
    """A collapsible group of the Through Curve Mesh dialog."""

    _CHILD_LABELS = (
        "Apply to All",
        "First Primary",
        "Last Primary",
        "First Cross",
        "Last Cross",
        "Emphasis",
        "Construction",
        "Body Type",
        "Split Output along Boundary Curves",
        "Rebuild",
    )

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(1.2)


class ThroughCurveMeshChoice(TrimChoice):
    """A dropdown identified by its row label.

    Tolerates OCR ``GO`` for ``G0`` and the scroll/refresh race of the
    continuity menus.
    """

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.dialog.find(self.label, index=self.occurrence, lines=lines)

    def value_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        line = self.label_line(lines=source)
        return self._value_line(line, lines=source)

    def set_mode(self, mode: str) -> None:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        wanted = _label_key(name).replace("o", "0").lower()
        for _attempt in range(2):
            menu = self.open_menu()
            for line in menu._lines:
                text = _label_key(line.text).replace("o", "0").lower()
                if text == wanted:
                    self.op.click(*line.center)
                    self.op.move(900, 950)
                    self.op.wait(0.6)
                    menu._open = False
                    return
            menu.close()
            self.op.wait(0.4)
        raise LookupError("Through Curve Mesh menu item %r not found" % mode)

    set = set_mode


class ThroughCurveMeshFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _click_and_wait(self, label: str, *, closes: bool,
                        timeout: float = 120.0) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        title = self.dialog.TITLE
        deadline = time.time() + timeout
        started = False
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if "Work in Progress" in titles:
                started = True
            if closes and title not in titles:
                self.op.wait(0.6)
                return
            if not closes and not titles & {title, "Work in Progress",
                                            "Alerts", "Alert Dialog"}:
                self.op.wait(0.6)
                return
            if not closes and started and "Work in Progress" not in titles:
                self.op.wait(0.6)
                return
            time.sleep(0.4)
        if closes:
            raise RuntimeError(
                "Through Curve Mesh %s did not finish; windows: %s"
                % (label, sorted(w.title for w in windows()
                                 if w.process == "ugraf.exe")))

    def ok(self, *, timeout: float = 120.0) -> None:
        self._click_and_wait("OK", closes=True, timeout=timeout)

    def apply(self, *, timeout: float = 120.0) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(2.0)
        deadline = time.time() + timeout
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if "Work in Progress" not in titles:
                break
            time.sleep(0.5)
        self.op.wait(0.8)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 10.0
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if self.dialog.TITLE not in titles:
                self.op.wait(0.5)
                return
            time.sleep(0.3)
        raise RuntimeError("Through Curve Mesh Cancel did not close the dialog")


class ThroughCurveMeshFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class ThroughCurveMeshDialogOptions(TrimDialogOptions):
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
        known = {_label_key(name) for name in THROUGH_CURVE_MESH_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "throughcurvemesh(less)",
                      "throughcurvemesh(more)", "throughcurvemesh"})
        popup = [item for item in full
                 if window.rect.x - 80 <= item.x <= window.rect.x + 260
                 and window.rect.y + 20 <= item.y <= window.rect.y + 430
                 and (_label_key(item.text) in known
                      or ("less" in _label_key(item.text)
                          and "mesh" in _label_key(item.text))
                      or ("more" in _label_key(item.text)
                          and "mesh" in _label_key(item.text)))]
        if not popup:
            raise LookupError("Through Curve Mesh Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        """Return ``"Less"`` or ``"More"`` from the visible groups."""
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if _label_key("Continuity") in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(style, THROUGH_CURVE_MESH_STYLES)
        if match is None:
            raise ValueError("unknown Through Curve Mesh dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Through Curve Mesh (%s)" % match)
        except LookupError:
            window = self.dialog.window
            y = window.rect.y + (44 if match == "Less" else 60)
            self.op.click(window.rect.x + 126, y)
            menu._open = False
        self.op.wait(0.8)

    def save_favorite(self) -> "ThroughCurveMeshFavoriteDialog | None":
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(ThroughCurveMeshFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return ThroughCurveMeshFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> "ThroughCurveMeshFavoriteDialog":
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(ThroughCurveMeshFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return ThroughCurveMeshFavoriteDialog(self.dialog, win)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()


class ThroughCurveMeshPrimary:
    """The **Primary Curves** group."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.pick = ThroughCurveMeshSelection(dialog, "primary")
        self.origin_curve = ThroughCurveMeshOriginCurve(dialog, "primary")
        self.window = dialog.window

    def count(self) -> int:
        return self.pick.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.pick.select_at(x, y, settle=settle)

    def clear(self) -> None:
        self.pick.clear()

    def add_new(self) -> None:
        """Click the (+) at the right of ``Add New Primary Curve``."""
        window = self.dialog.window
        window.focus()
        line = self.dialog.find("Add New Primary Curve")
        self.op.click(window.rect.x + 294,
                      line.y + max(4, line.height // 2))
        self.op.wait(1.3)
        self.dialog.refresh()

    def specify_origin_curve(self) -> None:
        """Click the primary ``Specify Origin Curve`` row.

        NX then expects a curve from an existing primary string to be picked
        as the origin (the start of the parameterization).
        """
        self.origin_curve.click()

    def toggle_list(self) -> None:
        line = self.dialog.list_line("primary")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def list_names(self) -> list[str]:
        """Return the visible ``Primary Curve n`` rows (empty when collapsed)."""
        names = []
        for item in self.dialog.read_lines():
            match = re.match(r"^\s*Primary\s*Curve\s*(\d+)\s*$", item.text, re.I)
            if match:
                names.append("Primary Curve " + match.group(1))
        return names


class ThroughCurveMeshCross:
    """The **Cross Curves** group."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.pick = ThroughCurveMeshSelection(dialog, "cross")
        self.origin_curve = ThroughCurveMeshOriginCurve(dialog, "cross")
        self.window = dialog.window

    def count(self) -> int:
        return self.pick.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.pick.select_at(x, y, settle=settle)

    def clear(self) -> None:
        self.pick.clear()

    def add_new(self) -> None:
        window = self.dialog.window
        window.focus()
        line = self.dialog.find("Add New Cross Curve")
        self.op.click(window.rect.x + 294,
                      line.y + max(4, line.height // 2))
        self.op.wait(1.3)
        self.dialog.refresh()

    def specify_origin_curve(self) -> None:
        self.origin_curve.click()

    def toggle_list(self) -> None:
        line = self.dialog.list_line("cross")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def list_names(self) -> list[str]:
        names = []
        for item in self.dialog.read_lines():
            match = re.match(r"^\s*Cross\s*Curve\s*(\d+)\s*$", item.text, re.I)
            if match:
                names.append("Cross Curve " + match.group(1))
        return names


class ThroughCurveMeshContinuityRow:
    """One continuity row (First/Last Primary/Cross) with its face row."""

    def __init__(self, dialog: "ThroughCurveMeshDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label
        self.choice = ThroughCurveMeshChoice(dialog, label,
                                             THROUGH_CURVE_MESH_CONTINUITY)
        self.window = dialog.window

    def value(self) -> str | None:
        raw = self.choice.value()
        if raw is None:
            return None
        raw = _normalize_go(raw)
        canonical = _canonical(raw, THROUGH_CURVE_MESH_CONTINUITY)
        return canonical if canonical is not None else raw

    def set_mode(self, mode: str) -> None:
        self.choice.set_mode(mode)

    set = set_mode

    def face_row(self) -> "OcrLine | None":
        """Return the ``Select Face (n)`` row that follows a G1/G2 row."""
        lines = self.dialog.read_lines()
        label = self.choice.label_line(lines=lines)
        candidates = [item for item in lines
                      if "selectface" in _label_key(item.text)
                      and label.y < item.y <= label.y + 42]
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0] if candidates else None

    def face_count(self) -> int:
        row = self.face_row()
        if row is None:
            return 0
        match = re.search(r"\((\d+)\)", row.text)
        return int(match.group(1)) if match else 0

    def face_exists(self) -> bool:
        return self.face_row() is not None

    def select_face_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        """Activate the face row and pick a model face in the viewport."""
        row = self.face_row()
        if row is None:
            raise LookupError("%s has no Select Face row (continuity is G0?)"
                              % self.label)
        self.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.6)
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))


class ThroughCurveMeshContinuity:
    """The **Continuity** group."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThroughCurveMeshFold(dialog, "Continuity")
        self.apply_to_all = ThroughCurveMeshCheck(dialog, "Apply to All")
        self.first_primary = ThroughCurveMeshContinuityRow(dialog, "First Primary")
        self.last_primary = ThroughCurveMeshContinuityRow(dialog, "Last Primary")
        self.first_cross = ThroughCurveMeshContinuityRow(dialog, "First Cross")
        self.last_cross = ThroughCurveMeshContinuityRow(dialog, "Last Cross")
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_first_primary(self, mode: str) -> None:
        self.first_primary.set_mode(mode)

    def set_last_primary(self, mode: str) -> None:
        self.last_primary.set_mode(mode)

    def set_first_cross(self, mode: str) -> None:
        self.first_cross.set_mode(mode)

    def set_last_cross(self, mode: str) -> None:
        self.last_cross.set_mode(mode)

    def rows(self) -> tuple[ThroughCurveMeshContinuityRow, ...]:
        return (self.first_primary, self.last_primary,
                self.first_cross, self.last_cross)

    def set_all(self, mode: str) -> None:
        """Tick ``Apply to All`` and set every continuity row to ``mode``."""
        self.apply_to_all.enable()
        target = _canonical(str(mode).strip(), THROUGH_CURVE_MESH_CONTINUITY)
        if target is None:
            raise ValueError("unknown continuity: %r" % mode)
        for row in self.rows():
            if row.value() != target:
                row.set_mode(target)

    def values(self) -> dict[str, object]:
        return {"apply_to_all": self.apply_to_all.checked(),
                "first_primary": self.first_primary.value(),
                "last_primary": self.last_primary.value(),
                "first_cross": self.first_cross.value(),
                "last_cross": self.last_cross.value()}


class ThroughCurveMeshSpine:
    """The **Spine** group (appears with at least two primary strings)."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThroughCurveMeshFold(dialog, "Spine")
        self.window = dialog.window

    def exists(self) -> bool:
        try:
            self.dialog.find("Spine")
            return True
        except LookupError:
            return False

    def row(self) -> "OcrLine":
        lines = self.dialog.read_lines()
        hits = [item for item in lines if "spine" in _label_key(item.text)
                and "select" in _label_key(item.text)]
        if not hits:
            raise LookupError("Through Curve Mesh Spine row not found")
        return sorted(hits, key=lambda item: item.y)[0]

    def count(self) -> int:
        match = re.search(r"\((\d+)\)", self.row().text)
        return int(match.group(1)) if match else 0

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        before = self.count()
        row = self.row()
        self.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.6)
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value != before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value


class ThroughCurveMeshOutput:
    """The **Output Surface Options** group."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThroughCurveMeshFold(dialog, "Output Surface Options")
        self.emphasis = ThroughCurveMeshChoice(dialog, "Emphasis",
                                                THROUGH_CURVE_MESH_EMPHASIS)
        self.construction = ThroughCurveMeshChoice(dialog, "Construction",
                                                   THROUGH_CURVE_MESH_CONSTRUCTIONS)
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_emphasis(self, mode: str) -> None:
        self.emphasis.set_mode(mode)

    def set_construction(self, mode: str) -> None:
        self.construction.set_mode(mode)

    def values(self) -> dict[str, object]:
        return {"emphasis": self.emphasis.mode(),
                "construction": self.construction.mode()}


class ThroughCurveMeshTolerance:
    """The four Tolerance rows: Intersection / G0 / G1 / G2."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self, kind: str) -> "OcrLine":
        lines = self.dialog.read_lines()
        headers = [item for item in lines
                   if _label_key(item.text) == _label_key("Tolerance")]
        top = min((item.y for item in headers), default=0)
        if kind.upper().startswith("G") and len(kind) > 1 and kind[1].isdigit():
            token = "g" + kind[1]
            matches = [item for item in lines
                       if item.y > top
                       and _label_key(item.text).startswith(token)]
        else:
            wanted = _label_key(kind)
            matches = [item for item in lines
                       if item.y > top and _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Through Curve Mesh tolerance row %r not found" % kind)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def value(self, kind: str) -> float | None:
        from .trim import _first_number
        lines = self.dialog.read_lines()
        line = self.line(kind)
        same_row = [item for item in lines
                    if abs(item.y - line.y) <= 12 and item.x > line.x + 40]
        for item in sorted(same_row, key=lambda item: item.x):
            number = _first_number(item.text)
            if number is not None:
                return number
        return None

    def set(self, kind: str, value: float | int | str,
            *, settle: float = 0.3) -> None:
        lines = self.dialog.read_lines()
        line = self.line(kind)
        same_row = [item for item in lines
                    if abs(item.y - line.y) <= 12 and item.x > line.x + 40]
        numeric = [item for item in same_row if re.search(r"\d", item.text)]
        if numeric:
            x, y = numeric[0].center
        else:
            x = line.x + 210
            y = line.y + max(4, line.height // 2)
        self.dialog.window.focus()
        TrimValue._set_text_row(self.op, int(x), int(y), value, settle=settle)

    def values(self) -> dict[str, float | None]:
        return {kind: self.value(kind) for kind in THROUGH_CURVE_MESH_TOLERANCES}


class ThroughCurveMeshSettings:
    """The **Settings** group: Body Type, Split Output, Rebuild, Tolerance."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThroughCurveMeshFold(dialog, "Settings")
        self.body_type = ThroughCurveMeshChoice(dialog, "Body Type",
                                                 THROUGH_CURVE_MESH_BODY_TYPES)
        self.split_output = ThroughCurveMeshCheck(
            dialog, "Split Output", contains=True)
        self.rebuild = ThroughCurveMeshChoice(dialog, "Rebuild",
                                              THROUGH_CURVE_MESH_REBUILD)
        self.tolerance = ThroughCurveMeshTolerance(dialog)
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_body_type(self, mode: str) -> None:
        self.body_type.set_mode(mode)

    def set_rebuild(self, mode: str) -> None:
        self.rebuild.set_mode(mode)

    def split_direction(self) -> str | None:
        """Return the highlighted split direction (Primary or Cross).

        The selected tab carries a coloured underline a few pixels below its
        label; the unselected tab has none.  Read the pixels rather than the
        OCR text, because both labels look identical to OCR.
        """
        shot = self.op.screenshot(window=self.window)
        best: tuple[int, str] | None = None
        for name in THROUGH_CURVE_MESH_SPLIT_DIRECTIONS:
            matches = [item for item in self.dialog.read_lines()
                       if _label_key(item.text) == _label_key(name)
                       and item.y > self.split_output.line().y]
            if not matches:
                continue
            row = matches[0]
            hits = 0
            for y in range(row.y + row.height, row.y + row.height + 24):
                for x in range(row.x, row.x + row.width):
                    try:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    except Exception:
                        continue
                    if b > r + 30 and g > r + 15 and b > 90:
                        hits += 1
            if best is None or hits > best[0]:
                best = (hits, name)
        return best[1] if best is not None and best[0] > 0 else None

    def set_split_direction(self, name: str) -> None:
        """Click the Primary / Cross tab of ``Split Output``."""
        canonical = _canonical(str(name).strip(), THROUGH_CURVE_MESH_SPLIT_DIRECTIONS)
        if canonical is None:
            raise ValueError("unknown split direction: %r" % name)
        lines = self.dialog.read_lines()
        row = next((item for item in lines
                    if _label_key(item.text) == _label_key(canonical)
                    and item.y > self.split_output.line().y), None)
        if row is None:
            raise LookupError("split direction tab %r not found" % name)
        # the split direction tabs are a few pixels below the checkbox row
        self.dialog.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.6)

    def values(self) -> dict[str, object]:
        values: dict[str, object] = {
            "body_type": self.body_type.mode(),
            "split_output": self.split_output.checked(),
            "rebuild": self.rebuild.mode(),
        }
        values.update(self.tolerance.values())
        return values


class ThroughCurveMeshHud:
    """The viewport HUD: curve rule dropdown and its ``...`` options."""

    def __init__(self, dialog: "ThroughCurveMeshDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rule_line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        hits = [item for item in full
                if "curves" in _label_key(item.text)
                and 600 <= item.x <= 1300
                and 150 <= item.y <= 420]
        if not hits:
            hits = [item for item in full
                    if "infer" in _label_key(item.text)
                    and 600 <= item.x <= 1300
                    and 150 <= item.y <= 420]
        if not hits:
            raise LookupError("Through Curve Mesh curve rule HUD not found")
        return sorted(hits, key=lambda item: (item.y, item.x))[0]

    def rule(self) -> str:
        return self.rule_line().text.strip()

    def open_rule_menu(self) -> list[str]:
        line = self.rule_line()
        self.op.click(*line.center)
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        region = [item for item in full
                  if line.x - 40 <= item.x <= line.x + 360
                  and line.y - 20 <= item.y <= line.y + 360]
        self._rule_menu = region
        return [item.text for item in region]

    def set_rule(self, name: str) -> None:
        """Choose a curve rule by its visible label."""
        line = self.rule_line()
        self.op.click(*line.center)
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        wanted = _label_key(name)
        hit = next((item for item in full
                    if line.x - 40 <= item.x <= line.x + 360
                    and line.y - 20 <= item.y <= line.y + 420
                    and _label_key(item.text) == wanted), None)
        if hit is None:
            self.op.chord("escape")
            raise LookupError("curve rule %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(0.6)

    def close_menu(self) -> None:
        self.op.chord("escape")
        self.op.wait(0.4)

    def open_options(self) -> list[str]:
        """Click the ``...`` beside the curve rule and read the options window."""
        line = self.rule_line()
        # the "..." button sits between the rule dropdown and the filter icon
        self.op.click(line.x + 215, line.y + max(4, line.height // 2))
        self.op.wait(1.0)
        texts: list[str] = []
        for win in windows():
            if win.process != "ugraf.exe":
                continue
            if win.title.strip() in (self.dialog.TITLE, "Designcenter Modeling", ""):
                continue
            try:
                texts = [item.text for item in self.op.ocr(window=win)]
            except Exception:
                continue
            self._options_window = win
            break
        return texts

    def choose_option(self, name: str) -> None:
        """Click a labelled control in the open options window."""
        from .trim import _label_key as key
        win = getattr(self, "_options_window", None)
        if win is None:
            raise LookupError("curve rule options window is not open")
        wanted = key(name)
        for item in self.op.ocr(window=win):
            if key(item.text) == wanted:
                self.op.click(*item.center)
                self.op.wait(0.6)
                return
        raise LookupError("options window item %r not found" % name)

    def close_options(self) -> None:
        win = getattr(self, "_options_window", None)
        if win is not None:
            win.focus()
            self.op.chord("escape")
            self.op.wait(0.6)
            self._options_window = None


class ThroughCurveMeshDialog(TrimDialog):
    """The whole NX Through Curve Mesh dialog and its group objects."""

    TITLE = "Through Curve Mesh"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.primary = ThroughCurveMeshPrimary(self)
        self.cross = ThroughCurveMeshCross(self)
        self.continuity = ThroughCurveMeshContinuity(self)
        self.spine = ThroughCurveMeshSpine(self)
        self.output = ThroughCurveMeshOutput(self)
        self.settings = ThroughCurveMeshSettings(self)
        self.preview = ThroughCurveMeshCheck(self, "Preview")
        self.footer = ThroughCurveMeshFooter(self)
        self.dialog_options = ThroughCurveMeshDialogOptions(self)
        self.hud = ThroughCurveMeshHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "ThroughCurveMeshDialog":
        """Return the open Through Curve Mesh dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for attempt in range(2):
                try:
                    op.invoke_search_command("Through Curve Mesh")
                    break
                except RuntimeError:
                    if attempt == 1:
                        raise
                    op.wait(0.8)
                    op.focus()
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Through Curve Mesh dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                break
            self.op.wait(0.3)
        normalized: list["OcrLine"] = []
        for line in lines:
            text = _normalize_go(line.text)
            if text != line.text:
                line = dataclasses.replace(line, text=text)
            normalized.append(line)
        return normalized

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        attempts = 6 if lines is None else 1
        for attempt in range(attempts):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == attempts - 1:
                break
            self.op.wait(0.4)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Through Curve Mesh label %r not found" % needle)
        return matches[index]

    def list_line(self, kind: str) -> "OcrLine":
        """Return the ``Primary Curve List`` / ``Cross Curve List`` header.

        NX sometimes splits the header into a ``Primary`` / ``Curve List``
        pair, in which case the ``Curve List`` line is returned.
        """
        lines = sorted(self.read_lines(), key=lambda item: (item.y, item.x))
        wanted = "Primary Curve List" if kind == "primary" else "Cross Curve List"
        exact = [item for item in lines
                 if _label_key(item.text) == _label_key(wanted)]
        if exact:
            return exact[0]
        split = [item for item in lines
                 if "curvelist" in _label_key(item.text)]
        if len(split) > (0 if kind == "primary" else 1):
            return split[0 if kind == "primary" else 1]
        # the primary list is the first "Curve List" row, the cross list second
        if split:
            return split[0]
        raise LookupError("Through Curve Mesh %s list header not found" % kind)

    def alert(self) -> str:
        """Return the text of NX's ``Alerts`` notification, or ``""``."""
        for win in windows():
            if win.process == "ugraf.exe" and win.title.strip() == "Alerts":
                return " ".join(item.text for item in self.op.ocr(window=win))
        return ""

    def window_titles(self) -> list[str]:
        return sorted(w.title for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip())


def _open_through_curve_mesh_dialog(op: "NXOperator", *,
                                   timeout: float = 3.0) -> ThroughCurveMeshDialog:
    """Module-level helper used by :meth:`NXOperator.open_through_curve_mesh`."""
    return ThroughCurveMeshDialog.open(op, timeout=timeout)
