"""Objects for the NX 2606 **Move Edge** dialog (Synchronous Modeling).

``Move Edge`` moves one or more end-connected edges of a solid body.  On the
1832 x 1026 English NX 2606 UI the command is found through Ctrl+Space
command search (``Move Edge`` -> Commands) and opens as a 322 px wide window
docked at the top-right of the screen::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    dlg = op.open_move_edge()              # opens the command when needed
    dlg.edge.select_at(900, 434)            # Select Edge (1)
    dlg.transform.motion.value()            # "Distance"
    dlg.transform.distance.set(10)          # preview
    dlg.hud.rule()                          # "Tangent Edges"
    dlg.hud.open_rule_menu()                # five edge-selection rules
    dlg.hud.set_rule("Single Edge")
    dlg.footer.apply()                      # Move Edge (n), dialog stays open
    dlg.footer.ok()                         # closes the dialog

Everything is real pointer/keyboard UI automation located with OCR; no NX
SDK is imported.  The complete NX 2606 surface observed on this machine:

* **Title bar** - gear menu with ``Move Edge (Less)``, ``Move Edge (More)``,
  ``Save Favorite``, ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``
  and ``Help``; Reset (circular arrow) and Help (``?``) icons; close ``X``.
  ``...`` buttons at the right edge of the dialog/HUD or picker rows toggle
  the full dialog between expanded and HUD-only.
* **Edge** - ``Select Edge (n)`` (red mark until an edge is picked, green
  check afterwards).  The status bar reports the edge under the cursor, e.g.
  ``Tangent Curves : Edge of Block(1)``.  A multi-edge selection must be one
  single end-connected chain; otherwise Apply/OK reports
  ``The edges must form a single end-connected chain.``
* **Viewport HUD** - rule dropdown with exactly five entries:
  ``Single Edge``, ``Connected Edges``, ``Tangent Edges``, ``Feature Edges``
  and ``Face Edges``.  Its ``...`` (ellipsis) button opens the ``Options``
  window: ``Chain Between`` (off by default), ``Tangent Angle (Degrees)``
  (0.5000) and ``Close``.  The picker row's ``...`` button collapses the
  full dialog to the viewport HUD; NX exposes no direct restore button in
  that state, so :meth:`MoveEdgeHud.toggle_dialog` cancels the HUD-only
  command with Escape and reopens a fresh dialog.  The HUD right-hand arrow
  opens NX's Selection Scene Bar.
* **Transform** - ``Motion`` dropdown, in order: ``Distance`` (default),
  ``Distance-Angle``, ``Distance between Points``, ``Radial Distance``,
  ``Point to Point``, ``Rotate by Three Points``, ``Align Axis to Vector``,
  ``CSYS to CSYS``, ``Delta XYZ``, followed by the ``Show Shortcuts``
  toggle.  Each mode exposes its own picker rows and values
  (:data:`MOVE_EDGE_MOTION_ROWS`).
* **Picker rows** - vector rows are active pickers in the viewport and show
  green check/red cross state icons.  Their right-hand arrow opens the
  vector constructor chooser (12 choices + ``Show Shortcuts``, see
  :data:`MOVE_EDGE_VECTOR_CHOICES`); the reverse-direction button flips the
  current vector, and the ``...`` button collapses the dialog.  Collapsing
  to the HUD and pressing the HUD ``...`` button opens the standard
  secondary ``Vector`` dialog (:meth:`MoveEdgePicker.open_vector_dialog`).
  Point and CSYS rows pick in the viewport the same way.
* **Values** - ``Distance``, ``Angle`` and the ``Delta XYZ`` X/Y/Z cells are
  editable NX numeric fields (mm / degrees).  Their drop-down opens the NX
  value menu (Measure..., Formula..., f(x) Function... and friends).
  ``Delta XYZ`` also has ``Reference`` with the single observed choice
  ``Absolute - Work Part``.
* **Settings** - collapsible group; expanded it shows ``End Face Behavior``
  (``Extend`` default, or ``Morph``), the ``Preview`` check box (on), and
  ``Show Result`` (magnifier).
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.  All remain disabled until a
  valid edge (and required vector/point inputs) is supplied.  ``Apply``
  commits a ``Move Edge (n)`` feature and keeps the dialog open; ``OK``
  closes it after committing; ``Cancel`` closes without committing the
  pending preview.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .move_object import (
    MoveObjectCheck,
    MoveObjectChoice,
    MoveObjectDialog,
    MoveObjectDialogOptions,
    MoveObjectFavoriteDialog,
    MoveObjectFooter,
    MoveObjectMenu,
    MoveObjectRow,
    MoveObjectSelection,
    MoveObjectValue,
    MoveObjectVectorDialog,
)
from .trim import (
    TrimFold,
    TrimMenu,
    TrimOptionsDialog,
    _TrimPart,
    _canonical,
    _first_number,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MOVE_EDGE_TITLE",
    "MOVE_EDGE_MOTIONS",
    "MOVE_EDGE_MOTION_MENU",
    "MOVE_EDGE_MOTION_ROWS",
    "MOVE_EDGE_RULES",
    "MOVE_EDGE_END_FACE_BEHAVIOR",
    "MOVE_EDGE_REFERENCES",
    "MOVE_EDGE_VECTOR_CHOICES",
    "MOVE_EDGE_GEAR_ITEMS",
    "MOVE_EDGE_HUD_OPTIONS",
    "MOVE_EDGE_VALUE_MENU",
    "MOVE_EDGE_FOOTER",
    "MOVE_EDGE_ERRORS",
    "MoveEdgeDialog",
    "MoveEdgeSelection",
    "MoveEdgeHud",
    "MoveEdgeHudOptions",
    "MoveEdgeTransform",
    "MoveEdgeSettings",
    "MoveEdgeFold",
    "MoveEdgePicker",
    "MoveEdgeVectorMenu",
    "MoveEdgeVectorDialog",
    "MoveEdgeValue",
    "MoveEdgeChoice",
    "MoveEdgeCheck",
    "MoveEdgeFooter",
    "MoveEdgeDialogOptions",
    "MoveEdgeFavoriteDialog",
    "MoveEdgeMenu",
]

#: Window title of the docked NX 2606 Move Edge dialog.
MOVE_EDGE_TITLE = "Move Edge"

#: Motion drop-down values in their observed order.
MOVE_EDGE_MOTIONS = (
    "Distance",
    "Distance-Angle",
    "Distance between Points",
    "Radial Distance",
    "Point to Point",
    "Rotate by Three Points",
    "Align Axis to Vector",
    "CSYS to CSYS",
    "Delta XYZ",
)

#: Motion menu entries including the trailing shortcut toggle.
MOVE_EDGE_MOTION_MENU = MOVE_EDGE_MOTIONS + ("Show Shortcuts",)

#: Rows and controls shown by each Motion mode, in top-to-bottom order.
MOVE_EDGE_MOTION_ROWS = {
    "Distance": (
        "Specify Vector", "Distance", "End Face Behavior", "Preview"),
    "Distance-Angle": (
        "Specify Distance Vector", "Specify Pivot Point", "Distance",
        "Angle", "End Face Behavior", "Preview"),
    "Distance between Points": (
        "Specify Origin Point", "Specify Measurement Point", "Specify Vector",
        "Distance", "End Face Behavior", "Preview"),
    "Radial Distance": (
        "Specify Vector", "Specify Axis Point", "Specify Measurement Point",
        "Distance", "End Face Behavior", "Preview"),
    "Point to Point": (
        "Specify From Point", "Specify To Point", "End Face Behavior",
        "Preview"),
    "Rotate by Three Points": (
        "Specify Vector", "Specify Pivot Point", "Specify Start Point",
        "Specify End Point", "End Face Behavior", "Preview"),
    "Align Axis to Vector": (
        "Specify From Vector", "Specify Pivot Point", "Specify To Vector",
        "End Face Behavior", "Preview"),
    "CSYS to CSYS": (
        "Specify From CSYS", "Specify To CSYS", "End Face Behavior",
        "Preview"),
    "Delta XYZ": (
        "Reference", "X", "Y", "Z", "End Face Behavior", "Preview"),
}

#: Edge selection rules in the viewport HUD popup, top to bottom.
MOVE_EDGE_RULES = (
    "Single Edge",
    "Connected Edges",
    "Tangent Edges",
    "Feature Edges",
    "Face Edges",
)

#: End Face Behavior choices on the NX 2606 dialog.
MOVE_EDGE_END_FACE_BEHAVIOR = ("Extend", "Morph")

#: Delta XYZ Reference choices observed on NX 2606 (only one).
MOVE_EDGE_REFERENCES = ("Absolute - Work Part",)

#: Vector constructor chooser, top to bottom.  The last item toggles the
#: shortcut-icon display rather than choosing a vector.
MOVE_EDGE_VECTOR_CHOICES = (
    "Inferred Vector",
    "Two Points",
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
)

#: Vector menu entries including the trailing shortcut toggle.
MOVE_EDGE_VECTOR_MENU = MOVE_EDGE_VECTOR_CHOICES + ("Show Shortcuts",)

#: Vertical offsets (px) of the vector chooser rows from the picker label.
_VECTOR_ROW_OFFSETS = (33, 65, 96, 131, 162, 193, 225, 258, 289, 322, 354,
                       385, 417)

#: Gear menu entries observed on NX 2606.
MOVE_EDGE_GEAR_ITEMS = (
    "Move Edge (Less)",
    "Move Edge (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: HUD Options window labels.
MOVE_EDGE_HUD_OPTIONS = ("Chain Between", "Tangent Angle (Degrees)", "Close")

#: Fixed entries of the numeric value menu (recent values vary by session).
MOVE_EDGE_VALUE_MENU = (
    "Measure...",
    "Formula...",
    "f(x) Function...",
    "Extended Text...",
    "Reference",
    "Make Constant",
)

#: Footer actions in order.
MOVE_EDGE_FOOTER = ("OK", "Apply", "Cancel")

#: Validation text observed when selected edges are not one chain.
MOVE_EDGE_ERRORS = ("The edges must form a single end-connected chain.",)

_CHECK_MARKS = "☑✓√✔☑√✓"

_POINT_ROWS = (
    "Specify Axis Point", "Specify Origin Point", "Specify Measurement Point",
    "Specify From Point", "Specify To Point", "Specify Pivot Point",
    "Specify Start Point", "Specify End Point",
)
_VECTOR_ROWS = (
    "Specify Vector", "Specify Distance Vector", "Specify From Vector",
    "Specify To Vector",
)
_CSYS_ROWS = ("Specify From CSYS", "Specify To CSYS")


def _compact(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def _vector_canonical(text: str) -> str | None:
    """Exact vector-menu item name, preserving the leading minus sign."""
    wanted = re.sub(r"\s+", "", str(text)).replace("−", "-").lower()
    for item in MOVE_EDGE_VECTOR_MENU:
        if re.sub(r"\s+", "", item).replace("−", "-").lower() == wanted:
            return item
    return None


class MoveEdgeMenu(MoveObjectMenu):
    """Motion / Reference popup with icon-tolerant matching."""


class MoveEdgeChoice(MoveObjectChoice):
    """Dropdown of Move Edge (Motion, End Face Behavior, Reference)."""

    def _open_dropdown(self, label: str, *, occurrence: int = 0,
                       contains: bool = False, y_span: int = 320,
                       x_frac: float = 0.40) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains,
                         lines=lines)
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
            raise LookupError("Move Edge menu for %r did not open" % label)
        return MoveEdgeMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> str:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        current = self.mode()
        if current != name:
            self.open_menu().choose(name)
            self.op.wait(1.1)
            self.dialog.refresh()
            # the docked layout repaints asynchronously after a mode switch
            self.op.wait(0.4)
        return name

    set = set_mode


class MoveEdgeValue(MoveObjectValue):
    """Editable numeric field (Distance, Angle, X, Y, Z) with value menu."""

    def value(self) -> float | None:
        value: float | None = None
        for _attempt in range(4):
            value = super().value()
            if value is not None:
                return value
            self.op.wait(0.3)
        return value

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(self.window.rect.x + self.window.rect.width - 66)
            y = line.y + max(4, line.height // 2)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.3)
        # Single-click cell edit: Home / Shift+End / Delete, value, Tab.
        # Ctrl+A would also select every body edge in NX's viewport.
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.08)
        self.op.type_text(str(value))
        self.op.wait(0.2)
        self.op.key("tab")
        self.op.wait(max(settle, 0.8))

    def open_value_menu(self) -> TrimMenu:
        """Open the field's arrow menu (Measure..., Formula..., recent ...)."""
        lines = self.lines()
        line = self.line(lines=lines)
        point = (self.window.rect.x + self.window.rect.width - 22,
                 self._row_y(line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if item.x >= self.window.rect.x + self.window.rect.width - 40
                 and item.x <= self.window.rect.x + self.window.rect.width + 220
                 and self.window.rect.y + 240 <= item.y
                 <= self.window.rect.y + 600
                 and item.text.strip()]
        if not popup:
            raise LookupError("Move Edge value menu did not open")
        return MoveEdgeMenu(self.dialog, line.y, popup, point)


class MoveEdgeCheck(MoveObjectCheck):
    """A Move Edge check box (Preview)."""

    def checked(self) -> bool:
        # Read the box interior only.  The inherited implementation scans far
        # enough right to include the label's first glyph and therefore read
        # an unchecked Preview box as checked on this layout.
        line = self.line()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return "☑" in line.text or "✓" in line.text
        rect = self.window.rect
        hits = 0
        for y in range(line.y + 2, line.y + max(4, line.height - 1)):
            for x in range(rect.x + 14, rect.x + 24):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
                    hits += 1
        return hits >= 2


class MoveEdgeFooter(MoveObjectFooter):
    """Preview, Show Result, OK, Apply, Cancel with NX solver settle time."""

    def ok(self) -> None:
        self._button("OK", settle=4.5)

    def apply(self) -> None:
        self._button("Apply", settle=5.0)


class MoveEdgeFavoriteDialog(MoveObjectFavoriteDialog):
    """The Save Favorite As dialog opened from Move Edge."""


class MoveEdgeVectorMenu:
    """Open vertical vector constructor chooser of a vector picker row."""

    items = MOVE_EDGE_VECTOR_MENU

    def __init__(self, row: "MoveEdgePicker") -> None:
        self.row = row
        self.op = row.op
        self.window = row.window

    def _point(self, name: str) -> tuple[int, int]:
        canonical = _vector_canonical(name)
        if canonical is None:
            raise ValueError("unknown vector chooser item: %r" % name)
        index = MOVE_EDGE_VECTOR_MENU.index(canonical)
        line = self.row.line()
        return (self.window.rect.x + self.window.rect.width - 47,
                int(line.center[1]) + _VECTOR_ROW_OFFSETS[index])

    def choose(self, name: str, *, settle: float = 1.0) -> str:
        """Click one chooser row; ``Show Shortcuts`` keeps the menu open."""
        canonical = _vector_canonical(name)
        if canonical is None:
            raise ValueError("unknown vector chooser item: %r" % name)
        self.op.click(*self._point(canonical))
        self.op.wait(settle)
        if canonical != "Show Shortcuts":
            self.row.dialog.refresh()
        return canonical

    def show_shortcuts(self) -> None:
        """Switch the chooser from icons to the text shortcut list."""
        self.choose("Show Shortcuts")


class MoveEdgeVectorDialog(MoveObjectVectorDialog):
    """The standard secondary ``Vector`` dialog reached from the HUD."""


class MoveEdgePicker(MoveObjectRow):
    """A dynamic ``Specify ...`` picker row or numeric value row."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(self.label)
        source = self.lines() if lines is None else list(lines)
        for item in sorted(source, key=lambda line: (line.y, line.x)):
            text = re.sub(r"^[^A-Za-z]+", "", item.text.strip())
            # NX prefixes inactive/required picker rows with an X or tick;
            # OCR sometimes merges the red X into the label as "X Specify".
            if re.match(r"^X\s+Specify\b", text):
                text = text[1:].strip()
            if _label_key(text) == wanted:
                return item
        raise LookupError("Move Edge row %r not found" % self.label)

    def reverse(self) -> None:
        """Reverse the current vector (flip its direction arrow)."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 102,
                      self._row_y(line))
        self.op.wait(0.7)

    def open_vector_menu(self) -> MoveEdgeVectorMenu:
        """Open the right-arrow vector constructor chooser of this row."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 20,
                      self._row_y(line))
        self.op.wait(0.8)
        return MoveEdgeVectorMenu(self)

    def choose_vector(self, name: str) -> str:
        """Pick a vector constructor from the row's right-arrow menu."""
        menu = self.open_vector_menu()
        return menu.choose(name)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        """Activate this picker row, then pick an object at a viewport point."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(settle)

    def toggle_dialog(self) -> None:
        """The picker row's ``...`` button hides/restores the full dialog."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      self._row_y(line))
        self.op.wait(0.8)

    def open_vector_dialog(self) -> MoveEdgeVectorDialog:
        """Reach the standard secondary Vector dialog from a vector row.

        NX first collapses the Move Edge dialog to its viewport HUD; the HUD
        ``...`` button then opens the Vector window.  If the full dialog is
        already hidden, only the second step is needed.
        """
        if self.dialog.hud.dialog_visible():
            self.toggle_dialog()
            self.op.wait(0.5)
        self.op.click(self.window.rect.x - 70, 232)
        win = self.op.find_window("Vector", exact=True, timeout=8.0)
        return MoveEdgeVectorDialog(self.dialog, win)


