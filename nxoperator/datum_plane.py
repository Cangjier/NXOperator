"""Objects for the NX 2606 **Datum Plane** dialog.

The command is reached from Home > Construction > Datum Plane or the
Ctrl+Space command search, and opens a 322 px wide docked window titled
``Datum Plane``.  Every control is wrapped as an object; automation is real
UI input (OCR + pointer + keyboard) and never uses an NX SDK::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    plane = op.open_datum_plane()
    plane.type.set("At Distance")
    plane.rows.planar.select_at(900, 500)   # Select Planar Object
    plane.offset.set_distance(20)           # Distance + Number of Planes
    plane.offset.number_of_planes.set(2)
    plane.plane_orientation.reverse_direction.click()
    plane.settings.set_associative(True)
    plane.footer.apply()

* **Type** - Inferred, At Distance, At Angle, Bisector, Curves and Points,
  Two Lines, Tangent, Through Object, Point and Direction, On Curve,
  YC-ZC Plane, XC-ZC Plane, XC-YC Plane, View Plane, By Coefficients, plus
  the Show Shortcuts toggle that replaces the Type row with shortcut icons.
* **Objects to Define Plane** - the ``Select Object (n)`` /
  ``Select Planar Object (n)`` / ``Select Linear Object (n)`` /
  ``Select Curve (n)`` rows (``plane.rows.*``); the Point dialog row
  (``plane.point``) and the Vector dialog row (``plane.vector``).
* **Subtypes** - the Curves and Points subtype (Curves and Points, One
  Point, Two Points, Three Points, Point and Curve/Axis, Point and
  Plane/Face) and the Tangent subtype (Tangent, One Face, Through Point,
  Through Line, Two Faces, Angle to Plane).
* **At Angle** - Through Axis, Angle Option (Value, Perpendicular,
  Parallel) and the Angle value.
* **On Curve** - Location (Arc Length, % Arc Length, Through Point), the
  Arc Length value, Direction (Normal to Path, Tangent to Path, Binormal
  to Path, Relative to Object, Normal to Vector, Parallel to Vector,
  Through Axis) and Reverse Direction.
* **By Coefficients** - aX+bY+cZ=d with the a/b/c/d fields.
* **Reference / Offset / Settings** - WCS / Absolute reference radios,
  the Offset section (checkbox for the optional offset, Distance, Number
  of Planes) and Associative.
* **Footer** - OK / Apply / Cancel; title bar - gear menu, Help, Close.

See ``docs/nx-datum-plane-dialog.md``.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .datum_axis import (
    DatumAxisLocationChoice,
    DatumAxisPointRow,
    DatumAxisSelection,
    DatumAxisVectorRow,
)
from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "DATUM_PLANE_TITLE",
    "DATUM_PLANE_TYPES",
    "DATUM_PLANE_MENU",
    "DATUM_PLANE_CURVES_SUBTYPES",
    "DATUM_PLANE_TANGENT_SUBTYPES",
    "DATUM_PLANE_ANGLE_OPTIONS",
    "DATUM_PLANE_ON_CURVE_DIRECTIONS",
    "DATUM_PLANE_REFERENCES",
    "DatumPlaneDialog",
    "DatumPlaneDialogOptions",
    "DatumPlaneType",
    "DatumPlaneMenu",
    "DatumPlaneRows",
    "DatumPlaneSubtype",
    "DatumPlaneReference",
    "DatumPlaneOffset",
    "DatumPlanePlaneOrientation",
    "DatumPlaneSettings",
    "DatumPlaneOnCurve",
    "DatumPlaneCoefficients",
    "DatumPlaneFooter",
    "DatumPlaneCheck",
    "DatumPlaneValue",
    "DatumPlaneChoice",
    "DatumPlaneLocationChoice",
    "DatumPlanePointRow",
    "DatumPlaneVectorRow",
]

DATUM_PLANE_TITLE = "Datum Plane"

#: The Type dropdown of the NX 2606 Datum Plane dialog, in menu order.
DATUM_PLANE_TYPES = (
    "Inferred",
    "At Distance",
    "At Angle",
    "Bisector",
    "Curves and Points",
    "Two Lines",
    "Tangent",
    "Through Object",
    "Point and Direction",
    "On Curve",
    "YC-ZC Plane",
    "XC-ZC Plane",
    "XC-YC Plane",
    "View Plane",
    "By Coefficients",
)

#: The Type menu's last row toggles the shortcut icons.
DATUM_PLANE_MENU = DATUM_PLANE_TYPES + ("Show Shortcuts",)

#: Curves and Points -> Subtype dropdown.
DATUM_PLANE_CURVES_SUBTYPES = (
    "Curves and Points",
    "One Point",
    "Two Points",
    "Three Points",
    "Point and Curve/Axis",
    "Point and Plane/Face",
)

#: Tangent -> Subtype dropdown.
DATUM_PLANE_TANGENT_SUBTYPES = (
    "Tangent",
    "One Face",
    "Through Point",
    "Through Line",
    "Two Faces",
    "Angle to Plane",
)

#: At Angle -> Angle Option dropdown.
DATUM_PLANE_ANGLE_OPTIONS = ("Value", "Perpendicular", "Parallel")

#: On Curve -> Orientation on Curve -> Direction dropdown.
DATUM_PLANE_ON_CURVE_DIRECTIONS = (
    "Normal to Path",
    "Tangent to Path",
    "Binormal to Path",
    "Relative to Object",
    "Normal to Vector",
    "Parallel to Vector",
    "Through Axis",
)

#: The WCS / Absolute reference radios of YC-ZC, XC-ZC, XC-YC and
#: By Coefficients.
DATUM_PLANE_REFERENCES = ("WCS", "Absolute")

#: Section headers that can wrap the controls addressed below.  A section
#: keeps its expanded/collapsed state across Type changes, so every control
#: that lives in a section retries after expanding its header.
_PLANE_SECTIONS = (
    "Objects to Define Plane",
    "Planar Reference",
    "First Plane",
    "Second Plane",
    "Through Axis",
    "First Line",
    "Second Line",
    "Curve",
    "Reference Geometry",
    "Through Object",
    "Through Point",
    "Normal Direction",
    "Curves and Points Subtype",
    "Tangent Subtype",
    "Angle",
    "Location on Curve",
    "Orientation on Curve",
    "Offset and Reference",
    "Coefficients (aX+bY+cZ=d)",
)


def _compact(text: str) -> str:
    """Letters/digits only, lower case: tolerant of OCR icons and dashes."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _type_name(text: str) -> str | None:
    """Map one OCR line from the Type menu to a canonical Type name."""
    key = _compact(text)
    if not key:
        return None
    for name in DATUM_PLANE_TYPES:
        want = _compact(name)
        if key == want or key.endswith(want):
            return name
    if "showshortcuts" in key:
        return "Show Shortcuts"
    if "hideshortcuts" in key:
        return "Hide Shortcuts"
    return None


