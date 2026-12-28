"""Objects for the NX 2606 **Assemblies > Add Component** panel.

The Add Component command is a 322 px docked panel titled ``Add Component``
at the right edge of the 1832x1026 Designcenter window.  On NX 2606 it
contains:

* **Part to Place** - ``Select Part (n)``, the ``Loaded Parts`` list (Search,
  View Style, File Name / Description, Open, Keep Selected, Count);
* **Location** - ``Component Anchor`` (only ``Absolute``), ``Assembly
  Location`` (``Snap`` / ``Absolute - Work Part`` / ``Absolute - Displayed
  Part`` / ``WCS``), the ``Select Object`` snap row (visible in Snap mode),
  and the four ``Cycle Orientation`` buttons;
* **Placement** - ``Specify Orientation`` and ``Move Handles Only``;
* **Settings** - ``Interaction Options`` (``Scatter Components``,
  ``Preview``, ``Preview Window``), ``Component Name``, ``Reference Set``
  (Model / Entire Part / Empty) and ``Layer Option`` (Original / Work / As
  Specified);
* **Footer** - OK / Apply / Cancel, and the title-bar gear menu (Dialog
  Options, favorite, Collapse Dialog, Reset, Help).

All automation is real pointer / keyboard input located through OCR; no NX
SDK is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    panel = op.open_add_component_dialog()
    panel.loaded_parts.expand()
    panel.select_part("post.prt")
    panel.assembly_location.set_mode("WCS")
    panel.count.set(2)
    panel.scatter_components.enable()
    panel.footer.ok()              # answers the first-component Fix prompt
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .assembly import answer_fix_constraint
from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "ADD_COMPONENT_TITLE",
    "ADD_COMPONENT_ANCHORS",
    "ADD_COMPONENT_LOCATIONS",
    "ADD_COMPONENT_VIEW_STYLES",
    "ADD_COMPONENT_REFERENCE_SETS",
    "ADD_COMPONENT_LAYER_OPTIONS",
    "ADD_COMPONENT_SETTINGS",
    "ADD_COMPONENT_GEAR_ITEMS",
    "ADD_COMPONENT_CYCLE_COUNT",
    "AddComponentCheck",
    "AddComponentChoice",
    "AddComponentCycle",
    "AddComponentField",
    "AddComponentFold",
    "AddComponentFooter",
    "AddComponentSelection",
    "AddComponentPartsList",
    "AddComponentPanel",
    "AddComponentRowButton",
]

ADD_COMPONENT_TITLE = "Add Component"

#: Assembly Location values in NX 2606 order.
ADD_COMPONENT_LOCATIONS = (
    "Snap",
    "Absolute - Work Part",
    "Absolute - Displayed Part",
    "WCS",
)

#: Component Anchor values; NX 2606 only offers Absolute.
ADD_COMPONENT_ANCHORS = ("Absolute",)

#: Loaded Parts "View Style" menu entries.
ADD_COMPONENT_VIEW_STYLES = (
    "List",
    "Tile",
    "Medium",
    "Small",
    "Extra Small",
    "Show Shortcuts",
)

#: Reference Set entries (the UI also shows the internal names in quotes).
ADD_COMPONENT_REFERENCE_SETS = ("Model", "Entire Part", "Empty")

#: Layer Option entries.
ADD_COMPONENT_LAYER_OPTIONS = ("Original", "Work", "As Specified")

#: Labels of the Settings group (used to detect the expanded state).
ADD_COMPONENT_SETTINGS = (
    "Interaction Options",
    "Scatter Components",
    "Preview",
    "Preview Window",
    "Component Name",
    "Reference Set",
    "Layer Option",
)

ADD_COMPONENT_GEAR_ITEMS = (
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Number of Cycle Orientation buttons.
ADD_COMPONENT_CYCLE_COUNT = 4

#: Offsets (relative to the panel window) of the Cycle Orientation buttons.
_CYCLE_OFFSETS = (176, 207, 238, 269)


def _merge_popup_lines(lines: Sequence["OcrLine"]) -> list["OcrLine"]:
    """Join OCR fragments of one popup row (``As`` + ``Specified``).

    Windows OCR splits some long menu items into two lines whose boxes overlap
    horizontally.  Rebuilding the row keeps the later matching against the
    complete item text.
    """
    ordered = sorted(lines, key=lambda item: (item.y, item.x))
    rows: list[dict] = []
    for item in ordered:
        row = next((entry for entry in rows
                    if abs(item.y - entry["y"]) <= 6), None)
        if row is None:
            rows.append({"y": item.y, "items": [item]})
        else:
            row["items"].append(item)
            row["y"] = min(row["y"], item.y)
    out = []
    for row in rows:
        items = sorted(row["items"], key=lambda it: it.x)
        parts = [it.text.strip() for it in items if it.text.strip()]
        first = items[0]
        if len(parts) == 1:
            out.append(first)
            continue
        text = " ".join(parts)
        x0 = first.x
        x1 = max(it.x + it.width for it in items)
        y0 = min(it.y for it in items)
        y1 = max(it.y + it.height for it in items)
        out.append(type(first)(text=text, x=x0, y=y0, width=x1 - x0,
                               height=y1 - y0))
    return out


def _panel_window() -> Window | None:
    for window in windows():
        if getattr(window, "process", "") and "ugraf" in window.process.lower() and \
                window.title.strip() == ADD_COMPONENT_TITLE:
            return window
    return None


class AddComponentSelection(TrimSelection):
    """A ``Select Part (n)`` or ``Select Object (n)`` row."""

    def clear(self) -> None:
        # The Add Component rows have no inline clear icon; click the row's
        # right-hand clear button when the label merged it, otherwise clear
        # with the row button (callers normally re-select instead).
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 40,
                      self._row_y(line))
        self.op.wait(0.5)


class AddComponentCheck(TrimCheck):
    """A checkbox whose OCR label lookup is retried on a busy panel."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        for attempt in range(4):
            try:
                return super().line(lines=lines)
            except LookupError:
                if lines is not None or attempt == 3:
                    raise
                self.op.wait(0.4)
        raise LookupError(self.label)


