"""Objects for the NX 2606 **Point** dialog (Home > Datum/Point > Point).

``op.open_point()`` returns a :class:`PointDialog` that wraps the NX 2606
``Point`` command (Ctrl+Space command search ``Point`` -> Suggested Commands
``+ Point``) as objects.  Everything is real UI automation: OCR finds the
labels, pointer/keyboard performs the actions.  No NX SDK is imported.

The command first opens as a 322 x 24 px **title-bar HUD** at the top-right
of the 1832 x 1026 screen; double-clicking its title bar expands the full
dialog (322 x 448 px for Cursor Location).  The expanded dialog::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    point = op.open_point()              # opens & expands the Point dialog
    point.type.set("Cursor Location")    # 15 point methods
    point.output.reference.set("WCS")    # Absolute-Work Part / Displayed / WCS
    point.output.set(10, 20, 30)         # XC/YC/ZC numeric fields
    point.settings.associative.set_checked(True)
    point.footer.apply()                 # commit a Point feature (dialog stays)
    point.footer.ok()
    point.footer.cancel()

Observed dialog layout (NX 2606 English UI, 1832x1026 screen):

* **Title bar** - ``Point``, reset, help (``?``) and close (``X``); no gear
  menu.  Double-click the title toggles the collapsed HUD (24 px) and the
  expanded dialog.
* **Type** - the top dropdown lists 15 point methods: Inferred Point, Cursor
  Location, Existing Point, End Point, Control Point, Intersection Point,
  Arc/Ellipse/Sphere Center, Angle on Arc/Ellipse, Quadrant Point, Point on
  Curve/Edge, Point on Face, Between Two Points, Pole, Spline Defining Point,
  By Expression; the popup ends with ``Show Shortcuts``.
* **Point Location** - per-type picker rows:
  ``Cursor Location`` -> ``Specify Cursor Location``;
  Inferred/Existing/End/Control/Center/Quadrant/Pole/Spline Defining ->
  ``Select Object (n)``;
  Intersection Point -> ``Select Object (n)`` + ``Select Curve (n)``;
  Angle on Arc/Ellipse -> ``Select Object (n)`` + ``Angle`` (+ value menu);
  Point on Curve/Edge -> ``Select Curve (n)`` + ``Location Reference``
  (Start of Curve / Start Point) + ``Location`` (Arc Length / % Arc Length /
  % Parameter) + ``Curve Length``;
  Point on Face -> ``Select Object (n)`` + ``U Parameter`` + ``V Parameter``;
  Between Two Points -> ``Specify Point 1`` / ``Specify Point 2`` +
  ``% Location``;
  By Expression -> the ``Choose Expression`` table (``Create Expression``).
* **Output Coordinates** - ``Reference`` (Absolute - Work Part /
  Absolute - Displayed Part / WCS) and the X / Y / Z fields (XC / YC / ZC when
  Reference is WCS).  Their value menu lists Measure..., Formula...,
  f(x) Function..., Extended Text..., Reference, recent values and
  Make Constant.
* **Offset** - ``Offset Option``: None (default), Rectangular (Delta X /
  Delta Y / Delta Z), Cylindrical (Radius / Angle / Delta Z),
  Spherical (Radius / Angle 1 / Angle 2), Along Vector (Specify Vector /
  Distance).  The ``Specify Vector`` row is a viewport picker (status bar
  ``Select objects to infer vector``) with icon buttons on its right; its
  vector-dialog icon did not open a separate Vector window in this session.
  Numeric cells are edited with a single click, Home / Shift+End / Delete,
  the value and Tab (a double-click leaves the cell editor open).
* **Settings** - expandable ``Associative`` (default on).
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.  OK and Apply stay disabled
  while the required picker input is missing.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _first_number,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "POINT_TITLE",
    "POINT_ENTRY",
    "POINT_TYPES",
    "POINT_REFERENCES",
    "POINT_OFFSET_OPTIONS",
    "POINT_LOCATION_REFERENCES",
    "POINT_LOCATIONS",
    "POINT_VALUE_MENU",
    "POINT_FOOTER",
    "POINT_DEFAULT",
    "POINT_TYPE_PICKERS",
    "PointDialog",
    "PointType",
    "PointPicker",
    "CursorLocation",
    "PointSpecRow",
    "IntersectionPoint",
    "AngleOnArc",
    "PointOnCurve",
    "PointLocationChoice",
    "LocationParameter",
    "PointOnFace",
    "BetweenTwoPoints",
    "ByExpression",
    "PointOutput",
    "PointOffset",
    "PointOffsetField",
    "PointVectorRow",
    "PointVectorDialog",
    "PointSettings",
    "PointTitleBar",
]

#: Window title of the NX 2606 Point dialog.
POINT_TITLE = "Point"

#: Entry paths observed on NX 2606.
POINT_ENTRY = (
    "Ctrl+Space command search 'Point' -> Suggested Commands '+ Point'",
    "Home > Construction > Datum/Point drop-down > Point",
)

#: The Point dialog methods, in NX 2606 order.
POINT_TYPES = (
    "Inferred Point",
    "Cursor Location",
    "Existing Point",
    "End Point",
    "Control Point",
    "Intersection Point",
    "Arc/Ellipse/Sphere Center",
    "Angle on Arc/Ellipse",
    "Quadrant Point",
    "Point on Curve/Edge",
    "Point on Face",
    "Between Two Points",
    "Pole",
    "Spline Defining Point",
    "By Expression",
)

#: Output Coordinates Reference dropdown, in NX 2606 order.
POINT_REFERENCES = ("Absolute - Work Part", "Absolute - Displayed Part", "WCS")

#: Offset Option dropdown, in NX 2606 order.
POINT_OFFSET_OPTIONS = ("None", "Rectangular", "Cylindrical", "Spherical",
                        "Along Vector")

#: Location Reference dropdown of Point on Curve/Edge.
POINT_LOCATION_REFERENCES = ("Start of Curve", "Start Point")

#: Location dropdown of Point on Curve/Edge.
POINT_LOCATIONS = ("Arc Length", "% Arc Length", "% Parameter")

#: Numeric field value menu (X/Y/Z, Angle, % Location, Curve Length, ...).
POINT_VALUE_MENU = (
    "Measure...",
    "Formula...",
    "f(x) Function...",
    "Extended Text...",
    "Reference",
    "Make Constant",
)

#: Footer buttons.
POINT_FOOTER = ("OK", "Apply", "Cancel")

#: Observed defaults of a fresh Point command.
POINT_DEFAULT = {
    "type": "Inferred Point",
    "reference": "Absolute - Work Part",
    "offset_option": "None",
    "associative": True,
    "coordinates": (0.0, 0.0, 0.0),
}

#: Picker row label shown for each point type (primary / secondary rows).
POINT_TYPE_PICKERS = {
    "Inferred Point": ("Select Object",),
    "Cursor Location": ("Specify Cursor Location",),
    "Existing Point": ("Select Object",),
    "End Point": ("Select Object",),
    "Control Point": ("Select Object",),
    "Intersection Point": ("Select Object", "Select Curve"),
    "Arc/Ellipse/Sphere Center": ("Select Object",),
    "Angle on Arc/Ellipse": ("Select Object",),
    "Quadrant Point": ("Select Object",),
    "Point on Curve/Edge": ("Select Curve",),
    "Point on Face": ("Select Object",),
    "Between Two Points": ("Specify Point 1", "Specify Point 2"),
    "Pole": ("Select Object",),
    "Spline Defining Point": ("Select Object",),
    "By Expression": ("Create Expression",),
}


def _set_cell(op: "NXOperator", x: int, y: int, value: float | int | str,
              *, settle: float = 0.4) -> None:
    """Type a value into an NX numeric cell and commit with Tab.

    Verified on NX 2606: a single click enters the cell editor; Home /
    Shift+End / Delete clears it; typing and Tab commits the value.  A
    double-click leaves the editor open (Enter there is unreliable).
    """
    op.click(int(x), int(y))
    op.wait(0.25)
    for key in ("home", "shift+end", "delete"):
        op.chord(key)
        op.wait(0.05)
    op.type_text(str(value))
    op.wait(0.15)
    op.key("tab")
    op.wait(max(settle, 0.5))


class PointType(_TrimPart):
    """The top Point method dropdown (``Inferred Point`` ...)."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in POINT_TYPES}
        matches = [item for item in source if _label_key(item.text) in keys]
        if not matches:
            ordered = sorted(source, key=lambda item: (item.y, item.x))
            after_title = [item for item in ordered
                           if item.y > self.window.rect.y + 22]
            if not after_title:
                raise LookupError("Point method row not found")
            return after_title[0]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self) -> str | None:
        line = self._type_line()
        canonical = _canonical(line.text, POINT_TYPES)
        return canonical if canonical is not None else line.text.strip()

    def open_menu(self) -> TrimMenu:
        line = self._type_line()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in POINT_TYPES}
        known.add(_label_key("Show Shortcuts"))
        rect = self.window.rect
        popup = [item for item in full
                 if rect.x - 20 <= item.x <= rect.x + 330
                 and line.y - 4 <= item.y <= line.y + 420
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Point method menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set(self, name: str) -> str:
        canonical = _canonical(str(name), POINT_TYPES)
        if canonical is None:
            raise ValueError("unknown point method: %r" % name)
        if _label_key(self._type_line().text) == _label_key(canonical):
            return canonical
        menu = self.open_menu()
        # Popup rows carry icons whose OCR prefixes (e.g. "- Existing Point")
        # are stripped by _label_key, so match on that key rather than with
        # TrimMenu.choose's stricter _menu_key.
        target = next((line for line in menu._lines
                       if _label_key(line.text) == _label_key(canonical)), None)
        if target is None:
            menu.choose(canonical)
        else:
            self.op.click(*target.center)
            self.op.move(900, 950)
            self.op.wait(0.8)
        self.refresh()
        return canonical

    set_type = set

    def show_shortcuts(self) -> None:
        self.open_menu().choose("Show Shortcuts")
        self.op.wait(0.8)


class PointPicker(TrimSelection):
    """A ``Select Object (n)`` / ``Select Curve (n)`` picker row."""

    def __init__(self, dialog: "PointDialog", label: str) -> None:
        super().__init__(dialog, label)

    def select(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Click the picker row, then pick the object under (x, y)."""
        return self.select_at(x, y, settle=settle)


class CursorLocation(_TrimPart):
    """The ``Specify Cursor Location`` picker row (Cursor Location type)."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Cursor Location", contains=True, lines=lines)

    def activate(self) -> None:
        self.window.focus()
        self.op.click(*self.row().center)
        self.op.wait(0.6)

    def pick_at(self, x: int, y: int, *, settle: float = 1.0) -> dict:
        """Pick the cursor location at (x, y); returns the new coordinates."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 0.8))
        self.refresh()
        return self.dialog.output.value()


class PointSpecRow(_TrimPart):
    """A ``Specify Point 1`` / ``Specify Point 2`` row (Between Two Points)."""

    def __init__(self, dialog: "PointDialog", label: str) -> None:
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

    def activate(self) -> None:
        self.window.focus()
        self.op.click(*self.row().center)
        self.op.wait(0.6)

    def pick_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        """Activate the row and pick the point at (x, y) in the viewport."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 0.8))


class PointFieldValue(TrimValue):
    """A numeric field whose label may be OCR'd imperfectly (e.g. ``Y``)."""

    def __init__(self, dialog: "PointDialog", label: str, *, index: int = 0) -> None:
        super().__init__(dialog, label)
        self.index = index

    def _value_line(self, label: "OcrLine", *,
                    lines: Sequence["OcrLine"] | None = None,
                    numeric: bool = False) -> "OcrLine | None":
        # Use the numeric value to the right of the label on the same row.
        return super()._value_line(label, lines=lines, numeric=numeric)


def _pct_key(text: str) -> str:
    return re.sub(r"[^%0-9a-z]", "", str(text).lower())


class PointLocationChoice(TrimChoice):
    """The ``Location`` dropdown of Point on Curve/Edge.

    Its values are ``Arc Length``, ``% Arc Length`` and ``% Parameter``; NX
    renders the current value of the last two with a ``u=`` prefix and a
    double ``%`` in the menu (OCR ``%% Arc Length`` / ``U= % Parameter``).
    """

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        label = self.label_line(lines=source)
        candidates = [other for other in self._same_row(label, lines=source)
                      if other.x > label.x + 40]
        for candidate in candidates:
            k = _pct_key(candidate.text)
            for value in POINT_LOCATIONS:
                wanted = _pct_key(value)
                if k == wanted or k.endswith(wanted):
                    if value == "Arc Length" and k.startswith("%"):
                        continue
                    return candidate
        return super().value_line(lines=source)

    def mode(self) -> str | None:
        line = self.value_line()
        if line is None:
            return None
        k = _pct_key(line.text)
        for value in POINT_LOCATIONS:
            wanted = _pct_key(value)
            if k == wanted or k.endswith(wanted):
                if value == "Arc Length" and k.startswith("%"):
                    continue
                return value
        return line.text.strip()

    def set_mode(self, mode: str) -> str:
        name = str(mode).strip()
        wanted = _pct_key(name)
        menu = self.open_menu()
        target = None
        for line in sorted(menu._lines, key=lambda item: (item.y, item.x)):
            k = _pct_key(line.text)
            if k == wanted or k.endswith(wanted):
                if not name.startswith("%") and k.startswith("%"):
                    continue
                target = line
                break
        if target is None:
            menu.close()
            raise LookupError("Point location item %r not found" % mode)
        self.op.click(*target.center)
        self.op.move(900, 950)
        self.op.wait(0.8)
        self.refresh()
        return name

    set = set_mode


class LocationParameter(_TrimPart):
    """The numeric ``% Parameter`` field shown for the % Parameter location."""

    def _row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        label = self.find("Location", exact=True, lines=source)
        try:
            limit = self.find("Output Coordinates", lines=source).y
        except LookupError:
            limit = None
        rect = self.window.rect
        rows = [item for item in source
                if item.y > label.y + 8
                and (limit is None or item.y < limit)
                and item.center[0] > rect.x + rect.width * 0.45
                and _first_number(item.text) is not None
                and any(ch.isdigit() for ch in item.text)]
        rows.sort(key=lambda item: (item.y, item.x))
        if not rows:
            raise LookupError("Location parameter field not found")
        return rows[0]

    def value(self) -> float | None:
        try:
            return _first_number(self._row().text)
        except LookupError:
            return None

    def set(self, value: float | int | str, *, settle: float = 0.4) -> None:
        row = self._row()
        self.window.focus()
        _set_cell(self.op, int(row.center[0]), int(row.center[1]),
                  value, settle=settle)
        self.op.wait(0.3)


class PointOnCurve(_TrimPart):
    """The **Point on Curve/Edge** group: curve picker, location, length.

    The group shows ``Select Curve (n)``, ``Location Reference`` (Start of
    Curve / Start Point), ``Location`` (Arc Length / % Arc Length /
    % Parameter) and the ``Curve Length`` field.  Choosing % Parameter or
    % Arc Length adds a ``Reverse Direction`` row and a numeric % field.
    """

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.curve = PointPicker(dialog, "Select Curve")
        self.location_reference = TrimChoice(
            dialog, "Location Reference", POINT_LOCATION_REFERENCES)
        self.location = PointLocationChoice(dialog, "Location", POINT_LOCATIONS)
        self.curve_length = TrimValue(dialog, "Curve Length")
        self.parameter = LocationParameter(dialog)
        self.reverse = TrimRowButton(dialog, "Reverse Direction")

    def location_menu(self) -> TrimMenu:
        return self.location.open_menu()

    def location_reference_menu(self) -> TrimMenu:
        return self.location_reference.open_menu()


class PointOnFace(_TrimPart):
    """The **Point on Face** group: face picker and U/V parameters."""

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.face = PointPicker(dialog, "Select Object")
        self.u_parameter = TrimValue(dialog, "U Parameter")
        self.v_parameter = TrimValue(dialog, "V Parameter")


class BetweenPercent(_TrimPart):
    """The ``% Location`` numeric field of Between Two Points.

    The label is rendered as ``% Location`` and OCR sometimes reads it as
    ``ot %``, so the field is located structurally: the numeric line below
    the ``Location Between Points`` header.
    """

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        header = self.find("Location Between Points", lines=source)
        hits = [item for item in source
                if header.y < item.y < header.y + 60
                and _first_number(item.text) is not None
                and any(ch.isdigit() for ch in item.text)]
        hits.sort(key=lambda item: (item.y, item.x))
        if not hits:
            raise LookupError("Between Two Points percent field not found")
        return hits[0]

    def value(self) -> float | None:
        return _first_number(self.row().text)

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        row = self.row()
        self.window.focus()
        self._set_text_row(self.op, int(row.center[0]), int(row.center[1]),
                           value, settle=settle)
        self.op.wait(0.2)

    def open_menu(self) -> TrimMenu:
        row = self.row()
        rect = self.window.rect
        point = (rect.x + rect.width - 18, int(row.center[1]))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if rect.x + 140 <= item.x <= rect.x + 520
                 and row.y - 4 <= item.y <= row.y + 230]
        if not popup:
            raise LookupError("percent value menu did not open")
        return TrimMenu(self.dialog, int(row.y), popup, point)


