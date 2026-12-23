"""Objects for the NX 2606 **Hole** dialog.

The module wraps the Hole command interface as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    hole = op.open_hole()
    hole.type.set_mode("Simple")
    hole.form.set_mode("Custom")
    hole.diameter.set(10)
    hole.limit.depth_limit.set("Through Body")
    hole.position.select_point(900, 300)
    hole.footer.ok()

Everything is pure UI automation built on OCR, real pointer and keyboard
events; no NX SDK is imported.  Unlike the docked Shell / Chamfer dialogs the
Hole dialog is a separate top-level window titled ``Hole`` (roughly
``x=1493, y=0, 322x730..943`` on Designcenter / NX 2606 at 1832x1026).  Its
height changes as groups (``Chamfer`` / ``Settings`` / ...) are expanded, so
every object re-reads the window rectangle and locates its controls by OCR
label before acting.  No screen y coordinate is hard-coded except the
title-bar offsets that have no text label.

The controls observed on Designcenter / NX 2606:

* **Type** - ``Simple`` / ``Counterbored`` / ``Countersunk`` / ``Tapered`` /
  ``Threaded`` / ``Hole Series`` and the ``Show Shortcuts`` toggle.
* **Form** - ``Hole Size`` (``Custom`` / ``Drill Size`` /
  ``Screw Clearance``), ``Standard``, ``Size``, ``Fit``, ``Screw Type``,
  ``Screw Size`` and the numeric ``Hole Diameter``.
* **Counterbore** - ``C-Bore Diameter``, ``C-Bore Limit``, ``C-Bore Depth``.
* **Countersink** - ``C-Sink Diameter``, ``C-Sink Angle``.
* **Taper** - ``Hole Diameter``, ``Taper Angle``.
* **Threaded** - ``Standard``, ``Size``, ``Radial Engage``,
  ``Tap Drill Diameter``, ``Thread Depth Type``, ``Thread Depth``,
  ``Thread Both Ends of Through Hole`` and ``Left`` / ``Right Handed``.
* **Chamfer** - ``Start Chamfer``, ``End Chamfer`` (optional values).
* **Relief** - the ``Relief`` sub-group (optional values).
* **Position** - the viewport ``Infer Points`` dropdown, ``Specify Point (n)``,
  the Sketch Section icon, ``Project Point onto Target``.
* **Direction** - ``Hole Direction`` (``Normal to Face`` / ``Along Vector``)
  and, for ``Along Vector``, the vector picker / ``Vector`` dialog.
* **Limit** - ``Depth Limit``, ``Hole Depth``, ``Depth To``, ``Tip Angle`` and
  ``Relate Hole Depth To Thread Depth``.
* **Boolean** - ``Boolean`` (``None`` / ``Subtract``) and ``Select Body (n)``.
* **Settings** - ``Extend Start`` and ``Tolerance``.
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar / gear** - Dialog Options (Hide/Show Collapsed Groups,
  Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help) and the
  title-bar Reset / Help / Close icons.
* **Hole Series** - ``Start`` / ``Middle`` / ``End`` tabs, ``Form``,
  ``Screw Type``, ``Screw Size``, ``Fit`` and the ``Dimensions`` /
  ``Start Chamfer`` / ``End Chamfer`` sub-groups.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "HoleDialog",
    "HoleDialogOptions",
    "HoleType",
    "HoleSize",
    "HoleChoice",
    "HoleValue",
    "HoleCheck",
    "HoleOptionalValue",
    "HoleChamfer",
    "HoleRelief",
    "HoleCbore",
    "HoleCsink",
    "HoleTaper",
    "HoleThread",
    "HolePosition",
    "HoleDirection",
    "HoleVectorDialog",
    "HoleLimit",
    "HoleBody",
    "HoleBoolean",
    "HoleSettings",
    "HoleFooter",
    "HoleSeries",
    "HoleFold",
    "HoleFavoriteDialog",
    "HoleMenu",
    "HOLE_TYPES",
    "HOLE_SIZES",
    "HOLE_DEPTH_LIMITS",
    "HOLE_DEPTH_TO",
    "HOLE_DIRECTIONS",
    "HOLE_BOOLEANS",
    "HOLE_CBORE_LIMITS",
    "HOLE_SERIES_TABS",
    "HOLE_GEAR_ITEMS",
]

HOLE_TYPES = (
    "Simple",
    "Counterbored",
    "Countersunk",
    "Tapered",
    "Threaded",
    "Hole Series",
)

HOLE_SIZES = ("Custom", "Drill Size", "Screw Clearance")

HOLE_DEPTH_LIMITS = ("Value", "Until Selected", "Until Next", "Through Body")

HOLE_DEPTH_TO = ("Shoulder", "Tip")

HOLE_DIRECTIONS = ("Normal to Face", "Along Vector")

HOLE_BOOLEANS = ("None", "Subtract")

# Observed default is ``Value``; the third entry is the label seen in the
# NX 2606 C-Bore Limit list and should be re-checked on a real machine.
HOLE_CBORE_LIMITS = ("Value", "Until Selected", "Distance from Selected")

HOLE_SERIES_TABS = ("Start", "Middle", "End")

HOLE_GEAR_ITEMS = (
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_CHECK_MARKS = "☑✓√\u221a●]"
_RADIO_MARKS = "●◉◉"

# Labels that can appear under the Type popup while it is open; they are
# masked by the popup on a healthy redraw but are filtered out if OCR leaks
# them through.
_TYPE_MENU_NOISE = {
    "form",
    "holesize",
    "holediameter",
    "chamfer",
    "startchamfer",
    "endchamfer",
    "standard",
    "size",
    "fit",
    "screwtype",
    "screwsize",
    "cborediameter",
    "cborelimit",
    "cboredepth",
    "position",
    "specifypoint",
    "projectpointontotarget",
    "direction",
    "holedirection",
    "limit",
    "depthlimit",
    "holedepth",
    "depthto",
    "tipangle",
    "boolean",
    "selectbody",
    "settings",
}


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    """Popup item key: whitespace removed, decoration signs stripped."""
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-]+$", "", compact)


def _label_key(text: str) -> str:
    """Label key: case/space/hyphen insensitive, surrounding icons removed."""
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _count_of(text: str, prefix: str) -> int:
    compact = "".join(ch for ch in text if not ch.isspace())
    match = re.search(re.escape(prefix) + r"\(+(\d+)", compact, re.IGNORECASE)
    return int(match.group(1)) if match else -1


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(match.group(0)) if match else None


def _canonical(text: str, values: Sequence[str]) -> str | None:
    """Match an OCR value to one of *values* despite truncation/decoration."""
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


class HoleMenu:
    """A popup menu opened from a Hole dialog control."""

    def __init__(self, dialog: "HoleDialog", anchor_y: int,
                 lines: Sequence["OcrLine"], close_point: tuple[int, int]) -> None:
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
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        matches: list["OcrLine"] = []
        for line in ordered:
            seen = _menu_key(line.text)
            if exact:
                if seen == wanted:
                    matches.append(line)
            elif wanted in seen:
                matches.append(line)
        if not matches:
            for line in ordered:
                seen = _menu_key(line.text)
                if len(seen) >= 5 and wanted and (
                        wanted.startswith(seen) or seen.startswith(wanted)):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Hole menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, exact: bool = True, index: int = 0) -> "OcrLine":
        line = self._line(text, exact=exact, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line

    def close(self) -> None:
        if self._open:
            self.dialog.op.click(*self._close_point)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.5)
            self._open = False

    def __enter__(self) -> "HoleMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _HolePart:
    """Base class for Hole dialog-group objects."""

    def __init__(self, dialog: "HoleDialog") -> None:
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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Hole label %r not found" % needle)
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
             and self.window.rect.x <= other.x <=
             self.window.rect.x + self.window.rect.width + 4],
            key=lambda item: item.x)

    def _value_line(self, label: "OcrLine", *, lines: Sequence["OcrLine"] | None = None,
                    numeric: bool = False) -> "OcrLine | None":
        """The value cell to the right of *label* on the same row."""
        candidates = [other for other in self._same_row(label, lines=lines)
                      if other.x > label.x + 40]
        if numeric:
            numbers = [item for item in candidates
                       if _first_number(item.text) is not None]
            return numbers[0] if numbers else None
        texts = [item for item in candidates if item.text.strip()]
        return texts[0] if texts else None

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        """Approximate the checkbox/radio centre left of an OCR label."""
        if any(ch in line.text for ch in _CHECK_MARKS):
            x = line.x + 7
        else:
            x = line.x - 14
        rect = self.window.rect
        x = max(rect.x + 5, min(x, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        """Read a checkbox from its OCR decoration or its blue glyph."""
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
        x0 = max(rect.x + 4, line.x - 26)
        x1 = min(rect.x + rect.width - 1, line.x + 2)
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
        return hits >= 2

    @staticmethod
    def _set_text_row(op: "NXOperator", x: int, y: int,
                      value: float | int | str, *, settle: float = 0.25) -> None:
        """Double-click a value cell, clear it with home/shift+end/delete, type."""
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

    # --------------------------------------------------------------- menus
    def _popup_lines(self, row_top: int, *, y_offset: int = 12, y_span: int = 320,
                     x_frac: float = 0.40, left: int | None = None,
                     right: int | None = None,
                     exclude_keys: Sequence[str] = ()) -> list["OcrLine"]:
        rect = self.window.rect
        x0 = rect.x + int(rect.width * x_frac) if left is None else left
        x1 = rect.x + rect.width + 4 if right is None else right
        y0 = row_top + y_offset
        y1 = row_top + y_span
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(key) for key in exclude_keys}
        return [item for item in full
                if x0 <= item.x <= x1 and y0 <= item.y <= y1
                and item.text.strip() and _label_key(item.text) not in keys]

    def _open_dropdown(self, label: str, *, occurrence: int = 0,
                       contains: bool = False, y_span: int = 320,
                       x_frac: float = 0.40) -> HoleMenu:
        """Click the dropdown arrow beside *label* and read the popup."""
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            raise LookupError("Hole menu for %r did not open" % label)
        return HoleMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True) -> None:
        menu = self._open_dropdown(label, occurrence=occurrence,
                                   contains=contains)
        menu.choose(item, exact=item_exact)


class HoleChoice(_HolePart):
    """A text-labelled dropdown (Standard, Size, Fit, Screw Type, ...)."""

    def __init__(self, dialog: "HoleDialog", label: str,
                 values: Sequence[str] | None = None, *,
                 occurrence: int = 0, y_span: int = 320,
                 x_frac: float = 0.40) -> None:
        super().__init__(dialog)
        self.label = label
        self.values = tuple(values) if values is not None else None
        self.occurrence = occurrence
        self.y_span = y_span
        self.x_frac = x_frac

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        line = self.label_line(lines=source)
        return self._value_line(line, lines=source)

    def value(self) -> str | None:
        line = self.value_line()
        return line.text.strip() if line is not None else None

    def mode(self) -> str | None:
        raw = self.value()
        if raw is None:
            return None
        if self.values:
            canonical = _canonical(raw, self.values)
            if canonical is not None:
                return canonical
        return raw

    def open_menu(self) -> HoleMenu:
        return self._open_dropdown(self.label, occurrence=self.occurrence,
                                   y_span=self.y_span, x_frac=self.x_frac)

    def set_mode(self, mode: str) -> None:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        self.open_menu().choose(name)
        self.op.wait(0.5)

    set = set_mode

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        keys = {_menu_key(item) for item in menu.items}
        for name in ("Show Shortcuts", "Hide Shortcuts"):
            if _menu_key(name) in keys:
                menu.choose(name)
                self.op.wait(0.6)
                return
        menu.close()


class HoleSize(HoleChoice):
    """Hole Size dropdown: Custom / Drill Size / Screw Clearance."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog, "Hole Size", HOLE_SIZES, y_span=260)


