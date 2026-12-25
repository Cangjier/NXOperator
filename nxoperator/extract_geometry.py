"""Objects for the NX 2606 **Extract Geometry** dialog.

The command is reached from the Home ribbon (Construction -> Datum Plane
dropdown -> Datum Plane; the extracted entry is the ``Extract Geometry``
command) or from the Ctrl+Space command search result ``Extract Geometry``.
The returned :class:`ExtractGeometryDialog` wraps the real UI controls as
objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    xg = op.open_extract_geometry()
    xg.type.set("Face")                  # Composite Curve / Point / Datum /
                                         # Sketch / Face / Region of Faces /
                                         # Body / Mirror Body
    xg.face.option.set("Single Face")    # Face and Adjacent Faces / Body Faces / Face Chain
    xg.face.select.select_at(820, 585)   # Select Face (n)
    xg.settings.surface_type.set("General B-surface")
    xg.footer.ok()                       # OK / Apply / Cancel

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Type** - the Type list (Composite Curve, Point, Datum, Sketch, Face,
  Region of Faces, Body, Mirror Body), the ``Show Shortcuts`` / ``Hide
  Shortcuts`` toggle and its five quick-pick icons (Composite Curve, Point,
  Datum, Sketch, Face).
* **Face** - Face Option (Single Face / Face and Adjacent Faces / Body Faces
  / Face Chain) and Select Face (n).
* **Region of Faces** - Seed Face, Boundary Faces, Region Options (Traverse
  Interior Edges, Use Tangent Edge Angle), Settings and Preview.
* **Composite Curve** - Select Curve (n), Specify Origin Curve, the viewport
  curve-rule HUD (Single Curve / Connected Curves / Tangent Curves / Feature
  Curves / Face Edges / Feature Intersection Edges / Sheet Edges), Input
  Curves (Keep / Hide / Delete), Allow Self-intersection, Advanced Curve Fit,
  Join Curves (No / Cubic / General / Quintic), Distance Tolerance and Use
  Display Properties of Parent Object.
* **Point / Datum / Sketch / Body / Mirror Body** - their Select rows, the
  Body Selection Rule HUD (Single Body / Feature Bodies / Bodies in Group /
  Tangent Sheet Bodies / Adjacent Sheet Bodies / Connected Sheet Bodies /
  Sheet and Adjacent Sheet Bodies), Mirror Plane, Feature (One Feature for
  All Bodies / Separate Feature for Each Body), Copy Threads, Delete Source
  Body and Show Result.
* **Settings** - Associative, Fix at Current Timestamp, Hide Original,
  Extract without Holes, Use Display Properties of Parent Object, Inherit
  Material, Surface Type (Same as Original / Polynomial Cubic / General
  B-surface), Input Curves, Allow Self-intersection, Advanced Curve Fit,
  Join Curves, Distance Tolerance, CSYS Display Scale, Draw Line Between
  Points, Display Reference Curves, Copy Threads, Delete Source Body,
  Traverse Interior Edges, Use Tangent Edge Angle, Preview and Feature.
* **Title bar** - gear menu (Extract Geometry (Less) / (More), Save Favorite,
  Save Favorite As..., Collapse Dialog, Reset, Help), the Reset icon, Help
  and Close.

The dialog is 322 px wide at the top-right of the viewport.  Type changes
replace the body of the dialog; remember to expand the groups (the dialog
remembers collapsed groups between invocations).
"""

from __future__ import annotations

