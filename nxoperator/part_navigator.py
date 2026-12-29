"""Objects for the NX 2606 **Part Navigator** (nx-must issue #1009).

The Part Navigator is the left-docked tree that lists the *model history* of
the work part together with a few navigation folders.  Everything a user can
do on it is wrapped here:

* :class:`PartNavigator` - the tree itself: the four top nodes
  (``History Modeling Mode``, ``Model Views``, ``Cameras``, ``Model History``),
  the feature rows (``Datum Coordinate System (0)``, ``Cylinder (1)``,
  ``Sketch (3)`` ...), row selection / additive selection, expand / collapse,
  the row visibility check box, the rename editor and the *feature* context
  menu (Hide / Hide Parents / Edit Parameters / Edit with Rollback / Suppress /
  Reorder Before / Reorder After / Feature Group / Replace / Assign Feature
  Color / Show Dimensions / Make Current Feature / Extract Body Here / Select
  Whole Branch / Filter / Copy / Delete / Rename / Browse / Information /
  Properties) including its ``Filter``, ``Reorder Before`` and ``Reorder After``
  submenus.
* the *navigator* (blank-area / header) context menu: Find Current Feature,
  Make Last Feature Current, Clear Information Alerts, Clear Warning Alerts,
  Timestamp Order, Apply Filter, Remove Top Nodes, Use Filter, Filter
  Settings..., Export to Browser, Export to Spreadsheet, Columns, Properties.
* the footer panels: ``Search`` (input, Autocomplete list, previous / next
  match, clear), ``Dependencies`` (the parent/child tree of the selected
  feature), ``Details`` (the parameter/value/expression table) and
  ``Preview``.
* :class:`PartNavigatorPropertiesDialog` - the ``Part Navigator Properties``
  window (General / Columns tabs, the scroll / collapse / drag-reorder options,
  Name Display, Sort Method, Feature Check Box Action, Font Colors, Unused
  Items Folder).
* :class:`FiltersDialog` - the ``Filters`` window opened by *Filter Settings*.

All coordinates are derived from OCR of the real NX 2606 window (1832x1026,
English UI) and the fixtures documented in ``docs/nx-part-navigator.md``.  No
NX SDK is used; every action is a real mouse / keyboard operation.
"""

from __future__ import annotations

import re

__all__ = [
    "PART_NAVIGATOR_TITLE",
    "PART_NAVIGATOR_TOP_NODES",
    "PART_NAVIGATOR_FEATURE_MENU",
    "PART_NAVIGATOR_MENU",
    "PART_NAVIGATOR_FEATURE_FILTER_MENU",
    "PART_NAVIGATOR_USE_FILTER",
    "PART_NAVIGATOR_REMOVE_TOP_NODES",
    "PART_NAVIGATOR_REORDER_MENU",
    "PART_NAVIGATOR_COLUMNS",
    "PART_NAVIGATOR_PROPERTIES",
    "PART_NAVIGATOR_FOOTERS",
    "PART_NAVIGATOR_SEARCH_OPTIONS",
    "FILTERS_DIALOG_TITLE",
    "PartNavigator",
    "PartNavigatorRow",
    "PartNavigatorSearch",
    "PartNavigatorPropertiesDialog",
    "FiltersDialog",
]

PART_NAVIGATOR_TITLE = "Part Navigator"

FILTERS_DIALOG_TITLE = "Filters"

#: The Search footer controls: the text box, the ``Autocomplete`` check box and
#: the four icon buttons (clear, previous match, next match, search options).
PART_NAVIGATOR_SEARCH_OPTIONS = (
    "Autocomplete",
    "Clear",
    "Previous Match",
    "Next Match",
    "Search Options",
)

#: The four top nodes of the NX 2606 Part Navigator (they can be hidden with
#: *Remove Top Nodes*).  ``Model History`` holds the feature rows.
PART_NAVIGATOR_TOP_NODES = (
    "History Modeling Mode",
    "Model Views",
    "Cameras",
    "Model History",
)

#: Feature-row context menu, in display order (NX 2606 English UI).  The first
#: two entries (Hide / Hide Parents) follow the feature's current visibility
#: state; the menu also carries a small icon toolbar above the text rows.
PART_NAVIGATOR_FEATURE_MENU = (
    "Hide",
    "Hide Parents",
    "Edit Parameters...",
    "Edit with Rollback...",
    "Suppress",
    "Reorder Before",
    "Reorder After",
    "Feature Group",
    "Replace...",
    "Assign Feature Color",
    "Show Dimensions",
    "Make Current Feature",
    "Extract Body Here",
    "Select Whole Branch",
    "Filter",
    "Copy",
    "Delete",
    "Rename",
    "Browse",
    "Information",
    "Properties",
)

#: ``Reorder Before`` / ``Reorder After`` submenu: the feature list (all rows
#: except the picked feature itself).
PART_NAVIGATOR_REORDER_MENU = "Reorder Before / Reorder After"

