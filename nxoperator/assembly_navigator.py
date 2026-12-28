"""Objects for the NX 2606 **Assembly Navigator** and **Assemblies** ribbon tab.

This module wraps the two UI components that the nx-must issue #957
("装配导航器 / 使用装配导航器时，Assemblies Tab 下所有功能") asks about:

* :class:`AssemblyNavigator` - the left-docked tree: ``Sections`` folder, the
  root assembly, the ``Constraints`` folder with its constraint rows and the
  component rows.  It exposes the parsed rows, row kinds, selection, expand /
  collapse, context menus (component, root, constraint, Constraints folder,
  Sections folder and the blank-area options menu), the ``Columns`` catalog,
  the row visibility checkbox, in-place Rename, the Preview / Dependencies
  accordions and the Component Properties window.
* :class:`AssembliesTab` - the Assemblies ribbon tab: the recorded group and
  command inventory, the five ``More`` menus, the Joints and Couplers gallery
  and helpers to activate the application/tab and close a command dialog.

All coordinates are relative to the NX main window so the objects keep working
when the window is moved.  The calibrated values were collected on
Designcenter / NX 2606 (1832x1026) with the fixture assembly
``nx_ac_manual_result.prt`` (4 components + 1 Distance constraint).

Example::

    op = NXOperator("Designcenter")
    nav = op.open_assembly_navigator()
    nav.rows()                        # ['Sections', 'nx_ac_manual_result', 'Constraints', ...]
    nav.components()                  # ['nx_ac_base x 2', 'nx_ac_cap', 'nx_ac_post']
    nav.constraint_rows()             # ['Distance (NX_AC_POS...']
    nav.context_menu("nx_ac_cap")     # ['Make Work Part', 'Open in Window', ...]
    nav.context_action("nx_ac_cap", "Hide")

    tab = op.assemblies_tab()
    tab.activate()
    tab.groups()                      # ['Base', 'Position', 'Component', ...]
    tab.more_menu("Position")         # ['Delay Assembly Constraints Update', ...]
    tab.gallery("Joints and Couplers")  # ['Hinge', 'Slider', ...]
"""

from __future__ import annotations

import re

__all__ = [
    "ASSEMBLY_NAVIGATOR_TITLE",
    "ASSEMBLIES_TAB_TITLE",
    "ASSEMBLY_COMPONENT_MENU",
    "ASSEMBLY_ROOT_MENU",
    "ASSEMBLY_CONSTRAINT_MENU",
    "ASSEMBLY_CONSTRAINTS_FOLDER_MENU",
    "ASSEMBLY_SECTIONS_MENU",
    "ASSEMBLY_NAVIGATOR_OPTIONS",
    "ASSEMBLY_NAVIGATOR_COLUMNS",
    "ASSEMBLY_COMPONENT_OPEN",
    "ASSEMBLY_COMPONENT_CLOSE",
    "ASSEMBLY_REPLACE_REFERENCE_SET",
    "ASSEMBLY_CONSTRAINT_CONVERT",
    "ASSEMBLY_NAVIGATOR_ORDER",
    "ASSEMBLY_JOINTS_GALLERY",
    "ASSEMBLIES_TAB_GROUPS",
    "ASSEMBLIES_TAB_MORE",
    "AssemblyNavigator",
    "NavigatorRow",
    "AssembliesTab",
]

ASSEMBLY_NAVIGATOR_TITLE = "Assembly Navigator"
ASSEMBLIES_TAB_TITLE = "Assemblies"

#: Calibrated left-dock offsets (window-relative) used while collecting the
#: issue #957 evidence; see ``nxoperator/assembly.py`` for the same table.
_NAVIGATOR_RAIL = {
    "Assembly Navigator": (32, 228),
    "Part Navigator": (32, 353),
    "MBD Navigator": (32, 478),
}

#: Component row context menu, in display order (NX 2606 English UI).  Items
#: that only apply to a packed / light-weight component (``Unpack``,
#: ``Show Lightweight``) are listed too; the menu hides them when not valid.
ASSEMBLY_COMPONENT_MENU = (
    "Unpack",
    "Make Work Part",
    "Open in Window",
    "Open Parent in Window",
    "Open",
    "Close",
    "Update Structure...",
    "Replace Reference Set",
    "Show Lightweight",
    "Show Exact",
    "Add Component...",
    "Make Unique...",
    "Replace Component...",
    "Move...",
    "Suppression...",
    "Hide",
    "Show Only",
    "Isolate in New Window",
    "Show Constraints of Component",
    "Cut",
    "Copy",
    "Delete",
    "Show Degrees of Freedom",
    "Properties",
)

