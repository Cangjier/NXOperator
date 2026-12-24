"""Objects for the NX 2606 **Face Curvature Analysis** dialog.

The module wraps the Analysis command (Analysis tab -> Face Curvature Analysis,
command search ``Face Curvature Analysis``) as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    fc = op.open_face_curvature()
    fc.target.select_at(950, 500)
    fc.type.set("Gaussian")
    fc.display.set_mode("Both")
    fc.display.show_zero_contour.set_checked(True)
    fc.display.range.set(100)
    fc.display.center.set(50)
    fc.settings.resolution.set("Fine")
    fc.footer.apply()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Face Curvature Analysis``.

* **Analysis type** - the top dropdown with nine curvature types:
  ``Gaussian`` / ``Absolute`` / ``Minimum`` / ``Maximum`` / ``Mean`` /
  ``Normal`` / ``Sectional`` / ``U`` / ``V``.
* **Target** - ``Select Face (n)`` row with the viewport selection HUD
  (``hud``): six face rules (Single Face, Tangent Faces, Adjacent Faces,
  Face and Adjacent Faces, Feature Faces, Body Faces) and the ``...``
  **Options** window (Chain Between, Tangent Angle).
* **Normals** - collapsible group with ``Reverse All`` and
  ``Select Target to Reverse``.
* **Normal Curvature** (type ``Normal``) - ``Vector`` / ``Orientation``
  direction, the required ``Specify Vector`` row (clear / ``...`` Vector
  dialog / infer / vector palette with methods and axes) or
  ``Specify Orientation`` (orientation picker icon).
* **Sectional Curvature Plane** (type ``Sectional``) - ``Plane`` /
  ``Orientation`` direction, ``Specify Plane`` or ``Specify Orientation``.
* **Display** - ``Color Plot`` / ``Contours`` / ``Both`` radios,
  ``Show Zero Contour``, ``Number of Contour``, ``Contour Shift %``,
  ``Scaling`` (Linear / Log / Area), ``Range %`` and ``Center %``.
* **Settings** - collapsible group with ``Contour Refinement`` and
  ``Display Resolution`` (Coarse / Standard / Fine / Extra Fine /
  Super Fine / Ultra Fine / User Defined).
* **Footer** - OK, Apply, Cancel.
* **Title bar** - gear menu (Analysis (Less) / (More), Save Favorite,
  Save Favorite As..., Collapse Dialog, Reset, Help (F1)), Help and Close.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .offset_curve import (
    OFFSET_CURVE_AXES,
    OFFSET_CURVE_VECTOR_METHODS,
    OffsetCurveVectorDialog,
    _AXIS_OFFSETS,
    _VECTOR_METHOD_OFFSETS,
)
from .trim import (
    TrimCheck,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimValue,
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
    "FACE_CURVATURE_TYPES",
    "FACE_CURVATURE_FACE_RULES",
    "FACE_CURVATURE_DISPLAY_MODES",
    "FACE_CURVATURE_SCALINGS",
    "FACE_CURVATURE_RESOLUTIONS",
    "FACE_CURVATURE_NORMAL_MODES",
    "FACE_CURVATURE_STYLES",
    "FACE_CURVATURE_GEAR_ITEMS",
    "FaceCurvatureDialog",
    "FaceCurvatureType",
    "FaceCurvatureSelection",
    "FaceCurvatureHud",
    "FaceCurvatureOptionsDialog",
    "FaceCurvatureNormals",
    "FaceCurvatureNormal",
    "FaceCurvatureSectional",
    "FaceCurvatureDirectionRow",
    "FaceCurvatureOrientationRow",
    "FaceCurvatureDisplay",
    "FaceCurvatureScaling",
    "FaceCurvatureSettings",
    "FaceCurvatureResolution",
    "FaceCurvatureResolutionTolerances",
    "FaceCurvatureFooter",
    "FaceCurvatureDialogOptions",
    "FaceCurvatureFavoriteDialog",
]

#: The top analysis-type dropdown, in NX 2606 order.
FACE_CURVATURE_TYPES = (
    "Gaussian",
    "Absolute",
    "Minimum",
    "Maximum",
    "Mean",
    "Normal",
    "Sectional",
    "U",
    "V",
)

#: The viewport face-rule dropdown on the Target row.
FACE_CURVATURE_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Face and Adjacent Faces",
    "Feature Faces",
    "Body Faces",
)

#: The Display radio group.
FACE_CURVATURE_DISPLAY_MODES = ("Color Plot", "Contours", "Both")

#: The Scaling dropdown.
FACE_CURVATURE_SCALINGS = ("Linear", "Log", "Area")

#: The Display Resolution dropdown.
FACE_CURVATURE_RESOLUTIONS = (
    "Coarse",
    "Standard",
    "Fine",
    "Extra Fine",
    "Super Fine",
    "Ultra Fine",
    "User Defined",
)

#: The Normal Curvature direction radios.
FACE_CURVATURE_NORMAL_MODES = ("Vector", "Orientation")

#: The title-bar style radio entries.
FACE_CURVATURE_STYLES = ("Less", "More")

#: The items of the title-bar gear menu, in NX 2606 order.
FACE_CURVATURE_GEAR_ITEMS = (
    "Analysis (Less)",
    "Analysis (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)


class FaceCurvatureMenu(TrimMenu):
    """A popup menu opened from the Face Curvature Analysis dialog."""


class FaceCurvatureFold(TrimFold):
    """A collapsible group with an explicit child label set."""

    def __init__(self, dialog: "FaceCurvatureDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self.children}
        return any(item.y > header.y and item.y <= header.y + 170
                   and _label_key(item.text) in keys
                   for item in lines)


class FaceCurvatureType(_TrimPart):
    """The top curvature-type dropdown (Gaussian / Absolute / ...)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        candidates = [item for item in source
                      if _canonical(item.text, FACE_CURVATURE_TYPES) is not None
                      and item.y < self.window.rect.y + 75]
        if not candidates:
            raise LookupError("Face Curvature type dropdown not found")
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0]

    def value(self) -> str | None:
        return _canonical(self.line().text, FACE_CURVATURE_TYPES)

    def open_menu(self) -> FaceCurvatureMenu:
        line = self.line()
        point = (self.window.rect.x + 120, line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in FACE_CURVATURE_TYPES}
        popup = [item for item in full
                 if self.window.rect.x - 30 <= item.x <=
                 self.window.rect.x + 340
                 and line.y - 5 <= item.y <= line.y + 300
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Face Curvature type menu did not open")
        return FaceCurvatureMenu(self.dialog, line.y, popup, point)

    def set(self, name: str) -> str:
        canonical = _canonical(str(name), FACE_CURVATURE_TYPES)
        if canonical is None:
            raise ValueError("unknown Face Curvature type: %r" % name)
        if self.value() != canonical:
            menu = self.open_menu()
            try:
                menu.choose(canonical)
            except LookupError:
                # Single-letter rows (U / V) are not always read by OCR:
                # click by the measured row pitch below the last known row.
                rows = sorted(menu._lines, key=lambda item: item.y)
                anchor = next((item for item in rows
                               if _canonical(item.text, FACE_CURVATURE_TYPES)),
                              rows[0])
                anchor_name = _canonical(anchor.text, FACE_CURVATURE_TYPES)
                index = FACE_CURVATURE_TYPES.index(canonical) - \
                    FACE_CURVATURE_TYPES.index(anchor_name)
                self.op.click(anchor.x + 60, anchor.y + 8 + index * 17)
                self.op.wait(0.6)
        self.op.wait(0.8)
        return canonical


class FaceCurvatureSelection(_TrimPart):
    """The ``Select Face (n)`` target row."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.label = "Select Face"

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectFace"))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value


class FaceCurvatureOptionsDialog:
    """The HUD ``...`` selection Options window (Chain Between / Tangent Angle)."""

    def __init__(self, hud: "FaceCurvatureHud", window: Window) -> None:
        self.hud = hud
        self.op = hud.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines() if line.text.strip()]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def close(self) -> None:
        if not any(w.process == "ugraf.exe" and w.title.strip() == "Options"
                   for w in windows()):
            return
        try:
            line = self.op.find_ocr_line("Close", window=self.window,
                                         exact=True, timeout=1.5)
            self.op.click(*line.center)
        except LookupError:
            self.op.chord("escape")
        self.op.wait(0.6)

    def chain_between(self) -> bool:
        for line in self.lines():
            if _label_key(line.text) == "chainbetween":
                shot = self.op.screenshot(window=self.window)
                hits = 0
                for y in range(line.y + 2, line.y + line.height - 1):
                    for x in range(self.window.rect.x + 8,
                                   self.window.rect.x + 34):
                        try:
                            r, g, b = shot.pixel(x - shot.rect.x,
                                                 y - shot.rect.y)
                        except Exception:
                            continue
                        if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
                            hits += 1
                return hits >= 2
        raise LookupError("Chain Between row not found")

    def toggle_chain_between(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "chainbetween":
                self.window.focus()
                self.op.click(self.window.rect.x + 17, self._row_y(line))
                self.op.wait(0.5)
                return
        raise LookupError("Chain Between row not found")

    def tangent_angle(self) -> float | None:
        for line in self.lines():
            if "tangentangle" in _label_key(line.text):
                for other in self.lines():
                    if abs(other.y - line.y) <= 6 and other.x > line.x + 100:
                        try:
                            return float(other.text.strip().split()[0])
                        except Exception:
                            return None
        return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = next((item for item in self.lines()
                     if "tangentangle" in _label_key(item.text)), None)
        if line is None:
            raise LookupError("Tangent Angle row not found")
        self.window.focus()
        self.op.double_click(self.window.rect.x + 276, self._row_y(line))
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.3)


class FaceCurvatureHud:
    """The viewport selection HUD shown while the Target row is active."""

    FILTER_KEYS = {_label_key(name) for name in FACE_CURVATURE_FACE_RULES}

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self, *, full_screen: bool = True) -> "OcrLine":
        lines = self.op.ocr(full_screen=full_screen)
        matches = [item for item in lines
                   if _label_key(item.text) in self.FILTER_KEYS]
        if not matches:
            raise LookupError("Face Curvature selection HUD not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def visible(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        line = self.line()
        return _canonical(line.text, FACE_CURVATURE_FACE_RULES) or line.text.strip()

    def open_filter_menu(self) -> FaceCurvatureMenu:
        line = self.line()
        point = (line.x + line.width + 18, line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 360
                 and line.y - 10 <= item.y <= line.y + 260
                 and _label_key(item.text) in self.FILTER_KEYS]
        if not popup:
            raise LookupError("Face Curvature face filter menu did not open")
        return FaceCurvatureMenu(self.dialog, line.y, popup, point)

    def set_filter(self, name: str) -> None:
        match = _canonical(name, FACE_CURVATURE_FACE_RULES)
        if match is None:
            raise ValueError("unknown Face Curvature face rule: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.6)

    def open_options(self) -> FaceCurvatureOptionsDialog:
        """Open the ``...`` selection Options dialog of the HUD."""
        line = self.line()
        self.op.click(line.x + 178, line.y + max(4, line.height // 2))
        self.op.wait(1.0)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return FaceCurvatureOptionsDialog(self, win)


class FaceCurvatureNormals(_TrimPart):
    """The ``Normals`` group: Reverse All and Select Target to Reverse."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.fold = FaceCurvatureFold(dialog, "Normals",
                                      ("Reverse All",
                                       "Select Target to Reverse"))

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def toggle(self) -> None:
        self.fold.toggle()

    def reverse_all(self) -> None:
        line = self.find("Reverse All")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_to_reverse(self, x: int, y: int) -> None:
        line = self.find("Select Target to Reverse", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.5)
        self.op.click(x, y)
        self.op.wait(1.0)


