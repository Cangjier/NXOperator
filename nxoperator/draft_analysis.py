"""Objects for the NX 2606 **Draft Analysis** command.

The command lives on the **Analysis** ribbon page (``Draft Analysis``) and can
also be reached through the Ctrl+Space command search.  Opening it shows the
docked dialog immediately with ``Select Face or Facet Body (0)``; the target is
then picked in the viewport.  The dialog is wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    da = op.open_draft_analysis()
    da.target.select_at(900, 500)          # pick a face / facet body in the viewport
    da.draw_direction.set_type("Vector")
    vector = da.draw_direction.vector.dialog()
    vector.set_type("ZC-axis")
    vector.ok()                            # back in Draft Analysis, vector = ZC
    da.positive.limit_angle.set(5)
    da.positive.couple_limits.set_checked(False)
    da.negative.limit_angle.set(-5)
    da.output.expand()
    da.output.set_output("Both")
    da.settings.expand()
    da.settings.resolution.set("Fine")
    da.footer.apply()                      # overlay stays, dialog stays open
    da.footer.ok()                         # closes the dialog

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

* **Target** - ``Select Face or Facet Body (n)``, picked in the viewport.
* **Normals** - ``Reverse All`` and ``Select Target to Reverse (n)`` (which
  faces are flipped by the analysis).
* **Draw Direction** - ``Vector`` / ``Orientation`` radios; the
  ``Specify Vector`` row (Vector dialog / reverse direction) with the full
  Vector dialog types (Fixed, Inferred Vector, Two Points, At Angle to XC,
  Curve/Axis Vector, On Curve Vector, Face/Plane Normal, XC/YC/ZC-axis,
  -XC/-YC/-ZC-axis, View Direction, By Coefficients, By Expression);
  ``Specify Orientation`` + ``Manipulator``; ``Show Parting Line``.
* **Positive Draft** - ``Limit Angle`` (default 5), ``Couple Limits``,
  ``Show Isocline``, ``Translucency`` Outside / Inside, ``Color`` swatches.
* **Negative Draft** - ``Limit Angle`` (default -5, shown once Couple Limits
  is off), ``Show Isocline``, ``Translucency`` Inside / Outside, ``Color``.
* **Output** - ``Analysis Object`` / ``Isoclines`` / ``Both``,
  ``Create Datum CSYS in Draw Direction`` and
  ``Specify Location for Value Label (n)``.
* **Settings** - ``Display Resolution`` (Coarse, Standard, Fine, Extra Fine,
  Super Fine, Ultra Fine, User Defined).
* **Footer** - OK, Apply, Cancel.
* **Title bar** - gear menu (Draft Analysis (Less)/(More), Hide/Show Collapsed
  Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help),
  collapse, Help and Close.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    _CHECK_MARKS,
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "DRAFT_ANALYSIS_GEAR_ITEMS",
    "DRAFT_ANALYSIS_OUTPUTS",
    "DRAFT_ANALYSIS_RESOLUTIONS",
    "DRAFT_ANALYSIS_SECTIONS",
    "DRAFT_ANALYSIS_VECTOR_TYPES",
    "DraftAnalysisColor",
    "DraftAnalysisColorsDialog",
    "DraftAnalysisDialog",
    "DraftAnalysisDirection",
    "DraftAnalysisFooter",
    "DraftAnalysisGroup",
    "DraftAnalysisNormals",
    "DraftAnalysisOrientation",
    "DraftAnalysisOutput",
    "DraftAnalysisResolution",
    "DraftAnalysisSettings",
    "DraftAnalysisTarget",
    "DraftAnalysisVector",
    "DraftAnalysisVectorDialog",
]

#: The Vector dialog Type dropdown, in NX 2606 order.
DRAFT_ANALYSIS_VECTOR_TYPES = (
    "Fixed",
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

#: Output radios.
DRAFT_ANALYSIS_OUTPUTS = ("Analysis Object", "Isoclines", "Both")

#: Settings > Display Resolution.
DRAFT_ANALYSIS_RESOLUTIONS = (
    "Coarse",
    "Standard",
    "Fine",
    "Extra Fine",
    "Super Fine",
    "Ultra Fine",
    "User Defined",
)

#: Collapsible groups of the dialog, in NX 2606 order.
DRAFT_ANALYSIS_SECTIONS = (
    "Normals",
    "Draw Direction",
    "Positive Draft",
    "Negative Draft",
    "Output",
    "Settings",
)

#: Gear menu items.  Less/More, Hide/Show Collapsed Groups and Help are the
#: variants NX shows at a given moment.
DRAFT_ANALYSIS_GEAR_ITEMS = (
    "Draft Analysis (Less)",
    "Draft Analysis (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_GROUP_CHILDREN = {
    "Normals": ("Reverse All", "Select Target to Reverse"),
    "Draw Direction": ("Show Parting Line", "Specify Vector",
                       "Specify Orientation"),
    "Positive Draft": ("Limit Angle", "Couple Limits", "Show Isocline"),
    "Negative Draft": ("Show Isocline", "Translucency", "Color"),
    "Output": ("Create Datum CSYS in Draw Direction", "Analysis Object",
               "Isoclines", "Both"),
    "Settings": ("Display Resolution",),
}


def _now() -> float:
    return time.time()


class DraftAnalysisGroup(_TrimPart):
    """A collapsible group such as ``Positive Draft`` or ``Settings``."""

    def __init__(self, dialog: "DraftAnalysisDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label
        self._children = tuple(_GROUP_CHILDREN.get(label, ()))

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=0, lines=lines)

    def click(self) -> None:
        line = self.header()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def toggle(self) -> None:
        self.click()

    def expanded(self) -> bool:
        lines = self.lines()
        try:
            header = self.header(lines=lines)
        except LookupError:
            return False
        keys = {_label_key(name) for name in self._children}
        return any(item.y > header.y and item.y <= header.y + 260
                   and abs(item.x - header.x) < 140
                   and _label_key(item.text) in keys
                   for item in lines)

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class DraftAnalysisCheck(TrimCheck):
    """A check box in the Draft Analysis dialog.

    Every check box sits at the same left inset of the docked dialog, so the
    click point is taken from the window edge instead of the OCR label (which
    may include a lock icon or the box itself).
    """

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        return (self.window.rect.x + 24, self._row_y(line))

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        rect = self.window.rect
        x0 = rect.x + 14
        x1 = rect.x + 36
        y0 = max(rect.y, line.y + 1)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
                    hits += 1
        # A checked box is filled teal (6+ sampled hits); an empty box has at
        # most the two anti-aliased rim pixels.
        return hits >= 4


class DraftAnalysisTarget(TrimSelection):
    """``Select Face or Facet Body (n)`` - picked in the viewport."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog, "Select Face or Facet Body",
                         "SelectFaceorFacetBody")

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Click the viewport at ``(x, y)`` to add the face / body target."""
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        count = 0
        for _attempt in range(4):
            count = self.count()
            if count > 0:
                break
            self.op.wait(0.6)
        return count


class DraftAnalysisNormals(_TrimPart):
    """The **Normals** group."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = DraftAnalysisGroup(dialog, "Normals")
        self.reverse_all = TrimRowButton(dialog, "Reverse All")
        self.reverse_targets = TrimSelection(
            dialog, "Select Target to Reverse", "SelectTargettoReverse")

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()


