"""Objects for the NX 2606 sketch **Rectangle** commands.

NX 2606 exposes three Rectangle methods from the *Rectangle* split button in
the Sketch **Home > Curve** group:

* **Rectangle** - two diagonal corners; ``Width`` and ``Height``.
* **Rectangle from Center** - a centre point, a width/angle point and a height
  point; ``Width``, ``Angle`` and ``Height``.
* **Rectangle by Three Points** - a start point, a width/angle point and a
  height point; ``Width``, ``Angle`` and ``Height``.

The commands are wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    op.new_part("rect_manual", r"C:\\tmp")
    op.create_sketch(plane="Top")
    rect = op.open_rectangle()             # the two-point method
    rect.location.click(600, 400)
    rect.width.set(60)
    rect.height.set(40)
    rect.footer.close()

``op.open_rectangle("Rectangle from Center")`` and
``op.open_rectangle("Rectangle by Three Points")`` open the other two
methods.  Every automation is real UI input (OCR, pointer, keyboard); no NX
SDK or journal is used.

The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen.  Its controls were discovered on NX 2606:

* **Location** - the ``Specify Point or Draw Curve`` row with its point-dialog
  and draw-curve icons.  Clicks are sent to the graphics window; the command
  accepts two corners (two-point), or a centre/start point followed by a
  width/angle point and a height point.
* **Size** - ``Width`` / ``Height`` (and ``Angle`` for the centre and
  three-point methods).  Each row has a square lock check box with a padlock
  icon: the lock keeps that value for the next rectangles.  The field's little
  arrow opens the value menu (Measure..., Formula..., Function..., Extended
  Text..., Reference and recent values).
* **Settings** - expandable; ``Create Reference Geometry`` creates the
  rectangle as reference (construction) geometry.
* **Title bar** - gear menu (Less/More, Hide/Show Collapsed Groups, Save
  Favorite (As...), Collapse Dialog, Reset, Help), undo, help and close.
* **Footer** - only ``Close``.  Each rectangle is committed when its points
  or sizes are confirmed; closing the dialog ends the command.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "RECTANGLE_METHODS",
    "RECTANGLE_GEAR_ITEMS",
    "RECTANGLE_VALUE_MENU_ITEMS",
    "RectangleDialog",
    "RectangleLocation",
    "RectangleField",
    "RectangleSettings",
    "RectangleCheck",
    "RectangleFooter",
    "RectangleDialogOptions",
    "RectangleMenu",
    "RectangleFavoriteDialog",
]

RECTANGLE_METHODS = ("Rectangle", "Rectangle from Center", "Rectangle by Three Points")
RECTANGLE_GEAR_ITEMS = (
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)
RECTANGLE_VALUE_MENU_ITEMS = (
    "Measure...",
    "Formula...",
    "Function...",
    "Extended Text...",
    "Reference",
)

_CHECK_MARKS = "\u2713\u2714\u221a\u2611"


def _now() -> float:
    return time.time()


def _label_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _menu_key(text: str) -> str:
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-\.]+$", "", compact)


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
        if len(key) >= 4 and (other.startswith(key) or key.startswith(other)):
            return value
    return None


class RectangleMenu:
    """A popup menu opened from a Rectangle dialog control."""

    def __init__(self, dialog: "RectangleDialog", anchor_y: int,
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
        wanted = _menu_key(text).lower()
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        matches: list["OcrLine"] = []
        for line in ordered:
            seen = _menu_key(line.text).lower().rstrip(".")
            if exact:
                if seen == wanted.rstrip(".") or seen.startswith(wanted.rstrip(".")):
                    matches.append(line)
            elif wanted in seen:
                matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Rectangle menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, exact: bool = True,
               index: int = 0) -> "OcrLine":
        line = self._line(text, exact=exact, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.7)
        self._open = False
        return line

    def close(self) -> None:
        if self._open:
            rect = self.dialog.window.rect
            self.dialog.op.click(rect.x + 40, rect.y + 12)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.4)
            self._open = False

    def __enter__(self) -> "RectangleMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _RectanglePart:
    """Base class for Rectangle dialog group objects."""

    def __init__(self, dialog: "RectangleDialog") -> None:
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
            raise LookupError("Rectangle label %r not found" % needle)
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

    def _fill_text(self, x: int, y: int, text: float | int | str,
                   *, settle: float = 0.25) -> None:
        self.op.double_click(x, y)
        self.op.wait(0.12)
        # Double-click selects the numeric token; Ctrl+A covers the whole
        # field.  Home is avoided here because NX treats it as the Home view
        # orientation when the click did not land inside the edit field.
        self.op.chord("ctrl+a")
        self.op.wait(0.06)
        self.op.type_text(str(text))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(settle)


class RectangleField(_RectanglePart):
    """A ``Width`` / ``Height`` / ``Angle`` row.

    Each row has a lock check box (square + padlock) that keeps the value for
    the following rectangles, a numeric field, its fixed unit (``mm`` or
    ``deg``) and a small arrow opening the value menu.
    """

    def __init__(self, dialog: "RectangleDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self) -> "OcrLine":
        return self.find(self.label)

    def value(self) -> float | None:
        lines = self.lines()
        line = self.find(self.label, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        return _first_number(value_line.text) if value_line is not None else None

    def unit(self) -> str | None:
        lines = self.lines()
        label = self.find(self.label, lines=lines)
        for other in self._same_row(label, lines=lines):
            text = other.text.strip().lower()
            if text in ("mm", "deg", "in", "rad"):
                return text
        return None

    def _value_point(self, line: "OcrLine", lines: Sequence["OcrLine"]) -> tuple[int, int]:
        # The numeric edit box is a fixed 128 px to the right of the label; the
        # vertical centre measured from the label row (label.y + 5) is the
        # editable text band on this NX 2606 dialog.  Using the OCR centre of
        # the current number was unreliable when the value changed from "0".
        return int(line.x + 128), int(line.y + 5)

    def set(self, value: float | int | str, *, settle: float = 0.35) -> None:
        """Type a value into the field and confirm it with Enter."""
        lines = self.lines()
        line = self.find(self.label, lines=lines)
        x, y = self._value_point(line, lines)
        self._fill_text(x, y, value, settle=settle)
        try:
            self.dialog.refresh()
        except LookupError:
            # Confirming Height can end the command on some NX states.
            pass

    # ------------------------------------------------------------------ lock
    def _lock_point(self, line: "OcrLine") -> tuple[int, int]:
        # The square + padlock sit immediately to the left of the label.
        return line.x - 17, self._row_y(line)

    def locked(self) -> bool | None:
        """Return whether the row's lock check box is checked.

        The screenshot is read after parking the pointer so the hover highlight
        of an unchecked box is not mistaken for a checked state.  Return
        ``None`` when the pixels cannot be read.
        """
        lines = self.lines()
        line = self.find(self.label, lines=lines)
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return None
        x0 = max(self.window.rect.x + 4, line.x - 50)
        x1 = min(self.window.rect.x + self.window.rect.width - 1, line.x - 29)
        y0 = max(self.window.rect.y, line.y + 2)
        y1 = min(self.window.rect.y + self.window.rect.height - 1,
                 line.y + line.height - 2)
        hits = 0
        for y in range(y0, y1, 1):
            for x in range(x0, x1, 1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                # The checked fill is a pale teal; the unchecked interior is
                # white.  Dark teal check-mark pixels also satisfy this test.
                if g - r >= 8 and b - r >= 4:
                    hits += 1
        return hits >= 6

    def lock(self, *, settle: float = 0.4) -> None:
        lines = self.lines()
        line = self.find(self.label, lines=lines)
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
    def value_menu(self) -> RectangleMenu:
        lines = self.lines()
        line = self.find(self.label, lines=lines)
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 900)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(item) for item in RECTANGLE_VALUE_MENU_ITEMS}
        popup = [
            item for item in full
            if self.window.rect.x - 260 <= item.x <=
            self.window.rect.x + self.window.rect.width + 4
            and line.y - 20 <= item.y <= line.y + 260
            and item.text.strip()
            and (_label_key(item.text) in known
                 or re.match(r"^-?\d+(?:\.\d+)?\s*\[(?:mm|deg)\]$", item.text.strip()))
        ]
        if not popup:
            raise LookupError("Rectangle %s value menu did not open" % self.label)
        return RectangleMenu(self.dialog, line.y, popup, point)


class RectangleCheck(_RectanglePart):
    """A labelled checkbox (``Create Reference Geometry``)."""

    def __init__(self, dialog: "RectangleDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def checked(self) -> bool | None:
        lines = self.lines()
        line = self.find(self.label, contains=True, lines=lines)
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return None
        # Sample only the check box interior: the dark border of an unchecked
        # box sits outside the label and must not be counted as a check mark.
        x0 = max(self.window.rect.x + 4, line.x - 15)
        x1 = min(self.window.rect.x + self.window.rect.width - 1, line.x - 6)
        y0 = max(self.window.rect.y, line.y + 3)
        y1 = min(self.window.rect.y + self.window.rect.height - 1,
                 line.y + line.height - 3)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if g - r >= 8 and b - r >= 4:
                    hits += 1
        return hits >= 4

    def set(self, checked: bool) -> None:
        current = self.checked()
        if current is None:
            raise RuntimeError("cannot read the %s state" % self.label)
        if current == bool(checked):
            return
        line = self.find(self.label, contains=True)
        self.window.focus()
        self.op.click(line.x - 9, self._row_y(line))
        self.op.wait(0.45)
        self.dialog.refresh()

    def toggle(self) -> None:
        current = self.checked()
        if current is None:
            raise RuntimeError("cannot read the %s state" % self.label)
        self.set(not current)


class RectangleLocation(_RectanglePart):
    """The **Location** step (``Specify Point or Draw Curve``).

    The row's two small icons are the *point dialog* (``...``) and *draw
    curve* (pencil) indicators.  The actual picks are real clicks in the
    graphics window; ``drag`` sends the press-and-drag gesture the prompt
    mentions.
    """

    PROMPT = "Specify Point or Draw Curve"

    def prompt(self) -> str:
        return self.find(self.PROMPT, contains=True).text.strip()

    def row_icons(self) -> tuple[str, str]:
        """Names of the two icons drawn at the right of the Location row."""
        return ("point dialog", "draw curve")

    def click(self, x: int, y: int, *, settle: float = 0.7) -> None:
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *,
             duration: float = 0.9, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.drag(x1, y1, x2, y2, duration=duration)
        self.op.wait(settle)


class RectangleSettings(_RectanglePart):
    """The **Settings** group with ``Create Reference Geometry``."""

    HEADER = "Settings"
    CHECK_LABEL = "Create Reference Geometry"

    def __init__(self, dialog: "RectangleDialog") -> None:
        super().__init__(dialog)
        self.create_reference_geometry = RectangleCheck(dialog, self.CHECK_LABEL)

    def expanded(self) -> bool:
        lines = self.lines()
        return any(_label_key(self.CHECK_LABEL) in _label_key(line.text)
                   for line in lines)

    def expand(self) -> None:
        if self.expanded():
            return
        line = self.find(self.HEADER)
        self.window.focus()
        self.op.click(self.window.rect.x + 25, self._row_y(line))
        self.op.wait(0.6)
        self.dialog.refresh()

    def collapse(self) -> None:
        if not self.expanded():
            return
        line = self.find(self.HEADER)
        self.window.focus()
        self.op.click(self.window.rect.x + 25, self._row_y(line))
        self.op.wait(0.6)
        self.dialog.refresh()

    def reference_geometry(self) -> bool | None:
        self.expand()
        return self.create_reference_geometry.checked()

    def set_reference_geometry(self, checked: bool) -> None:
        self.expand()
        self.create_reference_geometry.set(checked)


class RectangleFooter(_RectanglePart):
    """The footer button: ``Close``."""

    def close(self, *, settle: float = 0.8) -> None:
        line = self.find("Close", exact=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class RectangleFavoriteDialog:
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "RectangleDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _field_line(self, label: str) -> "OcrLine":
        for _ in range(2):
            matches = [item for item in self.lines()
                       if _label_key(item.text) == _label_key(label)]
            if matches:
                return sorted(matches, key=lambda item: (item.y, item.x))[0]
            headers = [item for item in self.lines()
                       if _label_key(item.text) == "favorite"]
            if headers:
                self.window.focus()
                self.op.click(*sorted(headers, key=lambda i: i.y)[0].center)
                self.op.wait(0.6)
        raise LookupError("favorite field %r not found" % label)

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
        self.window.focus()
        self.op.click(self.window.rect.x + 200,
                      line.y + max(4, line.height // 2))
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

    def ok(self) -> None:
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "ok"), None)
        if line is not None:
            self.op.click(*line.center)
            self.op.wait(1.0)
            return
        rect = self.window.rect
        self.op.click(rect.x + rect.width - 80, rect.y + rect.height - 24)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "cancel"), None)
        if line is not None:
            self.op.click(*line.center)
        else:
            self.op.chord("escape")
        self.op.wait(0.8)


class RectangleDialogOptions:
    """The title-bar gear menu, undo, help and close icons."""

    def __init__(self, dialog: "RectangleDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def _style_names(self) -> list[str]:
        title = self.dialog.window.title.strip()
        return [title + " (Less)", title + " (More)"]

    def open_menu(self) -> RectangleMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 12, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(item) for item in RECTANGLE_GEAR_ITEMS}
        known.update({_label_key(item) for item in self._style_names()})
        known.update({"dialogoptions", "help(f1)"})
        popup = [
            item for item in full
            if window.rect.x - 60 <= item.x <= window.rect.x + 260
            and window.rect.y + 18 <= item.y <= window.rect.y + 400
            and item.text.strip()
            and (_label_key(item.text) in known
                 or _label_key(item.text) in {_label_key(x) for x in self._style_names()})
        ]
        if not popup:
            raise LookupError("Rectangle dialog options menu did not open")
        return RectangleMenu(self.dialog, window.rect.y, popup,
                             (window.rect.x + 40, window.rect.y + 12))

    def items(self) -> list[str]:
        menu = self.open_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def choose(self, item: str, *, exact: bool = True) -> None:
        menu = self.open_menu()
        menu.choose(item, exact=exact)

    def set_style(self, style: str, *, settle: float = 0.6) -> None:
        title = self.dialog.window.title.strip()
        menu = self.open_menu()
        try:
            menu.choose("%s (%s)" % (title, style), exact=True)
        except LookupError:
            menu.close()
            raise
        self.op.wait(settle)
        self.dialog.refresh()

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = {_label_key(item) for item in menu.items}
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _label_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def reset(self, *, settle: float = 0.7) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(settle)
        self.dialog.refresh()

    def help(self, *, settle: float = 1.2) -> None:
        self.open_menu().choose("Help")
        self.op.wait(settle)

    def collapse(self, *, settle: float = 0.6) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(settle)
        self.dialog.refresh()

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def expand(self, *, settle: float = 0.7) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(settle)
        self.dialog.refresh()

    def save_favorite(self) -> "RectangleFavoriteDialog | None":
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.0)
        try:
            win = self.op.find_window(RectangleFavoriteDialog.TITLE,
                                      exact=True, timeout=1.2)
        except LookupError:
            return None
        return RectangleFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> "RectangleFavoriteDialog":
        self.open_menu().choose("Save Favorite As...")
        win = self.op.find_window(RectangleFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return RectangleFavoriteDialog(self.dialog, win)

    def undo_titlebar(self, *, settle: float = 0.7) -> None:
        """Click the title-bar undo (counter-clockwise arrow) icon."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 58,
                      window.rect.y + 12)
        self.op.wait(settle)
        self.dialog.refresh()

    def help_titlebar(self, *, settle: float = 1.0) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 38,
                      window.rect.y + 12)
        self.op.wait(settle)

    def close_titlebar(self, *, settle: float = 0.8) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 19,
                      window.rect.y + 12)
        self.op.wait(settle)

    def close(self) -> None:
        self.close_titlebar()