ASSEMBLY_ROOT_MENU = (
    "Select Assembly",
    "Update Structure...",
    "Arrangements",
    "Navigator Order",
    "Hide",
    "Show",
    "Show Only",
    "Properties",
)

ASSEMBLY_CONSTRAINT_MENU = (
    "Edit...",
    "Cycle Solution",
    "Convert To",
    "Make Driven",
    "Suppress",
    "Rename",
    "Hide",
    "Delete",
    "Load Constrained Geometry",
    "Arrangement Specific",
    "Edit in Arrangements...",
    "Information",
)

ASSEMBLY_CONSTRAINTS_FOLDER_MENU = (
    "Show All Constraints",
    "Hide All Constraints",
    "Display Constraints in Graphics Window",
    "Display Suppressed Constraints in Graphics Window",
    "Load Constrained Geometry",
    "New Constraint Group...",
)

ASSEMBLY_SECTIONS_MENU = ("New Section...",)

#: Blank-area menu; the first block are checkable options, the rest actions.
ASSEMBLY_NAVIGATOR_OPTIONS = (
    "Include Suppressed Components",
    "Include Non-geometric Components",
    "Include Reference-only Components",
    "WAVE Mode",
    "Include Constraints",
    "Include Sections",
    "Show Component Groups",
    "Filter Partitions",
    "Filter Components",
    "Filter Constraints",
    "Find Component",
    "Find Work Part",
    "Collapse All",
    "Expand All Components",
    "Expand to Selected",
    "Expand to Visible",
    "Expand to Work",
    "Expand to Loaded",
    "Pack All",
    "Unpack All",
    "Export to Browser",
    "Export to Spreadsheet",
    "Update Structure...",
    "Columns",
    "Unfreeze Column",
    "Properties",
)

#: Columns submenu, in display order.  Checked initially on the fixture:
#: Descriptive Part Name, Read-only, Modified, Count, Reference Set.
ASSEMBLY_NAVIGATOR_COLUMNS = (
    "Descriptive Part Name",
    "Requirements Validation Status",
    "Info",
    "Component Name",
    "Reflect",
    "Part Name",
    "Read-only",
    "Modified",
    "Position",
    "Count",
    "Reference Set",
    "Up to Date",
    "File Description",
    "Units",
    "Mass (lb)",
    "Mass (g)",
    "Mass (kg)",
    "Mass Status",
    "Mass Source Type",
    "Center of Mass",
    "Center of Mass X",
    "Center of Mass Y",
    "Center of Mass Z",
    "Color",
    "Layer",
    "Shape",
    "Arrangement",
    "Position Control",
    "Suppression Control",
    "Filtered",
    "Multi-CAD",
    "Product Interfaces",
    "Alerts",
    "Callout",
    "Quantity",
    "Load State",
    "Check-Mate Result",
    "Representation",
    "Secondary Geometry",
    "Navigator Order",
)

ASSEMBLY_COMPONENT_OPEN = ("Component Partially", "Component Fully")
ASSEMBLY_COMPONENT_CLOSE = ("Part", "Reopen Part")
ASSEMBLY_COMPONENT_OPEN_SUBMENU = ASSEMBLY_COMPONENT_OPEN
ASSEMBLY_COMPONENT_CLOSE_SUBMENU = ASSEMBLY_COMPONENT_CLOSE
ASSEMBLY_REPLACE_REFERENCE_SET = ("MODEL", "Entire Part", "Empty")
ASSEMBLY_CONSTRAINT_CONVERT = ("Touch", "Angle", "Parallel", "Perpendicular", "Align/Lock")
ASSEMBLY_NAVIGATOR_ORDER = (
    "Chronological",
    "Alphanumeric",
    "Alphabetic",
    "Reorder Components...",
    "Edit Orders in Part...",
)

ASSEMBLY_JOINTS_GALLERY = (
    "Hinge",
    "Slider",
    "Cylindrical",
    "Ball",
    "Gear",
    "Rack and Pinion",
    "Cable",
)

