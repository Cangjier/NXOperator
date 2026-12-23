"""Objects for the NX 2606 **Shell** dialog.

The module wraps the complete Shell command interface as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    shell = op.open_shell()
    shell.type.set_mode("open")
    shell.face.select_at(900, 450)
    shell.thickness.set(5)
    shell.alternate.expand()
    shell.alternate.select_at(1200, 720)
    shell.alternate.set_thickness(3)
    shell.settings.expand()
    shell.settings.set_tolerance(0.02)
    shell.footer.show_result()
    shell.footer.ok()

Everything is pure UI automation built on OCR, real pointer and keyboard
events; no NX SDK is imported.  The dialog is docked and grows as groups
(``Alternate Thickness`` / ``Settings`` / ``List``) are expanded, so every
object refreshes the window rectangle before it reads labels.

The controls observed on Designcenter / NX 2606 (1832x1026):

* **Type** - ``Open`` / ``Closed`` and the ``Show Shortcuts`` toggle
  (which replaces the text dropdown by the two open/closed icon buttons).
* **Face** (open) - ``Select Face (n)`` plus the viewport selection rule
  toolbar (``Tangent Faces``) and its ``...`` Options window.
* **Body** (closed) - ``Select Body (n)``.
* **Thickness** - the thickness value in mm and its reset (X) button.
* **Alternate Thickness** - ``Select Face (n)``, ``Thickness 1`` / 2 / ...,
  ``Add New Set`` (+) and the ``List`` of alternate thickness sets.
* **Settings** - ``Tangent Edges`` (``Extend Tangent Face`` /
  ``Add Shelf Face at Tangent Edge``), ``Resolve Self-intersections Using
  Patches`` and ``Tolerance``.
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu with ``Shell (More)`` / ``Shell (Less)``,
  ``Hide Collapsed Groups``, ``Save Favorite``, ``Save Favorite As...``,
  ``Collapse Dialog``, ``Reset`` and ``Help``; a collapse/restore button,
  help and close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "ShellDialog",
    "ShellType",
    "ShellFace",
    "ShellBody",
    "ShellThickness",
    "ShellAlternateThickness",
    "ShellSettings",
    "ShellFooter",
    "ShellMenu",
    "ShellFavoriteDialog",
    "ShellSelectionOptions",
    "ShellQuickEdit",
    "SHELL_TYPES",
    "SHELL_FACE_RULES",
    "SHELL_TANGENT_EDGE_RULES",
    "SHELL_GEAR_ITEMS",
]

SHELL_TYPES = ("Open", "Closed")

SHELL_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Face and Adjacent Faces",
    "Feature Faces",
    "Region Faces",
)

SHELL_TANGENT_EDGE_RULES = (
    "Extend Tangent Face",
    "Add Shelf Face at Tangent Edge",
)

SHELL_GEAR_ITEMS = (
    "Shell (More)",
    "Shell (Less)",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_CHECK_MARKS = "☑✓√\u221a]"


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    """Popup item key: whitespace removed, decoration signs stripped."""
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-]+$", "", compact)


def _label_key(text: str) -> str:
    """Label key: case/space insensitive, leading and trailing icons removed."""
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


class ShellMenu:
    """A popup menu opened from a Shell dialog control."""

    def __init__(self, dialog: "ShellDialog", anchor_y: int,
                 lines: Sequence["OcrLine"], close_point: tuple[int, int]) -> None:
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
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        matches: list["OcrLine"] = []
        for line in ordered:
            seen = _menu_key(line.text)
            if exact:
                if seen == wanted:
                    matches.append(line)
            elif wanted in seen:
                matches.append(line)
        if not matches:
            for line in ordered:
                seen = _menu_key(line.text)
                if len(seen) >= 5 and wanted and (
                        wanted.startswith(seen) or seen.startswith(wanted)):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Shell menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, exact: bool = True, index: int = 0) -> "OcrLine":
        line = self._line(text, exact=exact, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line

    def close(self) -> None:
        if self._open:
            self.dialog.op.click(*self._close_point)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.5)
            self._open = False

    def __enter__(self) -> "ShellMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _ShellPart:
    """Base class for Shell dialog-group objects."""

    def __init__(self, dialog: "ShellDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    # ------------------------------------------------------------------ OCR
    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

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
            raise LookupError("Shell label %r not found" % needle)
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

    @property
    def _control_y(self) -> int:
        return self.window.rect.y + 50

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        """Read a checkbox from its OCR decoration or its pixel glyph."""
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        x0 = self.window.rect.x + 6
        x1 = self.window.rect.x + 28
        y0 = line.y - 3
        y1 = line.y + line.height + 3
        dark = 0
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                r, g, b = self.op.pixel(x, y)
                if r + g + b < 200:
                    dark += 1
        return dark >= 5

    def _same_row(self, line: "OcrLine", *,
                  lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else lines
        return sorted(
            [other for other in source
             if other is not line and abs(other.y - line.y) <= 9
             and self.window.rect.x <= other.x <=
             self.window.rect.x + self.window.rect.width + 4],
            key=lambda item: item.x)

    def _value_line(self, label: "OcrLine", *,
                    lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        """The value cell to the right of *label* on the same row."""
        candidates = [other for other in self._same_row(label, lines=lines)
                      if other.x > label.x + 40]
        numeric = [other for other in candidates
                   if other.text.strip() and (
                       _first_number(other.text) is not None
                       or other.text.strip().lower() in ("mm", "in", "deg"))]
        if numeric:
            # The value itself (a number) is preferred over the unit cell.
            numbers = [item for item in numeric if _first_number(item.text) is not None]
            return (numbers or numeric)[0]
        return candidates[0] if candidates else None

    @staticmethod
    def _set_text_row(op: "NXOperator", x: int, y: int,
                      value: float | int | str) -> None:
        op.double_click(x, y)
        op.wait(0.15)
        op.type_text(str(value))
        op.wait(0.1)
        op.chord("enter")

    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, settle: float = 0.25) -> "OcrLine":
        lines = self.lines()
        line = self.find(label, index=occurrence, lines=lines)
        value_line = self._value_line(line, lines=lines)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value)
        self.op.wait(settle)
        return line

    # --------------------------------------------------------------- menus
    def open_menu(self, label: str, *, occurrence: int = 0,
                  contains: bool = False, y_span: int = 260,
                  x_pad: int = 360) -> ShellMenu:
        """Open the dropdown arrow beside *label* and read the popup."""
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        text_lines = self.op.ocr(full_screen=True)
        x0 = self.window.rect.x - x_pad
        x1 = self.window.rect.x + self.window.rect.width + 4
        y0 = line.y + 8
        y1 = line.y + y_span
        popup = [item for item in text_lines
                 if x0 <= item.x <= x1 and y0 <= item.y <= y1]
        if not popup:
            raise LookupError("Shell menu for %r did not open" % label)
        return ShellMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False) -> None:
        self.open_menu(label, occurrence=occurrence, contains=contains).choose(item)


class ShellType(_ShellPart):
    """Type group: Open / Closed plus the Show Shortcuts display toggle."""

    def mode(self) -> str | None:
        """Return ``"open"`` / ``"closed"``, or None in shortcut-icon mode."""
        lines = self.lines()
        for name in SHELL_TYPES:
            key = _label_key(name)
            for line in lines:
                if (line.y <= self.window.rect.y + 70
                        and _label_key(line.text) == key):
                    return name.lower()
        return None

    def shortcuts_shown(self) -> bool:
        return self.mode() is None

    def dropdown_point(self) -> tuple[int, int]:
        return (self.window.rect.x + self.window.rect.width - 28,
                self.window.rect.y + 48)

    def open_menu(self) -> ShellMenu:
        self.refresh()
        self.window.focus()
        point = self.dropdown_point()
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        # Start below the value row: the open combo repeats the current value
        # above the actual list items.
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 55 <= item.y <= self.window.rect.y + 140]
        if not popup:
            raise LookupError("Shell Type menu did not open")
        return ShellMenu(self.dialog, 0, popup, point)

    def _shortcuts_item(self, menu: ShellMenu) -> str:
        keys = {_menu_key(item) for item in menu.items}
        if _menu_key("Show Shortcuts") in keys:
            return "Show Shortcuts"
        if _menu_key("Hide Shortcuts") in keys:
            return "Hide Shortcuts"
        raise LookupError("Shortcuts item not found; visible items: %s"
                          % ", ".join(menu.items)[:200])

    def set_mode(self, name: str) -> None:
        wanted = name.strip().lower()
        match = next((item for item in SHELL_TYPES
                      if item.lower() == wanted), None)
        if match is None:
            raise ValueError("unknown shell type: %r" % name)
        if self.shortcuts_shown():
            menu = self.open_menu()
            menu.choose(self._shortcuts_item(menu))
            self.op.wait(0.5)
        self.open_menu().choose(match)
        self.op.wait(0.7)

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        menu.choose(self._shortcuts_item(menu))
        self.op.wait(0.7)


class ShellFace(_ShellPart):
    """Open-region Face group: Select Face, rules and Options window."""

    def row(self) -> "OcrLine":
        return self.find("Select Face", contains=True, index=0)

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectFace"))

    def activate(self) -> None:
        line = self.row()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_at(self, x: int, y: int, *, settle: float = 0.9) -> int:
        """Click a viewport point to add or remove a face."""
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()

    # ----------------------------------------------------------- face rules
    def _rule_line(self) -> "OcrLine":
        keys = {_label_key(item) for item in SHELL_FACE_RULES}
        lines = self.op.ocr(full_screen=True)
        matches = [line for line in lines
                   if _label_key(line.text) in keys
                   and 600 <= line.x <= 1200 and 180 <= line.y <= 300]
        if not matches:
            raise LookupError("face-rule toolbar not found")
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def rule_menu(self) -> ShellMenu:
        line = self._rule_line()
        point = (line.x + line.width - 6, line.y + line.height // 2)
        popup: list["OcrLine"] = []
        for _attempt in range(3):
            self.op.click(*point)
            self.op.wait(0.8)
            self.op.move(800, 800)
            self.op.wait(0.3)
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if 650 <= item.x <= 1150 and line.y - 5 <= item.y <= line.y + 190]
            keys = {_menu_key(item.text) for item in popup}
            menu_items = {
                _menu_key(name) for name in
                ("Single Face", "Adjacent Faces", "Face and Adjacent Faces",
                 "Feature Faces", "Region Faces")
            }
            if len(menu_items & keys) >= 2:
                return ShellMenu(self.dialog, line.y, popup, point)
        if not popup:
            raise LookupError("face-rule menu did not open")
        return ShellMenu(self.dialog, line.y, popup, point)

    def set_rule(self, rule: str) -> None:
        wanted = _label_key(rule)
        name = next((item for item in SHELL_FACE_RULES
                     if _label_key(item) == wanted), None)
        if name is None:
            raise ValueError("unknown shell face rule: %r" % rule)
        self.rule_menu().choose(name)

    def options(self) -> "ShellSelectionOptions":
        """Open the ``...`` selection Options window."""
        line = self._rule_line()
        lines = self.op.ocr(full_screen=True)
        dots = [item for item in lines
                if item.text.strip() in ("…", "...")
                and abs(item.y - line.y) <= 12 and 930 <= item.x <= 1030]
        if dots:
            point = dots[0].center
        else:
            point = (line.x + line.width + 100, line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.9)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return ShellSelectionOptions(self.dialog, win)


class ShellSelectionOptions(_ShellPart):
    """The viewport ``...`` Options window (Chain Between / Tangent Angle)."""

    TITLE = "Options"

    def __init__(self, dialog: "ShellDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _line(self, label: str) -> "OcrLine":
        return self.find(label, contains=True)

    def chain_between(self) -> bool:
        line = self._line("Chain Between")
        return self._checkbox_checked(line)

    def toggle_chain_between(self) -> None:
        line = self._line("Chain Between")
        self.window.focus()
        self.op.click(line.x - 6, self._row_y(line))
        self.op.wait(0.4)

    def tangent_angle(self) -> float | None:
        line = self._line("Tangent Angle")
        value = self._value_line(line)
        return _first_number(value.text) if value is not None else None

    def set_tangent_angle(self, value: float | int | str) -> None:
        self.set_number("Tangent Angle (Degrees)", value)

    def close(self) -> None:
        line = self.find("Close")
        self.op.click(*line.center)
        self.op.wait(0.7)
        self.dialog.refresh()


class ShellBody(_ShellPart):
    """Closed-region Body group."""

    def row(self) -> "OcrLine":
        return self.find("Select Body", contains=True)

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectBody"))

    def activate(self) -> None:
        line = self.row()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_at(self, x: int, y: int, *, settle: float = 0.9) -> int:
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()


class ShellThickness(_ShellPart):
    """Thickness group: value (mm) and its reset-to-default X button."""

    def _label(self) -> "OcrLine":
        lines = self.lines()
        matches = [line for line in lines
                   if _label_key(line.text) == "thickness"
                   and line.x < self.window.rect.x + 120]
        if not matches:
            raise LookupError("Thickness label not found")
        matches.sort(key=lambda item: (item.y, item.x))
        # The group header also reads "Thickness"; the editable row is the
        # one with a numeric value on the same line.
        for line in matches:
            value = self._value_line(line, lines=lines)
            if value is not None and _first_number(value.text) is not None:
                return line
        return matches[-1]

    def value(self) -> float | None:
        line = self._label()
        value = self._value_line(line)
        return _first_number(value.text) if value is not None else None

    def set(self, value: float | int | str) -> None:
        self.refresh()
        line = self._label()
        lines = self.lines()
        value_line = self._value_line(line, lines=lines)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 160), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value)
        self.op.wait(0.3)

    def reset(self) -> None:
        """Click the X reset button left of the thickness value."""
        self.refresh()
        line = self._label()
        reset = [item for item in self._same_row(line)
                 if item.text.strip() == "X" and item.x > line.x + 40]
        self.window.focus()
        if reset:
            self.op.click(*reset[0].center)
        else:
            self.op.click(self.window.rect.x + 141, self._row_y(line))
        self.op.wait(0.5)

    clear = reset


class ShellAlternateThickness(_ShellPart):
    """Alternate Thickness group: face set, per-set thickness, List."""

    def _header(self) -> "OcrLine":
        return self.find("Alternate Thickness", contains=True)

    def _rows(self, *, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else lines
        return sorted([line for line in source
                       if "selectface" in _label_key(line.text)],
                      key=lambda item: (item.y, item.x))

    def expanded(self) -> bool:
        lines = self.lines()
        if len(self._rows(lines=lines)) >= 2:
            return True
        return any(re.match(r"^thickness\d+$", _label_key(line.text))
                   for line in lines)

    def expand(self) -> None:
        if not self.expanded():
            self.op.click(*self._header().center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            self.op.click(*self._header().center)
            self.op.wait(0.6)

    def row(self) -> "OcrLine":
        rows = self._rows()
        if len(rows) < 2:
            raise LookupError("alternate Select Face row not found")
        return rows[1]

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectFace"))

    def activate(self) -> None:
        line = self.row()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_at(self, x: int, y: int, *, settle: float = 0.9) -> int:
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()

    def _value_label(self) -> "OcrLine":
        lines = self.lines()
        matches = [line for line in lines
                   if re.match(r"^thickness\d+$", _label_key(line.text))]
        if not matches:
            raise LookupError("alternate Thickness label not found")
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def value(self) -> float | None:
        line = self._value_label()
        value = self._value_line(line)
        return _first_number(value.text) if value is not None else None

    def set_thickness(self, value: float | int | str) -> None:
        self.expand()
        line = self._value_label()
        lines = self.lines()
        value_line = self._value_line(line, lines=lines)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 160), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value)
        self.op.wait(0.3)

    set = set_thickness

    def add_new_set(self) -> None:
        """Click the ``+`` of the Alternate Thickness Add New Set row."""
        self.expand()
        self.window.focus()
        lines = self.lines()
        matches = [line for line in lines
                   if "addnewset" in _label_key(line.text)]
        if matches:
            line = sorted(matches, key=lambda item: (item.y, item.x))[0]
            y = self._row_y(line)
        else:
            list_line = self.find("List", exact=True, lines=lines)
            y = list_line.y - 28
        self.op.click(self.window.rect.x + self.window.rect.width - 25, y)
        self.op.wait(0.9)

    # ------------------------------------------------------------------ List
    def _list_header(self) -> "OcrLine":
        return self.find("List", exact=True)

    def _list_region(self, lines: Sequence["OcrLine"]) -> list["OcrLine"]:
        header = self.find("List", exact=True, lines=lines)
        stop = self.window.rect.y + self.window.rect.height + 1
        for name in ("Settings", "Preview"):
            matches = [line for line in lines
                       if _label_key(line.text) == _label_key(name)
                       and line.y > header.y + 10]
            if matches:
                stop = min(stop, min(item.y for item in matches))
        return [line for line in lines if header.y + 10 < line.y < stop]

    def _list_row_lines(self, *, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        region = self._list_region(source)
        return sorted([line for line in region
                       if ("p" in line.text and "=" in line.text)
                       or re.match(r"^(thickness\d+|new)", _label_key(line.text))],
                      key=lambda item: (item.y, item.x))

    def list_open(self) -> bool:
        return bool(self._list_row_lines())

    def open_list(self) -> None:
        if not self.list_open():
            header = self._list_header()
            self.op.click(*header.center)
            self.op.wait(0.6)

    def close_list(self) -> None:
        if self.list_open():
            header = self._list_header()
            self.op.click(*header.center)
            self.op.wait(0.6)

    def sets(self) -> list[str]:
        """Open the List and return one text row per alternate set."""
        self.open_list()
        rows = self._list_row_lines()
        merged: list[tuple[int, list[tuple[int, str]]]] = []
        for line in rows:
            if merged and abs(line.y - merged[-1][0]) <= 9:
                merged[-1][1].append((line.x, line.text.strip()))
            else:
                merged.append((line.y, [(line.x, line.text.strip())]))
        return [" ".join(text for _x, text in sorted(parts) if text)
                for _y, parts in merged]

    def delete_set(self, index: int = 0) -> None:
        """Delete a set using the X at the right of its List row."""
        self.open_list()
        rows = self._list_row_lines()
        starts: list["OcrLine"] = []
        for line in rows:
            if starts and abs(line.y - starts[-1].y) <= 9:
                continue
            starts.append(line)
        if index >= len(starts):
            raise IndexError("alternate thickness set %d not found" % index)
        row = starts[index]
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 37,
                      self._row_y(row))
        self.op.wait(0.8)


class ShellSettings(_ShellPart):
    """Settings group: Tangent Edges, Resolve Self-intersections, Tolerance."""

    def expanded(self) -> bool:
        keys = {_label_key(line.text) for line in self.lines()}
        return "tangentedges" in keys or "tolerance" in keys

    def expand(self) -> None:
        if not self.expanded():
            self.op.click(*self.find("Settings").center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            self.op.click(*self.find("Settings").center)
            self.op.wait(0.6)

    def _rule_label(self) -> "OcrLine":
        return self.find("Tangent Edges", contains=True)

    def tangent_edges(self) -> str | None:
        self.expand()
        line = self._rule_label()
        value = self._value_line(line)
        if value is None:
            return None
        seen = _label_key(value.text)
        for name in SHELL_TANGENT_EDGE_RULES:
            wanted = _label_key(name)
            if seen and (seen == wanted or wanted.startswith(seen)
                         or seen.startswith(wanted[:12])):
                return name
        return value.text.strip()

    def tangent_edges_menu(self) -> ShellMenu:
        self.expand()
        line = self._rule_label()
        self.window.focus()
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 8 <= item.y <= line.y + 140]
        if not popup:
            raise LookupError("Tangent Edges menu did not open")
        return ShellMenu(self.dialog, line.y, popup, point)

    def set_tangent_edges(self, name: str) -> None:
        wanted = _label_key(name)
        match = next((item for item in SHELL_TANGENT_EDGE_RULES
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown shell tangent edge rule: %r" % name)
        self.tangent_edges_menu().choose(match)

    def _resolve_line(self) -> "OcrLine":
        return self.find("Resolve Self-intersections Using Patches", contains=True)

    def resolve_self_intersections(self) -> bool:
        self.expand()
        return self._checkbox_checked(self._resolve_line())

    def toggle_resolve_self_intersections(self) -> None:
        self.expand()
        line = self._resolve_line()
        self.window.focus()
        self.op.click(line.x - 6, self._row_y(line))
        self.op.wait(0.9)

    def tolerance(self) -> float | None:
        self.expand()
        line = self.find("Tolerance")
        value = self._value_line(line)
        return _first_number(value.text) if value is not None else None

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.set_number("Tolerance", value)


class ShellFooter(_ShellPart):
    """Footer controls: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        lines = self.lines()
        matches = [line for line in lines if _label_key(line.text) == "preview"]
        if not matches:
            return False
        return self._checkbox_checked(sorted(matches, key=lambda item: item.y)[0])

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        self.window.focus()
        self.op.click(line.x - 6, self._row_y(line))
        self.op.wait(0.4)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)

    def _button(self, label: str, *, settle: float = 1.4) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self) -> None:
        self._button("OK", settle=1.8)

    def apply(self) -> None:
        self._button("Apply", settle=1.8)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.0)


