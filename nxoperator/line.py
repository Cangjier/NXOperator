"""Objects for the NX 2606 sketch **Line** commands.

NX 2606 replaced the retired *Profile* command with one **Line** split button on
the Sketch **Home > Curve** group.  The split button exposes two methods:

* **Line** (shortcut ``Z``) - creates single lines, a series of lines, or a
  line/arc chain.  Dragging creates a curve; holding Ctrl while dragging or
  choosing the shortcut-menu ``Arc`` row switches the chain to the Arc command.
* **Line From Midpoint** (shortcut ``O``) - creates single lines from a
  midpoint and cannot chain curves.

The commands are wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    op.new_part("line_manual", r"C:\\tmp")
    op.create_sketch(plane="Top")
    line = op.open_line()
    line.click(600, 400)          # first point
    line.click(800, 400)          # second point: one line created
    line.settings.expand()
    line.settings.output_type.set("Add Infinite Line")
    line.length.lock()
    line.footer.close()

Every automation is real UI input (OCR, pointer, keyboard); no NX SDK or
journal is used.  The dialog is a 322 px wide docked window at the right edge
of a 1832x1026 screen:

* **Location** - ``Specify Point or Draw Curve`` with the ``...`` (point dialog)
  and lightning (infer) icons; ``Break Chain`` (chain method only).
* **Size** - ``Length`` and ``Angle`` rows.  Each row has a lock check box with
  a padlock; the unit drop-down is ``mm`` for length and degrees for the angle.
  With both locks on, the Location row and the chain settings are hidden and
  the shortcut menu drops its chain entries.
* **Settings** - ``Chain Curves`` (Line method), ``Create Reference Geometry``
  and ``Line Output Type`` (``Segment Only`` / ``Add Infinite Line`` /
  ``Infinite Line Only``).  The midpoint method has no ``Chain Curves``.
* **Shortcut menu** - right-click in the graphics window: ``Arc``,
  ``Break Chain``, ``Lock Length``, ``Lock Angle``, ``Chain Curves``,
  ``Create Reference Geometry`` and ``Line Output Type`` for the chain method;
  ``Lock Length``, ``Lock Angle``, ``Create Reference Geometry`` and
  ``Line Output Type`` for the midpoint method.
* **Footer** - only ``Close``; a segment is committed when its points or size
  are confirmed.
* **Title bar** - gear menu (Line/Line From Midpoint (Less) / (More), Hide/Show
  Collapsed Groups, Save Favorite (As...), Collapse Dialog, Reset, Help), Reset,
  Help and Close icons.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "LINE_METHODS",
    "LINE_TITLES",
    "LINE_UNITS",
    "LINE_GEAR_ITEMS",
    "LINE_SETTINGS",
    "LINE_OUTPUT_TYPES",
    "LINE_SHORTCUT_ITEMS",
    "LINE_MIDPOINT_SHORTCUT_ITEMS",
    "LINE_MAX_SHORTCUT_ITEMS",
    "LineDialog",
    "LineLocation",
    "LineBreakChain",
    "LineField",
    "LineSettings",
    "LineCheck",
    "LineOutputType",
    "LineFooter",
    "LineDialogOptions",
    "LineMenu",
    "LineShortcutMenu",
    "LineFavoriteDialog",
]

#: Method names in the split-button menu and the dialog titles they open.
LINE_METHODS = ("Line", "Line From Midpoint")
LINE_TITLES = LINE_METHODS

#: Length units offered by the Length row's unit drop-down.
LINE_UNITS = ("mm", "in")

#: Title-bar gear entries (``Line (Less)`` / ``Line (More)`` are added per
#: method).
LINE_GEAR_ITEMS = (
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Settings group rows.
LINE_SETTINGS = ("Chain Curves", "Create Reference Geometry", "Line Output Type")

#: ``Line Output Type`` choices, in NX 2606 order.
LINE_OUTPUT_TYPES = ("Segment Only", "Add Infinite Line", "Infinite Line Only")

#: Right-click shortcut menu rows for the chain method.
LINE_SHORTCUT_ITEMS = (
    "Arc",
    "Break Chain",
    "Lock Length",
    "Lock Angle",
    "Chain Curves",
    "Create Reference Geometry",
    "Line Output Type",
)

#: Right-click shortcut menu rows for Line From Midpoint, and for the chain
#: method while both locks are on.
LINE_MIDPOINT_SHORTCUT_ITEMS = (
    "Lock Length",
    "Lock Angle",
    "Create Reference Geometry",
    "Line Output Type",
)

#: Union used to recognise every shortcut-menu row in OCR output.
LINE_MAX_SHORTCUT_ITEMS = LINE_SHORTCUT_ITEMS + ("Lock Relative Angle",)

_CORE_SETTINGS = ("Create Reference Geometry", "Line Output Type")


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


class LineMenu:
    """A popup menu opened from a Line dialog control."""

    def __init__(self, dialog: "LineDialog", anchor_y: int,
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
                "Line menu item %r not found; visible items: %s"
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

    def __enter__(self) -> "LineMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _LinePart:
    """Base class for Line dialog group objects."""

    def __init__(self, dialog: "LineDialog") -> None:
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
            raise LookupError("Line label %r not found" % needle)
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
        self.op.chord("ctrl+a")
        self.op.wait(0.06)
        self.op.type_text(str(text))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(settle)


class LineField(_LinePart):
    """A ``Length`` or ``Angle`` row.

    Each row has a lock check box (square + padlock) that keeps the value for
    the following segments, an editable numeric field and a unit drop-down.
    """

    def __init__(self, dialog: "LineDialog", label: str) -> None:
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
            if text in ("mm", "in", "deg", "°", "rad"):
                return text
            if text in ("a", "à", "â"):
                # OCR reads the tiny degree sign as a single "a" on this build.
                return "deg"
        return None

    def _value_point(self, line: "OcrLine",
                     lines: Sequence["OcrLine"]) -> tuple[int, int]:
        # The numeric edit box starts 112 px to the right of the label; the
        # vertical centre measured from the label row is the editable band.
        return int(line.x + 112), int(line.y + 5)

    def set(self, value: float | int | str, *, settle: float = 0.35) -> None:
        """Type a value into the field and confirm it with Enter."""
        lines = self.lines()
        line = self.find(self.label, lines=lines)
        x, y = self._value_point(line, lines)
        self._fill_text(x, y, value, settle=settle)
        try:
            self.dialog.refresh()
        except LookupError:
            # Confirming a value can end the command on some NX states.
            pass

    # ------------------------------------------------------------------ lock
    def _lock_point(self, line: "OcrLine") -> tuple[int, int]:
        # The square + padlock sit immediately to the left of the label.
        return line.x - 24, self._row_y(line)

    def locked(self) -> bool | None:
        """Return whether the row's lock check box is checked."""
        lines = self.lines()
        line = self.find(self.label, lines=lines)
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return None
        x0 = max(self.window.rect.x + 4, line.x - 34)
        x1 = min(self.window.rect.x + self.window.rect.width - 1, line.x - 12)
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

    # --------------------------------------------------------------- unit menu
    def unit_menu(self) -> LineMenu:
        """Open the unit drop-down (``mm`` / ``in``) and return its rows."""
        lines = self.lines()
        line = self.find(self.label, lines=lines)
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 42,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(700, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [
            item for item in full
            if self.window.rect.x - 60 <= item.x <=
            self.window.rect.x + self.window.rect.width + 4
            and line.y - 20 <= item.y <= line.y + 120
            and item.text.strip().lower() in ("mm", "in", "deg", "rad")
        ]
        if not popup:
            raise LookupError("Line %s unit menu did not open" % self.label)
        return LineMenu(self.dialog, line.y, popup, point)


class LineCheck(_LinePart):
    """A labelled checkbox (settings row)."""

    def __init__(self, dialog: "LineDialog", label: str) -> None:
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
        x0 = max(self.window.rect.x + 4, line.x - 17)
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


class LineOutputType(_LinePart):
    """The ``Line Output Type`` drop-down (three values)."""

    LABEL = "Line Output Type"

    def _values(self) -> list["OcrLine"]:
        known = {_label_key(item) for item in LINE_OUTPUT_TYPES}
        for _attempt in range(4):
            lines = self.lines()
            hits = [line for line in lines
                    if _label_key(line.text) in known]
            if hits:
                return sorted(hits, key=lambda item: (item.y, item.x))
            self.op.wait(0.4)
        raise LookupError("Line Output Type value not found")

    def _row(self) -> "OcrLine":
        return self._values()[0]

    def open_menu(self) -> LineMenu:
        """Open the drop-down and return a menu whose rows are the three values."""
        row = self._row()
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 52,
                 self._row_y(row))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(700, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(item) for item in LINE_OUTPUT_TYPES}
        seen: list["OcrLine"] = []
        for item in sorted(full, key=lambda it: (it.y, it.x)):
            if not (self.window.rect.x - 30 <= item.x <=
                    self.window.rect.x + self.window.rect.width + 4):
                continue
            if not (row.y - 10 <= item.y <= row.y + 220):
                continue
            key = _label_key(item.text)
            if key in known and item.text.strip() not in {
                    other.text.strip() for other in seen}:
                seen.append(item)
        if not seen:
            raise LookupError("Line Output Type menu did not open")
        return LineMenu(self.dialog, row.y, seen, point)

    def items(self) -> list[str]:
        return self.open_menu().items

    def set(self, value: str, *, settle: float = 0.5) -> None:
        canonical = _canonical(value, LINE_OUTPUT_TYPES)
        if canonical is None:
            raise ValueError("unknown Line Output Type: %r" % value)
        menu = self.open_menu()
        menu.choose(canonical)
        self.op.wait(settle)
        self.dialog.refresh()


