"""Objects for the NX 2606 sketch **Pattern Curve** command.

NX 2606 opens the sketch Pattern Curve command as a 322 px wide docked dialog at
the top-right of the graphics window.  The dialog groups are:

* **Curve to Pattern** - ``Select Curve (n)`` with the viewport curve-rule HUD
  (Single Curve / Connected Curves / Tangent Curves / Curves in Group).
* **Pattern Definition** - the ``Layout`` dropdown with **Linear**,
  **Circular** and **General** (plus ``Show Shortcuts`` in the same menu) and
  the layout-specific groups that follow it.
* **Linear** - ``Direction 1`` / ``Direction 2`` (``Select Linear Object (n)``,
  ``Reverse Direction``, ``Spacing`` and its Count / Pitch Distance / Span
  Distance fields).
* **Circular** - ``Rotation Point`` (``Specify Point`` + Reverse Direction) and
  ``Angular Direction`` (Spacing, Count, Pitch Angle / Span Angle).
* **General** - ``From`` (Location = Point, ``Specify Point``) and ``To``
  (``Specify Point (n)`` + ``Select CSYS (n)``), plus ``Orientation`` >
  ``Lock Orientation``.
* common options - ``Create Pitch Expressions``, ``Relation Finding Scope``
  (Input Curves / No Finding to Pattern / Selected Instances / All of Pattern)
  and ``Settings`` > ``Create Persistent Relation``.

The command stays open after **Apply** (the applied pattern is created and the
selection is cleared), so several patterns can be made in one invocation; the
dialog is ended with **Cancel** or its title-bar close button.  Changing the
layout leaves the layout sub-groups hidden until the dialog is expanded again
(the bottom chevron or the title-bar gear menu *Pattern Curve (More)*).

Objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_sketch_pattern()
    dlg.curves.select(570, 405)            # 4 connected curves
    dlg.direction1.select(570, 470)        # horizontal reference line
    dlg.set_count(3)
    dlg.set_pitch_distance(100)
    dlg.footer.apply()                     # creates the linear pattern
    dlg.footer.cancel()
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "SKETCH_PATTERN_TITLE",
    "SKETCH_PATTERN_LAYOUTS",
    "SKETCH_PATTERN_SPACING_MODES",
    "SKETCH_PATTERN_SCOPES",
    "SKETCH_PATTERN_CURVE_RULES",
    "SKETCH_PATTERN_GEAR_ITEMS",
    "SKETCH_PATTERN_BUTTONS",
    "SKETCH_PATTERN_CHECKS",
    "SKETCH_PATTERN_PROMPTS",
    "SketchPatternMenu",
    "SketchPatternDialog",
    "SketchPatternChoice",
    "SketchPatternLayout",
    "SketchPatternSpacing",
    "SketchPatternScope",
    "SketchPatternSelection",
    "SketchPatternDirection",
    "SketchPatternButton",
    "SketchPatternCheck",
    "SketchPatternFooter",
    "SketchPatternOptions",
]

SKETCH_PATTERN_TITLE = "Pattern Curve"
SKETCH_PATTERN_LAYOUTS = ("Linear", "Circular", "General")
SKETCH_PATTERN_SPACING_MODES = ("Count and Pitch", "Count and Span", "Pitch and Span")
SKETCH_PATTERN_SCOPES = (
    "Input Curves",
    "No Finding to Pattern",
    "Selected Instances",
    "All of Pattern",
)
SKETCH_PATTERN_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Curves in Group",
)
SKETCH_PATTERN_GEAR_ITEMS = (
    "Pattern Curve (Less)",
    "Pattern Curve (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)
#: Rows that carry a far-right icon button rather than a text field.
SKETCH_PATTERN_BUTTONS = ("Reverse Direction",)
#: Check boxes in the dialog, in top-to-bottom order as they can appear.
SKETCH_PATTERN_CHECKS = (
    "Use Direction 2",
    "Create Pitch Expressions",
    "Create Persistent Relation",
    "Lock Orientation",
)
SKETCH_PATTERN_PROMPTS = (
    "Select curves to pattern",
    "Select linear object for direction",
    "Select a point for rotation center",
)

_GEAR = (9, 12)
_TITLE_PARK = (40, 12)
_CHECK_COLOURS_BLUE = ("b", "g")


def _row_key(text: str) -> str:
    """Label key that also ignores a trailing/embedded ``(n)`` selection count."""
    compact = re.sub(r"\s+", "", text or "").lower()
    compact = re.sub(r"\(\d+\)", "", compact)
    compact = re.sub(r"^[^0-9a-z]+", "", compact)
    compact = re.sub(r"[^0-9a-z]+$", "", compact)
    return compact


def _label_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text or "").lower()
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text or "")
    return float(match.group(0)) if match else None


def _count_of(text: str) -> int:
    match = re.search(r"\(\s*(\d+)\s*\)", text or "")
    return int(match.group(1)) if match else 0


def _canonical(text: str, values: Sequence[str]) -> str | None:
    key = _label_key(text)
    if not key:
        return None
    for value in values:
        if _label_key(value) == key:
            return value
    for value in values:
        other = _label_key(value)
        if len(key) >= 5 and (other.startswith(key) or key.startswith(other)):
            return value
    return None


def _find_window() -> "Window | None":
    return next((window for window in windows()
                 if window.process == "ugraf.exe"
                 and window.title.strip() == SKETCH_PATTERN_TITLE), None)


class SketchPatternMenu:
    """A popup menu opened from one of the Pattern Curve controls."""

    def __init__(self, dialog: "SketchPatternDialog", lines: Sequence["OcrLine"],
                 close_point: tuple[int, int] | None = None) -> None:
        self.dialog = dialog
        self._lines = list(lines)
        self._close_point = close_point or (
            dialog.window.rect.x + _TITLE_PARK[0],
            dialog.window.rect.y + _TITLE_PARK[1],
        )
        self._open = True

    @property
    def items(self) -> list[str]:
        seen: list[str] = []
        for line in self._lines:
            text = line.text.strip()
            if text and text not in seen:
                seen.append(text)
        return seen

    def choose(self, text: str, *, settle: float = 0.6) -> "OcrLine":
        wanted = _row_key(text)
        hit = next((line for line in self._lines
                    if _row_key(line.text) == wanted), None)
        if hit is None:
            hit = next((line for line in self._lines
                        if wanted and wanted in _row_key(line.text)), None)
        if hit is None:
            raise LookupError("Pattern Curve menu item %r not found; visible: %s"
                              % (text, ", ".join(self.items)[:300]))
        op = self.dialog.op
        op.move(int(hit.center[0]), int(hit.center[1]))
        op.wait(0.15)
        op.click(int(hit.center[0]), int(hit.center[1]))
        op.wait(settle)
        self._open = False
        return hit

    def close(self) -> None:
        if not self._open:
            return
        op = self.dialog.op
        # Clicking the dialog title dismisses the menu without ending the
        # command (Escape would close the whole Pattern Curve command).
        op.click(*self._close_point)
        op.wait(0.4)
        self._open = False

    def __enter__(self) -> "SketchPatternMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _PatternPart:
    """Shared OCR / coordinate helpers for Pattern Curve dialog objects."""

    def __init__(self, dialog: "SketchPatternDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    # ------------------------------------------------------------------ OCR
    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        lines = self.dialog.read_lines()
        self.window = self.dialog.window
        return lines

    def find(self, label: str, *, occurrence: int = 0, row: bool = True,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        key = _row_key(label) if row else _label_key(label)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for attempt in range(3):
            matches = [line for line in source
                       if (_row_key(line.text) if row else _label_key(line.text)) == key]
            if matches or lines is not None or attempt == 2:
                break
            self.op.wait(0.35)
            source = self.lines()
        matches.sort(key=lambda item: (item.y, item.x))
        if occurrence >= len(matches):
            raise LookupError("Pattern Curve label %r not found (occurrence %d)"
                              % (label, occurrence))
        return matches[occurrence]

    def find_all(self, label: str, *, row: bool = True,
                 lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        key = _row_key(label) if row else _label_key(label)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_row_key(line.text) if row else _label_key(line.text)) == key]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    def value_line(self, label: str, *, occurrence: int = 0,
                   lines: Sequence["OcrLine"] | None = None,
                   exclude: Sequence[str] = ()) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        row = self.find(label, occurrence=occurrence, lines=source)
        excluded = {_row_key(item) for item in exclude}
        candidates = [other for other in source
                      if other is not row
                      and abs(other.y - row.y) <= 10
                      and other.x > row.x + 40
                      and _row_key(other.text) not in excluded]
        candidates.sort(key=lambda item: item.x)
        return candidates[0] if candidates else None

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # -------------------------------------------------------------- numbers
    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, settle: float = 0.3) -> "OcrLine":
        """Fill a numeric field and commit it with **Tab** (Enter = OK)."""
        lines = self.lines()
        line = self.find(label, occurrence=occurrence, lines=lines)
        value_line = self.value_line(label, occurrence=occurrence, lines=lines)
        if value_line is not None and _first_number(value_line.text) is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 180), self._row_y(line)
        self.window.focus()
        self.op.double_click(x, y)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("tab")
        self.op.wait(settle)
        return line

    # --------------------------------------------------------------- checks
    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        x = max(self.window.rect.x + 5, line.x - 14)
        return x, self._row_y(line)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        shot = None
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        if shot is None:
            return False
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 26)
        x1 = min(rect.x + rect.width - 1, line.x + 2)
        y0 = max(rect.y, line.y + 1)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if ((b > 100 and b > r + 35)
                        or (g > 80 and b > 90 and r < 120)
                        or (g > 150 and g > r + 40 and g > b + 60)):
                    hits += 1
        return hits >= 2


class SketchPatternChoice(_PatternPart):
    """A dropdown whose value is shown in a row to the right of its label."""

    options: tuple[str, ...] = ()

    def __init__(self, dialog: "SketchPatternDialog", label: str,
                 *, occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, occurrence=self.occurrence, lines=lines)

    def value(self, *, lines: Sequence["OcrLine"] | None = None) -> str:
        source = self.lines() if lines is None else list(lines)
        row = self.line(lines=source)
        value = self.value_line(self.label, occurrence=self.occurrence, lines=source)
        text = value.text.strip() if value is not None else ""
        return _canonical(text, self.options) or text

    def _menu_items(self, value_y: int, *, menu_extra: Sequence[str] = ()) -> list["OcrLine"]:
        known = {_row_key(item) for item in self.options}
        known.update(_row_key(item) for item in menu_extra)
        rect = self.window.rect
        lines = self.op.ocr(full_screen=True)
        candidates = [item for item in lines
                      if rect.x - 320 <= item.x <= rect.x + rect.width + 10
                      and value_y + 8 <= item.y <= value_y + 280
                      and (_row_key(item.text) in known or
                           _row_key(item.text) in {_row_key(m) for m in menu_extra})]
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates

    def open_menu(self, *, menu_extra: Sequence[str] = ()) -> SketchPatternMenu:
        value = self.value_line(self.label, occurrence=self.occurrence)
        if value is None:
            raise LookupError("Pattern Curve %s value not found" % self.label)
        lines = self._menu_items(value.y, menu_extra=menu_extra)
        for attempt in range(3):
            self.window.focus()
            self.op.move(int(value.center[0]), int(value.center[1]))
            self.op.wait(0.2)
            self.op.click(int(value.center[0]), int(value.center[1]))
            self.op.wait(0.6)
            lines = self._menu_items(value.y, menu_extra=menu_extra)
            if len(lines) >= min(2, len(self.options)):
                break
            self.op.click(self.window.rect.x + _TITLE_PARK[0],
                          self.window.rect.y + _TITLE_PARK[1])
            self.op.wait(0.35)
        if not lines:
            raise LookupError("Pattern Curve %s menu did not open" % self.label)
        return SketchPatternMenu(self.dialog, lines)

    def set(self, value: str, *, settle: float = 0.9) -> str:
        canonical = _canonical(str(value), self.options)
        if canonical is None:
            raise ValueError("unknown %s value: %r" % (self.label, value))
        if _row_key(self.value()) == _row_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(settle)
        self.refresh()
        return canonical


class SketchPatternLayout(SketchPatternChoice):
    """The ``Layout`` dropdown (Linear / Circular / General + Show Shortcuts)."""

    options = SKETCH_PATTERN_LAYOUTS
    MENU_EXTRA = ("Show Shortcuts", "Hide Shortcuts")

    def __init__(self, dialog: "SketchPatternDialog") -> None:
        super().__init__(dialog, "Layout", occurrence=0)

    def open_menu(self) -> SketchPatternMenu:
        return super().open_menu(menu_extra=self.MENU_EXTRA)

    def set(self, value: str, *, settle: float = 0.9) -> str:
        canonical = _canonical(str(value), self.options)
        if canonical is None:
            raise ValueError("unknown Pattern Curve layout: %r" % value)
        if _row_key(self.value()) != _row_key(canonical):
            self.open_menu().choose(canonical)
            self.op.wait(settle)
            self.refresh()
        self.dialog.options.more()
        self.op.wait(0.6)
        self.refresh()
        return canonical

    def show_shortcuts(self) -> None:
        self.open_menu().choose("Show Shortcuts")
        self.op.wait(0.8)
        self.refresh()

    def hide_shortcuts(self) -> None:
        self.open_menu().choose("Hide Shortcuts")
        self.op.wait(0.8)
        self.refresh()

    def fields_visible(self) -> bool:
        """Whether the layout-specific group is currently shown."""
        wanted = {"Linear": "Direction 1", "Circular": "Rotation Point",
                  "General": "From"}.get(self.value(), "")
        keys = {_label_key(line.text) for line in self.lines()}
        return _label_key(wanted) in keys

    def expand(self) -> None:
        """Show the layout sub-groups when NX left them hidden."""
        if self.fields_visible():
            return
        self.dialog.options.more()
        self.op.wait(0.7)
        self.refresh()
        if not self.fields_visible():
            # The chevron at the bottom centre of the dialog is the same
            # Less/More toggle; click it as a fallback.
            rect = self.window.rect
            self.op.click(rect.x + rect.width // 2, rect.y + rect.height - 54)
            self.op.wait(0.7)
            self.refresh()


class SketchPatternSpacing(SketchPatternChoice):
    """A ``Spacing`` dropdown (Count and Pitch / Count and Span / Pitch and Span)."""

    options = SKETCH_PATTERN_SPACING_MODES

    def __init__(self, dialog: "SketchPatternDialog", *, occurrence: int = 0) -> None:
        super().__init__(dialog, "Spacing", occurrence=occurrence)


class SketchPatternScope(SketchPatternChoice):
    """The ``Relation Finding Scope`` dropdown."""

    options = SKETCH_PATTERN_SCOPES

    def __init__(self, dialog: "SketchPatternDialog") -> None:
        super().__init__(dialog, "Relation Finding Scope", occurrence=0)


class SketchPatternSelection(_PatternPart):
    """A ``Select ... (n)`` row with a viewport picker."""

    def __init__(self, dialog: "SketchPatternDialog", label: str,
                 *, occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, occurrence=self.occurrence, lines=lines)

    def count(self, *, lines: Sequence["OcrLine"] | None = None) -> int:
        return _count_of(self.line(lines=lines).text)

    def activate(self, *, settle: float = 0.4) -> "OcrLine":
        line = self.line()
        self.window.focus()
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)
        return line

    def pick(self, x: int, y: int, *, settle: float = 0.7) -> None:
        self.window.focus()
        self.op.move(x, y)
        self.op.wait(0.3)
        self.op.click(x, y)
        self.op.wait(settle)

    def select(self, x: int, y: int, *, settle: float = 0.8) -> None:
        self.activate()
        self.pick(x, y, settle=settle)

    def clear(self, *, settle: float = 0.5) -> None:
        """Clear the row with a click on an empty viewport area."""
        self.window.focus()
        self.op.click(900, 700)
        self.op.wait(settle)

    # ------------------------------------------------------- curve-rule HUD
    def rule(self) -> str | None:
        """Read the curve-rule HUD value (e.g. ``Connected Curves``)."""
        lines = self.op.ocr(full_screen=True)
        for line in lines:
            canonical = _canonical(line.text, SKETCH_PATTERN_CURVE_RULES)
            if canonical is not None and 600 < line.x < 1150 and 150 < line.y < 320:
                return canonical
        return None

    def rule_menu(self) -> SketchPatternMenu:
        """Open the viewport curve-rule dropdown and return its menu."""
        lines = self.op.ocr(full_screen=True)
        line = next((item for item in lines
                     if _canonical(item.text, SKETCH_PATTERN_CURVE_RULES) is not None
                     and 600 < item.x < 1150 and 150 < item.y < 320), None)
        if line is None:
            raise LookupError("Pattern Curve curve-rule HUD is not visible")
        self.window.focus()
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.6)
        full = self.op.ocr(full_screen=True)
        items = [item for item in full
                 if _canonical(item.text, SKETCH_PATTERN_CURVE_RULES) is not None
                 and 500 < item.x < 1200 and line.y - 5 <= item.y <= line.y + 200]
        items.sort(key=lambda item: (item.y, item.x))
        if not items:
            raise LookupError("Pattern Curve curve-rule menu did not open")
        return SketchPatternMenu(self.dialog, items,
                                 close_point=(self.window.rect.x + _TITLE_PARK[0],
                                              self.window.rect.y + _TITLE_PARK[1]))

    def set_rule(self, rule: str) -> str:
        canonical = _canonical(str(rule), SKETCH_PATTERN_CURVE_RULES)
        if canonical is None:
            raise ValueError("unknown Pattern Curve curve rule: %r" % rule)
        if self.rule() != canonical:
            self.rule_menu().choose(canonical)
            self.op.wait(0.5)
        return canonical


class SketchPatternButton(_PatternPart):
    """A row that ends in a far-right icon button (``Reverse Direction``)."""

    def __init__(self, dialog: "SketchPatternDialog", label: str,
                 *, occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def click(self, *, settle: float = 0.6) -> None:
        line = self.find(self.label, occurrence=self.occurrence)
        x = self.window.rect.x + self.window.rect.width - 45
        self.window.focus()
        self.op.click(x, self._row_y(line))
        self.op.wait(settle)

    press = click


class SketchPatternCheck(_PatternPart):
    """A check box in the Pattern Curve dialog."""

    def __init__(self, dialog: "SketchPatternDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def selected(self) -> bool:
        line = self.find(self.label)
        return self._checkbox_checked(line)

    def click(self, *, settle: float = 0.45) -> None:
        line = self.find(self.label)
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def set(self, selected: bool, *, settle: float = 0.45) -> None:
        if self.selected() != bool(selected):
            self.click(settle=settle)
        if self.selected() != bool(selected):
            raise RuntimeError("Pattern Curve %s did not become %s"
                               % (self.label, "checked" if selected else "clear"))


class SketchPatternDirection(_PatternPart):
    """A linear direction group (``Select Linear Object`` + Reverse Direction)."""

    def __init__(self, dialog: "SketchPatternDialog", index: int = 0) -> None:
        super().__init__(dialog)
        self.index = index
        self.row = SketchPatternSelection(dialog, "Select Linear Object",
                                          occurrence=index)
        self.reverse_button = SketchPatternButton(dialog, "Reverse Direction",
                                                  occurrence=index)

    def count(self) -> int:
        return self.row.count()

    def select(self, x: int, y: int) -> None:
        self.row.select(x, y)

    def select_linear_object(self, x: int, y: int) -> None:
        self.select(x, y)

    def reverse(self) -> None:
        self.reverse_button.click()


class SketchPatternFooter(_PatternPart):
    """OK / Apply / Cancel buttons."""

    def __init__(self, dialog: "SketchPatternDialog") -> None:
        super().__init__(dialog)
        self.ok_button = SketchPatternButtonText(dialog, "OK")
        self.apply_button = SketchPatternButtonText(dialog, "Apply")
        self.cancel_button = SketchPatternButtonText(dialog, "Cancel")

    def click(self, label: str, *, settle: float = 1.0) -> bool:
        lines = self.lines()
        key = _label_key(label)
        hits = [line for line in lines
                if _label_key(line.text.strip("<> »")) == key]
        if not hits:
            return False
        self.window.focus()
        self.op.click(int(hits[0].center[0]), int(hits[0].center[1]))
        self.op.wait(settle)
        return True

    def apply_pattern(self, *, settle: float = 1.2) -> None:
        self.click("Apply", settle=settle)

    def press_ok(self, *, settle: float = 1.0) -> None:
        self.click("OK", settle=settle)

    def press_cancel(self, *, settle: float = 0.8) -> None:
        self.click("Cancel", settle=settle)

    def ok(self, *, settle: float = 1.0) -> None:
        """Press the dialog's OK button."""
        self.click("OK", settle=settle)

    def apply(self, *, settle: float = 1.2) -> None:
        """Press Apply (creates the pattern, clears the selection, stays open)."""
        self.click("Apply", settle=settle)

    def cancel(self, *, settle: float = 0.8) -> None:
        """Press Cancel (ends the command)."""
        self.click("Cancel", settle=settle)


