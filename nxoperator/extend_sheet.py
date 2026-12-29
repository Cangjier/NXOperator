"""Objects for the NX 2606 **Extend Sheet** dialog.

The command is opened from **Surface > Combine > Extend Sheet**, or from the
command search (Ctrl+Space, ``Extend Sheet``).  The module wraps every control
as an object::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    ex = op.open_extend_sheet()
    ex.edge.select_at(900, 363)            # pick the free edge of a sheet
    ex.hud.choose_rule("Connected Edges")  # Single Edge / Connected ... / Sheet Edges
    ex.offset.set(5)                       # Limit = Offset distance (mm)
    ex.limit.set_mode("Until Selected")    # Limit = Offset / Until Selected
    ex.face.select_at(700, 520)            # Select Face (n) row when Until Selected
    ex.settings.expand()
    ex.settings.surface_shape.set_mode("Mirrored")
    ex.settings.edge_shape.set_mode("Orthogonal")
    ex.settings.body_output.set_mode("Extend as New Sheet")
    ex.settings.copy_original_body.set_checked(True)
    ex.settings.tolerance.set(0.02)
    ex.footer.toggle_preview()
    ex.footer.show_result()
    ex.footer.apply()
    ex.footer.ok()
    ex.dialog_options.reset()

Everything is real UI input (OCR + pointer/keyboard); no NX SDK is imported.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Extend Sheet``.

* **Edge** - ``Select Edge (n)`` with the viewport rule HUD.
  Rules: Single Edge / Connected Edges / Tangent Edges / Feature Edges /
  Outer Edges of Faces / Sheet Edges / Feature Intersection Edges.  The HUD
  ``...`` button opens the **Options** window (Chain Between, Tangent Angle
  (Degrees), Close).
* **Limit** - ``Offset`` (an Offset distance in mm) or ``Until Selected``
  (adds a ``Select Face (n)`` row and hides the Offset field).
* **Settings** - Surface Extension Shape (Natural Curvature / Natural Tangent
  / Mirrored), Edge Extension Shape (Automatic / Tangent / Orthogonal),
  Body Output (Extend Original Sheet / Extend as New Face / Extend as New
  Sheet), Copy Original Body (enabled for Extend Original Sheet) and Tolerance.
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Extend Sheet (Less) / (More), Hide Collapsed
  Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset,
  Help (F1)), Undo, Help, Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimFold,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "EXTEND_SHEET_RULES",
    "EXTEND_SHEET_LIMITS",
    "EXTEND_SHEET_SURFACE_SHAPES",
    "EXTEND_SHEET_EDGE_SHAPES",
    "EXTEND_SHEET_BODY_OUTPUTS",
    "EXTEND_SHEET_GEAR_ITEMS",
    "EXTEND_SHEET_BODY_OUTPUT_ALIASES",
    "ExtendSheetMenu",
    "ExtendSheetChoice",
    "ExtendSheetSelection",
    "ExtendSheetHud",
    "ExtendSheetSelectionRule",
    "ExtendSheetHudOptions",
    "ExtendSheetFold",
    "ExtendSheetCheck",
    "ExtendSheetValue",
    "ExtendSheetSettings",
    "ExtendSheetFooter",
    "ExtendSheetDialogOptions",
    "ExtendSheetDialog",
]

#: Selection rules shown by the Edge viewport HUD dropdown (NX 2606 order).
EXTEND_SHEET_RULES = (
    "Single Edge",
    "Connected Edges",
    "Tangent Edges",
    "Feature Edges",
    "Outer Edges of Faces",
    "Sheet Edges",
    "Feature Intersection Edges",
)

#: The Limit dropdown values.
EXTEND_SHEET_LIMITS = ("Offset", "Until Selected")

#: Settings > Surface Extension Shape values.
EXTEND_SHEET_SURFACE_SHAPES = ("Natural Curvature", "Natural Tangent", "Mirrored")

#: Settings > Edge Extension Shape values.
EXTEND_SHEET_EDGE_SHAPES = ("Automatic", "Tangent", "Orthogonal")

#: Settings > Body Output values.
EXTEND_SHEET_BODY_OUTPUTS = (
    "Extend Original Sheet",
    "Extend as New Face",
    "Extend as New Sheet",
)

#: OCR spellings of the ``Body Output`` label seen on the docked dialog
#: (the narrow 322 px panel clips the label in several ways).
EXTEND_SHEET_BODY_OUTPUT_ALIASES = (
    "Body Output",
    "Botpy Ouput",
    "Bopdy Oput",
    "Body Oput",
    "Botpy Output",
)

#: The items of the title-bar gear menu, in NX 2606 order.
EXTEND_SHEET_GEAR_ITEMS = (
    "Extend Sheet (Less)",
    "Extend Sheet (More)",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)


def _teal_box_checked(op: "NXOperator", window: Window, line: "OcrLine") -> bool:
    """Read a check box drawn at the start of *line*.

    NX 2606 fills a checked box with light teal (and draws a dark check
    mark); an unchecked box is light grey.  OCR sometimes reports a stray
    mark glyph either way, so the pixels inside the box are authoritative.
    The box is the column 12..30 px right of the docked dialog's left edge.
    """
    shot = op.screenshot(window=window)
    rect = shot.rect
    x0 = rect.x + 12
    x1 = rect.x + 30
    y0 = line.y - 2
    y1 = line.y + line.height + 2
    hits = 0
    for y in range(max(rect.y, y0), min(rect.y + rect.height - 1, y1) + 1):
        for x in range(max(rect.x, x0), min(rect.x + rect.width - 1, x1) + 1):
            try:
                r, g, b = shot.pixel(x - rect.x, y - rect.y)
            except Exception:
                continue
            if g > r + 20 and b > r + 15 and g > 120:
                hits += 1
    return hits >= 20


class ExtendSheetMenu(TrimMenu):
    """A popup menu opened from the Extend Sheet dialog."""


class ExtendSheetChoice(TrimChoice):
    """A dialog dropdown whose label is matched through known OCR aliases.

    The narrow docked panel clips several labels (``Body Output`` is read as
    ``Botpy Ouput`` / ``Bopdy Oput``).  ``occurrence`` selects which match of
    the label to use; the ``Limit`` group header and its row label share the
    same text, so the Limit choice uses ``occurrence=1``.
    """

    def __init__(self, dialog: "ExtendSheetDialog", label: str,
                 values: Sequence[str] | None = None, *,
                 aliases: Sequence[str] = (),
                 occurrence: int = 0, y_span: int = 420) -> None:
        super().__init__(dialog, label, values, occurrence=occurrence,
                         y_span=y_span)
        self.aliases = tuple(aliases) or (label,)

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in self.aliases}
        matches = [item for item in source
                   if _label_key(item.text) in keys
                   and item.x <= self.window.rect.x + 135]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Extend Sheet label %r not found" % self.label)
        return matches[self.occurrence]

    def open_menu(self) -> ExtendSheetMenu:
        """Click the value cell (not the arrow) and read the popup."""
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.label_line(lines=lines)
        value = self._value_line(line, lines=lines)
        x = int(value.center[0]) if value is not None else int(line.x + 170)
        point = (x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(line.y, y_span=self.y_span, x_frac=0.40)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=self.y_span, x_frac=0.40)
        if not popup:
            raise LookupError("Extend Sheet %s menu did not open" % self.label)
        return ExtendSheetMenu(self.dialog, line.y, popup, point)


class ExtendSheetSelection(TrimSelection):
    """A ``Select Edge (n)`` / ``Select Face (n)`` row."""

    def __init__(self, dialog: "ExtendSheetDialog", label: str) -> None:
        super().__init__(dialog, label)


class ExtendSheetHudOptions(_TrimPart):
    """The ``...`` options window of the selection HUD.

    NX titles this small window ``Options``; it holds ``Chain Between`` and
    ``Tangent Angle (Degrees)`` plus a ``Close`` button.
    """

    TITLE = "Options"

    def __init__(self, dialog: "ExtendSheetDialog") -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def chain_between_checked(self) -> bool:
        line = self.find("Chain Between")
        return self._checkbox_checked(line)

    def toggle_chain_between(self) -> None:
        line = self.find("Chain Between")
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.4)

    def tangent_angle(self) -> float | None:
        line = self.find("Tangent Angle (Degrees)", contains=True)
        value = self._value_line(line, numeric=True)
        if value is None:
            return None
        text = re.sub(r"[^0-9.\-]", "", value.text)
        try:
            return float(text)
        except ValueError:
            return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self.find("Tangent Angle (Degrees)", contains=True)
        value_line = self._value_line(line, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 180), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value)

    def close(self) -> None:
        line = self.find("Close")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def __enter__(self) -> "ExtendSheetHudOptions":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()


class ExtendSheetHud:
    """The viewport edge-rule HUD and its ``...`` Options window."""

    def __init__(self, dialog: "ExtendSheetDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        keys = {_label_key(name) for name in EXTEND_SHEET_RULES}
        for _attempt in range(6):
            lines = self.op.ocr(full_screen=True)
            for item in lines:
                if _label_key(item.text) in keys:
                    return item
            self.op.wait(0.25)
        return None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, EXTEND_SHEET_RULES)
        if canonical is None:
            raise ValueError("unknown Extend Sheet edge rule: %r" % rule)
        current = self._rule_line()
        if current is not None and _label_key(current.text) == _label_key(canonical):
            return canonical
        if current is not None:
            self.op.click(*current.center)
            self.op.wait(0.7)
        else:
            raise LookupError("Extend Sheet edge rule HUD is not visible")
        wanted = _label_key(canonical)
        matches = []
        # RapidOCR occasionally misses the owner-drawn popup on the first
        # pass; retry briefly before falling back to the row geometry.
        for _attempt in range(6):
            lines = self.op.ocr(full_screen=True)
            matches = [item for item in lines
                       if _label_key(item.text) == wanted
                       and (current is None or item.y > current.y + 12)]
            if matches:
                break
            self.op.wait(0.3)
        if matches:
            self.op.click(*sorted(matches, key=lambda item: (item.y, item.x))[0].center)
        else:
            index = list(EXTEND_SHEET_RULES).index(canonical)
            self.op.click(900, 247 + index * 22)
        self.op.wait(0.6)
        self.dialog.refresh()
        return canonical

    def options(self) -> ExtendSheetHudOptions:
        """Open the HUD ``...`` Options window."""
        try:
            self.dialog.edge.activate()
        except LookupError:
            pass
        line = self._rule_line()
        if line is None:
            raise LookupError("Extend Sheet selection HUD is not visible")
        # The "..." button sits right of the rule box (about 100 px right of
        # the OCR text end; the box widens when the Body Faces filter is
        # present).  NX can consume the first click
        # while the selection row is being activated, so retry once.
        point = (line.x + line.width + 100, line.y + line.height // 2)
        for attempt in range(2):
            self.op.click(*point)
            self.op.wait(1.0)
            if any(w.process == "ugraf.exe" and w.title.strip() == "Options"
                   for w in windows()):
                return ExtendSheetHudOptions(self.dialog)
            if attempt == 0:
                self.op.wait(0.4)
        raise LookupError("Extend Sheet HUD Options window did not open")


class ExtendSheetSelectionRule:
    """Back-compat alias object for the HUD rule (``dialog.edge.rule``)."""

    def __init__(self, dialog: "ExtendSheetDialog") -> None:
        self.dialog = dialog
        self.hud = dialog.edge.hud

    def __call__(self) -> str | None:
        return self.hud.filter()

    def set(self, rule: str) -> str:
        return self.hud.choose_rule(rule)


class ExtendSheetFold(TrimFold):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "ExtendSheetDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)

    def header(self, *, lines: Sequence["OcrLine"] | None = None):
        if lines is not None:
            return self.find(self.label, lines=lines)
        # OCR occasionally drops the header while NX repaints the docked
        # panel; retry before concluding that the group is missing.
        for _attempt in range(5):
            try:
                return self.find(self.label)
            except LookupError:
                self.op.wait(0.4)
        raise LookupError("Extend Sheet group %r not found" % self.label)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(
            item.y > header.y and item.y <= header.y + 260
            and any(_label_key(item.text).startswith(key) for key in keys)
            and abs(item.x - header.x) < 180
            for item in lines
        )


class ExtendSheetCheck(TrimCheck):
    """A checkbox whose box is drawn at the start of the OCR label line."""

    def checked(self) -> bool:
        """Read the teal fill of the box."""
        line = self.line()
        return _teal_box_checked(self.op, self.window, line)

    def toggle(self) -> None:
        line = self.line()
        # The check box is the column 20 px right of the dialog's left edge.
        x = self.window.rect.x + 20
        y = self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        # The hover tooltip covers the rows below for a moment; move away.
        self.op.move(900, 950)
        self.op.wait(0.45)


class ExtendSheetValue(TrimValue):
    """A numeric row whose label OCR is occasionally clipped (``Tol``)."""

    def __init__(self, dialog: "ExtendSheetDialog", label: str, *,
                 aliases: Sequence[str] = ()) -> None:
        super().__init__(dialog, label)
        self.aliases = tuple(aliases) or (label,)

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in self.aliases}
        matches = []
        for item in source:
            key = _label_key(item.text)
            if key in keys or (len(key) >= 3 and any(
                    wanted.startswith(key) for wanted in keys)):
                matches.append(item)
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Extend Sheet label %r not found" % self.label)
        return matches[0]

    def value(self) -> float | None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is None:
            return None
        text = re.sub(r"[^0-9.]", "", value_line.text)
        try:
            return float(text)
        except ValueError:
            return None

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 200)
            y = line.y + max(4, line.height // 2)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        self.op.move(900, 950)
        self.op.wait(0.2)


class ExtendSheetSettings:
    """The ``Settings`` group: shapes, Body Output, Copy Original Body, Tolerance."""

    def __init__(self, dialog: "ExtendSheetDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ExtendSheetFold(
            dialog, "Settings",
            ("Surface Extension Shape", "Edge Extension Shape", "Body Output",
             "Copy Original Body", "Tolerance"))
        self.surface_shape = ExtendSheetChoice(
            dialog, "Surface Extension Shape", EXTEND_SHEET_SURFACE_SHAPES)
        self.edge_shape = ExtendSheetChoice(
            dialog, "Edge Extension Shape", EXTEND_SHEET_EDGE_SHAPES)
        self.body_output = ExtendSheetChoice(
            dialog, "Body Output", EXTEND_SHEET_BODY_OUTPUTS,
            aliases=EXTEND_SHEET_BODY_OUTPUT_ALIASES)
        self.copy_original_body = ExtendSheetCheck(
            dialog, "Copy Original Body")
        self.tolerance = ExtendSheetValue(
            dialog, "Tolerance", aliases=("Tolerance", "Tol", "Toleranc"))

    def expand(self) -> None:
        self.fold.expand()
        # NX re-lays out the docked panel asynchronously after the click.
        self.op.wait(0.3)

    def collapse(self) -> None:
        self.fold.collapse()
        self.op.wait(0.3)

    def expanded(self) -> bool:
        return self.fold.expanded()

    def values(self) -> dict:
        self.expand()

        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {
            "surface_shape": safe(self.surface_shape.mode),
            "edge_shape": safe(self.edge_shape.mode),
            "body_output": safe(self.body_output.mode),
            "copy_original_body": safe(self.copy_original_body.checked),
            "tolerance": safe(self.tolerance.value),
        }


class ExtendSheetFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        line = self.find("Preview")
        return _teal_box_checked(self.op, self.window, line)

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        self.window.focus()
        self.op.click(self.window.rect.x + 20, self._row_y(line))
        self.op.move(900, 950)
        self.op.wait(0.9)

    def _wait_busy(self, timeout: float = 30.0) -> None:
        start = time.time()
        seen = False
        self.op.wait(0.8)
        while time.time() - start < timeout:
            busy = any(w.process == "ugraf.exe"
                       and w.title.strip() == "Work in Progress"
                       for w in windows())
            if busy:
                seen = True
            elif seen or time.time() - start > 6.0:
                break
            self.op.wait(0.4)
        self.op.wait(0.5)

    def apply(self) -> None:
        self._button("Apply", settle=0.6)
        self._wait_busy()

    def ok(self) -> None:
        self._button("OK", settle=0.6)
        self._wait_busy()
        self.op.wait(0.5)


class ExtendSheetDialogOptions(TrimDialogOptions):
    """Title-bar gear menu plus the Undo / Help / Close icons."""

    def open_menu(self) -> ExtendSheetMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in EXTEND_SHEET_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 20 <= item.x <= window.rect.x + 230
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Extend Sheet Dialog Options menu did not open")
        return ExtendSheetMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "surfaceextensionshape" in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Extend Sheet dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Extend Sheet (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()

    def undo(self) -> None:
        """Click the title-bar Undo (circular arrow) button."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 262, window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def help_icon(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 289, window.rect.y + 12)
        self.op.wait(1.0)

    def close(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 308, window.rect.y + 12)
        self.op.wait(0.8)


