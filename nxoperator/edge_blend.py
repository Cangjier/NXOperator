"""Objects for the NX 2606 **Edge Blend** dialog.

The module wraps the complete Edge Blend command interface as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    blend = op.open_edge_blend()
    blend.edge.select_at(700, 500)
    blend.continuity.set_mode("G1")
    blend.shape.set_mode("Circular")
    blend.radius.set_value(6)
    blend.variable_radius.expand()
    blend.corner_setback.expand()
    blend.stop_short.expand()
    blend.length_limit.enable()
    blend.overflow.expand()
    blend.settings.set_tolerance(0.02)
    blend.footer.ok()

Everything is pure UI automation built on OCR, real pointer and keyboard
events; no NX SDK is imported.  The dialog is docked on the right and grows
below its reported window rectangle while groups are expanded, so this module
reads a screen region that always covers the full dialog column.

The controls observed on Designcenter / NX 2606 (1832x1026):

* **Edge** - ``Continuity``, ``Select Edge (n)``, ``Shape``, ``Radius 1``
  (or ``Boundary Radius 1`` / ``Center Radius 1`` for Conic G1, ``Radius 1``
  / ``Rho 1`` for G2), ``Add New Set`` (+), ``List``.
* **Variable Radius** - ``Specify Radius Point`` (point method flyout),
  ``List``, ``Soft Radius Change at End``.
* **Corner Setback** - ``Select End Point``, ``List``, ``Corner Setback``,
  ``Include with Corner``.
* **Stop Short of Corner** - ``Select End Point``, ``Limit``
  (``Distance`` / ``Blend Intersection``), ``List``.
* **Length Limit** - ``Enable Length Limit``, ``Limit Object``
  (``Plane`` / ``Face`` / ``Edge``), ``Specify Plane``,
  ``Trim to Limit Object``, ``Specify Trim Location Point``, ``Add New Set``,
  ``List``.
* **Overflow** - ``Preferred`` (``Roll across Smooth Edge`` /
  ``Roll along Edge`` / ``Trim Blend``), ``Explicit``
  (``Select Edge to Force Roll on`` / ``Select Edge to Prohibit Roll on``),
  ``Overlap`` (``Preference`` / ``Blend Order``).
* **Settings** - ``Patch Mixed-convexity Corner``,
  ``Remove Self-intersections``, ``Patch Areas of Complex Geometry``,
  ``Limit Blend to Avoid Failure Areas``,
  ``Segment Blend to Match Face Segments`` and ``Tolerance``.
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu (``Edge Blend (More)`` / ``(Less)``,
  ``Dialog Options``, ``Hide/Show Collapsed Groups``, ``Save Favorite``,
  ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``, ``Help``) plus
  Help and Close.
* **Viewport overlays** - the edge-rule toolbar with its rules
  (:data:`EDGE_BLEND_EDGE_RULES`), the ``...`` selection Options window
  (``Chain Between`` / ``Tangent Angle``) and the floating ``Radius`` quick
  edit box.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "EdgeBlendDialog",
    "EdgeBlendEdge",
    "EdgeBlendContinuity",
    "EdgeBlendShape",
    "EdgeBlendRadius",
    "EdgeBlendVariableRadius",
    "EdgeBlendCornerSetback",
    "EdgeBlendStopShort",
    "EdgeBlendLengthLimit",
    "EdgeBlendOverflow",
    "EdgeBlendSettings",
    "EdgeBlendFooter",
    "EdgeBlendMenu",
    "EdgeBlendFavoriteDialog",
    "EdgeBlendSelectionOptions",
    "EdgeBlendQuickEdit",
    "EDGE_BLEND_CONTINUITY",
    "EDGE_BLEND_SHAPES",
    "EDGE_BLEND_CONIC_METHODS",
    "EDGE_BLEND_STOP_SHORT_LIMITS",
    "EDGE_BLEND_LENGTH_LIMIT_OBJECTS",
    "EDGE_BLEND_OVERFLOW_PREFERENCES",
    "EDGE_BLEND_OVERLAP_PREFERENCES",
    "EDGE_BLEND_BLEND_ORDERS",
    "EDGE_BLEND_EDGE_RULES",
    "EDGE_BLEND_SETTINGS",
    "EDGE_BLEND_GEAR_ITEMS",
]


EDGE_BLEND_CONTINUITY = ("G1 (Tangent)", "G2 (Curvature)")

EDGE_BLEND_SHAPES = ("Circular", "Conic")

EDGE_BLEND_CONIC_METHODS = (
    "Boundary and Center",
    "Boundary and Rho",
    "Center and Rho",
)

EDGE_BLEND_STOP_SHORT_LIMITS = ("Distance", "Blend Intersection")

EDGE_BLEND_LENGTH_LIMIT_OBJECTS = ("Plane", "Face", "Edge")

EDGE_BLEND_OVERFLOW_PREFERENCES = (
    "Roll across Smooth Edge",
    "Roll along Edge",
    "Trim Blend",
)

EDGE_BLEND_OVERLAP_PREFERENCES = ("Roll Over Blends",)

EDGE_BLEND_BLEND_ORDERS = ("Convex First",)

EDGE_BLEND_EDGE_RULES = (
    "Single Edge",
    "Connected Edges",
    "Tangent Edges",
    "Feature Edges",
    "Face Edges",
    "Outer Edges of Faces",
    "Rib Top Face Edges",
    "Feature Intersection Edges",
    "Body Edges",
    "Vertex Edges",
)

EDGE_BLEND_SETTINGS = (
    "Patch Mixed-convexity Corner",
    "Remove Self-intersections",
    "Patch Areas of Complex Geometry",
    "Limit Blend to Avoid Failure Areas",
    "Segment Blend to Match Face Segments",
)

EDGE_BLEND_GEAR_ITEMS = (
    "Edge Blend (More)",
    "Edge Blend (Less)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_DIALOG_BOTTOM = 880


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    """Popup item key: whitespace removed, decoration signs stripped."""
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-]+$", "", compact)


def _label_key(text: str) -> str:
    """Label key: case/space insensitive, leading and trailing icons removed."""
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _parse_count(texts: Sequence[str], prefix: str) -> int:
    compact = "".join(ch for line in texts for ch in line if not ch.isspace())
    match = re.search(re.escape(prefix) + r"\(+(\d+)", compact, re.IGNORECASE)
    return int(match.group(1)) if match else 0


class EdgeBlendMenu:
    """A popup menu opened from an Edge Blend dialog control."""

    def __init__(self, dialog: "EdgeBlendDialog", anchor_y: int,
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
                "Edge Blend menu item %r not found; visible items: %s"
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

    def __enter__(self) -> "EdgeBlendMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _EdgeBlendPart:
    """Base class for Edge Blend dialog-group objects."""

    def __init__(self, dialog: "EdgeBlendDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    # ------------------------------------------------------------------ OCR
    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.dialog.lines()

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
            raise LookupError("Edge Blend label %r not found" % needle)
        return matches[index]

    def find_left(self, needle: str, *, exact: bool = True, index: int = 0,
                  contains: bool = False) -> "OcrLine":
        """Find a label in the label column (excludes list-value columns)."""
        lines = self.lines()
        wanted = _label_key(needle)
        limit = self.window.rect.x + 120
        matches = [line for line in lines if line.x < limit and
                   (_label_key(line.text) == wanted if exact and not contains
                    else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Edge Blend label %r not found" % needle)
        return matches[index]

    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 18

    def _control_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def _right_button(self, line: "OcrLine", *, offset: int = 30) -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - offset,
                      self._control_y(line))
        self.op.wait(0.6)

    def _checkbox_click(self, line: "OcrLine") -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + 16, self._control_y(line))
        self.op.wait(0.4)

    def _checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in "\u2611\u2612\u2713\u221a"):
            return True
        x0 = self.window.rect.x + 8
        x1 = self.window.rect.x + 45
        y0 = line.y - 4
        y1 = line.y + line.height + 4
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                r, g, b = self.op.pixel(x, y)
                if g > 80 and b > 90 and r < 120:
                    return True
        return False

    # --------------------------------------------------------------- menus
    def open_menu_y(self, label: str, y_span: int, *, occurrence: int = 0,
                    contains: bool = False) -> EdgeBlendMenu:
        self.window.focus()
        self.op.wait(0.2)
        line = self.find(label, exact=not contains, index=occurrence,
                         contains=contains)
        point = (self._arrow_x(), self._control_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 380 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 8 <= item.y <= line.y + y_span]
        if not popup:
            raise LookupError("Edge Blend menu for %r did not open" % label)
        return EdgeBlendMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True,
               y_span: int = 300) -> None:
        menu = self.open_menu_y(label, y_span, occurrence=occurrence,
                                contains=contains)
        menu.choose(item, exact=item_exact)

    # -------------------------------------------------------------- numbers
    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, exact: bool = True,
                   settle: float = 0.2, left: bool = False) -> "OcrLine":
        lines = self.lines()
        line = (self.find_left(label, exact=exact, index=occurrence) if left
                else self.find(label, exact=exact, index=occurrence, lines=lines))
        value_line = None
        for other in lines:
            if other is line or other.x <= line.x + 40:
                continue
            if abs(other.y - line.y) > 10:
                continue
            if other.x > self.window.rect.x + self.window.rect.width:
                continue
            if re.search(r"\d", other.text) or re.search(r"[A-Za-z]", other.text):
                value_line = other
                break
        if value_line is not None and (
                re.search(r"\d", value_line.text) or
                value_line.text.strip().lower() in ("mm", "in", "deg", "degrees")):
            x = int(value_line.center[0])
            y = int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = int(line.y + max(4, line.height // 2))
        self.op.double_click(x, y)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)
        return line


class EdgeBlendEdge(_EdgeBlendPart):
    """Edge group: Select Edge, Add New Set, List, and the selection rules."""

    def line(self) -> "OcrLine":
        return self.find("Select Edge", contains=True)

    def count(self) -> int:
        return _parse_count([line.text for line in self.lines()], "SelectEdge")

    def activate(self) -> None:
        line = self.line()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Click a viewport point to add (or remove) an edge."""
        self.op.click(x, y)
        self.op.wait(settle)
        count = self.count()
        if count == 0:
            # OCR occasionally reads the row before NX repaints the count.
            self.op.wait(0.6)
            count = self.count()
        return count

    def add_new_set(self) -> None:
        """Click the ``+`` of the Edge group's Add New Set row."""
        self.window.focus()
        lines = self.lines()
        matches = [line for line in lines
                   if "addnewset" in _label_key(line.text)]
        if matches:
            line = sorted(matches, key=lambda item: (item.y, item.x))[0]
            y = self._control_y(line)
        else:
            list_line = self.find("List", exact=True)
            y = list_line.y - 28
        self.op.click(self.window.rect.x + self.window.rect.width - 25, y)
        self.op.wait(0.9)

    # ------------------------------------------------------------------ List
    def _list_row_lines(self) -> list["OcrLine"]:
        return [line for line in self.lines()
                if re.match(r"^(edgeblend|blend)\d", _label_key(line.text))]

    def list_open(self) -> bool:
        # The List header moves down by the list height while open.
        return len([line for line in self.lines()
                    if _label_key(line.text) == "list"]) > 1

    def open_list(self) -> None:
        if not self.list_open():
            header = self.find("List", exact=True, index=0)
            self.op.click(*header.center)
            self.op.wait(0.6)

    def close_list(self) -> None:
        if self.list_open():
            header = self.find("List", exact=True, index=0)
            self.op.click(*header.center)
            self.op.wait(0.6)

    def sets(self) -> list[str]:
        """Return one text row per edge-blend set in the List."""
        self.open_list()
        rows = []
        for line in sorted(self._list_row_lines(), key=lambda item: item.y):
            text = line.text.strip()
            if text:
                rows.append(text)
        return rows

    def delete_set(self, index: int = 0) -> None:
        """Delete a set using the X at the right of its List row."""
        self.open_list()
        rows = sorted(self._list_row_lines(), key=lambda item: item.y)
        if index >= len(rows):
            raise IndexError("Edge Blend set %d not found" % index)
        row = rows[index]
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 37,
                      self._control_y(row))
        self.op.wait(0.8)

    # -------------------------------------------------------- selection rules
    def _toolbar_line(self) -> "OcrLine":
        lines = self.op.ocr(full_screen=True)
        keys = {_label_key(item) for item in EDGE_BLEND_EDGE_RULES}
        matches = [line for line in lines
                   if _label_key(line.text) in keys
                   and 700 <= line.x <= 1200 and 180 <= line.y <= 280]
        if not matches:
            raise LookupError("edge-rule toolbar (Edge Rule) not found")
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def rule_menu(self) -> EdgeBlendMenu:
        """Open the viewport edge-rule dropdown."""
        line = self._toolbar_line()
        # The HUD box is a fixed-width combo in the top centre of the viewport;
        # the rule text is centred inside it, so the arrow is at a fixed x
        # regardless of which rule is currently selected.
        point = (960, line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(800, 800)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if 650 <= item.x <= 1150 and line.y - 5 <= item.y <= line.y + 300]
        if not popup:
            raise LookupError("edge-rule menu did not open")
        return EdgeBlendMenu(self.dialog, line.y, popup, point)

    def set_rule(self, rule: str) -> None:
        """Choose one of :data:`EDGE_BLEND_EDGE_RULES`."""
        wanted = _label_key(rule)
        name = next((item for item in EDGE_BLEND_EDGE_RULES
                     if _label_key(item) == wanted), None)
        if name is None:
            raise ValueError("unknown Edge Blend edge rule: %r" % rule)
        self.rule_menu().choose(name)

    set_tangent_rule = set_rule

    def selection_options(self) -> "EdgeBlendSelectionOptions":
        """Open the ``...`` selection Options window."""
        line = self._toolbar_line()
        point = (1002, line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.8)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return EdgeBlendSelectionOptions(self.dialog, win)


