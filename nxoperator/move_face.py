"""Objects for the NX 2606 **Move Face** dialog.

Move Face is a synchronous-modelling command (Home -> Synchronous Modeling ->
Move Face).  Unlike the feature dialogs it first enters a face-selection
state: the docked 322 px dialog titled ``Move Face`` appears once a face has
been picked, or directly from the command search with ``Select Face (0)``.

Every group and field of the dialog is wrapped as an object::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    move = op.open_move_face()
    move.face.select_face.set_at(725, 690)
    move.face.find_clone.set_checked(False)
    move.transform.motion.set_mode("Distance-Angle")
    move.transform.distance.set(10)
    move.settings.move_behavior.set_mode("Move and Adapt")
    move.settings.overflow_behavior.set_mode("Automatic")
    move.settings.step_face.set_mode("None")
    move.footer.apply()

The dialog is stateful: each Motion mode shows a different set of rows
(``Specify Distance Vector``, ``Specify Pivot Point``, ``Specify From
Point`` ...).  ``move.transform.rows()`` enumerates them as
``MoveFaceVectorRow`` / ``MoveFacePointRow`` objects, each of which can open
the standard **Vector** or **Point** dialog.
"""

from __future__ import annotations

import re
import time
from typing import Sequence, TYPE_CHECKING

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MOVE_FACE_TITLE",
    "MOVE_FACE_MOTIONS",
    "MOVE_FACE_MOTION_MENU",
    "MOVE_FACE_REFERENCES",
    "MOVE_FACE_MOVE_BEHAVIORS",
    "MOVE_FACE_MOVE_BEHAVIOR_MENU",
    "MOVE_FACE_OVERFLOW_BEHAVIORS",
    "MOVE_FACE_STEP_FACES",
    "MOVE_FACE_RELATED_SETTINGS",
    "MOVE_FACE_TABS",
    "MOVE_FACE_GEAR_ITEMS",
    "MOVE_FACE_VECTOR_TYPES",
    "MOVE_FACE_POINT_TYPES",
    "MoveFaceDialog",
    "MoveFaceFace",
    "MoveFaceTransform",
    "MoveFaceSettings",
    "MoveFaceChoice",
    "MoveFaceValue",
    "MoveFaceReference",
    "MoveFaceVectorRow",
    "MoveFacePointRow",
    "MoveFaceRow",
    "MoveFaceVectorDialog",
    "MoveFacePointDialog",
    "MoveFaceDialogOptions",
]

#: Window title of the docked NX 2606 dialog.
MOVE_FACE_TITLE = "Move Face"

#: Motion dropdown, in NX 2606 order.
MOVE_FACE_MOTIONS = (
    "Distance-Angle",
    "Distance",
    "Angle",
    "Distance between Points",
    "Radial Distance",
    "Point to Point",
    "Rotate by Three Points",
    "Align Axis to Vector",
    "CSYS to CSYS",
    "Delta XYZ",
)

#: The Motion menu also offers this toggle row.
MOVE_FACE_MOTION_MENU = MOVE_FACE_MOTIONS + ("Show Shortcuts",)

#: Face group -> Reference tab -> Reference dropdown.
MOVE_FACE_REFERENCES = (
    "Absolute - Work Part",
    "Absolute - Displayed Part",
    "WCS - Displayed Part",
    "New CSYS",
)

#: Settings -> Move Behavior dropdown (plus its Show Shortcuts toggle).
MOVE_FACE_MOVE_BEHAVIORS = ("Move and Adapt", "Cut and Paste")
MOVE_FACE_MOVE_BEHAVIOR_MENU = MOVE_FACE_MOVE_BEHAVIORS + ("Show Shortcuts",)

#: Settings -> Overflow Behavior dropdown.
MOVE_FACE_OVERFLOW_BEHAVIORS = (
    "Automatic",
    "Extend Change Face",
    "Extend Incident Face",
    "Extend Cap Face",
)

#: Settings -> Step Face dropdown.
MOVE_FACE_STEP_FACES = ("None", "Extend Neighbors at Smooth Edge")

#: Face group -> Settings tab -> Find Related Face checkboxes in order.
MOVE_FACE_RELATED_SETTINGS = (
    "Select Coaxial",
    "Select Tangent",
    "Select Coplanar",
    "Select Coplanar Axes",
    "Select Equal Radius",
    "Select Symmetric",
    "Select Offset",
)

#: Face group tabs, left to right.
MOVE_FACE_TABS = ("Found", "Settings", "Reference")

#: Title-bar gear menu items, in NX 2606 order.
MOVE_FACE_GEAR_ITEMS = (
    "Move Face (Less)",
    "Move Face (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
    "Close",
)

