"""Objects for the NX 2606 assembly **Clearance Analysis / Clearance Browser**
(interference check) user interface.

Entry point is the NX 2606 *Perform Analysis* command (Analysis > Assembly
Clearance > Perform Analysis, also found through Ctrl+Space search).  It opens
the docked **Clearance Set** dialog together with the floating **Clearance
Browser** window.  The Clearance Set defines *what* is compared
(``Clearance Between`` Bodies or Components, one or two collections, exception
pairs, clearance zones, interference geometry / calculation settings); the
Clearance Browser lists the interferences and offers per-pair and per-set
actions (study, reanalyze, solid check, create interference geometry,
penetration depth, ignore, resolved / irrelevant / pending, reports, batch,
exports, ...).

Real UI usage::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_clearance_set()             # Perform Analysis -> Clearance Set
    dlg.set_name("SET1")
    dlg.set_clearance_between("Components")   # or "Bodies"
    dlg.set_collections("One")                # or "Two"
    dlg.set_collection_one("All Objects")
    dlg.set_default_clearance_zone(0)
    dlg.footer.ok()                            # runs the analysis (Perform Analysis on OK)
    browser = op.open_clearance_browser()      # Clearance Browser window
    rows = browser.rows()                      # [{"selected": ..., "interfering": ..., "type": ...}]
    browser.select_row(0)                      # highlights the left component
    browser.study(0)                           # Study Interference (isolate + zoom)
    info = browser.summary()                   # "Information" window with the run summary
    info.text(); info.close()
    browser.save_report_to(r"C:\\tmp\\report.txt")
    browser.perform_analysis()                 # root context menu > Perform Analysis
    browser.set_status(0, "Resolved")          # Set Resolved / Irrelevant / Pending / Undetermined
    browser.ignore(0)                          # moves the pair to Exclusions

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.
Observed surface on NX 2606 (1832x1026, English UI):

* **Clearance Set** dialog (docked at the right edge, 322 px wide, grows to
  420 px when Settings > Interference Geometry is expanded):
  ``Clearance Set Name``; ``Clearance Between`` = Components / Bodies;
  ``Collections`` = One / Two; ``Collection One`` / ``Collection Two`` =
  All Objects / All Visible Objects / Selected Objects / All But Selected
  Objects; ``Exceptions`` (Exclude Pairs Within Selected Subassemblies,
  Select Unit Subassemblies, Exclude Pairs Within Same Subassembly,
  Specify Pair To = Exclude / Include, Select Objects, Text, Add New Pairs,
  List); ``Clearance Zones`` (Default Clearance Zone, Specify Zone = Between
  Pairs / Around Objects, Name, Distance, Select Objects, Add New Clearance
  Zone, List, Report Effective Zones Between Pairs, Report Zones Around
  Objects); ``Settings`` (Interference Geometry: Save Interference Geometry,
  Layer, Interference Color; Calculate Using = Lightweight / Exact if
  Loaded / Exact; Calculate Penetration Depth; Perform Analysis on OK);
  OK / Apply / Cancel.
* **Clearance Browser** (608x539 floating window at 174,150): columns
  Selected Component / Interfering Component / Type; tree ``Clearance Set:
  <name>`` (Version) with ``Interferences`` rows ``New (Hard)``, then
  ``Exclusions``, ``Collection One`` [``Collection Two``], ``Unit
  Subassemblies``, ``Additional Pairs to Check``.
* **Row context menu**: Study Interference, Redraw Selected Node, Reanalyze,
  Do Solid Check, Create Interference Geometry, Calculate Penetration Depth,
  Ignore, Hide Left, Wireframe Left, Flip Shading, Set Undetermined, Set
  Resolved, Set Irrelevant, Set Pending.
* **Root (Clearance Set) context menu**: Perform Analysis, Edit Clearance
  Set, Clearance Set > New... / Copy... / Delete..., Summary, Report,
  Save Report..., Save Clearance Bookmark..., Study Clearance Violations...,
  Redraw Studied Nodes, Reset All Nodes, Store Component Visibility, Restore
  Component Visibility, Batch..., Export to Browser, Export to Spreadsheet,
  Clear Results.
* **Excluded pair context menu**: Study, Redraw, Reanalyze, Mark Up-To-Date,
  Hide Left, Wireframe Left, Flip Shading, Delete.
"""
from __future__ import annotations

import re
import time
import unicodedata
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _count_of,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "CLEARANCE_SET_TITLE",
    "CLEARANCE_BROWSER_TITLE",
    "CLEARANCE_STUDY_TITLE",
    "CLEARANCE_BATCH_TITLE",
    "CLEARANCE_INFO_TITLE",
    "CLEARANCE_REPORT_DIALOG_TITLE",
    "CLEARANCE_BOOKMARK_DIALOG_TITLE",
    "CLEARANCE_BETWEEN",
    "CLEARANCE_COLLECTIONS",
    "CLEARANCE_COLLECTION_SCOPES",
    "CLEARANCE_PAIR_TO",
    "CLEARANCE_ZONE_TYPES",
    "CLEARANCE_CALCULATE_USING",
    "CLEARANCE_BROWSER_COLUMNS",
    "CLEARANCE_BROWSER_GROUPS",
    "CLEARANCE_ROW_MENU",
    "CLEARANCE_ROOT_MENU",
    "CLEARANCE_SET_SUBMENU",
    "CLEARANCE_EXCLUSION_MENU",
    "CLEARANCE_STATUSES",
    "ClearanceMenu",
    "parse_browser_rows",
    "parse_limits",
    "ClearanceFold",
    "ClearanceSelection",
    "ClearanceChoice",
    "ClearanceText",
    "ClearanceCheck",
    "ClearanceFooter",
    "ClearanceSetDialog",
    "ClearanceBrowser",
    "StudyClearanceViolationsDialog",
    "BatchClearanceAnalysisDialog",
    "ClearanceInformation",
    "open_clearance_set",
    "open_clearance_browser",
]

CLEARANCE_SET_TITLE = "Clearance Set"
CLEARANCE_BROWSER_TITLE = "Clearance Browser"
CLEARANCE_STUDY_TITLE = "Study Clearance Violations"
CLEARANCE_BATCH_TITLE = "Batch Clearance Analysis"
CLEARANCE_INFO_TITLE = "Information"
CLEARANCE_REPORT_DIALOG_TITLE = "Report File"
CLEARANCE_BOOKMARK_DIALOG_TITLE = "Save Bookmark"
CLEARANCE_SPREADSHEET_TITLE = "Spreadsheet"
CLEARANCE_ALERT_TITLE = "Alert Dialog"

