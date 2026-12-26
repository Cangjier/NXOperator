"""Objects for the NX 2606 **Sketch Polygon** command.

The command lives in Sketch -> Home -> Curve -> More -> Polygon and opens a
322 px wide docked **Polygon** dialog on the right edge of the 1832x1026
screen::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Sketch")
    polygon = op.open_polygon()
    polygon.center.set(0, 0, 0)          # Point dialog: WCS XC/YC/ZC
    polygon.sides.set(4)
    polygon.size_mode.set_mode("Circumscribed Radius")
    polygon.radius.set(80)
    polygon.rotation.set(30)
    polygon.commit()                     # Enter commits the pending polygon
    polygon.close()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Dialog layout on NX 2606:

* **Center Point** - ``Specify Point`` row with its Point Dialog ``...``
  button, the icon-only point-method quick palette and its dropdown arrow.
  The row shows a red asterisk until a centre is picked and a green check
  afterwards; a viewport click picks the centre directly.
* **Sides** - ``Number of Sides`` (3..513) with the spin buttons; a value
  outside the range pops the window's Alerts balloon ("Number of Sides must
  be between 3 and 513.").
* **Size** - a second ``Specify Point`` row (the point on the polygon that
  defines its size), the ``Size`` dropdown (Inscribed Radius / Circumscribed
  Radius / Side Length), and the ``Radius`` (or ``Length`` in Side Length
  mode) / ``Rotation`` rows.  Each numeric row has a lock check box, its
  padlock, the unit and a value-menu arrow (Measure / Formula / Function /
  Extended Text / Reference / recent value / Make Constant).
* **Settings** - ``Create Persistent Relation`` (on by default).
* **Footer** - ``Close`` only; there is no OK / Apply / Cancel.  A second
  point pick, or Enter after typing Radius / Rotation, commits the polygon
  and the dialog stays open for the next one.
* **Title bar** - gear menu (Polygon (Less) / (More), Save Favorite,
  Save Favorite As..., Collapse Dialog, Reset, Help), undo, help and close.

The viewport also shows the standard in-graphics **Snap Options** HUD above
the origin; its button position is viewport dependent, so
:meth:`PolygonDialog.hud_snap_options` takes the button coordinates.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
    TrimMenu,
    TrimValue,
    _canonical,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "POLYGON_TITLE",
    "POLYGON_SIZE_MODES",
    "POLYGON_POINT_TYPES",
    "POLYGON_QUICK_POINT_METHODS",
    "POLYGON_VALUE_MENU_ITEMS",
    "POLYGON_GEAR_ITEMS",
    "POLYGON_POINT_TYPES",
    "PolygonDialog",
    "PolygonDialogOptions",
    "PolygonFavoriteDialog",
    "PolygonField",
    "PolygonFooter",
    "PolygonHud",
    "PolygonMenu",
    "PolygonPointDialog",
    "PolygonPointRow",
    "PolygonPointType",
    "PolygonSettings",
    "PolygonSides",
    "PolygonSizeChoice",
]

POLYGON_TITLE = "Polygon"

#: The Size dropdown entries, in NX 2606 order.
POLYGON_SIZE_MODES = ("Inscribed Radius", "Circumscribed Radius", "Side Length")

#: The Point dialog method dropdown, in NX 2606 order.
POLYGON_POINT_TYPES = (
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
    "Between Two Points",
    "Pole",
    "Spline Defining Point",
    "By Expression",
    "Show Shortcuts",
)

#: The icon-only point-method quick palette (offsets below the row centre).
POLYGON_QUICK_POINT_METHODS = {
    "inferred": 34, "cursor_location": 64, "existing": 94,
    "end": 124, "control": 164, "intersection": 194,
    "arc_center": 224, "quadrant": 254, "on_curve": 284,
    "on_face": 324, "pole": 354, "spline_defining": 384,
    "shortcuts": 414,
}

_QUICK_POINT_ALIASES = {
    "inferred": "inferred", "inferredpoint": "inferred",
    "cursor location": "cursor_location", "cursorlocation": "cursor_location",
    "existing": "existing", "existingpoint": "existing",
    "end": "end", "endpoint": "end",
    "control": "control", "controlpoint": "control",
    "intersection": "intersection", "intersectionpoint": "intersection",
    "arc/ellipse/sphere center": "arc_center",
    "arcellipsespherecenter": "arc_center", "arccenter": "arc_center",
    "quadrant": "quadrant", "quadrantpoint": "quadrant",
    "on curve/edge": "on_curve", "oncurve": "on_curve",
    "point on curve/edge": "on_curve",
    "on face": "on_face", "onface": "on_face", "point on face": "on_face",
    "pole": "pole",
    "spline defining point": "spline_defining",
    "splinedefiningpoint": "spline_defining",
    "show shortcuts": "shortcuts", "shortcuts": "shortcuts",
}

#: Value-menu items of the Radius / Rotation / Number of Sides fields.
POLYGON_VALUE_MENU_ITEMS = (
    "Measure...", "Formula...", "Function...", "Extended Text...",
    "Reference", "Make Constant",
)

#: Title-bar gear menu entries observed on this build.
POLYGON_GEAR_ITEMS = (
    "Polygon (Less)", "Polygon (More)", "Dialog Options", "Save Favorite",
    "Save Favorite As...", "Collapse Dialog", "Reset", "Help",
)

_CENTER = (0, 0)
_SIZE_POINT = (0, 1)


def _now() -> float:
    return time.time()


def _quick_key(method: str) -> str:
    raw = str(method).strip().lower().replace("_", " ")
    key = _QUICK_POINT_ALIASES.get(raw) or _QUICK_POINT_ALIASES.get(
        raw.replace(" ", ""))
    if key is None:
        normalized = raw.replace(" ", "").replace("-", "")
        for alias, value in _QUICK_POINT_ALIASES.items():
            if alias.replace(" ", "").replace("-", "") == normalized:
                key = value
                break
    if key is None:
        raise ValueError("unknown point quick method: %r" % method)
    return key


def _menu_items(lines: Sequence["OcrLine"], anchors: Sequence[str]) -> list["OcrLine"]:
    keys = {_label_key(name) for name in anchors}
    found = [line for line in lines if _label_key(line.text) in keys]
    # OCR sometimes prefixes a menu row with an icon glyph; accept that too.
    if not found:
        found = [line for line in lines
                 if any(key and key in _label_key(line.text) for key in keys)]
    found.sort(key=lambda line: (line.y, line.x))
    return found


def _dismiss_alerts(op: "NXOperator") -> None:
    """Close any Alerts balloon (red X) or Message window (OK)."""
    for _ in range(4):
        alerts = [w for w in windows()
                  if w.process == "ugraf.exe"
                  and w.title.strip() in ("Alert Dialog", "Alerts", "Message")]
        if not alerts:
            return
        window = alerts[0]
        rect = window.rect
        if window.title.strip() == "Alert Dialog":
            # The balloon has no text button; its red X sits top-right.
            op.click(rect.x + rect.width - 18, rect.y + 17)
        else:
            lines = op.ocr(window=window)
            hit = next((line for line in lines
                        if line.text.strip() in ("OK", "Yes")), None)
            if hit is not None:
                op.click(*hit.center)
            else:
                op.click(rect.x + rect.width - 18, rect.y + 17)
        op.wait(0.7)


class PolygonMenu(TrimMenu):
    """The gear / value / Point-method popup menu of the Polygon dialog."""


class PolygonFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class _PolygonPart:
    """Base class for the Polygon dialog group objects."""

    def __init__(self, dialog: "PolygonDialog") -> None:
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
            raise LookupError("Polygon label %r not found" % needle)
        return matches[index]

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def _same_row(self, line: "OcrLine", *,
                  lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        rect = self.window.rect
        return sorted(
            [other for other in source
             if other is not line and abs(other.y - line.y) <= 10
             and rect.x - 5 <= other.x <= rect.x + rect.width + 4],
            key=lambda item: item.x)

    def _value_line(self, label: "OcrLine", *,
                    lines: Sequence["OcrLine"] | None = None,
                    numeric: bool = False) -> "OcrLine | None":
        candidates = [other for other in self._same_row(label, lines=lines)
                      if other.x > label.x + 60]
        if numeric:
            numbers = [item for item in candidates
                       if _first_number(item.text) is not None]
            return numbers[0] if numbers else None
        texts = [item for item in candidates if item.text.strip()]
        return texts[0] if texts else None

    def _park(self) -> None:
        self.op.move(900, 950)
        self.op.wait(0.25)

    def _fill_text(self, x: int, y: int, text: float | int | str, *,
                   settle: float = 0.3) -> None:
        self.op.double_click(x, y)
        self.op.wait(0.12)
        self.op.chord("ctrl+a")
        self.op.wait(0.06)
        self.op.type_text(str(text))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(settle)


class PolygonSides(TrimValue):
    """The ``Number of Sides`` spin field."""

    def __init__(self, dialog: "PolygonDialog") -> None:
        super().__init__(dialog, "Number of Sides")

    def value(self) -> float | None:
        return super().value()

    def set(self, value: float | int | str, *, settle: float = 0.35) -> None:
        super().set(value, settle=settle)

    def _spin_point(self, up: bool) -> tuple[int, int]:
        line = self.line()
        rect = self.window.rect
        return rect.x + rect.width - 38, self._row_y(line) + (-5 if up else 5)

    def spin_up(self, *, settle: float = 0.3) -> None:
        """Click the field's upper spin arrow."""
        x, y = self._spin_point(True)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def spin_down(self, *, settle: float = 0.3) -> None:
        """Click the field's lower spin arrow."""
        x, y = self._spin_point(False)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)