#: Feature-row ``Filter`` submenu.
PART_NAVIGATOR_FEATURE_FILTER_MENU = (
    "Remove All of Type",
    "Remove All of This Category",
    "Remove Selected Features",
    "Remove All Other Types",
    "Remove All of Other Categories",
    "Remove All Below Timestamp",
    "Remove All Above Timestamp",
)

#: Navigator (blank-area) context menu, in display order.  ``Make Last Feature
#: Current`` only appears while the current feature is not the last one.
PART_NAVIGATOR_MENU = (
    "Find Current Feature",
    "Make Last Feature Current",
    "Clear Information Alerts",
    "Clear Warning Alerts",
    "Timestamp Order",
    "Apply Filter",
    "Remove Top Nodes",
    "Use Filter",
    "Filter Settings...",
    "Export to Browser",
    "Export to Spreadsheet",
    "Columns",
    "Properties",
)

#: ``Use Filter`` submenu.
PART_NAVIGATOR_USE_FILTER = (
    "Only Failed Features",
    "Only Features With Information",
    "Only Features With Warnings",
    "Only Suppressed Features",
    "No Suppressed Features",
    "Remove Up-to-Date Features",
)

#: ``Remove Top Nodes`` submenu.
PART_NAVIGATOR_REMOVE_TOP_NODES = (
    "History Modeling Mode",
    "Model Views",
    "Cameras",
    "Model History",
)

#: ``Columns`` submenu (column manager).  ``Name``, ``C.`` (Current Feature)
#: and ``U.`` (Up to Date) are shown by default.
PART_NAVIGATOR_COLUMNS = (
    "Name",
    "Current Feature",
    "Up to Date",
    "Feature Type",
    "Timestamp",
    "Layer",
    "Color",
    "Status",
    "Parent Interface",
    "Created",
    "Modified",
    "Comment",
    "Requirement ID",
    "Part Name",
    "Value",
    "Created By",
    "Modified By",
    "Alerts",
    "View Representation",
    "Sheet Number",
    "Sheet Revision",
    "Sheet Effectivity",
    "Arrangement",
    "Formula",
    "Publish for Disclosure",
    "Disclosure Purpose",
    "Mass",
    "Mass Status",
    "Mass Source Type",
)

#: ``Part Navigator Properties`` -> General page (observed defaults).
PART_NAVIGATOR_PROPERTIES = {
    "tabs": ("General", "Columns"),
    "Automatically Scroll to Selection": False,
    "Automatically Collapse Groups": False,
    "Allow Drag and Drop Reorder": True,
    "Name Display": "System and User",
    "Sort Method": "Default",
    "Feature Check Box Action": "Hide",
    "Parent Objects": True,
    "Child Objects": True,
    "Hide Objects when Used": False,
}

#: The four footer sections of the Part Navigator, top to bottom.
PART_NAVIGATOR_FOOTERS = ("Search", "Dependencies", "Details", "Preview")

_NAVIGATOR_RAIL = {
    "Assembly Navigator": (32, 228),
    "Part Navigator": (32, 353),
    "MBD Navigator": (32, 478),
}

_TREE_TOP = 230
_TREE_BOTTOM = 660
_TREE_RIGHT = 360

_SKIP_TEXT = {
    "partnavigator",
    "name",
    "c.",
    "u.",
    "comment",
    "commer",
    "search",
    "autocomplete",
    "dependencies",
    "details",
    "preview",
    "nomatch",
    "matches",
    "selectanobjecttoperformanaction,ordouble-clickforthedefaultaction",
}

#: Tokens that are never a menu item, used while reading a submenu (the
#: submenu columns may contain ``Name`` / ``Comment``, which *are* columns).
_SUB_HEADER_SKIP = {
    "partnavigator",
    "c.",
    "u.",
    "commer",
    "search",
    "autocomplete",
    "dependencies",
    "details",
    "preview",
}


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace("\u200b", " ")).strip()


def _clean(text: str) -> str:
    return re.sub(r"^[^0-9A-Za-z]+", "", _plain(text)).strip()


def _key(text: str) -> str:
    return re.sub(r"\s+", "", str(text)).lower().replace("_", "").replace("-", "")


def _label_key(text: str) -> str:
    compact = re.sub(r"\s+", "", str(text)).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


class PartNavigatorRow:
    """One Part Navigator row read from OCR."""

    __slots__ = ("kind", "name", "text", "x", "y", "width", "height")

    def __init__(self, kind: str, name: str, text: str, x: int, y: int,
                 width: int = 0, height: int = 18) -> None:
        self.kind = kind
        self.name = name
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self) -> tuple[int, int]:
        return self.x + self.width // 2, self.y + self.height // 2

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "PartNavigatorRow(%r, %r, y=%d)" % (self.kind, self.name, self.y)


