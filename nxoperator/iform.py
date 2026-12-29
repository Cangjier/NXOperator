"""Objects for the NX 2606 **I-Form** dialog.

``op.open_iform()`` returns an :class:`IFormDialog` that wraps the NX 2606
``I-Form`` command (Surface tab -> Edit -> I-Form, or the Ctrl+Space command
search).  Everything is real UI automation (OCR + pointer/keyboard); no NX
SDK is imported.

Observed dialog layout (a separate 322 px wide window docked at the right
edge of a 1832x1026 screen, titled ``I-Form``)::

    Face
      Select Face (n)             picker row with the viewport Single Face HUD
      Results | Settings | Reference  tabs
        Results   Found: Offset ...         (faces found by the face finder)
        Settings  Use Face Finder / Select Symmetric / Select Offset
        Reference Reference: Absolute - Work Part / Absolute - Displayed Part
                  / WCS - Displayed Part / New CSYS
    Iso Curve
      Direction                   U / V
      Location                    Uniform / Through Points / Between Points
      Number                      number of iso curves (Uniform / Through Points)
    Iso Curve Shape Control
      Insert Handle               Uniform / Through Points / Between Points
      Number                      number of handles (Insert Handle = Uniform)
      Select Iso Curves (n)       pick iso curves in the viewport to insert handles
      Edit Iso Curves             title-bar-less toggle row (icon at the right end)
      Linear Transition           checkbox
      Move Handle along Curve     checkbox
      Direction                   WCS / View / Vector / Plane / Normal (fold)
    Surface Shape Control
      Local | Global
    Boundary Constraint
      Apply to All                checkbox
      U-min / U-max / V-min / V-max
                                  G0 (Position) / G1 (Tangent) / G2 (Curvature)
                                  / Free (No Constraint)
    Settings
      Keep Parameterization       checkbox
      Extraction Method           Original / Minimum Bounded / Fit to Boundary
      Extract Tolerance           value in mm
    Microposition
      Rate                        checkbox + slider (Rate: nn%)
      Step Value                  numeric value with - / +
    Footer                        OK  Apply  Cancel

The panel is scrollable: expanding several groups pushes rows below the
visible area and OCR only sees the rows currently drawn.  The title-bar gear
menu holds Hide Collapsed Groups, Save Favorite, Save Favorite As...,
Collapse Dialog, Reset and Help (F1); Undo / Help / Close icons sit at the
right end of the title bar.

A typical walkthrough::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dialog = op.open_iform()
    dialog.face.select_at(620, 380)        # pick a B-surface face
    dialog.iso_curve.direction.set_mode("V")
    dialog.iso_curve.location.set_mode("Through Points")
    dialog.iso_curve.location.set_mode("Uniform")
    dialog.iso_curve.number.set(5)
    dialog.shape.insert_handle.set_mode("Between Points")
    dialog.shape.insert_handle.set_mode("Uniform")
    dialog.shape.select_iso_curves.select_at(900, 560)
    dialog.shape.direction.select("Normal")
    dialog.surface_shape.select("Local")
    dialog.boundary.expand()
    dialog.boundary.u_min.set_mode("G1 (Tangent)")
    dialog.settings.expand()
    dialog.settings.extraction_method.set_mode("Minimum Bounded")
    dialog.microposition.expand()
    dialog.microposition.rate.enable()
    dialog.footer.apply()
    dialog.footer.ok()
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
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "I_FORM_DIRECTIONS",
    "I_FORM_LOCATIONS",
    "I_FORM_HANDLE_LOCATIONS",
    "I_FORM_HANDLE_DIRECTIONS",
    "I_FORM_BOUNDARY_CONSTRAINTS",
    "I_FORM_EXTRACTION_METHODS",
    "I_FORM_REFERENCES",
    "I_FORM_FACE_TABS",
    "I_FORM_FACE_SETTINGS",
    "I_FORM_HUD_RULES",
    "I_FORM_GEAR_ITEMS",
    "IFormMenu",
    "IFormChoice",
    "IFormDirectionChoice",
    "IFormSelection",
    "IFormHud",
    "IFormHudOptions",
    "IFormFold",
    "IFormCheck",
    "IFormValue",
    "IFormGroupValue",
    "IFormRate",
    "IFormRadio",
    "IFormRadioGroup",
    "IFormRowButton",
    "IFormFace",
    "IFormIsoCurve",
    "IFormShapeControl",
    "IFormBoundary",
    "IFormSettings",
    "IFormMicroposition",
    "IFormFooter",
    "IFormDialogOptions",
    "IFormDialog",
]

#: Iso Curve > Direction values.
I_FORM_DIRECTIONS = ("U", "V")

#: Iso Curve > Location and Insert Handle values (same list in NX 2606).
I_FORM_LOCATIONS = ("Uniform", "Through Points", "Between Points")
I_FORM_HANDLE_LOCATIONS = I_FORM_LOCATIONS

#: Iso Curve Shape Control > Direction fold radio buttons.
I_FORM_HANDLE_DIRECTIONS = ("WCS", "View", "Vector", "Plane", "Normal")

#: Surface Shape Control radio buttons.
I_FORM_SURFACE_SHAPES = ("Local", "Global")

#: Boundary Constraint dropdown values.
I_FORM_BOUNDARY_CONSTRAINTS = (
    "G0 (Position)",
    "G1 (Tangent)",
    "G2 (Curvature)",
    "Free (No Constraint)",
)

#: Settings > Extraction Method values.
I_FORM_EXTRACTION_METHODS = ("Original", "Minimum Bounded", "Fit to Boundary")

#: Face > Reference tab values.
I_FORM_REFERENCES = (
    "Absolute - Work Part",
    "Absolute - Displayed Part",
    "WCS - Displayed Part",
    "New CSYS",
)

#: Face tab names.
I_FORM_FACE_TABS = ("Results", "Settings", "Reference")

#: Face > Settings tab checkboxes.
I_FORM_FACE_SETTINGS = ("Use Face Finder", "Select Symmetric", "Select Offset")

#: The only viewport HUD rule NX 2606 shows for the face picker.
I_FORM_HUD_RULES = ("Single Face",)

#: Items of the title-bar gear menu, in NX 2606 order.
I_FORM_GEAR_ITEMS = (
    "Dialog Options",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: Labels that are not part of the parent class's hard-coded fold children.
_CHECK_MARKS = ("✓", "✔", "√", "☑", "■", "✳", "✘")


def _teal_box_checked(op: "NXOperator", window: Window, line: "OcrLine") -> bool:
    """Read a check box drawn at the start of *line*.

    NX 2606 fills a checked box with light teal (and draws a dark check
    mark); an unchecked box is light grey.  OCR sometimes reports a stray
    mark glyph either way, so the pixels inside the box are authoritative.
    """
    if any(ch in line.text for ch in _CHECK_MARKS):
        return True
    shot = None
    screenshot = getattr(op, "screenshot", None)
    if callable(screenshot):
        try:
            shot = screenshot(window=window)
        except Exception:
            shot = None
    rect = window.rect
    x0 = max(rect.x + 4, line.x - 26)
    x1 = min(rect.x + rect.width - 1, line.x + 2)
    y0 = max(rect.y, line.y + 1)
    y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
    hits = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            try:
                if shot is not None:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                else:
                    r, g, b = op.pixel(x, y)
            except Exception:
                continue
            if ((b > 100 and b > r + 35)
                    or (g > 80 and b > 90 and r < 120)
                    or (g > 150 and g > r + 40 and g > b + 60)):
                hits += 1
    return hits >= 20


def _radio_filled(op: "NXOperator", window: Window, line: "OcrLine") -> bool:
    """Read the filled blue dot of a radio button left of *line*."""
    shot = None
    screenshot = getattr(op, "screenshot", None)
    if callable(screenshot):
        try:
            shot = screenshot(window=window)
        except Exception:
            shot = None
    rect = window.rect
    x0 = max(rect.x + 2, line.x - 32)
    x1 = min(rect.x + rect.width - 1, line.x - 4)
    y0 = max(rect.y, line.y)
    y1 = min(rect.y + rect.height - 1, line.y + line.height)
    hits = 0
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            try:
                if shot is not None:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                else:
                    r, g, b = op.pixel(x, y)
            except Exception:
                continue
            if b > 120 and b > r + 30 and g < b + 20:
                hits += 1
    return hits >= 6


def _box_checked(op: "NXOperator", window: Window, line: "OcrLine") -> bool:
    """Read the checkbox at the fixed left column of the I-Form dialog.

    Every checkbox of the docked panel (Use Face Finder, Apply to All, Keep
    Parameterization, Rate, Linear Transition ...) is drawn in the same
    column about 26 px right of the dialog's left edge.  Reading that column
    is more stable than deriving the box point from the OCR text box.
    """
    if any(ch in line.text for ch in _CHECK_MARKS):
        return True
    shot = None
    screenshot = getattr(op, "screenshot", None)
    if callable(screenshot):
        try:
            shot = screenshot(window=window)
        except Exception:
            shot = None
    rect = window.rect
    x0 = rect.x + 18
    x1 = min(rect.x + rect.width - 1, rect.x + 42)
    y0 = max(rect.y, line.y)
    y1 = min(rect.y + rect.height - 1, line.y + line.height)
    hits = 0
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            try:
                if shot is not None:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                else:
                    r, g, b = op.pixel(x, y)
            except Exception:
                continue
            if ((b > 100 and b > r + 35)
                    or (g > 80 and b > 90 and r < 120)
                    or (g > 150 and g > r + 40 and g > b + 60)):
                hits += 1
    return hits >= 10


class IFormMenu(TrimMenu):
    """A popup menu opened from the I-Form dialog."""


class IFormChoice(TrimChoice):
    """A labelled dropdown of the I-Form dialog."""

    def open_menu(self) -> IFormMenu:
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
            raise LookupError("I-Form %s menu did not open" % self.label)
        return IFormMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> None:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        menu = self.open_menu()
        try:
            menu.choose(name)
        except LookupError:
            # OCR reads the digit 0 as the letter O in ``G0 (Position)``.
            wanted = _label_key(name).replace("0", "o")
            match = next((item for item in menu.items
                          if _label_key(item).replace("0", "o") == wanted), None)
            if match is None:
                menu.close()
                raise
            menu.choose(match)
        self.op.wait(0.6)


class IFormDirectionChoice(IFormChoice):
    """The Iso Curve ``Direction`` choice (U / V).

    The owner-drawn popup drops the single-letter rows from OCR on some
    runs; when the text lookup fails the menu is reopened and the row is
    clicked from the measured NX 2606 row pitch (U, V, Show Shortcuts).
    """

    def set_mode(self, mode: str) -> None:
        name = str(mode).strip()
        canonical = _canonical(name, I_FORM_DIRECTIONS)
        if canonical is None:
            raise ValueError("unknown Direction value: %r" % mode)
        # The combo keeps keyboard focus after a pick; the first click just
        # commits it.  Click the title bar to defocus before opening it.
        self.window.focus()
        self.op.click(self.window.rect.x + 40, self.window.rect.y + 12)
        self.op.wait(0.35)
        menu = self.open_menu()
        try:
            menu.choose(canonical)
        except LookupError:
            menu.close()
            line = self.label_line()
            self.window.focus()
            self.op.click(self.window.rect.x + self.window.rect.width - 70,
                          self._row_y(line))
            self.op.wait(0.7)
            index = I_FORM_DIRECTIONS.index(canonical)
            self.op.click(self.window.rect.x + self.window.rect.width - 67,
                          self._row_y(line) + 24 + 24 * index)
            self.op.wait(0.6)
        self.op.wait(0.4)


class IFormSelection(TrimSelection):
    """A ``Select Face (n)`` / ``Select Iso Curves (n)`` row."""


class IFormFold(TrimFold):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "IFormDialog", label: str,
                 children: Sequence[str], occurrence: int = 0) -> None:
        super().__init__(dialog, label, occurrence)
        self.children = tuple(children)

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(1.0)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(
            item.y > header.y and item.y <= header.y + 300
            and any(_label_key(item.text).startswith(key) for key in keys)
            and abs(item.x - header.x) < 220
            for item in lines
        )


class IFormCheck(TrimCheck):
    """A checkbox whose state is read from the teal fill of the box."""

    def __init__(self, dialog: "IFormDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False) -> None:
        super().__init__(dialog, label, occurrence=occurrence,
                         contains=contains)

    def checked(self) -> bool:
        return _box_checked(self.op, self.window, self.line())

    def toggle(self) -> None:
        line = self.line()
        x = self.window.rect.x + 29
        y = self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        # The hover tooltip covers the rows below for a moment; move away.
        self.op.move(900, 950)
        self.op.wait(0.45)


class IFormValue(TrimValue):
    """A numeric row such as Extract Tolerance or Step Value."""


class IFormGroupValue(_TrimPart):
    """A numeric row looked up inside one group only.

    The dialog shows two ``Number`` rows (Iso Curve and Insert Handle), and
    either one can disappear when its mode changes.  The group boundaries
    identify the intended row without relying on occurrence order.
    """

    def __init__(self, dialog: "IFormDialog", label: str, group: str,
                 next_group: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.group = group
        self.next_group = next_group

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        try:
            top = self.find(self.group, exact=True, lines=source).y
        except LookupError:
            top = -1
        try:
            bottom = self.find(self.next_group, exact=True, lines=source).y
        except LookupError:
            bottom = 10 ** 6
        matches = [item for item in source
                   if _label_key(item.text) == _label_key(self.label)
                   and top < item.y < bottom]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("I-Form label %r not found in group %r"
                              % (self.label, self.group))
        return matches[0]

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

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

    def set(self, value: float | int | str, *, settle: float = 0.25) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        self.op.move(900, 950)
        self.op.wait(0.2)


class IFormRowButton(_TrimPart):
    """A clickable row whose icon sits at the right end (Edit Iso Curves)."""

    def __init__(self, dialog: "IFormDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def click(self) -> None:
        line = self.row()
        self.window.focus()
        # The toggle icon lives at the right end of the row, not on the label.
        self.op.click(line.x + line.width + 200, self._row_y(line))
        self.op.wait(0.7)


class IFormRate(_TrimPart):
    """The Microposition ``Rate`` checkbox, value label and slider."""

    def __init__(self, dialog: "IFormDialog") -> None:
        super().__init__(dialog)

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Rate", contains=True, lines=lines)

    def enabled(self) -> bool:
        return _box_checked(self.op, self.window, self.line())

    def toggle(self) -> None:
        line = self.line()
        x = self.window.rect.x + 29
        y = self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.move(900, 950)
        self.op.wait(0.45)

    def enable(self) -> None:
        if not self.enabled():
            self.toggle()

    def disable(self) -> None:
        if self.enabled():
            self.toggle()

    def value(self) -> float | None:
        match = re.search(r"(\d+(?:\.\d+)?)\s*%", self.line().text)
        return float(match.group(1)) if match else None

    def slider_center(self) -> tuple[int, int]:
        line = self.line()
        return (self.window.rect.x + self.window.rect.width - 40,
                self._row_y(line))

    def drag_slider(self, dx: int, *, duration: float = 0.4) -> None:
        x, y = self.slider_center()
        self.window.focus()
        self.op.drag(x, y, x + int(dx), y, steps=12, duration=duration)
        self.op.wait(0.5)


class IFormRadio(_TrimPart):
    """One radio button found inside a labelled group."""

    def __init__(self, dialog: "IFormDialog", label: str, *,
                 top: str, bottom: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.top = top
        self.bottom = bottom

    def _slice(self, lines: Sequence["OcrLine"]) -> list["OcrLine"]:
        try:
            y0 = self.find(self.top, exact=True, lines=lines).y
        except LookupError:
            y0 = -1
        try:
            y1 = self.find(self.bottom, exact=True, lines=lines).y
        except LookupError:
            y1 = 10 ** 6
        return [item for item in lines if y0 < item.y < y1]

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = []
        for item in self._slice(source):
            key = _label_key(item.text)
            if key == wanted or key.endswith(wanted) or key.startswith(wanted):
                matches.append(item)
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("I-Form radio %r not found" % self.label)
        return matches[0]

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def selected(self) -> bool:
        return _radio_filled(self.op, self.window, self.line())

    def select(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.5)


class IFormRadioGroup(_TrimPart):
    """A group of radio buttons (Surface Shape Control / handle Direction)."""

    def __init__(self, dialog: "IFormDialog", labels: Sequence[str], *,
                 top: str, bottom: str) -> None:
        super().__init__(dialog)
        self.labels = tuple(labels)
        self.top = top
        self.bottom = bottom

    def radio(self, name: str) -> IFormRadio:
        canonical = _canonical(str(name), self.labels) or str(name)
        return IFormRadio(self.dialog, canonical, top=self.top,
                          bottom=self.bottom)

    def select(self, name: str) -> str:
        canonical = _canonical(str(name), self.labels)
        if canonical is None:
            raise ValueError("unknown I-Form radio value: %r" % name)
        self.radio(canonical).select()
        return canonical

    def selected(self) -> str | None:
        for name in self.labels:
            try:
                if self.radio(name).selected():
                    return name
            except LookupError:
                continue
        return None

    def value(self) -> str | None:
        return self.selected()


class IFormHudOptions(_TrimPart):
    """The ``...`` options window of the face selection HUD."""

    TITLE = "Options"

    def __init__(self, dialog: "IFormDialog") -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        deadline = time.time() + 8.0
        last_error: Exception | None = None
        while True:
            try:
                self.window = self.op.find_window(self.TITLE, exact=True,
                                                  timeout=2.0)
                return
            except LookupError as exc:
                last_error = exc
                if time.time() >= deadline:
                    raise
                self.op.wait(0.3)
                continue

    def exists(self) -> bool:
        try:
            self.refresh()
        except LookupError:
            return False
        return True

    def close(self) -> None:
        for line in self.lines():
            if line.text.strip().lower() == "close":
                self.op.click(*line.center)
                self.op.wait(0.6)
                return
        self.window.focus()
        self.op.chord("escape")
        self.op.wait(0.4)


class IFormHud:
    """The viewport ``Single Face`` filter HUD and its ``...`` button."""

    def __init__(self, dialog: "IFormDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        keys = {_label_key(name) for name in I_FORM_HUD_RULES}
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

    def rules(self) -> tuple[str, ...]:
        return I_FORM_HUD_RULES

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, I_FORM_HUD_RULES)
        if canonical is None:
            raise ValueError("unknown I-Form face rule: %r" % rule)
        current = self._rule_line()
        if current is not None and _label_key(current.text) == _label_key(canonical):
            return canonical
        if current is None:
            raise LookupError("I-Form face HUD is not visible")
        self.op.click(*current.center)
        self.op.wait(0.7)
        self.op.click(*current.center)
        self.op.wait(0.5)
        return canonical

    def options(self) -> IFormHudOptions:
        line = self._rule_line()
        if line is None:
            raise LookupError("I-Form face HUD is not visible")
        point = (line.x + line.width + 100, line.y + line.height // 2)
        for _attempt in range(2):
            self.op.click(*point)
            self.op.wait(1.0)
            if any(w.process == "ugraf.exe" and w.title.strip() == "Options"
                   for w in windows()):
                return IFormHudOptions(self.dialog)
            self.op.wait(0.4)
        raise LookupError("I-Form HUD Options window did not open")


class IFormFace:
    """The ``Face`` group: picker, tabs, face finder settings, reference."""

    def __init__(self, dialog: "IFormDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.select = IFormSelection(dialog, "Select Face")
        self.hud = IFormHud(dialog)
        self.results = IFormFaceTab(dialog, "Results")
        self.settings = IFormFaceTab(dialog, "Settings")
        self.reference = IFormFaceTab(dialog, "Reference")
        self.use_face_finder = IFormCheck(dialog, "Use Face Finder")
        self.select_symmetric = IFormCheck(dialog, "Select Symmetric")
        self.select_offset = IFormCheck(dialog, "Select Offset")
        self.reference_choice = IFormChoice(
            dialog, "Reference", I_FORM_REFERENCES, occurrence=1, y_span=200)

    def count(self) -> int:
        return self.select.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.select.select_at(x, y, settle=settle)

    def clear(self) -> None:
        self.select.clear()

    def tab(self) -> str | None:
        lines = self.dialog.read_lines()
        keys = {_label_key(item.text) for item in lines}
        if any(_label_key(name) in keys for name in
               ("Use Face Finder", "Select Symmetric", "Select Offset")):
            return "Settings"
        if any(_label_key(name) in keys for name in I_FORM_REFERENCES):
            return "Reference"
        if "found" in keys:
            return "Results"
        return None

    def show_results(self) -> None:
        self.results.show()

    def show_settings(self) -> None:
        self.settings.show()

    def show_reference(self) -> None:
        self.reference.show()

    def found(self) -> list[str]:
        """The face finder result rows shown on the Results tab."""
        self.show_results()
        lines = self.dialog.read_lines()
        try:
            top = self.dialog.find("Found", exact=True, lines=lines).y
        except LookupError:
            return []
        try:
            bottom = self.dialog.find("Iso Curve", exact=True, lines=lines).y
        except LookupError:
            bottom = 10 ** 6
        found = []
        for item in sorted(lines, key=lambda i: (i.y, i.x)):
            if not (top + 6 <= item.y < bottom):
                continue
            text = item.text.strip()
            if not text or _label_key(text) in ("found", "results", "settings",
                                                "reference"):
                continue
            if text not in found:
                found.append(text)
        return found


class IFormFaceTab(_TrimPart):
    """One of the Face tabs (Results / Settings / Reference)."""

    def __init__(self, dialog: "IFormDialog", name: str) -> None:
        super().__init__(dialog)
        self.name = name

    def show(self) -> None:
        """Scroll the panel to the top and click this tab."""
        self.window.focus()
        self.op.scroll(30, at=(self.window.rect.x + 160,
                               self.window.rect.y + 260))
        self.op.wait(0.4)
        rect = self.window.rect
        offset = {"Results": 53, "Settings": 124, "Reference": 193}[self.name]
        self.op.click(rect.x + offset, rect.y + 109)
        self.op.wait(0.6)
        self.dialog.refresh()


class IFormIsoCurve:
    """The ``Iso Curve`` group: direction, location and count."""

    def __init__(self, dialog: "IFormDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = IFormFold(dialog, "Iso Curve",
                              ("Direction", "Location", "Number"))
        self.direction = IFormDirectionChoice(
            dialog, "Direction", I_FORM_DIRECTIONS, occurrence=0, y_span=200)
        self.location = IFormChoice(dialog, "Location", I_FORM_LOCATIONS,
                                    y_span=200)
        self.number = IFormGroupValue(dialog, "Number", "Iso Curve",
                                      "Iso Curve Shape Control")

    def expand(self) -> None:
        try:
            self.fold.expand()
        except LookupError:
            self.dialog.scroll_to_top()
            self.fold.expand()

    def collapse(self) -> None:
        try:
            self.fold.collapse()
        except LookupError:
            self.dialog.scroll_to_top()
            self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def values(self) -> dict:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {
            "direction": safe(self.direction.mode),
            "location": safe(self.location.mode),
            "number": safe(self.number.value),
        }


class IFormShapeControl:
    """The ``Iso Curve Shape Control`` group."""

    def __init__(self, dialog: "IFormDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = IFormFold(
            dialog, "Iso Curve Shape Control",
            ("Insert Handle", "Number", "Select Iso Curves", "Edit Iso Curves",
             "Linear Transition", "Move Handle along Curve", "Direction"))
        self.insert_handle = IFormChoice(
            dialog, "Insert Handle", I_FORM_HANDLE_LOCATIONS, y_span=200)
        self.number = IFormGroupValue(dialog, "Number",
                                      "Iso Curve Shape Control",
                                      "Surface Shape Control")
        self.select_iso_curves = IFormSelection(dialog, "Select Iso Curves")
        self.edit_iso_curves = IFormRowButton(dialog, "Edit Iso Curves")
        self.linear_transition = IFormCheck(dialog, "Linear Transition")
        self.move_handle_along_curve = IFormCheck(
            dialog, "Move Handle along Curve")
        self.direction_fold = IFormFold(
            dialog, "Direction", I_FORM_HANDLE_DIRECTIONS, occurrence=1)
        self.direction = IFormRadioGroup(
            dialog, I_FORM_HANDLE_DIRECTIONS, top="Direction",
            bottom="Surface Shape Control")

    def expand(self) -> None:
        try:
            self.fold.expand()
        except LookupError:
            self.dialog.scroll_to_top()
            self.fold.expand()

    def collapse(self) -> None:
        try:
            self.fold.collapse()
        except LookupError:
            self.dialog.scroll_to_top()
            self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def select_curve_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.select_iso_curves.select_at(x, y, settle=settle)

    def values(self) -> dict:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {
            "insert_handle": safe(self.insert_handle.mode),
            "number": safe(self.number.value),
            "select_iso_curves": safe(self.select_iso_curves.count),
            "linear_transition": safe(self.linear_transition.checked),
            "move_handle_along_curve": safe(
                self.move_handle_along_curve.checked),
        }


class IFormBoundary:
    """The ``Boundary Constraint`` group."""

    def __init__(self, dialog: "IFormDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = IFormFold(
            dialog, "Boundary Constraint",
            ("Apply to All", "U-min", "U-max", "V-min", "V-max"))
        self.apply_to_all = IFormCheck(dialog, "Apply to All")
        self.u_min = IFormChoice(dialog, "U-min", I_FORM_BOUNDARY_CONSTRAINTS,
                                 y_span=200)
        self.u_max = IFormChoice(dialog, "U-max", I_FORM_BOUNDARY_CONSTRAINTS,
                                 y_span=200)
        self.v_min = IFormChoice(dialog, "V-min", I_FORM_BOUNDARY_CONSTRAINTS,
                                 y_span=200)
        self.v_max = IFormChoice(dialog, "V-max", I_FORM_BOUNDARY_CONSTRAINTS,
                                 y_span=200)

    def expand(self) -> None:
        try:
            self.fold.expand()
        except LookupError:
            self.dialog.scroll_to_bottom()
            self.fold.expand()

    def collapse(self) -> None:
        try:
            self.fold.collapse()
        except LookupError:
            self.dialog.scroll_to_bottom()
            self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def constraints(self) -> dict:
        result = {}
        for name in ("u_min", "u_max", "v_min", "v_max"):
            try:
                result[name] = getattr(self, name).mode()
            except LookupError:
                result[name] = None
        return result


class IFormSettings:
    """The ``Settings`` group: parameterization, extraction, tolerance."""

    def __init__(self, dialog: "IFormDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = IFormFold(
            dialog, "Settings",
            ("Keep Parameterization", "Extraction Method", "Extract Tolerance"),
            occurrence=1)
        self.keep_parameterization = IFormCheck(dialog, "Keep Parameterization")
        self.extraction_method = IFormChoice(
            dialog, "Extraction Method", I_FORM_EXTRACTION_METHODS,
            y_span=200)
        self.extract_tolerance = IFormValue(dialog, "Extract Tolerance")

    def expand(self) -> None:
        try:
            self.fold.expand()
        except LookupError:
            self.dialog.scroll_to_bottom()
            self.fold.expand()

    def collapse(self) -> None:
        try:
            self.fold.collapse()
        except LookupError:
            self.dialog.scroll_to_bottom()
            self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def values(self) -> dict:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {
            "keep_parameterization": safe(self.keep_parameterization.checked),
            "extraction_method": safe(self.extraction_method.mode),
            "extract_tolerance": safe(self.extract_tolerance.value),
        }


class IFormMicroposition:
    """The ``Microposition`` group: Rate and Step Value."""

    def __init__(self, dialog: "IFormDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = IFormFold(dialog, "Microposition", ("Rate", "Step Value"))
        self.rate = IFormRate(dialog)
        self.step_value = IFormValue(dialog, "Step Value")

    def expand(self) -> None:
        try:
            self.fold.expand()
        except LookupError:
            self.dialog.scroll_to_bottom()
            self.fold.expand()

    def collapse(self) -> None:
        try:
            self.fold.collapse()
        except LookupError:
            self.dialog.scroll_to_bottom()
            self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def values(self) -> dict:
        try:
            rate = self.rate.value()
        except LookupError:
            rate = None
        try:
            step = self.step_value.value()
        except LookupError:
            step = None
        return {"rate": rate, "step_value": step}


class IFormFooter(TrimFooter):
    """Footer: OK, Apply, Cancel."""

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


class IFormDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and the Undo / Help / Close icons."""

    def open_menu(self) -> IFormMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 11, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in I_FORM_GEAR_ITEMS}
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
            raise LookupError("I-Form Dialog Options menu did not open")
        return IFormMenu(self.dialog, window.rect.y, popup, point)

    def undo(self) -> None:
        """Click the title-bar Undo (circular arrow) button."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 268, window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def help_icon(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 292, window.rect.y + 12)
        self.op.wait(1.0)

    def close(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 309, window.rect.y + 12)
        self.op.wait(0.8)


class IFormDialog:
    """The whole NX I-Form dialog and its group objects."""

    TITLE = "I-Form"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = IFormFace(self)
        self.iso_curve = IFormIsoCurve(self)
        self.shape = IFormShapeControl(self)
        self.surface_shape = IFormRadioGroup(
            self, I_FORM_SURFACE_SHAPES, top="Surface Shape Control",
            bottom="Boundary Constraint")
        self.boundary = IFormBoundary(self)
        self.settings = IFormSettings(self)
        self.microposition = IFormMicroposition(self)
        self.hud = self.face.hud
        self.footer = IFormFooter(self)
        self.dialog_options = IFormDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0) -> "IFormDialog":
        """Return the open I-Form dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            main = op.focus()
            try:
                op.invoke_search_command("I-Form")
            except Exception:
                pass
            deadline = time.time() + 4.0
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                op.wait(0.3)
            if existing is None:
                # Ribbon fallback: Surface tab -> Edit group -> I-Form.
                op.click(main.rect.x + 250, main.rect.y + 55)
                op.wait(0.9)
                op.click(main.rect.x + 1071, main.rect.y + 125)
                deadline = time.time() + max(timeout, 10.0)
                while time.time() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    op.wait(0.4)
            if existing is None:
                raise RuntimeError("I-Form dialog did not appear")
        existing.focus()
        # NX hides and re-creates the docked window while the command
        # initialises; wait until the dialog content is actually readable.
        dialog = cls(op, existing)
        deadline = time.time() + max(timeout, 10.0)
        while time.time() < deadline:
            try:
                if len(dialog.read_lines()) >= 3:
                    break
            except LookupError:
                pass
            op.wait(0.4)
        return dialog

    def exists(self) -> bool:
        try:
            self.refresh()
        except LookupError:
            return False
        return True

    def refresh(self) -> None:
        deadline = time.time() + 8.0
        while True:
            try:
                self.window = self.op.find_window(self.TITLE, exact=True,
                                                  timeout=2.0)
                return
            except LookupError:
                if time.time() >= deadline:
                    raise
                self.op.wait(0.3)
                continue

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            try:
                self.refresh()
                lines = self.op.ocr(window=self.window)
            except LookupError:
                lines = []
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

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
            if matches or lines is not None or attempt == 2:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("I-Form label %r not found" % needle)
        return matches[index]

    def values(self) -> dict:
        """Read every group's current state (scrolling is left to the caller)."""
        return {
            "face": {"count": self.face.count(),
                     "tab": self.face.tab()},
            "iso_curve": self.iso_curve.values(),
            "shape": self.shape.values(),
            "surface_shape": self.surface_shape.selected(),
            "boundary": self.boundary.constraints(),
            "settings": self.settings.values(),
            "microposition": self.microposition.values(),
        }

    # ------------------------------------------------------------- scrolling
    def scroll_to_top(self, notches: int = 30) -> None:
        """Scroll the docked panel to its first row."""
        self.window.focus()
        rect = self.window.rect
        self.op.scroll(notches, at=(rect.x + 160, rect.y + 260))
        self.op.wait(0.5)
        self.refresh()

    def scroll_to_bottom(self, notches: int = 30) -> None:
        """Scroll the docked panel to its last row."""
        self.window.focus()
        rect = self.window.rect
        self.op.scroll(-notches, at=(rect.x + 160, rect.y + 260))
        self.op.wait(0.5)
        self.refresh()