class SketchPatternButtonText(SketchPatternButton):
    """A plain text button (footer)."""

    def __init__(self, dialog: "SketchPatternDialog", label: str) -> None:
        super().__init__(dialog, label, occurrence=0)

    def click(self, *, settle: float = 0.8) -> None:
        for line in self.lines():
            if _label_key(line.text.strip("<> »")) == _label_key(self.label):
                self.window.focus()
                self.op.click(int(line.center[0]), int(line.center[1]))
                self.op.wait(settle)
                return
        raise LookupError("Pattern Curve button %r not found" % self.label)


class SketchPatternOptions(_PatternPart):
    """The title-bar gear menu and its dialog options."""

    def gear_menu(self, *, timeout: float = 3.0) -> SketchPatternMenu:
        self.window.focus()
        self.op.click(self.window.rect.x + _GEAR[0], self.window.rect.y + _GEAR[1])
        self.op.wait(0.6)
        deadline = time.time() + timeout
        while time.time() < deadline:
            menu = next((window for window in windows()
                         if window.process == "ugraf.exe"
                         and "CONTEXT_MENU" in window.title), None)
            if menu is not None:
                lines = [line for line in self.op.ocr(window=menu)
                         if _row_key(line.text) == _row_key("Help")
                         or any(_row_key(line.text) == _row_key(item)
                                for item in SKETCH_PATTERN_GEAR_ITEMS)]
                if lines:
                    return SketchPatternMenu(self.dialog, lines)
            self.op.wait(0.2)
        raise LookupError("Pattern Curve gear menu did not open")

    def items(self) -> list[str]:
        menu = self.gear_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def choose(self, item: str) -> None:
        self.gear_menu().choose(item)
        self.op.wait(0.5)
        self.refresh()

    def more(self) -> None:
        try:
            self.choose("Pattern Curve (More)")
        except LookupError:
            pass

    def less(self) -> None:
        self.choose("Pattern Curve (Less)")

    def toggle_collapsed_groups(self) -> None:
        """Gear -> **Hide Collapsed Groups** / **Show Collapsed Groups**.

        NX shows exactly one of the two entries, depending on whether the
        collapsed groups are currently hidden.  Pick whichever is present.
        When neither entry is present the menu is closed and nothing changes.
        """
        menu = self.gear_menu()
        keys = {_row_key(item) for item in menu.items}
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _row_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def collapse(self) -> None:
        self.choose("Collapse Dialog")

    def reset(self) -> None:
        self.choose("Reset")

    def expand(self) -> None:
        self.refresh()
        if self.window.rect.height >= 80:
            return
        rect = self.window.rect
        self.window.focus()
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.6)
        self.refresh()


