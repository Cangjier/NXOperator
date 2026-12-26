"""Objects for the NX 2606 **Divide Face** dialog.

Divide Face splits a face of a solid or sheet body with curves, edges, faces,
or bodies.  On NX 2606 the docked dialog is titled ``Divide Face`` and
contains:

* **Faces To Divide** - faces selected with ``Select Face (n)``.  The viewport
  selection HUD offers the face rules Single Face / Tangent Faces / Adjacent
  Faces / Feature Faces / Body Faces / Region Faces / Tangent Region Faces and
  the ``...`` Options window.
* **Dividing Objects** - the ``Tool Option`` dropdown with Object, Line by Two
  Points, Offset Curve in Face and Iso-parametric Curve.  The fields below it
  change with the tool:

  - Object: ``Select Object (n)``; the HUD then shows a face rule and a curve
    rule (Single Curve / Connected Curves / Tangent Curves / Feature Curves /
    Face Edges / Curves in Group / Infer Curves).
  - Line by Two Points: ``Specify Start Point`` and ``Specify End Point``
    rows, each with the icon-only Point method palette.  The hover tooltips
    name Inferred Point, Existing Point, End Point, Intersection Point,
    Arc/Ellipse/Sphere Center, Quadrant Point, Point on Curve/Edge, Point on
    Face and Show Shortcuts; the palette also carries icon-only entries whose
    names were not read.
  - Offset Curve in Face: ``Select Curve (n)`` and ``Offset`` (mm).
  - Iso-parametric Curve: ``Specify Location (n)`` and ``Reverse Direction``.

* **Projection Direction** - Normal to Face / Normal to Curve Plane / Along
  Vector.
* **Settings** - Hide Dividing Objects, Do Not Project Curves That Lie in
  Faces, Extend Dividing Object to Meet Face Edge, Tolerance, Preview and
  Show Result.
* **Footer** - Show Result, OK, Apply, Cancel; title-bar gear menu with Divide
  Face (Less)/(More), Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset and Help.

Every action is real pointer / keyboard input located through OCR; no NX SDK
is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    df = op.open_divide_face()
    df.hud.set_face_rule("Single Face")
    df.faces.select_at(850, 660)
    df.set_tool_option("Line by Two Points")
    df.start.set_on_face(900, 600)
    df.end.set_on_face(1150, 670)
    df.settings.expand()
    df.settings.extend(True)
    df.footer.show_result()
    df.footer.ok()
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "DIVIDE_FACE_TITLE",
    "DIVIDE_FACE_FACE_RULES",
    "DIVIDE_FACE_TOOL_OPTIONS",
    "DIVIDE_FACE_PROJECTIONS",
    "DIVIDE_FACE_CURVE_RULES",
    "DIVIDE_FACE_SETTINGS",
    "DIVIDE_FACE_GEAR_ITEMS",
    "DIVIDE_FACE_POINT_METHODS",
    "DIVIDE_FACE_POINT_METHOD_OFFSETS",
    "DIVIDE_FACE_ALERT",
    "DivideFaceHud",
    "DivideFaceHudOptions",
    "DivideFacePointRow",
    "DivideFaceSettings",
    "DivideFaceProjection",
    "DivideFaceFooter",
    "DivideFaceDialogOptions",
    "DivideFaceDialog",
]

DIVIDE_FACE_TITLE = "Divide Face"

#: Face rules offered by the viewport selection HUD (observed on NX 2606).
DIVIDE_FACE_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: ``Tool Option`` values of Dividing Objects.
DIVIDE_FACE_TOOL_OPTIONS = (
    "Object",
    "Line by Two Points",
    "Offset Curve in Face",
    "Iso-parametric Curve",
)

#: ``Projection Direction`` values.
DIVIDE_FACE_PROJECTIONS = (
    "Normal to Face",
    "Normal to Curve Plane",
    "Along Vector",
)

#: Curve rules shown by the Object picker HUD (second dropdown).
DIVIDE_FACE_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Curves in Group",
    "Infer Curves",
)

#: Settings check boxes, top to bottom.
DIVIDE_FACE_SETTINGS = (
    "Hide Dividing Objects",
    "Do Not Project Curves That Lie in Faces",
    "Extend Dividing Object to Meet Face Edge",
)

#: Title-bar gear menu entries (the first entry depends on the current style).
DIVIDE_FACE_GEAR_ITEMS = (
    "Divide Face (Less)",
    "Divide Face (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Quick Point methods whose names were read from the palette hover tooltips,
#: top to bottom.  The palette is icon-only and carries extra entries whose
#: names were not obtained; the offsets below are their pixel positions below
#: the row centre.
DIVIDE_FACE_POINT_METHODS = (
    "Inferred Point",
    "Existing Point",
    "End Point",
    "Intersection Point",
    "Arc/Ellipse/Sphere Center",
    "Quadrant Point",
    "Point on Curve/Edge",
    "Point on Face",
    "Show Shortcuts",
)

DIVIDE_FACE_POINT_METHOD_OFFSETS = {
    "Inferred Point": 30,
    "Existing Point": 74,
    "End Point": 96,
    "Intersection Point": 118,
    "Arc/Ellipse/Sphere Center": 162,
    "Quadrant Point": 184,
    "Point on Curve/Edge": 228,
    "Point on Face": 250,
    "Show Shortcuts": 294,
}

#: Text of the modal alert shown for an invalid dividing object.
DIVIDE_FACE_ALERT = "A dividing object does not divide a face."


class DivideFaceHud:
    """Viewport selection HUD: face rule, curve rule and ``...`` Options."""

    def __init__(self, dialog: "DivideFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.op.ocr(full_screen=True)

    def _rule_line(self, rules: Sequence[str]) -> "OcrLine":
        known = {_label_key(name) for name in rules}
        hits = [item for item in self._lines()
                if _label_key(item.text) in known
                and 150 <= item.y <= 320
                and item.x > 600]
        if not hits:
            raise LookupError("Divide Face HUD rule dropdown not found")
        return sorted(hits, key=lambda item: (item.x, item.y))[0]

    def _set_rule(self, rules: Sequence[str], name: str) -> str:
        canonical = _canonical(str(name), rules)
        if canonical is None:
            raise ValueError("unknown rule: %r" % name)
        line = self._rule_line(rules)
        self.op.click(line.x + 70, line.y + line.height // 2)
        self.op.wait(0.8)
        index = list(rules).index(canonical)
        self.op.chord("home")
        self.op.wait(0.2)
        for _ in range(index):
            self.op.chord("down")
            self.op.wait(0.12)
        self.op.chord("enter")
        self.op.wait(0.8)
        return canonical

    def face_rule(self, *, lines: Sequence["OcrLine"] | None = None) -> str | None:
        source = self._lines() if lines is None else list(lines)
        known = {_label_key(name): name for name in DIVIDE_FACE_FACE_RULES}
        for item in source:
            key = _label_key(item.text)
            if key in known and item.y < 320 and item.x > 600:
                return known[key]
        return None

    def set_face_rule(self, rule: str) -> str:
        return self._set_rule(DIVIDE_FACE_FACE_RULES, rule)

    def curve_rule(self) -> str | None:
        known = {_label_key(name): name for name in DIVIDE_FACE_CURVE_RULES}
        for item in self._lines():
            key = _label_key(item.text)
            if key in known and item.y < 320 and item.x > 600:
                return known[key]
        return None

    def set_curve_rule(self, rule: str) -> str:
        return self._set_rule(DIVIDE_FACE_CURVE_RULES, rule)

    def options(self) -> "DivideFaceHudOptions":
        """Open the HUD ``...`` Options window."""
        lines = self._lines()
        known = ({_label_key(name) for name in DIVIDE_FACE_FACE_RULES}
                 | {_label_key(name) for name in DIVIDE_FACE_CURVE_RULES})
        combos = [item for item in lines
                  if _label_key(item.text) in known
                  and 150 <= item.y <= 320 and item.x > 600]
        if not combos:
            raise LookupError("Divide Face HUD Options button not found")
        right = max(combos, key=lambda item: item.x)
        # The ``...`` button sits right of the last rule dropdown (about 170 px
        # to the right of its OCR text origin on this 1832x1026 layout).
        x = right.x + 170
        y = right.y + right.height // 2
        self.op.click(x, y)
        self.op.wait(0.9)
        for win in windows():
            if win.process == "ugraf.exe" and win.title.strip() == "Options":
                return DivideFaceHudOptions(self.dialog, win)
        raise LookupError("Divide Face HUD Options window did not open")


class DivideFaceHudOptions(_TrimPart):
    """The small ``Options`` window opened by the HUD ``...`` button."""

    TITLE = "Options"

    def __init__(self, dialog: "DivideFaceDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        # The Options window replaces the command dialog on NX 2606, so it
        # must be read directly instead of refreshing the closed dialog.
        self.window.focus()
        return self.op.ocr(window=self.window)

    def read(self) -> list["OcrLine"]:
        return self.lines()

    def texts(self) -> list[str]:
        return [item.text for item in self.lines()]

    def close(self) -> None:
        line = self.find("Close")
        self.op.click(*line.center)
        self.op.wait(0.8)


class DivideFacePointRow(_TrimPart):
    """``Specify Start Point`` / ``Specify End Point`` with its quick palette."""

    def __init__(self, dialog: "DivideFaceDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def open_method_menu(self) -> None:
        line = self.row()
        x = self.window.rect.x + self.window.rect.width - 26
        self.window.focus()
        self.op.click(x, line.y + line.height // 2)
        self.op.wait(0.8)

    def choose_method(self, name: str) -> None:
        key = "".join(str(name).split()).lower()
        offset = next((value for label, value
                       in DIVIDE_FACE_POINT_METHOD_OFFSETS.items()
                       if "".join(label.split()).lower() == key), None)
        if offset is None:
            raise ValueError("unknown point method: %r" % name)
        line = self.row()
        y = line.y + line.height // 2 + offset
        self.open_method_menu()
        self.op.move(1750, y)
        self.op.wait(0.2)
        self.op.click(1750, y)
        self.op.wait(0.7)

    def set_on_face(self, x: int, y: int) -> None:
        """Use *Point on Face* and pick the location in the viewport."""
        self.choose_method("Point on Face")
        self.op.click(x, y)
        self.op.wait(1.0)

    def set_existing_point(self, x: int, y: int) -> None:
        self.choose_method("Existing Point")
        self.op.click(x, y)
        self.op.wait(1.0)


class DivideFaceSettings(_TrimPart):
    """The collapsible **Settings** group."""

    def __init__(self, dialog: "DivideFaceDialog") -> None:
        super().__init__(dialog)
        self.fold = TrimFold(dialog, "Settings")
        self.hide_dividing_objects = TrimCheck(dialog, "Hide Dividing Objects")
        self.do_not_project_curves = TrimCheck(
            dialog, "Do Not Project Curves That Lie in Faces")
        self.extend_to_face_edge = TrimCheck(
            dialog, "Extend Dividing Object to Meet Face Edge")
        self.tolerance = TrimValue(dialog, "Tolerance")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def extend(self, checked: bool) -> None:
        self.extend_to_face_edge.set_checked(checked)

    def hide_body(self, checked: bool) -> None:
        self.hide_dividing_objects.set_checked(checked)

    def do_not_project(self, checked: bool) -> None:
        self.do_not_project_curves.set_checked(checked)

    def values(self) -> dict[str, float | None]:
        return {"tolerance": self.tolerance.value()}


class DivideFaceFooter(TrimFooter):
    """Footer: Preview / Show Result / OK / Apply / Cancel."""

    def preview(self, checked: bool) -> None:
        TrimCheck(self.dialog, "Preview").set_checked(checked)


class DivideFaceProjection(_TrimPart):
    """The **Projection Direction** collapsible group."""

    def __init__(self, dialog: "DivideFaceDialog") -> None:
        super().__init__(dialog)
        self.fold = TrimFold(dialog, "Projection Direction")

    def expanded(self) -> bool:
        try:
            self._value_line()
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if self.expanded():
            return
        header = self.find("Projection Direction", index=0, contains=True)
        self.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.7)

    def _value_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        known = {_label_key(name) for name in DIVIDE_FACE_PROJECTIONS}
        hits = [item for item in source if _label_key(item.text) in known]
        if not hits:
            raise LookupError("Projection Direction value not found")
        return sorted(hits, key=lambda item: (item.y, item.x))[0]

    def mode(self) -> str | None:
        known = {_label_key(name): name for name in DIVIDE_FACE_PROJECTIONS}
        try:
            return known.get(_label_key(self._value_line().text))
        except LookupError:
            return None

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), DIVIDE_FACE_PROJECTIONS)
        if canonical is None:
            raise ValueError("unknown projection: %r" % name)
        self.expand()
        current = self._value_line()
        if self.mode() == canonical:
            return canonical
        self.window.focus()
        self.op.click(current.x + 70, current.y + current.height // 2)
        self.op.wait(0.7)
        index = DIVIDE_FACE_PROJECTIONS.index(canonical)
        self.op.chord("home")
        for _ in range(index):
            self.op.chord("down")
            self.op.wait(0.12)
        self.op.chord("enter")
        self.op.wait(0.9)
        return canonical


class DivideFaceDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Help and Close."""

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
        known = {_label_key(name) for name in DIVIDE_FACE_GEAR_ITEMS}
        known.update({"divideface(less)", "divideface(more)",
                      "savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 18 <= item.y <= window.rect.y + 340
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Divide Face Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)


class DivideFaceDialog:
    """The whole NX Divide Face dialog and its group objects."""

    TITLE = DIVIDE_FACE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.faces = TrimSelection(self, "Select Face")
        self.tool_option = TrimChoice(
            self, "Tool Option", DIVIDE_FACE_TOOL_OPTIONS)
        self.object = TrimSelection(self, "Select Object")
        self.start = DivideFacePointRow(self, "Specify Start Point")
        self.end = DivideFacePointRow(self, "Specify End Point")
        self.offset_curve = TrimSelection(self, "Select Curve")
        self.offset = TrimValue(self, "Offset")
        self.location = TrimSelection(self, "Specify Location")
        self.reverse_direction = TrimCheck(self, "Reverse Direction")
        self.projection = DivideFaceProjection(self)
        self.settings = DivideFaceSettings(self)
        self.footer = DivideFaceFooter(self)
        self.dialog_options = DivideFaceDialogOptions(self)
        self.hud = DivideFaceHud(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "DivideFaceDialog":
        """Return the open Divide Face dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Divide Face")
            deadline = time.time() + max(timeout, 5.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Divide Face dialog did not appear")
        existing.focus()
        op.wait(0.5)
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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        hits = []
        for item in source:
            key = _label_key(item.text)
            if (wanted in key) if contains else (key == wanted):
                hits.append(item)
        hits.sort(key=lambda item: (item.y, item.x))
        if len(hits) <= index:
            raise LookupError("dialog %r: %r not found" % (self.TITLE, needle))
        return hits[index]

    def set_tool_option(self, name: str) -> str:
        canonical = _canonical(str(name), DIVIDE_FACE_TOOL_OPTIONS)
        if canonical is None:
            raise ValueError("unknown Divide Face tool: %r" % name)
        if self.tool_option.mode() != canonical:
            self.tool_option.set_mode(canonical)
            self.op.wait(0.9)
        return canonical

    def set_projection(self, name: str) -> str:
        return self.projection.set_mode(name)

    def select_face_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.faces.select_at(x, y, settle=settle)

    def select_object_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.object.select_at(x, y, settle=settle)

    def alert_text(self) -> str:
        for item in windows():
            if item.process == "ugraf.exe" and item.title.strip() == "Alert Dialog":
                return " ".join(l.text for l in self.op.ocr(window=item))
        return ""

    def dismiss_alert(self) -> None:
        for item in list(windows()):
            if item.process == "ugraf.exe" and item.title.strip() == "Alert Dialog":
                item.focus()
                self.op.click(item.rect.x + item.rect.width - 16,
                              item.rect.y + 16)
                self.op.wait(0.6)

    def close(self) -> None:
        """Cancel the dialog if it is open."""
        if not self.exists():
            return
        self.refresh()
        try:
            self.footer.cancel()
        except Exception:
            self.window.focus()
            self.op.chord("escape")
            self.op.wait(0.6)