import time
import re
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _label_key,
    _menu_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "EXTRACT_GEOMETRY_TITLE",
    "EXTRACT_GEOMETRY_TYPES",
    "EXTRACT_GEOMETRY_SHORTCUTS",
    "EXTRACT_GEOMETRY_FACE_OPTIONS",
    "EXTRACT_GEOMETRY_SURFACE_TYPES",
    "EXTRACT_GEOMETRY_INPUT_CURVES",
    "EXTRACT_GEOMETRY_JOIN_CURVES",
    "EXTRACT_GEOMETRY_FEATURE_OPTIONS",
    "EXTRACT_GEOMETRY_CURVE_RULES",
    "EXTRACT_GEOMETRY_BODY_RULES",
    "EXTRACT_GEOMETRY_GEAR_ITEMS",
    "ExtractGeometryDialog",
    "ExtractGeometryType",
    "ExtractGeometryCheck",
    "ExtractGeometrySelection",
    "ExtractGeometryFold",
    "ExtractGeometryFace",
    "ExtractGeometryRegion",
    "ExtractGeometryCurve",
    "ExtractGeometryPoint",
    "ExtractGeometryDatum",
    "ExtractGeometrySketch",
    "ExtractGeometryBody",
    "ExtractGeometryMirrorBody",
    "ExtractGeometrySettings",
    "ExtractGeometryHud",
    "ExtractGeometryDialogOptions",
    "ExtractGeometryFavoriteDialog",
]

#: Window title of the command.
EXTRACT_GEOMETRY_TITLE = "Extract Geometry"

#: The Type list, observed in NX 2606 order.
EXTRACT_GEOMETRY_TYPES = (
    "Composite Curve",
    "Point",
    "Datum",
    "Sketch",
    "Face",
    "Region of Faces",
    "Body",
    "Mirror Body",
)

#: The five quick-pick icons shown by Type -> Show Shortcuts.
EXTRACT_GEOMETRY_SHORTCUTS = (
    "Composite Curve",
    "Point",
    "Datum",
    "Sketch",
    "Face",
)

#: Face -> Face Option.
EXTRACT_GEOMETRY_FACE_OPTIONS = (
    "Single Face",
    "Face and Adjacent Faces",
    "Body Faces",
    "Face Chain",
)

#: Settings -> Surface Type.
EXTRACT_GEOMETRY_SURFACE_TYPES = (
    "Same as Original",
    "Polynomial Cubic",
    "General B-surface",
)

#: Composite Curve -> Settings -> Input Curves.
EXTRACT_GEOMETRY_INPUT_CURVES = ("Keep", "Hide", "Delete")

#: Composite Curve -> Settings -> Join Curves.
EXTRACT_GEOMETRY_JOIN_CURVES = ("No", "Cubic", "General", "Quintic")

#: Body / Mirror Body -> Feature.
EXTRACT_GEOMETRY_FEATURE_OPTIONS = (
    "One Feature for All Bodies",
    "Separate Feature for Each Body",
)

#: The curve selection HUD rule list.
EXTRACT_GEOMETRY_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Feature Intersection Edges",
    "Sheet Edges",
)

#: The body selection HUD rule list.
EXTRACT_GEOMETRY_BODY_RULES = (
    "Single Body",
    "Feature Bodies",
    "Bodies in Group",
    "Tangent Sheet Bodies",
    "Adjacent Sheet Bodies",
    "Connected Sheet Bodies",
    "Sheet and Adjacent Sheet Bodies",
)

