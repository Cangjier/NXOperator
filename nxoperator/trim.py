"""Objects for the NX 2606 **Trim Body** dialog.

The module wraps the Trim Body command (Home > Base > Trim Body) as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    trim = op.open_trim_body()
    trim.target.select_at(900, 500)
    trim.tool_option.set_mode("New Plane")
    plane = trim.specify_plane.open_plane_dialog()
    plane.type.set_type("XC-YC Plane")
    plane.distance.set(15)
    plane.ok()
    trim.reverse_direction.click()
    trim.settings.tolerance.set(0.02)
    trim.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen.

* **Target** - ``Select Body (n)`` with the viewport selection HUD
  (``Single Body`` / ``Feature Bodies`` / ``Bodies in Group`` / sheet chain
  filters, ``...`` selection options, globe filter menu).
* **Tool** - ``Tool Option`` (``Face or Plane`` / ``New Plane``); the
  existing-plane row (``Select Face or Plane (n)``) or the ``Specify Plane``
  row with the plane constructor and the plane quick-shortcut menu;
  ``Reverse Direction``.
* **Plane** - the secondary dialog opened by the plane constructor:
  ``Type`` (Inferred, At Distance, At Angle, Bisector, Curves and Points,
  Two Lines, Tangent, Through Object, Point and Direction, On Curve,
  YC-ZC Plane, XC-ZC Plane, XC-YC Plane, View Plane, By Coefficients),
  ``Select Object`` / ``Select Planar Object``, ``Offset`` + ``Distance``,
  ``Reverse Direction``, OK / Cancel and the title bar gear menu.
* **Settings** - ``Tolerance`` (default 0.010 mm).
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu (Dialog Options / Hide Collapsed Groups /
  Save Favorite / Save Favorite As... / Collapse Dialog / Reset / Help),
  Help and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "TrimDialog",
    "TrimMenu",
    "TrimChoice",
    "TrimValue",
    "TrimCheck",
    "TrimFold",
    "TrimSelection",
    "TrimPlaneSelection",
    "TrimSettings",
    "TrimFooter",
    "TrimPlaneDialog",
    "TrimPlaneType",
    "TrimPlaneRow",
    "TrimDialogOptions",
    "TrimFavoriteDialog",
    "TrimHud",
    "TrimOptionsDialog",
    "TrimRowButton",
    "TRIM_TOOL_OPTIONS",
    "TRIM_PLANE_TYPES",
    "TRIM_SELECTION_FILTERS",
    "TRIM_FACE_FILTERS",
    "TRIM_GEAR_ITEMS",
    "TRIM_PLANE_GEAR_ITEMS",
]

TRIM_TOOL_OPTIONS = ("Face or Plane", "New Plane")

#: The items of the Plane dialog Type dropdown, in NX 2606 order.
TRIM_PLANE_TYPES = (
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

#: The items of the viewport selection HUD dropdown on the Target row.
TRIM_SELECTION_FILTERS = (
    "Single Body",
    "Feature Bodies",
    "Bodies in Group",
    "Tangent Sheet Bodies",
    "Adjacent Sheet Bodies",
    "Connected Sheet Bodies",
    "Sheet and Adjacent Sheet Bodies",
)

#: The items of the viewport face filter dropdown on the tool row.
TRIM_FACE_FILTERS = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

TRIM_GEAR_ITEMS = (
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

TRIM_PLANE_GEAR_ITEMS = TRIM_GEAR_ITEMS

_CHECK_MARKS = "☑✓√\u221a●]"


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    """Popup item key: whitespace removed, decoration signs stripped."""
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-]+$", "", compact)


def _label_key(text: str) -> str:
    """Label key: case/space/hyphen insensitive, surrounding icons removed."""
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _count_of(text: str, prefix: str) -> int:
    compact = "".join(ch for ch in text if not ch.isspace())
    match = re.search(re.escape(prefix) + r"\(+(\d+)", compact, re.IGNORECASE)
    return int(match.group(1)) if match else -1


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(match.group(0)) if match else None


def _canonical(text: str, values: Sequence[str]) -> str | None:
    key = _label_key(text)
    if not key:
        return None
    for value in values:
        if _label_key(value) == key:
            return value
    for value in values:
        other = _label_key(value)
        if len(key) >= 5 and (other.startswith(key) or key.startswith(other)):
            return value
    return None


class TrimMenu:
    """A popup menu opened from a Trim Body (or Plane) dialog control."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog", anchor_y: int,
                 lines: Sequence["OcrLine"],
                 close_point: tuple[int, int]) -> None:
        self.dialog = dialog
        self.anchor_y = anchor_y
        self._lines = list(lines)
        self._close_point = close_point
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def _line(self, text: str, *, exact: bool, index: int) -> "OcrLine":
        wanted = _menu_key(text)
        wanted_key = wanted.lower()
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        matches: list["OcrLine"] = []
        for line in ordered:
            seen = _menu_key(line.text).lower()
            if exact:
                if seen == wanted_key:
                    matches.append(line)
            elif wanted in seen:
                matches.append(line)
        if not matches:
            for line in ordered:
                seen = _menu_key(line.text).lower()
                if len(seen) >= 5 and wanted_key and (
                        wanted_key.startswith(seen) or seen.startswith(wanted_key)):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Trim menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, exact: bool = True,
               index: int = 0) -> "OcrLine":
        line = self._line(text, exact=exact, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line

    def close(self) -> None:
        if self._open:
            # Click the dialog title bar: it dismisses the popup without
            # toggling the command (Escape would close the whole command).
            point = self._close_point
            try:
                rect = self.dialog.window.rect
                point = (rect.x + 40, rect.y + 12)
            except Exception:
                pass
            self.dialog.op.click(*point)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.5)
            self._open = False

    def __enter__(self) -> "TrimMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _TrimPart:
    """Base class for Trim Body dialog-group objects."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    # ------------------------------------------------------------------ OCR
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
            raise LookupError("Trim label %r not found" % needle)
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

    # ----------------------------------------------------------- coordinates
    @property
    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 25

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

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        if any(ch in line.text for ch in _CHECK_MARKS):
            x = line.x + 7
        else:
            x = line.x - 14
        rect = self.window.rect
        x = max(rect.x + 5, min(x, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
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
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if ((b > 100 and b > r + 35)
                        or (g > 80 and b > 90 and r < 120)
                        # Bright green check mark (NX 2606 Through Point row).
                        or (g > 150 and g > r + 40 and g > b + 60)):
                    hits += 1
        return hits >= 2

    @staticmethod
    def _set_text_row(op: "NXOperator", x: int, y: int,
                      value: float | int | str, *, settle: float = 0.25) -> None:
        op.double_click(x, y)
        op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            op.chord(key)
            op.wait(0.04)
        op.type_text(str(value))
        op.wait(0.08)
        op.chord("enter")
        op.wait(settle)

    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, contains: bool = False,
                   settle: float = 0.25) -> "OcrLine":
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        return line

    # --------------------------------------------------------------- menus
    def _popup_lines(self, row_top: int, *, y_offset: int = 12,
                     y_span: int = 320, x_frac: float = 0.40,
                     left: int | None = None, right: int | None = None,
                     exclude_keys: Sequence[str] = ()) -> list["OcrLine"]:
        rect = self.window.rect
        x0 = rect.x + int(rect.width * x_frac) if left is None else left
        x1 = rect.x + rect.width + 4 if right is None else right
        y0 = row_top + y_offset
        y1 = row_top + y_span
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(key) for key in exclude_keys}
        return [item for item in full
                if x0 <= item.x <= x1 and y0 <= item.y <= y1
                and item.text.strip() and _label_key(item.text) not in keys]

    def _open_dropdown(self, label: str, *, occurrence: int = 0,
                       contains: bool = False, y_span: int = 320,
                       x_frac: float = 0.40) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            raise LookupError("Trim menu for %r did not open" % label)
        return TrimMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True) -> None:
        menu = self._open_dropdown(label, occurrence=occurrence,
                                   contains=contains)
        menu.choose(item, exact=item_exact)


class TrimChoice(_TrimPart):
    """A text-labelled dropdown such as Tool Option."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog", label: str,
                 values: Sequence[str] | None = None, *,
                 occurrence: int = 0, y_span: int = 320,
                 x_frac: float = 0.40) -> None:
        super().__init__(dialog)
        self.label = label
        self.values = tuple(values) if values is not None else None
        self.occurrence = occurrence
        self.y_span = y_span
        self.x_frac = x_frac

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def value_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        line = self.label_line(lines=source)
        return self._value_line(line, lines=source)

    def value(self) -> str | None:
        line = self.value_line()
        return line.text.strip() if line is not None else None

    def mode(self) -> str | None:
        raw = self.value()
        if raw is None:
            return None
        if self.values:
            canonical = _canonical(raw, self.values)
            if canonical is not None:
                return canonical
        return raw

    def open_menu(self) -> TrimMenu:
        return self._open_dropdown(self.label, occurrence=self.occurrence,
                                   y_span=self.y_span, x_frac=self.x_frac)

    def set_mode(self, mode: str) -> None:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        self.open_menu().choose(name)
        self.op.wait(0.6)

    set = set_mode


