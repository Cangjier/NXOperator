"""Objects for the NX 2606 **Curve Analysis** dialog.

The module wraps the Analysis tab -> Curve Shape group -> **Curve Analysis**
command (Ctrl+Space search of the same name).  After the command is invoked a
curve or edge is picked in the viewport; the docked *Curve Analysis* dialog
then opens on the right edge of the screen::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    ca = op.open_curve_analysis(curve=(660, 520))
    ca.display.show_comb.enable()
    ca.projection.set_mode("Vector")
    ca.projection.vector.choose("ZC")
    ca.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Dialog layout (NX 2606, 1832x1026, 339 px wide docked window):

* **Curve** - the ``Select Curve or Edge (n)`` selection row.  The viewport
  Curve Rule HUD (``Tangent Curves`` / ``Single Curve`` / ...) appears while
  that row is active and offers ``Single Curve``, ``Connected Curves``,
  ``Tangent Curves``, ``Face Edges``, ``Body Edges``, ``Vertex Edges`` and
  ``Vertex Tangent Edges``.  Picking another curve replaces the current
  selection; Shift+click on the selected curve clears it (count 0).
* **Projection** - radios ``None`` / ``Curve Plane`` / ``Vector`` / ``View`` /
  ``WCS``.  ``Vector`` adds the ``Specify Vector`` row (its lightning quick
  list offers ``Inferred Vector``, methods and the world axes ``XC`` /
  ``YC`` / ``ZC`` / ``-XC`` / ``-YC`` / ``-ZC``).  ``Curve Plane`` fits a
  projection plane through non-planar curves; ``View`` and ``WCS`` show a
  picker row for the view / coordinate system.
* **Analysis Display** - ``Show Comb``, ``Suggest Scale Factor``,
  ``Needle Scale``, ``Number of Needles``, ``Interior Samples``,
  ``Max Length`` (enable + value), the ``Label Value`` dropdown
  (Curvature / Radius of Curvature), ``Show Label`` ``Minimum`` /
  ``Maximum``, ``Show Needle Value`` (with its info button), the
  ``Comb Range`` fold (``Apply to All``, ``%Start``, ``%End``),
  ``Peaks`` and ``Inflections``.
* **Points** - fold with ``Create Peak Points`` and
  ``Create Inflection Points``.  Pressing a button stores the analysis as a
  *Curve Analysis* feature under Part Navigator -> Analysis and clears the
  selection.
* **Settings** - fold with ``Needle Direction`` (Inside / Outside),
  ``Calculation Method`` (Curvature / Radius of Curvature) and
  ``Scaling Method`` (Linear / Logarithmic).
* **Footer** - ``OK``, ``Apply`` (keeps the dialog open and re-arms the
  selection), ``Cancel`` (discards edits to the dialog options).
* **Title bar** - gear menu (``Curve Analysis (Less)`` / ``(More)``,
  ``Dialog Options``, ``Show Collapsed Groups``, ``Save Favorite``,
  ``Save Favorite As...``, ``Collapse Dialog`` / ``Expand Dialog``,
  ``Reset``, ``Help``), Help (``?``) and close (``X``).
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimValue,
    TrimDialogOptions,
    _TrimPart,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "CURVE_ANALYSIS_TITLE",
    "CURVE_ANALYSIS_RULES",
    "CURVE_ANALYSIS_PROJECTIONS",
    "CURVE_ANALYSIS_LABEL_VALUES",
    "CURVE_ANALYSIS_NEEDLE_DIRECTIONS",
    "CURVE_ANALYSIS_CALCULATION_METHODS",
    "CURVE_ANALYSIS_SCALING_METHODS",
    "CURVE_ANALYSIS_VECTOR_ITEMS",
    "CURVE_ANALYSIS_GEAR_ITEMS",
    "CurveAnalysisDialog",
    "CurveAnalysisSelection",
    "CurveAnalysisCurveRule",
    "CurveAnalysisProjection",
    "CurveAnalysisVectorRow",
    "CurveAnalysisDisplay",
    "CurveAnalysisCombRange",
    "CurveAnalysisPoints",
    "CurveAnalysisSettings",
    "CurveAnalysisRadio",
    "CurveAnalysisFooter",
    "CurveAnalysisDialogOptions",
]

CURVE_ANALYSIS_TITLE = "Curve Analysis"
CURVE_ANALYSIS_SELECTION = "Select Curve or Edge"

#: The viewport Curve Rule HUD entries, in NX 2606 order.
CURVE_ANALYSIS_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Face Edges",
    "Body Edges",
    "Vertex Edges",
    "Vertex Tangent Edges",
)

#: The Projection radio group.
CURVE_ANALYSIS_PROJECTIONS = ("None", "Curve Plane", "Vector", "View", "WCS")

#: The Label Value dropdown entries.
CURVE_ANALYSIS_LABEL_VALUES = ("Curvature", "Radius of Curvature")

#: The Settings radio groups.
CURVE_ANALYSIS_NEEDLE_DIRECTIONS = ("Inside", "Outside")
CURVE_ANALYSIS_CALCULATION_METHODS = ("Curvature", "Radius of Curvature")
CURVE_ANALYSIS_SCALING_METHODS = ("Linear", "Logarithmic")

#: The texts of the vector quick list (the world axes); the strip also holds
#: icon-only methods and an Inferred Vector tooltip item.
CURVE_ANALYSIS_VECTOR_AXES = ("XC", "YC", "ZC", "-XC", "-YC", "-ZC")
CURVE_ANALYSIS_VECTOR_ITEMS = ("Inferred Vector",) + CURVE_ANALYSIS_VECTOR_AXES

#: The items of the title-bar gear menu, in NX 2606 order.
CURVE_ANALYSIS_GEAR_ITEMS = (
    "Curve Analysis (Less)",
    "Curve Analysis (More)",
    "Dialog Options",
    "Show Collapsed Groups",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Expand Dialog",
    "Reset",
    "Help",
    "Help (F1)",
)


def _window() -> Window | None:
    return next((w for w in windows()
                 if getattr(w, "process", "") == "ugraf.exe"
                 and w.title.strip() == CURVE_ANALYSIS_TITLE), None)


def _axis(text: str) -> str | None:
    """Canonical world-axis name preserving the leading minus sign."""
    compact = "".join(str(text).split()).upper().replace("\u2212", "-")
    for name in CURVE_ANALYSIS_VECTOR_AXES:
        if name.upper() == compact:
            return name
    return None


class CurveAnalysisSelection(_TrimPart):
    """The ``Select Curve or Edge (n)`` row."""

    def __init__(self, dialog: "CurveAnalysisDialog") -> None:
        super().__init__(dialog)
        self.label = CURVE_ANALYSIS_SELECTION
        self.prefix = "SelectCurveorEdge"

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        text = self.row().text
        compact = "".join(ch for ch in text if not ch.isspace())
        start = compact.lower().find("select")
        import re
        match = re.search(r"\(+(\d+)", compact[start:] if start >= 0 else compact)
        return int(match.group(1)) if match else 0

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def pick(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Pick a curve in the viewport; returns the new selection count."""
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        return self.count()

    #: alias kept for symmetry with other selection rows.
    select_at = pick

    def remove(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Shift+click a picked curve to remove it from the selection."""
        self.activate()
        self.op.modified_click(int(x), int(y), ["shift"])
        self.op.wait(max(settle, 1.0))
        return self.count()

    def clear(self) -> None:
        if self.count() <= 0:
            return
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        elif line.text.strip()[:1] in ("X", "x", "×", "✕", "✖"):
            self.op.click(line.x + 5, self._row_y(line))
        else:
            self.op.click(line.x - 12, self._row_y(line))
        self.op.wait(0.6)


class CurveAnalysisCurveRule(_TrimPart):
    """The viewport Curve Rule HUD shown while the selection row is active."""

    def _hud(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.op.ocr(full_screen=True) if lines is None else list(lines)
        rect = self.window.rect
        matches = [item for item in source
                   if _canonical(item.text, CURVE_ANALYSIS_RULES) is not None
                   and item.x < rect.x - 20 and item.y < rect.y + 420]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def visible(self) -> bool:
        return self._hud() is not None

    def current(self) -> str | None:
        line = self._hud()
        return _canonical(line.text, CURVE_ANALYSIS_RULES) if line else None

    def open_menu(self, *, timeout: float = 3.0) -> TrimMenu:
        line = self._hud()
        if line is None:
            self.dialog.selection.activate()
            deadline = time.time() + timeout
            while time.time() < deadline:
                line = self._hud()
                if line is not None:
                    break
                self.op.wait(0.3)
        if line is None:
            raise LookupError("Curve Rule HUD is not visible")
        point = (int(line.x + line.width - 12),
                 int(line.y + line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in CURVE_ANALYSIS_RULES}
        popup = [item for item in full
                 if _label_key(item.text) in keys
                 and line.x - 80 <= item.x <= line.x + line.width + 200
                 and line.y <= item.y <= line.y + 260]
        if not popup:
            raise LookupError("Curve Rule menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_rule(self, name: str) -> str:
        canonical = _canonical(str(name), CURVE_ANALYSIS_RULES)
        if canonical is None:
            raise ValueError("unknown Curve Rule: %r" % name)
        if self.current() == canonical:
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(0.8)
        return canonical

    set = set_rule
    choose = set_rule


class CurveAnalysisVectorRow(_TrimPart):
    """The ``Specify Vector`` row shown when Projection = Vector."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Vector", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        line = self.row(lines=source)
        candidates = [item for item in source
                      if abs(item.y - line.y) <= 8 and item.x > line.x + 40
                      and _axis(item.text) is not None]
        return sorted(candidates, key=lambda item: item.x)[0] if candidates else None

    def value(self) -> str | None:
        line = self.value_line()
        return _axis(line.text) if line else None

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def open_menu(self) -> TrimMenu:
        line = self.row()
        point = (int(self.window.rect.x + self.window.rect.width - 39),
                 int(line.y + line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if _axis(item.text) is not None
                 and self.window.rect.x + 180 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 60
                 and line.y <= item.y <= line.y + 460]
        if not popup:
            raise LookupError("Vector quick list did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def choose(self, name: str) -> str:
        canonical = _axis(str(name))
        if canonical is None:
            raise ValueError("unknown vector axis: %r" % name)
        menu = self.open_menu()
        # TrimMenu strips a leading minus in its key, so match on the item
        # text explicitly (keeping "-ZC" distinct from "ZC").
        line = next((item for item in menu._lines
                     if str(item.text).strip().upper() == canonical.upper()), None)
        if line is None:
            raise LookupError("vector axis %r not found in quick list" % name)
        self.op.click(*line.center)
        self.op.move(900, 950)
        self.op.wait(0.6)
        menu._open = False
        self.op.wait(0.8)
        return canonical

    set = choose


class CurveAnalysisProjection(_TrimPart):
    """The ``Projection`` radio group."""

    def __init__(self, dialog: "CurveAnalysisDialog") -> None:
        super().__init__(dialog)
        self.vector = CurveAnalysisVectorRow(dialog)

    def _anchor(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Projection", exact=True, lines=lines)

    def _option_line(self, name: str, *,
                     lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        anchor = self._anchor(lines=source)
        y0 = anchor.y + 12
        y1 = anchor.y + 100
        wanted = _label_key(name)
        matches = [item for item in source
                   if y0 <= item.y <= y1
                   and _label_key(item.text) == wanted]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def _merged_line(self, name: str, *,
                     lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        anchor = self._anchor(lines=source)
        key = _label_key(name)
        for item in source:
            if (anchor.y + 12 <= item.y <= anchor.y + 100
                    and key in _label_key(item.text)
                    and _canonical(item.text, CURVE_ANALYSIS_PROJECTIONS) is None):
                return item
        return None

    def mode(self) -> str | None:
        """Best-effort current projection from the selection glyph OCR."""
        lines = self.lines()
        anchor = self._anchor(lines=lines)
        for item in sorted(lines, key=lambda i: (i.y, i.x)):
            if not (anchor.y + 10 <= item.y <= anchor.y + 100):
                continue
            text = item.text.strip()
            if text[:1] in (")", "●", "◉", "•"):
                rest = _label_key(text[1:].strip())
                for option in CURVE_ANALYSIS_PROJECTIONS:
                    if _label_key(option) == rest:
                        return option
        return None

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), CURVE_ANALYSIS_PROJECTIONS)
        if canonical is None:
            raise ValueError("unknown Projection: %r" % name)
        if self.mode() == canonical:
            return canonical
        line = self._option_line(canonical)
        point = line.center if line is not None else None
        if point is None:
            raise LookupError("Projection option %r not found" % name)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(1.0)
        return canonical

    set = set_mode
    choose = set_mode

    def set_vector_axis(self, axis: str) -> str:
        return self.vector.choose(axis)


class CurveAnalysisCombRange(_TrimPart):
    """The ``Comb Range`` fold: Apply to All, %Start, %End."""

    def __init__(self, dialog: "CurveAnalysisDialog") -> None:
        super().__init__(dialog)
        self.apply_to_all = TrimCheck(dialog, "Apply to All")
        self.start_percent = TrimValue(dialog, "%Start")
        self.end_percent = TrimValue(dialog, "%End")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Comb Range", exact=True, lines=lines)

    def expanded(self) -> bool:
        try:
            self.find("Apply to All")
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)

    def toggle(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.8)

    def set_range(self, start: float | int, end: float | int) -> None:
        self.expand()
        self.start_percent.set(start)
        self.end_percent.set(end)


class CurveAnalysisDisplay(_TrimPart):
    """The ``Analysis Display`` group."""

    def __init__(self, dialog: "CurveAnalysisDialog") -> None:
        super().__init__(dialog)
        self.show_comb = TrimCheck(dialog, "Show Comb")
        self.suggest_scale_factor = TrimCheck(dialog, "Suggest Scale Factor")
        self.needle_scale = TrimValue(dialog, "Needle Scale")
        self.number_of_needles = TrimValue(dialog, "Number of Needles")
        self.interior_samples = TrimValue(dialog, "Interior Samples")
        self.max_length = TrimCheck(dialog, "Max Length")
        self.max_length_value = TrimValue(dialog, "Max Length")
        self.label_value = TrimChoice(dialog, "Label Value",
                                      values=CURVE_ANALYSIS_LABEL_VALUES)
        self.show_label_minimum = TrimCheck(dialog, "Minimum")
        self.show_label_maximum = TrimCheck(dialog, "Maximum")
        self.show_needle_value = TrimCheck(dialog, "Show Needle Value")
        self.comb_range = CurveAnalysisCombRange(dialog)
        self.peaks = TrimCheck(dialog, "Peaks")
        self.inflections = TrimCheck(dialog, "Inflections")

    def show_comb_enabled(self) -> bool:
        return self.show_comb.checked()

    def set_max_length(self, value: float | int) -> None:
        """Enable ``Max Length`` and set its value."""
        self.max_length.enable()
        self.max_length_value.set(value)

    def set_label_value(self, name: str) -> str:
        canonical = _canonical(str(name), CURVE_ANALYSIS_LABEL_VALUES)
        if canonical is None:
            raise ValueError("unknown Label Value: %r" % name)
        self.label_value.set_mode(canonical)
        return canonical


class CurveAnalysisPoints(_TrimPart):
    """The ``Points`` fold: Create Peak Points / Create Inflection Points."""

    def _button(self, name: str, *, settle: float = 3.0) -> None:
        line = self.find(name, contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def create_peak_points(self) -> None:
        self._button("Create Peak Points")

    def create_inflection_points(self) -> None:
        self._button("Create Inflection Points")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Points", exact=True, lines=lines)

    def expanded(self) -> bool:
        try:
            self.find("Create Peak Points", contains=True)
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)


class CurveAnalysisRadio(_TrimPart):
    """A radio group below an anchor label.

    ``mode`` is a best-effort read of the OCR selection glyph; ``set_mode``
    clicks the option text (handling an OCR-merged line such as
    ``Curvature Radius of Curvature``).
    """

    def __init__(self, dialog: "CurveAnalysisDialog", anchor: str,
                 options: Sequence[str]) -> None:
        super().__init__(dialog)
        self.anchor = anchor
        self.options = tuple(options)

    def _anchor(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.anchor, exact=True, lines=lines)

    def _line(self, name: str, *,
              lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        anchor = self._anchor(lines=source)
        y0 = anchor.y + 8
        y1 = anchor.y + 110
        wanted = _label_key(name)
        matches = [item for item in source
                   if y0 <= item.y <= y1
                   and _label_key(item.text) == wanted]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def mode(self) -> str | None:
        lines = self.lines()
        anchor = self._anchor(lines=lines)
        for item in sorted(lines, key=lambda i: (i.y, i.x)):
            if not (anchor.y + 6 <= item.y <= anchor.y + 110):
                continue
            text = item.text.strip()
            if text[:1] in (")", "●", "◉", "•"):
                rest = _label_key(text[1:].strip())
                for option in self.options:
                    if _label_key(option) == rest:
                        return option
        return None

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), self.options)
        if canonical is None:
            raise ValueError("unknown %s value: %r" % (self.anchor, name))
        if self.mode() == canonical:
            return canonical
        lines = self.lines()
        line = self._line(canonical, lines=lines)
        point = None
        if line is not None:
            point = line.center
        else:
            anchor = self._anchor(lines=lines)
            key = _label_key(canonical)
            for item in lines:
                if not (anchor.y + 6 <= item.y <= anchor.y + 110):
                    continue
                ks = _label_key(item.text)
                if key in ks:
                    present = [o for o in self.options if _label_key(o) in ks]
                    if len(present) <= 1:
                        point = item.center
                    elif present.index(canonical) == 0:
                        point = (item.x + 25, item.y + item.height // 2)
                    else:
                        point = item.center
                    break
        if point is None:
            raise LookupError("%s option %r not found" % (self.anchor, name))
        self.window.focus()
        self.op.click(int(point[0]), int(point[1]))
        self.op.wait(1.0)
        return canonical

    set = set_mode
    choose = set_mode


class CurveAnalysisSettings(_TrimPart):
    """The ``Settings`` fold with its three radio groups."""

    def __init__(self, dialog: "CurveAnalysisDialog") -> None:
        super().__init__(dialog)
        self.needle_direction = CurveAnalysisRadio(
            dialog, "Needle Direction", CURVE_ANALYSIS_NEEDLE_DIRECTIONS)
        self.calculation_method = CurveAnalysisRadio(
            dialog, "Calculation Method", CURVE_ANALYSIS_CALCULATION_METHODS)
        self.scaling_method = CurveAnalysisRadio(
            dialog, "Scaling Method", CURVE_ANALYSIS_SCALING_METHODS)

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Settings", exact=True, lines=lines)

    def expanded(self) -> bool:
        try:
            self.find("Needle Direction", contains=True)
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)


class CurveAnalysisFooter(TrimFooter):
    """Footer: OK, Apply, Cancel."""


class CurveAnalysisDialogOptions(TrimDialogOptions):
    """Title-bar gear menu (Curve Analysis Less/More etc.) and Help / Close."""

    def __init__(self, dialog: "CurveAnalysisDialog") -> None:
        super().__init__(dialog)

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in CURVE_ANALYSIS_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "expanddialog"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 260
                 and window.rect.y + 20 <= item.y <= window.rect.y + 420
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Curve Analysis Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str | None:
        menu = self.open_menu()
        items = [_menu_key(item) for item in menu.items]
        menu.close()
        for name in ("Curve Analysis (Less)", "Curve Analysis (More)"):
            if _menu_key(name) in items:
                return name.rsplit(" ", 1)[-1].strip("()")
        return None

    def set_style(self, style: str) -> None:
        wanted = ("Curve Analysis (Less)" if str(style).lower().startswith("less")
                  else "Curve Analysis (More)")
        self.open_menu().choose(wanted)
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        try:
            self.open_menu().choose("Expand Dialog")
        except LookupError:
            window = self.dialog.window
            window.focus()
            self.op.double_click(window.rect.x + window.rect.width // 2,
                                 window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()


class CurveAnalysisDialog:
    """The NX 2606 *Curve Analysis* dialog."""

    TITLE = CURVE_ANALYSIS_TITLE

    def __init__(self, op: "NXOperator") -> None:
        self.op = op
        self.window: Window | None = _window()
        self.selection = CurveAnalysisSelection(self)
        self.curve_rule = CurveAnalysisCurveRule(self)
        self.projection = CurveAnalysisProjection(self)
        self.display = CurveAnalysisDisplay(self)
        self.points = CurveAnalysisPoints(self)
        self.settings = CurveAnalysisSettings(self)
        self.footer = CurveAnalysisFooter(self)
        self.dialog_options = CurveAnalysisDialogOptions(self)

    # ------------------------------------------------------------ presence
    def exists(self) -> bool:
        return _window() is not None

    def refresh(self) -> Window:
        win = _window()
        if win is None:
            raise LookupError("Curve Analysis dialog is not open")
        self.window = win
        return win

    def focus(self) -> None:
        self.refresh().focus()

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines()]

    def text(self) -> str:
        return "\n".join(self.texts())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False) -> "OcrLine":
        wanted = _label_key(needle)
        matches = [line for line in self.lines()
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Curve Analysis label %r not found" % needle)
        return matches[index]

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path)

    # ---------------------------------------------------------------- open
    @classmethod
    def open(cls, op: "NXOperator", *, curve: tuple[int, int] | None = None,
             timeout: float = 30.0) -> "CurveAnalysisDialog":
        """Return the open dialog, opening it from Ctrl+Space if needed.

        When ``curve`` (a viewport point on the curve) is given the command
        is invoked through the command search and the curve is picked until
        the dialog appears.
        """
        dialog = cls(op)
        if dialog.exists():
            dialog.refresh()
            return dialog
        op.focus()
        op.wait(0.3)
        op.invoke_search_command("Curve Analysis")
        op.wait(1.2)
        deadline = time.time() + timeout
        attempts = 0
        while time.time() < deadline:
            if dialog.exists():
                dialog.refresh()
                return dialog
            if curve is not None and attempts < 6:
                op.click(int(curve[0]), int(curve[1]))
                op.wait(2.4)
                attempts += 1
                continue
            time.sleep(0.3)
        raise LookupError("Curve Analysis dialog did not open")
