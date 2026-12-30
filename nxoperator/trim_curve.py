"""Objects for the NX 2606 **Trim Curve** dialog.

The command lives on the **Curve** ribbon page (``Curve`` -> ``Edit`` ->
``Trim Curve``) and can also be reached through the ``Ctrl+Space`` command
search.  The dialog is a docked 322 px wide window titled ``Trim Curve``::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    tc = op.open_trim_curve()
    tc.curve.select_at(760, 544)           # Select Curve (n)
    tc.bounding.select_at(1000, 502)       # Select Object (n)
    tc.settings.expand()
    tc.operation.set_mode("Divide")
    tc.footer.ok()

Every control is driven through real UI input (OCR + pointer/keyboard); no
NX SDK is used.

* **Curve to Trim** - ``Select Curve (n)`` with the viewport selection HUD
  (curve rule dropdown and ``...`` options).
* **Bounding Object** - ``Object Type`` (``Selected Object`` / ``Plane``),
  ``Select Object (n)`` or ``Specify Plane``, ``Add New Set`` and the
  ``List`` of bounding sets (rows such as ``Curve 1``; the row menu offers
  ``Remove``).
* **Trim or Divide** - ``Operation`` (``Trim`` / ``Divide``), ``Direction``
  (``Shortest 3D Distance`` / ``Along Direction``), ``Specify Vector`` and
  ``Reverse Direction`` (only with ``Along Direction``), ``Select Region
  (n)`` / ``Select Locations to Divide (n)`` and the ``Keep`` / ``Discard``
  radio pair.
* **Settings** - ``Associative``, ``Input Curves`` (``Keep`` / ``Hide`` /
  ``Delete`` / ``Replace``), ``Make Input Curves Dashed``, ``Curve Extension``
  (``Natural`` / ``Linear`` / ``Circular`` / ``None``), ``Trim Bounding
  Curves``, ``Extended Intersection Calculation`` and ``Single Selection``.
* **Footer** - OK, Apply, Cancel.
* **Title bar** - gear menu (Trim Curve Less/More, Dialog Options, Hide
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset, Help), Reset, Help and Close.

The viewport curve rules are ``Single Curve``, ``Connected Curves``,
``Tangent Curves``, ``Feature Curves``, ``Face Edges``, ``Sheet Edges``,
``Curves in Group`` and ``Infer Curves``.  The face rules are ``Single
Face``, ``Tangent Faces``, ``Adjacent Faces``, ``Face and Adjacent Faces``,
``Feature Faces``, ``Body Faces``, ``Region Faces`` and ``Tangent Region
Faces``.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    _TrimPart,
    _canonical,
    _count_of,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "TRIM_CURVE_DIALOG_TITLE",
    "TRIM_CURVE_OBJECT_TYPES",
    "TRIM_CURVE_OPERATIONS",
    "TRIM_CURVE_DIRECTIONS",
    "TRIM_CURVE_INPUT_CURVES",
    "TRIM_CURVE_EXTENSIONS",
    "TRIM_CURVE_CURVE_RULES",
    "TRIM_CURVE_FACE_RULES",
    "TRIM_CURVE_SECTIONS",
    "TRIM_CURVE_GEAR_ITEMS",
    "TRIM_CURVE_VECTOR_TYPES",
    "TrimCurveDialog",
    "TrimCurveGroup",
    "TrimCurveList",
    "TrimCurveSettings",
    "TrimCurveVectorRow",
    "TrimCurveVectorDialog",
    "TrimCurveVectorType",
    "TrimCurveDialogOptions",
    "TrimCurveHud",
    "TrimCurveRadio",
]

TRIM_CURVE_DIALOG_TITLE = "Trim Curve"

#: ``Object Type`` dropdown values, in NX 2606 order.
TRIM_CURVE_OBJECT_TYPES = ("Selected Object", "Plane")

#: ``Operation`` dropdown values.
TRIM_CURVE_OPERATIONS = ("Trim", "Divide")

#: ``Direction`` dropdown values.
TRIM_CURVE_DIRECTIONS = ("Shortest 3D Distance", "Along Direction")

#: ``Input Curves`` dropdown values.
TRIM_CURVE_INPUT_CURVES = ("Keep", "Hide", "Delete", "Replace")

#: ``Curve Extension`` dropdown values.
TRIM_CURVE_EXTENSIONS = ("Natural", "Linear", "Circular", "None")

#: Viewport curve rule dropdown values.
TRIM_CURVE_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Sheet Edges",
    "Curves in Group",
    "Infer Curves",
)

#: Viewport face rule dropdown values.
TRIM_CURVE_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Face and Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: Collapsible dialog groups, in NX 2606 order.
TRIM_CURVE_SECTIONS = ("Curve to Trim", "Bounding Object", "Trim or Divide",
                       "Settings")

#: Title-bar gear menu entries.
TRIM_CURVE_GEAR_ITEMS = (
    "Trim Curve (Less)",
    "Trim Curve (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: The items of the Trim Curve Vector dialog Type dropdown, in NX 2606 order.
#: Unlike Project Curve's Vector dialog, Trim Curve also offers ``Fixed``.
TRIM_CURVE_VECTOR_TYPES = (
    "Inferred Vector",
    "Two Points",
    "At Angle to XC",
    "Curve/Axis Vector",
    "On Curve Vector",
    "Face/Plane Normal",
    "XC-axis",
    "YC-axis",
    "ZC-axis",
    "-XC-axis",
    "-YC-axis",
    "-ZC-axis",
    "View Direction",
    "By Coefficients",
    "By Expression",
    "Fixed",
)

#: OCR markers that show a checkbox / radio button as checked.
_RADIO_MARKS = "●◉☉⊙◎"

_GROUP_CHILDREN = {
    "Curve to Trim": ("Select Curve",),
    "Bounding Object": ("Object Type", "Select Object", "Specify Plane"),
    "Trim or Divide": ("Operation", "Direction", "Select Region",
                       "Select Locations to Divide"),
    "Settings": ("Associative", "Input Curves", "Curve Extension"),
    "List": ("New Bounding Object",),
}


class TrimCurveGroup(_TrimPart):
    """A collapsible group header (Curve to Trim, Bounding Object, ...)."""

    def __init__(self, dialog: "TrimCurveDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.children = _GROUP_CHILDREN.get(label, ())

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, lines=lines)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self.children}
        return any(item.y > header.y and item.y <= header.y + 220
                   and _label_key(item.text) in keys
                   and abs(item.x - header.x) < 180
                   for item in lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def toggle(self) -> None:
        self.click()

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class TrimCurveRadio(TrimCheck):
    """A radio button (Keep / Discard)."""

    def _radio_point(self, line: "OcrLine") -> tuple[int, int]:
        text = line.text.strip()
        if text[:1] in _RADIO_MARKS or text[:1] in "Oo":
            x = line.x + 5
        else:
            x = line.x - 12
        y = line.y + max(4, line.height // 2)
        rect = self.window.rect
        x = max(rect.x + 5, min(x, rect.x + rect.width - 5))
        return x, y

    def checked(self) -> bool:
        line = self.line()
        if any(mark in line.text for mark in _RADIO_MARKS):
            return True
        x, y = self._radio_point(line)
        hits = 0
        for dy in range(-5, 6, 2):
            for dx in range(-5, 6, 2):
                try:
                    r, g, b = self.op.pixel(x + dx, y + dy)
                except Exception:
                    continue
                if b > 100 and b > r + 35:
                    hits += 1
        return hits >= 2

    def toggle(self) -> None:
        line = self.line()
        x, y = self._radio_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() != state:
            self.toggle()
            self.op.wait(0.3)


class TrimCurveSettings(_TrimPart):
    """The Settings group of the Trim Curve dialog."""

    def __init__(self, dialog: "TrimCurveDialog") -> None:
        super().__init__(dialog)
        self._fold = TrimCurveGroup(dialog, "Settings")
        self.associative = TrimCheck(dialog, "Associative")
        self.input_curves = TrimChoice(dialog, "Input Curves",
                                       TRIM_CURVE_INPUT_CURVES)
        self.make_dashed = TrimCheck(dialog, "Make Input Curves Dashed",
                                     contains=True)
        self.curve_extension = TrimChoice(dialog, "Curve Extension",
                                          TRIM_CURVE_EXTENSIONS)
        self.trim_bounding = TrimCheck(dialog, "Trim Bounding Curves")
        self.extended_intersection = TrimCheck(
            dialog, "Extended Intersection Calculation")
        self.single_selection = TrimCheck(dialog, "Single Selection")

    def expanded(self) -> bool:
        return self._fold.expanded()

    def expand(self) -> None:
        self._fold.expand()

    def collapse(self) -> None:
        self._fold.collapse()

    def values(self) -> dict[str, bool]:
        return {
            "associative": self.associative.checked(),
            "make_dashed": self.make_dashed.checked(),
            "trim_bounding": self.trim_bounding.checked(),
            "extended_intersection": self.extended_intersection.checked(),
            "single_selection": self.single_selection.checked(),
        }


class TrimCurveList(_TrimPart):
    """The Bounding Object ``List`` group."""

    def __init__(self, dialog: "TrimCurveDialog") -> None:
        super().__init__(dialog)
        self._fold = TrimCurveGroup(dialog, "List")

    def expanded(self) -> bool:
        return self._fold.expanded()

    def expand(self) -> None:
        self._fold.expand()

    def collapse(self) -> None:
        self._fold.collapse()

    def rows(self) -> list[str]:
        if not self.expanded():
            return []
        lines = self.lines()
        header = self.find("List", lines=lines)
        def _placeholder(text: str) -> bool:
            return _label_key(text).startswith("newbound")

        placeholder = next(
            (item for item in lines
             if item.y > header.y + 4
             and _placeholder(item.text)),
            None)
        stop = placeholder.y if placeholder is not None else header.y + 110
        buckets: dict[int, list["OcrLine"]] = {}
        for item in lines:
            if item.y <= header.y + 6 or item.y >= stop:
                continue
            if abs(item.x - header.x) > 200:
                continue
            if item.text.strip() in ("X", "x", "×", "✕", "✖"):
                continue
            if not item.text.strip():
                continue
            buckets.setdefault(int(item.y // 6), []).append(item)
        result: list[str] = []
        for key in sorted(buckets):
            tokens = sorted(buckets[key], key=lambda item: item.x)
            text = " ".join(item.text.strip() for item in tokens)
            if text and not _placeholder(text):
                result.append(text)
        return result

    def remove(self, index: int = 0) -> None:
        """Right-click a bounding-set row and choose ``Remove``."""
        lines = self.lines()
        header = self.find("List", lines=lines)
        keys = {_label_key("New Bounding Object")}
        candidates = [item for item in sorted(lines,
                                              key=lambda entry: (entry.y, entry.x))
                      if item.y > header.y + 6
                      and _label_key(item.text) not in keys
                      and item.text.strip() not in ("X", "x", "×", "✕", "✖")
                      and abs(item.x - header.x) <= 170]
        if index >= len(candidates):
            raise LookupError("Trim Curve bounding row %d not found" % index)
        self.window.focus()
        self.op.right_click(*candidates[index].center)
        self.op.wait(0.8)
        menu = self.op.ocr(full_screen=True)
        hit = next((item for item in menu
                    if _label_key(item.text) == "remove"), None)
        if hit is None:
            raise LookupError("List row menu has no Remove entry")
        self.op.click(*hit.center)
        self.op.wait(0.6)


class TrimCurveVectorType(_TrimPart):
    """The ``Type`` dropdown at the top of the Trim Curve Vector dialog."""

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in TRIM_CURVE_VECTOR_TYPES}
        keys.add("showshortcuts")
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 80
                   and _label_key(item.text) in keys]
        if not matches:
            raise LookupError("Trim Curve Vector type row not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self) -> str | None:
        raw = self.line().text
        canonical = _canonical(raw, TRIM_CURVE_VECTOR_TYPES)
        return canonical if canonical is not None else raw.strip()

    mode = value

    def open_menu(self) -> TrimMenu:
        line = self.line()
        point = (self.window.rect.x + self.window.rect.width - 20,
                 self.dialog._row_y(line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        keys = {_label_key(name) for name in TRIM_CURVE_VECTOR_TYPES}
        keys.add("showshortcuts")
        full = self.op.ocr(full_screen=True)
        rows = [item for item in full
                if self.window.rect.x - 60 <= item.x <=
                self.window.rect.x + self.window.rect.width
                and self.window.rect.y + 20 <= item.y <=
                self.window.rect.y + 450
                and _label_key(item.text) in keys]
        if not rows:
            raise LookupError("Trim Curve Vector type menu did not open")
        return TrimMenu(self.dialog, self.window.rect.y, rows, point)

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, TRIM_CURVE_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown Trim Curve Vector type: %r" % name)
        self.open_menu().choose(canonical)
        self.op.wait(0.5)

    set = set_mode


class TrimCurveVectorDialog(_TrimPart):
    """The secondary **Vector** dialog opened from ``Specify Vector``."""

    TITLE = "Vector"

    def __init__(self, dialog: "TrimCurveDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window
        self.type = TrimCurveVectorType(self)
        self.object = TrimSelection(self, "Select Object", "SelectObject")
        self.reverse = TrimRowButton(self, "Reverse Direction")

    def refresh(self) -> None:
        found = next((w for w in windows()
                      if w.process == "ugraf.exe"
                      and w.title.strip() == self.TITLE), None)
        if found is not None:
            self.window = found

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def read_lines(self) -> list["OcrLine"]:
        return self.lines()

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)


class TrimCurveVectorRow(_TrimPart):
    """The ``Specify Vector`` row added by ``Direction: Along Direction``."""

    def __init__(self, dialog: "TrimCurveDialog") -> None:
        super().__init__(dialog)

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Vector", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def line_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def clear(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 107,
                      self.line_y(line))
        self.op.wait(0.6)

    def open_menu(self) -> TrimMenu:
        line = self.row()
        point = (self.window.rect.x + self.window.rect.width - 25,
                 self.line_y(line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        vectors = ("XC-axis", "YC-axis", "ZC-axis", "-XC-axis", "-YC-axis",
                   "-ZC-axis", "XC", "YC", "ZC", "-XC", "-YC", "-ZC",
                   "View Direction", "Face/Plane Normal",
                   "Curve/Axis Vector", "Two Points", "By Coefficients",
                   "By Expression")
        keys = {_label_key(name) for name in vectors}
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x <=
                 self.window.rect.x + self.window.rect.width
                 and line.y + 8 <= item.y <= line.y + 280
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("vector quick menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def open_dialog(self, *, timeout: float = 10.0) -> "TrimCurveVectorDialog":
        """Click the row's ``...`` button and return the Vector dialog."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      self.line_y(line))
        deadline = time.time() + max(timeout, 5.0)
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == "Vector"), None)
            if found is not None:
                found.focus()
                self.op.wait(0.3)
                return TrimCurveVectorDialog(self.dialog, found)
            self.op.wait(0.25)
        raise RuntimeError("Trim Curve Vector dialog did not appear")


