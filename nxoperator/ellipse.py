"""Objects for the NX 2606 **Sketch Ellipse** command.

The command lives in Sketch -> Home -> Curve -> More -> Ellipse (and in the
command search as ``Ellipse``) and opens a 322 px wide docked **Ellipse**
dialog on the right edge of the 1832x1026 screen::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Sketch")
    ellipse = op.open_ellipse()
    ellipse.major_radius.set(80)
    ellipse.minor_radius.set(40)
    ellipse.rotation.set(30)
    ellipse.click_center(700, 420)
    ellipse.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Dialog layout on NX 2606:

* **Center** - ``Specify Point`` row with its Point Dialog ``...`` button,
  the icon-only point-method quick palette and its dropdown arrow.  The row
  shows a red asterisk until a centre is picked and a green check afterwards.
* **Major Radius** - a ``Specify Point`` row (the major-axis endpoint) and the
  ``Major Radius`` field (mm, default 50).  The field value menu has Measure /
  Formula / Function / Extended Text / Reference / recent values / Make
  Constant.
* **Minor Radius** - the same two controls for the minor axis (default 25).
  NX clamps Minor Radius to Major Radius when a larger minor value is typed.
* **Limits** - ``Closed`` (default on).  With Closed off, ``Start Angle`` /
  ``End Angle`` fields and a ``Complement`` check box appear.
* **Rotation** - the ``Angle`` field (degrees, counter-clockwise from the
  sketch X axis, default 0).
* **Preview** / **Show Result** and the footer **OK / Apply / Cancel**.
  A centre pick followed by OK / Apply (or Enter) creates the ellipse; the
  typed radii and rotation define the axes without further point picks.
* **Title bar** - gear menu (Ellipse (Less) / (More), Hide Collapsed Groups,
  Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help), undo,
  help and close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .polygon import (
    POLYGON_POINT_TYPES,
    PolygonPointDialog,
    PolygonPointRow,
    PolygonPointType,
    _dismiss_alerts,
    _menu_items,
    _quick_key,
)
from .trim import (
    _CHECK_MARKS,
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimMenu,
    TrimValue,
    _canonical,
    _first_number,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "ELLIPSE_TITLE",
    "ELLIPSE_GROUPS",
    "ELLIPSE_POINT_TYPES",
    "ELLIPSE_QUICK_POINT_METHODS",
    "ELLIPSE_VALUE_MENU_ITEMS",
    "ELLIPSE_GEAR_ITEMS",
    "EllipseDialog",
    "EllipseDialogOptions",
    "EllipseFavoriteDialog",
    "EllipseCheck",
    "EllipseField",
    "EllipseFooter",
    "EllipseGroup",
    "EllipseHud",
    "EllipseLimits",
    "EllipseMenu",
    "EllipsePointDialog",
    "EllipsePointRow",
    "EllipsePointType",
]

ELLIPSE_TITLE = "Ellipse"

#: The collapsible groups of the dialog, top to bottom.
ELLIPSE_GROUPS = ("Center", "Major Radius", "Minor Radius", "Limits", "Rotation")

#: The Point dialog method dropdown, in NX 2606 order.
ELLIPSE_POINT_TYPES = POLYGON_POINT_TYPES

#: The icon-only point-method quick palette (offsets below the row centre).
#: NX 2606 shows 12 icons for the Ellipse command: the palette is 36x388 px.
ELLIPSE_QUICK_POINT_METHODS = {
    "inferred": 33, "cursor_location": 61, "existing": 89,
    "end": 117, "control": 145, "intersection": 173,
    "arc_center": 201, "quadrant": 229, "on_curve": 257,
    "between": 285, "expression": 313, "shortcuts": 341,
}

#: Value-menu items of Major Radius / Minor Radius / Angle / Start Angle /
#: End Angle.
ELLIPSE_VALUE_MENU_ITEMS = (
    "Measure...", "Formula...", "f(x) Function...", "Extended Text...",
    "Reference", "Make Constant",
)

#: Title-bar gear menu entries observed on this build.
ELLIPSE_GEAR_ITEMS = (
    "Ellipse (Less)", "Ellipse (More)", "Dialog Options",
    "Hide Collapsed Groups", "Save Favorite", "Save Favorite As...",
    "Collapse Dialog", "Reset", "Help",
)

_ANGLES = ("Start Angle", "End Angle")


def _now() -> float:
    return time.time()


class EllipseMenu(TrimMenu):
    """The gear / value / Point-method popup menu of the Ellipse dialog."""


class EllipseFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class _EllipsePart:
    """Base class for the Ellipse dialog group objects."""

    def __init__(self, dialog: "EllipseDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        lines = self.dialog.read_lines()
        self.window = self.dialog.window
        return lines

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Ellipse label %r not found" % needle)
        return matches[index]

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def _same_row(self, line: "OcrLine", *,
                  lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        return sorted(
            [other for other in source
             if other is not line and abs(other.y - line.y) <= 10
             and self.window.rect.x - 5 <= other.x <=
             self.window.rect.x + self.window.rect.width + 4],
            key=lambda item: item.x)

    def _value_line(self, label: "OcrLine", *,
                    lines: Sequence["OcrLine"] | None = None,
                    numeric: bool = False) -> "OcrLine | None":
        candidates = [other for other in self._same_row(label, lines=lines)
                      if other.x > label.x + 40]
        if numeric:
            numbers = [item for item in candidates
                       if _first_number(item.text) is not None]
            return numbers[0] if numbers else None
        texts = [item for item in candidates if item.text.strip()]
        return texts[0] if texts else None

    def _park(self) -> None:
        self.op.move(900, 950)
        self.op.wait(0.2)

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        if any(ch in line.text for ch in ("\u2611", "\u2713", "\u2714")):
            x = line.x + 7
        else:
            x = line.x - 14
        rect = self.window.rect
        x = max(rect.x + 5, min(x, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def _fill_text(self, x: int, y: int, text: float | int | str, *,
                   settle: float = 0.35) -> None:
        self.op.double_click(x, y)
        self.op.wait(0.12)
        self.op.chord("ctrl+a")
        self.op.wait(0.06)
        self.op.type_text(str(text))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(settle)


class EllipseField(_EllipsePart):
    """A numeric field: Major Radius, Minor Radius, Angle, Start/End Angle.

    NX 2606 has no lock box or padlock on these Ellipse rows; the value field
    itself carries a down-arrow that opens the NX value menu.
    """

    def __init__(self, dialog: "EllipseDialog", label: str,
                 occurrence: int = 0, aliases: Sequence[str] | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.aliases = tuple(aliases or (label,))

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for name in self.aliases:
            wanted = _label_key(name)
            matches.extend(item for item in source
                           if _label_key(item.text) == wanted)
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Ellipse label %r not found" % self.label)
        return matches[self.occurrence]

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
        return _first_number(value_line.text)

    def unit(self) -> str | None:
        lines = self.lines()
        label = self.line(lines=lines)
        for other in self._same_row(label, lines=lines):
            text = other.text.strip().lower()
            if text in ("mm", "in"):
                return text
            if text in ("°", "º", "deg", "a", "o", "à", "á"):
                return "deg"
        if self.label in ("Angle",) + _ANGLES:
            return "deg"
        return None

    def _value_point(self, line: "OcrLine") -> tuple[int, int]:
        lines = self.lines()
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            return int(value_line.center[0]), int(value_line.center[1])
        return int(line.x + 190), self._row_y(line)

    def set(self, value: float | int | str, *, settle: float = 0.35) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        x, y = self._value_point(line)
        self.window.focus()
        self._fill_text(x, y, value, settle=settle)
        self.refresh()

    # ------------------------------------------------------------ value menu
    def value_menu(self) -> EllipseMenu:
        """Open the field's arrow menu (Measure / Formula / Function ...)."""
        lines = self.lines()
        line = self.line(lines=lines)
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 21,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(item) for item in ELLIPSE_VALUE_MENU_ITEMS}
        known.update({"function", "fxfunction", "measure", "formula",
                      "extendedtext", "reference", "makeconstant"})
        popup = [
            item for item in full
            if self.window.rect.x - 80 <= item.x <=
            self.window.rect.x + self.window.rect.width + 4
            and line.y - 30 <= item.y <= line.y + 250
            and item.text.strip()
            and (_label_key(item.text) in known
                 or "function" in _label_key(item.text)
                 or re.match(
                     r"^-?\d+(?:\.\d+)?\s*\[\s*(?:mm|deg|degrees|in|rad)\s*\]$",
                     item.text.strip(), re.IGNORECASE))
        ]
        if not popup:
            raise LookupError("Ellipse %s value menu did not open" % self.label)
        return EllipseMenu(self.dialog, line.y, popup, point)

    def choose_value_menu(self, item: str) -> None:
        menu = self.value_menu()
        menu.choose(item)
        self.dialog.refresh()