class PartNavigator:
    """The left-docked **Part Navigator** tree of NX 2606."""

    TITLE = PART_NAVIGATOR_TITLE

    def __init__(self, op: "NXOperator") -> None:
        self.op = op

    # ------------------------------------------------------------ visibility
    @staticmethod
    def _is_title(text: str, low: str) -> bool:
        return low.startswith("partnavigator") or low.startswith("6partnavigator") \
            or low.endswith("partnavigator")

    def _panel_lines(self) -> list:
        result = []
        try:
            for line in self.op.ocr(full_screen=True):
                value = _plain(line.text).lower().replace(" ", "")
                if self._is_title(line.text, value) and line.x < 330:
                    result.append(line)
        except Exception:
            pass
        return result

    def is_open(self) -> bool:
        """Whether the Part Navigator dock/tab is visible."""
        return bool(self._panel_lines())

    def open(self) -> "PartNavigator":
        if not self.is_open():
            main = self.op.focus()
            dx, dy = _NAVIGATOR_RAIL[self.TITLE]
            self.op.click(int(main.rect.x + dx), int(main.rect.y + dy))
            self.op.wait(1.5)
        return self

    def close(self, *, settle: float = 1.0) -> None:
        if self.is_open():
            main = self.op.focus()
            dx, dy = _NAVIGATOR_RAIL[self.TITLE]
            self.op.click(int(main.rect.x + dx), int(main.rect.y + dy))
            self.op.wait(settle)

    def is_maximized(self) -> bool:
        """The maximized navigator hides the ribbon (no ``Home`` tab)."""
        try:
            lines = self.op.ocr(full_screen=True)
        except Exception:
            return False
        has_home = any(_plain(l.text) == "Home" and l.y < 80 for l in lines)
        has_title = self.is_open()
        return has_title and not has_home

    def maximize(self, *, settle: float = 1.5) -> "PartNavigator":
        """Maximize the docked Part Navigator (the panel's title-bar button)."""
        if not self.is_maximized():
            main = self.op.focus()
            self.op.click(int(main.rect.x + 351), int(main.rect.y + 204))
            self.op.wait(settle)
        return self

    def restore(self, *, settle: float = 1.5) -> "PartNavigator":
        """Restore a maximized Part Navigator."""
        if self.is_maximized():
            main = self.op.focus()
            self.op.click(int(main.rect.x + main.rect.width - 18),
                          int(main.rect.y + 204))
            self.op.wait(settle)
        return self

    # ----------------------------------------------------------------- rows
    def _region_lines(self) -> list:
        return [line for line in self.op.ocr(full_screen=True)
                if line.x < _TREE_RIGHT and _TREE_TOP < line.y < _TREE_BOTTOM
                and _plain(line.text)]

    def rows(self) -> list["PartNavigatorRow"]:
        """Parsed tree rows, top to bottom."""
        found: list[PartNavigatorRow] = []
        seen: set[tuple[str, int]] = set()
        for line in sorted(self._region_lines(), key=lambda item: (item.y, item.x)):
            raw = _plain(line.text)
            if _key(raw) in _SKIP_TEXT:
                continue
            value = _clean(raw)
            if len(value) < 3:
                continue
            key = _key(value)
            if key in ("name", "c", "u", "comment"):
                continue
            if value in PART_NAVIGATOR_TOP_NODES:
                kind = "section"
                name = value
            else:
                kind = "feature"
                # ``Cylinder (7) "Cylinder (7) X"`` keeps the (possibly
                # truncated) original feature type after a Rename.
                name = value.split('"')[0].strip() or value
            marker = (name, int(line.y // 6))
            if marker in seen:
                continue
            seen.add(marker)
            found.append(PartNavigatorRow(kind, name, raw, int(line.x), int(line.y),
                                          int(getattr(line, "width", 0)),
                                          int(getattr(line, "height", 18))))
        return found

    def names(self) -> list[str]:
        return [row.name for row in self.rows()]

    def features(self) -> list["PartNavigatorRow"]:
        """The feature rows (Model History contents), in display order."""
        return [row for row in self.rows() if row.kind == "feature"]

    def feature_names(self) -> list[str]:
        return [row.name for row in self.features()]

    def sections(self) -> list["PartNavigatorRow"]:
        return [row for row in self.rows() if row.kind == "section"]

    def row(self, name: str) -> "PartNavigatorRow":
        """Find a row by name; tolerates OCR truncation of the row text."""
        key = _label_key(name)
        for row in self.rows():
            if key and key in _label_key(row.name):
                return row
        for row in self.rows():
            if key and _label_key(row.name) in key:
                return row
        raise LookupError("Part Navigator row %r not found" % name)

    # ------------------------------------------------------- expand / select
    def select(self, name: str, *, settle: float = 0.6) -> "PartNavigatorRow":
        row = self.row(name)
        self.op.click(int(row.x) + 30, int(row.y) + 9)
        self.op.wait(settle)
        return row

    def add_select(self, name: str, *, settle: float = 0.6) -> "PartNavigatorRow":
        """Ctrl+click: add/remove the row in the current selection."""
        row = self.row(name)
        self.op.modified_click(int(row.x) + 30, int(row.y) + 9, ("ctrl",))
        self.op.wait(settle)
        return row

    def right_click(self, name: str, *, settle: float = 1.0) -> "PartNavigatorRow":
        row = self.row(name)
        self.op.right_click(int(row.x) + 30, int(row.y) + 9)
        self.op.wait(settle)
        return row

    def expand(self, name: str, *, settle: float = 0.8) -> None:
        """Expand a node (select the row and press Right)."""
        self.select(name)
        self.op.chord("right")
        self.op.wait(settle)

    def collapse(self, name: str, *, settle: float = 0.8) -> None:
        """Collapse a node (select the row and press Left)."""
        self.select(name)
        self.op.chord("left")
        self.op.wait(settle)

    def toggle_expand(self, name: str, *, settle: float = 0.8) -> None:
        """Click the node's ``+`` / ``-`` caret."""
        row = self.row(name)
        self.op.click(int(row.x) - 33, int(row.y) + 9)
        self.op.wait(settle)

    # ---------------------------------------------------- visibility checkbox
    def toggle_visibility(self, name: str, *, settle: float = 1.2) -> "PartNavigatorRow":
        """Click the row eye check box (checked = feature shown).

        On NX 2606 the check box action is ``Hide`` (Properties > Feature Check
        Box Action): hiding a feature hides the body it produced, so the
        downstream geometry of that body can disappear until it is shown again.
        """
        row = self.row(name)
        self.op.click(int(row.x) - 25, int(row.y) + 9)
        self.op.wait(settle)
        return row

    # ------------------------------------------------------------- tree menu
    def _blank_point(self) -> tuple[int, int]:
        rows = self.rows()
        if rows:
            y = max(row.y for row in rows) + 30
            if y > _TREE_BOTTOM - 5:
                y = _TREE_BOTTOM - 5
            return 300, y
        main = self.op.focus()
        return int(main.rect.x + 300), int(main.rect.y + 500)

    def _menu_items(self, ignore: set[str] | None = None) -> list[str]:
        items: list[str] = []
        skip = set(_SKIP_TEXT)
        if ignore:
            skip |= ignore
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if line.x < 100 or line.x > 760 or line.y < 150 or line.y > 1010:
                continue
            value = _plain(line.text)
            if not value or value in items:
                continue
            if _key(value) in skip:
                continue
            if _key(value) in set(_key(x) for x in PART_NAVIGATOR_TOP_NODES):
                continue
            items.append(value)
        return items

    def _tree_keys(self) -> set[str]:
        return set(_key(row.name) for row in self.rows())

    def context_menu(self, name: str) -> list[str]:
        """Right-click a folder or feature row and read the menu."""
        keys = self._tree_keys()
        self.right_click(name)
        return self._menu_items(keys)

    def context_click_item(self, action: str, *, settle: float = 0.8) -> None:
        """Click an item of the currently open feature menu (or submenu)."""
        key = _label_key(action)
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if _label_key(line.text) != key and key not in _label_key(line.text):
                continue
            if line.x < 100 or line.y < 150 or line.y > 1010:
                continue
            self.op.click(*line.center)
            self.op.wait(settle)
            return
        self.op.chord("esc")
        raise LookupError("Part Navigator menu item %r not found" % action)

    def context_action(self, name: str, action: str, *, settle: float = 0.8) -> None:
        self.right_click(name)
        self.context_click_item(action, settle=settle)

    def submenu(self, name: str, parent: str, *, settle: float = 0.8) -> list[str]:
        """Right-click a row and open a submenu (Filter / Reorder Before / After)."""
        keys = self._tree_keys()
        self.right_click(name)
        key = _label_key(parent)
        hit = None
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if key and key in _label_key(line.text) and line.x > 100:
                hit = line
                break
        if hit is None:
            self.op.chord("esc")
            raise LookupError("Part Navigator submenu %r not found" % parent)
        self.op.click(*hit.center)
        self.op.wait(settle)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if line.x <= hit.x + 40 or line.y < 150 or line.y > 1010:
                continue
            value = _plain(line.text)
            if not value or value in items:
                continue
            if _key(value) in _SUB_HEADER_SKIP:
                continue
            if _key(value) == _key(parent):
                continue
            if _key(value) in ("reorderbefore", "reorderafter", "filter"):
                continue
            items.append(value)
        return items

    def filter_menu(self, name: str) -> list[str]:
        """Read the feature-row ``Filter`` submenu."""
        items = self.submenu(name, "Filter")
        self.op.chord("esc")
        self.op.chord("esc")
        return items

    def reorder_before_menu(self, name: str) -> list[str]:
        items = self.submenu(name, "Reorder Before")
        self.op.chord("esc")
        self.op.chord("esc")
        return items

    def reorder_after_menu(self, name: str) -> list[str]:
        items = self.submenu(name, "Reorder After")
        self.op.chord("esc")
        self.op.chord("esc")
        return items

    # ---------------------------------------------------- navigator menu
    def _open_navigator_menu(self) -> None:
        x, y = self._blank_point()
        self.op.click(x, y, button="right")
        self.op.wait(1.2)

    def menu_items(self) -> list[str]:
        """Read the navigator (blank area / column header) context menu."""
        keys = self._tree_keys()
        self._open_navigator_menu()
        return self._menu_items(keys)

    def menu_click_item(self, action: str, *, settle: float = 0.8) -> None:
        self.context_click_item(action, settle=settle)

    def menu_action(self, action: str, *, settle: float = 1.0) -> None:
        """Run an item of the navigator context menu."""
        self._open_navigator_menu()
        self.menu_click_item(action, settle=settle)

    def menu_submenu(self, parent: str) -> list[str]:
        """Open a navigator submenu (Columns / Use Filter / Remove Top Nodes)."""
        keys = self._tree_keys()
        self._open_navigator_menu()
        key = _label_key(parent)
        hit = None
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if key and key in _label_key(line.text) and line.x > 100:
                hit = line
                break
        if hit is None:
            self.op.chord("esc")
            raise LookupError("Part Navigator submenu %r not found" % parent)
        self.op.click(*hit.center)
        self.op.wait(0.9)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if line.x <= hit.x + 30 or line.y < 150 or line.y > 1010:
                continue
            value = _plain(line.text)
            if not value or value in items:
                continue
            if _key(value) in _SUB_HEADER_SKIP:
                continue
            if _key(value) == key:
                continue
            if _key(value) in ("columns", "usefilter", "removetopnodes"):
                continue
            items.append(value)
        return items

    def columns(self) -> list[str]:
        """Read the ``Columns`` submenu."""
        items = self.menu_submenu("Columns")
        self.op.chord("esc")
        self.op.chord("esc")
        return items

    def use_filters(self) -> list[str]:
        items = self.menu_submenu("Use Filter")
        self.op.chord("esc")
        self.op.chord("esc")
        return items

    def remove_top_nodes_menu(self) -> list[str]:
        items = self.menu_submenu("Remove Top Nodes")
        self.op.chord("esc")
        self.op.chord("esc")
        return items

    def toggle_column(self, column: str, *, settle: float = 1.0) -> None:
        """Toggle a column from the ``Columns`` submenu (e.g. ``Feature Type``)."""
        keys = self._tree_keys()
        self._open_navigator_menu()
        parent = None
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if _label_key(line.text) == _label_key("Columns") and line.x > 100:
                parent = line
                break
        if parent is None:
            self.op.chord("esc")
            raise LookupError("Columns submenu not found")
        self.op.click(*parent.center)
        self.op.wait(0.8)
        target = _label_key(column)
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if line.x <= parent.x + 30:
                continue
            if _label_key(line.text) == target:
                self.op.click(*line.center)
                self.op.wait(settle)
                self.op.chord("esc")
                return
        self.op.chord("esc")
        self.op.chord("esc")
        raise LookupError("column %r not found" % column)

    def apply_filter(self, name: str, *, settle: float = 1.2) -> None:
        """Apply one criterion from ``Use Filter`` then ``Apply Filter``."""
        self._open_navigator_menu()
        parent = None
        for line in self.op.ocr(full_screen=True):
            if _label_key(line.text) == _label_key("Use Filter") and line.x > 100:
                parent = line
                break
        if parent is None:
            self.op.chord("esc")
            raise LookupError("Use Filter submenu not found")
        self.op.click(*parent.center)
        self.op.wait(0.8)
        target = _label_key(name)
        for line in self.op.ocr(full_screen=True):
            if line.x > parent.x + 30 and _label_key(line.text) == target:
                self.op.click(*line.center)
                self.op.wait(settle)
                self.op.click(*parent.center)  # already closed; harmless if gone
                return
        self.op.chord("esc")
        self.op.chord("esc")
        raise LookupError("Use Filter item %r not found" % name)

    def remove_top_node(self, name: str, *, settle: float = 1.0) -> None:
        self._open_navigator_menu()
        parent = None
        for line in self.op.ocr(full_screen=True):
            if _label_key(line.text) == _label_key("Remove Top Nodes") and line.x > 100:
                parent = line
                break
        if parent is None:
            self.op.chord("esc")
            raise LookupError("Remove Top Nodes submenu not found")
        self.op.click(*parent.center)
        self.op.wait(0.8)
        target = _label_key(name)
        for line in self.op.ocr(full_screen=True):
            if line.x > parent.x + 30 and _label_key(line.text) == target:
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        self.op.chord("esc")
        self.op.chord("esc")
        raise LookupError("top node %r not found" % name)

    # ------------------------------------------------------------ footer panels
    def _footer_line(self, label: str):
        for line in self.op.ocr(full_screen=True):
            value = _plain(line.text)
            if label not in value:
                continue
            if line.x < 340 and line.y > 350:
                return line
        return None

    def search_panel(self) -> "PartNavigatorSearch":
        return PartNavigatorSearch(self)

    def _toggle_footer(self, label: str, *, settle: float = 0.8,
                       want: bool | None = None) -> None:
        line = self._footer_line(label)
        if line is None:
            raise LookupError("%s footer not found" % label)
        state = self.footer_open(label)
        if want is not None and state == want:
            return
        self.op.click(*line.center)
        self.op.wait(settle)

    def footer_open(self, label: str) -> bool:
        """Best-effort check whether a footer section is expanded."""
        lines = self.op.ocr(full_screen=True)
        if label == "Search":
            return any(_plain(l.text) == "Autocomplete" for l in lines)
        if label == "Details":
            return any(_plain(l.text) == "Parameter" for l in lines) \
                and any(_plain(l.text) == "Value" for l in lines)
        if label == "Preview":
            return any("preview" in _plain(l.text).lower()
                       and ("available" in _plain(l.text).lower()
                            or "No preview" in _plain(l.text)) for l in lines)
        if label == "Dependencies":
            head = self._footer_line("Dependencies")
            if head is None:
                return False
            return any(l.y > head.y + 10 and l.y < head.y + 260
                       for l in lines if _plain(l.text) in ("Children", "Parents"))
        return False

    def open_search(self, *, settle: float = 0.8) -> None:
        self._toggle_footer("Search", want=True, settle=settle)

    def open_dependencies(self, *, settle: float = 0.8) -> None:
        self._toggle_footer("Dependencies", want=True, settle=settle)

    def open_details(self, *, settle: float = 0.8) -> None:
        self._toggle_footer("Details", want=True, settle=settle)

    def open_preview(self, *, settle: float = 0.8) -> None:
        self._toggle_footer("Preview", want=True, settle=settle)

    def close_details(self, *, settle: float = 0.8) -> None:
        self._toggle_footer("Details", want=False, settle=settle)

    def close_preview(self, *, settle: float = 0.8) -> None:
        self._toggle_footer("Preview", want=False, settle=settle)

    def details_rows(self) -> list[tuple[str, str, str]]:
        """Read the Details table (Parameter / Value / Expression)."""
        rows: list[tuple[str, str, str]] = []
        lines = [l for l in self.op.ocr(full_screen=True)
                 if l.x < 360 and l.y > 800 and _plain(l.text)]
        lines.sort(key=lambda l: (l.y, l.x))
        pending: list[str] = []
        for line in lines:
            value = _plain(line.text)
            if value in ("Details", "Preview", "Parameter", "Value", "Expressi...",
                         "Expression", "Select an object to perform an action, or double-click for the default action"):
                continue
            pending.append(value)
            if len(pending) == 3:
                rows.append(tuple(pending))  # type: ignore[arg-type]
                pending = []
        return rows

    def preview_text(self) -> str:
        for line in self.op.ocr(full_screen=True):
            value = _plain(line.text)
            if "preview" in value.lower() and line.y > 700:
                return value
        return ""

    def dependency_rows(self) -> list[str]:
        """Rows of the Dependencies tree below its header."""
        head = self._footer_line("Dependencies")
        if head is None:
            return []
        rows: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True), key=lambda l: (l.y, l.x)):
            if line.y <= head.y + 5 or line.y > _TREE_BOTTOM + 200:
                continue
            if line.x >= 360:
                continue
            value = _plain(line.text)
            if value and value not in ("Search", "Details", "Preview") and value not in rows:
                rows.append(value)
        return rows

    # ------------------------------------------------------------ row actions
    def edit(self, name: str, *, settle: float = 2.5) -> "PartNavigatorRow":
        """Double-click a feature row: NX opens its docked edit dialog."""
        row = self.select(name)
        self.op.double_click(int(row.x) + 30, int(row.y) + 9)
        self.op.wait(settle)
        return row

    def make_current(self, name: str, *, settle: float = 1.8) -> None:
        """``Make Current Feature``: rolls the history back after this feature."""
        self.context_action(name, "Make Current Feature", settle=settle)

    def make_last_current(self, *, settle: float = 1.8) -> None:
        """``Make Last Feature Current`` from the navigator menu."""
        self.menu_action("Make Last Feature Current", settle=settle)

    def suppress(self, name: str, *, settle: float = 1.5) -> None:
        self.context_action(name, "Suppress", settle=settle)

    def unsuppress(self, name: str, *, settle: float = 1.5) -> None:
        self.context_action(name, "Unsuppress", settle=settle)

    def rename(self, name: str, new_name: str, *, settle: float = 1.0) -> None:
        """Feature menu > Rename, select the editor text and confirm."""
        self.context_action(name, "Rename", settle=0.5)
        self.op.chord("ctrl+a")
        self.op.type_text(new_name)
        self.op.wait(0.3)
        self.op.chord("enter")
        self.op.wait(settle)

    def show_dimensions(self, name: str, *, settle: float = 1.2) -> None:
        self.context_action(name, "Show Dimensions", settle=settle)

    def select_whole_branch(self, name: str, *, settle: float = 1.2) -> None:
        self.context_action(name, "Select Whole Branch", settle=settle)

    def edit_with_rollback(self, name: str, *, settle: float = 2.0) -> None:
        self.context_action(name, "Edit with Rollback", settle=settle)

    def extract_body_here(self, name: str, *, settle: float = 2.0) -> None:
        self.context_action(name, "Extract Body Here", settle=settle)

    def assign_feature_color(self, name: str, *, settle: float = 2.0) -> None:
        self.context_action(name, "Assign Feature Color", settle=settle)

    def copy(self, name: str, *, settle: float = 1.0) -> None:
        self.context_action(name, "Copy", settle=settle)

    def delete(self, name: str, *, settle: float = 1.5) -> None:
        self.context_action(name, "Delete", settle=settle)

    def browse(self, name: str, *, settle: float = 1.5) -> None:
        self.context_action(name, "Browse", settle=settle)

    def feature_properties(self, name: str, *, settle: float = 1.5) -> None:
        self.context_action(name, "Properties", settle=settle)

    def replace(self, name: str, *, settle: float = 1.5) -> None:
        self.context_action(name, "Replace...", settle=settle)

    def edit_parameters(self, name: str, *, settle: float = 1.5) -> None:
        self.context_action(name, "Edit Parameters...", settle=settle)

    def add_to_group(self, names: list[str], *, settle: float = 2.0) -> None:
        """Select several features and run ``Feature Group``."""
        if not names:
            raise ValueError("at least one feature is required")
        self.select(names[0])
        for extra in names[1:]:
            self.add_select(extra)
        self.right_click(names[-1])
        self.context_click_item("Feature Group", settle=settle)

    def information(self, name: str, *, settle: float = 1.5) -> list[str]:
        """Open the ``Information`` window and return its text lines."""
        self.context_action(name, "Information", settle=settle)
        return [_plain(line.text) for line in self.op.ocr(full_screen=True)
                if line.x > 700 and _plain(line.text)]

    def close_information(self) -> None:
        self.op.chord("esc")
        self.op.wait(0.4)
        self.op.chord("esc")
        self.op.wait(0.4)

    # ------------------------------------------------------- dialogs
    def properties(self, *, settle: float = 1.8) -> "PartNavigatorPropertiesDialog":
        """Open ``Part Navigator Properties`` from the navigator context menu."""
        self.menu_action("Properties", settle=settle)
        return PartNavigatorPropertiesDialog(self.op)

    def filter_settings(self, *, settle: float = 1.8) -> "FiltersDialog":
        """Open the ``Filters`` window (``Filter Settings...``)."""
        self.menu_action("Filter Settings...", settle=settle)
        return FiltersDialog(self.op)

    def find_current_feature(self, *, settle: float = 1.0) -> None:
        self.menu_action("Find Current Feature", settle=settle)

    def clear_alerts(self, kind: str = "information", *, settle: float = 1.0) -> None:
        label = "Clear Information Alerts" if kind.startswith("i") else "Clear Warning Alerts"
        self.menu_action(label, settle=settle)

    def apply_filter_time(self, *, settle: float = 1.0) -> None:
        """Toggle the ``Timestamp Order`` switch of the navigator menu."""
        self.menu_action("Timestamp Order", settle=settle)

    def timestamp_order(self, *, settle: float = 1.0) -> None:
        self.apply_filter_time(settle=settle)


