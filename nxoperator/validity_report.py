"""Objects for the NX 2606 CAM **Operation Validity Report** window.

The command lives in Manufacturing -> Home -> Actions -> **Validity Report**
(also reachable from Ctrl+Space search).  It opens a floating window titled
``Operation Validity Report`` (initially at x=1230, y=0, 1032x378 on a
1832x1026 desktop).  The window can be dragged by its title bar and keeps its
position for the rest of the session.

Observed NX 2606 layout:

* **Title bar** - gear icon at the left (*Dialog Options*: Less / More, Show
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Help), Help (``?``) and Close (``X``) at the right.
* **Validity Status** - one collapsible group holding a white tree table.
* **Table** - ``Name / Summary / Gouge / Tool Part Collision / Tool IPW
  Collision / Tool Rapid IPW Collision / Machine Collision / Machine Axis
  Limit Violation / Has Tool Path / Suspect Path / Feeds and Speeds / Robot
  Rules Applied``.  The table is horizontally scrollable; the right-click
  context menu of a column header has *Configure Columns...*, *Filter...*,
  *Find...*, *Clear Filters* (only while a filter is active) and *Freeze*.
* **Rows** - with no operation selected the table shows the single row
  ``Report Root``.  With a generated operation selected (Operation Navigator)
  the tree lists ``PROGRAM`` -> operation (e.g. ``FACE_MILL_MIDPASS``) with the
  stored Check Tool Path results:

  ======  ==================================================
  glyph   state
  ======  ==================================================
  green   ``ok``   - check passed
  red     ``fail`` - check failed
  black   ``none`` - check not performed / no result
  ======  ==================================================

  The ``PROGRAM`` node collapses / expands with the small box in front of it.
  Clicking a row selects the operation in the Operation Navigator and shows
  its tool path / IPW in the viewport.  The Name column shows a tooltip with
  the full name when the text is truncated.
* **Footer** - the small triangle in the middle toggles *Less / More dialog
  options*; ``Close`` closes the window.  The window can be dragged by its
  title bar; drag the left/right border to resize.
* **Alerts** - a bottom-right popup appears after *Apply* in Configure
  Columns when the layout was modified but not saved.

The three helper dialogs (opened from the header context menu) are wrapped as
:class:`ValidityReportConfigureColumns`, :class:`ValidityReportFilter` and
:class:`ValidityReportFind`.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "VALIDITY_REPORT_TITLE",
    "VALIDITY_REPORT_COLUMNS",
    "VALIDITY_REPORT_STATUS_COLUMNS",
    "VALIDITY_REPORT_GEAR_ITEMS",
    "VALIDITY_REPORT_CONTEXT_ITEMS",
    "VALIDITY_REPORT_FILTER_OPERATORS",
    "VALIDITY_REPORT_LAYOUTS",
    "VALIDITY_REPORT_STATES",
    "ValidityReportCell",
    "ValidityReportRow",
    "ValidityReportTable",
    "ValidityReportGroup",
    "ValidityReportGear",
    "ValidityReportConfigureColumns",
    "ValidityReportFilter",
    "ValidityReportFind",
    "ValidityReportWindow",
    "open_validity_report",
]

VALIDITY_REPORT_TITLE = "Operation Validity Report"
VALIDITY_REPORT_COLUMNS = (
    "Name",
    "Summary",
    "Gouge",
    "Tool Part Collision",
    "Tool IPW Collision",
    "Tool Rapid IPW Collision",
    "Machine Collision",
    "Machine Axis Limit Violation",
    "Has Tool Path",
    "Suspect Path",
    "Feeds and Speeds",
    "Robot Rules Applied",
)
VALIDITY_REPORT_STATUS_COLUMNS = VALIDITY_REPORT_COLUMNS[1:]
VALIDITY_REPORT_GEAR_ITEMS = (
    "Dialog Options",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Help",
)
VALIDITY_REPORT_CONTEXT_ITEMS = (
    "Configure Columns...",
    "Filter...",
    "Find...",
    "Clear Filters",
    "Freeze",
)
VALIDITY_REPORT_FILTER_OPERATORS = (
    "Contains",
    "Equals",
    "Does Not Equal",
    "Begins With",
    "Ends With",
    "Does Not Contain",
)
VALIDITY_REPORT_LAYOUTS = (
    "Default",
    "Validity Report Layout",
    "Validity Report Summary Layout",
)
VALIDITY_REPORT_STATES = ("ok", "fail", "none")
CONFIGURE_TITLE = "Configure Columns: Validity Report"
FILTER_TITLE = "Filter: Validity Report"
FIND_TITLE = "Find: Validity Report"
COLUMN_WIDTH = 125
NAME_COLUMN_WIDTH = 201

# OCR frequently truncates long header captions with an ellipsis; these are
# the observed fragments mapped back to the canonical column names.
_HEADER_KEYS = (
    ("toolrapidipw", "Tool Rapid IPW Collision"),
    ("machineaxis", "Machine Axis Limit Violation"),
    ("robotrules", "Robot Rules Applied"),
    ("toolpartcollision", "Tool Part Collision"),
    ("toolipwcollision", "Tool IPW Collision"),
    ("machinecollision", "Machine Collision"),
    ("feedsandspeeds", "Feeds and Speeds"),
    ("hastoolpath", "Has Tool Path"),
    ("suspectpath", "Suspect Path"),
    ("summary", "Summary"),
    ("gouge", "Gouge"),
    ("name", "Name"),
)


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _contains(window: Window, line: "OcrLine", pad: int = 4) -> bool:
    rect = window.rect
    return (rect.x - pad <= line.x <= rect.x + rect.width + pad
            and rect.y - pad <= line.y <= rect.y + rect.height + pad)


def _window_lines(op: "NXOperator", window: Window, *, pad: int = 4) -> list["OcrLine"]:
    return [line for line in op.ocr(full_screen=True)
            if _contains(window, line, pad)]


def _canonical_column(text: str) -> str | None:
    key = _key(text)
    for fragment, name in _HEADER_KEYS:
        if fragment in key:
            return name
    return None


def _column_left(window: Window, index: int) -> int:
    """Left screen x of column ``index`` (0 = Name) at zero scroll."""
    if index == 0:
        return int(window.rect.x) + 9
    return int(window.rect.x) + 9 + NAME_COLUMN_WIDTH + (index - 1) * COLUMN_WIDTH


@dataclass
class ValidityReportCell:
    """One status cell of the report table."""

    row: str
    column: str
    state: str

    @property
    def glyph(self) -> str:
        return {"ok": "\u2713", "fail": "\u2717", "none": "\u2717"}.get(self.state, "")

    def __bool__(self) -> bool:  # pragma: no cover - convenience
        return self.state == "ok"


@dataclass
class ValidityReportRow:
    """One row of the Name column."""

    name: str
    depth: int
    y: int
    height: int
    is_program: bool = False
    is_root: bool = False

    @property
    def center_y(self) -> int:
        return int(self.y + self.height // 2)


@dataclass
class _DialogPart:
    dialog: "ValidityReportWindow"

    @property
    def op(self) -> "NXOperator":
        return self.dialog.op

    @property
    def window(self) -> Window:
        return self.dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()


# --------------------------------------------------------------------- table
class ValidityReportTable(_DialogPart):
    """The Validity Status tree table (Name + status columns)."""

    # ------------------------------------------------------------ geometry
    def _header_band(self, lines: list["OcrLine"] | None = None) -> list["OcrLine"]:
        ls = lines if lines is not None else self.lines()
        top = self.window.rect.y + 52
        bottom = self.window.rect.y + 82
        return sorted((l for l in ls if top <= l.y <= bottom
                       and self.window.rect.x + 4 <= l.x <= self.window.rect.x + self.window.rect.width),
                      key=lambda l: l.x)

    def header_texts(self) -> list[str]:
        """Raw OCR captions of the visible column headers, left to right."""
        return [l.text.strip() for l in self._header_band() if l.text.strip()]

    def columns(self) -> list[str]:
        """Canonical names of the columns currently visible (left to right)."""
        out: list[str] = []
        for line in self._header_band():
            text = line.text.strip()
            if not text:
                continue
            if text in ("\u25b2", "\u25bc"):
                continue
            # OCR sometimes glues two neighbouring captions into one line:
            # "Machine Axis Limi... Has Tool Path".
            parts = re.split(r"\.{2,}\s*", text)
            for part in parts:
                name = _canonical_column(part)
                if name is not None and name not in out:
                    out.append(name)
        return out

    def scroll_offset(self) -> int:
        """Horizontal scroll offset in pixels (0 = Name column fully visible)."""
        ls = self.lines()
        for line in self._header_band(ls):
            name = _canonical_column(line.text)
            if name is None or name == "Name" or self._glued(line.text):
                continue
            idx = VALIDITY_REPORT_COLUMNS.index(name)
            offset = int(_column_left(self.window, idx) + 8 - line.x)
            return offset if offset > 2 else 0
        return 0

    @staticmethod
    def _glued(text: str) -> bool:
        return bool(re.search(r"\.{2,}\s+\S", text))

    def cell_center(self, column: str) -> tuple[int, int] | None:
        """Screen x of the status glyph of ``column`` (None when hidden)."""
        if column not in VALIDITY_REPORT_STATUS_COLUMNS:
            return None
        idx = VALIDITY_REPORT_COLUMNS.index(column)
        left = _column_left(self.window, idx) - self.scroll_offset()
        if left < self.window.rect.x + 2 or left + COLUMN_WIDTH > self.window.rect.x + self.window.rect.width - 4:
            return None
        return (left + 20, 0)

    # --------------------------------------------------------------- rows
    def rows(self, *, lines: list["OcrLine"] | None = None) -> list[ValidityReportRow]:
        """Rows of the Name column (visible while the Name column is in view)."""
        ls = lines if lines is not None else self.lines()
        if "Name" not in self.columns():
            return []
        rect = self.window.rect
        band_left = rect.x + 8
        band_right = rect.x + 8 + NAME_COLUMN_WIDTH
        out: list[ValidityReportRow] = []
        for line in ls:
            if not (band_left <= line.x <= band_right):
                continue
            if not (rect.y + 78 <= line.y <= rect.y + rect.height - 90):
                continue
            text = line.text.strip()
            if not text or text in ("\u25b2", "\u25bc", "-"):
                continue
            if _key(text) in ("name", "valditystatus", "validitystatus"):
                continue
            is_program = _key(text) == "program"
            is_root = _key(text) == "reportroot"
            out.append(ValidityReportRow(
                name=text, depth=0 if is_program or is_root else 1,
                y=int(line.y), height=int(line.height),
                is_program=is_program, is_root=is_root,
            ))
        out.sort(key=lambda r: (r.y, r.name))
        return out

    def names(self) -> list[str]:
        return [r.name for r in self.rows()]

    def row(self, name: str) -> ValidityReportRow | None:
        wanted = _key(name)
        return next((r for r in self.rows() if _key(r.name) == wanted), None)

    # ------------------------------------------------------------- cells
    def _sample(self) -> "object":
        return self.op.screenshot_full()

    def state_of(self, row: ValidityReportRow, column: str,
                 shot: "object | None" = None) -> str | None:
        """Return ``ok`` / ``fail`` / ``none`` for a cell, None if hidden."""
        center = self.cell_center(column)
        if center is None:
            return None
        shot = shot if shot is not None else self._sample()
        sx, sy = center
        ox = getattr(getattr(shot, "rect", None), "x", 0)
        oy = getattr(getattr(shot, "rect", None), "y", 0)
        green = red = dark = 0
        for yy in range(row.y, row.y + max(row.height, 18)):
            for xx in range(sx - 14, sx + 15):
                try:
                    r, g, b = shot.pixel(xx - ox, yy - oy)
                except Exception:
                    continue
                if g > r + 25 and g > b + 25:
                    green += 1
                elif r > g + 40 and r > b + 40:
                    red += 1
                elif r < 120 and g < 120 and b < 120:
                    dark += 1
        if green >= 8:
            return "ok"
        if red >= 8:
            return "fail"
        if dark >= 3:
            return "none"
        return "none"

    def cell(self, row_name: str, column: str) -> ValidityReportCell | None:
        row = self.row(row_name)
        if row is None:
            return None
        state = self.state_of(row, column)
        if state is None:
            return None
        return ValidityReportCell(row=row.name, column=column, state=state)

    def cells(self, row_name: str) -> dict[str, str]:
        """All visible status cells of a row as ``{column: state}``."""
        row = self.row(row_name)
        if row is None:
            return {}
        shot = self._sample()
        out: dict[str, str] = {}
        for column in VALIDITY_REPORT_STATUS_COLUMNS:
            state = self.state_of(row, column, shot)
            if state is not None:
                out[column] = state
        return out

    def snapshot(self) -> list[dict]:
        """All visible rows with their visible cell states."""
        rows = self.rows()
        if not rows:
            return []
        shot = self._sample()
        out = []
        for row in rows:
            states = {}
            for column in VALIDITY_REPORT_STATUS_COLUMNS:
                state = self.state_of(row, column, shot)
                if state is not None:
                    states[column] = state
            out.append({"name": row.name, "depth": row.depth, "states": states})
        return out

    # ------------------------------------------------------------- actions
    def select_row(self, name: str, *, settle: float = 1.0) -> ValidityReportRow | None:
        row = self.row(name)
        if row is None:
            return None
        self.op.click(int(self.window.rect.x + 40), row.center_y)
        self.op.wait(settle)
        return row

    def hover_row(self, name: str, *, settle: float = 1.8) -> "OcrLine | None":
        """Hover the Name cell and return the tooltip line (full name)."""
        row = self.row(name)
        if row is None:
            return None
        self.op.move(int(self.window.rect.x + 40), row.center_y)
        self.op.wait(settle)
        tooltip = next((l for l in self.op.ocr(full_screen=True)
                        if not _contains(self.window, l) and _key(name)[:4] in _key(l.text)
                        and 0 < l.y < 200), None)
        self.op.move(int(self.window.rect.x + 300), 500)
        self.op.wait(0.3)
        return tooltip

    def click_header(self, column: str, *, button: str = "left", settle: float = 1.0) -> bool:
        """Click (sort) or right-click (context menu) a visible column header."""
        line = next((l for l in self._header_band()
                     if _canonical_column(l.text) == column
                     or (column in VALIDITY_REPORT_COLUMNS
                         and _key(column.split()[0]) in _key(l.text))), None)
        if line is None:
            return False
        self.op.click(int(line.x + 14), int(line.y + line.height // 2), button=button)
        self.op.wait(settle)
        return True

    def sort(self, column: str, *, settle: float = 1.0) -> bool:
        return self.click_header(column, settle=settle)

    def sort_indicator(self, column: str) -> str | None:
        """Return ▲/▼ when a sort glyph is drawn next to the column caption."""
        ls = self.lines()
        line = next((l for l in self._header_band(ls)
                     if _canonical_column(l.text) == column), None)
        if line is None:
            return None
        for glyph in ls:
            t = glyph.text.strip()
            if abs(glyph.y - line.y) > 14:
                continue
            if not (0 <= glyph.x - (line.x + line.width) <= 55):
                continue
            if t in ("\u25b2", "\u25b3", "^", "A") or "\u25b2" in t:
                return "\u25b2"
            if t in ("\u25bc", "\u25bd", "v") or "\u25bc" in t:
                return "\u25bc"
        return None

    # ---------------------------------------------------- horizontal scroll
    def _thumb(self, shot: "object") -> tuple[int, int, int] | None:
        """Locate the horizontal scrollbar thumb (y, x0, x1)."""
        rect = self.window.rect
        ox = getattr(getattr(shot, "rect", None), "x", 0)
        oy = getattr(getattr(shot, "rect", None), "y", 0)
        best: tuple[int, int, int] | None = None
        for y in range(rect.y + 280, rect.y + rect.height - 60):
            run_start = None
            run_len = 0
            best_here = None
            for x in range(rect.x + 20, rect.x + rect.width - 20):
                try:
                    r, g, b = shot.pixel(x - ox, y - oy)
                except Exception:
                    break
                is_thumb = abs(r - 133) <= 12 and abs(g - 133) <= 12 and abs(b - 133) <= 12
                if is_thumb:
                    if run_start is None:
                        run_start = x
                    run_len += 1
                else:
                    if run_start is not None and run_len > 20:
                        if best_here is None or run_len > best_here[2] - best_here[1]:
                            best_here = (y, run_start, run_start + run_len - 1)
                    run_start = None
                    run_len = 0
            if best_here is not None and best_here[2] - best_here[1] >= 30:
                if best is None or (best_here[2] - best_here[1]) > (best[2] - best[1]):
                    best = best_here
        return best

    def scroll_to_right(self, *, settle: float = 0.8) -> bool:
        shot = self._sample()
        rect = self.window.rect
        target = int(rect.x + rect.width - 16)
        moved = False
        for _ in range(2):
            thumb = self._thumb(shot)
            if thumb is None:
                return moved
            y, x0, x1 = thumb
            self.op.drag((x0 + x1) // 2, y + 1, target, y + 1, duration=0.8)
            self.op.wait(settle)
            moved = True
            shot = self._sample()
            if "Robot Rules Applied" in self.columns():
                break
        return moved

    def scroll_to_left(self, *, settle: float = 0.8) -> bool:
        shot = self._sample()
        thumb = self._thumb(shot)
        if thumb is None:
            return False
        y, x0, x1 = thumb
        self.op.drag((x0 + x1) // 2, y + 1, self.window.rect.x + 24, y + 1, duration=0.8)
        self.op.wait(settle)
        return True

    def scroll_to_column(self, column: str, *, settle: float = 0.8) -> bool:
        """Bring ``column`` into view by dragging the scrollbar thumb."""
        if column not in VALIDITY_REPORT_COLUMNS:
            return False
        idx = VALIDITY_REPORT_COLUMNS.index(column)
        target = _column_left(self.window, idx) - int(self.window.rect.x) - 6
        shot = self._sample()
        rect = self.window.rect
        for _ in range(4):
            thumb = self._thumb(shot)
            if thumb is None:
                return False
            y, x0, x1 = thumb
            if idx == 0:
                want_x = rect.x + 30
            else:
                want_x = rect.x + 10 + target
            want_x = max(rect.x + 10, min(rect.x + rect.width - 20, want_x))
            if abs((x0 + x1) // 2 - want_x) <= 8:
                return True
            self.op.drag((x0 + x1) // 2, y + 1, want_x, y + 1, duration=0.6)
            self.op.wait(settle)
            shot = self._sample()
        return True

    # -------------------------------------------------------- context menu
    def open_header_menu(self, column: str = "Name", *, settle: float = 1.0) -> bool:
        self.scroll_to_left()
        return self.click_header(column, button="right", settle=settle)

    def context_items(self) -> list[str]:
        """Canonical items of the open header context menu."""
        rect = self.window.rect
        items: list[str] = []
        for line in self.op.ocr(full_screen=True):
            if not (rect.x - 40 <= line.x <= rect.x + rect.width + 40):
                continue
            if not (rect.y + 55 <= line.y <= rect.y + 280):
                continue
            k = _key(line.text)
            if "configurecolumns" in k:
                items.append("Configure Columns...")
            elif "clearfilters" in k:
                items.append("Clear Filters")
            elif k.startswith("filter") and "validity" not in k:
                items.append("Filter...")
            elif k.startswith("find") and "validity" not in k:
                items.append("Find...")
            elif k == "freeze":
                items.append("Freeze")
        seen: list[str] = []
        for item in items:
            if item not in seen:
                seen.append(item)
        return seen

    def _menu_click(self, label: str, *, settle: float = 1.2) -> bool:
        rect = self.window.rect
        wanted = _key(label)
        for line in self.op.ocr(full_screen=True):
            if not (rect.x - 40 <= line.x <= rect.x + rect.width + 40):
                continue
            if not (rect.y + 55 <= line.y <= rect.y + 280):
                continue
            k = _key(line.text)
            if wanted == "filter...":
                ok = k.startswith("filter") and "clear" not in k and "validity" not in k
            elif wanted == "find...":
                ok = k.startswith("find") and "validity" not in k
            elif wanted == "freeze":
                ok = k == "freeze"
            else:
                ok = wanted in k
            if ok:
                self.op.click(*line.center)
                self.op.wait(settle)
                return True
        return False

    def freeze(self, column: str = "Name") -> bool:
        """Freeze the columns left of ``column`` via the header context menu."""
        self.open_header_menu(column)
        if "Freeze" not in self.context_items():
            return False
        self._menu_click("Freeze", settle=1.0)
        return True

    def clear_filters(self) -> bool:
        """Context menu -> Clear Filters (only offered while a filter is active)."""
        self.open_header_menu("Name")
        if "Clear Filters" not in self.context_items():
            self.op.click(int(self.window.rect.x + 400), int(self.window.rect.y + 8))
            self.op.wait(0.5)
            return False
        self._menu_click("Clear Filters", settle=1.2)
        return True

    def open_configure_columns(self, *, timeout: float = 6.0) -> "ValidityReportConfigureColumns | None":
        self.open_header_menu("Name")
        if "Configure Columns..." not in self.context_items():
            return None
        self._menu_click("Configure Columns...", settle=0.8)
        w = _wait_window(CONFIGURE_TITLE, timeout)
        return ValidityReportConfigureColumns(self.dialog, w) if w is not None else None

    def open_filter(self, *, timeout: float = 6.0) -> "ValidityReportFilter | None":
        self.open_header_menu("Name")
        if "Filter..." not in self.context_items():
            return None
        self._menu_click("Filter...", settle=0.8)
        w = _wait_window(FILTER_TITLE, timeout)
        return ValidityReportFilter(self.dialog, w) if w is not None else None

    def open_find(self, *, timeout: float = 6.0) -> "ValidityReportFind | None":
        self.open_header_menu("Name")
        if "Find..." not in self.context_items():
            return None
        self._menu_click("Find...", settle=0.8)
        w = _wait_window(FIND_TITLE, timeout)
        return ValidityReportFind(self.dialog, w) if w is not None else None


def _wait_window(title: str, timeout: float = 6.0) -> Window | None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        w = next((x for x in windows() if x.process == "ugraf.exe" and x.title.strip() == title), None)
        if w is not None:
            return w
        time.sleep(0.25)
    return None


# --------------------------------------------------------------------- group
class ValidityReportGroup(_DialogPart):
    """Collapsible ``Validity Status`` group."""

    def title_line(self) -> "OcrLine | None":
        rect = self.window.rect
        return next((l for l in self.lines()
                     if "validitystatus" in _key(l.text)
                     and rect.y + 20 <= l.y <= rect.y + 55), None)

    def is_expanded(self) -> bool:
        return len(self.dialog.table.rows()) > 0 or bool(self.dialog.table.columns())

    def click(self, *, settle: float = 1.0) -> None:
        line = self.title_line()
        if line is not None:
            self.op.click(int(line.x + 8), int(line.y + line.height // 2))
            self.op.wait(settle)

    def toggle(self, *, settle: float = 1.0) -> None:
        self.click(settle=settle)


# ---------------------------------------------------------------------- gear
class ValidityReportGear(_DialogPart):
    """Title-bar gear menu, Help and Close icons, footer triangle and Close."""

    def open_menu(self, *, settle: float = 1.0) -> list[str]:
        rect = self.window.rect
        self.op.click(int(rect.x + 12), int(rect.y + 7))
        self.op.wait(settle)
        return self.items()

    def items(self) -> list[str]:
        """Visible gear-menu items in observed order."""
        rect = self.window.rect
        texts = []
        for line in self.op.ocr(full_screen=True):
            if rect.x - 30 <= line.x <= rect.x + 340 and rect.y + 10 <= line.y <= rect.y + 280:
                texts.append(_key(line.text))
        out: list[str] = []
        if any("dialogoptions" in t for t in texts):
            out.append("Dialog Options")
        if any("less" in t and "report" in t for t in texts):
            out.append("Less")
        if any("more" in t and "report" in t for t in texts):
            out.append("More")
        if any("showcollapsedgroups" in t for t in texts):
            out.append("Show Collapsed Groups")
        if any("hidecollapsedgroups" in t for t in texts):
            out.append("Hide Collapsed Groups")
        if any(t == "savefavorite" for t in texts):
            out.append("Save Favorite")
        if any("savefavoriteas" in t for t in texts):
            out.append("Save Favorite As...")
        if any("collapsedialog" in t for t in texts):
            out.append("Collapse Dialog")
        if any(t in ("help", "f1") or "help" in t for t in texts):
            out.append("Help")
        return out

    def click_item(self, label: str, *, settle: float = 1.0) -> bool:
        rect = self.window.rect
        wanted = _key(label)
        for line in self.op.ocr(full_screen=True):
            if not (rect.x - 30 <= line.x <= rect.x + 360 and rect.y + 10 <= line.y <= rect.y + 280):
                continue
            k = _key(line.text)
            if wanted in k or (wanted == "dialogoptions" and "dialogoptions" in k):
                self.op.click(*line.center)
                self.op.wait(settle)
                return True
        return False

    def close_menu(self) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + 420), int(rect.y + 8))
        self.op.wait(0.5)

    def help_click(self, *, settle: float = 1.2) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + rect.width - 34), int(rect.y + 8))
        self.op.wait(settle)

    def close_icon(self, *, settle: float = 1.0) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + rect.width - 14), int(rect.y + 8))
        self.op.wait(settle)

    def triangle_click(self, *, settle: float = 1.0) -> None:
        """Click the footer triangle (Less / More dialog options)."""
        rect = self.window.rect
        self.op.click(int(rect.x + rect.width // 2 + 5), int(rect.y + rect.height - 52))
        self.op.wait(settle)

    def close_button(self, *, settle: float = 1.0) -> None:
        line = next((l for l in self.op.ocr(full_screen=True)
                     if _key(l.text) == "close"
                     and self.window.rect.y + self.window.rect.height - 70 <= l.y <= self.window.rect.y + self.window.rect.height - 5
                     and self.window.rect.x < l.x < self.window.rect.x + self.window.rect.width), None)
        if line is not None:
            self.op.click(*line.center)
        else:
            rect = self.window.rect
            self.op.click(int(rect.x + rect.width - 70), int(rect.y + rect.height - 24))
        self.op.wait(settle)


# ------------------------------------------------------------ configure cols
class ValidityReportConfigureColumns(_DialogPart):
    """``Configure Columns: Validity Report`` dialog."""

    def __init__(self, dialog: "ValidityReportWindow", window: Window) -> None:
        super().__init__(dialog)
        self._own = window

    @property
    def window(self) -> Window:  # type: ignore[override]
        return self._own

    def lines(self) -> list["OcrLine"]:
        self.dialog.refresh()
        return _window_lines(self.op, self._own)

    # ------------------------------------------------------------- lists
    def _list_lines(self, left: int, right: int) -> list["OcrLine"]:
        rect = self._own.rect
        out = [l for l in self.lines()
               if rect.x + left <= l.x <= rect.x + right
               and rect.y + 80 <= l.y <= rect.y + rect.height - 195]
        out.sort(key=lambda l: (l.y, l.x))
        return out

    def checked_columns(self) -> list[str]:
        """Columns in the right-hand *Column Configuration* list."""
        out: list[str] = []
        for line in self._list_lines(216, 420):
            name = _canonical_column(line.text) or (
                line.text.strip() if _key(line.text) in [_key(c) for c in VALIDITY_REPORT_COLUMNS] else None)
            if name is not None and name not in out:
                out.append(name)
        return out

    def candidate_columns(self) -> list[str]:
        """Columns in the left-hand *Candidate Columns* list (not shown)."""
        out: list[str] = []
        for line in self._list_lines(8, 210):
            name = _canonical_column(line.text)
            if name is not None and name not in out:
                out.append(name)
        return out

    def _item_line(self, column: str) -> "OcrLine | None":
        wanted = _key(column)
        for line in self._list_lines(216, 420):
            if _key(line.text) == wanted or wanted in _key(line.text):
                return line
        return None

    def _checkbox_center(self, line: "OcrLine") -> tuple[int, int]:
        return (int(self._own.rect.x + 229), int(line.y + line.height // 2))

    def is_checked(self, column: str) -> bool:
        """True when the tick box interior shows the dark check mark."""
        line = self._item_line(column)
        if line is None:
            return False
        cx, cy = self._checkbox_center(line)
        shot = self.op.screenshot_full()
        ox = getattr(getattr(shot, "rect", None), "x", 0)
        oy = getattr(getattr(shot, "rect", None), "y", 0)
        # The 14x14 box sits at about (rect.x+222..235); its interior
        # (rect.x+226..236) holds the tick, the caption starts ~rect.x+236.
        dark = 0
        for yy in range(cy - 5, cy + 6):
            for xx in range(int(cx - 3), int(cx + 7)):
                r, g, b = shot.pixel(xx - ox, yy - oy)
                if r < 130 and g < 130 and b < 130:
                    dark += 1
        return dark >= 6

    def set_checked(self, column: str, checked: bool = True, *, settle: float = 0.8) -> bool:
        if self._item_line(column) is None:
            return False
        if self.is_checked(column) == checked:
            return True
        cx, cy = self._checkbox_center(self._item_line(column))
        self.op.click(cx, cy)
        self.op.wait(settle)
        return self.is_checked(column) == checked

    def toggle(self, column: str, *, settle: float = 0.8) -> bool:
        line = self._item_line(column)
        if line is None:
            return False
        cx, cy = self._checkbox_center(line)
        self.op.click(cx, cy)
        self.op.wait(settle)
        return True

    def _row_buttons(self) -> tuple[int, int, int, int]:
        """(x, y_up, y_down, y_remove) of the three buttons right of the list."""
        rect = self._own.rect
        lines = self._list_lines(216, 420)
        top = int(lines[0].y) if lines else rect.y + 105
        x = int(rect.x + 435)
        return (x, top - 6, top + 21, top + 48)

    def move_up(self, column: str, *, settle: float = 0.8) -> bool:
        line = self._item_line(column)
        if line is None:
            return False
        self.op.click(int(line.x - 10), int(line.y + line.height // 2))
        self.op.wait(0.3)
        x, y_up, _, _ = self._row_buttons()
        self.op.click(x, y_up)
        self.op.wait(settle)
        return True

    def move_down(self, column: str, *, settle: float = 0.8) -> bool:
        line = self._item_line(column)
        if line is None:
            return False
        self.op.click(int(line.x - 10), int(line.y + line.height // 2))
        self.op.wait(0.3)
        x, _, y_down, _ = self._row_buttons()
        self.op.click(x, y_down)
        self.op.wait(settle)
        return True

    def remove(self, column: str, *, settle: float = 0.8) -> bool:
        line = self._item_line(column)
        if line is None:
            return False
        self.op.click(int(line.x - 10), int(line.y + line.height // 2))
        self.op.wait(0.3)
        x, _, _, y_remove = self._row_buttons()
        self.op.click(x, y_remove)
        self.op.wait(settle)
        return True

    # -------------------------------------------------------- layouts
    def layouts(self) -> list[str]:
        rect = self._own.rect
        names: list[str] = []
        for line in self.lines():
            if not (rect.y + 320 <= line.y <= rect.y + 395):
                continue
            key = _key(line.text)
            if "validityreportlayout" in key and "summary" not in key and "Validity Report Layout" not in names:
                names.append("Validity Report Layout")
            if "validityreportsummarylayout" in key or ("summary" in key and "validityreport" in key):
                if "Validity Report Summary Layout" not in names:
                    names.append("Validity Report Summary Layout")
        return names

    def activate_layout(self, name: str, *, settle: float = 1.5) -> bool:
        """Double-click a saved configuration row (it becomes the ✓ layout)."""
        rect = self._own.rect
        wanted = _key(name)
        for line in self.lines():
            if not (rect.y + 320 <= line.y <= rect.y + 395):
                continue
            k = _key(line.text)
            if wanted in k or (wanted[:22] in k and len(k) >= 12):
                self.op.double_click(int(line.x + 40), int(line.y + line.height // 2))
                self.op.wait(settle)
                return True
        return False

    def alerts_text(self) -> str:
        texts = []
        for w in windows():
            if w.process == "ugraf.exe" and w.title.strip() in ("Alert Dialog", "Alerts"):
                for line in self.op.ocr(full_screen=True):
                    if _contains(w, line, 8):
                        texts.append(line.text.strip())
        return " ".join(t for t in texts if t)

    def dismiss_alerts(self) -> None:
        for w in windows():
            if w.process == "ugraf.exe" and w.title.strip() in ("Alert Dialog", "Alerts"):
                self.op.click(int(w.rect.x + w.rect.width - 6), int(w.rect.y + 6))
                self.op.wait(0.5)
                return

    # ------------------------------------------------------------- footer
    def _footer(self, label: str, *, settle: float = 1.2) -> bool:
        rect = self._own.rect
        line = next((l for l in self.lines()
                     if _key(l.text) == _key(label)
                     and rect.y + rect.height - 60 <= l.y <= rect.y + rect.height - 5), None)
        if line is None:
            return False
        self.op.click(*line.center)
        self.op.wait(settle)
        return True

    def apply(self) -> bool:
        return self._footer("Apply")

    def ok(self) -> bool:
        return self._footer("OK", settle=1.5)

    def cancel(self) -> bool:
        return self._footer("Cancel", settle=1.2)


# -------------------------------------------------------------------- filter
class ValidityReportFilter(_DialogPart):
    """``Filter: Validity Report`` dialog (filters on the Name column)."""

    def __init__(self, dialog: "ValidityReportWindow", window: Window) -> None:
        super().__init__(dialog)
        self._own = window

    @property
    def window(self) -> Window:  # type: ignore[override]
        return self._own

    def lines(self) -> list["OcrLine"]:
        return _window_lines(self.op, self._own)

    def _button(self, label: str) -> "OcrLine | None":
        rect = self._own.rect
        return next((l for l in self.lines()
                     if _key(l.text) == _key(label)
                     and rect.y + rect.height - 50 <= l.y <= rect.y + rect.height - 5), None)

    def _operator_line(self) -> "OcrLine | None":
        return next((l for l in self.lines() if _key(l.text) in
                     [_key(x) for x in VALIDITY_REPORT_FILTER_OPERATORS]), None)

    def operator(self) -> str | None:
        line = self._operator_line()
        if line is None:
            return None
        return next((x for x in VALIDITY_REPORT_FILTER_OPERATORS
                     if _key(x) == _key(line.text)), None)

    def value(self) -> str:
        rect = self._own.rect
        line = self._operator_line()
        if line is None:
            return ""
        parts = [l.text.strip() for l in self.lines()
                 if abs(l.y - line.y) <= 8 and l.x > line.x + line.width + 10
                 and l.text.strip() not in ("\u25bc", "\u25b2", "\u25be", "\u25b4")]
        return " ".join(parts)

    def open_operator_list(self) -> list[str]:
        line = self._operator_line()
        if line is None:
            return []
        self.op.click(int(line.x + 118), int(line.y + line.height // 2))
        self.op.wait(0.8)
        rect = self._own.rect
        found: list[str] = []
        for l in self.op.ocr(full_screen=True):
            if rect.x <= l.x <= rect.x + 300 and rect.y + 60 <= l.y <= rect.y + 260:
                name = next((x for x in VALIDITY_REPORT_FILTER_OPERATORS if _key(x) == _key(l.text)), None)
                if name is not None and name not in found:
                    found.append(name)
        return found

    def operators(self) -> list[str]:
        """All operator choices: opens the drop-down, reads it, closes it."""
        found = self.open_operator_list()
        self.op.chord("esc")
        self.op.wait(0.4)
        return [x for x in VALIDITY_REPORT_FILTER_OPERATORS if x in found] or list(found)

    def set_operator(self, operator: str, *, settle: float = 0.8) -> bool:
        line = self._operator_line()
        if line is None:
            return False
        self.op.click(int(line.x + 118), int(line.y + line.height // 2))
        self.op.wait(0.8)
        rect = self._own.rect
        for l in self.op.ocr(full_screen=True):
            if rect.x <= l.x <= rect.x + 300 and rect.y + 60 <= l.y <= rect.y + 260:
                if _key(l.text) == _key(operator):
                    self.op.click(*l.center)
                    self.op.wait(settle)
                    return True
        self.op.chord("esc")
        self.op.wait(0.4)
        return False

    def _value_center(self) -> tuple[int, int]:
        line = self._operator_line()
        y = int(line.y + line.height // 2) if line is not None else int(self._own.rect.y + 68)
        x = int(self._own.rect.x + 190)
        return (x, y)

    def set_value(self, text: str, *, settle: float = 0.8) -> None:
        cx, cy = self._value_center()
        self.op.click(cx, cy)
        self.op.wait(0.3)
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
        self.op.chord("delete")
        self.op.wait(0.15)
        if text:
            self.op.type_text(text)
        self.op.wait(settle)

    def match_case_checked(self) -> bool:
        line = next((l for l in self.lines() if _key(l.text) == "matchcase"), None)
        if line is None:
            return False
        shot = self.op.screenshot_full()
        ox = getattr(getattr(shot, "rect", None), "x", 0)
        oy = getattr(getattr(shot, "rect", None), "y", 0)
        cx = int(line.x - 16)
        cy = int(line.y + line.height // 2)
        dark = 0
        for yy in range(cy - 7, cy + 8):
            for xx in range(cx - 7, cx + 8):
                r, g, b = shot.pixel(xx - ox, yy - oy)
                if r < 120 and g < 120 and b < 120:
                    dark += 1
        return dark >= 6

    def set_match_case(self, enabled: bool = True, *, settle: float = 0.7) -> bool:
        line = next((l for l in self.lines() if _key(l.text) == "matchcase"), None)
        if line is None:
            return False
        if self.match_case_checked() != enabled:
            self.op.click(int(line.x - 16), int(line.y + line.height // 2))
            self.op.wait(settle)
        return self.match_case_checked() == enabled

    def apply(self, *, settle: float = 1.2) -> bool:
        line = self._button("Apply")
        if line is None:
            return False
        self.op.click(*line.center)
        self.op.wait(settle)
        return True

    def ok(self, *, settle: float = 1.4) -> bool:
        line = self._button("OK")
        if line is None:
            return False
        self.op.click(*line.center)
        self.op.wait(settle)
        return True

    def cancel(self, *, settle: float = 1.0) -> bool:
        line = self._button("Cancel")
        if line is None:
            return False
        self.op.click(*line.center)
        self.op.wait(settle)
        return True


# ---------------------------------------------------------------------- find
class ValidityReportFind(_DialogPart):
    """``Find: Validity Report`` dialog (live search in the Name column)."""

    def __init__(self, dialog: "ValidityReportWindow", window: Window) -> None:
        super().__init__(dialog)
        self._own = window

    @property
    def window(self) -> Window:  # type: ignore[override]
        return self._own

    def lines(self) -> list["OcrLine"]:
        return _window_lines(self.op, self._own)

    def set_value(self, text: str, *, settle: float = 0.8) -> None:
        line = next((l for l in self.lines() if _key(l.text) in
                     [_key(x) for x in VALIDITY_REPORT_FILTER_OPERATORS]), None)
        y = int(line.y + line.height // 2) if line is not None else int(self._own.rect.y + 68)
        self.op.click(int(self._own.rect.x + 190), y)
        self.op.wait(0.3)
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
        self.op.chord("delete")
        self.op.wait(0.15)
        self.op.type_text(text)
        self.op.wait(settle)

    def search(self, text: str, *, settle: float = 1.2) -> None:
        self.set_value(text)
        self.op.chord("enter")
        self.op.wait(settle)

    def counter(self) -> str:
        """Return the ``n of m`` match counter text."""
        line = next((l for l in self.lines() if re.search(r"\d+\s*of\s*\d+", l.text)), None)
        return line.text.strip() if line is not None else ""

    def next_match(self, *, settle: float = 0.8) -> None:
        line = next((l for l in self.lines() if re.search(r"\d+\s*of\s*\d+", l.text)), None)
        if line is not None:
            self.op.click(int(line.x - 70), int(line.y + 10))
            self.op.wait(settle)

    def previous_match(self, *, settle: float = 0.8) -> None:
        line = next((l for l in self.lines() if re.search(r"\d+\s*of\s*\d+", l.text)), None)
        if line is not None:
            self.op.click(int(line.x - 96), int(line.y + 10))
            self.op.wait(settle)

    def highlight_all(self) -> bool:
        line = next((l for l in self.lines() if "highlightall" in _key(l.text)), None)
        if line is None:
            return False
        shot = self.op.screenshot_full()
        ox = getattr(getattr(shot, "rect", None), "x", 0)
        oy = getattr(getattr(shot, "rect", None), "y", 0)
        cx = int(line.x - 14)
        cy = int(line.y + line.height // 2)
        dark = 0
        for yy in range(cy - 7, cy + 8):
            for xx in range(cx - 7, cx + 8):
                r, g, b = shot.pixel(xx - ox, yy - oy)
                if r < 120 and g < 120 and b < 120:
                    dark += 1
        return dark >= 6

    def toggle_highlight_all(self, enabled: bool | None = None, *, settle: float = 0.7) -> bool:
        line = next((l for l in self.lines() if "highlightall" in _key(l.text)), None)
        if line is None:
            return False
        if enabled is None or self.highlight_all() != enabled:
            self.op.click(int(line.x - 14), int(line.y + line.height // 2))
            self.op.wait(settle)
        return self.highlight_all()

    def collapse_group(self, *, settle: float = 0.8) -> None:
        line = next((l for l in self.lines() if _key(l.text) == "findname"), None)
        if line is not None:
            self.op.click(int(line.x + 10), int(line.y + line.height // 2))
            self.op.wait(settle)

    def close(self, *, settle: float = 1.0) -> bool:
        line = next((l for l in self.lines()
                     if _key(l.text) == "close"
                     and self._own.rect.y + self._own.rect.height - 50 <= l.y), None)
        if line is None:
            return False
        self.op.click(*line.center)
        self.op.wait(settle)
        return True


# -------------------------------------------------------------------- window
class ValidityReportWindow:
    """The NX 2606 CAM **Operation Validity Report** window."""

    TITLE = VALIDITY_REPORT_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.table = ValidityReportTable(self)
        self.group = ValidityReportGroup(self)
        self.gear = ValidityReportGear(self)

    # --------------------------------------------------------------- discovery
    @classmethod
    def _find(cls) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                     and w.rect.width >= 300), None)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "ValidityReportWindow":
        """Return the window, opening it from Manufacturing Home -> Actions.

        ``row`` optionally clicks the operation row first (e.g. the
        FACE_MILL_MIDPASS row (190, 335) in the Operation Navigator); without a
        selected operation the report only lists ``Report Root``.
        """
        window = cls._find()
        if window is not None:
            return cls(op, window)
        op.focus()
        if row is not None:
            op.click(int(row[0]), int(row[1]))
            op.wait(1.2)
        deadline = time.time() + timeout
        while time.time() < deadline:
            window = cls._find()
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
                            if "validityreport" in _key(line.text)
                            and 700 <= line.x <= 900 and 55 <= line.y <= 150), None)
            if caption is None:
                if home is not None:
                    op.click(int(home.x + 30), int(home.y + 10))
                else:
                    op.click(88, 44)
                op.wait(1.0)
            else:
                # the Actions caption; icon sits above the caption
                icon_y = caption.y - 20 if caption.y >= 84 else caption.y + 8
                op.click(int(caption.x + 10), int(icon_y))
                clicked_at = time.time()
                while time.time() - clicked_at < 8.0:
                    window = cls._find()
                    if window is not None:
                        return cls(op, window)
                    op.wait(0.4)
            op.wait(0.6)
        raise LookupError(
            "Operation Validity Report did not open; be in the Manufacturing "
            "application with an operation navigator visible")

    def refresh(self) -> None:
        found = next((w for w in windows() if w.handle == self.window.handle), None)
        if found is None:
            found = self._find()
        if found is not None:
            self.window = found

    def is_open(self) -> bool:
        return self._find() is not None

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return _window_lines(self.op, self.window)

    # ------------------------------------------------------------- geometry
    def move_to(self, x: int, y: int | None = None, *, settle: float = 0.8) -> None:
        """Drag the title bar so the window's left edge goes to ``x``."""
        rect = self.window.rect
        ty = int(rect.y + 10) if y is None else int(y + 10)
        self.op.drag(int(rect.x + 300), ty, int(x + 300), ty, duration=0.8)
        self.op.wait(settle)
        self.refresh()

    def bring_into_view(self, *, settle: float = 0.8) -> None:
        """Move the window left when its right part is off-screen."""
        rect = self.window.rect
        screen_w = 1832
        if rect.x + rect.width > screen_w:
            self.move_to(screen_w - rect.width - 24, settle=settle)

    # -------------------------------------------------------------- helpers
    def alerts_text(self) -> str:
        texts = []
        for w in windows():
            if w.process == "ugraf.exe" and w.title.strip() in ("Alert Dialog", "Alerts"):
                for line in self.op.ocr(full_screen=True):
                    if _contains(w, line, 8):
                        texts.append(line.text.strip())
        return " ".join(t for t in texts if t)

    def dismiss_alerts(self) -> None:
        for w in windows():
            if w.process == "ugraf.exe" and w.title.strip() in ("Alert Dialog", "Alerts"):
                self.op.click(int(w.rect.x + w.rect.width - 6), int(w.rect.y + 6))
                self.op.wait(0.5)
                return

    def close(self, *, settle: float = 1.0) -> None:
        self.gear.close_button(settle=settle)


def open_validity_report(op: "NXOperator", *, row: tuple[int, int] | None = None,
                         timeout: float = 45.0) -> ValidityReportWindow:
    return ValidityReportWindow.open(op, row=row, timeout=timeout)