class DraftAnalysisVectorDialog(_TrimPart):
    """The small **Vector** window opened from ``Specify Vector``."""

    TITLE = "Vector"

    def __init__(self, dialog: "DraftAnalysisDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def type_row(self) -> "OcrLine":
        excluded = {"vector", "vectororientation", "reversedirection",
                    "objectstodefinevector", "ok", "cancel"}
        fallback = None
        for attempt in range(6):
            lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
            for line in lines:
                if line.y <= self.window.rect.y + 20 or not line.text.strip():
                    continue
                if _label_key(line.text) in excluded:
                    continue
                if _label_key(line.text).startswith("selectobject"):
                    continue
                if _canonical(line.text, DRAFT_ANALYSIS_VECTOR_TYPES):
                    return line
                if fallback is None:
                    fallback = line
            self.op.wait(0.4)
        if fallback is not None:
            return fallback
        raise LookupError("Vector dialog type row not found")

    def type(self) -> str:
        raw = self.type_row().text.strip()
        canonical = _canonical(raw, DRAFT_ANALYSIS_VECTOR_TYPES)
        if canonical:
            return canonical
        # The combo renders "Fixed" in a way the OCR often reads as
        # "d ted" / "f xed"; it is the only short first type.
        if "fix" in _label_key(raw) or _label_key(raw) in ("dted", "ted", "ixed"):
            return "Fixed"
        return raw

    def set_type(self, name: str) -> None:
        line = self.type_row()
        canonical = _canonical(name, DRAFT_ANALYSIS_VECTOR_TYPES) or name
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        wanted = "".join(canonical.lower().split())
        matches = []
        for item in full:
            if not (self.window.rect.x - 40 <= item.x <=
                    self.window.rect.x + self.window.rect.width + 4):
                continue
            if not (line.y + 8 <= item.y <= line.y + 330):
                continue
            seen = "".join(item.text.lower().split())
            if wanted and wanted in seen:
                matches.append(item)
        if not matches:
            # Leave the popup closed so the dialog is usable again.
            self.window.focus()
            self.op.click(self.window.rect.x + 80, self.window.rect.y + 12)
            self.op.wait(0.5)
            raise LookupError("Vector type %r not found in the Type menu" % name)
        matches.sort(key=lambda item: (item.y, item.x))
        self.op.click(*matches[0].center)
        self.op.move(900, 950)
        self.op.wait(0.7)

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)


