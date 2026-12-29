"""Objects for the NX 2606 **file / PMI-view** UI (nx-must issue #1007).

NX stores a part, an assembly and a drawing in the same ``*.prt`` container;
what differs is the *content* of the file and the application that opens it:

* a **model** ``*.prt`` is created from the ``Model`` template (Type
  ``Modeling``, Relationship ``Stand-alone``);
* an **assembly** ``*.prt`` is created from the ``Assembly`` template (Type
  ``Assemblies``, Relationship ``Stand-alone``) and only *references* its
  components: the component parts stay separate ``*.prt`` files that are
  loaded through :class:`AssemblyLoadOptionsDialog` (Part Versions
  ``From Folder``, Scope ``All Components``, Option ``Minimally Load -
  Lightweight`` ...), and ``File > Save`` "saves the work part and any
  modified components" while ``Save Work Part Only`` saves only the work part;
* a **drawing** ``*.prt`` is created from the ``Drawing`` template (Type
  ``Drawing``, Relationship ``Reference Existing Part``): the ``New`` dialog
  asks for the ``Part to Create a Drawing of`` and the file opens in the
  Drafting application (``Designcenter Drafting``);
* **PMI** is stored in the part and shown per *model view*: the **MBD
  Navigator** lists ``Model Views`` (the ``Standard`` set contains Back /
  Bottom / Front / Isometric / Left / Right / Top / Trimetric; the active
  view is marked ``(Work, Displayed)``) and the ``PMI`` folder.  Adding a view
  (``Model Views > Add View``) switches to the new view, in which the PMI is
  not displayed until the view that owns the annotation is activated again.
  The ``PMI`` tab holds the annotation/dimension/tool groups and the ``PMI``
  node context menu offers ``Hide`` / ``Delete`` / ``Suppress...``.

The objects below wrap the real UI (OCR + pointer/keyboard), no NX SDK is
used::

    op = NXOperator("Designcenter Modeling")
    menu = FileMenu(op).open()
    menu.items()                      # ['New...', 'Open...', ..., 'Properties', ...]
    menu.submenu("Save")              # ['Save', 'Save Work Part Only', ...]
    new = menu.open_new()             # NewFileDialog
    new.select_tab("Drawing")
    new.templates()                   # ['A0 - Size', ..., 'Blank']
    new.select_template("A3 - Size")
    new.set_name("nx_fp_drawing.prt")
    new.cancel()

    props = FileMenu(op).open().open_properties()
    props.select_tab("Part File")
    props.part_file()["Part File Format"]   # 'NX 2606'

    nav = MbdNavigator(op).open()
    nav.expand("Model Views")
    nav.activate_view("Trimetric")
    nav.context_menu("Dimension")     # ['Hide', 'Delete', 'Suppress...']
"""

from __future__ import annotations

import re
from typing import Iterable, Sequence

from .window import Window

__all__ = [
    "FILE_MENU_ITEMS",
    "FILE_SAVE_ITEMS",
    "FILE_CLOSE_ITEMS",
    "FILE_PREFERENCES_ITEMS",
    "NEW_CATEGORY_TABS",
    "NEW_MODEL_TEMPLATES",
    "NEW_DRAWING_TEMPLATES",
    "OPEN_FILE_TYPE",
    "PART_PROPERTY_TABS",
    "PART_FILE_FIELDS",
    "ASSEMBLY_LOAD_GROUPS",
    "ASSEMBLY_LOAD_SCOPES",
    "ASSEMBLY_PART_VERSIONS",
    "ASSEMBLY_LOAD_OPTION",
    "MBD_NAVIGATOR_TITLE",
    "MBD_STANDARD_VIEWS",
    "MBD_MODEL_VIEWS_MENU",
    "MBD_PMI_MENU",
    "MBD_PMI_ENTRIES",
    "parse_file_menu",
    "parse_submenu",
    "parse_templates",
    "parse_part_file_table",
    "parse_navigator_rows",
    "FileMenu",
    "NewFileDialog",
    "OpenFileDialog",
    "AssemblyLoadOptionsDialog",
    "PartPropertiesDialog",
    "MbdNavigator",
    "MbdView",
]