class AddComponentChoice(TrimChoice):
    """A dropdown whose popup is a separate top-level NX window.

    The Add Component panel keeps many labels to the right of a row, so the
    generic region-based popup scan would also pick up panel text.  Reading
    the popup window itself is unambiguous.
    """

    def open_menu(self) -> TrimMenu:
        self.refresh()
        self.window.focus()
        line = self.label_line()
        value_line = self.value_line()
        # The panel grows from 322 to 339 px when Settings expands, so the
        # right-hand arrow offset is unreliable; clicking the current value
        # opens the same list on NX 2606.
        point = (value_line.center if value_line is not None else
                 (self.window.rect.x + self.window.rect.width - 40,
                  self._row_y(line)))
        self.op.click(int(point[0]), int(point[1]))
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        panel = self.window.rect
        popups = [w for w in windows()
                  if w.title.strip() == ""
                  and panel.x + 80 <= w.rect.x <= panel.x + 300
                  and 60 <= w.rect.width <= 260
                  and 18 <= w.rect.height <= 500]
        lines: list["OcrLine"] = []
        for popup in popups:
            lines.extend(self.op.ocr(region=popup.rect))
        if not lines:
            self.op.wait(0.4)
            for popup in popups:
                lines.extend(self.op.ocr(region=popup.rect))
        if not lines:
            raise LookupError("%s menu did not open" % self.label)
        return TrimMenu(self.dialog, line.y, _merge_popup_lines(lines), point)


class AddComponentField(_TrimPart):
    """A text/number edit field identified by its label (Search, Component Name)."""

    def __init__(self, dialog: "AddComponentPanel", label: str, *,
                 fallback_dx: int = 120) -> None:
        super().__init__(dialog)
        self.label = label
        self.fallback_dx = fallback_dx

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        line = self.line(lines=source)
        return self._value_line(line, lines=source)

    def value(self) -> str:
        source = self.lines()
        line = self.line(lines=source)
        value_line = self._value_line(line, lines=source)
        return value_line.text.strip() if value_line is not None else ""

    def _field_point(self) -> tuple[int, int]:
        source = self.lines()
        line = self.line(lines=source)
        value_line = self._value_line(line, lines=source)
        if value_line is not None:
            return int(value_line.center[0]), int(value_line.center[1])
        return int(line.x + self.fallback_dx), self._row_y(line)

    def set(self, value: str, *, settle: float = 0.35) -> None:
        x, y = self._field_point()
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)