class EllipsePointType(_EllipsePart):
    """The Point dialog's method dropdown (Inferred Point ...)."""

    def _type_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        keys = {_label_key(name) for name in ELLIPSE_POINT_TYPES}
        for attempt in range(6):
            source = self.lines() if lines is None else list(lines)
            matches = [item for item in source
                       if item.y <= self.window.rect.y + 70
                       and any(key in _label_key(item.text) for key in keys)]
            if matches:
                matches.sort(key=lambda item: (item.y, item.x))
                return matches[0]
            if lines is not None:
                break
            self.op.wait(0.3)
        raise LookupError("Point method row not found")

    def value(self) -> str | None:
        line = self._type_line()
        seen = _label_key(line.text)
        for name in ELLIPSE_POINT_TYPES:
            if _label_key(name) in seen:
                return name
        return line.text.strip()

    def open_menu(self) -> EllipseMenu:
        line = self._type_line()
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 line.y + max(4, line.height // 2))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        popup = _menu_items(full, ELLIPSE_POINT_TYPES)
        popup = [item for item in popup
                 if self.window.rect.x - 20 <= item.x <=
                 self.window.rect.x + 330
                 and line.y - 4 <= item.y <= line.y + 430]
        if not popup:
            raise LookupError("Point method menu did not open")
        return EllipseMenu(self.dialog, line.y, popup, point)

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), ELLIPSE_POINT_TYPES)
        if canonical is None:
            raise ValueError("unknown point method: %r" % name)
        if _label_key(self.value() or "") == _label_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(0.8)
        return canonical