#: File menu items of the modeling application (NX 2606, English UI).
FILE_MENU_ITEMS = (
    "New...",
    "Open...",
    "Close",
    "Save",
    "Preferences",
    "Print...",
    "Plot...",
    "Share",
    "Import",
    "Export",
    "Utilities",
    "Execute",
    "Properties",
    "Help",
    "Exit",
)

#: ``File > Save`` submenu.  The tooltips were captured too:
#: * Save - "Saves the work part and any modified components."
#: * Save Work Part Only - "Saves only the work part."
#: * Save As... - "Saves the work part under a different name."
#: * Save All - "Saves all modified parts and all top level assembly parts."
#: * Save Bookmark... - saves the assembly context (visibility, load options,
#:   component groups) in a bookmark file.
FILE_SAVE_ITEMS = (
    "Save",
    "Save Work Part Only",
    "Save As...",
    "Save All",
    "Save Bookmark...",
    "Save Options...",
)

#: ``File > Close`` submenu.
FILE_CLOSE_ITEMS = (
    "Selected Parts...",
    "All Parts",
    "Save and Close",
    "Save As and Close...",
    "Save All and Close",
    "Save All and Exit",
    "Close and Reopen Selected Parts...",
    "Close and Reopen All Modified Parts",
)

#: ``File > Preferences`` submenu.
FILE_PREFERENCES_ITEMS = (
    "Modeling...",
    "Assembly Load Options...",
    "PMI...",
    "Assemblies...",
)

#: Category tabs of the New dialog (NX 2606 order).
NEW_CATEGORY_TABS = (
    "Model",
    "Route",
    "DMU",
    "Drawing",
    "Layout",
    "Simulation",
    "Additive Manufacturing",
    "Machining Line Planner",
    "Manufacturing",
)

#: Templates listed under the ``Model`` category.
NEW_MODEL_TEMPLATES = (
    "Model",
    "Assembly",
    "Shape Studio",
    "Sheet Metal",
    "Flexible Printed Circuit Design",
    "Molded Part Design",
    "PCB Exchange",
    "Blank",
)

#: Templates listed under the ``Drawing`` category.
NEW_DRAWING_TEMPLATES = (
    "A0 - Size",
    "A1 - Size",
    "A2 - Size",
    "A3 - Size",
    "A4 - Size",
    "Blank",
)

#: The only file type accepted by the Open dialog's file-type combo.
OPEN_FILE_TYPE = "Part Files (*.prt)"

#: Tabs of the Displayed Part Properties window.
PART_PROPERTY_TABS = ("Attributes", "Displayed Part", "Mass", "Part File", "Preview")

#: Rows of the Displayed Part Properties > Part File tab.
PART_FILE_FIELDS = (
    "Header Status",
    "Header Description",
    "Machine Format",
    "File Compression",
    "Part File Format",
    "Part File Type",
    "Creation Date",
    "Creation Time",
)

#: Groups of the Assembly Load Options dialog (from the Open dialog's
#: ``Options...`` button or ``File > Preferences > Assembly Load Options...``).
ASSEMBLY_LOAD_GROUPS = (
    "Part Versions",
    "Scope",
    "Load Behavior",
    "Reference Sets",
    "Bookmark Restore Options",
    "Saved Load Options",
)

#: Scope > Load values (the default is ``All Components``).
ASSEMBLY_LOAD_SCOPES = ("All Components", "No Components")

#: Part Versions > Load values (the default is ``From Folder``).
ASSEMBLY_PART_VERSIONS = ("From Folder", "As Saved")

#: Scope > Option values (the default is ``Minimally Load - Lightweight``).
ASSEMBLY_LOAD_OPTION = ("Minimally Load - Lightweight", "Fully Load")

#: Title drawn in the left-docked MBD Navigator.
MBD_NAVIGATOR_TITLE = "MBD Navigator"