class PolygonField(_PolygonPart):
    """A ``Radius`` / ``Length`` / ``Rotation`` row.

    The row has a lock check box + padlock to the left of its label, the
    numeric field with its unit, and a value-menu arrow on the right.
    """

    _VALUE_LABELS = {"Radius": ("Radius", "Length"), "Rotation": ("Rotation",)}

    def __init__(self, dialog: "PolygonDialog", label: str,
                 aliases: Sequence[str] | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.aliases = tuple(aliases or self._VALUE_LABELS.get(label, (label,)))

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for name in self.aliases:
            wanted = _label_key(name)
            matches.extend(item for item in source
                           if _label_key(item.text) == wanted)
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Polygon label %r not found" % self.label)
        return matches[0]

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
            if text in ("mm", "deg", "in", "rad"):
                return text
            # The degree glyph is a single small character that OCR often
            # reads as "a", "o" or "°".
            if text in ("°", "º", "a", "o", "à", "á"):
                return "deg"
        if self.label == "Rotation":
            return "deg"
        return None

    def _value_point(self, line: "OcrLine") -> tuple[int, int]:
        return int(line.x + 128), int(line.y + 5)

    def set(self, value: float | int | str, *, settle: float = 0.35) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        x, y = self._value_point(line)
        self._fill_text(x, y, value, settle=settle)
        self.refresh()

    # ------------------------------------------------------------------ lock
    def _lock_point(self, line: "OcrLine") -> tuple[int, int]:
        # The padlock icon sits immediately left of the label; the square
        # check box is further left.
        return int(line.x - 14), self._row_y(line)

    def locked(self) -> bool | None:
        """Whether the row's lock box is checked (``None`` when unreadable)."""
        lines = self.lines()
        line = self.line(lines=lines)
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return None
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 50)
        x1 = min(rect.x + rect.width - 1, line.x - 27)
        y0 = max(rect.y, line.y + 2)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 2)
        hits = 0
        for y in range(y0, y1, 1):
            for x in range(x0, x1, 1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if g - r >= 8 and b - r >= 4:
                    hits += 1
        return hits >= 6

    def lock(self, *, settle: float = 0.4) -> None:
        """Click the padlock, which locks or unlocks the value."""
        lines = self.lines()
        line = self.line(lines=lines)
        x, y = self._lock_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        self.dialog.refresh()

    def set_locked(self, locked: bool, *, settle: float = 0.4) -> None:
        current = self.locked()
        if current is None:
            raise RuntimeError("cannot read the %s lock state" % self.label)
        if current != bool(locked):
            self.lock(settle=settle)

    def toggle_lock(self, *, settle: float = 0.4) -> None:
        self.lock(settle=settle)

    # ------------------------------------------------------------ value menu
    def value_menu(self) -> PolygonMenu:
        """Open the arrow menu (Measure / Formula / Function ...)."""
        lines = self.lines()
        line = self.line(lines=lines)
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 30,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(item) for item in POLYGON_VALUE_MENU_ITEMS}
        popup = [
            item for item in full
            if self.window.rect.x - 260 <= item.x <=
            self.window.rect.x + self.window.rect.width + 4
            and line.y - 30 <= item.y <= line.y + 240
            and item.text.strip()
            and (_label_key(item.text) in known
                 or "function" in _label_key(item.text)
                 or re.match(r"^-?\d+(?:\.\d+)?\s*\[(?:mm|deg)\]$",
                             item.text.strip()))
        ]
        if not popup:
            raise LookupError("Polygon %s value menu did not open" % self.label)
        return PolygonMenu(self.dialog, line.y, popup, point)

    def choose_value_menu(self, item: str) -> None:
        menu = self.value_menu()
        menu.choose(item)
        self.dialog.refresh()