#: Title-bar gear menu items.
EXTRACT_GEOMETRY_GEAR_ITEMS = (
    "Extract Geometry (Less)",
    "Extract Geometry (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _dialog_window() -> "Window | None":
    return next((w for w in windows()
                 if w.process == "ugraf.exe"
                 and w.title.strip() == EXTRACT_GEOMETRY_TITLE
                 and w.rect.width >= 300), None)


def _combined_rows(lines: Sequence["OcrLine"]) -> list["OcrLine"]:
    """Merge OCR fragments that belong to the same dialog row.

    NX highlights the active selection row in red; OCR then often splits
    ``Select Point (0)`` into ``Se`` / ``Point`` / ``nt (0)``.  Group lines by
    vertical position and use the concatenated text as one row.
    """
    from .operator import OcrLine

    ordered = sorted(lines, key=lambda item: (item.y, item.x))
    groups: list[list["OcrLine"]] = []
    for item in ordered:
        if groups and abs(item.y - groups[-1][0].y) <= 14:
            groups[-1].append(item)
        else:
            groups.append([item])
    combined: list["OcrLine"] = []
    for group in groups:
        x0 = min(item.x for item in group)
        y0 = min(item.y for item in group)
        x1 = max(item.x + item.width for item in group)
        y1 = max(item.y + item.height for item in group)
        combined.append(OcrLine(
            text=" ".join(item.text for item in group),
            x=x0, y=y0, width=max(1, x1 - x0), height=max(1, y1 - y0)))
    return combined


def _row_matches_selection(text: str, label: str) -> bool:
    """True when a combined row text is this ``Select ... (n)`` row."""
    if "(" not in text or not re.search(r"\(\+?\d*", text):
        return False
    whole = _label_key(text)
    if _label_key(label) in whole:
        return True
    if not label.startswith("Select "):
        return False
    # The OCR can drop characters from the highlighted row; the object noun
    # (Point / Body / Face / Curve / Datum / Sketch / Mirror) survives more
    # often than the whole label.
    parts = [part for part in label.split() if part != "Select"]
    if not parts:
        return False
    noun = max(parts, key=len)
    return _label_key(noun) in whole


class ExtractGeometryFold(_TrimPart):
    """A collapsible group in the Extract Geometry dialog.

    ``children`` are the labels that appear directly below the group header
    when the group is expanded.  The group header is found below the Type row
    (y > window.y + 55) so a Type value with the same text (Face, Point,
    Datum, Sketch, Curve) is not mistaken for the group header.
    """

    def __init__(self, dialog: "ExtractGeometryDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog)
        self.label = label
        self.children = tuple(children)

    def header_lines(self, *,
                     lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        rect = self.window.rect
        wanted = _label_key(self.label)
        matches = [item for item in source
                   if _label_key(item.text) == wanted
                   and item.y > rect.y + 55]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        matches = self.header_lines(lines=lines)
        if not matches:
            raise LookupError("Extract Geometry group %r not found" % self.label)
        return matches[0]

    def exists(self) -> bool:
        try:
            self.header()
            return True
        except LookupError:
            return False

    def _children_present(self, lines: Sequence["OcrLine"],
                          header: "OcrLine") -> bool:
        rows = _combined_rows(lines)
        for item in rows:
            if not (header.y + 8 <= item.y <= header.y + 52):
                continue
            if item.x < header.x - 20:
                continue
            for child in self.children:
                if _label_key(child) in _label_key(item.text):
                    return True
                if child.startswith("Select "):
                    parts = [part for part in child.split() if part != "Select"]
                    if parts:
                        noun = max(parts, key=len)
                        if (_label_key(noun) in _label_key(item.text)
                                and "(" in item.text):
                            return True
        return False

    def expanded(self) -> bool:
        # OCR occasionally misses the child rows of an expanded group (the
        # active row is red/orange highlighted), which used to make expand()
        # click a header that was already open.  Re-read a few times before
        # deciding that the group is closed.
        for _attempt in range(3):
            lines = self.lines()
            header = self.header(lines=lines)
            if self._children_present(lines, header):
                return True
            self.op.wait(0.25)
        return False

    def click(self) -> None:
        line = self.header()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def toggle(self) -> None:
        self.click()

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class ExtractGeometrySelection(_TrimPart):
    """A ``Select ... (n)`` row, optionally with a specific occurrence."""

    def __init__(self, dialog: "ExtractGeometryDialog", label: str, *,
                 occurrence: int = 0,
                 fold: ExtractGeometryFold | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.fold = fold
        self.prefix = "".join(label.split())

    def rows(self, *,
             lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        wanted = _label_key(self.label)
        if lines is not None:
            matches = [item for item in _combined_rows(list(lines))
                       if _row_matches_selection(item.text, self.label)]
            matches.sort(key=lambda item: (item.y, item.x))
            return matches
        if self.fold is not None:
            try:
                self.fold.expand()
            except LookupError:
                pass
        matches: list["OcrLine"] = []
        for _attempt in range(4):
            source = self.lines()
            matches = [item for item in _combined_rows(source)
                       if _row_matches_selection(item.text, self.label)]
            matches.sort(key=lambda item: (item.y, item.x))
            if len(matches) > self.occurrence:
                return matches
            if self.fold is not None:
                # A read may have missed the row; toggle and try the other
                # collapsed/expanded state.
                try:
                    self.fold.click()
                except LookupError:
                    pass
                self.op.wait(0.3)
        return matches

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        matches = self.rows(lines=lines)
        if len(matches) <= self.occurrence:
            raise LookupError("Extract Geometry selection %r not found" % self.label)
        return matches[self.occurrence]

    def count(self) -> int:
        match = re.search(r"\(+(\d+)", self.row().text)
        return int(match.group(1)) if match else 0

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 0.8))
        value = self.count()
        for _attempt in range(6):
            if value != before:
                break
            self.op.wait(0.4)
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        elif line.text.strip().startswith(("X ", "× ", "✕ ")):
            self.op.click(line.x + 3, self._row_y(line))
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 30,
                          self._row_y(line))
        self.op.wait(0.6)


class ExtractGeometryCheck(TrimCheck):
    """A check box whose state is read without the focus highlight.

    The generic :class:`TrimCheck` pixel fallback counts the blue focus
    highlight of an empty, focused check box as a check mark.  Extract
    Geometry leaves the just-toggled row focused, so read the interior of the
    box instead: an empty focused box is filled blue, a checked box is white
    with a blue check mark, and an empty unfocused box is white with no blue.

    The OCR line for an unchecked row starts at the checkbox (``x`` = dialog
    x + 13), while a checked row starts at the text; the old generic
    ``line.x - 14`` click therefore missed some checkboxes (Display Reference
    Curves / Traverse Interior Edges).  All Extract Geometry checkboxes share
    one left alignment, so address the box directly from the dialog rect.
    """

    def _box_center(self, line: "OcrLine") -> tuple[int, int]:
        return (self.window.rect.x + 22,
                line.y + max(4, line.height // 2))

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        return self._box_center(line)

    def toggle(self) -> None:
        # In NX a click on the row label toggles the check box reliably; the
        # check box itself is a tiny 14 px glyph whose hit area varies with the
        # OCR line origin (label text starts at dialog x + 31 for a checked row
        # and at dialog x + 13 for an unchecked/redrawn row).
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.45)

    def checked(self) -> bool:
        line = self.line()
        cx, cy = self._box_center(line)
        total = 0
        blue = 0
        for y in range(cy - 4, cy + 5):
            for x in range(cx - 5, cx + 6):
                try:
                    r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                total += 1
                if (b > r + 25 and b > 120) or (g > 80 and b > 90 and r < 120):
                    blue += 1
        if blue == 0 or total == 0:
            return False
        if blue > total * 0.65:
            return False
        return True


class ExtractGeometryType(_TrimPart):
    """The unlabelled Type row, its dropdown and the Show Shortcuts row."""

    def value(self) -> str | None:
        lines = self.lines()
        rect = self.window.rect
        top = [item for item in lines
               if rect.y + 25 <= item.y <= rect.y + 62
               and item.x >= rect.x + 4]
        top.sort(key=lambda item: (item.y, item.x))
        for item in top:
            canonical = _canonical(item.text, EXTRACT_GEOMETRY_TYPES)
            if canonical is not None:
                return canonical
        return None

    def shortcuts_visible(self) -> bool:
        return self.value() is None

    def open_menu(self) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        rect = self.window.rect
        point = (rect.x + rect.width - 22, rect.y + 50)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = tuple(EXTRACT_GEOMETRY_TYPES) + ("Show Shortcuts", "Hide Shortcuts")
        popup = [item for item in full
                 if rect.x - 5 <= item.x <= rect.x + rect.width + 4
                 and item.y >= rect.y + 55
                 and _canonical(item.text, known) is not None]
        if not popup:
            raise LookupError("Extract Geometry Type menu did not open")
        return TrimMenu(self.dialog, rect.y, popup, point)

    def _menu_lines(self) -> list["OcrLine"]:
        """Open the Type dropdown and return the visible popup rows."""
        self.window.focus()
        self.op.wait(0.2)
        rect = self.window.rect
        self.op.click(rect.x + rect.width - 22, rect.y + 50)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        rows = [item for item in full
                if rect.x - 5 <= item.x <= rect.x + rect.width + 4
                and item.y >= rect.y + 55]
        if not rows:
            raise LookupError("Extract Geometry Type menu did not open")
        return rows

    def set(self, name: str) -> None:
        key = _label_key(name)
        if key in ("showshortcuts", "hideshortcuts", "shortcuts"):
            self.toggle_shortcuts()
            return
        canonical = _canonical(name, EXTRACT_GEOMETRY_TYPES)
        if canonical is None:
            raise ValueError("unknown Extract Geometry Type: %r" % name)
        target = None
        for item in self._menu_lines():
            if _canonical(item.text, EXTRACT_GEOMETRY_TYPES) == canonical:
                target = item
                break
        if target is None:
            raise LookupError("Extract Geometry Type %r not found in the menu"
                              % name)
        self.op.click(*target.center)
        self.op.wait(0.8)

    set_type = set

    def toggle_shortcuts(self) -> None:
        names = ("Show Shortcuts", "Hide Shortcuts")
        for item in self._menu_lines():
            canonical = _canonical(item.text, names)
            if canonical is not None:
                self.op.click(*item.center)
                self.op.wait(0.6)
                return
        raise LookupError("Show/Hide Shortcuts item not found in Type menu")

    def show_shortcuts(self) -> None:
        if not self.shortcuts_visible():
            self.toggle_shortcuts()

    def hide_shortcuts(self) -> None:
        if self.shortcuts_visible():
            self.toggle_shortcuts()

    def shortcut_points(self) -> list[tuple[int, int]]:
        if not self.shortcuts_visible():
            return []
        rect = self.window.rect
        return [(rect.x + 80 + 33 * index, rect.y + 50)
                for index in range(len(EXTRACT_GEOMETRY_SHORTCUTS))]

    def click_shortcut(self, index: int) -> None:
        points = self.shortcut_points()
        if not 0 <= index < len(points):
            raise IndexError("Extract Geometry has %d shortcut icons" % len(points))
        self.window.focus()
        self.op.click(*points[index])
        self.op.wait(1.2)


class ExtractGeometryHud:
    """A viewport selection-rule HUD (curve rule or body rule)."""

    def __init__(self, dialog: "ExtractGeometryDialog", label: str,
                 values: Sequence[str]) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label
        self.values = tuple(values)

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(value) for value in self.values}
        keys.add(_label_key(self.label))
        matches = [item for item in full
                   if _label_key(item.text) in keys
                   and 0 <= item.y <= 400
                   and 300 <= item.x <= 1400]
        if not matches:
            raise LookupError("Extract Geometry HUD %r not visible" % self.label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def value(self) -> str | None:
        try:
            line = self.line()
        except LookupError:
            return None
        return _canonical(line.text, self.values) or line.text.strip()

    def open_menu(self) -> TrimMenu:
        line = self.line()
        point = (line.x + 136, line.y + 8)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 230
                 and line.y + 10 <= item.y <= line.y + 220
                 and _canonical(item.text, self.values) is not None]
        if not popup:
            raise LookupError("Extract Geometry HUD %r menu did not open" % self.label)
        return TrimMenu(self.dialog, line.y, popup, point)

    def set(self, value: str) -> None:
        canonical = _canonical(value, self.values)
        if canonical is None:
            raise ValueError("unknown %s rule: %r" % (self.label, value))
        self.open_menu().choose(canonical)
        self.op.wait(0.6)

    menu = open_menu


class ExtractGeometryFace(_TrimPart):
    """The Face group of the Face Type."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.fold = ExtractGeometryFold(
            dialog, "Face", ("Face Option", "Select Face"))
        self.option = TrimChoice(dialog, "Face Option",
                                 EXTRACT_GEOMETRY_FACE_OPTIONS)
        self.select = ExtractGeometrySelection(
            dialog, "Select Face", fold=self.fold)
        # Face Option = Body Faces turns the row into Select Body (n).
        self.body = ExtractGeometrySelection(
            dialog, "Select Body", fold=self.fold)

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()


class ExtractGeometryRegion(_TrimPart):
    """Region of Faces: seed/boundary selections and Region Options."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.seed_fold = ExtractGeometryFold(
            dialog, "Seed Face", ("Select Face",))
        self.boundary_fold = ExtractGeometryFold(
            dialog, "Boundary Faces", ("Select Face",))
        self.options_fold = ExtractGeometryFold(
            dialog, "Region Options",
            ("Traverse Interior Edges", "Use Tangent Edge Angle"))
        self.seed = ExtractGeometrySelection(
            dialog, "Select Face", occurrence=0, fold=self.seed_fold)
        self.boundary = ExtractGeometrySelection(
            dialog, "Select Face", occurrence=1, fold=self.boundary_fold)
        self.traverse_interior_edges = ExtractGeometryCheck(
            dialog, "Traverse Interior Edges")
        self.use_tangent_edge_angle = ExtractGeometryCheck(
            dialog, "Use Tangent Edge Angle")

    def options_expand(self) -> None:
        self.options_fold.expand()


class ExtractGeometryCurve(_TrimPart):
    """Composite Curve group: Select Curve, origin curve and rule HUD."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.fold = ExtractGeometryFold(
            dialog, "Curve", ("Select Curve", "Specify Origin Curve"))
        self.select = ExtractGeometrySelection(
            dialog, "Select Curve", fold=self.fold)
        self.origin = TrimRowButton(dialog, "Specify Origin Curve")
        self.hud = ExtractGeometryHud(
            dialog, "Tangent Curves", EXTRACT_GEOMETRY_CURVE_RULES)

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()


class ExtractGeometryPoint(_TrimPart):
    """Point group: Select Point."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.fold = ExtractGeometryFold(dialog, "Point", ("Select Point",))
        self.select = ExtractGeometrySelection(
            dialog, "Select Point", fold=self.fold)

    def expand(self) -> None:
        self.fold.expand()


class ExtractGeometryDatum(_TrimPart):
    """Datum group: Select Datum."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.fold = ExtractGeometryFold(dialog, "Datum", ("Select Datum",))
        self.select = ExtractGeometrySelection(
            dialog, "Select Datum", fold=self.fold)

    def expand(self) -> None:
        self.fold.expand()


class ExtractGeometrySketch(_TrimPart):
    """Sketch group: Select Sketch."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.fold = ExtractGeometryFold(dialog, "Sketch", ("Select Sketch",))
        self.select = ExtractGeometrySelection(
            dialog, "Select Sketch", fold=self.fold)

    def expand(self) -> None:
        self.fold.expand()


class ExtractGeometryBody(_TrimPart):
    """Body group: Select Body and its rule HUD."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.fold = ExtractGeometryFold(dialog, "Select Body", ("Select Body",))
        self.select = ExtractGeometrySelection(
            dialog, "Select Body", fold=self.fold)
        self.hud = ExtractGeometryHud(
            dialog, "Single Body", EXTRACT_GEOMETRY_BODY_RULES)

    def expand(self) -> None:
        self.fold.expand()


class ExtractGeometryMirrorBody(_TrimPart):
    """Mirror Body group: Select Body, Mirror Plane and Show Result."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.body_fold = ExtractGeometryFold(
            dialog, "Select Body", ("Select Body",))
        self.plane_fold = ExtractGeometryFold(
            dialog, "Mirror Plane", ("Select Mirror Plane",))
        self.select_body = ExtractGeometrySelection(
            dialog, "Select Body", fold=self.body_fold)
        self.mirror_plane = ExtractGeometrySelection(
            dialog, "Select Mirror Plane", fold=self.plane_fold)
        self.show_result = TrimRowButton(dialog, "Show Result")