class LineSettings(_LinePart):
    """The **Settings** group."""

    HEADER = "Settings"

    def __init__(self, dialog: "LineDialog") -> None:
        super().__init__(dialog)
        self.chain_curves = LineCheck(dialog, "Chain Curves")
        self.create_reference_geometry = LineCheck(
            dialog, "Create Reference Geometry")
        self.output_type = LineOutputType(dialog)

    def expanded(self) -> bool:
        lines = self.lines()
        known_rows = {_label_key(row) for row in LINE_SETTINGS}
        known_rows.update(_label_key(item) for item in LINE_OUTPUT_TYPES)
        return any(_label_key(line.text) in known_rows for line in lines)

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

    # ------------------------------------------------------------- proxies
    def chain_curves_state(self) -> bool | None:
        self.expand()
        return self.chain_curves.checked()

    def set_chain_curves(self, checked: bool) -> None:
        self.expand()
        self.chain_curves.set(checked)

    def reference_geometry(self) -> bool | None:
        self.expand()
        return self.create_reference_geometry.checked()

    def set_reference_geometry(self, checked: bool) -> None:
        self.expand()
        self.create_reference_geometry.set(checked)

    def reference_state(self) -> bool | None:
        return self.reference_geometry()

    def set_reference_state(self, checked: bool) -> None:
        self.set_reference_geometry(checked)

    def output_types(self) -> list[str]:
        self.expand()
        return self.output_type.items()

    def set_output_type(self, value: str) -> None:
        self.expand()
        self.output_type.set(value)


