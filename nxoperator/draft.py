"""Objects for the NX 2606 **Draft** dialog.

The module wraps the Draft command (Home > Base > Draft) as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    draft = op.open_draft()
    draft.type.set_mode("Face")
    draft.method.set_mode("Stationary Face")
    draft.stationary_face.select_at(900, 400)
    draft.faces.select_at(600, 650)
    draft.angle.set(10)
    draft.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen.  Its layout changes with the Draft type and the Draft method:

* **Type** (top dropdown) - ``Face`` / ``Edge`` / ``Tangent to Face`` /
  ``Parting Edge`` and the ``Show Shortcuts`` toggle.
* **Draw Direction** - ``Specify Vector`` row with Reverse Direction, the
  full **Vector** dialog, the quick vector menu, and the ``Infer Vector``
  status line.
* **Draft References** - ``Draft Method`` (``Stationary Face`` /
  ``Parting Face`` / ``Stationary and Parting Face``), the stationary face,
  the parting face and ``Draft Both Sides``.
* **Faces to Draft** / **Stationary Edges** / **Tangent Faces** /
  **Parting Edges** - selection row(s), ``Angle``, ``Add New Set``,
  ``List`` and (Edge type) ``Variable Draft Points``.
* **Settings** - ``Draft Method`` (``Isocline Draft`` / ``True Draft``),
  ``Distance Tolerance`` and ``Angle Tolerance``.
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu ``Dialog Options`` / ``Hide Collapsed Groups`` /
  ``Save Favorite`` / ``Save Favorite As...`` / ``Collapse Dialog`` /
  ``Reset`` / ``Help``, plus the Help and Close icons.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "DraftDialog",
    "DraftType",
    "DraftDirection",
    "DraftVectorDialog",
    "DraftChoice",
    "DraftValue",
    "DraftCheck",
    "DraftFold",
    "DraftAngle",
    "DraftSelection",
    "DraftList",
    "DraftVariablePoints",
    "DraftSettings",
    "DraftFooter",
    "DraftFavoriteDialog",
    "DraftDialogOptions",
    "DraftMenu",
    "DRAFT_TYPES",
    "DRAFT_METHODS",
    "DRAFT_SETTINGS_METHODS",
    "DRAFT_VECTOR_TYPES",
    "DRAFT_QUICK_VECTORS",
    "DRAFT_GEAR_ITEMS",
    "DRAFT_LOCATIONS",
]


DRAFT_TYPES = ("Face", "Edge", "Tangent to Face", "Parting Edge")

DRAFT_METHODS = (
    "Stationary Face",
    "Parting Face",
    "Stationary and Parting Face",
)

DRAFT_SETTINGS_METHODS = ("Isocline Draft", "True Draft")

DRAFT_VECTOR_TYPES = (
    "Fixed",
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

# Items offered by the quick menu on the Draw Direction dropdown arrow.
DRAFT_QUICK_VECTORS = (
    "Inferred Vector",
    "XC",
    "YC",
    "ZC",
    "-XC",
    "-YC",
    "-ZC",
    "View Direction",
    "By Coefficients",
    "By Expression",
)

DRAFT_GEAR_ITEMS = (
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

DRAFT_LOCATIONS = ("% Arc Length",)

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


class DraftMenu:
    """A popup menu opened from a Draft dialog control."""

    def __init__(self, dialog: "DraftDialog", anchor_y: int,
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
                "Draft menu item %r not found; visible items: %s"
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

    def __enter__(self) -> "DraftMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _DraftPart:
    """Base class for Draft dialog-group objects."""

    def __init__(self, dialog: "DraftDialog") -> None:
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
            raise LookupError("Draft label %r not found" % needle)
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
        return self.window.rect.x + self.window.rect.width - 18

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
                if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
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
                       x_frac: float = 0.40) -> DraftMenu:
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
            raise LookupError("Draft menu for %r did not open" % label)
        return DraftMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True) -> None:
        menu = self._open_dropdown(label, occurrence=occurrence,
                                   contains=contains)
        menu.choose(item, exact=item_exact)


class DraftChoice(_DraftPart):
    """A text-labelled dropdown such as Draft Method or Location."""

    def __init__(self, dialog: "DraftDialog", label: str,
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

    def open_menu(self) -> DraftMenu:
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
        self.op.wait(0.5)

    set = set_mode

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        keys = {_menu_key(item) for item in menu.items}
        for name in ("Show Shortcuts", "Hide Shortcuts"):
            if _menu_key(name) in keys:
                menu.choose(name)
                self.op.wait(0.6)
                return
        menu.close()


class DraftValue(_DraftPart):
    """A numeric field such as Distance Tolerance or Angle Tolerance."""

    def __init__(self, dialog: "DraftDialog", label: str, *,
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
        return _first_number(value_line.text) if value_line is not None else None

    def set(self, value: float | int | str, *,
            settle: float = 0.25) -> "OcrLine":
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 197), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        return line

    set_value = set


class DraftAngle(_DraftPart):
    """The per-set Angle field (its label becomes ``Angle n`` once a set exists)."""

    def __init__(self, dialog: "DraftDialog") -> None:
        super().__init__(dialog)

    def _angles(self, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if re.fullmatch(r"angle\d*", _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    def line(self, index: int = 0, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        matches = self._angles(lines)
        if len(matches) <= index:
            raise LookupError("Draft Angle field not found")
        return matches[index]

    def value(self, index: int = 0) -> float | None:
        lines = self.lines()
        line = self.line(index, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        return _first_number(value_line.text) if value_line is not None else None

    def set(self, value: float | int | str, index: int = 0, *,
            settle: float = 0.25) -> "OcrLine":
        lines = self.lines()
        line = self.line(index, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 197), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        return line


class DraftCheck(_DraftPart):
    """A checkbox identified by its OCR label (Draft Both Sides, ...)."""

    def __init__(self, dialog: "DraftDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.contains = contains

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence,
                         contains=self.contains, lines=lines)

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


class DraftFold(_DraftPart):
    """A collapsible group such as ``List`` or ``Settings``."""

    def __init__(self, dialog: "DraftDialog", label: str,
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
        return False

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class DraftList(DraftFold):
    """The ``List`` group holding one row per draft set."""

    def __init__(self, dialog: "DraftDialog", occurrence: int = 0) -> None:
        super().__init__(dialog, "List", occurrence=occurrence)

    def expanded(self) -> bool:
        """Expanded when the following Settings header has moved below it."""
        lines = self.lines()
        header = self.header(lines=lines)
        settings = [item for item in lines
                    if _label_key(item.text) == "settings"
                    and item.y > header.y]
        if settings:
            return sorted(settings, key=lambda i: i.y)[0].y - header.y > 60
        # Edge mode has Variable Draft Points + List; fall back to row content.
        return bool(self.rows())

    def rows(self) -> list[str]:
        lines = self.lines()
        header = self.header(lines=lines)
        rect = self.window.rect
        candidates = [item for item in lines
                      if header.y + 16 <= item.y <= header.y + 220
                      and item.x >= rect.x + 20
                      and _label_key(item.text) not in
                      ("settings", "variabledraftpoints", "list")]
        candidates.sort(key=lambda item: (item.y, item.x))
        rows: list[str] = []
        last_y: int | None = None
        for item in candidates:
            text = item.text.strip()
            if not text:
                continue
            if last_y is None or abs(item.y - last_y) > 12:
                rows.append(text)
            else:
                rows[-1] = rows[-1] + " " + text
            last_y = item.y
        return rows


class DraftSelection(_DraftPart):
    """A ``Select Face (n)`` / ``Select Edge (n)`` row."""

    def __init__(self, dialog: "DraftDialog", label: str,
                 prefix: str | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.prefix = prefix or "".join(label.split())

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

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
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 40,
                          self._row_y(line))
        self.op.wait(0.6)


class DraftVectorDialog(_DraftPart):
    """The small **Vector** window opened from ``Specify Vector``."""

    TITLE = "Vector"

    def __init__(self, dialog: "DraftDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def type_line(self) -> "OcrLine":
        lines = sorted(self.lines(), key=lambda i: (i.y, i.x))
        candidate = next((item for item in lines
                          if item.y > self.window.rect.y + 20
                          and item.text.strip()
                          and _label_key(item.text) not in
                          ("vectororientation", "reversedirection")), None)
        if candidate is None:
            raise LookupError("Vector type row not found")
        return candidate

    def type(self) -> str | None:
        raw = self.type_line().text.strip()
        return _canonical(raw, DRAFT_VECTOR_TYPES) or raw

    def open_type_menu(self) -> DraftMenu:
        line = self.type_line()
        point = (self.window.rect.x + self.window.rect.width - 25,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y <=
                 self.window.rect.y + 500]
        if not popup:
            raise LookupError("Vector type menu did not open")
        return DraftMenu(self.dialog, line.y, popup, point)

    def choose_type(self, name: str) -> None:
        canonical = _canonical(name, DRAFT_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown vector type: %r" % name)
        self.open_type_menu().choose(canonical)
        self.refresh()

    def reverse(self) -> None:
        line = self.find("Reverse Direction", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.5)

    def set_coefficients(self, x: float, y: float, z: float) -> None:
        """Fill I/J/K after choosing **By Coefficients**."""
        self.refresh()
        cartesian = self.find("Cartesian", contains=True)
        field_x = self.window.rect.x + self.window.rect.width - 85
        for index, value in enumerate((x, y, z)):
            row_y = cartesian.y + 30 + index * 25
            self.window.focus()
            self._set_text_row(self.op, int(field_x), int(row_y), value)

    def set_expression(self, text: str) -> None:
        line = self.find("Expression", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.2)
        self.op.type_text(text)
        self.op.chord("enter")
        self.op.wait(0.3)

    def set_angle(self, value: float | int | str) -> None:
        line = self.find("Angle", contains=True)
        self.window.focus()
        self._set_text_row(self.op, int(line.x + 197), self._row_y(line), value)

    def ok(self) -> None:
        self.refresh()
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.2)
        self.dialog.refresh()

    accept = ok

    def cancel(self) -> None:
        self.refresh()
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(1.0)
        self.dialog.refresh()


class DraftDirection(_DraftPart):
    """Draw Direction group: Specify Vector row and its vector pickers."""

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Vector", contains=True, lines=lines)

    def _row_point(self, dx: int) -> tuple[int, int]:
        line = self.row()
        point = (int(line.x) + dx, self._row_y(line))
        self.window.focus()
        self.op.click(*point)
        return point

    def reverse(self) -> None:
        """Click the crossed-arrows (Reverse Direction) icon of the row."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 98,
                      self._row_y(line))
        self.op.wait(0.5)

    def vector_dialog(self) -> DraftVectorDialog:
        """Click the vector icon to open the full **Vector** dialog."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 70,
                      self._row_y(line))
        self.op.wait(1.0)
        win = self.op.find_window("Vector", exact=True, timeout=3.0)
        return DraftVectorDialog(self.dialog, win)

    def open_menu(self) -> DraftMenu:
        """Open the quick vector menu on the row's dropdown arrow."""
        line = self.row()
        point = (self.window.rect.x + self.window.rect.width - 25,
                 line.y + 2)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x + self.window.rect.width - 110 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y - 5 <= item.y <= line.y + 330
                 and len(item.text.strip()) >= 2
                 and _label_key(item.text) != "specifyvector"]
        if not popup:
            raise LookupError("Draw Direction menu did not open")
        return DraftMenu(self.dialog, line.y, popup, point)

    def set_axis(self, name: str) -> None:
        aliases = {"XC-axis": "XC", "YC-axis": "YC", "ZC-axis": "ZC",
                   "-XC-axis": "-XC", "-YC-axis": "-YC", "-ZC-axis": "-ZC"}
        quick = aliases.get(name, name)
        try:
            menu = self.open_menu()
            try:
                menu.choose(quick)
                return
            except LookupError:
                menu.close()
                raise
        except LookupError:
            pass
        # Fall back to the full Vector dialog when OCR cannot read the
        # icon-only quick menu entry.
        dialog_type = {
            "XC": "XC-axis", "YC": "YC-axis", "ZC": "ZC-axis",
            "-XC": "-XC-axis", "-YC": "-YC-axis", "-ZC": "-ZC-axis",
        }.get(quick, quick)
        vector = self.vector_dialog()
        vector.choose_type(dialog_type)
        vector.ok()


