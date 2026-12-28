"""Objects for the NX 2606 **Assemblies > New Component** panel.

The New Component command opens a 322 px wide floating command panel titled
``New Component`` near the top of the 1832x1026 Designcenter window.  On
NX 2606 it contains:

* **Object** - the required-free ``Select Object (n)`` picker (pick objects
  in the viewport; leave empty to create an empty component) and
  ``Add Defining Objects`` (checked by default);
* **Component Properties** - ``Component Name`` (``MODEL1``), ``Reference
  Set`` (Model ("MODEL") / Entire Part / Other, with a ``Reference Set Name``
  field for Other), ``Layer Option`` (Original / Work / As Specified, with a
  ``Layer`` field for As Specified), ``Component Origin`` (WCS / Absolute /
  New CSYS, with a required ``Specify CSYS`` row for New CSYS) and ``Delete
  Original Objects`` (checked by default);
* **Footer** - OK / Cancel (there is no Apply); OK creates the component but
  keeps the panel open, Cancel closes it without changing the document;
* **Title bar** - the gear menu (Dialog Options, favorites, Collapse Dialog,
  Reset, Help).

After a new component has been created, saving the assembly raises the
:class:`NamePartsDialog` (``Name Parts``) where the new part file name and
folder can be edited.

All automation uses real pointer / keyboard input located through OCR; no NX
SDK is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    panel = op.open_new_component()
    panel.select_object_at(900, 500)
    panel.set_name("NC_NEW")
    panel.add_defining_objects.enable()
    panel.delete_original_objects.disable()
    panel.footer.ok()
    name_parts = NamePartsDialog.current(op)
    name_parts.set_name("nc_new_part.prt")
    name_parts.ok()
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Sequence

from .add_component import (
    AddComponentCheck,
    AddComponentChoice,
    AddComponentField,
    AddComponentFold,
    AddComponentSelection,
    _ensure_assemblies_application,
    _ribbon_tab,
)
from .trim import (
    TrimDialog,
    TrimDialogOptions,
    TrimFooter,
    TrimValue,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "NEW_COMPONENT_TITLE",
    "NEW_COMPONENT_REFERENCE_SETS",
    "NEW_COMPONENT_LAYER_OPTIONS",
    "NEW_COMPONENT_ORIGINS",
    "NEW_COMPONENT_GEAR_ITEMS",
    "NEW_COMPONENT_GROUP_LABELS",
    "NewComponentCheck",
    "NewComponentChoice",
    "NewComponentDialog",
    "NewComponentField",
    "NewComponentFold",
    "NewComponentFooter",
    "NewComponentObjectGroup",
    "NewComponentProperties",
    "NewComponentSelection",
    "NewComponentValue",
    "NewComponentCsys",
    "NamePartsDialog",
]

NEW_COMPONENT_TITLE = "New Component"

#: Reference Set entries in NX 2606 order.
NEW_COMPONENT_REFERENCE_SETS = ('Model ("MODEL")', "Entire Part", "Other")

#: Layer Option entries in NX 2606 order.
NEW_COMPONENT_LAYER_OPTIONS = ("Original", "Work", "As Specified")

#: Component Origin entries in NX 2606 order.
NEW_COMPONENT_ORIGINS = ("WCS", "Absolute", "New CSYS")

#: Labels of the title-bar gear menu.
NEW_COMPONENT_GEAR_ITEMS = (
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Child labels used to detect the expanded state of each group.
NEW_COMPONENT_GROUP_LABELS = {
    "Object": ("Select Object", "Add Defining Objects"),
    "Component Properties": (
        "Component Name",
        "Reference Set",
        "Reference Set Name",
        "Layer Option",
        "Layer",
        "Component Origin",
        "Specify CSYS",
        "Delete Original Objects",
    ),
}

#: Offsets from the panel's left edge of the two Specify CSYS row buttons.
_CSYS_INFER_DX = 276
_CSYS_PALETTE_DX = 301


def _panel_window() -> Window | None:
    """Return the open ``New Component`` panel owned by ugraf.exe."""
    for window in windows():
        if getattr(window, "process", "") and "ugraf" in window.process.lower() \
                and window.title.strip() == NEW_COMPONENT_TITLE:
            return window
    return None


class NewComponentSelection(AddComponentSelection):
    """The ``Select Object (n)`` viewport picker row."""

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)


class NewComponentCheck(AddComponentCheck):
    """A checkbox at a fixed panel offset.

    The NX 2606 New Component panel draws every check box 13..28 px from the
    panel's left edge.  Windows OCR sometimes merges the glyph into the label
    line (``]Delete Original Objects``) and sometimes starts the line at the
    label text, so the inherited x-relative click/scan misses the box on one
    of the two readings.  Both the click point and the checked-state scan are
    therefore anchored to the panel edge.
    """

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        rect = self.window.rect
        return int(rect.x + 21), self._row_y(line)

    def checked(self) -> bool:
        line = self.line()
        shot = self.op.screenshot(window=self.window)
        rect = self.window.rect
        hits = 0
        for y in range(int(line.y) + 2, int(line.y) + int(line.height) - 1):
            for x in range(int(rect.x) + 13, int(rect.x) + 29):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                # The check mark is bright teal (0,121,147); the box border is
                # the darker (0,81,89) and the interior the pale (209,255,242),
                # so only the mark's own colour identifies a checked box.
                if r < 60 and g > 95 and b > 110 and b >= g:
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        # The check glyph repaints a moment after the click.
        super().toggle()
        self.op.wait(0.6)


class NewComponentChoice(AddComponentChoice):
    """A dropdown whose popup is a separate top-level NX window."""

    def __init__(self, dialog: "NewComponentDialog", label: str,
                 values: Sequence[str]) -> None:
        super().__init__(dialog, label, values)


class NewComponentField(AddComponentField):
    """An editable text field identified by its label."""

    def __init__(self, dialog: "NewComponentDialog", label: str, *,
                 fallback_dx: int = 190) -> None:
        super().__init__(dialog, label, fallback_dx=fallback_dx)


class NewComponentValue(TrimValue):
    """A numeric value row (the conditional ``Layer`` field)."""

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False


class NewComponentFold(AddComponentFold):
    """A collapsible group (Object / Component Properties)."""

    def __init__(self, dialog: "NewComponentDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label, children)


class NewComponentFooter(TrimFooter):
    """OK / Cancel.  NX 2606 New Component has no Apply button."""

    def ok(self, *, settle: float = 2.0) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class NewComponentCsys:
    """The required ``Specify CSYS`` row shown for Component Origin = New CSYS.

    The row has two right-hand buttons: an *Infer* pick button (select
    objects in the viewport to infer a CSYS) and a palette button that opens
    the CSYS type quick palette.  Clicking the row text itself activates the
    picker as well.
    """

    def __init__(self, dialog: "NewComponentDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        self.dialog.refresh()
        self.window = self.dialog.window
        source = self.dialog.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if "specifycsys" in _label_key(line.text)]
        if not matches:
            raise LookupError("New Component label 'Specify CSYS' not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self, *, settle: float = 0.8) -> None:
        """Activate the CSYS picker (select a CSYS / object in the viewport)."""
        self._rebind()
        self.window.focus()
        self.op.click(*self.row().center)
        self.op.wait(settle)

    def _button(self, dx: int, *, settle: float = 0.8) -> None:
        self._rebind()
        line = self.row()
        self.window.focus()
        self.op.click(int(self.window.rect.x + dx), self._row_y(line))
        self.op.wait(settle)

    def infer(self, *, settle: float = 0.8) -> None:
        """Click the row's Infer pick button (status: select objects to infer CSYS)."""
        self._button(_CSYS_INFER_DX, settle=settle)

    def palette(self, *, settle: float = 0.8) -> Window | None:
        """Open the CSYS type quick palette and return its popup window."""
        self._button(_CSYS_PALETTE_DX, settle=settle)
        panel = self.window.rect
        candidates = [w for w in windows()
                      if w.title.strip() == ""
                      and panel.x - 40 <= w.rect.x <= panel.x + panel.width + 40
                      and panel.y <= w.rect.y <= panel.y + 400
                      and 100 <= w.rect.height <= 800
                      and 20 <= w.rect.width <= 260]
        if not candidates:
            return None
        candidates.sort(key=lambda w: w.rect.y)
        return candidates[0]

    def close_palette(self) -> None:
        """Dismiss the quick palette by clicking its own toggle button again."""
        self._button(_CSYS_PALETTE_DX, settle=0.6)

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)