class MoveEdgeSelection(MoveObjectSelection):
    """The ``Select Edge (n)`` row, including its viewport picker."""

    def __init__(self, dialog: "MoveEdgeDialog") -> None:
        super().__init__(dialog, "Select Edge", "SelectEdge")
        self.hud = MoveEdgeHud(dialog)

    def rule(self) -> str | None:
        return self.hud.rule()

    def open_rule_menu(self) -> list[str]:
        return self.hud.open_rule_menu()

    def set_rule(self, name: str) -> str:
        return self.hud.set_rule(name)


class MoveEdgeFold(TrimFold):
    """Collapsible Settings group."""

    _CHILD_LABELS = ("End Face Behavior", "Preview", "Show Result")

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        return any(_label_key(item.text) == "endfacebehavior"
                   and header.y < item.y <= header.y + 100
                   and abs(item.x - header.x) < 120 for item in lines)


class MoveEdgeSettings(_TrimPart):
    """Collapsible Settings group: End Face Behavior, Preview, Show Result."""

    def __init__(self, dialog: "MoveEdgeDialog") -> None:
        super().__init__(dialog)
        self._fold = MoveEdgeFold(dialog, "Settings")
        self.end_face_behavior = MoveEdgeChoice(
            dialog, "End Face Behavior", MOVE_EDGE_END_FACE_BEHAVIOR)
        self.preview = MoveEdgeCheck(dialog, "Preview")

    def header(self, *, lines: Sequence["OcrLine"] | None = None):
        return self._fold.header(lines=lines)

    def expanded(self) -> bool:
        return self._fold.expanded()

    def expand(self) -> None:
        self._fold.expand()

    def collapse(self) -> None:
        self._fold.collapse()

    def set_end_face_behavior(self, behavior: str) -> str:
        return self.end_face_behavior.set_mode(behavior)


