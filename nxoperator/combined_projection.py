"""Objects for the NX 2606 **Combined Projection** command.

Combined Projection creates the intersection curve(s) of two extruded curve
chains: each chain is projected along its own direction and the two resulting
surfaces are intersected.  The command is reached from the **Curve** tab ->
**Derived** group -> **More** -> **Combined Projection** (also from the
Ctrl+Space command search, which returns a single ``Combined Projection`` row
under ``Commands``).  Its dialog is a separate 322 px wide top-level window
titled ``Combined Projection`` docked at the right edge::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    cp = op.open_combined_projection()
    cp.curve1.select_at(617, 590)          # inner circle (one curve)
    cp.curve2.select_at(1084, 326)         # outer circle (one curve)
    cp.direction1.mode()                   # "Normal to Curve Plane"
    cp.direction2.set_mode("Along Vector")
    vec = cp.direction2.vector.open_dialog()
    vec.type.set_mode("By Coefficients")
    vec.set_coefficients(0, 1, 0.7)
    vec.ok()
    cp.settings.expand()
    cp.settings.associative.checked()      # True
    cp.footer.ok()

All methods drive the real NX dialog (OCR labels + pointer / keyboard); no NX
SDK is used.

Observed NX 2606 behaviour (1832x1026 desktop, dialog 322 px wide at the right
edge, x=1230):

* **Curve 1 / Curve 2** - two selection rows ``Select Curve (n)`` each with an
  X clear button and a curve icon button that activates the row, plus a
  ``Specify Origin Curve`` row (disabled for a single closed curve).  The
  row icon opens the in-viewport selection HUD: a greyed
  ``Tangent Faces`` selector, the **curve rule** dropdown (rules: Single
  Curve, Connected Curves, Tangent Curves, Feature Curves, Face Edges, Sheet
  Edges, Curves in Group, Infer Curves) and its selection icons.  Each pick
  adds a curve to the active row; the row shows ``Select Curve (n)`` and a red
  cross while empty, a green tick when the chains satisfy validation.
* **Projection Direction 1 / 2** - dropdown ``Projection Direction`` with
  exactly two values, ``Normal to Curve Plane`` and ``Along Vector`` (plus a
  ``Show Shortcuts`` toggle in the menu).  With ``Normal to Curve Plane`` the
  row is ``Reverse Direction``; with ``Along Vector`` it becomes
  ``Specify Vector`` with X clear, a ``...`` Vector-dialog button, a vector
  icon button and a quick-list arrow.  The quick list holds Inferred Vector
  and the six axis shortcuts XC / YC / ZC / -XC / -YC / -ZC (plus icon-only
  derived-vector entries); the Vector dialog exposes 15 types.
* **Settings** - ``Associative`` (check box, default on), ``Input Curves``
  dropdown (Keep / Hide / Delete / Replace; Replace is greyed for feature
  curves), ``Advanced Curve Fit`` check box (default off), then either
  ``Distance Tolerance`` (default 0.010 mm) or, with Advanced Curve Fit on,
  ``Method`` plus its fields.  Methods: Degree and Segments (Degree 7,
  Segments 1), Degree and Tolerance (Degree, Distance Tolerance),
  Keep Parameterization (no extra fields), Auto Fit (Minimum Degree 5,
  Maximum Degree 7, Maximum Segments 1, Distance Tolerance).
* **Show Result** and **OK / Apply / Cancel**.  OK is enabled only when both
  curve rows hold at least one curve.  Apply creates the feature and keeps
  the dialog open; OK creates it and closes the dialog.
* **Validation alerts** observed: ``Projection directions are parallel.``
  (both directions equal), ``Unable to project. Check second projection
  direction.`` (a direction lying in the chain's plane produces a degenerate
  strip), and ``Unable to combine projections. Check that the curves selected for Curve 1 form a single chain.``
  when a row holds several curves that are not connected.  The last two are
  reported in the bottom-right **Alerts** panel and a message box; the
  command stays open so the direction / selection can be corrected.
* **Title bar** - gear menu with ``Combined Projection (Less)/(More)``,
  Dialog Options, Hide Collapsed Groups, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help (F1); help (?) and close (X).
* **Result** - a feature ``Combined Curve Projection`` appears in the Part
  Navigator with a ``CPROJ_C`` curve icon; the resulting 3D curve(s) are
  added to the model while the input sketches stay.
"""