#: Views of the ``Standard`` view set of the PMI fixture (NX 2606 order).
MBD_STANDARD_VIEWS = (
    "Back",
    "Bottom",
    "Front",
    "Isometric",
    "Left",
    "Right",
    "Top",
    "Trimetric",
)

#: Context menu of the ``Model Views`` folder.
MBD_MODEL_VIEWS_MENU = (
    "Add View",
    "Add View Set...",
    "New Folder",
    "Organize By",
)

#: Context menu of a PMI annotation (e.g. ``Dimension``) or the PMI folder.
MBD_PMI_MENU = ("Hide", "Delete", "Suppress...")

#: PMI entries captured on the ``nx_pmi_rapid_manual.prt`` fixture.
MBD_PMI_ENTRIES = ("Supplemental Geometry", "Annotation", "Dimension")

_PMI_KEY = re.compile(r"\s+")


def _key(text: str) -> str:
    return _PMI_KEY.sub("", text or "").lower()


def _line_center(line):
    center = getattr(line, "center", None)
    if center is not None:
        return center
    return (line.x + line.width / 2.0, line.y + line.height / 2.0)


def _match(text: str, catalog: Sequence[str]) -> str | None:
    """Return the catalog item an OCR line stands for (exact, whitespace-insensitive)."""
    k = _key(text)
    for item in catalog:
        if k == _key(item):
            return item
    return None


def _match_prefix(text: str, catalog: Sequence[str]) -> str | None:
    """Like :func:`_match` but tolerates a truncated label (e.g. clipped OCR)."""
    item = _match(text, catalog)
    if item is not None:
        return item
    k = _key(text)
    for candidate in catalog:
        if k and (k.startswith(_key(candidate)) or (len(k) >= 3 and _key(candidate).startswith(k))):
            return candidate
    return None


def _in_box(line, rect) -> bool:
    x, y = _line_center(line)
    return rect.x <= x <= rect.x + rect.width and rect.y <= y <= rect.y + rect.height


def parse_file_menu(lines: Iterable) -> list[str]:
    """Names of the File menu items recognised in ``lines`` (display order)."""
    return _ordered_matches(lines, FILE_MENU_ITEMS)


def parse_submenu(lines: Iterable, catalog: Sequence[str]) -> list[str]:
    """Names of a submenu catalog recognised in ``lines`` (display order)."""
    return _ordered_matches(lines, catalog)


def _ordered_matches(lines: Iterable, catalog: Sequence[str]) -> list[str]:
    """Exact catalog matches de-duplicated and ordered top-to-bottom, left-to-right."""
    hits = []
    for line in lines:
        item = _match(line.text, catalog)
        if item is not None:
            x, y = _line_center(line)
            hits.append((y, x, item))
    found: list[str] = []
    for _, _, item in sorted(hits, key=lambda hit: (hit[0], hit[1])):
        if item not in found:
            found.append(item)
    return found


def parse_templates(lines: Iterable, catalog: Sequence[str]) -> list[str]:
    """Template rows recognised in ``lines`` (display order)."""
    return parse_submenu(lines, catalog)


def parse_part_file_table(lines: Iterable) -> dict[str, str]:
    """Parse the two-column ``Part File`` table (label -> right-column value).

    OCR returns each cell as its own line; the value is the line on the same
    row whose centre is to the right of the label.  Missing values are omitted.
    """
    rows = list(lines)
    result: dict[str, str] = {}
    for line in rows:
        field = _match(line.text, PART_FILE_FIELDS)
        if field is None or field in result:
            continue
        lx, ly = _line_center(line)
        best = None
        for other in rows:
            if other is line:
                continue
            ox, oy = _line_center(other)
            if ox <= lx + 10 or abs(oy - ly) > 10:
                continue
            if _match(other.text, PART_FILE_FIELDS) is not None:
                continue
            if best is None or ox < best[0]:
                best = (ox, other.text)
        if best is not None:
            result[field] = best[1].strip()
    return result