class BetweenTwoPoints(_TrimPart):
    """The **Between Two Points** group."""

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.point1 = PointSpecRow(dialog, "Specify Point 1")
        self.point2 = PointSpecRow(dialog, "Specify Point 2")
        self.percent = BetweenPercent(dialog)

    def percent_menu(self) -> TrimMenu:
        return self.percent.open_menu()


class IntersectionPoint(_TrimPart):
    """The **Intersection Point** group: object picker + curve picker."""

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.object = PointPicker(dialog, "Select Object")
        self.curve = PointPicker(dialog, "Select Curve")


class AngleOnArc(_TrimPart):
    """The **Angle on Arc/Ellipse** group: object picker + Angle field."""

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.arc = PointPicker(dialog, "Select Object")
        self.angle = TrimValue(dialog, "Angle")

    def angle_menu(self) -> TrimMenu:
        return self.angle._open_dropdown("Angle")


class ByExpression(_TrimPart):
    """The **By Expression** group: the ``Choose Expression`` table."""

    def table_lines(self, *, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        header = self.find("Choose Expression", lines=source)
        create = self.find("Create Expression", lines=source)
        return [item for item in source
                if header.y < item.y < create.y and item.text.strip()]

    def expressions(self) -> list[str]:
        lines = self.lines()
        return [item.text.strip() for item in self.table_lines(lines=lines)]

    def create_expression(self) -> None:
        """Click the ``Create Expression`` row to start an inline expression."""
        line = self.find("Create Expression")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)
        self.refresh()

    def choose_expression(self, text: str) -> None:
        wanted = _label_key(text)
        lines = self.lines()
        header = self.find("Choose Expression", lines=lines)
        create = self.find("Create Expression", lines=lines)
        hit = next((item for item in lines
                    if header.y < item.y < create.y
                    and wanted in _label_key(item.text)), None)
        if hit is None:
            raise LookupError("expression row %r not found" % text)
        self.window.focus()
        self.op.click(*hit.center)
        self.op.wait(0.6)
        self.refresh()


