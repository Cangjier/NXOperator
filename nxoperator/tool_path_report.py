"""Objects for the NX 2606 CAM **Tool Path Report** dialog.

The command lives in Manufacturing -> Home -> Display -> **Tool Path Report**
(also reachable from Ctrl+Space search).  It opens a docked dialog (x=1230,
width 322 on a 1832x1026 desktop) that lists the CL records of the generated
tool paths as a tree and lets the user inspect / highlight individual records
in the viewport::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    report = op.open_tool_path_report(row=(160, 335))
    report.records.expand("PROGRAM")
    report.records.expand("Level-1")
    print(report.records.rows())                 # [Record(index='7', cl='GOTO/...'), ...]
    report.records.select_record("12")
    report.selection_shift.up()
    report.settings.display.set("Selected Only")
    report.settings.non_motion_events.set(True)
    report.report_view.show_findings()           # adds the Tool Sweep group
    report.report_view.reset()
    report.gear.open_menu(); print(report.gear.items())
    report.ok()

Observed NX 2606 layout (1832x1026 desktop, dialog at x=1230, width 322):

* **Title bar** - gear icon (Dialog Options, Save Favorite, Save Favorite
  As..., Collapse Dialog, Help), Help (``?``, opens the NX documentation in the
  default browser) and Close (``X``).
* **Report View** - ``Show Findings`` (filters / colors the records tree by the
  findings of the last Check Tool Path run and reveals the *Tool Sweep* group)
  and ``Reset Report`` (re-groups the tree by Levels/Pages and removes the
  filters; tooltip "Group by Levels/Pages and remove all filters.").
* **Tool Path Records** - two-column tree table (``Name / Index`` and ``CL``):
  ``PROGRAM`` -> operation (``FACE_MILL_MIDPASS``) -> ``Start`` (only with
  *Non-motion Events* checked; records ``OPERATION_NAME_M...``, ``MSYS_MARKER``,
  ``START_OF_PATH``) and ``Level-1`` (records ``LEVEL NUMBER``, ``REGION START``,
  ``Cutting Pass Start``, ``NON-CUT MOVES START/END``, ``GOTO/...``,
  ``CIRCLE/...``).  Collapsed CL cells are truncated with an ellipsis; the
  selected row shows the full CL text in the CL column.
* **Select Path Segment** - highlighted toggle row; click its button and then
  click a segment in the viewport.  The status bar shows
  ``Feed Rate= ..., XM= ..., YM= ..., ZM= ..., i= ..., j= ..., k= ...`` of the
  picked point and a white marker / the tool follows the selection.
* **Selection Shift** - ``▲`` / ``▼`` buttons shift the current field selection
  to the previous / next CL record along the tool path.
* **Tool Sweep** - only present in the findings view.  ``Create Tool Sweep``,
  ``Intersect with Part`` and ``Sweep Tool and Holder`` are enabled only when a
  finding row is selected; with a clean tool path (no findings) they remain
  greyed out.
* **Settings** - ``Non-motion Events`` checkbox, ``Display`` drop-down with
  ``Operation`` / ``Folder`` / ``Selected Only``.  *Operation* shows the whole
  operation tool path; *Folder* shows the folder's tool path; *Selected Only*
  shows only the selected record/segment.
* **Footer** - OK (accepts and closes) / Cancel (closes without applying).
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
    "TOOL_PATH_REPORT_TITLE",
    "TOOL_PATH_REPORT_DISPLAY_OPTIONS",
    "TOOL_PATH_REPORT_GEAR_ITEMS",
    "TOOL_PATH_REPORT_SWEEP_ITEMS",
    "ToolPathReportRecord",
    "ToolPathReportRecordList",
    "ToolPathReportRecordRow",
    "ToolPathReportReportView",
    "ToolPathReportPathSelection",
    "ToolPathReportSelectionShift",
    "ToolPathReportChoice",
    "ToolPathReportCheck",
    "ToolPathReportSettings",
    "ToolPathReportToolSweep",
    "ToolPathReportGear",
    "ToolPathReportDialog",
    "open_tool_path_report",
]

TOOL_PATH_REPORT_TITLE = "Tool Path Report"
TOOL_PATH_REPORT_DISPLAY_OPTIONS = ("Operation", "Folder", "Selected Only")
TOOL_PATH_REPORT_GEAR_ITEMS = (
    "Dialog Options", "Save Favorite", "Save Favorite As...",
    "Collapse Dialog", "Help",
)
TOOL_PATH_REPORT_SWEEP_ITEMS = (
    "Create Tool Sweep", "Intersect with Part", "Sweep Tool and Holder",
)


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _norm(text: str) -> str:
    return " ".join((text or "").replace("×", "x").split())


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
    key = _key(text)
    for option in options:
        if _key(option) == key:
            return option
    return text.strip()


@dataclass
class ToolPathReportRecord:
    """One CL record row (``index`` in the Name/Index column, ``cl`` text)."""
    index: str
    cl: str
    y: int = 0
    x: int = 0


class _DialogPart:
    def __init__(self, dialog: "ToolPathReportDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    @property
    def window(self) -> Window:
        return self.dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()

    def _label(self, text: str, *, exact: bool = True,
               x0: int | None = None, x1: int | None = None) -> "OcrLine":
        wanted = _key(text)
        matches = []
        for line in self.lines():
            if (_key(line.text) == wanted) if exact else (wanted in _key(line.text)):
                if x0 is not None and line.x < x0:
                    continue
                if x1 is not None and line.x > x1:
                    continue
                matches.append(line)
        if not matches:
            raise LookupError("Tool Path Report control label not found: %r" % text)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]


# ---------------------------------------------------------------- Report View
class ToolPathReportReportView(_DialogPart):
    """The **Report View** group: Show Findings / Reset Report."""

    def __init__(self, dialog: "ToolPathReportDialog") -> None:
        super().__init__(dialog)

    def _click_icon(self, label: str, *, settle: float = 1.0) -> None:
        line = self._label(label)
        # The icon button sits at the right edge of the 322 px dialog, on the
        # same row as its caption; OCR returns the caption's top edge.
        self.op.click(int(self.window.rect.x + 282), int(line.y + 10))
        self.op.wait(settle)

    def show_findings(self, *, timeout: float = 10.0) -> bool:
        """Click **Show Findings**; return True when the Tool Sweep group appears.

        NX fills the tree asynchronously (about 2-4 s on the CAM fixture) and
        adds the *Tool Sweep* group.  With a clean tool path the findings view
        lists the program and operation only (no finding rows) and the Tool
        Sweep controls stay greyed out.
        """
        self._click_icon("Show Findings", settle=0.5)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.dialog.tool_sweep.is_present():
                return True
            self.op.wait(0.4)
        return self.dialog.tool_sweep.is_present()

    def reset(self, *, timeout: float = 10.0) -> bool:
        """Click **Reset Report**: re-group by Levels/Pages and remove filters.

        NX clears the records tree and repopulates it asynchronously.  The
        Tool Sweep group is briefly still shown during the rebuild (controls
        greyed out), then disappears once the rebuild completes and the
        findings filter is cleared.  Returns True once the tree shows PROGRAM
        again.
        """
        self._click_icon("Reset Report", settle=0.4)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.dialog.records.has("PROGRAM"):
                return True
            self.op.wait(0.4)
        return self.dialog.records.has("PROGRAM")

    reset_report = reset


# ------------------------------------------------------- Select Path Segment
class ToolPathReportPathSelection(_DialogPart):
    """The highlighted **Select Path Segment** row (viewport picking mode).

    ``arm()`` clicks the row's icon button at the right edge of the dialog to
    enter the picking mode; ``pick(x, y)`` clicks a tool path point in the
    viewport (the caller supplies screen coordinates, e.g. a cyan cutting
    segment or a yellow rapid segment); ``pick_and_status`` waits for the
    status bar readout of the picked point; ``disarm()`` clicks the button
    again to leave the picking mode.
    """

    def _anchor(self) -> "OcrLine":
        return self._label("Select Path Segment", x1=int(self.window.rect.x + 200))

    def _button(self, *, settle: float = 0.8) -> None:
        row = self._anchor()
        self.op.click(int(self.window.rect.x + 290), int(row.y + 12))
        self.op.wait(settle)

    def arm(self, *, settle: float = 0.8) -> None:
        """Enter the Select Path Segment picking mode."""
        self._button(settle=settle)

    def pick(self, x: int, y: int, *, settle: float = 0.8) -> None:
        """Click the viewport point (screen coordinates) while armed."""
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    def pick_and_status(self, x: int, y: int, *, settle: float = 2.4,
                        timeout: float = 8.0) -> dict[str, float]:
        """Arm, click the viewport point and return the (new) status readout.

        NX updates the Feed Rate / XM / YM / ZM readout a couple of seconds
        after the click, so the helper waits ``settle`` and then polls until
        the readout differs from the pre-pick value.
        """
        before = self.dialog.status()
        self.arm()
        self.op.click(int(x), int(y))
        self.op.wait(settle)
        return self.dialog.wait_status(timeout=timeout, changed_from=before or None)

    def disarm(self, *, settle: float = 0.8) -> None:
        """Click the button again to leave the picking mode."""
        self._button(settle=settle)


# ------------------------------------------------------------------- records
class ToolPathReportRecordList(_DialogPart):
    """The **Tool Path Records** tree table."""

    TOP_OFFSET = 165       # first row below the column header
    BOTTOM_OFFSET = 425    # just above the Select Path Segment row

    def __init__(self, dialog: "ToolPathReportDialog") -> None:
        super().__init__(dialog)

    def _lines(self) -> list["OcrLine"]:
        rect = self.window.rect
        y0 = rect.y + self.TOP_OFFSET
        y1 = rect.y + self.BOTTOM_OFFSET
        found = [line for line in self.lines()
                 if y0 <= line.y <= y1 and line.x >= rect.x - 4]
        found.sort(key=lambda item: (item.y, item.x))
        return found

    def texts(self) -> list[str]:
        """All visible texts of the records list, in row order."""
        return [line.text.strip() for line in self._lines() if line.text.strip()]

    def has(self, text: str) -> bool:
        wanted = _key(text)
        return any(wanted in _key(line.text) for line in self._lines())

    def row_lines(self) -> list["OcrLine"]:
        return self._lines()

    def rows(self) -> list[ToolPathReportRecord]:
        """Parse the CL record rows: numeric Index + CL text on the same row."""
        lines = self._lines()
        records: list[ToolPathReportRecord] = []
        for line in lines:
            text = line.text.strip()
            if not text.isdigit():
                continue
            same = [other for other in lines
                    if other is not line and abs(other.y - line.y) <= 5
                    and other.x > line.x + 20]
            same.sort(key=lambda item: item.x)
            cl = " ".join(item.text.strip() for item in same)
            records.append(ToolPathReportRecord(index=text, cl=cl,
                                                y=int(line.y), x=int(line.x)))
        records.sort(key=lambda item: item.y)
        return records

    def record(self, index: str) -> ToolPathReportRecord | None:
        for item in self.rows():
            if item.index == str(index):
                return item
        return None

    def _row_line(self, text: str) -> "OcrLine | None":
        wanted = _key(text)
        candidates = [line for line in self._lines() if wanted in _key(line.text)]
        if not candidates:
            return None
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0]

    def expand(self, text: str, *, settle: float = 1.6) -> "ToolPathReportRecordRow":
        """Expand the tree node whose label contains ``text`` (e.g. PROGRAM)."""
        row = self._row_line(text)
        if row is None:
            raise LookupError("Tool Path Records node not visible: %r" % text)
        if "+" in row.text:
            self.op.click(int(row.x + 8), int(row.y + 8))
        else:
            self.op.double_click(int(row.x + 40), int(row.y + 8))
        self.op.wait(settle)
        return ToolPathReportRecordRow(row)

    def collapse(self, text: str, *, settle: float = 1.0) -> None:
        """Collapse the tree node whose label contains ``text`` (double-click)."""
        row = self._row_line(text)
        if row is None:
            raise LookupError("Tool Path Records node not visible: %r" % text)
        self.op.double_click(int(row.x + 40), int(row.y + 8))
        self.op.wait(settle)

    def select(self, text: str, *, settle: float = 1.0) -> ToolPathReportRecord | None:
        """Click a record row (by index or CL text) and return it."""
        wanted = _key(text)
        line = None
        for item in self._lines():
            if wanted and wanted in _key(item.text) and item.x > self.window.rect.x + 80:
                line = item
                break
        if line is None:
            raise LookupError("Tool Path Report record not visible: %r" % text)
        self.op.click(*line.center)
        self.op.wait(settle)
        if text.strip().isdigit():
            return self.record(text.strip())
        return None

    def select_record(self, index: str, *, settle: float = 1.4) -> ToolPathReportRecord | None:
        for item in self.rows():
            if item.index == str(index):
                self.op.click(int(self.window.rect.x + 170), int(item.y + 9))
                self.op.wait(settle)
                return item
        raise LookupError("Tool Path Report record index not visible: %r" % index)

    def scroll(self, notches: int, *, settle: float = 0.6) -> None:
        self.op.scroll(int(notches), at=(int(self.window.rect.x + 160),
                                         int(self.window.rect.y + 300)))
        self.op.wait(settle)


class ToolPathReportRecordRow:
    """Light wrapper around one OCR line of the records tree."""
    def __init__(self, line: "OcrLine") -> None:
        self.line = line
        self.text = line.text
        self.x = line.x
        self.y = line.y


# ------------------------------------------------------------ Selection Shift
class ToolPathReportSelectionShift(_DialogPart):
    """The **Selection Shift** group with its ▲ / ▼ buttons."""

    def _header(self) -> "OcrLine":
        return self._label("Selection Shift", x1=int(self.window.rect.x + 150))

    def _click(self, dx: int, *, settle: float = 2.4,
               timeout: float = 8.0) -> dict[str, float]:
        header = self._header()
        before = self.dialog.status()
        self.op.click(int(self.window.rect.x + dx), int(header.y + 45))
        self.op.wait(settle)
        # NX updates the Feed Rate / XM / YM / ZM readout a couple of seconds
        # later; the readout briefly goes blank while the selection moves.
        # Poll until it changes from the pre-click value.
        return self.dialog.wait_status(timeout=timeout, changed_from=before or None)

    def up(self, *, timeout: float = 8.0) -> dict[str, float]:
        """Press ▲ (previous record); return the new status readout."""
        return self._click(253, timeout=timeout)

    def down(self, *, timeout: float = 8.0) -> dict[str, float]:
        """Press ▼ (next record); return the new status readout."""
        return self._click(288, timeout=timeout)

    previous = up
    next = down


# -------------------------------------------------------------------- Settings
class ToolPathReportChoice(_DialogPart):
    """The **Display** drop-down (Operation / Folder / Selected Only)."""

    def __init__(self, dialog: "ToolPathReportDialog", label: str = "Display",
                 options: Sequence[str] = TOOL_PATH_REPORT_DISPLAY_OPTIONS) -> None:
        super().__init__(dialog)
        self.label = label
        self.options = tuple(options)

    def _anchor(self) -> "OcrLine":
        return self._label(self.label, x1=int(self.window.rect.x + 120))

    def value(self) -> str | None:
        anchor = self._anchor()
        candidates = [line for line in self.lines()
                      if line.x >= anchor.x + 60 and abs(line.y - anchor.y) <= 14]
        if not candidates:
            return None
        candidates.sort(key=lambda item: (abs(item.y - anchor.y), item.x))
        return _canonical_option(candidates[0].text.strip(), self.options)

    def open(self, *, settle: float = 0.8) -> None:
        anchor = self._anchor()
        self.op.click(int(self.window.rect.x + 290), int(anchor.y + 10))
        self.op.wait(settle)

    def set(self, value: str, *, settle: float = 1.1) -> None:
        if value not in self.options:
            raise ValueError("Display must be one of %s" % (self.options,))
        self.open()
        wanted = _key(value)
        anchor = self._anchor()
        lines = self.lines()
        option_line = None
        for line in lines:
            if _key(line.text) == wanted and line.y > anchor.y + 4:
                option_line = line
                break
        if option_line is not None:
            self.op.click(*option_line.center)
        else:  # keyboard fallback: Home, Down * index, Enter
            self.op.chord("home")
            for _ in range(self.options.index(value)):
                self.op.chord("down")
            self.op.chord("enter")
        self.op.wait(settle)


class ToolPathReportCheck(_DialogPart):
    """A checkbox whose tick is not OCR-visible; read with a pixel probe."""

    def __init__(self, dialog: "ToolPathReportDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def _row_y(self) -> int:
        return int(self._label(self.label, x1=int(self.window.rect.x + 150)).y)

    def _points(self) -> list[tuple[int, int]]:
        """Candidate click points: box centre, caption, box centre again."""
        top = self._row_y()
        rect = self.window.rect
        return [(rect.x + 27, top + 11), (rect.x + 60, top + 10),
                (rect.x + 27, top + 11)]

    def click(self, *, settle: float = 1.2) -> None:
        x, y = self._points()[0]
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    toggle = click

    def is_checked(self) -> bool:
        top = self._row_y()
        rect = self.window.rect
        # Interior of the checkbox square only (border and caption excluded):
        # checked shows a dark tick (RGB ~ (0, 121, 147)), unchecked is light
        # (~ (243, 243, 240)).
        # Interior of the square, inset from the border (the OCR label row can
        # jitter by one pixel between reads): 8x8 around the tick.
        shot = self.op.screenshot(region=(rect.x + 24, top + 8, 8, 8))
        rgb = getattr(shot, "rgb", b"")
        for index in range(0, len(rgb) - 2, 3):
            r, g, b = rgb[index], rgb[index + 1], rgb[index + 2]
            if r < 150 and g < 150 and b < 150:
                return True
        return False

    def set(self, enabled: bool, *, settle: float = 1.2,
            attempts: int = 3) -> bool:
        """Set the checkbox and verify the tick with the pixel probe.

        NX occasionally ignores the first click on the checkbox; when the tick
        does not change the helper retries on the caption and the box.  Returns
        the state before the call.
        """
        before = self.is_checked()
        if before == bool(enabled):
            return before
        points = self._points()[:max(1, attempts)]
        for x, y in points:
            self.op.click(int(x), int(y))
            self.op.wait(settle)
            if self.is_checked() == bool(enabled):
                break
        return before


class ToolPathReportSettings(_DialogPart):
    """The **Settings** group: Non-motion Events and Display."""

    def __init__(self, dialog: "ToolPathReportDialog") -> None:
        super().__init__(dialog)
        self.non_motion_events = ToolPathReportCheck(dialog, "Non-motion Events")
        self.display = ToolPathReportChoice(dialog, "Display")


# ----------------------------------------------------------------- Tool Sweep
class ToolPathReportToolSweep(_DialogPart):
    """The findings-only **Tool Sweep** group."""

    def __init__(self, dialog: "ToolPathReportDialog") -> None:
        super().__init__(dialog)

    def _header(self) -> "OcrLine | None":
        matches = [line for line in self.lines()
                   if _key(line.text) == "toolsweep"
                   and line.x <= self.window.rect.x + 150]
        return matches[0] if matches else None

    def is_present(self) -> bool:
        return self._header() is not None

    def items(self) -> list[str]:
        """Visible Tool Sweep controls in dialog order."""
        present = [_key(line.text) for line in self.lines()]
        return [label for label in TOOL_PATH_REPORT_SWEEP_ITEMS
                if any(_key(label) in text for text in present)]

    def is_expanded(self) -> bool:
        return bool(self.items())

    def expand(self, *, timeout: float = 6.0) -> bool:
        header = self._header()
        if header is None:
            return False
        if not self.is_expanded():
            self.op.click(int(header.x + 12), int(header.y + 10))
            self.op.wait(0.4)
            deadline = time.time() + timeout
            while time.time() < deadline and not self.is_expanded():
                self.op.wait(0.4)
        return self.is_expanded()

    def collapse(self, *, timeout: float = 5.0) -> None:
        header = self._header()
        if header is not None and self.is_expanded():
            self.op.click(int(header.x + 12), int(header.y + 10))
            self.op.wait(0.4)
            deadline = time.time() + timeout
            while time.time() < deadline and self.is_expanded():
                self.op.wait(0.4)


# ---------------------------------------------------------------------- Gear
class ToolPathReportGear(_DialogPart):
    """Title-bar gear menu, Help and Close buttons."""

    def open_menu(self, *, settle: float = 1.2, retries: int = 2) -> list[str]:
        self.op.click(int(self.window.rect.x + 12), int(self.window.rect.y + 12))
        self.op.wait(settle)
        items = self.items()
        for _ in range(retries):
            if "Dialog Options" in items:
                break
            self.op.wait(0.5)
            items = self.items()
        return items

    def items(self) -> list[str]:
        """Visible gear-menu items (OCR of the popup below the title bar)."""
        rect = self.window.rect
        popup = [line for line in self.lines()
                 if rect.y + 20 <= line.y <= rect.y + 260
                 and rect.x - 10 <= line.x <= rect.x + 300]
        present = [_key(line.text) for line in popup]
        order = []
        for label in TOOL_PATH_REPORT_GEAR_ITEMS:
            if any(_key(label) in text for text in present):
                order.append(label)
        return order

    def click_item(self, label: str, *, settle: float = 1.0) -> None:
        wanted = _key(label)
        rect = self.window.rect
        match = next((line for line in self.lines()
                      if wanted in _key(line.text)
                      and rect.x - 10 <= line.x <= rect.x + 300
                      and rect.y + 20 <= line.y <= rect.y + 260), None)
        if match is None:
            raise LookupError("gear menu item not visible: %r" % label)
        self.op.click(*match.center)
        self.op.wait(settle)

    def close_menu(self, *, settle: float = 0.4) -> None:
        self.op.chord("esc")
        self.op.wait(settle)

    def help(self, *, settle: float = 1.5) -> None:
        """Click the title-bar ``?``: NX opens its documentation in the browser."""
        self.op.click(int(self.window.rect.x + 283), int(self.window.rect.y + 11))
        self.op.wait(settle)

    def close(self, *, settle: float = 1.0) -> None:
        """Click the title-bar ``X``."""
        self.op.click(int(self.window.rect.x + 306), int(self.window.rect.y + 11))
        self.op.wait(settle)


# -------------------------------------------------------------------- dialog
class ToolPathReportDialog:
    """The NX 2606 CAM **Tool Path Report** docked dialog."""

    TITLE = TOOL_PATH_REPORT_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.report_view = ToolPathReportReportView(self)
        self.records = ToolPathReportRecordList(self)
        self.selection = ToolPathReportPathSelection(self)
        self.selection_shift = ToolPathReportSelectionShift(self)
        self.settings = ToolPathReportSettings(self)
        self.tool_sweep = ToolPathReportToolSweep(self)
        self.gear = ToolPathReportGear(self)

    # --------------------------------------------------------------- discovery
    @classmethod
    def _find(cls, op: "NXOperator" = None) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                     and w.rect.width >= 300), None)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "ToolPathReportDialog":
        """Return the dialog, opening it from Manufacturing Home -> Display.

        ``row`` optionally clicks the operation row first (e.g. the
        FACE_MILL_MIDPASS row in the Operation Navigator).  The ribbon must be
        on the Home tab; the helper clicks it when the Tool Path Report caption
        is not visible.  Waits through any ``Work in Progress`` regeneration.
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
            home = next((line for line in lines
                         if _key(line.text) == "home" and line.y < 60), None)
            caption = next((line for line in lines
                            if "report" in _key(line.text) and 990 <= line.x <= 1120
                            and 90 <= line.y <= 150), None)
            if caption is None:
                if home is not None:
                    op.click(int(home.x + 30), int(home.y + 10))
                else:
                    op.click(88, 44)
                op.wait(1.0)
            else:
                # icon sits above the caption on the Home ribbon
                icon_y = caption.y - 20 if caption.y >= 112 else caption.y + 8
                op.click(int(caption.x + 8), int(icon_y))
                op.wait(1.5)
        raise LookupError(
            "Tool Path Report dialog did not open; be in the Manufacturing "
            "application with a CAM setup / generated operation")

    def refresh(self) -> None:
        found = next((w for w in windows() if w.handle == self.window.handle), None)
        if found is None:
            found = self._find(self.op)
        if found is not None:
            self.window = found

    def is_open(self) -> bool:
        return self._find(self.op) is not None

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return _window_lines(self.op, self.window)

    # -------------------------------------------------------------- status bar
    def status_text(self) -> str:
        """Return the NX status-bar text (e.g. ``Feed Rate= ..., XM= ...``)."""
        items = [line for line in self.op.ocr(full_screen=True)
                 if line.y > 940 and line.x < 1100]
        items.sort(key=lambda item: (item.y, item.x))
        return " ".join(item.text.strip() for item in items if item.text.strip())

    def status(self) -> dict[str, float]:
        """Parse ``Feed Rate / XM / YM / ZM / i / j / k`` from the status bar."""
        text = self.status_text().replace("−", "-")
        out: dict[str, float] = {}
        for name, value in re.findall(
                r"(Feed Rate|XM|YM|ZM|i|j|k)\s*=\s*(-?\d+(?:\.\d+)?)", text):
            out[name] = float(value)
        return out

    def wait_status(self, *, timeout: float = 8.0, nonempty: bool = True,
                    changed_from: dict[str, float] | None = None) -> dict[str, float]:
        """Poll the status bar until it has a readout (optionally a new one)."""
        deadline = time.time() + timeout
        last: dict[str, float] = {}
        while True:
            current = self.status()
            last = current or last
            if current and nonempty and (changed_from is None or current != changed_from):
                return current
            if time.time() >= deadline:
                return last
            self.op.wait(0.4)

    # ------------------------------------------------------------------ footer
    def ok(self, *, settle: float = 1.5) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + 199), int(rect.y + rect.height - 24))
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.5) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + 272), int(rect.y + rect.height - 24))
        self.op.wait(settle)

    def close(self, *, settle: float = 1.0) -> None:
        self.gear.close(settle=settle)


def open_tool_path_report(op: "NXOperator", *, row: tuple[int, int] | None = None,
                          timeout: float = 45.0) -> ToolPathReportDialog:
    return ToolPathReportDialog.open(op, row=row, timeout=timeout)