class PartNavigatorSearch:
    """The **Search** footer of the Part Navigator."""

    def __init__(self, nav: "PartNavigator") -> None:
        self.nav = nav
        self.op = nav.op

    def _autocomplete_line(self):
        for line in self.op.ocr(full_screen=True):
            if _plain(line.text) == "Autocomplete":
                return line
        return None

    def _input_point(self) -> tuple[int, int]:
        line = self._autocomplete_line()
        if line is None:
            raise LookupError("Part Navigator Search section is not expanded")
        return 140, int(line.center[1]) - 22

    def input(self, text: str, *, settle: float = 1.2) -> None:
        """Type into the search box (``Autocomplete`` shows the suggestions)."""
        x, y = self._input_point()
        self.op.click(x, y)
        self.op.wait(0.3)
        self.op.chord("ctrl+a")
        self.op.type_text(text)
        self.op.wait(settle)

    def autocomplete(self) -> list[str]:
        """The suggestion list shown under the search box."""
        line = self._autocomplete_line()
        if line is None:
            return []
        suggestions: list[str] = []
        for item in sorted(self.op.ocr(full_screen=True), key=lambda l: (l.y, l.x)):
            if item.y <= line.y - 6 or item.y > line.y + 200:
                continue
            if item.x > 400:
                continue
            value = _plain(item.text)
            if not value or value in ("Autocomplete", "×") or value in suggestions:
                continue
            if "Boolean search" in value or "for AND" in value:
                continue
            if value.startswith("Cylinder") or value.startswith("Extrude") \
                    or value.startswith("Sketch") or "(" in value:
                suggestions.append(value)
        return suggestions

    def submit(self, *, settle: float = 1.0) -> None:
        self.op.chord("enter")
        self.op.wait(settle)

    def next_match(self, *, settle: float = 0.8) -> None:
        line = self._autocomplete_line()
        if line is None:
            return
        self.op.click(279, int(line.center[1]) - 22)
        self.op.wait(settle)

    def previous_match(self, *, settle: float = 0.8) -> None:
        line = self._autocomplete_line()
        if line is None:
            return
        self.op.click(260, int(line.center[1]) - 22)
        self.op.wait(settle)

    def clear(self, *, settle: float = 0.8) -> None:
        line = self._autocomplete_line()
        if line is None:
            return
        self.op.click(240, int(line.center[1]) - 22)
        self.op.wait(settle)


