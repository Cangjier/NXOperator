"""Objects for the NX 2606 **Measure** dialog (Analysis tab > Measure).

NX 2606 opens Measure as the docked dialog titled ``Measure`` at the top-right
of the graphics window (322 px wide on the 1832x1026 documentation desktop).
The dialog contains, top to bottom:

* **Object to Measure** - six radio buttons: ``Object``, ``Point``, ``Vector``,
  ``Object Set``, ``Point Set`` and ``CSYS``.  The pick slot below changes with
  the type (``Select Object (n)`` / ``Select Point (n)`` / ...).
* **List** - the picked objects, one row each with its selection rule (for
  example ``(1) Single Curve``) and a column of Remove / Move Up / Move Down
  buttons on the right.
* **Measurement Method** - ``Free``, ``Pairs of Objects``, ``Chain of Objects``
  and ``From Reference Object``.
* **Result Filter** - the displayed/total counter
  (``Displaying n of m measurements``) and seven type buttons (Distance,
  Curve/Edge, Angle, Face, Body, Extreme, Others).
* **Hints** and **Settings**.  Settings expands to the checkbox rows
  ``Associative``, ``Display Annotation``, ``Create Geometry``,
  ``Fix at Current Timestamp``, ``Reference CSYS`` (a combo), ``Send Results
  to Console``, ``Show Results in the Information Window``, ``Present Hints``,
  ``Value Only Scene Dialog`` and ``Preferences``.
* **Footer** - OK / Apply / Cancel, and the title-bar gear (Dialog Options),
  Help and Close icons.

The results themselves are drawn in a floating box near the picked geometry
(not inside the dialog); the dialog only reports the counter.  All automation
is real UI input (OCR + pointer/keyboard); no NX SDK is used.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MEASURE_TITLE",
    "MEASURE_OBJECT_TYPES",
    "MEASURE_METHODS",
    "MEASURE_RESULT_TYPES",
    "MEASURE_SETTINGS",
    "MEASURE_GEAR_ITEMS",
    "MEASURE_PROMPTS",
    "MeasureChoice",
    "MeasureSelection",
    "MeasureList",
    "MeasureResults",
    "MeasureFilters",
    "MeasureSettings",
    "MeasureFooter",
    "MeasureOptions",
    "MeasureDialog",
    "open_measure",
]

MEASURE_TITLE = "Measure"

#: The six Object to Measure radio buttons.
MEASURE_OBJECT_TYPES = ("Object", "Point", "Vector", "Object Set", "Point Set", "CSYS")

#: The four Measurement Method radio buttons.
MEASURE_METHODS = (
    "Free",
    "Pairs of Objects",
    "Chain of Objects",
    "From Reference Object",
)

#: The seven Result Filter buttons (order left to right).
MEASURE_RESULT_TYPES = (
    "Distance",
    "Curve/Edge",
    "Angle",
    "Face",
    "Body",
    "Extreme",
    "Others",
)

#: Settings rows revealed by expanding the Settings group.
MEASURE_SETTINGS = (
    "Associative",
    "Display Annotation",
    "Create Geometry",
    "Fix at Current Timestamp",
    "Reference CSYS",
    "Send Results to Console",
    "Show Results in the Information Window",
    "Present Hints",
    "Value Only Scene Dialog",
    "Preferences",
)

#: Title-bar gear menu of the dialog.
MEASURE_GEAR_ITEMS = (
    "Measure (Less)",
    "Measure (More)",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Selection prompt shown under the pick slot for each object type.
MEASURE_PROMPTS = {
    "Object": "Select an object",
    "Point": "Select a point",
    "Vector": "Select a vector",
    "Object Set": "Select a set",
    "Point Set": "Select a point set",
    "CSYS": "Select an object",
}

#: Radio-button x offsets from the dialog's left edge.  The Object to Measure
#: buttons form a 3-column grid; the Measurement Method buttons are a single
#: column of radios at x+25.
_OBJECT_COLUMNS = (25, 116, 210)
_METHOD_X = 25
#: Result Filter button centres relative to the dialog's left edge / top edge
#: (the filter row is at a fixed y once the dialog is collapsed).
_FILTER_XS = (30, 64, 98, 132, 166, 200, 234)
_FILTER_Y = 517
#: List row button centres relative to the dialog's left edge / top edge.
_LIST_BUTTON_X = 286
_LIST_BUTTON_YS = {"remove": 192, "up": 217, "up-all": 242, "down": 267}
#: Dialog Options gear icon relative to the dialog's left edge / top edge.
_GEAR = (14, 12)

_CHECK_GLYPH = ("\u2714", "\u2713", "\u221a", "\u2611")
_TEAL = lambda r, g, b: r < 90 and 70 < g < 180 and 100 < b < 200  # noqa: E731


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").casefold())


def _line_of(lines: Iterable["OcrLine"], label: str) -> "OcrLine | None":
    wanted = _key(label)
    for line in lines:
        if _key(line.text) == wanted:
            return line
    for line in lines:
        if wanted and wanted in _key(line.text):
            return line
    return None


def _row_center(line: "OcrLine") -> int:
    return int(line.y + line.height / 2)


def _dialog_window(op: "NXOperator") -> Window | None:
    for window in windows():
        if window.process == "ugraf.exe" and window.title.strip() == MEASURE_TITLE:
            return window
    return None


class MeasureChoice:
    """A radio-button group (Object to Measure / Measurement Method)."""

    def __init__(self, dialog: "MeasureDialog", group: str, options: Sequence[str],
                 columns: int = 1) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.group = group
        self.options = tuple(options)
        self.columns = columns

    # -- reading ---------------------------------------------------------
    def lines(self) -> list["OcrLine"]:
        return self.dialog.read_lines()

    def line(self, name: str) -> "OcrLine | None":
        return _line_of(self.lines(), name)

    def point(self, name: str) -> tuple[int, int] | None:
        """Screen point of the radio circle for ``name``."""
        if name not in self.options:
            raise ValueError("unknown %s option: %r" % (self.group, name))
        index = self.options.index(name)
        line = self.line(name)
        if line is None:
            return None
        if self.columns > 1:
            x = self.dialog.window.rect.x + _OBJECT_COLUMNS[index % self.columns]
        else:
            x = self.dialog.window.rect.x + _METHOD_X
        return x, _row_center(line)

    def selected(self, name: str) -> bool:
        """True when the radio circle next to ``name`` is filled (teal)."""
        point = self.point(name)
        if point is None:
            return False
        return self.dialog._teal_near(*point)

    def value(self) -> str | None:
        for name in self.options:
            if self.selected(name):
                return name
        return None

    # -- interaction -----------------------------------------------------
    def set(self, name: str, *, settle: float = 0.6) -> str:
        """Click the radio button for ``name`` and return its canonical text."""
        point = self.point(name)
        if point is None:
            raise LookupError("%s option not visible: %s" % (self.group, name))
        self.dialog.window.focus()
        self.op.click(*point)
        self.op.wait(settle)
        return name


class MeasureSelection:
    """The pick slot (``Select Object (n)``) and its prompt row."""

    def __init__(self, dialog: "MeasureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def row(self) -> "OcrLine | None":
        for line in self.dialog.read_lines():
            if _key(line.text).startswith("select") and "(" in line.text:
                return line
        return None

    def label(self) -> str:
        row = self.row()
        return row.text.strip() if row is not None else ""

    def count(self) -> int:
        row = self.row()
        slot = 0
        if row is not None:
            match = re.search(r"\((\d+)\)", row.text)
            slot = int(match.group(1)) if match else 0
        # Solid-body picks show ``Select Object (0)`` in the pick slot while
        # the List still carries the rows; the larger of the two is the count.
        try:
            listed = len(self.dialog.list.rows())
        except Exception:
            listed = 0
        return max(slot, listed)

    def prompt(self) -> str:
        lines = self.dialog.read_lines()
        row = self.row()
        head = row.y if row is not None else -1
        tail = _line_of(lines, "List")
        limit = tail.y if tail is not None else 10 ** 6
        for line in sorted(lines, key=lambda item: item.y):
            key = _key(line.text)
            if head <= line.y < limit and key.startswith(("selecta", "selectan")):
                if "(" in line.text:
                    continue
                for value in MEASURE_PROMPTS.values():
                    if _key(value) == key:
                        return value
                return line.text.strip()
        return ""

    def activate(self, *, settle: float = 0.5) -> None:
        row = self.row()
        if row is None:
            raise LookupError("Measure pick row is not visible")
        self.dialog.window.focus()
        self.op.click(*row.center)
        self.op.wait(settle)

    def pick(self, x: int, y: int, *, settle: float = 2.5) -> int:
        """Click geometry in the viewport and return the new pick count."""
        self.dialog.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()

    def clear(self, *, settle: float = 1.0) -> int:
        """Clear the picked objects through the footer's Reset icon button."""
        self.dialog.options.reset()
        self.op.wait(settle)
        return self.count()


