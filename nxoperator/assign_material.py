"""Objects for the NX 2606 **Assign Material** command.

The command lives in **Tools > Utilities > Assign Materials** (the ribbon label
is split over two lines, ``Assign`` / ``Materials``).  This build also exposes
it from the Ctrl+Space command search as ``Assign Materials``.  The floating
window is titled ``Assign Material`` and is 999 px wide on the 1832x1026
documentation desktop.

The dialog has four groups:

* **Bodies** - one ``Select Body (n)`` pick row, **Advanced Selection** with
  the two bulk buttons ``Bodies Without Assigned Material`` and ``All Bodies``.
* **Material List** - display mode (``Library Materials`` / ``Local Materials``
  / ``Show Shortcuts``), the **Libraries** tree with the three MatML libraries
  and the **Materials** table (``Name`` / ``Used`` / ``Category`` /
  ``Library``).  A material row has a context menu: ``Find...``,
  ``Information``, ``Inspect...``, ``Show Usages`` and
  ``Show Body(s) Without an Assigned Material``.
* **New Material** - the material ``Type`` combo and the ``Create`` tile.
  Create opens the type-specific material editor (for Isotropic the window is
  titled ``Isotropic Material`` and takes several seconds to appear).
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.

Object API::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_assign_material()
    dlg.expand_libraries()
    dlg.select_material("ABS")
    dlg.select_body_at(510, 560)
    dlg.footer.apply()
    dlg.footer.ok()

    # create an isotropic material, give it a density and use it
    dlg.footer.cancel()
    dlg = op.open_assign_material()
    mat = dlg.new_material("Isotropic")
    mat.set_name("NX_WORK3_ALLOY")
    mat.set_label("101")
    mat.set_description("Manual fixture material")
    mat.set_mass_density("7.85e-6")
    mat.ok()
    dlg.select_all_bodies()
    dlg.select_material("NX_WORK3_ALLOY")
    dlg.footer.ok()

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.
See ``docs/nx-assign-material-dialog.md`` for the observed option lists.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable, Sequence

from .trim import (
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "ASSIGN_MATERIAL_TITLE",
    "ASSIGN_MATERIAL_TYPES",
    "ASSIGN_MATERIAL_VIEWS",
    "ASSIGN_MATERIAL_ENVIRONMENTS",
    "ASSIGN_MATERIAL_LIBRARIES",
    "ASSIGN_MATERIAL_COLUMNS",
    "ASSIGN_MATERIAL_MODES",
    "ASSIGN_MATERIAL_CONTEXT",
    "ASSIGN_MATERIAL_GEAR",
    "MaterialRow",
    "MaterialProperty",
    "AssignMaterialDialog",
    "MaterialDialog",
    "MaterialFindDialog",
]

#: Window title of the floating Assign Material dialog.
ASSIGN_MATERIAL_TITLE = "Assign Material"

#: Material list display modes offered by the Material List menu.
ASSIGN_MATERIAL_MODES = ("Library Materials", "Local Materials")

#: The Materials table columns.
ASSIGN_MATERIAL_COLUMNS = ("Name", "Used", "Category", "Library")

#: Library rows under **Libraries**.
ASSIGN_MATERIAL_LIBRARIES = (
    "Default Material Library",
    "Site MatML Library",
    "User MatML Library",
)

#: Material row context menu, in NX 2606 order.
ASSIGN_MATERIAL_CONTEXT = (
    "Find...",
    "Fit Row Height",
    "Information",
    "Inspect...",
    "Show Usages",
    "Show Body(s) Without an Assigned Material",
    "Refresh List",
    "Reset All Filters",
)

#: Title-bar gear menu items.
ASSIGN_MATERIAL_GEAR = ("Collapse Dialog", "Reset", "Help")

#: New Material > Type dropdown, in NX 2606 order.  The list has a scroll bar;
#: these are the 18 rows observed for the default general environment.
ASSIGN_MATERIAL_TYPES = (
    "Isotropic",
    "Orthotropic",
    "Anisotropic",
    "Fluid",
    "Hyperelastic - general",
    "Mooney-Rivlin",
    "Mooney-Rivlin Test Data",
    "Polynomial",
    "Reduced Polynomial",
    "Ogden",
    "Ogden Test Data",
    "Foam",
    "Foam Test Data",
    "Blatz",
    "Arruda-Boyce",
    "Arruda-Boyce Test Data",
    "Neo Hooke",
    "Neo Hooke Test Data",
)

#: Material editor **View** dropdown.
ASSIGN_MATERIAL_VIEWS = ("Design", "All Properties")

#: Material editor **Environment** dropdown (general environment, NX 2606).
ASSIGN_MATERIAL_ENVIRONMENTS = (
    "General",
    "Simcenter Nastran",
    "Simcenter Samcef",
    "Simcenter 3D Thermal/Flow",
    "Simcenter 3D Space Systems Thermal",
    "Simcenter 3D Electronic Systems Cooling",
    "Simcenter 3D Multiphysics",
    "Simcenter 3D Acoustics BEM",
    "Simcenter 3D Acoustics Transient BEM",
    "Simcenter 3D Ray Acoustics",
    "Simcenter 3D Noise and Vibration",
    "Simcenter 3D Smart Virtual Sensing",
    "Simcenter MAGNET",
    "Design Simulation",
    "MSC Nastran",
    "ANSYS",
    "Abaqus",
    "LS-DYNA",
)

#: Check boxes of the material editor **Environment - View** group.
MATERIAL_VIEW_OPTIONS = (
    "Coatings",
    "Formability",
    "Performance Predictor",
    "Visualization",
    "Pedestrian",
)

#: The five check boxes of the Environment - View group sit in a fixed order
#: on one row (Pedestrian on the second row).  Offsets are from the dialog's
#: left edge on the 1832x1026 documentation desktop.
MATERIAL_OPTION_X = {
    "Coatings": 36,
    "Formability": 129,
    "Performance Predictor": 219,
    "Visualization": 379,
    "Pedestrian": 36,
}

#: Category tree of the All Properties view (left pane).
MATERIAL_PROPERTY_CATEGORIES = (
    "Mechanical",
    "Strength",
    "Durability",
    "Formability",
    "Thermal",
    "Electromagnetic",
    "Creep",
    "Viscoelasticity",
    "Viscoplasticity",
    "Damage",
    "Stress-Strain Related Properties",
    "Other Physical Properties",
    "Pedestrian Protection",
    "Miscellaneous",
)

_CHECK_MARKS = ("☑", "☒", "✓", "√", "■", "✔")
_CHECK_OFF = ("☐", "□", "∅")
_MENU_KEYS = {
    _menu_key(name).lower()
    for name in (
        "Library Materials",
        "Local Materials",
        "Show Shortcuts",
        "Hide Shortcuts",
    )
}
_now = time.time


# --------------------------------------------------------------------- helpers
def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _key(text: str) -> str:
    return _label_key(text or "")


def _row_y(line: "OcrLine") -> int:
    return int(line.y + max(4, line.height // 2))


def _same_row(source: Iterable["OcrLine"], line: "OcrLine",
              tolerance: int = 10) -> list["OcrLine"]:
    return [item for item in source
            if item is not line and abs(item.y - line.y) <= tolerance]


def _clean_field(value: float | int | str) -> str:
    if isinstance(value, float):
        text = repr(value)
        if "e" in text or "E" in text:
            return text
        return text.rstrip("0").rstrip(".") if "." in text else text
    return str(value)


def _assign_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe" and w.title.strip() == ASSIGN_MATERIAL_TITLE]


def _material_windows(type_name: str | None = None) -> list[Window]:
    found: list[Window] = []
    for w in windows():
        if w.process != "ugraf.exe" or not w.title.strip():
            continue
        title = w.title.strip()
        if not title.endswith(" Material"):
            continue
        if type_name is not None and title != f"{type_name} Material":
            continue
        found.append(w)
    return found


@dataclass
class MaterialRow:
    """One row of the Materials table."""

    name: str
    used: str
    category: str
    library: str
    y: int
    name_line: "OcrLine"

    @property
    def point(self) -> tuple[int, int]:
        return int(self.name_line.x + 22), int(self.y)


class MaterialProperty:
    """A numeric property row of the material editor."""

    def __init__(self, dialog: "MaterialDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def line(self) -> "OcrLine":
        return self.dialog.property_line(self.label)

    def row_text(self) -> str:
        lines = self.dialog.lines()
        label = self.line()
        return " ".join(item.text for item in
                        sorted(_same_row(lines, label), key=lambda l: l.x))

    def unit(self) -> str | None:
        lines = self.dialog.lines()
        label = self.line()
        units = [item for item in _same_row(lines, label)
                 if item.x > label.x + 300
                 and re.search(r"[/³²°%]|MPa|GPa|Pa|kg|g/|mm|N/|W/|C|K",
                               item.text)]
        return _norm(units[-1].text) if units else None

    def set(self, value: float | int | str, *, settle: float = 0.35) -> None:
        self.dialog.set_property(self.label, value, settle=settle)

    def value(self) -> str | None:
        lines = self.dialog.lines()
        label = self.line()
        row = sorted(_same_row(lines, label), key=lambda l: l.x)
        text = [item.text.strip() for item in row if item.text.strip()]
        return " ".join(text) if text else None


class MaterialFindDialog:
    """The small ``Find`` window opened with Ctrl+F in Assign Material."""

    TITLE = "Find"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def set_text(self, text: str) -> None:
        lines = self.lines()
        candidates = [line for line in lines
                      if "find" in _key(line.text) or "text" in _key(line.text)]
        if not candidates:
            raise LookupError("Find window has no text field")
        line = min(candidates, key=lambda item: (item.y, item.x))
        self.window.focus()
        self.op.click(line.x + 120, _row_y(line))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
        self.op.type_text(text)
        self.op.wait(0.3)

    def close(self) -> None:
        self.window.focus()
        lines = self.lines()
        for wanted in ("Cancel", "Close"):
            matches = [line for line in lines
                       if _key(line.text) == _key(wanted)]
            if matches:
                self.op.click(*max(matches, key=lambda l: l.y).center)
                self.op.wait(0.5)
                return
        self.op.chord("esc")
        self.op.wait(0.5)


# --------------------------------------------------------------- main dialog
class AssignMaterialDialog:
    """The NX 2606 **Assign Material** dialog and its controls."""

    TITLE = ASSIGN_MATERIAL_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.bodies = TrimSelection(self, "Select Body", "SelectBody")
        self.footer = TrimFooter(self)
        self.dialog_options = TrimDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 90.0) -> "AssignMaterialDialog":
        """Return the open Assign Material dialog, opening it when needed."""
        existing = _assign_windows()
        if existing:
            window = max(existing, key=lambda w: w.rect.width * w.rect.height)
            window.focus()
            op.wait(0.3)
            dlg = cls(op, window)
            dlg.ensure_on_screen()
            return dlg
        op.focus()
        # The command lives on the Tools ribbon (Utilities group).  The
        # ribbon is the reliable entry on NX 2606: command search often needs
        # several seconds before the floating dialog is raised.
        try:
            top = op.ocr(full_screen=True)
            tools_active = any(
                _key(line.text) == "utilities"
                and line.x < 420 and line.y < 180 for line in top)
            if not tools_active:
                op.click(607, 36)   # Tools tab
                op.wait(0.7)
            op.click(56, 101)   # Assign Materials
        except Exception:
            pass
        deadline = _now() + timeout
        search_after = _now() + min(20.0, max(timeout * 0.4, 5.0))
        searched = False
        while _now() < deadline:
            found = _assign_windows()
            if found:
                window = max(found, key=lambda w: w.rect.width * w.rect.height)
                window.focus()
                op.wait(0.4)
                dlg = cls(op, window)
                dlg.ensure_on_screen()
                return dlg
            if not searched and _now() >= search_after:
                # Fallback: command search; the dialog can take a while to
                # raise.  Do not type into search while the ribbon command is
                # still loading: stray keystrokes can start another command.
                searched = True
                try:
                    op.search("Assign Materials", select="Assign Materials")
                except Exception:
                    pass
            op.wait(0.5)
        raise RuntimeError("Assign Material dialog did not appear")

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=4.0)
        self.bodies.window = self.window
        self.footer.window = self.window

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def exists(self) -> bool:
        return bool(_assign_windows())

    def ensure_on_screen(self) -> None:
        """Drag the floating dialog left when part of it is off the desktop."""
        try:
            shot = self.op.screenshot_full()
            screen_right = shot.rect.x + shot.width
        except Exception:
            return
        rect = self.window.rect
        overflow = rect.x + rect.width - screen_right
        if overflow <= 0:
            return
        y = rect.y + 10
        self.window.focus()
        self.op.drag(rect.x + rect.width // 2, y,
                     rect.x + rect.width // 2 - overflow - 2, y)
        self.op.wait(0.5)
        self.refresh()

    # ------------------------------------------------------------------- OCR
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

    def find(self, needle: str, *, exact: bool = True, contains: bool = False,
             index: int = 0,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_key(line.text) == wanted if exact and not contains
                       else wanted in _key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Assign Material label %r not found" % needle)
        return matches[index]

    def status(self) -> str:
        """The main-window status bar text (e.g. *Material ... assigned*)."""
        lines = self.op.ocr(full_screen=True)
        return " ".join(line.text for line in sorted(
            [item for item in lines if 945 <= item.y <= 972 and item.x < 1600],
            key=lambda item: item.x))

    # --------------------------------------------------------------- Bodies
    def body_count(self) -> int:
        return self.bodies.count()

    def select_body_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.bodies.select_at(x, y, settle=settle)

    def activate_body_row(self) -> None:
        self.bodies.activate()

    def clear_bodies(self) -> int:
        """Clear the active Select Body row with an empty-viewport click."""
        self.bodies.activate()
        self.op.click(self.window.rect.x - 300, 820)
        self.op.wait(1.0)
        return self.body_count()

    def select_all_bodies(self) -> int:
        line = self.find("All Bodies")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)
        return self.body_count()

    def select_bodies_without_material(self) -> int:
        line = self.find("Bodies Without Assigned Material")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)
        return self.body_count()

    def advanced_selection_expanded(self) -> bool:
        try:
            self.find("All Bodies")
            return True
        except LookupError:
            return False

    def toggle_advanced_selection(self) -> bool:
        line = self.find("Advanced Selection")
        self.window.focus()
        self.op.click(line.x - 12, _row_y(line))
        self.op.wait(0.7)
        return self.advanced_selection_expanded()

    # ------------------------------------------------------- material table
    def _material_region(self, lines: Sequence["OcrLine"]) -> tuple[int, int, dict[str, "OcrLine"]]:
        headers: dict[str, "OcrLine"] = {}
        for name in ASSIGN_MATERIAL_COLUMNS:
            matches = [line for line in lines if _key(line.text) == _key(name)]
            if matches:
                headers[name] = min(matches, key=lambda item: (item.y, item.x))
        if len(headers) < 4:
            raise LookupError("Materials table headers not found")
        materials = [line for line in lines if _key(line.text) == "materials"]
        new_material = [line for line in lines if _key(line.text) == "newmaterial"]
        if not materials:
            raise LookupError("Materials group header not found")
        top = min(item.y for item in headers.values()) + 8
        if new_material:
            bottom = min(item.y for item in new_material) - 6
        else:
            bottom = self.window.rect.y + self.window.rect.height - 170
        return top, bottom, headers

    def ensure_material_table(self) -> None:
        """Expand the nested Materials group when its column headers are hidden."""
        for _attempt in range(2):
            keys = {_key(line.text) for line in self.lines()}
            if {"name", "used", "category", "library"}.issubset(keys):
                return
            try:
                header = self.find("Materials", exact=True)
            except LookupError:
                return
            self.window.focus()
            self.op.click(header.x + 40, _row_y(header))
            self.op.wait(0.8)

    def ensure_material_list(self) -> None:
        """Expand the outer Material List group when it is collapsed."""
        for _attempt in range(2):
            keys = {_key(line.text) for line in self.lines()}
            if "materials" in keys:
                return
            try:
                header = self.find("Material List")
            except LookupError:
                return
            self.window.focus()
            self.op.click(header.x + 40, _row_y(header))
            self.op.wait(0.8)

    def material_rows(self) -> list[MaterialRow]:
        self.ensure_material_list()
        self.ensure_material_table()
        lines = self.lines()
        top, bottom, headers = self._material_region(lines)
        x0 = self.window.rect.x + 20
        x1 = self.window.rect.x + self.window.rect.width
        name_h, used_h, cat_h, lib_h = (headers[k] for k in
                                        ("Name", "Used", "Category", "Library"))
        items = sorted([line for line in lines
                        if top <= line.center[1] <= bottom
                        and x0 <= line.x <= x1],
                       key=lambda item: (item.y, item.x))
        clusters: list[list] = []
        for line in items:
            if clusters and abs(line.center[1] - clusters[-1][0]) <= 9:
                clusters[-1][1].append(line)
            else:
                clusters.append([line.center[1], [line]])

        def column_text(group: Sequence["OcrLine"], left: int,
                        right: int) -> str:
            parts = [item.text.strip() for item in
                     sorted(group, key=lambda g: g.x)
                     if left <= item.x < right and item.text.strip()]
            return _norm(" ".join(parts))

        rows: list[MaterialRow] = []
        for center, group in clusters:
            name = column_text(group, name_h.x - 45, used_h.x - 15)
            name = re.sub(r"^\d+\s*", "", name).strip()
            used = column_text(group, used_h.x - 25, cat_h.x - 20)
            # OCR sometimes joins the short Used value to the (truncated)
            # material name, e.g. "NX_WORK3_... Assigned".
            joined = re.match(r"^(.*?)\s+(Assigned|Loaded)\s*$", name)
            if joined:
                name = joined.group(1).strip()
                if not used:
                    used = joined.group(2)
            if not name or name in ("*", "-", "Name"):
                continue
            category = column_text(group, cat_h.x - 20, lib_h.x - 20)
            library = column_text(group, lib_h.x - 20, x1 + 4)
            name_line = min(
                [item for item in group
                 if name_h.x - 45 <= item.x < used_h.x - 15],
                key=lambda item: item.x, default=group[0])
            rows.append(MaterialRow(name=name, used=used,
                                    category=category, library=library,
                                    y=int(center), name_line=name_line))
        return rows

    def material_names(self) -> list[str]:
        return [row.name for row in self.material_rows()]

    def _scroll_list(self, notches: int) -> None:
        lines = self.lines()
        top, bottom, _ = self._material_region(lines)
        center = (self.window.rect.x + 500, (top + bottom) // 2)
        self.window.focus()
        self.op.scroll(notches, at=center)
        self.op.wait(0.5)

    def scroll_materials_to_top(self) -> None:
        for _ in range(15):
            self._scroll_list(4)

    def _match_row(self, rows: Sequence[MaterialRow], wanted: str) -> MaterialRow | None:
        key = _norm(wanted).casefold()
        for row in rows:
            name = row.name.casefold().rstrip(".…")
            if name == key or key.startswith(name) or name.startswith(key):
                return row
        return None

    def find_material(self, name: str, *, scroll: bool = True) -> MaterialRow:
        rows = self.material_rows()
        row = self._match_row(rows, name)
        if row is not None:
            return row
        if not scroll:
            raise LookupError("material %r not visible" % name)
        self.scroll_materials_to_top()
        previous: list[tuple[str, int]] = []
        for _attempt in range(40):
            rows = self.material_rows()
            row = self._match_row(rows, name)
            if row is not None:
                return row
            signature = [(item.name, item.y) for item in rows]
            if signature == previous:
                break
            previous = signature
            self._scroll_list(-3)
        raise LookupError("material %r not found in the list" % name)

    def select_material(self, name: str, *, scroll: bool = True) -> MaterialRow:
        row = self.find_material(name, scroll=scroll)
        self.window.focus()
        self.op.click(*row.point)
        self.op.wait(0.9)
        return row

    # ---------------------------------------------------------- material mode
    def _mode_menu(self) -> TrimMenu:
        self.refresh()
        lines = self.lines()
        keys = {_key(line.text) for line in lines}
        if "materials" not in keys:
            # The Material List group is collapsed; a click on its header
            # expands it (the collapsed dialog is only ~277 px high).
            header = self.find("Material List", lines=lines)
            self.window.focus()
            self.op.click(header.x + 40, _row_y(header))
            self.op.wait(1.0)
            lines = self.lines()
        header = self.find("Material List", lines=lines)
        self.window.focus()
        current = [item for item in lines
                   if header.y + 15 <= item.y <= header.y + 75
                   and _key(item.text) in ("librarymaterials", "localmaterials")]
        if current:
            point = (int(current[0].center[0]), int(current[0].center[1]))
        else:
            # Shortcuts shown: the combo is replaced by an icon row and the
            # mode menu is behind the chevron at the right edge.
            point = (self.window.rect.x + self.window.rect.width - 24,
                     header.y + 40)
        self.op.click(*point)
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if item.text.strip()
                 and _menu_key(item.text).lower() in _MENU_KEYS
                 and item.y >= header.y + 55
                 and item.x >= self.window.rect.x - 40]
        if not popup:
            raise LookupError("Material List mode menu did not open")
        return TrimMenu(self, header.y, popup, point)

    def material_mode(self) -> str | None:
        self.ensure_material_list()
        keys = {_key(line.text) for line in self.lines()}
        if "localmaterials" in keys:
            return "Local Materials"
        if "librarymaterials" in keys or "libraries" in keys:
            return "Library Materials"
        return None

    def set_material_mode(self, mode: str) -> str:
        if mode not in ASSIGN_MATERIAL_MODES:
            raise ValueError("unknown material list mode %r" % mode)
        menu = self._mode_menu()
        menu.choose(mode, exact=True)
        self.op.wait(0.8)
        return mode

    def show_shortcuts(self, show: bool) -> None:
        menu = self._mode_menu()
        menu.choose("Show Shortcuts" if show else "Hide Shortcuts", exact=True)
        self.op.wait(0.8)

    # -------------------------------------------------------------- libraries
    def libraries_expanded(self) -> bool:
        return any("defaultmateriallibrary" in _key(line.text)
                   or "site" in _key(line.text) and "library" in _key(line.text)
                   or "usermatmllibrary" in _key(line.text)
                   for line in self.lines())

    def expand_libraries(self) -> None:
        if self.libraries_expanded():
            return
        lines = self.lines()
        if not any(_key(line.text) == "materials" for line in lines):
            header = self.find("Material List", lines=lines)
            self.window.focus()
            self.op.click(header.x + 40, _row_y(header))
            self.op.wait(1.0)
            lines = self.lines()
        if not any(_key(line.text) == "libraries" for line in lines):
            # Show Shortcuts mode hides the whole Libraries group.
            return
        try:
            line = self.find("Libraries")
        except LookupError:
            return
        self.window.focus()
        self.op.click(line.x + 6, _row_y(line))
        self.op.wait(0.8)

    def collapse_libraries(self) -> None:
        if not self.libraries_expanded():
            return
        line = self.find("Libraries")
        self.window.focus()
        self.op.click(line.x + 6, _row_y(line))
        self.op.wait(0.8)

    def _library_line(self, name: str) -> "OcrLine":
        self.expand_libraries()
        return self.find(name, contains=True)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(mark in line.text for mark in _CHECK_MARKS):
            return True
        if any(mark in line.text for mark in _CHECK_OFF):
            return False
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 28)
        x1 = min(rect.x + rect.width - 1, line.x + 2)
        y0 = max(rect.y, line.y + 1)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        for yy in range(y0, y1, 2):
            for xx in range(x0, x1, 2):
                try:
                    r, g, b = self.op.pixel(xx, yy)
                except Exception:
                    continue
                if ((b > 100 and b > r + 35)
                        or (g > 80 and b > 90 and r < 120)
                        or (g > 150 and g > r + 40 and g > b + 60)):
                    hits += 1
        return hits >= 2

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        if any(mark in line.text for mark in _CHECK_MARKS):
            x = line.x + 7
        else:
            x = line.x - 12
        return int(x), _row_y(line)

    def libraries(self) -> list[tuple[str, bool]]:
        try:
            self.expand_libraries()
        except LookupError:
            return []
        if not self.libraries_expanded():
            try:
                # Local Materials hides the whole Libraries group.
                self.find("Libraries")
            except LookupError:
                return []
        lines = self.lines()
        result: list[tuple[str, bool]] = []
        for name in ASSIGN_MATERIAL_LIBRARIES:
            matches = [item for item in lines
                       if _key(name) in _key(item.text)]
            if matches:
                line = min(matches, key=lambda item: item.y)
                result.append((name, self._checkbox_checked(line)))
        return result

    def library_checked(self, name: str) -> bool:
        line = self._library_line(name)
        return self._checkbox_checked(line)

    def set_library(self, name: str, checked: bool) -> bool:
        for _attempt in range(3):
            line = self._library_line(name)
            if self._checkbox_checked(line) == checked:
                return checked
            self.window.focus()
            self.op.click(*self._checkbox_point(line))
            self.op.wait(1.0)
        line = self._library_line(name)
        return self._checkbox_checked(line)

    # ---------------------------------------------------------- context menu
    def material_context_menu(self, name: str, *, close: bool = False) -> list[str]:
        row = self.select_material(name)
        self.window.focus()
        self.op.click(row.name_line.x + 20, row.y, button="right")
        self.op.wait(0.8)
        menu = next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "CONTEXT_MENU" in w.title), None)
        if menu is None:
            raise LookupError("material context menu did not open")
        lines = self.op.ocr(region=menu.rect)
        items = [line for line in sorted(lines, key=lambda item: item.y)
                 if line.text.strip()]
        result = [item.text for item in items]
        if close:
            self.window.focus()
            self.op.click(self.window.rect.x + 40, self.window.rect.y + 10)
            self.op.wait(0.4)
        return result

    def material_action(self, name: str, action: str) -> Window | None:
        """Run a material-row context action; return a new window if one opens."""
        row = self.select_material(name)
        self.window.focus()
        self.op.click(row.name_line.x + 20, row.y, button="right")
        self.op.wait(0.8)
        menu = next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "CONTEXT_MENU" in w.title), None)
        if menu is None:
            raise LookupError("material context menu did not open")
        entries = sorted(self.op.ocr(region=menu.rect),
                         key=lambda item: item.y)
        wanted = _menu_key(action).lower()
        match = next((item for item in entries
                      if wanted in _menu_key(item.text).lower()
                      or _menu_key(item.text).lower() in wanted), None)
        if match is None:
            raise LookupError("material menu item %r not found; visible: %s"
                              % (action, ", ".join(i.text for i in entries)))
        before = {(w.title, w.rect.x, w.rect.y, w.rect.width, w.rect.height)
                  for w in windows()}
        self.op.click(*match.center)
        self.op.wait(1.0)
        # Give NX a moment to raise the requested window.
        for _attempt in range(12):
            created = [w for w in windows()
                       if w.process == "ugraf.exe" and w.title.strip()
                       and (w.title, w.rect.x, w.rect.y, w.rect.width,
                            w.rect.height) not in before]
            if created:
                return created[0]
            self.op.wait(0.4)
        return None

    def open_find(self, name: str | None = None) -> MaterialFindDialog:
        if name is None:
            rows = self.material_rows()
            if not rows:
                raise LookupError("no material row to run Find on")
            name = rows[0].name
        window = self.material_action(name, "Find...")
        if window is None or window.title.strip() != MaterialFindDialog.TITLE:
            raise RuntimeError("material Find window did not open")
        self.op.wait(0.4)
        window.focus()
        return MaterialFindDialog(self.op, window)

    # --------------------------------------------------------------- new material
    def type_name(self) -> str | None:
        lines = self.lines()
        label = self.find("Type", lines=lines)
        for item in sorted(_same_row(lines, label), key=lambda l: l.x):
            if item.x > label.x + 80 and item.text.strip():
                for candidate in ASSIGN_MATERIAL_TYPES:
                    if _key(candidate) in _key(item.text):
                        return candidate
                return _norm(item.text)
        return None

    def set_type(self, type_name: str) -> str:
        if type_name not in ASSIGN_MATERIAL_TYPES:
            raise ValueError("unknown material type %r" % type_name)
        index = ASSIGN_MATERIAL_TYPES.index(type_name)
        lines = self.lines()
        label = self.find("Type", lines=lines)
        row = sorted([item for item in _same_row(lines, label)
                      if item.x > label.x + 60], key=lambda item: item.x)
        if not row:
            raise LookupError("Type combo value not found")
        self.window.focus()
        self.op.click(*row[0].center)
        self.op.wait(0.8)
        popup = next((w for w in windows()
                      if w.process == "ugraf.exe" and not w.title.strip()
                      and 80 < w.rect.width < 400
                      and 100 < w.rect.height < 700
                      and self.window.rect.x <= w.rect.x <=
                      self.window.rect.x + self.window.rect.width), None)
        if popup is not None and index * 18 < popup.rect.height:
            self.op.click(popup.rect.x + popup.rect.width // 2,
                          popup.rect.y + 11 + index * 18)
        else:
            # Keyboard fallback: Home, Down n, Enter.
            self.window.focus()
            self.op.chord("home")
            for _ in range(index):
                self.op.chord("down")
            self.op.chord("enter")
        self.op.wait(0.8)
        return type_name

    def create_material(self, type_name: str = "Isotropic", *,
                        timeout: float = 90.0) -> "MaterialDialog":
        if self.type_name() != type_name:
            self.set_type(type_name)
        lines = self.lines()
        create = next((line for line in lines
                       if _key(line.text) == "create"), None)
        if create is None:
            raise LookupError("Create tile not found")
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 49,
                      _row_y(create))
        deadline = _now() + timeout
        window = None
        while _now() < deadline:
            found = _material_windows(type_name)
            if found:
                window = max(found, key=lambda w: w.rect.width * w.rect.height)
                break
            if _assign_windows():
                # The parent is still visible; the editor may still be loading.
                pass
            self.op.wait(0.5)
        if window is None:
            # Some types open a title without the exact type suffix.
            found = _material_windows()
            if found:
                window = max(found, key=lambda w: w.rect.width * w.rect.height)
        if window is None:
            raise RuntimeError("%s Material dialog did not appear" % type_name)
        window.focus()
        self.op.wait(0.5)
        return MaterialDialog(self.op, window, type_name)

    # ------------------------------------------------------------- convenience
    def assign(self, bodies: str | Sequence[tuple[int, int]] = "all",
               material: str | None = None) -> str:
        """Select bodies/material and Apply, returning the status bar text."""
        if bodies == "all":
            self.select_all_bodies()
        elif bodies == "unassigned":
            self.select_bodies_without_material()
        else:
            for x, y in bodies:
                self.select_body_at(x, y)
        if material is not None:
            self.select_material(material)
        self.footer.apply()
        return self.status()

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        self.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


# ------------------------------------------------------------ material editor
class MaterialDialog:
    """The type-specific material editor opened by **New Material > Create**."""

    def __init__(self, op: "NXOperator", window: Window,
                 type_name: str = "Isotropic") -> None:
        self.op = op
        self.window = window
        self.type_name = type_name
        self.footer = TrimFooter(self)
        self.dialog_options = TrimDialogOptions(self)

    def refresh(self) -> None:
        candidates = _material_windows()
        exact = [w for w in candidates
                 if w.title.strip() == f"{self.type_name} Material"]
        pool = exact or candidates
        if not pool:
            raise LookupError("material editor window is gone")
        self.window = max(pool, key=lambda w: w.rect.width * w.rect.height)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def exists(self) -> bool:
        return bool(_material_windows(self.type_name)) or bool(_material_windows())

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

    def find(self, needle: str, *, exact: bool = True, contains: bool = False,
             index: int = 0,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_key(line.text) == wanted if exact and not contains
                       else wanted in _key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("material editor label %r not found" % needle)
        return matches[index]

    # ---------------------------------------------------------------- fields
    def _set_field(self, label: str, value: str, *, offset: int = 400,
                   settle: float = 0.3) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(int(line.x + offset), _row_y(line))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.15)
        # Enter/Tab would activate the editor's default OK, and a click on a
        # label also closes this dialog on NX 2606.  Click the adjacent edit
        # field instead: moving focus commits the edit and keeps the window.
        other = self.find("Label" if label == "Name" else "Name")
        self.op.click(int(other.x + 400), _row_y(other))
        self.op.wait(settle)

    def _field_value(self, label: str) -> str | None:
        lines = self.lines()
        line = self.find(label, lines=lines)
        values = [item for item in _same_row(lines, line)
                  if item.x > line.x + 80 and item.text.strip()]
        return _norm(sorted(values, key=lambda item: item.x)[0].text) if values else None

    def name(self) -> str | None:
        return self._field_value("Name")

    def set_name(self, text: str) -> None:
        self._set_field("Name", text)

    def label(self) -> str | None:
        return self._field_value("Label")

    def set_label(self, text: str) -> None:
        self._set_field("Label", text)

    # ----------------------------------------------------------- Environment
    def _choose_combo(self, label: str, value: str, *,
                      y_span: int = 420) -> None:
        lines = self.lines()
        line = self.find(label, lines=lines)
        self.window.focus()
        self.op.click(self.window.rect.x + 150, _row_y(line))
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if item.text.strip() and item.y >= line.y + 8
                 and item.y <= line.y + y_span
                 and item.x >= self.window.rect.x - 40]
        if not popup:
            raise LookupError("%s menu did not open" % label)
        for attempt in range(12):
            menu = TrimMenu(self, line.y, popup, (line.x, _row_y(line)))
            try:
                menu.choose(value, exact=True)
                return
            except LookupError:
                self.op.scroll(-4, at=(self.window.rect.x + 340,
                                       line.y + 120))
                self.op.wait(0.5)
                full = self.op.ocr(full_screen=True)
                popup = [item for item in full
                         if item.text.strip() and item.y >= line.y + 8
                         and item.y <= line.y + y_span
                         and item.x >= self.window.rect.x - 40]
        raise LookupError("%s option %r not found" % (label, value))

    def environment(self) -> str | None:
        return self._field_value("Environment")

    def set_environment(self, name: str) -> None:
        self._choose_combo("Environment", name)

    def view(self) -> str | None:
        return self._field_value("View")

    def set_view(self, name: str) -> None:
        if name not in ASSIGN_MATERIAL_VIEWS:
            raise ValueError("unknown material view %r" % name)
        self._choose_combo("View", name, y_span=140)

    # ------------------------------------------------------------ check boxes
    def environment_view_expanded(self) -> bool:
        try:
            self.find("Environment", exact=True)
            return True
        except LookupError:
            return False

    def expand_environment_view(self) -> bool:
        if self.environment_view_expanded():
            return True
        try:
            header = self.find("Environment - View", contains=True)
        except LookupError:
            try:
                header = self.find("Environment", exact=True)
            except LookupError:
                return False
        self.window.focus()
        self.op.click(header.x - 10, _row_y(header))
        self.op.wait(0.8)
        return self.environment_view_expanded()

    def collapse_environment_view(self) -> bool:
        if not self.environment_view_expanded():
            return False
        try:
            header = self.find("Environment - View", contains=True)
        except LookupError:
            header = self.find("Environment", exact=True)
        self.window.focus()
        self.op.click(header.x - 10, _row_y(header))
        self.op.wait(0.8)
        return not self.environment_view_expanded()

    def _option_line(self, name: str) -> "OcrLine":
        self.expand_environment_view()
        lines = self.lines()
        properties = [line for line in lines if _key(line.text) == "properties"]
        limit = min(item.y for item in properties) if properties else 10 ** 9
        matches = [line for line in lines
                   if _key(name) in _key(line.text) and line.y < limit]
        if not matches:
            # OCR sometimes drops a check-box label (Coatings) while the row
            # is still on screen.  Reconstruct its row from the group header.
            try:
                header = self.find("Environment - View", contains=True)
            except LookupError:
                raise LookupError("material option %r not found" % name)
            from types import SimpleNamespace
            y = header.y + (118 if name == "Pedestrian" else 94)
            return SimpleNamespace(
                text=name, x=header.x + 20, y=y, width=80, height=20,
                center=(header.x + 60, y + 10))
        return min(matches, key=lambda item: (item.y, item.x))

    def _option_checked(self, line: "OcrLine", name: str | None = None) -> bool:
        if any(mark in line.text for mark in _CHECK_MARKS):
            return True
        if any(mark in line.text for mark in _CHECK_OFF):
            return False
        if name is None:
            name = next((key for key in MATERIAL_OPTION_X
                         if _key(key) in _key(line.text)), None)
        if name is not None:
            cx = self.window.rect.x + MATERIAL_OPTION_X[name]
        else:
            cx = line.x - 12
        cy = _row_y(line) + 4
        rect = self.window.rect
        x0 = max(rect.x + 1, cx - 6)
        x1 = min(rect.x + rect.width - 1, cx + 6)
        y0 = max(rect.y + 1, cy - 6)
        y1 = min(rect.y + rect.height - 1, cy + 6)
        hits = 0
        for yy in range(y0, y1, 2):
            for xx in range(x0, x1, 2):
                try:
                    r, g, b = self.op.pixel(xx, yy)
                except Exception:
                    continue
                if ((b > 100 and b > r + 30)
                        or (g > 80 and g > r + 20 and b > r + 10)):
                    hits += 1
        return hits >= 2

    def option_checked(self, name: str) -> bool:
        return self._option_checked(self._option_line(name), name)

    def set_option(self, name: str, checked: bool) -> bool:
        for _attempt in range(3):
            line = self._option_line(name)
            if self._option_checked(line, name) == checked:
                return checked
            self.window.focus()
            cx = self.window.rect.x + MATERIAL_OPTION_X.get(name, 36)
            self.op.click(cx, _row_y(line) + 4)
            self.op.wait(1.0)
        return self._option_checked(self._option_line(name), name)

    # ------------------------------------------------------------- description
    def description_expanded(self) -> bool:
        lines = self.lines()
        keys = {_key(line.text) for line in lines}
        if any("checkpropertiesbasedoncurrentpropertyview" in key
               for key in keys):
            return True
        descriptions = [line for line in lines if _key(line.text) == "description"]
        properties = [line for line in lines if _key(line.text) == "properties"]
        if descriptions and properties:
            return min(item.y for item in properties) - \
                min(item.y for item in descriptions) >= 80
        return False

    def expand_description(self) -> bool:
        if self.description_expanded():
            return True
        line = self.find("Description")
        self.window.focus()
        self.op.click(line.x + 20, _row_y(line))
        self.op.wait(0.8)
        if not self.description_expanded():
            self.op.click(line.x - 10, _row_y(line))
            self.op.wait(0.8)
        return self.description_expanded()

    def collapse_description(self) -> bool:
        if not self.description_expanded():
            return False
        line = self.find("Description")
        self.window.focus()
        self.op.click(line.x + 20, _row_y(line))
        self.op.wait(0.8)
        if self.description_expanded():
            self.op.click(line.x - 10, _row_y(line))
            self.op.wait(0.8)
        return not self.description_expanded()

    def description(self) -> str:
        if not self.description_expanded():
            return ""
        line = self.find("Description")
        lines = self.lines()
        properties = [item for item in lines if _key(item.text) == "properties"]
        bottom = (min(item.y for item in properties) - 5
                  if properties else line.y + 160)
        box = [item for item in lines
               if line.y + 18 < item.y < bottom
               and item.x < self.window.rect.x + self.window.rect.width - 80
               and item.text.strip()]
        return " ".join(item.text for item in sorted(box,
                                                     key=lambda item: item.y))

    def set_description(self, text: str) -> None:
        self.expand_description()
        line = self.find("Description")
        self.window.focus()
        self.op.click(self.window.rect.x + 120, line.y + 70)
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
        self.op.type_text(text)
        self.op.wait(0.4)
        self.commit_field()

    # -------------------------------------------------------------- properties
    def _properties_region(self) -> tuple[int, int]:
        properties = [line for line in self.lines()
                      if _key(line.text) == "properties"]
        if not properties:
            raise LookupError("Properties group not found")
        top = min(item.y for item in properties) + 20
        bottom = self.window.rect.y + self.window.rect.height - 70
        return top, bottom

    def property_line(self, label: str) -> "OcrLine":
        wanted = _key(label)
        top, _ = self._properties_region()
        matches: list["OcrLine"] = []
        for _attempt in range(4):
            lines = self.lines()
            matches = [line for line in lines
                       if _key(line.text) == wanted and line.y >= top - 30]
            if matches:
                break
            self.op.wait(0.4)
        if not matches:
            raise LookupError("material property %r not found" % label)
        right = [item for item in matches
                 if item.x > self.window.rect.x + 240]
        if right:
            return min(right, key=lambda item: (item.y, item.x))
        return min(matches, key=lambda item: (item.y, item.x))

    def property_names(self) -> list[str]:
        top, bottom = self._properties_region()
        lines = [line for line in self.lines()
                 if top <= line.y <= bottom
                 and "(" in line.text and ")" in line.text]
        return [_norm(line.text) for line in sorted(
            lines, key=lambda item: (item.y, item.x))]

    def category_names(self) -> list[str]:
        top, bottom = self._properties_region()
        result = []
        for line in self.lines():
            if top <= line.y <= bottom and line.x < self.window.rect.x + 260:
                key = _key(line.text)
                for name in MATERIAL_PROPERTY_CATEGORIES:
                    if key == _key(name) and name not in result:
                        result.append(name)
        return result

    def select_category(self, name: str) -> None:
        top, bottom = self._properties_region()
        lines = self.lines()
        matches = [line for line in lines
                   if _key(line.text) == _key(name)
                   and top <= line.y <= bottom
                   and line.x < self.window.rect.x + 260]
        if not matches:
            raise LookupError("property category %r not found" % name)
        line = min(matches, key=lambda item: (item.y, item.x))
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def wait_properties(self, label: str = "Young's Modulus (E)",
                        timeout: float = 10.0) -> bool:
        deadline = _now() + timeout
        try:
            properties = self.find("Properties")
            self.window.focus()
            self.op.click(self.window.rect.x + 80, properties.y + 80)
            self.op.wait(0.5)
        except LookupError:
            pass
        while _now() < deadline:
            self.dismiss_alerts()
            try:
                line = self.property_line(label)
                # Clicking the label row commits the lazy property load.
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(0.6)
                self.dismiss_alerts()
                return True
            except LookupError:
                self.op.wait(0.5)
        return False

    def dismiss_alerts(self, *, settle: float = 0.4) -> int:
        """Close the NX Alerts popup that property validation can raise."""
        closed = 0
        for _attempt in range(3):
            alerts = [w for w in windows()
                      if w.process == "ugraf.exe"
                      and w.title.strip() == "Alert Dialog"]
            if not alerts:
                break
            alert = alerts[0]
            alert.focus()
            self.op.click(alert.rect.x + alert.rect.width - 12,
                          alert.rect.y + 10)
            self.op.wait(settle)
            closed += 1
        return closed

    def property(self, label: str) -> MaterialProperty:
        return MaterialProperty(self, label)

    def set_property(self, label: str, value: float | int | str, *,
                     settle: float = 0.35) -> None:
        line = self.property_line(label)
        self.refresh()
        x = self.window.rect.x + self.window.rect.width - 250
        self.window.focus()
        self.op.click(x, _row_y(line))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(_clean_field(value))
        self.op.wait(0.15)
        # Commit by moving focus to another edit field (a label click or
        # Enter/Tab would close the material editor).
        self.commit_field()
        self.op.wait(settle)
        self.dismiss_alerts()

    def set_unit(self, label: str, unit: str) -> None:
        lines = self.lines()
        line = self.property_line(label)
        units = [item for item in _same_row(lines, line)
                 if item.x > line.x + 300 and item.text.strip()]
        if not units:
            raise LookupError("unit selector for %r not found" % label)
        unit_line = max(units, key=lambda item: item.x)
        self.window.focus()
        self.op.click(*unit_line.center)
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if item.text.strip() and item.y >= unit_line.y + 8
                 and item.y <= unit_line.y + 360
                 and item.x >= self.window.rect.x + 200]
        if not popup:
            raise LookupError("unit menu did not open")
        menu = TrimMenu(self, unit_line.y, popup, unit_line.center)
        menu.choose(unit, exact=True)

    def set_mass_density(self, value: float | int | str) -> None:
        self.set_property("Mass Density (RHO)", value)

    def commit_field(self) -> None:
        """Move focus to the Name field, committing the current edit."""
        try:
            line = self.find("Name")
        except LookupError:
            return
        self.op.click(int(line.x + 400), _row_y(line))
        self.op.wait(0.3)

    def set_youngs_modulus(self, value: float | int | str) -> None:
        self.set_property("Young's Modulus (E)", value)

    def set_poissons_ratio(self, value: float | int | str) -> None:
        self.set_property("Poisson's Ratio (NU)", value)

    def scroll_properties(self, notches: int) -> None:
        self.window.focus()
        self.op.scroll(notches, at=(self.window.rect.x + 620,
                                    self.window.rect.y + 520))
        self.op.wait(0.5)

    # ------------------------------------------------------------------ footer
    def ok(self, *, settle: float = 2.5) -> None:
        self.dismiss_alerts()
        self.footer.ok()
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.2) -> None:
        self.dismiss_alerts()
        self.footer.cancel()
        self.op.wait(settle)

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        self.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


def open_assign_material(op: "NXOperator", *, timeout: float = 90.0) -> AssignMaterialDialog:
    """Open (or return) the Assign Material dialog."""
    return AssignMaterialDialog.open(op, timeout=timeout)
