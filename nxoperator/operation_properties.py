"""Objects for the NX 2606 CAM **CAM Machining Operation Properties** dialog.

In the Manufacturing application select a generated operation in the Operation
Navigator and choose **Home -> Actions -> Properties**.  The dialog has two
tabs and two interaction methods::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    props = op.open_operation_properties()          # dialog for FACE_MILL_MIDPASS
    print(props.attributes.name())                  # 'FACE_MILL_MIDPASS'
    print([a.title for a in props.traditional.attributes()])
    props.traditional.add_attribute("WORK3_REVIEW_NOTE", "manual demo")
    props.traditional.set_value("manual demo 2")
    props.traditional.accept_edit()
    props.apply(); props.ok()

    props.bulk.interaction.set("Bulk Edit")
    props.bulk.table_display.set("Attributes in Rows")
    print(props.bulk.rows())
    props.bulk.edit_value("WORK3_REVIEW_NOTE", "bulk edited")
    props.bulk.expression_formula("WORK3_REVIEW_NOTE")
    props.bulk.edit()

Observed NX 2606 layout (English UI, dialog 700x911 at x=730, y=0):

* **Title bar** - ``?`` Help opens the NX documentation, ``X`` closes the
  dialog; ``Esc`` when the dialog has focus also closes it (discarding
  unapplied edits).
* **Tabs** - **Attributes** (default after a fresh open; remembers the last tab
  otherwise) and **General**.
* **Attributes / Context / Interaction Method** - drop-down with exactly
  ``Traditional`` and ``Bulk Edit``.  ``Traditional`` shows a tree table plus
  form fields and five icon buttons (New, Cut, Copy, Paste, Delete).  ``Bulk
  Edit`` shrinks the dialog to 649x703 and shows a spreadsheet-style table
  with four icon buttons (New Attribute, Expression Formula, Clear Contents,
  Export to Spreadsheet) and a ``Table Display`` choice (``Attributes in
  Columns`` / ``Attributes in Rows``).
* **Attributes / CAM Machining Operation Attributes** - filter radios ``All``,
  ``Required``, ``Unset`` and the ``Managed Only`` check box.  On the fixture
  (FACE_MILL_MIDPASS template) All shows GENERATED ON and the
  NX$CAM_TEMPLATE attributes CAM_PICTURE, CAM_TEXT, CAM_TOOLTIP; Required,
  Unset and Managed Only show an empty table.  Clicking the ``Title/Alias``
  header toggles ascending/descending sorting.  Right-clicking the empty table
  area opens Export to Browser, Export to Spreadsheet, Expand All, Collapse
  All and Paste; right-clicking a row or cell opens Cut, Copy and Delete.
* **Traditional attribute form** - selecting an attribute fills Title/Alias,
  Data Type and Value and changes the check button caption from ``Add New
  Attribute`` to ``Accept Edit``.  A new attribute needs a Title/Alias and a
  Value (Category optional); Data Type offers Null, Boolean, Integer, Number,
  String and Date.  ``Allow Multiple Values`` is a check box above the form.
  Values are written to the operation with Apply/OK.
* **Bulk Edit** - cells are edited by double-clicking (Enter commits).
  ``Expression Formula`` opens a small dialog displaying the attribute and its
  current expression; it applies to Boolean, Integer, Number and String
  attributes and not to read-only or locked attributes.  ``Clear Contents``
  clears editable cells (required, read-only and inherited values are not
  cleared).  ``Export to Spreadsheet`` is wrapped.
* **Export group** (bottom of Attributes, Traditional) - expands to ``Export
  Attributes to Information Window`` which opens the NX ``Information``
  listing (Set / Unset attributes by category).
* **General** - read the operation ``Name`` and rename it.  The ``Information``
  section only carries an information icon.  OK/Apply/Cancel are at the
  bottom right.

The module only uses OCR, pointer and keyboard input through :class:`NXOperator`.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "OPERATION_PROPERTIES_TITLE",
    "OPERATION_PROPERTIES_INFORMATION_TITLE",
    "OPERATION_PROPERTIES_TABS",
    "OPERATION_PROPERTIES_INTERACTION_METHODS",
    "OPERATION_PROPERTIES_FILTERS",
    "OPERATION_PROPERTIES_DATA_TYPES",
    "OPERATION_PROPERTIES_TABLE_DISPLAYS",
    "OPERATION_PROPERTIES_TRADITIONAL_TOOLBAR",
    "OPERATION_PROPERTIES_BULK_TOOLBAR",
    "OPERATION_PROPERTIES_EMPTY_MENU",
    "OPERATION_PROPERTIES_ROW_MENU",
    "OPERATION_PROPERTIES_FOOTER",
    "AttributeRow",
    "parse_attribute_rows",
    "parse_bulk_rows",
    "parse_general",
    "parse_expression_dialog",
    "InformationWindow",
    "ExpressionFormulaDialog",
    "InteractionMethodChoice",
    "TableDisplayChoice",
    "TraditionalAttributesTab",
    "BulkEditTab",
    "GeneralTab",
    "PropertiesFooter",
    "PropertiesDialogOptions",
    "OperationPropertiesDialog",
    "open_operation_properties",
]

OPERATION_PROPERTIES_TITLE = "CAM Machining Operation Properties"
OPERATION_PROPERTIES_INFORMATION_TITLE = "Information"
OPERATION_PROPERTIES_TABS = ("Attributes", "General")
OPERATION_PROPERTIES_INTERACTION_METHODS = ("Traditional", "Bulk Edit")
OPERATION_PROPERTIES_FILTERS = ("All", "Required", "Unset")
OPERATION_PROPERTIES_DATA_TYPES = ("Null", "Boolean", "Integer", "Number", "String", "Date")
OPERATION_PROPERTIES_TABLE_DISPLAYS = ("Attributes in Columns", "Attributes in Rows")
OPERATION_PROPERTIES_TRADITIONAL_TOOLBAR = ("New", "Cut", "Copy", "Paste", "Delete")
OPERATION_PROPERTIES_BULK_TOOLBAR = (
    "New Attribute", "Expression Formula", "Clear Contents", "Export to Spreadsheet",
)
OPERATION_PROPERTIES_EMPTY_MENU = (
    "Export to Browser", "Export to Spreadsheet", "Expand All", "Collapse All", "Paste",
)
OPERATION_PROPERTIES_ROW_MENU = ("Cut", "Copy", "Delete")
OPERATION_PROPERTIES_FOOTER = ("OK", "Apply", "Cancel")

#: Layout of the five icon buttons in Traditional, relative to the dialog origin.
_TRADITIONAL_TOOLBAR_OFFSETS = {"New": 524, "Cut": 555, "Copy": 590, "Paste": 623, "Delete": 658}
#: Layout of the four icon buttons in Bulk Edit, relative to the dialog origin.
_BULK_TOOLBAR_OFFSETS = {"New Attribute": 502, "Expression Formula": 541,
                         "Clear Contents": 576, "Export to Spreadsheet": 611}
_TOOLBAR_Y = 622


def _key(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _norm(text: str | None) -> str:
    return " ".join((text or "").split())


def _contains(window: Window, line: "OcrLine", pad: int = 4) -> bool:
    rect = window.rect
    return (rect.x - pad <= line.x <= rect.x + rect.width + pad
            and rect.y - pad <= line.y <= rect.y + rect.height + pad)


def _window_lines(op: "NXOperator", window: Window, *, pad: int = 4) -> list["OcrLine"]:
    return [line for line in op.ocr(full_screen=True) if _contains(window, line, pad)]


def _find(lines: Iterable["OcrLine"], wanted: str, *, contains: bool = False) -> "OcrLine | None":
    needle = _key(wanted)
    for line in lines:
        key = _key(line.text)
        if (needle in key) if contains else (key == needle):
            return line
    return None


def _nearest(lines: Iterable["OcrLine"], y: int, lo: int, hi: int, *,
             tol: int = 14, left: int = 0) -> "OcrLine | None":
    best, best_delta = None, None
    for line in lines:
        if not (lo <= line.x - left < hi):
            continue
        delta = abs(line.y - y)
        if delta <= tol and (best_delta is None or delta < best_delta):
            best, best_delta = line, delta
    return best


@dataclass(frozen=True)
class AttributeRow:
    """One row of the operation-attributes tree or the bulk table."""

    title: str
    value: str = ""
    units: str = ""
    data_type: str = ""
    category: str = ""
    kind: str = "attribute"

    @property
    def name(self) -> str:
        return self.title


def parse_attribute_rows(lines: Sequence["OcrLine"], left: int = 0) -> list[AttributeRow]:
    """Parse the Traditional ``Attributes`` tree from OCR lines.

    ``left`` is the screen x of the dialog (730 on the reference desktop).
    Category rows are indented less than 45 px; attributes are indented 45-305
    px and carry a value/type in the columns to the right.
    """
    header = None
    for line in lines:
        if _key(line.text) == "titlealias" and 15 <= line.x - left < 220:
            header = line
            break
    if header is None:
        return []
    bottom_line = next((l for l in lines if _key(l.text) == "allowmultiplevalues"), None)
    bottom = (bottom_line.y - 4) if bottom_line is not None else 100000
    title_lines = [l for l in lines
                   if l.y > header.y + 12 and l.y < bottom
                   and 45 <= l.x - left < 305 and _norm(l.text)]
    value_lines = [l for l in lines if l.y > header.y + 12 and l.y < bottom
                   and 305 <= l.x - left < 445]
    unit_lines = [l for l in lines if l.y > header.y + 12 and l.y < bottom
                  and 445 <= l.x - left < 520]
    type_lines = [l for l in lines if l.y > header.y + 12 and l.y < bottom
                  and 520 <= l.x - left < 585]
    # Category rows: low indent, no value/type on the same row.
    rows: list[tuple[int, AttributeRow]] = []
    category_rows: list[tuple[int, str]] = []
    for line in lines:
        if not (header.y + 12 < line.y < bottom):
            continue
        xrel = line.x - left
        text = _norm(line.text)
        if not text or xrel >= 45:
            continue
        if (_nearest(value_lines, line.y, 305, 445, left=left) is None
                and _nearest(type_lines, line.y, 520, 585, left=left) is None):
            category_rows.append((line.y, text))
            rows.append((line.y, AttributeRow(title=text, kind="category", category=text)))
    for line in title_lines:
        text = _norm(line.text)
        value = _nearest(value_lines, line.y, 305, 445, left=left)
        dtype = _nearest(type_lines, line.y, 520, 585, left=left)
        if value is None and dtype is None:
            continue
        units = _nearest(unit_lines, line.y, 445, 520, left=left)
        category = ""
        for cat_y, cat_text in sorted(category_rows):
            if cat_y <= line.y + 6:
                category = cat_text
        rows.append((line.y, AttributeRow(
            title=text,
            value=_norm(value.text) if value is not None else "",
            units=_norm(units.text) if units is not None else "",
            data_type=_norm(dtype.text) if dtype is not None else "",
            category=category,
        )))
    rows.sort(key=lambda item: item[0])
    # Drop duplicate categories when OCR emits the same row twice.
    result: list[AttributeRow] = []
    seen: set[tuple[int, str]] = set()
    for y, row in rows:
        token = (round(y / 6), row.kind + ":" + row.title)
        if token in seen:
            continue
        seen.add(token)
        result.append(row)
    return result


def parse_bulk_rows(lines: Sequence["OcrLine"], left: int = 0) -> list[AttributeRow]:
    """Parse the Bulk Edit table in **Attributes in Rows** display.

    Row numbers are in the left gutter (``xrel < 45``), attribute names are at
    ``45 <= xrel < 295`` and values start at ``xrel >= 295``.  A name row
    without a value on the same line is a category row.
    """
    header = None
    for line in lines:
        if _key(line.text) == "name" and 20 <= line.x - left < 120:
            header = line
            break
    if header is None:
        return []
    ok = next((l for l in lines if _key(l.text) == "ok" and l.y > header.y), None)
    bottom = (ok.y - 30) if ok is not None else 100000
    name_lines = [l for l in lines if l.y > header.y + 12 and l.y < bottom
                  and 45 <= l.x - left < 280 and _norm(l.text)]
    value_lines = [l for l in lines if l.y > header.y + 12 and l.y < bottom
                   and 280 <= l.x - left < 641]
    rows: list[tuple[int, AttributeRow]] = []
    category = ""
    for line in sorted(name_lines, key=lambda l: l.y):
        value = _nearest(value_lines, line.y, 280, 641, tol=12, left=left)
        text = _norm(line.text)
        if value is None:
            category = text
            rows.append((line.y, AttributeRow(title=text, kind="category", category=text)))
        else:
            rows.append((line.y, AttributeRow(
                title=text, value=_norm(value.text), category=category,
            )))
    rows.sort(key=lambda item: item[0])
    return [row for _, row in rows]


def parse_general(lines: Sequence["OcrLine"], left: int = 0) -> dict:
    """Parse the General tab: operation Name and the Information section."""
    name_label = None
    for line in lines:
        if _key(line.text) == "name" and line.y < 150 and line.x - left < 120:
            name_label = line
            break
    if name_label is None:
        return {"name": None, "information": False}
    candidates = [l for l in lines
                  if name_label.y + 14 <= l.y <= name_label.y + 48
                  and l.x - left < 400 and _norm(l.text)
                  and _key(l.text) not in ("information",)]
    candidates.sort(key=lambda l: (l.y, l.x))
    info = any(_key(l.text) == "information" for l in lines)
    return {"name": _norm(candidates[0].text) if candidates else None, "information": info}


def parse_expression_dialog(lines: Sequence["OcrLine"], left: int = 0) -> dict:
    """Parse the small Expression Formula dialog (attribute caption + expression)."""
    title = next((l for l in lines if _key(l.text) == "expressionformula"), None)
    if title is None:
        return {"attribute": None, "expression": None}
    candidates = [l for l in lines
                  if title.y + 35 <= l.y <= title.y + 85 and l.x - left > 120 and _norm(l.text)]
    candidates.sort(key=lambda l: (l.y, l.x))
    expr = None
    for line in candidates:
        key = _key(line.text)
        if key in ("ok", "apply", "cancel"):
            continue
        expr = _norm(line.text)
        break
    attr = None
    for line in lines:
        if title.y + 35 <= line.y <= title.y + 85 and 0 <= line.x - left <= 120:
            key = _key(line.text)
            if key not in ("value", "ok", "apply", "cancel") and _norm(line.text):
                attr = _norm(line.text)
                break
    return {"attribute": attr, "expression": expr}


class _Part:
    def __init__(self, dialog: "OperationPropertiesDialog") -> None:
        self.dialog = dialog

    @property
    def op(self) -> "NXOperator":
        return self.dialog.op

    @property
    def window(self) -> Window:
        return self.dialog.window

    def lines(self, *, fresh: bool = True) -> list["OcrLine"]:
        return self.dialog.lines(fresh=fresh)

    def _label(self, text: str, *, contains: bool = False, y0: int | None = None,
               y1: int | None = None, x0: int | None = None, x1: int | None = None) -> "OcrLine":
        wanted = _key(text)
        rect = self.window.rect
        matches = []
        for line in self.lines():
            key = _key(line.text)
            if not ((wanted in key) if contains else (key == wanted)):
                continue
            if y0 is not None and line.y < y0:
                continue
            if y1 is not None and line.y > y1:
                continue
            if x0 is not None and line.x < x0:
                continue
            if x1 is not None and line.x > x1:
                continue
            matches.append(line)
        if not matches:
            raise LookupError("%s: OCR label not visible: %r" % (self.window.title, text))
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]


class InteractionMethodChoice(_Part):
    """``Context -> Interaction Method`` drop-down."""

    label = "Interaction Method"
    options = OPERATION_PROPERTIES_INTERACTION_METHODS

    def value(self) -> str | None:
        anchor = self._label(self.label)
        for line in self.lines():
            if line.x < anchor.x + 100:
                continue
            if abs(line.y - anchor.y) <= 18:
                text = _norm(line.text)
                if _key(text) in {_key(o) for o in self.options}:
                    return next(o for o in self.options if _key(o) == _key(text))
        return None

    def open(self, *, settle: float = 0.6) -> None:
        anchor = self._label(self.label)
        self.op.click(int(self.window.rect.x + self.window.rect.width - 32),
                      int(anchor.center[1]))
        self.op.wait(settle)

    def option_texts(self) -> tuple[str, ...]:
        self.open()
        lines = self.op.ocr(full_screen=True)
        found: list[str] = []
        for line in lines:
            text = _norm(line.text)
            key = _key(text)
            match = next((o for o in self.options if _key(o) == key), None)
            if match and line.y >= 90 and match not in found:
                found.append(match)
        self.op.chord("esc")
        self.op.wait(0.3)
        return tuple(found)

    def set(self, value: str, *, settle: float = 2.0) -> None:
        if value not in self.options:
            raise ValueError("Interaction Method must be one of %s" % (self.options,))
        if self.value() == value:
            return
        anchor = self._label(self.label)
        self.open()
        target = None
        for line in self.op.ocr(full_screen=True):
            if _key(line.text) == _key(value) and line.x > anchor.x + 100 and line.y >= anchor.y - 4:
                target = line
                break
        if target is None:
            self.op.chord("esc")
            raise LookupError("Interaction Method option not found: %r" % value)
        self.op.click(*target.center)
        self.op.wait(settle)
        self.dialog.refresh()


class TableDisplayChoice(_Part):
    """``Table Display`` drop-down inside Bulk Edit."""

    label = "Table Display"
    options = OPERATION_PROPERTIES_TABLE_DISPLAYS

    def value(self) -> str | None:
        anchor = self._label(self.label)
        for line in self.lines():
            if line.x < anchor.x + 300:
                continue
            if abs(line.y - anchor.y) <= 18:
                text = _norm(line.text)
                for option in self.options:
                    if _key(option) == _key(text):
                        return option
        return None

    def open(self, *, settle: float = 0.6) -> None:
        anchor = self._label(self.label)
        self.op.click(int(self.window.rect.x + self.window.rect.width - 32),
                      int(anchor.center[1]))
        self.op.wait(settle)

    def set(self, value: str, *, settle: float = 1.2) -> None:
        if value not in self.options:
            raise ValueError("Table Display must be one of %s" % (self.options,))
        if self.value() == value:
            return
        anchor = self._label(self.label)
        self.open()
        target = None
        for line in self.op.ocr(full_screen=True):
            if _key(line.text) == _key(value) and line.x > anchor.x + 250 and line.y >= anchor.y - 4:
                target = line
                break
        if target is None:
            self.op.chord("esc")
            raise LookupError("Table Display option not found: %r" % value)
        self.op.click(*target.center)
        self.op.wait(settle)


class TraditionalAttributesTab(_Part):
    """The Attributes tab in Traditional interaction mode."""

    def __init__(self, dialog: "OperationPropertiesDialog") -> None:
        super().__init__(dialog)
        self.interaction = dialog.interaction_method
        self._filter = "All"
        self._managed_only = False

    # ----------------------------------------------------------- filtering
    def _managed_line(self) -> "OcrLine":
        return self._label("Managed Only")

    def set_filter(self, value: str, *, settle: float = 0.6) -> None:
        if value not in OPERATION_PROPERTIES_FILTERS:
            raise ValueError("filter must be one of %s" % (OPERATION_PROPERTIES_FILTERS,))
        self.dialog.show_attributes()
        self.interaction.set("Traditional")
        anchor = self._managed_line()
        offsets = {"All": 31, "Required": 78, "Unset": 146}
        self.op.click(int(self.window.rect.x + offsets[value]), int(anchor.y - 12))
        self.op.wait(settle)
        self._filter = value

    @property
    def filter(self) -> str:
        return self._filter

    def set_managed_only(self, checked: bool = True, *, settle: float = 0.6) -> None:
        self.dialog.show_attributes()
        self.interaction.set("Traditional")
        anchor = self._managed_line()
        self.op.click(int(self.window.rect.x + 31), int(anchor.center[1]))
        self.op.wait(settle)
        self._managed_only = checked

    @property
    def managed_only(self) -> bool:
        return self._managed_only

    # --------------------------------------------------------------- table
    def rows(self) -> list[AttributeRow]:
        self.dialog.show_attributes()
        self.dialog.refresh()
        return parse_attribute_rows(self.lines(), self.window.rect.x)

    def attributes(self) -> list[AttributeRow]:
        return [row for row in self.rows() if row.kind == "attribute"]

    def sort_toggle(self, *, settle: float = 0.6) -> None:
        self.dialog.show_attributes()
        header = self._label("Title/Alias")
        self.op.click(int(header.center[0]), int(header.center[1]))
        self.op.wait(settle)

    def collapse_all(self) -> None:
        self._empty_menu("Collapse All")

    def expand_all(self) -> None:
        self._empty_menu("Expand All")

    def _open_empty_menu(self) -> None:
        rect = self.window.rect
        # (1100, 450) on the reference 700x911 dialog: empty table space where
        # OCR reliably reads all five popup items (the centre drops items).
        self.op.click(int(rect.x + 370), int(rect.y + 450), button="right")
        self.op.wait(0.6)
        # The popup needs a painted frame before OCR can see its items.
        self.op.screenshot()

    def _empty_menu(self, item: str) -> None:
        self._open_empty_menu()
        target = next((l for l in self.op.ocr(full_screen=True)
                       if _key(l.text) == _key(item) and l.x > self.window.rect.x + 250), None)
        if target is None:
            self.op.chord("esc")
            raise LookupError("table menu item not found: %r" % item)
        self.op.click(*target.center)
        self.op.wait(0.8)

    def empty_menu_items(self) -> tuple[str, ...]:
        self._open_empty_menu()
        found: list[str] = []
        for line in self.op.ocr(full_screen=True):
            text = _norm(line.text)
            key = _key(text)
            match = next((m for m in OPERATION_PROPERTIES_EMPTY_MENU if _key(m) == key), None)
            if match and line.x > self.window.rect.x + 250 and match not in found:
                found.append(match)
        self.op.chord("esc")
        self.op.wait(0.3)
        return tuple(found)

    def select(self, title: str, *, settle: float = 0.7) -> AttributeRow:
        self.dialog.show_attributes()
        rows = self.rows()
        target = next((r for r in rows if r.kind == "attribute" and _key(r.title) == _key(title)), None)
        if target is None:
            target = next((r for r in rows if r.kind == "attribute" and _key(title) in _key(r.title)), None)
        if target is None:
            raise LookupError("attribute row not visible: %r" % title)
        line = next((l for l in self.lines()
                     if _key(l.text) == _key(target.title)
                     and 45 <= l.x - self.window.rect.x < 305), None)
        if line is None:
            raise LookupError("attribute row OCR line not visible: %r" % title)
        self.op.click(*line.center)
        self.op.wait(settle)
        return target

    # ---------------------------------------------------------------- form
    def detail(self) -> dict:
        self.dialog.show_attributes()
        lines = self.lines()
        left = self.window.rect.x
        result: dict = {"title": None, "value": None, "data_type": None, "category": None,
                        "mode": None, "expression": None}
        title_label = next((l for l in lines if _key(l.text) == "titlealias" and l.y > 600
                            and l.x - left < 220), None)
        dtype_label = next((l for l in lines if _key(l.text) == "datatype" and l.y > 600), None)
        value_label = next((l for l in lines if _key(l.text) == "value" and l.y > 600
                            and l.x - left < 120), None)
        cat_label = next((l for l in lines if _key(l.text).startswith("categoryoptional")), None)
        expr_label = next((l for l in lines if "expressionformula" in _key(l.text)
                           and ":" in l.text and l.y > 600), None)

        def field_at(label: "OcrLine | None") -> str | None:
            if label is None:
                return None
            candidates = [l for l in lines if l.x - left > 470 and abs(l.y - label.y) <= 18
                          and _norm(l.text)]
            # Prefer the exact row; an empty edit box yields no OCR text.
            return _norm(candidates[0].text) if candidates else None

        result["title"] = field_at(title_label)
        result["data_type"] = field_at(dtype_label)
        if expr_label is not None:
            result["expression"] = field_at(expr_label)
        else:
            result["value"] = field_at(value_label)
        if cat_label is not None:
            result["category"] = field_at(cat_label)
        accept = next((l for l in lines if _key(l.text) == "acceptedit"), None)
        add = next((l for l in lines if _key(l.text) == "addnewattribute"), None)
        result["mode"] = "accept" if accept is not None else ("add" if add is not None else None)
        return result

    def _field(self, label: "OcrLine", text: str) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + int(rect.width * 0.78)), int(label.center[1]))
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        if text:
            self.op.type_text(text)
        self.op.wait(0.35)

    def set_title(self, title: str) -> None:
        label = next((l for l in self.lines() if _key(l.text) == "titlealias" and l.y > 600
                      and l.x - self.window.rect.x < 220), None)
        if label is None:
            raise LookupError("Title/Alias field is not visible")
        self._field(label, title)

    def set_value(self, value: str) -> None:
        label = next((l for l in self.lines() if _key(l.text) == "value" and l.y > 600
                      and l.x - self.window.rect.x < 120), None)
        if label is None:
            raise LookupError("Value field is not visible")
        self._field(label, value)

    def set_category(self, category: str) -> None:
        label = next((l for l in self.lines() if _key(l.text).startswith("categoryoptional")), None)
        if label is None:
            raise LookupError("Category field is not visible")
        self._field(label, category)

    def set_data_type(self, data_type: str) -> None:
        if data_type not in OPERATION_PROPERTIES_DATA_TYPES:
            raise ValueError("Data Type must be one of %s" % (OPERATION_PROPERTIES_DATA_TYPES,))
        label = next((l for l in self.lines() if _key(l.text) == "datatype" and l.y > 600), None)
        if label is None:
            raise LookupError("Data Type field is not visible")
        rect = self.window.rect
        self.op.click(int(rect.x + rect.width - 32), int(label.center[1]))
        self.op.wait(0.6)
        target = None
        for line in self.op.ocr(full_screen=True):
            if _key(line.text) == _key(data_type) and line.x > rect.x + 450:
                target = line
                break
        if target is None:
            self.op.chord("esc")
            raise LookupError("Data Type option not found: %r" % data_type)
        self.op.click(*target.center)
        self.op.wait(0.5)

    def _check_button(self) -> "OcrLine":
        label = next((l for l in self.lines()
                      if _key(l.text) in ("addnewattribute", "acceptedit") and l.y > 600), None)
        if label is None:
            raise LookupError("attribute check button label not visible")
        return label

    def add_attribute(self, title: str, value: str = "", data_type: str = "String",
                      *, category: str | None = None) -> list[AttributeRow]:
        """Create a new attribute in Traditional mode and return the table rows."""
        self.dialog.show_attributes()
        self.interaction.set("Traditional")
        self._toolbar("New")
        if category:
            self.set_category(category)
        self.set_title(title)
        if data_type != "String":
            self.set_data_type(data_type)
        self.set_value(value)
        button = self._check_button()
        self.op.click(int(self.window.rect.x + self.window.rect.width - 37), int(button.center[1]))
        self.op.wait(1.2)
        return self.rows()

    def accept_edit(self, *, settle: float = 1.0) -> None:
        button = self._check_button()
        self.op.click(int(self.window.rect.x + self.window.rect.width - 37), int(button.center[1]))
        self.op.wait(settle)

    def edit_value(self, title: str, value: str) -> dict:
        self.select(title)
        self.set_value(value)
        self.accept_edit()
        return self.detail()

    def _toolbar(self, name: str) -> None:
        if name not in _TRADITIONAL_TOOLBAR_OFFSETS:
            raise ValueError("unknown Traditional toolbar button: %r" % name)
        self.op.click(int(self.window.rect.x + _TRADITIONAL_TOOLBAR_OFFSETS[name]),
                      int(self.window.rect.y + _TOOLBAR_Y))
        self.op.wait(0.5)

    def delete(self, title: str) -> None:
        self.select(title)
        self._toolbar("Delete")
        self.op.wait(0.8)

    def cut(self, title: str) -> None:
        self.select(title)
        self._toolbar("Cut")

    def copy(self, title: str) -> None:
        self.select(title)
        self._toolbar("Copy")

    def paste(self) -> None:
        self._toolbar("Paste")

    def set_allow_multiple_values(self, checked: bool = True, *, settle: float = 0.6) -> None:
        self.dialog.show_attributes()
        label = next((l for l in self.lines() if _key(l.text) == "allowmultiplevalues"), None)
        if label is None:
            raise LookupError("Allow Multiple Values check box is not visible")
        self.op.click(int(self.window.rect.x + 31), int(label.center[1]))
        self.op.wait(settle)

    # --------------------------------------------------------------- export
    def _export_command_line(self) -> "OcrLine | None":
        return next((l for l in self.lines()
                     if "exportattributestoinformationwindow" in _key(l.text)), None)

    def expand_export(self, *, timeout: float = 8.0) -> None:
        self.dialog.show_attributes()
        if self._export_command_line() is not None:
            return
        label = next((l for l in self.lines() if _key(l.text) == "export" and l.y > 780), None)
        if label is None:
            raise LookupError("Export group is not visible")
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.op.click(int(label.x + 18), int(label.y + 3))
            self.op.wait(0.5)
            if self._export_command_line() is not None:
                self.dialog.refresh()
                return
            self.dialog.refresh()
            label = next((l for l in self.lines()
                          if _key(l.text) == "export" and l.y > 780), None)
            if label is None:
                break
        raise LookupError("Export group did not expand")

    def collapse_export(self, *, settle: float = 0.8) -> None:
        self.dialog.show_attributes()
        label = next((l for l in self.lines() if _key(l.text) == "export" and l.y > 780), None)
        if label is not None and any("exportattributestoinformationwindow" in _key(l.text)
                                     for l in self.lines()):
            self.op.click(int(label.x + 18), int(label.y + 3))
            self.op.wait(settle)
            self.dialog.refresh()

    def export_to_information(self, *, timeout: float = 20.0) -> "InformationWindow":
        self.expand_export()
        deadline = time.time() + timeout
        clicked = False
        while time.time() < deadline:
            if not clicked:
                label = self._export_command_line()
                if label is not None:
                    self.op.click(int(self.window.rect.right - 42), int(label.center[1]))
                    clicked = True
            info = next((w for w in windows() if w.process == "ugraf.exe"
                         and w.title.strip() == OPERATION_PROPERTIES_INFORMATION_TITLE), None)
            if info is not None:
                return InformationWindow(self.op, info)
            self.op.wait(0.4)
        if not clicked:
            raise LookupError("Export Attributes to Information Window is not visible")
        raise LookupError("Information window did not open")


class BulkEditTab(_Part):
    """The Attributes tab in Bulk Edit interaction mode."""

    def __init__(self, dialog: "OperationPropertiesDialog") -> None:
        super().__init__(dialog)
        self.interaction = dialog.interaction_method
        self.table_display = TableDisplayChoice(dialog)

    def _ensure_bulk(self) -> None:
        self.interaction.set("Bulk Edit")
        self.dialog.refresh()

    def rows(self, *, ensure_rows: bool = True) -> list[AttributeRow]:
        self._ensure_bulk()
        if ensure_rows:
            self.table_display.set("Attributes in Rows")
        self.dialog.refresh()
        return parse_bulk_rows(self.lines(), self.window.rect.x)

    def attributes(self) -> list[AttributeRow]:
        return [row for row in self.rows() if row.kind == "attribute"]

    def _row_line(self, title: str) -> "OcrLine":
        rows = self.rows()
        target = next((r for r in rows if r.kind == "attribute" and _key(r.title) == _key(title)), None)
        if target is None:
            target = next((r for r in rows if r.kind == "attribute" and _key(title) in _key(r.title)), None)
        if target is None:
            raise LookupError("bulk attribute row not visible: %r" % title)
        line = next((l for l in self.lines()
                     if _key(l.text) == _key(target.title)
                     and 45 <= l.x - self.window.rect.x < 295), None)
        if line is None:
            raise LookupError("bulk attribute OCR line not visible: %r" % title)
        return line

    def select_cell(self, title: str, column: str = "Value") -> "OcrLine":
        line = self._row_line(title)
        rect = self.window.rect
        x = rect.x + (390 if column.lower() == "value" else 180)
        self.op.click(int(x), int(line.center[1]))
        self.op.wait(0.5)
        return line

    def edit_value(self, title: str, value: str) -> dict:
        line = self.select_cell(title, "Value")
        rect = self.window.rect
        x = int(rect.x + 390)
        self.op.click(x, int(line.center[1]), count=2)
        self.op.wait(0.4)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        if value:
            self.op.type_text(value)
        self.op.wait(0.3)
        self.op.chord("enter")
        self.op.wait(1.0)
        return {"title": title, "value": value}

    def _toolbar(self, name: str) -> None:
        if name not in _BULK_TOOLBAR_OFFSETS:
            raise ValueError("unknown Bulk Edit toolbar button: %r" % name)
        self.op.click(int(self.window.rect.x + _BULK_TOOLBAR_OFFSETS[name]),
                      int(self.window.rect.y + _TOOLBAR_Y))
        self.op.wait(0.5)

    def new_attribute(self) -> None:
        self._ensure_bulk()
        self._toolbar("New Attribute")

    def clear_contents(self, title: str) -> None:
        self.select_cell(title, "Value")
        self._toolbar("Clear Contents")
        self.op.wait(0.8)

    def expression_formula(self, title: str, *, timeout: float = 12.0) -> "ExpressionFormulaDialog":
        self.select_cell(title, "Value")
        self._toolbar("Expression Formula")
        deadline = time.time() + timeout
        while time.time() < deadline:
            win = next((w for w in windows() if w.process == "ugraf.exe"
                        and w.title.strip() == "Expression Formula"), None)
            if win is not None:
                return ExpressionFormulaDialog(self.op, win)
            self.op.wait(0.3)
        raise LookupError("Expression Formula dialog did not open")

    def set_expression(self, title: str, expression: str) -> dict:
        dlg = self.expression_formula(title)
        dlg.set(expression)
        dlg.ok()
        return {"title": title, "expression": expression}

    def export_to_spreadsheet(self) -> None:
        self._ensure_bulk()
        self._toolbar("Export to Spreadsheet")
        self.op.wait(1.0)


class GeneralTab(_Part):
    """The General tab: operation name and information section."""

    def name(self) -> str | None:
        self.dialog.show_general()
        return parse_general(self.lines(), self.window.rect.x)["name"]

    def set_name(self, name: str, *, settle: float = 0.8) -> None:
        self.dialog.show_general()
        label = self._label("Name", y0=None, x1=self.window.rect.x + 120)
        rect = self.window.rect
        self.op.click(int(rect.x + 220), int(label.y + 25))
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        if name:
            self.op.type_text(name)
        self.op.wait(0.3)
        self.op.chord("tab")
        self.op.wait(settle)

    def information(self) -> dict:
        self.dialog.show_general()
        return parse_general(self.lines(), self.window.rect.x)


class PropertiesFooter(_Part):
    """OK / Apply / Cancel buttons."""

    def _click(self, label: str, *, settle: float = 1.0) -> None:
        rect = self.window.rect
        target = None
        for line in self.lines():
            if _key(line.text) == _key(label) and line.y > rect.y + rect.height - 90:
                target = line
                break
        if target is None:
            raise LookupError("footer button not visible: %r" % label)
        self.op.click(int(target.center[0]), int(target.center[1]))
        self.op.wait(settle)

    def ok(self, *, settle: float = 2.0) -> None:
        self._click("OK", settle=settle)

    def apply(self, *, settle: float = 2.0) -> None:
        self._click("Apply", settle=settle)

    def cancel(self, *, settle: float = 1.2) -> None:
        self._click("Cancel", settle=settle)


class PropertiesDialogOptions(_Part):
    """Title bar ? (Help) and X (Close)."""

    def help(self, *, settle: float = 0.6) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + rect.width - 58), int(rect.y + 12))
        self.op.wait(settle)

    def close(self, *, settle: float = 1.0) -> None:
        rect = self.window.rect
        self.op.click(int(rect.x + rect.width - 27), int(rect.y + 12))
        self.op.wait(settle)


class InformationWindow:
    """The NX ``Information`` listing opened by Export Attributes."""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.title = window.title.strip()

    def lines(self) -> list["OcrLine"]:
        return _window_lines(self.op, self.window)

    def text(self) -> str:
        return "\n".join(line.text for line in self.lines())

    def close(self, *, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.wait(0.2)
        self.op.chord("alt+f4")
        self.op.wait(settle)


class ExpressionFormulaDialog:
    """Small Expression Formula dialog opened from Bulk Edit."""

    TITLE = "Expression Formula"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.title = window.title.strip()

    def lines(self) -> list["OcrLine"]:
        return _window_lines(self.op, self.window)

    def detail(self) -> dict:
        return parse_expression_dialog(self.lines(), self.window.rect.x)

    def set(self, expression: str) -> None:
        rect = self.window.rect
        # The expression edit box occupies the right half of the dialog.
        self.op.click(int(rect.x + 180), int(rect.y + 62))
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        if expression:
            self.op.type_text(expression)
        self.op.wait(0.3)

    def _button(self, label: str, *, settle: float = 1.0) -> None:
        target = next((l for l in self.lines() if _key(l.text) == _key(label)), None)
        if target is None:
            raise LookupError("Expression Formula button not visible: %r" % label)
        self.op.click(*target.center)
        self.op.wait(settle)

    def ok(self, *, settle: float = 1.2) -> None:
        self._button("OK", settle=settle)

    def apply(self, *, settle: float = 1.2) -> None:
        self._button("Apply", settle=settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        self._button("Cancel", settle=settle)


class OperationPropertiesDialog:
    """NX 2606 CAM **CAM Machining Operation Properties** dialog."""

    TITLE = OPERATION_PROPERTIES_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.interaction_method = InteractionMethodChoice(self)
        self.traditional = TraditionalAttributesTab(self)
        self.bulk = BulkEditTab(self)
        self.general = GeneralTab(self)
        self.footer = PropertiesFooter(self)
        self.options = PropertiesDialogOptions(self)
        self._active_tab: str | None = None

    @classmethod
    def _find(cls, op: "NXOperator" = None) -> Window | None:
        return next((w for w in windows() if w.process == "ugraf.exe"
                     and w.title.strip() == cls.TITLE and w.rect.width >= 300), None)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "OperationPropertiesDialog":
        window = cls._find(op)
        if window is not None:
            return cls(op, window)
        op.focus()
        if row is not None:
            op.click(int(row[0]), int(row[1]))
            op.wait(1.0)
        deadline = time.time() + timeout
        while time.time() < deadline:
            window = cls._find(op)
            if window is not None:
                dlg = cls(op, window)
                # Wait for the first tab content to paint.
                op.wait(0.6)
                return dlg
            active = [w for w in windows() if w.process == "ugraf.exe"]
            if any(w.title.strip() == "Work in Progress" for w in active):
                op.wait(0.8)
                continue
            label = next((line for line in op.ocr(full_screen=True)
                          if _key(line.text) == "properties" and line.y < 145
                          and 500 <= line.x <= 940), None)
            if label is not None:
                # The ribbon icon sits above the "Properties" caption; its
                # centre is the caption's horizontal centre.
                op.click(int(label.center[0]), int(label.y - 12))
            else:
                op.click(584, 88)
            op.wait(1.6)
        raise LookupError(
            "CAM Machining Operation Properties dialog did not open; select an operation "
            "with a generated tool path in the Manufacturing application first")

    def refresh(self) -> None:
        found = next((w for w in windows() if w.handle == self.window.handle), None)
        if found is None:
            found = self._find(self.op)
        if found is not None:
            self.window = found

    def is_open(self) -> bool:
        return self._find(self.op) is not None

    def lines(self, *, fresh: bool = True) -> list["OcrLine"]:
        self.refresh()
        return _window_lines(self.op, self.window)

    # ------------------------------------------------------------------ tabs
    def _tab_line(self, name: str) -> "OcrLine":
        rect = self.window.rect
        for line in self.lines():
            if _key(line.text) == _key(name) and line.y < rect.y + 55 and line.x < rect.x + 250:
                return line
        raise LookupError("tab not visible: %r" % name)

    def show_tab(self, name: str, *, settle: float = 0.8) -> None:
        if name not in OPERATION_PROPERTIES_TABS:
            raise ValueError("tab must be one of %s" % (OPERATION_PROPERTIES_TABS,))
        line = self._tab_line(name)
        self.op.click(*line.center)
        self.op.wait(settle)
        self._active_tab = name

    def show_attributes(self) -> None:
        line = self._tab_line("Attributes")
        if self.active_tab() != "Attributes":
            self.show_tab("Attributes")

    def show_general(self) -> None:
        line = self._tab_line("General")
        if self.active_tab() != "General":
            self.show_tab("General")

    def active_tab(self) -> str | None:
        lines = self.lines()
        keys = {_key(l.text) for l in lines}
        if "interactionmethod" in keys or "managedonly" in keys:
            return "Attributes"
        if "information" in keys and "name" in keys:
            return "General"
        return self._active_tab

    # ------------------------------------------------------------ shortcuts
    def attributes(self) -> list[AttributeRow]:
        if self.interaction_method.value() == "Bulk Edit":
            return self.bulk.attributes()
        return self.traditional.attributes()

    def rows(self) -> list[AttributeRow]:
        if self.interaction_method.value() == "Bulk Edit":
            return self.bulk.rows()
        return self.traditional.rows()

    def apply(self, *, settle: float = 2.5) -> None:
        self.footer.apply(settle=settle)

    def ok(self, *, settle: float = 2.5) -> None:
        self.footer.ok(settle=settle)

    def cancel(self, *, settle: float = 1.2) -> None:
        self.footer.cancel(settle=settle)


def open_operation_properties(op: "NXOperator", *, row: tuple[int, int] | None = None,
                              timeout: float = 45.0) -> OperationPropertiesDialog:
    """Open (or return) the dialog for the selected CAM operation.

    ``row`` optionally clicks an operation row in the Operation Navigator first.
    """
    return OperationPropertiesDialog.open(op, row=row, timeout=timeout)