#: Vector dialog Type dropdown, in NX 2606 order (plus Show Shortcuts).
MOVE_FACE_VECTOR_TYPES = (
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
MOVE_FACE_VECTOR_TYPE_MENU = MOVE_FACE_VECTOR_TYPES + ("Show Shortcuts",)

#: Point dialog Type dropdown, in NX 2606 order (plus Show Shortcuts).
MOVE_FACE_POINT_TYPES = (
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
MOVE_FACE_POINT_TYPE_MENU = MOVE_FACE_POINT_TYPES + ("Show Shortcuts",)

_CHECK_MARKS = "鈽戔湏鈭歕u221a"


class MoveFaceChoice(TrimChoice):
    """A dropdown inside the Move Face dialog, optionally below ``min_y``.

    ``Reference`` appears both as a Face-group tab and as a dropdown row, and
    ``Settings`` as a tab and a group header, so dropdowns are selected by
    their vertical position as well as their label.
    """

    def __init__(self, dialog: "MoveFaceDialog", label: str,
                 values: Sequence[str] | None = None, *, min_y: int = 0,
                 occurrence: int = 0, y_span: int = 320,
                 x_frac: float = 0.40) -> None:
        super().__init__(dialog, label, values, occurrence=occurrence,
                         y_span=y_span, x_frac=x_frac)
        self.min_y = min_y

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if _label_key(line.text) == wanted
                   and line.y >= self.window.rect.y + self.min_y]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Move Face label %r not found" % self.label)
        return matches[self.occurrence]


class MoveFaceValue(TrimValue):
    """A numeric field of the Move Face dialog, below the Motion row."""

    def __init__(self, dialog: "MoveFaceDialog", label: str, *,
                 min_y: int = 380) -> None:
        super().__init__(dialog, label)
        self.min_y = min_y

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if _label_key(line.text) == wanted
                   and line.y >= self.window.rect.y + self.min_y]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Move Face value %r not found" % self.label)
        return matches[0]

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        # The Motion dropdown can also read "Distance" / "Angle" / "Delta XYZ";
        # target only the numeric row below the Motion row.
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x = int(value_line.center[0])
            y = int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        _TrimPart._set_text_row(self.op, x, y, value, settle=settle)