class DraftAnalysisVector(_TrimPart):
    """The ``Specify Vector`` row (Vector / reverse direction)."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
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

    def open_dialog(self) -> DraftAnalysisVectorDialog:
        """Click the Vector Dialog icon and return the **Vector** window."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      line.y + max(4, line.height // 2))
        win = self.op.find_window("Vector", exact=True, timeout=8.0)
        self.op.wait(0.8)
        return DraftAnalysisVectorDialog(self.dialog, win)

    def reverse(self) -> None:
        """Click the first icon on the row (Reverse Direction)."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 219,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)


class DraftAnalysisOrientation(_TrimPart):
    """The ``Specify Orientation`` row and its Manipulator button."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Orientation", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def manipulate(self) -> None:
        """Show the orientation manipulator (the small triangle button)."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 20,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)


class DraftAnalysisDirection(_TrimPart):
    """The **Draw Direction** group (Vector / Orientation radios)."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = DraftAnalysisGroup(dialog, "Draw Direction")
        self.vector = DraftAnalysisVector(dialog)
        self.orientation = DraftAnalysisOrientation(dialog)
        self.show_parting_line = DraftAnalysisCheck(dialog, "Show Parting Line")

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def mode(self) -> str | None:
        lines = self.lines()
        keys = {_label_key(item.text) for item in lines}
        if "specifyvector" in keys:
            return "Vector"
        if "specifyorientation" in keys:
            return "Orientation"
        return None

    def set_type(self, name: str) -> None:
        canonical = _canonical(name, ("Vector", "Orientation"))
        if canonical is None:
            raise ValueError("Draw Direction must be Vector or Orientation")
        self.window.focus()
        self.op.click(*self.find(canonical).center)
        self.op.wait(1.0)


