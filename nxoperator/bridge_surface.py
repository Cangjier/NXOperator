"""Objects for the NX 2606 **Bridge Surface** command.

Bridge Surface is a selection-first command: Ctrl+Space -> ``Bridge Surface``
puts NX into edge-picking mode, the first picked edge (or a face near an edge)
raises the docked ``Bridge Surface`` dialog at the right edge and fills
``Select Edge 1 (1)``, the row for ``Select Edge 2`` is active, and the second
pick enables OK::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    bridge = op.open_bridge_surface(first_edge=(740, 390))
    bridge.edges.edge2.select_at(1210, 560)
    bridge.shape.edge1_continuity.set_mode("G2 (Curvature)")
    bridge.shape.edge2_continuity.set_mode("G2 (Curvature)")
    bridge.shape.flow_direction.set_mode("Isoparametric")
    bridge.shape.tangent_control.set_mode("Linear")
    bridge.shape.edge1_start.set(2)
    bridge.shape.edge1_end.set(3)
    bridge.limits.tab("Edge 2")
    bridge.limits.percent_start.set(20)
    bridge.limits.percent_end.set(80)
    bridge.limits.percent_offset.set(10)
    bridge.footer.ok()

All methods drive the real NX dialog (OCR labels + pointer / keyboard); no NX
SDK is used.

Observed NX 2606 layout (1832x1026 screen, dialog at x=1230, width 322,
height 914 by default and 964 while the Tangent Control fields are shown):

* **Edges** - two rows, each ``Edge`` / ``Curve`` radio + selection row
  (``Select Edge 1 (n)`` / ``Select Curve 1 (n)`` and the ``...2`` pair) +
  ``Reverse Direction`` button.  There is no clear (X) button: the X-like
  glyph next to ``Reverse Direction`` is that button's icon.  Switching the
  radio clears that row's selection.  While a row is active the viewport
  selection HUD shows ``Infer Curves``.
* **Shape** - ``Edge 1 Continuity`` and ``Edge 2 Continuity`` (G0 Position,
  G1 Tangent, G2 Curvature, G3 Flow), each followed by ``Reverse Direction``;
  ``Flow Direction`` (Not Specified / Isoparametric / Perpendicular /
  Adjacent Edges); ``Tangent Control`` (Constant / Linear).
  ``Constant`` shows ``Edge 1 Constant`` / ``Edge 2 Constant`` (default 1).
  ``Linear`` replaces them with ``Edge 1 Start`` / ``Edge 1 End`` /
  ``Edge 2 Start`` / ``Edge 2 End`` (defaults 1).  ``Show Shortcuts`` is a
  menu row, not a mode.
* **Edge Limit** - ``Link Start Handles``, ``Link End Handles``, tabs
  ``Edge 1`` / ``Edge 2``, ``End to End``, then ``%Start`` (0), ``%End``
  (100) and ``%Offset`` (0), each with a slider track under the field.
  Values are per edge.  Linking start handles makes a %Start edit on one
  edge apply to both; linking end handles does the same for %End.  Turning
  on ``End to End`` sets %Start=0 and %End=100 for both edges and clears the
  two link check boxes.  The initial limit values are 0 / 100 / 0.
* **Settings** - ``Preview`` check box (checked) and ``Show Result`` button.
* **Footer** - OK / Apply / Cancel.  OK reads ``OK >`` (enabled) only when
  both selection rows are filled; Apply creates and keeps the dialog open,
  OK creates and closes, Cancel closes without creating.
* **Title bar** - gear menu (Dialog Options Less/More, Hide/Show Collapsed
  Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help),
  Help (?) and Close (X).  Reset in NX 2606 was observed to rebuild the
  dialog: Tangent Control went back to Constant, Edge Limit to 0 / 100 / 0
  and Edge 2 Continuity to G1, while Edge 1 Continuity (G2), both edge
  selections and the last numeric Shape fields stayed; Flow Direction came
  back as Isoparametric.  Reset is therefore not a way to clear the edge
  rows.  "Dialog Options" is only listed while the dialog is in the Less
  style.
"""

