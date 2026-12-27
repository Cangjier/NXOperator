"""Objects for the NX 2606 **Tools > Expressions** dialog.

Expressions is the knowledge table behind every driving dimension of a part.
On NX 2606 the command lives on the **Tools** ribbon (Utilities group) and
opens a floating window titled ``Expressions``.  The window has a left settings
pane and a right expression table:

* **Visibility** - ``Displaying N of M expressions``, **Show** (All Expressions /
  User Defined Expressions / Named Expressions / Unused Expressions / Feature
  Expressions / Attribute Expressions / Measurement Expressions / Interpart
  Expressions), **Expression Groups** (Show Active Only / Show All / Show None),
  **Show Locked Formula Expressions** and **Enable Advanced Filtering** with its
  funnel button and the ``Filter`` panel (Filter by Name / Formula / Value /
  Expression Type / Source / Comment / Feature Type).
* **Actions** - New Expression, Create/Edit Interpart Expression, Create
  Multiple Interpart Expressions, Edit Multiple Interpart Expressions, Replace
  Expressions, Open Referenced Parts and Update for External Change.
* **Import/Export** - Import Expressions and Export Expressions.
* **Settings** - Delay Expression Update, Display Only Pending Changes and
  Limit External Change to Work Part.
* **Table** - columns Name, Formula, Value, Units, Dimensionality, Type and
  Source; row 1 is the ``Default Group``, the next row is the editable draft
  row, committed expressions follow below.
* **Footer** - OK / Apply / Cancel.  Cancel with pending edits raises the
  ``Cancel Expression Changes`` prompt: **Yes** updates and preserves the
  changes, **No** discards them.

Editing a name or formula is done by clicking its cell and typing - NX
replaces the cell text and evaluates on Enter.  Deleting a selected expression
(Delete key) is immediate when nothing references it; an in-use expression
opens ``Delete Expression`` -> ``Expression is still in use.``.

The window is created wider than the remaining screen area and is parked at
the right edge, so the table can start off-screen.  :meth:`ExpressionsDialog.
ensure_visible` drags it left to show both panes.

Every action is real pointer / keyboard input located through OCR; no NX SDK
is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    exp = op.open_expressions()
    exp.table.add("p0", "20")
    exp.table.add("p1", "p0*2")
    exp.table.add("a0", "45", dimensionality="Angle")
    exp.table.add("s0", '"Cangjier"', type="String")
    exp.table.edit_formula("p0", "30")
    exp.visibility.show.select("User Defined Expressions")
    exp.footer.apply()
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Iterable, Sequence

from .trim import _label_key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "EXPRESSIONS_TITLE",
    "EXPRESSIONS_FEATURE_VIEW",
    "EXPRESSIONS_SHOW_TYPES",
    "EXPRESSIONS_GROUP_FILTERS",
    "EXPRESSIONS_TYPES",
    "EXPRESSIONS_DIMENSIONALITIES",
    "EXPRESSIONS_LENGTH_UNITS",
    "EXPRESSIONS_ACTIONS",
    "EXPRESSIONS_IMPORT_EXPORT",
    "EXPRESSIONS_SETTINGS",
    "EXPRESSIONS_FILTER_FIELDS",
    "ExpressionsDialog",
    "ExpressionsVisibility",
    "ExpressionsActions",
    "ExpressionsTable",
    "ExpressionsImportExport",
    "ExpressionsSettings",
    "ExpressionsFilter",
    "ExpressionsFooter",
    "FeatureExpressions",
]

EXPRESSIONS_TITLE = "Expressions"

#: The **Show** value that filters the table to the parameters of the feature
#: selected in the graphics window or Part Navigator.
EXPRESSIONS_FEATURE_VIEW = "Feature Expressions"

#: Show dropdown values observed on NX 2606.
EXPRESSIONS_SHOW_TYPES = (
    "All Expressions",
    "User Defined Expressions",
    "Named Expressions",
    "Unused Expressions",
    "Feature Expressions",
    "Attribute Expressions",
    "Measurement Expressions",
    "Interpart Expressions",
)

#: Expression Groups dropdown values.
EXPRESSIONS_GROUP_FILTERS = (
    "Show Active Only",
    "Show All",
    "Show None",
)

#: Type column values.
EXPRESSIONS_TYPES = (
    "Number",
    "String",
    "Boolean",
    "Integer",
    "Point",
    "Vector",
    "List",
)

#: Dimensionality values observed in the option menu.
EXPRESSIONS_DIMENSIONALITIES = (
    "Unitless",
    "Length",
    "Area",
    "Volume",
    "Acceleration",
    "Amount Of Substance",
    "Angle",
    "Angular Acceleration",
    "Angular Jerk",
    "Angular Momentum",
    "Angular Velocity",
    "Angular Momentum Per Unit Angle",
    "Apparent Power",
    "Coefficient per Unit Length",
    "Coefficient Per Unit Mass",
    "Coefficient Per Unit Time",
)

#: Length units shown for a Length expression (first screen of the list).
EXPRESSIONS_LENGTH_UNITS = (
    "mm",
    "m",
    "in",
    "ft",
    "cm",
    "km",
    "mi",
    "μm",
    "nm",
    "hm",
    "dm",
)

EXPRESSIONS_ACTIONS = (
    "New Expression",
    "Create/Edit Interpart Expression",
    "Create Multiple Interpart Expressions",
    "Edit Multiple Interpart Expressions",
    "Replace Expressions",
    "Open Referenced Parts",
    "Update for External Change",
)

EXPRESSIONS_IMPORT_EXPORT = (
    "Import Expressions",
    "Export Expressions",
)

EXPRESSIONS_SETTINGS = (
    "Delay Expression Update",
    "Display Only Pending Changes",
    "Limit External Change to Work Part",
)

EXPRESSIONS_FILTER_FIELDS = (
    "Filter by Name",
    "Filter by Formula",
    "Filter by Value",
    "Filter by Expression Type",
    "Filter by Source",
    "Filter by Comment",
    "Filter by Feature Type",
)


def _find_in(op: "NXOperator", lines: Sequence["OcrLine"], label: str, *,
             exact: bool = True, contains: bool = False,
             index: int = 0, y_min: int | None = None,
             y_max: int | None = None) -> "OcrLine | None":
    wanted = _label_key(label)
    matches = []
    for line in lines:
        key = _label_key(line.text)
        ok = (wanted in key) if (contains or not exact) else (key == wanted)
        if not ok:
            continue
        if y_min is not None and line.center[1] < y_min:
            continue
        if y_max is not None and line.center[1] > y_max:
            continue
        matches.append(line)
    return matches[index] if index < len(matches) else None


class _Part:
    """Common OCR helpers for the Expressions sub-objects."""

    def __init__(self, dialog: "ExpressionsDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lines(self) -> list["OcrLine"]:
        return self.dialog.read_lines()

    def find(self, label: str, *, exact: bool = True, contains: bool = False,
             index: int = 0, y_min: int | None = None,
             y_max: int | None = None) -> "OcrLine | None":
        for _ in range(3):
            line = _find_in(self.op, self.lines(), label, exact=exact,
                            contains=contains, index=index, y_min=y_min,
                            y_max=y_max)
            if line is not None:
                return line
            time.sleep(0.3)
        return None

    def require(self, label: str, **kwargs) -> "OcrLine":
        line = self.find(label, **kwargs)
        if line is None:
            raise LookupError(f"Expressions: label not found: {label!r}")
        return line

    def _click(self, label: str, **kwargs) -> None:
        self.dialog.focus()
        line = self.require(label, **kwargs)
        self.op.click(*line.center)
        self.op.wait(0.5)


class _Menu:
    """A dropdown option menu opened from a dialog control."""

    def __init__(self, part: _Part, items: Iterable[str], close: tuple[int, int] | None = None) -> None:
        self.part = part
        self._items = [item for item in items if item]
        self._close = close

    @property
    def items(self) -> list[str]:
        return list(self._items)

    def select(self, item: str) -> str:
        hit = next((value for value in self._items if _label_key(value) == _label_key(item)), None)
        if hit is None:
            raise ValueError(f"Expressions: menu item not offered: {item!r}")
        line = self.part.find(hit)
        if line is None:
            raise LookupError(f"Expressions: menu item not visible: {hit!r}")
        self.part.op.click(*line.center)
        self.part.op.wait(0.8)
        return hit

    def close(self) -> None:
        if self._close is not None:
            self.part.op.key("escape")
            self.part.op.wait(0.4)


class ExpressionsVisibility(_Part):
    """The **Visibility** group of the Expressions window."""

    def _open_menu(self, label: str, offset: int, known: Sequence[str]) -> _Menu:
        self.dialog.focus()
        line = self.require(label)
        self.op.click(line.center[0] + offset, line.center[1])
        items: list[str] = []
        for _ in range(4):
            self.op.wait(0.4)
            lines = self.op.ocr(full_screen=True)
            items = [x.text.strip() for x in lines if x.text.strip() in known]
            if items:
                break
        if not items:
            self.op.key("escape")
            raise LookupError(f"Expressions: no option menu opened for {label!r}")
        menu = _Menu(self, items)
        self.show = menu  # compatibility: last opened menu
        return menu

    def _open_menu_at(self, labels: Sequence[str], offset: int, known: Sequence[str]) -> _Menu:
        lines = self.lines()
        anchor = None
        for label in labels:
            anchor = next((x for x in lines if x.text.strip() in labels), None)
            if anchor is not None:
                break
        if anchor is None:
            raise LookupError("Expressions: dropdown control not found")
        self.dialog.focus()
        self.op.click(anchor.center[0] + offset, anchor.center[1])
        items: list[str] = []
        for _ in range(4):
            self.op.wait(0.4)
            found = self.op.ocr(full_screen=True)
            items = [x.text.strip() for x in found if x.text.strip() in known]
            if items:
                break
        if not items:
            self.op.key("escape")
            raise LookupError("Expressions: option menu did not open")
        return _Menu(self, items)

    def show_menu(self) -> _Menu:
        """Open the **Show** dropdown and return its option list."""
        return self._open_menu_at(EXPRESSIONS_SHOW_TYPES, 78, EXPRESSIONS_SHOW_TYPES)

    def groups_menu(self) -> _Menu:
        """Open the **Expression Groups** dropdown and return its option list."""
        return self._open_menu_at(EXPRESSIONS_GROUP_FILTERS, 78, EXPRESSIONS_GROUP_FILTERS)

    @staticmethod
    def _norm(text: str) -> str:
        return re.sub(r"[^a-z]", "", text.lower())

    def _show_control(self):
        """The current value control of the **Show** dropdown, with retries.

        The OCR can miss the control while the dialog is still painting (and
        the same text can appear in the table header), so a value shorter
        than an option's key is never accepted.
        """
        for _ in range(12):
            for line in self.lines():
                key = self._norm(line.text)
                if len(key) < 12:
                    continue
                for option in EXPRESSIONS_SHOW_TYPES:
                    option_key = self._norm(option)
                    if option_key.startswith(key) or key.startswith(option_key):
                        return line
            time.sleep(0.5)
        return None

    def show_value(self) -> str:
        """The current **Show** value (for example ``All Expressions``)."""
        control = self._show_control()
        return control.text.strip() if control is not None else ""

    def _select_from_popup(self, value: str) -> str:
        """Pick an option from the option-menu popup window.

        NX draws the Show dropdown in its own small top-level window.  Reading
        that window's rectangle gives one OCR line per option, which is far
        more reliable than the full-screen OCR used by the older
        implementation (its text could merge with the dialog behind it).
        """
        wanted = self._norm(value)
        popup = None
        for _ in range(10):
            popup = next(
                (w for w in windows()
                 if getattr(w, "process", "") and "ugraf" in w.process.lower()
                 and w.title.strip() == ""
                 and 100 <= w.rect.width < 320 and w.rect.height < 400),
                None,
            )
            if popup is not None:
                break
            time.sleep(0.2)
        if popup is None:
            raise LookupError("Expressions: Show option menu did not appear")
        for _ in range(6):
            items = self.op.ocr(region=popup.rect)
            hit = next((l for l in items if self._norm(l.text) == wanted), None)
            if hit is None:
                hit = next(
                    (l for l in items
                     if len(self._norm(l.text)) >= 8
                     and (wanted.startswith(self._norm(l.text))
                          or self._norm(l.text).startswith(wanted))),
                    None,
                )
            if hit is not None:
                self.op.click(*hit.center)
                self.op.wait(1.0)
                return hit.text.strip()
            time.sleep(0.3)
        self.op.key("escape")
        self.op.wait(0.3)
        raise LookupError(f"Expressions: Show option not found: {value!r}")

    def show_type(self, value: str) -> str:
        """Choose a **Show** category (for example ``Feature Expressions``).

        Works with the dialog docked beside the Part Navigator and at any
        window x position: the dropdown arrow is located from the value
        control itself and the item is picked out of the popup window.
        """
        wanted = self._norm(value)
        for _ in range(3):
            control = self._show_control()
            if control is None:
                raise LookupError("Expressions: Show control not found")
            current = self._norm(control.text)
            if current and (wanted.startswith(current) or current.startswith(wanted)):
                return control.text.strip()
            self.dialog.focus()
            self.op.click(control.center[0] + 55, control.center[1])
            self.op.wait(0.7)
            try:
                self._select_from_popup(value)
            except LookupError:
                # older fallback: read the option from the full screen
                self.op.wait(0.3)
                lines = self.op.ocr(full_screen=True)
                hit = next((l for l in lines if l.text.strip() in EXPRESSIONS_SHOW_TYPES
                            and self._norm(l.text).startswith(wanted[:12])), None)
                if hit is None:
                    raise
                self.op.click(*hit.center)
                self.op.wait(1.0)
            self.op.wait(0.4)
            control = self._show_control()
            if control is not None and self._norm(control.text) == wanted:
                return control.text.strip()
        return self.show_value()

    def select_show(self, value: str) -> str:
        return self.show_type(value)

    def select_groups(self, value: str) -> str:
        menu = self.groups_menu()
        return menu.select(value)

    def _checkbox(self, label: str) -> bool:
        line = self.require(label, contains=True)
        return line.text.strip().startswith(("☑", "√", "✓"))

    def show_locked(self) -> bool:
        """Whether **Show Locked Formula Expressions** is checked."""
        line = self.find("Show Locked Formula Expressions", contains=True)
        return bool(line is not None and line.text.strip().startswith(("☑", "√", "✓")))

    def set_show_locked(self, checked: bool) -> bool:
        if self.show_locked() != bool(checked):
            self._click("Show Locked Formula Expressions", contains=True)
        return self.show_locked()

    def advanced_filtering(self) -> bool:
        line = self.find("Enable Advanced Filtering", contains=True)
        return bool(line is not None and line.text.strip().startswith(("☑", "√", "✓")))

    def set_advanced_filtering(self, checked: bool) -> bool:
        if self.advanced_filtering() != bool(checked):
            self._click("Enable Advanced Filtering", contains=True)
        return self.advanced_filtering()

    def filter(self) -> "ExpressionsFilter":
        """Open the funnel **Filter** panel (requires advanced filtering on)."""
        if not self.advanced_filtering():
            self.set_advanced_filtering(True)
        self.dialog.focus()
        rect = self.dialog.ensure_visible()
        self.op.click(rect.x + 298, rect.y + 184)
        return ExpressionsFilter(self.dialog).wait_open()

    def displaying(self) -> str:
        """The ``Displaying N of M expressions`` status text."""
        line = self.find("Displaying", contains=True)
        return line.text.strip() if line is not None else ""


class ExpressionsFilter(_Part):
    """The floating **Filter** panel opened by the funnel button."""

    def wait_open(self, timeout: float = 15.0) -> "ExpressionsFilter":
        end = time.time() + timeout
        while time.time() < end:
            if any("Filter by Name" in x.text for x in self.op.ocr(full_screen=True)):
                break
            time.sleep(0.6)
        else:
            raise RuntimeError("Expressions: Filter panel did not open")
        self.op.wait(0.4)
        return self

    def fields(self) -> list[str]:
        lines = self.op.ocr(full_screen=True)
        return [name for name in EXPRESSIONS_FILTER_FIELDS
                if any(x.text.strip() == name for x in lines)]

    def _row(self, field: str) -> "OcrLine":
        line = next((x for x in self.op.ocr(full_screen=True)
                     if x.text.strip() == field), None)
        if line is None:
            raise LookupError(f"Expressions: filter field not found: {field!r}")
        return line

    def check(self, field: str, checked: bool = True) -> None:
        """Tick / untick one filter field (checkbox at the left of its label)."""
        line = self._row(field)
        self.op.click(line.center[0] - 50, line.center[1])
        self.op.wait(0.5)

    def set_value(self, field: str, text: str) -> None:
        """Type a filter value into the field's edit box."""
        line = self._row(field)
        self.op.click(line.center[0] + 360, line.center[1])
        self.op.wait(0.2)
        self.op.chord("ctrl+a")
        self.op.type_text(text)
        self.op.wait(0.4)

    def _button(self, label: str) -> None:
        lines = [x for x in self.op.ocr(full_screen=True)
                 if x.text.strip() == label and 250 < x.center[1] < 420]
        if not lines:
            raise LookupError(f"Expressions: Filter button not found: {label!r}")
        self.op.click(*lines[0].center)
        self.op.wait(1.0)

    def ok(self) -> None:
        self._button("OK")

    def apply(self) -> None:
        self._button("Apply")

    def cancel(self) -> None:
        self._button("Cancel")