class FaceCurvatureDirectionRow(_TrimPart):
    """A ``Specify Vector`` row (clear / ... / infer / palette)."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.label = "Specify Vector"

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def specified(self) -> bool:
        """True when the green check is shown (a vector has been specified)."""
        line = self.line()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        hits = 0
        x0 = max(self.window.rect.x + 2, line.x - 24)
        x1 = min(self.window.rect.x + self.window.rect.width - 1, line.x + 4)
        y0 = max(self.window.rect.y, line.y)
        y1 = min(self.window.rect.y + self.window.rect.height - 1,
                 line.y + line.height)
        for y in range(y0, y1 + 1, 2):
            for x in range(x0, x1 + 1, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if g > r + 30 and g > b + 20:
                    hits += 1
        return hits >= 3

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def open_vector_menu(self) -> FaceCurvatureMenu:
        line = self.line()
        point = (self.window.rect.x + self.window.rect.width - 27,
                 self._row_y(line))
        self.window.focus()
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
            raise LookupError("Face Curvature vector palette did not open")
        return FaceCurvatureMenu(self.dialog, line.y, popup, point)

    def _palette_point(self, *, offset: int, use_axis_x: bool) -> tuple[int, int]:
        line = self.line()
        x = (self.window.rect.x + 274 if use_axis_x
             else self.window.rect.x + 258)
        return x, self._row_y(line) + offset

    def choose_axis(self, axis: str) -> str:
        key = axis.strip().upper()
        if key not in OFFSET_CURVE_AXES:
            raise ValueError("unknown vector axis: %r" % axis)
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 27,
                      self._row_y(line))
        self.op.wait(0.9)
        self.op.click(*self._palette_point(offset=_AXIS_OFFSETS[key],
                                           use_axis_x=True))
        self.op.wait(1.2)
        return key

    def choose_method(self, method: str) -> str:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in _VECTOR_METHOD_OFFSETS:
            raise ValueError("unknown vector method: %r" % method)
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 27,
                      self._row_y(line))
        self.op.wait(0.9)
        self.op.click(*self._palette_point(offset=_VECTOR_METHOD_OFFSETS[key],
                                           use_axis_x=False))
        self.op.wait(0.8)
        return OFFSET_CURVE_VECTOR_METHODS[key]

    def infer(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 270, self._row_y(line))
        self.op.wait(0.8)

    def clear(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 215, self._row_y(line))
        self.op.wait(0.6)

    def open_vector_dialog(self, *, timeout: float = 3.0):
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 244, self._row_y(line))
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == "Vector"), None)
            if found is not None:
                return OffsetCurveVectorDialog(self.dialog, found)
            time.sleep(0.2)
        raise RuntimeError("Vector dialog did not appear")


class FaceCurvatureOrientationRow(_TrimPart):
    """A ``Specify Orientation`` row with its coordinate-system picker."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.label = "Specify Orientation"

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def activate(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def open_palette(self) -> FaceCurvatureMenu:
        line = self.line()
        point = (self.window.rect.x + self.window.rect.width - 25,
                 line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 120 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 20
                 and line.y - 10 <= item.y <= line.y + 160
                 and abs(item.x - (self.window.rect.x + self.window.rect.width)) < 160]
        if not popup:
            raise LookupError("Orientation picker did not open")
        return FaceCurvatureMenu(self.dialog, line.y, popup, point)


class FaceCurvatureNormal(_TrimPart):
    """The ``Normal Curvature`` group shown for type ``Normal``."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.vector_row = FaceCurvatureDirectionRow(dialog)
        self.orientation_row = FaceCurvatureOrientationRow(dialog)

    def available(self) -> bool:
        try:
            self.find("Normal Curvature", contains=True)
            return True
        except LookupError:
            return False

    def mode(self) -> str | None:
        lines = self.lines()
        has_vector = any("specifyvector" in _label_key(item.text)
                         for item in lines)
        has_orientation = any("specifyorientation" in _label_key(item.text)
                              for item in lines)
        if has_vector and not has_orientation:
            return "Vector"
        if has_orientation and not has_vector:
            return "Orientation"
        return None

    def _radio(self, name: str, *, lines: Sequence["OcrLine"] | None = None,
               occurrence: int = 0) -> "OcrLine":
        lines = self.lines() if lines is None else lines
        candidates = [item for item in lines
                      if _canonical(item.text, FACE_CURVATURE_NORMAL_MODES)
                      == name]
        candidates.sort(key=lambda item: (item.y, item.x))
        if len(candidates) <= occurrence:
            raise LookupError("Normal direction radio %r not found" % name)
        return candidates[occurrence]

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), FACE_CURVATURE_NORMAL_MODES)
        if canonical is None:
            raise ValueError("unknown normal direction mode: %r" % name)
        if self.mode() == canonical:
            return canonical
        line = self._radio(canonical)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)
        return canonical


class FaceCurvatureSectional(_TrimPart):
    """The ``Sectional Curvature Plane`` group shown for type ``Sectional``."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.orientation_row = FaceCurvatureOrientationRow(dialog)

    def available(self) -> bool:
        try:
            self.find("Sectional Curvature Plane", contains=True)
            return True
        except LookupError:
            return False

    def mode(self) -> str | None:
        lines = self.lines()
        has_plane = any("specifyplane" in _label_key(item.text)
                        for item in lines)
        has_orientation = any("specifyorientation" in _label_key(item.text)
                              for item in lines)
        if has_plane and not has_orientation:
            return "Plane"
        if has_orientation and not has_plane:
            return "Orientation"
        return None

    def _radio(self, name: str) -> "OcrLine":
        for line in self.lines():
            if _label_key(line.text) == _label_key(name):
                if line.x > self.window.rect.x + 30:
                    return line
        raise LookupError("Sectional radio %r not found" % name)

    def set_mode(self, name: str) -> str:
        if name not in ("Plane", "Orientation"):
            raise ValueError("unknown sectional plane mode: %r" % name)
        if self.mode() == name:
            return name
        line = self._radio(name)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)
        return name

    def open_plane_palette(self) -> FaceCurvatureMenu:
        line = self.find("Specify Plane", contains=True)
        point = (self.window.rect.x + self.window.rect.width - 25,
                 line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 120 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 20
                 and line.y - 10 <= item.y <= line.y + 160]
        if not popup:
            raise LookupError("Plane picker did not open")
        return FaceCurvatureMenu(self.dialog, line.y, popup, point)