#: Assemblies tab ribbon groups and their visible (non-More) commands.
ASSEMBLIES_TAB_GROUPS = {
    "Base": ("Add Component", "New Component", "New Parent Assembly", "New DMU Workset"),
    "Position": (
        "Joints and Couplers",
        "Fix",
        "Touch",
        "Parallel",
        "Concentric",
        "Distance",
        "Bond",
        "Auto Align",
        "Align",
        "Perpendicular",
        "Align/Lock",
        "Angle",
        "Center",
        "Move Component",
        "Label as Modeling Component",
        "Arrangements",
    ),
    "Component": ("Pattern Component", "Make Unique", "Mirror Assembly", "Duplicate Component"),
    "Context": ("Reference Sets", "Show Only"),
    "Interpart Links": ("WAVE Geometry Linker",),
    "Clearance": (),
    "Explosions": ("Explosions",),
    "Sequence": ("Sequence",),
}

#: Commands inside each ``More`` dropdown.  Group headings inside the menu
#: (``Update`` / ``Position`` / ``Clearance Set`` / ``Analysis`` / ``Nodes`` /
#: ``Manage`` / ``PMI`` / ``Synchronize``) are recorded as ``(heading)``.
ASSEMBLIES_TAB_MORE = {
    "Position": (
        "Update:",
        "Delay Assembly Constraints Update",
        "Update Assembly Constraints",
        "Position:",
        "Show All Constraints",
        "Hide All Constraints",
        "Show Constraints of Component",
        "Show Degrees of Freedom",
        "Show and Hide Constraints",
        "Remember Constraints",
        "Create Persistent Constraints",
        "Arrangement Target for Current Work Part",
    ),
    "Component": (
        "Part Family Update",
        "Replace Component",
        "Deform Component",
        "Suppression:",
        "Edit Suppression State",
        "Suppress Component",
        "Unsuppress Component",
    ),
    "Context": (
        "Work on Assembly",
        "Reference Set",
        "Replace Reference Set",
        "Show and Hide",
        "Find Components",
        "Hide Components in View",
        "Show Components in View",
        "Open by Proximity",
        "Isolate in New Window",
        "Show Product Outline",
        "Save",
        "Save Context",
        "Restore Context",
    ),
    "Interpart Links": (
        "Manage:",
        "Associativity Manager",
        "WAVE Interface Linker",
        "Product Interface",
        "Interpart Link Browser",
        "Relations Browser",
        "Interpart Navigator",
        "Load Interpart Data",
        "WAVE Relinker",
        "PMI:",
        "WAVE PMI Linker",
        "Synchronize:",
        "Synchronize Links",
    ),
    "Clearance": (
        "Clearance Set:",
        "Set",
        "Batch Analysis",
        "Copy",
        "Edit Set",
        "Delete",
        "Analysis:",
        "Report",
        "Store Component Visibility",
        "Save Report",
        "Summary",
        "Study Clearance Violations",
        "Restore Component Visibility",
        "Save Bookmark",
        "Nodes:",
        "Redraw Studied Nodes",
        "Reset All Nodes",
    ),
    "Explosions": (),
    "Sequence": (),
}

#: Dialog title of the component Properties window.
_COMPONENT_PROPERTIES_TITLE = "Component Properties"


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


class NavigatorRow:
    """One Assembly Navigator row read from OCR."""

    __slots__ = ("kind", "name", "text", "x", "y")

    def __init__(self, kind: str, name: str, text: str, x: int, y: int) -> None:
        self.kind = kind
        self.name = name
        self.text = text
        self.x = x
        self.y = y

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "NavigatorRow(%r, %r, y=%d)" % (self.kind, self.name, self.y)


