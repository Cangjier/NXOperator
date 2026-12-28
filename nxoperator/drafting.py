"""Objects for the NX 2606 **Drafting** (工程图) user interface.

The Drafting application is reached from the title-bar Application list
(``Ctrl+Shift+D``).  When the displayed part has no drawing yet NX opens the
docked **Sheet** dialog (the "Create Drawing" step); after it is confirmed the
Drafting **Home** ribbon is shown.  This module wraps the three UI components
that the nx-must drafting issue asks about:

* **Create Drawing / Sheet** - :class:`SheetDialog` (``op.open_new_sheet()``,
  ``op.open_edit_sheet()``, ``op.open_sheet_dialog()``)
* **Drawing Navigator** - :class:`DrawingNavigator`
  (``op.drawing_navigator()``), the Part Navigator tree in Drafting whose root
  is ``Drawing`` (sheets, views, Out of Date, Model History, ...)
* **Home tab** - :class:`DraftingHome` (``op.drafting_home()``) exposing the
  recorded ribbon groups/commands, plus the command dialogs of the Home tab
  (:class:`BaseViewDialog`, :class:`ProjectedViewDialog`,
  :class:`UpdateViewsDialog`, :class:`DimensionDialog`,
  :class:`AnnotationDialog`, :class:`DraftingCommandDialog`)

Example::

    op = NXOperator("Designcenter")
    op.switch_app("Drafting")
    sheet = op.open_sheet_dialog()          # "Sheet" dialog / Create Drawing
    sheet.size_mode.set_mode("Standard Size")
    sheet.set_size("A3")
    sheet.set_scale("1:1")
    sheet.set_sheet_name("Sheet 1")
    sheet.settings.expand()
    sheet.settings.units.set_mode("Millimeters")
    sheet.settings.projection.set_mode("3rd Angle Projection")
    sheet.ok()

    nav = op.drawing_navigator()
    nav.rows()                              # Drawing / Sheet / Imported "Top@1" ...
    nav.select("Drawing")
    nav.context_menu()                      # Grid, Monochrome, Update, Insert Sheet, ...

    base = op.open_base_view()
    base.model_view.set_mode("Isometric")
    base.scale.set_mode("1:2")
    base.place_at(700, 500)                 # creates the base view
    base.close()

    dim = op.open_drafting_command("Rapid Dimension")
    dim.close()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Recorded NX 2606 behaviour
--------------------------

* Switching to Drafting on a part without a drawing opens the docked
  ``Sheet`` dialog (322 px wide): **Size** (Use Template / Standard Size /
  Custom Size, Size combo A4..A0, Scale combo 20:1..1:100), **Name** (Sheets
  in Drawing list, Drawing Sheet Name, Sheet Number, Revision) and the
  collapsed **Settings** group (Units Millimeters/Inches, Projection 1st/3rd
  Angle Projection, Always Start View Creation, View Creation Wizard / Base
  View Command).  Footer OK / Apply / Cancel.
* After the sheet exists the Part Navigator holds the **Drawing** tree:
  ``Drawing`` -> ``Sheet "Sheet 1" (Work)`` -> ``Imported "Top@1"`` and
  ``Out of Date``; ``Model History`` lists the modeling features.
* The Home tab groups are Sheet, View, Dimension, Annotation, Table and
  Display.  Group drop-downs list the commands recorded in
  :data:`DRAFTING_HOME_GROUPS`.
* ``Base View`` opens the docked ``Base View`` dialog with Model View to Use
  (Top / Front / Right / Back / Bottom / Left / Isometric / Trimetric), Scale
  (10:1 ... 1:10, Ratio, Expression), Infer View Scale, Orient View Tool and
  the Settings group (Non-Sectioned).  ``Projected View`` then opens the
  ``Projected View`` dialog (Parent View, Vector Option, Reverse Projected
  Direction, Associative, Placement Method, Tracking, Associative Alignment,
  Move View, Settings).  Both end with a viewport placement click.
* ``Update Views`` is a split button: the arrow lists Update Views,
  Move/Copy View, View Alignment, View Boundary, Secondary Geometry in View,
  View Dependent Edit.  The command opens the ``Update Views`` dialog
  (Views list, Show All Views in Drawing, Select All Out-of-Date Views,
  Select All Out-of-Date Automatic Update Views, OK / Apply / Cancel).
* Dimension commands are docked dialogs titled ``Rapid Dimension``,
  ``Linear Dimension``, ``Radial Dimension``, ``Angular Dimension``,
  ``Hole and Thread Callout``, ``Chamfer Dimension``, ``Ordinate Dimension``,
  ``Thickness Dimension``, ``Arc Length Dimension`` and ``Perimeter
  Dimension``; they select view lines/points and show References / Origin /
  Place Automatically / Measurement (Method) / Settings / Close.  Annotation
  commands (Note, Feature Control Frame, Datum Feature Symbol, Surface Finish
  Symbol, Balloon, Datum Target, Weld Symbol, Edge Condition Symbol,
  Crosshatch, Area Fill, Image, Intersection Symbol, Target Point Symbol,
  Edit Annotation) prompt for an origin / leader or a region in the view.
* Table: Tabular Note, Parts List, Hole Table, Bend Table, Part Family Table,
  Routing Logical Legend, Tabular Label, More Gallery.  Display: Edit Settings
  (first opens the Class Selection dialog "Select objects to edit settings").
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import TrimMenu, _canonical, _first_number, _label_key, _menu_key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "SHEET_TITLE",
    "DRAFTING_SHEET_SIZES",
    "DRAFTING_SHEET_SCALES",
    "DRAFTING_SHEET_TEMPLATES",
    "DRAFTING_UNITS",
    "DRAFTING_PROJECTIONS",
    "DRAFTING_SHEET_VIEW_START",
    "DRAFTING_BASE_MODEL_VIEWS",
    "DRAFTING_BASE_SCALES",
    "DRAFTING_HOME_GROUPS",
    "DRAFTING_VIEW_MENU",
    "DRAFTING_DIMENSION_COMMANDS",
    "DRAFTING_ANNOTATION_COMMANDS",
    "DRAFTING_TABLE_COMMANDS",
    "SheetDialog",
    "DrawingNavigator",
    "BaseViewDialog",
    "ProjectedViewDialog",
    "UpdateViewsDialog",
    "ViewBoundaryDialog",
    "SecondaryGeometryDialog",
    "DimensionDialog",
    "AnnotationDialog",
    "DraftingCommandDialog",
    "DraftingHome",
]

SHEET_TITLE = "Sheet"

#: Standard sheet sizes in NX's portrait order (width x height, mm).
DRAFTING_SHEET_SIZES: dict[str, tuple[int, int]] = {
    "A4": (210, 297),
    "A3": (297, 420),
    "A2": (420, 594),
    "A1": (594, 841),
    "A0": (841, 1189),
}
DRAFTING_SHEET_SCALES = (
    "20:1", "50:1", "10:1", "5:1", "2:1", "1:1",
    "1:2", "1:5", "1:10", "1:20", "1:50", "1:100",
)
DRAFTING_SHEET_TEMPLATES = ("A0", "A1", "A2", "A3")
DRAFTING_UNITS = ("Millimeters", "Inches")
DRAFTING_PROJECTIONS = ("1st Angle Projection", "3rd Angle Projection")
DRAFTING_SHEET_VIEW_START = ("View Creation Wizard", "Base View Command")
DRAFTING_BASE_MODEL_VIEWS = (
    "Top", "Front", "Right", "Back", "Bottom", "Left", "Isometric", "Trimetric",
)
DRAFTING_BASE_SCALES = (
    "10:1", "5:1", "2:1", "1:1", "1:2", "1:5", "1:10", "Ratio", "Expression",
)

#: Home tab groups and every command recorded from the group QuickCustomize
#: menus and the split-button menus of NX 2606 Drafting.
DRAFTING_HOME_GROUPS: tuple[dict[str, tuple[str, ...]], ...] = (
    {
        "group": "Sheet",
        "commands": ("New Sheet", "Edit Sheet"),
    },
    {
        "group": "View",
        "commands": (
            "Base View",
            "View Creation Wizard",
            "Projected View",
            "Section View",
            "Detail View",
            "Section Line",
            "View Break",
            "Break-out Section View",
            "Unfolded Point and Angle Section View",
            "Oriented Section View",
            "Pictorial Section View",
            "Half Pictorial Section View",
            "Update Views",
            "Move/Copy View",
            "View Alignment",
            "View Boundary",
            "Secondary Geometry in View",
            "View Dependent Edit",
        ),
    },
    {
        "group": "Dimension",
        "commands": (
            "Rapid Dimension",
            "Linear Dimension",
            "Radial Dimension",
            "Angular Dimension",
            "Hole and Thread Callout",
            "Chamfer Dimension",
            "Ordinate Dimension",
            "Thickness Dimension",
            "Arc Length Dimension",
            "Perimeter Dimension",
        ),
    },
    {
        "group": "Annotation",
        "commands": (
            "Note",
            "Feature Control Frame",
            "Datum Feature Symbol",
            "Surface Finish Symbol",
            "Balloon",
            "Datum Target",
            "Weld Symbol",
            "Edge Condition Symbol",
            "Crosshatch",
            "Area Fill",
            "Image",
            "Intersection Symbol",
            "Target Point Symbol",
            "Edit Annotation",
        ),
    },
    {
        "group": "Table",
        "commands": (
            "Tabular Note",
            "Parts List",
            "Hole Table",
            "Bend Table",
            "Part Family Table",
            "Routing Logical Legend",
            "Tabular Label",
            "More Gallery",
        ),
    },
    {
        "group": "Display",
        "commands": ("Edit Settings",),
    },
)

#: Items of the Update Views split-button drop-down.
DRAFTING_VIEW_MENU = (
    "Update Views",
    "Move/Copy View",
    "View Alignment",
    "View Boundary",
    "Secondary Geometry in View",
    "View Dependent Edit",
)

DRAFTING_DIMENSION_COMMANDS = (
    "Rapid Dimension",
    "Linear Dimension",
    "Radial Dimension",
    "Angular Dimension",
    "Hole and Thread Callout",
    "Chamfer Dimension",
    "Ordinate Dimension",
    "Thickness Dimension",
    "Arc Length Dimension",
    "Perimeter Dimension",
)
DRAFTING_ANNOTATION_COMMANDS = (
    "Note",
    "Feature Control Frame",
    "Datum Feature Symbol",
    "Surface Finish Symbol",
    "Balloon",
    "Datum Target",
    "Weld Symbol",
    "Edge Condition Symbol",
    "Crosshatch",
    "Area Fill",
    "Image",
    "Intersection Symbol",
    "Target Point Symbol",
    "Edit Annotation",
)
DRAFTING_TABLE_COMMANDS = (
    "Tabular Note",
    "Parts List",
    "Hole Table",
    "Bend Table",
    "Part Family Table",
    "Routing Logical Legend",
    "Tabular Label",
    "More Gallery",
)


# --------------------------------------------------------------------------- helpers
def _now() -> float:
    return time.time()


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace("\u200b", " ")).strip()


def _clean(text: str) -> str:
    """OCR text with a leading icon/glyph removed (``?Out of Date``)."""
    value = _plain(text)
    return re.sub(r"^[^0-9A-Za-z]+", "", value).strip()


def _find_named(window_title: str) -> Window | None:
    """The visible ugraf.exe window with exactly this title."""
    for candidate in windows():
        if candidate.process == "ugraf.exe" and candidate.title.strip() == window_title:
            return candidate
    return None


def _wait_named(window_title: str, timeout: float) -> Window | None:
    deadline = _now() + max(0.0, timeout)
    while True:
        found = _find_named(window_title)
        if found is not None or _now() >= deadline:
            return found
        time.sleep(0.25)


def _pick_search_result(results: Sequence[object], name: str) -> object | None:
    """Choose the result row that best represents ``name``.

    NX wraps long command names in the narrow search popup, so a query such as
    ``Projected View`` comes back as two OCR rows ("Projected" / "View").  A
    result row is accepted when it is the whole query, one of its tokens, or
    a trailing fragment of it; the longest match wins.
    """
    key = _label_key(name)
    tokens = [token for token in key.split() if token not in ("a", "an", "the")]
    best = None
    best_score = -1
    for result in results:
        row = _label_key(getattr(result, "name", ""))
        if not row:
            continue
        score = -1
        if row == key:
            score = 100
        elif row in tokens:
            score = 50 + len(row)
        elif any(row.startswith(token) or row.endswith(token)
                 or token.startswith(row) or token.endswith(row)
                 for token in tokens):
            score = 40 + len(row)
        elif any(row in token or token in row for token in tokens):
            score = 30 + len(row)
        if score > best_score:
            best_score, best = score, result
    return best


def _invoke_command(op: "NXOperator", name: str, *, settle: float = 1.2,
                    timeout: float = 8.0) -> None:
    """Run ``name`` through NX's command search (Ctrl+Space)."""
    op.focus()
    op.chord("esc")
    op.wait(0.2)
    results = op.search(name, settle=settle, timeout=timeout)
    hit = _pick_search_result(results, name)
    if hit is None:
        raise LookupError("NX command search found nothing for %r" % name)
    op.click_search_result(hit)
    op.wait(0.6)