class PolygonSizeChoice(_PolygonPart):
    """The ``Size`` dropdown (Inscribed Radius / Circumscribed Radius /
    Side Length).  Selecting Side Length renames the Radius row to Length."""

    def value(self) -> str | None:
        lines = self.lines()
        label = self.find("Size", index=1, lines=lines)
        for other in self._same_row(label, lines=lines):
            if other.x > label.x + 40:
                text = other.text.strip()
                for mode in POLYGON_SIZE_MODES:
                    first = mode.split()[0].lower()
                    if text.lower().startswith(first) or first in text.lower():
                        return mode
        return None

    def open_menu(self) -> PolygonMenu:
        lines = self.lines()
        label = self.find("Size", index=1, lines=lines)
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 30,
                 self._row_y(label))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = _menu_items(full, POLYGON_SIZE_MODES)
        popup = [item for item in popup
                 if self.window.rect.x - 10 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and label.y - 40 <= item.y <= label.y + 140]
        if not popup:
            raise LookupError("Polygon Size dropdown did not open")
        return PolygonMenu(self.dialog, label.y, popup, point)

    def set_mode(self, mode: str, *, settle: float = 0.6) -> str:
        canonical = _canonical(str(mode), POLYGON_SIZE_MODES)
        if canonical is None:
            raise ValueError("unknown Polygon size mode: %r" % mode)
        current = self.value()
        if current is not None and _label_key(current) == _label_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(settle)
        self.dialog.refresh()
        return canonical