class DraftAnalysisOutput(_TrimPart):
    """The **Output** group."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = DraftAnalysisGroup(dialog, "Output")
        self.create_datum_csys = DraftAnalysisCheck(
            dialog, "Create Datum CSYS in Draw Direction")
        self.value_label = TrimSelection(
            dialog, "Specify Location for Value Label",
            "SpecifyLocationforValueLabel")

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def _row(self, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        compact = [item for item in source
                   if "analysisobject" in _label_key(item.text)
                   and "isoclines" in _label_key(item.text)]
        if compact:
            return sorted(compact, key=lambda item: item.y)[0]
        for name in ("Analysis Object", "Isoclines", "Both"):
            try:
                return self.find(name, lines=source)
            except LookupError:
                continue
        raise LookupError("Output radio row not found")

    def set_output(self, name: str) -> None:
        canonical = _canonical(name, DRAFT_ANALYSIS_OUTPUTS)
        if canonical is None:
            raise ValueError("Output must be Analysis Object, Isoclines or Both")
        self.group.expand()
        line = self._row()
        # Radio circles of the combined "Analysis Object Isoclines Both"
        # OCR row, relative to the row's left edge (calibrated on NX 2606).
        offsets = {"Analysis Object": -2, "Isoclines": 113, "Both": 185}
        self.window.focus()
        self.op.click(line.x + offsets[canonical],
                      line.y + max(4, line.height // 2))
        self.op.wait(1.0)

class DraftAnalysisResolution(_TrimPart):
    """The Settings > ``Display Resolution`` combo box."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)

    def _row(self, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Display Resolution", lines=lines)

    def value(self) -> str | None:
        lines = self.lines()
        label = self._row(lines=lines)
        value = self._value_line(label, lines=lines)
        if value is None:
            return None
        return _canonical(value.text, DRAFT_ANALYSIS_RESOLUTIONS) or value.text.strip()

    def set(self, name: str) -> None:
        canonical = _canonical(name, DRAFT_ANALYSIS_RESOLUTIONS)
        if canonical is None:
            raise ValueError("unknown display resolution: %r" % name)
        line = self._row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      line.center[1])
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x + 100 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 6
                 and line.y - 4 <= item.y <= line.y + 210]
        if not popup:
            raise LookupError("Display Resolution menu did not open")
        menu = TrimMenu(self.dialog, line.y, popup,
                        (self.window.rect.x + 80, self.window.rect.y + 10))
        menu.choose(canonical)
        self.op.wait(0.7)