class HoleValue(_HolePart):
    """A numeric field such as ``Hole Diameter`` or ``Tolerance``."""

    def __init__(self, dialog: "HoleDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.contains = contains

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence,
                         contains=self.contains, lines=lines)

    def value(self) -> float | None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        return _first_number(value_line.text) if value_line is not None else None

    def set(self, value: float | int | str, *, settle: float = 0.25) -> "OcrLine":
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 197), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        return line

    set_value = set


class HoleCheck(_HolePart):
    """A checkbox identified by its OCR label."""

    def __init__(self, dialog: "HoleDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.contains = contains

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence,
                         contains=self.contains, lines=lines)

    def checked(self) -> bool:
        return self._checkbox_checked(self.line())

    def toggle(self) -> None:
        line = self.line()
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)

    def enable(self) -> None:
        if not self.checked():
            self.toggle()
            self.op.wait(0.3)

    def disable(self) -> None:
        if self.checked():
            self.toggle()
            self.op.wait(0.3)

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() != state:
            self.toggle()
            self.op.wait(0.3)


class HoleOptionalValue(HoleCheck):
    """A checkbox that reveals a numeric field (Start/End Chamfer)."""

    def _field_after(self, label: "OcrLine",
                     lines: Sequence["OcrLine"]) -> "OcrLine | None":
        same_row = self._value_line(label, lines=lines, numeric=True)
        if same_row is not None:
            return same_row
        rect = self.window.rect
        rows = [item for item in lines
                if item.y > label.y and item.y <= label.y + 100
                and item.x > rect.x + 80 and item.x < rect.x + rect.width
                and _first_number(item.text) is not None]
        rows.sort(key=lambda item: (item.y, item.x))
        return rows[0] if rows else None

    def value(self) -> float | None:
        lines = self.lines()
        line = self.line(lines=lines)
        field = self._field_after(line, lines)
        return _first_number(field.text) if field is not None else None

    def set(self, value: float | int | str, *, settle: float = 0.25) -> "OcrLine":
        lines = self.lines()
        line = self.line(lines=lines)
        if not self._checkbox_checked(line):
            self.toggle()
            self.op.wait(0.7)
            lines = self.lines()
            line = self.line(lines=lines)
        field = self._field_after(line, lines)
        if field is not None:
            x, y = int(field.center[0]), int(field.center[1])
        else:
            x = int(line.x + 120)
            y = self._row_y(line) + 26
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        return line

    set_value = set