class FaceCurvatureScaling(_TrimPart):
    """The ``Scaling`` dropdown (Linear / Log / Area)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        candidates = [item for item in source
                      if _canonical(item.text, FACE_CURVATURE_SCALINGS) is not None]
        if not candidates:
            raise LookupError("Scaling dropdown not found")
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0]

    def value(self) -> str | None:
        return _canonical(self.line().text, FACE_CURVATURE_SCALINGS)

    def open_menu(self) -> FaceCurvatureMenu:
        line = self.line()
        point = (self.window.rect.x + 200, line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in FACE_CURVATURE_SCALINGS}
        popup = [item for item in full
                 if line.x - 60 <= item.x <= line.x + 200
                 and line.y - 10 <= item.y <= line.y + 120
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Scaling menu did not open")
        return FaceCurvatureMenu(self.dialog, line.y, popup, point)

    def set(self, name: str) -> str:
        canonical = _canonical(str(name), FACE_CURVATURE_SCALINGS)
        if canonical is None:
            raise ValueError("unknown Scaling: %r" % name)
        if self.value() != canonical:
            self.open_menu().choose(canonical)
            self.op.wait(0.7)
        return canonical


class FaceCurvatureDisplay(_TrimPart):
    """The ``Display`` group: radios, zero contour, contours, scaling, range."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.show_zero_contour = TrimCheck(dialog, "Show Zero Contour")
        self.number_of_contour = TrimValue(dialog, "Number of Contour")
        self.contour_shift = TrimValue(dialog, "Contour Shift %")
        self.scaling = FaceCurvatureScaling(dialog)
        self.range = TrimValue(dialog, "Range %")
        self.center = TrimValue(dialog, "Center %")

    def _mode_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else lines
        matches = [item for item in source
                   if "colorplot" in _label_key(item.text)
                   or "contours" in _label_key(item.text)]
        if not matches:
            raise LookupError("Display mode radios not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def _radio_points(self, line: "OcrLine") -> dict[str, tuple[int, int]]:
        y = line.y + max(4, line.height // 2) - 1
        x = self.window.rect.x
        return {"Color Plot": (x + 26, y), "Contours": (x + 117, y),
                "Both": (x + 208, y)}

    def _selected(self, point: tuple[int, int]) -> bool:
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        hits = 0
        for y in range(point[1] - 5, point[1] + 6):
            for x in range(point[0] - 5, point[0] + 6):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
                    hits += 1
        return hits >= 10

    def mode(self) -> str | None:
        points = self._radio_points(self._mode_line())
        for name, point in points.items():
            if self._selected(point):
                return name
        return None

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), FACE_CURVATURE_DISPLAY_MODES)
        if canonical is None:
            raise ValueError("unknown Display mode: %r" % name)
        if self.mode() != canonical:
            point = self._radio_points(self._mode_line())[canonical]
            self.window.focus()
            self.op.click(*point)
            self.op.wait(1.0)
        return canonical