class MoveEdgeTransform(_TrimPart):
    """The Transform group: Motion, picker rows, numeric values, Reference."""

    def __init__(self, dialog: "MoveEdgeDialog") -> None:
        super().__init__(dialog)
        self.motion = MoveEdgeChoice(
            dialog, "Motion", MOVE_EDGE_MOTIONS, y_span=360, x_frac=0.35)
        self.reference = MoveEdgeChoice(
            dialog, "Reference", MOVE_EDGE_REFERENCES, y_span=110)
        self.distance = MoveEdgeValue(dialog, "Distance")
        self.angle = MoveEdgeValue(dialog, "Angle")
        self.x = MoveEdgeValue(dialog, "X")
        self.y = MoveEdgeValue(dialog, "Y")
        self.z = MoveEdgeValue(dialog, "Z")

    def mode(self) -> str | None:
        raw = self.motion.mode()
        # The combo text for the long "Distance between Points" label can be
        # recognised as the shorter "Distance"; use the active rows to
        # disambiguate before returning the canonical mode.
        if raw == "Distance":
            rows = self.row_labels()
            if "Specify Origin Point" in rows:
                return "Distance between Points"
            if "Specify Pivot Point" in rows:
                return "Distance-Angle"
            if "Specify Axis Point" in rows:
                return "Radial Distance"
        return raw

    def set_mode(self, name: str) -> str:
        return self.motion.set_mode(name)

    set_motion = set_mode

    def row_labels(self) -> list[str]:
        """The active ``Specify ...`` picker rows, top to bottom."""
        labels: list[str] = []
        for line in sorted(self.lines(), key=lambda item: item.y):
            text = line.text.lstrip(_CHECK_MARKS + " ").strip()
            if _label_key(text).startswith("specify") and text not in labels:
                labels.append(text)
        return labels

    def row(self, label: str) -> MoveEdgePicker:
        return MoveEdgePicker(self.dialog, label)

    def picker(self, label: str) -> MoveEdgePicker:
        return MoveEdgePicker(self.dialog, label)

    def vector_row(self, label: str = "Specify Vector") -> MoveEdgePicker:
        return MoveEdgePicker(self.dialog, label)

    def point_row(self, label: str) -> MoveEdgePicker:
        return MoveEdgePicker(self.dialog, label)

    def csys_row(self, label: str) -> MoveEdgePicker:
        return MoveEdgePicker(self.dialog, label)

    def value(self, label: str) -> MoveEdgeValue:
        return MoveEdgeValue(self.dialog, label)

    def values(self) -> dict[str, float | None]:
        result: dict[str, float | None] = {}
        for name, field in (("distance", self.distance), ("angle", self.angle),
                            ("x", self.x), ("y", self.y), ("z", self.z)):
            try:
                result[name] = field.value()
            except LookupError:
                continue
        return result


