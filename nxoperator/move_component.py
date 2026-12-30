"""Objects for the NX 2606 **Move Component** command (Assemblies).

``Move Component`` (Assemblies > Position > Move Component, also in the
Ctrl+Space command search) opens a top-level dialog titled ``Move Component``
(322 px wide, 339 px tall by default, growing to 668 px when Copy and
Settings are expanded).  The command moves one or more assembly occurrences
by a rigid motion; it is *not* the synchronous-modeling ``Move Object``
command (see :mod:`nxoperator.move_object`), although both dialogs share the
same Motion dropdown and the same vector / point / CSYS row widgets.

The panel is wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator()
    dlg = op.open_move_component()
    dlg.component.select_at(1280, 760)          # Select Component (n)
    dlg.transform.set_motion("Distance")         # Motion dropdown
    dlg.transform.vector_row("Specify Vector").vector_dialog().choose...
    dlg.transform.value("Distance").set(40)      # moves immediately
    dlg.footer.ok()

Stages and controls observed on NX 2606 (1832x1026, English UI):

* **Component to Move** - ``Select Component (n)`` viewport picker.  Picks
  accumulate (clicks add); the ``n`` count and the status bar ``selected -
  total N`` confirm the selection.  OK/Apply stay disabled until a component
  and a motion are given.
* **Transform** - ``Motion`` dropdown with ten modes: Distance, Angle,
  Point to Point, Rotate by Three Points, Align Axis to Vector, CSYS to CSYS,
  Dynamic, By Constraints, Delta XYZ and Projected Distance, plus the
  ``Show Shortcuts`` / ``Hide Shortcuts`` toggle.  Each mode shows its own
  rows: ``Specify Vector`` (with vector-method dropdown: Inferred Vector
  plus the XC/YC/ZC/... axis list), ``Specify Axis Point`` / ``Pivot Point`` /
  ``From/To Point`` / ``From/To Vector`` / ``From/To CSYS`` rows whose ``...``
  button opens the standard Vector / Point / CSYS windows, numeric fields
  (``Distance``, ``Angle``, ``XC`` / ``YC`` / ``ZC`` with ``mm``),
  ``Reverse Direction``, ``Reference`` (WCS / Absolute - Displayed Part) and
  the 12-icon **By Constraints** gallery (Fix, Touch, Parallel, Concentric,
  Distance, Bond, Auto Align, Align, Perpendicular, Align/Lock, Angle,
  Center).
* **Dynamic** - ``Specify Orientation`` is required (red asterisk) until the
  orientation icon is clicked; this places the manipulator (translate
  origin sphere, X/Y/Z axis arrows, rotate arcs, numeric X/Y/Z HUD) at the
  selection.  The HUD X cell is preselected for direct typing.  The floating
  manipulator toolbar offers ``Snap Options`` (13 named snap choices:
  End Point, Midpoint, Control Point, Defining Point, Intersection,
  Arc Center, Existing Point, Point on Curve, Point on Face, Point on
  Bounded Grid, ... and the ``Enable Snap Point`` settings gear) and the
  standard Selection Scene Bar menu.  ``Move Handles Only`` moves the
  manipulator without moving the component.
  Hovering a handle reports it in the status bar (e.g. ``Rotate about
  YC-axis``); the three numeric HUD cells are the manipulator origin.
* **Copy** - ``Mode`` dropdown: ``No Copy`` (default), ``Copy``, ``Manual
  Copy``.  Copy mode adds the collapsible ``Components to Copy``
  (``Components``: ``Infer`` / ``Select``; Select adds a second ``Select
  Component (n)`` row), ``Selection After Copy`` (radio ``Maintain Component
  Selection`` / ``Change Selection to Copied Components``) and
  ``Intermediate Copies`` (``Total Number of Copies``, default 1).
  Manual Copy shows a ``Create Copy`` button and the ``Repeat
  Transformation`` group.
* **Settings** - ``Move Selected Components Only`` check box and
  ``Animation Steps`` numeric field (default 1).
* **Footer** - OK / Apply / Cancel.  Apply commits the current motion and
  keeps the dialog open (the manipulator disappears); OK with a pending
  motion commits and closes; Cancel with an *unapplied* motion opens the
  confirmation ``You have unapplied changes.`` with ``Keep Changes`` (keeps
  the motion and closes) and ``Discard Changes`` (reverts and closes).
* **Title bar** - gear menu: Move Component (Less) / (More), Dialog Options,
  Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse
  Dialog, Reset, Help (F1), plus ``?`` and ``X``.
* **Status bar prompts** - ``Select components to move``, ``Drag a handle
  or select a handle for direct entry; use Alt key to turn off snapping``,
  ``Translate origin`` / ``Translate along XC-axis`` / ``Rotate about
  YC-axis`` / ``Align YC-axis or double-click to flip axis``, ``Choose a
  move type`` (after Apply/field-applied motion when OK is pressed without
  a pending motion), ``Inferred Vector - vector direction of X-axis``,
  ``Use XC-axis as vector``.

Numeric fields that describe a *step* (Distance, Delta XYZ XC/YC/ZC) apply
as soon as the value is committed with Tab/Enter and then reset to 0 for the
next step; the Dynamic HUD holds the absolute manipulator origin instead.
All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .move_object import (
    MoveObjectCheck,
    MoveObjectChoice,
    MoveObjectDialogOptions,
    MoveObjectFooter,
    MoveObjectMenu,
    MoveObjectRow,
    MoveObjectValue,
    _CHECK_MARKS,
    _label_key,
)
from .trim import (
    TrimDialog,
    TrimSelection,
    _TrimPart,
    _canonical,
    _count_of,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MOVE_COMPONENT_TITLE",
    "MOVE_COMPONENT_ENTRY",
    "MOVE_COMPONENT_MOTIONS",
    "MOVE_COMPONENT_MOTION_MENU",
    "MOVE_COMPONENT_MOTION_ROWS",
    "MOVE_COMPONENT_COPY_MODES",
    "MOVE_COMPONENT_SELECTION_AFTER_COPY",
    "MOVE_COMPONENT_REFERENCES",
    "MOVE_COMPONENT_SETTINGS",
    "MOVE_COMPONENT_CONSTRAINTS",
    "MOVE_COMPONENT_CONSTRAINT_DESCRIPTIONS",
    "MOVE_COMPONENT_SNAP_OPTIONS",
    "MOVE_COMPONENT_GEAR_ITEMS",
    "MOVE_COMPONENT_PROMPTS",
    "MoveComponentDialog",
    "MoveComponentTransform",
    "MoveComponentCopy",
    "MoveComponentSettings",
    "MoveComponentConstraints",
    "MoveComponentManipulator",
    "MoveComponentOrientation",
    "MoveComponentSelection",
    "MoveComponentConfirm",
    "open_move_component",
]

MOVE_COMPONENT_TITLE = "Move Component"

MOVE_COMPONENT_ENTRY = (
    "Assemblies > Position > Move Component  or  Ctrl+Space command search "
    "'Move Component' (Commands row)"
)

#: Motion dropdown values in their observed order.
MOVE_COMPONENT_MOTIONS = (
    "Distance",
    "Angle",
    "Point to Point",
    "Rotate by Three Points",
    "Align Axis to Vector",
    "CSYS to CSYS",
    "Dynamic",
    "By Constraints",
    "Delta XYZ",
    "Projected Distance",
)

#: The Motion menu also offers this toggle row (flips to Hide Shortcuts).
MOVE_COMPONENT_MOTION_MENU = MOVE_COMPONENT_MOTIONS + ("Show Shortcuts",)

#: Rows each Motion mode shows in the Transform group (left label column).
MOVE_COMPONENT_MOTION_ROWS = {
    "Distance": ("Specify Vector", "Distance", "Reverse Direction"),
    "Angle": ("Specify Vector", "Specify Axis Point", "Angle"),
    "Point to Point": ("Specify From Point", "Specify To Point"),
    "Rotate by Three Points": (
        "Specify Vector", "Specify Pivot Point", "Specify Start Point",
        "Specify End Point"),
    "Align Axis to Vector": (
        "Specify From Vector", "Specify To Vector", "Specify Pivot Point"),
    "CSYS to CSYS": ("Specify From CSYS", "Specify To CSYS"),
    "Dynamic": ("Specify Orientation", "Move Handles Only"),
    "By Constraints": ("Constraint Type",),
    "Delta XYZ": ("Reference", "XC", "YC", "ZC"),
    "Projected Distance": (
        "Specify Vector", "Select Start Point or Object",
        "Select End Point or Object"),
}

#: Copy > Mode dropdown values.
MOVE_COMPONENT_COPY_MODES = ("No Copy", "Copy", "Manual Copy")

#: Copy > Selection After Copy radio labels.
MOVE_COMPONENT_SELECTION_AFTER_COPY = (
    "Maintain Component Selection",
    "Change Selection to Copied Components",
)

#: Copy > Components to Copy > Components dropdown values.
MOVE_COMPONENT_COMPONENTS_TO_COPY = ("Infer", "Select")

#: Delta XYZ Reference dropdown values.
MOVE_COMPONENT_REFERENCES = (
    "Absolute - Displayed Part",
    "WCS - Displayed Part",
)

#: Settings group controls.
MOVE_COMPONENT_SETTINGS = (
    "Move Selected Components Only",
    "Animation Steps",
)

#: By Constraints gallery, row by row (two rows of six icons).
MOVE_COMPONENT_CONSTRAINTS = (
    "Fix", "Touch", "Parallel", "Concentric", "Distance", "Bond",
    "Auto Align", "Align", "Perpendicular", "Align/Lock", "Angle", "Center",
)

#: Tooltips read from the By Constraints gallery.
MOVE_COMPONENT_CONSTRAINT_DESCRIPTIONS = {
    "Fix": "Fixes objects in their current position.",
    "Touch": "Constrains selected objects to become touching with the last selected object.",
    "Parallel": "Constrains the direction vectors of selected objects to become parallel with the direction vector of the last selected object.",
    "Concentric": "Constrains selected circular or elliptical edges to become concentric with the last selected circular or elliptical edge.",
    "Distance": "Defines a 3D distance constraint between two objects.",
    "Bond": "Constrains objects together so they move as a rigid set.",
    "Auto Align": "Constrains selected objects to become touching or aligned with each other.",
    "Align": "Constrains selected objects to become aligned with the last selected object.",
    "Perpendicular": "Constrains the direction vectors of selected objects to become perpendicular with the direction vector of the last selected object.",
    "Align/Lock": "Constrains the axes of selected objects to become aligned with the axis of the last selected object and locks the rotation about the axis.",
    "Angle": "Defines an angle constraint between two objects, optionally through an axis.",
    "Center": "Centers one or two objects between a pair of objects, or centers a pair of objects along another object.",
}

#: Manipulator > Snap Options gallery (named tooltips).
MOVE_COMPONENT_SNAP_OPTIONS = (
    "End Point", "Midpoint", "Control Point",
    "Defining Point", "Intersection", "Arc Center",
    "Existing Point", "Point on Curve", "Point on Face",
    "Point on Bounded Grid", "Enable Snap Point",
)

#: Title-bar gear menu entries observed on NX 2606.
MOVE_COMPONENT_GEAR_ITEMS = (
    "Move Component (Less)",
    "Move Component (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: Status bar prompts observed while the command runs.
MOVE_COMPONENT_PROMPTS = {
    "pick": "Select components to move",
    "manipulator": "Drag a handle or select a handle for direct entry; use Alt key to turn off snapping",
    "origin": "Translate origin",
    "infer_vector": "Select objects to infer vector",
    "choose_motion": "Choose a move type",
    "unapplied": "You have unapplied changes.",
}

_VECTOR_ROWS = ("Specify Vector", "Specify From Vector", "Specify To Vector")
_POINT_ROWS = ("Specify Axis Point", "Specify Pivot Point", "Specify From Point",
               "Specify To Point", "Specify Start Point", "Specify End Point")
_CSYS_ROWS = ("Specify From CSYS", "Specify To CSYS")


def _is_main_window(window: Window | None) -> bool:
    return (window is not None and window.title.strip() == MOVE_COMPONENT_TITLE
            and window.rect.height > 200)


def _current_main_window() -> Window | None:
    found = [w for w in windows()
             if w.process == "ugraf.exe" and _is_main_window(w)]
    return found[0] if found else None


class MoveComponentSelection(TrimSelection):
    """The top-level ``Select Component (n)`` picker of Component to Move."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        rows = [item for item in source
                if _label_key(item.text).startswith(_label_key("Select Component"))
                and "(" in item.text]
        rows.sort(key=lambda item: (item.y, item.x))
        if not rows:
            raise LookupError("Move Component selection row not found")
        return rows[0]

    def count(self) -> int:
        return max(0, _count_of(self.row().text, self.prefix))


