"""Objects for the NX 2606 **Isocline Curve** dialog.

The command creates curves on a face at a constant angle to a reference
direction.  It is available from the command search (Ctrl+Space,
``Isocline Curve``) and is wrapped here as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    curve = op.open_isocline_curve()
    curve.face.select_at(1088, 600)          # choose the curved face
    curve.direction.vector.choose_quick_method("ZC-axis")
    curve.angle_mode.set_mode("Single")
    curve.angle.set(45)
    curve.settings.set_associative(True)
    curve.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Isocline Curve`` (523 px high in the default Single state;
it grows as rows appear).

Observed complete surface in NX 2606:

* **Face** - ``Select Face (n)`` picker backed by :class:`PickComponent`
  (activate, select/deselect/toggle/clear, count, HUD rule).  The HUD offers
  ten rules: Single Face, Tangent Faces, Adjacent Faces, Feature Faces,
  Body Faces, Region Faces, Tangent Region Faces, Boss or Pocket Faces,
  Rib Faces and Slot Faces (``ISOCLINE_FACE_RULES``).  The dialog reports a
  green tick and the picked count; a locked-view prompt appears after a
  pick.  Deselect with Shift+MB1 or clear by clicking empty viewport space.
* **Reference Direction** - ``Specify Vector`` with an icon-only quick
  palette and the standard **Vector** dialog.  The observed Type menu has
  Inferred Vector, Two Points, At Angle to XC, Curve/Axis Vector, On Curve
  Vector, Face/Plane Normal, the six signed axes, View Direction, By
  Coefficients, By Expression and Show Shortcuts.
* **Isocline Angle** - ``Single`` / ``Multiple`` radio choice.
  Single shows ``Angle`` (degrees).  Multiple replaces it with ``Interval``,
  ``Start`` and ``End`` (NX defaults 10 / -90 / 90 degrees); the preview
  regenerates as the range and step change.  The chosen mode is remembered
  by NX across command invocations, so set it explicitly when needed.
* **Settings** - ``Associative`` (on by default), ``Optimize Curve`` (off;
  checking it reveals ``Distance Threshold``, default 0.25), ``Advanced
  Curve Fit`` (off) and ``Join Curves`` (No / General), plus ``Distance
  Tolerance`` (0.010 mm).
  Advanced Curve Fit reveals ``Method`` with three choices:
  ``Degree and Segments`` (Degree default 7, Segments default 1),
  ``Degree and Tolerance`` (Degree only), and ``Auto Fit`` (Minimum Degree
  default 5, Maximum Degree default 7, Maximum Segments default 1).
  A non-numeric Distance Tolerance (for example ``abc``) is rejected inline:
  the status bar reads ``Distance Tolerance: Incorrect entry ('abc')`` and
  OK / Apply become disabled.
* **Footer** - ``Preview`` check box (on), ``Show Result`` button, ``OK``,
  ``Apply`` and ``Cancel``.  ``Apply`` creates the feature in Model History
  and keeps the dialog open; ``OK`` creates it and closes; ``Cancel`` closes
  without creating.  ``Ctrl+Z`` removes the created feature in one step.
* **Title bar** - gear menu with ``Isocline Curve (Less)``,
  ``Isocline Curve (More)``, disabled/available ``Save Favorite``,
  ``Save Favorite As...``, ``Collapse Dialog``, ``Reset`` and ``Help F1``,
  plus the Help and Close icons.  Less hides the Face group's contents;
  Reset restores the default expanded layout/values.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .block import BlockFold
from .cylinder import CylinderCheck, CylinderMenu, CylinderVector, CylinderVectorDialog
from .pick import PickComponent, PickHud, _rule_key
from .trim import (
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimRowButton,
    TrimValue,
    _canonical,
    _first_number,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "ISOCLINE_CURVE_TITLE",
    "ISOCLINE_ANGLE_MODES",
    "ISOCLINE_JOIN_CURVES",
    "ISOCLINE_FIT_METHODS",
    "ISOCLINE_GEAR_ITEMS",
    "ISOCLINE_FACE_RULES",
    "IsoclineCurveDialog",
    "IsoclineCurveMenu",
    "IsoclineFace",
    "IsoclineFaceHud",
    "IsoclineDirection",
    "IsoclineVector",
    "IsoclineVectorDialog",
    "IsoclineAngleMode",
    "IsoclineAngle",
    "IsoclineCurveSettings",
    "IsoclineCurveCheck",
    "IsoclineFooter",
    "IsoclineFavoriteDialog",
    "IsoclineDialogOptions",
]

ISOCLINE_CURVE_TITLE = "Isocline Curve"

#: The radio choices of the Isocline Angle group.
ISOCLINE_ANGLE_MODES = ("Single", "Multiple")

#: Join Curves choices observed on the dialog.
ISOCLINE_JOIN_CURVES = ("No", "General")

#: Advanced Curve Fit -> Method choices.
ISOCLINE_FIT_METHODS = (
    "Degree and Segments",
    "Degree and Tolerance",
    "Auto Fit",
)

#: Viewport selection rules observed in the Face picker HUD of Isocline Curve
#: (NX 2606 order; includes the four surface-feature rules absent from the
#: generic PickHud family).
ISOCLINE_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
    "Boss or Pocket Faces",
    "Rib Faces",
    "Slot Faces",
)

#: The rows of the title-bar gear menu (observed in NX 2606).
ISOCLINE_GEAR_ITEMS = (
    "Isocline Curve (Less)",
    "Isocline Curve (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


class IsoclineCurveMenu(CylinderMenu):
    """A popup menu opened from the Isocline Curve dialog."""


class IsoclineVector(CylinderVector):
    """The ``Specify Vector`` row of Reference Direction."""


class IsoclineVectorDialog(CylinderVectorDialog):
    """The small **Vector** window opened from ``Specify Vector``."""


class IsoclineFaceHud(PickHud):
    """The Isocline Curve face-picker HUD (ten rules).

    The generic :class:`nxoperator.pick.PickHud` knows the seven basic face
    rules.  This picker additionally offers ``Boss or Pocket Faces``,
    ``Rib Faces`` and ``Slot Faces``, so its menu is read and navigated with
    the complete observed list.
    """

    def _rule_line(self, *, lines=None):
        source = self.op.ocr(full_screen=True) if lines is None else list(lines)
        known = {_rule_key(name) for name in ISOCLINE_FACE_RULES}
        rect = self.component.dialog.window.rect
        matches = []
        for item in source:
            if _rule_key(item.text) not in known:
                continue
            if (rect.x - 5 <= item.x <= rect.x + rect.width + 5
                    and rect.y <= item.y <= rect.y + rect.height):
                continue
            matches.append(item)
        if not matches:
            raise LookupError("Isocline Face HUD rule line not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def current(self) -> str | None:
        line = self._rule_line()
        key = _rule_key(line.text)
        return next((name for name in ISOCLINE_FACE_RULES
                     if _rule_key(name) == key), line.text.strip())

    def _family(self, name: str) -> tuple[str, ...]:
        return ISOCLINE_FACE_RULES

    def open_menu(self):
        line = self._rule_line()
        self.op.click(*line.center)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        known = {_rule_key(name) for name in ISOCLINE_FACE_RULES}
        items = [item for item in full
                 if _rule_key(item.text) in known
                 and line.y + 6 <= item.y <= line.y + 340
                 and line.x - 100 <= item.x <= line.x + 360]
        items.sort(key=lambda item: (item.y, item.x))
        return items

    def rules(self) -> list[str]:
        """Rule names of the open menu, canonicalized."""
        lines = self.open_menu()
        known = {_rule_key(name): name for name in ISOCLINE_FACE_RULES}
        return [known.get(_rule_key(item.text), item.text.strip())
                for item in lines]


class IsoclineFace(PickComponent):
    """The ``Select Face (n)`` row of the Face group."""

    def __init__(self, dialog: "IsoclineCurveDialog") -> None:
        super().__init__(dialog.op, "Select Face", window=dialog.window)
        self.dialog = dialog

    def hud(self) -> IsoclineFaceHud:
        return IsoclineFaceHud(self)


class IsoclineDirection:
    """The Reference Direction group: one Specify Vector row."""

    def __init__(self, dialog: "IsoclineCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.vector = IsoclineVector(dialog)

    def exists(self) -> bool:
        return self.vector.exists()


class IsoclineAngleMode:
    """The Single / Multiple radio choice in the Isocline Angle group."""

    def __init__(self, dialog: "IsoclineCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _radio_line(self, name: str) -> "OcrLine":
        wanted = _label_key(name)
        matches = [line for line in self.dialog.read_lines()
                   if _label_key(line.text) == wanted]
        if not matches:
            raise LookupError("Isocline Curve angle mode %r not found" % name)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def mode(self) -> str:
        """Return the visible mode.

        Multiple replaces the single ``Angle`` row with the multi-angle rows
        (the exact labels are documented on :class:`IsoclineAngle`), so the
        presence of those rows distinguishes the two radio states without
        relying on OCR of the radio glyph.
        """
        keys = {_label_key(line.text) for line in self.dialog.read_lines()}
        return "Multiple" if "interval" in keys else "Single"

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), ISOCLINE_ANGLE_MODES)
        if canonical is None:
            raise ValueError("unknown Isocline Curve angle mode: %r" % name)
        if self.mode() != canonical:
            line = self._radio_line(canonical)
            self.dialog.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.8)
            self.dialog.refresh()
        return canonical

    set = set_mode


class IsoclineAngle:
    """The numeric fields of the Isocline Angle group."""

    def __init__(self, dialog: "IsoclineCurveDialog") -> None:
        self.dialog = dialog
        self.angle = TrimValue(dialog, "Angle")
        self.interval = TrimValue(dialog, "Interval")
        self.start = TrimValue(dialog, "Start")
        self.end = TrimValue(dialog, "End")

    def value(self, *, lines: Sequence["OcrLine"] | None = None) -> float | None:
        """Read the single-angle value (None when not shown)."""
        return self.angle.value()

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        self.angle.set(value, settle=settle)

    def values(self) -> dict[str, float | None]:
        def safe(field) -> float | None:
            try:
                return field.value()
            except LookupError:
                return None
        return {
            "angle": safe(self.angle),
            "interval": safe(self.interval),
            "start": safe(self.start),
            "end": safe(self.end),
        }

    def set_interval(self, value: float | int | str,
                     *, settle: float = 0.3) -> None:
        self.interval.set(value, settle=settle)

    def set_start(self, value: float | int | str,
                  *, settle: float = 0.3) -> None:
        self.start.set(value, settle=settle)

    def set_end(self, value: float | int | str,
                *, settle: float = 0.3) -> None:
        self.end.set(value, settle=settle)


class IsoclineCurveCheck(CylinderCheck):
    """A checkbox in the Isocline Curve dialog (teal checkbox style)."""


class IsoclineCurveSettings:
    """The Settings group."""

    def __init__(self, dialog: "IsoclineCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Settings",
            ("Associative", "Optimize Curve", "Advanced Curve Fit",
             "Join Curves", "Distance Tolerance", "Show Result"))
        self.associative = IsoclineCurveCheck(dialog, "Associative")
        self.optimize_curve = IsoclineCurveCheck(dialog, "Optimize Curve")
        self.advanced_curve_fit = IsoclineCurveCheck(dialog, "Advanced Curve Fit")
        self.join_curves = TrimChoice(
            dialog, "Join Curves", ISOCLINE_JOIN_CURVES)
        self.distance_threshold = TrimValue(dialog, "Distance Threshold")
        self.method = TrimChoice(dialog, "Method", ISOCLINE_FIT_METHODS)
        self.degree = TrimValue(dialog, "Degree")
        self.segments = TrimValue(dialog, "Segments")
        self.minimum_degree = TrimValue(dialog, "Minimum Degree")
        self.maximum_degree = TrimValue(dialog, "Maximum Degree")
        self.maximum_segments = TrimValue(dialog, "Maximum Segments")
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def _state(self, check: IsoclineCurveCheck) -> bool | None:
        try:
            return check.checked()
        except LookupError:
            return None

    def associative_checked(self) -> bool | None:
        return self._state(self.associative)

    def set_associative(self, checked: bool) -> None:
        self.fold.expand()
        self.associative.set_checked(checked)

    def optimize_curve_checked(self) -> bool | None:
        return self._state(self.optimize_curve)

    def set_optimize_curve(self, checked: bool) -> None:
        self.fold.expand()
        self.optimize_curve.set_checked(checked)

    def advanced_curve_fit_checked(self) -> bool | None:
        return self._state(self.advanced_curve_fit)

    def set_advanced_curve_fit(self, checked: bool) -> None:
        self.fold.expand()
        self.advanced_curve_fit.set_checked(checked)

    def join_curves_mode(self) -> str | None:
        try:
            return self.join_curves.mode()
        except LookupError:
            return None

    def set_join_curves(self, mode: str) -> str:
        self.fold.expand()
        canonical = _canonical(str(mode), ISOCLINE_JOIN_CURVES)
        if canonical is None:
            raise ValueError("unknown Join Curves value: %r" % mode)
        if self.join_curves_mode() != canonical:
            self.join_curves.set_mode(canonical)
            self.op.wait(0.6)
        return canonical

    def distance_tolerance_value(self) -> float | None:
        try:
            return self.distance_tolerance.value()
        except LookupError:
            return None

    def set_distance_tolerance(self, value: float | int | str) -> None:
        self.fold.expand()
        self.distance_tolerance.set(value)

    def distance_threshold_value(self) -> float | None:
        try:
            return self.distance_threshold.value()
        except LookupError:
            return None

    def set_distance_threshold(self, value: float | int | str) -> None:
        self.fold.expand()
        # Distance Threshold is the Optimize Curve field; NX shows it only
        # when Optimize Curve is checked.
        self.optimize_curve.set_checked(True)
        self.distance_threshold.set(value)

    def method_mode(self) -> str | None:
        try:
            return self.method.mode()
        except LookupError:
            return None

    def set_method(self, mode: str) -> str:
        self.fold.expand()
        self.method.set_mode(mode)
        self.op.wait(0.6)
        return self.method.mode() or mode

    def degree_value(self) -> float | None:
        try:
            return self.degree.value()
        except LookupError:
            return None

    def set_degree(self, value: float | int | str) -> None:
        self.fold.expand()
        self.degree.set(value)

    def segments_value(self) -> float | None:
        try:
            return self.segments.value()
        except LookupError:
            return None

    def set_segments(self, value: float | int | str) -> None:
        self.fold.expand()
        self.segments.set(value)

    def minimum_degree_value(self) -> float | None:
        try:
            return self.minimum_degree.value()
        except LookupError:
            return None

    def set_minimum_degree(self, value: float | int | str) -> None:
        self.fold.expand()
        self.minimum_degree.set(value)

    def maximum_degree_value(self) -> float | None:
        try:
            return self.maximum_degree.value()
        except LookupError:
            return None

    def set_maximum_degree(self, value: float | int | str) -> None:
        self.fold.expand()
        self.maximum_degree.set(value)

    def maximum_segments_value(self) -> float | None:
        try:
            return self.maximum_segments.value()
        except LookupError:
            return None

    def set_maximum_segments(self, value: float | int | str) -> None:
        self.fold.expand()
        self.maximum_segments.set(value)

    def values(self) -> dict[str, object]:
        return {
            "associative": self.associative_checked(),
            "optimize_curve": self.optimize_curve_checked(),
            "advanced_curve_fit": self.advanced_curve_fit_checked(),
            "join_curves": self.join_curves_mode(),
            "distance_threshold": self.distance_threshold_value(),
            "method": self.method_mode(),
            "degree": self.degree_value(),
            "segments": self.segments_value(),
            "minimum_degree": self.minimum_degree_value(),
            "maximum_degree": self.maximum_degree_value(),
            "maximum_segments": self.maximum_segments_value(),
            "distance_tolerance": self.distance_tolerance_value(),
        }


class IsoclineFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""


class IsoclineFavoriteDialog(TrimFavoriteDialog):
    """The Save Favorite As window opened from the gear menu."""


class IsoclineDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and Help / Close."""

    def open_menu(self) -> IsoclineCurveMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in ISOCLINE_GEAR_ITEMS}
        known.update({"savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 330
                 and window.rect.y + 18 <= item.y <= window.rect.y + 320
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Isocline Curve Dialog Options menu did not open")
        return IsoclineCurveMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "associative" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Isocline Curve dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Isocline Curve (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> IsoclineFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(IsoclineFavoriteDialog.TITLE, exact=True,
                                  timeout=3.0)
        return IsoclineFavoriteDialog(self.dialog, win)


class IsoclineCurveDialog:
    """The whole NX Isocline Curve dialog and its group objects."""

    TITLE = ISOCLINE_CURVE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = IsoclineFace(self)
        self.direction = IsoclineDirection(self)
        self.vector = self.direction.vector
        self.angle_mode = IsoclineAngleMode(self)
        self.angle = IsoclineAngle(self)
        self.settings = IsoclineCurveSettings(self)
        self.footer = IsoclineFooter(self)
        self.dialog_options = IsoclineDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0
             ) -> "IsoclineCurveDialog":
        """Return the open Isocline Curve dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for query in ("Isocline Curve", "Isocline"):
                try:
                    op.invoke_search_command(query)
                except Exception:
                    continue
                deadline = time.time() + max(timeout, 5.0)
                while time.time() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.25)
                if existing is not None:
                    break
            if existing is None:
                raise RuntimeError("Isocline Curve dialog did not appear")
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
            raise LookupError("Isocline Curve label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()