class SketchPatternDialog:
    """The NX 2606 sketch **Pattern Curve** dialog."""

    TITLE = SKETCH_PATTERN_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.layout = SketchPatternLayout(self)
        self.curves = SketchPatternSelection(self, "Select Curve", occurrence=0)
        self.direction1 = SketchPatternDirection(self, 0)
        self.direction2 = SketchPatternDirection(self, 1)
        self.spacing1 = SketchPatternSpacing(self, occurrence=0)
        self.spacing2 = SketchPatternSpacing(self, occurrence=1)
        self.use_direction2 = SketchPatternCheck(self, "Use Direction 2")
        self.create_pitch_expressions = SketchPatternCheck(self, "Create Pitch Expressions")
        self.create_persistent_relation = SketchPatternCheck(self, "Create Persistent Relation")
        self.lock_orientation = SketchPatternCheck(self, "Lock Orientation")
        self.scope = SketchPatternScope(self)
        self.rotation_point = SketchPatternSelection(self, "Specify Point", occurrence=0)
        self.reverse_circular = SketchPatternButton(self, "Reverse Direction", occurrence=0)
        self.from_point = SketchPatternSelection(self, "Specify Point", occurrence=0)
        self.to_point = SketchPatternSelection(self, "Specify Point", occurrence=1)
        self.to_csys = SketchPatternSelection(self, "Select CSYS", occurrence=0)
        self.footer = SketchPatternFooter(self)
        self.options = SketchPatternOptions(self)
        #: Appended by tests or callers that need a custom menu factory.

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _find_window() -> "Window | None":
        return _find_window()

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0) -> "SketchPatternDialog":
        """Return the open Pattern Curve dialog, or open it via command search."""
        existing = cls._find_window()
        if existing is None:
            op.focus()
            op.wait(0.2)
            op.invoke_search_command("Pattern Curve")
            deadline = time.time() + timeout
            while time.time() < deadline:
                existing = cls._find_window()
                if existing is not None:
                    break
                op.wait(0.3)
        if existing is None:
            raise RuntimeError("Pattern Curve dialog did not appear (is a sketch active?)")
        existing.focus()
        op.wait(0.6)
        return cls(op, existing)

    def exists(self) -> bool:
        return self._find_window() is not None

    def refresh(self) -> None:
        window = self._find_window()
        if window is None:
            raise LookupError("Pattern Curve dialog is not open")
        self.window = window

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    # ---------------------------------------------------------------- numbers
    def set_count(self, value: float | int | str, *, index: int = 0) -> "OcrLine":
        return self.curves.set_number("Count", value, occurrence=index)

    def set_pitch_distance(self, value: float | int | str, *, index: int = 0) -> "OcrLine":
        return self.curves.set_number("Pitch Distance", value, occurrence=index)

    def set_span_distance(self, value: float | int | str, *, index: int = 0) -> "OcrLine":
        return self.curves.set_number("Span Distance", value, occurrence=index)

    def set_pitch_angle(self, value: float | int | str, *, index: int = 0) -> "OcrLine":
        return self.curves.set_number("Pitch Angle", value, occurrence=index)

    def set_span_angle(self, value: float | int | str, *, index: int = 0) -> "OcrLine":
        return self.curves.set_number("Span Angle", value, occurrence=index)

    # --------------------------------------------------------------- prompts
    def prompt(self) -> str:
        try:
            lines = self.op.ocr(region=(0, 940, 1100, 30))
        except Exception:
            return ""
        return " ".join(line.text.strip() for line in lines if line.text.strip())

    # ------------------------------------------------------------- whole ops
    def make_linear(self, curves: tuple[int, int], direction: tuple[int, int], *,
                    count: float | int | str | None = None,
                    pitch: float | int | str | None = None) -> None:
        """Select curves, a linear direction, optionally set count/pitch."""
        self.layout.set("Linear")
        self.curves.select(*curves)
        self.direction1.select(*direction)
        if count is not None:
            self.set_count(count)
        if pitch is not None:
            self.set_pitch_distance(pitch)

    def apply(self) -> None:
        self.footer.apply_pattern()
        self.refresh()

    def ok(self) -> None:
        self.footer.press_ok()

    def cancel(self) -> None:
        if not self.exists():
            return
        self.refresh()
        self.footer.press_cancel()
        if self.exists():
            self.op.chord("esc")
            self.op.wait(0.5)

    def close(self) -> None:
        """Close the dialog with Cancel (the command's normal exit)."""
        self.cancel()