class EdgeBlendSelectionOptions(_EdgeBlendPart):
    """The viewport ``...`` Options window (Chain Between / Tangent Angle)."""

    TITLE = "Options"

    def __init__(self, dialog: "EdgeBlendDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def chain_between(self) -> bool:
        for line in self.lines():
            if _label_key(line.text) == "chainbetween":
                return self._checked(line)
        return False

    def toggle_chain_between(self) -> None:
        line = self.find("Chain Between")
        self._checkbox_click(line)

    def set_tangent_angle(self, value: float | int | str) -> None:
        self.set_number("Tangent Angle (Degrees)", value, exact=False)

    def close(self) -> None:
        line = self.find("Close")
        self.op.click(*line.center)
        self.op.wait(0.5)


class EdgeBlendContinuity(_EdgeBlendPart):
    """Continuity select: G1 (Tangent) / G2 (Curvature)."""

    def mode(self) -> str | None:
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "continuity"), None)
        if label is None:
            return None
        best = None
        for line in lines:
            if abs(line.y - label.y) <= 12 and line.x > label.x + 80:
                seen = _label_key(line.text)
                if not seen:
                    continue
                for mode in EDGE_BLEND_CONTINUITY:
                    wanted = _label_key(mode)
                    if (wanted == seen
                            or (len(seen) >= 6 and wanted.startswith(seen))
                            or (len(wanted) >= 6 and seen.startswith(wanted))):
                        best = mode
        return best

    def menu(self) -> EdgeBlendMenu:
        return self.open_menu_y("Continuity", 260)

    def set_mode(self, mode: str) -> None:
        wanted = _label_key(mode).replace("_", "").replace("-", "")
        mapping = {
            "g1": "G1 (Tangent)",
            "g1tangent": "G1 (Tangent)",
            "tangent": "G1 (Tangent)",
            "g1(tangent)": "G1 (Tangent)",
            "g2": "G2 (Curvature)",
            "g2curvature": "G2 (Curvature)",
            "curvature": "G2 (Curvature)",
            "g2(curvature)": "G2 (Curvature)",
        }
        name = mapping.get(wanted)
        if name is None:
            raise ValueError("unknown Edge Blend continuity: %r" % mode)
        self.menu().choose(name)

    def toggle_shortcuts(self) -> None:
        self.menu().choose("Show Shortcuts")