def parse_navigator_rows(lines: Iterable, rect) -> list[str]:
    """Tree-row labels inside ``rect`` (header / panel-chrome rows removed)."""
    skip = {
        "name", "source", "status", "dependencies", "details", "parameter",
        "value", "preview", "input",
    }
    rows: list[str] = []
    for line in lines:
        if not _in_box(line, rect):
            continue
        text = line.text.strip()
        if not text or _key(text) in skip:
            continue
        if text not in rows:
            rows.append(text)
    return rows


class FileMenu:
    """The **File** tab of the NX 2606 ribbon ("≡ Menu" style backdrop)."""

    TAB = "File"

    def __init__(self, op):
        self.op = op

    # -- opening / closing -------------------------------------------------
    def tab_line(self):
        for line in self.op.ocr(full_screen=True):
            if _key(line.text) == "file" and line.center[1] < self.op.target.rect.y + 80:
                return line
        return None

    def open(self) -> "FileMenu":
        line = self.tab_line()
        if line is None:
            raise LookupError("NX File tab not found")
        self.op.click(*line.center)
        self.op.wait(1.0)
        return self

    def close(self) -> "FileMenu":
        self.op.key("escape")
        self.op.wait(0.3)
        # the File tab is a toggle: a second File click closes it as well
        if self.items():
            self.op.click(30, self.op.target.rect.y + 55)
            self.op.wait(0.5)
        return self

    # -- reading -----------------------------------------------------------
    def _panel_lines(self) -> list:
        main = self.op.target
        return [
            line for line in self.op.ocr(full_screen=True)
            if line.center[0] < main.rect.x + 650
            and main.rect.y + 40 < line.center[1] < main.rect.y + 720
        ]

    def items(self) -> list[str]:
        return parse_file_menu(self._panel_lines())

    def submenu(self, item: str) -> list[str]:
        line = self._find(item)
        if line is None:
            raise LookupError("File menu item not found: %r" % (item,))
        self.op.move(*line.center)
        self.op.wait(1.0)
        catalog = _SUBMENUS.get(item)
        if catalog is None:
            return []
        return parse_submenu(self._panel_lines(), catalog)

    def _find(self, item: str):
        for line in self._panel_lines():
            if _match(line.text, FILE_MENU_ITEMS) == item:
                return line
        return None

    # -- actions -----------------------------------------------------------
    def choose(self, *path: str) -> "FileMenu":
        """Follow a menu path, e.g. ``choose("Save", "Save As...")``."""
        if not path:
            raise ValueError("choose() needs at least one item")
        self.open()
        first = path[0]
        if len(path) == 1:
            line = self._find(first)
            if line is None:
                raise LookupError("File menu item not found: %r" % (first,))
            self.op.click(*line.center)
            self.op.wait(0.8)
            return self
        line = self._find(first)
        if line is None:
            raise LookupError("File menu item not found: %r" % (first,))
        self.op.move(*line.center)
        self.op.wait(1.0)
        second = path[1]
        catalog = _SUBMENUS.get(first, ())
        for sub in self._panel_lines():
            if _match(sub.text, catalog) == second:
                self.op.click(*sub.center)
                self.op.wait(0.8)
                return self
        raise LookupError("submenu item not found: %r > %r" % (first, second))

    def open_new(self) -> "NewFileDialog":
        """``File > New...`` and return the New dialog."""
        self.choose("New...")
        window = self.op.find_window("New", exact=True, timeout=15.0)
        return NewFileDialog(self.op, window)

    def open_open(self) -> "OpenFileDialog":
        """``File > Open...`` and return the Open dialog."""
        self.choose("Open...")
        window = self.op.find_window("Open", exact=True, timeout=15.0)
        return OpenFileDialog(self.op, window)

    def open_properties(self) -> "PartPropertiesDialog":
        """``File > Properties`` and return the Displayed Part Properties window."""
        self.choose("Properties")
        window = self.op.find_window("Displayed Part Properties", exact=True, timeout=10.0)
        return PartPropertiesDialog(self.op, window)