class EllipsePointDialog(_EllipsePart):
    """The ``Point`` window opened from a ``Specify Point`` row's ``...``."""

    TITLE = "Point"

    def __init__(self, dialog: "EllipseDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window
        self.type = EllipsePointType(self)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def read_lines(self) -> list["OcrLine"]:
        return self.lines()

    def value(self) -> dict[str, float | None]:
        """Read the visible output coordinates X / Y / Z."""
        lines = self.lines()
        result: dict[str, float | None] = {}
        for key, aliases in (("x", ("X", "XC")), ("y", ("Y", "YC")),
                             ("z", ("Z", "ZC"))):
            hits = [item for item in lines
                    if _label_key(item.text) in {_label_key(a) for a in aliases}]
            if not hits:
                result[key] = None
                continue
            label = sorted(hits, key=lambda item: item.y)[0]
            value = self._value_line(label, lines=lines, numeric=True)
            result[key] = _first_number(value.text) if value else None
        # OCR occasionally drops the left X / Y / Z label (blue on white);
        # fall back to the fixed row offsets inside the Point window.
        rect = self.window.rect
        for key, offset in (("x", 218), ("y", 245), ("z", 272)):
            if result.get(key) is not None:
                continue
            hit = next((item for item in lines
                        if abs(item.y - (rect.y + offset)) <= 8
                        and rect.x + 130 <= item.x <= rect.x + rect.width - 30
                        and _first_number(item.text) is not None), None)
            if hit is not None:
                result[key] = _first_number(hit.text)
        return result

    def activate(self) -> None:
        self.window.focus()
        self.op.wait(0.2)

    def fill_coordinates(self, x: float, y: float, z: float) -> None:
        """Type WCS X / Y / Z into the Cursor Location output fields."""
        self.activate()
        rect = self.window.rect
        for offset, value in ((217, x), (245, y), (271, z)):
            self.op.double_click(rect.x + 238, rect.y + offset)
            self.op.wait(0.15)
            self.op.chord("ctrl+a")
            self.op.wait(0.05)
            self.op.type_text(str(value))
            self.op.wait(0.1)
            self.op.chord("enter")
            self.op.wait(0.15)

    def set(self, x: float, y: float, z: float) -> None:
        """Switch to Cursor Location, type WCS XC/YC/ZC and press OK."""
        if self.type.value() != "Cursor Location":
            self.type.set_type("Cursor Location")
            self.op.wait(0.6)
        self.fill_coordinates(x, y, z)
        self.ok()
        self.op.wait(0.5)
        self.dialog.refresh()

    def ok(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "ok":
                self.op.click(*line.center)
                self.op.wait(0.8)
                self.dialog.refresh()
                return
        raise LookupError("Point OK button not found")

    def cancel(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "cancel":
                self.op.click(*line.center)
                self.op.wait(0.8)
                self.dialog.refresh()
                return
        raise LookupError("Point Cancel button not found")


class EllipsePointRow(_EllipsePart):
    """A ``Specify Point`` row (Center=0, Major=1, Minor=2)."""

    def __init__(self, dialog: "EllipseDialog", occurrence: int = 0,
                 label: str = "Specify Point") -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines,
                         contains=True)

    def activate(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def pick(self, x: int, y: int, *, settle: float = 0.8) -> None:
        """Make this row the active picker, then click the viewport."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(settle)

    def point_dialog(self, *, timeout: float = 12.0) -> EllipsePointDialog:
        """Open the Point dialog through the row's ``...`` button."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 77,
                      self._row_y(line))
        deadline = _now() + timeout
        while _now() < deadline:
            point = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == EllipsePointDialog.TITLE), None)
            if point is not None:
                return EllipsePointDialog(self.dialog, point)
            time.sleep(0.2)
        raise RuntimeError("Ellipse %s: Point window did not appear"
                           % self.label)

    def set(self, x: float, y: float, z: float) -> None:
        self.point_dialog().set(x, y, z)
        self.op.wait(0.5)

    # ------------------------------------------------------ quick palette
    def quick_menu_open(self) -> bool:
        """Whether the icon-only point palette is on screen."""
        rect = self.window.rect
        return any(w.process == "ugraf.exe" and not w.title.strip()
                   and w.rect.width <= 80 and w.rect.height > 200
                   and w.rect.x >= rect.x + 150 for w in windows())

    def open_quick_menu(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 25,
                      self._row_y(line))
        self.op.wait(0.9)

    def close_quick_menu(self) -> None:
        if not self.quick_menu_open():
            return
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 25,
                      self._row_y(line))
        self.op.wait(0.7)

    def choose_quick_method(self, method: str | int) -> str:
        """Pick an item from the icon-only palette (index or method name)."""
        keys = list(ELLIPSE_QUICK_POINT_METHODS)
        if isinstance(method, int):
            if not 0 <= method < len(keys):
                raise ValueError("palette index out of range: %r" % method)
            key = keys[method]
        else:
            try:
                key = _quick_key(str(method))
            except ValueError:
                key = str(method).strip().lower().replace("_", " ")
            if key not in ELLIPSE_QUICK_POINT_METHODS:
                aliases = {"cursorlocation": "cursor_location",
                           "existingpoint": "existing", "endpoint": "end",
                           "controlpoint": "control",
                           "intersectionpoint": "intersection",
                           "arccenter": "arc_center",
                           "quadrantpoint": "quadrant",
                           "pointoncurve/edge": "on_curve",
                           "betweentwopoints": "between",
                           "splinedefiningpoint": "expression",
                           "byexpression": "expression",
                           "showshortcuts": "shortcuts"}
                key = aliases.get(key.replace(" ", ""), key)
            if key not in ELLIPSE_QUICK_POINT_METHODS:
                raise ValueError("unknown palette method: %r" % method)
        offset = ELLIPSE_QUICK_POINT_METHODS[key]
        line = self.line()
        self.window.focus()
        arrow_x = self.window.rect.x + self.window.rect.width - 25
        anchor_y = self._row_y(line)
        if not self.quick_menu_open():
            self.op.click(arrow_x, anchor_y)
            self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + offset)
        self.op.wait(0.8)
        return key