class PointOutput(_TrimPart):
    """The **Output Coordinates** group: Reference and X/Y/Z (XC/YC/ZC)."""

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.reference = TrimChoice(dialog, "Reference", POINT_REFERENCES)

    def _rows(self, *, lines: Sequence["OcrLine"] | None = None
              ) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        try:
            ref = self.find("Reference", lines=source)
        except LookupError:
            return []
        limit = None
        for name in ("Offset", "Settings"):
            try:
                candidate = self.find(name, lines=source)
            except LookupError:
                continue
            if candidate.y > ref.y and (limit is None or candidate.y < limit):
                limit = candidate.y
        rect = self.window.rect
        rows = []
        for item in source:
            if item.y <= ref.y + 8:
                continue
            if limit is not None and item.y >= limit:
                continue
            if item.center[0] <= rect.x + rect.width * 0.45:
                continue  # labels such as "X" / "Y" / "Z"
            if _first_number(item.text) is None:
                continue
            if not any(ch.isdigit() for ch in item.text):
                continue
            # Skip the Reference value itself (e.g. "Absolute - Work Part").
            rows.append(item)
        rows.sort(key=lambda i: (i.y, i.x))
        seen: list["OcrLine"] = []
        for row in rows:
            if not seen or abs(row.y - seen[-1].y) > 8:
                seen.append(row)
        return seen[:3]

    def values(self) -> dict[str, float | None]:
        rows = self._rows()
        result: dict[str, float | None] = {"x": None, "y": None, "z": None}
        for name, row in zip(("x", "y", "z"), rows):
            result[name] = _first_number(row.text)
        return result

    value = values

    def labels(self) -> list[str]:
        """Axis labels of the three coordinate fields.

        ``WCS`` labels the fields XC / YC / ZC, the two Absolute references
        label them X / Y / Z.
        """
        reference = self.reference.mode()
        if reference == "WCS":
            return ["XC", "YC", "ZC"]
        return ["X", "Y", "Z"]

    def set(self, x: float | int | str, y: float | int | str,
            z: float | int | str, *, settle: float = 0.3) -> None:
        """Type the three coordinate values into the X/Y/Z fields."""
        self.window.focus()
        for value, name in ((x, "x"), (y, "y"), (z, "z")):
            row = self._rows()[{"x": 0, "y": 1, "z": 2}[name]]
            _set_cell(self.op, int(row.center[0]), int(row.center[1]),
                      value, settle=settle)
        self.op.wait(0.3)

    def open_value_menu(self, axis: str = "x") -> TrimMenu:
        """Open the value menu (Measure / Formula / ... / Make Constant)."""
        rows = self._rows()
        names = {"x": 0, "y": 1, "z": 2}
        index = names.get(axis.strip().lower(), 0)
        if len(rows) <= index:
            raise LookupError("coordinate row %r not found" % axis)
        row = rows[index]
        rect = self.window.rect
        point = (rect.x + rect.width - 18, int(row.center[1]))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if rect.x + 140 <= item.x <= rect.x + 520
                 and item.y >= row.y - 4 and item.y <= row.y + 230]
        if not popup:
            raise LookupError("coordinate value menu did not open")
        return TrimMenu(self.dialog, int(row.y), popup, point)