_SUBMENUS = {
    "Save": FILE_SAVE_ITEMS,
    "Close": FILE_CLOSE_ITEMS,
    "Preferences": FILE_PREFERENCES_ITEMS,
}


class _Dialog:
    def __init__(self, op, window: Window):
        self.op = op
        self.window = window

    def _lines(self):
        return self.op.ocr(window=self.window)

    def _find(self, text: str, catalog: Sequence[str] | None = None):
        catalog = catalog if catalog is not None else (text,)
        item = _match(text, catalog) if catalog else text
        for line in self._lines():
            if _match_prefix(line.text, catalog) == item:
                return line
        for line in self._lines():
            if _key(text) in _key(line.text):
                return line
        return None

    def _button(self, label: str):
        for line in self._lines():
            if _key(line.text) == _key(label):
                return line
        return None

    def focus(self) -> None:
        self.window.focus()
        self.op.wait(0.3)


class NewFileDialog(_Dialog):
    """The NX **New** dialog (model / assembly / drawing templates)."""

    CATALOG = NEW_MODEL_TEMPLATES + NEW_DRAWING_TEMPLATES
    FIELD_TITLES = ("New File Name", "Part to Reference", "Part to Create a Drawing of")

    def tabs(self) -> list[str]:
        return parse_submenu(
            [line for line in self._lines() if line.center[1] < self.window.rect.y + 130],
            NEW_CATEGORY_TABS,
        )

    def select_tab(self, name: str) -> "NewFileDialog":
        line = self._find(name, NEW_CATEGORY_TABS)
        if line is None:
            raise LookupError("New dialog tab not found: %r" % (name,))
        self.op.click(*line.center)
        self.op.wait(1.2)
        return self

    def templates(self) -> list[str]:
        return parse_templates(
            [line for line in self._lines() if line.center[0] < self.window.rect.x + 240],
            self.CATALOG,
        )

    def select_template(self, name: str) -> "NewFileDialog":
        line = self._find(name, self.CATALOG)
        if line is None:
            raise LookupError("New template not found: %r" % (name,))
        self.op.click(*line.center)
        self.op.wait(1.2)
        return self

    def properties(self) -> dict[str, str]:
        """Properties panel (Name / Type / Units / Relationship / Description)."""
        result: dict[str, str] = {}
        keys = ("Name", "Type", "Units", "Description")
        rows = self._lines()
        for line in rows:
            text = line.text.strip()
            for key in keys:
                if text.startswith(key + ":") and key not in result:
                    result[key] = text[len(key) + 1:].strip()
        for line in rows:
            if line.text.strip().startswith("Relationship:"):
                result["Relationship"] = line.text.split(":", 1)[1].strip()
        return result

    def _field_value_line(self, title: str):
        rows = self._lines()
        anchor = next((l for l in rows if _key(l.text) == _key(title)), None)
        if anchor is None:
            return None
        same_row = [
            l for l in rows
            if l is not anchor and abs(l.center[1] - anchor.center[1]) <= 10
            and l.center[0] > anchor.center[0] + 20
        ]
        if not same_row:
            return None
        return min(same_row, key=lambda l: l.center[0])

    def name(self) -> str:
        line = self._field_value_line("Name")
        return line.text.strip() if line is not None else ""

    def set_name(self, text: str) -> "NewFileDialog":
        self.focus()
        self.op.click(self.window.rect.x + 150, self.window.rect.y + 584)
        self.op.wait(0.3)
        self.op.chord("ctrl+a")
        self.op.type_text(text)
        self.op.wait(0.3)
        return self

    def folder(self) -> str:
        line = self._field_value_line("Folder")
        return line.text.strip() if line is not None else ""

    def set_folder(self, text: str) -> "NewFileDialog":
        self.focus()
        self.op.click(self.window.rect.x + 250, self.window.rect.y + 618)
        self.op.wait(0.3)
        self.op.chord("ctrl+a")
        self.op.type_text(text)
        self.op.wait(0.4)
        return self

    def reference_part(self) -> str:
        """The ``Part to Reference`` / ``Part to Create a Drawing of`` value."""
        rows = self._lines()
        for title in self.FIELD_TITLES[1:]:
            anchor = next((l for l in rows if _key(l.text) == _key(title)), None)
            if anchor is None:
                continue
            below = [l for l in rows if l.center[1] > anchor.center[1] + 5]
            if below:
                row_y = min(l.center[1] for l in below)
                row = [l for l in below if abs(l.center[1] - row_y) <= 10]
                return max(row, key=lambda l: l.center[0]).text.strip()
        return ""

    def ok(self) -> None:
        button = self._button("OK")
        if button is None:
            raise LookupError("New dialog has no OK button")
        self.op.click(*button.center)
        self.op.wait(3.0)

    def cancel(self) -> None:
        button = self._button("Cancel")
        if button is None:
            raise LookupError("New dialog has no Cancel button")
        self.op.click(*button.center)
        self.op.wait(1.0)