class MoveFaceReference(MoveFaceChoice):
    """Face group -> Reference tab -> Reference dropdown."""

    def __init__(self, dialog: "MoveFaceDialog") -> None:
        super().__init__(dialog, "Reference", MOVE_FACE_REFERENCES, min_y=160)

    def open_menu(self) -> TrimMenu:
        # The Reference combo only opens when its text area is clicked; the
        # arrow area at the far right of the 322 px dialog does not open it.
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.label_line(lines=lines)
        point = (self.window.rect.x + 235, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(line.y, y_span=200, x_frac=0.35)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=200, x_frac=0.35)
        if not popup:
            raise LookupError("Move Face Reference menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class MoveFaceRow(_TrimPart):
    """A dynamic ``Specify ...`` row of the Transform group."""

    def __init__(self, dialog: "MoveFaceDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(self.label)
        source = self.lines() if lines is None else list(lines)
        for item in sorted(source, key=lambda l: (l.y, l.x)):
            text = _label_key(item.text.lstrip(_CHECK_MARKS + " "))
            if text == wanted:
                return item
        raise LookupError("Move Face row %r not found" % self.label)

    def activate(self) -> None:
        self.window.focus()
        line = self.line()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def reverse(self) -> None:
        """Click **Reverse Direction** on a vector row."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 100,
                      self._row_y(line))
        self.op.wait(0.5)

    def _control(self, second: str, *, timeout: float = 8.0) -> Window:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      self._row_y(line))
        deadline = _now() + timeout
        while _now() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == second), None)
            if found is not None:
                found.focus()
                self.op.wait(0.4)
                return found
            time.sleep(0.25)
        raise RuntimeError("Move Face %s dialog did not open" % second)


class MoveFaceVectorRow(MoveFaceRow):
    """A vector row: Reverse Direction, Vector dialog, quick pick, menu."""

    #: Icon-only vector palette offsets below the row centre (NX 2606).
    QUICK_METHODS = {
        "inferred": 39, "two_points": 68, "curve_axis": 99,
        "on_curve": 135, "face_normal": 165, "xc": 195, "yc": 228,
        "zc": 261, "-xc": 291, "-yc": 324, "-zc": 357,
        "view_direction": 387, "shortcuts": 417,
    }

    def vector_dialog(self) -> "MoveFaceVectorDialog":
        return MoveFaceVectorDialog(self.dialog, self._control("Vector"))

    def open_menu(self) -> None:
        """Open the icon-only vector-method palette."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      self._row_y(line))
        self.op.wait(0.9)

    def choose_method(self, method: str) -> None:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key == "face/plane_normal":
            key = "face_normal"
        if key == "curve/axis_vector":
            key = "curve_axis"
        if key not in self.QUICK_METHODS:
            raise ValueError("unknown vector method %r" % method)
        line = self.line()
        self.window.focus()
        arrow_x = self.window.rect.x + self.window.rect.width - 25
        anchor_y = self._row_y(line)
        self.op.click(arrow_x, anchor_y)
        self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + self.QUICK_METHODS[key])
        self.op.wait(0.6)


class MoveFacePointRow(MoveFaceRow):
    """A point / CSYS row; the ``...`` button opens the Point dialog."""

    def point_dialog(self) -> "MoveFacePointDialog":
        return MoveFacePointDialog(self.dialog, self._control("Point"))


class MoveFaceVectorDialog:
    """The standard **Vector** dialog opened from a vector row."""

    TITLE = "Vector"

    def __init__(self, dialog: "MoveFaceDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False) -> "OcrLine":
        wanted = _label_key(needle)
        matches = [line for line in self.lines()
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Vector dialog label %r not found" % needle)
        return matches[index]

    def type_name(self) -> str | None:
        try:
            line = next(item for item in sorted(self.lines(),
                                                key=lambda l: (l.y, l.x))
                        if item.y > self.window.rect.y + 20)
        except StopIteration:
            return None
        return _canonical(line.text, MOVE_FACE_VECTOR_TYPES) or line.text.strip()

    def open_type_menu(self) -> TrimMenu:
        line = next(item for item in sorted(self.lines(),
                                            key=lambda l: (l.y, l.x))
                    if item.y > self.window.rect.y + 20)
        point = (self.window.rect.x + self.window.rect.width - 20,
                 line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 420 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y
                 <= self.window.rect.y + 420]
        if not popup:
            raise LookupError("Vector type menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def choose_type(self, name: str) -> None:
        self.open_type_menu().choose(name)
        self.op.wait(0.8)
        self.refresh()

    def reverse(self) -> None:
        line = self.find("Reverse Direction", contains=True)
        self.op.click(*line.center)
        self.op.wait(0.5)

    def set_coefficients(self, x: float, y: float, z: float) -> None:
        """Fill I/J/K after choosing **By Coefficients**."""
        self.refresh()
        cartesian = self.find("Cartesian", contains=True)
        field_x = self.window.rect.x + self.window.rect.width - 85
        for index, value in enumerate((x, y, z)):
            row_y = cartesian.y + 30 + index * 25
            self.op.double_click(int(field_x), int(row_y))
            self.op.wait(0.15)
            self.op.type_text(str(value))
            self.op.chord("enter")
            self.op.wait(0.2)

    def set_expression(self, text: str) -> None:
        line = self.find("Expression", contains=True)
        self.op.click(*line.center)
        self.op.wait(0.2)
        self.op.type_text(text)
        self.op.chord("enter")
        self.op.wait(0.3)

    def ok(self) -> None:
        self.refresh()
        self.op.click(*self.find("OK").center)
        self.op.wait(1.2)
        self.dialog.refresh()

    def cancel(self) -> None:
        self.refresh()
        self.op.click(*self.find("Cancel").center)
        self.op.wait(1.0)
        self.dialog.refresh()


class MoveFacePointDialog:
    """The standard **Point** dialog opened from a point row."""

    TITLE = "Point"

    def __init__(self, dialog: "MoveFaceDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False) -> "OcrLine":
        wanted = _label_key(needle)
        matches = [line for line in self.lines()
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Point dialog label %r not found" % needle)
        return matches[index]

    def type_name(self) -> str | None:
        try:
            line = next(item for item in sorted(self.lines(),
                                                key=lambda l: (l.y, l.x))
                        if item.y > self.window.rect.y + 20)
        except StopIteration:
            return None
        return _canonical(line.text, MOVE_FACE_POINT_TYPES) or line.text.strip()

    def open_type_menu(self) -> TrimMenu:
        line = next(item for item in sorted(self.lines(),
                                            key=lambda l: (l.y, l.x))
                    if item.y > self.window.rect.y + 20)
        point = (self.window.rect.x + self.window.rect.width - 20,
                 line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 420 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y
                 <= self.window.rect.y + 440]
        if not popup:
            raise LookupError("Point type menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def choose_type(self, name: str) -> None:
        self.open_type_menu().choose(name)
        self.op.wait(0.8)
        self.refresh()

    def set(self, x: float, y: float, z: float) -> None:
        """Set the point to absolute WCS coordinates and confirm."""
        self.op.set_wcs_point(x, y, z, window=self.window)
        self.op.wait(1.5)
        self.dialog.refresh()

    def ok(self) -> None:
        self.refresh()
        self.op.click(*self.find("OK").center)
        self.op.wait(1.2)
        self.dialog.refresh()

    def cancel(self) -> None:
        self.refresh()
        self.op.click(*self.find("Cancel").center)
        self.op.wait(1.0)
        self.dialog.refresh()


class MoveFaceFace(_TrimPart):
    """The **Face** group: selection, Find Clone/Related, tabs, Reference."""

    def __init__(self, dialog: "MoveFaceDialog") -> None:
        super().__init__(dialog)
        self.select_face = TrimSelection(dialog, "Select Face")
        self.find_clone = TrimCheck(dialog, "Find Clone")
        self.find_related_face = TrimCheck(dialog, "Find Related Face")
        self.reference = MoveFaceReference(dialog)

    def tab_line(self, name: str):
        wanted = _label_key(name)
        rows = [line for line in self.lines()
                if _label_key(line.text) == wanted
                and line.y < self.window.rect.y + 200]
        rows.sort(key=lambda item: item.x)
        if not rows:
            raise LookupError("Move Face tab %r not found" % name)
        return rows[0]

    def show_tab(self, name: str) -> None:
        match = _canonical(name, MOVE_FACE_TABS)
        if match is None:
            raise ValueError("unknown Move Face tab: %r" % name)
        line = self.tab_line(match)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    show_found = lambda self: self.show_tab("Found")
    show_settings = lambda self: self.show_tab("Settings")
    show_reference = lambda self: self.show_tab("Reference")

    #: Face group -> Settings tab -> related-face filter checkboxes.
    def related(self, name: str) -> TrimCheck:
        match = _canonical(name, MOVE_FACE_RELATED_SETTINGS)
        if match is None:
            raise ValueError("unknown related-face setting: %r" % name)
        return TrimCheck(self.dialog, match)

    def related_settings(self) -> dict[str, bool]:
        result: dict[str, bool] = {}
        for name in MOVE_FACE_RELATED_SETTINGS:
            try:
                result[name] = TrimCheck(self.dialog, name).checked()
            except LookupError:
                continue
        return result

    def found_items(self) -> list[str]:
        """Text rows shown in the Found list of the Found tab."""
        lines = self.lines()
        top = self.window.rect.y + 160
        bottom = self.window.rect.y + 330
        ignored = {_label_key(name) for name in
                   ("Found", "Settings", "Reference") + MOVE_FACE_RELATED_SETTINGS}
        return [line.text.strip() for line in sorted(lines, key=lambda l: l.y)
                if top <= line.y < bottom and line.text.strip()
                and _label_key(line.text) not in ignored]


class MoveFaceTransform(_TrimPart):
    """The **Transform** group: Motion, dynamic rows, values, Reference."""

    def __init__(self, dialog: "MoveFaceDialog") -> None:
        super().__init__(dialog)
        self.motion = MoveFaceChoice(dialog, "Motion", MOVE_FACE_MOTIONS,
                                     min_y=330, y_span=340)
        self.reference = MoveFaceChoice(dialog, "Reference",
                                        MOVE_FACE_REFERENCES,
                                        min_y=330, y_span=340)
        self.distance = MoveFaceValue(dialog, "Distance")
        self.angle = MoveFaceValue(dialog, "Angle")

    def mode(self) -> str | None:
        return self.motion.mode()

    def set_mode(self, name: str) -> str:
        match = _canonical(str(name), MOVE_FACE_MOTIONS)
        if match is None:
            raise ValueError("unknown Move Face motion: %r" % name)
        current = self.motion.mode()
        if current != match:
            self.motion.set_mode(match)
            self.op.wait(1.0)
            self.dialog.refresh()
        return match

    set_motion = set_mode

    def value(self, label: str) -> MoveFaceValue:
        return MoveFaceValue(self.dialog, label)

    def row(self, label: str) -> MoveFaceRow:
        line = self._row_line(label)
        if "vector" in label.lower():
            return MoveFaceVectorRow(self.dialog, label)
        if any(key in label for key in ("CSYS",)):
            return MoveFaceRow(self.dialog, label)
        if any(key in label for key in ("Point", "Axis")):
            return MoveFacePointRow(self.dialog, label)
        return MoveFaceRow(self.dialog, label)

    def _row_line(self, label: str):
        wanted = _label_key(label)
        for line in self.lines():
            if _label_key(line.text.lstrip(_CHECK_MARKS + " ")) == wanted:
                return line
        raise LookupError("Move Face row %r not found" % label)

    def row_labels(self) -> list[str]:
        """Labels of the ``Specify ...`` rows shown by the current mode."""
        labels: list[str] = []
        for line in sorted(self.lines(), key=lambda l: l.y):
            text = line.text.lstrip(_CHECK_MARKS + " ").strip()
            if text.lower().startswith("specify ") and text not in labels:
                labels.append(text)
        return labels

    def rows(self) -> list[MoveFaceRow]:
        return [self.row(label) for label in self.row_labels()]


class MoveFaceSettings(_TrimPart):
    """The **Settings** group: Move Behavior, Overflow, Step Face, Preview."""

    def __init__(self, dialog: "MoveFaceDialog") -> None:
        super().__init__(dialog)
        self.move_behavior = MoveFaceChoice(
            dialog, "Move Behavior", MOVE_FACE_MOVE_BEHAVIORS,
            min_y=330, y_span=340)
        self.overflow_behavior = MoveFaceChoice(
            dialog, "Overflow Behavior", MOVE_FACE_OVERFLOW_BEHAVIORS,
            min_y=330, y_span=340)
        self.step_face = MoveFaceChoice(
            dialog, "Step Face", MOVE_FACE_STEP_FACES,
            min_y=330, y_span=340)
        self.preview = TrimCheck(dialog, "Preview")

    def _header(self):
        wanted = _label_key("Settings")
        rows = [line for line in self.lines()
                if _label_key(line.text) == wanted
                and line.y > self.window.rect.y + 330]
        if not rows:
            raise LookupError("Move Face Settings header not found")
        return rows[0]

    def expanded(self) -> bool:
        try:
            self.find("Move Behavior", index=0)
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            line = self._header()
            self.window.focus()
            self.op.click(self.window.rect.x + 22, self._row_y(line))
            self.op.wait(0.8)

    def collapse(self) -> None:
        if self.expanded():
            line = self._header()
            self.window.focus()
            self.op.click(self.window.rect.x + 22, self._row_y(line))
            self.op.wait(0.8)

    def toggle(self) -> None:
        line = self._header()
        self.window.focus()
        self.op.click(self.window.rect.x + 22, self._row_y(line))
        self.op.wait(0.8)


class MoveFaceDialogOptions:
    """Title-bar gear menu (style, collapsed groups, favorites, reset)."""

    def __init__(self, dialog: "MoveFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in MOVE_FACE_GEAR_ITEMS}
        known.update({"dialogoptions", "moveface(less)", "moveface(more)",
                      "hidecollapsedgroups", "showcollapsedgroups",
                      "savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 20 <= item.y <= window.rect.y + 400
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Move Face Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def set_style(self, style: str) -> None:
        menu = self.open_menu()
        for name in ("Move Face (Less)", "Move Face (More)"):
            if name.replace(" ", "").lower() in {
                    "".join(item.split()).lower() for item in menu.items}:
                if name.lower().endswith(style.lower() + ")"):
                    menu.choose(name)
                    self.op.wait(0.8)
                    return
        menu.close()

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = {"".join(item.split()).lower() for item in menu.items}
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if name.replace(" ", "").lower() in keys:
                menu.choose(name)
                return
        menu.close()

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 200

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def close(self) -> None:
        self.open_menu().choose("Close")
        self.op.wait(0.8)


class MoveFaceDialog:
    """The whole NX 2606 Move Face dialog and its group objects."""

    TITLE = MOVE_FACE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = MoveFaceFace(self)
        self.transform = MoveFaceTransform(self)
        self.settings = MoveFaceSettings(self)
        self.footer = TrimFooter(self)
        self.dialog_options = MoveFaceDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "MoveFaceDialog":
        """Return the open Move Face dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Move Face")
            deadline = _now() + max(timeout, 20.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Move Face dialog did not appear")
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
        self.op.wait(0.25)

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
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Move Face label %r not found" % needle)
        return matches[index]

    # convenience: select the face at a viewport point through the row
    def select_face_at(self, x: int, y: int) -> int:
        return self.face.select_face.select_at(x, y)

    def face_count(self) -> int:
        return self.face.select_face.count()

    def motion(self) -> str | None:
        return self.transform.mode()

    def set_motion(self, name: str) -> str:
        return self.transform.set_mode(name)
