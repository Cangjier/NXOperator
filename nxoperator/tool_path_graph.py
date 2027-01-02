"""Objects for the NX 2606 CAM **Tool Path Graph** window.

The command lives in Manufacturing -> Home -> Operations -> **Tool Path Graph**
(also reachable from the Ctrl+Space command search).  It opens a floating tool
window titled ``Tool Path Graph`` (default 672x575 at x=1160, y=209 on a
1832x1026 desktop) that plots one data series along the tool path's event
index::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    graph = op.open_tool_path_graph(row=(190, 334))   # select FACE_MILL_MIDPASS
    print(graph.data_source.value())                 # 'Feed'
    print(graph.plot.axis_title())                   # 'Feed [mm/min]'
    print(graph.plot.y_ticks())                      # [250.0, 200.0, ..., 0.0]
    graph.data_source.set("Material Removal Rate")
    print(graph.plot.axis_title())                   # 'Material Removal Rate [mm3/min]'
    graph.toolbar.tooltips()                         # Shift Left / Shift Right / Zoom In / Zoom Out
    graph.group.collapse(); graph.group.expand()
    print(graph.gear.open_menu())                    # ['Show Menu', 'Close']
    graph.footer_close()

Observed NX 2606 layout (English UI):

* **Title bar** - gear (uses the *right* corner on this window, unlike the
  docked Tool Path Report), ``?`` (Help: opens the NX documentation in the
  default browser) and ``X`` (Close).  The window is moved by dragging the
  title bar and resized by dragging its right border.
* **Graph** - one collapsible group.  Collapsed, the window shrinks to
  title bar + group header + Close (102 px high).  Expanded it holds the
  Data Source drop-down, the four-icon toolbar and the plot.
* **Data Source** - drop-down with exactly ``Feed`` (default),
  ``Removed Volume`` and ``Material Removal Rate``.  The selection persists
  when the window is closed and reopened in the same NX session.
* **Toolbar** - four icon-only buttons with hover tooltips: **Shift Left**,
  **Shift Right**, **Zoom In**, **Zoom Out**.  On a single generated operation
  (FACE_MILL_MIDPASS, 100-event series) clicking them produced no observable
  change of the plot (the pixels of the plot area stayed identical); they are
  wrapped so callers can drive and verify them.
* **Plot** - a read-only chart drawn in the dialog: blue series line with a
  red mark for the rapid/lead segment, Y axis caption ``Feed [mm/min]`` /
  ``Removed Volume [mm3]`` / ``Material Removal Rate [mm3/min]`` and X axis
  ``Event Index`` 0..100 with ticks every 10.  Hovering, left-clicking,
  right-clicking, dragging or wheeling inside the plot produces no tooltip,
  context menu, selection or zoom.  With no operation selected the plot is
  empty (no axes).
* **Selection driven** - the series comes from the Operation Navigator
  selection: with the generated operation selected before opening, the graph
  is drawn immediately; selecting a row while the window is open regenerates
  it (``Work in Progress``); no selection leaves the plot empty.  Closing the
  window clears the selection.
* **Gear menu** - ``Show Menu`` (hover expands to the submenu ``Help`` /
  ``Close``) and ``Close``.  ``Help`` opens the NX documentation in the
  browser, ``Close`` closes the window.
* **Footer** - ``Close`` button at the bottom right.  ``Esc`` with the window
  focused also closes it.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "TOOL_PATH_GRAPH_TITLE",
    "TOOL_PATH_GRAPH_DATA_SOURCES",
    "TOOL_PATH_GRAPH_DEFAULT_DATA_SOURCE",
    "TOOL_PATH_GRAPH_AXIS_TITLES",
    "TOOL_PATH_GRAPH_TOOLBAR_ITEMS",
    "TOOL_PATH_GRAPH_GEAR_ITEMS",
    "TOOL_PATH_GRAPH_GEAR_SUBMENU_ITEMS",
    "TOOL_PATH_GRAPH_X_LABEL",
    "TOOL_PATH_GRAPH_MENU_TITLE",
    "ToolPathGraphButton",
    "ToolPathGraphToolbar",
    "ToolPathGraphChoice",
    "ToolPathGraphPlot",
    "ToolPathGraphGroup",
    "ToolPathGraphGear",
    "ToolPathGraphDialog",
    "open_tool_path_graph",
]

TOOL_PATH_GRAPH_TITLE = "Tool Path Graph"
TOOL_PATH_GRAPH_DATA_SOURCES = ("Feed", "Removed Volume", "Material Removal Rate")
TOOL_PATH_GRAPH_DEFAULT_DATA_SOURCE = "Feed"
TOOL_PATH_GRAPH_AXIS_TITLES = {
    "Feed": "Feed [mm/min]",
    "Removed Volume": "Removed Volume [mm3]",
    "Material Removal Rate": "Material Removal Rate [mm3/min]",
}
TOOL_PATH_GRAPH_TOOLBAR_ITEMS = ("Shift Left", "Shift Right", "Zoom In", "Zoom Out")
TOOL_PATH_GRAPH_GEAR_ITEMS = ("Show Menu", "Close")
TOOL_PATH_GRAPH_GEAR_SUBMENU_ITEMS = ("Help", "Close")
TOOL_PATH_GRAPH_X_LABEL = "Event Index"
TOOL_PATH_GRAPH_MENU_TITLE = "CONTEXT_MENU@@::NO_NAME"

_NUMBER = re.compile(r"^-?\d+(?:\.\d+)?$")
# OCR sometimes drops the first letter of the menu word "Close".
_CLOSE_FORMS = ("close", "lose", "cose", "aose", "clos")


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _norm(text: str) -> str:
    return " ".join((text or "").split())


def _contains(window: Window, line: "OcrLine", pad: int = 4) -> bool:
    rect = window.rect
    return (rect.x - pad <= line.x <= rect.x + rect.width + pad
            and rect.y - pad <= line.y <= rect.y + rect.height + pad)


def _window_lines(op: "NXOperator", window: Window, *, pad: int = 4) -> list["OcrLine"]:
    return [line for line in op.ocr(full_screen=True)
            if _contains(window, line, pad)]


def _canonical_option(text: str | None, options: Sequence[str]) -> str | None:
    if text is None:
        return None
    wanted = _key(text)
    if not wanted:
        return None
    for option in options:
        if _key(option) == wanted:
            return option
    for option in options:
        if wanted in _key(option) or _key(option) in wanted:
            return option
    # OCR may drop a letter inside a long caption ("Fed" for "Feed").
    import difflib
    best, score = None, 0.0
    for option in options:
        ratio = difflib.SequenceMatcher(None, wanted, _key(option)).ratio()
        if ratio > score:
            best, score = option, ratio
    return best if score >= 0.8 else None


def _is_close(text: str) -> bool:
    return _key(text) in _CLOSE_FORMS


class _DialogPart:
    def __init__(self, dialog: "ToolPathGraphDialog") -> None:
        self.dialog = dialog

    @property
    def op(self) -> "NXOperator":
        return self.dialog.op

    @property
    def window(self) -> Window:
        return self.dialog.window

    def lines(self, *, fresh: bool = False) -> list["OcrLine"]:
        return self.dialog.lines(fresh=fresh)

    def _label(self, text: str, *, x0: int | None = None, x1: int | None = None,
               y0: int | None = None, y1: int | None = None) -> "OcrLine":
        wanted = _key(text)
        rect = self.window.rect
        candidates = []
        for line in self.lines():
            if _key(line.text) != wanted:
                continue
            if x0 is not None and line.x < x0:
                continue
            if x1 is not None and line.x > x1:
                continue
            if y0 is not None and line.y < y0:
                continue
            if y1 is not None and line.y > y1:
                continue
            candidates.append(line)
        if not candidates:
            raise LookupError("%s: OCR label not visible: %r" % (self.window.title, text))
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0]


# ------------------------------------------------------------------ Toolbar
class ToolPathGraphButton(_DialogPart):
    """One icon-only toolbar button of the Graph group."""

    # X offsets of the four buttons relative to the "Data Source" OCR label.
    _OFFSETS = (271, 305, 337, 372)
    _LIFT = 13

    def __init__(self, dialog: "ToolPathGraphDialog", label: str, index: int) -> None:
        super().__init__(dialog)
        self.label = label
        self.index = index

    def center(self) -> tuple[int, int]:
        anchor = self.dialog.data_source.anchor()
        return (int(anchor.x + self._OFFSETS[self.index]),
                int(anchor.y + self._LIFT))

    def tooltip(self, *, settle: float = 1.8, away: bool = True) -> str | None:
        """Hover the button and return the tooltip caption (or ``None``)."""
        x, y = self.center()
        self.op.move(x, y)
        self.op.wait(settle)
        self.dialog.invalidate()
        found = None
        wanted = _key(self.label)
        for line in self.lines():
            if _key(line.text) != wanted:
                continue
            if abs(line.x - x) <= 90 and y - 8 <= line.y <= y + 70:
                found = _norm(line.text)
                break
        if away:
            self.op.move(x, y + 120)
            self.op.wait(0.3)
            self.dialog.invalidate()
        return found

    def click(self, *, settle: float = 1.0) -> None:
        self.op.click(*self.center())
        self.op.wait(settle)
        self.dialog.invalidate()


class ToolPathGraphToolbar(_DialogPart):
    """The four graph toolbar buttons: Shift Left / Right, Zoom In / Out."""

    def __init__(self, dialog: "ToolPathGraphDialog") -> None:
        super().__init__(dialog)
        labels = TOOL_PATH_GRAPH_TOOLBAR_ITEMS
        self.shift_left = ToolPathGraphButton(dialog, labels[0], 0)
        self.shift_right = ToolPathGraphButton(dialog, labels[1], 1)
        self.zoom_in = ToolPathGraphButton(dialog, labels[2], 2)
        self.zoom_out = ToolPathGraphButton(dialog, labels[3], 3)
        self._buttons = (self.shift_left, self.shift_right, self.zoom_in, self.zoom_out)

    def items(self) -> list[str]:
        return list(TOOL_PATH_GRAPH_TOOLBAR_ITEMS)

    def button(self, label: str) -> ToolPathGraphButton:
        wanted = _key(label)
        for button in self._buttons:
            if _key(button.label) == wanted:
                return button
        raise KeyError("unknown toolbar button: %r" % label)

    def tooltips(self) -> dict[str, str | None]:
        return {button.label: button.tooltip() for button in self._buttons}


# --------------------------------------------------------------- Data Source
class ToolPathGraphChoice(_DialogPart):
    """The **Data Source** drop-down (Feed / Removed Volume / Material Removal Rate)."""

    LABEL = "Data Source"
    OPTIONS = TOOL_PATH_GRAPH_DATA_SOURCES
    # Row pitch of the opened list and the offset of the first row centre
    # below the "Data Source" OCR line.
    _ROW_FIRST = 33
    _ROW_PITCH = 19

    def anchor(self) -> "OcrLine":
        rect = self.window.rect
        return self._label(self.LABEL, x1=int(rect.x + 140),
                           y0=int(rect.y + 23), y1=int(rect.y + 110))

    def options(self) -> tuple[str, ...]:
        return self.OPTIONS

    def values(self) -> tuple[str, ...]:
        return self.OPTIONS

    def value_line(self) -> "OcrLine | None":
        """The OCR line of the displayed value (right of the label)."""
        try:
            anchor = self.anchor()
        except LookupError:
            return None
        candidates = [line for line in self.lines()
                      if line.x >= anchor.x + 55 and abs(line.y - anchor.y) <= 10]
        candidates.sort(key=lambda item: item.x)
        return candidates[0] if candidates else None

    def value(self) -> str | None:
        line = self.value_line()
        if line is None:
            return None
        return _canonical_option(line.text, self.OPTIONS) or _norm(line.text)

    def combo_center(self) -> tuple[int, int]:
        anchor = self.anchor()
        return (int(self.window.rect.x + 150), int(anchor.y + 10))

    def open(self, *, settle: float = 0.9) -> None:
        anchor = self.anchor()
        self.op.click(int(self.window.rect.x + 150), int(anchor.y + 10))
        self.op.wait(settle)
        self.dialog.invalidate()

    def items(self) -> list[str]:
        """OCR-visible options of the opened list (canonical names)."""
        anchor = self.anchor()
        found: dict[str, "OcrLine"] = {}
        for line in self.lines():
            if not (anchor.y + 15 < line.y <= anchor.y + 105):
                continue
            if not (self.window.rect.x + 60 <= line.x <= self.window.rect.x + 300):
                continue
            key = _key(line.text)
            for option in self.OPTIONS:
                if key == _key(option) and option not in found:
                    found[option] = line
        return [option for option in self.OPTIONS if option in found]

    def _row_line(self, value: str) -> "OcrLine | None":
        wanted = _key(value)
        for line in self.lines():
            if _key(line.text) == wanted:
                return line
        return None

    def row_point(self, value: str) -> tuple[int, int]:
        """Estimated screen point of an option row in the opened list."""
        if value not in self.OPTIONS:
            raise ValueError("Data Source must be one of %s" % (self.OPTIONS,))
        anchor = self.anchor()
        index = self.OPTIONS.index(value)
        return (int(anchor.x + 120),
                int(anchor.y + self._ROW_FIRST + index * self._ROW_PITCH))

    def set(self, value: str, *, settle: float = 1.4) -> str | None:
        """Pick ``value`` in the opened drop-down and return the new value."""
        if value not in self.OPTIONS:
            raise ValueError("Data Source must be one of %s" % (self.OPTIONS,))
        if self.value() == value:
            return value
        self.open()
        line = self._row_line(value)
        if line is None and not self.items():
            # the list was already open and the click above toggled it shut;
            # open it again once
            self.open()
            line = self._row_line(value)
        if line is not None:
            self.op.click(*line.center)
        else:
            # highlighted current row can be OCR-invisible: click its row
            self.op.click(*self.row_point(value))
        self.op.wait(settle)
        self.dialog.invalidate()
        return self.value()

    select = set


# ------------------------------------------------------------------- Legend
@dataclass
class ToolPathGraphSeries:
    """Summary of the plotted series (axis caption and ticks)."""
    data_source: str | None
    axis_title: str | None
    y_ticks: list[float]
    x_label: str | None
    x_ticks: list[int]

    @property
    def empty(self) -> bool:
        return self.axis_title is None

    @property
    def y_min(self) -> float | None:
        return min(self.y_ticks) if self.y_ticks else None

    @property
    def y_max(self) -> float | None:
        return max(self.y_ticks) if self.y_ticks else None


# --------------------------------------------------------------------- Plot
class ToolPathGraphPlot(_DialogPart):
    """The read-only chart inside the Graph group."""

    def _axis_line(self) -> "OcrLine | None":
        candidates = []
        for line in self.lines():
            text = line.text or ""
            if "[" not in text or "]" not in text:
                continue
            if line.y <= self.window.rect.y + 55:
                continue
            candidates.append(line)
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0] if candidates else None

    def axis_title(self) -> str | None:
        line = self._axis_line()
        return _norm(line.text) if line is not None else None

    def axis_unit(self) -> str | None:
        title = self.axis_title()
        if title is None:
            return None
        match = re.search(r"\[([^\]]+)\]", title)
        return match.group(1) if match else None

    def _x_label_line(self) -> "OcrLine | None":
        wanted = _key(TOOL_PATH_GRAPH_X_LABEL)
        for line in self.lines():
            if _key(line.text) == wanted:
                return line
        return None

    def x_label(self) -> str | None:
        line = self._x_label_line()
        return _norm(line.text) if line is not None else None

    @staticmethod
    def _gaps(values: list[float]) -> bool:
        """True when the sorted tick values have a hole (OCR dropped a tick)."""
        if len(values) < 3:
            return True
        steps = sorted(b - a for a, b in zip(values, values[1:]) if b > a)
        if not steps:
            return True
        median = steps[len(steps) // 2]
        if median <= 0:
            return False
        return any(b - a > 1.5 * median or b - a < 0.5 * median
                   for a, b in zip(values, values[1:]) if b > a)

    def _read_y_ticks(self, *, fresh: bool = False) -> list[float]:
        title = self._axis_line()
        if title is None:
            return []
        label = self._x_label_line()
        bottom = label.y - 6 if label is not None else self.window.rect.y + self.window.rect.height
        values: list[tuple[int, float]] = []
        for line in self.lines(fresh=fresh):
            text = _norm(line.text).replace("−", "-")
            if not _NUMBER.match(text):
                continue
            if line.x >= title.x + 80:
                continue
            if not (title.y < line.y < bottom):
                continue
            values.append((int(line.y), float(text)))
        values.sort()
        return [value for _, value in values]

    def y_ticks(self, *, retries: int = 1) -> list[float]:
        values = self._read_y_ticks()
        for _ in range(max(0, int(retries))):
            if values and not self._gaps(values):
                break
            fresh = self._read_y_ticks(fresh=True)
            if len(fresh) > len(values):
                values = fresh
                continue
            break
        return values

    def _read_x_ticks(self, *, fresh: bool = False) -> list[int]:
        label = self._x_label_line()
        if label is None:
            return []
        values: list[tuple[int, int]] = []
        for line in self.lines(fresh=fresh):
            text = _norm(line.text)
            if not text.isdigit():
                continue
            if not (label.y - 36 <= line.y <= label.y - 2):
                continue
            if line.x <= self.window.rect.x + 90:
                continue
            values.append((int(line.x), int(text)))
        values.sort()
        return [value for _, value in values]

    def x_ticks(self, *, retries: int = 1) -> list[int]:
        values = self._read_x_ticks()
        for _ in range(max(0, int(retries))):
            if values and not self._gaps([float(value) for value in values]):
                break
            fresh = self._read_x_ticks(fresh=True)
            if len(fresh) > len(values):
                values = fresh
                continue
            break
        return values

    def has_plot(self) -> bool:
        return self._axis_line() is not None

    def is_empty(self) -> bool:
        return not self.has_plot()

    def series(self) -> ToolPathGraphSeries:
        return ToolPathGraphSeries(
            data_source=self.dialog.data_source.value(),
            axis_title=self.axis_title(),
            y_ticks=self.y_ticks(),
            x_label=self.x_label(),
            x_ticks=self.x_ticks(),
        )

    # ------------------------------------------------------------- geometry
    def frame(self) -> tuple[int, int, int, int]:
        """Estimated plot frame ``(x0, y0, x1, y1)`` in screen pixels.

        Derived from the floating window: left/top borders are fixed relative
        to the window, the right border shrinks with the window width.
        """
        rect = self.window.rect
        return (int(rect.x + 20), int(rect.y + 100),
                int(rect.x + rect.width - 37), int(rect.y + rect.height - 57))

    def point(self, fx: float = 0.5, fy: float = 0.5) -> tuple[int, int]:
        x0, y0, x1, y1 = self.frame()
        fx = max(0.0, min(1.0, float(fx)))
        fy = max(0.0, min(1.0, float(fy)))
        return (int(round(x0 + (x1 - x0) * fx)), int(round(y0 + (y1 - y0) * fy)))

    def hover(self, fx: float = 0.5, fy: float = 0.5, *, settle: float = 1.5) -> tuple[int, int]:
        point = self.point(fx, fy)
        self.op.move(*point)
        self.op.wait(settle)
        return point

    def click(self, fx: float = 0.5, fy: float = 0.5, *, settle: float = 0.8,
              button: str = "left") -> tuple[int, int]:
        point = self.point(fx, fy)
        self.op.click(point[0], point[1], button=button)
        self.op.wait(settle)
        return point

    def right_click(self, fx: float = 0.5, fy: float = 0.5, *, settle: float = 0.8) -> tuple[int, int]:
        point = self.point(fx, fy)
        self.op.right_click(point[0], point[1])
        self.op.wait(settle)
        return point

    def drag(self, fx1: float, fy1: float, fx2: float, fy2: float, *,
             settle: float = 0.9, button: str = "left") -> None:
        x1, y1 = self.point(fx1, fy1)
        x2, y2 = self.point(fx2, fy2)
        self.op.drag(x1, y1, x2, y2, button=button)
        self.op.wait(settle)

    def wheel(self, notches: int = 3, *, fx: float = 0.5, fy: float = 0.5,
              settle: float = 0.8) -> tuple[int, int]:
        point = self.point(fx, fy)
        self.op.scroll(int(notches), at=point)
        self.op.wait(settle)
        return point


# -------------------------------------------------------------------- Group
class ToolPathGraphGroup(_DialogPart):
    """The single collapsible **Graph** group."""

    LABEL = "Graph"

    def header(self) -> "OcrLine":
        rect = self.window.rect
        return self._label(self.LABEL, x1=int(rect.x + 80),
                           y0=int(rect.y + 20), y1=int(rect.y + 70))

    def is_expanded(self) -> bool:
        try:
            self.header()
        except LookupError:
            return False
        return self.dialog.data_source.value_line() is not None

    def _click_header(self, *, settle: float = 0.9) -> None:
        header = self.header()
        self.op.click(int(header.x + 15), int(header.y + 9))
        self.op.wait(settle)
        self.dialog.invalidate()

    def collapse(self, *, settle: float = 0.9, timeout: float = 6.0) -> bool:
        if not self.is_expanded():
            return True
        self._click_header(settle=settle)
        deadline = time.time() + timeout
        while time.time() < deadline and self.is_expanded():
            self.op.wait(0.3)
            self.dialog.invalidate()
        return not self.is_expanded()

    def expand(self, *, settle: float = 0.9, timeout: float = 6.0) -> bool:
        if self.is_expanded():
            return True
        self._click_header(settle=settle)
        deadline = time.time() + timeout
        while time.time() < deadline and not self.is_expanded():
            self.op.wait(0.3)
            self.dialog.invalidate()
        return self.is_expanded()

    def toggle(self, *, settle: float = 0.9) -> bool:
        return self.collapse(settle=settle) if self.is_expanded() else self.expand(settle=settle)


# --------------------------------------------------------------------- Gear
class ToolPathGraphGear(_DialogPart):
    """Title-bar gear menu (Show Menu -> Help / Close, Close), ? and X."""

    def center(self) -> tuple[int, int]:
        rect = self.window.rect
        return (int(rect.x + rect.width - 60), int(rect.y + 13))

    def _popup(self) -> list["OcrLine"]:
        rect = self.window.rect
        return [line for line in self.lines()
                if line.x >= rect.x + rect.width - 150
                and rect.y + 16 <= line.y <= rect.y + 100]

    def items(self) -> list[str]:
        popup = self._popup()
        out = []
        for label in TOOL_PATH_GRAPH_GEAR_ITEMS:
            if _key(label) == "close":
                if any(_is_close(line.text) for line in popup):
                    out.append(label)
            elif any(_key(label) == _key(line.text) for line in popup):
                out.append(label)
        return out

    def open_menu(self, *, settle: float = 1.1, retries: int = 2) -> list[str]:
        self.op.click(*self.center())
        self.op.wait(settle)
        self.dialog.invalidate()
        items = self.items()
        for _ in range(retries):
            if items:
                break
            self.op.wait(0.4)
            self.dialog.invalidate()
            items = self.items()
        return items

    def close_menu(self, *, settle: float = 0.4) -> None:
        self.op.chord("esc")
        self.op.wait(settle)
        self.dialog.invalidate()

    def show_menu_center(self) -> tuple[int, int] | None:
        for line in self._popup():
            if _key(line.text) == _key("Show Menu"):
                return (int(line.center[0]), int(line.center[1]))
        return None

    def hover_show_menu(self, *, settle: float = 1.4) -> list[str]:
        point = self.show_menu_center()
        if point is None:
            raise LookupError("gear menu item 'Show Menu' not visible")
        self.op.move(*point)
        self.op.wait(settle)
        self.dialog.invalidate()
        return self.submenu_items()

    def submenu_items(self) -> list[str]:
        """Items of the submenu that opens on hovering ``Show Menu``."""
        rect = self.window.rect
        lines = [line for line in self.lines()
                 if line.x >= rect.x + rect.width - 120
                 and rect.y + 16 <= line.y <= rect.y + 95]
        out = []
        for label in TOOL_PATH_GRAPH_GEAR_SUBMENU_ITEMS:
            if _key(label) == "close":
                if any(_is_close(line.text) for line in lines):
                    out.append(label)
            elif any(_key(label) == _key(line.text) for line in lines):
                out.append(label)
        return out

    def _submenu_line(self, label: str) -> "OcrLine | None":
        rect = self.window.rect
        for line in self.lines():
            if not (line.x >= rect.x + rect.width - 120
                    and rect.y + 16 <= line.y <= rect.y + 95):
                continue
            if _key(label) == "close":
                if _is_close(line.text):
                    return line
            elif _key(label) == _key(line.text):
                return line
        return None

    def click_help(self, *, settle: float = 1.8) -> None:
        self.open_menu()
        self.hover_show_menu()
        line = self._submenu_line("Help")
        if line is None:
            raise LookupError("gear submenu item 'Help' not visible")
        self.op.click(*line.center)
        self.op.wait(settle)
        self.dialog.invalidate()

    def close(self, *, settle: float = 1.0) -> bool:
        """Gear -> Close: closes the window; returns whether it is gone."""
        self.open_menu()
        for line in self._popup():
            if _is_close(line.text):
                self.op.click(*line.center)
                self.op.wait(settle)
                self.dialog.invalidate()
                break
        return not self.dialog.is_open()


# -------------------------------------------------------------------- Dialog
class ToolPathGraphDialog:
    """The NX 2606 CAM **Tool Path Graph** floating window."""

    TITLE = TOOL_PATH_GRAPH_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.data_source = ToolPathGraphChoice(self)
        self.toolbar = ToolPathGraphToolbar(self)
        self.plot = ToolPathGraphPlot(self)
        self.group = ToolPathGraphGroup(self)
        self.gear = ToolPathGraphGear(self)

    # ------------------------------------------------------------ discovery
    @classmethod
    def _find(cls, op: "NXOperator" = None) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                     and w.rect.width >= 300), None)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "ToolPathGraphDialog":
        """Return the window, opening it from Manufacturing Home -> Tool Path Graph.

        ``row`` optionally clicks the operation row first (e.g. the
        FACE_MILL_MIDPASS row in the Operation Navigator); with the operation
        selected the graph is drawn as soon as the window opens.  Without a
        selection the window opens with an empty plot.
        """
        window = cls._find(op)
        if window is not None:
            return cls(op, window)
        op.focus()
        if row is not None:
            op.click(int(row[0]), int(row[1]))
            op.wait(1.5)
        deadline = time.time() + timeout
        while time.time() < deadline:
            window = cls._find(op)
            if window is not None:
                return cls(op, window)
            active = [w for w in windows() if w.process == "ugraf.exe"]
            if any(w.title.strip() == "Work in Progress" for w in active):
                op.wait(0.8)
                continue
            lines = op.ocr(full_screen=True)
            caption = next((line for line in lines
                            if "graph" in _key(line.text) and 1085 <= line.x <= 1165
                            and 90 <= line.y <= 150), None)
            if caption is None:
                home = next((line for line in lines
                             if _key(line.text) == "home" and line.y < 60), None)
                if home is not None:
                    op.click(int(home.x + 30), int(home.y + 10))
                else:
                    op.click(88, 44)
                op.wait(1.0)
            else:
                # icon sits above the two-line caption on the Home ribbon
                icon_y = caption.y - 20 if caption.y >= 112 else caption.y + 8
                op.click(int(caption.x + 8), int(icon_y))
                op.wait(1.5)
        raise LookupError(
            "Tool Path Graph window did not open; be in the Manufacturing "
            "application (Home tab) with a CAM setup")

    @classmethod
    def open_via_search(cls, op: "NXOperator", *, query: str = "Tool Path Graph",
                        timeout: float = 45.0) -> "ToolPathGraphDialog":
        """Open the window from the Ctrl+Space command search result."""
        window = cls._find(op)
        if window is not None:
            return cls(op, window)
        op.focus()
        # Click the main title bar first: Ctrl+Space then opens the small
        # command popup at the top right (with the main window focused).
        op.click(700, 10)
        op.wait(0.4)
        op.chord("ctrl+space")
        op.wait(1.2)
        op.type_text(query, per_char=0.06)
        op.wait(1.6)
        deadline = time.time() + timeout
        clicked = False
        while time.time() < deadline:
            window = cls._find(op)
            if window is not None:
                return cls(op, window)
            if not clicked:
                popup = None
                for w in windows():
                    if (w.process == "ugraf.exe" and not w.title.strip()
                            and w.rect.width >= 150 and w.rect.height >= 40
                            and w.rect.x > 1200 and w.rect.y < 80):
                        popup = w
                        break
                if popup is not None:
                    # the single command result row sits under the search box
                    op.click(int(popup.rect.x + 61), int(popup.rect.y + 63))
                    clicked = True
                    op.wait(1.0)
                    continue
                lines = op.ocr(full_screen=True)
                wanted = _key(query)
                matches = [line for line in lines
                           if _key(line.text) == wanted and line.y > 25]
                if matches:
                    result = max(matches, key=lambda item: item.y)
                    op.click(*result.center)
                    clicked = True
                    op.wait(1.0)
                    continue
            op.wait(0.4)
        raise LookupError("Tool Path Graph did not open from the command search")

    def refresh(self) -> None:
        found = next((w for w in windows() if w.handle == self.window.handle), None)
        if found is None:
            found = self._find(self.op)
        if found is not None:
            self.window = found

    def is_open(self) -> bool:
        return self._find(self.op) is not None

    def lines(self, *, fresh: bool = False) -> list["OcrLine"]:
        """OCR lines of the window.

        The result is cached for a short time so the many reads inside
        :meth:`state` share a single (slow) full-screen OCR pass.  Every
        interaction method waits longer than the cache TTL, so the next read
        after an action is always a fresh OCR pass.
        """
        now = time.time()
        cache = getattr(self, "_lines_cache", None)
        if not fresh and cache is not None and now - cache[0] < 0.75:
            return list(cache[1])
        self.refresh()
        rows = _window_lines(self.op, self.window)
        self._lines_cache = (time.time(), list(rows))
        return list(rows)

    def invalidate(self) -> None:
        self._lines_cache = None

    def rect(self) -> tuple[int, int, int, int]:
        self.refresh()
        r = self.window.rect
        return (int(r.x), int(r.y), int(r.width), int(r.height))

    # -------------------------------------------------------------- geometry
    def move_to(self, *, x: int | None = None, y: int | None = None,
                dx: int = 0, dy: int = 0, settle: float = 1.0) -> tuple[int, int, int, int]:
        """Move the window by dragging its title bar (or to absolute x/y)."""
        self.refresh()
        r = self.window.rect
        start = (int(r.x + 150), int(r.y + 12))
        if x is not None:
            dx = int(x) - int(r.x)
        if y is not None:
            dy = int(y) - int(r.y)
        self.op.drag(start[0], start[1], start[0] + dx, start[1] + dy)
        self.op.wait(settle)
        self.invalidate()
        return self.rect()

    def resize_width(self, *, width: int | None = None, delta: int = 0,
                     settle: float = 1.0) -> tuple[int, int, int, int]:
        """Resize the window horizontally by dragging its right border."""
        self.refresh()
        r = self.window.rect
        if width is not None:
            delta = int(width) - int(r.width)
        y = int(r.y + 250)
        self.op.drag(int(r.x + r.width - 2), y, int(r.x + r.width - 2 + delta), y)
        self.op.wait(settle)
        self.invalidate()
        return self.rect()

    def resize_height(self, *, height: int | None = None, delta: int = 0,
                      settle: float = 1.0) -> tuple[int, int, int, int]:
        """Resize the window vertically by dragging its bottom border."""
        self.refresh()
        r = self.window.rect
        if height is not None:
            delta = int(height) - int(r.height)
        x = int(r.x + r.width - 120)
        self.op.drag(x, int(r.y + r.height - 2), x, int(r.y + r.height - 2 + delta))
        self.op.wait(settle)
        self.invalidate()
        return self.rect()

    # ----------------------------------------------------------- title icons
    def help(self, *, settle: float = 1.8) -> None:
        """Click the title-bar ``?``: opens NX documentation in the browser."""
        r = self.window.rect
        self.op.click(int(r.x + r.width - 35), int(r.y + 13))
        self.op.wait(settle)
        self.invalidate()

    def close_button(self, *, settle: float = 1.2) -> bool:
        """Click the footer ``Close`` button; returns whether the window closed."""
        candidates = [line for line in self.lines()
                      if _is_close(line.text)
                      and line.y > self.window.rect.y + self.window.rect.height * 0.6]
        if not candidates:
            raise LookupError("footer Close button not visible")
        candidates.sort(key=lambda item: (-item.y, -item.x))
        self.op.click(*candidates[0].center)
        self.op.wait(settle)
        self.invalidate()
        return not self.is_open()

    footer_close = close_button

    def dismiss(self, *, settle: float = 1.0) -> bool:
        """Press Esc with the window focused; returns whether it closed."""
        self.refresh()
        r = self.window.rect
        self.op.click(int(r.x + 200), int(r.y + 20))
        self.op.wait(0.3)
        self.op.chord("esc")
        self.op.wait(settle)
        self.invalidate()
        return not self.is_open()

    def close(self, *, settle: float = 1.0) -> bool:
        """Click the title-bar ``X``."""
        self.refresh()
        r = self.window.rect
        self.op.click(int(r.x + r.width - 12), int(r.y + 13))
        self.op.wait(settle)
        self.invalidate()
        return not self.is_open()

    # ---------------------------------------------------------------- state
    def state(self) -> dict:
        self.refresh()
        r = self.window.rect
        series = self.plot.series()
        return {
            "title": self.window.title.strip(),
            "rect": [int(r.x), int(r.y), int(r.width), int(r.height)],
            "group_expanded": self.group.is_expanded(),
            "data_source": self.data_source.value(),
            "axis_title": series.axis_title,
            "axis_unit": self.plot.axis_unit(),
            "x_label": series.x_label,
            "x_ticks": list(series.x_ticks),
            "y_ticks": list(series.y_ticks),
            "has_plot": self.plot.has_plot(),
        }


def open_tool_path_graph(op: "NXOperator", *, row: tuple[int, int] | None = None,
                         timeout: float = 45.0) -> ToolPathGraphDialog:
    return ToolPathGraphDialog.open(op, row=row, timeout=timeout)