class ExpressionsActions(_Part):
    """The **Actions** group (all seven commands)."""

    def new_expression(self) -> None:
        """Click **New Expression** (focus the editable draft row)."""
        self._click("New Expression")

    def create_edit_interpart(self) -> None:
        self._click("Create/Edit Interpart Expression")

    def create_multiple_interpart(self) -> None:
        self._click("Create Multiple Interpart Expressions")

    def edit_multiple_interpart(self) -> None:
        self._click("Edit Multiple Interpart Expressions")

    def replace_expressions(self) -> None:
        self._click("Replace Expressions")

    def open_referenced_parts(self) -> None:
        self._click("Open Referenced Parts")

    def update_for_external_change(self) -> None:
        self._click("Update for External Change")

    def labels(self) -> list[str]:
        lines = self.lines()
        return [name for name in EXPRESSIONS_ACTIONS
                if any(x.text.strip() == name for x in lines)]


class ExpressionsImportExport(_Part):
    """The collapsible **Import/Export** group."""

    def _expanded(self) -> bool:
        return self.find("Import Expressions") is not None

    def expand(self) -> None:
        if not self._expanded():
            self._click("Import/Export")
            self.op.wait(0.5)

    def collapse(self) -> None:
        if self._expanded():
            self._click("Import/Export")
            self.op.wait(0.5)

    def expanded(self) -> bool:
        return self._expanded()

    def import_expressions(self) -> None:
        self.expand()
        self._click("Import Expressions")

    def export_expressions(self) -> None:
        self.expand()
        self._click("Export Expressions")

    def buttons(self) -> list[str]:
        return [name for name in EXPRESSIONS_IMPORT_EXPORT
                if any(x.text.strip() == name for x in self.lines())]


