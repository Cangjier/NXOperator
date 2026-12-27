"""Objects for the NX 2606 **Bridge Curve** dialog.

Bridge Curve lives on the Curve ribbon (Curve > Derived > Bridge) and is a
docked 322 px window at the right edge of the NX 2606 main window.  The
wrapper exposes every observed control as an object::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    bridge = op.open_bridge_curve()
    bridge.start_object.select_curve(650, 870)   # real viewport pick
    bridge.end_object.select_curve(1080, 366)
    bridge.connectivity.expand()
    bridge.connectivity.tab("End")
    bridge.connectivity.continuity.set_mode("G2 (Curvature)")
    bridge.shape_control.method.set_mode("Depth and Skew")
    bridge.shape_control.depth.set(35)
    bridge.footer.ok()

Everything is real UI input (OCR + pointer + keyboard); no NX SDK is used.

Observed dialog layout of NX 2606 (1832x1026 screen, dialog at x=1475):

* **Start Object** - radio ``Section`` / ``Object``; selection row
  ``Select Curve (n)`` (Section) or ``Select Object (n)`` (Object); clear
  ``X`` and the ``...`` object-options button.
* **End Object** - radio ``Section`` / ``Object`` / ``Datum`` / ``Vector``;
  row ``Select Curve (n)`` / ``Select Object (n)`` / ``Specify Vector``.
* **Connectivity** - expandable.  Tabs ``Start`` / ``End``; ``Continuity``
  dropdown (G0 Position, G1 Tangent, G2 Curvature, G3 Flow); ``Position``
  (``Location`` dropdown: Arc Length, % Arc Length, % Parameter, Through
  Point; ``% Value``); ``Direction`` (Tangent / Perpendicular, ``Reverse
  Direction`` button).  Present while either end is a section;
  hidden while the end is Datum or Vector.
* **Constraint Faces** - expandable ``Select Face (n)`` row.
* **Radius Constraint** - expandable ``Method`` dropdown.  It is disabled
  (grey, value ``None``, menu does not open) while the sections are curves;
  the min/max radius methods require face/edge sections.
* **Shape Control** - ``Method`` dropdown (Tangent Magnitude / Depth and
  Skew / Template Curve).  Tangent Magnitude shows ``Start`` / ``End``
  magnitude fields with sliders; Depth and Skew shows ``Depth`` / ``Skew``;
  Template Curve shows a ``Select Curve (n)`` row.  When End is Datum or
  Vector the group shows Depth and Skew only.
* **Settings** - expandable: ``Associative``, ``Use Nearest Point on
  Section``, ``Distance Tolerance`` (0.010 mm default).
* **Microposition** - expandable: ``Rate: 25%`` check box plus slider.
* **Footer** - ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu (Dialog Options with Less/More, Hide Collapsed
  Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset,
  Help), undo icon, Help, Close.
* **HUD** - viewport selection HUD: rule dropdown (Single Curve, Connected
  Curves, Tangent Curves, Feature Curves, Face Edges, Sheet Edges, Body
  Edges), tangent shortcut icons and ``...`` selection options
  (Selection Scene Bar, Selection Group, Reset Scene Bar, Customize...,
  Ctrl+1).  A floating ``% Value`` handle HUD is shown for the active
  tangent.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TRIM_GEAR_ITEMS,
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _menu_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "BRIDGE_CURVE_TITLE",
    "BRIDGE_CURVE_START_MODES",
    "BRIDGE_CURVE_END_MODES",
    "BRIDGE_CURVE_CONTINUITY",
    "BRIDGE_CURVE_LOCATIONS",
    "BRIDGE_CURVE_DIRECTIONS",
    "BRIDGE_CURVE_SHAPE_METHODS",
    "BRIDGE_CURVE_HUD_RULES",
    "BRIDGE_CURVE_HUD_OPTIONS",
    "BRIDGE_CURVE_GEAR_ITEMS",
    "BridgeCurveDialog",
    "BridgeCurveObject",
    "BridgeCurveConnectivity",
    "BridgeCurveConstraintFaces",
    "BridgeCurveRadiusConstraint",
    "BridgeCurveShapeControl",
    "BridgeCurveSettings",
    "BridgeCurveMicroposition",
    "BridgeCurveHud",
    "BridgeCurveDialogOptions",
    "BridgeCurveFooter",
]

BRIDGE_CURVE_TITLE = "Bridge Curve"

#: Start Object radio options.
BRIDGE_CURVE_START_MODES = ("Section", "Object")
#: End Object radio options.
BRIDGE_CURVE_END_MODES = ("Section", "Object", "Datum", "Vector")
#: Connectivity > Continuity dropdown, in NX 2606 order.
BRIDGE_CURVE_CONTINUITY = (
    "G0 (Position)",
    "G1 (Tangent)",
    "G2 (Curvature)",
    "G3 (Flow)",
)
#: Connectivity > Position > Location dropdown.
BRIDGE_CURVE_LOCATIONS = (
    "Arc Length",
    "% Arc Length",
    "% Parameter",
    "Through Point",
    "Show Shortcuts",
)
#: Connectivity > Direction radio options.
BRIDGE_CURVE_DIRECTIONS = ("Tangent", "Perpendicular")
#: Shape Control > Method dropdown.
BRIDGE_CURVE_SHAPE_METHODS = (
    "Tangent Magnitude",
    "Depth and Skew",
    "Template Curve",
)
#: HUD rule dropdown (selection filter) of the Start/End section rows.
BRIDGE_CURVE_HUD_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Sheet Edges",
    "Body Edges",
)
#: HUD ``...`` selection options menu.
BRIDGE_CURVE_HUD_OPTIONS = (
    "Selection Scene Bar",
    "Selection Group",
    "Reset Scene Bar",
    "Customize...",
)
#: Title-bar gear menu items (same vocabulary as the Trim Body dialog).
BRIDGE_CURVE_GEAR_ITEMS = (
    "Dialog Options",
    "Less",
    "More",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_RADIO_STEP = 62  # px between Start/End Object radio circles at 1832 px width


class _BridgePart(_TrimPart):
    """Base for Bridge Curve dialog groups."""


class BridgeChoice(TrimChoice):
    """A dropdown that picks its label line by index (-1 = last on screen)."""

    def __init__(self, dialog: "BridgeCurveDialog", label: str,
                 values: Sequence[str] | None = None, *,
                 index: int = 0, contains: bool = False,
                 y_span: int = 320) -> None:
        super().__init__(dialog, label, values, occurrence=0, y_span=y_span)
        self.index = index
        self.contains_flag = contains

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if (wanted in _label_key(line.text)
                       if self.contains_flag
                       else _label_key(line.text) == wanted)]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Bridge Curve label %r not found" % self.label)
        try:
            return matches[self.index]
        except IndexError as error:
            raise LookupError("Bridge Curve label %r not found" % self.label) from error

    def open_menu(self) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.label_line(lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(line.y, y_span=self.y_span, x_frac=0.40)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=self.y_span, x_frac=0.40)
        if not popup:
            raise LookupError("Bridge Curve menu for %r did not open" % self.label)
        return TrimMenu(self.dialog, line.y, popup,
                        (self.window.rect.x + 40, self.window.rect.y + 12))

    def set_mode(self, mode: str) -> None:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        self.open_menu().choose(name)
        self.op.wait(0.6)


class BridgeNumber(_BridgePart):
    """A numeric field in the dialog (Start/End, Depth, Skew, % Value...)."""

    def __init__(self, dialog: "BridgeCurveDialog", label: str, *,
                 below: str | None = None, last: bool = False,
                 occurrence: int = 0, contains: bool = False,
                 value_index: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.below = below
        self.last = last
        self.occurrence = occurrence
        self.contains = contains
        self.value_index = value_index

    def candidates(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if (wanted in _label_key(line.text) if self.contains
                       else _label_key(line.text) == wanted)]
        if self.below is not None:
            anchor = super().find(self.below, lines=source, contains=True)
            matches = [line for line in matches if line.y > anchor.y + 4]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches = self.candidates(lines=source)
        if not matches:
            raise LookupError("Bridge Curve field %r not found" % self.label)
        if self.last:
            return matches[-1]
        try:
            return matches[self.occurrence]
        except IndexError as error:
            raise LookupError("Bridge Curve field %r not found" % self.label) from error

    def value_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        line = self.line(lines=source)
        candidates = [item for item in self._same_row(line, lines=source)
                      if item.x > line.x + 40 and _first_number(item.text) is not None]
        candidates.sort(key=lambda item: item.x)
        if len(candidates) <= self.value_index:
            return None
        return candidates[self.value_index]

    def value(self) -> float | None:
        line = self.value_line()
        if line is None:
            return None
        return _first_number(line.text)

    def set(self, value: float | int | str, *, settle: float = 0.4) -> None:
        line = self.line()
        self.window.focus()
        self.op.double_click(line.x + 197, self._row_y(line))
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        # Tab commits the value and leaves the dialog open; Enter in these
        # slider fields closes the command in NX 2606.
        self.op.chord("tab")
        self.op.wait(settle)


class BridgeShapeField(_BridgePart):
    """A numeric Shape Control field selected by position.

    The Start/End labels are sometimes OCR'd as "Pud"/"?" and Depth/Skew swap
    rows with the Method, so the two numeric value boxes of the Shape Control
    group are located in reading order instead of by label.
    """

    HEADERS = ("Settings", "Microposition", "Constraint Faces",
               "Radius Constraint", "Connectivity")

    def __init__(self, dialog: "BridgeCurveDialog", ordinal: int) -> None:
        super().__init__(dialog)
        self.ordinal = ordinal

    def region(self, *,
               lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        head = super().find("Shape Control", lines=source)
        limits = [line.y for line in source
                  if line.y > head.y
                  and _label_key(line.text) in {_label_key(h) for h in self.HEADERS}]
        bottom = min(limits) if limits else head.y + 220
        numbers = []
        for line in source:
            if not (head.y < line.y < bottom):
                continue
            if line.x <= self.window.rect.x + 100:
                continue
            text = line.text.strip()
            if re.fullmatch(r"-?\d+(?:\.\d+)?", text):
                numbers.append(line)
        numbers.sort(key=lambda item: (item.y, item.x))
        return numbers

    def value_line(self) -> "OcrLine":
        numbers = self.region()
        if self.ordinal >= len(numbers):
            raise LookupError("Shape Control value row not found")
        return numbers[self.ordinal]

    def value(self) -> float | None:
        return _first_number(self.value_line().text)

    def set(self, value: float | int | str, *, settle: float = 0.4) -> None:
        line = self.value_line()
        self.window.focus()
        self.op.double_click(*line.center)
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        # Tab commits the value and leaves the dialog open; Enter in these
        # slider fields closes the command in NX 2606.
        self.op.chord("tab")
        self.op.wait(settle)


class BridgeCheck(_BridgePart):
    """A check box in the Bridge Curve dialog."""

    def __init__(self, dialog: "BridgeCurveDialog", label: str, *,
                 contains: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.contains = contains

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=self.contains, lines=lines)

    def checked(self) -> bool:
        return self._checkbox_checked(self.line())

    def toggle(self) -> None:
        line = self.line()
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.6)

    def set(self, checked: bool) -> None:
        if self.checked() != bool(checked):
            self.toggle()


class BridgeFold(_BridgePart):
    """A collapsible group header (Connectivity, Settings, ...)."""

    def __init__(self, dialog: "BridgeCurveDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, lines=lines)

    def click(self) -> None:
        line = self.header()
        # The disclosure triangle sits ~11 px left of the OCR text box.
        self.window.focus()
        self.op.click(line.x - 10, self._row_y(line))
        self.op.wait(1.0)


class BridgeCurveSelection(TrimSelection):
    """A selection row identified by its label; Start and End rows share
    the same ``Select Curve (n)`` label, so ``row_index`` picks the row."""

    def __init__(self, dialog: "BridgeCurveDialog", label: str,
                 row_index: int = 0) -> None:
        super().__init__(dialog, label)
        self.row_index = row_index

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if wanted in _label_key(line.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Bridge Curve selection %r not found" % self.label)
        try:
            return matches[self.row_index]
        except IndexError as error:
            raise LookupError(
                "Bridge Curve selection %r not found" % self.label) from error


class BridgeCurveObject(_BridgePart):
    """Start Object or End Object group: radio mode and selection row."""

    def __init__(self, dialog: "BridgeCurveDialog", header: str,
                 options: Sequence[str]) -> None:
        super().__init__(dialog)
        self.header = header
        self.options = tuple(options)
        self._mode = self.options[0]

    def mode(self) -> str:
        """Read the selected radio by sampling the radio buttons.

        NX remembers the radio between invocations, so the stored value can
        be stale after the dialog is reopened.  The selected radio paints a
        filled inner dot; the others are hollow rings.
        """
        try:
            row = self._option_row()
            shot = self.op.screenshot(window=self.window)
            scores: list[int] = []
            for index in range(len(self.options)):
                cx = row.x - 5 + index * _RADIO_STEP
                cy = self._row_y(row)
                hits = 0
                # The selected radio paints a filled dot in its centre; an
                # unselected radio is an empty ring, so sample only 3x3 at
                # the centre.
                for dy in range(-1, 2):
                    for dx in range(-1, 2):
                        r, g, b = shot.pixel(cx - shot.rect.x + dx,
                                             cy - shot.rect.y + dy)
                        if r < 170 and g < 170 and b < 170:
                            hits += 1
                scores.append(hits)
            best = max(range(len(scores)), key=lambda i: scores[i])
            self._mode = self.options[best]
        except Exception:
            pass
        return self._mode

    def _option_row(self, *,
                    lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        head = super().find(self.header, lines=source)
        candidates = [line for line in source
                      if head.y < line.y < head.y + 45
                      and "section" in _label_key(line.text)]
        if not candidates:
            raise LookupError("%s radio row not found" % self.header)
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0]

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(str(mode).strip(), self.options)
        if canonical is None:
            raise ValueError("unknown %s mode: %r" % (self.header, mode))
        row = self._option_row()
        index = self.options.index(canonical)
        self.window.focus()
        self.op.click(row.x - 5 + index * _RADIO_STEP, self._row_y(row))
        self.op.wait(1.0)
        self._mode = canonical

    def selection_label(self) -> str:
        if self.header == "Start Object":
            return "Select Curve" if self._mode == "Section" else "Select Object"
        if self._mode == "Section":
            return "Select Curve"
        if self._mode == "Vector":
            return "Specify Vector"
        return "Select Object"

    @property
    def selection(self) -> "BridgeCurveSelection":
        return BridgeCurveSelection(
            self.dialog, self.selection_label(),
            row_index=(0 if self.header == "Start Object" else -1))

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.selection.select_at(x, y, settle=settle)

    def select_curve(self, x: int, y: int, *, settle: float = 1.0) -> int:
        if self._mode != "Section":
            self.set_mode("Section")
        return self.select_at(x, y, settle=settle)

    def count(self) -> int:
        try:
            return self.selection.count()
        except LookupError:
            return 0

    def clear(self) -> None:
        self.selection.clear()

    def specify_vector(self) -> None:
        """Activate the End Object ``Specify Vector`` row."""
        self.dialog.find("Specify Vector", contains=True)
        self.selection.activate()


class BridgeCurveConnectivity(_BridgePart):
    """Connectivity group: Start/End tabs, continuity, position, direction."""

    HEADER = "Connectivity"

    def __init__(self, dialog: "BridgeCurveDialog") -> None:
        super().__init__(dialog)
        self.fold = BridgeFold(dialog, self.HEADER)
        self.continuity = BridgeChoice(
            dialog, "Continuity", BRIDGE_CURVE_CONTINUITY, index=0, y_span=200)
        self.location = BridgeChoice(
            dialog, "Location", BRIDGE_CURVE_LOCATIONS, index=0, y_span=260)
        self.percent = BridgeNumber(
            dialog, "% Value", below=self.HEADER, last=True)

    def header(self) -> "OcrLine":
        return self.fold.header()

    _CHILD_KEYS = ("continuity", "location", "direction", "arc length",
                   "% arc length", "through point", "% parameter", "tangent",
                   "perpendicular", "reversedirection")

    def expanded(self) -> bool:
        source = self.lines()
        head = self.fold.header(lines=source)
        return any(_label_key(line.text) in self._CHILD_KEYS
                   and head.y < line.y < head.y + 300 for line in source)

    def expand(self) -> None:
        if self.expanded():
            return
        self.fold.click()
        for _ in range(6):
            if self.expanded():
                return
            self.op.wait(0.4)

    def collapse(self) -> None:
        if self.expanded():
            self.fold.click()

    def _tab_lines(self, name: str, *,
                   lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        head = self.fold.header(lines=source)
        cont = [line for line in source
                if _label_key(line.text) == "continuity" and line.y > head.y]
        if not cont:
            raise LookupError("Connectivity group is collapsed")
        top = min(item.y for item in cont)
        return [line for line in source
                if head.y < line.y < top and _label_key(line.text) == _label_key(name)]

    def tab(self, name: str) -> None:
        hits = self._tab_lines(name)
        if not hits:
            raise LookupError("Connectivity tab %r not found" % name)
        self.window.focus()
        self.op.click(*hits[0].center)
        self.op.wait(0.8)

    def direction_option(self, name: str) -> "OcrLine":
        canonical = _canonical(str(name).strip(), BRIDGE_CURVE_DIRECTIONS)
        if canonical is None:
            raise ValueError("unknown direction: %r" % name)
        source = self.lines()
        head = self.fold.header(lines=source)
        matches = [line for line in source
                   if line.y > head.y
                   and (_label_key(line.text) == "tangent"
                        or _label_key(line.text) == "perpendicular")]
        # keep those of the Connectivity group only
        cont = [line for line in source
                if _label_key(line.text) == "continuity" and line.y > head.y]
        upper = min((line.y for line in cont), default=head.y + 300)
        matches = [line for line in matches
                   if head.y < line.y < head.y + 260
                   and _label_key(line.text) == ("tangent" if canonical == "Tangent"
                                                  else "perpendicular")]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("direction option %r not found" % name)
        # Prefer the row below the Direction header when several exist.
        direction = [line for line in source if _label_key(line.text) == "direction"
                     and line.y > head.y]
        if direction:
            dy = direction[0].y
            below = [line for line in matches if line.y > dy]
            if below:
                return below[0]
        return matches[0]

    def set_direction(self, name: str) -> None:
        line = self.direction_option(name)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def reverse_direction(self) -> None:
        source = self.lines()
        row = next((line for line in source
                    if _label_key(line.text) == "reversedirection"), None)
        if row is None:
            raise LookupError("Reverse Direction row not found")
        same = self._same_row(row, lines=source)
        right = [item for item in same if item.x > row.x + 120]
        self.window.focus()
        if right:
            self.op.click(*right[-1].center)
        else:
            rect = self.window.rect
            self.op.click(rect.x + rect.width - 22, self._row_y(row))
        self.op.wait(0.8)


class BridgeCurveConstraintFaces(_BridgePart):
    """Constraint Faces group with its Select Face row."""

    HEADER = "Constraint Faces"

    def __init__(self, dialog: "BridgeCurveDialog") -> None:
        super().__init__(dialog)
        self.fold = BridgeFold(dialog, self.HEADER)

    def expanded(self) -> bool:
        try:
            return self.selection.exists()
        except Exception:
            return False

    def expand(self) -> None:
        if self.expanded():
            return
        self.fold.click()
        for _ in range(6):
            if self.expanded():
                return
            self.op.wait(0.4)

    def collapse(self) -> None:
        if self.expanded():
            self.fold.click()

    @property
    def selection(self) -> TrimSelection:
        return TrimSelection(self.dialog, "Select Face")

    def select_at(self, x: int, y: int, **kwargs) -> int:
        return self.selection.select_at(x, y, **kwargs)


class BridgeCurveRadiusConstraint(_BridgePart):
    """Radius Constraint group (Method dropdown; disabled for curves)."""

    HEADER = "Radius Constraint"

    def __init__(self, dialog: "BridgeCurveDialog") -> None:
        super().__init__(dialog)
        self.fold = BridgeFold(dialog, self.HEADER)
        self.method = BridgeChoice(dialog, "Method", None, index=0, y_span=200)

    def expanded(self) -> bool:
        source = self.lines()
        head = self.fold.header(lines=source)
        return any(_label_key(line.text) == "method"
                   and head.y < line.y < head.y + 80 for line in source)

    def expand(self) -> None:
        if self.expanded():
            return
        self.fold.click()
        for _ in range(6):
            if self.expanded():
                return
            self.op.wait(0.4)

    def collapse(self) -> None:
        if self.expanded():
            self.fold.click()

    def open_method_menu(self) -> TrimMenu:
        return self.method.open_menu()

    def set_method(self, name: str) -> None:
        self.method.open_menu().choose(name)
        self.op.wait(0.6)


class BridgeCurveShapeControl(_BridgePart):
    """Shape Control group: Method plus its value rows."""

    HEADER = "Shape Control"

    def __init__(self, dialog: "BridgeCurveDialog") -> None:
        super().__init__(dialog)
        # "Method" is the last Method label (Radius Constraint sits above).
        self.method = BridgeChoice(
            dialog, "Method", BRIDGE_CURVE_SHAPE_METHODS, index=-1, y_span=260)
        self.start = BridgeShapeField(dialog, 0)
        self.end = BridgeShapeField(dialog, 1)
        self.depth = BridgeShapeField(dialog, 0)
        self.skew = BridgeShapeField(dialog, 1)
        self.template_curve = TrimSelection(dialog, "Select Curve")

    def method_value(self) -> str | None:
        return self.method.mode()

    def set_method(self, name: str) -> None:
        self.method.set_mode(name)


class BridgeCurveSettings(_BridgePart):
    """Settings group: Associative, Use Nearest Point, Distance Tolerance."""

    HEADER = "Settings"

    def __init__(self, dialog: "BridgeCurveDialog") -> None:
        super().__init__(dialog)
        self.fold = BridgeFold(dialog, self.HEADER)
        self.associative = BridgeCheck(dialog, "Associative")
        self.use_nearest_point_on_section = BridgeCheck(
            dialog, "Use Nearest Point on Section")
        self.distance_tolerance = BridgeNumber(
            dialog, "Distance Tolerance", below=self.HEADER)

    def expanded(self) -> bool:
        try:
            self.associative.line()
            return True
        except Exception:
            return False

    def expand(self) -> None:
        if self.expanded():
            return
        self.fold.click()
        for _ in range(6):
            if self.expanded():
                return
            self.op.wait(0.4)

    def collapse(self) -> None:
        if self.expanded():
            self.fold.click()


class BridgeCurveMicroposition(_BridgePart):
    """Microposition group: Rate check box and slider."""

    HEADER = "Microposition"

    def __init__(self, dialog: "BridgeCurveDialog") -> None:
        super().__init__(dialog)
        self.fold = BridgeFold(dialog, self.HEADER)
        self.rate = BridgeCheck(dialog, "Rate", contains=True)

    def expanded(self) -> bool:
        try:
            self.rate.line()
            return True
        except Exception:
            return False

    def expand(self) -> None:
        if self.expanded():
            return
        self.fold.click()
        for _ in range(6):
            if self.expanded():
                return
            self.op.wait(0.4)

    def collapse(self) -> None:
        if self.expanded():
            self.fold.click()

    def percent(self) -> int | None:
        line = self.rate.line()
        import re
        match = re.search(r"(\d+)\s*%", line.text)
        return int(match.group(1)) if match else None


class BridgeCurveHud:
    """Viewport selection HUD of the Start/End section rows."""

    BUTTON_DX = 303  # x offset of the ``...`` button from the rule dropdown

    def __init__(self, dialog: "BridgeCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rule_line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in BRIDGE_CURVE_HUD_RULES}
        matches = [line for line in full if _label_key(line.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Bridge Curve selection HUD not visible")
        return matches[0]

    def visible(self) -> bool:
        try:
            self.rule_line()
            return True
        except LookupError:
            return False

    def rule(self) -> str:
        line = self.rule_line()
        return _canonical(line.text, BRIDGE_CURVE_HUD_RULES) or line.text.strip()

    def open_rule_menu(self) -> TrimMenu:
        line = self.rule_line()
        point = (line.x + 70, self.dialog._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in BRIDGE_CURVE_HUD_RULES}
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 240
                 and line.y <= item.y <= line.y + 220
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Bridge Curve HUD rule menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_rule(self, name: str) -> None:
        canonical = _canonical(str(name).strip(), BRIDGE_CURVE_HUD_RULES)
        if canonical is None:
            raise ValueError("unknown HUD rule: %r" % name)
        self.open_rule_menu().choose(canonical)
        self.op.wait(0.6)

    def open_options(self) -> TrimMenu:
        line = self.rule_line()
        point = (line.x + self.BUTTON_DX, self.dialog._row_y(line))
        self.op.click(*point)
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in BRIDGE_CURVE_HUD_OPTIONS}
        popup = [item for item in full
                 if line.x <= item.x <= line.x + 420
                 and line.y <= item.y <= line.y + 260
                 and (_label_key(item.text) in keys
                      or _label_key(item.text).startswith("ctrl"))]
        if not popup:
            raise LookupError("Bridge Curve HUD options menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class BridgeCurveDialogOptions(TrimDialogOptions):
    """Gear menu plus the Dialog Options Less/More submenu."""

    def open_dialog_options_submenu(self) -> TrimMenu:
        menu = self.open_menu()
        try:
            row = menu._line("Dialog Options", exact=True, index=0)
        except LookupError:
            menu.close()
            raise
        self.op.move(*row.center)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if row.x - 20 <= item.x <= row.x + 260
                 and row.y - 20 <= item.y <= row.y + 110
                 and _label_key(item.text) in ("less", "more")]
        if not popup:
            raise LookupError("Dialog Options Less/More submenu did not open")
        return TrimMenu(self.dialog, row.y, popup, row.center)

    def set_dialog_options(self, name: str) -> None:
        self.open_dialog_options_submenu().choose(name)
        self.op.wait(0.6)


class BridgeCurveFooter(TrimFooter):
    """OK / Apply / Cancel.  OK and Apply stay disabled until valid ends."""


class BridgeCurveDialog(TrimDialog):
    """The whole NX 2606 Bridge Curve dialog."""

    TITLE = BRIDGE_CURVE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.start_object = BridgeCurveObject(self, "Start Object",
                                              BRIDGE_CURVE_START_MODES)
        self.end_object = BridgeCurveObject(self, "End Object",
                                            BRIDGE_CURVE_END_MODES)
        self.start = self.start_object
        self.end = self.end_object
        self.connectivity = BridgeCurveConnectivity(self)
        self.constraint_faces = BridgeCurveConstraintFaces(self)
        self.radius_constraint = BridgeCurveRadiusConstraint(self)
        self.shape_control = BridgeCurveShapeControl(self)
        self.settings = BridgeCurveSettings(self)
        self.microposition = BridgeCurveMicroposition(self)
        self.hud = BridgeCurveHud(self)
        self.footer = BridgeCurveFooter(self)
        self.dialog_options = BridgeCurveDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "BridgeCurveDialog":
        """Return the open Bridge Curve dialog, opening it when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Bridge Curve")
            deadline = _now() + max(timeout, 20.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Bridge Curve dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    # ------------------------------------------------------------ selection
    def select_start_curve(self, x: int, y: int, **kwargs) -> int:
        return self.start_object.select_curve(x, y, **kwargs)

    def select_end_curve(self, x: int, y: int, **kwargs) -> int:
        return self.end_object.select_curve(x, y, **kwargs)

    def select_start_point(self, x: int, y: int, **kwargs) -> int:
        self.start_object.set_mode("Object")
        return self.start_object.select_at(x, y, **kwargs)

    def select_end_point(self, x: int, y: int, **kwargs) -> int:
        self.end_object.set_mode("Object")
        return self.end_object.select_at(x, y, **kwargs)

    def select_end_datum(self, x: int, y: int, **kwargs) -> int:
        self.end_object.set_mode("Datum")
        return self.end_object.select_at(x, y, **kwargs)

    # ------------------------------------------------------------- shortcut
    def shape_control_snapshot(self) -> dict[str, str]:
        """OCR the Shape Control group rows for a quick state read."""
        head = self.find("Shape Control")
        rows: list[str] = []
        lines = self.lines()
        for line in sorted(lines, key=lambda item: (item.y, item.x)):
            if line.y > head.y and line.y < head.y + 180:
                rows.append(line.text.strip())
        return {"text": " | ".join(rows)}
