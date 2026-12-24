"""Objects for the NX 2606 **Offset 3D Curve** dialog.

The modelling command is reached from the Curve ribbon (or from the command
search ``Offset 3D Curve``; NX 2606 also lists it when searching
``Offset Curve``).  The dialog is wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    oc = op.open_offset_curve()
    oc.curve.hud.choose_rule("Connected Curves")
    oc.curve.select_at(920, 266)          # pick the curve in the viewport
    oc.direction.choose_axis("ZC")        # Reference Direction
    oc.offset.set_distance(5)
    oc.offset.reverse_side()
    oc.settings.expand()
    oc.settings.associative.set_checked(False)
    oc.settings.advanced_curve_fit.set_checked(True)
    oc.settings.join_curves.set_mode("General")
    oc.settings.distance_tolerance.set(0.02)
    oc.footer.ok()                        # create the offset curve

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.

* **Curve** - ``Select Curve (n)`` with the viewport rule HUD: ``Single
  Curve`` / ``Connected Curves`` / ``Tangent Curves`` / ``Feature Curves`` /
  ``Face Edges`` / ``Sheet Edges`` / ``Region Boundary Curves`` / ``Curves in
  Group`` / ``Infer Curves``.  The HUD carries the Curve Rule menu, the
  ``Stop at Intersection`` / ``Chain within Feature`` toggles and a ``...``
  Options window (``Chain Between``, ``Tangent Angle (Degrees)``).
* **Reference Direction** - the required ``Specify Vector`` row.  The
  lightning/dropdown palette offers the inferred vector and the recorded
  vector methods plus the axes; the ``...`` button opens the full **Vector**
  dialog (Type list, Reverse Direction, OK / Cancel).
* **Offset** - ``Distance`` and ``Reverse Side``.
* **Settings** - ``Associative``, ``Advanced Curve Fit`` (``Method``,
  ``Degree``, ``Segments``), ``Join Curves`` and ``Distance Tolerance``.
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Less / More, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help), Help and Close.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _CHECK_MARKS,
    _TrimPart,
    _canonical,
    _count_of,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "OFFSET_CURVE_RULES",
    "OFFSET_CURVE_JOIN_CURVES",
    "OFFSET_CURVE_FIT_METHODS",
    "OFFSET_CURVE_AXES",
    "OFFSET_CURVE_VECTOR_METHODS",
    "OFFSET_CURVE_GEAR_ITEMS",
    "OffsetCurveDialog",
    "OffsetCurveSelection",
    "OffsetCurveHud",
    "OffsetCurveHudOptions",
    "OffsetCurveDirection",
    "OffsetCurveVectorDialog",
    "OffsetCurveOffset",
    "OffsetCurveSettings",
    "OffsetCurveFooter",
    "OffsetCurveFold",
    "OffsetCurveMenu",
    "OffsetCurveDialogOptions",
    "OffsetCurveFavoriteDialog",
]

#: The Curve Rule menu of the selection HUD, top to bottom.
OFFSET_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Sheet Edges",
    "Region Boundary Curves",
    "Curves in Group",
    "Infer Curves",
)

OFFSET_CURVE_JOIN_CURVES = ("No", "Cubic", "General", "Quintic")

OFFSET_CURVE_FIT_METHODS = (
    "Degree and Segments",
    "Degree and Tolerance",
    "Keep Parameterization",
    "Auto Fit",
)

OFFSET_CURVE_AXES = ("XC", "YC", "ZC", "-XC", "-YC", "-ZC")

#: Icon-only vector methods of the ```Specify Vector``` palette.  The icon
#: entries have no OCR text; the axes are chosen by their labels.
OFFSET_CURVE_VECTOR_METHODS = {
    "inferred": "Inferred Vector",
    "two_points": "Two Points",
    "at_angle_to_xc": "At Angle to XC",
    "curve_axis": "Curve/Axis Vector",
    "on_curve": "On Curve Vector",
    "face_normal": "Face/Plane Normal",
}

OFFSET_CURVE_GEAR_ITEMS = (
    "Offset 3D Curve (Less)",
    "Offset 3D Curve (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: Palette row offsets below the ``Specify Vector`` row centre, measured on
#: the NX 2606 1832x1026 layout.
_AXIS_OFFSETS = {"XC": 181, "YC": 212, "ZC": 244,
                 "-XC": 277, "-YC": 309, "-ZC": 338}

_VECTOR_METHOD_OFFSETS = {
    "inferred": 48,
    "two_points": 69,
    "at_angle_to_xc": 90,
    "curve_axis": 117,
    "on_curve": 145,
    "face_normal": 173,
}


class OffsetCurveMenu(TrimMenu):
    """A popup menu opened from the Offset 3D Curve dialog."""


class OffsetCurveFold(TrimFold):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "OffsetCurveDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(
            item.y > header.y and item.y <= header.y + 330
            and any(_label_key(item.text).startswith(key) for key in keys)
            and abs(item.x - header.x) < 200
            for item in lines
        )


class OffsetCurveHudOptions(_TrimPart):
    """The ``...`` Options window of the curve selection HUD."""

    TITLE = "Options"

    def __init__(self, dialog: "OffsetCurveDialog") -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def chain_between_checked(self) -> bool:
        return self._checkbox_checked(self.find("Chain Between", contains=True))

    def toggle_chain_between(self) -> None:
        x, y = self._checkbox_point(self.find("Chain Between", contains=True))
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.4)

    def tangent_angle(self) -> float | None:
        line = self.find("Tangent Angle (Degrees)", contains=True)
        value = self._value_line(line, numeric=True)
        if value is None:
            return None
        text = "".join(ch for ch in value.text
                       if ch.isdigit() or ch in ".-")
        try:
            return float(text)
        except ValueError:
            return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self.find("Tangent Angle (Degrees)", contains=True)
        value_line = self._value_line(line, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 180), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value)

    def close(self) -> None:
        line = self.find("Close")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def __enter__(self) -> "OffsetCurveHudOptions":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()


class OffsetCurveHud:
    """The viewport curve-selection HUD (Curve Rule, toggles, ``...``)."""

    def __init__(self, dialog: "OffsetCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self) -> "OcrLine | None":
        known = {_label_key(name) for name in OFFSET_CURVE_RULES}
        matches = [item for item in self.op.ocr(full_screen=True)
                   if _label_key(item.text) in known]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    def _open_rule_menu(self) -> None:
        line = self._rule_line()
        if line is None:
            raise LookupError("Offset 3D Curve selection HUD is not visible")
        # The rule field is ~148 px wider than its rendered text; the arrow
        # sits at its right edge.
        x = line.x + 148
        y = line.y + line.height // 2
        self.op.click(x, y)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, OFFSET_CURVE_RULES)
        if canonical is None:
            raise ValueError("unknown Offset 3D Curve curve rule: %r" % rule)
        current = self.filter()
        if current is not None and _label_key(current) == _label_key(canonical):
            return canonical
        self._open_rule_menu()
        wanted = _label_key(canonical)
        matches = [item for item in self.op.ocr(full_screen=True)
                   if _label_key(item.text) == wanted
                   and (current is None or item.y > current.y + 8)]
        if not matches:
            raise LookupError("Offset 3D Curve rule %r not found" % rule)
        matches.sort(key=lambda item: (item.y, item.x))
        self.op.click(*matches[0].center)
        self.op.wait(0.7)
        return canonical

    def open_rule_menu(self):
        """Return the open Curve Rule menu (``.choose`` / ``.close``)."""
        self._open_rule_menu()
        line = self._rule_line()
        lines = self.op.ocr(full_screen=True)
        x0 = (line.x if line else 700) - 60
        x1 = (line.x if line else 900) + 260
        y0 = (line.y if line else 222) + 8
        popup = [item for item in lines
                 if x0 <= item.x <= x1 and y0 <= item.y <= y0 + 260]
        if not popup:
            raise LookupError("Offset 3D Curve curve rule menu did not open")
        point = (900, 950)
        return OffsetCurveMenu(self.dialog, line.y if line else 222, popup,
                               point)

    def options(self) -> OffsetCurveHudOptions:
        """Open the HUD ``...`` Options window (Chain Between, Tangent Angle).

        The HUD may or may not show the chain toggle between ``+`` and the
        ``...`` button depending on the chain setting, so the ``...`` button
        is 210-255 px right of the rule text.  Try the candidates until the
        Options window appears.
        """
        for _attempt in range(2):
            line = self._rule_line()
            if line is None:
                # The HUD can hide after a popup; re-activate the selection row.
                try:
                    self.dialog.curve.activate()
                except LookupError:
                    pass
                self.op.wait(0.7)
                line = self._rule_line()
            if line is None:
                continue
            for offset in (240, 210, 225, 255):
                self.op.click(line.x + offset, line.y + line.height // 2)
                try:
                    return OffsetCurveHudOptions(self.dialog)
                except LookupError:
                    self.op.wait(0.5)
        raise LookupError("Offset 3D Curve HUD Options window did not open")

    def toggle_stop_at_intersection(self) -> None:
        """Toggle the HUD chain option (``Stop at Intersection``)."""
        line = self._rule_line()
        if line is None:
            raise LookupError("Offset 3D Curve selection HUD is not visible")
        self.op.click(line.x + 187, line.y + line.height // 2)
        self.op.wait(0.8)

    def toggle_chain_within_feature(self) -> None:
        """Toggle ``Chain within Feature`` from the HUD chain menu."""
        line = self._rule_line()
        if line is None:
            raise LookupError("Offset 3D Curve selection HUD is not visible")
        self.op.click(line.x + 187, line.y + line.height // 2)
        self.op.wait(0.8)
        matches = [item for item in self.op.ocr(full_screen=True)
                   if "Chain within Feature" in item.text]
        if not matches:
            raise LookupError("Chain within Feature menu entry not found")
        self.op.click(*matches[0].center)
        self.op.wait(0.6)


class OffsetCurveSelection(TrimSelection):
    """The ``Select Curve (n)`` row with its HUD."""

    def __init__(self, dialog: "OffsetCurveDialog") -> None:
        super().__init__(dialog, "Select Curve")
        self.hud = OffsetCurveHud(dialog)


class OffsetCurveVectorDialog(_TrimPart):
    """The separate **Vector** dialog opened by the ``...`` button."""

    TITLE = "Vector"

    TYPES = (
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

    def __init__(self, dialog: "OffsetCurveDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def refresh(self) -> None:
        # The parent Offset 3D Curve dialog is hidden while the modal Vector
        # dialog is open, so do not ask the dialog to re-find its own window.
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        # The current type is the top combo, above the Vector Orientation
        # group.
        header = self.find("Vector Orientation", lines=source)
        candidates = [item for item in source
                      if item.y < header.y and item.y >= self.window.rect.y + 20
                      and item.x >= self.window.rect.x + 10]
        candidates.sort(key=lambda item: (item.y, item.x))
        if not candidates:
            raise LookupError("Vector dialog type field not found")
        return candidates[0]

    def type(self) -> str | None:
        try:
            return self._type_line().text.strip()
        except LookupError:
            return None

    def open_type_menu(self) -> list[str]:
        line = self._type_line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        self.op.move(1400, 950)
        self.op.wait(0.3)
        return [item.text.strip() for item in self.op.ocr(full_screen=True)
                if self.window.rect.x - 40 <= item.x <=
                self.window.rect.x + self.window.rect.width + 10
                and item.y > line.y]

    def set_type(self, name: str) -> str:
        canonical = _canonical(name, self.TYPES)
        if canonical is None:
            raise ValueError("unknown Vector type: %r" % name)
        self.open_type_menu()
        matches = [item for item in self.op.ocr(full_screen=True)
                   if _label_key(item.text) == _label_key(canonical)]
        if not matches:
            raise LookupError("Vector type %r not found" % name)
        matches.sort(key=lambda item: (item.y, item.x))
        self.op.click(*matches[0].center)
        self.op.wait(0.6)
        return canonical

    def reverse_direction(self) -> None:
        line = self.find("Reverse Direction")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.5)

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)


class OffsetCurveDirection(_TrimPart):
    """The ``Reference Direction`` group: the ``Specify Vector`` row."""

    def __init__(self, dialog: "OffsetCurveDialog") -> None:
        super().__init__(dialog)

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        # OCR sees the red required start as a leading "X" or "9", so match
        # the label by substring.
        return self.find("Specify Vector", contains=True, lines=lines)

    def specified(self) -> bool:
        """False while the row still reads ``Specify Vector``."""
        text = self.line().text.strip()
        return "specifyvector" not in _label_key(text)

    def open_vector_menu(self) -> OffsetCurveMenu:
        line = self.line()
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 27,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 380 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y - 30 <= item.y <= line.y + 420]
        if not popup:
            raise LookupError("Offset 3D Curve vector palette did not open")
        return OffsetCurveMenu(self.dialog, line.y, popup, point)

    def _palette_point(self, *, offset: int, use_axis_x: bool) -> tuple[int, int]:
        line = self.line()
        x = (self.window.rect.x + 274 if use_axis_x
             else self.window.rect.x + 258)
        return x, self._row_y(line) + offset

    def choose_axis(self, axis: str) -> str:
        """Choose ``XC`` / ``YC`` / ``ZC`` / ``-XC`` / ``-YC`` / ``-ZC``."""
        key = axis.strip().upper()
        if key not in OFFSET_CURVE_AXES:
            raise ValueError("unknown vector axis: %r" % axis)
        line = self.line()
        self.window.focus()
        arrow = (self.window.rect.x + self.window.rect.width - 27,
                 self._row_y(line))
        self.op.click(*arrow)
        self.op.wait(0.9)
        self.op.click(*self._palette_point(offset=_AXIS_OFFSETS[key],
                                           use_axis_x=True))
        self.op.wait(1.2)
        return key

    def choose_method(self, method: str) -> str:
        """Choose an icon-only method (``inferred`` / ``two_points`` ...)."""
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in _VECTOR_METHOD_OFFSETS:
            raise ValueError("unknown vector method: %r" % method)
        line = self.line()
        self.window.focus()
        arrow = (self.window.rect.x + self.window.rect.width - 27,
                 self._row_y(line))
        self.op.click(*arrow)
        self.op.wait(0.9)
        self.op.click(*self._palette_point(offset=_VECTOR_METHOD_OFFSETS[key],
                                           use_axis_x=False))
        self.op.wait(0.8)
        return OFFSET_CURVE_VECTOR_METHODS[key]

    def open_vector_dialog(self, *, timeout: float = 3.0):
        """Open the full **Vector** dialog from the ``...`` row button."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 244, self._row_y(line))
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == OffsetCurveVectorDialog.TITLE),
                         None)
            if found is not None:
                return OffsetCurveVectorDialog(self.dialog, found)
            time.sleep(0.2)
        raise RuntimeError("Vector dialog did not appear")