class TrimValue(_TrimPart):
    """A numeric field such as Tolerance or Distance."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.contains = contains

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence,
                         contains=self.contains, lines=lines)

    def value(self) -> float | None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is None:
            return None
        return _first_number(value_line.text)

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        self.set_number(self.label, value, occurrence=self.occurrence,
                        contains=self.contains, settle=settle)


class TrimCheck(_TrimPart):
    """A checkbox identified by its OCR label (Preview, Offset)."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.contains = contains

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence,
                         contains=self.contains, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def checked(self) -> bool:
        return self._checkbox_checked(self.line())

    def toggle(self) -> None:
        line = self.line()
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def enable(self) -> None:
        if not self.checked():
            self.toggle()
            self.op.wait(0.3)

    def disable(self) -> None:
        if self.checked():
            self.toggle()
            self.op.wait(0.3)

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() != state:
            self.toggle()
            self.op.wait(0.3)


class TrimFold(_TrimPart):
    """A collapsible group such as ``Settings``."""

    _CHILD_LABELS = (
        "Tolerance",
        "Distance Tolerance",
        "Angle Tolerance",
        "Number of Planes",
        "Reverse Direction",
    )

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog", label: str,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def toggle(self) -> None:
        self.click()

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self._CHILD_LABELS}
        return any(item.y > header.y and item.y <= header.y + 130
                   and _label_key(item.text) in keys
                   and abs(item.x - header.x) < 120
                   for item in lines)

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class TrimSelection(_TrimPart):
    """A ``Select Body (n)`` / ``Select Face or Plane (n)`` row."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog", label: str,
                 prefix: str | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.prefix = prefix or "".join(label.split())

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return max(0, _count_of(self.row().text, self.prefix))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        # Click the row first so this picker is the active one, then pick.
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        elif line.text.strip().startswith(("X ", "× ", "✕ ")):
            # The clear icon is merged into the OCR line at its left edge.
            self.op.click(line.x + 3, self._row_y(line))
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 40,
                          self._row_y(line))
        self.op.wait(0.6)


class TrimPlaneSelection(_TrimPart):
    """The ``Select Object (n)`` / ``Select Planar Object (n)`` row of the
    secondary Plane dialog; the label depends on the selected Type."""

    _PREFIXES = ("SelectPlanarObject", "SelectObject", "SelectPlanarReference",
                 "SelectLine", "SelectCurve", "SelectPoint", "SelectFace",
                 "SelectSurface", "SelectAxis", "SelectCoordinateSystem")

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        candidates = [item for item in source
                      if re.search(r"Select[^()]*\(\d+\)", item.text.strip(),
                                   re.IGNORECASE)]
        candidates.sort(key=lambda item: (item.y, item.x))
        if not candidates:
            raise LookupError("Plane selection row not found")
        return candidates[0]

    def count(self) -> int:
        text = self.row().text
        compact = "".join(ch for ch in text if not ch.isspace())
        match = re.search(r"\(+(\d+)", compact)
        return int(match.group(1)) if match else 0

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        elif line.text.strip().startswith(("X ", "× ", "✕ ")):
            self.op.click(line.x + 3, self._row_y(line))
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 40,
                          self._row_y(line))
        self.op.wait(0.6)


class TrimSettings(_TrimPart):
    """The collapsible Settings group: Tolerance."""

    def __init__(self, dialog: "TrimDialog") -> None:
        super().__init__(dialog)
        self._fold = TrimFold(dialog, "Settings")
        self.tolerance = TrimValue(dialog, "Tolerance")

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self._fold.header(lines=lines)

    def expanded(self) -> bool:
        return self._fold.expanded()

    def expand(self) -> None:
        self._fold.expand()

    def collapse(self) -> None:
        self._fold.collapse()

    def set_tolerance(self, value: float | int | str) -> None:
        self.tolerance.set(value)

    def values(self) -> dict[str, float | None]:
        return {"tolerance": self.tolerance.value()}


class TrimFooter(_TrimPart):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        lines = self.lines()
        matches = [item for item in lines
                   if _label_key(item.text) == "preview"]
        if not matches:
            return False
        matches.sort(key=lambda item: item.y)
        return self._checkbox_checked(matches[0])

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        # NX updates the Preview checkbox / viewport asynchronously; a 0.4 s
        # wait made preview_enabled() read the stale state right after a toggle.
        self.op.wait(0.9)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def _button(self, label: str, *,
                settle: float = 1.5) -> "OcrLine":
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


class TrimRowButton(_TrimPart):
    """A clickable row such as ``Reverse Direction``."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog",
                 label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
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
        self.op.click(*line.center)
        self.op.wait(0.6)