class EdgeBlendShape(_EdgeBlendPart):
    """Shape select: Circular / Conic and the conic method menu."""

    def mode(self) -> str | None:
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "shape"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 12 and line.x > label.x + 80:
                for mode in EDGE_BLEND_SHAPES:
                    if _label_key(mode) == _label_key(line.text):
                        return mode
        return None

    def menu(self) -> EdgeBlendMenu:
        return self.open_menu_y("Shape", 240)

    def set_mode(self, mode: str) -> None:
        wanted = _label_key(mode)
        mapping = {"circular": "Circular", "conic": "Conic"}
        name = mapping.get(wanted)
        if name is None:
            raise ValueError("unknown Edge Blend shape: %r" % mode)
        self.menu().choose(name)

    def toggle_shortcuts(self) -> None:
        self.menu().choose("Show Shortcuts")

    def conic_method(self) -> str | None:
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "conicmethod"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 10 and line.x > label.x + 80:
                for method in EDGE_BLEND_CONIC_METHODS:
                    wanted = _label_key(method)
                    seen = _label_key(line.text)
                    if wanted == seen or (len(seen) >= 8 and wanted.startswith(seen)):
                        return method
        return None

    def conic_method_menu(self) -> EdgeBlendMenu:
        return self.open_menu_y("Conic Method", 200)

    def set_conic_method(self, method: str) -> None:
        wanted = _label_key(method)
        match = next((item for item in EDGE_BLEND_CONIC_METHODS
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown Edge Blend conic method: %r" % method)
        self.conic_method_menu().choose(match)


class EdgeBlendRadius(_EdgeBlendPart):
    """The radius / rho fields of the Edge group."""

    def fields(self) -> list[str]:
        rows = []
        for label in ("Radius 1", "Rho 1", "Boundary Radius 1",
                      "Center Radius 1"):
            try:
                self.find_left(label, exact=True)
            except LookupError:
                continue
            rows.append(label)
        return rows

    def value(self, label: str = "Radius 1") -> str | None:
        lines = self.lines()
        try:
            line = next(item for item in lines
                        if _label_key(item.text) == _label_key(label)
                        and item.x < self.window.rect.x + 120)
        except StopIteration:
            return None
        for other in lines:
            if abs(other.y - line.y) <= 8 and other.x > line.x + 40:
                if other.x > self.window.rect.x + self.window.rect.width:
                    continue
                return other.text.strip()
        return None

    def set_value(self, value: float | int | str) -> None:
        self.set_number("Radius 1", value)

    set_radius = set_value

    def set_boundary(self, value: float | int | str) -> None:
        self.set_number("Boundary Radius 1", value, exact=False)

    def set_center(self, value: float | int | str) -> None:
        self.set_number("Center Radius 1", value, exact=False)

    def set_rho(self, value: float | int | str) -> None:
        self.set_number("Rho 1", value, exact=False)


class EdgeBlendVariableRadius(_EdgeBlendPart):
    """Variable Radius group."""

    def expanded(self) -> bool:
        return any(_label_key(line.text) == "specifyradiuspoint"
                   for line in self.lines())

    def expand(self) -> None:
        if not self.expanded():
            header = self.find_left("Variable Radius")
            self.op.click(*header.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            header = self.find_left("Variable Radius")
            self.op.click(*header.center)
            self.op.wait(0.5)

    def specify_point(self) -> None:
        """Arm the radius-point picker (row label then method icon)."""
        self.expand()
        line = self.find("Specify Radius Point")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.3)
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      self._control_y(line))
        self.op.wait(1.8)

    def pick_point(self, x: int, y: int) -> None:
        """Click a viewport point after :meth:`specify_point`."""
        self.op.click(x, y)
        self.op.wait(1.6)

    def soft_radius_change(self) -> bool:
        self.expand()
        line = self.find("Soft Radius Change at End")
        return self._checked(line)

    def toggle_soft_radius_change(self) -> None:
        self.expand()
        self._checkbox_click(self.find("Soft Radius Change at End"))

    def list_open(self) -> bool:
        self.expand()
        return any(re.match(r"^(rad|r)\d", _label_key(line.text))
                   for line in self.lines())

    def open_list(self) -> None:
        self.expand()
        if not self.list_open():
            header = self.find("List", exact=True, index=1)
            self.op.click(*header.center)
            self.op.wait(0.6)

    def close_list(self) -> None:
        if self.list_open():
            header = self.find("List", exact=True, index=1)
            self.op.click(*header.center)
            self.op.wait(0.6)


class EdgeBlendCornerSetback(_EdgeBlendPart):
    """Corner Setback group."""

    def expanded(self) -> bool:
        return any(_label_key(line.text) == "selectendpoint"
                   for line in self.lines())

    def expand(self) -> None:
        if not self.expanded():
            header = self.find_left("Corner Setback")
            self.op.click(*header.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            header = self.find_left("Corner Setback")
            self.op.click(*header.center)
            self.op.wait(0.5)

    def select_end_point(self) -> None:
        self.expand()
        line = self.find("Select End Point")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.3)
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      self._control_y(line))
        self.op.wait(1.8)

    def pick_point(self, x: int, y: int) -> None:
        self.op.click(x, y)
        self.op.wait(1.6)

    def set_value(self, value: float | int | str) -> None:
        """Fill the Corner Setback value field."""
        self.expand()
        try:
            self.set_number("Corner Setback", value, left=True, occurrence=1)
        except LookupError:
            self.set_number("Corner Setback", value, left=True)

    def include_with_corner(self) -> bool:
        self.expand()
        line = self.find("Include with Corner")
        return self._checked(line)

    def toggle_include_with_corner(self) -> None:
        self.expand()
        line = self.find("Include with Corner")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.4)


