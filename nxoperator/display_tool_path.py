"""Objects for the NX 2606 CAM **Display Tool Path** command.

The command lives in Manufacturing -> **Home** -> **Display** group ->
**Display Tool Path** (hover caption ``Display Tool Path`` with the
description ``Displays tool paths.``; also reachable from the ``Ctrl+Space``
command search).  It has no dialog.  Instead it is a toggle that shows or
hides the tool path display of the operations selected in the Operation
Navigator::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    cmd = op.open_display_tool_path(name="FACE_MILL_MIDPASS")
    print(cmd.filter())                    # 'Tool Path'
    print(cmd.toolpath_visible())          # True
    cmd.hide()                             # Display Tool Path button OFF
    print(cmd.filter())                    # 'No Selection Filter'
    cmd.show()                             # Display Tool Path button ON
    point = cmd.pick_point()               # click a point on the displayed path
    print(point.feed_rate, point.xm, point.ym, point.zm)
    cmd.cancel()

Observed NX 2606 behaviour (English UI, 1832x1026 desktop):

* **No dialog, a toggle.**  With nothing selected, clicking the ribbon button
  has no visible effect.  Selecting a *generated* operation in the Operation
  Navigator displays its tool path (a ``Work in Progress`` box appears while
  the display is built) and changes the selection filter at the top of the
  graphics window from ``No Selection Filter`` to ``Tool Path``.  Clicking
  **Display Tool Path** again hides the tool path and restores
  ``No Selection Filter``; clicking it once more displays it again.
* **PROGRAM groups.**  Selecting the parent ``PROGRAM`` group sets the filter
  to ``Tool Path`` but does not display the child tool path, and the ribbon
  toggle does not change that.
* **Machining analysis by picking a point.**  While a tool path is displayed
  the selection filter is ``Tool Path``: clicking any point on a tool path
  moves the tool to that location (a yellow tool cylinder is drawn at the
  picked point) and the status bar shows
  ``Feed Rate= 250.000, XM= 27.860, YM= 27.860, ZM= 30.000, i= 0.000, j= 0.000, k= 1.000``.
  Picking another point moves the tool again and updates the readout.
* **Selection tooltip.**  While the operation row is selected NX shows the
  inline tooltip ``FACE_MILL_MIDPASS: Regenerate`` next to the row.  This is
  the standard operation-row tooltip, not part of the command.
* **Cancel.**  ``Esc`` clears the selection, hides the tool path and the tool
  cylinder and ends the command.
* **Command search.**  ``Ctrl+Space`` -> ``Display Tool Path`` -> the single
  ``Commands`` result executes the same toggle.

The pixel probes use the colour of the rendered tool path (cutting moves are
cyan, pure ``(0, 255, 255)`` at the line core) and of the tool model (yellow
cylinder, red > 200 / green > 170 / blue < 140); both are drawn by NX into
the graphics window and read back from a screenshot of the viewport region.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "DISPLAY_TOOL_PATH_TITLE",
    "DISPLAY_TOOL_PATH_DESCRIPTION",
    "DISPLAY_TOOL_PATH_SEARCH_QUERY",
    "DISPLAY_TOOL_PATH_FILTER_ON",
    "DISPLAY_TOOL_PATH_FILTER_OFF",
    "DISPLAY_TOOL_PATH_VIEWPORT",
    "TOOL_PATH_CYAN_MIN",
    "TOOL_MODEL_YELLOW_MIN",
    "ToolPathPoint",
    "parse_tool_path_readout",
    "DisplayToolPathCommand",
    "open_display_tool_path",
]

DISPLAY_TOOL_PATH_TITLE = "Display Tool Path"
DISPLAY_TOOL_PATH_DESCRIPTION = "Displays tool paths."
DISPLAY_TOOL_PATH_SEARCH_QUERY = "Display Tool Path"
DISPLAY_TOOL_PATH_FILTER_ON = "Tool Path"
DISPLAY_TOOL_PATH_FILTER_OFF = "No Selection Filter"

#: Viewport rectangle (x, y, width, height) scanned for the rendered path/tool.
DISPLAY_TOOL_PATH_VIEWPORT = (380, 200, 1320, 700)
#: Minimum number of cyan pixels (2 px sampling) for a displayed tool path.
TOOL_PATH_CYAN_MIN = 20
#: Minimum number of yellow pixels (2 px sampling) for a displayed tool model.
#: The tool is semi-transparent over the pink-tinted selected part, which
#: yields about 2300-4400 sampled yellow pixels versus <= 1300 without a tool.
TOOL_MODEL_YELLOW_MIN = 1800

_READOUT = re.compile(
    r"Feed\s*Rate\s*=\s*(-?\d+(?:\.\d+)?)\s*,?\s*"
    r"XM\s*=\s*(-?\d+(?:\.\d+)?)\s*,?\s*"
    r"YM\s*=\s*(-?\d+(?:\.\d+)?)\s*,?\s*"
    r"ZM\s*=\s*(-?\d+(?:\.\d+)?)\s*,?\s*"
    r"i\s*=\s*(-?\d+(?:\.\d+)?)\s*,?\s*"
    r"j\s*=\s*(-?\d+(?:\.\d+)?)\s*,?\s*"
    r"k\s*=\s*(-?\d+(?:\.\d+)?)",
    re.IGNORECASE,
)


def _key(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _is_ugraf(window: Window) -> bool:
    return window.process == "ugraf.exe"


@dataclass(frozen=True)
class ToolPathPoint:
    """One point of a displayed tool path picked in the viewport.

    The status-bar readout of NX 2606 is
    ``Feed Rate= 250.000, XM= 27.860, YM= 27.860, ZM= 30.000,
    i= 0.000, j= 0.000, k= 1.000``: the feed rate in mm/min, the machine
    coordinates XM/YM/ZM in mm and the tool axis i/j/k.
    """

    feed_rate: float
    xm: float
    ym: float
    zm: float
    i: float
    j: float
    k: float
    text: str = ""

    @property
    def xyz(self) -> tuple[float, float, float]:
        return (self.xm, self.ym, self.zm)

    @property
    def axis(self) -> tuple[float, float, float]:
        return (self.i, self.j, self.k)


def parse_tool_path_readout(text: str | None) -> ToolPathPoint | None:
    """Parse the NX status-bar readout after picking a tool path point."""
    if not text:
        return None
    match = _READOUT.search(text)
    if match is None:
        return None
    values = [float(value) for value in match.groups()]
    return ToolPathPoint(*values, text=text.strip())


class DisplayToolPathCommand:
    """The NX 2606 CAM **Display Tool Path** ribbon toggle.

    Every attribute is read from the live NX window; the only state is a
    short-lived OCR cache.  ``select_operation`` selects an operation in the
    Operation Navigator (which turns the display on), ``hide`` / ``show`` /
    ``toggle`` click the ribbon toggle, ``pick_point`` clicks a point on the
    displayed tool path and returns its :class:`ToolPathPoint`, and
    ``filter`` / ``toolpath_visible`` / ``tool_model_visible`` / ``readout``
    read the resulting state.
    """

    TITLE = DISPLAY_TOOL_PATH_TITLE
    DESCRIPTION = DISPLAY_TOOL_PATH_DESCRIPTION
    FILTER_ON = DISPLAY_TOOL_PATH_FILTER_ON
    FILTER_OFF = DISPLAY_TOOL_PATH_FILTER_OFF
    VIEWPORT = DISPLAY_TOOL_PATH_VIEWPORT

    def __init__(self, op: "NXOperator") -> None:
        self.op = op
        self._lines_cache: tuple[float, list["OcrLine"]] | None = None

    # ------------------------------------------------------------ OCR cache
    def lines(self, *, fresh: bool = False) -> list["OcrLine"]:
        now = time.time()
        if not fresh and self._lines_cache is not None and now - self._lines_cache[0] < 0.6:
            return list(self._lines_cache[1])
        rows = list(self.op.ocr(full_screen=True))
        self._lines_cache = (now, rows)
        return rows

    def invalidate(self) -> None:
        self._lines_cache = None

    # ----------------------------------------------------------- ribbon part
    def button_center(self) -> tuple[int, int]:
        """Screen centre of the icon of the Display Tool Path ribbon button."""
        lines = self.lines()
        candidates = [line for line in lines
                      if _key(line.text) == "display"
                      and 890 <= line.x <= 1000 and 82 <= line.y <= 112]
        if not candidates:
            raise LookupError(
                "Display Tool Path ribbon button not visible; be on the "
                "Manufacturing Home tab")
        line = min(candidates, key=lambda item: (item.y, item.x))
        return (int(line.x + line.width // 2), int(line.y) - 2)

    def tooltip(self, *, settle: float = 1.9, away: bool = True) -> dict | None:
        """Hover the button and return ``{'caption', 'description'}``."""
        x, y = self.button_center()
        self.op.move(x, y)
        self.op.wait(settle)
        lines = list(self.op.ocr(full_screen=True))
        caption = None
        description = None
        for line in lines:
            key = _key(line.text)
            if key == "displaytoolpath" and abs(line.x - x) <= 220 and y <= line.y <= y + 90:
                caption = " ".join(line.text.split())
            elif key == "displaystoolpaths":
                description = " ".join(line.text.split())
        if away:
            self.op.move(x, y + 180)
            self.op.wait(0.3)
        self.invalidate()
        if caption is None:
            return None
        return {"caption": caption, "description": description}

    # ------------------------------------------------------------ readings
    def filter(self) -> str | None:
        """Selection filter shown at the top-left of the graphics window."""
        for line in self.lines():
            if not (75 <= line.x <= 230 and 148 <= line.y <= 180):
                continue
            key = _key(line.text)
            if key in ("menu", ""):
                continue
            if key == "toolpath":
                return self.FILTER_ON
            if "noselectionfilter" in key:
                return self.FILTER_OFF
            return " ".join(line.text.split())
        return None

    def selection_count(self) -> int:
        """Number of selected objects parsed from the NX status line."""
        for line in self.lines():
            if line.y < 930:
                continue
            match = re.search(r"total\s*(\d+)", line.text, re.IGNORECASE)
            if match is not None:
                return int(match.group(1))
        return 0

    def readout(self, *, retries: int = 3, delay: float = 0.4) -> ToolPathPoint | None:
        """The status-bar Feed Rate / coordinates readout, if present."""
        for attempt in range(max(1, retries)):
            # The small status-bar font is garbled by a full-screen OCR pass;
            # OCR of the bottom strip reads it reliably.
            for line in self.op.ocr(region=(600, 940, 1232, 40)):
                key = _key(line.text)
                if "feedrate" not in key and not ("xm" in line.text and "ym" in line.text):
                    continue
                parsed = parse_tool_path_readout(line.text)
                if parsed is not None:
                    return parsed
            if attempt + 1 < retries:
                self.op.wait(delay)
        return None

    def operation_row(self, name: str = "FACE_MILL_MIDPASS",
                      *, region: tuple[int, int, int, int] = (55, 250, 210, 180)) -> tuple[int, int]:
        """Screen centre of an Operation Navigator row by (possibly truncated) name."""
        wanted = _key(name)
        if not wanted:
            raise ValueError("operation name is empty")
        x0, y0, width, height = region
        for line in self.lines():
            if not (x0 <= line.x <= x0 + width and y0 <= line.y <= y0 + height):
                continue
            key = _key(line.text)
            if not key:
                continue
            if key == wanted:
                return (int(line.x + line.width // 2), int(line.y + line.height // 2))
            if len(key) >= 6 and (wanted.startswith(key) or key.startswith(wanted)):
                return (int(line.x + line.width // 2), int(line.y + line.height // 2))
        raise LookupError("operation row not found in Operation Navigator: %r" % name)

    # ------------------------------------------------------ viewport probes
    def _scan(self) -> dict:
        """Count the cyan (tool path) and yellow (tool model) viewport pixels."""
        shot = self.op.screenshot(region=self.VIEWPORT)
        width, height = int(shot.width), int(shot.height)
        rgb = shot.rgb
        x0 = int(shot.rect.x)
        y0 = int(shot.rect.y)
        cyan: list[tuple[int, int]] = []
        yellow = 0
        for yy in range(0, height, 2):
            row = yy * width * 3
            for xx in range(0, width, 2):
                offset = row + xx * 3
                r, g, b = rgb[offset], rgb[offset + 1], rgb[offset + 2]
                if g >= 200 and b >= 200 and r <= 120:
                    cyan.append((x0 + xx, y0 + yy))
                elif r >= 200 and g >= 170 and b <= 140:
                    yellow += 1
        return {"cyan": cyan, "yellow": yellow}

    def toolpath_visible(self) -> bool:
        """True when the cyan tool path is rendered in the graphics window."""
        return len(self._scan()["cyan"]) >= TOOL_PATH_CYAN_MIN

    def tool_model_visible(self) -> bool:
        """True when the yellow tool cylinder is rendered at a picked point."""
        return int(self._scan()["yellow"]) >= TOOL_MODEL_YELLOW_MIN

    def find_point(self, *, strategy: str = "middle",
                   scan: dict | None = None) -> tuple[int, int]:
        """Return a screen point on the displayed cyan tool path.

        ``strategy`` is ``'start'``, ``'middle'`` or ``'end'`` in row-major
        order of the sampled cyan pixels.  Raises ``LookupError`` when no
        tool path is displayed.
        """
        if strategy not in ("start", "middle", "end"):
            raise ValueError("strategy must be start, middle or end")
        data = scan if scan is not None else self._scan()
        points = sorted(data["cyan"], key=lambda item: (item[1], item[0]))
        if not points:
            raise LookupError("no tool path is displayed in the viewport")
        index = {"start": 0, "middle": len(points) // 2, "end": len(points) - 1}[strategy]
        return points[index]

    # ---------------------------------------------------------- interaction
    def wait_for_work_in_progress(self, *, timeout: float = 30.0) -> bool:
        """Wait until the NX ``Work in Progress`` box is gone."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if any(_is_ugraf(window) and "workinprogress" in _key(window.title)
                   for window in windows()):
                self.op.wait(0.4)
                continue
            self.op.wait(0.25)
            self.invalidate()
            return True
        self.invalidate()
        return False

    def wait_for_toolpath(self, visible: bool = True, *, timeout: float = 30.0) -> bool:
        """Poll the viewport until the tool path is (not) displayed."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.toolpath_visible() == bool(visible):
                self.invalidate()
                return True
            self.op.wait(0.4)
        self.invalidate()
        return False

    def select_operation(self, name: str = "FACE_MILL_MIDPASS", *,
                         row: tuple[int, int] | None = None,
                         timeout: float = 30.0) -> "DisplayToolPathCommand":
        """Click an Operation Navigator row and wait for the Work in Progress box."""
        target = row if row is not None else self.operation_row(name)
        self.op.focus()
        self.op.wait(0.2)
        self.op.click(int(target[0]), int(target[1]))
        self.op.wait(0.6)
        self.wait_for_work_in_progress(timeout=timeout)
        self.op.wait(0.3)
        self.invalidate()
        # Selecting a row that is already selected with its tool path hidden
        # does not rebuild the display: the filter stays No Selection Filter
        # and the ribbon toggle displays the path again.
        if (self.filter() == self.FILTER_OFF and self.selection_count() > 0
                and not self.toolpath_visible()):
            self.op.click(*self.button_center())
            self.op.wait(0.6)
            self.wait_for_work_in_progress(timeout=timeout)
            self.wait_for_toolpath(True, timeout=min(timeout, 15.0))
            self.invalidate()
        return self

    def toggle(self, *, settle: float = 0.5, timeout: float = 30.0) -> "DisplayToolPathCommand":
        """Click the Display Tool Path ribbon button once."""
        x, y = self.button_center()
        self.op.click(x, y)
        self.op.wait(settle)
        self.wait_for_work_in_progress(timeout=timeout)
        self.op.wait(0.3)
        self.invalidate()
        return self

    def hide(self, *, timeout: float = 30.0) -> "DisplayToolPathCommand":
        """Turn the tool path display off if it is currently on."""
        if self.toolpath_visible():
            self.toggle(timeout=timeout)
            self.wait_for_toolpath(False, timeout=timeout)
        return self

    def show(self, *, timeout: float = 30.0) -> "DisplayToolPathCommand":
        """Turn the tool path display on if it is currently off."""
        if not self.toolpath_visible():
            self.toggle(timeout=timeout)
            self.wait_for_toolpath(True, timeout=timeout)
        return self

    def set_visible(self, visible: bool, *, timeout: float = 30.0) -> "DisplayToolPathCommand":
        """Set the tool path display to the requested state."""
        return self.show(timeout=timeout) if visible else self.hide(timeout=timeout)

    def pick_point(self, x: int | None = None, y: int | None = None, *,
                   strategy: str = "middle", settle: float = 1.2) -> ToolPathPoint | None:
        """Click a point on the displayed tool path and return its readout.

        With ``x``/``y`` omitted a cyan pixel of the displayed path is
        located (``strategy`` start / middle / end).  NX moves the tool to the
        picked point and writes Feed Rate and XM/YM/ZM/i/j/k to the status bar.
        """
        if x is None or y is None:
            x, y = self.find_point(strategy=strategy)
        self.op.click(int(x), int(y))
        self.op.wait(settle)
        self.invalidate()
        return self.readout()

    def activate_via_search(self, query: str = DISPLAY_TOOL_PATH_SEARCH_QUERY, *,
                            settle: float = 1.0, timeout: float = 25.0) -> bool:
        """Run the toggle from the Ctrl+Space command search result."""
        self.op.focus()
        self.op.click(700, 10)
        self.op.wait(0.4)
        self.op.chord("ctrl+space")
        self.op.wait(1.2)
        self.op.type_text(query, per_char=0.06)
        self.op.wait(1.6)
        deadline = time.time() + timeout
        while time.time() < deadline:
            popup = next((window for window in windows()
                          if _is_ugraf(window) and not window.title.strip()
                          and 150 <= window.rect.width <= 600
                          and 40 <= window.rect.height <= 320
                          and window.rect.x > 1200 and window.rect.y < 80), None)
            lines = list(self.op.ocr(full_screen=True))
            entry = None
            for line in lines:
                if _key(line.text) != "displaytoolpath" or line.y <= 50:
                    continue
                if popup is not None:
                    rect = popup.rect
                    if not (rect.x - 4 <= line.x <= rect.x + rect.width + 4
                            and rect.y - 4 <= line.y <= rect.y + rect.height + 4):
                        continue
                entry = line
                break
            if entry is not None:
                self.op.click(int(entry.x + entry.width // 2),
                              int(entry.y + entry.height // 2))
                self.op.wait(settle)
                self.wait_for_work_in_progress(timeout=timeout)
                self.op.wait(0.3)
                # The result row sits over the ribbon area; move away so a
                # stale ribbon hover tip ("More") does not cover the result.
                self.op.move(700, 800)
                self.op.wait(0.25)
                self.invalidate()
                return True
            self.op.wait(0.4)
        self.invalidate()
        return False

    def cancel(self, *, timeout: float = 30.0) -> "DisplayToolPathCommand":
        """Press Esc: clears the selection, hides the path/tool and ends the command."""
        self.op.focus()
        for _ in range(3):
            self.op.chord("esc")
            self.op.wait(0.6)
            self.wait_for_work_in_progress(timeout=timeout)
            self.invalidate()
            if self.selection_count() == 0 and not self.toolpath_visible():
                break
        self.wait_for_toolpath(False, timeout=timeout)
        self.op.wait(0.3)
        self.invalidate()
        return self

    # --------------------------------------------------------------- state
    def state(self) -> dict:
        scan = self._scan()
        return {
            "filter": self.filter(),
            "selection_count": self.selection_count(),
            "toolpath_visible": len(scan["cyan"]) >= TOOL_PATH_CYAN_MIN,
            "cyan_pixels": len(scan["cyan"]),
            "tool_visible": int(scan["yellow"]) >= TOOL_MODEL_YELLOW_MIN,
            "yellow_pixels": int(scan["yellow"]),
            "readout": self.readout(),
            "work_in_progress": any(_is_ugraf(window) and "workinprogress" in _key(window.title)
                                    for window in windows()),
        }

    # ------------------------------------------------------------- factory
    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             name: str | None = None, timeout: float = 45.0) -> "DisplayToolPathCommand":
        """Return the command handle, optionally selecting an operation first."""
        command = cls(op)
        if row is not None:
            command.select_operation(row=row, timeout=timeout)
        elif name is not None:
            command.select_operation(name=name, timeout=timeout)
        return command


def open_display_tool_path(op: "NXOperator", *, row: tuple[int, int] | None = None,
                           name: str | None = None,
                           timeout: float = 45.0) -> DisplayToolPathCommand:
    """Return the NX 2606 CAM **Display Tool Path** command handle."""
    return DisplayToolPathCommand.open(op, row=row, name=name, timeout=timeout)