from __future__ import annotations

from typing import Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimDialogOptions,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _now,
)
from .window import Window, windows

__all__ = [
    "COMBINED_PROJECTION_TITLE",
    "COMBINED_PROJECTION_DIRECTIONS",
    "COMBINED_PROJECTION_CURVE_RULES",
    "COMBINED_PROJECTION_INPUT_CURVES",
    "COMBINED_PROJECTION_FIT_METHODS",
    "COMBINED_PROJECTION_GROUPS",
    "COMBINED_PROJECTION_GEAR_ITEMS",
    "COMBINED_PROJECTION_VECTOR_TYPES",
    "COMBINED_PROJECTION_QUICK_VECTORS",
    "CombinedProjectionDialog",
    "CombinedProjectionCurveRow",
    "CombinedProjectionDirection",
    "CombinedProjectionVectorRow",
    "CombinedProjectionVectorDialog",
    "CombinedProjectionVectorType",
    "CombinedProjectionSettings",
    "CombinedProjectionFooter",
    "CombinedProjectionDialogOptions",
    "CombinedProjectionHud",
]

COMBINED_PROJECTION_TITLE = "Combined Projection"
#: ``Projection Direction`` dropdown values, in NX 2606 order.
COMBINED_PROJECTION_DIRECTIONS = ("Normal to Curve Plane", "Along Vector")
#: Curve rules of the in-viewport selection HUD (observed on NX 2606).
COMBINED_PROJECTION_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Sheet Edges",
    "Curves in Group",
    "Infer Curves",
)
#: ``Input Curves`` dropdown values.  Replace is greyed for sketch curves.
COMBINED_PROJECTION_INPUT_CURVES = ("Keep", "Hide", "Delete", "Replace")
#: ``Advanced Curve Fit`` -> ``Method`` dropdown values.
COMBINED_PROJECTION_FIT_METHODS = (
    "Degree and Segments",
    "Degree and Tolerance",
    "Keep Parameterization",
    "Auto Fit",
)
#: Collapsible groups of the dialog, top to bottom.
COMBINED_PROJECTION_GROUPS = (
    "Curve 1", "Curve 2", "Projection Direction 1", "Projection Direction 2",
    "Settings",
)
#: Title-bar gear menu entries.
COMBINED_PROJECTION_GEAR_ITEMS = (
    "Combined Projection (Less)",
    "Combined Projection (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)
#: Vector dialog Type list, in NX 2606 order.
COMBINED_PROJECTION_VECTOR_TYPES = (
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
)
#: Text entries of the quick vector list on the ``Specify Vector`` row.
COMBINED_PROJECTION_QUICK_VECTORS = (
    "Inferred Vector", "XC", "YC", "ZC", "-XC", "-YC", "-ZC",
)

_GEAR_WORDS = ("dialogoptions", "hidecollapsedgroups", "showcollapsedgroups",
               "savefavorite", "savefavoriteas", "savedavoriteas",
               "collapsedialog", "reset", "help", "help(f1)")


def _dialog_window() -> Window | None:
    """The main Combined Projection dialog (not its message boxes)."""
    found = [w for w in windows()
             if w.process == "ugraf.exe"
             and w.title.strip() == COMBINED_PROJECTION_TITLE
             and w.rect.width > 250 and w.rect.height > 300]
    return found[0] if found else None


class CombinedProjectionCurveRow(TrimSelection):
    """One ``Select Curve (n)`` row of Curve 1 / Curve 2."""

    def __init__(self, dialog: "CombinedProjectionDialog", which: int) -> None:
        self.dialog = dialog
        self.which = 1 if int(which) == 1 else 2
        super().__init__(dialog, "Select Curve", "SelectCurve")

    def row(self, *, lines: Sequence | None = None):
        source = self.lines() if lines is None else list(lines)
        matches = sorted(
            (line for line in source
             if _label_key(line.text).startswith("selectcurve")),
            key=lambda item: (item.y, item.x))
        if len(matches) < self.which:
            raise LookupError("Combined Projection Select Curve row %d not found"
                              % self.which)
        return matches[self.which - 1]

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectCurve"))

    def activate(self) -> None:
        """Click the row's curve icon (the row text itself is not a button)."""
        line = self.row()
        x = self.window.rect.x + 299
        y = line.y + 12
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.35)
        self.op.click(x, y)
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value != before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        rect = self.window.rect
        clears = [item for item in lines
                  if item.text.strip() in ("X", "x")
                  and line.y - 4 <= item.y <= line.y + line.height + 8
                  and rect.x + 220 < item.x < rect.x + 320]
        if clears:
            point = clears[0].center
        else:
            point = (rect.x + 260, line.y + 12)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.35)
        self.op.click(*point)
        self.op.wait(0.6)