class EllipseCheck(_EllipsePart):
    """A check box read from its OCR glyph or its tick pixels.

    ``TrimCheck`` scans up to two pixels past the label start, which picks up
    the blue first letter of labels such as ``Preview`` and reports an
    unchecked box as checked.  The Ellipse rows keep the scan strictly inside
    the 16 px box left of the label.
    """

    def __init__(self, dialog: "EllipseDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, lines=lines)

    def checked(self) -> bool:
        line = self.line()
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        rect = self.window.rect
        # The NX check box sits at a fixed left margin of the dialog; OCR
        # sometimes starts the label line at the box itself and sometimes at
        # the text, so a window-relative sample is the stable reading.
        x0 = max(rect.x + 4, rect.x + 8)
        x1 = min(rect.x + rect.width - 1, rect.x + 27)
        y0 = max(rect.y, line.y + 1)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        for y in range(y0, y1 + 1, 2):
            for x in range(x0, x1 + 1, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                # The NX tick is dark teal (around 0,121,147).  An empty,
                # focused box has a light blue fill (around 137,209,240) and
                # a grey-purple border (g ~= r), so require a low red too.
                if r < 90 and g > r + 25 and b > r + 25 and g > 90 and b > 90:
                    hits += 1
        return hits >= 2

    def toggle(self, *, settle: float = 0.45) -> None:
        line = self.line()
        x, y = self.window.rect.x + 18, self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def set_checked(self, state: bool, *, settle: float = 0.45) -> None:
        state = bool(state)
        if self.checked() == state:
            return
        self.toggle(settle=settle)
        for _ in range(10):
            self.op.wait(0.2)
            if self.checked() == state:
                return
        raise RuntimeError("Ellipse %s check box did not reach %r"
                           % (self.label, state))


class EllipseLimits(_EllipsePart):
    """The ``Limits`` group: Closed, Start Angle, End Angle, Complement."""

    def __init__(self, dialog: "EllipseDialog") -> None:
        super().__init__(dialog)
        self.closed = EllipseCheck(dialog, "Closed")
        self.start_angle = EllipseField(dialog, "Start Angle")
        self.end_angle = EllipseField(dialog, "End Angle")

    def expanded(self) -> bool:
        try:
            self.find("Closed")
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.find("Limits").center)
        self.op.wait(0.6)

    def is_closed(self) -> bool:
        # The Closed check box does not always expose a check glyph to OCR;
        # the partial-ellipse rows are the reliable signal (Start Angle /
        # End Angle / Complement only exist when Closed is off).
        return not self.partial()

    def partial(self) -> bool:
        """Whether the group currently exposes Start Angle / End Angle."""
        try:
            self.start_angle.line()
            return True
        except LookupError:
            return False

    def set_closed(self, closed: bool = True, *, settle: float = 0.6) -> None:
        closed = bool(closed)
        self.expand()
        if self.is_closed() == closed:
            return
        # toggle the Closed check box once, then let the visibility of the
        # Start Angle / End Angle rows confirm the state.
        lines = self.lines()
        line = self.find("Closed", lines=lines)
        x, y = self.window.rect.x + 18, self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        for _ in range(10):
            self.op.wait(0.2)
            self.dialog.refresh()
            if self.is_closed() == closed:
                self.op.wait(settle * 0.5)
                return
        raise RuntimeError("Ellipse Limits Closed did not reach %r" % closed)

    def open_limits(self) -> None:
        self.expand()
        self.set_closed(False)

    def complement_line(self) -> "OcrLine":
        return self.find("Complement")

    def click_complement(self, *, settle: float = 0.5) -> None:
        """Click the Complement icon button on the right of its row.

        NX draws Complement as a momentary icon toggle (no check mark or
        persistent highlight), so the button cannot be read back; every call
        flips the complementary arc.
        """
        if not self.partial():
            raise RuntimeError("Complement requires Closed to be off")
        line = self.complement_line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 26,
                      self._row_y(line))
        self.op.wait(settle)

    def toggle_complement(self) -> None:
        self.click_complement()

    def set_complement(self, checked: bool = True) -> None:
        """Toggle Complement once (NX exposes no readable state)."""
        self.click_complement()

    def state(self) -> dict[str, object]:
        result: dict[str, object] = {"closed": self.is_closed()}
        if self.partial():
            result.update({
                "start_angle": self.start_angle.value(),
                "end_angle": self.end_angle.value(),
                # Complement is a momentary icon button (no readable state).
                "complement_button": True,
            })
        return result