class TrimCurveDialogOptions(TrimDialogOptions):
    """Title-bar gear menu of the Trim Curve dialog."""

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
        known = {_label_key(name) for name in TRIM_CURVE_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 230
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Trim Curve Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()


class TrimCurveHud:
    """The viewport selection HUD above the graphics area."""

    REGION = (600, 195, 760, 70)

    def __init__(self, dialog: "TrimCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def hud_lines(self) -> list["OcrLine"]:
        return self.op.ocr(region=self.REGION)

    def _rule_line(self, rules: Sequence[str]) -> "OcrLine":
        keys = {_label_key(name) for name in rules}
        matches = [item for item in self.hud_lines()
                   if _label_key(item.text) in keys]
        if not matches:
            raise LookupError("HUD rule dropdown not found")
        matches.sort(key=lambda item: item.x)
        return matches[0]

    def _open_menu(self, rules: Sequence[str]) -> list["OcrLine"]:
        line = self._rule_line(rules)
        self.op.click(line.center[0] + 30, line.center[1])
        self.op.wait(0.9)
        full = self.op.ocr(region=(600, 195, 560, 420))
        keys = {_label_key(name) for name in rules}
        rows = [item for item in full if _label_key(item.text) in keys]
        rows.sort(key=lambda item: item.y)
        if not rows:
            raise LookupError("HUD rule menu did not open")
        return rows

    def curve_rule(self) -> str | None:
        try:
            raw = self._rule_line(TRIM_CURVE_CURVE_RULES).text
        except LookupError:
            return None
        return _canonical(raw, TRIM_CURVE_CURVE_RULES) or raw.strip()

    def face_rule(self) -> str | None:
        try:
            raw = self._rule_line(TRIM_CURVE_FACE_RULES).text
        except LookupError:
            return None
        return _canonical(raw, TRIM_CURVE_FACE_RULES) or raw.strip()

    def open_curve_rules(self) -> list[str]:
        return [item.text.strip() for item in
                self._open_menu(TRIM_CURVE_CURVE_RULES)]

    def open_face_rules(self) -> list[str]:
        return [item.text.strip() for item in
                self._open_menu(TRIM_CURVE_FACE_RULES)]

    def set_curve_rule(self, name: str) -> None:
        canonical = _canonical(name, TRIM_CURVE_CURVE_RULES)
        if canonical is None:
            raise ValueError("unknown curve rule: %r" % name)
        line = self._rule_line(TRIM_CURVE_CURVE_RULES)
        self.op.click(line.center[0] + 30, line.center[1])
        self.op.wait(0.9)
        full = self.op.ocr(region=(600, 195, 560, 420))
        wanted = _label_key(canonical)
        hit = next((item for item in full
                    if _label_key(item.text) == wanted), None)
        if hit is None:
            raise LookupError("curve rule %r not found" % canonical)
        self.op.click(*hit.center)
        self.op.wait(0.5)

    def set_face_rule(self, name: str) -> None:
        canonical = _canonical(name, TRIM_CURVE_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown face rule: %r" % name)
        line = self._rule_line(TRIM_CURVE_FACE_RULES)
        self.op.click(line.center[0] + 30, line.center[1])
        self.op.wait(0.9)
        full = self.op.ocr(region=(600, 195, 560, 420))
        wanted = _label_key(canonical)
        hit = next((item for item in full
                    if _label_key(item.text) == wanted), None)
        if hit is None:
            raise LookupError("face rule %r not found" % canonical)
        self.op.click(*hit.center)
        self.op.wait(0.5)

    def open_options(self) -> list[str]:
        """Open the HUD ``...`` options popup and return its rows."""
        self.op.click(1120, 233)
        self.op.wait(1.0)
        return [item.text.strip() for item in
                self.op.ocr(region=(1050, 240, 260, 280))]


class TrimCurveDialog(_TrimPart):
    """The whole NX Trim Curve dialog and its group objects."""

    TITLE = TRIM_CURVE_DIALOG_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.dialog = self
        self.curve = TrimSelection(self, "Select Curve", "SelectCurve")
        self.object_type = TrimChoice(self, "Object Type",
                                      TRIM_CURVE_OBJECT_TYPES)
        self.bounding = TrimSelection(self, "Select Object", "SelectObject")
        self.specify_plane = TrimRowButton(self, "Specify Plane")
        self.add_new_set = TrimRowButton(self, "Add New Set")
        self.list = TrimCurveList(self)
        self.operation = TrimChoice(self, "Operation",
                                    TRIM_CURVE_OPERATIONS)
        self.direction = TrimChoice(self, "Direction",
                                    TRIM_CURVE_DIRECTIONS)
        self.vector = TrimCurveVectorRow(self)
        self.reverse_direction = TrimRowButton(self, "Reverse Direction")
        self.regions = TrimSelection(self, "Select Region", "SelectRegion")
        self.divide_locations = TrimSelection(
            self, "Select Locations to Divide", "SelectLocationstoDivide")
        self.keep = TrimCurveRadio(self, "Keep", contains=True)
        self.discard = TrimCurveRadio(self, "Discard", contains=True)
        self.settings = TrimCurveSettings(self)
        self.associative = self.settings.associative
        self.input_curves = self.settings.input_curves
        self.make_dashed = self.settings.make_dashed
        self.curve_extension = self.settings.curve_extension
        self.trim_bounding = self.settings.trim_bounding
        self.extended_intersection = self.settings.extended_intersection
        self.single_selection = self.settings.single_selection
        self.footer = TrimFooter(self)
        self.dialog_options = TrimCurveDialogOptions(self)
        self.hud = TrimCurveHud(self)

        #: Every collapsible group, in NX 2606 order.
        self.groups = {label: TrimCurveGroup(self, label)
                       for label in TRIM_CURVE_SECTIONS}

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *,
             timeout: float = 30.0) -> "TrimCurveDialog":
        """Return the open Trim Curve dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.wait(0.4)
            op.invoke_search_command("Trim Curve")
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                op.wait(0.3)
        if existing is None:
            raise RuntimeError("Trim Curve dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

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
            raise LookupError("Trim Curve label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self):
        return self.dialog_options.save_favorite()

    def save_favorite_as(self):
        return self.dialog_options.save_favorite_as()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    def bounding_sets(self) -> list[str]:
        """The rows of the Bounding Object ``List`` (the chosen sets)."""
        self.list.expand()
        return self.list.rows()

    def counts(self) -> dict[str, int]:
        return {
            "curve": self.curve.count(),
            "bounding": len(self.bounding_sets()),
            "regions": self.regions.count() if self.regions.exists() else 0,
            "divide_locations": (self.divide_locations.count()
                                 if self.divide_locations.exists() else 0),
        }
