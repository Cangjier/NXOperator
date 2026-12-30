"""Objects for the NX 2606 **Fill Surface** dialog.

The command is opened from **Surface > Base > Fill Surface** (or the command
search Ctrl+Space ``Fill Surface``).  The module wraps every control as an
object::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    fs = op.open_fill_surface()
    fs.boundary.select_at(642, 640)          # pick a boundary curve / edge
    fs.boundary.select_at(771, 470)
    fs.boundary.rows()                       # [{'curve': 'Curve1', 'continuity': 'G0'}, ...]
    fs.boundary.continuity_menu(0)           # ['G0', 'G1', 'G2', 'Delete']
    fs.boundary.set_continuity(0, "G2")      # right-click cell -> G2
    fs.boundary.delete_row(0)                # right-click cell -> Delete
    fs.boundary.hud.choose_rule("Single Curve")
    fs.boundary.hud.options()                # Options: Chain Between / Tangent Angle
    fs.shape_control.method.set_mode("Fullness")
    fs.shape_control.fullness.control_point_offset.set(5)
    fs.shape_control.method.set_mode("Fit to Facet Body")
    fs.shape_control.facet.facet_body.select_at(938, 495)
    fs.shape_control.facet.area_of_control.set(75)
    fs.settings.expand()
    fs.settings.patch_into_part.set_checked(True)
    fs.settings.default_edge_continuity.set_mode("G1 (Tangent)")
    fs.settings.g0_tolerance.set(0.02)
    fs.footer.toggle_preview()
    fs.footer.show_result()
    fs.footer.apply()
    fs.footer.ok()
    fs.dialog_options.reset()

Everything is real UI input (OCR + pointer/keyboard); no NX SDK is imported.
The dialog is a 322 px wide docked window at the right edge of the desktop,
titled ``Fill Surface``.

* **Boundary** - ``Select Curve (n)`` row, the viewport curve-rule HUD and its
  ``...`` **Options** window (Chain Between, Tangent Angle (Degrees), Close),
  and the two-column table **Curve** / **Continuity**.  The Continuity cell
  has a right-click context menu: ``G0`` / ``G1`` / ``G2`` / ``Delete``.
* **Shape Control** - ``Method``: ``None`` / ``Fullness`` / ``Fit to Curves``
  / ``Fit to Facet Body``.  Fullness shows **Control Point Offset** (value,
  unit combo ``mm``, slider).  Fit to Curves shows another ``Select Curve (n)``
  row for the interior fit curves.  Fit to Facet Body shows
  ``Select Facet Body (n)``, **Area of Control** and **Attraction** sliders
  (1..100) and the Maximum / Average Error readouts.
* **Settings** - ``Patch into Part`` (enabled when the boundary is a hole in a
  solid body), ``Default Edge Continuity`` (G0 (Position) / G1 (Tangent) /
  G2 (Curvature)), ``G0 Tolerance`` (mm).
* **Footer** - Preview checkbox, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Fill Surface (Less) / (More), Dialog Options,
  Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset, Help), undo icon, Help, Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimChoice,
    TrimFavoriteDialog,
    TrimFooter,
    TrimFold,
    TrimMenu,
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
    "FILL_SURFACE_RULES",
    "FILL_SURFACE_METHODS",
    "FILL_SURFACE_CONTINUITIES",
    "FILL_SURFACE_EDGE_CONTINUITIES",
    "FILL_SURFACE_GEAR_ITEMS",
    "FILL_SURFACE_SLIDER_MAX",
    "FillSurfaceMenu",
    "FillSurfaceHudOptions",
    "FillSurfaceHud",
    "FillSurfaceSelection",
    "FillSurfaceSelectionRule",
    "FillSurfaceFold",
    "FillSurfaceCheck",
    "FillSurfaceValue",
    "FillSurfaceChoice",
    "FillSurfaceSlider",
    "FillSurfaceFullness",
    "FillSurfaceFitCurves",
    "FillSurfaceFacet",
    "FillSurfaceShapeControl",
    "FillSurfaceBoundary",
    "FillSurfaceSettings",
    "FillSurfaceFooter",
    "FillSurfaceDialogOptions",
    "FillSurfaceDialog",
]

#: Selection rules shown by the viewport curve-rule HUD (NX 2606 order).
FILL_SURFACE_RULES = (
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

#: Shape Control > Method values.
FILL_SURFACE_METHODS = ("None", "Fullness", "Fit to Curves", "Fit to Facet Body")

#: Continuity cell values in the Boundary table.
FILL_SURFACE_CONTINUITIES = ("G0", "G1", "G2")

#: Settings > Default Edge Continuity values.
FILL_SURFACE_EDGE_CONTINUITIES = (
    "G0 (Position)",
    "G1 (Tangent)",
    "G2 (Curvature)",
)

#: The items of the title-bar gear menu, in NX 2606 order.
FILL_SURFACE_GEAR_ITEMS = (
    "Fill Surface (Less)",
    "Dialog Options",
    "Fill Surface (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: The value range of the Area of Control / Attraction sliders.
FILL_SURFACE_SLIDER_MAX = 100


def _context_menu() -> Window | None:
    """Return the open NX context-menu popup window, if any."""
    for window in windows():
        if window.process == "ugraf.exe" and "CONTEXT_MENU" in window.title:
            return window
    return None


def _context_menus() -> list[Window]:
    """Return every open NX context-menu popup window."""
    return [window for window in windows()
            if window.process == "ugraf.exe"
            and "CONTEXT_MENU" in window.title]


def _continuity_text(text: str) -> str | None:
    """Normalise a Continuity cell / menu label (OCR often reads G0 as GO)."""
    compact = "".join(ch for ch in str(text).strip().upper() if ch.isalnum())
    if compact in ("GO", "09", "O9", "GQ"):
        compact = "G0"
    if re.fullmatch(r"G[0-3]", compact):
        return compact
    return None


class FillSurfaceMenu(TrimMenu):
    """A popup menu opened from the Fill Surface dialog.

    The gear menu and the Continuity-cell context menu are separate
    ``CONTEXT_MENU@@::NO_NAME`` windows; :meth:`lines_of` reads the rows from
    the popup window itself (the rows are owner-drawn and a full-screen OCR
    pass can miss them).
    """

    @classmethod
    def from_window(cls, dialog: "FillSurfaceDialog", window: Window,
                    close_point: tuple[int, int]) -> "FillSurfaceMenu":
        lines = dialog.op.ocr(window=window)
        menu = cls(dialog, window.rect.y, lines, close_point)
        menu.window = window
        return menu

    @classmethod
    def from_windows(cls, dialog: "FillSurfaceDialog",
                     windows_: Sequence[Window],
                     close_point: tuple[int, int]) -> "FillSurfaceMenu":
        lines = []
        for window in windows_:
            lines.extend(dialog.op.ocr(window=window))
        return cls(dialog, windows_[0].rect.y, lines, close_point)

    @staticmethod
    def _normalise(text: str) -> str:
        raw = "".join(ch for ch in str(text).strip().upper() if ch.isalnum())
        variants = {"09": "G0", "GO": "G0", "GQ": "G0", "O9": "G0"}
        if raw.startswith("GO") and not raw.startswith("G0"):
            return "G0" + raw[2:]
        return variants.get(raw, raw)

    def _line(self, text: str, *, exact: bool, index: int) -> "OcrLine":
        wanted = self._normalise(text)
        matches = []
        for line in sorted(self._lines, key=lambda item: (item.y, item.x)):
            seen = self._normalise(line.text)
            if exact:
                if seen == wanted:
                    matches.append(line)
            elif wanted and wanted in seen:
                matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Fill Surface menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]


class FillSurfaceHudOptions(_TrimPart):
    """The ``...`` options window of the selection HUD."""

    TITLE = "Options"

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def chain_between_checked(self) -> bool:
        line = self.find("Chain Between")
        return self._checkbox_checked(line)

    def toggle_chain_between(self) -> None:
        line = self.find("Chain Between")
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.4)

    def tangent_angle(self) -> float | None:
        line = self.find("Tangent Angle", contains=True)
        value = self._value_line(line, numeric=True)
        if value is None:
            return None
        text = re.sub(r"[^0-9.\-]", "", value.text)
        try:
            return float(text)
        except ValueError:
            return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self.find("Tangent Angle", contains=True)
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

    def __enter__(self) -> "FillSurfaceHudOptions":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()


class FillSurfaceHud:
    """The viewport curve-rule HUD and its ``...`` Options window."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        keys = {_label_key(name) for name in FILL_SURFACE_RULES}
        for _attempt in range(6):
            lines = self.op.ocr(full_screen=True)
            for item in lines:
                if _label_key(item.text) in keys:
                    return item
            self.op.wait(0.25)
        return None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    def rules(self) -> list[str]:
        return list(FILL_SURFACE_RULES)

    def open_menu(self) -> FillSurfaceMenu:
        current = self._rule_line()
        if current is None:
            raise LookupError("Fill Surface curve rule HUD is not visible")
        point = (int(current.center[0]), int(current.center[1]))
        self.op.click(*point)
        self.op.wait(0.7)
        deadline = time.time() + 2.0
        rows: list["OcrLine"] = []
        while time.time() < deadline:
            lines = self.op.ocr(full_screen=True)
            rows = [item for item in lines
                    if _label_key(item.text) in
                    {_label_key(name) for name in FILL_SURFACE_RULES}
                    and item.y > current.y + 10]
            if len(rows) > 1:
                break
            self.op.wait(0.2)
        if not rows:
            raise LookupError("Fill Surface curve rule menu did not open")
        return FillSurfaceMenu(self.dialog, current.y, rows, point)

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, FILL_SURFACE_RULES)
        if canonical is None:
            raise ValueError("unknown Fill Surface curve rule: %r" % rule)
        current = self._rule_line()
        if current is not None and _label_key(current.text) == _label_key(canonical):
            return canonical
        if current is None:
            raise LookupError("Fill Surface curve rule HUD is not visible")
        menu = self.open_menu()
        menu.choose(canonical)
        self.op.wait(0.5)
        self.dialog.refresh()
        return canonical

    def options(self) -> FillSurfaceHudOptions:
        """Open the HUD ``...`` Options window."""
        try:
            self.dialog.boundary.select.activate()
        except LookupError:
            pass
        line = self._rule_line()
        if line is None:
            raise LookupError("Fill Surface selection HUD is not visible")
        # The "..." button sits right of the rule box; NX can consume the first
        # click while the selection row is being activated, so retry once.
        point = (line.x + line.width + 150, line.y + line.height // 2)
        for attempt in range(2):
            self.op.click(*point)
            self.op.wait(1.0)
            if any(w.process == "ugraf.exe" and w.title.strip() == "Options"
                   for w in windows()):
                return FillSurfaceHudOptions(self.dialog)
            if attempt == 0:
                self.op.wait(0.4)
        raise LookupError("Fill Surface HUD Options window did not open")


class FillSurfaceSelectionRule:
    """Back-compat alias object for the HUD rule (``boundary.select.rule``)."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        self.dialog = dialog
        self.hud = dialog.boundary.hud

    def __call__(self) -> str | None:
        return self.hud.filter()

    def set(self, rule: str) -> str:
        return self.hud.choose_rule(rule)


class FillSurfaceSelection(TrimSelection):
    """A ``Select Curve (n)`` / ``Select Facet Body (n)`` row.

    ``occurrence`` selects which row with the same label is meant: the
    Boundary group has a ``Select Curve`` row and the Fit to Curves method
    adds a second one in Shape Control.
    """

    def __init__(self, dialog: "FillSurfaceDialog", label: str,
                 *, occurrence: int = 0) -> None:
        super().__init__(dialog, label)
        self.occurrence = occurrence

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [item for item in source
                   if wanted in _label_key(item.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Fill Surface label %r not found" % self.label)
        return matches[self.occurrence]

    def count(self) -> int:
        text = self.row().text
        compact = "".join(ch for ch in text if not ch.isspace())
        match = re.search(r"\(+(\d+)", compact)
        return int(match.group(1)) if match else 0

    def selected_picks(self) -> int:
        """Alias used by tests: number shown in the row label."""
        return self.count()


class FillSurfaceFold(TrimFold):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "FillSurfaceDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)

    def header(self, *, lines: Sequence["OcrLine"] | None = None):
        if lines is not None:
            return self.find(self.label, lines=lines)
        for _attempt in range(5):
            try:
                return self.find(self.label)
            except LookupError:
                self.op.wait(0.4)
        raise LookupError("Fill Surface group %r not found" % self.label)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(
            item.y > header.y and item.y <= header.y + 260
            and any(_label_key(item.text).startswith(key) for key in keys)
            and abs(item.x - header.x) < 180
            for item in lines
        )


def _teal_box_checked(op: "NXOperator", window: Window, line: "OcrLine") -> bool:
    """Read the teal fill of a check box drawn at the start of *line*."""
    shot = op.screenshot(window=window)
    rect = shot.rect
    x0 = rect.x + 12
    x1 = rect.x + 30
    y0 = line.y - 2
    y1 = line.y + line.height + 2
    hits = 0
    for y in range(max(rect.y, y0), min(rect.y + rect.height - 1, y1) + 1):
        for x in range(max(rect.x, x0), min(rect.x + rect.width - 1, x1) + 1):
            try:
                r, g, b = shot.pixel(x - rect.x, y - rect.y)
            except Exception:
                continue
            if ((g > r + 20 and b > r + 15 and g > 120)
                    or (g > 150 and g > r + 40 and g > b + 60)):
                hits += 1
    return hits >= 20


class FillSurfaceCheck(_TrimPart):
    """A checkbox whose box is drawn at the start of the OCR label line."""

    def __init__(self, dialog: "FillSurfaceDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        return self.find(self.label, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def checked(self) -> bool:
        line = self.line()
        return _teal_box_checked(self.op, self.window, line)

    def toggle(self) -> None:
        line = self.line()
        x = self.window.rect.x + 20
        y = self._row_y(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.move(900, 950)
        self.op.wait(0.5)

    def enable(self) -> None:
        if not self.checked():
            self.toggle()

    def disable(self) -> None:
        if self.checked():
            self.toggle()

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() != state:
            self.toggle()
            self.op.wait(0.3)


class FillSurfaceValue(TrimValue):
    """A numeric row whose label OCR is occasionally clipped."""

    def __init__(self, dialog: "FillSurfaceDialog", label: str, *,
                 aliases: Sequence[str] = ()) -> None:
        super().__init__(dialog, label)
        self.aliases = tuple(aliases) or (label,)

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in self.aliases}
        matches = []
        for item in source:
            key = _label_key(item.text)
            if key in keys or (len(key) >= 3 and any(
                    wanted.startswith(key) for wanted in keys)):
                matches.append(item)
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Fill Surface label %r not found" % self.label)
        return matches[0]

    def value(self) -> float | None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is None:
            return None
        text = re.sub(r"[^0-9.\-]", "", value_line.text)
        try:
            return float(text)
        except ValueError:
            return None

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 200)
            y = line.y + max(4, line.height // 2)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        self.op.move(900, 950)
        self.op.wait(0.2)


class FillSurfaceChoice(TrimChoice):
    """A text-labelled dropdown with OCR aliases."""

    def __init__(self, dialog: "FillSurfaceDialog", label: str,
                 values: Sequence[str] | None = None, *,
                 aliases: Sequence[str] = ()) -> None:
        super().__init__(dialog, label, values, y_span=260)
        self.aliases = tuple(aliases) or (label,)

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in self.aliases}
        matches = [item for item in source
                   if _label_key(item.text) in keys
                   and item.x <= self.window.rect.x + 140]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Fill Surface label %r not found" % self.label)
        return matches[0]

    def open_menu(self) -> FillSurfaceMenu:
        menu = self._open_dropdown(self.label, y_span=self.y_span,
                                   x_frac=self.x_frac)
        return FillSurfaceMenu(self.dialog, menu.anchor_y, menu._lines,
                               menu._close_point)


class FillSurfaceSlider(_TrimPart):
    """A slider row with a numeric readout and a 1..100 style range.

    NX draws the value above the thumb, the label to the left of the track
    and the two endpoints below the track.  The track is clicked at the
    percentage position; the readout is read back from the value line.
    """

    def __init__(self, dialog: "FillSurfaceDialog", label: str,
                 *, value_above: bool = True) -> None:
        super().__init__(dialog)
        self.label = label
        self.value_above = value_above

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        return self.find(self.label, lines=lines)

    def _value_line(self, lines=None):
        source = self.lines() if lines is None else list(lines)
        label = self.line(lines=source)
        candidates = [item for item in source
                      if abs(item.x - (self.window.rect.x + 230)) < 40
                      and item.y < label.y and label.y - item.y <= 40
                      and re.search(r"\d", item.text)]
        if not candidates:
            return None
        # The readout sits directly above the slider: the nearest line wins.
        return sorted(candidates, key=lambda item: item.y)[-1]

    def value(self) -> float | None:
        lines = self.lines()
        line = self._value_line(lines=lines)
        if line is None:
            return None
        match = re.search(r"(\d+(?:\.\d+)?)", line.text)
        return float(match.group(1)) if match else None

    def _range_lines(self, lines=None):
        source = self.lines() if lines is None else list(lines)
        label = self.line(lines=source)
        numbers = [item for item in source
                   if re.fullmatch(r"\d+", item.text.strip())
                   and label.y - 20 <= item.y <= label.y + 70]
        numbers.sort(key=lambda item: (item.y, item.x))
        return numbers

    def _track(self):
        lines = self.lines()
        label = self.line(lines=lines)
        numbers = self._range_lines(lines=lines)
        if len(numbers) >= 2:
            left, right = numbers[0], numbers[-1]
            x0, x1 = int(left.center[0]), int(right.center[0])
        else:
            x0 = self.window.rect.x + 175
            x1 = self.window.rect.x + 285
        y = label.y + max(8, label.height // 2) + 14
        return x0, x1, y

    def set(self, value: float | int | str, *, settle: float = 0.8) -> None:
        number = float(value)
        if not (0 <= number <= FILL_SURFACE_SLIDER_MAX):
            raise ValueError("slider value out of range: %r" % value)
        x0, x1, y = self._track()
        x = int(x0 + (x1 - x0) * number / FILL_SURFACE_SLIDER_MAX)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)


class FillSurfaceFullness(_TrimPart):
    """Shape Control > Method = Fullness: Control Point Offset + slider."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        super().__init__(dialog)
        self.control_point_offset = FillSurfaceValue(
            dialog, "Control Point Offset")
        self.slider = FillSurfaceSlider(dialog, "Control Point Offset",
                                        value_above=False)

    def value(self) -> float | None:
        return self.control_point_offset.value()

    def set(self, value: float | int | str) -> None:
        self.control_point_offset.set(value)

    def unit_menu(self) -> FillSurfaceMenu:
        """Open the unit combo at the right of the field."""
        line = self.control_point_offset.line()
        value = self.control_point_offset._value_line(line)
        if value is not None:
            point = (int(value.x + value.width + 10), int(value.center[1]))
        else:
            point = (self.window.rect.x + self.window.rect.width - 40,
                     self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.7)
        menu = _context_menu()
        if menu is not None:
            return FillSurfaceMenu.from_window(self.dialog, menu, point)
        lines = [item for item in self.op.ocr(full_screen=True)
                 if item.text.strip() in ("mm", "m", "cm", "in", "ft")
                 and line.y - 12 <= item.y <= line.y + 140]
        if not lines:
            raise LookupError("Fill Surface unit menu did not open")
        return FillSurfaceMenu(self.dialog, line.y, lines, point)

    def values(self) -> dict:
        return {"control_point_offset": self.value()}


class FillSurfaceFitCurves(_TrimPart):
    """Shape Control > Method = Fit to Curves: the interior Select Curve row."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        super().__init__(dialog)
        self.select = FillSurfaceSelection(dialog, "Select Curve",
                                           occurrence=1)


class FillSurfaceFacet(_TrimPart):
    """Shape Control > Method = Fit to Facet Body."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        super().__init__(dialog)
        self.facet_body = FillSurfaceSelection(
            dialog, "Select Facet Body")
        self.area_of_control = FillSurfaceSlider(dialog, "Area of Control")
        self.attraction = FillSurfaceSlider(dialog, "Attraction")

    def maximum_error(self) -> float | None:
        return self._error("Maximum Error")

    def average_error(self) -> float | None:
        return self._error("Average Error")

    def _error(self, label: str) -> float | None:
        line = self.find(label, contains=True)
        value = self._value_line(line, numeric=True)
        if value is None:
            return None
        match = re.search(r"(\d+(?:\.\d+)?)", value.text)
        return float(match.group(1)) if match else None

    def values(self) -> dict:
        return {
            "area_of_control": self.area_of_control.value(),
            "attraction": self.attraction.value(),
            "maximum_error": self.maximum_error(),
            "average_error": self.average_error(),
        }


class FillSurfaceShapeControl(_TrimPart):
    """The ``Shape Control`` group: Method and its per-method controls."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        super().__init__(dialog)
        self.method = FillSurfaceChoice(dialog, "Method",
                                        FILL_SURFACE_METHODS)
        self.fullness = FillSurfaceFullness(dialog)
        self.fit_curves = FillSurfaceFitCurves(dialog)
        self.facet = FillSurfaceFacet(dialog)

    def current(self) -> str | None:
        return self.method.mode()

    def values(self) -> dict:
        result = {"method": self.current()}
        try:
            result.update(self.fullness.values())
        except LookupError:
            pass
        try:
            result.update(self.facet.values())
        except LookupError:
            pass
        return result


class FillSurfaceBoundary(_TrimPart):
    """The ``Boundary`` group: selection row, HUD and Curve/Continuity table."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        super().__init__(dialog)
        self.select = FillSurfaceSelection(dialog, "Select Curve")
        self.hud = FillSurfaceHud(dialog)

    # ------------------------------------------------------------- selection
    def count(self) -> int:
        return self.select.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.select.select_at(x, y, settle=settle)

    def clear(self) -> None:
        # NX 2606 has no clear-all button on this row: remove the table rows
        # from the last one to the first through each cell's Delete menu.
        for _attempt in range(64):
            rows = self.rows()
            if not rows:
                break
            self.delete_row(len(rows) - 1)

    # ----------------------------------------------------------------- table
    def _header(self, lines=None):
        return self.find("Continuity", lines=lines)

    def _table_bottom(self, lines=None):
        try:
            return self.find("Shape Control", lines=lines).y
        except LookupError:
            return self.window.rect.y + self.window.rect.height

    def rows(self) -> list[dict]:
        """Read the Curve / Continuity table rows."""
        for _attempt in range(4):
            lines = self.lines()
            header = self._header(lines=lines)
            bottom = self._table_bottom(lines=lines)
            rect = self.window.rect
            entries = [item for item in lines
                       if header.y + 12 <= item.y < bottom
                       and item.x < rect.x + rect.width]
            entries.sort(key=lambda item: (item.y, item.x))
            rows: list[dict] = []
            used: set[int] = set()
            for index, item in enumerate(entries):
                if index in used:
                    continue
                # group the same visual row (within 6 px)
                band = [other for j, other in enumerate(entries)
                        if j not in used and abs(other.y - item.y) <= 6]
                for j, other in enumerate(entries):
                    if other in band:
                        used.add(j)
                band.sort(key=lambda other: other.x)
                continuity = None
                curve = None
                for other in band:
                    text = other.text.strip()
                    normalised = _continuity_text(text)
                    if normalised is not None:
                        continuity = normalised
                    elif other.x < rect.x + self.window.rect.width * 0.62:
                        if curve is None:
                            curve = text
                if curve:
                    rows.append({"curve": curve, "continuity": continuity})
            if rows or self.count() == 0:
                return rows
            self.op.wait(0.5)
        return rows

    def _cell(self, index: int):
        rows = self.rows()
        if not (0 <= index < len(rows)):
            raise LookupError("Fill Surface boundary row %d not found" % index)
        lines = self.lines()
        header = self._header(lines=lines)
        bottom = self._table_bottom(lines=lines)
        entries = [item for item in lines
                   if header.y + 12 <= item.y < bottom
                   and _continuity_text(item.text) is not None]
        entries.sort(key=lambda item: item.y)
        if index >= len(entries):
            raise LookupError("Fill Surface continuity cell %d not found" % index)
        return entries[index]

    def continuity(self, index: int) -> str | None:
        rows = self.rows()
        if not (0 <= index < len(rows)):
            return None
        return rows[index]["continuity"]

    def _open_cell_menu(self, index: int) -> FillSurfaceMenu:
        cell = self._cell(index)
        point = (int(cell.center[0]), int(cell.center[1]))
        for _attempt in range(3):
            self.window.focus()
            self.op.right_click(*point)
            self.op.wait(0.9)
            menu_window = _context_menu()
            if menu_window is not None:
                return FillSurfaceMenu.from_window(self.dialog, menu_window,
                                                   point)
            self.op.wait(0.4)
        raise LookupError("Fill Surface continuity context menu did not open")

    def continuity_menu(self, index: int) -> list[str]:
        menu = self._open_cell_menu(index)
        items = []
        for raw in menu.items:
            normalised = _continuity_text(raw)
            items.append(normalised if normalised is not None
                         else raw.strip())
        menu.close()
        return items

    def set_continuity(self, index: int, continuity: str) -> None:
        canonical = _canonical(continuity, FILL_SURFACE_CONTINUITIES)
        if canonical is None:
            raise ValueError("unknown Fill Surface continuity: %r" % continuity)
        menu = self._open_cell_menu(index)
        menu.choose(canonical)
        self.op.wait(0.8)

    def delete_row(self, index: int) -> None:
        menu = self._open_cell_menu(index)
        menu.choose("Delete")
        self.op.wait(0.8)


class FillSurfaceSettings(_TrimPart):
    """The ``Settings`` group."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        super().__init__(dialog)
        self.fold = FillSurfaceFold(
            dialog, "Settings",
            ("Patch into Part", "Default Edge Continuity", "G0 Tolerance"))
        self.patch_into_part = FillSurfaceCheck(dialog, "Patch into Part")
        self.default_edge_continuity = FillSurfaceChoice(
            dialog, "Default Edge Continuity",
            FILL_SURFACE_EDGE_CONTINUITIES)
        self.g0_tolerance = FillSurfaceValue(
            dialog, "G0 Tolerance",
            aliases=("G0 Tolerance", "GO Tolerance", "G0 Toleranc",
                     "G0Tolerance", "G0 Tolerance (mm)"))

    def expand(self) -> None:
        self.fold.expand()
        self.op.wait(0.3)

    def collapse(self) -> None:
        self.fold.collapse()
        self.op.wait(0.3)

    def expanded(self) -> bool:
        return self.fold.expanded()

    def set_continuity(self, value: str) -> None:
        self.default_edge_continuity.set_mode(value)

    def values(self) -> dict:
        self.expand()

        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {
            "patch_into_part": safe(self.patch_into_part.checked),
            "default_edge_continuity":
                safe(self.default_edge_continuity.mode),
            "g0_tolerance": safe(self.g0_tolerance.value),
        }


class FillSurfaceFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        line = self.find("Preview")
        return _teal_box_checked(self.op, self.window, line)

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        self.window.focus()
        self.op.click(self.window.rect.x + 20, self._row_y(line))
        self.op.move(900, 950)
        self.op.wait(0.9)

    def _wait_busy(self, timeout: float = 30.0) -> None:
        start = time.time()
        self.op.wait(0.8)
        while time.time() - start < timeout:
            busy = any(w.process == "ugraf.exe"
                       and w.title.strip() == "Work in Progress"
                       for w in windows())
            if not busy:
                break
            self.op.wait(0.4)
        self.op.wait(0.5)

    def apply(self) -> None:
        self._button("Apply", settle=0.6)
        self._wait_busy()

    def ok(self) -> None:
        self._button("OK", settle=0.6)
        self._wait_busy()
        self.op.wait(0.5)


class FillSurfaceDialogOptions:
    """Title-bar gear menu, Dialog Options submenu and Help / Close icons."""

    def __init__(self, dialog: "FillSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> FillSurfaceMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        known = {_label_key(name) for name in FILL_SURFACE_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset",
                      "help", "help(f1)", "f1"})
        for _attempt in range(5):
            self.op.wait(0.3)
            menu_windows = _context_menus()
            if menu_windows:
                lines = []
                for menu_window in menu_windows:
                    lines.extend(self.op.ocr(window=menu_window))
                chosen = [item for item in lines
                          if _label_key(item.text) in known
                          or "dialogoption" in _label_key(item.text)
                          or _label_key(item.text).startswith("ialogoption")]
                if chosen:
                    return FillSurfaceMenu(self.dialog, window.rect.y,
                                           chosen, point)
            self.op.wait(0.2)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in FILL_SURFACE_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "f1"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 260
                 and window.rect.y + 18 <= item.y <= window.rect.y + 380
                 and (_label_key(item.text) in known
                      or "dialogoption" in _label_key(item.text))]
        if not popup:
            raise LookupError("Fill Surface Dialog Options menu did not open")
        return FillSurfaceMenu(self.dialog, window.rect.y, popup, point)

    def items(self) -> list[str]:
        menu = self.open_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def style(self) -> str:
        self._rebind()
        return "More" if self.dialog.window.rect.height >= 300 else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Fill Surface dialog style: %r" % style)
        wanted = "Fill Surface (%s)" % match
        menu = None
        for _attempt in range(4):
            menu = self.open_menu()
            if any(_label_key(item) == _label_key(wanted)
                   for item in menu.items):
                break
            # The style toggles live in the Dialog Options submenu: hover the
            # header to unfold the submenu, then re-read the popup window.
            header = next((item for item in menu._lines
                           if _label_key(item.text) == "dialogoptions"), None)
            if header is not None:
                self.op.move(int(header.center[0]) - 20,
                             int(header.center[1]))
                self.op.wait(1.0)
                menu_windows = _context_menus()
                if menu_windows:
                    menu = FillSurfaceMenu.from_windows(
                        self.dialog, menu_windows, (0, 0))
                    if any(_label_key(item) == _label_key(wanted)
                           for item in menu.items):
                        break
            menu.close()
            self.op.wait(0.5)
            menu = None
        if menu is None or not any(_label_key(item) == _label_key(wanted)
                                   for item in menu.items):
            raise LookupError("Fill Surface style %r not found in the menu"
                              % match)
        try:
            menu.choose(wanted)
        except LookupError:
            menu.close()
            raise
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_label_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _label_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> TrimFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window("Save Favorite As", exact=True,
                                      timeout=1.5)
        except LookupError:
            return None
        return FillSurfaceFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> "FillSurfaceFavoriteDialog":
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window("Save Favorite As", exact=True, timeout=3.0)
        return FillSurfaceFavoriteDialog(self.dialog, win)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def _title_lines(self) -> list["OcrLine"]:
        self._rebind()
        rect = self.dialog.window.rect
        lines = self.dialog.read_lines()
        return [item for item in lines if item.y <= rect.y + 28
                and item.x > rect.x + rect.width // 2]

    def close_titlebar(self) -> None:
        line = next((item for item in sorted(self._title_lines(),
                                             key=lambda i: i.x)
                     if item.text.strip() in ("X", "x", "×", "✕")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 18, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def help_titlebar(self) -> None:
        line = next((item for item in self._title_lines()
                     if item.text.strip() in ("?", "？")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 42, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(1.0)

    def undo_titlebar(self) -> None:
        """Click the title-bar undo/reset icon (left of Help)."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 72,
                      window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def close(self) -> None:
        self.close_titlebar()


class FillSurfaceFavoriteDialog(_TrimPart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "FillSurfaceDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        self.dialog.refresh()

    def field_line(self, label: str):
        wanted = _label_key(label)
        for _attempt in range(4):
            lines = self.lines()
            matches = [item for item in lines
                       if _label_key(item.text) == wanted]
            if not matches and wanted == "description":
                matches = [item for item in lines
                           if "descrip" in _label_key(item.text)]
            if matches:
                return sorted(matches, key=lambda item: (item.y, item.x))[0]
            self.op.wait(0.35)
        raise LookupError("favorite field %r not found" % label)

    def _fill(self, label: str, text: str) -> None:
        line = self.field_line(label)
        self.window.focus()
        self.op.click(self.window.rect.x + 200, self._row_y(line))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(text)
        self.op.wait(0.2)

    def set_name(self, text: str) -> None:
        self._fill("Name", text)

    def set_description(self, text: str) -> None:
        self._fill("Description", text)

    def level(self) -> str | None:
        lines = self.lines()
        label = self.field_line("Level")
        value = self._value_line(label, lines=lines)
        return value.text.strip() if value is not None else None

    def level_menu(self) -> list[str]:
        label = self.field_line("Level")
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 18,
                      self._row_y(label))
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        menu = _context_menu()
        if menu is not None:
            return FillSurfaceMenu.from_window(self.dialog, menu,
                                               (0, 0)).items
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and label.y + 8 <= item.y <= label.y + 90]
        return [item.text.strip() for item in popup]

    def set_level(self, name: str) -> None:
        label = self.field_line("Level")
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 self._row_y(label))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        menu = _context_menu()
        if menu is not None:
            FillSurfaceMenu.from_window(self.dialog, menu, point).choose(name)
            return
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and label.y + 8 <= item.y <= label.y + 90]
        FillSurfaceMenu(self.dialog, label.y, popup, point).choose(name)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class FillSurfaceDialog:
    """The whole NX Fill Surface dialog and its group objects."""

    TITLE = "Fill Surface"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.boundary = FillSurfaceBoundary(self)
        self.shape_control = FillSurfaceShapeControl(self)
        self.settings = FillSurfaceSettings(self)
        self.footer = FillSurfaceFooter(self)
        self.dialog_options = FillSurfaceDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "FillSurfaceDialog":
        """Return the open Fill Surface dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Fill Surface")
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Fill Surface dialog did not appear")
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
            raise LookupError("Fill Surface label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def alerts_text(self) -> str | None:
        """Return the text of an NX alert box raised by the dialog, if any."""
        for window in windows():
            if (window.process == "ugraf.exe"
                    and window.title.strip() == self.TITLE
                    and window.rect.width < 400
                    and window.rect.height < 200):
                return " ".join(item.text for item in self.op.ocr(window=window))
        return None

    def dismiss_alert(self) -> bool:
        """Click OK on an NX alert box raised by the dialog."""
        for window in windows():
            if (window.process == "ugraf.exe"
                    and window.title.strip() == self.TITLE
                    and window.rect.width < 400
                    and window.rect.height < 200):
                line = next((item for item in self.op.ocr(window=window)
                             if item.text.strip() == "OK"), None)
                if line is not None:
                    self.op.click(line.center[0], line.center[1])
                    self.op.wait(0.6)
                    return True
        return False

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> FillSurfaceMenu:
        return self.dialog_options.open_menu()

    def style(self) -> str:
        return self.dialog_options.style()

    def set_style(self, style: str) -> str:
        return self.dialog_options.set_style(style)

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self) -> TrimFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> FillSurfaceFavoriteDialog:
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

    def close(self) -> None:
        self.dialog_options.close()

    # -------------------------------------------------------------- helpers
    def select_curve(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.boundary.select_at(x, y, settle=settle)

    def set_method(self, method: str) -> None:
        self.shape_control.method.set_mode(method)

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


def open_fill_surface(op: "NXOperator", *, timeout: float = 3.0) -> FillSurfaceDialog:
    """Open the NX 2606 Fill Surface dialog and return it."""
    return FillSurfaceDialog.open(op, timeout=timeout)