class ExpressionsSettings(_Part):
    """The collapsible **Settings** group."""

    def _expanded(self) -> bool:
        return self.find("Delay Expression Update") is not None

    def expand(self) -> None:
        if not self._expanded():
            self._click("Settings")
            self.op.wait(0.5)

    def collapse(self) -> None:
        if self._expanded():
            self._click("Settings")
            self.op.wait(0.5)

    def expanded(self) -> bool:
        return self._expanded()

    def _checked(self, label: str) -> bool:
        self.expand()
        line = self.find(label, contains=True)
        return bool(line is not None and line.text.strip().startswith(("☑", "√", "✓")))

    def _toggle(self, label: str, checked: bool) -> bool:
        self.expand()
        if self._checked(label) != bool(checked):
            self._click(label, contains=True)
            self.op.wait(0.4)
        return self._checked(label)

    def delay_update(self) -> bool:
        return self._checked("Delay Expression Update")

    def set_delay_update(self, checked: bool) -> bool:
        return self._toggle("Delay Expression Update", checked)

    def display_pending_changes(self) -> bool:
        return self._checked("Display Only Pending Changes")

    def set_display_pending_changes(self, checked: bool) -> bool:
        return self._toggle("Display Only Pending Changes", checked)

    def limit_external_change(self) -> bool:
        return self._checked("Limit External Change to Work Part")

    def set_limit_external_change(self, checked: bool) -> bool:
        return self._toggle("Limit External Change to Work Part", checked)