class LineLocation(_LinePart):
    """The **Location** step (``Specify Point or Draw Curve``)."""

    PROMPT = "Specify Point or Draw Curve"

    def prompt(self) -> str:
        return self.find(self.PROMPT, contains=True).text.strip()

    def row_icons(self) -> tuple[str, str]:
        """Names of the two icons drawn at the right of the Location row."""
        return ("point dialog", "infer")

    def click(self, x: int, y: int, *, settle: float = 0.7) -> None:
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *,
             duration: float = 0.9, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.drag(x1, y1, x2, y2, duration=duration)
        self.op.wait(settle)

    def ctrl_drag(self, x1: int, y1: int, x2: int, y2: int, *,
                  duration: float = 0.7, settle: float = 0.9) -> None:
        """Hold Ctrl and drag: the chain switches from Line to the Arc command."""
        self.window.focus()
        self.op.chord_drag(x1, y1, x2, y2, buttons=("left",),
                           modifiers=("ctrl",), duration=duration)
        self.op.wait(settle)


class LineBreakChain(_LinePart):
    """The ``Break Chain`` button."""

    def click(self, *, settle: float = 0.7) -> None:
        line = self.find("Break Chain", exact=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def enabled(self) -> bool:
        """Read whether the button text is drawn in the enabled dark colour."""
        line = self.find("Break Chain", exact=True)
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        dark = 0
        for y in range(line.y + 2, line.y + line.height - 2, 2):
            for x in range(line.x, line.x + line.width, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 120 and g < 120 and b < 120:
                    dark += 1
        return dark >= 12


class LineFooter(_LinePart):
    """The footer button: ``Close``."""

    def close(self, *, settle: float = 0.8) -> None:
        line = self.find("Close", exact=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class LineFavoriteDialog:
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "LineDialog", window: Window) -> None:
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


class LineDialogOptions:
    """The title-bar gear menu, reset, help and close icons."""

    def __init__(self, dialog: "LineDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def _style_names(self) -> list[str]:
        title = self.dialog.window.title.strip()
        return [title + " (Less)", title + " (More)"]

    def open_menu(self) -> LineMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 12, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(700, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(item) for item in LINE_GEAR_ITEMS}
        known.update({_label_key(item) for item in self._style_names()})
        known.update({"dialogoptions", "help(f1)"})
        popup = [
            item for item in full
            if window.rect.x - 60 <= item.x <= window.rect.x + 260
            and window.rect.y + 18 <= item.y <= window.rect.y + 400
            and item.text.strip()
            and _label_key(item.text) in known
        ]
        if not popup:
            raise LookupError("Line dialog options menu did not open")
        return LineMenu(self.dialog, window.rect.y, popup,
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

    def save_favorite(self) -> "LineFavoriteDialog | None":
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.0)
        try:
            win = self.op.find_window(LineFavoriteDialog.TITLE,
                                      exact=True, timeout=1.2)
        except LookupError:
            return None
        return LineFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> "LineFavoriteDialog":
        self.open_menu().choose("Save Favorite As...")
        win = self.op.find_window(LineFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return LineFavoriteDialog(self.dialog, win)

    def reset_titlebar(self, *, settle: float = 0.7) -> None:
        """Click the title-bar Reset (counter-clockwise arrow) icon."""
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


class LineShortcutMenu:
    """The right-click shortcut menu of the Line command."""

    def __init__(self, dialog: "LineDialog", window: Window,
                 lines: Sequence["OcrLine"]) -> None:
        self.dialog = dialog
        self.window = window
        self._lines = list(lines)
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def choose(self, text: str, *, exact: bool = True,
               index: int = 0) -> "OcrLine":
        wanted = _label_key(text)
        matches = sorted(
            [line for line in self._lines
             if (_label_key(line.text) == wanted if exact
                 else wanted in _label_key(line.text))],
            key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError(
                "Line shortcut item %r not found; visible: %s"
                % (text, ", ".join(self.items)[:300]))
        self.dialog.op.click(*matches[index].center)
        self.dialog.op.wait(0.8)
        self._open = False
        return matches[index]

    def close(self) -> None:
        if self._open:
            self.dialog.op.chord("escape")
            self.dialog.op.wait(0.4)
            self._open = False

    def __enter__(self) -> "LineShortcutMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class LineDialog:
    """The whole NX sketch Line dialog and its group objects."""

    TITLE = "Line"
    TITLES = LINE_METHODS

    def __init__(self, op: "NXOperator", window: Window | None = None,
                 method: str = "Line") -> None:
        self.op = op
        self.method = _canonical(method, LINE_METHODS) or method
        self.window = window if window is not None else op.find_window(
            self.method, exact=True, timeout=2.0)
        self.location = LineLocation(self)
        self.break_chain = LineBreakChain(self)
        self.length = LineField(self, "Length")
        self.angle = LineField(self, "Angle")
        self.settings = LineSettings(self)
        self.footer = LineFooter(self)
        self.dialog_options = LineDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _line_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() in LINE_TITLES), None)

    @staticmethod
    def _sketch_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter Sketch" in w.title), None)

    @classmethod
    def open(cls, op: "NXOperator", method: str = "Line",
             *, timeout: float = 12.0) -> "LineDialog":
        canonical = _canonical(method, LINE_METHODS)
        if canonical is None:
            raise ValueError("unknown Line method: %r" % method)
        existing = cls._line_window()
        if existing is not None:
            if existing.title.strip() == canonical:
                existing.focus()
                op.wait(0.6)
                return cls(op, existing, canonical)
            # Switching the method from the ribbon keeps the current command;
            # pressing Escape closes it so the method menu can be used again.
            op.chord("escape")
            op.wait(0.5)
        if cls._sketch_window() is None:
            raise RuntimeError("Line is a sketch command; open a sketch first")
        main = op.focus()
        full = op.ocr(full_screen=True)
        tab = next((line for line in full
                    if line.text.strip().lower() == "home" and line.y < 75
                    and main.rect.x <= line.x <= main.rect.x + 260), None)
        if tab is not None:
            op.click(*tab.center)
            op.wait(0.5)
        full = op.ocr(full_screen=True)
        label = next((line for line in full
                      if line.y < 130 and line.x < 400
                      and _label_key(line.text) in
                      {_label_key(item) for item in LINE_METHODS}), None)
        hit = None
        if label is not None:
            # The split-button caret sits beneath the current method label.
            op.click(label.x + label.width // 2, label.y + 14)
            op.wait(0.9)
            full = op.ocr(full_screen=True)
            wanted = _label_key(canonical)
            hit = next((line for line in full
                        if 130 < line.y < 260 and line.x < 480
                        and _label_key(line.text) == wanted), None)
        if hit is not None:
            op.click(*hit.center)
            op.wait(0.9)
        else:
            op.chord("escape")
            op.wait(0.4)
            results = op.search(canonical, timeout=6.0)
            choice = next((res for res in results
                           if _label_key(canonical) == _label_key(res.name)),
                          None)
            if choice is None:
                raise LookupError(
                    "Line method %r not found in the ribbon or command search"
                    % canonical)
            op.click_search_result(choice)
            op.wait(0.9)
        deadline = _now() + timeout
        window = None
        while _now() < deadline:
            window = cls._line_window()
            if window is not None and window.title.strip() == canonical:
                break
            window = None
            op.wait(0.25)
        if window is None:
            raise RuntimeError("Line dialog did not appear (method=%s)" % canonical)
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
            raise LookupError("Line label %r not found" % needle)
        return matches[index]

    # -------------------------------------------------------------- actions
    def click(self, x: int, y: int, *, settle: float = 0.7) -> None:
        self.location.click(x, y, settle=settle)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *,
             duration: float = 0.9) -> None:
        self.location.drag(x1, y1, x2, y2, duration=duration)

    def ctrl_drag(self, x1: int, y1: int, x2: int, y2: int, *,
                  duration: float = 0.7) -> None:
        self.location.ctrl_drag(x1, y1, x2, y2, duration=duration)

    def create_line(self, x1: int, y1: int, x2: int, y2: int, *,
                    close: bool = False) -> None:
        """Create one line by clicking its start and end points."""
        self.click(x1, y1)
        self.click(x2, y2, settle=0.9)
        if close and self.exists():
            self.footer.close()

    def create_chain(self, points: Sequence[tuple[int, int]], *,
                     close: bool = False) -> None:
        """Click a chain of points, one line per consecutive pair."""
        for x, y in points:
            self.click(x, y)
        if close and self.exists():
            self.footer.close()

    def create_by_length(self, x: int, y: int, length: float | int,
                         angle: float | int | None = None, *,
                         close: bool = False) -> None:
        """Place the start point and type Length (and optionally Angle)."""
        self.click(x, y)
        if angle is not None:
            self.angle.set(angle)
        self.length.set(length, settle=0.9)
        if close and self.exists():
            self.footer.close()

    # ------------------------------------------------------------ shortcuts
    def shortcut_menu(self, x: int | None = None,
                      y: int | None = None) -> LineShortcutMenu:
        """Right-click in the graphics window and read the shortcut menu."""
        if x is None or y is None:
            x, y = self.op.focus().rect.x + 900, self.op.focus().rect.y + 650
        self.op.focus()
        self.op.right_click(x, y)
        self.op.wait(0.9)
        window = next((w for w in windows()
                       if w.process == "ugraf.exe"
                       and "CONTEXT_MENU" in w.title), None)
        if window is None:
            raise LookupError("Line shortcut menu did not open")
        full = self.op.ocr(full_screen=True)
        lines = [item for item in full
                 if window.rect.x - 5 <= item.x <=
                 window.rect.x + window.rect.width + 5
                 and window.rect.y - 5 <= item.y <=
                 window.rect.y + window.rect.height + 5
                 and item.text.strip()]
        if not lines:
            self.op.chord("escape")
            raise LookupError("Line shortcut menu rows could not be read")
        return LineShortcutMenu(self, window, lines)

    def cancel(self, *, settle: float = 0.5) -> None:
        """Press Escape to leave the Line command."""
        self.op.chord("escape")
        self.op.wait(settle)
        if self.exists():
            self.op.chord("escape")
            self.op.wait(settle)


def open_line(op: "NXOperator", method: str = "Line", *,
              timeout: float = 12.0) -> LineDialog:
    """Open the NX 2606 sketch Line (or Line From Midpoint) dialog."""
    return LineDialog.open(op, method, timeout=timeout)