class HoleFold(_HolePart):
    """A collapsible group/sub-group header.

    When *children* is supplied, :meth:`expanded` reads the presence of one
    of those child labels; otherwise it reports the last click state tracked
    by this object (the real expanded state is then unknown).
    """

    def __init__(self, dialog: "HoleDialog", label: str,
                 children: Sequence[str] = ()) -> None:
        super().__init__(dialog)
        self.label = label
        self.children = tuple(children)
        self._expanded: bool | None = None

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, lines=lines)

    def expanded(self) -> bool | None:
        if self.children:
            keys = {_label_key(item.text) for item in self.lines()}
            return any(_label_key(child) in keys for child in self.children)
        return self._expanded

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.7)

    def toggle(self) -> None:
        self.click()
        self._expanded = not bool(self._expanded) if not self.children else None

    def expand(self) -> None:
        if self.expanded() is True:
            return
        self.click()
        self._expanded = True

    def collapse(self) -> None:
        if self.expanded() is False:
            return
        self.click()
        self._expanded = False


class HoleChamfer(_HolePart):
    """Chamfer sub-group: Start Chamfer, End Chamfer (and Neck Chamfer)."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.start = self.start_chamfer = HoleOptionalValue(dialog, "Start Chamfer")
        self.end = self.end_chamfer = HoleOptionalValue(dialog, "End Chamfer")
        self.neck = HoleOptionalValue(dialog, "Neck Chamfer", contains=True)

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Chamfer", lines=lines)

    def expanded(self) -> bool:
        keys = {_label_key(item.text) for item in self.lines()}
        return "startchamfer" in keys or "endchamfer" in keys

    def expand(self) -> None:
        if self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.7)

    def collapse(self) -> None:
        if not self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)


class HoleRelief(_HolePart):
    """The ``Relief`` sub-group (Countersunk / Threaded).

    The NX 2606 probe only recorded the collapsed header.  The child labels
    are not known, so :meth:`expanded` detects a second ``Relief`` row or one
    of the common relief labels; :meth:`value`/:meth:`set` use the first
    numeric row that appears below the expanded header.
    """

    CHILD_KEYS = (
        "reliefdiameter",
        "reliefdepth",
        "reliefangle",
        "reliefoffset",
        "reliefwidth",
        "reliefface",
    )

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self._expanded: bool | None = None

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Relief", lines=lines)

    def expanded(self) -> bool:
        lines = self.lines()
        keys = [_label_key(item.text) for item in lines]
        if any(key in keys for key in self.CHILD_KEYS):
            return True
        if keys.count("relief") >= 2:
            return True
        return bool(self._expanded)

    def expand(self) -> None:
        if self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.7)
        self._expanded = True

    def collapse(self) -> None:
        if not self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)
        self._expanded = False

    def _inner_line(self, lines: Sequence["OcrLine"]) -> "OcrLine | None":
        header = self.header(lines=lines)
        rows = [item for item in lines
                if _label_key(item.text) == "relief"
                and item.y > header.y + 12]
        rows.sort(key=lambda item: (item.y, item.x))
        return rows[0] if rows else None

    def checked(self) -> bool:
        if not self.expanded():
            self.expand()
        lines = self.lines()
        line = self._inner_line(lines)
        if line is None:
            return False
        return self._checkbox_checked(line)

    def toggle(self) -> None:
        if not self.expanded():
            self.expand()
        lines = self.lines()
        line = self._inner_line(lines)
        if line is None:
            raise LookupError("Relief checkbox not visible after expanding Relief")
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.5)

    def _value_field(self, lines: Sequence["OcrLine"]) -> "OcrLine | None":
        header = self.header(lines=lines)
        rect = self.window.rect
        rows = [item for item in lines
                if item.y > header.y + 8 and item.x > rect.x + 80
                and item.x < rect.x + rect.width
                and _first_number(item.text) is not None]
        rows.sort(key=lambda item: (item.y, item.x))
        return rows[0] if rows else None

    def value(self) -> float | None:
        if not self.expanded():
            self.expand()
        lines = self.lines()
        field = self._value_field(lines)
        return _first_number(field.text) if field is not None else None

    def set(self, value: float | int | str, *, settle: float = 0.25) -> None:
        if not self.expanded():
            self.expand()
        lines = self.lines()
        field = self._value_field(lines)
        if field is None:
            raise LookupError("Relief value field not found")
        self.window.focus()
        self._set_text_row(self.op, int(field.center[0]), int(field.center[1]),
                           value, settle=settle)


class HoleCbore(_HolePart):
    """Counterbore group: C-Bore Diameter, C-Bore Limit, C-Bore Depth."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.diameter = HoleValue(dialog, "C-Bore Diameter")
        self.limit = HoleChoice(dialog, "C-Bore Limit", HOLE_CBORE_LIMITS,
                                y_span=220)
        self.depth = HoleValue(dialog, "C-Bore Depth")

    def set_diameter(self, value: float | int | str) -> None:
        self.diameter.set(value)

    def set_limit(self, mode: str) -> None:
        self.limit.set_mode(mode)

    def set_depth(self, value: float | int | str) -> None:
        self.depth.set(value)