from __future__ import annotations

import os
import tempfile
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimChoice,
    TrimCheck,
    TrimDialog,
    TrimDialogOptions,
    TrimFooter,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _canonical,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "BRIDGE_SURFACE_TITLE",
    "BRIDGE_SURFACE_EDGE_MODES",
    "BRIDGE_SURFACE_CONTINUITY",
    "BRIDGE_SURFACE_FLOW_DIRECTIONS",
    "BRIDGE_SURFACE_TANGENT_CONTROLS",
    "BRIDGE_SURFACE_GROUPS",
    "BRIDGE_SURFACE_HUD_RULES",
    "BridgeSurfaceDialog",
    "BridgeSurfaceCheck",
    "BridgeSurfaceEdges",
    "BridgeSurfaceEnd",
    "BridgeSurfaceShape",
    "BridgeSurfaceLimits",
    "BridgeSurfaceLimitValue",
    "BridgeSurfaceSettings",
    "BridgeSurfaceFooter",
    "BridgeSurfaceDialogOptions",
    "BridgeSurfaceHud",
]

BRIDGE_SURFACE_TITLE = "Bridge Surface"
#: Edge / Curve radio of each side.
BRIDGE_SURFACE_EDGE_MODES = ("Edge", "Curve")
#: Continuity dropdown values, in NX order.
BRIDGE_SURFACE_CONTINUITY = (
    "G0 (Position)", "G1 (Tangent)", "G2 (Curvature)", "G3 (Flow)")
#: Flow Direction dropdown values.
BRIDGE_SURFACE_FLOW_DIRECTIONS = (
    "Not Specified", "Isoparametric", "Perpendicular", "Adjacent Edges")
#: Tangent Control dropdown values.
BRIDGE_SURFACE_TANGENT_CONTROLS = ("Constant", "Linear")
#: Collapsible group headers, top to bottom.
BRIDGE_SURFACE_GROUPS = ("Edges", "Shape", "Edge Limit", "Settings")
#: Selection rule shown in the viewport HUD while picking an edge.
BRIDGE_SURFACE_HUD_RULES = ("Infer Curves",)


def _end_key(which: int) -> str:
    return "Edge %d" % (1 if int(which) == 1 else 2)