class AddComponentPartsList(TrimFold):
    """The ``Loaded Parts`` fold: list rows, Search, View Style, Open."""

    _CHILD_LABELS = ("Search", "View Style", "File Name", "Description")

    def rows(self, *, lines: Sequence["OcrLine"] | None = None) -> list[str]:
        source = self.lines() if lines is None else list(lines)
        open_line = self.find("Open", lines=source)
        header = self.find("File Name", contains=True, lines=source)
        rows: list[tuple[int, str]] = []
        for item in source:
            text = item.text.strip()
            if ".prt" in text.lower() and item.y > header.y and item.y < open_line.y:
                rows.append((item.y, text))
        rows.sort()
        return [text for _y, text in rows]

    def row(self, name: str, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        stem = name.rsplit(".", 1)[0].lower()
        rows = [item for item in source
                if stem in item.text.lower().replace(" ", "")
                and ".prt" in item.text.lower()]
        if not rows:
            raise LookupError("Add Component loaded part %r not found" % name)
        rows.sort(key=lambda item: (item.y, item.x))
        return rows[0]


class AddComponentFooter(TrimFooter):
    """OK / Apply / Cancel with the first-component Fix Constraint prompt."""

    def _answer(self, answer, timeout: float = 3.0) -> bool:
        if answer is None:
            return False
        return answer_fix_constraint(self.op, yes=bool(answer), timeout=timeout)

    def ok(self, *, answer_fix: bool | None = True,
           settle: float = 2.0) -> bool:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        prompted = self._answer(answer_fix)
        if prompted:
            self.op.wait(0.8)
        return prompted

    def apply(self, *, answer_fix: bool | None = True,
              settle: float = 2.0) -> bool:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        prompted = self._answer(answer_fix)
        if prompted:
            self.op.wait(0.8)
        return prompted

    def cancel(self, *, settle: float = 1.0) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class AddComponentPanel(TrimDialog):
    """The whole NX 2606 Add Component panel and its group objects."""

    TITLE = ADD_COMPONENT_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.select_part_row = AddComponentSelection(self, "Select Part",
                                                     "SelectPart")
        self.loaded_parts = AddComponentPartsList(self, "Loaded Parts")
        self.search = AddComponentField(self, "Search", fallback_dx=100)
        self.view_style = AddComponentChoice(self, "View Style",
                                     ADD_COMPONENT_VIEW_STYLES)
        self.open = AddComponentRowButton(self, "Open")
        self.keep_selected = AddComponentCheck(self, "Keep Selected")
        self.count = TrimValue(self, "Count")
        self.component_anchor = AddComponentChoice(self, "Component Anchor",
                                           ADD_COMPONENT_ANCHORS)
        self.assembly_location = AddComponentChoice(self, "Assembly Location",
                                            ADD_COMPONENT_LOCATIONS)
        self.select_object = AddComponentSelection(self, "Select Object",
                                                   "SelectObject")
        self.cycle = AddComponentCycle(self)
        self.specify_orientation = AddComponentRowButton(self, "Specify Orientation")
        self.move_handles_only = AddComponentCheck(self, "Move Handles Only")
        self.settings = AddComponentFold(self, "Settings", ADD_COMPONENT_SETTINGS)
        self.interaction_options = AddComponentFold(
            self, "Interaction Options",
            ("Scatter Components", "Preview", "Preview Window"))
        self.scatter_components = AddComponentCheck(self, "Scatter Components")
        self.preview = AddComponentCheck(self, "Preview")
        self.preview_window = AddComponentCheck(self, "Preview Window")
        self.component_name = AddComponentField(self, "Component Name",
                                                fallback_dx=190)
        self.reference_set = AddComponentChoice(self, "Reference Set",
                                        ADD_COMPONENT_REFERENCE_SETS)
        self.layer_option = AddComponentChoice(self, "Layer Option",
                                       ADD_COMPONENT_LAYER_OPTIONS)
        self.footer = AddComponentFooter(self)
        self.dialog_options = None  # set up lazily to avoid import cycles
        from .trim import TrimDialogOptions
        self.dialog_options = TrimDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0,
             use_search: bool = True) -> "AddComponentPanel":
        """Return the open Add Component panel, opening it when needed.

        The ribbon entry (Assemblies > Base > Add Component) is clicked first;
        if the panel does not appear within a few seconds the Ctrl+Space
        command search (``Add Component``) is used instead.
        """
        existing = _panel_window()
        if existing is None:
            op.focus()
            _ensure_assemblies_application(op)
            tab = _ribbon_tab(op, "Assemblies")
            if tab is not None:
                op.click(*tab.center)
                op.wait(1.2)
            target = op.target
            op.click(int(target.rect.x + 48), int(target.rect.y + 143))
            deadline = _now() + 7.0
            while _now() < deadline:
                existing = _panel_window()
                if existing is not None:
                    break
                time.sleep(0.4)
            if existing is None and use_search:
                op.invoke_search_command("Add Component")
                deadline = _now() + max(timeout, 20.0)
                while _now() < deadline:
                    existing = _panel_window()
                    if existing is not None:
                        break
                    time.sleep(0.4)
        if existing is None:
            raise RuntimeError("Add Component panel did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return _panel_window() is not None

    # ------------------------------------------------------------ selections
    def select_part(self, name: str, *, ctrl: bool = False,
                    expand: bool = True, settle: float = 1.0) -> int:
        """Select a loaded part row by file name (optionally Ctrl+click)."""
        if expand and not self.loaded_parts.expanded():
            self.loaded_parts.expand()
        line = self.loaded_parts.row(name)
        self.window.focus()
        if ctrl:
            self.op.modified_click(*line.center, modifiers=("ctrl",))
        else:
            self.op.click(*line.center)
        self.op.wait(settle)
        return self.select_part_row.count()

    def select_parts(self, names: Sequence[str], *, settle: float = 0.8) -> int:
        """Select several loaded parts; the first replaces, the rest Ctrl+add."""
        count = 0
        for index, name in enumerate(names):
            count = self.select_part(name, ctrl=index > 0, settle=settle)
        return count

    def selected_count(self) -> int:
        return self.select_part_row.count()

    def search_text(self) -> str:
        return self.search.value()

    def set_search(self, text: str) -> None:
        self.search.set(text)

    # ------------------------------------------------------------- placement
    def snap_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Pick the snap point for Assembly Location = Snap."""
        return self.select_object.select_at(x, y, settle=settle)

    def set_orientation(self, dialog) -> None:  # pragma: no cover - UI callback
        self.specify_orientation.click()
        self.op.wait(0.5)
        return dialog

    # -------------------------------------------------------------- settings
    def show_settings(self) -> None:
        self.settings.expand()
        self.interaction_options.expand()

    # ---------------------------------------------------------------- fields
    @property
    def name(self) -> str:
        return self.component_name.value()

    def set_name(self, value: str) -> None:
        self.component_name.set(value)


class AddComponentFold(TrimFold):
    """A collapsible group with a custom child-label list."""

    def __init__(self, dialog: "AddComponentPanel", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label)
        self._CHILD_LABELS = tuple(children)

    def expanded(self) -> bool:
        lines = self.lines()
        try:
            header = self.header(lines=lines)
        except LookupError:
            return False
        keys = {_label_key(name) for name in self._CHILD_LABELS}
        return any(item.y > header.y and item.y <= header.y + 180
                   and _label_key(item.text) in keys
                   and abs(item.x - header.x) < 130
                   for item in lines)


class AddComponentRowButton(_TrimPart):
    """A label plus its right-hand button (Open, Specify Orientation)."""

    def __init__(self, dialog: "AddComponentPanel", label: str,
                 *, button: bool = True) -> None:
        super().__init__(dialog)
        self.label = label
        self.button = button

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def click(self) -> None:
        line = self.row()
        self.window.focus()
        if self.button:
            self.op.click(self.window.rect.x + self.window.rect.width - 36,
                          self._row_y(line))
        else:
            self.op.click(*line.center)
        self.op.wait(0.7)


class AddComponentCycle(_TrimPart):
    """The four icon buttons of the Cycle Orientation row."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Cycle Orientation", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def click(self, index: int = 0, *, settle: float = 0.8) -> None:
        if not 0 <= index < ADD_COMPONENT_CYCLE_COUNT:
            raise ValueError("Cycle Orientation index out of range: %r" % index)
        line = self.row()
        y = self._row_y(line)
        x = self.window.rect.x + _CYCLE_OFFSETS[index]
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def rotate_ccw(self) -> None:
        self.click(0)

    def rotate_cw(self) -> None:
        self.click(1)


def _ensure_assemblies_application(op: "NXOperator") -> None:
    """Enable the Assemblies add-on application when it is not active yet."""
    target = op.target
    tab = _ribbon_tab(op, "Assemblies")
    if tab is not None:
        return
    try:
        from .assembly import set_application
        set_application(op, "Assemblies")
    except LookupError:
        pass
    op.wait(1.5)


def _ribbon_tab(op: "NXOperator", name: str):
    target = op.target
    for item in op.ocr(full_screen=True):
        if item.text.strip() == name and item.y < target.rect.y + 70:
            return item
    return None