class MoveEdgeHud(_TrimPart):
    """The viewport edge-rule HUD, its Options window and dialog toggle."""

    def rule_line(self, *, lines: Sequence["OcrLine"] | None = None):
        rect = self.window.rect
        for attempt in range(3 if lines is None else 1):
            full = self.op.ocr(full_screen=True) if lines is None else list(lines)
            for item in full:
                if (_canonical(item.text.strip(), MOVE_EDGE_RULES) is not None
                        and rect.x - 600 <= item.center[0] <= rect.x - 60
                        and rect.y + 190 <= item.center[1] <= rect.y + 280):
                    return item
            if lines is not None:
                break
            self.op.wait(0.35)
        return None

    def rule(self) -> str | None:
        line = self.rule_line()
        if line is None:
            return None
        return _canonical(line.text.strip(), MOVE_EDGE_RULES) or line.text.strip()

    def visible(self) -> bool:
        return self.rule_line() is not None

    def _popup(self, *, close: bool) -> list["OcrLine"]:
        line = self.rule_line()
        if line is None:
            raise LookupError("Move Edge HUD rule dropdown is not visible")
        # The combo's drop-down arrow is at a fixed right inset whether the
        # displayed rule text is short ("Face Edges") or long ("Connected").
        point = (self.window.rect.x - 109, int(line.center[1]))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if _canonical(item.text.strip(), MOVE_EDGE_RULES) is not None
                 and abs(item.center[0] - point[0]) <= 140
                 and point[1] + 6 <= item.center[1] <= point[1] + 150]
        # The current value also appears in the docked dialog itself.
        popup = [item for item in popup if item.center[0] < self.window.rect.x]
        popup.sort(key=lambda item: (item.y, item.x))
        if close:
            self.op.click(self.window.rect.x + 40, self.window.rect.y + 12)
            self.op.wait(0.4)
        return popup

    def open_rule_menu(self) -> list[str]:
        """Open the rule list, return its five entries, then dismiss it."""
        popup = self._popup(close=True)
        if not popup:
            raise LookupError("Move Edge rule dropdown did not open")
        return [item.text.strip() for item in popup]

    def set_rule(self, name: str) -> str:
        canonical = _canonical(str(name), MOVE_EDGE_RULES)
        if canonical is None:
            raise ValueError("unknown Move Edge selection rule: %r" % name)
        popup = self._popup(close=False)
        hit = next((item for item in popup
                    if _canonical(item.text.strip(), MOVE_EDGE_RULES)
                    == canonical), None)
        if hit is None:
            self.op.click(self.window.rect.x + 40, self.window.rect.y + 12)
            raise LookupError("Move Edge rule %r was not offered" % name)
        self.op.click(*hit.center)
        self.op.wait(0.9)
        return canonical

    def dialog_visible(self) -> bool:
        return any(w.process == "ugraf.exe"
                   and w.title.strip() == MOVE_EDGE_TITLE for w in windows())

    def _hide_full_dialog(self) -> None:
        """Use the first active picker row's ``...`` button to show HUD only."""
        rows = self.dialog.transform.row_labels()
        y = self.window.rect.y + 177
        if rows:
            try:
                y = int(self.dialog.transform.row(rows[0]).line().center[1])
            except LookupError:
                pass
        self.op.click(self.window.rect.x + self.window.rect.width - 78, y)
        self.op.wait(1.0)

    def toggle_dialog(self) -> bool:
        """Collapse/restore the command dialog and return its visibility."""
        line = self.rule_line()
        if line is None:
            raise LookupError("Move Edge HUD is not visible")
        if self.dialog_visible():
            self._hide_full_dialog()
        else:
            # NX 2606 offers no direct HUD-only restore button: Escape cancels
            # the collapsed command, then a fresh Move Edge dialog is opened.
            self.op.key("escape")
            self.op.wait(0.9)
            fresh = MoveEdgeDialog.open(self.op)
            self.dialog.window = fresh.window
            self.window = fresh.window
        if self.dialog_visible():
            self.dialog.refresh()
        return self.dialog_visible()

    def options(self) -> "MoveEdgeHudOptions":
        """Open the rule-specific HUD Options window (while dialog visible)."""
        line = self.rule_line()
        if line is None:
            raise LookupError("Move Edge HUD is not visible")
        if not self.dialog_visible():
            raise RuntimeError(
                "Move Edge is HUD-only; restore the full dialog first")
        # The HUD's second (ellipsis) button opens Options on NX 2606.
        self.op.click(self.window.rect.x - 70, int(line.center[1]))
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return MoveEdgeHudOptions(self, win)