class AssemblyNavigator:
    """The left-docked **Assembly Navigator** tree of NX 2606."""

    TITLE = ASSEMBLY_NAVIGATOR_TITLE

    def __init__(self, op: "NXOperator") -> None:
        self.op = op

    # ------------------------------------------------------------ visibility
    def _panel_open(self) -> bool:
        try:
            for line in self.op.ocr(full_screen=True):
                if "assembly navigator" in _plain(line.text).lower() and line.x < 300:
                    return True
        except Exception:
            pass
        return False

    def open(self) -> "AssemblyNavigator":
        if not self._panel_open():
            main = self.op.focus()
            dx, dy = _NAVIGATOR_RAIL[self.TITLE]
            self.op.click(int(main.rect.x + dx), int(main.rect.y + dy))
            self.op.wait(1.5)
        return self

    def close(self) -> None:
        if self._panel_open():
            main = self.op.focus()
            dx, dy = _NAVIGATOR_RAIL[self.TITLE]
            self.op.click(int(main.rect.x + dx), int(main.rect.y + dy))
            self.op.wait(1.0)

    # ----------------------------------------------------------------- rows
    def _region_lines(self) -> list["OcrLine"]:
        return [line for line in self.op.ocr(full_screen=True)
                if line.x < 330 and 195 < line.y < 470 and _plain(line.text)]

    def _classify(self, text: str) -> str:
        value = _clean(text)
        low = value.lower()
        if low.startswith("assembly navigator"):
            return "title"
        if low.startswith("descriptive part name") or low in ("inf", "info", "r.", "n."):
            return "header"
        if value == "Sections":
            return "sections"
        if value == "Constraints":
            return "constraints_folder"
        if low.startswith("preview") or low.startswith("dependencies"):
            return "footer"
        if re.match(r"^[A-Za-z]+( |\().*$", value) and (
                "distance" in low or "fix" in low or "touch" in low
                or "align" in low or "parallel" in low or "perpendicular" in low
                or "concentric" in low or "angle" in low or "bond" in low
                or "center" in low or "pattern" in low or "mirror" in low):
            return "constraint"
        if " x " in value or value.endswith(" x2") or value.endswith(" x 2"):
            return "component"
        return "component"

    def rows(self) -> list["NavigatorRow"]:
        """Parsed tree rows, top to bottom."""
        found: list[NavigatorRow] = []
        seen: set[tuple[str, str]] = set()
        for line in sorted(self._region_lines(), key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            kind = self._classify(value)
            if kind in ("title", "header", "footer"):
                continue
            name = _clean(value)
            if len(name) < 3:
                continue
            key = (name, str(int(line.y // 6)))
            if key in seen:
                continue
            seen.add(key)
            found.append(NavigatorRow(kind, name, value, int(line.x), int(line.y)))
        return found

    def row_names(self) -> list[str]:
        return [row.name for row in self.rows()]

    def row_line(self, name: str) -> "NavigatorRow":
        key = _label_key(name)
        for row in self.rows():
            if key and key in _label_key(row.name):
                return row
        # OCR frequently drops the parenthesised suffix of the root row, so a
        # reverse containment check is kept as a fallback.
        for row in self.rows():
            if key and _label_key(row.name) and _label_key(row.name) in key:
                return row
        raise LookupError("Assembly Navigator row %r not found" % name)

    def sections_row(self) -> "NavigatorRow":
        for row in self.rows():
            if row.kind == "sections":
                return row
        raise LookupError("Sections row not found in Assembly Navigator")

    def root_row(self) -> "NavigatorRow":
        sections = self.sections_row()
        for row in sorted(self.rows(), key=lambda item: item.y):
            if row.y > sections.y and row.kind in ("component", "root"):
                return row
        raise LookupError("root assembly row not found in Assembly Navigator")

    def constraints_folder_row(self) -> "NavigatorRow":
        for row in self.rows():
            if row.kind == "constraints_folder":
                return row
        raise LookupError("Constraints folder not found in Assembly Navigator")

    def components(self) -> list["NavigatorRow"]:
        root = self.root_row()
        return [row for row in sorted(self.rows(), key=lambda item: item.y)
                if row.y > root.y and row.kind == "component"]

    def component_names(self) -> list[str]:
        return [row.name for row in self.components()]

    def constraints(self) -> list["NavigatorRow"]:
        folder = self.constraints_folder_row()
        root = self.root_row()
        stop = min((row.y for row in self.rows()
                    if row.kind == "component" and row.y > folder.y),
                   default=folder.y + 200)
        return [row for row in sorted(self.rows(), key=lambda item: item.y)
                if folder.y < row.y < stop and row.kind == "constraint"]

    def constraint_rows(self) -> list["NavigatorRow"]:
        return self.constraints()

    # ------------------------------------------------------- expand / select
    def select(self, name: str, *, settle: float = 0.6) -> "NavigatorRow":
        row = self.row_line(name)
        self.op.click(int(row.x) + 30, int(row.y) + 9)
        self.op.wait(settle)
        return row

    def right_click(self, name: str, *, settle: float = 1.0) -> "NavigatorRow":
        row = self.row_line(name)
        self.op.right_click(int(row.x) + 40, int(row.y) + 9)
        self.op.wait(settle)
        return row

    def expand(self, name: str, *, settle: float = 0.8) -> None:
        """Select a row and open it with the Right arrow (or a double click)."""
        self.select(name)
        self.op.chord("right")
        self.op.wait(settle)

    def collapse(self, name: str, *, settle: float = 0.8) -> None:
        self.select(name)
        self.op.chord("left")
        self.op.wait(settle)

    # ---------------------------------------------------------- context menu
    def context_menu(self, name: str | None = None) -> list[str]:
        """Right-click a row (or the blank area when ``name`` is None)."""
        # Snapshot the tree rows BEFORE the menu covers part of the tree: the
        # menu labels would otherwise be mistaken for component rows.
        row_keys = set()
        for row in self.rows():
            row_keys.add(_key(row.name))
        if name is not None:
            self.right_click(name)
        else:
            main = self.op.focus()
            self.op.right_click(int(main.rect.x + 160), int(main.rect.y + 760))
            self.op.wait(1.0)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if line.x < 100 or line.x > 760:
                continue
            value = _plain(line.text)
            if not value or value in items:
                continue
            if line.y < 120 or line.y > 1000:
                continue
            if _key(value) in row_keys:
                continue
            if _key(value) in ("assemblynavigator", "descriptivepartname",
                               "positions", "components", "more", "inf",
                               "preview", "dependencies"):
                continue
            items.append(value)
        return items

    def context_action(self, name: str, action: str, *,
                       settle: float = 0.8) -> None:
        self.right_click(name)
        self.context_click_item(action, settle=settle)

    def context_click_item(self, action: str, *, settle: float = 0.8) -> None:
        """Click an item of the currently open navigator menu or submenu."""
        key = _label_key(action)
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            value = _label_key(line.text)
            if not key or key not in value or line.x < 100:
                continue
            self.op.move(*line.center)
            self.op.wait(0.3)
            self.op.click(*line.center)
            self.op.wait(settle)
            return
        self.op.chord("esc")
        raise LookupError("Assembly Navigator menu item %r not found" % action)

    def open_submenu(self, name: str, submenu: str, *,
                     settle: float = 0.8) -> list[str]:
        """Right-click a row, hover/click a submenu parent and read its items."""
        self.right_click(name)
        key = _label_key(submenu)
        parent = None
        for line in self.op.ocr(full_screen=True):
            if key and key in _label_key(line.text) and line.x > 100:
                parent = line
                break
        if parent is None:
            self.op.chord("esc")
            raise LookupError("submenu %r not found" % submenu)
        self.op.move(*parent.center)
        self.op.wait(0.8)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            if not value or value in items:
                continue
            if line.x < 100 or line.y < parent.y:
                continue
            if _key(value) in set(_key(x) for x in (submenu, name)):
                continue
            items.append(value)
        return items

    # ------------------------------------------------------- navigator options
    def options_menu(self) -> list[str]:
        """Open the blank-area menu (navigator options) and read its items."""
        items = self.context_menu(None)
        self.op.chord("esc")
        self.op.wait(0.3)
        return items

    def toggle_option(self, name: str, *, settle: float = 0.7) -> None:
        """Click a checkable blank-area option such as ``Include Constraints``."""
        self.context_menu(None)
        self.context_click_item(name, settle=settle)
        self.op.chord("esc")
        self.op.wait(0.3)

    def columns(self) -> list[str]:
        """Open ``Columns`` from the blank-area menu and return the catalog."""
        self.context_menu(None)
        key = _label_key("Columns")
        parent = None
        for line in self.op.ocr(full_screen=True):
            if _label_key(line.text) == key and line.x > 100:
                parent = line
                break
        if parent is None:
            self.op.chord("esc")
            raise LookupError("Columns submenu not found")
        self.op.move(*parent.center)
        self.op.wait(0.9)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            if not value or value in items:
                continue
            if line.x <= parent.x + 40:
                continue
            items.append(value)
        self.op.chord("esc")
        self.op.wait(0.3)
        return items

    # ------------------------------------------------------------ row actions
    def toggle_visibility(self, name: str, *, settle: float = 0.9) -> "NavigatorRow":
        """Click the row checkbox (checked = component shown in the viewport)."""
        row = self.row_line(name)
        self.op.click(int(row.x) - 15, int(row.y) + 9)
        self.op.wait(settle)
        return row

    def rename(self, name: str, new_name: str, *, settle: float = 0.8) -> None:
        self.context_action(name, "Rename", settle=0.4)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
        self.op.type_text(new_name)
        self.op.chord("enter")
        self.op.wait(settle)

    def properties(self, name: str) -> "Window":
        """Open the ``Component Properties`` window from a component row."""
        self.right_click(name)
        self.context_click_item("Properties", settle=0.4)
        for _ in range(12):
            self.op.wait(0.5)
            try:
                return self.op.find_window(_COMPONENT_PROPERTIES_TITLE,
                                           exact=True, timeout=1.5)
            except LookupError:
                continue
        raise LookupError("Component Properties window did not open")

    @staticmethod
    def properties_text(op: "NXOperator", window: "Window") -> list[str]:
        return [_plain(line.text) for line in op.ocr(window=window)]

    @staticmethod
    def close_properties(op: "NXOperator", window: "Window") -> None:
        window.focus()
        op.wait(0.3)
        for label in ("Cancel", "Close"):
            hit = next((line for line in op.ocr(window=window)
                        if _plain(line.text) == label), None)
            if hit is not None:
                op.click(*hit.center)
                op.wait(0.8)
                return
        op.chord("esc")
        op.wait(0.5)

    def preview(self, *, open: bool = True, settle: float = 0.8) -> None:
        self._toggle_footer("Preview", open, settle)

    def dependencies(self, *, open: bool = True, settle: float = 0.8) -> None:
        self._toggle_footer("Dependencies", open, settle)

    def _toggle_footer(self, label: str, open: bool, settle: float) -> None:
        lines = [line for line in self.op.ocr(full_screen=True)
                 if _plain(line.text) == label and line.x < 330]
        if len(lines) > 1:  # header + content label; treat presence as open
            pass
        if not lines:
            raise LookupError("%s accordion not found" % label)
        self.op.click(*lines[-1].center)
        self.op.wait(settle)


class AssembliesTab:
    """The **Assemblies** ribbon tab and its recorded command inventory."""

    TITLE = ASSEMBLIES_TAB_TITLE
    GROUPS = ASSEMBLIES_TAB_GROUPS
    MORE = ASSEMBLIES_TAB_MORE
    GALLERIES = {"Joints and Couplers": ASSEMBLY_JOINTS_GALLERY}

    def __init__(self, op: "NXOperator") -> None:
        self.op = op

    # ------------------------------------------------------------ activation
    def _application_enabled(self) -> bool:
        """Best-effort check of the title-bar Assemblies checkbox."""
        main = self.op.focus()
        try:
            from PIL import Image  # type: ignore
            import tempfile
            path = tempfile.mktemp(suffix=".png")
            self.op.screenshot_full(path)
            image = Image.open(path).convert("L")
            box = image.crop((int(main.rect.x + 1032),
                              int(main.rect.y + 168),
                              int(main.rect.x + 1046),
                              int(main.rect.y + 181)))
            dark = sum(1 for pixel in box.get_flattened_data() if pixel < 128)
            return dark > 30
        except Exception:
            return False

    def activate(self, *, settle: float = 1.2) -> "AssembliesTab":
        """Tick the title-bar Assemblies checkbox when needed, show the tab."""
        main = self.op.focus()
        self.op.click(int(main.rect.x + 1150), int(main.rect.y + 15))
        self.op.wait(1.0)
        label = None
        for line in self.op.ocr(full_screen=True):
            if _plain(line.text) == "Assemblies" and line.x > main.rect.x + 900:
                label = line
                break
        if label is not None and not self._application_enabled():
            self.op.click(int(label.x) - 20, int(label.y + label.height // 2))
            self.op.wait(0.8)
        self.op.click(int(main.rect.x + 1400), int(main.rect.y + 320))
        self.op.wait(settle)
        tab = next((line for line in self.op.ocr(full_screen=True)
                    if _plain(line.text) == "Assemblies"
                    and line.y < main.rect.y + 70), None)
        if tab is not None:
            self.op.click(*tab.center)
            self.op.wait(settle)
        return self

    # --------------------------------------------------------------- ribbons
    def visible_commands(self) -> list[str]:
        """Ribbon labels currently drawn (OCR, y above the group captions)."""
        main = self.op.focus()
        known = []
        for lines in self.GROUPS.values():
            known.extend(lines)
        keys = {_label_key(name): name for name in known}
        found: list[str] = []
        for line in self.op.ocr(full_screen=True):
            if not (main.rect.y + 50 < line.y < main.rect.y + 140):
                continue
            name = keys.get(_label_key(line.text))
            if name and name not in found:
                found.append(name)
        return found

    def groups(self) -> list[str]:
        main = self.op.focus()
        found: list[str] = []
        for line in self.op.ocr(full_screen=True):
            if not (main.rect.y + 125 < line.y < main.rect.y + 150):
                continue
            value = _clean(line.text)
            if value in self.GROUPS and value not in found:
                found.append(value)
        return found

    def commands(self, group: str | None = None) -> list[str]:
        if group is not None:
            if group not in self.GROUPS:
                raise KeyError("unknown Assemblies group: %r" % group)
            return list(self.GROUPS[group])
        result: list[str] = []
        for names in self.GROUPS.values():
            result.extend(names)
        return result

    def more_menu(self, group: str, *, settle: float = 1.0) -> list[str]:
        """Click the ``More`` dropdown of a group and read its items."""
        group = self._canonical_group(group)
        caption = None
        main = self.op.focus()
        for line in self.op.ocr(full_screen=True):
            if _plain(line.text) == group and main.rect.y + 125 < line.y < main.rect.y + 150:
                caption = line
                break
        if caption is None:
            raise LookupError("group caption %r not found on the ribbon" % group)
        more = None
        for line in self.op.ocr(full_screen=True):
            if _plain(line.text) == "More" and abs(line.x - caption.x) < 140 \
                    and main.rect.y + 90 < line.y < main.rect.y + 120:
                more = line
                break
        if more is None:
            raise LookupError("More button for group %r not found" % group)
        self.op.click(*more.center)
        self.op.wait(settle)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            if not value or value in items:
                continue
            if line.y < main.rect.y + 150:
                continue
            if line.x < caption.x - 60:
                continue
            items.append(value)
        self.op.chord("esc")
        self.op.wait(0.3)
        return items

    def _canonical_group(self, group: str) -> str:
        key = _label_key(group)
        for name in self.GROUPS:
            if _label_key(name) == key or _label_key(name).startswith(key) \
                    or key.startswith(_label_key(name)):
                return name
        matches = [name for name in self.GROUPS if key in _label_key(name)]
        if len(matches) == 1:
            return matches[0]
        raise KeyError("unknown Assemblies group: %r" % group)

    def gallery(self, name: str = "Joints and Couplers", *,
                settle: float = 1.0) -> list[str]:
        """Open a split-button gallery and read its tiles."""
        self.click_command(name, settle=settle)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            if value and value not in items:
                key = _label_key(value)
                if any(key == _label_key(item) for item in ASSEMBLY_JOINTS_GALLERY):
                    items.append(next(item for item in ASSEMBLY_JOINTS_GALLERY
                                      if _label_key(item) == key))
        self.op.chord("esc")
        self.op.wait(0.3)
        return items

    def click_command(self, name: str, *, settle: float = 1.5) -> bool:
        """Click a visible ribbon label, falling back to Ctrl+Space search."""
        main = self.op.focus()
        key = _label_key(name)
        for line in self.op.ocr(full_screen=True):
            if _label_key(line.text) == key and \
                    main.rect.y + 50 < line.y < main.rect.y + 140:
                self.op.click(*line.center)
                self.op.wait(settle)
                return True
        self.op.invoke_search_command(name)
        self.op.wait(settle)
        return True

    def close_command(self, *, settle: float = 0.8) -> bool:
        """Close the topmost command dialog with Cancel / Close."""
        from .window import windows
        for window in windows():
            title = window.title or ""
            if not title or "Designcenter" in title or "AI-CAD" in title:
                continue
            try:
                window.focus()
                self.op.wait(0.3)
                for line in self.op.ocr(window=window):
                    if _plain(line.text) in ("Cancel", "Close", "OK"):
                        self.op.click(*line.center)
                        self.op.wait(settle)
                        return True
                self.op.chord("esc")
                self.op.wait(0.4)
            except Exception:
                continue
        return False