class DraftAnalysisColorsDialog(_TrimPart):
    """The **Colors** palette opened from a color swatch."""

    TITLE = "Colors"

    def __init__(self, dialog: "DraftAnalysisDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)


class DraftAnalysisColor(_TrimPart):
    """A color swatch in Positive Draft / Negative Draft."""

    def __init__(self, dialog: "DraftAnalysisDialog", label: str, *,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def open_dialog(self) -> DraftAnalysisColorsDialog:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      line.center[1])
        win = self.op.find_window("Colors", exact=True, timeout=3.0)
        return DraftAnalysisColorsDialog(self.dialog, win)


class DraftAnalysisSettings(_TrimPart):
    """The **Settings** group."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = DraftAnalysisGroup(dialog, "Settings")
        self.resolution = DraftAnalysisResolution(dialog)

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()


class DraftAnalysisPositive(_TrimPart):
    """The **Positive Draft** group."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = DraftAnalysisGroup(dialog, "Positive Draft")
        self.limit_angle = TrimValue(dialog, "Limit Angle", occurrence=0)
        self.couple_limits = DraftAnalysisCheck(dialog, "Couple Limits")
        self.show_isocline = DraftAnalysisCheck(dialog, "Show Isocline", occurrence=0)
        self.translucency_outside = TrimValue(dialog, "Outside", occurrence=0)
        self.translucency_inside = TrimValue(dialog, "Inside", occurrence=0)
        self.color_outside = DraftAnalysisColor(dialog, "Outside", occurrence=0)
        self.color_inside = DraftAnalysisColor(dialog, "Inside", occurrence=0)

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()


class DraftAnalysisNegative(_TrimPart):
    """The **Negative Draft** group."""

    def __init__(self, dialog: "DraftAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = DraftAnalysisGroup(dialog, "Negative Draft")
        self.limit_angle = TrimValue(dialog, "Limit Angle", occurrence=1)
        self.show_isocline = DraftAnalysisCheck(dialog, "Show Isocline", occurrence=1)
        self.translucency_inside = TrimValue(dialog, "Inside", occurrence=1)
        self.translucency_outside = TrimValue(dialog, "Outside", occurrence=1)
        self.color_inside = DraftAnalysisColor(dialog, "Inside", occurrence=1)
        self.color_outside = DraftAnalysisColor(dialog, "Outside", occurrence=1)

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()


class DraftAnalysisFooter(TrimFooter):
    """Footer; NX can be busy (shaded view update) when a button is pressed."""

    def _press(self, label: str, *, settle: float = 1.5, attempts: int = 3) -> None:
        for _attempt in range(attempts):
            try:
                line = self.find(label)
            except LookupError:
                if label == "Cancel" or not self.dialog.exists():
                    return
                raise
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(settle)
            if label == "Cancel":
                if not self.dialog.exists():
                    return
            elif self.dialog.exists():
                return
            else:
                return
            self.op.wait(0.6)

    def ok(self) -> None:
        self._press("OK", settle=1.8)

    def apply(self) -> None:
        self._press("Apply", settle=2.2, attempts=1)

    def cancel(self) -> None:
        self._press("Cancel", settle=1.2, attempts=3)


class DraftAnalysisDialog:
    """The whole NX Draft Analysis dialog and its group objects."""

    TITLE = "Draft Analysis"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.target = DraftAnalysisTarget(self)
        self.normals = DraftAnalysisNormals(self)
        self.draw_direction = DraftAnalysisDirection(self)
        self.positive = DraftAnalysisPositive(self)
        self.negative = DraftAnalysisNegative(self)
        self.output = DraftAnalysisOutput(self)
        self.settings = DraftAnalysisSettings(self)
        self.footer = DraftAnalysisFooter(self)
        self.dialog_options = TrimDialogOptions(self)

        #: Every collapsible group, in NX 2606 order.
        self.groups = {
            "Normals": DraftAnalysisGroup(self, "Normals"),
            "Draw Direction": DraftAnalysisGroup(self, "Draw Direction"),
            "Positive Draft": DraftAnalysisGroup(self, "Positive Draft"),
            "Negative Draft": DraftAnalysisGroup(self, "Negative Draft"),
            "Output": DraftAnalysisGroup(self, "Output"),
            "Settings": DraftAnalysisGroup(self, "Settings"),
        }

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 25.0) -> "DraftAnalysisDialog":
        """Open the Draft Analysis dialog from the Analysis ribbon page."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            lines = sorted(op.ocr(region=(0, 20, 1200, 60)),
                           key=lambda item: (item.y, item.x))
            tab = next((item for item in lines
                        if _label_key(item.text) == "analysis"), None)
            if tab is not None:
                op.click(*tab.center)
                op.wait(1.0)
            buttons = sorted(op.ocr(region=(0, 60, 1500, 160)),
                             key=lambda item: (item.y, item.x))
            button = next((item for item in buttons
                           if _label_key(item.text) == "draftanalysis"), None)
            if button is None:
                raise RuntimeError("Draft Analysis ribbon button not found")
            op.click(*button.center)
            deadline = _now() + max(timeout, 15.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Draft Analysis dialog did not appear")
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
            raise LookupError("Draft Analysis label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self) -> TrimFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> TrimFavoriteDialog:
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

    # --------------------------------------------------------------- groups
    def show_all_groups(self) -> None:
        """Expand every group so that all controls are reachable."""
        for name in DRAFT_ANALYSIS_SECTIONS:
            self.groups[name].expand()