class EdgeBlendStopShort(_EdgeBlendPart):
    """Stop Short of Corner group."""

    def expanded(self) -> bool:
        return any(_label_key(line.text) == "limit"
                   for line in self.lines())

    def expand(self) -> None:
        if not self.expanded():
            header = self.find_left("Stop Short of Corner")
            self.op.click(*header.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            header = self.find_left("Stop Short of Corner")
            self.op.click(*header.center)
            self.op.wait(0.5)

    def select_end_point(self) -> None:
        self.expand()
        line = self.find("Select End Point")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.3)
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      self._control_y(line))
        self.op.wait(1.8)

    def pick_point(self, x: int, y: int) -> None:
        self.op.click(x, y)
        self.op.wait(1.6)

    def limit(self) -> str | None:
        self.expand()
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "limit"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 8 and line.x > label.x + 80:
                return line.text.strip()
        return None

    def limit_menu(self) -> EdgeBlendMenu:
        self.expand()
        return self.open_menu_y("Limit", 180)

    def set_limit(self, name: str) -> None:
        wanted = _label_key(name)
        match = next((item for item in EDGE_BLEND_STOP_SHORT_LIMITS
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown Stop Short limit: %r" % name)
        self.limit_menu().choose(match)


class EdgeBlendLengthLimit(_EdgeBlendPart):
    """Length Limit group."""

    def expanded(self) -> bool:
        return any(_label_key(line.text) == "enablelengthlimit"
                   for line in self.lines())

    def expand(self) -> None:
        if not self.expanded():
            header = self.find_left("Length Limit")
            self.op.click(*header.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            header = self.find_left("Length Limit")
            self.op.click(*header.center)
            self.op.wait(0.5)

    def enabled(self) -> bool:
        return any(_label_key(line.text) == "limitobject"
                   for line in self.lines())

    def enable(self) -> None:
        self.expand()
        if not self.enabled():
            self._checkbox_click(self.find("Enable Length Limit"))
            self.op.wait(1.2)

    def disable(self) -> None:
        self.expand()
        if self.enabled():
            self._checkbox_click(self.find("Enable Length Limit"))
            self.op.wait(1.2)

    def limit_object(self) -> str | None:
        if not self.enabled():
            return None
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "limitobject"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 8 and line.x > label.x + 80:
                return line.text.strip()
        return None

    def limit_object_menu(self) -> EdgeBlendMenu:
        return self.open_menu_y("Limit Object", 200)

    def set_limit_object(self, name: str) -> None:
        wanted = _label_key(name)
        match = next((item for item in EDGE_BLEND_LENGTH_LIMIT_OBJECTS
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown Length Limit object: %r" % name)
        self.limit_object_menu().choose(match)

    def specify_plane(self) -> None:
        """Arm the Specify Plane picker (opens NX's Plane dialog)."""
        line = self.find("Specify Plane")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.3)
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      self._control_y(line))
        self.op.wait(1.6)

    def trim_to_limit_object(self) -> bool:
        self.expand()
        return self._checked(self.find("Trim to Limit Object"))

    def toggle_trim_to_limit_object(self) -> None:
        self.expand()
        self._checkbox_click(self.find("Trim to Limit Object"))

    def specify_trim_location_point(self) -> None:
        line = self.find("Specify Trim Location Point")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.3)
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      self._control_y(line))
        self.op.wait(1.8)

    def pick_point(self, x: int, y: int) -> None:
        self.op.click(x, y)
        self.op.wait(1.6)

    def add_new_set(self) -> None:
        self.expand()
        self.window.focus()
        lines = self.lines()
        matches = [line for line in lines
                   if "addnewset" in _label_key(line.text)]
        if matches:
            line = sorted(matches, key=lambda item: (item.y, item.x))[-1]
            y = self._control_y(line)
        else:
            list_line = self.find_left("List", index=1)
            y = list_line.y - 28
        self.op.click(self.window.rect.x + self.window.rect.width - 25, y)
        self.op.wait(0.9)

    def list_open(self) -> bool:
        return any(re.match(r"^(lengthlimit|limit)\d", _label_key(line.text))
                   for line in self.lines())

    def open_list(self) -> None:
        if not self.list_open():
            header = self.find_left("List", index=1)
            self.op.click(*header.center)
            self.op.wait(0.6)

    def close_list(self) -> None:
        if self.list_open():
            header = self.find_left("List", index=1)
            self.op.click(*header.center)
            self.op.wait(0.6)


class EdgeBlendOverflow(_EdgeBlendPart):
    """Overflow group: Preferred / Explicit / Overlap."""

    def expanded(self) -> bool:
        return any(_label_key(line.text) == "preferred"
                   for line in self.lines())

    def expand(self) -> None:
        if not self.expanded():
            header = self.find_left("Overflow")
            self.op.click(*header.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            header = self.find_left("Overflow")
            self.op.click(*header.center)
            self.op.wait(0.5)

    # ------------------------------------------------------------- Preferred
    def preferred_expanded(self) -> bool:
        keys = {_label_key(line.text) for line in self.lines()}
        return any(_label_key(item) in keys
                   for item in EDGE_BLEND_OVERFLOW_PREFERENCES)

    def expand_preferred(self) -> None:
        self.expand()
        if not self.preferred_expanded():
            line = self.find("Preferred")
            self.op.click(*line.center)
            self.op.wait(0.6)

    def collapse_preferred(self) -> None:
        if self.preferred_expanded():
            line = self.find("Preferred")
            self.op.click(*line.center)
            self.op.wait(0.5)

    def preferred(self) -> str | None:
        """Return the selected Preferred mode when the section is open."""
        if not self.preferred_expanded():
            return None
        lines = self.lines()
        for line in lines:
            for item in EDGE_BLEND_OVERFLOW_PREFERENCES:
                if _label_key(line.text) == _label_key(item):
                    return item
        return None

    def set_preferred(self, name: str) -> None:
        wanted = _label_key(name)
        match = next((item for item in EDGE_BLEND_OVERFLOW_PREFERENCES
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown Overflow preferred mode: %r" % name)
        self.expand_preferred()
        line = self.find(match)
        self.op.click(*line.center)
        self.op.wait(0.6)

    # -------------------------------------------------------------- Explicit
    def force_roll_count(self) -> int:
        return _parse_count([line.text for line in self.lines()],
                            "SelectEdgetoForceRollon")

    def prohibit_roll_count(self) -> int:
        return _parse_count([line.text for line in self.lines()],
                            "SelectEdgetoProhibitRollon")

    def select_force_roll_at(self, x: int, y: int) -> int:
        self.op.click(x, y)
        self.op.wait(1.2)
        return self.force_roll_count()

    def select_prohibit_roll_at(self, x: int, y: int) -> int:
        self.op.click(x, y)
        self.op.wait(1.2)
        return self.prohibit_roll_count()

    # --------------------------------------------------------------- Overlap
    def overlap_expanded(self) -> bool:
        return any(_label_key(line.text) == "preference"
                   for line in self.lines())

    def expand_overlap(self) -> None:
        self.expand()
        if not self.overlap_expanded():
            line = self.find("Overlap")
            self.op.click(*line.center)
            self.op.wait(0.6)

    def collapse_overlap(self) -> None:
        if self.overlap_expanded():
            line = self.find("Overlap")
            self.op.click(*line.center)
            self.op.wait(0.5)

    def overlap_preference(self) -> str | None:
        if not self.overlap_expanded():
            return None
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "preference"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 8 and line.x > label.x + 80:
                return line.text.strip()
        return None

    def overlap_preference_menu(self) -> EdgeBlendMenu:
        self.expand_overlap()
        return self.open_menu_y("Preference", 200)

    def set_overlap_preference(self, name: str) -> None:
        menu = self.overlap_preference_menu()
        menu.choose(name, exact=False, index=0)

    def blend_order(self) -> str | None:
        if not self.overlap_expanded():
            return None
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "blendorder"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 8 and line.x > label.x + 80:
                return line.text.strip()
        return None

    def blend_order_menu(self) -> EdgeBlendMenu:
        self.expand_overlap()
        return self.open_menu_y("Blend Order", 200)

    def set_blend_order(self, name: str) -> None:
        self.blend_order_menu().choose(name, exact=False, index=0)


class EdgeBlendSettings(_EdgeBlendPart):
    """Settings group: five check boxes and Tolerance."""

    def expanded(self) -> bool:
        return any(_label_key(line.text) == "tolerance"
                   for line in self.lines())

    def expand(self) -> None:
        if not self.expanded():
            header = self.find_left("Settings")
            self.op.click(*header.center)
            self.op.wait(0.6)

    def collapse(self) -> None:
        if self.expanded():
            header = self.find_left("Settings")
            self.op.click(*header.center)
            self.op.wait(0.5)

    def checkbox(self, label: str) -> bool:
        self.expand()
        return self._checked(self.find_left(label, exact=False))

    def toggle(self, label: str) -> None:
        self.expand()
        self._checkbox_click(self.find_left(label, exact=False))

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.set_number("Tolerance", value)

    def toggle_patch_mixed_convexity(self) -> None:
        self.toggle("Patch Mixed-convexity Corner")

    def toggle_remove_self_intersections(self) -> None:
        self.toggle("Remove Self-intersections")

    def toggle_patch_complex_geometry(self) -> None:
        self.toggle("Patch Areas of Complex Geometry")

    def toggle_limit_blend_failure_areas(self) -> None:
        self.toggle("Limit Blend to Avoid Failure Areas")

    def toggle_segment_blend(self) -> None:
        self.toggle("Segment Blend to Match Face Segments")


class EdgeBlendFooter(_EdgeBlendPart):
    """Footer controls: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        for line in self.lines():
            if _label_key(line.text) == "preview":
                return self._checked(line)
        return False

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        self._checkbox_click(line)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def _button(self, label: str) -> None:
        line = self.find(label, exact=False)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)

    def ok(self) -> None:
        self._button("OK")

    def apply(self) -> None:
        self._button("Apply")

    def cancel(self) -> None:
        self._button("Cancel")


class EdgeBlendFavoriteDialog(_EdgeBlendPart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "EdgeBlendDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _field_line(self, label: str) -> "OcrLine":
        matches = [line for line in self.lines()
                   if _label_key(line.text) == _label_key(label)]
        if not matches:
            raise LookupError("favorite field %r not found" % label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
        self.window.focus()
        self.op.click(self.window.rect.x + 200, self._control_y(line))
        self.op.wait(0.2)
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
        self.op.type_text(text)
        self.op.wait(0.2)

    def set_favorite(self, text: str) -> None:
        self._fill("Favorite", text)

    def set_name(self, text: str) -> None:
        self._fill("Name", text)

    def set_description(self, text: str) -> None:
        self._fill("Description", text)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class EdgeBlendQuickEdit:
    """The floating ``Radius`` popup shown near a picked edge."""

    def __init__(self, dialog: "EdgeBlendDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lines(self) -> list["OcrLine"]:
        self.dialog.refresh()
        full = self.op.ocr(full_screen=True)
        out = []
        for line in full:
            if line.x > self.dialog.window.rect.x - 20:
                continue
            key = _label_key(line.text)
            if key in ("radius", "radius1"):
                out.append(line)
        return out

    def _value_line(self) -> "OcrLine | None":
        lines = self.lines()
        if not lines:
            return None
        label = sorted(lines, key=lambda item: (item.y, item.x))[0]
        patch = self.op.ocr(region=(
            label.x + label.width - 4, label.y - 6,
            max(80, 180), label.height + 12))
        numbers = [item for item in patch if re.search(r"\d", item.text)]
        if not numbers:
            return None
        return sorted(numbers, key=lambda item: (item.y, item.x))[0]

    def value(self) -> str | None:
        line = self._value_line()
        if line is None:
            return None
        return line.text.strip()

    def set_value(self, value: float | int | str) -> None:
        target = self._value_line()
        if target is None:
            raise LookupError("floating Radius quick edit not found")
        self.op.double_click(*target.center)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.6)


class EdgeBlendDialog:
    """The whole NX Edge Blend dialog and its group objects."""

    TITLE = "Edge Blend"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.edge = EdgeBlendEdge(self)
        self.continuity = EdgeBlendContinuity(self)
        self.shape = EdgeBlendShape(self)
        self.radius = EdgeBlendRadius(self)
        self.variable_radius = EdgeBlendVariableRadius(self)
        self.corner_setback = EdgeBlendCornerSetback(self)
        self.stop_short = EdgeBlendStopShort(self)
        self.length_limit = EdgeBlendLengthLimit(self)
        self.overflow = EdgeBlendOverflow(self)
        self.settings = EdgeBlendSettings(self)
        self.footer = EdgeBlendFooter(self)
        self.quick_edit = EdgeBlendQuickEdit(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "EdgeBlendDialog":
        """Return the open Edge Blend dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE),
                        None)
        if existing is None:
            op.focus()
            # Home > Edge Blend.  The calibrated ribbon button works on the
            # 1832x1026 NX 2606 layout; command search is the fallback.
            for _attempt in range(2):
                op.click(438, 100)
                deadline = _now() + max(timeout, 3.0)
                while _now() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.2)
                if existing is not None:
                    break
            if existing is None:
                # A search box that still holds text can swallow the first
                # ribbon click; dismiss it before trying command search.
                op.chord("escape")
                op.wait(0.4)
                try:
                    op.invoke_search_command("Edge Blend")
                except Exception:
                    pass
                deadline = _now() + max(timeout, 8.0)
                while _now() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Edge Blend dialog did not appear")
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

    def lines(self) -> list["OcrLine"]:
        """OCR the whole dialog column.

        The docked window's own rectangle only reports its short header, so
        the column is read past the window bottom while groups are open.
        """
        self.refresh()
        x = self.window.rect.x
        y = max(0, self.window.rect.y)
        width = self.window.rect.width
        height = max(self.window.rect.height, _DIALOG_BOTTOM - y)
        height = min(height, 1026 - y)
        lines = self.op.ocr(region=(x, y, width, height))
        return [line for line in lines
                if x - 8 <= line.x <= x + width + 8 and line.y <= _DIALOG_BOTTOM]

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> EdgeBlendMenu:
        """Open the title-bar gear (Dialog Options)."""
        self.refresh()
        self.window.focus()
        point = (self.window.rect.x + 10, self.window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [line for line in full
                 if self.window.rect.x - 60 <= line.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y - 20 <= line.y <= self.window.rect.y + 340]
        return EdgeBlendMenu(self, 0, popup, point)

    def mode(self) -> str:
        """Return ``"more"`` or ``"less"`` for the dialog layout."""
        keys = {_label_key(line.text) for line in self.lines()}
        return "more" if "variableradius" in keys else "less"

    def set_dialog_mode(self, mode: str) -> None:
        """Switch with the gear menu: ``more`` or ``less``."""
        wanted = mode.strip().lower()
        if wanted == "more":
            self.open_dialog_options().choose("Edge Blend (More)")
        elif wanted == "less":
            self.open_dialog_options().choose("Edge Blend (Less)")
        else:
            raise ValueError("dialog mode must be 'more' or 'less'")
        self.op.wait(0.5)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_dialog_options()
        items = menu.items
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if any(_menu_key(item) == _menu_key(name) for item in items):
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> "EdgeBlendFavoriteDialog | None":
        """Gear -> Save Favorite; may open the Save Favorite As window."""
        self.open_dialog_options().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(EdgeBlendFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return EdgeBlendFavoriteDialog(self, win)

    def save_favorite_as(self) -> EdgeBlendFavoriteDialog:
        """Gear -> Save Favorite As...; returns the form window."""
        self.open_dialog_options().choose("Save Favorite As")
        win = self.op.find_window(EdgeBlendFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return EdgeBlendFavoriteDialog(self, win)

    def collapse_dialog(self) -> None:
        self.open_dialog_options().choose("Collapse Dialog")
        self.op.wait(0.6)

    def reset(self) -> None:
        self.open_dialog_options().choose("Reset")
        self.op.wait(0.8)
        self.refresh()

    def help(self) -> None:
        self.open_dialog_options().choose("Help")
        self.op.wait(1.5)

    def close(self) -> None:
        """Close the dialog with the title-bar X (same as Cancel)."""
        self.refresh()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 24,
                      self.window.rect.y + 12)
        self.op.wait(0.8)

    # -------------------------------------------------------------- helpers
    def select_edge_at(self, x: int, y: int) -> int:
        return self.edge.select_at(x, y)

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