class OpenFileDialog(_Dialog):
    """The NX **Open** dialog (only ``Part Files (*.prt)`` by default)."""

    def file_type(self) -> str:
        for line in self._lines():
            text = line.text.strip()
            if "Part Files" in text or _key(text) == _key(OPEN_FILE_TYPE):
                return text
        return ""

    def file_types(self) -> list[str]:
        """Open the file-type combo and return the listed filters."""
        line = next((l for l in self._lines() if "Part Files" in l.text), None)
        if line is None:
            return []
        self.op.click(line.center[0] + 120, line.center[1])
        self.op.wait(1.0)
        types = [
            l.text.strip() for l in self.op.ocr(full_screen=True)
            if l.text.strip() and l.center[0] > self.window.rect.x + 400
            and l.center[1] > self.window.rect.y + 300
        ]
        self.op.key("escape")
        self.op.wait(0.4)
        return types

    def navigate_to(self) -> str:
        line = next((l for l in self._lines() if "Navigate to" in l.text), None)
        if line is None:
            return ""
        below = [l for l in self._lines() if l.center[1] > line.center[1] - 4
                 and abs(l.center[1] - line.center[1]) < 25 and l.center[0] > line.center[0] + 30]
        return below[0].text.strip() if below else ""

    def set_file_name(self, text: str) -> "OpenFileDialog":
        self.focus()
        self.op.click(self.window.rect.x + 500, self.window.rect.y + self.window.rect.height - 80)
        self.op.wait(0.3)
        self.op.chord("ctrl+a")
        self.op.type_text(text)
        self.op.wait(0.3)
        return self

    def options(self) -> "AssemblyLoadOptionsDialog":
        """``Options...`` opens the Assembly Load Options window."""
        line = next((l for l in self._lines() if "option" in l.text.lower()), None)
        if line is None:
            raise LookupError("Open dialog has no Options... button")
        self.op.click(*line.center)
        self.op.wait(2.0)
        window = self.op.find_window("Assembly Load Options", exact=True, timeout=10.0)
        return AssemblyLoadOptionsDialog(self.op, window)

    def ok(self) -> None:
        button = self._button("OK")
        if button is None:
            raise LookupError("Open dialog has no OK button")
        self.op.click(*button.center)
        self.op.wait(3.0)

    def cancel(self) -> None:
        button = self._button("Cancel")
        if button is None:
            raise LookupError("Open dialog has no Cancel button")
        self.op.click(*button.center)
        self.op.wait(1.0)


