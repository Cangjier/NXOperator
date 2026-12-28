"""Objects for the NX 2606 **Helix** dialog.

The command is reached from the Curve ribbon or from the command search
(``Ctrl+Space``, ``Helix``) and opens the docked 322 px dialog titled
``Helix``.  The dialog is wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    helix = op.open_helix()
    helix.type.set_mode("Along Vector")        # or "Along Spine"
    helix.orientation.angle.set(30)
    helix.size.mode("Radius")
    helix.size.value.set(10)
    helix.size.law.set_mode("Linear")
    helix.size.start_value.set(18)
    helix.size.end_value.set(30)
    helix.pitch.law.set_mode("Linear")
    helix.pitch.start_value.set(4)
    helix.pitch.end_value.set(8)
    helix.length.method.set_mode("Turns")
    helix.length.turns.set(6)
    helix.settings.expand()
    helix.settings.turn_direction.set_mode("Left Hand")
    helix.footer.ok()                          # or .apply() / .cancel()

    # Along Spine
    helix.type.set_mode("Along Spine")
    helix.spine.select_at(1142, 887)           # Select Curve row + viewport pick
    helix.orientation.set_mode("Inferred")     # or "Specified"

    # The nested CSYS constructor
    csys = helix.orientation.csys.open_dialog()
    csys.type.set_mode("Inferred")
    csys.reference.set_mode("WCS")
    csys.cancel()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Recorded NX 2606 behaviour
--------------------------

* **Type** - the top combo offers ``Along Vector``, ``Along Spine`` and
  ``Show Shortcuts``.  ``Along Vector`` is the default; ``Along Spine`` adds
  the ``Spine Curve`` group with its required ``Select Curve (n)`` row.
* **Orientation** - in Along Vector mode the group is ``Specify CSYS``
  (required, defaults to the displayed WCS) + ``Angle``; the row opens the
  nested **CSYS** window through its white button, and a CSYS quick palette
  (icon shortcuts) through the combo arrow.  In Along Spine mode the group
  also has the ``Inferred`` / ``Specified`` radio pair (Inferred follows the
  spine, Specified uses the CSYS).
* **Size** - ``Diameter`` / ``Radius`` radio, ``Law Type`` (Constant, Linear,
  Cubic, Linear along Spine, Cubic along Spine, By Equation, By Law Curve,
  Show Shortcuts) and the conditional values: ``Value`` for Constant,
  ``Start Value`` / ``End Value`` for Linear and Cubic, ``Start Value`` /
  ``End Value`` are also used by the along-spine laws together with
  ``Select Spine (n)``, ``Specify New Location`` and ``Values along Spine``;
  ``Parameter`` / ``Function`` for By Equation; ``Select Law Curve (n)``,
  ``Select Base Line (n)`` and ``Reverse Direction`` for By Law Curve.
* **Pitch** - the same law list and the same conditional fields, with
  ``Value`` for Constant, ``Start Pitch`` / ``End Pitch`` for Linear and
  Cubic, and the along-spine / equation / law-curve rows.
* **Length** - ``Method`` (Limits / Turns).  Limits shows ``Start Limit`` /
  ``End Limit`` and a disabled ``Turns`` readout; Turns enables the ``Turns``
  field.  Along Spine adds a ``Location`` combo for each limit with
  ``Arc Length`` / ``% Arc Length`` (plus ``Show Shortcuts``).
* **Settings** - ``Turn Direction`` (Right Hand / Left Hand), ``Distance
  Tolerance``; a law type other than Constant also shows ``Angle Tolerance``.
* **Footer** - OK / Apply / Cancel.  Apply creates the helix and leaves the
  dialog open; OK creates it and closes the dialog.
* **Title bar** - undo icon, Help, Close and the gear menu (Dialog Options,
  Hide / Show Collapsed Groups, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help).
* **Numeric value menu** - every value field carries a menu with Measure...,
  Formula..., f(x) Function..., Extended Text..., Reference, recent values
  and Make Constant.
* **Nested CSYS window** - 19 constructors (Dynamic, Inferred, Origin/X-point/
  Y-point, X-axis/Y-axis, X-axis/Y-axis/Origin, Z-axis/X-axis/Origin,
  Z-axis/Y-axis/Origin, Z-axis/X-point, CSYS of Object, Point/Perpendicular
  Curve, Plane and Vector, Plane/X-axis/Point, Plane/Y-axis/Point, Three
  Planes, Absolute CSYS, CSYS of Current View, Offset CSYS, PQR,
  Euler/Tait-Bryan Angles), ``Reference`` (WCS, Absolute - Displayed Part,
  Selected CSYS), the ``Specify Orientation`` manipulator row and OK / Cancel.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .pick import PickComponent
from .trim import (
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimMenu,
    TrimRowButton,
    TrimValue,
    _TrimPart,
    _canonical,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "HELIX_TITLE",
    "HELIX_TYPES",
    "HELIX_LAW_TYPES",
    "HELIX_LENGTH_METHODS",
    "HELIX_TURN_DIRECTIONS",
    "HELIX_SIZE_MODES",
    "HELIX_ORIENTATION_MODES",
    "HELIX_SPINE_ORIENTATION_MODES",
    "HELIX_SPINE_LOCATIONS",
    "HELIX_VALUE_MENU",
    "HELIX_CSYS_TITLE",
    "HELIX_CSYS_TYPES",
    "HELIX_CSYS_REFERENCES",
    "HELIX_GEAR_ITEMS",
    "HelixDialog",
    "HelixType",
    "HelixOrientation",
    "HelixCsysRow",
    "HelixRadio",
    "HelixLaw",
    "HelixNumber",
    "HelixText",
    "HelixSize",
    "HelixPitch",
    "HelixLength",
    "HelixLocationChoice",
    "HelixSettings",
    "HelixFooter",
    "HelixDialogOptions",
    "HelixValueMenu",
    "HelixCsysDialog",
    "HelixCsysType",
    "HelixCsysReference",
    "HelixCsysPalette",
    "HelixList",
]

HELIX_TITLE = "Helix"
HELIX_CSYS_TITLE = "CSYS"

#: Top combo of the Helix dialog, in NX 2606 order.
HELIX_TYPES = ("Along Vector", "Along Spine", "Show Shortcuts")

#: ``Law Type`` combo for both Size and Pitch.
HELIX_LAW_TYPES = (
    "Constant",
    "Linear",
    "Cubic",
    "Linear along Spine",
    "Cubic along Spine",
    "By Equation",
    "By Law Curve",
    "Show Shortcuts",
)

HELIX_LENGTH_METHODS = ("Limits", "Turns")
HELIX_TURN_DIRECTIONS = ("Right Hand", "Left Hand")
HELIX_SIZE_MODES = ("Diameter", "Radius")
HELIX_ORIENTATION_MODES = ("Inferred", "Specified")
HELIX_SPINE_ORIENTATION_MODES = HELIX_ORIENTATION_MODES
HELIX_SPINE_LOCATIONS = ("Arc Length", "% Arc Length", "Show Shortcuts")

#: Items of the standard numeric-field dropdown (NX calls the field menu).
HELIX_VALUE_MENU = (
    "Measure...",
    "Formula...",
    "f(x) Function...",
    "Extended Text...",
    "Reference",
    "Make Constant",
)

#: The 19 constructors of the nested CSYS window, in NX 2606 order.
HELIX_CSYS_TYPES = (
    "Dynamic",
    "Inferred",
    "Origin, X-point, Y-point",
    "X-axis, Y-axis",
    "X-axis, Y-axis, Origin",
    "Z-axis, X-axis, Origin",
    "Z-axis, Y-axis, Origin",
    "Z-axis, X-point",
    "CSYS of Object",
    "Point, Perpendicular Curve",
    "Plane and Vector",
    "Plane, X-axis, Point",
    "Plane, Y-axis, Point",
    "Three Planes",
    "Absolute CSYS",
    "CSYS of Current View",
    "Offset CSYS",
    "PQR",
    "Euler/Tait-Bryan Angles",
)

HELIX_CSYS_REFERENCES = ("WCS", "Absolute - Displayed Part", "Selected CSYS")

HELIX_GEAR_ITEMS = (
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _now() -> float:
    return time.time()


def _plain(text: str) -> str:
    """Text with whitespace collapsed (for field readouts)."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