class CombinedProjectionVectorType(_TrimPart):
    """The ``Type`` dropdown at the top of the Vector dialog."""

    def __init__(self, dialog: "CombinedProjectionVectorDialog") -> None:
        super().__init__(dialog)

    def line(self, *, lines=None):
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in COMBINED_PROJECTION_VECTOR_TYPES}
        keys.add("showshortcuts")
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 80
                   and _label_key(item.text) in keys]
        if not matches:
            raise LookupError("Combined Projection Vector type row not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self) -> str | None:
        raw = self.line().text
        canonical = _canonical(raw, COMBINED_PROJECTION_VECTOR_TYPES)
        return canonical if canonical is not None else raw.strip()

    mode = value

    def open_menu(self) -> TrimMenu:
        line = self.line()
        point = (line.x + line.width + 40,
                 line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        keys = {_label_key(name) for name in COMBINED_PROJECTION_VECTOR_TYPES}
        keys.add("showshortcuts")
        full = self.op.ocr(full_screen=True)
        rows = [item for item in full
                if self.window.rect.x - 40 <= item.x <= self.window.rect.x + 340
                and self.window.rect.y + 20 <= item.y <= self.window.rect.y + 460
                and _label_key(item.text) in keys]
        if not rows:
            raise LookupError("Combined Projection Vector type menu did not open")
        return TrimMenu(self.dialog, self.window.rect.y, rows, point)

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, COMBINED_PROJECTION_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown Vector type: %r" % name)
        if self.value() != canonical:
            self.open_menu().choose(canonical, exact=False)
            self.op.wait(0.5)

    set = set_mode


class CombinedProjectionVectorDialog(_TrimPart):
    """The secondary **Vector** dialog opened from ``Specify Vector``."""

    TITLE = "Vector"

    def __init__(self, dialog: "CombinedProjectionVectorDialog | object",
                 window: Window) -> None:
        super().__init__(dialog)          # dialog carries .op
        self.window = window
        self.type = CombinedProjectionVectorType(self)
        self.object = TrimSelection(self, "Select Object", "SelectObject")
        self.curve = TrimSelection(self, "Select Curve", "SelectCurve")
        self.arc_length = TrimValue(self, "Arc Length")
        self.angle = TrimValue(self, "Angle")
        self.location = TrimChoice(self, "Location")
        self.reverse = TrimRowButton(self, "Reverse Direction")

    def refresh(self) -> None:
        found = next((w for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip() == self.TITLE),
                     None)
        if found is not None:
            self.window = found

    def lines(self):
        self.refresh()
        return self.op.ocr(window=self.window)

    def read_lines(self):
        return self.lines()

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def fields(self) -> list[str]:
        return [line.text.strip() for line in self.lines()
                if line.y > self.window.rect.y + 25 and line.text.strip()]

    def is_type(self, name: str) -> bool:
        return self.type.value() == _canonical(name, COMBINED_PROJECTION_VECTOR_TYPES)

    def set_type(self, name: str) -> None:
        self.type.set_mode(name)
        self.refresh()

    # --------------------------------------------------- coefficients
    def _coefficient_lines(self):
        lines = self.lines()
        keys = {_label_key(item) for item in ("Cartesian", "Spherical",
                                              "Vector Orientation")}
        rows = [item for item in lines if _label_key(item.text) in keys]
        start = next((item for item in rows
                      if _label_key(item.text) == "cartesian"), None)
        end = next((item for item in rows
                    if _label_key(item.text) == "vectororientation"), None)
        if start is None or end is None:
            return []
        return sorted((item for item in lines
                       if start.y < item.y < end.y
                       and _first_number(item.text) is not None),
                      key=lambda item: item.y)

    def coefficients(self) -> list[float]:
        """I / J / K (Cartesian) or the three Spherical coefficients."""
        return [float(_first_number(item.text)) for item in self._coefficient_lines()]

    def _set_field(self, line, value) -> None:
        x, y = int(line.center[0]), int(line.center[1])
        self.op.click(x, y)
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(value))
        self.op.wait(0.2)
        self.op.chord("enter")
        self.op.wait(0.4)

    def set_coefficients(self, *values) -> None:
        """Type *values* into the I/J/K (or Spherical) coefficient fields."""
        lines = self._coefficient_lines()
        if len(lines) < 3 or len(values) < 3:
            raise LookupError("Combined Projection vector coefficient fields "
                              "not found (switch the type to By Coefficients)")
        for line, value in zip(lines[:3], values[:3]):
            self._set_field(line, value)

    def set_cartesian(self, i: float, j: float, k: float) -> None:
        if not self.is_type("By Coefficients"):
            self.set_type("By Coefficients")
        self.set_coefficients(i, j, k)

    def set_spherical(self, *values) -> None:
        if not self.is_type("By Coefficients"):
            self.set_type("By Coefficients")
        sph = next((item for item in self.lines()
                    if _label_key(item.text) == "spherical"), None)
        if sph is None:
            raise LookupError("Spherical mode row not found")
        self.op.click(sph.x - 13, sph.y + 9)
        self.op.wait(0.6)
        lines = self._coefficient_lines()
        if len(lines) < 3 or len(values) < 3:
            raise LookupError("Spherical coefficient fields not found")
        for line, value in zip(lines[:3], values[:3]):
            self._set_field(line, value)

    # ------------------------------------------------------- other types
    def open_point_dialog(self, which: str = "From", *,
                          timeout: float = 6.0) -> Window:
        """Click the ``...`` button of a ``Specify From/To Point`` row."""
        name = "Specify %s Point" % ("From" if which.strip().lower().startswith("f")
                                     else "To")
        line = self.find(name, contains=True)
        row_y = line.y + max(4, line.height // 2)
        self.op.click(self.window.rect.x + 240, row_y)
        deadline = _now() + timeout
        while _now() < deadline:
            self.op.wait(0.3)
            found = next((w for w in windows()
                          if w.process == "ugraf.exe" and w.title.strip() == "Point"),
                         None)
            if found is not None:
                found.focus()
                self.op.wait(0.3)
                return found
        raise RuntimeError("Point dialog did not open from %s" % name)

    def create_expression(self) -> None:
        line = self.find("Create Expression", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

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


class CombinedProjectionVectorRow(_TrimPart):
    """The ``Specify Vector`` row (shown when the direction is Along Vector)."""

    def __init__(self, direction: "CombinedProjectionDirection") -> None:
        super().__init__(direction.dialog)
        self.direction = direction

    def row(self):
        return self.direction._row_with("Specify Vector")

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def _row_y(self) -> int:
        line = self.row()
        return line.y + max(4, line.height // 2)

    def clear(self) -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + 206, self._row_y())
        self.op.wait(0.6)

    def open_dialog(self, *, timeout: float = 15.0) -> CombinedProjectionVectorDialog:
        """Click ``...`` and return the secondary Vector dialog."""
        self.window.focus()
        self.op.click(self.window.rect.x + 232, self._row_y())
        deadline = _now() + max(timeout, 5.0)
        while _now() < deadline:
            self.op.wait(0.4)
            found = next((w for w in windows()
                          if w.process == "ugraf.exe" and w.title.strip() == "Vector"),
                         None)
            if found is not None:
                found.focus()
                self.op.wait(0.3)
                return CombinedProjectionVectorDialog(self.dialog, found)
        raise RuntimeError("Combined Projection Vector dialog did not appear")

    def value(self) -> str | None:
        text = self.row().text.strip().lstrip("√").replace("V ", "", 1)
        rest = text.replace("Specify Vector", "").strip()
        return rest or None

    def quick_vector(self, name: str) -> None:
        """Choose from the quick vector list (Inferred/XC/YC/ZC/-...)."""
        # _canonical strips the leading '-' (it treats hyphens as decoration);
        # the six axis shortcuts are signed, so match them strictly here.
        key = "".join(str(name).split()).lower()
        canonical = next((value for value in COMBINED_PROJECTION_QUICK_VECTORS
                          if "".join(value.split()).lower() == key), None)
        if canonical is None:
            raise ValueError("unknown quick vector: %r" % name)
        rect = self.window.rect
        y = self._row_y()
        self.op.click(rect.x + 298, y)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        wanted = _label_key(canonical)
        rows = [item for item in full
                if rect.x + 180 <= item.x <= rect.x + 480
                and y - 15 <= item.y <= y + 430
                and _label_key(item.text) == wanted]
        if not rows:
            raise LookupError("quick vector %r not found" % name)
        self.op.click(*rows[0].center)
        self.op.wait(0.8)


class CombinedProjectionDirection:
    """One ``Projection Direction n`` group."""

    def __init__(self, dialog: "CombinedProjectionDialog", which: int) -> None:
        self.dialog = dialog
        self.which = 1 if int(which) == 1 else 2
        self.op = dialog.op
        self.window = dialog.window
        self.choice = TrimChoice(dialog, "Projection Direction",
                                 COMBINED_PROJECTION_DIRECTIONS,
                                 occurrence=self.which - 1, y_span=260)
        self.vector = CombinedProjectionVectorRow(self)

    def _row_with(self, name: str):
        lines = self.dialog.lines()
        header = self.dialog.find("Projection Direction %d" % self.which,
                                  lines=lines)
        bottoms = []
        if self.which == 1:
            try:
                bottoms.append(self.dialog.find("Projection Direction 2",
                                                lines=lines).y)
            except LookupError:
                pass
        try:
            bottoms.append(self.dialog.find("Settings", lines=lines).y)
        except LookupError:
            pass
        bottom = min(bottoms) if bottoms else header.y + 220
        rows = [line for line in lines
                if header.y < line.y < bottom
                and _label_key(name) in _label_key(line.text)]
        if not rows:
            raise LookupError("%s row of Projection Direction %d not found"
                              % (name, self.which))
        rows.sort(key=lambda item: (item.y, item.x))
        return rows[0]

    def mode(self) -> str | None:
        return self.choice.mode()

    def set_mode(self, mode: str) -> None:
        self.choice.set_mode(mode)
        self.op.wait(0.8)

    def reverse_direction(self) -> None:
        line = self._row_with("Reverse Direction")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def vector_row(self) -> CombinedProjectionVectorRow:
        return self.vector


class CombinedProjectionCheck(TrimCheck):
    """Check box whose glyph is ~11 px right of the OCR line's left edge."""

    def _checkbox_point(self, line):
        rect = self.window.rect
        x = max(rect.x + 5, min(line.x + 11, rect.x + rect.width - 5))
        return x, self._row_y(line)


class CombinedProjectionSettingsFold(TrimFold):
    """The Settings group (children change with Advanced Curve Fit)."""

    _CHILDREN = ("Associative", "Input Curves", "Advanced Curve Fit",
                 "Method", "Distance Tolerance", "Degree", "Segments")

    def expanded(self) -> bool:
        lines = self.dialog.lines()
        header = self.dialog.find("Settings", lines=lines)
        keys = {_label_key(name) for name in self._CHILDREN}
        return any(header.y < item.y <= header.y + 170
                   and _label_key(item.text) in keys
                   for item in lines)


class CombinedProjectionSettings:
    """Settings group of the Combined Projection dialog."""

    def __init__(self, dialog: "CombinedProjectionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = CombinedProjectionSettingsFold(dialog, "Settings")
        self.associative = CombinedProjectionCheck(dialog, "Associative")
        self.input_curves = TrimChoice(dialog, "Input Curves",
                                       COMBINED_PROJECTION_INPUT_CURVES,
                                       y_span=200)
        self.advanced_fit = CombinedProjectionCheck(dialog, "Advanced Curve Fit")
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")
        self.method = TrimChoice(dialog, "Method",
                                 COMBINED_PROJECTION_FIT_METHODS, y_span=200)
        self.degree = TrimValue(dialog, "Degree")
        self.segments = TrimValue(dialog, "Segments")
        self.minimum_degree = TrimValue(dialog, "Minimum Degree")
        self.maximum_degree = TrimValue(dialog, "Maximum Degree")
        self.maximum_segments = TrimValue(dialog, "Maximum Segments")
        self.show_result_button = TrimRowButton(dialog, "Show Result")

    def expand(self) -> None:
        self.fold.expand()
        self.op.wait(0.4)

    def collapse(self) -> None:
        self.fold.collapse()
        self.op.wait(0.4)

    def expanded(self) -> bool:
        return self.fold.expanded()

    def method_mode(self) -> str | None:
        return self.method.mode()

    def set_method(self, name: str) -> None:
        canonical = _canonical(name, COMBINED_PROJECTION_FIT_METHODS)
        if canonical is None:
            raise ValueError("unknown Advanced Curve Fit method: %r" % name)
        self.method.set_mode(canonical)
        self.op.wait(0.6)

    def fields(self) -> list[str]:
        names = []
        for key in ("associative", "input_curves", "advanced_fit",
                    "distance_tolerance", "method", "degree", "segments",
                    "minimum_degree", "maximum_degree", "maximum_segments"):
            obj = getattr(self, key)
            try:
                if isinstance(obj, TrimChoice):
                    obj.mode()
                elif isinstance(obj, TrimCheck):
                    obj.checked()
                else:
                    obj.value()
                names.append(key)
            except Exception:
                pass
        return names

    def show_result(self) -> None:
        self.show_result_button.click()


class CombinedProjectionFooter(TrimFooter):
    """OK / Apply / Cancel."""


class CombinedProjectionDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and Help / Close."""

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
        popup = []
        for item in full:
            if not (window.rect.x - 90 <= item.x <= window.rect.x + 280
                    and window.rect.y + 15 <= item.y <= window.rect.y + 245):
                continue
            key = _label_key(item.text)
            low = item.text.lower()
            if key in _GEAR_WORDS or "(less)" in low or "(more)" in low \
                    or "ction (" in low:
                popup.append(item)
        if not popup:
            raise LookupError("Combined Projection gear menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)


class CombinedProjectionDialog(TrimDialog):
    """The whole NX 2606 Combined Projection dialog."""

    TITLE = COMBINED_PROJECTION_TITLE

    def __init__(self, op, window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else _dialog_window()
        if self.window is None:
            raise RuntimeError("Combined Projection dialog window not found")
        self.curve1 = CombinedProjectionCurveRow(self, 1)
        self.curve2 = CombinedProjectionCurveRow(self, 2)
        self.direction1 = CombinedProjectionDirection(self, 1)
        self.direction2 = CombinedProjectionDirection(self, 2)
        self.settings = CombinedProjectionSettings(self)
        self.footer = CombinedProjectionFooter(self)
        self.dialog_options = CombinedProjectionDialogOptions(self)
        self.hud = CombinedProjectionHud(self)
        for part in (self.curve1, self.curve2, self.footer):
            part.window = self.window

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def _find(cls) -> Window | None:
        return _dialog_window()

    @classmethod
    def start_command(cls, op) -> None:
        op.focus()
        op.wait(0.3)
        op.invoke_search_command(COMBINED_PROJECTION_TITLE)

    @classmethod
    def open(cls, op, *, timeout: float = 45.0) -> "CombinedProjectionDialog":
        existing = cls._find()
        if existing is None:
            cls.start_command(op)
            deadline = _now() + max(timeout, 10.0)
            while _now() < deadline:
                op.wait(0.8)
                existing = cls._find()
                if existing is not None:
                    break
        if existing is None:
            raise RuntimeError("Combined Projection dialog did not appear")
        existing.focus()
        op.wait(0.6)
        return cls(op, existing)

    def refresh(self):
        found = _dialog_window()
        if found is not None:
            self.window = found
        return self.window

    def exists(self) -> bool:
        return _dialog_window() is not None

    def _refresh_parts(self) -> None:
        for part in (self.curve1, self.curve2, self.footer):
            part.window = self.window

    def curves(self) -> tuple[int, int]:
        self.refresh()
        self._refresh_parts()
        return self.curve1.count(), self.curve2.count()

    def select_curve1(self, x: int, y: int, **kwargs) -> int:
        self.refresh()
        self._refresh_parts()
        return self.curve1.select_at(x, y, **kwargs)

    def select_curve2(self, x: int, y: int, **kwargs) -> int:
        self.refresh()
        self._refresh_parts()
        return self.curve2.select_at(x, y, **kwargs)

    def set_direction(self, which: int, mode: str) -> None:
        target = self.direction1 if int(which) == 1 else self.direction2
        target.set_mode(mode)

    def set_vector(self, which: int, name: str) -> None:
        target = self.direction1 if int(which) == 1 else self.direction2
        target.vector.quick_vector(name)

    def show_result(self) -> None:
        self.settings.show_result()

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()


class CombinedProjectionHud:
    """In-viewport selection HUD (curve rule dropdown and selection icons)."""

    RULES = COMBINED_PROJECTION_CURVE_RULES

    def __init__(self, dialog: "CombinedProjectionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self):
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in self.RULES}
        return [item for item in full
                if 760 < item.x < 1300 and 185 < item.y < 270
                and _label_key(item.text) in keys]

    def visible(self) -> bool:
        return bool(self._lines())

    def rule(self) -> str | None:
        rows = self._lines()
        if not rows:
            return None
        return _canonical(rows[0].text, self.RULES) or rows[0].text.strip()

    def open_menu(self) -> TrimMenu:
        rows = self._lines()
        if not rows:
            raise LookupError("selection HUD not visible")
        line = rows[0]
        point = (line.x + min(40, line.width // 2), line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in self.RULES}
        items = [item for item in full
                 if 760 < item.x < 1300 and 185 < item.y < 500
                 and _label_key(item.text) in keys]
        if len(items) < 2:
            raise LookupError("selection HUD rule menu did not open")
        return TrimMenu(self.dialog, line.y, items, point)

    def set_rule(self, name: str) -> None:
        canonical = _canonical(name, self.RULES)
        if canonical is None:
            raise ValueError("unknown curve rule: %r" % name)
        if self.rule() == canonical:
            return
        self.dialog.window.focus()
        self.open_menu().choose(canonical, exact=False)
        self.op.wait(0.7)