class ExtendSheetDialog:
    """The whole NX Extend Sheet dialog and its group objects."""

    TITLE = "Extend Sheet"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.edge = ExtendSheetSelection(self, "Select Edge")
        self.edge.hud = ExtendSheetHud(self)
        self.hud = self.edge.hud
        self.rule = ExtendSheetSelectionRule(self)
        self.limit = ExtendSheetChoice(self, "Limit", EXTEND_SHEET_LIMITS,
                                       occurrence=1, y_span=260)
        self.offset = TrimValue(self, "Offset", occurrence=1)
        self.face = ExtendSheetSelection(self, "Select Face")
        self.settings = ExtendSheetSettings(self)
        self.footer = ExtendSheetFooter(self)
        self.dialog_options = ExtendSheetDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "ExtendSheetDialog":
        """Return the open Extend Sheet dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            try:
                op.invoke_search_command("Extend Sheet")
            except Exception:
                pass
            deadline = time.time() + max(timeout, 6.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                op.wait(0.3)
            if existing is None:
                # Fallback: Surface tab > Combine > Extend Sheet ribbon button.
                main = op.focus()
                op.click(main.rect.x + 232, main.rect.y + 59)
                op.wait(0.9)
                op.click(main.rect.x + 816, main.rect.y + 110)
                deadline = time.time() + 6.0
                while time.time() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    op.wait(0.3)
            if existing is None:
                raise RuntimeError("Extend Sheet dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        # The docked panel is partially transparent; OCRing its window
        # bitmap drops rows (Tolerance, Copy Original Body) while a
        # full-screen pass filtered to the panel rectangle reads all of it.
        lines: list["OcrLine"] = []
        for _attempt in range(5):
            self.refresh()
            rect = self.window.rect
            full = self.op.ocr(full_screen=True)
            lines = [item for item in full
                     if rect.x - 5 <= item.x <= rect.x + rect.width + 5
                     and rect.y - 5 <= item.y <= rect.y + rect.height + 5]
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Extend Sheet label %r not found" % needle)
        return matches[index]

    def select_edge(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick a sheet edge in the viewport and return the new count."""
        return self.edge.select_at(x, y, settle=settle)

    def select_face(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick the Until Selected face and return the new count."""
        return self.face.select_at(x, y, settle=settle)

    def reset(self) -> None:
        self.dialog_options.reset()

    def close(self) -> None:
        self.dialog_options.close()