class TrimFavoriteDialog(_TrimPart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "TrimDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _field_line(self, label: str) -> "OcrLine":
        matches = [item for item in self.lines()
                   if _label_key(item.text) == _label_key(label)]
        if not matches:
            headers = [item for item in self.lines()
                       if _label_key(item.text) == "favorite"]
            if headers:
                self.window.focus()
                self.op.click(*sorted(headers, key=lambda i: i.y)[0].center)
                self.op.wait(0.6)
                matches = [item for item in self.lines()
                           if _label_key(item.text) == _label_key(label)]
        if not matches:
            raise LookupError("favorite field %r not found" % label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
        self.window.focus()
        self.op.click(self.window.rect.x + 200, self._row_y(line))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(text)
        self.op.wait(0.2)

    def set_name(self, text: str) -> None:
        self._fill("Name", text)

    def set_description(self, text: str) -> None:
        self._fill("Description", text)

    def level(self) -> str | None:
        lines = self.lines()
        label = self._field_line("Level")
        value = self._value_line(label, lines=lines)
        return value.text.strip() if value is not None else None

    def set_level(self, name: str) -> None:
        line = self._field_line("Level")
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 8 <= item.y <= line.y + 90]
        if not popup:
            raise LookupError("favorite Level menu did not open")
        TrimMenu(self.dialog, line.y, popup, point).choose(name)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class TrimDialogOptions:
    """Title-bar gear menu and the Help / Close icons."""

    def __init__(self, dialog: "TrimDialog | TrimPlaneDialog") -> None:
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
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in TRIM_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 210
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Trim Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> TrimFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(TrimFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return TrimFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> TrimFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(TrimFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return TrimFavoriteDialog(self.dialog, win)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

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

    def _title_lines(self) -> list["OcrLine"]:
        self._rebind()
        rect = self.dialog.window.rect
        lines = self.dialog.read_lines()
        return [item for item in lines if item.y <= rect.y + 28
                and item.x > rect.x + rect.width // 2]

    def close_titlebar(self) -> None:
        line = next((item for item in sorted(self._title_lines(),
                                             key=lambda i: i.x)
                     if item.text.strip() in ("X", "x", "×", "✕")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 18, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def help_titlebar(self) -> None:
        line = next((item for item in self._title_lines()
                     if item.text.strip() in ("?", "？")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 42, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(1.0)

    def reset_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 72,
                      window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def close(self) -> None:
        self.close_titlebar()

    def help_dialog(self) -> None:
        self.help()


class TrimPlaneType(_TrimPart):
    """Top dropdown of the secondary Plane dialog."""

    def _type_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in TRIM_PLANE_TYPES}
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 70
                   and _label_key(item.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def mode(self) -> str | None:
        line = self._type_line()
        if line is None:
            return None
        return _canonical(line.text, TRIM_PLANE_TYPES) or line.text.strip()

    def shortcuts_shown(self) -> bool:
        return self._type_line() is None

    def open_menu(self) -> TrimMenu:
        self.refresh()
        self.window.focus()
        line = self._type_line()
        rect = self.window.rect
        if line is not None:
            row_top = line.y
            row_y = self._row_y(line)
            point = (rect.x + rect.width - 25, row_y)
            y_span = 380
        else:
            row_top = rect.y + 40
            row_y = rect.y + 50
            point = (rect.x + rect.width - 20, row_y)
            # With shortcut icons the dropdown is taller (Hide Shortcuts at
            # the bottom) and reaches ~455 px below the top of the dialog.
            y_span = 470
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(row_top, y_offset=8, y_span=y_span,
                                  left=rect.x - 40, right=rect.x + 250)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(row_top, y_offset=8, y_span=y_span,
                                      left=rect.x - 40, right=rect.x + 250)
        if not popup:
            raise LookupError("Plane Type menu did not open")
        return TrimMenu(self.dialog, row_top, popup, point)

    def _shortcuts_item(self, menu: TrimMenu) -> str:
        keys = {_menu_key(item) for item in menu.items}
        if _menu_key("Show Shortcuts") in keys:
            return "Show Shortcuts"
        if _menu_key("Hide Shortcuts") in keys:
            return "Hide Shortcuts"
        raise LookupError("Shortcuts item not found; visible items: %s"
                          % ", ".join(menu.items)[:200])

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        menu.choose(self._shortcuts_item(menu))
        self.op.wait(0.6)

    def set_type(self, name: str) -> None:
        match = _canonical(name, TRIM_PLANE_TYPES)
        if match is None:
            raise ValueError("unknown Plane type: %r" % name)
        if self.shortcuts_shown():
            # Shortcut icons hide the type text: hide them from the arrow menu.
            rect = self.window.rect
            self.window.focus()
            self.op.click(rect.x + rect.width - 20, rect.y + 50)
            self.op.wait(0.8)
            self.op.move(900, 950)
            self.op.wait(0.3)
            full = self.op.ocr(full_screen=True)
            hide = next((item for item in full
                         if _menu_key(item.text) == _menu_key("Hide Shortcuts")
                         and item.x > rect.x - 60), None)
            if hide is not None:
                self.op.click(*hide.center)
                self.op.wait(0.7)
        self.open_menu().choose(match)
        self.op.wait(0.8)

    set = set_type


class TrimPlaneDialog(_TrimPart):
    """The secondary **Plane** dialog opened from ``Specify Plane``."""

    TITLE = "Plane"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.type = TrimPlaneType(self)
        self.selection = TrimPlaneSelection(self)
        self.offset = TrimCheck(self, "Offset")
        self.distance = TrimValue(self, "Distance")
        self._orientation = TrimFold(self, "Plane Orientation")
        self.reverse_direction = TrimRowButton(self, "Reverse Direction")
        self.footer = TrimPlaneFooter(self)
        self.dialog_options = TrimDialogOptions(self)

    # lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "TrimPlaneDialog":
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        deadline = _now() + max(timeout, 10.0)
        while existing is None and _now() < deadline:
            time.sleep(0.3)
            existing = next((w for w in windows()
                             if w.process == "ugraf.exe"
                             and w.title.strip() == cls.TITLE), None)
        if existing is None:
            raise RuntimeError("Plane dialog did not appear")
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
            raise LookupError("Plane label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # helpers
    def _offset_lines(self) -> list["OcrLine"]:
        return [item for item in self.lines()
                if _label_key(item.text) == "offset"]

    def offset_enabled(self) -> bool:
        """Offset is on when the Distance row is visible."""
        try:
            self.find("Distance", exact=True)
            return True
        except LookupError:
            return False

    def enable_offset(self) -> None:
        if self.offset_enabled():
            return
        matches = self._offset_lines()
        if not matches:
            raise LookupError("Offset group not found")
        # With offset off there are two 'Offset' labels (group header and the
        # checkbox); the checkbox is the lower one.  At Distance has its own
        # Distance field already.
        line = sorted(matches, key=lambda item: item.y)[-1]
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.6)

    def orientation_expanded(self) -> bool:
        return self._orientation.expanded()

    def expand_orientation(self) -> None:
        self._orientation.expand()

    def collapse_orientation(self) -> None:
        self._orientation.collapse()

    def set_offset(self, distance: float | int | str, *,
                   reverse: bool = False) -> None:
        if reverse:
            self.reverse_direction.click()
        self.enable_offset()
        self.distance.set(distance)
        self.op.wait(0.4)

    def ok(self) -> None:
        self.footer.ok()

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


class TrimPlaneFooter(_TrimPart):
    """Plane dialog footer: OK / Cancel (Apply is not offered by NX)."""

    def _button(self, label: str, *, settle: float = 1.5) -> "OcrLine":
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return line

    def ok(self) -> None:
        self._button("OK", settle=2.0)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.0)


class TrimPlaneRow(_TrimPart):
    """The ``Specify Plane`` row of the Trim Body dialog (New Plane mode)."""

    LABEL = "Specify Plane"

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.LABEL, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def _point(self, offset: int) -> tuple[int, int]:
        line = self.row()
        rect = self.window.rect
        return (rect.x + rect.width + offset, self._row_y(line))

    def open_plane_dialog(self) -> "TrimPlaneDialog":
        """Click the plane constructor icon; wait for the Plane window."""
        x, y = self._point(-82)
        self.window.focus()
        self.op.click(x, y)
        return TrimPlaneDialog.open(self.op)

    def open_menu(self) -> TrimMenu:
        """The icon-only plane shortcut menu under the dropdown arrow."""
        x, y = self._point(-25)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        line = self.row()
        popup = [item for item in full
                 if rect.x - 160 <= item.x <= rect.x + rect.width + 4
                 and line.y <= item.y <= line.y + 420
                 and item.text.strip()]
        if not popup:
            raise LookupError("plane shortcut menu did not open")
        return TrimMenu(self.dialog, line.y, popup, (rect.x + 40, rect.y + 12))

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[-1].center)
        else:
            x, y = self._point(-40)
            self.op.click(x, y)
        self.op.wait(0.6)


class TrimHud:
    """The viewport selection HUD shown while a selection row is active."""

    FILTER_KEYS = ({_label_key(name) for name in TRIM_SELECTION_FILTERS}
                   | {_label_key(name) for name in TRIM_FACE_FILTERS})

    def __init__(self, dialog: "TrimDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if _label_key(item.text) in self.FILTER_KEYS]
        if not matches:
            raise LookupError("selection HUD not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def face_line(self) -> "OcrLine | None":
        """The face filter dropdown, present while the tool row is active."""
        keys = {_label_key(name) for name in TRIM_FACE_FILTERS}
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full if _label_key(item.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def visible(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        line = self.line()
        return (_canonical(line.text, TRIM_FACE_FILTERS)
                or _canonical(line.text, TRIM_SELECTION_FILTERS)
                or line.text.strip())

    def _arrow_point(self) -> tuple[int, int]:
        line = self.line()
        return (line.x + 120, self.dialog._row_y(line))

    def open_filter_menu(self) -> TrimMenu:
        point = self._arrow_point()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        line = self.line()
        popup = [item for item in full
                 if line.x - 30 <= item.x <= line.x + 300
                 and line.y + 8 <= item.y <= line.y + 240
                 and _label_key(item.text) in self.FILTER_KEYS]
        if not popup:
            raise LookupError("selection filter menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_filter(self, name: str) -> None:
        match = _canonical(name, TRIM_SELECTION_FILTERS)
        if match is None:
            raise ValueError("unknown selection filter: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.6)

    def open_face_filter_menu(self) -> TrimMenu:
        line = self.face_line()
        if line is None:
            raise LookupError("face filter dropdown not visible")
        point = (line.x + 145, self.dialog._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in TRIM_FACE_FILTERS}
        popup = [item for item in full
                 if line.x - 30 <= item.x <= line.x + 300
                 and line.y + 8 <= item.y <= line.y + 240
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("face filter menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_face_filter(self, name: str) -> None:
        match = _canonical(name, TRIM_FACE_FILTERS)
        if match is None:
            raise ValueError("unknown face filter: %r" % name)
        self.open_face_filter_menu().choose(match)
        self.op.wait(0.6)

    def open_options(self) -> "TrimOptionsDialog":
        line = self.line()
        face = self.face_line()
        x = (face.x + 345) if face is not None else (line.x + 175)
        self.op.click(x, self.dialog._row_y(line))
        self.op.wait(1.0)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return TrimOptionsDialog(self, win)

    def open_shortcut_menu(self) -> TrimMenu:
        line = self.line()
        face = self.face_line()
        x = (face.x + 375) if face is not None else (line.x + 212)
        point = (x, self.dialog._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 60 <= item.x <= line.x + 420
                 and line.y <= item.y <= line.y + 320
                 and item.text.strip()]
        if not popup:
            raise LookupError("selection shortcut menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class TrimOptionsDialog:
    """The ``Options`` window opened by the HUD ``...`` button."""

    TITLE = "Options"

    def __init__(self, hud: TrimHud, window: Window) -> None:
        self.hud = hud
        self.op = hud.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _line(self, label: str) -> "OcrLine":
        wanted = _label_key(label)
        matches = [item for item in self.lines()
                   if _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Options label %r not found" % label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def chain_between_checked(self) -> bool:
        line = self._line("Chain Between")
        shot = self.op.screenshot(window=self.window)
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 26)
        x1 = min(rect.x + rect.width - 1, line.x + 2)
        hits = 0
        for y in range(max(rect.y, line.y + 1),
                       min(rect.y + rect.height - 1, line.y + line.height - 1), 2):
            for x in range(x0, x1, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
                    hits += 1
        return hits >= 2

    def toggle_chain_between(self) -> None:
        line = self._line("Chain Between")
        self.window.focus()
        self.op.click(max(self.window.rect.x + 5, line.x - 14),
                      line.y + max(4, line.height // 2))
        self.op.wait(0.5)

    def tangent_angle(self) -> float | None:
        line = self._line("Tangent Angle (Degrees)")
        candidates = [item for item in self.lines()
                      if item.x > line.x + 40 and abs(item.y - line.y) <= 10
                      and _first_number(item.text) is not None]
        return _first_number(candidates[0].text) if candidates else None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self._line("Tangent Angle (Degrees)")
        candidates = [item for item in self.lines()
                      if item.x > line.x + 40 and abs(item.y - line.y) <= 10
                      and _first_number(item.text) is not None]
        if candidates:
            x, y = candidates[0].center
        else:
            x, y = self.window.rect.x + 220, line.y + line.height // 2
        _TrimPart._set_text_row(self.op, int(x), int(y), value)

    def close(self) -> None:
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "close"), None)
        self.window.focus()
        if line is not None:
            self.op.click(*line.center)
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 18,
                          self.window.rect.y + 12)
        self.op.wait(0.6)


class TrimDialog:
    """The whole NX Trim Body dialog and its group objects."""

    TITLE = "Trim Body"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.target = TrimSelection(self, "Select Body", "SelectBody")
        self.tool_option = TrimChoice(self, "Tool Option", TRIM_TOOL_OPTIONS,
                                      y_span=240)
        self.tool = TrimSelection(self, "Select Face or Plane",
                                  "SelectFaceorPlane")
        self.specify_plane = TrimPlaneRow(self)
        self.reverse_direction = TrimRowButton(self, "Reverse Direction")
        self.settings = TrimSettings(self)
        self.footer = TrimFooter(self)
        self.dialog_options = TrimDialogOptions(self)
        self.hud = TrimHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "TrimDialog":
        """Return the open Trim Body dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Trim Body")
            deadline = _now() + max(timeout, 20.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Trim Body dialog did not appear")
        existing.focus()
        op.wait(0.4)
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
            raise LookupError("Trim Body label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def mode(self) -> str | None:
        return self.tool_option.mode()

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

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    # -------------------------------------------------------------- helpers
    def select_target(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.target.select_at(x, y, settle=settle)

    def select_tool(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.tool.select_at(x, y, settle=settle)

    def open_plane_dialog(self) -> TrimPlaneDialog:
        return self.specify_plane.open_plane_dialog()

    def reverse(self) -> None:
        self.reverse_direction.click()

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