class BridgeSurfaceSelection(TrimSelection):
    """``Select Edge n (m)`` / ``Select Curve n (m)`` selection row."""

    def __init__(self, dialog: "BridgeSurfaceDialog", which: int,
                 kind: str = "Edge") -> None:
        self.which = 1 if int(which) == 1 else 2
        self.kind = kind
        super().__init__(dialog, "Select %s %d" % (kind, self.which),
                         "Select%s%d" % (kind, self.which))

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if wanted in _label_key(line.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        if matches:
            return matches[0]
        # The active row can be rendered as a bare "Edge n" / "Curve n" line
        # while NX waits for the pick; report it with a count of 0.
        short = [line for line in source
                 if _label_key(line.text) == _label_key("%s %d" % (
                     self.kind, self.which))]
        if short:
            return short[0]
        raise LookupError("Bridge Surface selection %r not found" % self.label)

    def count(self) -> int:
        try:
            text = self.row().text
        except LookupError:
            return 0
        if "Select" not in text:
            return 0
        from .trim import _count_of
        return max(0, _count_of(text, self.prefix))

    def clear(self) -> None:  # pragma: no cover - documented limitation
        """Not available: Bridge Surface has no clear button.

        Switching the Edge/Curve radio empties the row; use
        :attr:`BridgeSurfaceEnd.clear` which does exactly that.
        """
        raise NotImplementedError(
            "Bridge Surface has no clear button; use end.clear() to switch "
            "the radio and empty the row")


class BridgeSurfaceEnd:
    """One side of the Edges group: radio mode, selection row, direction."""

    def __init__(self, dialog: "BridgeSurfaceDialog", which: int,
                 reverse_line) -> None:
        self.dialog = dialog
        self.which = 1 if int(which) == 1 else 2
        self.op = dialog.op
        self._reverse_line = reverse_line

    # ------------------------------------------------------------- radio
    def _selection_row(self, lines=None):
        """The Select Edge/Curve row, located without touching mode()."""
        source = self.dialog.lines() if lines is None else list(lines)
        wanted = ("selectedge%d" % self.which, "selectcurve%d" % self.which)
        matches = [line for line in source
                   if _label_key(line.text).startswith(wanted)]
        if matches:
            matches.sort(key=lambda item: (item.y, item.x))
            return matches[0]
        # The active row may be rendered as a bare "Edge n" / "Curve n" line.
        short = [line for line in source
                 if _label_key(line.text) in (
                     "edge%d" % self.which, "curve%d" % self.which)
                 and line.y > 60]
        if short:
            short.sort(key=lambda item: (item.y, item.x))
            return short[0]
        return None

    def _radio_lines(self) -> "list[OcrLine]":
        lines = self.dialog.lines()
        row = self._selection_row(lines=lines)
        if row is None:
            raise LookupError("Bridge Surface selection row not found")
        top = max((line.y for line in lines
                   if _label_key(line.text) == "edges"
                   and line.y < row.y), default=0)
        candidates = [line for line in lines
                      if top < line.y < row.y
                      and _label_key(line.text).replace("o", "")
                      in ("edge", "curve")]
        candidates.sort(key=lambda item: (item.x, item.y))
        return candidates

    def mode(self) -> str:
        """Current radio: the unselected glyph is OCR'd with a leading O."""
        try:
            for line in self._radio_lines():
                raw = line.text.strip()
                key = _label_key(raw).replace("o", "")
                if key == "edge" and not raw.startswith("O"):
                    return "Edge"
                if key == "curve" and not raw.startswith("O"):
                    return "Curve"
        except Exception:
            pass
        return getattr(self, "_mode", "Edge")

    def set_mode(self, mode: str) -> None:
        name = _canonical(str(mode).strip(), BRIDGE_SURFACE_EDGE_MODES)
        if name is None:
            raise ValueError("unknown Edge/Curve mode: %r" % mode)
        if self.mode() == name:
            return
        target = next((line for line in self._radio_lines()
                       if _label_key(line.text).replace("o", "")
                       == _label_key(name)), None)
        if target is None:
            raise LookupError("Bridge Surface radio %r not found" % mode)
        self.dialog.window.focus()
        self.op.click(*target.center)
        self.op.wait(1.2)
        self._mode = name

    # --------------------------------------------------------- selection
    @property
    def selection(self) -> BridgeSurfaceSelection:
        return BridgeSurfaceSelection(self.dialog, self.which,
                                      self.mode() if self.mode() == "Curve"
                                      else "Edge")

    def count(self) -> int:
        try:
            return self.selection.count()
        except Exception:
            return 0

    def activate(self) -> None:
        self.selection.activate()

    def select_at(self, x: int, y: int, *, settle: float = 1.5) -> int:
        self.selection.select_at(x, y, settle=settle)

    def clear(self) -> None:
        """Empty the row by switching the radio to the other kind and back."""
        mode = self.mode()
        other = "Curve" if mode == "Edge" else "Edge"
        self.set_mode(other)
        self.set_mode(mode)

    def reverse_direction(self) -> None:
        line = self._reverse_line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)


class BridgeSurfaceEdges:
    """Edges group: the Edge 1 / Edge 2 rows."""

    def __init__(self, dialog: "BridgeSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.edge1 = BridgeSurfaceEnd(
            dialog, 1, lambda: self._reverse_line(0))
        self.edge2 = BridgeSurfaceEnd(
            dialog, 2, lambda: self._reverse_line(1))

    def _reverse_lines(self) -> "list[OcrLine]":
        lines = self.dialog.lines()
        shape = next(line for line in lines
                     if _label_key(line.text) == "shape"
                     and line.y > 150)
        revs = [line for line in lines
                if _label_key(line.text) == "reversedirection"
                and line.y < shape.y]
        revs.sort(key=lambda item: (item.y, item.x))
        return revs

    def _reverse_line(self, index: int) -> "OcrLine":
        revs = self._reverse_lines()
        if len(revs) <= index:
            raise LookupError("Bridge Surface Reverse Direction row not found")
        return revs[index]

    def reverse_edge1_direction(self) -> None:
        self.edge1.reverse_direction()

    def reverse_edge2_direction(self) -> None:
        self.edge2.reverse_direction()