class ExtractGeometrySettings(_TrimPart):
    """The Settings group and every type-dependent control it contains."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        super().__init__(dialog)
        self.fold = ExtractGeometryFold(
            dialog, "Settings",
            ("Associative", "Hide Original", "CSYS Display Scale",
             "Extract without Holes", "Surface Type", "Input Curves",
             "Copy Threads", "Delete Source Body"))
        self.associative = ExtractGeometryCheck(dialog, "Associative")
        self.fix_timestamp = ExtractGeometryCheck(dialog, "Fix at Current Timestamp")
        self.hide_original = ExtractGeometryCheck(dialog, "Hide Original")
        self.extract_without_holes = ExtractGeometryCheck(
            dialog, "Extract without Holes")
        self.use_display_properties = ExtractGeometryCheck(
            dialog, "Use Display Properties of Parent Object")
        self.inherit_material = ExtractGeometryCheck(dialog, "Inherit Material")
        self.input_curves = TrimChoice(
            dialog, "Input Curves", EXTRACT_GEOMETRY_INPUT_CURVES)
        self.allow_self_intersection = ExtractGeometryCheck(
            dialog, "Allow Self-intersection")
        self.advanced_curve_fit = ExtractGeometryCheck(
            dialog, "Advanced Curve Fit")
        self.join_curves = TrimChoice(
            dialog, "Join Curves", EXTRACT_GEOMETRY_JOIN_CURVES)
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")
        self.csys_display_scale = TrimValue(dialog, "CSYS Display Scale")
        self.draw_line_between_points = ExtractGeometryCheck(
            dialog, "Draw Line Between Points")
        self.display_reference_curves = ExtractGeometryCheck(
            dialog, "Display Reference Curves")
        self.copy_threads = ExtractGeometryCheck(dialog, "Copy Threads")
        self.delete_source_body = ExtractGeometryCheck(
            dialog, "Delete Source Body")
        self.surface_type = TrimChoice(
            dialog, "Surface Type", EXTRACT_GEOMETRY_SURFACE_TYPES)
        self.feature = TrimChoice(
            dialog, "Feature", EXTRACT_GEOMETRY_FEATURE_OPTIONS)
        self.preview = ExtractGeometryCheck(dialog, "Preview")
        self.traverse_interior_edges = ExtractGeometryCheck(
            dialog, "Traverse Interior Edges")
        self.use_tangent_edge_angle = ExtractGeometryCheck(
            dialog, "Use Tangent Edge Angle")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict[str, object]:
        """Read every visible Settings control; missing rows are skipped."""
        checks = (
            "associative", "fix_timestamp", "hide_original",
            "extract_without_holes", "use_display_properties",
            "inherit_material", "allow_self_intersection",
            "advanced_curve_fit", "draw_line_between_points",
            "display_reference_curves", "copy_threads",
            "delete_source_body", "preview", "traverse_interior_edges",
            "use_tangent_edge_angle",
        )
        data: dict[str, object] = {}
        for name in checks:
            check = getattr(self, name)
            try:
                data[name] = check.checked()
            except LookupError:
                continue
        for name in ("surface_type", "input_curves", "join_curves", "feature"):
            choice = getattr(self, name)
            try:
                data[name] = choice.value()
            except LookupError:
                continue
        for name in ("distance_tolerance", "csys_display_scale"):
            value = getattr(self, name)
            try:
                data[name] = value.value()
            except LookupError:
                continue
        return data


class ExtractGeometryFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class ExtractGeometryDialogOptions:
    """Title-bar gear menu and the Reset / Help / Close icons."""

    def __init__(self, dialog: "ExtractGeometryDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_menu_key(item) for item in EXTRACT_GEOMETRY_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite", "savefavoriteas",
                      "collapsedialog", "reset", "help", "help(f1)"})
        popup = []
        for item in full:
            if not (window.rect.x - 60 <= item.x <= window.rect.x + 210
                    and window.rect.y + 20 <= item.y <= window.rect.y + 380):
                continue
            key = _menu_key(item.text)
            if key in known or key.endswith("Less)") or key.endswith("More)"):
                popup.append(item)
        if not popup:
            raise LookupError("Extract Geometry Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def menu_items(self) -> list[str]:
        return self.open_menu().items

    def set_less(self) -> None:
        self.open_menu().choose("(Less)", exact=False)
        self.op.wait(0.5)

    def set_more(self) -> None:
        self.open_menu().choose("(More)", exact=False)
        self.op.wait(0.5)

    def save_favorite(self) -> ExtractGeometryFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window("Save Favorite As",
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return ExtractGeometryFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> ExtractGeometryFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window("Save Favorite As",
                                  exact=True, timeout=3.0)
        return ExtractGeometryFavoriteDialog(self.dialog, win)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def reset_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 60,
                      window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def _title_lines(self) -> list["OcrLine"]:
        self._rebind()
        rect = self.dialog.window.rect
        lines = self.dialog.read_lines()
        return [item for item in lines if item.y <= rect.y + 28
                and item.x > rect.x + rect.width // 2]

    def close_titlebar(self) -> None:
        line = next((item for item in sorted(self._title_lines(),
                                             key=lambda item: item.x)
                     if item.text.strip() in ("X", "x", "×", "✕")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 12, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def close(self) -> None:
        self.close_titlebar()

    def help_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 36,
                      window.rect.y + 12)
        self.op.wait(1.0)


class ExtractGeometryDialog:
    """The whole NX Extract Geometry dialog and its group objects."""

    TITLE = EXTRACT_GEOMETRY_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = ExtractGeometryType(self)
        self.face = ExtractGeometryFace(self)
        self.region = ExtractGeometryRegion(self)
        self.curve = ExtractGeometryCurve(self)
        self.point = ExtractGeometryPoint(self)
        self.datum = ExtractGeometryDatum(self)
        self.sketch = ExtractGeometrySketch(self)
        self.body = ExtractGeometryBody(self)
        self.mirror = ExtractGeometryMirrorBody(self)
        self.settings = ExtractGeometrySettings(self)
        self.footer = TrimFooter(self)
        self.dialog_options = ExtractGeometryDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 25.0) -> "ExtractGeometryDialog":
        """Return the open Extract Geometry dialog, opening it if needed."""
        existing = _dialog_window()
        if existing is None:
            op.focus()
            op.invoke_search_command("Extract Geometry")
            deadline = _now() + max(timeout, 12.0)
            while _now() < deadline:
                existing = _dialog_window()
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Extract Geometry dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return _dialog_window() is not None

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for attempt in range(3 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == 2:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Extract Geometry label %r not found" % needle)
        return matches[index]

    # ------------------------------------------------------------ operations
    def set_type(self, name: str) -> None:
        self.type.set(name)

    def expand_all(self) -> None:
        """Expand every group currently present in the dialog."""
        folds = [
            self.face.fold,
            self.region.seed_fold,
            self.region.boundary_fold,
            self.region.options_fold,
            self.curve.fold,
            self.point.fold,
            self.datum.fold,
            self.sketch.fold,
            self.body.fold,
            self.mirror.body_fold,
            self.mirror.plane_fold,
            self.settings.fold,
        ]
        seen: list[ExtractGeometryFold] = []
        for fold in folds:
            if any(fold.label == item.label for item in seen):
                continue
            seen.append(fold)
            try:
                if fold.exists():
                    fold.expand()
            except LookupError:
                continue

    def collapse_all(self) -> None:
        folds = [
            self.face.fold,
            self.region.options_fold,
            self.curve.fold,
            self.point.fold,
            self.datum.fold,
            self.sketch.fold,
            self.body.fold,
            self.mirror.plane_fold,
            self.settings.fold,
        ]
        for fold in folds:
            try:
                if fold.exists():
                    fold.collapse()
            except LookupError:
                continue

    def values(self) -> dict[str, object]:
        data: dict[str, object] = {"type": self.type.value()}
        try:
            data["face_option"] = self.face.option.value()
        except LookupError:
            pass
        data["settings"] = self.settings.values()
        for name, selection in (
            ("face", self.face.select),
            ("region_seed", self.region.seed),
            ("region_boundary", self.region.boundary),
            ("curve", self.curve.select),
            ("point", self.point.select),
            ("datum", self.datum.select),
            ("sketch", self.sketch.select),
            ("body", self.body.select),
            ("mirror_body", self.mirror.select_body),
            ("mirror_plane", self.mirror.mirror_plane),
        ):
            try:
                data[name] = selection.count()
            except LookupError:
                continue
        return data