class MeasureList:
    """The picked-object list and its Remove / Move Up / Move Down buttons."""

    def __init__(self, dialog: "MeasureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _bounds(self) -> tuple[int, int] | None:
        lines = self.dialog.read_lines()
        head = _line_of(lines, "List")
        tail = _line_of(lines, "Measurement Method")
        if head is None or tail is None:
            return None
        return head.y + head.height, tail.y

    def rows(self) -> list[dict]:
        """Rows as ``{"name", "rule", "y"}``; the placeholder is skipped."""
        lines = self.dialog.read_lines()
        bounds = self._bounds()
        if bounds is None:
            return []
        top, bottom = bounds
        rows: list[dict] = []
        candidates = sorted(
            (line for line in lines
             if top <= line.y < bottom
             and line.text.strip()
             and _key("Select an object") not in _key(line.text)
             and _key("Select a point") not in _key(line.text)
             and _key("Select a vector") not in _key(line.text)
             and _key("Select a set") not in _key(line.text)
             and _key("Select a point set") not in _key(line.text)
             and _key(line.text) != "list"),
            key=lambda line: (line.y, line.x),
        )
        pending: dict[int, dict] = {}
        for line in candidates:
            y = _row_center(line)
            row = pending.get(y // 8)
            if row is None:
                row = {"name": "", "rule": "", "y": line.y, "x": line.x}
                pending[y // 8] = row
                rows.append(row)
            if "(" in line.text and line.x > self.dialog.window.rect.x + 150:
                row["rule"] = line.text.strip()
            elif not row["name"]:
                row["name"] = line.text.strip()
        return rows

    def count(self) -> int:
        return len(self.rows())

    def button(self, action: str) -> tuple[int, int]:
        """Screen point of a list button (remove / up / up-all / down)."""
        if action not in _LIST_BUTTON_YS:
            raise ValueError("unknown list button: %r" % action)
        rect = self.dialog.window.rect
        return rect.x + _LIST_BUTTON_X, rect.y + _LIST_BUTTON_YS[action]

    def remove(self, *, settle: float = 1.0) -> int:
        self._press("remove", settle)
        return self.count()

    def move_up(self, *, settle: float = 1.0) -> int:
        self._press("up", settle)
        return self.count()

    def move_down(self, *, settle: float = 1.0) -> int:
        self._press("down", settle)
        return self.count()

    def _press(self, action: str, settle: float) -> None:
        self.dialog.window.focus()
        self.op.click(*self.button(action))
        self.op.wait(settle)

    def select(self, index: int, *, settle: float = 0.5) -> None:
        rows = self.rows()
        if not 0 <= index < len(rows):
            raise IndexError("list row %d is not visible" % index)
        row = rows[index]
        self.dialog.window.focus()
        self.op.click(row["x"] + 40, row["y"] + 8)
        self.op.wait(settle)


class MeasureResults:
    """The Result Filter counter and the floating result box."""

    def __init__(self, dialog: "MeasureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def counter(self) -> tuple[int, int]:
        """``(displayed, total)`` from ``Displaying n of m measurements``."""
        for line in self.dialog.read_lines():
            match = re.search(r"Displaying (\d+) of (\d+)", line.text)
            if match:
                return int(match.group(1)), int(match.group(2))
        return 0, 0

    def displayed(self) -> int:
        return self.counter()[0]

    def total(self) -> int:
        return self.counter()[1]

    def rows(self) -> list[str]:
        """Read the floating result box through the console-independent OCR.

        The box is drawn in the graphics window; the rows are recognised by
        their leading measurement type (Length, Area, Volume, Distance, ...).
        """
        wanted = ("length", "area", "volume", "distance", "angle", "radius",
                  "diameter", "curve", "point", "direction", "body", "face",
                  "mass", "center", "position", "delta")
        lines = self.op.ocr(full_screen=True)
        rows: list[str] = []
        for line in sorted(lines, key=lambda item: (item.y, item.x)):
            text = line.text.strip()
            if not text:
                continue
            head = _key(text)
            if any(head.startswith(prefix) for prefix in wanted) and re.search(r"\d", text):
                rows.append(text)
        return rows


class MeasureFilters:
    """The seven Result Filter buttons and their on/off background."""

    def __init__(self, dialog: "MeasureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def point(self, name: str) -> tuple[int, int]:
        if name not in MEASURE_RESULT_TYPES:
            raise ValueError("unknown result filter: %r" % name)
        index = MEASURE_RESULT_TYPES.index(name)
        rect = self.dialog.window.rect
        return rect.x + _FILTER_XS[index], rect.y + _FILTER_Y

    def enabled(self, name: str) -> bool:
        """True when the filter button has the light-orange 'on' background."""
        x, y = self.point(name)
        shot = self.op.screenshot_full()
        r, g, b = shot.pixel(x - 13, y)
        return r > 200 and 160 < g < 230 and 120 < b < 200

    def toggle(self, name: str, *, settle: float = 0.8) -> None:
        self.dialog.window.focus()
        self.op.click(*self.point(name))
        self.op.wait(settle)

    def set(self, name: str, enabled: bool, *, settle: float = 0.8) -> None:
        if self.enabled(name) != enabled:
            self.toggle(name, settle=settle)

    def enabled_types(self) -> list[str]:
        return [name for name in MEASURE_RESULT_TYPES if self.enabled(name)]


class MeasureSettings:
    """The Hints / Settings groups and the expanded Settings rows."""

    def __init__(self, dialog: "MeasureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def header(self, name: str) -> "OcrLine | None":
        return _line_of(self.dialog.read_lines(), name)

    def expanded(self) -> bool:
        """True when the Settings group shows its checkbox rows."""
        lines = self.dialog.read_lines()
        keys = {_key(line.text) for line in lines}
        return any(_key(item) in keys for item in MEASURE_SETTINGS[:4])

    def expand(self, *, settle: float = 0.9) -> "MeasureSettings":
        if not self.expanded():
            line = self.header("Settings")
            if line is None:
                raise LookupError("Measure Settings group is not visible")
            self.dialog.window.focus()
            self.op.click(*line.center)
            self.op.wait(settle)
        return self

    def collapse(self, *, settle: float = 0.9) -> "MeasureSettings":
        if self.expanded():
            line = self.header("Settings")
            if line is not None:
                self.dialog.window.focus()
                self.op.click(*line.center)
                self.op.wait(settle)
        return self

    def items(self) -> list[str]:
        """Rows visible in the expanded Settings group, in order."""
        if not self.expanded():
            return []
        lines = self.dialog.read_lines()
        found: list[str] = []
        for name in MEASURE_SETTINGS:
            if _line_of(lines, name) is not None:
                found.append(name)
        return found

    def row(self, name: str) -> tuple[int, int] | None:
        """Centre of the checkbox / combo row for ``name``."""
        line = _line_of(self.dialog.read_lines(), name)
        if line is None:
            return None
        rect = self.dialog.window.rect
        if name == "Reference CSYS":
            return rect.x + 200, _row_center(line)
        return rect.x + 18, _row_center(line)

    def toggle(self, name: str, *, settle: float = 0.9) -> None:
        """Click the checkbox for ``name`` (the Reference CSYS combo opens)."""
        point = self.row(name)
        if point is None:
            raise LookupError("Settings row not visible: %s" % name)
        self.dialog.window.focus()
        self.op.click(*point)
        self.op.wait(settle)

    def reference_csys(self) -> str:
        """Value shown in the Reference CSYS combo."""
        lines = self.dialog.read_lines()
        head = _line_of(lines, "Reference CSYS")
        if head is None:
            return ""
        for line in lines:
            if line.x > head.x + 90 and abs(_row_center(line) - _row_center(head)) <= 8:
                return line.text.strip()
        return ""


class MeasureFooter:
    """OK / Apply / Cancel of the Measure dialog."""

    def __init__(self, dialog: "MeasureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _click(self, label: str, *, settle: float = 2.0) -> None:
        line = _line_of(self.dialog.read_lines(), label)
        if line is None:
            raise LookupError("Measure footer button not visible: %s" % label)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self) -> None:
        self._click("OK", settle=2.5)

    def apply(self) -> None:
        self._click("Apply")

    def cancel(self) -> None:
        self._click("Cancel")


class MeasureOptions:
    """Title-bar gear menu (Dialog Options), Reset, Help and Close."""

    def __init__(self, dialog: "MeasureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def open_menu(self) -> list[str]:
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + _GEAR[0], rect.y + _GEAR[1])
        self.op.wait(0.9)
        self.op.move(700, 500)
        self.op.wait(0.3)
        lines = self.op.ocr(full_screen=True)
        items: list[str] = []
        for line in lines:
            text = line.text.strip()
            if not text:
                continue
            key = _key(text)
            for item in MEASURE_GEAR_ITEMS:
                if key == _key(item) or key.startswith(_key(item)):
                    if text not in items:
                        items.append(text)
        return items

    def choose(self, name: str, *, settle: float = 1.0) -> None:
        items = self.open_menu()
        wanted = _key(name)
        for item in items:
            if _key(item) == wanted:
                line = self.op.find_ocr_line(item, exact=True, timeout=1.0)
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        raise LookupError("Measure gear item not visible: %s (saw %r)" % (name, items))

    def close_menu(self) -> None:
        # Clicking the gear again closes the popup; Escape would cancel the
        # whole command instead.
        rect = self.dialog.window.rect
        self.op.click(rect.x + _GEAR[0], rect.y + _GEAR[1])
        self.op.wait(0.6)

    def collapse_dialog(self) -> None:
        self.choose("Collapse Dialog")

    def reset(self) -> None:
        self.choose("Reset")

    def help(self) -> None:
        self.choose("Help")


class MeasureDialog:
    """The whole NX 2606 Measure dialog."""

    TITLE = MEASURE_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.object_type = MeasureChoice(self, "Object to Measure",
                                         MEASURE_OBJECT_TYPES, columns=3)
        self.method = MeasureChoice(self, "Measurement Method", MEASURE_METHODS)
        self.selection = MeasureSelection(self)
        self.list = MeasureList(self)
        self.results = MeasureResults(self)
        self.filter = MeasureFilters(self)
        self.settings = MeasureSettings(self)
        self.footer = MeasureFooter(self)
        self.options = MeasureOptions(self)

    # -- reading ---------------------------------------------------------
    def read_lines(self) -> list["OcrLine"]:
        lines = [line for line in self.op.ocr(window=self.window)
                 if line.text and line.text.strip()]
        if any(_key(line.text) == "settings" for line in lines):
            return lines
        # The docked dialog can outgrow a single window capture; fall back to
        # the screen region of the dialog.
        rect = self.window.rect
        return [line for line in self.op.ocr(full_screen=True)
                if line.text and line.text.strip()
                and rect.x <= line.center[0] <= rect.x + rect.width
                and rect.y - 2 <= line.center[1] <= rect.y + rect.height]

    def _teal_near(self, x: int, y: int, *, radius: int = 5) -> bool:
        shot = self.op.screenshot_full()
        hits = 0
        for yy in range(y - radius, y + radius + 1):
            for xx in range(x - radius, x + radius + 1):
                r, g, b = shot.pixel(xx, yy)
                if _TEAL(r, g, b):
                    hits += 1
        return hits >= 6

    def exists(self) -> bool:
        return _dialog_window(self.op) is not None

    def focus(self) -> None:
        self.window.focus()
        self.op.wait(0.2)

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(self.window, path)

    def title(self) -> str:
        return self.window.title


def open_measure(op: "NXOperator", *, timeout: float = 15.0) -> MeasureDialog:
    """Return the open Measure dialog, opening it from Analysis > Measure."""
    window = _dialog_window(op)
    if window is not None:
        window.focus()
        op.wait(0.3)
        return MeasureDialog(op, window)

    op.focus()
    op.wait(0.3)
    main = next((w for w in windows()
                 if w.process == "ugraf.exe" and "Designcenter" in w.title
                 and w.rect.width > 800), None)
    if main is None:
        main = op.focus()
    lines = op.ocr(full_screen=True)
    tab = None
    for line in lines:
        if _key(line.text) == "analysis" and main.rect.y + 20 <= line.center[1] <= main.rect.y + 75:
            tab = line
            break
    if tab is not None and not any(
            _key(line.text) == "measure"
            and line.center[0] < main.rect.x + 130
            and main.rect.y + 65 <= line.center[1] <= main.rect.y + 160
            for line in lines):
        op.click(*tab.center)
        op.wait(1.0)
        lines = op.ocr(full_screen=True)

    button = None
    for line in lines:
        if _key(line.text) == "measure" and line.center[0] < main.rect.x + 130 \
                and main.rect.y + 65 <= line.center[1] <= main.rect.y + 160:
            button = line
            break
    if button is not None:
        op.click(*button.center)
    else:
        op.invoke_search_command("Measure")
    deadline = time.time() + timeout
    while time.time() < deadline:
        window = _dialog_window(op)
        if window is not None:
            window.focus()
            op.wait(0.3)
            return MeasureDialog(op, window)
        op.wait(0.4)
    raise RuntimeError("Measure dialog did not open")