class EllipseGroup(_EllipsePart):
    """One collapsible group header (Center ... Rotation)."""

    _CHILDREN = {
        "Center": ("Specify Point",),
        "Major Radius": ("Major Radius", "Specify Point"),
        "Minor Radius": ("Minor Radius", "Specify Point"),
        "Limits": ("Closed",),
        "Rotation": ("Angle",),
    }

    def __init__(self, dialog: "EllipseDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label
        self._occurrence = 0

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self._occurrence, lines=lines)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self._CHILDREN[self.label]}
        # A field/row of this group sits just below its header and shares its
        # left edge.  The next group's header is further down.
        return any(item.y > header.y + 2 and item.y <= header.y + 90
                   and _label_key(item.text) in keys
                   and abs(item.x - header.x) < 40
                   for item in lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def toggle(self) -> None:
        self.click()

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class EllipseFooter(_EllipsePart):
    """Preview, Show Result, OK, Apply and Cancel."""

    def preview(self) -> bool:
        return EllipseCheck(self.dialog, "Preview").checked()

    def set_preview(self, enabled: bool) -> None:
        EllipseCheck(self.dialog, "Preview").set_checked(bool(enabled))

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def _button_line(self, label: str) -> "OcrLine":
        wanted = _label_key(label)
        lines = self.lines()
        matches = [item for item in lines
                   if _label_key(item.text) == wanted
                   or _label_key(item.text).startswith(wanted + ">")
                   or _label_key(item.text) == wanted + ">"]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Ellipse button %r not found" % label)
        return matches[0]

    def button_enabled(self, label: str) -> bool:
        """Read the button state from its fill colour (teal = enabled)."""
        line = self._button_line(label)
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        rect = self.window.rect
        x0 = max(rect.x, line.x)
        x1 = min(rect.x + rect.width - 1, line.x + line.width)
        y0 = max(rect.y, line.y)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        total = 0
        for y in range(y0, y1 + 1, 2):
            for x in range(x0, x1 + 1, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                total += 1
                if b > r + 25 and g > r + 10 and b > 80:
                    hits += 1
        return total > 0 and hits >= max(2, total // 6)

    def _click(self, label: str, *, settle: float = 1.2) -> None:
        line = self._button_line(label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self, *, settle: float = 1.4) -> None:
        self._click("OK", settle=settle)

    def apply(self, *, settle: float = 1.4) -> None:
        self._click("Apply", settle=settle)

    def cancel(self, *, settle: float = 0.9) -> None:
        self._click("Cancel", settle=settle)


class EllipseDialogOptions(TrimDialogOptions):
    """The Ellipse title-bar gear menu, favourites and title-bar icons."""

    def open_menu(self) -> EllipseMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 13)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in ELLIPSE_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "ellipse(less)", "ellipse(more)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 260
                 and window.rect.y + 15 <= item.y <= window.rect.y + 340
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Ellipse Dialog Options menu did not open")
        return EllipseMenu(self.dialog, window.rect.y, popup, point)

    def reset_titlebar(self) -> None:
        """Click the title-bar's undo / reset circular arrow."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 57,
                      window.rect.y + 13)
        self.op.wait(0.8)
        self.dialog.refresh()

    def close_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 16,
                      window.rect.y + 13)
        self.op.wait(0.8)


class EllipseHud:
    """The in-graphics Snap Options HUD above the viewport origin."""

    def __init__(self, dialog: "EllipseDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def open_snap_options(self, x: int, y: int, *, settle: float = 0.9) -> None:
        """Click the HUD's dropdown button at the given screen coordinates."""
        self.op.click(x, y)
        self.op.wait(settle)


class EllipseDialog:
    """The whole NX 2606 sketch Ellipse command window and its groups."""

    TITLE = ELLIPSE_TITLE
    TITLES = (TITLE,)

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.center = EllipsePointRow(self, occurrence=0)
        self.major_point = EllipsePointRow(self, occurrence=1)
        self.minor_point = EllipsePointRow(self, occurrence=2)
        self.major_radius = EllipseField(self, "Major Radius", occurrence=1)
        self.minor_radius = EllipseField(self, "Minor Radius", occurrence=1)
        self.limits = EllipseLimits(self)
        self.rotation = EllipseField(self, "Angle", occurrence=0,
                                     aliases=("Angle",))
        self.preview = EllipseCheck(self, "Preview")
        self.footer = EllipseFooter(self)
        self.groups = [EllipseGroup(self, name) for name in ELLIPSE_GROUPS]
        self.dialog_options = EllipseDialogOptions(self)
        self.options = self.dialog_options
        self.hud = EllipseHud(self)

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _ellipse_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == ELLIPSE_TITLE), None)

    @staticmethod
    def _sketch_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter Sketch" in w.title), None)

    @staticmethod
    def _open_via_ribbon(op: "NXOperator", main: Window) -> None:
        """Home > Curve > More > Ellipse."""
        full = op.ocr(region=(main.rect.x, main.rect.y, main.rect.width, 170))
        tab = next((line for line in full
                    if line.text.strip().lower() == "home" and line.y < 75
                    and main.rect.x <= line.x <= main.rect.x + 260), None)
        if tab is not None:
            op.click(*tab.center)
            op.wait(0.5)
        full = op.ocr(region=(main.rect.x, main.rect.y, main.rect.width, 170))
        more = [line for line in full
                if line.text.strip().lower() == "more"
                and main.rect.x + 590 <= line.x <= main.rect.x + 700]
        if not more:
            raise LookupError("Curve More button not found in the ribbon")
        op.click(*sorted(more, key=lambda item: item.y)[0].center)
        op.wait(0.8)
        full = op.ocr(full_screen=True)
        hit = next((line for line in full
                    if line.text.strip() == ELLIPSE_TITLE
                    and main.rect.x + 580 <= line.x <= main.rect.x + 780
                    and main.rect.y + 150 <= line.y <= main.rect.y + 330),
                   None)
        if hit is None:
            raise LookupError("Ellipse entry not found in the Curve More menu")
        op.click(*hit.center)
        op.wait(0.8)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0,
             via_ribbon: bool = False) -> "EllipseDialog":
        existing = cls._ellipse_window()
        if existing is not None:
            existing.focus()
            op.wait(0.4)
            dialog = cls(op, existing)
            if dialog.center.quick_menu_open():
                dialog.center.close_quick_menu()
            return dialog
        # A left-over Point window from a previous Ellipse session would
        # block focusing the main window; cancel it first.
        point = next((w for w in windows()
                      if w.process == "ugraf.exe"
                      and w.title.strip() == EllipsePointDialog.TITLE), None)
        if point is not None:
            hit = next((line for line in op.ocr(window=point)
                        if line.text.strip() == "Cancel"), None)
            if hit is not None:
                op.click(*hit.center)
                op.wait(0.6)
        if cls._sketch_window() is None:
            raise RuntimeError("Ellipse is a sketch command; open a sketch first")
        opened = False
        if via_ribbon:
            try:
                main = op.focus()
                cls._open_via_ribbon(op, main)
                opened = True
            except Exception:
                opened = False
        if not opened:
            main = op.focus()
            results = op.search("Ellipse", timeout=6.0)
            choice = next((res for res in results
                           if res.name.strip() == ELLIPSE_TITLE), None)
            if choice is None:
                raise LookupError("Ellipse not found in ribbon or command search")
            op.click_search_result(choice)
        deadline = _now() + timeout
        window = None
        while _now() < deadline:
            window = cls._ellipse_window()
            if window is not None:
                break
            op.wait(0.25)
        if window is None:
            raise RuntimeError("Ellipse dialog did not appear")
        window.focus()
        op.wait(0.6)
        dialog = cls(op, window)
        if dialog.center.quick_menu_open():
            dialog.center.close_quick_menu()
        return dialog

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe"
                   and w.title.strip() == self.TITLE for w in windows())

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
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Ellipse label %r not found" % needle)
        return matches[index]

    # --------------------------------------------------------------- groups
    def group(self, name: str) -> EllipseGroup:
        canonical = _canonical(name, ELLIPSE_GROUPS)
        if canonical is None:
            raise ValueError("unknown Ellipse group: %r" % name)
        for item in self.groups:
            if item.label == canonical:
                return item
        raise KeyError(name)

    def group_expanded(self, name: str) -> bool:
        return self.group(name).expanded()

    def expand_group(self, name: str) -> None:
        self.group(name).expand()

    def collapse_group(self, name: str) -> None:
        self.group(name).collapse()

    def groups_state(self) -> dict[str, bool]:
        return {item.label: item.expanded() for item in self.groups}

    # -------------------------------------------------------------- actions
    def ensure_fields(self, *groups: str) -> None:
        """Expand the groups that own the fields used next."""
        for name in groups or ("Center", "Major Radius", "Minor Radius",
                               "Limits", "Rotation"):
            self.expand_group(name)

    def click_center(self, x: int, y: int, *, settle: float = 0.8) -> None:
        """Pick the ellipse center in the viewport."""
        self.expand_group("Center")
        self.op.click(x, y)
        self.op.wait(settle)

    def click_major_point(self, x: int, y: int, *, settle: float = 0.8) -> None:
        """Pick the major-axis endpoint (defines radius and orientation)."""
        self.expand_group("Major Radius")
        self.major_point.activate()
        self.op.click(x, y)
        self.op.wait(settle)

    def click_minor_point(self, x: int, y: int, *, settle: float = 0.8) -> None:
        """Pick the minor-radius point."""
        self.expand_group("Minor Radius")
        self.minor_point.activate()
        self.op.click(x, y)
        self.op.wait(settle)

    def set_major_radius(self, value: float | int | str) -> None:
        self.expand_group("Major Radius")
        self.major_radius.set(value)

    def set_minor_radius(self, value: float | int | str) -> None:
        self.expand_group("Minor Radius")
        self.minor_radius.set(value)

    def set_rotation(self, value: float | int | str) -> None:
        self.expand_group("Rotation")
        self.rotation.set(value)

    def set_closed(self, closed: bool = True) -> None:
        self.limits.set_closed(closed)

    def set_start_angle(self, value: float | int | str) -> None:
        self.limits.open_limits()
        self.limits.start_angle.set(value)

    def set_end_angle(self, value: float | int | str) -> None:
        self.limits.open_limits()
        self.limits.end_angle.set(value)

    def set_complement(self, checked: bool = True) -> None:
        self.limits.set_complement(checked)

    def set_preview(self, enabled: bool = True) -> None:
        self.footer.set_preview(enabled)

    def values(self) -> dict[str, object]:
        """Read the visible Ellipse fields and the Limits state."""
        self.expand_group("Major Radius")
        self.expand_group("Minor Radius")
        self.expand_group("Limits")
        result: dict[str, object] = {
            "major_radius": self.major_radius.value(),
            "minor_radius": self.minor_radius.value(),
            "limits": self.limits.state(),
            "preview": self.footer.preview(),
        }
        self.expand_group("Rotation")
        if self.rotation.exists():
            result["rotation"] = self.rotation.value()
        return result

    def alerts(self) -> list[Window]:
        return [w for w in windows()
                if w.process == "ugraf.exe"
                and w.title.strip() in ("Alert Dialog", "Alerts", "Message")]

    def alert_text(self) -> str:
        alerts = self.alerts()
        if not alerts:
            return ""
        return " ".join(line.text for line in self.op.ocr(window=alerts[0]))

    def dismiss_alerts(self) -> None:
        _dismiss_alerts(self.op)

    def commit(self, *, settle: float = 1.2) -> None:
        """Press Enter: creates the ellipse when the dialog is satisfied."""
        self.op.chord("enter")
        self.op.wait(settle)

    def ok(self, *, settle: float = 1.4) -> None:
        self.footer.ok(settle=settle)

    def apply(self, *, settle: float = 1.4) -> None:
        self.footer.apply(settle=settle)

    def cancel(self, *, settle: float = 0.9) -> None:
        self.footer.cancel(settle=settle)

    def close(self, *, settle: float = 0.8) -> None:
        self.dialog_options.close_titlebar()
        self.op.wait(settle)

    def reset(self) -> None:
        self.dialog_options.reset()

    def collapse(self) -> None:
        self.dialog_options.collapse()

    def expand(self) -> None:
        self.dialog_options.expand()

    def hud_snap_options(self, x: int, y: int) -> None:
        self.hud.open_snap_options(x, y)