class FaceCurvatureResolution(_TrimPart):
    """The ``Display Resolution`` dropdown."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        candidates = [item for item in source
                      if _canonical(item.text, FACE_CURVATURE_RESOLUTIONS) is not None]
        if not candidates:
            raise LookupError("Display Resolution dropdown not found")
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0]

    def value(self) -> str | None:
        return _canonical(self.line().text, FACE_CURVATURE_RESOLUTIONS)

    def open_menu(self) -> FaceCurvatureMenu:
        line = self.line()
        point = (self.window.rect.x + 200, line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in FACE_CURVATURE_RESOLUTIONS}
        popup = [item for item in full
                 if line.x - 60 <= item.x <= line.x + 220
                 and line.y - 10 <= item.y <= line.y + 200
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Display Resolution menu did not open")
        return FaceCurvatureMenu(self.dialog, line.y, popup, point)

    def set(self, name: str) -> str:
        canonical = _canonical(str(name), FACE_CURVATURE_RESOLUTIONS)
        if canonical is None:
            raise ValueError("unknown Display Resolution: %r" % name)
        if self.value() != canonical:
            self.open_menu().choose(canonical)
            self.op.wait(0.7)
        return canonical


class FaceCurvatureSettings(_TrimPart):
    """The ``Settings`` group: Contour Refinement and Display Resolution."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.fold = FaceCurvatureFold(dialog, "Settings",
                                      ("Contour Refinement",
                                       "Display Resolution"))
        self.contour_refinement = TrimValue(dialog, "Contour Refinement")
        self.resolution = FaceCurvatureResolution(dialog)
        self.resolution_tolerances = FaceCurvatureResolutionTolerances(dialog)

    def available(self) -> bool:
        try:
            self.fold.header()
            return True
        except LookupError:
            return False

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def toggle(self) -> None:
        self.fold.toggle()