def _type_index(text: str) -> int | None:
    name = _type_name(text)
    if name is None:
        return None
    if name in DATUM_PLANE_TYPES:
        return DATUM_PLANE_TYPES.index(name)
    return len(DATUM_PLANE_TYPES)


class DatumPlaneMenu(TrimMenu):
    """A popup menu opened from the Datum Plane dialog."""

    def choose_type(self, name: str, *, op: "NXOperator") -> None:
        """Choose a Type row, falling back to a fitted row position.

        OCR sometimes drops a middle row from the popup.  The rows are evenly
        spaced, so a missing row can be located from the rows that were
        recognised.
        """
        match = _canonical(name, DATUM_PLANE_TYPES)
        if match is not None:
            try:
                self.choose(match)
                return
            except LookupError:
                pass
        wanted = match if match is not None else name
        known: list[tuple[int, "OcrLine"]] = []
        for line in self._lines:
            index = _type_index(line.text)
            if index is not None:
                known.append((index, line))
        if not known:
            raise LookupError("Datum Plane Type menu rows were not readable")
        target_index = _type_index(wanted)
        if target_index is None:
            raise ValueError("unknown Datum Plane type: %r" % name)
        known.sort(key=lambda item: item[0])
        target = next((line for index, line in known if index == target_index), None)
        if target is None:
            if len(known) == 1:
                y = known[0][1].y + (target_index - known[0][0]) * 21.4
            else:
                (i0, l0), (i1, l1) = known[0], known[-1]
                y = l0.y + (target_index - i0) * ((l1.y - l0.y) / (i1 - i0))
            x = known[0][1].x + 40
            op.click(x, int(round(y)))
        else:
            op.click(*target.center)
        op.move(900, 950)
        op.wait(0.5)
        self._open = False