class BridgeSurfaceShape:
    """Shape group: continuities, flow direction, tangent control, values."""

    def __init__(self, dialog: "BridgeSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        make = lambda label, values: TrimChoice(
            dialog, label, values, y_span=260)
        self.edge1_continuity = make(
            "Edge 1 Continuity", BRIDGE_SURFACE_CONTINUITY)
        self.edge2_continuity = make(
            "Edge 2 Continuity", BRIDGE_SURFACE_CONTINUITY)
        self.flow_direction = make(
            "Flow Direction", BRIDGE_SURFACE_FLOW_DIRECTIONS)
        self.tangent_control = make(
            "Tangent Control", BRIDGE_SURFACE_TANGENT_CONTROLS)
        # Constant fields
        self.edge1_constant = TrimValue(dialog, "Edge 1 Constant")
        self.edge2_constant = TrimValue(dialog, "Edge 2 Constant")
        # Linear fields
        self.edge1_start = TrimValue(dialog, "Edge 1 Start")
        self.edge1_end = TrimValue(dialog, "Edge 1 End")
        self.edge2_start = TrimValue(dialog, "Edge 2 Start")
        self.edge2_end = TrimValue(dialog, "Edge 2 End")

    def _reverse_lines(self) -> "list[OcrLine]":
        lines = self.dialog.lines()
        shape = next(line for line in lines
                     if _label_key(line.text) == "shape" and line.y > 150)
        limit = next(line for line in lines
                     if _label_key(line.text) == "edgelimit"
                     and line.y > shape.y)
        revs = [line for line in lines
                if _label_key(line.text) == "reversedirection"
                and shape.y < line.y < limit.y]
        revs.sort(key=lambda item: (item.y, item.x))
        return revs

    def reverse_edge1_direction(self) -> None:
        revs = self._reverse_lines()
        if not revs:
            raise LookupError("Shape Reverse Direction rows not found")
        self.op.click(*revs[0].center)
        self.op.wait(1.0)

    def reverse_edge2_direction(self) -> None:
        revs = self._reverse_lines()
        if len(revs) < 2:
            raise LookupError("Shape Reverse Direction rows not found")
        self.op.click(*revs[1].center)
        self.op.wait(1.0)

    def tangent_control_mode(self) -> str | None:
        try:
            return self.tangent_control.mode()
        except Exception:
            return None

    def fields(self) -> list[str]:
        """Visible numeric field labels of the Shape group."""
        names = []
        for candidate in ("edge1_constant", "edge2_constant",
                          "edge1_start", "edge1_end",
                          "edge2_start", "edge2_end"):
            try:
                getattr(self, candidate).value()
                names.append(candidate)
            except Exception:
                pass
        return names

    def set_continuity(self, which: int, value: str) -> None:
        target = (self.edge1_continuity if int(which) == 1
                  else self.edge2_continuity)
        target.set_mode(value)

    def set_flow_direction(self, value: str) -> None:
        self.flow_direction.set_mode(value)

    def set_tangent_control(self, value: str) -> None:
        self.tangent_control.set_mode(value)

    def set_constant(self, which: int, value: float | int | str) -> None:
        target = (self.edge1_constant if int(which) == 1
                  else self.edge2_constant)
        target.set(value)

    def set_linear(self, which: int, start: float | int | str,
                   end: float | int | str) -> None:
        if int(which) == 1:
            self.edge1_start.set(start)
            self.edge1_end.set(end)
        else:
            self.edge2_start.set(start)
            self.edge2_end.set(end)


_THUMB_COLOR = (0, 121, 147)