class DraftVariablePoints(_DraftPart):
    """Edge type's **Variable Draft Points** group."""

    def __init__(self, dialog: "DraftDialog") -> None:
        super().__init__(dialog)
        self.variable_angle = DraftValue(dialog, "Variable Angle")
        self.location = DraftChoice(dialog, "Location")
        self.location_value = DraftValue(dialog, "% Arc Length", occurrence=1)
        self.list = DraftList(dialog, occurrence=1)

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Variable Draft Points", lines=lines)

    def expanded(self) -> bool:
        keys = {_label_key(item.text) for item in self.lines()}
        return "variableangle" in keys

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.6)

    def specify_point(self) -> None:
        line = self.find("Specify Point", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_point_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def set_variable_angle(self, value: float | int | str) -> None:
        self.expand()
        self.variable_angle.set(value)

    def set_location(self, mode: str) -> None:
        self.expand()
        self.location.set_mode(mode)

    def set_location_value(self, value: float | int | str) -> None:
        self.expand()
        self.location_value.set(value)


class DraftSettings(_DraftPart):
    """Settings group: Draft Method (Isocline / True Draft) and tolerances."""

    def __init__(self, dialog: "DraftDialog") -> None:
        super().__init__(dialog)
        self.draft_method = DraftChoice(dialog, "Draft Method",
                                        DRAFT_SETTINGS_METHODS, occurrence=1,
                                        y_span=220)
        self.distance_tolerance = DraftValue(dialog, "Distance Tolerance")
        self.angle_tolerance = DraftValue(dialog, "Angle Tolerance")

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Settings", lines=lines)

    def expanded(self) -> bool:
        keys = {_label_key(item.text) for item in self.lines()}
        return "distancetolerance" in keys or "angletolerance" in keys

    def expand(self) -> None:
        if self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.7)

    def collapse(self) -> None:
        if not self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def set_draft_method(self, name: str) -> None:
        self.expand()
        self.draft_method.set_mode(name)

    def set_distance_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.distance_tolerance.set(value)

    def set_angle_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.angle_tolerance.set(value)

    def values(self) -> dict[str, float | None]:
        self.expand()
        return {
            "distance_tolerance": self.distance_tolerance.value(),
            "angle_tolerance": self.angle_tolerance.value(),
        }