class PolygonPointType(_PolygonPart):
    """The Point dialog's method dropdown (Inferred Point ...)."""

    def _type_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in POLYGON_POINT_TYPES}
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 70
                   and any(key in _label_key(item.text) for key in keys)]
        if not matches:
            raise LookupError("Point method row not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self) -> str | None:
        line = self._type_line()
        seen = _label_key(line.text)
        for name in POLYGON_POINT_TYPES:
            if _label_key(name) in seen:
                return name
        return line.text.strip()

    def open_menu(self) -> PolygonMenu:
        line = self._type_line()
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 line.y + max(4, line.height // 2))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        popup = _menu_items(full, POLYGON_POINT_TYPES)
        popup = [item for item in popup
                 if self.window.rect.x - 20 <= item.x <=
                 self.window.rect.x + 330
                 and line.y - 4 <= item.y <= line.y + 430]
        if not popup:
            raise LookupError("Point method menu did not open")
        return PolygonMenu(self.dialog, line.y, popup, point)

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), POLYGON_POINT_TYPES)
        if canonical is None:
            raise ValueError("unknown point method: %r" % name)
        if _label_key(self.value() or "") == _label_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(0.8)
        return canonical


class PolygonPointDialog(_PolygonPart):
    """The ``Point`` window opened from a ``Specify Point`` row's ``...``."""

    TITLE = "Point"

    def __init__(self, dialog: "PolygonDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window
        self.type = PolygonPointType(self)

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
        return result

    def activate(self) -> None:
        """Focus the Point dialog window."""
        self.window.focus()
        self.op.wait(0.2)

    def fill_coordinates(self, x: float, y: float, z: float) -> None:
        """Type WCS X / Y / Z into the Cursor Location output fields.

        The dialog shows editable X / Y / Z rows once the method is
        ``Cursor Location``; the rows sit 217 / 245 / 271 px below the Point
        window's top edge.  Each value is selected with Ctrl+A before typing
        so a revisited field (a remembered value) is replaced, not appended.
        """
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


class PolygonPointRow(_PolygonPart):
    """A ``Specify Point`` row (Center Point = 0, Size = 1)."""

    def __init__(self, dialog: "PolygonDialog", label: str = "Specify Point",
                 occurrence: int = 0) -> None:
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

    def point_dialog(self, *, timeout: float = 12.0) -> PolygonPointDialog:
        """Open the Point dialog through the row's ``...`` button."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 86,
                      self._row_y(line))
        deadline = _now() + timeout
        while _now() < deadline:
            point = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == PolygonPointDialog.TITLE), None)
            if point is not None:
                return PolygonPointDialog(self.dialog, point)
            time.sleep(0.2)
        raise RuntimeError("Polygon %s: Point window did not appear"
                           % self.label)

    def set(self, x: float, y: float, z: float) -> None:
        self.point_dialog().set(x, y, z)
        self.op.wait(0.5)

    # ------------------------------------------------------ quick palette
    def quick_menu_open(self) -> bool:
        """Whether the small icon-only point palette is on screen."""
        rect = self.window.rect
        return any(w.process == "ugraf.exe" and not w.title.strip()
                   and w.rect.width <= 80 and w.rect.height > 200
                   and w.rect.x >= rect.x + 150 for w in windows())

    def open_quick_menu(self) -> None:
        """Open the icon-only point-method quick palette on the right."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      self._row_y(line))
        self.op.wait(0.9)

    def close_quick_menu(self) -> None:
        """Click the row arrow again to fold the quick palette away."""
        if not self.quick_menu_open():
            return
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      self._row_y(line))
        self.op.wait(0.7)

    def choose_quick_method(self, method: str) -> str:
        """Pick a point method from the icon-only quick palette."""
        key = _quick_key(method)
        offset = POLYGON_QUICK_POINT_METHODS[key]
        line = self.line()
        self.window.focus()
        arrow_x = self.window.rect.x + self.window.rect.width - 22
        anchor_y = self._row_y(line)
        if not self.quick_menu_open():
            self.op.click(arrow_x, anchor_y)
            self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + offset)
        self.op.wait(0.8)
        return key