#: ``Clearance Between`` dropdown, in NX 2606 order.
CLEARANCE_BETWEEN = ("Bodies", "Components")
#: ``Collections`` dropdown.
CLEARANCE_COLLECTIONS = ("One", "Two")
#: ``Collection One`` / ``Collection Two`` dropdown.
CLEARANCE_COLLECTION_SCOPES = (
    "All Objects",
    "All Visible Objects",
    "Selected Objects",
    "All But Selected Objects",
)
#: ``Specify Pair To`` dropdown in the Exceptions group.
CLEARANCE_PAIR_TO = ("Exclude", "Include")
#: ``Specify Zone`` dropdown in the Clearance Zones group.
CLEARANCE_ZONE_TYPES = ("Between Pairs", "Around Objects")
#: ``Calculate Using`` dropdown in the Settings group.
CLEARANCE_CALCULATE_USING = ("Lightweight", "Exact if Loaded", "Exact")

#: Column headers of the Clearance Browser result list.
CLEARANCE_BROWSER_COLUMNS = ("Selected Component", "Interfering Component", "Type")

#: Tree groups of the Clearance Browser (below the Clearance Set root row).
CLEARANCE_BROWSER_GROUPS = (
    "Interferences",
    "Exclusions",
    "Collection One",
    "Collection Two",
    "Unit Subassemblies",
    "Additional Pairs to Check",
)

#: Context menu of an interference row, in NX 2606 order.
CLEARANCE_ROW_MENU = (
    "Study Interference",
    "Redraw Selected Node",
    "Reanalyze",
    "Do Solid Check",
    "Create Interference Geometry",
    "Calculate Penetration Depth",
    "Ignore",
    "Hide Left",
    "Wireframe Left",
    "Flip Shading",
    "Set Undetermined",
    "Set Resolved",
    "Set Irrelevant",
    "Set Pending",
)

#: Context menu of the Clearance Set root row, in NX 2606 order.
CLEARANCE_ROOT_MENU = (
    "Perform Analysis",
    "Edit Clearance Set",
    "Clearance Set",
    "Summary",
    "Report",
    "Save Report...",
    "Save Clearance Bookmark...",
    "Study Clearance Violations...",
    "Redraw Studied Nodes",
    "Reset All Nodes",
    "Store Component Visibility",
    "Restore Component Visibility",
    "Batch...",
    "Export to Browser",
    "Export to Spreadsheet",
    "Clear Results",
)

#: Submenu behind root > Clearance Set.
CLEARANCE_SET_SUBMENU = ("New...", "Copy...", "Delete...")

#: Context menu of an excluded pair row.
CLEARANCE_EXCLUSION_MENU = (
    "Study",
    "Redraw",
    "Reanalyze",
    "Mark Up-To-Date",
    "Hide Left",
    "Wireframe Left",
    "Flip Shading",
    "Delete",
)

#: Status values accepted by :meth:`ClearanceBrowser.set_status`.
CLEARANCE_STATUSES = ("Resolved", "Irrelevant", "Pending", "Undetermined")

#: Collapsible group children used to detect an expanded group.
_FOLD_CHILDREN = {
    "Exceptions": (
        "Exclude Pairs Within Selected Subassemblies",
        "Select Unit Subassemblies",
        "Exclude Pairs Within Same Subassembly",
        "Specify Pair To",
        "Select Objects",
        "Text",
        "Add New Pairs",
        "List",
    ),
    "Clearance Zones": (
        "Default Clearance Zone",
        "Specify Zone",
        "Name",
        "Distance",
        "Select Objects",
        "Add New Clearance Zone",
        "List",
        "Report Effective Zones Between Pairs",
        "Report Zones Around Objects",
    ),
    "Settings": (
        "Interference Geometry",
        "Calculate Using",
        "Calculate Penetration Depth",
        "Perform Analysis on OK",
        "Save Interference Geometry",
    ),
    "Interference Geometry": (
        "Save Interference Geometry",
        "Layer",
        "Interference Color",
    ),
}

_UiLine = "OcrLine"


# --------------------------------------------------------------------------- #
# pure helpers (unit-testable without NX)
# --------------------------------------------------------------------------- #
def _ugraf_window(title: str) -> Window | None:
    """The largest visible ugraf window with exactly ``title``."""
    matches = [window for window in windows()
               if window.process == "ugraf.exe" and window.title.strip() == title]
    if not matches:
        return None
    return max(matches, key=lambda item: item.rect.width * item.rect.height)


def _wait_window(title: str, timeout: float = 10.0) -> Window | None:
    deadline = time.time() + max(0.0, timeout)
    while True:
        found = _ugraf_window(title)
        if found is not None:
            return found
        if time.time() >= deadline:
            return None
        time.sleep(0.25)


def _busy(op: "NXOperator", timeout: float = 120.0) -> None:
    """Wait until the NX ``Work in Progress`` progress window is gone."""
    start = time.time()
    deadline = start + timeout
    seen = False
    while time.time() < deadline:
        active = any(window.process == "ugraf.exe"
                     and ("Work in Progress" in window.title
                          or "Progress" in window.title)
                     for window in windows())
        if active:
            seen = True
        elif seen or time.time() - start > 2.0:
            break
        time.sleep(0.4)
    op.wait(0.6)


def _rows_between(lines: Sequence[_UiLine], y0: float, y1: float,
                  x0: float = -1e9, x1: float = 1e9) -> list[list[_UiLine]]:
    """Group OCR lines whose ``y`` lies in ``(y0, y1)`` into visual rows."""
    picked = sorted(
        (line for line in lines
         if y0 < line.y < y1 and x0 <= line.x <= x1 and line.text.strip()),
        key=lambda item: (item.y, item.x),
    )
    rows: list[list[_UiLine]] = []
    starts: list[float] = []
    for line in picked:
        # Cluster by distance from the FIRST line of the row: OCR y jitter
        # inside one row must not chain two adjacent 18-px rows together.
        if rows and line.y - starts[-1] <= 10:
            rows[-1].append(line)
        else:
            rows.append([line])
            starts.append(line.y)
    for row in rows:
        row.sort(key=lambda item: item.x)
    return rows