class HoleCsink(_HolePart):
    """Countersink group: C-Sink Diameter and C-Sink Angle."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.diameter = HoleValue(dialog, "C-Sink Diameter")
        self.angle = HoleValue(dialog, "C-Sink Angle")

    def set_diameter(self, value: float | int | str) -> None:
        self.diameter.set(value)

    def set_angle(self, value: float | int | str) -> None:
        self.angle.set(value)


class HoleTaper(_HolePart):
    """Tapered group: Hole Diameter and Taper Angle."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.diameter = HoleValue(dialog, "Hole Diameter")
        self.angle = HoleValue(dialog, "Taper Angle")

    def set_diameter(self, value: float | int | str) -> None:
        self.diameter.set(value)

    def set_angle(self, value: float | int | str) -> None:
        self.angle.set(value)


class HoleThread(_HolePart):
    """Threaded group."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.standard = HoleChoice(dialog, "Standard", y_span=520)
        self.size = HoleChoice(dialog, "Size", y_span=520)
        self.radial_engage = HoleValue(dialog, "Radial Engage")
        self.tap_drill_diameter = HoleValue(dialog, "Tap Drill Diameter")
        self.depth_type = HoleChoice(dialog, "Thread Depth Type", y_span=220)
        self.depth = HoleValue(dialog, "Thread Depth")
        self.both_ends = HoleCheck(dialog, "Thread Both Ends of Through Hole",
                                   contains=True)
        self.left = HoleCheck(dialog, "Left Handed")
        self.right = HoleCheck(dialog, "Right Handed")

    @property
    def relief(self) -> HoleRelief:
        return self.dialog.relief

    @property
    def chamfer(self) -> HoleChamfer:
        return self.dialog.chamfer

    def set_standard(self, name: str) -> None:
        self.standard.set_mode(name)

    def set_size(self, name: str) -> None:
        self.size.set_mode(name)

    def set_radial_engage(self, value: float | int | str) -> None:
        self.radial_engage.set(value)

    def set_tap_drill_diameter(self, value: float | int | str) -> None:
        self.tap_drill_diameter.set(value)

    def set_depth_type(self, name: str) -> None:
        self.depth_type.set_mode(name)

    def set_depth(self, value: float | int | str) -> None:
        self.depth.set(value)

    def both_ends_checked(self) -> bool:
        return self.both_ends.checked()

    def toggle_both_ends(self) -> None:
        self.both_ends.toggle()

    def left_handed(self) -> bool:
        return self.left.checked()

    def right_handed(self) -> bool:
        return self.right.checked()

    def handed(self) -> str | None:
        if self.right_handed():
            return "Right"
        if self.left_handed():
            return "Left"
        return None

    def set_handed(self, name: str) -> None:
        wanted = _label_key(name)
        if wanted in ("left", "lefthanded"):
            target = self.left
        elif wanted in ("right", "righthanded"):
            target = self.right
        else:
            raise ValueError("handed must be 'Left' or 'Right': %r" % name)
        if not target.checked():
            target.toggle()

    def set_left_handed(self) -> None:
        self.set_handed("Left")

    def set_right_handed(self) -> None:
        self.set_handed("Right")


class HolePosition(_HolePart):
    """Position group: Infer Points, Specify Point, Sketch Section, Project."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Point", contains=True, lines=lines)

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SpecifyPoint"))

    def points(self) -> int:
        return self.count()

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_point(self, x: int, y: int, *, settle: float = 0.9) -> int:
        """Click a viewport point; the picker is active by default."""
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()

    pick_point = select_point
    specify_point = activate
    point_count = count

    def clear(self) -> None:
        """Click the X that clears the placed point(s)."""
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        else:
            # After a point is placed NX adds the clear X left of the sketch
            # and add-set icons at the right end of the row.
            self.op.click(self.window.rect.x + self.window.rect.width - 92,
                          self._row_y(line))
        self.op.wait(0.6)

    clear_points = clear

    def project_point(self) -> bool:
        line = self.find("Project Point onto Target", contains=True)
        return self._checkbox_checked(line)

    def toggle_project_point(self) -> None:
        line = self.find("Project Point onto Target", contains=True)
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.4)

    def sketch_section(self) -> None:
        """Click the Sketch Section icon at the right end of the row."""
        lines = self.lines()
        line = self.row(lines=lines)
        try:
            label = self.find("Sketch Section", contains=True, lines=lines)
            point = label.center
        except LookupError:
            point = (self.window.rect.x + self.window.rect.width - 62,
                     self._row_y(line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(1.0)

    def infer_points_line(self) -> "OcrLine":
        """The viewport ``Infer Points`` dropdown (outside the Hole window)."""
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if _label_key(item.text) == "inferpoints"
                   and item.x < self.window.rect.x - 10]
        if not matches:
            raise LookupError("Infer Points toolbar not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def infer_points(self) -> str | None:
        try:
            return self.infer_points_line().text.strip()
        except LookupError:
            return None

    def infer_points_menu(self) -> HoleMenu:
        line = self.infer_points_line()
        point = (line.x + 142, line.y + max(4, line.height // 2))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 300
                 and line.y + 8 <= item.y <= line.y + 330]
        if not popup:
            raise LookupError("Infer Points menu did not open")
        return HoleMenu(self.dialog, line.y, popup, point)

    def set_infer_points(self, name: str) -> None:
        self.infer_points_menu().choose(name)


class HoleVectorDialog(_HolePart):
    """The small **Vector** window opened from the Along Vector direction."""

    TITLE = "Vector"

    def __init__(self, dialog: "HoleDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def open_type_menu(self) -> HoleMenu:
        lines = self.lines()
        type_line = next((item for item in sorted(lines, key=lambda i: (i.y, i.x))
                          if item.y > self.window.rect.y + 20), None)
        if type_line is None:
            raise LookupError("Vector type row not found")
        point = (self.window.rect.x + self.window.rect.width - 25,
                 self._row_y(type_line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y <=
                 self.window.rect.y + 500]
        if not popup:
            raise LookupError("Vector type menu did not open")
        return HoleMenu(self.dialog, type_line.y, popup, point)

    def choose_type(self, name: str) -> None:
        self.open_type_menu().choose(name)
        self.refresh()

    def reverse(self) -> None:
        line = self.find("Reverse Direction", contains=True)
        self.op.click(*line.center)
        self.op.wait(0.5)

    def set_coefficients(self, x: float, y: float, z: float) -> None:
        """Fill I/J/K after choosing **By Coefficients**."""
        self.refresh()
        cartesian = self.find("Cartesian", contains=True)
        field_x = self.window.rect.x + self.window.rect.width - 85
        for index, value in enumerate((x, y, z)):
            row_y = cartesian.y + 30 + index * 25
            self.window.focus()
            self._set_text_row(self.op, int(field_x), int(row_y), value)

    def set_expression(self, text: str) -> None:
        line = self.find("Expression", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.2)
        self.op.type_text(text)
        self.op.chord("enter")
        self.op.wait(0.3)

    def set_angle(self, value: float | int | str) -> None:
        line = self.find("Angle", contains=True)
        self.window.focus()
        self._set_text_row(self.op, int(line.x + 197), self._row_y(line), value)

    def ok(self) -> None:
        self.refresh()
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.2)
        self.dialog.refresh()

    def cancel(self) -> None:
        self.refresh()
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(1.0)
        self.dialog.refresh()


class HoleDirection(_HolePart):
    """Direction group: Hole Direction and the Along Vector picker."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.choice = HoleChoice(dialog, "Hole Direction", HOLE_DIRECTIONS,
                                 y_span=200)

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Hole Direction", lines=lines)

    def mode(self) -> str | None:
        return self.choice.mode()

    def open_menu(self) -> HoleMenu:
        return self.choice.open_menu()

    def set_mode(self, mode: str) -> None:
        self.choice.set_mode(mode)
        self.op.wait(0.6)

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        keys = {_menu_key(item) for item in menu.items}
        for name in ("Show Shortcuts", "Hide Shortcuts"):
            if _menu_key(name) in keys:
                menu.choose(name)
                self.op.wait(0.6)
                return
        menu.close()

    def _vector_row(self) -> "OcrLine":
        for label in ("Specify Vector", "Vector Dialog", "Vector"):
            try:
                return self.find(label, contains=True)
            except LookupError:
                continue
        raise LookupError("Hole vector row not visible (choose Along Vector)")

    def specify_vector(self) -> None:
        """Click the vector row to arm the vector picker."""
        line = self._vector_row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def reverse_direction(self) -> None:
        line = self.find("Reverse Direction", contains=True)
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 105,
                      self._row_y(line))
        self.op.wait(0.5)

    def vector_dialog(self) -> HoleVectorDialog:
        """Open the full **Vector** dialog for Along Vector."""
        line = self._vector_row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 73,
                      self._row_y(line))
        self.op.wait(1.0)
        win = self.op.find_window("Vector", exact=True, timeout=3.0)
        return HoleVectorDialog(self.dialog, win)


class HoleLimit(_HolePart):
    """Limit group."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.depth_limit = HoleChoice(dialog, "Depth Limit", HOLE_DEPTH_LIMITS,
                                      y_span=240)
        self.hole_depth = HoleValue(dialog, "Hole Depth")
        self.depth_to = HoleChoice(dialog, "Depth To", HOLE_DEPTH_TO,
                                   y_span=150)
        self.tip_angle = HoleValue(dialog, "Tip Angle")
        self.relate_thread_depth = HoleCheck(
            dialog, "Relate Hole Depth To Thread Depth", contains=True)

    # Convenience wrappers for the object names used in the probe notes.
    def depth_limit_mode(self) -> str | None:
        return self.depth_limit.mode()

    def set_depth_limit(self, mode: str) -> None:
        self.depth_limit.set_mode(mode)

    def value(self) -> float | None:
        return self.hole_depth.value()

    def set_depth(self, value: float | int | str) -> None:
        self.hole_depth.set(value)

    def depth_to_mode(self) -> str | None:
        return self.depth_to.mode()

    def set_depth_to(self, mode: str) -> None:
        self.depth_to.set_mode(mode)

    def set_tip_angle(self, value: float | int | str) -> None:
        self.tip_angle.set(value)

    def relate_to_thread_depth(self) -> bool:
        return self.relate_thread_depth.checked()

    def toggle_relate_to_thread_depth(self) -> None:
        self.relate_thread_depth.toggle()


class HoleBody(_HolePart):
    """The Boolean group's ``Select Body (n)`` row."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Select Body", contains=True, lines=lines)

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectBody"))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_at(self, x: int, y: int, *, settle: float = 0.9) -> int:
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()


class HoleBoolean(_HolePart):
    """Boolean group: None / Subtract and Select Body."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.choice = HoleChoice(dialog, "Boolean", HOLE_BOOLEANS, y_span=180)
        self.body = HoleBody(dialog)

    def mode(self) -> str | None:
        return self.choice.mode()

    def open_menu(self) -> HoleMenu:
        return self.choice.open_menu()

    def set_mode(self, mode: str) -> None:
        self.choice.set_mode(mode)

    set = set_mode

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        keys = {_menu_key(item) for item in menu.items}
        for name in ("Show Shortcuts", "Hide Shortcuts"):
            if _menu_key(name) in keys:
                menu.choose(name)
                self.op.wait(0.6)
                return
        menu.close()

    def body_count(self) -> int:
        return self.body.count()

    def activate_body(self) -> None:
        self.body.activate()

    def select_body_at(self, x: int, y: int) -> int:
        return self.body.select_at(x, y)


class HoleSettings(_HolePart):
    """Settings group: Extend Start and Tolerance."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.extend_start = HoleCheck(dialog, "Extend Start")
        self.tolerance = HoleValue(dialog, "Tolerance")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Settings", lines=lines)

    def expanded(self) -> bool:
        keys = {_label_key(item.text) for item in self.lines()}
        return "extendstart" in keys or "tolerance" in keys

    def expand(self) -> None:
        if self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.7)

    def collapse(self) -> None:
        if not self.expanded():
            return
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def extend_start_checked(self) -> bool:
        self.expand()
        return self.extend_start.checked()

    def toggle_extend_start(self) -> None:
        self.expand()
        self.extend_start.toggle()

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.tolerance.set(value)

    def get_tolerance(self) -> float | None:
        self.expand()
        return self.tolerance.value()


class HoleFooter(_HolePart):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        lines = self.lines()
        matches = [item for item in lines
                   if _label_key(item.text) == "preview"]
        if not matches:
            return False
        matches.sort(key=lambda item: item.y)
        return self._checkbox_checked(matches[0])

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.4)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def _button(self, label: str, *, settle: float = 1.4) -> "OcrLine":
        line = self.find(label)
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


class HoleSeries(_HolePart):
    """The Hole Series group: Start/Middle/End tabs and Form fields."""

    def __init__(self, dialog: "HoleDialog") -> None:
        super().__init__(dialog)
        self.form = HoleChoice(dialog, "Form", y_span=260)
        self.screw_type = HoleChoice(dialog, "Screw Type", y_span=420)
        self.screw_size = HoleChoice(dialog, "Screw Size", y_span=520)
        self.fit = HoleChoice(dialog, "Fit", y_span=320)
        self.dimensions = HoleFold(dialog, "Dimensions")
        self.start_chamfer = HoleFold(dialog, "Start Chamfer")
        self.end_chamfer = HoleFold(dialog, "End Chamfer")
        self._tab = "Start"

    def tabs(self) -> list[str]:
        return list(HOLE_SERIES_TABS)

    def tab_line(self, name: str) -> "OcrLine":
        canonical = _canonical(name, HOLE_SERIES_TABS)
        if canonical is None:
            raise ValueError("unknown Hole Series tab: %r" % name)
        return self.find(canonical)

    def select_tab(self, name: str) -> None:
        canonical = _canonical(name, HOLE_SERIES_TABS)
        if canonical is None:
            raise ValueError("unknown Hole Series tab: %r" % name)
        line = self.find(canonical)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)
        self._tab = canonical

    tab = select_tab

    def current_tab(self) -> str:
        """The tab last selected through this object (Start by default)."""
        return self._tab

    def set_form(self, name: str) -> None:
        self.form.set_mode(name)

    def set_screw_type(self, name: str) -> None:
        self.screw_type.set_mode(name)

    def set_screw_size(self, name: str) -> None:
        self.screw_size.set_mode(name)

    def set_fit(self, name: str) -> None:
        self.fit.set_mode(name)


class HoleFavoriteDialog(_HolePart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "HoleDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _field_line(self, label: str) -> "OcrLine":
        matches = [item for item in self.lines()
                   if _label_key(item.text) == _label_key(label)]
        if not matches:
            headers = [item for item in self.lines()
                       if _label_key(item.text) == "favorite"]
            if headers:
                self.window.focus()
                self.op.click(*sorted(headers, key=lambda i: i.y)[0].center)
                self.op.wait(0.6)
                matches = [item for item in self.lines()
                           if _label_key(item.text) == _label_key(label)]
        if not matches:
            raise LookupError("favorite field %r not found" % label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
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
        label = self._field_line("Level")
        value = self._value_line(label, lines=lines)
        return value.text.strip() if value is not None else None

    def level_menu(self) -> HoleMenu:
        line = self._field_line("Level")
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 8 <= item.y <= line.y + 90]
        if not popup:
            raise LookupError("favorite Level menu did not open")
        return HoleMenu(self.dialog, line.y, popup, point)

    def set_level(self, name: str) -> None:
        self.level_menu().choose(name)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class HoleDialogOptions:
    """Title-bar gear menu and the Reset / Help / Close icons."""

    def __init__(self, dialog: "HoleDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> HoleMenu:
        """Open the title-bar gear (Dialog Options)."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        # The gear sits at about (1506, 11) for the dialog at x=1493.
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        noise = set(_TYPE_MENU_NOISE)
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 170
                 and window.rect.y + 20 <= item.y <= window.rect.y + 340
                 and _label_key(item.text) not in noise]
        if not popup:
            raise LookupError("Hole Dialog Options menu did not open")
        return HoleMenu(self.dialog, window.rect.y, popup, point)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> HoleFavoriteDialog | None:
        """Gear -> Save Favorite; may open the Save Favorite As window."""
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(HoleFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return HoleFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> HoleFavoriteDialog:
        """Gear -> Save Favorite As...; returns the form window."""
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(HoleFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return HoleFavoriteDialog(self.dialog, win)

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
        if line is not None:
            point = line.center
        else:
            point = (window.rect.x + window.rect.width - 18,
                     window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def help_titlebar(self) -> None:
        line = next((item for item in self._title_lines()
                     if item.text.strip() in ("?", "？")), None)
        window = self.dialog.window
        window.focus()
        if line is not None:
            point = line.center
        else:
            point = (window.rect.x + window.rect.width - 42,
                     window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(1.0)

    def reset_titlebar(self) -> None:
        """Click the title-bar circular Reset icon (no text label)."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 72,
                      window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def close(self) -> None:
        self.close_titlebar()

    def help_dialog(self) -> None:
        self.help()


class HoleDialog:
    """The whole NX Hole dialog and its group objects."""

    TITLE = "Hole"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = HoleType(self)
        self.hole_size = HoleSize(self)
        self.form = self.hole_size
        self.standard = HoleChoice(self, "Standard", y_span=520)
        self.size = HoleChoice(self, "Size", y_span=520)
        self.fit = HoleChoice(self, "Fit", y_span=320)
        self.screw_type = HoleChoice(self, "Screw Type", y_span=420)
        self.screw_size = HoleChoice(self, "Screw Size", y_span=520)
        self.diameter = HoleValue(self, "Hole Diameter")
        # In Screw Clearance mode the Hole Diameter field holds the computed
        # clearance diameter; both names address that one field.
        self.clearance = self.diameter
        self.cbore = HoleCbore(self)
        self.csink = HoleCsink(self)
        self.taper = HoleTaper(self)
        self.thread = HoleThread(self)
        self.chamfer = HoleChamfer(self)
        self.relief = HoleRelief(self)
        self.position = HolePosition(self)
        self.direction = HoleDirection(self)
        self.limit = HoleLimit(self)
        self.boolean = HoleBoolean(self)
        self.settings = HoleSettings(self)
        self.footer = HoleFooter(self)
        self.hole_series = HoleSeries(self)
        self.dialog_options = HoleDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "HoleDialog":
        """Return the open Hole dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Hole")
            # NX 2606 can take ~15 s to create the Hole command window after
            # the search row is clicked; wait long enough before giving up.
            deadline = _now() + max(timeout, 30.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Hole dialog did not appear")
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
        """Window OCR with retries for the transient empty redraw."""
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

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> HoleMenu:
        return self.dialog_options.open_menu()

    def mode(self) -> str | None:
        return self.type.mode()

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self) -> HoleFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> HoleFavoriteDialog:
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
        self.dialog_options.close_titlebar()

    # -------------------------------------------------------------- helpers
    def select_point_at(self, x: int, y: int) -> int:
        return self.position.select_point(x, y)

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


class HoleType(_HolePart):
    """Type group: the six hole types plus the Show Shortcuts toggle."""

    _FORM_ANCHORS = {
        "Simple": "Hole Size",
        "Counterbored": "C-Bore Diameter",
        "Countersunk": "C-Sink Angle",
        "Tapered": "Taper Angle",
        "Threaded": "Radial Engage",
        "Hole Series": "Specification",
    }

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in HOLE_TYPES}
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 70
                   and _label_key(item.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def mode(self) -> str | None:
        line = self._type_line()
        if line is None:
            return None
        return _canonical(line.text, HOLE_TYPES)

    def shortcuts_shown(self) -> bool:
        return self.mode() is None

    def dropdown_point(self) -> tuple[int, int]:
        return (self.window.rect.x + self.window.rect.width - 20,
                self.window.rect.y + 50)

    def open_menu(self) -> HoleMenu:
        self.refresh()
        self.window.focus()
        line = self._type_line()
        if line is not None:
            row_top = line.y
            row_y = self._row_y(line)
        else:
            row_top = self.window.rect.y + 40
            row_y = self.window.rect.y + 50
        point = (self.window.rect.x + self.window.rect.width - 20, row_y)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(row_top, y_offset=8, y_span=150,
                                  left=self.window.rect.x - 40,
                                  right=self.window.rect.x + 170,
                                  exclude_keys=tuple(_TYPE_MENU_NOISE))
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(row_top, y_offset=8, y_span=150,
                                      left=self.window.rect.x - 40,
                                      right=self.window.rect.x + 170,
                                      exclude_keys=tuple(_TYPE_MENU_NOISE))
        if not popup:
            raise LookupError("Hole Type menu did not open")
        return HoleMenu(self.dialog, row_top, popup, point)

    def _shortcuts_item(self, menu: HoleMenu) -> str:
        keys = {_menu_key(item) for item in menu.items}
        if _menu_key("Show Shortcuts") in keys:
            return "Show Shortcuts"
        if _menu_key("Hide Shortcuts") in keys:
            return "Hide Shortcuts"
        raise LookupError("Shortcuts item not found; visible items: %s"
                          % ", ".join(menu.items)[:200])

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        menu.choose(self._shortcuts_item(menu))
        self.op.wait(0.6)

    def _wait_form(self, name: str) -> bool:
        try:
            anchor = self._FORM_ANCHORS[name]
        except KeyError:
            return False
        # ``Hole Size`` is shared by Simple, Counterbored and Countersunk, so
        # it cannot be used to prove that another type has disappeared.
        others = [value for key, value in self._FORM_ANCHORS.items()
                  if key not in (name, "Simple")]
        for _attempt in range(12):
            keys = {_label_key(item.text) for item in self.lines()}
            if _label_key(anchor) in keys and not any(
                    _label_key(other) in keys for other in others):
                return True
            self.op.wait(0.35)
        return False

    def set_mode(self, name: str) -> None:
        match = _canonical(name, HOLE_TYPES)
        if match is None:
            raise ValueError("unknown hole type: %r" % name)
        if self.shortcuts_shown():
            menu = self.open_menu()
            menu.choose(self._shortcuts_item(menu))
            self.op.wait(0.7)
        self.open_menu().choose(match)
        self.op.wait(0.6)
        self._wait_form(match)

    set = set_mode