class PolygonSettings(_PolygonPart):
    """The ``Settings`` group (``Create Persistent Relation``)."""

    def __init__(self, dialog: "PolygonDialog") -> None:
        super().__init__(dialog)
        self._relation = TrimCheck(dialog, "Create Persistent Relation")

    def expanded(self) -> bool:
        try:
            self.find("Create Persistent Relation")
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
        self.op.click(*self.find("Settings").center)
        self.op.wait(0.6)

    def persistent_relation(self) -> bool:
        """Read the checkbox with the pointer parked so hover is not a check."""
        line = self.find("Create Persistent Relation")
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return self._relation.checked()
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 27)
        x1 = min(rect.x + rect.width - 1, line.x - 6)
        y0 = max(rect.y, line.y + 2)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 2)
        hits = 0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if g - r >= 8 and b - r >= 4:
                    hits += 1
        return hits >= 2

    def set_persistent_relation(self, checked: bool) -> None:
        self.expand()
        if self.persistent_relation() == bool(checked):
            return
        line = self.find("Create Persistent Relation")
        self.window.focus()
        self.op.click(int(line.x - 14), self._row_y(line))
        self.op.wait(0.5)
        self._park()
        self.refresh()

    def toggle(self) -> None:
        self.set_persistent_relation(not self.persistent_relation())