def _fold(text: str) -> str:
    """ASCII-fold OCR accents (``Interferències`` -> ``Interferences``)."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return folded or text


def _cell_key(text: str) -> str:
    return _label_key(_fold(text))


def _group_line(lines: Sequence[_UiLine], name: str) -> _UiLine | None:
    """The tree group label line (``Interferences`` ...), if visible."""
    wanted = _cell_key(name)
    for line in sorted(lines, key=lambda item: (item.y, item.x)):
        key = _cell_key(line.text)
        if key == wanted or key.endswith(wanted) and len(key) <= len(wanted) + 2:
            return line
    return None


def parse_browser_rows(lines: Sequence[_UiLine]) -> dict:
    """Parse the Clearance Browser tree from its OCR lines.

    Returns ``{"interferences": [...], "exclusions": [...], "groups": {...}}``
    where every interference row is ``{"selected": str, "interfering": str,
    "type": str, "x": int, "y": int}`` and every exclusion row is
    ``{"selected": str, "interfering": str, "x": int, "y": int}``.
    """
    group_names = list(CLEARANCE_BROWSER_GROUPS)
    found: dict[str, _UiLine] = {}
    for line in sorted(lines, key=lambda item: (item.y, item.x)):
        key = _cell_key(line.text)
        for name in group_names:
            if name in found:
                continue
            wanted = _cell_key(name)
            if (key == wanted or key.endswith(wanted)
                    or (wanted == "interferences" and key.startswith("interfer")
                        and len(key) <= len(wanted) + 6)):
                found[name] = line
                break
    ordered = sorted(found.items(), key=lambda item: item[1].y)
    result: dict = {"interferences": [], "exclusions": [], "groups": {}}
    for index, (name, line) in enumerate(ordered):
        result["groups"][name] = {"y": int(line.y), "x": int(line.x)}
        next_y = ordered[index + 1][1].y if index + 1 < len(ordered) else line.y + 400
        rows = _rows_between(lines, line.y + 8, next_y - 2)
        # A component cell carries its instance number in parentheses
        # (``nx_ac_base (25)``); icon glyphs such as ``ry`` / ``☐`` are not
        # cells and are ignored.
        # Re-cluster the component cells on their own y so that two adjacent
        # rows whose OCR boxes overlap vertically are still split apart.
        cell_lines = [item for row in rows for item in row
                      if re.search(r"\(\d+\)", item.text)]
        cell_lines.sort(key=lambda item: (item.y, item.x))
        clusters: list[list[_UiLine]] = []
        starts: list[float] = []
        for item in cell_lines:
            if clusters and item.y - starts[-1] <= 9:
                clusters[-1].append(item)
            else:
                clusters.append([item])
                starts.append(item.y)
        for cluster in clusters:
            if len(cluster) < 2:
                continue
            selected, interfering = cluster[0], cluster[1]
            others = [item for row in rows for item in row
                      if item.x > interfering.x + 30
                      and abs(item.y - selected.y) <= 16
                      and item.text.strip()
                      and not re.search(r"\(\d+\)", item.text)]
            others.sort(key=lambda item: item.x)
            kind = others[-1].text.strip() if others else ""
            if name == "Interferences":
                result["interferences"].append({
                    "selected": selected.text.strip(),
                    "interfering": interfering.text.strip(),
                    "type": kind,
                    "x": int(selected.x),
                    "y": int(selected.y),
                })
            elif name == "Exclusions":
                result["exclusions"].append({
                    "selected": selected.text.strip(),
                    "interfering": interfering.text.strip(),
                    "x": int(selected.x),
                    "y": int(selected.y),
                })
    return result


def parse_limits(text: str) -> tuple[float, float] | None:
    """Parse ``Clearance Zone Limits (0.0 - 0.0 mm)`` into (low, high)."""
    match = re.search(r"\(\s*(-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)", text)
    if not match:
        return None
    return float(match.group(1)), float(match.group(2))


def _menu_match(want: str, seen: str) -> int:
    """Rank a menu item: 3 exact, 2 prefix, 1 substring, 0 no match."""
    wanted = _menu_key(want).lower()
    key = _menu_key(seen).lower()
    if not wanted or not key:
        return 0
    if key == wanted:
        return 3
    if key.startswith(wanted) or wanted.startswith(key):
        return 2 if min(len(key), len(wanted)) >= 6 else 0
    if wanted in key or key in wanted:
        return 1 if len(wanted) >= 6 else 0
    return 0


class _ClearanceDialog:
    """Shared OCR / window plumbing of the Clearance dialogs."""

    TITLE = ""

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self._reveal_enabled = True
        if window is None:
            found = _ugraf_window(self.TITLE)
            if found is None:
                raise LookupError(self.TITLE + " dialog is not open")
            window = found
        self.window = window

    # ------------------------------------------------------------------ OCR
    def refresh(self) -> None:
        found = _ugraf_window(self.TITLE)
        if found is None:
            raise LookupError(self.TITLE + " dialog is not open")
        self.window = found

    def exists(self) -> bool:
        return _ugraf_window(self.TITLE) is not None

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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False, reveal: bool = True,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if (len(matches) <= index and reveal and self._reveal_enabled
                and self._reveal(wanted)):
            source = self.read_lines()
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError(self.TITLE + " label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def _reveal(self, wanted: str) -> bool:
        """Wheel-scroll the dialog panel until a label becomes visible."""
        rect = self.window.rect
        at = (rect.x + 120, rect.y + min(240, rect.height - 60))
        for delta, steps in ((-5, 5), (5, 8), (-5, 8)):
            for _ in range(steps):
                try:
                    lines = self.read_lines()
                except LookupError:
                    return False
                if any(wanted in _label_key(line.text) for line in lines):
                    return True
                self.op.scroll(delta, at=at)
                self.op.wait(0.22)
        return False


# --------------------------------------------------------------------------- #
# popup menu
# --------------------------------------------------------------------------- #
class ClearanceMenu:
    """A popup menu (context menu or submenu) of the Clearance Browser."""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def lines(self):
        return sorted(self.op.ocr(window=self.window),
                      key=lambda item: (item.y, item.x))

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self.lines() if line.text.strip()]

    def line(self, text: str, *, exact: bool = False, index: int = 0):
        ranked: list = []
        for attempt in range(3):
            ranked = []
            for line in self.lines():
                rank = _menu_match(text, line.text)
                if rank:
                    ranked.append((rank, line))
            if ranked:
                break
            self.op.wait(0.35 + 0.2 * attempt)
        if not ranked:
            raise LookupError("Clearance menu item %r not found; visible: %s"
                              % (text, ", ".join(self.items)[:300]))
        ranked.sort(key=lambda pair: (-pair[0], pair[1].y))
        if len(ranked) <= index:
            raise LookupError("Clearance menu item %r not found" % text)
        return ranked[index][1]

    def choose(self, text: str, *, exact: bool = False, index: int = 0,
               settle: float = 0.8) -> None:
        line = self.line(text, exact=exact, index=index)
        self.op.click(*line.center)
        self.op.wait(settle)

    def close(self) -> None:
        try:
            self.op.chord("esc")
            self.op.wait(0.35)
        except Exception:
            pass

    def __enter__(self) -> "ClearanceMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


# --------------------------------------------------------------------------- #
# Clearance Set dialog parts
# --------------------------------------------------------------------------- #
class ClearanceFold(TrimFold):
    """A collapsible group of the Clearance Set dialog."""

    def __init__(self, dialog: _ClearanceDialog, label: str,
                 occurrence: int = 0) -> None:
        super().__init__(dialog, label, occurrence)  # type: ignore[arg-type]
        self._CHILD_LABELS = _FOLD_CHILDREN.get(label, ())

    def header(self, *, lines=None):
        wanted = _label_key(self.label)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source if _label_key(line.text) == wanted]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence and lines is None:
            reveal = getattr(self.dialog, "_reveal", None)
            if callable(reveal) and reveal(wanted):
                source = self.lines()
                matches = [line for line in source
                           if _label_key(line.text) == wanted]
                matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Clearance Set group %r not found" % self.label)
        return matches[self.occurrence]

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self._CHILD_LABELS}
        if keys:
            return any(item.y > header.y and item.y <= header.y + 140
                       and _label_key(item.text) in keys
                       and abs(item.x - header.x) < 130
                       for item in lines)
        # ``List`` sub-groups: any indented non-group line right below it.
        known = {_label_key(name) for name in _FOLD_CHILDREN}
        for children in _FOLD_CHILDREN.values():
            known.update(_label_key(child) for child in children)
        known.update(_label_key(name) for name in (
            "List", "OK", "Apply", "Cancel", "Exceptions", "Clearance Zones"))
        for item in lines:
            if not (header.y + 12 < item.y <= header.y + 90):
                continue
            key_label = _label_key(item.text)
            if key_label in known or not key_label:
                continue
            if item.x > header.x + 8 and item.x < header.x + 260:
                return True
        return False


class ClearanceSelection(TrimSelection):
    """A ``Select Objects (n)`` / ``Select Unit Subassemblies (n)`` row.

    Several groups may show a row with the same label; ``occurrence`` picks
    the n-th from the top.
    """

    def __init__(self, dialog: _ClearanceDialog, label: str,
                 prefix: str | None = None, occurrence: int = 0) -> None:
        super().__init__(dialog, label, prefix)  # type: ignore[arg-type]
        self.occurrence = occurrence

    def rows(self, *, lines=None) -> list:
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source if wanted in _label_key(line.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    def row(self, *, lines=None):
        matches = self.rows(lines=lines)
        if len(matches) <= self.occurrence:
            raise LookupError("Clearance Set row %r not found" % self.label)
        return matches[self.occurrence]


class ClearanceChoice(TrimChoice):
    """A Clearance dialog dropdown; clicking the value field opens the list.

    The dialog grows/shrinks and gains a scroll bar, so the right edge of the
    combo box is not a fixed distance from the window edge.  NX opens the
    list when the value text itself is clicked, which is used here.
    """

    def _open_dropdown(self, label: str, *, occurrence: int = 0,
                       contains: bool = False, y_span: int = 320,
                       x_frac: float = 0.40) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        value = self._value_line(line, lines=lines)
        if value is not None:
            point = (int(value.center[0]), int(value.center[1]))
        else:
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
            raise LookupError("Clearance menu for %r did not open" % label)
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> None:
        """Choose an item; falls back to keyboard navigation when OCR misses
        a popup row (RapidOCR occasionally drops a row of the owner-drawn
        combo list)."""
        if not self.values:
            super().set_mode(mode)
            return
        index = next((i for i, value in enumerate(self.values)
                      if value.lower() == str(mode).strip().lower()), None)
        if index is None:
            raise ValueError("unknown %s value: %r (expected %s)"
                             % (self.label, mode, ", ".join(self.values)))
        menu = self.open_menu()
        try:
            menu._line(mode, exact=True, index=0)
        except LookupError:
            self.op.chord("home")
            self.op.wait(0.15)
            for _ in range(index):
                self.op.chord("down")
                self.op.wait(0.12)
            self.op.chord("enter")
            self.op.wait(0.5)
            self.op.move(900, 950)
            self.op.wait(0.2)
        else:
            menu.choose(mode)


class ClearanceText(TrimValue):
    """An editable text row (Clearance Set Name, Name, Text)."""

    def __init__(self, dialog: _ClearanceDialog, label: str, *,
                 occurrence: int = 0, contains: bool = False,
                 below: bool = False) -> None:
        super().__init__(dialog, label, occurrence=occurrence, contains=contains)  # type: ignore[arg-type]
        self.below = below

    def _text_value(self, line, lines):
        if self.below:
            candidates = [other for other in lines
                          if line.y + 8 < other.y <= line.y + 42
                          and other.x >= line.x - 70 and other.text.strip()]
            candidates.sort(key=lambda item: (item.y, item.x))
            return candidates[0] if candidates else None
        return self._value_line(line, lines=lines)

    def value(self) -> str | None:  # type: ignore[override]
        lines = self.lines()
        line = self.line(lines=lines)
        value = self._text_value(line, lines)
        return value.text.strip() if value is not None else None

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:  # type: ignore[override]
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._text_value(line, lines)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 190)
            y = self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)


class ClearanceCheck(TrimCheck):
    """A check box of the Clearance Set dialog.

    NX 2606 draws a checked box as a teal tick (RGB around 0/112/144); the
    light-blue box border is not a tick.  OCR usually reports a leading ``]``
    for a checked row, in which case no pixel sampling is needed.
    """

    def _checkbox_checked(self, line) -> bool:
        if any(ch in line.text for ch in "☑✓√●]"):
            return True
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        rect = self.window.rect
        x0 = max(rect.x + 4, int(line.x) - 28)
        x1 = min(rect.x + rect.width - 1, int(line.x) + 2)
        y0 = max(rect.y, int(line.y) + 1)
        y1 = min(rect.y + rect.height - 1, int(line.y + line.height) - 1)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 70 and 85 <= g <= 145 and 115 <= b <= 180:
                    hits += 1
        return hits >= 4


class ClearanceFooter(TrimFooter):
    """OK / Apply / Cancel of the Clearance Set dialog."""

    def ok(self, *, timeout: float = 120.0) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 15.0
        while time.time() < deadline and _ugraf_window(CLEARANCE_SET_TITLE) is not None:
            time.sleep(0.25)
        _busy(self.op, timeout=timeout)

    def apply(self, *, settle: float = 1.2) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        _busy(self.op, timeout=60.0)

    def cancel(self, *, settle: float = 1.0) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class ClearanceSetDialog(_ClearanceDialog):
    """The whole NX 2606 Clearance Set dialog and its group objects."""

    TITLE = CLEARANCE_SET_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        # Clearance Set Properties
        self.clearance_between = ClearanceChoice(
            self, "Clearance Between", CLEARANCE_BETWEEN)
        # Objects to Analyze
        self.collections = ClearanceChoice(
            self, "Collections", CLEARANCE_COLLECTIONS)
        self.collection_one = ClearanceChoice(
            self, "Collection One", CLEARANCE_COLLECTION_SCOPES)
        self.collection_two = ClearanceChoice(
            self, "Collection Two", CLEARANCE_COLLECTION_SCOPES)
        # Exceptions
        self.exceptions = ClearanceFold(self, "Exceptions")
        self.exclude_within_subassemblies = ClearanceCheck(
            self, "Exclude Pairs Within Selected Subassemblies")
        self.unit_subassemblies = ClearanceSelection(
            self, "Select Unit Subassemblies", "SelectUnitSubassemblies", 0)
        self.exclude_within_same_subassembly = ClearanceCheck(
            self, "Exclude Pairs Within Same Subassembly")
        self.pair_to = ClearanceChoice(
            self, "Specify Pair To", CLEARANCE_PAIR_TO)
        self.pair_objects = ClearanceSelection(
            self, "Select Objects", "SelectObjects", 0)
        self.pair_text = ClearanceText(self, "Text")
        self.add_new_pairs = TrimRowButton(self, "Add New Pairs")  # type: ignore[arg-type]
        self.exceptions_list = ClearanceFold(self, "List", 0)
        # Clearance Zones
        self.zones = ClearanceFold(self, "Clearance Zones")
        self.default_clearance_zone = TrimValue(
            self, "Default Clearance Zone")
        self.zone_type = ClearanceChoice(
            self, "Specify Zone", CLEARANCE_ZONE_TYPES)
        self.zone_name = ClearanceText(self, "Name")
        self.zone_distance = TrimValue(self, "Distance")
        self.zone_objects = ClearanceSelection(
            self, "Select Objects", "SelectObjects", 1)
        self.add_zone = TrimRowButton(self, "Add New Clearance Zone")  # type: ignore[arg-type]
        self.zones_list = ClearanceFold(self, "List", 1)
        self.report_effective_zones = TrimRowButton(
            self, "Report Effective Zones Between Pairs")  # type: ignore[arg-type]
        self.report_zone_objects = TrimRowButton(
            self, "Report Zones Around Objects")  # type: ignore[arg-type]
        # Settings
        self.settings = ClearanceFold(self, "Settings")
        self.interference_geometry = ClearanceFold(
            self, "Interference Geometry")
        self.save_interference_geometry = ClearanceCheck(
            self, "Save Interference Geometry")
        self.layer = TrimValue(self, "Layer")
        self.calculate_using = ClearanceChoice(
            self, "Calculate Using", CLEARANCE_CALCULATE_USING)
        self.penetration_depth = ClearanceCheck(
            self, "Calculate Penetration Depth", contains=True)
        self.analysis_on_ok = ClearanceCheck(self, "Perform Analysis on OK")
        self.footer = ClearanceFooter(self)  # type: ignore[arg-type]

    # ---------------------------------------------------------------- open
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0) -> "ClearanceSetDialog":
        """Return the open Clearance Set dialog, opening Perform Analysis if needed."""
        existing = _ugraf_window(cls.TITLE)
        if existing is None and _ugraf_window(CLEARANCE_BROWSER_TITLE) is not None:
            # The Clearance Browser is already open with a tree: Perform
            # Analysis would only raise the browser, so edit the set from its
            # root menu.  An empty browser belongs to a cancelled Perform
            # Analysis command; close it and run the command again.
            browser = ClearanceBrowser(op, _ugraf_window(CLEARANCE_BROWSER_TITLE))
            if browser.has_tree():
                try:
                    return browser.edit_clearance_set(timeout=timeout)
                except Exception:
                    existing = _ugraf_window(cls.TITLE)
            if existing is None:
                browser.close()
        if existing is None:
            op.focus()
            op.wait(0.3)
            try:
                results = op.search("Perform Analysis")
            except Exception:
                results = []
            match = next((item for item in results
                          if _menu_key(item.name).lower() == "performanalysis"), None)
            if match is not None:
                op.click_search_result(match)
            else:
                op.invoke_search_command("Perform Analysis")
            existing = _wait_window(cls.TITLE, timeout=timeout)
            if existing is None:
                raise RuntimeError("Clearance Set dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    @classmethod
    def open_new(cls, op: "NXOperator", *, timeout: float = 12.0) -> "ClearanceSetDialog":
        """Open the dialog through the ``New Clearance Set`` command."""
        existing = _ugraf_window(cls.TITLE)
        if existing is None and _ugraf_window(CLEARANCE_BROWSER_TITLE) is not None:
            browser = ClearanceBrowser(op, _ugraf_window(CLEARANCE_BROWSER_TITLE))
            try:
                return browser.new_clearance_set()
            except Exception:
                existing = _ugraf_window(cls.TITLE)
        if existing is None:
            op.focus()
            op.wait(0.3)
            results = op.search("New Clearance Set")
            match = next((item for item in results
                          if _menu_key(item.name).lower() == "newclearanceset"), None)
            if match is not None:
                op.click_search_result(match)
            else:
                op.invoke_search_command("New Clearance Set")
            existing = _wait_window(cls.TITLE, timeout=timeout)
            if existing is None:
                raise RuntimeError("Clearance Set dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    # ------------------------------------------------------------ fields
    def name(self) -> str | None:
        lines = self.read_lines()
        line = self.find("Clearance Set Name", lines=lines)
        candidates = sorted(
            (other for other in lines
             if other is not line and abs(other.y - line.y) <= 10
             and other.x > line.x + 40 and other.text.strip()),
            key=lambda item: item.x)
        values = []
        for item in candidates:
            values.append(item.text.strip())
        return values[0] if values else None

    def set_name(self, text: str) -> None:
        lines = self.read_lines()
        line = self.find("Clearance Set Name", lines=lines)
        candidates = sorted(
            (other for other in lines
             if other is not line and abs(other.y - line.y) <= 10
             and other.x > line.x + 40 and other.text.strip()),
            key=lambda item: item.x)
        if candidates:
            x, y = int(candidates[0].center[0]), int(candidates[0].center[1])
        else:
            x, y = int(line.x + 190), int(line.y + 8)
        self.window.focus()
        ClearanceText._set_text_row(self.op, x, y, text, settle=0.35)

    # ------------------------------------------------------ group helpers
    def _resize(self) -> None:
        self.op.wait(0.25)
        try:
            self.refresh()
        except LookupError:
            pass

    def collapse_all(self) -> None:
        # Deepest group first: Interference Geometry lives inside Settings,
        # so it has to be collapsed while Settings is still expanded.
        for fold in (self.interference_geometry, self.settings,
                     self.interference_geometry, self.exceptions,
                     self.zones):
            try:
                if fold.expanded():
                    fold.click()
                    self._resize()
            except LookupError:
                pass

    def expand_main(self) -> None:
        """Expand Exceptions, Clearance Zones and Settings (IG collapsed)."""
        self.collapse_all()
        for fold in (self.exceptions, self.zones, self.settings):
            fold.expand()
            self._resize()

    def expand_interference_geometry(self) -> None:
        """Expand Settings > Interference Geometry with the other groups
        collapsed so the whole Settings block is visible on screen."""
        self.collapse_all()
        self.settings.expand()
        self._resize()
        self.interference_geometry.expand()
        self._resize()

    # ------------------------------------------------------ availability
    def collection_two_available(self) -> bool:
        try:
            self.collection_two.value()
            return True
        except LookupError:
            return False

    def zones_visible(self) -> bool:
        try:
            self.default_clearance_zone.line()
            return True
        except LookupError:
            return False

    # ------------------------------------------------------------ state
    def read_state(self) -> dict:
        state: dict = {}
        try:
            self.find("Clearance Set Name")
        except LookupError:
            pass
        self._reveal_enabled = False
        try:
            return self._read_state()
        finally:
            self._reveal_enabled = True

    def _read_state(self) -> dict:
        state: dict = {}
        for key, part in (
            ("clearance_between", self.clearance_between),
            ("collections", self.collections),
            ("collection_one", self.collection_one),
            ("pair_to", self.pair_to),
            ("zone_type", self.zone_type),
            ("calculate_using", self.calculate_using),
        ):
            try:
                state[key] = part.mode()
            except LookupError:
                state[key] = None
        try:
            state["collection_two"] = (
                self.collection_two.mode() if self.collection_two_available() else None)
        except LookupError:
            state["collection_two"] = None
        for key, part in (
            ("default_clearance_zone", self.default_clearance_zone),
            ("zone_distance", self.zone_distance),
            ("layer", self.layer),
        ):
            try:
                state[key] = part.value()
            except LookupError:
                state[key] = None
        for key, part in (
            ("exclude_within_subassemblies", self.exclude_within_subassemblies),
            ("exclude_within_same_subassembly", self.exclude_within_same_subassembly),
            ("save_interference_geometry", self.save_interference_geometry),
            ("penetration_depth", self.penetration_depth),
            ("analysis_on_ok", self.analysis_on_ok),
        ):
            try:
                state[key] = part.checked()
            except LookupError:
                state[key] = None
        try:
            state["name"] = self.name()
        except LookupError:
            state["name"] = None
        return state


# --------------------------------------------------------------------------- #
# Study Clearance Violations dialog
# --------------------------------------------------------------------------- #
class StudyClearanceViolationsDialog(_ClearanceDialog):
    """The docked ``Study Clearance Violations`` dialog (Clearance Zones)."""

    TITLE = CLEARANCE_STUDY_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.display_type = ClearanceChoice(self, "Display Type", None)
        self.lower_limit = TrimValue(self, "Lower Limit")
        self.upper_limit = TrimValue(self, "Upper Limit")
        self.lock_range = TrimCheck(self, "Lock upper and Lower Limit Range")
        self.footer = TrimFooter(self)  # type: ignore[arg-type]

    def limits(self) -> tuple[float, float] | None:
        for line in self.read_lines():
            if "clearancezonelimits" in _label_key(line.text):
                parsed = parse_limits(line.text)
                if parsed is not None:
                    return parsed
        return None

    def display_types(self) -> list[str]:
        menu = self.display_type.open_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def alerts(self) -> str:
        window = _ugraf_window(CLEARANCE_ALERT_TITLE)
        if window is None:
            return ""
        return " ".join(line.text for line in self.op.ocr(window=window))


# --------------------------------------------------------------------------- #
# Batch Clearance Analysis dialog
# --------------------------------------------------------------------------- #
class BatchClearanceAnalysisDialog(_ClearanceDialog):
    """The docked ``Batch Clearance Analysis`` dialog."""

    TITLE = CLEARANCE_BATCH_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.assembly_file = ClearanceText(self, "Specify Assembly Part File", below=True)
        self.report_file = ClearanceText(self, "Specify Output Report File", below=True)
        self.script_file = ClearanceText(self, "Specify Script File", below=True)
        self.export_script_button = TrimRowButton(self, "Export Script File")  # type: ignore[arg-type]
        self.run_now_button = TrimRowButton(self, "Run Batch Analysis Now")  # type: ignore[arg-type]
        self.settings = ClearanceFold(self, "Settings")
        self.send_mail = TrimCheck(self, "Send Mail When Complete")
        self.divide_zones = TrimCheck(self, "Divide Assembly into Zones")
        self.footer = TrimFooter(self)  # type: ignore[arg-type]

    def values(self) -> dict:
        result: dict = {}
        for key, part in (("assembly_file", self.assembly_file),
                          ("report_file", self.report_file),
                          ("script_file", self.script_file)):
            try:
                result[key] = part.value()
            except LookupError:
                result[key] = None
        for key, part in (("send_mail", self.send_mail),
                          ("divide_zones", self.divide_zones)):
            try:
                result[key] = part.checked()
            except LookupError:
                result[key] = None
        return result


# --------------------------------------------------------------------------- #
# Information window (Summary / Report)
# --------------------------------------------------------------------------- #
class ClearanceInformation:
    """The ``Information`` window of Clearance Browser > Summary / Report."""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def lines(self):
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return "\n".join(line.text for line in self.lines())

    def close(self) -> None:
        try:
            self.window.focus()
            self.op.wait(0.3)
            self.op.chord("alt+f4")
            self.op.wait(0.9)
        except Exception:
            pass


# --------------------------------------------------------------------------- #
# Clearance Browser
# --------------------------------------------------------------------------- #
class ClearanceBrowser:
    """The floating NX 2606 ``Clearance Browser`` window and its actions."""

    TITLE = CLEARANCE_BROWSER_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        if window is None:
            found = _ugraf_window(self.TITLE)
            if found is None:
                raise LookupError("Clearance Browser window is not open")
            window = found
        self.window = window

    # ---------------------------------------------------------------- open
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0) -> "ClearanceBrowser":
        existing = _ugraf_window(cls.TITLE)
        if existing is None:
            op.focus()
            op.wait(0.3)
            try:
                results = op.search("Clearance Browser")
            except Exception:
                results = []
            match = next((item for item in results
                          if _menu_key(item.name).lower() == "clearancebrowser"), None)
            if match is not None:
                op.click_search_result(match)
            else:
                op.invoke_search_command("Clearance Browser")
            existing = _wait_window(cls.TITLE, timeout=timeout)
            if existing is None:
                raise RuntimeError("Clearance Browser window did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    # ------------------------------------------------------------ plumbing
    def refresh(self) -> None:
        found = _ugraf_window(self.TITLE)
        if found is None:
            raise LookupError("Clearance Browser window is not open")
        self.window = found

    def exists(self) -> bool:
        return _ugraf_window(self.TITLE) is not None

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def lines(self):
        self.refresh()
        # The browser is owner-drawn translucent while inactive; activate it
        # first so the OCR reads its own pixels, not the window behind it.
        try:
            self.window.focus()
        except Exception:
            pass
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def status_text(self) -> str:
        """Status bar text of the main NX window (analysis progress/result)."""
        try:
            lines = self.op.ocr(region=(0, 962, 1832, 44))
        except Exception:
            return ""
        return " ".join(line.text for line in lines)

    def has_tree(self) -> bool:
        """Whether the Clearance Set root row is shown (analysis results loaded)."""
        try:
            self._root_line()
            return True
        except LookupError:
            return False

    def close(self) -> None:
        """Close the floating Clearance Browser window (title-bar X)."""
        self.refresh()
        try:
            self.window.focus()
            self.op.wait(0.2)
        except Exception:
            pass
        rect = self.window.rect
        self.op.click(rect.x + rect.width - 17, rect.y + 14)
        self.op.wait(0.9)

    # --------------------------------------------------------------- rows
    def _parsed(self) -> dict:
        return parse_browser_rows(self.lines())

    def rows(self) -> list[dict]:
        return self._parsed()["interferences"]

    def interferences(self) -> list[dict]:
        return self.rows()

    def exclusions(self) -> list[dict]:
        return self._parsed()["exclusions"]

    def _row_line(self, index: int):
        rows = self.rows()
        if index < 0:
            index += len(rows)
        if index < 0 or index >= len(rows):
            raise IndexError("Clearance Browser interference row %d out of range (%d rows)"
                             % (index, len(rows)))
        row = rows[index]
        matches = [line for line in self.lines()
                   if abs(line.y - row["y"]) <= 5 and line.x <= row["x"] + 4
                   and line.text.strip()]
        if not matches:
            raise LookupError("Clearance Browser row line not found")
        return min(matches, key=lambda item: item.x)

    def _root_line(self):
        for attempt in range(4):
            for line in self.lines():
                if "clearanceset" in _cell_key(line.text):
                    return line
            self.op.wait(0.3 + 0.2 * attempt)
        raise LookupError("Clearance Set root row not found in Clearance Browser")

    def _group_line(self, name: str):
        line = _group_line(self.lines(), name)
        if line is None:
            raise LookupError("Clearance Browser group %r not found" % name)
        return line

    def select_row(self, index: int, *, settle: float = 1.0) -> dict:
        line = self._row_line(index)
        self.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return self.rows()[index if index >= 0 else index + len(self.rows())]

    def toggle_row_check(self, index: int, *, settle: float = 0.7) -> None:
        line = self._row_line(index)
        self.focus()
        self.op.click(int(line.x - 45), int(line.y + max(4, line.height // 2)))
        self.op.wait(settle)

    def expand_group(self, name: str) -> None:
        line = self._group_line(name)
        self.focus()
        # Already expanded when a component row sits right below the header.
        for other in self.lines():
            if 4 < other.y - line.y <= 24 and re.search(r"\(\d+\)", other.text):
                return
        self.op.click(int(self.window.rect.x + 20), int(line.y + max(4, line.height // 2)))
        self.op.wait(0.8)

    # -------------------------------------------------------------- menus
    def _context(self, x: int, y: int, *, settle: float = 1.0) -> ClearanceMenu:
        self.focus()
        # Select first: a right-click on a freshly focused owner-drawn tree
        # only activates the window and would not open the context menu.
        self.op.click(x, y)
        self.op.wait(0.35)
        self.op.click(x, y, button="right")
        deadline = time.time() + 4.0
        while time.time() < deadline:
            popup = next((window for window in windows()
                          if "CONTEXT_MENU" in window.title), None)
            if popup is not None:
                return ClearanceMenu(self.op, popup)
            self.op.wait(0.25)
        raise RuntimeError("Clearance Browser context menu did not open")

    def root_menu(self) -> ClearanceMenu:
        line = self._root_line()
        return self._context(int(line.center[0]), int(line.center[1]))

    def row_menu(self, index: int) -> ClearanceMenu:
        line = self._row_line(index)
        return self._context(int(line.center[0]), int(line.center[1]))

    def exclusion_menu(self, index: int) -> ClearanceMenu:
        rows = self.exclusions()
        if index < 0:
            index += len(rows)
        if index < 0 or index >= len(rows):
            raise IndexError("excluded pair %d out of range" % index)
        row = rows[index]
        return self._context(int(row["x"] + 30), int(row["y"] + 8))

    # ------------------------------------------------------ root actions
    def _root_action(self, label: str, *, settle: float = 0.9) -> None:
        menu = self.root_menu()
        try:
            menu.choose(label, settle=settle)
        finally:
            pass

    def perform_analysis(self, *, timeout: float = 120.0) -> None:
        self._root_action("Perform Analysis")
        _busy(self.op, timeout=timeout)

    def edit_clearance_set(self, *, timeout: float = 10.0) -> ClearanceSetDialog:
        self._root_action("Edit Clearance Set", settle=0.8)
        window = _wait_window(CLEARANCE_SET_TITLE, timeout=timeout)
        if window is None:
            raise RuntimeError("Clearance Set dialog did not appear")
        window.focus()
        self.op.wait(0.5)
        return ClearanceSetDialog(self.op, window)

    def clearance_set_menu(self) -> ClearanceMenu:
        """Root menu > Clearance Set submenu (New... / Copy... / Delete...)."""
        existing = next((window for window in windows()
                         if "CONTEXT_MENU" in window.title), None)
        menu = ClearanceMenu(self.op, existing) if existing is not None else self.root_menu()
        before = {window.handle for window in windows()}
        item = menu.line("Clearance Set")
        self.op.click(*item.center)
        self.op.wait(0.9)
        deadline = time.time() + 3.0
        while time.time() < deadline:
            for window in windows():
                if (window.handle not in before and window.process == "ugraf.exe"
                        and window.rect.width < 220 and window.rect.height < 140):
                    return ClearanceMenu(self.op, window)
            self.op.wait(0.25)
        raise RuntimeError("Clearance Set submenu did not open")

    def new_clearance_set(self) -> ClearanceSetDialog:
        menu = self.clearance_set_menu()
        menu.choose("New...", settle=0.8)
        window = _wait_window(CLEARANCE_SET_TITLE, timeout=8.0)
        if window is None:
            raise RuntimeError("Clearance Set dialog did not appear")
        window.focus()
        self.op.wait(0.4)
        return ClearanceSetDialog(self.op, window)

    def copy_clearance_set(self) -> ClearanceSetDialog:
        menu = self.clearance_set_menu()
        menu.choose("Copy...", settle=0.8)
        window = _wait_window(CLEARANCE_SET_TITLE, timeout=8.0)
        if window is None:
            raise RuntimeError("Clearance Set dialog did not appear")
        window.focus()
        self.op.wait(0.4)
        return ClearanceSetDialog(self.op, window)

    def delete_clearance_set(self, *, settle: float = 0.9) -> None:
        menu = self.clearance_set_menu()
        menu.choose("Delete...", settle=settle)
        _busy(self.op, timeout=30.0)

    def _information(self, label: str, timeout: float = 8.0) -> ClearanceInformation:
        self._root_action(label, settle=1.0)
        window = _wait_window(CLEARANCE_INFO_TITLE, timeout=timeout)
        if window is None:
            raise RuntimeError("Information window did not appear")
        window.focus()
        self.op.wait(0.5)
        return ClearanceInformation(self.op, window)

    def summary(self) -> ClearanceInformation:
        return self._information("Summary")

    def report(self) -> ClearanceInformation:
        return self._information("Report")

    def save_report_dialog(self, *, timeout: float = 8.0) -> Window:
        self._root_action("Save Report...", settle=0.8)
        window = _wait_window(CLEARANCE_REPORT_DIALOG_TITLE, timeout=timeout)
        if window is None:
            raise RuntimeError("Report File dialog did not appear")
        return window

    def save_report_to(self, path: str, *, timeout: float = 8.0) -> Window:
        window = self.save_report_dialog(timeout=timeout)
        window.focus()
        self.op.wait(0.5)
        self.op.type_text(str(path))
        self.op.wait(0.3)
        self.op.chord("enter")
        self.op.wait(1.6)
        return window

    def save_bookmark_dialog(self, *, timeout: float = 8.0) -> Window:
        self._root_action("Save Clearance Bookmark...", settle=0.8)
        window = _wait_window(CLEARANCE_BOOKMARK_DIALOG_TITLE, timeout=timeout)
        if window is None:
            raise RuntimeError("Save Bookmark dialog did not appear")
        return window

    def save_bookmark_to(self, path: str, *, timeout: float = 8.0) -> Window:
        window = self.save_bookmark_dialog(timeout=timeout)
        window.focus()
        self.op.wait(0.5)
        self.op.type_text(str(path))
        self.op.wait(0.3)
        self.op.chord("enter")
        self.op.wait(1.6)
        return window

    def study_clearance_violations(self, *, timeout: float = 8.0) -> StudyClearanceViolationsDialog:
        self._root_action("Study Clearance Violations...", settle=0.8)
        window = _wait_window(CLEARANCE_STUDY_TITLE, timeout=timeout)
        if window is None:
            raise RuntimeError("Study Clearance Violations dialog did not appear")
        window.focus()
        self.op.wait(0.4)
        return StudyClearanceViolationsDialog(self.op, window)

    def alerts_text(self) -> str:
        window = _ugraf_window(CLEARANCE_ALERT_TITLE)
        if window is None:
            return ""
        return " ".join(line.text for line in self.op.ocr(window=window))

    def redraw_studied_nodes(self) -> None:
        self._root_action("Redraw Studied Nodes")

    def reset_all_nodes(self) -> None:
        self._root_action("Reset All Nodes")

    def store_component_visibility(self) -> None:
        self._root_action("Store Component Visibility")

    def restore_component_visibility(self) -> None:
        self._root_action("Restore Component Visibility")

    def batch(self, *, timeout: float = 8.0) -> BatchClearanceAnalysisDialog:
        self._root_action("Batch...", settle=1.0)
        window = _wait_window(CLEARANCE_BATCH_TITLE, timeout=timeout)
        if window is None:
            raise RuntimeError("Batch Clearance Analysis dialog did not appear")
        window.focus()
        self.op.wait(0.4)
        return BatchClearanceAnalysisDialog(self.op, window)

    def export_to_browser(self) -> bool:
        self._root_action("Export to Browser", settle=1.5)
        return True

    def export_to_spreadsheet(self) -> str:
        self._root_action("Export to Spreadsheet", settle=1.0)
        window = _wait_window(CLEARANCE_SPREADSHEET_TITLE, timeout=5.0)
        if window is None:
            return ""
        window.focus()
        self.op.wait(0.3)
        text = " ".join(line.text for line in self.op.ocr(window=window))
        ok = next((line for line in self.op.ocr(window=window)
                   if _label_key(line.text) == "ok"), None)
        if ok is not None:
            self.op.click(*ok.center)
            self.op.wait(0.6)
        return text

    def clear_results(self) -> None:
        self._root_action("Clear Results", settle=0.8)
        self.op.wait(0.6)
        _busy(self.op, timeout=30.0)

    # ------------------------------------------------------- row actions
    def _row_action(self, index: int, label: str, *, settle: float = 0.9,
                    busy: bool = False) -> None:
        menu = self.row_menu(index)
        menu.choose(label, settle=settle)
        if busy:
            _busy(self.op, timeout=120.0)
        self.op.wait(0.4)

    def study(self, index: int) -> None:
        self._row_action(index, "Study Interference", settle=1.4)

    def redraw(self, index: int) -> None:
        self._row_action(index, "Redraw Selected Node")

    def reanalyze(self, index: int) -> None:
        self._row_action(index, "Reanalyze", busy=True)

    def do_solid_check(self, index: int) -> None:
        self._row_action(index, "Do Solid Check", busy=True)

    def create_interference_geometry(self, index: int) -> None:
        self._row_action(index, "Create Interference Geometry", busy=True)

    def calculate_penetration_depth(self, index: int) -> None:
        self._row_action(index, "Calculate Penetration Depth", busy=True)

    def ignore(self, index: int) -> None:
        self._row_action(index, "Ignore", settle=0.9)

    def set_status(self, index: int, status: str) -> None:
        name = str(status).strip()
        canonical = next((item for item in CLEARANCE_STATUSES
                          if item.lower() == name.lower()), None)
        if canonical is None:
            raise ValueError("unknown interference status: %r" % status)
        self._row_action(index, "Set " + canonical)

    def set_resolved(self, index: int) -> None:
        self.set_status(index, "Resolved")

    def set_irrelevant(self, index: int) -> None:
        self.set_status(index, "Irrelevant")

    def set_pending(self, index: int) -> None:
        self.set_status(index, "Pending")

    def set_undetermined(self, index: int) -> None:
        self.set_status(index, "Undetermined")

    def hide_left(self, index: int) -> None:
        self._row_action(index, "Hide Left")

    def wireframe_left(self, index: int) -> None:
        self._row_action(index, "Wireframe Left")

    def flip_shading(self, index: int) -> None:
        self._row_action(index, "Flip Shading")

    # -------------------------------------------- excluded pair actions
    def _exclusion_action(self, index: int, label: str, *, settle: float = 0.9,
                          busy: bool = False) -> None:
        menu = self.exclusion_menu(index)
        menu.choose(label, settle=settle)
        if busy:
            _busy(self.op, timeout=120.0)
        self.op.wait(0.4)

    def exclusion_study(self, index: int) -> None:
        self._exclusion_action(index, "Study", settle=1.4)

    def exclusion_redraw(self, index: int) -> None:
        self._exclusion_action(index, "Redraw")

    def exclusion_reanalyze(self, index: int) -> None:
        self._exclusion_action(index, "Reanalyze", busy=True)

    def exclusion_mark_up_to_date(self, index: int) -> None:
        self._exclusion_action(index, "Mark Up-To-Date")

    def exclusion_delete(self, index: int) -> None:
        self._exclusion_action(index, "Delete")


# --------------------------------------------------------------------------- #
# module-level openers used by NXOperator methods
# --------------------------------------------------------------------------- #
def open_clearance_set(op: "NXOperator", *, timeout: float = 20.0) -> ClearanceSetDialog:
    """Open (or return) the Clearance Set dialog via Perform Analysis."""
    return ClearanceSetDialog.open(op, timeout=timeout)


def open_clearance_browser(op: "NXOperator", *, timeout: float = 15.0) -> ClearanceBrowser:
    """Open (or return) the Clearance Browser window."""
    return ClearanceBrowser.open(op, timeout=timeout)