# --------------------------------------------------------------------- controls
class _DraftingControl:
    """A labelled row inside a docked Drafting dialog."""

    def __init__(self, dialog: "DraftingDialogBase", label: str, *,
                 occurrence: int = 0, contains: bool = False,
                 numeric: bool = False) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window
        self.label = label
        self.occurrence = occurrence
        self.contains = contains
        self.numeric = numeric

    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.dialog.read_lines()

    def find(self, text: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(text)
        hits: list["OcrLine"] = []
        for line in source:
            key = _label_key(line.text)
            if (key == wanted) if exact and not contains else (wanted in key):
                hits.append(line)
        hits.sort(key=lambda item: (item.y, item.x))
        if len(hits) <= index:
            raise LookupError("label %r not found in %s" % (text, self.window.title))
        return hits[index]

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if self.label is None:
            raise LookupError("this control has no label")
        source = self.lines() if lines is None else list(lines)
        hits: list["OcrLine"] = []
        wanted = _label_key(self.label)
        for line in source:
            key = _label_key(line.text)
            if (key == wanted) if not self.contains else (wanted in key):
                hits.append(line)
        hits.sort(key=lambda item: (item.y, item.x))
        if self.occurrence:
            if len(hits) <= self.occurrence:
                raise LookupError("label %r not found" % self.label)
            return hits[self.occurrence]
        # when the same text is both a group title and a field label, prefer
        # the row that actually has a value on the same line
        for hit in hits:
            if self._value_line(hit, lines=source) is not None:
                return hit
        if hits:
            return hits[0]
        raise LookupError("label %r not found in %s" % (self.label, self.window.title))

    def _same_row(self, label: "OcrLine", *,
                  lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        centre = label.y + label.height / 2
        return [item for item in source
                if abs((item.y + item.height / 2) - centre) <= max(8, label.height / 2)
                and item is not label and item.text.strip()]

    def _value_line(self, label: "OcrLine", *, numeric: bool | None = None,
                    lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        if numeric is None:
            numeric = self.numeric
        candidates = [other for other in self._same_row(label, lines=lines)
                      if other.x > label.x + 30]
        if numeric:
            numbers = [item for item in candidates
                       if _first_number(item.text) is not None]
            return numbers[0] if numbers else None
        texts = [item for item in candidates if item.text.strip()]
        return texts[0] if texts else None

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        label = self.label_line(lines=source)
        return self._value_line(label, lines=source)

    def text(self) -> str | None:
        line = self.value_line()
        return _plain(line.text) if line is not None else None

    def value(self) -> float | None:
        line = self.value_line()
        return _first_number(line.text) if line is not None else None

    def set_text(self, value: str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        label = self.label_line(lines=lines)
        target = self._value_line(label, lines=lines) or label
        x, y = int(target.center[0]), int(target.center[1])
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.15)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        self.set_text(str(value), settle=settle)

    # ------------------------------------------------------------ dropdowns
    def _open_dropdown(self, *, click_value: bool = False,
                       y_span: int = 420) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        anchor = self.label_line(lines=lines)
        if click_value:
            value = self._value_line(anchor, lines=lines)
            point = (int(value.center[0]), int(value.center[1])) if value else (
                self.window.rect.x + self.window.rect.width - 25,
                anchor.y + max(4, anchor.height // 2))
        else:
            point = (self.window.rect.x + self.window.rect.width - 25,
                     anchor.y + max(4, anchor.height // 2))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        x0 = rect.x + int(rect.width * 0.25)
        x1 = min(1832, rect.x + rect.width + 220)
        y0 = anchor.y - 10
        y1 = anchor.y + y_span
        items = [item for item in full
                 if x0 <= item.x <= x1 and y0 <= item.y <= y1 and item.text.strip()
                 and item is not anchor and item.y > anchor.y + 6]
        if not items:
            self.op.wait(0.4)
            full = self.op.ocr(full_screen=True)
            items = [item for item in full
                     if x0 <= item.x <= x1 and y0 <= item.y <= y1
                     and item.text.strip() and item is not anchor
                     and item.y > anchor.y + 6]
        if not items:
            raise LookupError("menu for %r did not open" % self.label)
        return TrimMenu(self.dialog, anchor.y, items, point)

    def items(self) -> list[str]:
        menu = self._open_dropdown(click_value=True)
        try:
            return list(menu.items)
        finally:
            menu.close()
            self.op.wait(0.3)

    def set_mode(self, mode: str) -> None:
        name = _plain(mode)
        for click_value in (True, False):
            menu = self._open_dropdown(click_value=click_value)
            try:
                menu.choose(name)
                self.op.wait(0.5)
                return
            except LookupError:
                menu.close()
                self.op.wait(0.3)
        raise LookupError("menu item %r not found for %r" % (mode, self.label))

    set = set_mode

    def click(self, *, settle: float = 0.6) -> None:
        line = self.label_line() if self.label is not None else self.value_line()
        if line is None:
            raise LookupError("nothing to click")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class _DraftingRadio(_DraftingControl):
    """A radio pair/triple identified by its option labels."""

    def __init__(self, dialog: "DraftingDialogBase", values: Sequence[str], *,
                 occurrence: int = 0) -> None:
        super().__init__(dialog, "__radio__", occurrence=occurrence)
        self.values = tuple(values)

    def option_line(self, value: str, *,
                    lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(value)
        matches = [line for line in source
                   if _label_key(line.text) == wanted
                   or _label_key(line.text) == "o" + wanted]
        matches.sort(key=lambda item: (item.y, item.x))
        index = self.occurrence if len(matches) > self.occurrence else 0
        return matches[index] if len(matches) > index else None

    def _selected(self, line: "OcrLine") -> bool:
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        cy = line.y + line.height // 2
        hits = 0
        x0 = max(self.window.rect.x + 18, line.x - 26)
        x1 = line.x + 18
        for y in range(cy - 9, cy + 10, 2):
            for x in range(x0, x1, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 60 and b - r > 80 and g - r > 70:
                    hits += 1
        return hits >= 2

    def mode(self) -> str | None:
        lines = self.lines()
        for value in self.values:
            line = self.option_line(value, lines=lines)
            if line is not None and self._selected(line):
                return value
        return None

    def _option_point(self, name: str, *, lines: Sequence["OcrLine"] | None = None
                      ) -> tuple[int, int]:
        """Pick point for an option, inferring the row when OCR missed it.

        The Sheet dialog is 552 px wide in New Sheet / Edit Sheet mode and OCR
        sometimes drops the unselected "Custom Size" radio label.  Radio rows
        are evenly spaced (23 px), so a missing label is located from the
        nearest OCR-visible sibling.
        """
        source = self.lines() if lines is None else list(lines)
        target = self.option_line(name, lines=source)
        if target is not None:
            return target.x + 2, target.y + max(4, target.height // 2)
        index = list(self.values).index(name)
        anchors = []
        for other_index, value in enumerate(self.values):
            line = self.option_line(value, lines=source)
            if line is not None:
                anchors.append((abs(other_index - index), other_index, line))
        if not anchors:
            raise LookupError("radio %r not found" % name)
        anchors.sort(key=lambda item: item[0])
        _, other_index, line = anchors[0]
        step = 23
        y = line.y + (index - other_index) * step
        return line.x + 2, y + max(4, line.height // 2)

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, self.values)
        if canonical is None:
            raise ValueError("unknown option: %r" % name)
        if self.mode() == canonical:
            return
        for attempt in range(3):
            point = self._option_point(canonical)
            if attempt == 1:
                point = (point[0] + 6, point[1])
            elif attempt == 2:
                point = (point[0] + 14, point[1])
            self.window.focus()
            self.op.click(*point)
            deadline = _now() + 3.0
            while _now() < deadline:
                self.op.wait(0.35)
                if self.mode() == canonical:
                    return
        # A missing OCR line cannot be verified; accept the click when the
        # other siblings show the new selection or nothing can be read.
        raise RuntimeError("failed to select radio %r" % name)

    set = set_mode


class _DraftingCheck(_DraftingControl):
    """A checkbox identified by its OCR label."""

    def checked(self) -> bool:
        line = self.label_line()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        cy = line.y + line.height // 2
        hits = 0
        for y in range(cy - 8, cy + 9, 2):
            for x in range(line.x - 22, line.x + 2, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                # NX tick marks are dark; a hovered box is light blue.
                if r < 90 and g < 90 and b < 90:
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        line = self.label_line()
        self.window.focus()
        self.op.click(line.x - 12, line.y + line.height // 2)
        self.op.wait(0.45)

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() != state:
            self.toggle()
            self.op.wait(0.3)


class _DraftingFold(_DraftingControl):
    """A collapsible group (``Settings``)."""

    def __init__(self, dialog: "DraftingDialogBase", label: str, *,
                 children: Sequence[str] = ()) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)

    def expanded(self) -> bool | None:
        """True when a known child label is visible; None when unknown."""
        if not self.children:
            return None
        return any(self.dialog.has(child) for child in self.children)

    def expand(self) -> None:
        if self.expanded() is True:
            return
        line = self.label_line()
        self.window.focus()
        self.op.click(line.x - 12, line.y + line.height // 2)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded() is False:
            return
        line = self.label_line()
        self.window.focus()
        self.op.click(line.x - 12, line.y + line.height // 2)
        self.op.wait(0.6)


# ------------------------------------------------------------------ dialogs
class DraftingDialogBase:
    """Shared behaviour of the docked NX Drafting dialogs."""

    TITLE: str = ""
    QUERY: str | None = None

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    @classmethod
    def matches(cls, window: Window) -> bool:
        return window.process == "ugraf.exe" and window.title.strip() == cls.TITLE

    @classmethod
    def find(cls, op: "NXOperator") -> Window | None:
        for candidate in windows():
            if cls.matches(candidate):
                return candidate
        return None

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0,
             query: str | None = None):
        existing = cls.find(op)
        if existing is None:
            _invoke_command(op, query or cls.QUERY or cls.TITLE)
            existing = _wait_named(cls.TITLE, timeout)
        if existing is None:
            raise RuntimeError("%s dialog did not appear" % (cls.TITLE or cls.__name__))
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return self.find(self.op) is not None

    def refresh(self) -> None:
        found = self.find(self.op)
        if found is not None:
            self.window = found

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.read_lines()

    def text(self) -> str:
        return " ".join(_plain(line.text) for line in self.lines())

    def find_line(self, text: str, *, exact: bool = True, index: int = 0,
                  contains: bool = False) -> "OcrLine":
        wanted = _label_key(text)
        hits: list["OcrLine"] = []
        for line in self.lines():
            key = _label_key(line.text)
            if (key == wanted) if exact and not contains else (wanted in key):
                hits.append(line)
        hits.sort(key=lambda item: (item.y, item.x))
        if len(hits) <= index:
            raise LookupError("label %r not found in %s" % (text, self.window.title))
        return hits[index]

    def has(self, text: str) -> bool:
        try:
            self.find_line(text)
            return True
        except LookupError:
            return False

    def buttons(self) -> list[str]:
        names = ("OK", "Apply", "Cancel", "Close", "Back")
        found = []
        lines = self.lines()
        for name in names:
            if any(_label_key(line.text) == _label_key(name) for line in lines):
                found.append(name)
        return found

    def click_button(self, name: str, *, settle: float = 0.8) -> None:
        line = self.find_line(name)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self, *, settle: float = 1.2) -> None:
        self.click_button("OK", settle=settle)

    def apply(self, *, settle: float = 1.0) -> None:
        self.click_button("Apply", settle=settle)

    def cancel(self, *, settle: float = 0.8) -> None:
        self.click_button("Cancel", settle=settle)

    def close(self, *, settle: float = 0.8) -> None:
        if self.has("Close"):
            self.click_button("Close", settle=settle)
        elif self.has("Cancel"):
            self.cancel(settle=settle)

    def controls(self) -> list[str]:
        """Return the OCR rows inside the dialog (group titles included)."""
        rows: list[str] = []
        for line in sorted(self.lines(), key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            if value and value not in rows:
                rows.append(value)
        return rows


class SheetDialog(DraftingDialogBase):
    """The NX 2606 **Sheet** / Create Drawing dialog."""

    TITLE = "Sheet"
    QUERY = "New Sheet"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.size_mode = _DraftingRadio(self, ("Use Template", "Standard Size", "Custom Size"))
        self.template_mode = _DraftingRadio
        self.units = _DraftingRadio(self, DRAFTING_UNITS)
        self.projection = _DraftingRadio(self, DRAFTING_PROJECTIONS)
        self.view_start = _DraftingRadio(self, DRAFTING_SHEET_VIEW_START)
        self.always_start_view_creation = _DraftingCheck(self, "Always Start View Creation")
        self.drawing_sheet_name = _DraftingControl(self, "Drawing Sheet Name")
        self.sheet_number = _DraftingControl(self, "Sheet Number", numeric=True)
        self.revision = _DraftingControl(self, "Revision")
        self.height = _DraftingControl(self, "Height", numeric=True)
        self.length = _DraftingControl(self, "Length", numeric=True)
        self.settings = _DraftingFold(self, "Settings", children=("Units",))

    # ------------------------------------------------------------ sheet size
    _SIZE_RE = re.compile(r"^A[0-4]\s*-\s*\d+\s*x\s*\d+$")

    def size(self) -> str | None:
        """The full Size combo text, e.g. ``A3 - 297 x 420``."""
        for line in self.lines():
            if self._SIZE_RE.match(_plain(line.text)):
                return _plain(line.text)
        return None

    def size_name(self) -> str | None:
        raw = self.size()
        return raw.split("-")[0].strip() if raw else None

    def set_size(self, name: str) -> None:
        canonical = _canonical(name, tuple(DRAFTING_SHEET_SIZES))
        if canonical is None:
            raise ValueError("unknown sheet size: %r" % name)
        current = self.size()
        if current is not None and current.upper().startswith(canonical):
            return
        line = next((item for item in self.lines()
                     if self._SIZE_RE.match(_plain(item.text))), None)
        if line is None:
            raise LookupError("Size combo is not visible")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        option = next((item for item in full
                       if _plain(item.text).upper().startswith(canonical)
                       and item.x >= rect.x + int(rect.width * 0.25)
                       and line.y <= item.y <= line.y + 300), None)
        if option is None:
            self.op.chord("esc")
            raise LookupError("sheet size %r not found in the Size list" % name)
        self.op.click(*option.center)
        self.op.wait(0.5)

    # ---------------------------------------------------------------- scale
    def scale(self) -> str | None:
        for line in self.lines():
            value = _plain(line.text)
            if value in DRAFTING_SHEET_SCALES:
                return value
        return None

    def set_scale(self, value: str) -> None:
        canonical = _canonical(value, DRAFTING_SHEET_SCALES)
        if canonical is None:
            raise ValueError("unknown sheet scale: %r" % value)
        if self.scale() == canonical:
            return
        line = next((item for item in self.lines()
                     if _plain(item.text) in DRAFTING_SHEET_SCALES), None)
        if line is None:
            raise LookupError("Scale combo is not visible")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        option = next((item for item in full
                       if _plain(item.text) == canonical
                       and item.x >= rect.x + int(rect.width * 0.25)
                       and line.y <= item.y <= line.y + 300), None)
        if option is None:
            self.op.chord("esc")
            raise LookupError("scale %r not found in the Scale list" % value)
        self.op.click(*option.center)
        self.op.wait(0.5)

    # -------------------------------------------------------------- template
    def templates(self) -> list[str]:
        """Template names currently listed (Use Template mode)."""
        rows = []
        for line in sorted(self.lines(), key=lambda item: (item.y, item.x)):
            match = re.match(r"^(A[0-4])\s*-\s*Size", _plain(line.text))
            if match:
                rows.append(match.group(1))
        return rows

    def select_template(self, name: str) -> None:
        canonical = _canonical(name, tuple(DRAFTING_SHEET_TEMPLATES))
        if canonical is None:
            raise ValueError("unknown sheet template: %r" % name)
        self.size_mode.set_mode("Use Template")
        target = self.find_line("%s - Size" % canonical, contains=True)
        self.window.focus()
        self.op.click(*target.center)
        self.op.wait(0.8)

    # ----------------------------------------------------------- sheet name
    def sheet_name(self) -> str | None:
        label = self.drawing_sheet_name.label_line()
        below = [line for line in self.lines()
                 if line.y > label.y + 5 and line.y < label.y + 60
                 and line.text.strip()]
        below.sort(key=lambda item: (item.y, item.x))
        return _plain(below[0].text) if below else None

    def set_sheet_name(self, name: str) -> None:
        label = self.drawing_sheet_name.label_line()
        below = [line for line in self.lines()
                 if line.y > label.y + 5 and line.y < label.y + 60
                 and line.text.strip()]
        below.sort(key=lambda item: (item.y, item.x))
        target = below[0] if below else label
        self.window.focus()
        self.op.click(*target.center)
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(name))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.4)

    def sheets_in_drawing(self) -> list[str]:
        label = self.drawing_sheet_name.label_line()
        headers = self.find_line("Sheets in Drawing", contains=True)
        rows = [line for line in self.lines()
                if headers.y + headers.height < line.y < label.y - 5
                and line.text.strip()]
        rows.sort(key=lambda item: (item.y, item.x))
        return [_plain(line.text) for line in rows]

    # ------------------------------------------------------------- settings
    def set_revision(self, value: str) -> None:
        self.revision.set_text(value)

    def set_sheet_number(self, value: int | str) -> None:
        self.sheet_number.set_text(str(value))


class DrawingNavigator:
    """The Drafting **Part Navigator** / Drawing tree.

    NX 2606 shows the drawing structure in the Part Navigator (left dock):
    ``Drawing`` -> ``Sheet "Sheet 1" (Work...)`` -> ``Imported "Top@1"`` and
    ``Out of Date``; ``Model History`` lists the modeling features.
    """

    TITLE = "Part Navigator"

    def __init__(self, op: "NXOperator") -> None:
        self.op = op

    # --------------------------------------------------------------- open/close
    def _panel_open(self) -> bool:
        try:
            for line in self.op.ocr(full_screen=True):
                if "part navigator" in line.text.lower() and line.x < 260 \
                        and 160 < line.y < 235:
                    return True
        except Exception:
            pass
        return False

    def open(self) -> "DrawingNavigator":
        if not self._panel_open():
            main = self.op.focus()
            self.op.click(main.rect.x + 23, main.rect.y + 289)
            self.op.wait(1.6)
        return self

    def close(self) -> None:
        if self._panel_open():
            main = self.op.focus()
            self.op.click(main.rect.x + 23, main.rect.y + 289)
            self.op.wait(1.0)

    # ------------------------------------------------------------------ rows
    def _region_lines(self) -> list["OcrLine"]:
        return [line for line in self.op.ocr(full_screen=True)
                if line.x < 330 and 195 < line.y < 470 and line.text.strip()]

    def rows(self) -> list[str]:
        """Tree row labels in display order (Name column)."""
        found: list[str] = []
        for line in sorted(self._region_lines(), key=lambda item: (item.y, item.x)):
            value = _clean(line.text)
            if len(value) < 4:
                continue
            if value in ("Name", "C.", "U.", "Part Navigator", "Search",
                         "Autocomplete", "No matches", "Dependencies",
                         "Details", "Preview") or "Part Navigator" in value:
                continue
            if value.lower().endswith("autocomplete"):
                continue
            if re.match(r"^[0-9]+(-[0-9]+)? of [0-9]+$", value):
                continue
            if value not in found:
                found.append(value)
        return found

    def row_line(self, name: str, *, contains: bool = True) -> "OcrLine":
        key = _label_key(name)
        for line in sorted(self._region_lines(), key=lambda item: (item.y, item.x)):
            if key in _label_key(line.text):
                return line
        raise LookupError("navigator row %r not found" % name)

    def drawing_row(self) -> str | None:
        for name in self.rows():
            if name == "Drawing":
                return name
        return None

    def sheets(self) -> list[str]:
        return [name for name in self.rows() if name.startswith("Sheet ")]

    def views(self) -> list[str]:
        """Row labels between the sheet row and Out of Date / Model History."""
        rows = sorted(self._region_lines(), key=lambda item: (item.y, item.x))
        sheet = next((line for line in rows
                      if _plain(line.text).startswith("Sheet ")), None)
        if sheet is None:
            return []
        end = next((line for line in rows
                    if line.y > sheet.y
                    and _clean(line.text) in ("Out of Date", "Model History")), None)
        limit = end.y if end is not None else sheet.y + 400
        result: list[str] = []
        for line in rows:
            if not (sheet.y + 8 < line.y < limit - 2):
                continue
            value = _clean(line.text)
            if len(value) >= 4 and "Part Navigator" not in value \
                    and value not in ("Name", "C.", "U.") and value not in result:
                result.append(value)
        return result

    def select(self, name: str, *, settle: float = 0.6) -> "OcrLine":
        line = self.row_line(name)
        self.op.click(*line.center)
        self.op.wait(settle)
        return line

    def right_click(self, name: str, *, settle: float = 1.0) -> "OcrLine":
        line = self.row_line(name)
        self.op.right_click(int(line.x) + 60, int(line.y) + line.height // 2)
        self.op.wait(settle)
        return line

    def context_menu(self, name: str | None = None) -> list[str]:
        """Right-click a row (or the current selection) and read the menu."""
        if name is not None:
            self.right_click(name)
        items: list[str] = []
        for line in sorted(self.op.ocr(full_screen=True),
                           key=lambda item: (item.y, item.x)):
            if line.x < 100 or line.x > 760:
                continue
            value = _plain(line.text)
            if not value:
                continue
            if value in items:
                continue
            if line.y < 200 or line.y > 800:
                continue
            if value in self.rows():
                continue
            items.append(value)
        return items

    def context_action(self, row: str, action: str, *,
                       settle: float = 0.8) -> None:
        self.right_click(row)
        key = _label_key(action)
        for line in self.op.ocr(full_screen=True):
            if key in _label_key(line.text) and line.x > 100:
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        self.op.chord("esc")
        raise LookupError("navigator menu item %r not found" % action)


class BaseViewDialog(DraftingDialogBase):
    """The docked **Base View** dialog (View > Base View)."""

    TITLE = "Base View"
    QUERY = "Base View"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.model_view = _DraftingControl(self, "Model View to Use")
        self.scale = _DraftingControl(self, "Scale")
        self.infer_view_scale = _DraftingCheck(self, "Infer View Scale")
        self.settings = _DraftingFold(self, "Settings", children=("Non-Sectioned",))
        self.non_sectioned = _DraftingCheck(self, "Non-Sectioned")
        self.part = _DraftingControl(self, "Part")

    def set_model_view(self, name: str) -> None:
        canonical = _canonical(name, DRAFTING_BASE_MODEL_VIEWS)
        if canonical is None:
            raise ValueError("unknown model view: %r" % name)
        self.model_view.set_mode(canonical)

    def set_scale(self, value: str) -> None:
        canonical = _canonical(value, DRAFTING_BASE_SCALES)
        if canonical is None:
            raise ValueError("unknown view scale: %r" % value)
        self.scale.set_mode(canonical)

    def place_at(self, x: int, y: int, *, settle: float = 1.5) -> None:
        """Click the sheet at screen coordinates to place the base view."""
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def close(self, *, settle: float = 0.8) -> None:
        self.click_button("Close", settle=settle)


class ProjectedViewDialog(DraftingDialogBase):
    """The docked **Projected View** dialog (chained after Base View)."""

    TITLE = "Projected View"
    QUERY = "Projected View"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.vector_option = _DraftingControl(self, "Vector Option")
        self.associative = _DraftingCheck(self, "Associative")
        self.associative_alignment = _DraftingCheck(self, "Associative Alignment")
        self.method = _DraftingControl(self, "Method")
        self.settings = _DraftingFold(self, "Settings")

    def select_parent_at(self, x: int, y: int) -> None:
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.6)

    def reverse_direction(self) -> None:
        row = self.find_line("Reverse Projected Direction", contains=True)
        self.op.click(int(self.window.rect.x + self.window.rect.width - 45),
                      row.y + max(4, row.height // 2))
        self.op.wait(0.5)

    def place_at(self, x: int, y: int, *, settle: float = 1.5) -> None:
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def close(self, *, settle: float = 0.8) -> None:
        self.click_button("Close", settle=settle)


class UpdateViewsDialog(DraftingDialogBase):
    """The **Update Views** dialog (Update Views split-button command)."""

    TITLE = "Update Views"
    QUERY = "Update Views"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.show_all_views = _DraftingCheck(self, "Show All Views in Drawing")
        self.select_out_of_date = _DraftingCheck(self, "Select All Out-of-Date Views")
        self.select_out_of_date_auto = _DraftingCheck(
            self, "Select All Out-of-Date Automatic Update Views")
        self.view_select = _DraftingControl(self, "Select View")

    def views_list(self) -> list[str]:
        rows = []
        for line in sorted(self.lines(), key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            if "@" in value or (value.endswith(")") and value.startswith("(")):
                rows.append(value)
        return rows


class ViewBoundaryDialog(DraftingDialogBase):
    """The **View Boundary** dialog (Update Views split-button menu)."""

    TITLE = "View Boundary"
    QUERY = "View Boundary"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.break_line_detail = _DraftingControl(self, "Break Line / Detail")
        self.chain = _DraftingCheck(self, "Chain")
        self.label_on_parent = _DraftingCheck(self, "Label on Parent")

    def boundary_point(self) -> _DraftingControl:
        return _DraftingControl(self, "Boundary Point")

    def anchor_point(self) -> _DraftingControl:
        return _DraftingControl(self, "Anchor Point")

    def included_points(self) -> _DraftingControl:
        return _DraftingControl(self, "Included Points")

    def included_objects(self) -> _DraftingControl:
        return _DraftingControl(self, "Included Objects")


class SecondaryGeometryDialog(DraftingDialogBase):
    """The **Secondary Geometry in View** dialog."""

    TITLE = "Secondary Geometry in View"
    QUERY = "Secondary Geometry in View"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.show_all_views = _DraftingCheck(self, "Show All Views in Drawing")
        self.reset_to_global = _DraftingControl(self, "Reset List to Global Setting")
        self.primary = _DraftingCheck(self, "Primary")
        self.secondary = _DraftingCheck(self, "Secondary")


class DimensionDialog(DraftingDialogBase):
    """A docked dimension command dialog (Rapid/Linear/Radial/...)."""

    QUERY = None

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.references = _DraftingControl(self, "References")
        self.origin = _DraftingControl(self, "Origin")
        self.place_automatically = _DraftingCheck(self, "Place Automatically")
        self.settings = _DraftingFold(self, "Settings")

    def close(self, *, settle: float = 0.8) -> None:
        self.click_button("Close", settle=settle)

    def commands(self) -> list[str]:
        """Pick-row labels in the References group (Select ... rows)."""
        rows = []
        for line in sorted(self.lines(), key=lambda item: (item.y, item.x)):
            value = _plain(line.text)
            if value.startswith("Select ") and value not in rows:
                rows.append(value)
        return rows


class AnnotationDialog(DraftingDialogBase):
    """A docked annotation dialog (Feature Control Frame, Datum, ...)."""

    QUERY = None

    def __init__(self, op: "NXOperator", window: Window) -> None:
        super().__init__(op, window)
        self.origin = _DraftingControl(self, "Origin")
        self.annotation_view = _DraftingControl(self, "Annotation View")
        self.leader = _DraftingControl(self, "Leader")
        self.inherit = _DraftingControl(self, "Inherit")
        self.settings = _DraftingFold(self, "Settings")


class DraftingCommandDialog(DraftingDialogBase):
    """Generic wrapper of any docked NX Drafting command dialog."""

    QUERY = None

    def action(self, label: str) -> _DraftingControl:
        return _DraftingControl(self, label)


class DraftingHome:
    """The Drafting **Home** tab as data plus command invocation."""

    def __init__(self, op: "NXOperator") -> None:
        self.op = op

    @property
    def groups(self) -> tuple[dict[str, tuple[str, ...]], ...]:
        return DRAFTING_HOME_GROUPS

    def commands(self) -> list[str]:
        result: list[str] = []
        for group in DRAFTING_HOME_GROUPS:
            result.extend(group["commands"])
        return result

    def command(self, name: str) -> dict[str, str]:
        for group in DRAFTING_HOME_GROUPS:
            if name in group["commands"]:
                return {"group": group["group"], "command": name}
        raise KeyError("not a Drafting Home command: %r" % name)

    def open(self, name: str, *, timeout: float = 20.0) -> DraftingCommandDialog | None:
        """Run a Home command through NX search and wrap its dialog."""
        self.op.focus()
        _invoke_command(self.op, name)
        deadline = _now() + max(2.0, timeout)
        while True:
            titled = _find_named(name)
            if titled is not None:
                titled.focus()
                self.op.wait(0.4)
                return DraftingCommandDialog(self.op, titled)
            if _now() >= deadline:
                return None
            time.sleep(0.3)


# -------------------------------------------------------- operator additions
def _sheet_dialog(op: "NXOperator", *, query: str, timeout: float) -> SheetDialog:
    return SheetDialog.open(op, timeout=timeout, query=query)


def open_new_sheet(op: "NXOperator", *, timeout: float = 20.0) -> SheetDialog:
    """Open the **New Sheet** command (the Create Drawing dialog)."""
    existing = SheetDialog.find(op)
    if existing is None:
        _invoke_command(op, "New Sheet")
        existing = _wait_named(SHEET_TITLE, timeout)
    if existing is None:
        raise RuntimeError("New Sheet dialog did not appear")
    existing.focus()
    op.wait(0.4)
    return SheetDialog(op, existing)


def open_edit_sheet(op: "NXOperator", *, timeout: float = 20.0) -> SheetDialog:
    """Open the **Edit Sheet** command for the current sheet."""
    existing = SheetDialog.find(op)
    if existing is None:
        _invoke_command(op, "Edit Sheet")
        existing = _wait_named(SHEET_TITLE, timeout)
    if existing is None:
        raise RuntimeError("Edit Sheet dialog did not appear")
    existing.focus()
    op.wait(0.4)
    return SheetDialog(op, existing)


def open_sheet_dialog(op: "NXOperator", *, timeout: float = 20.0) -> SheetDialog:
    """Return the Sheet dialog NX opened on entering Drafting."""
    existing = SheetDialog.find(op)
    if existing is None:
        existing = _wait_named(SHEET_TITLE, timeout)
    if existing is None:
        raise RuntimeError("the Sheet dialog is not open; use open_new_sheet()")
    existing.focus()
    op.wait(0.4)
    return SheetDialog(op, existing)


def open_base_view(op: "NXOperator", *, timeout: float = 25.0) -> BaseViewDialog:
    return BaseViewDialog.open(op, timeout=timeout)


def open_projected_view(op: "NXOperator", *, timeout: float = 25.0) -> ProjectedViewDialog:
    return ProjectedViewDialog.open(op, timeout=timeout)


def open_update_views(op: "NXOperator", *, timeout: float = 25.0) -> UpdateViewsDialog:
    return UpdateViewsDialog.open(op, timeout=timeout)


def open_view_boundary(op: "NXOperator", *, timeout: float = 25.0) -> ViewBoundaryDialog:
    return ViewBoundaryDialog.open(op, timeout=timeout)


def open_secondary_geometry(op: "NXOperator", *, timeout: float = 25.0) -> SecondaryGeometryDialog:
    return SecondaryGeometryDialog.open(op, timeout=timeout)


def open_drafting_command(op: "NXOperator", name: str, *,
                          timeout: float = 25.0) -> DraftingCommandDialog | None:
    """Invoke any Home command and return a generic dialog when it appears."""
    _invoke_command(op, name)
    deadline = _now() + max(2.0, timeout)
    while True:
        titled = _find_named(name)
        if titled is not None:
            titled.focus()
            op.wait(0.4)
            return DraftingCommandDialog(op, titled)
        if _now() >= deadline:
            return None
        time.sleep(0.3)


def drawing_navigator(op: "NXOperator") -> DrawingNavigator:
    return DrawingNavigator(op).open()


def drafting_home(op: "NXOperator") -> DraftingHome:
    return DraftingHome(op)