class PolygonFooter(_PolygonPart):
    """The footer: a single ``Close`` button."""

    def close(self, *, settle: float = 0.8) -> None:
        line = self.find("Close")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def exists(self) -> bool:
        try:
            self.find("Close")
            return True
        except LookupError:
            return False


class PolygonDialogOptions(TrimDialogOptions):
    """The Polygon title-bar gear menu, favourites and title-bar icons."""

    def open_menu(self) -> PolygonMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 17)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in POLYGON_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "polygon(less)", "polygon(more)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 260
                 and window.rect.y + 15 <= item.y <= window.rect.y + 320
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Polygon Dialog Options menu did not open")
        return PolygonMenu(self.dialog, window.rect.y, popup, point)

    def save_favorite(self) -> PolygonFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(PolygonFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return PolygonFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> PolygonFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(PolygonFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return PolygonFavoriteDialog(self.dialog, win)

    def reset_titlebar(self) -> None:
        """Click the title-bar's undo / reset circular arrow."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 57,
                      window.rect.y + 17)
        self.op.wait(0.8)
        self.dialog.refresh()


class PolygonHud:
    """The in-graphics Snap Options HUD above the viewport origin."""

    def __init__(self, dialog: "PolygonDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def open_snap_options(self, x: int, y: int, *, settle: float = 0.9) -> None:
        """Click the HUD's dropdown button at the given screen coordinates.

        The HUD sits above the origin and follows the current view, so the
        caller passes the observed button position.  The opened panel lists
        the icon-only snap options and their Settings row.
        """
        self.op.click(x, y)
        self.op.wait(settle)


class PolygonDialog:
    """The whole NX 2606 sketch Polygon command window and its groups."""

    TITLE = POLYGON_TITLE
    TITLES = (TITLE,)

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.center = PolygonPointRow(self, "Specify Point",
                                      occurrence=_CENTER[1])
        self.size_point = PolygonPointRow(self, "Specify Point",
                                          occurrence=_SIZE_POINT[1])
        self.sides = PolygonSides(self)
        self.size_mode = PolygonSizeChoice(self)
        self.radius = PolygonField(self, "Radius")
        self.rotation = PolygonField(self, "Rotation")
        self.settings = PolygonSettings(self)
        self.footer = PolygonFooter(self)
        self.dialog_options = PolygonDialogOptions(self)
        self.options = self.dialog_options
        self.hud = PolygonHud(self)

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _polygon_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == POLYGON_TITLE), None)

    @staticmethod
    def _sketch_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter Sketch" in w.title), None)

    @staticmethod
    def _open_via_ribbon(op: "NXOperator", main: Window) -> None:
        """Home > Curve > More > Polygon."""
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
                    if line.text.strip() == POLYGON_TITLE
                    and main.rect.x + 580 <= line.x <= main.rect.x + 780
                    and main.rect.y + 150 <= line.y <= main.rect.y + 330),
                   None)
        if hit is None:
            raise LookupError("Polygon entry not found in the Curve More menu")
        op.click(*hit.center)
        op.wait(0.8)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0,
             via_ribbon: bool = True) -> "PolygonDialog":
        existing = cls._polygon_window()
        if existing is not None:
            existing.focus()
            op.wait(0.5)
            dialog = cls(op, existing)
            if dialog.center.quick_menu_open():
                dialog.center.close_quick_menu()
            return dialog
        if cls._sketch_window() is None:
            raise RuntimeError("Polygon is a sketch command; open a sketch first")
        # A preceding ribbon / search click can take a few seconds to bring
        # the command window up; do not click the command a second time.
        inflight = _now() + 3.0
        while _now() < inflight:
            window = cls._polygon_window()
            if window is not None:
                window.focus()
                op.wait(0.5)
                dial = cls(op, window)
                if dial.center.quick_menu_open():
                    dial.center.close_quick_menu()
                return dial
            op.wait(0.25)
        _dismiss_alerts(op)
        point = next((w for w in windows()
                      if w.process == "ugraf.exe"
                      and w.title.strip() == PolygonPointDialog.TITLE), None)
        if point is not None:
            hit = next((line for line in op.ocr(window=point)
                        if line.text.strip() == "Cancel"), None)
            if hit is not None:
                op.click(*hit.center)
                op.wait(0.6)
        main = op.focus()
        opened = False
        if via_ribbon:
            try:
                cls._open_via_ribbon(op, main)
                opened = True
            except Exception:
                opened = False
        deadline = _now() + timeout
        window = None
        while _now() < deadline:
            window = cls._polygon_window()
            if window is not None:
                break
            op.wait(0.25)
        if window is None and opened:
            raise RuntimeError("Polygon dialog did not appear")
        if window is None:
            results = op.search("Polygon", timeout=6.0)
            choice = next((res for res in results
                           if res.name.strip() == POLYGON_TITLE), None)
            if choice is None:
                raise LookupError("Polygon not found in ribbon or command search")
            op.click_search_result(choice)
            deadline = _now() + timeout
            while _now() < deadline:
                window = cls._polygon_window()
                if window is not None:
                    break
                op.wait(0.25)
        if window is None:
            raise RuntimeError("Polygon dialog did not appear")
        window.focus()
        op.wait(0.7)
        dialog = cls(op, window)
        if dialog.center.quick_menu_open():
            dialog.center.close_quick_menu()
        return dialog

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe"
                   and w.title.strip() == self.TITLE for w in windows())

    # --------------------------------------------------------------- alerts
    def alerts(self) -> list[Window]:
        """Visible NX Alerts / Message windows owned by the UI."""
        return [w for w in windows()
                if w.process == "ugraf.exe"
                and w.title.strip() in ("Alert Dialog", "Alerts", "Message")]

    def alert_text(self) -> str:
        """Text of the current alert / message window (``""`` when none)."""
        alerts = self.alerts()
        if not alerts:
            return ""
        return " ".join(line.text for line in self.op.ocr(window=alerts[0]))

    def dismiss_alerts(self) -> None:
        """Close the Alerts balloon (its red X) / Message window (its OK)."""
        _dismiss_alerts(self.op)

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
            raise LookupError("Polygon label %r not found" % needle)
        return matches[index]

    # -------------------------------------------------------------- actions
    def click_center(self, x: int, y: int, *, settle: float = 0.8) -> None:
        """Pick the polygon center in the viewport."""
        self.op.click(x, y)
        self.op.wait(settle)

    def click_size(self, x: int, y: int, *, settle: float = 0.9) -> None:
        """Pick the size point in the viewport (commits the polygon)."""
        self.op.click(x, y)
        self.op.wait(settle)

    def create(self, center: tuple[int, int], size_point: tuple[int, int],
               *, settle: float = 1.0) -> None:
        """Create a polygon by clicking its center then a size point."""
        self.click_center(*center)
        self.click_size(*size_point, settle=settle)

    def commit(self, *, settle: float = 0.9) -> None:
        """Press Enter to commit the pending typed polygon.

        The dialog is deliberately *not* focused first: focusing the window
        moves the keyboard focus off the numeric edit field and Enter then
        activates the dialog's Close default.  Leaving focus in the Radius /
        Rotation field (where :meth:`set` left it) commits the polygon.
        """
        self.op.chord("enter")
        self.op.wait(settle)

    def close(self, *, settle: float = 0.8) -> None:
        """Click the footer Close button; this ends the command."""
        self.footer.close(settle=settle)

    def cancel(self, *, settle: float = 0.6) -> None:
        """Escape: closes the dialog while the command keeps its point HUD."""
        for _ in range(2):
            if not self.exists():
                break
            self.op.chord("escape")
            self.op.wait(settle)

    def hud_snap_options(self, x: int, y: int) -> None:
        self.hud.open_snap_options(x, y)

    # Convenience proxies to the dialog controls.
    def set_sides(self, value: float | int | str) -> None:
        self.sides.set(value)

    def set_radius(self, value: float | int | str) -> None:
        self.radius.set(value)

    def set_rotation(self, value: float | int | str) -> None:
        self.rotation.set(value)

    def set_size_mode(self, mode: str) -> str:
        return self.size_mode.set_mode(mode)
