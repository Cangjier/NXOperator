"""Objects for the NX 2606 **Surface Finish** (PMI) command dialog.

The command is opened from **PMI > Annotation > Surface Finish** or from the
command search (Ctrl+Space ``Surface Finish``).  The module wraps the 322 px
docked dialog as objects:

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    sf = op.open_surface_finish()
    sf.material_removal.set("Material Removal Required")
    sf.upper_text.set("Ra")                      # Upper Text (a1)
    sf.lower_text.set("1.6")                     # Lower Text (a2)
    sf.lay_symbol.set("Perpendicular")
    sf.machining.set("1.5")
    sf.orientation.expand()
    sf.lock_plane.set_checked(True)
    sf.leader.expand()
    sf.leader_type.set("Plain")
    sf.attributes.expand()
    sf.machining_tolerance.set("1.00")
    sf.machining_tolerance_style.set("Equal Bilateral")
    sf.settings.expand()
    sf.angle.set("0")
    sf.parentheses.set("None")
    sf.place_at(900, 600)                        # Specify Location -> click
    sf.close_button.click()                      # Close

Everything is real UI input (OCR + pointer/keyboard); no NX SDK is imported.

* **Origin** - ``Specify Location`` row and its two title-row buttons
  (``A`` = origin options, ``X`` = clear origin).  Clicking the viewport
  while ``Specify Location`` is active places a symbol; the command stays open
  for more symbols.
* **Orientation** - ``Lock Plane`` check box, ``Alternate Plane`` and
  ``Specify Plane``.
* **Leader** - ``Select Terminating Object``, ``Specify Jog Position``,
  ``Type`` (Plain), ``Apply Style Settings to All``.
* **Associated Objects** - ``Select Object (n)`` picker.
* **Attributes** - ``Material Removal`` (9 ISO symbols), ``Legend``,
  ``Upper Text (a1)``, ``Lower Text (a2)``, ``Production Process (b)``,
  ``Waviness (c)``, ``Lay Symbol (d)``, ``Machining(e)``, ``Cutoff (f1)``,
  ``Secondary Roughness (f2)``, ``Machining Tolerance``.
* **Inherit** - ``Select Surface Finish (n)``.
* **Settings** - Settings row (text settings dialog), ``Angle``,
  ``Parentheses``.
* **Footer** - ``Close`` (the command has no OK/Apply; each placed symbol is
  committed immediately).

On this NX 2606 (ISO 1992 standard version) ``Production Process (b)``,
``Waviness (c)``, ``Cutoff (f1)`` and ``Secondary Roughness (f2)`` are shown
but greyed out; the standard version is a PMI preference
(``Preferences > PMI Preferences > Common > Standard > Surface Finish Standard
Version``).
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimFold,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "SURFACE_FINISH_TITLE",
    "SURFACE_FINISH_GROUPS",
    "SURFACE_FINISH_MATERIAL_REMOVAL",
    "SURFACE_FINISH_LAY_SYMBOLS",
    "SURFACE_FINISH_MACHINING_VALUES",
    "SURFACE_FINISH_TOLERANCE_STYLES",
    "SurfaceFinishFold",
    "SurfaceFinishText",
    "SurfaceFinishNumber",
    "SurfaceFinishChoice",
    "SurfaceFinishLaySymbol",
    "SurfaceFinishToleranceStyle",
    "SurfaceFinishRow",
    "SurfaceFinishDialog",
]

SURFACE_FINISH_TITLE = "Surface Finish"

#: Dialog groups in top-to-bottom order.
SURFACE_FINISH_GROUPS = (
    "Origin",
    "Orientation",
    "Leader",
    "Associated Objects",
    "Attributes",
    "Inherit",
    "Settings",
)

#: ``Material Removal`` symbols (ISO 1302), in dialog order.
SURFACE_FINISH_MATERIAL_REMOVAL = (
    "Open",
    "Open, Modifier",
    "Modifier, All Around",
    "Material Removal Required",
    "Modifier, Material Removal Required",
    "Modifier, Material Removal Required, All Around",
    "Material Removal Prohibited",
    "Modifier, Material Removal Prohibited",
    "Modifier, Material Removal Prohibited, All Around",
)

#: ``Lay Symbol (d)`` values in dialog order (the legend in the manual uses
#: the ISO 1302 drawings: = ⊥ X M C R P).
SURFACE_FINISH_LAY_SYMBOLS = (
    "None",
    "Parallel",
    "Perpendicular",
    "Cross",
    "Multidirectional",
    "Circular",
    "Radial",
    "Particulate",
)

#: ``Machining(e)`` allowance values offered by the dropdown.
SURFACE_FINISH_MACHINING_VALUES = (
    "1.5", "2", "2.5", "3", "3.5", "4", "4.5", "5", "5.5",
    "6", "6.5", "7", "7.5", "8", "8.5",
)

#: ``Machining Tolerance`` display styles.
SURFACE_FINISH_TOLERANCE_STYLES = (
    "None",
    "Equal Bilateral",
    "Bilateral",
    "Unilateral +",
    "Unilateral -",
    "+ Limit 2 Line",
    "- Limit 2 Lines",
    "+ Limit 1 Line",
    "- Limit 1 Line",
)


class SurfaceFinishFold(TrimFold):
    """A Surface Finish dialog group; ``children`` identifies its expanded rows."""

    def __init__(self, dialog: "SurfaceFinishDialog", label: str,
                 children: Sequence[str], occurrence: int = 0) -> None:
        super().__init__(dialog, label, occurrence)
        self.children = tuple(children)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = [_label_key(name) for name in self.children]
        return any(
            item.y > header.y and item.y <= header.y + 180
            and abs(item.x - header.x) < 240
            and any(key in _label_key(item.text) for key in keys)
            for item in lines
        )


class SurfaceFinishText(TrimValue):
    """A free-text field such as ``Upper Text (a1)`` or ``Lower Text (a2)``."""

    def value_text(self) -> str | None:
        lines = self.lines()
        line = self.line(lines=lines)
        value = self._value_line(line, lines=lines)
        return value.text.strip() if value is not None else None

    def set(self, value: str, *, settle: float = 0.35) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        # Tab commits the field; Enter on this dialog acts as the default
        # button and closes the command.
        self.op.click(x, y)
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("tab")
        self.op.wait(settle)

    set_text = set


class SurfaceFinishNumber(TrimValue):
    """A numeric field (Machining Tolerance / Angle) committed with Tab."""

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("tab")
        self.op.wait(settle)


class SurfaceFinishChoice(TrimChoice):
    """A dropdown whose popup must stay open while the OCR reads it.

    ``_TrimPart._open_dropdown`` moves the pointer to (900, 950) before OCR;
    on the Surface Finish dialog that mouse move closes the popup, so the
    combo lists are read in place instead.
    """

    def _open_dropdown(self, label: str, *, occurrence: int = 0,
                       contains: bool = False, y_span: int = 320,
                       x_frac: float = 0.40) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(1.0)
        popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            raise LookupError("Surface Finish menu for %r did not open" % label)
        return TrimMenu(self.dialog, line.y, popup, point)


class SurfaceFinishLaySymbol(SurfaceFinishChoice):
    """``Lay Symbol (d)``: the NX list draws the ISO 1302 glyphs, so the
    OCR text of the menu rows is ``=`` (parallel), ``Perpendicular``, ``X``,
    ``M``, ``C``, ``R`` and ``P`` instead of the English names."""

    GLYPHS = {
        "None": "None",
        "Parallel": "=",
        "Perpendicular": "Perpendicular",
        "Cross": "X",
        "Multidirectional": "M",
        "Circular": "C",
        "Radial": "R",
        "Particulate": "P",
    }

    def __init__(self, dialog: "SurfaceFinishDialog") -> None:
        super().__init__(dialog, "Lay Symbol (d)", SURFACE_FINISH_LAY_SYMBOLS,
                         y_span=380)

    def mode(self) -> str | None:
        raw = self.value()
        if raw is None:
            return None
        for name, glyph in self.GLYPHS.items():
            if _label_key(glyph) == _label_key(raw):
                return name
        return raw

    def set(self, mode: str, *, settle: float = 0.6) -> None:
        canonical = _canonical(str(mode), SURFACE_FINISH_LAY_SYMBOLS)
        if canonical is None:
            raise ValueError("unknown Lay Symbol: %r" % (mode,))
        glyph = self.GLYPHS.get(canonical, canonical)
        try:
            self.open_menu().choose(glyph)
        except LookupError:
            self.open_menu().choose(canonical)
        self.op.wait(settle)

    set_mode = set


class SurfaceFinishToleranceStyle(SurfaceFinishChoice):
    """The ``None`` combo of the ``Machining Tolerance`` row."""

    def __init__(self, dialog: "SurfaceFinishDialog") -> None:
        super().__init__(dialog, "Machining Tolerance",
                         SURFACE_FINISH_TOLERANCE_STYLES)

    def value(self) -> str | None:
        lines = self.lines()
        line = self.label_line(lines=lines)
        row = [item for item in self._same_row(line, lines=lines)
               if item.x > line.x + 120]
        texts = [item.text.strip() for item in row
                 if item.text.strip() and not re.fullmatch(r"[-+]?\d+(\.\d+)?", item.text.strip())]
        if texts:
            return texts[-1]
        return row[-1].text.strip() if row else None

    def set(self, mode: str, *, settle: float = 0.6) -> None:
        """Pick a style; the list items carry example values
        (``1.00±.05 Equal Bilateral``), so match on the name inside the row."""
        canonical = (mode if mode in SURFACE_FINISH_TOLERANCE_STYLES
                     else _canonical(str(mode), SURFACE_FINISH_TOLERANCE_STYLES))
        if canonical is None:
            raise ValueError("unknown Machining Tolerance style: %r" % (mode,))
        menu = self.open_menu()
        items = list(menu.items)

        def compact(text: str) -> str:
            return "".join(ch for ch in text.lower() if ch.isalnum() or ch in "+-")

        target = compact(canonical)
        pick = next((item for item in items if compact(item) == target), None)
        if pick is None:
            pick = next((item for item in items if target in compact(item)), None)
        if pick is None:
            menu.close()
            raise LookupError("Machining Tolerance style %r not found: %s"
                              % (canonical, ", ".join(items)[:300]))
        menu.choose(pick)
        self.op.wait(settle)

    set_mode = set


class SurfaceFinishRow(TrimRowButton):
    """A row button picked by exact label and occurrence (for the duplicated
    ``Settings`` header / row and the ``Close`` footer)."""

    def __init__(self, dialog: "SurfaceFinishDialog", label: str,
                 occurrence: int = 0) -> None:
        super().__init__(dialog, label)
        self.occurrence = occurrence

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, exact=True,
                         lines=lines)


class SurfaceFinishDialog(TrimDialog):
    """The whole NX Surface Finish dialog and its group objects."""

    TITLE = SURFACE_FINISH_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        # Origin
        self.origin = SurfaceFinishFold(self, "Origin", ("Specify Location",))
        self.specify_location = TrimRowButton(self, "Specify Location")
        # Orientation
        self.orientation = SurfaceFinishFold(
            self, "Orientation", ("Lock Plane", "Alternate Plane", "Specify Plane"))
        self.lock_plane = TrimCheck(self, "Lock Plane")
        self.alternate_plane = TrimRowButton(self, "Alternate Plane")
        self.specify_plane = TrimRowButton(self, "Specify Plane")
        # Leader
        self.leader = SurfaceFinishFold(
            self, "Leader", ("Select Terminating Object", "Specify Jog Position", "Type"))
        self.select_terminating_object = TrimRowButton(self, "Select Terminating Object")
        self.specify_jog_position = TrimRowButton(self, "Specify Jog Position")
        self.leader_type = SurfaceFinishChoice(self, "Type", ("Plain",))
        self.apply_style_to_all = TrimCheck(self, "Apply Style Settings to All")
        # Associated Objects
        self.associated_objects = SurfaceFinishFold(
            self, "Associated Objects", ("Select Object",))
        self.select_object = TrimSelection(self, "Select Object", "SelectObject")
        # Attributes
        self.attributes = SurfaceFinishFold(
            self, "Attributes", ("Material Removal", "Upper Text", "Lower Text"))
        self.material_removal = SurfaceFinishChoice(
            self, "Material Removal", SURFACE_FINISH_MATERIAL_REMOVAL, y_span=420)
        self.upper_text = SurfaceFinishText(self, "Upper Text (a1)")
        self.lower_text = SurfaceFinishText(self, "Lower Text (a2)")
        self.production_process = SurfaceFinishText(self, "Production Process (b)")
        self.waviness = SurfaceFinishText(self, "Waviness (c)")
        self.lay_symbol = SurfaceFinishLaySymbol(self)
        self.machining = SurfaceFinishChoice(
            self, "Machining(e)", SURFACE_FINISH_MACHINING_VALUES, y_span=420)
        self.cutoff = SurfaceFinishText(self, "Cutoff (f1)")
        self.secondary_roughness = SurfaceFinishText(self, "Secondary Roughness (f2")
        self.machining_tolerance = SurfaceFinishNumber(self, "Machining Tolerance")
        self.machining_tolerance_style = SurfaceFinishToleranceStyle(self)
        # Inherit
        self.inherit = SurfaceFinishFold(
            self, "Inherit", ("Select Surface Finish",))
        self.select_inherited = TrimSelection(
            self, "Select Surface Finish", "SelectSurfaceFinish")
        # Settings
        self.settings = SurfaceFinishFold(self, "Settings", ("Angle", "Parentheses"))
        self.settings_button = SurfaceFinishRow(self, "Settings", occurrence=1)
        self.angle = SurfaceFinishNumber(self, "Angle")
        self.parentheses = SurfaceFinishChoice(self, "Parentheses")
        # Footer
        self.close_button = SurfaceFinishRow(self, "Close")

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "SurfaceFinishDialog":
        """Return the open Surface Finish dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            try:
                op.invoke_search_command("Surface Finish")
            except Exception:
                pass
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            existing = cls._open_from_ribbon(op)
        if existing is None:
            raise RuntimeError("Surface Finish dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    @staticmethod
    def _open_from_ribbon(op: "NXOperator") -> Window | None:
        """Open the command from the PMI ribbon (fallback for the search)."""
        target = op.focus()
        try:
            tab = next((line for line in op.ocr(full_screen=True)
                        if line.text.strip() == "PMI"
                        and line.center[1] < target.rect.y + 90), None)
            if tab is not None:
                op.click(*tab.center)
                op.wait(1.2)
            # The button label is drawn on two lines ("Surface" / "Finish");
            # click the icon 14 px above the "Finish" line.
            finish = next((line for line in op.ocr(full_screen=True)
                           if line.text.strip() == "Finish"
                           and line.center[1] < target.rect.y + 170
                           and line.center[0] < target.rect.x + 1600), None)
            if finish is not None:
                op.click(int(finish.center[0]), int(finish.center[1] - 14))
                op.wait(2.0)
        except Exception:
            return None
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == "Surface Finish"), None)

    # ------------------------------------------------------------- actions
    def place_at(self, x: int, y: int, *, settle: float = 1.2) -> None:
        """Place a surface finish symbol at viewport point ``(x, y)``.

        ``Specify Location`` stays active after every placement, so this may be
        called repeatedly to create several symbols in one command session.
        """
        self.focus()
        self.origin.expand()
        self.op.click(x, y)
        self.op.wait(settle)

    def select_associated_object(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick the target face/edge for the ``Associated Objects`` list."""
        self.associated_objects.expand()
        return self.select_object.select_at(x, y, settle=settle)

    def set_attributes(self, *, material_removal: str | None = None,
                       upper_text: str | None = None, lower_text: str | None = None,
                       lay_symbol: str | None = None,
                       machining: str | None = None,
                       machining_tolerance: float | int | str | None = None,
                       machining_tolerance_style: str | None = None) -> None:
        """Set the Attributes group fields that are enabled on ISO 1992."""
        self.attributes.expand()
        if material_removal is not None:
            self.material_removal.set(material_removal)
        if upper_text is not None:
            self.upper_text.set(upper_text)
        if lower_text is not None:
            self.lower_text.set(lower_text)
        if lay_symbol is not None:
            self.lay_symbol.set(lay_symbol)
        if machining is not None:
            self.machining.set(machining)
        if machining_tolerance is not None:
            self.machining_tolerance.set(machining_tolerance)
        if machining_tolerance_style is not None:
            self.machining_tolerance_style.set(machining_tolerance_style)

    def values(self) -> dict[str, str | float | None]:
        """Read the current dialog values (for evidence and assertions)."""
        self.attributes.expand()
        return {
            "material_removal": self.material_removal.mode(),
            "upper_text": self.upper_text.value_text(),
            "lower_text": self.lower_text.value_text(),
            "lay_symbol": self.lay_symbol.mode(),
            "machining": self.machining.mode(),
            "machining_tolerance": self.machining_tolerance.value(),
            "machining_tolerance_style": self.machining_tolerance_style.value(),
        }

    def close(self) -> None:
        """Close the command."""
        self.focus()
        self.close_button.click()
        self.op.wait(0.8)


def open_surface_finish(op: "NXOperator", *, timeout: float = 3.0) -> SurfaceFinishDialog:
    """Module-level convenience wrapper for :meth:`SurfaceFinishDialog.open`."""
    return SurfaceFinishDialog.open(op, timeout=timeout)
