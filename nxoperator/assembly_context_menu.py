"""Objects for the NX 2606 assembly viewport component context menu.

Researched on Designcenter / NX 2606 (1832x1026, English UI) for the nx-must
#1145 item 1 manual ("assembly mode viewport component right-click menu").
Right-clicking (MB3) a component in an assembly opens an owner-drawn popup
titled ``CONTEXT_MENU::Assemblies.Component`` plus a second owner-drawn
``CONTEXT_TOOLBAR::Assemblies.Component`` icon strip (=7 icon buttons) that
sits directly below the popup.  The right-click pre-selects the component
(orange) and also opens the Selection Quick Toolbar.

Observed NX 2606 component menu, top to bottom (separators omitted)::

    Select from List...
    Replace Component...
    Make Unique...
    Suppression...
    Override Position            (only for a leaf inside a subassembly)
    Replace Reference Set  >     MODEL | Entire Part | Empty
    Make Work Part
    Open by Proximity...
    Show Exact / Show Lightweight (toggles after Show Exact)
    Show Only
    Isolate in New Window
    Show Constraints of Component (top-level component, not the leaf variant)
    Find in Navigator
    Cut            Ctrl+X
    Copy           Ctrl+C
    Paste          Ctrl+V        (only while a component is on the NX clipboard)
    Show Degrees of Freedom
    Properties
    View           >             the View Shortcut Menu (dynamic)
    [toolbar strip: Add Component | Make Work Part | Open in Window | Move |
     Hide | Edit Display | Delete]

Dialogs opened from the menu are wrapped as :class:`MakeUniqueDialog`,
:class:`SuppressionDialog` and :class:`OpenByProximityDialog`.  The
``View`` submenu is a :class:`ContextSubmenu` holding the same dynamic items
as the empty-space View Shortcut Menu (Refresh, Fit, Zoom, Pan, Rotate,
Update Display, Restore, Lock Rotations, Display Style, Shaded Type,
Background, Work View, Orient View, Snap View, Set Rotation Reference and,
when available, Paste, Paste Special..., Repeat Command, Undo).

Everything is UI automation: real MB3 / MB1 clicks and OCR; no NX SDK is
imported.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator

__all__ = [
    "CONTEXT_MENU_TITLE",
    "CONTEXT_TOOLBAR_TITLE",
    "COMPONENT_MENU_ITEMS",
    "LEAF_MENU_ONLY_ITEMS",
    "CLIPBOARD_MENU_ITEMS",
    "REFERENCE_SET_ITEMS",
    "VIEW_SUBMENU_ITEMS",
    "VIEW_SUBMENU_CLIPBOARD_ITEMS",
    "MENU_DESCRIPTIONS",
    "ToolbarButtonSpec",
    "TOOLBAR_BUTTONS",
    "ContextMenuToolbarButton",
    "ContextMenuToolbar",
    "ContextSubmenu",
    "AssemblyContextMenu",
    "AssemblyContextMenuKit",
    "MakeUniqueDialog",
    "SuppressionDialog",
    "OpenByProximityDialog",
    "normalize_key",
]

CONTEXT_MENU_TITLE = "CONTEXT_MENU::Assemblies.Component"
CONTEXT_TOOLBAR_TITLE = "CONTEXT_TOOLBAR::Assemblies.Component"
NAVIGATOR_MENU_TITLE = "CONTEXT_MENU@@::NO_NAME"

#: Canonical component menu rows of NX 2606 (top-level part occurrence).
COMPONENT_MENU_ITEMS = (
    "Select from List...",
    "Replace Component...",
    "Make Unique...",
    "Suppression...",
    "Replace Reference Set",
    "Make Work Part",
    "Open by Proximity...",
    "Show Exact",
    "Show Only",
    "Isolate in New Window",
    "Show Constraints of Component",
    "Find in Navigator",
    "Cut",
    "Copy",
    "Show Degrees of Freedom",
    "Properties",
    "View",
)
#: Rows that only appear in the leaf-inside-subassembly variant.
LEAF_MENU_ONLY_ITEMS = ("Override Position",)
#: Rows that appear while the NX clipboard holds a copied component.
CLIPBOARD_MENU_ITEMS = ("Paste",)
REFERENCE_SET_ITEMS = ("MODEL", "Entire Part", "Empty")
VIEW_SUBMENU_ITEMS = (
    "Refresh",
    "Fit",
    "Zoom",
    "Pan",
    "Rotate",
    "Update Display",
    "Restore",
    "Lock Rotations",
    "Display Style",
    "Shaded Type",
    "Background",
    "Work View",
    "Orient View",
    "Snap View",
    "Set Rotation Reference",
    "Repeat Command",
)
VIEW_SUBMENU_CLIPBOARD_ITEMS = ("Paste", "Paste Special...", "Undo")
VIEW_MENU_SHORTCUTS = {
    "Refresh": "F5",
    "Zoom": "F6",
    "Rotate": "F7",
    "Snap View": "F8",
    "Set Rotation Reference": "Ctrl+F2",
    "Paste": "Ctrl+V",
    "Paste Special...": "Ctrl+Alt+V",
}
MENU_DESCRIPTIONS = {
    "Select from List...": "Lists all selectable objects under the cursor.",
    "Suppression...": "Defines the suppression state of the selected component in the assembly arrangement.",
    "Properties": "Assigns, copies, edits, displays, and deletes names and attributes of the selected objects.",
}


@dataclass(frozen=True)
class ToolbarButtonSpec:
    """One icon button of the context toolbar strip."""

    name: str
    tooltip: str
    description: str
    dx: int
    shortcut: str = ""


#: The seven icon-only buttons, in display order (tooltip shown on hover).
TOOLBAR_BUTTONS: tuple[ToolbarButtonSpec, ...] = (
    ToolbarButtonSpec("Add Component", "Add Component",
                      "Adds the selected part as component to the work part.", 16),
    ToolbarButtonSpec("Make Work Part", "Make Work Part",
                      "Defines the selected part as the work part.", 48),
    ToolbarButtonSpec("Open in Window", "Open in Window",
                      "Opens the selected part in a window.", 76),
    ToolbarButtonSpec("Move", "Move",
                      "Moves the selected component in the assembly.", 105),
    ToolbarButtonSpec("Hide", "Hide", "Makes the selected objects invisible in the display.", 135, "Ctrl+B"),
    ToolbarButtonSpec("Edit Display", "Edit Display",
                      "Modifies the layer, color, style, width, grid count, translucency, shading, and analysis display status of the selected objects.",
                      165, "Ctrl+J"),
    ToolbarButtonSpec("Delete", "Delete", "Deletes the selected objects.", 198),
)
TOOLBAR_BUTTON_NAMES = tuple(button.name for button in TOOLBAR_BUTTONS)

_ALIASES = {
    "seect from list": "select from list",
    "seļect from list": "select from list",
    "make unįque": "make unique",
    "make unique": "make unique",
    "įsolate in new window": "isolate in new window",
    "propertjes": "properties",
    "properjes": "properties",
    "qverride position": "override position",
    "override position": "override position",
    "refres": "refresh",
    "refreșh": "refresh",
    "σet rotation reference": "set rotation reference",
    "īn": "cut",
    "c++x": "ctrl+x",
    "c++c": "ctrl+c",
    "c++v": "ctrl+v",
    "eit": "fit",
}


def normalize_key(text: str) -> str:
    """Lower-case OCR text with the known NX 2606 glyph noise folded away."""
    value = str(text).strip().lower()
    for wrong, right in _ALIASES.items():
        value = value.replace(wrong, right)
    value = re.sub(r"[^a-z0-9]+", "", value)
    return value


def _key(text: str) -> str:
    return normalize_key(text)


def _is_blank_title(title: str) -> bool:
    return title.strip() == ""


class _Popup:
    """Shared OCR / click helpers for an owner-drawn NX popup window."""

    def __init__(self, op: "NXOperator", window):
        self.op = op
        self.window = window

    @property
    def title(self) -> str:
        return str(self.window.title).strip()

    @property
    def rect(self):
        return self.window.rect

    def lines(self) -> list:
        """OCR lines of this popup (cached-free; call again after changes)."""
        return list(self.op.ocr(window=self.window))

    def texts(self) -> list[str]:
        return [str(line.text).strip() for line in self.lines()]

    def keys(self) -> tuple[str, ...]:
        return tuple(_key(text) for text in self.texts())

    def has(self, item: str) -> bool:
        """True when the popup contains the item (OCR-noise tolerant)."""
        wanted = _key(item)
        return any(wanted == key or wanted in key for key in self.keys())

    def find(self, item: str):
        """Return the OCR line of ``item`` or ``None``."""
        wanted = _key(item)
        lines = self.lines()
        for line in lines:
            if _key(line.text) == wanted:
                return line
        for line in lines:
            if wanted and wanted in _key(line.text):
                return line
        return None

    def _row_point(self, item: str) -> tuple[int, int]:
        line = self.find(item)
        if line is None:
            raise LookupError(f"{item!r} not found in {self.title!r}: {self.texts()!r}")
        return int(line.x) + 40, int(line.y) + max(8, int(line.height) // 2)

    def hover(self, item: str, *, settle: float = 2.0) -> None:
        """Hover an item (opens submenus / shows the description tooltip)."""
        x, y = self._row_point(item)
        self.op.move(x, y)
        self.op.wait(0.4)
        self.op.move(x + 25, y)
        self.op.wait(0.8)
        self.op.move(x + 45, y)
        self.op.wait(settle)

    def click(self, item: str, *, settle: float = 1.5) -> str:
        """Click an item by OCR row and return its canonical text."""
        x, y = self._row_point(item)
        self.op.move(x, y)
        self.op.wait(0.25)
        self.op.click(x, y)
        self.op.wait(settle)
        return str(self.find(item).text if self.find(item) is not None else item)

    def click_center(self, item: str, *, settle: float = 1.5) -> None:
        line = self.find(item)
        if line is None:
            raise LookupError(f"{item!r} not found in {self.title!r}")
        self.op.click(*line.center)
        self.op.wait(settle)


class ContextSubmenu(_Popup):
    """A fly-out of the component menu (``Replace Reference Set`` / ``View``)."""

    def item_texts(self) -> list[str]:
        return self.texts()

    def choose(self, item: str, *, settle: float = 2.0) -> None:
        """Pick one entry of the submenu."""
        self.click(item, settle=settle)

    # ---- View submenu conveniences (same commands as View Shortcut Menu)
    def refresh(self) -> None: self.choose("Refresh")
    def fit(self) -> None: self.choose("Fit")
    def zoom(self) -> None: self.choose("Zoom")
    def pan(self) -> None: self.choose("Pan")
    def rotate(self) -> None: self.choose("Rotate")
    def update_display(self) -> None: self.choose("Update Display")
    def restore(self) -> None: self.choose("Restore")
    def lock_rotations(self) -> None: self.choose("Lock Rotations")
    def display_style(self) -> None: self.choose("Display Style")
    def shaded_type(self) -> None: self.choose("Shaded Type")
    def background(self) -> None: self.choose("Background")
    def work_view(self) -> None: self.choose("Work View")
    def orient_view(self) -> None: self.choose("Orient View")
    def snap_view(self) -> None: self.choose("Snap View")
    def set_rotation_reference(self) -> None: self.choose("Set Rotation Reference")
    def repeat_command(self) -> None: self.choose("Repeat Command")
    def paste(self) -> None: self.choose("Paste")
    def paste_special(self) -> None: self.choose("Paste Special...")
    def undo(self) -> None: self.choose("Undo")


class ContextMenuToolbarButton:
    """One icon button; ``click`` presses it, ``tooltip`` is the hover help."""

    def __init__(self, toolbar: "ContextMenuToolbar", spec: ToolbarButtonSpec):
        self.toolbar = toolbar
        self.spec = spec

    @property
    def name(self) -> str:
        return self.spec.name

    @property
    def tooltip(self) -> str:
        return self.spec.tooltip

    @property
    def description(self) -> str:
        return self.spec.description

    @property
    def shortcut(self) -> str:
        return self.spec.shortcut

    def position(self) -> tuple[int, int]:
        menu = self.toolbar.menu.window
        r = menu.rect
        # the strip starts 5 px below the menu bottom; icon centres are 18 px
        # below the strip top and dx px right of its left edge
        return int(r.x) + self.spec.dx, int(r.y) + int(r.height) + 23

    def hover(self, *, settle: float = 2.5) -> None:
        self.toolbar.menu.op.move(*self.position())
        self.toolbar.menu.op.wait(settle)

    def click(self, *, settle: float = 2.0) -> None:
        self.toolbar.menu.op.click(*self.position())
        self.toolbar.menu.op.wait(settle)


class ContextMenuToolbar:
    """The seven-icon ``CONTEXT_TOOLBAR::Assemblies.Component`` strip."""

    def __init__(self, menu: "AssemblyContextMenu"):
        self.menu = menu
        self.buttons = tuple(ContextMenuToolbarButton(self, spec) for spec in TOOLBAR_BUTTONS)

    def button(self, name: str) -> ContextMenuToolbarButton:
        wanted = _key(name)
        for button in self.buttons:
            if _key(button.name) == wanted:
                return button
        raise LookupError(f"unknown context toolbar button {name!r}")

    def click(self, name: str) -> None:
        self.button(name).click()


class _Dialog:
    """Base for the popups opened by context-menu commands."""

    title = ""

    def __init__(self, op: "NXOperator", window):
        self.op = op
        self.window = window

    @classmethod
    def find(cls, op: "NXOperator", timeout: float = 6.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for w in windows():
                if getattr(w, "process", "") == "ugraf.exe" and str(w.title).strip() == cls.title:
                    return cls(op, w)
            op.wait(0.25)
        return None

    @property
    def rect(self):
        return self.window.rect

    def lines(self) -> list:
        return list(self.op.ocr(window=self.window))

    def texts(self) -> list[str]:
        return [str(line.text).strip() for line in self.lines()]

    def _line(self, label: str):
        wanted = _key(label)
        for line in self.lines():
            if _key(line.text) == wanted:
                return line
        for line in self.lines():
            if wanted in _key(line.text):
                return line
        return None

    def has(self, label: str) -> bool:
        return self._line(label) is not None

    def click(self, label: str, *, settle: float = 1.5) -> bool:
        line = self._line(label)
        if line is None:
            return False
        self.op.click(*line.center)
        self.op.wait(settle)
        return True

    def _text_after(self, prefix: str) -> str:
        wanted = _key(prefix)
        for text in self.texts():
            key = _key(text)
            if key.startswith(wanted):
                value = text[len(prefix):].lstrip(" :")
                return value.strip()
        return ""


class MakeUniqueDialog(_Dialog):
    """``Make Unique`` dialog (322x191 at 730,0 on this desktop)."""

    title = "Make Unique"

    @property
    def selected_count(self) -> int:
        for text in self.texts():
            m = re.search(r"select\s*component\s*\((\d+)\)", text, re.I)
            if m:
                return int(m.group(1))
        return 0

    @property
    def has_name_unique_parts_option(self) -> bool:
        return any("nameuniqueparts" in _key(text) for text in self.texts())

    def set_name_unique_parts(self, enabled: bool) -> bool:
        """Toggle the ``Name Unique Parts`` checkbox (no state read-back)."""
        line = self._line("Name Unique Parts")
        if line is None:
            return False
        x = int(line.x) - 18
        y = int(line.y) + int(line.height) // 2
        self.op.click(x, y)
        self.op.wait(0.4)
        return True

    def ok(self) -> bool: return self.click("OK")
    def apply(self) -> bool: return self.click("Apply")
    def cancel(self) -> bool: return self.click("Cancel")


class SuppressionDialog(_Dialog):
    """``Suppression`` dialog with the three component suppression states."""

    title = "Suppression"
    STATES = ("Always Suppressed", "Never Suppressed", "Controlled by Expression")

    @property
    def options(self) -> tuple[str, ...]:
        return self.STATES

    @property
    def editing_component(self) -> str:
        return self._text_after("Editing Component:")

    @property
    def controlled_by(self) -> str:
        return self._text_after("Currently Controlled by:")

    def choose(self, state: str) -> bool:
        wanted = _key(state)
        for option in self.STATES:
            if _key(option) == wanted or wanted in _key(option):
                return self.click(option, settle=0.5)
        raise ValueError(f"unknown suppression state {state!r}")

    def ok(self) -> bool: return self.click("OK")
    def apply(self) -> bool: return self.click("Apply")
    def cancel(self) -> bool: return self.click("Cancel")


class OpenByProximityDialog(_Dialog):
    """``Open by Proximity`` dialog (322x336 at 730,0 on this desktop)."""

    title = "Open by Proximity"

    @property
    def calculation_methods(self) -> tuple[str, ...]:
        return ("Bounding Box", "True Shape")

    @property
    def selected_count(self) -> int:
        for text in self.texts():
            m = re.search(r"select\s*component\s*\((\d+)\)", text, re.I)
            if m:
                return int(m.group(1))
        return 0

    def choose_calculation_method(self, method: str) -> bool:
        wanted = _key(method)
        for option in self.calculation_methods:
            if _key(option) == wanted or wanted in _key(option):
                return self.click(option)
        raise ValueError(f"unknown calculation method {method!r}")

    def toggle_exclude_small_components(self) -> bool:
        line = self._line("Exclude Small Components")
        if line is None:
            return False
        x = int(line.x) - 18
        y = int(line.y) + int(line.height) // 2
        self.op.click(x, y)
        self.op.wait(0.4)
        return True

    def preview(self) -> bool: return self.click("Preview")
    def ok(self) -> bool: return self.click("OK")
    def apply(self) -> bool: return self.click("Apply")
    def cancel(self) -> bool: return self.click("Cancel")


class AssemblyContextMenu(_Popup):
    """One opened NX 2606 assembly component context menu."""

    # --------------------------------------------------------------- opening
    @classmethod
    def open(cls, op: "NXOperator", x: int, y: int, *, timeout: float = 12.0,
             clear: bool = True, clear_point: tuple[int, int] | None = None) -> "AssemblyContextMenu":
        """Right-click the screen point ``(x, y)`` and return the menu object.

        ``clear`` first clicks an empty viewport point (if supplied) to drop a
        prior selection; ``clear_point`` defaults to the current pointer.
        """
        if clear and clear_point is not None:
            op.click(*clear_point)
            op.wait(0.6)
        op.move(x, y)
        op.wait(0.5)
        op.right_click(x, y)
        deadline = time.time() + timeout
        while time.time() < deadline:
            op.wait(0.25)
            for w in windows():
                if getattr(w, "process", "") == "ugraf.exe" and str(w.title).strip() == CONTEXT_MENU_TITLE:
                    op.wait(0.8)
                    return cls(op, w)
        raise TimeoutError(f"component context menu did not open at {(x, y)}")

    # ------------------------------------------------------------ inspection
    def item_texts(self) -> list[str]:
        return self.texts()

    def has_paste(self) -> bool:
        return self.has("Paste")

    def is_leaf_menu(self) -> bool:
        return self.has("Override Position")

    def has_constraints_item(self) -> bool:
        return self.has("Show Constraints of Component")

    def show_state(self) -> str:
        """``"exact"`` (Show Exact offered) or ``"lightweight"``."""
        return "lightweight" if self.has("Show Lightweight") else "exact"

    def submenu(self, name: str, *, settle: float = 2.0, timeout: float = 3.0) -> ContextSubmenu:
        """Hover a submenu parent (``Replace Reference Set`` / ``View``)."""
        self.hover(name, settle=settle)
        wanted = name.strip().lower()
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.op.wait(0.2)
            for w in windows():
                if getattr(w, "process", "") != "ugraf.exe":
                    continue
                title = str(w.title).strip()
                if title.lower() == wanted or (wanted == "replace reference set" and title == "Replace Reference Set"):
                    return ContextSubmenu(self.op, w)
        raise TimeoutError(f"submenu {name!r} did not open")

    # --------------------------------------------------------------- actions
    def select_from_list(self): self.click("Select from List..."); return None
    def replace_component(self): self.click("Replace Component..."); return None
    def make_unique(self, *, timeout: float = 6.0) -> MakeUniqueDialog | None:
        self.click("Make Unique...")
        return MakeUniqueDialog.find(self.op, timeout)
    def suppression(self, *, timeout: float = 6.0) -> SuppressionDialog | None:
        self.click("Suppression...")
        return SuppressionDialog.find(self.op, timeout)
    def override_position(self): self.click("Override Position"); return None
    def replace_reference_set(self, choice: str, *, timeout: float = 3.0) -> None:
        sub = self.submenu("Replace Reference Set", timeout=timeout)
        sub.choose(choice)
    def make_work_part(self): self.click("Make Work Part"); return None
    def open_by_proximity(self, *, timeout: float = 6.0) -> OpenByProximityDialog | None:
        self.click("Open by Proximity...")
        return OpenByProximityDialog.find(self.op, timeout)
    def show_exact(self): self.click("Show Exact"); return None
    def show_lightweight(self): self.click("Show Lightweight"); return None
    def show_only(self): self.click("Show Only"); return None
    def isolate_in_new_window(self): self.click("Isolate in New Window"); return None
    def show_constraints(self): self.click("Show Constraints of Component"); return None
    def find_in_navigator(self): self.click("Find in Navigator"); return None
    def cut(self): self.click("Cut"); return None
    def copy(self): self.click("Copy"); return None
    def paste(self): self.click("Paste"); return None
    def show_degrees_of_freedom(self): self.click("Show Degrees of Freedom"); return None
    def properties(self): self.click("Properties"); return None
    def view(self, *, timeout: float = 3.0) -> ContextSubmenu:
        return self.submenu("View", timeout=timeout)

    @property
    def toolbar(self) -> ContextMenuToolbar:
        return ContextMenuToolbar(self)

    def toolbar_button(self, name: str) -> ContextMenuToolbarButton:
        return self.toolbar.button(name)

    def close(self) -> None:
        self.op.chord("esc")
        self.op.wait(0.3)

    def snapshot(self) -> dict:
        """Plain dict describing this menu (useful for evidence/logging)."""
        return {
            "title": self.title,
            "rect": [int(self.rect.x), int(self.rect.y), int(self.rect.width), int(self.rect.height)],
            "items": self.item_texts(),
            "leaf_menu": self.is_leaf_menu(),
            "has_paste": self.has_paste(),
            "show_state": self.show_state(),
        }


class AssemblyContextMenuKit:
    """Lazily bound helper returned by ``op.assembly_context_menu``."""

    def __init__(self, op: "NXOperator"):
        self.op = op

    menu = CONTEXT_MENU_TITLE
    toolbar = CONTEXT_TOOLBAR_TITLE
    items = COMPONENT_MENU_ITEMS
    view_items = VIEW_SUBMENU_ITEMS
    toolbar_buttons = TOOLBAR_BUTTONS

    def open(self, x: int, y: int, **kwargs) -> AssemblyContextMenu:
        return AssemblyContextMenu.open(self.op, x, y, **kwargs)

    def button(self, name: str) -> ToolbarButtonSpec:
        wanted = _key(name)
        for spec in TOOLBAR_BUTTONS:
            if _key(spec.name) == wanted:
                return spec
        raise LookupError(f"unknown context toolbar button {name!r}")