class BridgeSurfaceLimitValue(TrimValue):
    """``%Start`` / ``%End`` / ``%Offset`` field plus the slider below it.

    The slider track starts at ``window.x + 28`` and ends at
    ``window.x + 293`` (265 px) and sits 28 px below the field's value line.
    The handle is a 9 px wide teal bar (RGB 0,121,147).
    """

    TRACK_LEFT = 28
    TRACK_RIGHT = 293
    TRACK_DY = 28

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        """Locate the percent label; OCR sometimes reads ``%Start`` as
        ``%Sta%`` while the field is being edited, so match the leading
        ``%`` + first two letters instead of the exact text."""
        source = self.lines() if lines is None else list(lines)
        want = _label_key(self.label)[:2]
        matches = [item for item in source
                   if item.text.strip().startswith("%")
                   and _label_key(item.text).startswith(want)]
        if matches:
            matches.sort(key=lambda item: (item.y, item.x))
            return matches[0]
        return super().line(lines=source)

    def set(self, value: float | int | str, *,
            settle: float = 0.35) -> "OcrLine":
        """Type a value using the tolerant percent-label lookup."""
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)
        return line

    def _slider_geometry(self) -> tuple[int, int, int, int]:
        lines = self.lines()
        line = self.line(lines=lines)
        value = self._value_line(line, lines=lines, numeric=True)
        if value is None:
            raise LookupError("Bridge Surface %s value not found" % self.label)
        rect = self.window.rect
        y = value.center[1] + self.TRACK_DY
        return rect.x + self.TRACK_LEFT, rect.x + self.TRACK_RIGHT, y, value.center[0]

    def slider_fraction(self) -> float | None:
        x0, x1, y, _ = self._slider_geometry()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return None
        rect = self.window.rect
        xs = []
        for x in range(max(rect.x, x0 - 12), min(rect.x + rect.width, x1 + 12)):
            for dy in (-2, 0, 2):
                try:
                    r, g, b = shot.pixel(x - rect.x, y + dy - rect.y)
                except Exception:
                    continue
                if (r < 60 and 90 < g < 150 and 120 < b < 180):
                    xs.append(x)
        if not xs:
            return None
        center = (min(xs) + max(xs)) / 2.0
        return (center - x0) / float(x1 - x0)

    def drag_slider(self, dx: int, *, settle: float = 1.0) -> None:
        """Press the current handle and drag it dx screen pixels right."""
        x0, x1, y, _ = self._slider_geometry()
        fraction = self.slider_fraction()
        if fraction is None:
            raise LookupError("Bridge Surface %s slider handle not found"
                              % self.label)
        x = int(round(x0 + fraction * (x1 - x0)))
        self.window.focus()
        self.op.drag(x, y, x + int(dx), y)
        self.op.wait(settle)

    def move_slider_to(self, fraction: float, *, settle: float = 1.0) -> None:
        """Drag the handle to a fraction (0..1) of the track."""
        x0, x1, y, _ = self._slider_geometry()
        current = self.slider_fraction()
        if current is None:
            raise LookupError("Bridge Surface %s slider handle not found"
                              % self.label)
        target = x0 + max(0.0, min(1.0, float(fraction))) * (x1 - x0)
        source = x0 + current * (x1 - x0)
        self.window.focus()
        self.op.drag(int(round(source)), y, int(round(target)), y)
        self.op.wait(settle)

    @property
    def slider_fraction_value(self) -> float | None:
        return self.slider_fraction()