class DatumPlaneType(_TrimPart):
    """The top Type dropdown of the Datum Plane dialog."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 62
                   and _type_name(item.text) in DATUM_PLANE_TYPES]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def shortcuts_shown(self, *, lines: Sequence["OcrLine"] | None = None) -> bool:
        """Whether the shortcut icon row replaces the Type row."""
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        self._close_menu()
        return toggle == "hide"

    def value(self) -> str | None:
        line = self._type_line()
        if line is None:
            return None
        name = _type_name(line.text)
        return name if name in DATUM_PLANE_TYPES else line.text.strip()

    mode = value

    def open_menu(self) -> DatumPlaneMenu:
        line = self._type_line()
        rect = self.window.rect
        row_y = rect.y + 42 if line is None else min(line.y, rect.y + 42)
        point = (rect.x + rect.width - 25, row_y + 8)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if rect.x - 45 <= item.x <= rect.x + rect.width + 5
                 and row_y - 4 <= item.y <= row_y + 400
                 and (_type_name(item.text) is not None)]
        if not popup:
            raise LookupError("Datum Plane Type menu did not open")
        return DatumPlaneMenu(self.dialog, row_y, popup, point)

    def _shortcut_toggle(self, menu: DatumPlaneMenu) -> str | None:
        texts = [_compact(line.text) for line in menu._lines]
        if any("hideshortcuts" in text for text in texts):
            return "hide"
        if any("showshortcuts" in text for text in texts):
            return "show"
        return None

    def _close_menu(self) -> None:
        rect = self.window.rect
        self.op.click(rect.x + 110, rect.y + 12)
        self.op.wait(0.4)

    def set(self, name: str) -> str:
        match = _canonical(str(name), DATUM_PLANE_TYPES)
        if match is None:
            raise ValueError("unknown Datum Plane type: %r" % name)
        if self.value() == match:
            return match
        for _attempt in range(4):
            menu = self.open_menu()
            toggle = self._shortcut_toggle(menu)
            if toggle == "hide":
                # Shortcuts replace the Type row.  Restore the Type row first.
                menu.choose("Hide Shortcuts")
                self.op.wait(0.7)
                self.dialog.refresh()
                continue
            menu.choose_type(match, op=self.op)
            self.op.wait(1.0)
            self.dialog.refresh()
            if self.value() == match:
                return match
            self._close_menu()
        raise RuntimeError("could not set Datum Plane type %r" % match)

    set_type = set
    set_mode = set
    choose = set

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        if toggle is None:
            raise LookupError("Datum Plane shortcut toggle row not found")
        item = "Hide Shortcuts" if toggle == "hide" else "Show Shortcuts"
        menu.choose(item)
        self.op.wait(0.7)
        self.dialog.refresh()

    def show_shortcuts(self) -> None:
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        if toggle == "show":
            menu.choose("Show Shortcuts")
            self.op.wait(0.7)
            self.dialog.refresh()
        else:
            self._close_menu()

    def hide_shortcuts(self) -> None:
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        if toggle == "hide":
            menu.choose("Hide Shortcuts")
            self.op.wait(0.7)
            self.dialog.refresh()
        else:
            self._close_menu()


class DatumPlaneCheck(TrimCheck):
    """A checkbox of the Datum Plane dialog.

    The dialog's checkbox glyph is ~11 px left of the label, not 14 px: the
    label OCR starts closer to the box here.  Clicking the box border (14 px)
    is a miss, so the box centre is used.
    """

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        if any(ch in line.text for ch in "☑✓√●]"):
            return line.x + 7, self._row_y(line)
        rect = self.window.rect
        x = max(rect.x + 5, min(line.x - 11, rect.x + rect.width - 5))
        return x, line.y + max(4, line.height // 2) - 2

    def line(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> "OcrLine":
        """The checkbox label, with a positional fallback when OCR drops it.

        NX sometimes omits the second ``Offset`` row (the checkbox) or the
        ``Associative`` row from OCR.  Both sit a fixed distance below their
        section header, so the header position reconstructs the row.
        """
        try:
            return super().line(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        all_lines = self.lines()
        headers = [item for item in all_lines
                   if _compact(item.text) == _compact(self.label)]
        if self.label == "Offset" and self.occurrence == 1:
            headers = [item for item in all_lines
                       if _compact(item.text) == "offset"]
        elif self.label == "Associative":
            headers = [item for item in all_lines
                       if _compact(item.text) == "settings"]
        if not headers:
            raise LookupError("Datum Plane label %r not found" % self.label)
        header = sorted(headers, key=lambda item: (item.y, item.x))[0]
        from .operator import OcrLine
        return OcrLine(text=self.label, x=header.x + (3 if self.label != "Offset"
                                                      else 4),
                       y=header.y + 29,
                       width=42 if self.label == "Offset" else 70,
                       height=16)

    def checked(self) -> bool:
        """Read the check mark by its teal pixels, not the label text.

        NX 2606 draws the check / radio marker in a dark teal
        (about ``rgb(0, 121, 147)``); the unselected outline is gray, where
        the red and green channels are almost equal.  The scan excludes the
        label glyphs to the right.
        """
        line = self.line()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return super().checked()
        rect = self.window.rect
        # Scan the box interior only: the unchecked box is filled with a
        # light teal and its border is dark, so both would fool a wider
        # scan.  The check mark itself is dark teal inside the interior.
        x0 = max(rect.x + 4, line.x - 13)
        x1 = min(rect.x + rect.width - 1, line.x - 5)
        y0 = max(rect.y, line.y + 3)
        # Stop above the bottom border (which is also dark teal); the check
        # mark sits in the upper half of the box interior.
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 5)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                if (r < 150 and r + 25 < g and r + 25 < b
                        and g > 70 and b > 85):
                    hits += 1
        return hits >= 6


class DatumPlaneSelection(DatumAxisSelection):
    """A selection row of the Datum Plane dialog, expanding its section."""

    def __init__(self, dialog: "DatumPlaneDialog", label: str,
                 occurrence: int = 0,
                 sections: Sequence[str] = ()) -> None:
        super().__init__(dialog, label, occurrence)
        self.sections = tuple(sections)

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        try:
            return super().row(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        for section in self.sections:
            self.dialog.expand_section(section, content=self.label)
            try:
                return super().row()
            except LookupError:
                continue
        raise LookupError("Datum Plane row %r not found" % self.label)


class DatumPlanePointRow(DatumAxisPointRow):
    """``Specify Point`` of Point and Direction (Through Point section)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        try:
            return super().line(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        for section in ("Through Point", "Reference Geometry"):
            self.dialog.expand_section(section, content=self.label)
            try:
                return super().line()
            except LookupError:
                continue
        raise LookupError("Datum Plane %r row not found" % self.label)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        """Activate the row and add a viewport point/vertex to its set."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        return super().line()


class DatumPlaneVectorRow(DatumAxisVectorRow):
    """``Specify Vector`` of Point and Direction (Normal Direction)."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        try:
            return super().row(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        self.dialog.expand_section("Normal Direction", content="Specify Vector")
        return super().row()


class DatumPlaneValue(TrimValue):
    """A numeric field that retries after expanding its section."""

    def __init__(self, dialog: "DatumPlaneDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False,
                 sections: Sequence[str] = (),
                 content: str | None = None) -> None:
        super().__init__(dialog, label, occurrence=occurrence,
                         contains=contains)
        self.sections = tuple(sections)
        self.content = content or label

    def line(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> "OcrLine":
        try:
            return super().line(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        for section in self.sections:
            self.dialog.expand_section(section, content=self.content)
            try:
                return super().line()
            except LookupError:
                continue
        raise LookupError("Datum Plane label %r not found" % self.label)

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        for section in self.sections:
            self.dialog.expand_section(section, content=self.content)
        # The generic TrimValue setter sends the Delete key to clear the
        # field.  If the click missed the edit box, NX turns that Delete into
        # the Delete command (Class Selection).  Home + Shift+End selects the
        # field text instead, without touching command shortcuts.
        lines = self.lines()
        line = self.find(self.label, index=self.occurrence,
                         contains=self.contains, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.15)
        for key in ("home", "shift+end"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(settle)


class DatumPlaneOffsetValue(DatumPlaneValue):
    """Distance field that turns the Offset checkbox on when needed."""

    def __init__(self, dialog: "DatumPlaneDialog", label: str, *,
                 occurrence: int = 0,
                 sections: Sequence[str] = ()) -> None:
        super().__init__(dialog, label, occurrence=occurrence,
                         sections=sections)
        self.offset: "DatumPlaneOffset | None" = None

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        if self.offset is not None:
            self.offset.expand()
            if self.offset.has_checkbox() and not self.offset.enabled():
                self.offset.checkbox.set_checked(True)
                self.op.wait(0.5)
        super().set(value, settle=settle)


class DatumPlaneChoice(TrimChoice):
    """A dropdown that retries after expanding its section."""

    def __init__(self, dialog: "DatumPlaneDialog", label: str,
                 values: Sequence[str] | None = None, *,
                 occurrence: int = 0, y_span: int = 200,
                 x_frac: float = 0.40,
                 sections: Sequence[str] = ()) -> None:
        super().__init__(dialog, label, values, occurrence=occurrence,
                         y_span=y_span, x_frac=x_frac)
        self.sections = tuple(sections)

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        try:
            return super().label_line(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        for section in self.sections:
            self.dialog.expand_section(section, content=self.label)
            try:
                return super().label_line()
            except LookupError:
                continue
        raise LookupError("Datum Plane label %r not found" % self.label)

    def set(self, mode: str) -> None:
        for section in self.sections:
            self.dialog.expand_section(section, content=self.label)
        super().set(mode)

    set_mode = set
    choose = set


class DatumPlaneLocationChoice(DatumAxisLocationChoice):
    """On Curve Location dropdown, retrying after expanding its section."""

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        try:
            return super().label_line(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        self.dialog.expand_section("Location on Curve", content="Location")
        return super().label_line()

    def set_mode(self, mode: str) -> None:
        self.dialog.expand_section("Location on Curve", content="Location")
        super().set_mode(mode)

    set = set_mode


class DatumPlaneRows(_TrimPart):
    """Every Type-specific selection row, addressed by label + occurrence."""

    def __init__(self, dialog: "DatumPlaneDialog") -> None:
        super().__init__(dialog)
        # Inferred, Through Object, Tangent, Curves and Points
        self.object = DatumPlaneSelection(
            dialog, "Select Object", 0,
            ("Objects to Define Plane", "Reference Geometry", "Through Object",
             "Curve"))
        # At Distance, At Angle, Bisector (two rows)
        self.planar = DatumPlaneSelection(
            dialog, "Select Planar Object", 0,
            ("Planar Reference", "First Plane", "Reference Geometry"))
        self.planar2 = DatumPlaneSelection(
            dialog, "Select Planar Object", 1,
            ("First Plane", "Second Plane", "Planar Reference",
             "Reference Geometry"))
        # At Angle (Through Axis), Two Lines (two rows)
        self.linear = DatumPlaneSelection(
            dialog, "Select Linear Object", 0,
            ("Through Axis", "First Line", "Reference Geometry"))
        self.linear2 = DatumPlaneSelection(
            dialog, "Select Linear Object", 1,
            ("First Line", "Second Line", "Reference Geometry"))
        # On Curve
        self.curve = DatumPlaneSelection(dialog, "Select Curve", 0, ("Curve",))
        # Tangent subtype rows
        self.face = DatumPlaneSelection(
            dialog, "Select Face", 0, ("Reference Geometry",))
        self.face2 = DatumPlaneSelection(
            dialog, "Select Face", 1, ("Reference Geometry",))
        self.tangent_face = DatumPlaneSelection(
            dialog, "Select Tangent Face", 0, ("Reference Geometry",))
        self.tangent_face2 = self.face2
        # Curves and Points / Tangent subtypes that pick a curve or a plane
        self.curve_object = DatumPlaneSelection(
            dialog, "Select Curve Object", 0, ("Reference Geometry",))

    @property
    def planar_reference(self) -> DatumPlaneSelection:
        return self.planar

    @property
    def linear_object(self) -> DatumPlaneSelection:
        return self.linear

    def all(self) -> tuple[DatumPlaneSelection, ...]:
        return (self.object, self.planar, self.planar2,
                self.linear, self.linear2, self.curve, self.face,
                self.face2, self.tangent_face, self.curve_object)


class DatumPlaneSubtype(TrimChoice):
    """The ``Subtype`` dropdown of Curves and Points / Tangent.

    The option list depends on the Type, so the allowed values are resolved
    from ``dialog.type.value()`` at call time.
    """

    def __init__(self, dialog: "DatumPlaneDialog") -> None:
        super().__init__(dialog, "Subtype", values=None, occurrence=0,
                         y_span=190)

    def allowed(self) -> tuple[str, ...]:
        kind = self.dialog.type.value()
        if kind == "Curves and Points":
            return DATUM_PLANE_CURVES_SUBTYPES
        if kind == "Tangent":
            return DATUM_PLANE_TANGENT_SUBTYPES
        raise LookupError("Subtype is not offered for Type %r" % kind)

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        try:
            return super().label_line(lines=lines)
        except LookupError:
            if lines is not None:
                raise
        for section in ("Curves and Points Subtype", "Tangent Subtype"):
            self.dialog.expand_section(section, content="Subtype")
            try:
                return super().label_line()
            except LookupError:
                continue
        raise LookupError("Subtype row not found")

    def set_mode(self, mode: str) -> None:
        for section in ("Curves and Points Subtype", "Tangent Subtype"):
            self.dialog.expand_section(section, content="Subtype")
        name = str(mode).strip()
        canonical = _canonical(name, self.allowed())
        if canonical is None:
            raise ValueError("unknown %s subtype: %r"
                             % (self.dialog.type.value(), mode))
        self.open_menu().choose(canonical)
        self.op.wait(0.6)
        self.dialog.refresh()

    set = set_mode
    choose = set_mode


class DatumPlaneReference(_TrimPart):
    """The WCS / Absolute radios of the reference-plane types."""

    def line(self, name: str, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        canonical = _canonical(str(name), DATUM_PLANE_REFERENCES)
        if canonical is None:
            raise ValueError("unknown Datum Plane reference: %r" % name)
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _canonical(item.text, DATUM_PLANE_REFERENCES) == canonical]
        if not matches and lines is None:
            for section in ("Offset and Reference", "Coefficients"):
                self.dialog.expand_section(section, content="WCS")
                source = self.lines()
                matches = [item for item in source
                           if _canonical(item.text,
                                         DATUM_PLANE_REFERENCES) == canonical]
                if matches:
                    break
        if not matches:
            raise LookupError("Datum Plane reference %r not found" % name)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def exists(self) -> bool:
        try:
            self.line("WCS")
            return True
        except Exception:
            return False

    def set(self, name: str) -> str:
        canonical = _canonical(str(name), DATUM_PLANE_REFERENCES)
        if canonical is None:
            raise ValueError("unknown Datum Plane reference: %r" % name)
        line = self.line(canonical)
        self.window.focus()
        # The radio marker sits left of the text; clicking the text centre
        # only focuses the label in NX 2606.
        self.op.click(line.x - 9, line.y + line.height // 2)
        self.op.wait(0.6)
        return canonical

    set_mode = set
    choose = set

    def selected(self) -> str | None:
        """Read the selected radio by its teal dot.

        NX draws the selected radio marker as a dark teal disc; the text
        alone does not carry the state.  The marker sits ~9 px left of the
        label.  When the pixels cannot be read the method returns ``None``.
        """
        lines = self.lines()
        if not any(_canonical(item.text, DATUM_PLANE_REFERENCES) is not None
                   for item in lines):
            for section in ("Offset and Reference", "Coefficients"):
                self.dialog.expand_section(section, content="WCS")
                lines = self.lines()
                if any(_canonical(item.text,
                                  DATUM_PLANE_REFERENCES) is not None
                       for item in lines):
                    break
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return None
        for name in DATUM_PLANE_REFERENCES:
            try:
                line = self.line(name, lines=lines)
            except LookupError:
                continue
            left = max(0, line.x - 16 - shot.rect.x)
            right = max(left + 1, line.x - 2 - shot.rect.x)
            top = max(0, line.y - 1 - shot.rect.y)
            bottom = min(shot.height, line.y + line.height + 1 - shot.rect.y)
            teal = 0
            for yy in range(top, bottom):
                for xx in range(left, right):
                    r, g, b = shot.pixel(xx, yy)
                    if (r < 160 and r + 25 < g and r + 25 < b
                            and g > 70 and b > 85):
                        teal += 1
            if teal >= 6:
                return name
        return None

    mode = selected


class DatumPlaneOffset(_TrimPart):
    """The ``Offset`` section: optional checkbox, Distance, Number of Planes."""

    HEADER = "Offset"

    def __init__(self, dialog: "DatumPlaneDialog") -> None:
        super().__init__(dialog)
        self.distance = DatumPlaneOffsetValue(
            dialog, "Distance", sections=("Offset", "Offset and Reference"))
        self.number_of_planes = DatumPlaneValue(
            dialog, "Number of Planes", sections=("Offset",))
        self.checkbox = DatumPlaneCheck(dialog, "Offset", occurrence=1)
        self.distance.offset = self

    def _headers(self, lines: Sequence["OcrLine"] | None = None
                 ) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        found = [item for item in source
                 if _compact(item.text) == "offset"]
        found.sort(key=lambda item: (item.y, item.x))
        return found

    def expanded(self, lines: Sequence["OcrLine"] | None = None) -> bool:
        source = self.lines() if lines is None else list(lines)
        if any(_compact(item.text) in ("distance", "numberofplanes")
               for item in source):
            return True
        return len(self._headers(source)) >= 2

    def expand(self) -> None:
        if self.expanded():
            return
        headers = self._headers()
        if not headers:
            self.dialog.expand_section("Offset and Reference",
                                       content="Distance")
            return
        self.window.focus()
        self.op.click(*headers[0].center)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if not self.expanded():
            return
        headers = self._headers()
        if not headers:
            return
        self.window.focus()
        self.op.click(*headers[0].center)
        self.op.wait(0.6)

    def supported(self) -> bool:
        """Whether this Type offers the Offset section at all."""
        return bool(self._headers())

    def has_checkbox(self) -> bool:
        return len(self._headers()) >= 2

    def enabled(self) -> bool:
        """Whether an offset distance is active (and visible)."""
        self.expand()
        return any(_compact(item.text) == "distance"
                   for item in self.lines())

    def set_enabled(self, state: bool) -> None:
        state = bool(state)
        self.expand()
        if not self.has_checkbox():
            if state == self.enabled():
                return
            raise LookupError("this Datum Plane Type has no Offset checkbox")
        if self.enabled() != state:
            self.checkbox.set_checked(state)
            self.op.wait(0.5)

    def set_distance(self, value: float | int | str) -> None:
        self.expand()
        if self.has_checkbox() and not self.enabled():
            self.checkbox.set_checked(True)
            self.op.wait(0.4)
        self.distance.set(value)
        self.op.wait(0.3)

    def set_planes(self, count: int | str) -> None:
        self.expand()
        if self.has_checkbox() and not self.enabled():
            self.checkbox.set_checked(True)
            self.op.wait(0.4)
        self.number_of_planes.set(count)
        self.op.wait(0.3)


class DatumPlanePlaneOrientation(_TrimPart):
    """The ``Plane Orientation`` section (Reverse Direction)."""

    HEADER = "Plane Orientation"

    def __init__(self, dialog: "DatumPlaneDialog") -> None:
        super().__init__(dialog)
        self.reverse_direction = TrimRowButton(dialog, "Reverse Direction")

    def expanded(self, lines: Sequence["OcrLine"] | None = None) -> bool:
        source = self.lines() if lines is None else list(lines)
        return any(_compact(item.text) == "reversedirection"
                   for item in source)

    def expand(self) -> None:
        if self.expanded():
            return
        header = self.find(self.HEADER)
        self.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if not self.expanded():
            return
        header = self.find(self.HEADER)
        self.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.6)

    def reverse(self) -> None:
        self.reverse_direction.click()


class DatumPlaneSettings(_TrimPart):
    """The ``Settings`` section (Associative)."""

    HEADER = "Settings"

    def __init__(self, dialog: "DatumPlaneDialog") -> None:
        super().__init__(dialog)
        self.associative = DatumPlaneCheck(dialog, "Associative")

    def expanded(self, lines: Sequence["OcrLine"] | None = None) -> bool:
        source = self.lines() if lines is None else list(lines)
        return any(_compact(item.text) == "associative" for item in source)

    def expand(self) -> None:
        if self.expanded():
            return
        header = self.find(self.HEADER)
        self.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if not self.expanded():
            return
        header = self.find(self.HEADER)
        self.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.6)

    def associative_checked(self) -> bool | None:
        try:
            return self.associative.checked()
        except LookupError:
            return None

    def set_associative(self, checked: bool) -> None:
        self.expand()
        self.associative.set_checked(checked)
        self.op.wait(0.4)


class DatumPlaneOnCurve(_TrimPart):
    """The On Curve fields: Location, Arc Length, Direction, Reverse."""

    def __init__(self, dialog: "DatumPlaneDialog") -> None:
        super().__init__(dialog)
        self.location = DatumPlaneLocationChoice(
            dialog, "Location", ("Arc Length", "% Arc Length", "Through Point"),
            occurrence=0, y_span=160)
        self.arc_length = DatumPlaneValue(
            dialog, "Arc Length", occurrence=1,
            sections=("Location on Curve", "Orientation on Curve"))
        self.direction = DatumPlaneChoice(
            dialog, "Direction", DATUM_PLANE_ON_CURVE_DIRECTIONS,
            occurrence=0, y_span=280,
            sections=("Orientation on Curve",))
        self.reverse_direction = TrimRowButton(dialog, "Reverse Direction")

    def reverse(self) -> None:
        self.reverse_direction.click()


class DatumPlaneCoefficients(_TrimPart):
    """The By Coefficients fields aX + bY + cZ = d."""

    def __init__(self, dialog: "DatumPlaneDialog") -> None:
        super().__init__(dialog)
        # "WCS" is a stable row inside the Coefficients group; the single
        # letter labels a/b/c/d are too easily dropped by OCR.
        self.a = DatumPlaneValue(dialog, "a", sections=("Coefficients",),
                                 content="WCS")
        self.b = DatumPlaneValue(dialog, "b", sections=("Coefficients",),
                                 content="WCS")
        self.c = DatumPlaneValue(dialog, "c", sections=("Coefficients",),
                                 content="WCS")
        self.d = DatumPlaneValue(dialog, "d", sections=("Coefficients",),
                                 content="WCS")

    def set(self, a: float | int | str, b: float | int | str,
            c: float | int | str, d: float | int | str) -> None:
        self.a.set(a)
        self.b.set(b)
        self.c.set(c)
        self.d.set(d)


class DatumPlaneFooter(TrimFooter):
    """OK / Apply / Cancel of the Datum Plane dialog."""


class DatumPlaneDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Help and Close."""


class DatumPlaneDialog:
    """The whole NX 2606 Datum Plane dialog and its group objects."""

    TITLE = DATUM_PLANE_TITLE

    @staticmethod
    def _dialog_window() -> Window | None:
        # The Datum dropdown menu can share the title; the real docked
        # dialog is 322 px wide.
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == DATUM_PLANE_TITLE
                     and w.rect.width >= 250), None)

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else self._dialog_window()
        self.type = DatumPlaneType(self)
        self.rows = DatumPlaneRows(self)
        self.subtype = DatumPlaneSubtype(self)
        self.angle_option = DatumPlaneChoice(
            self, "Angle Option", DATUM_PLANE_ANGLE_OPTIONS,
            occurrence=0, y_span=150, sections=("Angle",))
        self.angle = DatumPlaneValue(
            self, "Angle", occurrence=1, sections=("Angle",),
            content="Angle Option")
        self.reference = DatumPlaneReference(self)
        self.coefficients = DatumPlaneCoefficients(self)
        self.on_curve = DatumPlaneOnCurve(self)
        self.offset = DatumPlaneOffset(self)
        self.distance = self.offset.distance
        self.number_of_planes = self.offset.number_of_planes
        self.plane_orientation = DatumPlanePlaneOrientation(self)
        self.settings = DatumPlaneSettings(self)
        self.point = DatumPlanePointRow(self, "Specify Point")
        self.point2 = DatumPlanePointRow(self, "Specify Point", 1)
        self.point3 = DatumPlanePointRow(self, "Specify Point", 2)
        self.points = (self.point, self.point2, self.point3)
        self.vector = DatumPlaneVectorRow(self)
        self.footer = DatumPlaneFooter(self)
        self.dialog_options = DatumPlaneDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "DatumPlaneDialog":
        """Return the open dialog, opening the Datum Plane command if needed."""
        window = cls._dialog_window()
        if window is None:
            op.focus()
            for _ in range(2):
                op.chord("esc")
                op.wait(0.25)
            # Ribbon entry first: Home > Construction > Datum Plane.  A
            # Ctrl+Space search opened while a previous command was active can
            # leave its popup above a dialog or type into the wrong edit box.
            # Click File then Escape first: the very first click after the
            # window is brought forward is sometimes consumed as activation
            # and the ribbon button would be ignored.
            try:
                op.click(60, 46)        # File tab (also primes activation)
                op.wait(0.5)
                op.chord("esc")
                op.wait(0.35)
                op.click(97, 46)        # Home tab
                op.wait(0.8)
                op.click(46, 80)        # Datum Plane button
            except Exception:
                pass
            deadline = time.time() + max(timeout, 6.0)
            while time.time() < deadline:
                window = cls._dialog_window()
                if window is not None:
                    break
                time.sleep(0.25)
        if window is None:
            # Command search fallback through the real popup rows.
            try:
                results = op.search("Datum Plane", timeout=6.0)
                target = next(
                    (row for row in results
                     if row.name.strip().lower() == "datum plane"
                     and row.y > 55), None)
                if target is not None:
                    op.click_search_result(target)
                    op.wait(1.2)
                else:
                    op.chord("esc")
                    op.wait(0.3)
            except Exception:
                pass
            if cls._dialog_window() is None:
                try:
                    op.invoke_search_command("Datum Plane")
                except Exception:
                    pass
            deadline = time.time() + max(timeout, 6.0)
            while time.time() < deadline:
                window = cls._dialog_window()
                if window is not None:
                    break
                time.sleep(0.25)
        window = cls._dialog_window()
        if window is None:
            raise RuntimeError("Datum Plane dialog did not appear")
        window.focus()
        op.wait(0.5)
        return cls(op, window)

    def exists(self) -> bool:
        return self._dialog_window() is not None

    def refresh(self) -> None:
        deadline = time.time() + 3.0
        while True:
            window = self._dialog_window()
            if window is not None:
                self.window = window
                return
            if time.time() >= deadline:
                raise LookupError("no window matched: title=%r" % self.TITLE)
            time.sleep(0.15)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Datum Plane label %r not found" % needle)
        return matches[index]

    def expand_section(self, header: str, *, content: str | None = None
                       ) -> bool:
        """Expand one collapsed section of the dialog.

        ``content`` names a row that proves the section is already open; when
        it is visible nothing is clicked.  Otherwise the header row is
        clicked once.  Returns whether the header was found.
        """
        lines = self.read_lines()
        if content is not None:
            wanted = _label_key(content)
            if any(_label_key(item.text) == wanted for item in lines):
                return True
        matches = [item for item in lines
                   if _label_key(header) in _label_key(item.text)]
        if not matches:
            return False
        line = sorted(matches, key=lambda item: (item.y, item.x))[0]
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)
        return True

    # --------------------------------------------------------------- actions
    def set_type(self, name: str) -> str:
        return self.type.set(name)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