class RectangleDialog:
    """The whole NX sketch Rectangle dialog and its group objects."""

    TITLE = "Rectangle"
    TITLES = RECTANGLE_METHODS

    def __init__(self, op: "NXOperator", window: Window | None = None,
                 method: str = "Rectangle") -> None:
        self.op = op
        self.method = _canonical(method, RECTANGLE_METHODS) or method
        self.window = window if window is not None else op.find_window(
            self.method, exact=True, timeout=2.0)
        self.location = RectangleLocation(self)
        self.width = RectangleField(self, "Width")
        self.height = RectangleField(self, "Height")
        self.angle = RectangleField(self, "Angle")
        self.settings = RectangleSettings(self)
        self.footer = RectangleFooter(self)
        self.dialog_options = RectangleDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _rectangle_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() in RECTANGLE_METHODS), None)

    @staticmethod
    def _sketch_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter Sketch" in w.title), None)

    @classmethod
    def open(cls, op: "NXOperator", method: str = "Rectangle",
             *, timeout: float = 12.0) -> "RectangleDialog":
        canonical = _canonical(method, RECTANGLE_METHODS)
        if canonical is None:
            raise ValueError("unknown Rectangle method: %r" % method)
        existing = cls._rectangle_window()
        if existing is not None:
            if existing.title.strip() == canonical:
                existing.focus()
                op.wait(0.6)
                return cls(op, existing, canonical)
            # Switching the method from the ribbon keeps the current command;
            # pressing Escape is the reliable way to leave the old one.
            op.chord("escape")
            op.wait(0.5)
        if cls._sketch_window() is None:
            raise RuntimeError("Rectangle is a sketch command; open a sketch first")
        main = op.focus()
        full = op.ocr(full_screen=True)
        tab = next((line for line in full
                    if line.text.strip().lower() == "home" and line.y < 75
                    and main.rect.x <= line.x <= main.rect.x + 260), None)
        if tab is not None:
            op.click(*tab.center)
            op.wait(0.5)
        # The Rectangle split-button caret in the Sketch Home > Curve group.
        op.click(main.rect.x + 371, main.rect.y + 136)
        op.wait(0.9)
        full = op.ocr(full_screen=True)
        wanted = _label_key(canonical)
        hit = None
        for line in full:
            if not (main.rect.x + 280 <= line.x <= main.rect.x + 620
                    and main.rect.y + 130 <= line.y <= main.rect.y + 270):
                continue
            seen = _label_key(line.text)
            # Prefer an exact row; OCR sometimes prefixes the row with a glyph
            # (so the wanted key is a substring of the seen key).  Never accept
            # a shorter row such as "Rectangle" for "Rectangle from Center".
            if seen == wanted or (len(wanted) >= 10 and wanted in seen):
                hit = line
                break
        if hit is None:
            op.chord("escape")
            op.wait(0.4)
            # Fallback 1: the ribbon button itself opens the default method.
            if canonical == "Rectangle":
                op.click(main.rect.x + 350, main.rect.y + 110)
                op.wait(0.8)
            else:
                # Fallback 2: command search.  The search popup reports the
                # method as an "Other Commands" row on this build.
                results = op.search(canonical, timeout=6.0)
                choice = next((res for res in results
                               if _label_key(canonical) == _label_key(res.name)
                               or _label_key(canonical) in _label_key(res.name)), None)
                if choice is None:
                    raise LookupError("Rectangle method %r not found in the ribbon or command search"
                                      % canonical)
                op.click_search_result(choice)
                op.wait(0.8)
        else:
            op.click(*hit.center)
            op.wait(0.8)
        deadline = _now() + timeout
        window = None
        while _now() < deadline:
            window = cls._rectangle_window()
            if window is not None:
                break
            op.wait(0.25)
        if window is None:
            raise RuntimeError("Rectangle dialog did not appear (method=%s)" % canonical)
        window.focus()
        op.wait(0.8)
        return cls(op, window, canonical)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.method
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.method, exact=True, timeout=3.0)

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
            raise LookupError("Rectangle label %r not found" % needle)
        return matches[index]

    # -------------------------------------------------------------- actions
    def click(self, x: int, y: int, *, settle: float = 0.7) -> None:
        self.location.click(x, y, settle=settle)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *,
             duration: float = 0.9) -> None:
        self.location.drag(x1, y1, x2, y2, duration=duration)

    def create_by_points(self, x1: int, y1: int, x2: int, y2: int, *,
                         close: bool = False) -> None:
        """Create the two-point rectangle by clicking two opposite corners."""
        self.click(x1, y1)
        self.click(x2, y2, settle=1.0)
        if close and self.exists():
            self.footer.close()

    def create_by_size(self, x: int, y: int, width: float | int,
                       height: float | int, *, close: bool = False) -> None:
        """Place the first corner and type Width / Height (the typed flow)."""
        self.click(x, y)
        self.width.set(width)
        self.height.set(height, settle=0.9)
        if close and self.exists():
            self.footer.close()

    def create_from_center(self, cx: int, cy: int, width: float | int,
                           angle: float | int, height: float | int, *,
                           close: bool = False) -> None:
        """Create a centre rectangle from the centre point and typed sizes."""
        self.click(cx, cy)
        self.width.set(width)
        self.angle.set(angle)
        self.height.set(height, settle=0.9)
        if close and self.exists():
            self.footer.close()

    def create_by_three_points(self, x1: int, y1: int, x2: int, y2: int,
                               x3: int, y3: int, *, close: bool = False) -> None:
        """Create a three-point rectangle by clicking its three points."""
        self.click(x1, y1)
        self.click(x2, y2)
        self.click(x3, y3, settle=1.0)
        if close and self.exists():
            self.footer.close()

    def cancel(self, *, settle: float = 0.5) -> None:
        """Press Escape to leave the Rectangle command."""
        self.op.chord("escape")
        self.op.wait(settle)
        if self.exists():
            self.op.chord("escape")
            self.op.wait(settle)

    # Convenience proxies to the dialog controls.
    def set_width(self, value: float | int | str) -> None:
        self.width.set(value)

    def set_height(self, value: float | int | str) -> None:
        self.height.set(value)

    def set_angle(self, value: float | int | str) -> None:
        self.angle.set(value)