class BridgeSurfaceLimits:
    """Edge Limit group: links, per-edge tabs, End to End, percentage fields."""

    def __init__(self, dialog: "BridgeSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.link_start_handles = TrimCheck(dialog, "Link Start Handles")
        self.link_end_handles = TrimCheck(dialog, "Link End Handles")
        self.end_to_end = TrimCheck(dialog, "End to End")
        self.percent_start = BridgeSurfaceLimitValue(dialog, "%Start")
        self.percent_end = BridgeSurfaceLimitValue(dialog, "%End")
        self.percent_offset = BridgeSurfaceLimitValue(dialog, "%Offset")
        self._active = 1

    def tab(self, which: int | str) -> None:
        """Activate the ``Edge 1`` or ``Edge 2`` tab (accepts 1/2 or names)."""
        text = str(which).strip().lower().replace(" ", "")
        name = "Edge 1" if text in ("1", "edge1") else (
            "Edge 2" if text in ("2", "edge2") else None)
        if name is None:
            raise ValueError("unknown Edge Limit tab: %r" % which)
        lines = self.dialog.lines()
        header = self.dialog.find("Edge Limit", lines=lines)
        exact = [line for line in lines
                 if _label_key(line.text) == _label_key(name)
                 and line.y > header.y
                 and line.y < header.y + 130]
        if exact:
            line = exact[0]
            self.op.click(*line.center)
        else:
            merged = next((line for line in lines
                           if "Edge 1" in line.text and "Edge 2" in line.text
                           and line.y > header.y), None)
            if merged is None:
                raise LookupError("Edge Limit tabs not found")
            self.op.click(merged.x + (40 if name == "Edge 1" else 100),
                          merged.center[1])
        self.op.wait(1.0)
        self._active = 1 if name == "Edge 1" else 2

    def active_tab(self) -> int:
        """Best-effort read of the active tab (underlined tab is narrow)."""
        return self._active

    def expand(self) -> None:
        """Make sure the group is expanded (its check boxes are visible)."""
        try:
            self.link_start_handles.line()
        except Exception:
            line = self.dialog.find("Edge Limit")
            self.op.click(line.x - 10, self.dialog._row_y(line))
            self.op.wait(0.9)

    def collapse(self) -> None:
        try:
            self.link_start_handles.line()
        except Exception:
            return
        line = self.dialog.find("Edge Limit")
        self.op.click(line.x - 10, self.dialog._row_y(line))
        self.op.wait(0.9)

    def values(self) -> dict:
        return {"%Start": self.percent_start.value(),
                "%End": self.percent_end.value(),
                "%Offset": self.percent_offset.value()}

    # ------------------------------------------------ per-edge conveniences
    def set_edge(self, which: int, *, start: float | int | str | None = None,
                 end: float | int | str | None = None,
                 offset: float | int | str | None = None) -> None:
        self.tab(which)
        if start is not None:
            self.percent_start.set(start)
        if end is not None:
            self.percent_end.set(end)
        if offset is not None:
            self.percent_offset.set(offset)

    def drag_start(self, dx: int) -> None:
        self.percent_start.drag_slider(dx)

    def drag_end(self, dx: int) -> None:
        self.percent_end.drag_slider(dx)

    def drag_offset(self, dx: int) -> None:
        self.percent_offset.drag_slider(dx)


class BridgeSurfaceCheck(TrimCheck):
    """Check box whose glyph sits a fixed number of pixels left of the label.

    ``Preview`` has the check box at ``label.x - 6`` in NX 2606 (the
    inherited TrimCheck offset of -14 misses it); link check boxes use the
    inherited offset.
    """

    def __init__(self, dialog: "BridgeSurfaceDialog", label: str, *,
                 dx: int | None = None, contains: bool = False) -> None:
        super().__init__(dialog, label, contains=contains)
        self.dx = dx

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        if self.dx is None:
            return super()._checkbox_point(line)
        rect = self.window.rect
        x = max(rect.x + 5, min(line.x + self.dx, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def checked(self) -> bool:
        """Read the box interior: the NX focus highlight paints the whole
        row mint, so the inherited blue-pixel counter reports unchecked boxes
        as checked.  A tick is the only dark/teal content inside the box."""
        if self.dx is None:
            return super().checked()
        line = self.line()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return super().checked()
        rect = self.window.rect
        hits = 0
        for y in range(line.y + 6, line.y + 17):
            for x in range(line.x - 11, line.x):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 150 and g < 240 and b < 250:
                    hits += 1
        return hits >= 2


class BridgeSurfaceSettings:
    """Settings group: Preview check box and Show Result button."""

    def __init__(self, dialog: "BridgeSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.preview = BridgeSurfaceCheck(dialog, "Preview", dx=-6)
        self.show_result_button = TrimRowButton(dialog, "Show Result")

    def preview_enabled(self) -> bool:
        return self.preview.checked()

    def toggle_preview(self) -> None:
        self.preview.toggle()

    def set_preview(self, enabled: bool) -> None:
        self.preview.set_checked(bool(enabled))

    def show_result(self) -> None:
        self.show_result_button.click()


class BridgeSurfaceFooter(TrimFooter):
    """OK / Apply / Cancel."""

    def ok_enabled(self) -> bool:
        """True when NX paints the OK button enabled (reads ``OK >``)."""
        for line in self.lines():
            if _label_key(line.text) in ("ok", "ok>"):
                return ">" in line.text
        return False

    def apply_enabled(self) -> bool:
        for line in self.lines():
            if _label_key(line.text) == "apply":
                return True
        return False


class BridgeSurfaceHud:
    """Viewport selection HUD shown while an edge row is active."""

    def __init__(self, dialog: "BridgeSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rule(self) -> str | None:
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in BRIDGE_SURFACE_HUD_RULES}
        for line in full:
            if _label_key(line.text) in keys:
                return line.text.strip()
        return None

    def visible(self) -> bool:
        return self.rule() is not None


class BridgeSurfaceDialogOptions(TrimDialogOptions):
    """Gear menu + Dialog Options Less/More (same vocabulary as Trim Body)."""


class BridgeSurfaceDialog(TrimDialog):
    """The whole NX 2606 Bridge Surface dialog."""

    TITLE = BRIDGE_SURFACE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.edges = BridgeSurfaceEdges(self)
        self.shape = BridgeSurfaceShape(self)
        self.limits = BridgeSurfaceLimits(self)
        self.settings = BridgeSurfaceSettings(self)
        self.footer = BridgeSurfaceFooter(self)
        self.dialog_options = BridgeSurfaceDialogOptions(self)
        self.hud = BridgeSurfaceHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def _find(cls) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == cls.TITLE), None)

    @classmethod
    def start_command(cls, op: "NXOperator") -> None:
        """Ctrl+Space -> Bridge Surface; the command waits for Edge 1."""
        op.focus()
        op.wait(0.3)
        result = op.search("Bridge Surface")
        exact = [item for item in result
                 if _label_key(item.name) == _label_key(cls.TITLE)]
        if not exact:
            op.chord("esc")
            raise RuntimeError(
                "NX command search returned no Bridge Surface row: %r"
                % [item.name for item in result])
        op.click_search_result(exact[0], settle=1.0)
        op.wait(0.8)

    @classmethod
    def open(cls, op: "NXOperator", *, first_edge: tuple[int, int] | None = None,
             timeout: float = 25.0) -> "BridgeSurfaceDialog":
        """Return the open dialog, starting the command if needed.

        Bridge Surface is selection-first: without an existing dialog the
        command has to be started and ``first_edge`` (viewport x, y of an edge
        or of a face near an edge) picked to raise the dialog.
        """
        existing = cls._find()
        if existing is None:
            cls.start_command(op)
            if first_edge is None:
                raise RuntimeError(
                    "Bridge Surface is selection-first: pass first_edge=(x, y) "
                    "to pick Edge 1, or call start_command() and pick manually")
            op.click(*first_edge)
            deadline = _now() + max(float(timeout), 5.0)
            while _now() < deadline:
                existing = cls._find()
                if existing is not None:
                    break
                op.wait(0.4)
        if existing is None:
            raise RuntimeError("Bridge Surface dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    # ------------------------------------------------------------ selections
    def select_edge1(self, x: int, y: int, **kwargs) -> int:
        return self.edges.edge1.select_at(x, y, **kwargs)

    def select_edge2(self, x: int, y: int, **kwargs) -> int:
        return self.edges.edge2.select_at(x, y, **kwargs)

    def counts(self) -> tuple[int, int]:
        return self.edges.edge1.count(), self.edges.edge2.count()