class PartNavigatorPropertiesDialog:
    """The ``Part Navigator Properties`` window."""

    TITLE = "Part Navigator Properties"

    def __init__(self, op: "NXOperator") -> None:
        self.op = op
        self.window = self._find()

    def _find(self):
        for _ in range(12):
            try:
                return self.op.find_window(self.TITLE, exact=True, timeout=1.0)
            except LookupError:
                self.op.wait(0.4)
        raise LookupError("Part Navigator Properties window did not open")

    def lines(self) -> list[str]:
        return [_plain(line.text) for line in self.op.ocr(window=self.window)
                if _plain(line.text)]

    def tabs(self) -> list[str]:
        lines = self.lines()
        return [tab for tab in ("General", "Columns") if tab in lines]

    def select_tab(self, name: str, *, settle: float = 0.6) -> None:
        for line in self.op.ocr(window=self.window):
            if _plain(line.text) == name:
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        raise LookupError("Part Navigator Properties tab %r not found" % name)

    def labels(self) -> dict[str, str]:
        """Key/value pairs of the checked options and dropdowns of General."""
        rows = [_plain(l.text) for l in self.op.ocr(window=self.window)]
        result: dict[str, str] = {}
        for key in ("Name Display", "Sort Method", "Feature Check Box Action"):
            if key in rows:
                index = rows.index(key)
                if index + 1 < len(rows):
                    result[key] = rows[index + 1]
        return result

    def set_option(self, label: str, *, checked: bool = True,
                   settle: float = 0.6) -> None:
        """Toggle one of the check-box rows of the General page."""
        for line in self.op.ocr(window=self.window):
            text = _plain(line.text)
            cleaned = re.sub(r"^[^0-9A-Za-z]+", "", text)
            if cleaned == label:
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        raise LookupError("Part Navigator Properties option %r not found" % label)

    def ok(self, *, settle: float = 0.8) -> None:
        self._button("OK", settle=settle)

    def apply(self, *, settle: float = 0.8) -> None:
        self._button("Apply", settle=settle)

    def cancel(self, *, settle: float = 0.8) -> None:
        self._button("Cancel", settle=settle)

    def _button(self, label: str, *, settle: float) -> None:
        for line in self.op.ocr(window=self.window):
            if _plain(line.text) == label:
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        raise LookupError("button %r not found" % label)