class PointOffsetField(TrimValue):
    """A numeric field inside the Offset group, found by label or order."""

    def __init__(self, dialog: "PointDialog", label: str, *, index: int = 0,
                 by_order: int | None = None) -> None:
        super().__init__(dialog, label)
        self.index = index
        self.by_order = by_order
        self._offset_owner: "PointOffset | None" = None

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if self.by_order is None:
            return super().line(lines=lines)
        rows = self._offset_owner.rows(lines=lines)
        if len(rows) <= self.by_order:
            raise LookupError("offset field %r not found" % self.label)
        return rows[self.by_order]

    def value(self) -> float | None:
        if self.by_order is None:
            return super().value()
        rows = self._offset_owner.rows()
        if len(rows) <= self.by_order:
            return None
        return _first_number(rows[self.by_order].text)

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        if self.by_order is None:
            super().set(value, settle=settle)
            return
        try:
            wanted = float(value)
        except (TypeError, ValueError):
            wanted = None
        last: Exception | None = None
        for _attempt in range(4):
            try:
                row = self.line()
            except LookupError as exc:
                last = exc
                self.op.wait(0.5)
                continue
            self.window.focus()
            _set_cell(self.op, int(row.center[0]), int(row.center[1]),
                      value, settle=settle)
            # NX repaints the edited cell asynchronously; poll OCR briefly.
            deadline = _now() + 2.5
            current = None
            while _now() < deadline:
                self.op.wait(0.3)
                current = self.value()
                if wanted is None or (current is not None
                                      and abs(current - wanted) < 1e-6):
                    return
            last = RuntimeError("offset field %r did not take %r (read %r)"
                                % (self.label, value, current))
        if last is not None:
            raise last