class DraftFooter(_DraftPart):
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
        self.op.wait(0.4)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def _button(self, label: str, *,
                settle: float = 1.4) -> "OcrLine":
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


class DraftFavoriteDialog(_DraftPart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "DraftDialog", window: Window) -> None:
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
        DraftMenu(self.dialog, line.y, popup, point).choose(name)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class DraftDialogOptions:
    """Title-bar gear menu and the Help / Close icons."""

    def __init__(self, dialog: "DraftDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> DraftMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in DRAFT_GEAR_ITEMS}
        known.add("dialogoptions")
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 170
                 and window.rect.y + 20 <= item.y <= window.rect.y + 340
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Draft Dialog Options menu did not open")
        return DraftMenu(self.dialog, window.rect.y, popup, point)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> DraftFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(DraftFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return DraftFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> DraftFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(DraftFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return DraftFavoriteDialog(self.dialog, win)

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


class DraftType(_DraftPart):
    """Top dropdown: Face / Edge / Tangent to Face / Parting Edge."""

    _FORM_ANCHORS = {
        "Face": "Draft References",
        "Edge": "Stationary Edges",
        "Tangent to Face": "Tangent Faces",
        "Parting Edge": "Parting Edges",
    }

    def _type_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in DRAFT_TYPES}
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 70
                   and _label_key(item.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def mode(self) -> str | None:
        line = self._type_line()
        if line is not None:
            return _canonical(line.text, DRAFT_TYPES)
        # Shortcut icons hide the type text; fall back to the form anchor.
        keys = {_label_key(item.text) for item in self.lines()}
        for name, anchor in self._FORM_ANCHORS.items():
            if _label_key(anchor) in keys:
                return name
        return None

    def shortcuts_shown(self) -> bool:
        return self._type_line() is None

    def open_menu(self) -> DraftMenu:
        self.refresh()
        self.window.focus()
        line = self._type_line()
        rect = self.window.rect
        if line is not None:
            row_top = line.y
            row_y = self._row_y(line)
            point = (rect.x + 140, row_y)
        else:
            row_top = rect.y + 40
            row_y = rect.y + 50
            point = (rect.x + rect.width - 20, row_y)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(row_top, y_offset=8, y_span=125,
                                  left=rect.x - 40, right=rect.x + 175)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(row_top, y_offset=8, y_span=125,
                                      left=rect.x - 40, right=rect.x + 175)
        if not popup:
            raise LookupError("Draft Type menu did not open")
        return DraftMenu(self.dialog, row_top, popup, point)

    def _shortcuts_item(self, menu: DraftMenu) -> str:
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

    def _wait_form(self, name: str) -> bool:
        try:
            anchor = self._FORM_ANCHORS[name]
        except KeyError:
            return False
        for _attempt in range(12):
            keys = {_label_key(item.text) for item in self.lines()}
            if _label_key(anchor) in keys:
                return True
            self.op.wait(0.35)
        return False

    def set_mode(self, name: str) -> None:
        match = _canonical(name, DRAFT_TYPES)
        if match is None:
            raise ValueError("unknown Draft type: %r" % name)
        if self.shortcuts_shown():
            # Shortcut icons are showing: open the arrow menu and hide them.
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
        self.op.wait(0.6)
        self._wait_form(match)

    set = set_mode


class DraftRowButton(_DraftPart):
    """A clickable row such as ``Reverse Side``."""

    def __init__(self, dialog: "DraftDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def click(self) -> None:
        line = self.find(self.label, contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.5)


class DraftDialog:
    """The whole NX Draft dialog and its group objects."""

    TITLE = "Draft"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = DraftType(self)
        self.direction = DraftDirection(self)
        self.method = DraftChoice(self, "Draft Method", DRAFT_METHODS,
                                  y_span=260)
        self.draft_method = self.method
        self.stationary_face = DraftSelection(
            self, "Select Stationary Face", "SelectStationaryFace")
        self.parting_face = DraftSelection(
            self, "Select Parting Face", "SelectPartingFace")
        self.stationary_parting_face = DraftSelection(
            self, "Select Stationary Parting Face",
            "SelectStationaryPartingFace")
        self.faces = DraftSelection(self, "Select Face", "SelectFace")
        self.angle = DraftAngle(self)
        self.draft_both_sides = DraftCheck(self, "Draft Both Sides")
        self.symmetric_angle = DraftCheck(self, "Symmetric Angle")
        self.face_list = DraftList(self, occurrence=0)
        # Edge type
        self.stationary_edge = DraftSelection(self, "Select Edge",
                                              "SelectEdge")
        self.reverse_side = DraftRowButton(self, "Reverse Side")
        self.variable_draft_points = DraftVariablePoints(self)
        self.settings = DraftSettings(self)
        self.footer = DraftFooter(self)
        self.dialog_options = DraftDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "DraftDialog":
        """Return the open Draft dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Draft")
            deadline = _now() + max(timeout, 15.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Draft dialog did not appear")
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
            raise LookupError("Draft label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> DraftMenu:
        return self.dialog_options.open_menu()

    def mode(self) -> str | None:
        return self.type.mode()

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self) -> DraftFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> DraftFavoriteDialog:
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
    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def add_new_set(self) -> None:
        """Click ``Add New Set`` (falls back to its + icon beside Angle)."""
        self.window.focus()
        try:
            line = self.find("Add New Set", contains=True)
            self.op.click(*line.center)
        except LookupError:
            angle = self.angle.line()
            self.op.click(self.window.rect.x + self.window.rect.width - 14,
                          self._row_y(angle) + 30)
        self.op.wait(0.8)

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