class FiltersDialog:
    """The ``Filters`` window opened by *Filter Settings...*."""

    TITLE = "Filters"

    def __init__(self, op: "NXOperator") -> None:
        self.op = op
        self.window = self._find()

    def _find(self):
        for _ in range(12):
            try:
                return self.op.find_window(self.TITLE, exact=True, timeout=1.0)
            except LookupError:
                self.op.wait(0.4)
        raise LookupError("Filters window did not open")

    def lines(self) -> list[str]:
        return [_plain(line.text) for line in self.op.ocr(window=self.window)
                if _plain(line.text)]

    def tabs(self) -> list[str]:
        values = self.lines()
        return [tab for tab in ("Current", "Saved") if tab in values]

    def select_tab(self, name: str, *, settle: float = 0.6) -> None:
        for line in self.op.ocr(window=self.window):
            if _plain(line.text) == name:
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        raise LookupError("Filters tab %r not found" % name)

    def criteria(self) -> list[str]:
        """Rows of the current criteria list (excluding the two buttons)."""
        rows = self.lines()
        ignored = {"Filters", "Current", "Saved", "Add Filter By",
                   "Feature Category", "Datums", "+", "-", "Close", "?", "×"}
        return [row for row in rows if row not in ignored]

    def close(self, *, settle: float = 0.8) -> None:
        for line in self.op.ocr(window=self.window):
            if _plain(line.text) == "Close":
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        self.op.chord("esc")
        self.op.wait(settle)