class MoveEdgeHudOptions(TrimOptionsDialog):
    """HUD Options: Chain Between, Tangent Angle (Degrees), Close."""

    TITLE = "Options"

    def lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        wanted = _label_key("Tangent Angle (Degrees)")
        for _attempt in range(4):
            lines = self.op.ocr(window=self.window)
            if any(_label_key(item.text) == wanted for item in lines):
                return lines
            self.op.wait(0.4)
        return lines

    def close(self) -> None:
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "close"), None)
        self.window.focus()
        if line is not None:
            self.op.click(*line.center)
            self.op.wait(0.8)
        if any(w.process == "ugraf.exe" and w.title.strip() == "Options"
               for w in windows()):
            self.op.click(self.window.rect.x + self.window.rect.width - 18,
                          self.window.rect.y + 12)
            self.op.wait(0.6)


class MoveEdgeDialogOptions(MoveObjectDialogOptions):
    """Move Edge title-bar gear menu, favorites, Reset, Help, Close."""

    def open_menu(self) -> MoveEdgeMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = self._gear_point()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        known = {_compact(name) for name in MOVE_EDGE_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite", "savefavoriteas",
                      "collapsedialog", "reset", "help", "help(f1)"})
        popup: list["OcrLine"] = []
        seen: set[str] = set()
        for item in sorted(full, key=lambda line: (line.y, line.x)):
            if not (window.rect.x - 40 <= item.x
                    <= window.rect.x + window.rect.width):
                continue
            if not (window.rect.y + 15 <= item.y <= window.rect.y + 330):
                continue
            text = _compact(item.text)
            # OCR of the two style rows drops the 'd' in Edge occasionally.
            if text in {"moveedgeless", "moveedgemore"}:
                text = text.replace("moveedgeless", "moveedgeless")
            canonical = next((name for name in MOVE_EDGE_GEAR_ITEMS
                              if _compact(name) == text), None)
            if canonical is None or canonical in seen:
                continue
            seen.add(canonical)
            popup.append(item)
        if not popup:
            raise LookupError("Move Edge Dialog Options menu did not open")
        return MoveEdgeMenu(self.dialog, window.rect.y, popup, point)

    def set_style(self, style: str) -> None:
        wanted = "Move Edge (%s)" % style.strip().title()
        if wanted not in ("Move Edge (Less)", "Move Edge (More)"):
            raise ValueError("unknown Move Edge dialog style: %r" % style)
        self.open_menu().choose(wanted)
        self.op.wait(0.8)

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.7)
        self.dialog.refresh()

    collapse_dialog = collapse

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def expand(self) -> None:
        if not self.collapsed():
            return
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    expand_dialog = expand

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.2)

    def save_favorite(self):
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window("Save Favorite As", exact=True,
                                      timeout=1.0)
        except LookupError:
            return None
        return MoveEdgeFavoriteDialog(self.dialog, win)

    def save_favorite_as(self):
        self.open_menu().choose("Save Favorite As...")
        win = self.op.find_window("Save Favorite As", exact=True, timeout=3.0)
        return MoveEdgeFavoriteDialog(self.dialog, win)

    def close(self) -> None:
        self._rebind()
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + rect.width - 19, rect.y + 12)
        self.op.wait(0.8)