class ExpressionsTable(_Part):
    """The right-hand expression table (Name / Formula / Value / ...)."""

    NAME_COLUMN = 420
    FORMULA_COLUMN = 495
    DRAFT_Y = 96
    ROW_HEIGHT = 26.3

    def _rect(self):
        return self.dialog.ensure_visible()

    def names(self) -> list[str]:
        """Names of the visible committed expressions (row numbers excluded)."""
        rect = self._rect()
        names = []
        for line in self.lines():
            text = line.text.strip()
            if not text:
                continue
            if not (rect.x + 400 <= line.center[0] <= rect.x + 470):
                continue
            if not (rect.y + 80 <= line.center[1] <= rect.y + rect.height - 100):
                continue
            if text.startswith("-Default"):
                continue
            names.append(text.lstrip("-"))
        return names

    def count(self) -> int:
        text = self.dialog.visibility.displaying()
        match = re.search(r"Displaying\s+(\d+)", text)
        return int(match.group(1)) if match else -1

    def row(self, name: str) -> "OcrLine":
        rect = self._rect()
        for _ in range(3):
            for line in self.lines():
                if _label_key(line.text.lstrip("-")) != _label_key(name):
                    continue
                if not (rect.x + 400 <= line.center[0] <= rect.x + 470):
                    continue
                if not (rect.y + 80 <= line.center[1] <= rect.y + rect.height - 100):
                    continue
                return line
            time.sleep(0.4)
        raise LookupError(f"Expressions: expression not found: {name!r}")

    def select(self, name: str) -> None:
        rect = self._rect()
        line = self.row(name)
        self.dialog.focus()
        self.op.click(rect.x + self.NAME_COLUMN, line.center[1])
        self.op.wait(0.4)

    def _draft_y(self) -> int:
        rect = self._rect()
        return rect.y + self.DRAFT_Y

    def _dropdown(self, x_offset: int, item: str, expected: str, timeout: float = 3.0) -> None:
        rect = self._rect()
        self.dialog.focus()
        self.op.click(rect.x + x_offset, self._draft_y())
        end = time.time() + timeout
        hit = None
        while time.time() < end:
            hit = next((x for x in self.op.ocr(full_screen=True)
                        if x.text.strip() == item), None)
            if hit is not None:
                break
            self.op.wait(0.4)
        if hit is None:
            self.op.key("escape")
            raise LookupError(f"Expressions: option {item!r} not found in the draft row menu")
        self.op.click(*hit.center)
        self.op.wait(0.8)

    def add(self, name: str, formula: str, *, units: str | None = None,
            dimensionality: str | None = None, type: str | None = None) -> None:
        """Fill the draft row: Name -> Formula (Tab) -> Enter.

        ``units`` / ``dimensionality`` / ``type`` are chosen from the draft
        row's option menus before the name is typed.  NX commits the row on
        Enter and leaves a fresh draft row behind.
        """
        rect = self._rect()
        if dimensionality is not None:
            self._dropdown(960, dimensionality, "dim")
        if units is not None:
            self._dropdown(858, units, "unit")
        if type is not None:
            self._dropdown(1062, type, "type")
        self.dialog.focus()
        y = self._draft_y()
        self.op.click(rect.x + self.NAME_COLUMN, y)
        self.op.wait(0.3)
        self.op.type_text(name)
        self.op.wait(0.2)
        self.op.key("tab")
        self.op.wait(0.3)
        self.op.type_text(formula)
        self.op.wait(0.2)
        self.op.key("enter")
        self.op.wait(1.4)

    def edit_formula(self, name: str, formula: str) -> None:
        """Click the Formula cell of an existing row and type the new formula."""
        rect = self._rect()
        line = self.row(name)
        self.dialog.focus()
        self.op.click(rect.x + self.FORMULA_COLUMN, line.center[1])
        self.op.wait(0.5)
        self.op.type_text(formula)
        self.op.wait(0.3)
        self.op.key("enter")
        self.op.wait(1.5)

    def edit_name(self, name: str, new_name: str) -> None:
        """Click the Name cell of an existing row and type the new name."""
        rect = self._rect()
        line = self.row(name)
        self.dialog.focus()
        self.op.click(rect.x + self.NAME_COLUMN, line.center[1])
        self.op.wait(0.5)
        self.op.type_text(new_name)
        self.op.wait(0.3)
        self.op.key("enter")
        self.op.wait(1.5)

    def delete(self, name: str, *, confirm: bool = True) -> dict:
        """Select a row, press Delete and answer NX's ``Delete Expression`` box.

        Returns ``{"deleted": bool, "in_use": bool, "message": str}``.  NX
        refuses to delete an expression that another expression or a feature
        still uses: the modal reads ``Expression is still in use.``
        """
        self.select(name)
        self.op.key("delete")
        self.op.wait(1.1)
        box = next((w for w in windows() if w.title.strip() == "Delete Expression"), None)
        if box is None:
            return {"deleted": True, "in_use": False, "message": ""}
        box.focus()
        self.op.wait(0.3)
        lines = self.op.ocr(full_screen=True)
        message = " ".join(x.text.strip() for x in lines
                           if 420 < x.center[1] < 550 and x.center[0] > box.rect.x)
        in_use = "still in use" in message
        if confirm and not in_use:
            ok = next((x for x in lines if x.text.strip() == "OK"), None)
            if ok is not None:
                self.op.click(*ok.center)
                self.op.wait(1.2)
                return {"deleted": True, "in_use": False, "message": message}
        ok = next((x for x in lines if x.text.strip() == "OK"), None)
        if ok is not None:
            self.op.click(*ok.center)
            self.op.wait(0.9)
        return {"deleted": False, "in_use": in_use, "message": message}