class _HelixPanel:
    """Common window handling for the Helix and CSYS windows."""

    TITLE = HELIX_TITLE
    SEARCH = "Helix"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def _find(cls) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == cls.TITLE), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 25.0):
        existing = cls._find()
        if existing is None and cls.SEARCH:
            op.focus()
            try:
                op.invoke_search_command(cls.SEARCH)
            except Exception:
                pass
            deadline = _now() + max(timeout, 10.0)
            while _now() < deadline:
                existing = cls._find()
                if existing is not None:
                    break
                time.sleep(0.35)
        if existing is None:
            raise RuntimeError("%s dialog did not appear" % cls.TITLE)
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return self._find() is not None

    def refresh(self) -> None:
        found = self._find()
        if found is not None:
            self.window = found

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    # ------------------------------------------------------------------ OCR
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
            raise LookupError("%s label %r not found" % (self.TITLE, needle))
        return matches[index]

    def find_all(self, needle: str, *, exact: bool = True,
                 contains: bool = False,
                 lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)


class HelixType(_TrimPart):
    """The top ``Along Vector`` / ``Along Spine`` combo."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        keys = {"alongvector", "alongspine"}
        matches = [line for line in source
                   if _label_key(line.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def current(self) -> str | None:
        line = self.line()
        if line is None:
            return None
        key = _label_key(line.text)
        return "Along Vector" if key == "alongvector" else "Along Spine"

    mode = current

    def open_menu(self) -> TrimMenu:
        self.refresh()
        window = self.window
        window.focus()
        line = self.line()
        if line is None:
            raise LookupError("Helix type combo not found")
        point = (window.rect.x + window.rect.width - 18,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in HELIX_TYPES}
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 220
                 and line.y + 8 <= item.y <= line.y + 150
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Helix type menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, HELIX_TYPES)
        if canonical is None or canonical == "Show Shortcuts":
            raise ValueError("unknown Helix type: %r" % name)
        if self.current() == canonical:
            return
        self.open_menu().choose(canonical)
        self.op.wait(0.9)

    set = set_mode

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        keys = {_menu_key(item) for item in menu.items}
        if _menu_key("Show Shortcuts") in keys:
            menu.choose("Show Shortcuts")
        elif _menu_key("Hide Shortcuts") in keys:
            menu.choose("Hide Shortcuts")
        else:
            menu.close()
            raise LookupError("Shortcuts item not found")
        self.op.wait(0.6)


class HelixNumber(TrimValue):
    """A numeric Helix field with its NX value menu."""

    def open_menu(self) -> TrimMenu:
        self.refresh()
        window = self.window
        window.focus()
        line = self.line()
        point = (window.rect.x + window.rect.width - 22,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if window.rect.x + window.rect.width - 120 <= item.x
                 <= window.rect.x + window.rect.width + 340
                 and line.y + 8 <= item.y <= line.y + 360
                 and item.text.strip()]
        if not popup:
            raise LookupError("Helix value menu for %r did not open"
                              % self.label)
        return TrimMenu(self.dialog, line.y, popup, point)

    def menu_items(self) -> list[str]:
        menu = self.open_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def choose_menu_item(self, name: str) -> None:
        self.open_menu().choose(name)
        self.op.wait(0.6)


class HelixText(_TrimPart):
    """A string field such as ``Function`` (By Equation)."""

    def __init__(self, dialog: "HelixDialog", label: str, *,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def _value_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        line = self.line(lines=source)
        candidates = [other for other in source
                      if other is not line and abs(other.y - line.y) <= 8
                      and other.x > line.x + 60
                      and self.window.rect.x <= other.x
                      <= self.window.rect.x + self.window.rect.width + 4]
        candidates.sort(key=lambda item: item.x)
        return candidates[0] if candidates else None

    def text(self) -> str | None:
        line = self._value_line()
        return _plain(line.text) if line is not None else None

    def set(self, value: str) -> None:
        self.refresh()
        line = self._value_line()
        if line is None:
            raise LookupError("Helix field %r has no value" % self.label)
        self.window.focus()
        self.op.double_click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(0.4)


class HelixRadio(_TrimPart):
    """A label-less radio pair: Diameter/Radius or Inferred/Specified."""

    def __init__(self, dialog: "HelixDialog", values: Sequence[str], *,
                 dx: int | None = None) -> None:
        super().__init__(dialog)
        self.values = tuple(values)
        self.dx = dx

    def line(self, value: str, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(value)
        matches = [line for line in source
                   if _label_key(line.text) in (wanted, "o" + wanted)]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def exists(self) -> bool:
        return all(self.line(value) is not None for value in self.values)

    def _selected(self, line: "OcrLine") -> bool:
        """True when the radio next to ``line`` carries the blue dot."""
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        cy = line.y + line.height // 2
        hits = 0
        x0 = max(self.window.rect.x + 18, line.x - 26)
        x1 = line.x + 18
        for y in range(cy - 9, cy + 10, 2):
            for x in range(x0, x1, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                # NX 2606 draws the selected radio dot in the dark teal
                # accent (0, 121, 147).  Hover highlights are a much lighter
                # blue, so require both low red and strong blue/green.
                if r < 60 and b - r > 80 and g - r > 70:
                    hits += 1
        return hits >= 2

    def mode(self) -> str | None:
        lines = self.lines()
        for value in self.values:
            line = self.line(value, lines=lines)
            if line is not None and self._selected(line):
                return value
        return None

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, self.values)
        if canonical is None:
            raise ValueError("unknown option: %r" % name)
        if self.mode() == canonical:
            return
        for attempt in range(3):
            line = self.line(canonical)
            if line is None:
                raise LookupError("radio %r not found" % name)
            if attempt == 0:
                # OCR boxes of a radio row start at the radio dot, so the
                # left edge of the text box is the hit point.
                point = (line.x + 2, self._row_y(line))
            elif attempt == 1:
                point = (line.x + 8, self._row_y(line))
            else:
                point = (int(line.center[0]), self._row_y(line))
            self.window.focus()
            self.op.click(*point)
            deadline = _now() + 3.0
            while _now() < deadline:
                self.op.wait(0.35)
                if self.mode() == canonical:
                    return
        raise RuntimeError("failed to select radio %r" % name)

    def set(self, name: str) -> None:
        self.set_mode(name)


class HelixLaw(_TrimPart):
    """The law-type combo with the conditional fields of one group."""

    def __init__(self, dialog: "HelixDialog", label: str, *,
                 occurrence: int = 0, kind: str = "size",
                 size_mode: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.kind = kind
        self.radio = (HelixRadio(self.dialog, HELIX_SIZE_MODES)
                      if size_mode else None)
        self.law = TrimChoice(self.dialog, label, HELIX_LAW_TYPES,
                              occurrence=occurrence, y_span=430)
        self.value = HelixNumber(self.dialog, "Value", occurrence=occurrence)
        start_label = "Start Value" if kind == "size" else "Start Pitch"
        end_label = "End Value" if kind == "size" else "End Pitch"
        self.start_value = HelixNumber(self.dialog, start_label)
        self.end_value = HelixNumber(self.dialog, end_label)
        self.start = self.start_value
        self.end = self.end_value
        self.parameter = HelixText(self.dialog, "Parameter")
        self.function = HelixText(self.dialog, "Function")
        self.spine = PickComponent(dialog.op, "Select Spine",
                                   window=dialog.window)
        self.new_location = TrimRowButton(self.dialog,
                                          "Specify New Location")
        self.values_along_spine = HelixList(self.dialog,
                                            "Values along Spine")
        self.law_curve = PickComponent(dialog.op, "Select Law Curve",
                                       window=dialog.window)
        self.base_line = PickComponent(dialog.op, "Select Base Line",
                                       window=dialog.window)
        self.reverse_direction = TrimRowButton(self.dialog,
                                               "Reverse Direction")

    # ---------------------------------------------------------------- mode
    def current(self) -> str | None:
        return self.law.mode()

    def set_law(self, name: str) -> None:
        self.law.set_mode(name)
        self.op.wait(0.5)

    law_type = current
    set_law_type = set_law

    # ------------------------------------------------------------ readouts
    def fields(self) -> dict[str, str | None]:
        """The visible conditional values of the current law."""
        result: dict[str, str | None] = {"law": self.current()}
        for key, field in (("value", self.value),
                           ("start", self.start_value),
                           ("end", self.end_value)):
            try:
                value = field.value()
            except LookupError:
                value = None
            result[key] = None if value is None else str(value)
        for key, field in (("parameter", self.parameter),
                           ("function", self.function)):
            try:
                result[key] = field.text()
            except LookupError:
                result[key] = None
        return result


class HelixList(_TrimPart):
    """A small label + rows readout (``Values along Spine``)."""

    def __init__(self, dialog: "HelixDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def exists(self) -> bool:
        try:
            self.find(self.label)
            return True
        except LookupError:
            return False

    def rows(self) -> list[str]:
        lines = self.lines()
        header = self.find(self.label, lines=lines)
        rows = [item.text.strip() for item in lines
                if item.y > header.y and item.y <= header.y + 120
                and item.x <= self.window.rect.x + 190
                and item.text.strip()]
        return rows


class HelixSize(HelixLaw):
    """The ``Size`` group."""

    def __init__(self, dialog: "HelixDialog") -> None:
        super().__init__(dialog, "Law Type", occurrence=0, kind="size",
                         size_mode=True)

    def mode(self) -> str | None:
        return self.radio.mode() if self.radio is not None else None

    def set_mode(self, name: str) -> None:
        if self.radio is None:
            raise ValueError("Size has no mode radios")
        self.radio.set_mode(name)


class HelixPitch(HelixLaw):
    """The ``Pitch`` group."""

    def __init__(self, dialog: "HelixDialog") -> None:
        super().__init__(dialog, "Law Type", occurrence=1, kind="pitch")


class HelixLength(_TrimPart):
    """The ``Length`` group (Method, Turns, limits, Spine locations)."""

    def __init__(self, dialog: "HelixDialog") -> None:
        super().__init__(dialog)
        self.method = TrimChoice(self.dialog, "Method",
                                 HELIX_LENGTH_METHODS, y_span=180)
        self.turns = HelixNumber(self.dialog, "Turns", occurrence=1)
        self.start_limit = HelixNumber(self.dialog, "Start Limit")
        self.end_limit = HelixNumber(self.dialog, "End Limit")
        self.start_location = HelixLocationChoice(self.dialog, occurrence=0)
        self.end_location = HelixLocationChoice(self.dialog, occurrence=1)

    def mode(self) -> str | None:
        return self.method.mode()

    def values(self) -> dict[str, str | None]:
        result: dict[str, str | None] = {}
        for key, field in (("start", self.start_limit),
                           ("end", self.end_limit),
                           ("turns", self.turns)):
            try:
                value = field.value()
            except LookupError:
                value = None
            result[key] = None if value is None else str(value)
        return result


class HelixLocationChoice(TrimChoice):
    """The ``Location`` combo (Arc Length / % Arc Length) of Along Spine."""

    def __init__(self, dialog: "HelixDialog", *, occurrence: int = 0) -> None:
        super().__init__(dialog, "Location", HELIX_SPINE_LOCATIONS,
                         occurrence=occurrence, y_span=160)

    @property
    def _arrow_x(self) -> int:
        try:
            line = self.value_line()
        except LookupError:
            line = None
        if line is not None:
            return line.x + line.width + 8
        return self.window.rect.x + self.window.rect.width - 25


class HelixSettings(_TrimPart):
    """The ``Settings`` fold: turn direction and tolerances."""

    def __init__(self, dialog: "HelixDialog") -> None:
        super().__init__(dialog)
        self.turn_direction = TrimChoice(self.dialog, "Turn Direction",
                                         HELIX_TURN_DIRECTIONS, y_span=160)
        self.distance_tolerance = HelixNumber(self.dialog,
                                              "Distance Tolerance")
        self.angle_tolerance = HelixNumber(self.dialog, "Angle Tolerance")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Settings", lines=lines)

    def expanded(self) -> bool:
        try:
            self.find("Turn Direction")
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        for _attempt in range(3):
            if self.expanded():
                return
            line = self.header()
            self.window.focus()
            self.op.click(line.x - 10, self._row_y(line))
            self.op.wait(0.8)
        if not self.expanded():
            line = self.header()
            self.op.click(*line.center)
            self.op.wait(0.8)

    def collapse(self) -> None:
        for _attempt in range(3):
            if not self.expanded():
                return
            line = self.header()
            self.window.focus()
            self.op.click(line.x - 10, self._row_y(line))
            self.op.wait(0.8)


class HelixCsysRow(_TrimPart):
    """The ``Orientation`` group: CSYS row, radio pair and angle."""

    def __init__(self, dialog: "HelixDialog") -> None:
        super().__init__(dialog)
        self.radio = HelixRadio(self.dialog, HELIX_ORIENTATION_MODES)
        self.csys = _CsysRowAccess(self.dialog)
        self.angle = HelixNumber(self.dialog, "Angle")

    def mode(self) -> str | None:
        return self.radio.mode()

    def set_mode(self, name: str) -> None:
        self.radio.set_mode(name)

    def open_dialog(self) -> "HelixCsysDialog":
        return self.csys.open_dialog()

    def open_palette(self) -> "HelixCsysPalette":
        return self.csys.open_palette()

    def activate(self) -> None:
        self.csys.activate()


class _CsysRowAccess(_TrimPart):
    """Access to the ``Specify CSYS`` row itself."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify CSYS", contains=True, lines=lines)

    def activate(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def open_dialog(self) -> "HelixCsysDialog":
        line = self.line()
        point = (self.window.rect.x + 245, self._row_y(line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(2.0)
        return HelixCsysDialog.open(self.op, timeout=120.0)

    def open_palette(self) -> "HelixCsysPalette":
        line = self.line()
        point = (self.window.rect.x + self.window.rect.width - 32,
                 self._row_y(line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(1.0)
        return HelixCsysPalette(self.dialog, point)


class HelixCsysPalette:
    """The CSYS quick palette (icon shortcuts) opened from the combo arrow."""

    def __init__(self, dialog: "HelixDialog", point: tuple[int, int]) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.point = point

    def texts(self) -> list[str]:
        """Visible OCR labels/tooltips of the palette (may be only Dynamic)."""
        full = self.op.ocr(full_screen=True)
        rect = self.dialog.window.rect
        items = [line.text.strip() for line in full
                 if rect.x + 100 <= line.x <= rect.x + 430
                 and rect.y + 100 <= line.y <= rect.y + 640
                 and line.text.strip()]
        return items

    def close(self) -> None:
        self.op.click(self.dialog.window.rect.x + 160,
                      self.dialog.window.rect.y + 12)
        self.op.wait(0.5)


class HelixCsysType(_TrimPart):
    """Top type combo of the nested CSYS window."""

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 70
                   and _label_key(item.text) in
                   {_label_key(name) for name in HELIX_CSYS_TYPES}]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def mode(self) -> str | None:
        line = self.line()
        if line is None:
            return None
        return _canonical(line.text, HELIX_CSYS_TYPES) or line.text.strip()

    def open_menu(self) -> TrimMenu:
        self.refresh()
        window = self.window
        window.focus()
        point = (window.rect.x + window.rect.width - 22,
                 window.rect.y + 42)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in HELIX_CSYS_TYPES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 250
                 and window.rect.y + 20 <= item.y <= window.rect.y + 460
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("CSYS Type menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, HELIX_CSYS_TYPES)
        if canonical is None:
            raise ValueError("unknown CSYS type: %r" % name)
        if self.mode() == canonical:
            return
        self.open_menu().choose(canonical)
        self.op.wait(0.9)


class HelixCsysReference(TrimChoice):
    """The ``Reference`` combo of the nested CSYS window."""

    def __init__(self, dialog: "HelixCsysDialog") -> None:
        super().__init__(dialog, "Reference", HELIX_CSYS_REFERENCES,
                         y_span=200)

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        """The field label below the ``Reference CSYS`` group header.

        OCR sometimes splits the header ``Reference CSYS`` into a separate
        ``Reference`` row, so pick the lowest ``Reference`` label whose row
        carries a value (the field label, not the header).
        """
        self.dialog.expand_reference()
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key("Reference")
        hits = [item for item in source
                if _label_key(item.text) == wanted]
        hits.sort(key=lambda item: (item.y, item.x))
        for item in reversed(hits):
            value = self._value_line(item, lines=source)
            if value is not None and value.text.strip():
                return item
        if not hits:
            raise LookupError("CSYS Reference label not found")
        return hits[-1]

    def open_menu(self) -> TrimMenu:
        # The Reference combo closes its popup as soon as the pointer leaves
        # the popup, so read the items without the usual mouse-away step.
        self.refresh()
        window = self.window
        window.focus()
        line = self.label_line()
        point = (window.rect.x + window.rect.width - 25,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in HELIX_CSYS_REFERENCES}
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 250
                 and line.y + 8 <= item.y <= line.y + 300
                 and _label_key(item.text) in known]
        if not popup:
            self.op.wait(0.4)
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if window.rect.x - 40 <= item.x <= window.rect.x + 250
                     and line.y + 8 <= item.y <= line.y + 300
                     and _label_key(item.text) in known]
        if not popup:
            raise LookupError("CSYS Reference menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class HelixCsysDialog(_HelixPanel):
    """The nested **CSYS** window opened from ``Specify CSYS``."""

    TITLE = HELIX_CSYS_TITLE
    SEARCH = ""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.type = HelixCsysType(self)
        self.reference = HelixCsysReference(self)
        self.orientation = TrimRowButton(self, "Specify Orientation")

    def mode(self) -> str | None:
        return self.type.mode()

    def ok(self) -> None:
        self._button("OK")

    def apply(self) -> None:
        self.ok()

    def cancel(self) -> None:
        self._button("Cancel")

    def _button(self, label: str, *, settle: float = 1.2) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def close(self) -> None:
        self.cancel()

    def activate_orientation(self) -> None:
        self.expand_manipulator()
        self.orientation.click()

    def _reference_visible(self) -> bool:
        for item in self.lines():
            key = _label_key(item.text)
            if key in ("wcs", "absolutedisplayedpart", "selectedcsys") \
                    or "absolute" in key or "selectedcsys" in key:
                return True
        return False

    def expand_reference(self) -> None:
        """Open the ``Reference CSYS`` fold when it has been collapsed."""
        if self._reference_visible():
            return
        lines = self.lines()
        headers = [item for item in lines
                   if _label_key(item.text) in ("referencecsys", "reference")]
        headers.sort(key=lambda item: (item.y, item.x))
        if not headers:
            return
        self.window.focus()
        self.op.click(*headers[0].center)
        deadline = _now() + 10.0
        while _now() < deadline:
            self.op.wait(0.4)
            if self._reference_visible():
                return

    def _orientation_visible(self) -> bool:
        return any(_label_key(item.text) == "specifyorientation"
                   or "specifyorientation" in _label_key(item.text)
                   for item in self.lines())

    def expand_manipulator(self) -> None:
        """Open the ``Manipulator`` fold when it has been collapsed."""
        if self._orientation_visible():
            return
        line = self.find("Manipulator")
        self.window.focus()
        self.op.click(*line.center)
        deadline = _now() + 10.0
        while _now() < deadline:
            self.op.wait(0.4)
            if self._orientation_visible():
                return


class HelixFooter(_TrimPart):
    """Footer buttons: OK / Apply / Cancel."""

    def _button(self, label: str, *, settle: float = 1.5) -> "OcrLine":
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return line

    def ok(self) -> None:
        self._button("OK", settle=1.8)

    def apply(self) -> None:
        self._button("Apply", settle=1.8)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.0)


class HelixDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Help / Close and the undo icon."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in HELIX_GEAR_ITEMS}
        known.add(_label_key("Hide Collapsed Groups"))
        known.add(_label_key("Show Collapsed Groups"))
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 230
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Helix Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def save_favorite_as(self) -> TrimFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(TrimFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return TrimFavoriteDialog(self.dialog, win)

    def undo_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 66,
                      window.rect.y + 12)
        self.op.wait(0.9)


class HelixDialog(_HelixPanel):
    """The whole NX Helix dialog and its group objects."""

    TITLE = HELIX_TITLE
    SEARCH = "Helix"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window or op.find_window(self.TITLE, exact=True,
                                                      timeout=2.0))
        self.type = HelixType(self)
        self.orientation = HelixCsysRow(self)
        self.size = HelixSize(self)
        self.pitch = HelixPitch(self)
        self.length = HelixLength(self)
        self.settings = HelixSettings(self)
        self.footer = HelixFooter(self)
        self.dialog_options = HelixDialogOptions(self)
        self.spine = PickComponent(op, "Select Curve", window=self.window)

    # ------------------------------------------------------------- helpers
    def mode(self) -> str | None:
        return self.type.current()

    def set_mode(self, name: str) -> None:
        self.type.set_mode(name)

    def select_spine_at(self, x: int, y: int) -> int:
        return self.spine.select_at(x, y)

    def clear_spine(self) -> int:
        return self.spine.clear()

    def open_csys(self) -> HelixCsysDialog:
        return self.orientation.open_dialog()

    # -------------------------------------------------------------- footer
    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    # ------------------------------------------------------------ title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self) -> TrimFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> TrimFavoriteDialog:
        return self.dialog_options.save_favorite_as()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def expand_dialog(self) -> None:
        self.dialog_options.expand()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def undo_titlebar(self) -> None:
        self.dialog_options.undo_titlebar()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


#: The numeric value menu is the shared NX popup menu object.
HelixValueMenu = TrimMenu

#: Historical/descriptive alias for the Orientation group object.
HelixOrientation = HelixCsysRow