class MoveEdgeDialog(MoveObjectDialog):
    """The whole NX 2606 Move Edge dialog and its group objects."""

    TITLE = MOVE_EDGE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.edge = MoveEdgeSelection(self)
        self.transform = MoveEdgeTransform(self)
        self.settings = MoveEdgeSettings(self)
        self.preview = self.settings.preview
        self.footer = MoveEdgeFooter(self)
        self.hud = self.edge.hud
        self.dialog_options = MoveEdgeDialogOptions(self)
        self.options = self.dialog_options

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "MoveEdgeDialog":
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.wait(0.3)
            # A previous Move Edge instance may still be active with only its
            # HUD shown (the picker/HUD "..." button hides the full dialog).
            full = op.ocr(full_screen=True)
            hud_rule = next((item for item in full
                             if _canonical(item.text.strip(), MOVE_EDGE_RULES)
                             is not None
                             and 900 <= item.center[0] <= 1200
                             and 190 <= item.center[1] <= 280), None)
            other_dialog = [w for w in windows()
                            if w.process == "ugraf.exe"
                            and w.title.strip() not in ("Designcenter Modeling",
                                                        "Designcenter", "")]
            if hud_rule is not None and not other_dialog:
                # HUD-only has no direct restore button in this layout:
                # Escape cancels the collapsed command so it can be reopened.
                op.key("escape")
                op.wait(0.9)
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.wait(0.3)
            results = op.search("Move Edge", settle=1.4, timeout=8.0)
            hit = next((item for item in results
                        if _compact(item.name) == "moveedge"), None)
            if hit is None:
                op.key("escape")
                raise RuntimeError(
                    "Move Edge was not found in NX command search; rows: %r"
                    % [item.name for item in results])
            op.click(int(hit.center[0]), int(hit.center[1]))
            deadline = _now() + max(timeout, 20.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Move Edge dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    # --------------------------------------------------------------- helpers
    def select_edge(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.edge.select_at(x, y, settle=settle)

    def rules(self) -> list[str]:
        return self.hud.open_rule_menu()

    def set_rule(self, name: str) -> str:
        return self.hud.set_rule(name)

    def motion(self) -> str | None:
        return self.transform.mode()

    def set_motion(self, name: str) -> str:
        return self.transform.set_mode(name)

    def set_distance(self, value: float | int | str) -> None:
        self.transform.distance.set(value)

    def set_angle(self, value: float | int | str) -> None:
        self.transform.angle.set(value)

    def set_delta(self, x: float | int | str, y: float | int | str,
                  z: float | int | str) -> None:
        self.transform.x.set(x)
        self.transform.y.set(y)
        self.transform.z.set(z)

    def set_end_face_behavior(self, behavior: str) -> str:
        return self.settings.set_end_face_behavior(behavior)

    def rows(self) -> list[str]:
        return self.transform.row_labels()

    def row(self, label: str) -> MoveEdgePicker:
        return self.transform.row(label)

    def values(self) -> dict[str, float | None]:
        return self.transform.values()

    def alert_text(self) -> str | None:
        """Return the modal validation message in the dialog window, if any."""
        try:
            lines = self.op.ocr(window=self.window)
        except LookupError:
            return None
        text = " ".join(item.text.strip() for item in lines)
        for message in MOVE_EDGE_ERRORS:
            if message.lower() in text.lower():
                return message
        return None

    def dismiss_alert(self) -> bool:
        """Click the OK button of a validation alert when one is present."""
        if self.alert_text() is None:
            return False
        for item in self.op.ocr(window=self.window):
            if _label_key(item.text) == "ok":
                self.op.click(*item.center)
                self.op.wait(0.7)
                return True
        return False