class OffsetCurveOffset(_TrimPart):
    """The ``Offset`` group: ``Distance`` and ``Reverse Side``."""

    def __init__(self, dialog: "OffsetCurveDialog") -> None:
        super().__init__(dialog)
        self.distance = TrimValue(dialog, "Distance")

    def distance_value(self) -> float | None:
        return self.distance.value()

    def set_distance(self, value: float | int | str) -> None:
        self.distance.set(value)

    def reverse_side(self) -> None:
        line = self.find("Reverse Side")
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      self._row_y(line))
        self.op.wait(0.8)


class OffsetCurveCheck(TrimCheck):
    """A checkbox whose checked state is read from the teal check stroke.

    OCR sometimes folds the check glyph into the label (``☑Associative``) and
    sometimes does not, so the text prefix is not reliable.  The NX 2606
    checkbox draws a saturated teal check stroke inside a light box; an
    unchecked box contains none.
    """

    def line(self, *, lines=None):
        # OCR may prefix the label with the rendered check glyph
        # (``☑Preview`` / ``□Preview``) or the red required marker; match by
        # substring instead of an exact label.  The dialog is also rebuilt
        # while Advanced Curve Fit toggles, so retry an empty OCR read.
        for _attempt in range(10):
            try:
                return self.find(self.label, contains=True,
                                 index=self.occurrence, lines=lines)
            except LookupError:
                if lines is not None:
                    raise
                self.op.wait(0.4)
        return self.find(self.label, contains=True, index=self.occurrence,
                         lines=lines)

    def checked(self) -> bool:
        line = self.line()
        # When OCR folds the glyph into the label the box starts at line.x;
        # otherwise it sits to the left of the label text.  Keep the scan to
        # the box only: the label text itself is blue and would otherwise be
        # counted as a check stroke.
        if any(ch in line.text for ch in _CHECK_MARKS):
            x_lo, x_hi = line.x - 2, line.x + 20
        else:
            x_lo, x_hi = line.x - 26, line.x - 2
        shot = self.op.screenshot(window=self.window)
        rect = shot.rect
        x0 = max(rect.x, x_lo)
        x1 = min(rect.x + rect.width - 1, x_hi)
        y0 = max(rect.y, line.y - 2)
        y1 = min(rect.y + rect.height - 1, line.y + line.height + 4)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b = shot.pixel(x - rect.x, y - rect.y)
                if g > 90 and b > 80 and r < 170 and (g - r > 25 or b - r > 25):
                    hits += 1
        # A checked box carries the saturated teal tick stroke (>=18 px on the
        # recorded layout); a mixed box (light green fill with a teal border)
        # carries only ~5 border pixels and must not read as checked.
        return hits >= 8

    def toggle(self) -> None:
        # Toggling Advanced Curve Fit rebuilds the group (Method / Degree /
        # Segments appear or disappear); give NX time to settle before the
        # next OCR read.
        super().toggle()
        self.op.wait(0.9)