class MoveComponentOrientation(_TrimPart):
    """The Dynamic ``Specify Orientation`` row (required; icon on the right).

    Clicking the row's icon (the right-most oracle button of the row) places
    the manipulator at the selection.  The row is *not* a check box: the
    required red asterisk disappears and a green tick appears once the
    orientation has been specified.
    """

    LABEL = "Specify Orientation"

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _label_key(item.text.lstrip(_CHECK_MARKS + "* ").strip())
                   == _label_key(self.LABEL)]
        if not matches:
            raise LookupError("Specify Orientation row not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def required(self) -> bool:
        """True when the row still carries the red required asterisk."""
        try:
            line = self.line()
        except LookupError:
            return False
        text = line.text.strip()
        if "*" in text:
            return True
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        # the required asterisk is red at the left inside the row
        hits = 0
        x = int(self.window.rect.x + 6)
        for y in range(line.y, line.y + max(3, line.height)):
            try:
                r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
            except Exception:
                continue
            if r > 140 and g < 110 and b < 110:
                hits += 1
        return hits >= 3

    def point(self) -> tuple[int, int]:
        line = self.line()
        return (int(self.window.rect.x + self.window.rect.width - 27),
                self._row_y(line))

    def place(self) -> None:
        """Click the orientation icon to place the Dynamic manipulator."""
        self.window.focus()
        self.op.click(*self.point())
        self.op.wait(3.0)


class MoveComponentTransform(_TrimPart):
    """The Transform group: Motion, rows, values, Reference, Dynamic."""

    def __init__(self, dialog: "MoveComponentDialog") -> None:
        super().__init__(dialog)
        self.motion = MoveObjectChoice(dialog, "Motion",
                                       MOVE_COMPONENT_MOTIONS, y_span=380)
        self.orientation = MoveComponentOrientation(dialog)
        self.handles_only = MoveObjectCheck(dialog, "Move Handles Only")
        self.reference = MoveObjectChoice(dialog, "Reference",
                                          MOVE_COMPONENT_REFERENCES, y_span=110)
        self.reverse_direction = _RowButton(dialog, "Reverse Direction")
        self.constraints = MoveComponentConstraints(dialog)

    # ------------------------------------------------------------ motion
    def mode(self) -> str | None:
        return self.motion.mode()

    def set_mode(self, name: str) -> str:
        match = _canonical(str(name), MOVE_COMPONENT_MOTIONS)
        if match is None:
            raise ValueError("unknown Move Component motion: %r" % name)
        if self.motion.mode() != match:
            self.motion.open_menu().choose(match)
            self.op.wait(1.0)
            self.dialog.refresh()
        return match

    set_motion = set_mode

    def toggle_shortcuts(self) -> None:
        menu = self.motion.open_menu()
        keys = " | ".join(menu.items)
        if "Hide Shortcuts" in keys:
            menu.choose("Hide Shortcuts")
        elif "Show Shortcuts" in keys:
            menu.choose("Show Shortcuts")
        else:
            menu.close()
            raise LookupError("Motion shortcuts toggle not found")
        self.op.wait(0.8)

    def row_labels(self) -> list[str]:
        labels: list[str] = []
        for line in sorted(self.lines(), key=lambda l: l.y):
            text = line.text.strip().lstrip(_CHECK_MARKS + "*X ").strip()
            if text.lower().startswith(("specify ", "select ")) and text not in labels:
                labels.append(text)
        return labels

    def row(self, label: str) -> MoveObjectRow:
        return MoveObjectRow(self.dialog, label)

    def vector_row(self, label: str = "Specify Vector") -> MoveObjectRow:
        return MoveObjectRow(self.dialog, label)

    def point_row(self, label: str) -> MoveObjectRow:
        return MoveObjectRow(self.dialog, label)

    def csys_row(self, label: str) -> MoveObjectRow:
        return MoveObjectRow(self.dialog, label)

    def value(self, label: str) -> MoveObjectValue:
        return MoveComponentValue(self.dialog, label)

    # --------------------------------------------------------- convenience
    def distance(self) -> MoveObjectValue:
        return self.value("Distance")

    def angle(self) -> MoveObjectValue:
        return self.value("Angle")

    def delta(self, axis: str) -> MoveObjectValue:
        if axis.upper() not in ("XC", "YC", "ZC"):
            raise ValueError("Delta XYZ axis must be XC, YC or ZC")
        return self.value(axis.upper())


class MoveComponentValue(MoveObjectValue):
    """A numeric field of Move Component (Distance, Angle, XC/YC/ZC)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(self.label)
        source = self.lines() if lines is None else list(lines)
        left = self.window.rect.x + 100
        matches = []
        for item in source:
            text = _label_key(item.text)
            if text == wanted and item.x < left:
                matches.append(item)
            elif text.endswith(wanted) and item.x < left:
                # OCR may merge the X clear button: "X Distance"
                head = text[: -len(wanted)]
                if head and all(ch in "x✓√✔" for ch in head):
                    matches.append(item)
        matches.sort(key=lambda item: (item.y, item.x))
        if matches:
            return matches[0]
        raise LookupError("Move Component value %r not found" % self.label)


class MoveComponentCopy(_TrimPart):
    """The Copy group of Move Component."""

    HEADER = "Copy"

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _label_key(item.text.lstrip("▸▾▶▼ ").strip()) == _label_key(self.HEADER)]
        if not matches:
            raise LookupError("Copy group not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def expanded(self) -> bool:
        try:
            return self.find("Mode", exact=True) is not None
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.9)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def toggle(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.8)

    def mode(self) -> str | None:
        self.expand()
        choice = MoveObjectChoice(self.dialog, "Mode",
                                  MOVE_COMPONENT_COPY_MODES, y_span=120)
        return choice.mode()

    def set_mode(self, name: str) -> str:
        match = _canonical(str(name), MOVE_COMPONENT_COPY_MODES)
        if match is None:
            raise ValueError("unknown Copy mode: %r" % name)
        self.expand()
        choice = MoveObjectChoice(self.dialog, "Mode",
                                  MOVE_COMPONENT_COPY_MODES, y_span=120)
        if choice.mode() != match:
            choice.open_menu().choose(match)
            self.op.wait(1.2)
            self.dialog.refresh()
        return match

    @property
    def create_copy(self) -> "_RowButton":
        """The Manual Copy ``Create Copy`` button."""
        self.expand()
        return _RowButton(self.dialog, "Create Copy")

    # ------------------------------------------------------- sub-groups
    def expand_group(self, label: str) -> None:
        header = self.find(label, exact=True)
        self.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.9)

    def components_to_copy(self) -> None:
        self.expand_group("Components to Copy")

    def selection_after_copy(self) -> None:
        self.expand_group("Selection After Copy")

    def intermediate_copies(self) -> None:
        self.expand_group("Intermediate Copies")

    def repeat_transformation(self) -> None:
        self.expand_group("Repeat Transformation")

    def components_mode(self) -> str | None:
        self.expand()
        self.components_to_copy()
        choice = MoveObjectChoice(self.dialog, "Components",
                                  MOVE_COMPONENT_COMPONENTS_TO_COPY, y_span=110)
        return choice.mode()

    def set_components_mode(self, name: str) -> str:
        match = _canonical(str(name), MOVE_COMPONENT_COMPONENTS_TO_COPY)
        if match is None:
            raise ValueError("unknown Components mode: %r" % name)
        self.expand()
        self.components_to_copy()
        choice = MoveObjectChoice(self.dialog, "Components",
                                  MOVE_COMPONENT_COMPONENTS_TO_COPY, y_span=110)
        if choice.mode() != match:
            choice.open_menu().choose(match)
            self.op.wait(1.2)
            self.dialog.refresh()
        return match

    def maintain_selection(self) -> None:
        """Choose ``Maintain Component Selection`` after a copy."""
        self.selection_after_copy()
        self.window.focus()
        self.op.click(*self.find("Maintain Component Selection").center)
        self.op.wait(0.7)

    def change_selection_to_copied(self) -> None:
        """Choose ``Change Selection to Copied Components`` after a copy."""
        self.selection_after_copy()
        self.window.focus()
        self.op.click(*self.find("Change Selection to Copied Components").center)
        self.op.wait(0.7)

    def total_copies(self) -> MoveComponentValue:
        self.expand()
        self.intermediate_copies()
        return MoveComponentValue(self.dialog, "Total Number of Copies")

    def selection_after_choices(self) -> tuple[str, ...]:
        return MOVE_COMPONENT_SELECTION_AFTER_COPY


class MoveComponentSettings(_TrimPart):
    """The Settings group: Move Selected Components Only, Animation Steps."""

    HEADER = "Settings"

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _label_key(item.text.lstrip("▸▾▶▼ ").strip()) == _label_key(self.HEADER)]
        if not matches:
            raise LookupError("Settings group not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def expanded(self) -> bool:
        try:
            return self.find("Animation Steps", exact=True) is not None
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.9)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    @property
    def move_selected_components_only(self) -> MoveObjectCheck:
        return MoveObjectCheck(self.dialog, "Move Selected Components Only")

    def animation_steps(self) -> MoveComponentValue:
        self.expand()
        return MoveComponentValue(self.dialog, "Animation Steps")

    def states(self) -> dict[str, bool]:
        self.expand()
        return {
            "Move Selected Components Only":
                self.move_selected_components_only.checked(),
        }


class MoveComponentConstraints(_TrimPart):
    """The By Constraints ``Constraint Type`` gallery (two rows of six icons).

    The icons are addressed by their fixed cell positions inside the dialog:

        columns: relative x = 29, 74, 109, 145, 182, 220
        rows:    relative y = Constraint Type row + 31 / + 68

    (measured on the 322 px wide dialog, 1832x1026 screen).
    """

    _COLUMNS = (29, 74, 109, 145, 182, 220)
    _ROW_OFFSETS = (31, 68)

    def label_line(self) -> "OcrLine":
        return self.find("Constraint Type", exact=True)

    def point(self, name: str) -> tuple[int, int]:
        try:
            index = MOVE_COMPONENT_CONSTRAINTS.index(name)
        except ValueError as exc:
            raise ValueError("unknown constraint type: %r" % name) from exc
        row, col = divmod(index, 6)
        label = self.label_line()
        rect = self.window.rect
        return (int(rect.x + self._COLUMNS[col]),
                int(self._row_y(label) + self._ROW_OFFSETS[row]))

    def choose(self, name: str) -> None:
        self.window.focus()
        self.op.click(*self.point(name))
        self.op.wait(0.8)

    def names(self) -> tuple[str, ...]:
        return MOVE_COMPONENT_CONSTRAINTS


class MoveComponentManipulator(_TrimPart):
    """The Dynamic manipulator and its numeric X/Y/Z HUD.

    The HUD is the small floating box next to the manipulator; its three
    cells hold the manipulator origin coordinates.  The HUD only exists
    while the manipulator is placed (``Specify Orientation`` clicked).
    """

    _NUM = re.compile(r"([-+]?\d+(?:\.\d+)?)")

    def hud_lines(self) -> list["OcrLine"]:
        rect = self.window.rect
        out = []
        for line in self.op.ocr(full_screen=True):
            if line.center[1] <= rect.y + rect.height:
                continue
            text = line.text.strip()
            if text.lower().endswith("mm") and self._NUM.search(text):
                out.append(line)
        out.sort(key=lambda l: (l.center[1], l.center[0]))
        return out

    def hud_values(self) -> dict[str, float]:
        """Return the HUD origin as ``{"X": .., "Y": .., "Z": ..}``."""
        values: list[float] = []
        for line in self.hud_lines():
            match = self._NUM.search(line.text.replace("C mm", " mm"))
            if match is None:
                continue
            values.append(float(match.group(1)))
        if len(values) < 3:
            # X can be OCR-garbled while the cell is selected; the caller
            # may read only Y/Z (len == 2).
            if len(values) == 2:
                return {"X": float("nan"), "Y": values[0], "Z": values[1]}
            raise LookupError("manipulator HUD not visible")
        return {"X": values[0], "Y": values[1], "Z": values[2]}

    def active(self) -> bool:
        try:
            self.hud_values()
            return True
        except LookupError:
            return False

    def enter(self, value: float | int | str, *, axis: str = "X",
              settle: float = 2.0) -> None:
        """Type into the HUD cell.

        Right after ``Specify Orientation`` the X cell is preselected, so
        ``enter(225.6)`` replaces it directly.  For another cell, click the
        cell first (which only places the caret) — typing then appends; the
        caller should use :meth:`click_cell` + backspaces when needed.
        """
        lines = self.hud_lines()
        if not lines:
            raise RuntimeError("manipulator HUD is not visible")
        if axis.upper() != "X":
            index = {"X": 0, "Y": 1, "Z": 2}[axis.upper()]
            if len(lines) > index:
                self.window.focus()
                self.op.click(*lines[index].center)
                self.op.wait(0.4)
        self.op.type_text(str(value))
        self.op.wait(0.3)
        self.op.key("enter")
        self.op.wait(settle)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *,
             settle: float = 1.5) -> None:
        """Drag a manipulator handle between two screen points."""
        self.op.drag(x1, y1, x2, y2)
        self.op.wait(settle)

    def open_snap_options(self, point: tuple[int, int] = (1085, 232)) -> None:
        """Open the floating manipulator toolbar's Snap Options gallery."""
        self.op.click(*point)
        self.op.wait(1.0)


class _RowButton(_TrimPart):
    """A plain clickable row of the dialog (Reverse Direction, Create Copy)."""

    def __init__(self, dialog: "MoveComponentDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, exact=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.line().center)
        self.op.wait(0.8)


class MoveComponentConfirm(_TrimPart):
    """The ``You have unapplied changes.`` confirmation window."""

    KEEP = "Keep Changes"
    DISCARD = "Discard Changes"

    def present(self) -> bool:
        try:
            return self.find("Discard Changes", contains=True) is not None
        except LookupError:
            return False

    def keep(self) -> None:
        """Keep the pending motion and close the command."""
        self.window.focus()
        self.op.click(*self.find(self.KEEP, contains=True).center)
        self.op.wait(1.5)

    def discard(self) -> None:
        """Discard the pending motion and close the command."""
        self.window.focus()
        self.op.click(*self.find(self.DISCARD, contains=True).center)
        self.op.wait(1.5)


class MoveComponentDialog(TrimDialog):
    """The whole NX 2606 Move Component dialog and its group objects."""

    TITLE = MOVE_COMPONENT_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        if window is None:
            window = _current_main_window()
        if window is None:
            raise RuntimeError("Move Component dialog is not open")
        self.op = op
        self.window = window
        self.component = MoveComponentSelection(
            self, "Select Component", "SelectComponent")
        self.transform = MoveComponentTransform(self)
        self.copy = MoveComponentCopy(self)
        self.settings = MoveComponentSettings(self)
        self.footer = MoveObjectFooter(self)
        self.dialog_options = MoveObjectDialogOptions(self)
        self.manipulator = MoveComponentManipulator(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "MoveComponentDialog":
        """Return the open Move Component dialog, opening it when needed."""
        existing = _current_main_window()
        if existing is None:
            op.focus()
            op.wait(0.3)
            lines = op.ocr(full_screen=True)
            tab = next((item for item in lines
                        if item.text.strip() == "Assemblies"
                        and item.center[1] < 70), None)
            if tab is not None:
                op.click(*tab.center)
                op.wait(1.2)
            button = next((item for item in op.ocr(full_screen=True)
                           if _label_key(item.text) == _label_key("Move Component")
                           and 45 <= item.center[1] <= 115
                           and 60 <= item.center[0] <= 1200), None)
            if button is None:
                # fallback: Ctrl+Space command search
                results = op.search("Move Component", settle=1.2, timeout=8.0)
                hit = next((item for item in results
                            if _label_key(item.name) == _label_key("Move Component")), None)
                if hit is None:
                    op.key("escape")
                    raise LookupError("Move Component was not found in the ribbon or search")
                op.click(*hit.center)
            else:
                op.click(*button.center)
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = _current_main_window()
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Move Component dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return _current_main_window() is not None

    def refresh(self) -> None:
        window = _current_main_window()
        if window is not None:
            self.window = window
        else:
            # keep the window handle; callers that need liveness check exists()
            self.op.wait(0.2)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            try:
                lines = self.op.ocr(window=self.window)
            except Exception:
                lines = []
            rows = [item for item in lines
                    if _label_key(item.text) == _label_key("Component to Move")]
            if rows:
                return lines
            self.op.wait(0.3)
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return "\n".join(item.text for item in self.read_lines())

    # ------------------------------------------------------------ actions
    def select_component(self, x: int, y: int) -> int:
        return self.component.select_at(x, y)

    add_component = select_component

    def clear_components(self) -> None:
        self.component.clear()

    def motion(self) -> str | None:
        return self.transform.mode()

    def set_motion(self, name: str) -> str:
        return self.transform.set_mode(name)

    def cancel(self) -> None:
        self.footer.cancel()

    def cancel_and_confirm(self, *, keep: bool) -> bool:
        """Click Cancel; answer the unapplied-changes confirmation if shown.

        Returns True when the confirmation was shown and answered.
        """
        self.footer.cancel()
        self.op.wait(0.8)
        confirm_window = next((w for w in windows()
                               if w.process == "ugraf.exe"
                               and w.title.strip() == self.TITLE
                               and w.rect.width < 500 and w.rect.height < 200), None)
        if confirm_window is None:
            return False
        confirm = MoveComponentConfirm(self, confirm_window)
        if not confirm.present():
            return False
        if keep:
            confirm.keep()
        else:
            confirm.discard()
        return True


def open_move_component(op: "NXOperator", *, timeout: float = 30.0) -> MoveComponentDialog:
    """Convenience wrapper: :meth:`MoveComponentDialog.open`."""
    return MoveComponentDialog.open(op, timeout=timeout)
