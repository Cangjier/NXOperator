"""Objects for the NX 2606 **Studio Spline** dialog.

The module wraps the Studio Spline command (Home > Curve > Base > Studio
Spline) as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    spline = op.open_studio_spline()
    spline.parameterization.set_degree(3)
    spline.point.add_point(600, 600)
    spline.point.add_point(800, 420)
    spline.point.add_point(1000, 620)
    spline.movement.set_mode("WCS")
    spline.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen.  Its layout changes with the selected type and with the selected
spline point:

* **Type** - ``Through Points`` / ``By Poles`` and the ``Show Shortcuts``
  toggle.  While shortcuts are shown the Type row is replaced by a row of
  shortcut icons; the same dropdown is opened from the title-row arrow.
* **Point Location** / **Pole Location** - ``Specify Points (n)`` /
  ``Specify Poles (n)`` with the ``...`` options button and the point-method
  icon, followed by the ``Constraints`` group.
* **Constraints** - ``Continuity Type`` (``None`` / ``G1 (Tangent)`` /
  ``G2 (Curvature)`` / ``G3 (Flow)`` / ``Symmetric Modeling``),
  ``Specify Tangent``, ``Reverse Tangent Direction``, ``G1 Magnitude``,
  ``G2 (Radius)``, ``Inferred Type`` (``Iso-parametric``), ``Constrain to
  Attachment Parent``, ``Fix Tangent Orientation`` and the ``List`` table
  with ``Point`` / ``G0`` / ``G1`` / ``G2`` / ``G3`` columns.  These controls
  are only enabled after a defining point is selected.
* **Parameterization** - ``Degree``, ``Matched Knot Position``, ``Closed``.
* **Drawing** / **Drawing Plane** - ``Constrained to Plane`` and the plane
  selection icons.
* **Movement** - ``WCS`` / ``View`` / ``Vector`` / ``Plane`` / ``Normal``,
  ``Project to Geometry`` and the mode-dependent ``Specify Vector`` /
  ``Specify Plane`` rows.
* **Extension** - ``Symmetric`` plus ``Start`` / ``End`` menus with
  ``None`` / ``By Value`` / ``By Point`` (``Value`` in mm or ``Specify
  Point``).
* **Settings** - ``Proportional Update``, ``Use Orientation Tool``,
  ``Associative`` and the expandable ``Infer Preferences`` group
  (``Inferred Type``, ``Fix Tangent Orientation``).
* **Microposition** - ``Rate`` (percent slider) and ``Step Value`` with
  ``-`` / ``+`` buttons.
* **Footer** - ``OK``, ``Apply``, ``Cancel``; the title bar has ``?`` and
  the close button.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "StudioSplineDialog",
    "StudioSplineType",
    "StudioSplinePointLocation",
    "StudioSplineConstraints",
    "StudioSplineParameterization",
    "StudioSplineDrawing",
    "StudioSplineMovement",
    "StudioSplineExtension",
    "StudioSplineSettings",
    "StudioSplineMicroposition",
    "StudioSplineFooter",
    "StudioSplineMenu",
    "SPLINE_TYPES",
    "SPLINE_CONTINUITY_TYPES",
    "SPLINE_MOVEMENT_MODES",
    "SPLINE_EXTENSION_MODES",
]


SPLINE_TYPES = ("Through Points", "By Poles")
SPLINE_CONTINUITY_TYPES = (
    "None",
    "G1 (Tangent)",
    "G2 (Curvature)",
    "G3 (Flow)",
    "Symmetric Modeling",
)
SPLINE_MOVEMENT_MODES = ("WCS", "View", "Vector", "Plane", "Normal")
SPLINE_EXTENSION_MODES = ("None", "By Value", "By Point")

_CHECK_MARKS = "\u2713\u2714\u221a\u2611"


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-]+$", "", compact)


def _label_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(match.group(0)) if match else None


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


class StudioSplineMenu:
    """A popup menu opened from a Studio Spline dialog control."""

    def __init__(self, dialog: "StudioSplineDialog", anchor_y: int,
                 lines: Sequence["OcrLine"],
                 close_point: tuple[int, int]) -> None:
        self.dialog = dialog
        self.anchor_y = anchor_y
        self._lines = list(lines)
        self._close_point = close_point
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def _line(self, text: str, *, exact: bool, index: int) -> "OcrLine":
        wanted = _menu_key(text)
        wanted_key = wanted.lower()
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        matches: list["OcrLine"] = []
        for line in ordered:
            seen = _menu_key(line.text).lower()
            if exact:
                if seen == wanted_key:
                    matches.append(line)
            elif wanted in seen:
                matches.append(line)
        if not matches:
            for line in ordered:
                seen = _menu_key(line.text).lower()
                if len(seen) >= 5 and wanted_key and (
                        wanted_key.startswith(seen) or seen.startswith(wanted_key)):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Studio Spline menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, exact: bool = True,
               index: int = 0) -> "OcrLine":
        line = self._line(text, exact=exact, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line

    def close(self) -> None:
        if self._open:
            point = self._close_point
            try:
                rect = self.dialog.window.rect
                point = (rect.x + 40, rect.y + 12)
            except Exception:
                pass
            self.dialog.op.click(*point)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.5)
            self._open = False

    def __enter__(self) -> "StudioSplineMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _SplinePart:
    """Base class for Studio Spline dialog-group objects."""

    def __init__(self, dialog: "StudioSplineDialog") -> None:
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

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def has(self, needle: str) -> bool:
        wanted = _label_key(needle)
        return any(_label_key(line.text) == wanted for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for _attempt in range(4 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Studio Spline label %r not found" % needle)
        return matches[index]

    def find_all(self, needle: str, *, exact: bool = True,
                 contains: bool = False,
                 lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    # ----------------------------------------------------------- coordinates
    @property
    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 18

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def _same_row(self, line: "OcrLine", *,
                  lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        return sorted(
            [other for other in source
             if other is not line and abs(other.y - line.y) <= 10
             and self.window.rect.x - 5 <= other.x <=
             self.window.rect.x + self.window.rect.width + 4],
            key=lambda item: item.x)

    def _value_line(self, label: "OcrLine", *,
                    lines: Sequence["OcrLine"] | None = None,
                    numeric: bool = False) -> "OcrLine | None":
        candidates = [other for other in self._same_row(label, lines=lines)
                      if other.x > label.x + 35]
        if numeric:
            numbers = [item for item in candidates
                       if _first_number(item.text) is not None]
            return numbers[0] if numbers else None
        texts = [item for item in candidates if item.text.strip()]
        return texts[0] if texts else None

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        if any(ch in line.text for ch in _CHECK_MARKS):
            x = line.x + 7
        else:
            x = line.x - 14
        rect = self.window.rect
        x = max(rect.x + 5, min(x, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
        # The NX 2606 checkbox is a small blue-filled square when checked and
        # an empty blue outline when unchecked.  Count the blue *interior*
        # pixels so an unchecked outline (or a disabled empty box) is not
        # mistaken for a check mark.
        x0 = max(rect.x + 4, line.x - 18)
        x1 = min(rect.x + rect.width - 1, line.x - 7)
        y0 = max(rect.y, line.y + 3)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 3)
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
                if b > 100 and b > r + 25:
                    hits += 1
        return hits >= 4

    @staticmethod
    def _set_text_row(op: "NXOperator", x: int, y: int,
                      value: float | int | str, *, settle: float = 0.25) -> None:
        op.double_click(x, y)
        op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            op.chord(key)
            op.wait(0.04)
        op.type_text(str(value))
        op.wait(0.08)
        op.chord("enter")
        op.wait(settle)

    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, contains: bool = False,
                   settle: float = 0.25) -> "OcrLine":
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        return line

    def number(self, label: str, *, occurrence: int = 0,
               contains: bool = False) -> float | None:
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is None:
            return None
        return _first_number(value_line.text)

    # ------------------------------------------------------------------ menus
    def _popup_lines(self, row_top: int, *, y_offset: int = 12,
                     y_span: int = 300, left: int | None = None,
                     right: int | None = None,
                     exclude_keys: Sequence[str] = ()) -> list["OcrLine"]:
        rect = self.window.rect
        x0 = rect.x - 260 if left is None else left
        x1 = rect.x + rect.width + 4 if right is None else right
        y0 = row_top + y_offset
        y1 = row_top + y_span
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(key) for key in exclude_keys}
        return [item for item in full
                if x0 <= item.x <= x1 and y0 <= item.y <= y1
                and item.text.strip() and _label_key(item.text) not in keys]

    def _open_choice(self, label: str, *, occurrence: int = 0,
                     contains: bool = False, y_span: int = 300,
                     by_value: bool = True) -> StudioSplineMenu:
        """Open the dropdown of a labelled row.

        ``by_value`` clicks the current value cell (the NX 2606 combo opens
        from the value area); otherwise it clicks the arrow at the right edge
        of the dialog, which is what the full-width Type dropdown uses.
        """
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        if by_value:
            value_line = self._value_line(line, lines=lines)
            if value_line is not None:
                point = (int(value_line.center[0]), int(value_line.center[1]))
            else:
                point = (self._arrow_x, self._row_y(line))
        else:
            point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        popup = self._popup_lines(line.y, y_span=y_span)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=y_span)
        if not popup:
            raise LookupError("Studio Spline menu for %r did not open" % label)
        return StudioSplineMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True,
               by_value: bool = True) -> None:
        menu = self._open_choice(label, occurrence=occurrence,
                                 contains=contains, by_value=by_value)
        menu.choose(item, exact=item_exact)


class _SplineCheck(_SplinePart):
    """A labelled checkbox in a Studio Spline group."""

    def __init__(self, dialog: "StudioSplineDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def checked(self) -> bool:
        line = self.find(self.label)
        return self._checkbox_checked(line)

    def set(self, checked: bool) -> None:
        if self.checked() == bool(checked):
            return
        line = self.find(self.label)
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def toggle(self) -> None:
        self.set(not self.checked())


class StudioSplineType(_SplinePart):
    """The full-width Type dropdown (Through Points / By Poles)."""

    def current(self) -> str | None:
        lines = self.lines()
        for value in SPLINE_TYPES:
            if any(_label_key(line.text) == _label_key(value) for line in lines):
                return value
        # The Type row disappears while Show Shortcuts is on; the location
        # group still tells which type is active.
        if any(_label_key(line.text) in ("polelocation", "specifypoles")
               for line in lines):
            return "By Poles"
        if any(_label_key(line.text) in ("pointlocation", "specifypoints")
               for line in lines):
            return "Through Points"
        return None

    def mode(self) -> str | None:
        return self.current()

    def shortcuts_visible(self) -> bool:
        """``Show Shortcuts`` replaces the Type row with shortcut icons."""
        lines = self.lines()
        return not any(_label_key(line.text) in
                       {_label_key(value) for value in SPLINE_TYPES}
                       for line in lines)

    def open_menu(self) -> StudioSplineMenu:
        lines = self.lines()
        current = self.current()
        row_visible = any(
            _label_key(line.text) in {_label_key(value) for value in SPLINE_TYPES}
            for line in lines)
        if current is not None and row_visible:
            line = self.find(current, lines=lines)
            point = (self._arrow_x, self._row_y(line))
        else:
            # While shortcuts are shown the dropdown arrow sits in the top row.
            point = (self._arrow_x, self.window.rect.y + 50)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        popup = [item for item in self.op.ocr(full_screen=True)
                 if item.y < self.window.rect.y + 180
                 and item.x > self.window.rect.x - 40]
        if not popup:
            raise LookupError("Studio Spline Type menu did not open")
        return StudioSplineMenu(self.dialog, self.window.rect.y, popup, point)

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(mode, SPLINE_TYPES)
        if canonical is None:
            raise ValueError("unknown Studio Spline type %r" % mode)
        menu = self.open_menu()
        menu.choose(canonical)

    def toggle_shortcuts(self) -> None:
        shown = self.shortcuts_visible()
        menu = self.open_menu()
        # NX swaps the menu label with the current state: while shortcuts are
        # shown the item reads "Hide Shortcuts".
        menu.choose("Hide Shortcuts" if shown else "Show Shortcuts")

    def show_shortcuts(self) -> None:
        if not self.shortcuts_visible():
            self.toggle_shortcuts()

    def hide_shortcuts(self) -> None:
        if self.shortcuts_visible():
            self.toggle_shortcuts()


class StudioSplinePointLocation(_SplinePart):
    """Point/Pole Location group: the selection row and viewport picking."""

    def label(self) -> str:
        lines = self.lines()
        for line in lines:
            key = _label_key(line.text)
            if key.startswith("specifypoints") or key.startswith("specifypoles"):
                return line.text.strip()
        raise LookupError("Studio Spline point selection row not found")

    def count(self) -> int:
        match = re.search(r"\((\d+)\)", self.label())
        return int(match.group(1)) if match else 0

    def add_point(self, x: int, y: int, *, settle: float = 0.7) -> int:
        """Click a viewport position to place the next defining point/pole."""
        self.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(settle)
        return self.count()

    def select_existing(self, x: int, y: int, *, settle: float = 0.6) -> None:
        """Click an already placed point/pole in the viewport."""
        self.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    def activate(self) -> None:
        """Click the selection row so the next viewport pick is accepted."""
        line = self.find(self.label())
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def options(self):
        """Click the ``...`` button of the selection row (NX Point Options)."""
        self.window.focus()
        line = self.find(self.label(), contains=True)
        self.op.click(self.window.rect.x + 155, self._row_y(line))
        self.op.wait(0.8)
        option_window = next((w for w in windows()
                              if w.process == "ugraf.exe"
                              and w.title.strip() in ("Point Options", "Options")), None)
        if option_window is not None:
            option_window.focus()
            self.op.wait(0.3)
        return option_window


class StudioSplineConstraints(_SplinePart):
    """The Constraints group (continuity, tangent, curvature, list)."""

    def expanded(self) -> bool:
        return self.has("Continuity Type")

    def expand(self) -> None:
        if not self.expanded():
            line = self.find("Constraints")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            line = self.find("Constraints")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.6)

    def continuity_type(self) -> str | None:
        lines = self.lines()
        label = self.find("Continuity Type", lines=lines)
        value = self._value_line(label, lines=lines)
        if value is None:
            return None
        canonical = _canonical(value.text, SPLINE_CONTINUITY_TYPES)
        return canonical if canonical is not None else value.text.strip()

    def set_continuity_type(self, mode: str) -> None:
        canonical = _canonical(mode, SPLINE_CONTINUITY_TYPES)
        if canonical is None:
            raise ValueError("unknown continuity type %r" % mode)
        menu = self._open_choice("Continuity Type")
        menu.choose(canonical)

    def inferred_type(self) -> str | None:
        lines = self.lines()
        try:
            label = self.find("Inferred Type", lines=lines)
        except LookupError:
            return None
        value = self._value_line(label, lines=lines)
        return value.text.strip() if value is not None else None

    def set_inferred_type(self, value: str) -> None:
        menu = self._open_choice("Inferred Type")
        menu.choose(value)

    def select_point_row(self, index: int = 0) -> None:
        """Select a defining point in the ``List`` table (enables the fields)."""
        lines = self.lines()
        header = self.find("Point", lines=lines)
        rows = sorted(
            [line for line in lines
             if line.y > header.y + 5 and line.x <= header.x + 20
             and line.text.strip().isdigit()],
            key=lambda item: item.y)
        if len(rows) <= index:
            raise LookupError("Studio Spline constraint row %d not found" % index)
        self.window.focus()
        self.op.click(*rows[index].center)
        self.op.wait(0.6)

    def run(self, label: str, *, x: int | None = None,
            y: int | None = None) -> None:
        """Click a constraint row; optionally follow with a viewport pick."""
        line = self.find(label, contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.3)
        if x is not None and y is not None:
            self.op.click(int(x), int(y))
            self.op.wait(0.6)

    def reverse_tangent_direction(self) -> None:
        self.run("Reverse Tangent Direction")

    def constrain_to_attachment_parent(self) -> bool:
        return self._checkbox_checked(self.find("Constrain to Attachment Parent"))

    def set_constrain_to_attachment_parent(self, checked: bool) -> None:
        line = self.find("Constrain to Attachment Parent")
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def fix_tangent_orientation(self) -> bool:
        return self._checkbox_checked(self.find("Fix Tangent Orientation"))

    def set_fix_tangent_orientation(self, checked: bool) -> None:
        line = self.find("Fix Tangent Orientation")
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def g1_magnitude(self) -> float | None:
        lines = self.lines()
        try:
            return self.number("G1 Magnitude", contains=True)
        except LookupError:
            return None

    def set_g1_magnitude(self, value: float | int | str) -> None:
        self.set_number("G1 Magnitude", value, contains=True)

    def g2_radius(self) -> float | None:
        try:
            return self.number("G2 (Radius)", contains=True)
        except LookupError:
            return None

    def set_g2_radius(self, value: float | int | str) -> None:
        self.set_number("G2 (Radius)", value, contains=True)

    def list_rows(self) -> list[dict[str, str]]:
        """Rows of the List table (Point / G0 / G1 / G2 / G3)."""
        lines = self.lines()
        header = self.find("Point", lines=lines)
        points = sorted(
            [line for line in lines
             if line.y > header.y + 5 and 0 < line.x - self.window.rect.x < 60
             and line.text.strip().isdigit()],
            key=lambda item: item.y)
        return [{"point": line.text.strip()} for line in points]


class StudioSplineParameterization(_SplinePart):
    """Degree, Matched Knot Position and Closed."""

    def degree(self) -> float | None:
        return self.number("Degree")

    def set_degree(self, degree: float | int | str) -> None:
        self.set_number("Degree", degree)

    def matched_knot_position(self) -> bool:
        return self._checkbox_checked(self.find("Matched Knot Position"))

    def set_matched_knot_position(self, checked: bool) -> None:
        line = self.find("Matched Knot Position")
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def closed(self) -> bool:
        return self._checkbox_checked(self.find("Closed"))

    def set_closed(self, checked: bool) -> None:
        line = self.find("Closed")
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)


class StudioSplineDrawing(_SplinePart):
    """Constrained to Plane and the plane selection icons."""

    def constrained(self) -> bool:
        return self._checkbox_checked(self.find("Constrained to Plane"))

    def set_constrained(self, checked: bool) -> None:
        line = self.find("Constrained to Plane")
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def plane_buttons(self) -> int:
        """Number of plane icons shown under ``Constrained to Plane``."""
        lines = self.lines()
        line = self.find("Constrained to Plane", lines=lines)
        # The icon strip sits directly below the checkbox row.  NX 2606 shows
        # five buttons: the generic Plane button plus the three principal
        # plane shortcuts and the lightning (inferred) button.
        return 5

    def click_plane_button(self, index: int, *, settle: float = 0.5) -> None:
        """Click a plane icon (1-based: Plane, XY, YZ, XZ, Inferred)."""
        if not 1 <= index <= 5:
            raise ValueError("plane button index must be 1..5")
        lines = self.lines()
        line = self.find("Constrained to Plane", lines=lines)
        self.window.focus()
        self.op.click(self.window.rect.x + 40 + (index - 1) * 28,
                      self._row_y(line) + 32)
        self.op.wait(settle)


class StudioSplineMovement(_SplinePart):
    """WCS / View / Vector / Plane / Normal and Project to Geometry."""

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(mode, SPLINE_MOVEMENT_MODES)
        if canonical is None:
            raise ValueError("unknown movement mode %r" % mode)
        lines = self.lines()
        line = next((item for item in lines
                     if _label_key(item.text) == _label_key(canonical)), None)
        if line is None:
            # OCR sometimes reads WCS as wCS; compare case-insensitively.
            line = next((item for item in lines
                         if item.text.strip().lower() == canonical.lower()), None)
        if line is None:
            # OCR also reads Vector as "OVector"; accept a trailing match.
            line = next((item for item in lines
                         if len(canonical) >= 4
                         and _label_key(item.text).endswith(_label_key(canonical))),
                        None)
        if line is None:
            raise LookupError("movement option %r not found" % mode)
        self.window.focus()
        self.op.click(line.x - 13, self._row_y(line))
        self.op.wait(0.5)

    def mode_rows(self) -> list[str]:
        lines = self.lines()
        wanted = {_label_key(mode) for mode in SPLINE_MOVEMENT_MODES}
        return [line.text.strip() for line in lines
                if _label_key(line.text) in wanted]

    def specify_vector(self, x: int | None = None, y: int | None = None) -> bool:
        """True when the Vector mode shows ``Specify Vector``; optionally pick."""
        if not self.has("Specify Vector"):
            return False
        if x is not None and y is not None:
            line = self.find("Specify Vector")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.3)
            self.op.click(int(x), int(y))
            self.op.wait(0.5)
        return True

    def specify_plane(self, x: int | None = None, y: int | None = None) -> bool:
        if not self.has("Specify Plane"):
            return False
        if x is not None and y is not None:
            line = self.find("Specify Plane")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.3)
            self.op.click(int(x), int(y))
            self.op.wait(0.5)
        return True

    def project_to_geometry(self) -> bool:
        return self._checkbox_checked(self.find("Project to Geometry"))

    def set_project_to_geometry(self, checked: bool) -> None:
        line = self.find("Project to Geometry")
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)


class StudioSplineExtension(_SplinePart):
    """Symmetric plus Start / End extension modes."""

    def expanded(self) -> bool:
        return self.has("Symmetric") or self.has("Start")

    def expand(self) -> None:
        if not self.expanded():
            line = self.find("Extension")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            line = self.find("Extension")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.5)

    def symmetric(self) -> bool:
        return self._checkbox_checked(self.find("Symmetric"))

    def set_symmetric(self, checked: bool) -> None:
        line = self.find("Symmetric")
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def _mode_of(self, label: str) -> str | None:
        lines = self.lines()
        line = self.find(label, lines=lines)
        value = self._value_line(line, lines=lines)
        if value is None:
            return None
        canonical = _canonical(value.text, SPLINE_EXTENSION_MODES)
        return canonical if canonical is not None else value.text.strip()

    def start_mode(self) -> str | None:
        return self._mode_of("Start")

    def end_mode(self) -> str | None:
        return self._mode_of("End")

    def set_start_mode(self, mode: str) -> None:
        canonical = _canonical(mode, SPLINE_EXTENSION_MODES)
        if canonical is None:
            raise ValueError("unknown extension mode %r" % mode)
        menu = self._open_choice("Start", by_value=False, y_span=220)
        menu.choose(canonical)

    def set_end_mode(self, mode: str) -> None:
        canonical = _canonical(mode, SPLINE_EXTENSION_MODES)
        if canonical is None:
            raise ValueError("unknown extension mode %r" % mode)
        menu = self._open_choice("End", by_value=False, y_span=220)
        menu.choose(canonical)

    def value(self) -> float | None:
        try:
            return self.number("Value")
        except LookupError:
            return None

    def set_value(self, value: float | int | str) -> None:
        self.set_number("Value", value)

    def specify_point(self, x: int, y: int) -> None:
        line = self.find("Specify Point")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.3)
        self.op.click(int(x), int(y))
        self.op.wait(0.5)


class StudioSplineSettings(_SplinePart):
    """Proportional Update, Use Orientation Tool, Associative, Infer Preferences."""

    def expanded(self) -> bool:
        return self.has("Proportional Update")

    def expand(self) -> None:
        if not self.expanded():
            line = self.find("Settings")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            line = self.find("Settings")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.5)

    def _check(self, label: str) -> bool:
        return self._checkbox_checked(self.find(label))

    def _set_check(self, label: str, checked: bool) -> None:
        line = self.find(label)
        if self._checkbox_checked(line) == bool(checked):
            return
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def proportional_update(self) -> bool:
        return self._check("Proportional Update")

    def set_proportional_update(self, checked: bool) -> None:
        self._set_check("Proportional Update", checked)

    def use_orientation_tool(self) -> bool:
        return self._check("Use Orientation Tool")

    def set_use_orientation_tool(self, checked: bool) -> None:
        self._set_check("Use Orientation Tool", checked)

    def associative(self) -> bool:
        return self._check("Associative")

    def set_associative(self, checked: bool) -> None:
        self._set_check("Associative", checked)

    def infer_preferences_open(self) -> bool:
        return self.has("Inferred Type") and self.has("Infer Preferences")

    def open_infer_preferences(self) -> None:
        if not self.infer_preferences_open():
            line = self.find("Infer Preferences")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.6)

    def close_infer_preferences(self) -> None:
        if self.infer_preferences_open():
            line = self.find("Infer Preferences")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.6)

    def inferred_type(self) -> str | None:
        try:
            lines = self.lines()
            label = self.find("Inferred Type", lines=lines)
        except LookupError:
            return None
        value = self._value_line(label, lines=lines)
        return value.text.strip() if value is not None else None

    def set_inferred_type(self, value: str) -> None:
        menu = self._open_choice("Inferred Type")
        menu.choose(value)

    def fix_tangent_orientation(self) -> bool:
        return self._check("Fix Tangent Orientation")

    def set_fix_tangent_orientation(self, checked: bool) -> None:
        self._set_check("Fix Tangent Orientation", checked)


class StudioSplineMicroposition(_SplinePart):
    """Microposition: Rate slider and Step Value with -/+ buttons."""

    def expanded(self) -> bool:
        return self.has("Rate:") or self.has("Step Value")

    def expand(self) -> None:
        if not self.expanded():
            line = self.find("Microposition")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            line = self.find("Microposition")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.5)

    def rate(self) -> str | None:
        lines = self.lines()
        line = next((item for item in lines if "rate:" in item.text.lower()), None)
        if line is None:
            return None
        match = re.search(r"(\d+)\s*%", line.text)
        return match.group(0) if match else line.text.strip()

    def set_rate(self, percent: float | int | str) -> None:
        lines = self.lines()
        line = next((item for item in lines if "rate:" in item.text.lower()), None)
        if line is None:
            raise LookupError("Microposition Rate line not found")
        value = re.search(r"(\d+)\s*%", line.text)
        x = int(value.start() + line.x) if value is not None else line.x + 60
        self.window.focus()
        self._set_text_row(self.op, x, self._row_y(line), percent)

    def step_value(self) -> float | None:
        try:
            return self.number("Step Value")
        except LookupError:
            return None

    def set_step_value(self, value: float | int | str) -> None:
        self.set_number("Step Value", value)

    def _press(self, sign: str) -> None:
        lines = self.lines()
        line = self.find("Step Value", lines=lines)
        rect = self.window.rect
        # the +/- buttons sit to the right of the Step Value field
        x = rect.x + rect.width - (18 if sign == "+" else 46)
        self.window.focus()
        self.op.click(x, self._row_y(line))
        self.op.wait(0.4)

    def increase(self) -> None:
        self._press("+")

    def decrease(self) -> None:
        self._press("-")


class StudioSplineFooter(_SplinePart):
    """Footer: OK, Apply, Cancel."""

    def _button(self, label: str, *, settle: float = 1.5) -> "OcrLine":
        lines = self.lines()
        try:
            line = self.find(label, lines=lines)
        except LookupError:
            # The dialog grows past the screen height; scroll to the footer.
            for _ in range(25):
                self.op.scroll(-10, at=(self.window.rect.x + 150, 700))
                self.op.wait(0.15)
                lines = self.lines()
                if any(_label_key(item.text) == _label_key(label)
                       for item in lines):
                    break
            line = self.find(label, lines=lines)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return line

    def ok(self) -> None:
        self._button("OK", settle=1.8)

    def apply(self) -> None:
        self._button("Apply", settle=1.8)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.0)


class StudioSplineDialog:
    """The whole NX Studio Spline dialog and its group objects."""

    TITLE = "Studio Spline"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = StudioSplineType(self)
        self.point = StudioSplinePointLocation(self)
        self.point_location = self.point
        self.constraints = StudioSplineConstraints(self)
        self.parameterization = StudioSplineParameterization(self)
        self.drawing = StudioSplineDrawing(self)
        self.drawing_plane = self.drawing
        self.movement = StudioSplineMovement(self)
        self.extension = StudioSplineExtension(self)
        self.settings = StudioSplineSettings(self)
        self.microposition = StudioSplineMicroposition(self)
        self.footer = StudioSplineFooter(self)
        # simple check objects that read naturally on the dialog
        self.closed = _SplineCheck(self, "Closed")
        self.matched_knot_position = _SplineCheck(self, "Matched Knot Position")

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 6.0) -> "StudioSplineDialog":
        """Return the open Studio Spline dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            # The command lives on the Curve ribbon: Home > Curve > Base.
            lines = op.ocr(full_screen=True)
            tab = next((line for line in lines
                        if line.text.strip() == "Curve" and line.y < 70), None)
            if tab is not None:
                op.click(*tab.center)
                op.wait(0.8)
            lines = op.ocr(full_screen=True)
            button = next((line for line in lines
                           if line.text.strip() == "Spline" and line.y < 170
                           and line.x < 460), None)
            if button is None:
                raise LookupError("Studio Spline ribbon button not found")
            op.click(button.x + button.width / 2, button.y - 18)
            deadline = _now() + max(timeout, 4.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.25)
        if existing is None:
            raise RuntimeError("Studio Spline dialog did not appear")
        existing.focus()
        # NX paints the dialog groups a little after the window appears.
        op.wait(0.9)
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
        for _attempt in range(4 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Studio Spline label %r not found" % needle)
        return matches[index]

    # ----------------------------------------------------------- title bar
    def help(self):
        """Click the title-bar ``?`` and return the help window, if any."""
        self.focus()
        line = self.find("?")
        self.op.click(*line.center)
        self.op.wait(1.0)
        return next((w for w in windows()
                     if w.process != "ugraf.exe"
                     and ("Help" in w.title or "NX" in w.title)), None)

    def close_titlebar(self) -> None:
        """Close the dialog with its title-bar X (same effect as Cancel)."""
        self.focus()
        line = self.find("X", exact=True)
        self.op.click(*line.center)
        self.op.wait(0.8)

    # -------------------------------------------------------------- helpers
    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def add_point(self, x: int, y: int) -> int:
        return self.point.add_point(x, y)

    def set_degree(self, degree: float | int | str) -> None:
        self.parameterization.set_degree(degree)

    def set_closed(self, closed: bool) -> None:
        self.parameterization.set_closed(closed)

    def set_movement(self, mode: str) -> None:
        self.movement.set_mode(mode)

    def set_type(self, mode: str) -> None:
        self.type.set_mode(mode)