class ShellFavoriteDialog(_ShellPart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "ShellDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _field_line(self, label: str) -> "OcrLine":
        matches = [line for line in self.lines()
                   if _label_key(line.text) == _label_key(label)]
        if not matches:
            # The Name / Description fields sit under a collapsible
            # "Favorite" group header; clicking it re-opens the group.
            headers = [line for line in self.lines()
                       if _label_key(line.text) == "favorite"]
            if headers:
                self.window.focus()
                self.op.click(*sorted(headers, key=lambda item: item.y)[0].center)
                self.op.wait(0.6)
                matches = [line for line in self.lines()
                           if _label_key(line.text) == _label_key(label)]
        if not matches:
            raise LookupError("favorite field %r not found" % label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
        self.window.focus()
        self.op.click(self.window.rect.x + 200, self._row_y(line))
        self.op.wait(0.2)
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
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

    def level_menu(self) -> ShellMenu:
        line = self._field_line("Level")
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18, self._row_y(line))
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
        return ShellMenu(self.dialog, line.y, popup, point)

    def set_level(self, name: str) -> None:
        self.level_menu().choose(name)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class ShellQuickEdit:
    """The floating Thickness popup shown in the viewport after a pick.

    NX draws this small quick-edit box over the viewport, outside the docked
    dialog window, so it is read with a full-screen OCR pass and picked out
    by its ``Thickness`` label.  It mirrors the dialog's current thickness.
    """

    def __init__(self, dialog: "ShellDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lines(self) -> list["OcrLine"]:
        self.dialog.refresh()
        rect = self.dialog.window.rect
        full = self.op.ocr(full_screen=True)
        outside = [line for line in full
                   if line.x + line.width < rect.x - 4
                   or line.x > rect.x + rect.width + 4]
        labels = [line for line in outside
                  if _label_key(line.text) == "thickness"]
        if not labels:
            return []
        label = sorted(labels, key=lambda item: (item.y, item.x))[0]
        near = [line for line in outside
                if abs(line.y - label.y) <= 12
                and label.x - 30 <= line.x <= label.x + 260]
        return sorted(near, key=lambda item: (item.y, item.x))

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def value(self) -> float | None:
        for line in self.lines():
            if _label_key(line.text) == "thickness":
                continue
            number = _first_number(line.text)
            if number is not None:
                return number
        return None


class ShellDialog:
    """The whole NX Shell dialog and its group objects."""

    TITLE = "Shell"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = ShellType(self)
        self.face = ShellFace(self)
        self.body = ShellBody(self)
        self.thickness = ShellThickness(self)
        self.alternate = ShellAlternateThickness(self)
        self.settings = ShellSettings(self)
        self.footer = ShellFooter(self)
        self.quick_edit = ShellQuickEdit(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "ShellDialog":
        """Return the open Shell dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE),
                        None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Shell")
            deadline = _now() + max(timeout, 8.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Shell dialog did not appear")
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

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> ShellMenu:
        """Open the title-bar gear (Dialog Options)."""
        self.refresh()
        self.window.focus()
        point = (self.window.rect.x + 18, self.window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [line for line in full
                 if self.window.rect.x - 40 <= line.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y <= line.y <= self.window.rect.y + 290]
        if not popup:
            raise LookupError("Shell Dialog Options menu did not open")
        return ShellMenu(self, 0, popup, point)

    def mode(self) -> str:
        """Return ``"more"`` or ``"less"`` for the dialog layout."""
        keys = {_label_key(line.text) for line in self.lines()}
        return "more" if ("alternatethickness" in keys or "settings" in keys) else "less"

    def set_dialog_mode(self, mode: str) -> None:
        wanted = mode.strip().lower()
        if wanted == "more":
            self.open_dialog_options().choose("Shell (More)")
        elif wanted == "less":
            self.open_dialog_options().choose("Shell (Less)")
        else:
            raise ValueError("dialog mode must be 'more' or 'less'")
        self.op.wait(0.5)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_dialog_options()
        items = menu.items
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if any(_menu_key(item) == _menu_key(name) for item in items):
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> "ShellFavoriteDialog | None":
        """Gear -> Save Favorite; may open the Save Favorite As window."""
        self.open_dialog_options().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(ShellFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return ShellFavoriteDialog(self, win)

    def save_favorite_as(self) -> ShellFavoriteDialog:
        """Gear -> Save Favorite As...; returns the form window."""
        self.open_dialog_options().choose("Save Favorite As")
        win = self.op.find_window(ShellFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return ShellFavoriteDialog(self, win)

    def collapsed(self) -> bool:
        self.refresh()
        return self.window.rect.height < 100

    def collapse_dialog(self) -> None:
        self.open_dialog_options().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand_dialog(self) -> None:
        """Restore a collapsed dialog by double-clicking its title bar."""
        if self.collapsed():
            self.window.focus()
            self.op.double_click(self.window.rect.x + self.window.rect.width // 2,
                                 self.window.rect.y + 12)
            self.op.wait(0.8)
            self.refresh()

    def reset(self) -> None:
        self.open_dialog_options().choose("Reset")
        self.op.wait(0.8)
        self.refresh()

    def help(self) -> None:
        self.open_dialog_options().choose("Help")
        self.op.wait(1.5)

    def close(self) -> None:
        """Close the dialog with the title-bar X (same as Cancel)."""
        self.refresh()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 24,
                      self.window.rect.y + 12)
        self.op.wait(0.8)

    # -------------------------------------------------------------- helpers
    def select_face_at(self, x: int, y: int) -> int:
        return self.face.select_at(x, y)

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