def _feature_key(text: str) -> str:
    """Case/space-insensitive key for Part Navigator rows."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


class FeatureExpressions(_Part):
    """The **Show > Feature Expressions** view of the Expressions window.

    In this view the table lists the *software* (feature-owned) expression
    parameters of the feature selected in the graphics window or in the Part
    Navigator: Name, Formula, Value, Units, Dimensionality, Type and Source
    (``Block(1) Length``, ``Cylinder(2) Diameter`` ...).  With no feature
    selected the status is ``Displaying 0 of N expressions``.

    Selection is live: clicking another feature in the Part Navigator or in
    the graphics window replaces the table.  A multi-selection shows the
    feature picked last.  Feature expressions can be edited in place (formula
    or name) and the feature rebuilds on Apply/OK; the Delete key is not an
    expression delete (feature-owned expressions disappear with the feature).
    After Apply the Show value returns to ``All Expressions``.

    Usage::

        exp = op.open_feature_expressions()
        exp.feature_expressions.select_feature("Block")
        exp.feature_expressions.select_feature("Cylinder")
        exp.table.edit_formula("p4", "40")
        exp.footer.apply()
    """

    RAIL_CANDIDATES = ((32, 338), (32, 322), (32, 305), (32, 353), (32, 368))

    # ------------------------------------------------------------------ view
    def show_value(self) -> str:
        """The current **Show** value."""
        return self.dialog.visibility.show_value()

    def active(self) -> bool:
        """Whether the dialog currently shows the Feature Expressions view."""
        return self.dialog.visibility._norm(self.show_value()).startswith("featureexpression")

    def activate(self) -> str:
        """Switch **Show** to Feature Expressions."""
        value = self.dialog.visibility.select_show(EXPRESSIONS_FEATURE_VIEW)
        self.op.wait(0.4)
        return value

    def show_all(self) -> str:
        """Switch **Show** back to All Expressions."""
        return self.dialog.visibility.select_show("All Expressions")

    def displaying(self) -> str:
        """The ``Displaying N of M expressions`` status text."""
        return self.dialog.visibility.displaying()

    def count(self) -> int:
        return self.dialog.table.count()

    def names(self) -> list[str]:
        return self.dialog.table.names()

    def status_prompt(self) -> str:
        """The NX status-line prompt (for example ``Select a feature to load expressions``)."""
        for line in self.op.ocr(region=(0, 985, 1300, 30)):
            text = line.text.strip()
            if text and ("select a feature" in text.lower()
                         or "load expressions" in text.lower()):
                return text
        return ""

    # ---------------------------------------------------------------- table
    def edit_formula(self, name: str, formula: str) -> None:
        self.dialog.table.edit_formula(name, formula)

    def edit_name(self, name: str, new_name: str) -> None:
        self.dialog.table.edit_name(name, new_name)

    def select_row(self, name: str) -> None:
        self.dialog.table.select(name)

    def new_expression(self) -> None:
        """Click **New Expression** (the draft row is not shown in this view)."""
        self.dialog.actions.new_expression()

    def apply(self) -> None:
        self.dialog.footer.apply()

    def ok(self) -> None:
        self.dialog.footer.ok()

    def cancel(self, **kwargs) -> str:
        return self.dialog.footer.cancel(**kwargs)

    # ---------------------------------------------------------- part navigator
    def part_navigator_visible(self) -> bool:
        """Whether the Part Navigator dock/tab is visible."""
        for line in self.op.ocr(region=(0, 178, 390, 34)):
            if "part navigator" in line.text.lower():
                return True
        return False

    def open_part_navigator(self) -> None:
        """Open the Part Navigator through its resource-bar icon.

        The rail is icon-only, so the tooltip is read to find the Part
        Navigator icon before clicking it (the vertical position of the icons
        differs between layouts).
        """
        if self.part_navigator_visible():
            return
        for x, y in self.RAIL_CANDIDATES:
            self.op.move(x, y)
            self.op.wait(2.0)
            tip = self.op.ocr(region=(30, max(0, y - 40), 420, 200))
            if any("part navigator" in line.text.lower() for line in tip):
                self.op.click(x, y)
                self.op.wait(3.0)
                if self.part_navigator_visible():
                    # move off the rail so the tooltip no longer covers the
                    # first feature rows when they are read with OCR
                    self.op.move(600, 800)
                    self.op.wait(0.5)
                    return
        raise LookupError("Feature Expressions: Part Navigator did not open")

    _PN_SKIP = {
        "historymodelingmode", "modelviews", "cameras", "modelhistory",
        "partnavigator", "search", "dependencies", "details", "preview",
        "autocomplete", "nomatch", "searchhistory",
    }

    def features(self) -> list[str]:
        """Visible feature rows of the Part Navigator (order preserved)."""
        rows: list[str] = []
        for line in self.op.ocr(region=(0, 205, 390, 345)):
            text = line.text.strip()
            key = _feature_key(text)
            if not key or key in self._PN_SKIP:
                continue
            if key not in {_feature_key(row) for row in rows}:
                rows.append(text)
        return rows

    def select_feature(self, name: str, *, ctrl: bool = False) -> str:
        """Select the Part Navigator feature row containing ``name``.

        ``name`` may be the full row (``"Block (1)"``) or just its stem
        (``"Block"``).  With ``ctrl=True`` the click is additive (multi-select).
        """
        self.open_part_navigator()
        wanted = _feature_key(name)
        self.op.move(600, 800)
        self.op.wait(0.3)
        for _ in range(4):
            for line in self.op.ocr(region=(0, 205, 390, 345)):
                key = _feature_key(line.text)
                if not key or key in self._PN_SKIP or wanted not in key:
                    continue
                if ctrl:
                    self.op.modified_click(*line.center, modifiers=("ctrl",))
                else:
                    self.op.click(*line.center)
                self.op.wait(1.2)
                return line.text.strip()
            time.sleep(0.4)
        raise LookupError(
            f"Feature Expressions: Part Navigator row not found: {name!r}")

    def close_part_navigator(self) -> None:
        """Close the Part Navigator tab (the docked one or the maximized one)."""
        if not self.part_navigator_visible():
            return
        # The resource-bar icon is a toggle: clicking it again returns to the
        # part view (and leaves the Part Navigator dock collapsed).  Clicking
        # the neighbouring part tab's X would close the part instead.
        for x, y in self.RAIL_CANDIDATES:
            self.op.move(x, y)
            self.op.wait(2.0)
            tip = self.op.ocr(region=(30, max(0, y - 40), 420, 200))
            if any("part navigator" in line.text.lower() for line in tip):
                self.op.click(x, y)
                self.op.wait(1.8)
                if not self.part_navigator_visible():
                    return
        raise LookupError("Feature Expressions: Part Navigator did not close")

    # ------------------------------------------------------------- graphics
    def select_in_graphics(self, x: int, y: int) -> str:
        """Click model geometry at a screen point to select its feature.

        Clicking any face of a feature selects that feature (NX reports
        ``Block(1) selected`` in the status line) and the table follows.
        """
        self.dialog.focus()
        self.op.click(int(x), int(y))
        self.op.wait(1.2)
        return self.displaying()

    def clear_selection(self, x: int, y: int) -> str:
        """Click an empty viewport point to clear the feature selection."""
        self.dialog.focus()
        self.op.click(int(x), int(y))
        self.op.wait(0.8)
        return self.displaying()

    def selected(self) -> str:
        """The NX status-line selection text (``Block(1) selected``)."""
        for line in self.op.ocr(region=(0, 985, 1200, 30)):
            text = line.text.strip()
            if text and "selected" in text.lower() and "select a feature" not in text.lower():
                return text
        return ""


class ExpressionsFooter(_Part):
    """OK / Apply / Cancel and the Cancel Expression Changes prompt."""

    def _button(self, label: str, *, settle: float = 1.6) -> None:
        rect = self.dialog.ensure_visible()
        self.dialog.focus()
        line = None
        for _ in range(3):
            line = next((x for x in self.lines()
                         if x.text.strip() == label and x.center[1] > rect.y + rect.height - 100), None)
            if line is not None:
                break
            self.op.wait(0.3)
        if line is None:
            raise LookupError(f"Expressions: footer button not found: {label!r}")
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self) -> None:
        self._button("OK", settle=1.8)

    def apply(self) -> None:
        self._button("Apply")

    def cancel(self, *, answer: str = "No", settle: float = 1.0) -> str:
        """Press Cancel; answer the ``Cancel Expression Changes`` prompt.

        ``answer='No'`` discards pending expression edits, ``'Yes'`` updates and
        preserves them.  Returns the prompt text (empty when no prompt came up).
        """
        self._button("Cancel", settle=1.1)
        prompt = ""
        end = time.time() + 4.0
        while time.time() < end:
            box = next((w for w in windows()
                        if w.title.strip() == "Cancel Expression Changes"), None)
            if box is not None:
                box.focus()
                self.op.wait(0.3)
                lines = self.op.ocr(full_screen=True)
                prompt = " ".join(x.text.strip() for x in lines
                                  if box.rect.x - 5 <= x.center[0] <= box.rect.x + box.rect.width
                                  and box.rect.y - 5 <= x.center[1] <= box.rect.y + box.rect.height)
                hit = next((x for x in lines if x.text.strip() == answer), None)
                if hit is not None:
                    self.op.click(*hit.center)
                    self.op.wait(1.3)
                return prompt
            time.sleep(0.4)
        return prompt


class ExpressionsDialog:
    """The NX 2606 **Tools > Expressions** window."""

    WINDOW_TITLE = EXPRESSIONS_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window or self._find()
        if self.window is None:
            raise LookupError("Expressions window is not open")
        self.visibility = ExpressionsVisibility(self)
        self.actions = ExpressionsActions(self)
        self.table = ExpressionsTable(self)
        self.import_export = ExpressionsImportExport(self)
        self.settings = ExpressionsSettings(self)
        self.footer = ExpressionsFooter(self)
        self.feature_expressions = FeatureExpressions(self)

    # ------------------------------------------------------------------ window
    @staticmethod
    def _find() -> Window | None:
        return next((w for w in windows() if w.title.strip() == EXPRESSIONS_TITLE), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "ExpressionsDialog":
        """Return the open dialog, opening Tools > Expressions when needed.

        NX can take several seconds to materialise the window after the ribbon
        click; this helper polls up to ``timeout`` seconds.
        """
        window = cls._find()
        if window is None:
            op.focus()
            op.wait(0.3)
            tools = next((x for x in op.ocr(full_screen=True)
                          if x.text.strip() == "Tools"), None)
            if tools is not None:
                op.click(*tools.center)
                op.wait(1.0)
            entry = next((x for x in op.ocr(full_screen=True)
                          if x.text.strip().lower() == "expressions"), None)
            if entry is not None:
                op.click(*entry.center)
            deadline = time.time() + timeout
            while time.time() < deadline:
                window = cls._find()
                if window is not None:
                    break
                op.wait(0.5)
        if window is None:
            raise RuntimeError("Expressions dialog did not open")
        window.focus()
        op.wait(0.3)
        dialog = cls.__new__(cls)
        dialog.op = op
        dialog.window = window
        dialog.visibility = ExpressionsVisibility(dialog)
        dialog.actions = ExpressionsActions(dialog)
        dialog.table = ExpressionsTable(dialog)
        dialog.import_export = ExpressionsImportExport(dialog)
        dialog.settings = ExpressionsSettings(dialog)
        dialog.footer = ExpressionsFooter(dialog)
        dialog.feature_expressions = FeatureExpressions(dialog)
        dialog.ensure_visible()
        return dialog

    def refresh(self) -> None:
        window = self._find()
        if window is not None:
            self.window = window

    def focus(self) -> None:
        self.window.focus()
        self.refresh()

    def read_lines(self) -> list["OcrLine"]:
        self.refresh()
        rect = self.window.rect
        return [line for line in self.op.ocr(full_screen=True)
                if rect.x - 5 <= line.center[0] <= rect.x + rect.width + 5
                and rect.y - 5 <= line.center[1] <= rect.y + rect.height + 5]

    def ensure_visible(self):
        """Move the window left when its table is parked off-screen."""
        self.refresh()
        shot = self.op.screenshot_full()
        screen_width = shot.width
        rect = self.window.rect
        if rect.x + rect.width > screen_width + 20:
            target_x = max(0, screen_width - rect.width - 104)
            self.window.focus()
            self.op.wait(0.2)
            self.op.drag(rect.x + 100, rect.y + 12, target_x + 100, rect.y + 12,
                         duration=1.2, steps=30)
            self.op.wait(0.8)
            self.refresh()
        return self.window.rect

    def exists(self) -> bool:
        return self._find() is not None

    def close_window(self) -> None:
        """Click the title-bar X of the Expressions window."""
        self.focus()
        rect = self.window.rect
        self.op.click(rect.x + rect.width - 20, rect.y + 14)
        self.op.wait(0.8)

    def names(self) -> list[str]:
        return self.table.names()

    def count(self) -> int:
        return self.table.count()

    def add(self, name: str, formula: str, **kwargs) -> None:
        self.table.add(name, formula, **kwargs)

    def edit_formula(self, name: str, formula: str) -> None:
        self.table.edit_formula(name, formula)

    def delete(self, name: str, *, confirm: bool = True) -> dict:
        return self.table.delete(name, confirm=confirm)

    def show_type(self, value: str) -> str:
        return self.visibility.select_show(value)

    def select_groups(self, value: str) -> str:
        return self.visibility.select_groups(value)

    def filter(self) -> ExpressionsFilter:
        return self.visibility.filter()

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self, **kwargs) -> str:
        return self.footer.cancel(**kwargs)