class FaceCurvatureResolutionTolerances(_TrimPart):
    """The ``Resolution Tolerances`` group shown for ``User Defined`` resolution."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        super().__init__(dialog)
        self.edge = TrimValue(dialog, "Edge")
        self.face = TrimValue(dialog, "Face")
        self.angle = TrimValue(dialog, "Angle")
        self.width = TrimValue(dialog, "Width")

    def available(self) -> bool:
        return any(_label_key(item.text) == "resolutiontolerances"
                   for item in self.lines())

    def values(self) -> dict[str, float | None]:
        return {"edge": self.edge.value(), "face": self.face.value(),
                "angle": self.angle.value(), "width": self.width.value()}


class FaceCurvatureFooter(TrimFooter):
    """Footer: OK, Apply, Cancel."""

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 60.0
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe"
                       and w.title.strip() == FaceCurvatureDialog.TITLE
                       for w in windows()):
                self.op.wait(0.6)
                return
            time.sleep(0.3)
        raise RuntimeError("Face Curvature Analysis OK did not close the dialog")

    def apply(self) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.8)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 15.0
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe"
                       and w.title.strip() == FaceCurvatureDialog.TITLE
                       for w in windows()):
                self.op.wait(0.6)
                return
            time.sleep(0.3)
        raise RuntimeError("Face Curvature Analysis Cancel did not close the dialog")


class FaceCurvatureFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class FaceCurvatureDialogOptions:
    """Title-bar gear menu and the Help / Close icons."""

    def __init__(self, dialog: "FaceCurvatureDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> FaceCurvatureMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 10, window.rect.y + 10)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in FACE_CURVATURE_GEAR_ITEMS}
        known.update({"savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "analysis(less)", "analysis(more)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 260
                 and window.rect.y + 20 <= item.y <= window.rect.y + 300
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Face Curvature Dialog Options menu did not open")
        return FaceCurvatureMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        try:
            self.dialog.settings.fold.header()
        except LookupError:
            return "Less"
        self.dialog.settings.expand()
        return "More"

    def set_style(self, style: str) -> None:
        match = _canonical(style, FACE_CURVATURE_STYLES)
        if match is None:
            raise ValueError("unknown Face Curvature dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Analysis (%s)" % match)
        except LookupError:
            window = self.dialog.window
            y = window.rect.y + (36 if match == "Less" else 52)
            self.op.click(window.rect.x + 100, y)
            menu._open = False
        self.op.wait(0.9)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> FaceCurvatureFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(FaceCurvatureFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return FaceCurvatureFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> FaceCurvatureFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(FaceCurvatureFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return FaceCurvatureFavoriteDialog(self.dialog, win)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 80

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.7)

    def expand(self) -> None:
        self._rebind()
        if not self.collapsed():
            return
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.double_click(rect.x + rect.width // 2, rect.y + 10)
        self.op.wait(0.9)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.9)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def close_titlebar(self) -> None:
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 18,
                      window.rect.y + 10)
        self.op.wait(0.8)

    def help_titlebar(self) -> None:
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 55,
                      window.rect.y + 10)
        self.op.wait(1.0)

    def close(self) -> None:
        self.close_titlebar()


class FaceCurvatureDialog:
    """The whole NX Face Curvature Analysis dialog and its group objects."""

    TITLE = "Face Curvature Analysis"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = FaceCurvatureType(self)
        self.target = FaceCurvatureSelection(self)
        self.hud = FaceCurvatureHud(self)
        self.normals = FaceCurvatureNormals(self)
        self.normal = FaceCurvatureNormal(self)
        self.sectional = FaceCurvatureSectional(self)
        self.display = FaceCurvatureDisplay(self)
        self.settings = FaceCurvatureSettings(self)
        self.footer = FaceCurvatureFooter(self)
        self.dialog_options = FaceCurvatureDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "FaceCurvatureDialog":
        """Return the open dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Face Curvature Analysis")
            deadline = time.time() + max(timeout, 25.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Face Curvature Analysis dialog did not appear")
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
            raise LookupError("Face Curvature label %r not found" % needle)
        return matches[index]

    def open_dialog_options(self) -> FaceCurvatureMenu:
        return self.dialog_options.open_menu()

    def style(self) -> str:
        return self.dialog_options.style()

    def set_style(self, style: str) -> None:
        self.dialog_options.set_style(style)

    def save_favorite(self) -> FaceCurvatureFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> FaceCurvatureFavoriteDialog:
        return self.dialog_options.save_favorite_as()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def expand_dialog(self) -> None:
        self.dialog_options.expand()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def help_titlebar(self) -> None:
        self.dialog_options.help_titlebar()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    def alert_text(self) -> str | None:
        """Text of the current NX ``Alert Dialog``, or ``None`` when absent."""
        win = next((w for w in windows()
                    if w.process == "ugraf.exe"
                    and w.title.strip() == "Alert Dialog"), None)
        if win is None:
            return None
        return " ".join(line.text.strip() for line in self.op.ocr(window=win)
                        if line.text.strip())

    def dismiss_alert(self) -> bool:
        """Close the NX alerts toast through its X; returns whether one closed."""
        win = next((w for w in windows()
                    if w.process == "ugraf.exe"
                    and w.title.strip() == "Alert Dialog"), None)
        if win is None:
            return False
        self.op.click(win.rect.x + win.rect.width - 18, win.rect.y + 10)
        self.op.wait(0.6)
        return True

    # -------------------------------------------------------------- helpers
    def set_type(self, name: str) -> str:
        return self.type.set(name)

    def select_face(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.target.select_at(x, y, settle=settle)

    def set_display_mode(self, name: str) -> str:
        return self.display.set_mode(name)

    def set_scaling(self, name: str) -> str:
        return self.display.scaling.set(name)

    def set_resolution(self, name: str) -> str:
        self.settings.expand()
        return self.settings.resolution.set(name)

    def set_range(self, value: float | int | str) -> None:
        self.display.range.set(value)

    def set_center(self, value: float | int | str) -> None:
        self.display.center.set(value)

    def show_zero_contour(self, state: bool) -> None:
        if self.display.show_zero_contour.exists():
            self.display.show_zero_contour.set_checked(state)
        elif state:
            raise LookupError("Show Zero Contour is not offered for this type")

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