class AssemblyLoadOptionsDialog(_Dialog):
    """``Assembly Load Options`` (Open dialog ``Options...`` or File > Preferences)."""

    def groups(self) -> list[str]:
        return parse_submenu(self._lines(), ASSEMBLY_LOAD_GROUPS)

    def expand(self, group: str) -> "AssemblyLoadOptionsDialog":
        line = self._find(group, ASSEMBLY_LOAD_GROUPS)
        if line is None:
            raise LookupError("load option group not found: %r" % (group,))
        self.op.click(*line.center)
        self.op.wait(1.0)
        return self

    def values(self) -> dict[str, str]:
        """Current Part Versions / Scope / Option values as displayed."""
        rows = self._lines()
        result: dict[str, str] = {}
        for key, catalog in (
            ("Part Versions", ASSEMBLY_PART_VERSIONS),
            ("Scope", ASSEMBLY_LOAD_SCOPES),
            ("Option", ASSEMBLY_LOAD_OPTION),
        ):
            for line in rows:
                item = _match_prefix(line.text, catalog)
                if item is not None:
                    result[key] = item
                    break
        for line in rows:
            if _key(line.text) == "loadinterpartdata":
                result["Load Interpart Data"] = "checked" if line.center[1] else ""
        return result

    def ok(self) -> None:
        button = self._button("OK")
        if button is None:
            raise LookupError("Assembly Load Options has no OK button")
        self.op.click(*button.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        button = self._button("Cancel")
        if button is None:
            raise LookupError("Assembly Load Options has no Cancel button")
        self.op.click(*button.center)
        self.op.wait(1.0)


class PartPropertiesDialog(_Dialog):
    """**Displayed Part Properties** (Attributes / Displayed Part / Mass / Part File / Preview)."""

    def tabs(self) -> list[str]:
        return parse_submenu(
            [line for line in self._lines() if line.center[1] < self.window.rect.y + 80],
            PART_PROPERTY_TABS,
        )

    def select_tab(self, name: str) -> "PartPropertiesDialog":
        line = self._find(name, PART_PROPERTY_TABS)
        if line is None:
            raise LookupError("properties tab not found: %r" % (name,))
        self.op.click(*line.center)
        self.op.wait(1.0)
        return self

    def part_file(self) -> dict[str, str]:
        """The Part File table of the displayed part (after selecting that tab)."""
        return parse_part_file_table(self._lines())

    def ok(self) -> None:
        button = self._button("OK")
        if button is None:
            raise LookupError("Part Properties has no OK button")
        self.op.click(*button.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        button = self._button("Cancel")
        if button is None:
            raise LookupError("Part Properties has no Cancel button")
        self.op.click(*button.center)
        self.op.wait(1.0)


class MbdView:
    """One row of the MBD Navigator's ``Model Views`` tree."""

    def __init__(self, name: str, active: bool = False):
        self.name = name
        self.active = active

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return "MbdView(%r, active=%r)" % (self.name, self.active)

    def __eq__(self, other) -> bool:
        return isinstance(other, MbdView) and (self.name, self.active) == (other.name, other.active)


class MbdNavigator:
    """The left-docked **MBD Navigator** (Model Views + PMI folders)."""

    TITLE = MBD_NAVIGATOR_TITLE

    #: rail offsets inside the main window (matches NXOperator's calibrated table)
    RAIL = (32, 478)

    def __init__(self, op):
        self.op = op

    # -- opening -----------------------------------------------------------
    def _title_line(self):
        main = self.op.target
        for line in self.op.ocr(full_screen=True):
            if _key(line.text) == _key(self.TITLE) and line.center[0] < main.rect.x + 300:
                return line
        return None

    def open(self) -> "MbdNavigator":
        if self._title_line() is None:
            main = self.op.target
            self.op.click(main.rect.x + self.RAIL[0], main.rect.y + self.RAIL[1])
            self.op.wait(1.5)
        return self

    def close(self) -> "MbdNavigator":
        self.op.click(self.op.target.rect.x + self.RAIL[0], self.op.target.rect.y + self.RAIL[1])
        self.op.wait(1.0)
        return self

    # -- reading -----------------------------------------------------------
    def _panel_lines(self):
        main = self.op.target
        return [
            line for line in self.op.ocr(full_screen=True)
            if line.center[0] < main.rect.x + 340
            and main.rect.y + 215 < line.center[1] < main.rect.y + 820
        ]

    def tree(self) -> list[str]:
        """All tree rows currently drawn (including folders, in display order)."""
        main = self.op.target
        rect = type("_R", (), {})()
        rect.x, rect.y = main.rect.x, main.rect.y + 215
        rect.width, rect.height = 340, 605
        return parse_navigator_rows(self._panel_lines(), rect)

    def views(self) -> list[MbdView]:
        """The standard PMI model views that are currently listed."""
        found = []
        for line in self._panel_lines():
            item = _match_prefix(line.text, MBD_STANDARD_VIEWS)
            if item is not None:
                found.append(MbdView(item, "work" in _key(line.text) or "displayed" in _key(line.text)))
        return found

    def _find(self, name: str, catalog: Sequence[str] | None = None):
        catalog = catalog if catalog is not None else MBD_STANDARD_VIEWS + (
            "Model Views", "Standard", "User Defined", "PMI",
        )
        for line in self._panel_lines():
            if _match_prefix(line.text, catalog) == name:
                return line
        for line in self._panel_lines():
            if _key(name) in _key(line.text):
                return line
        return None

    def expand(self, name: str) -> "MbdNavigator":
        line = self._find(name)
        if line is None:
            raise LookupError("MBD navigator node not found: %r" % (name,))
        self.op.click(*line.center)
        self.op.wait(0.4)
        self.op.key("right")
        self.op.wait(1.0)
        return self

    def collapse(self, name: str) -> "MbdNavigator":
        line = self._find(name)
        if line is None:
            raise LookupError("MBD navigator node not found: %r" % (name,))
        self.op.click(*line.center)
        self.op.wait(0.4)
        self.op.key("left")
        self.op.wait(1.0)
        return self

    def context_menu(self, name: str) -> list[str]:
        line = self._find(name)
        if line is None:
            raise LookupError("MBD navigator node not found: %r" % (name,))
        self.op.right_click(*line.center)
        self.op.wait(1.0)
        lines = self.op.ocr(full_screen=True)
        items = parse_submenu(lines, MBD_MODEL_VIEWS_MENU)
        if not items:
            items = parse_submenu(lines, MBD_PMI_MENU)
        return items

    # -- actions -----------------------------------------------------------
    def add_view(self) -> "MbdNavigator":
        """``Model Views > Add View``: saves the current orientation as a new view."""
        items = self.context_menu("Model Views")
        if "Add View" not in items:
            raise LookupError("Add View not in the Model Views menu")
        line = next(l for l in self.op.ocr(full_screen=True)
                    if _key(l.text) == _key("Add View"))
        self.op.click(*line.center)
        self.op.wait(2.0)
        return self

    def activate_view(self, name: str) -> "MbdNavigator":
        """Double-click a model view row to make it the active view."""
        line = self._find(name)
        if line is None:
            raise LookupError("model view not found: %r" % (name,))
        self.op.double_click(*line.center)
        self.op.wait(2.0)
        return self

    def toggle_view_visibility(self, name: str) -> "MbdNavigator":
        """Right-click a view and choose ``Hide``/``Show`` when offered."""
        items = self.context_menu(name)
        action = "Hide" if "Hide" in items else ("Show" if "Show" in items else None)
        if action is None:
            raise LookupError("no Hide/Show action for view %r: %r" % (name, items))
        line = next(l for l in self.op.ocr(full_screen=True)
                    if _key(l.text) == _key(action))
        self.op.click(*line.center)
        self.op.wait(1.0)
        return self

    def hide_pmi(self, name: str) -> "MbdNavigator":
        """Right-click a PMI entry and choose ``Hide``."""
        items = self.context_menu(name)
        if "Hide" not in items:
            raise LookupError("Hide not in the PMI menu: %r" % (items,))
        line = next(l for l in self.op.ocr(full_screen=True)
                    if _key(l.text) == _key("Hide"))
        self.op.click(*line.center)
        self.op.wait(1.0)
        return self

    def pmi_visible(self, needle: str) -> bool:
        """True when ``needle`` (e.g. a dimension value) is drawn on screen."""
        return any(needle in line.text for line in self.op.ocr(full_screen=True))