class OffsetCurveSettings(_TrimPart):
    """The ``Settings`` group: Associative, Advanced Curve Fit, Join Curves."""

    def __init__(self, dialog: "OffsetCurveDialog") -> None:
        super().__init__(dialog)
        self.fold = OffsetCurveFold(
            dialog, "Settings",
            ("Associative", "Advanced Curve Fit", "Join Curves",
             "Distance Tolerance"))
        self.associative = OffsetCurveCheck(dialog, "Associative")
        self.advanced_curve_fit = OffsetCurveCheck(dialog, "Advanced Curve Fit")
        self.method = TrimChoice(dialog, "Method",
                                 OFFSET_CURVE_FIT_METHODS)
        self.degree = TrimValue(dialog, "Degree")
        self.segments = TrimValue(dialog, "Segments")
        self.join_curves = TrimChoice(dialog, "Join Curves",
                                      OFFSET_CURVE_JOIN_CURVES)
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict:
        self.expand()
        result: dict = {}
        for key, read in (("associative", lambda: self.associative.checked()),
                          ("advanced_curve_fit",
                           lambda: self.advanced_curve_fit.checked())):
            for _attempt in range(3):
                try:
                    result[key] = read()
                    break
                except LookupError:
                    self.op.wait(0.4)
            else:
                result[key] = False
        result["join_curves"] = self.join_curves.value()
        result["distance_tolerance"] = self.distance_tolerance.value()
        if result.get("advanced_curve_fit"):
            for key, read in (("method", self.method.value),
                              ("degree", self.degree.value),
                              ("segments", self.segments.value)):
                for _attempt in range(5):
                    try:
                        result[key] = read()
                        break
                    except LookupError:
                        self.op.wait(0.4)
                else:
                    result[key] = None
        return result


class OffsetCurveFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        return OffsetCurveCheck(self.dialog, "Preview").checked()

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        x = (line.x + 9 if any(ch in line.text for ch in _CHECK_MARKS)
             else line.x - 10)
        self.window.focus()
        self.op.click(x, line.y + line.height // 2)
        self.op.wait(0.5)

    def _wait_idle(self, timeout: float = 40.0) -> None:
        start = time.time()
        deadline = start + timeout
        seen_busy = False
        self.op.wait(1.0)
        while time.time() < deadline:
            busy = any(w.process == "ugraf.exe"
                       and w.title.strip() == "Work in Progress"
                       for w in windows())
            if busy:
                seen_busy = True
            elif seen_busy or time.time() - start > 8.0:
                break
            self.op.wait(0.4)
        self.op.wait(0.8)

    def _button(self, label: str, *, settle: float = 1.5) -> "OcrLine":
        # An enabled OK renders as "< OK >"; the disabled state renders "OK".
        line = self.find(label, contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return line

    def ok(self) -> None:
        self._button("OK", settle=1.2)
        self._wait_idle()

    def apply(self) -> None:
        self._button("Apply", settle=1.2)
        self._wait_idle()


class OffsetCurveFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window."""

    TITLE = "Save Favorite As"


class OffsetCurveDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Reset / Help / Close icons."""

    def open_menu(self) -> OffsetCurveMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in OFFSET_CURVE_GEAR_ITEMS}
        known.update({"offset3dcurve(less)", "offset3dcurve(more)",
                      "dialogoptions", "savefavorite", "savefavoriteas",
                      "collapsedialog", "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 220
                 and window.rect.y + 20 <= item.y <= window.rect.y + 220
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Offset 3D Curve Dialog Options menu did not open")
        return OffsetCurveMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Offset 3D Curve dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Offset 3D Curve (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def save_favorite_as(self):
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window("Save Favorite As", exact=True, timeout=3.0)
        return OffsetCurveFavoriteDialog(self.dialog, win)

    def help(self) -> None:
        try:
            self.open_menu().choose("Help")
        except LookupError:
            window = self.dialog.window
            self.op.click(window.rect.x + 261, window.rect.y + 12)
        self.op.wait(1.0)

    def close(self) -> None:
        window = self.dialog.window
        self.op.click(window.rect.x + 297, window.rect.y + 12)
        self.op.wait(0.8)


class OffsetCurveDialog:
    """The whole NX **Offset 3D Curve** dialog and its group objects."""

    TITLE = "Offset 3D Curve"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.curve = OffsetCurveSelection(self)
        self.direction = OffsetCurveDirection(self)
        self.offset = OffsetCurveOffset(self)
        self.settings = OffsetCurveSettings(self)
        self.footer = OffsetCurveFooter(self)
        self.dialog_options = OffsetCurveDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "OffsetCurveDialog":
        """Return the open Offset 3D Curve dialog, opening the command if needed."""
        def find():
            return next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)

        existing = find()
        if existing is None:
            op.focus()
            try:
                op.invoke_search_command("Offset 3D Curve")
            except Exception:
                pass
            deadline = time.time() + max(timeout, 6.0)
            while time.time() < deadline:
                existing = find()
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Offset 3D Curve dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe"
                   and w.title.strip() == self.TITLE for w in windows())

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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Offset 3D Curve label %r not found" % needle)
        return matches[index]

    def curve_count(self) -> int:
        return max(0, _count_of(self.curve.row().text, "SelectCurve"))

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