class NewComponentObjectGroup(NewComponentFold):
    """The **Object** group: Select Object (n) and Add Defining Objects."""

    def __init__(self, dialog: "NewComponentDialog") -> None:
        super().__init__(dialog, "Object",
                         NEW_COMPONENT_GROUP_LABELS["Object"])


class NewComponentProperties(NewComponentFold):
    """The **Component Properties** group."""

    def __init__(self, dialog: "NewComponentDialog") -> None:
        super().__init__(dialog, "Component Properties",
                         NEW_COMPONENT_GROUP_LABELS["Component Properties"])


class NewComponentDialog(TrimDialog):
    """The whole NX 2606 New Component panel and its group objects."""

    TITLE = NEW_COMPONENT_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.object_group = NewComponentObjectGroup(self)
        self.select_object = NewComponentSelection(self, "Select Object",
                                                   "SelectObject")
        self.add_defining_objects = NewComponentCheck(self, "Add Defining Objects")
        self.component_properties = NewComponentProperties(self)
        self.component_name = NewComponentField(self, "Component Name",
                                                fallback_dx=190)
        self.reference_set = NewComponentChoice(self, "Reference Set",
                                                NEW_COMPONENT_REFERENCE_SETS)
        self.reference_set_name = NewComponentField(self, "Reference Set Name",
                                                    fallback_dx=175)
        self.layer_option = NewComponentChoice(self, "Layer Option",
                                               NEW_COMPONENT_LAYER_OPTIONS)
        self.layer = NewComponentValue(self, "Layer")
        self.component_origin = NewComponentChoice(self, "Component Origin",
                                                   NEW_COMPONENT_ORIGINS)
        self.specify_csys = NewComponentCsys(self)
        self.delete_original_objects = NewComponentCheck(
            self, "Delete Original Objects")
        self.footer = NewComponentFooter(self)
        self.dialog_options = TrimDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0,
             use_search: bool = True) -> "NewComponentDialog":
        """Return the open New Component panel, opening it when needed.

        The ribbon entry (Assemblies > Base > New Component) is clicked first;
        if the panel does not appear within a few seconds the Ctrl+Space
        command search (``New Component``) is used instead.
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
            op.click(int(target.rect.x + 108), int(target.rect.y + 108))
            deadline = _now() + 7.0
            while _now() < deadline:
                existing = _panel_window()
                if existing is not None:
                    break
                op.wait(0.4)
            if existing is None and use_search:
                op.invoke_search_command("New Component")
                deadline = _now() + max(timeout, 20.0)
                while _now() < deadline:
                    existing = _panel_window()
                    if existing is not None:
                        break
                    op.wait(0.4)
        if existing is None:
            raise RuntimeError("New Component panel did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return _panel_window() is not None

    # --------------------------------------------------------------- objects
    def selected_count(self) -> int:
        return self.select_object.count()

    def select_object_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Pick an object in the viewport for the new component."""
        return self.select_object.select_at(x, y, settle=settle)

    def clear_selection(self) -> None:
        self.select_object.clear()

    def set_defining_objects(self, state: bool) -> None:
        self.add_defining_objects.set_checked(state)

    def set_delete_originals(self, state: bool) -> None:
        self.delete_original_objects.set_checked(state)

    # -------------------------------------------------------------- settings
    @property
    def name(self) -> str:
        return self.component_name.value()

    def set_name(self, value: str) -> None:
        self.component_name.set(value)

    def set_reference_set(self, mode: str) -> None:
        self.reference_set.set_mode(mode)

    def set_reference_set_name(self, value: str) -> None:
        self.reference_set_name.set(value)

    def set_layer_option(self, mode: str) -> None:
        self.layer_option.set_mode(mode)

    def set_layer(self, value: int | str) -> None:
        self.layer.set(value)

    def set_origin(self, mode: str) -> None:
        self.component_origin.set_mode(mode)

    # ---------------------------------------------------------------- footer
    def ok(self, *, settle: float = 2.0) -> None:
        """Press OK; the panel stays open on NX 2606."""
        self.footer.ok(settle=settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        self.footer.cancel(settle=settle)


class NamePartsDialog:
    """The ``Name Parts`` dialog raised when saving an assembly with new parts.

    It lists the unnamed parts (``Parts to Name``) and provides an editable
    ``Name`` and ``Folder`` for the selected part.  OK saves the parts with
    those names; Cancel leaves the new components unnamed/unsaved.
    """

    TITLE = "Name Parts"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=3.0)

    @classmethod
    def current(cls, op: "NXOperator", *, timeout: float = 3.0) -> "NamePartsDialog | None":
        """Return the open Name Parts dialog, or None when it is not on screen."""
        for window in windows():
            if getattr(window, "process", "") and "ugraf" in window.process.lower() \
                    and window.title.strip() == cls.TITLE:
                return cls(op, window)
        return None

    def exists(self) -> bool:
        return any(getattr(w, "process", "") and "ugraf" in w.process.lower()
                   and w.title.strip() == self.TITLE for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        lines = self.op.ocr(window=self.window)
        if len(lines) < 3:
            self.op.wait(0.3)
            lines = self.op.ocr(window=self.window)
        return lines

    def _label(self, label: str, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(label)
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Name Parts label %r not found" % label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[-1]

    def _value_line(self, label: str) -> "OcrLine":
        lines = self.lines()
        line = self._label(label, lines=lines)
        values = [item for item in lines
                  if abs(item.y - line.y) <= 10
                  and item.x > line.x + 20
                  and item.text.strip()]
        values.sort(key=lambda item: item.x)
        if not values:
            raise LookupError("Name Parts value for %r not found" % label)
        return values[0]

    def rows(self, *, lines: Sequence["OcrLine"] | None = None) -> list[str]:
        """Return the part file names listed under ``Parts to Name``."""
        source = self.lines() if lines is None else list(lines)
        header = next((item for item in source
                       if _label_key(item.text) == "partstoname"), None)
        name_header = next((item for item in source
                            if _label_key(item.text) == "name"), None)
        end = next((item for item in source
                    if _label_key(item.text) == "nameandlocation"), None)
        if header is None or end is None:
            return []
        parts = [item.text.strip() for item in source
                 if header.y < item.y < end.y
                 and item.text.strip().lower().endswith(".prt")]
        return parts

    def value(self, label: str) -> str:
        return self._value_line(label).text.strip()

    def set(self, label: str, value: str) -> None:
        line = self._value_line(label)
        self.window.focus()
        _set_text_row(self.op, int(line.center[0]), int(line.center[1]), value)

    def name(self) -> str:
        return self.value("Name")

    def set_name(self, value: str) -> None:
        self.set("Name", value)

    def folder(self) -> str:
        return self.value("Folder")

    def set_folder(self, value: str) -> None:
        self.set("Folder", value)

    def _button(self, label: str, *, settle: float) -> None:
        lines = self.lines()
        button = next(item for item in lines if item.text.strip() == label)
        self.window.focus()
        self.op.click(*button.center)
        self.op.wait(settle)

    def ok(self, *, settle: float = 2.5) -> None:
        self._button("OK", settle=settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        self._button("Cancel", settle=settle)


def _set_text_row(op: "NXOperator", x: int, y: int, value: str, *,
                  settle: float = 0.3) -> None:
    """Type a value into the edit row at (x, y) (NX the same helper as Trim)."""
    op.double_click(x, y)
    op.wait(0.12)
    for key in ("home", "shift+end", "delete"):
        op.chord(key)
        op.wait(0.04)
    op.type_text(str(value))
    op.wait(0.08)
    op.chord("enter")
    op.wait(settle)