class PointOffset(_TrimPart):
    """The **Offset** group: Offset Option and the shape-dependent fields."""

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.option = TrimChoice(dialog, "Offset Option", POINT_OFFSET_OPTIONS)
        self.rectangular = PointOffsetRect(self)
        self.cylindrical = PointOffsetCylindrical(self)
        self.spherical = PointOffsetSpherical(self)
        self.along_vector = PointOffsetAlongVector(self)

    def rows(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        try:
            opt = self.find("Offset Option", lines=source)
        except LookupError:
            return []
        limit = None
        try:
            limit = self.find("Settings", lines=source).y
        except LookupError:
            limit = None
        rect = self.window.rect
        rows = []
        for item in source:
            if item.y <= opt.y + 6:
                continue
            if limit is not None and item.y >= limit:
                continue
            if item.center[0] <= rect.x + rect.width * 0.45:
                continue  # labels such as "Angle 1" / "Angle 2"
            if _first_number(item.text) is None or not any(ch.isdigit() for ch in item.text):
                continue
            rows.append(item)
        rows.sort(key=lambda i: (i.y, i.x))
        seen: list["OcrLine"] = []
        for row in rows:
            if not seen or abs(row.y - seen[-1].y) > 8:
                seen.append(row)
        return seen

    def values(self) -> list[float | None]:
        return [_first_number(row.text) for row in self.rows()]

    _EXPECTED_ROWS = {"None": 0, "Rectangular": 3, "Cylindrical": 3,
                      "Spherical": 3, "Along Vector": 1}

    def set_option(self, name: str) -> str:
        canonical = _canonical(str(name), POINT_OFFSET_OPTIONS)
        if canonical is None:
            raise ValueError("unknown Offset Option: %r" % name)
        self.option.set_mode(canonical)
        expected = self._EXPECTED_ROWS.get(canonical, 0)
        deadline = _now() + 6.0
        while _now() < deadline:
            self.op.wait(0.35)
            try:
                if len(self.rows()) >= expected:
                    break
            except Exception:
                pass
        self.refresh()
        return canonical

    def open_option_menu(self) -> TrimMenu:
        return self.option.open_menu()


class PointOffsetRect(_TrimPart):
    """Rectangular offset: Delta X / Delta Y / Delta Z."""

    def __init__(self, owner: PointOffset) -> None:
        super().__init__(owner.dialog)
        self.owner = owner
        self.delta_x = PointOffsetField(owner.dialog, "Delta X", by_order=0)
        self.delta_y = PointOffsetField(owner.dialog, "Delta Y", by_order=1)
        self.delta_z = PointOffsetField(owner.dialog, "Delta Z", by_order=2)
        for field in (self.delta_x, self.delta_y, self.delta_z):
            field._offset_owner = owner

    def values(self) -> dict[str, float | None]:
        rows = self.owner.rows()
        return {name: (_first_number(rows[i].text) if i < len(rows) else None)
                for i, name in enumerate(("delta_x", "delta_y", "delta_z"))}

    def set(self, dx=None, dy=None, dz=None) -> None:
        for field, value in ((self.delta_x, dx), (self.delta_y, dy),
                             (self.delta_z, dz)):
            if value is not None:
                field.set(value)


class PointOffsetCylindrical(_TrimPart):
    """Cylindrical offset: Radius / Angle / Delta Z."""

    def __init__(self, owner: PointOffset) -> None:
        super().__init__(owner.dialog)
        self.owner = owner
        self.radius = PointOffsetField(owner.dialog, "Radius", by_order=0)
        self.angle = PointOffsetField(owner.dialog, "Angle", by_order=1)
        self.delta_z = PointOffsetField(owner.dialog, "Delta Z", by_order=2)
        for field in (self.radius, self.angle, self.delta_z):
            field._offset_owner = owner

    def values(self) -> dict[str, float | None]:
        rows = self.owner.rows()
        return {name: (_first_number(rows[i].text) if i < len(rows) else None)
                for i, name in enumerate(("radius", "angle", "delta_z"))}

    def set(self, radius=None, angle=None, delta_z=None) -> None:
        for field, value in ((self.radius, radius), (self.angle, angle),
                             (self.delta_z, delta_z)):
            if value is not None:
                field.set(value)


class PointOffsetSpherical(_TrimPart):
    """Spherical offset: Radius / Angle 1 / Angle 2."""

    def __init__(self, owner: PointOffset) -> None:
        super().__init__(owner.dialog)
        self.owner = owner
        self.radius = PointOffsetField(owner.dialog, "Radius", by_order=0)
        self.angle1 = PointOffsetField(owner.dialog, "Angle 1", by_order=1)
        self.angle2 = PointOffsetField(owner.dialog, "Angle 2", by_order=2)
        for field in (self.radius, self.angle1, self.angle2):
            field._offset_owner = owner

    def values(self) -> dict[str, float | None]:
        rows = self.owner.rows()
        return {name: (_first_number(rows[i].text) if i < len(rows) else None)
                for i, name in enumerate(("radius", "angle1", "angle2"))}

    def set(self, radius=None, angle1=None, angle2=None) -> None:
        for field, value in ((self.radius, radius), (self.angle1, angle1),
                             (self.angle2, angle2)):
            if value is not None:
                field.set(value)


class PointVectorDialog(_TrimPart):
    """The **Vector** dialog opened by the Offset ``Specify Vector`` row."""

    TITLE = "Vector"

    def __init__(self, dialog: "PointDialog", window: Window) -> None:
        super().__init__(dialog)
        self._vector_window = window
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self._vector_window)

    def refresh(self) -> None:
        self._vector_window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)
        self.window = self._vector_window

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Vector dialog label %r not found" % needle)
        return matches[index]

    def open_type_menu(self) -> TrimMenu:
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        type_line = next((item for item in lines if item.y > 20), lines[0])
        point = (self.window.rect.x + self.window.rect.width - 18,
                 type_line.y + max(4, type_line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y <= self.window.rect.y + 500]
        if not popup:
            raise LookupError("Vector type menu did not open")
        return TrimMenu(self.dialog, type_line.y, popup, point)

    def choose_type(self, name: str) -> None:
        self.open_type_menu().choose(name)
        self.op.wait(0.6)
        self.refresh()

    def ok(self) -> None:
        self.refresh()
        self.op.click(*self.find("OK").center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        self.refresh()
        self.op.click(*self.find("Cancel").center)
        self.op.wait(0.8)


class PointVectorRow(_TrimPart):
    """The ``Specify Vector`` row (Along Vector offset).

    Observed on NX 2606: single-clicking the row activates vector picking
    (status bar ``Select objects to infer vector``), so a vector object can
    be picked in the viewport with :meth:`pick_at`.  The row also draws icon
    buttons on its right (vector dialog, ``...``, quick list).  Clicking the
    vector-dialog icon did not open a separate ``Vector`` window in this
    session (the Point dialog kept running), and clicking the ``...`` icon
    dismissed the Point dialog; :meth:`open_dialog` therefore waits for the
    window and raises if NX does not open it.
    """

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Vector", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        self.window.focus()
        self.op.click(*self.row().center)
        self.op.wait(0.6)

    def pick_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        """Activate the vector picker and pick the object at (x, y)."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 0.8))

    def open_dialog(self, *, timeout: float = 15.0) -> PointVectorDialog:
        """Open the Vector dialog through the row's vector-dialog icon.

        The row's right side has three icons (vector dialog, ``...`` options
        and the lightning quick list); the vector-dialog icon sits 102 px
        from the dialog's right edge.
        """
        row = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 102,
                      int(row.center[1]))
        deadline = _now() + timeout
        while _now() < deadline:
            win = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == PointVectorDialog.TITLE), None)
            if win is not None:
                self.op.wait(0.3)
                return PointVectorDialog(self.dialog, win)
            self.op.wait(0.3)
        raise RuntimeError("Vector dialog did not appear")


class PointOffsetAlongVector(_TrimPart):
    """Along Vector offset: Specify Vector + Distance."""

    def __init__(self, owner: PointOffset) -> None:
        super().__init__(owner.dialog)
        self.owner = owner
        self.vector = PointVectorRow(owner.dialog)
        self.distance = TrimValue(owner.dialog, "Distance")

    def values(self) -> dict[str, float | None]:
        rows = self.owner.rows()
        return {"distance": _first_number(rows[0].text) if rows else None}


class PointSettings(_TrimPart):
    """The expandable **Settings** group (``Associative``)."""

    def __init__(self, dialog: "PointDialog") -> None:
        super().__init__(dialog)
        self.associative = TrimCheck(dialog, "Associative")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Settings", lines=lines)

    def expanded(self) -> bool:
        try:
            return self.associative.exists()
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)


class PointTitleBar(_TrimPart):
    """Title-bar reset / help / close and the collapsed HUD toggle."""

    def collapsed(self) -> bool:
        self.refresh()
        return self.window.rect.height < 100

    def expand(self) -> None:
        if not self.collapsed():
            return
        self.window.focus()
        self.op.double_click(self.window.rect.x + 100, self.window.rect.y + 12)
        self.op.wait(1.0)
        self.refresh()

    def collapse(self) -> None:
        if self.collapsed():
            return
        self.window.focus()
        self.op.double_click(self.window.rect.x + 100, self.window.rect.y + 12)
        self.op.wait(1.0)
        self.refresh()

    def reset(self) -> None:
        """Click the title-bar reset (circular-arrow) button."""
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + 264, rect.y + 12)
        self.op.wait(0.8)
        self.refresh()

    def help(self) -> None:
        """Click the title-bar help (``?``) button."""
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + 283, rect.y + 12)
        self.op.wait(0.8)

    def close(self) -> None:
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + rect.width - 16, rect.y + 12)
        self.op.wait(0.8)


class PointDialog:
    """The whole NX 2606 Point dialog and its group objects."""

    TITLE = POINT_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = PointType(self)
        self.cursor = CursorLocation(self)
        self.inferred = PointPicker(self, "Select Object")
        self.object = self.inferred
        self.intersection = IntersectionPoint(self)
        self.angle_on_arc = AngleOnArc(self)
        self.point_on_curve = PointOnCurve(self)
        self.point_on_face = PointOnFace(self)
        self.between = BetweenTwoPoints(self)
        self.by_expression = ByExpression(self)
        self.output = PointOutput(self)
        self.offset = PointOffset(self)
        self.settings = PointSettings(self)
        self.footer = TrimFooter(self)
        self.header = PointTitleBar(self)
        self.title_bar = self.header
        self.dialog_options = self.header

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0,
             attempts: int = 2) -> "PointDialog":
        """Return the open Point dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        for _attempt in range(attempts):
            if existing is not None:
                break
            op.focus()
            results = op.search("Point", settle=2.0, timeout=8.0)
            hit = next((r for r in results
                        if _label_key(r.name) == "point"
                        and "information" not in _label_key(r.name)), None)
            if hit is None:
                op.key("escape")
                op.wait(0.4)
                continue
            op.click(int(hit.center[0]), int(hit.center[1]))
            deadline = _now() + timeout
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
            if existing is None:
                op.key("escape")
                op.wait(0.4)
        if existing is None:
            raise RuntimeError("Point dialog did not appear")
        existing.focus()
        op.wait(0.4)
        dialog = cls(op, existing)
        dialog.header.expand()
        return dialog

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
            self.op.wait(0.3)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Point label %r not found" % needle)
        return matches[index]

    # ------------------------------------------------------------ convenience
    def point_type(self) -> str | None:
        return self.type.value()

    def set_type(self, name: str) -> str:
        return self.type.set(name)

    def reference(self) -> str | None:
        return self.output.reference.mode()

    def coordinates(self) -> dict[str, float | None]:
        return self.output.values()

    def associative(self) -> bool:
        return self.settings.associative.checked()

    def set_associative(self, state: bool) -> None:
        self.settings.expand()
        self.settings.associative.set_checked(state)

    def apply(self) -> None:
        self.footer.apply()

    def ok(self) -> None:
        self.footer.ok()

    def cancel(self) -> None:
        self.footer.cancel()
