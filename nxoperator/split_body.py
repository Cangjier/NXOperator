"""Objects for the NX 2606 **Split Body** dialog.

``Split Body`` is reached from **Home → Base → More → Trim → Split Body** or
from the Ctrl+Space command search result ``Split Body``.  The command splits
a target body by a tool that is either a face/plane, a newly constructed
plane, an extruded curve section or a revolved curve section.

The returned :class:`SplitBodyDialog` wraps the real UI controls as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    sb = op.open_split_body()
    sb.target.select_at(860, 800)            # Select Body (n)
    sb.tool_option.set("Face or Plane")      # Face or Plane / New Plane / Extrude / Revolve
    sb.tool.select_at(800, 640)              # Select Face or Plane (n)
    sb.controls.hud.set_face_rule("Single Face")
    sb.settings.keep_imprinted_edges.set_checked(True)
    sb.footer.apply()                        # Apply keeps the dialog and clears the picks
    sb.footer.ok()                           # OK creates the split and closes
    sb.footer.cancel()

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Target** - ``Select Body (n)`` row and its viewport HUD (body rule
  ``Single Body`` / ``Feature Bodies`` / ``Bodies in Group`` / tangent /
  adjacent / connected / sheet rules, ``...`` Options with Chain Between and
  Tangent Angle, and the shortcut menu).
* **Tool** - ``Tool Option`` dropdown with ``Face or Plane``, ``New Plane``,
  ``Extrude`` and ``Revolve``; the Face or Plane ``Select Face or Plane (n)``
  row (face rules Single Face ... Tangent Region Faces) and the ``New Plane``
  ``Specify Plane`` row with its quick-plane palette and the secondary
  **Plane** dialog (all fifteen plane types, Offset, Reverse Direction).
* **Section** - the Extrude/Revolve ``Select Curve (n)`` row, the sketch
  section icon, the curve-rule icon and the viewport HUD: curve rules (Single
  Curve ... Infer Curves), the three quick toggles Stop at Intersection /
  Follow Fillet / Chain within Feature and the ``...`` Options (Chain Between,
  Tangent Angle).
* **Direction / Axis** - the Extrude ``Specify Vector`` row and the Revolve
  ``Specify Vector`` / ``Specify Point`` rows, each with its method palette
  and the separate **Vector** / **Point** dialogs.
* **Settings** - ``Tolerance``, ``Keep Imprinted Edges`` and ``Show Result``;
  the gear menu's ``Split Body (Less)`` / ``(More)`` hides or expands the
  Settings group.
* **Title bar / footer** - gear menu (Split Body (Less) / (More), Hide/Show
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset, Help), the Reset / Help / Close icons, and OK / Apply / Cancel.

The dialog is 322 px wide, docked at the top-right of the viewport.  The
command reports a modal ``Split Body`` message box (``Tool body completely
outside target body.``) when the tool does not cut the target.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .revolve import RevolvePointDialog, RevolveVectorDialog
from .trim import (
    TRIM_FACE_FILTERS,
    TRIM_SELECTION_FILTERS,
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimOptionsDialog,
    TrimPlaneDialog,
    TrimPlaneRow,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _label_key,
    _menu_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "SPLIT_BODY_TITLE",
    "SPLIT_BODY_TOOL_OPTIONS",
    "SPLIT_BODY_BODY_RULES",
    "SPLIT_BODY_FACE_RULES",
    "SPLIT_BODY_CURVE_RULES",
    "SPLIT_BODY_CURVE_TOGGLES",
    "SPLIT_BODY_GEAR_ITEMS",
    "SPLIT_BODY_VECTOR_METHODS",
    "SPLIT_BODY_POINT_METHODS",
    "SplitBodyDialog",
    "SplitBodyDialogOptions",
    "SplitBodyGroup",
    "SplitBodyFold",
    "SplitBodySelection",
    "SplitBodyHud",
    "SplitBodyCurveHud",
    "SplitBodyCurveRow",
    "SplitBodySection",
    "SplitBodyVectorRow",
    "SplitBodyPointRow",
    "SplitBodySpecifyPlane",
    "SplitBodySettings",
    "SplitBodyCheck",
    "SplitBodySubmit",
]

SPLIT_BODY_TITLE = "Split Body"

#: The Tool Option dropdown, in NX 2606 order.
SPLIT_BODY_TOOL_OPTIONS = ("Face or Plane", "New Plane", "Extrude", "Revolve")

#: The body rule dropdown of the Target HUD.
SPLIT_BODY_BODY_RULES = TRIM_SELECTION_FILTERS

#: The face rule dropdown of the Face or Plane tool HUD.
SPLIT_BODY_FACE_RULES = TRIM_FACE_FILTERS

#: The curve rule dropdown of the Extrude/Revolve Section HUD.
SPLIT_BODY_CURVE_RULES = (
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

#: The three quick toggles of the curve HUD, left to right.
SPLIT_BODY_CURVE_TOGGLES = (
    "Stop at Intersection",
    "Follow Fillet",
    "Chain within Feature",
)

#: The title-bar gear menu items.
SPLIT_BODY_GEAR_ITEMS = (
    "Split Body (Less)",
    "Split Body (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Offsets (px below the row centre) of the Vector method palette items.
SPLIT_BODY_VECTOR_METHODS = {
    "inferred": 39,
    "two_points": 68,
    "curve_axis": 99,
    "on_curve": 135,
    "face_normal": 165,
    "xc": 195,
    "yc": 228,
    "zc": 261,
    "-xc": 291,
    "-yc": 324,
    "-zc": 357,
    "view_direction": 387,
    "shortcuts": 417,
}

#: Offsets (px below the row centre) of the Point method palette items.
SPLIT_BODY_POINT_METHODS = {
    "inferred": 34,
    "cursor_location": 64,
    "existing": 94,
    "end": 124,
    "control": 164,
    "intersection": 194,
    "arc_center": 224,
    "quadrant": 254,
    "on_curve": 284,
    "on_face": 324,
    "pole": 354,
    "spline_defining": 384,
    "shortcuts": 414,
}

#: The curve rule icon offsets (px from the dialog's right edge).
_SKETCH_ICON = -69
_CURVE_RULE_ICON = -39
#: The row's method palette arrow offset from the dialog's right edge.
_METHOD_ARROW = -33
#: The dialog's row "..." (method dialog) icon offsets from the right edge.
_VECTOR_DIALOG_ICON = -86
_POINT_DIALOG_ICON = -84
_PLANE_DIALOG_ICON = -82


def _same(text: str, name: str) -> bool:
    return _label_key(text) == _label_key(name)


def _main_window(op: "NXOperator", *, timeout: float = 0.0) -> Window | None:
    """Return the Split Body command dialog, not its message box.

    Both the docked command dialog and the modal error box are titled
    ``Split Body``.  The docked dialog is exactly 322 px wide and sits at the
    right edge of the viewport; the error box is wider and centred.
    """
    deadline = _now() + max(0.0, timeout)
    while True:
        candidates = [w for w in windows()
                      if w.process == "ugraf.exe"
                      and w.title.strip() == SPLIT_BODY_TITLE]
        mains = [w for w in candidates if w.rect.width == 322]
        if not mains:
            mains = [w for w in candidates if w.rect.x > 1200]
        if mains or _now() >= deadline:
            return mains[0] if mains else None
        time.sleep(0.15)


def _error_window(op: "NXOperator") -> Window | None:
    """Return the modal ``Split Body`` error box when one is showing."""
    for w in windows():
        if (w.process == "ugraf.exe" and w.title.strip() == SPLIT_BODY_TITLE
                and w.rect.width != 322):
            return w
    return None


class SplitBodyFold(TrimFold):
    """A collapsible group of the Split Body dialog."""

    def __init__(self, dialog: "SplitBodyDialog", label: str,
                 children: Sequence[str], occurrence: int = 0) -> None:
        super().__init__(dialog, label, occurrence)
        self._CHILD_LABELS = tuple(children)

    def exists(self) -> bool:
        try:
            self.header()
            return True
        except LookupError:
            return False

    def expanded(self) -> bool:
        """A child row is visible below the header.

        Row labels carry a count (``Select Body (0)``, ``Select Curve (0)``),
        so the comparison is a prefix match rather than an exact label match.
        """
        lines = self.lines()
        header = self.header(lines=lines)
        for item in lines:
            if not (item.y > header.y and item.y <= header.y + 130
                    and abs(item.x - header.x) < 120):
                continue
            key = _label_key(item.text)
            if any(key.startswith(_label_key(name))
                   for name in self._CHILD_LABELS):
                return True
        return False


class SplitBodyGroup(_TrimPart):
    """A group header (Target / Tool / Section / Direction / Axis / Settings)."""

    def __init__(self, dialog: "SplitBodyDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog)
        self.label = label
        self.fold = SplitBodyFold(dialog, label, children)

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.fold.header(lines=lines)

    def exists(self) -> bool:
        return self.fold.exists()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def toggle(self) -> None:
        self.fold.toggle()

    def click(self) -> None:
        self.fold.click()


class SplitBodySelection(TrimSelection):
    """A ``Select ... (n)`` row that expands its group first."""

    def __init__(self, dialog: "SplitBodyDialog", label: str,
                 prefix: str | None = None, *,
                 fold: SplitBodyFold | None = None) -> None:
        super().__init__(dialog, label, prefix)
        self.fold = fold

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if self.fold is not None and not self.fold.expanded():
            self.fold.expand()
        return super().row(lines=lines)


class SplitBodyCheck(TrimCheck):
    """Checkbox whose state is read from the box interior.

    An empty, focused check box is filled blue and the generic
    :class:`TrimCheck` pixel fallback would read that focus highlight as a
    check mark.  The Split Body check boxes all share one left alignment, so
    the box can be addressed directly.
    """

    def _box_center(self, line: "OcrLine") -> tuple[int, int]:
        return (self.window.rect.x + 22,
                line.y + max(4, line.height // 2))

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        return self._box_center(line)

    def toggle(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*self._checkbox_point(line))
        self.op.wait(0.45)

    def checked(self) -> bool:
        line = self.line()
        cx, cy = self._box_center(line)
        total = 0
        blue = 0
        for y in range(cy - 4, cy + 5):
            for x in range(cx - 5, cx + 6):
                try:
                    r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                total += 1
                if (b > r + 25 and b > 120) or (g > 80 and b > 90 and r < 120):
                    blue += 1
        if blue == 0 or total == 0:
            return False
        if blue > total * 0.65:
            return False
        return True


class SplitBodyHud:
    """The viewport selection HUD of the Target and Face or Plane rows."""

    BODY_KEYS = {_label_key(value) for value in SPLIT_BODY_BODY_RULES}
    FACE_KEYS = {_label_key(value) for value in SPLIT_BODY_FACE_RULES}

    def __init__(self, dialog: "SplitBodyDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    # ------------------------------------------------------------ read rows
    def _lines(self) -> list["OcrLine"]:
        return self.op.ocr(full_screen=True)

    def _first(self, keys: set[str], *, wait: float = 0.0) -> "OcrLine | None":
        deadline = _now() + max(0.0, wait)
        while True:
            matches = [item for item in self._lines()
                       if _label_key(item.text) in keys
                       and 190 <= item.y <= 270
                       and 350 <= item.x <= 1450]
            if matches:
                matches.sort(key=lambda item: (item.y, item.x))
                return matches[0]
            if _now() >= deadline:
                return None
            self.op.wait(0.25)

    def body_line(self, *, wait: float = 0.0) -> "OcrLine | None":
        return self._first(self.BODY_KEYS, wait=wait)

    def face_line(self, *, wait: float = 0.0) -> "OcrLine | None":
        return self._first(self.FACE_KEYS, wait=wait)

    def visible(self) -> bool:
        return self.body_line() is not None or self.face_line() is not None

    def current_body_rule(self) -> str | None:
        line = self.body_line()
        if line is None:
            return None
        return _canonical(line.text, SPLIT_BODY_BODY_RULES) or line.text.strip()

    def current_face_rule(self) -> str | None:
        line = self.face_line()
        if line is None:
            return None
        return _canonical(line.text, SPLIT_BODY_FACE_RULES) or line.text.strip()

    # ----------------------------------------------------------- popup menus
    def _menu_from(self, line: "OcrLine", values: Sequence[str],
                   x_offset: int = 0) -> TrimMenu:
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        keys = {_label_key(value) for value in values}
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 40 + x_offset <= item.x <= line.x + 300 + x_offset
                 and line.y + 8 <= item.y <= line.y + 260
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Split Body HUD menu did not open")
        return TrimMenu(self.dialog, line.y, popup, line.center)

    def open_body_menu(self) -> TrimMenu:
        """Open the Target body-rule dropdown menu."""
        line = self.body_line(wait=2.5)
        if line is None:
            raise LookupError("Split Body Target HUD is not visible")
        if self.face_line() is not None:
            raise LookupError("the HUD body rule is disabled while a tool is selected")
        self.op.click(*line.center)
        return self._menu_from(line, SPLIT_BODY_BODY_RULES)

    def set_body_rule(self, name: str) -> None:
        canonical = _canonical(name, SPLIT_BODY_BODY_RULES)
        if canonical is None:
            raise ValueError("unknown body rule: %r" % name)
        self.open_body_menu().choose(canonical)
        self.op.wait(0.6)

    def open_face_menu(self) -> TrimMenu:
        """Open the Face or Plane tool face-rule dropdown menu."""
        line = self.face_line(wait=2.5)
        if line is None:
            raise LookupError("Split Body Face or Plane HUD is not visible")
        self.op.click(*line.center)
        return self._menu_from(line, SPLIT_BODY_FACE_RULES)

    def set_face_rule(self, name: str) -> None:
        canonical = _canonical(name, SPLIT_BODY_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown face rule: %r" % name)
        self.open_face_menu().choose(canonical)
        self.op.wait(0.6)

    def _arrow_point(self) -> tuple[int, int]:
        face = self.face_line()
        body = self.body_line()
        if face is not None:
            return (face.x + 418, face.y + max(4, face.height // 2))
        if body is not None:
            return (body.x + 190, body.y + max(4, body.height // 2))
        raise LookupError("Split Body selection HUD is not visible")

    def options_point(self) -> tuple[int, int]:
        face = self.face_line()
        body = self.body_line()
        if face is not None:
            return (face.x + 394, face.y + max(4, face.height // 2))
        if body is not None:
            return (body.x + 170, body.y + max(4, body.height // 2))
        raise LookupError("Split Body selection HUD is not visible")

    def open_options(self) -> TrimOptionsDialog:
        """Open the HUD ``...`` Options window."""
        self.op.click(*self.options_point())
        self.op.wait(1.0)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return TrimOptionsDialog(self, win)

    def open_shortcut_menu(self) -> TrimMenu:
        """Open the HUD arrow menu (shortcuts / HUD controls)."""
        point = self._arrow_point()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        face = self.face_line()
        body = self.body_line()
        line = face if face is not None else body
        left = (line.x - 60) if line is not None else 600
        popup = [item for item in full
                 if left <= item.x <= left + 520
                 and line.y <= item.y <= line.y + 340
                 and item.text.strip()]
        if not popup:
            raise LookupError("Split Body HUD shortcut menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class SplitBodyCurveHud:
    """The viewport HUD of the Extrude/Revolve ``Select Curve`` row."""

    def __init__(self, dialog: "SplitBodyDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rule_line(self, *, wait: float = 0.0) -> "OcrLine":
        keys = {_label_key(value) for value in SPLIT_BODY_CURVE_RULES}
        deadline = _now() + max(0.0, wait)
        while True:
            matches = [item for item in self.op.ocr(full_screen=True)
                       if _label_key(item.text) in keys
                       and 190 <= item.y <= 270
                       and 600 <= item.x <= 1100]
            if matches:
                matches.sort(key=lambda item: (item.y, item.x))
                return matches[0]
            if _now() >= deadline:
                raise LookupError("Split Body curve HUD is not visible")
            self.op.wait(0.25)

    def visible(self) -> bool:
        try:
            self.rule_line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        line = self.rule_line(wait=0.8)
        return _canonical(line.text, SPLIT_BODY_CURVE_RULES) or line.text.strip()

    def open_rule_menu(self) -> TrimMenu:
        line = self.rule_line(wait=2.5)
        point = line.center
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        keys = {_label_key(value) for value in SPLIT_BODY_CURVE_RULES}
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 230
                 and line.y + 10 <= item.y <= line.y + 230
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Split Body curve rule menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_rule(self, name: str) -> None:
        canonical = _canonical(name, SPLIT_BODY_CURVE_RULES)
        if canonical is None:
            raise ValueError("unknown curve rule: %r" % name)
        self.open_rule_menu().choose(canonical)
        self.op.wait(0.6)

    set = set_rule

    def body_rule(self) -> str | None:
        keys = {_label_key(value) for value in SPLIT_BODY_BODY_RULES}
        for item in self.op.ocr(full_screen=True):
            if _label_key(item.text) in keys and 190 <= item.y <= 270 \
                    and 820 <= item.x <= 1050:
                return item.text.strip()
        return None

    def _toggle_point(self, name: str) -> tuple[int, int]:
        line = self.rule_line()
        index = SPLIT_BODY_CURVE_TOGGLES.index(name)
        return (line.x + 340 + 30 * index,
                line.y + max(4, line.height // 2))

    def toggle(self, name: str) -> None:
        """Click one of Stop at Intersection / Follow Fillet / Chain within Feature."""
        if name not in SPLIT_BODY_CURVE_TOGGLES:
            raise ValueError("unknown curve HUD toggle: %r" % name)
        self.op.click(*self._toggle_point(name))
        self.op.wait(0.6)

    def toggle_stop_at_intersection(self) -> None:
        self.toggle("Stop at Intersection")

    def toggle_follow_fillet(self) -> None:
        self.toggle("Follow Fillet")

    def toggle_chain_within_feature(self) -> None:
        self.toggle("Chain within Feature")

    def options_point(self) -> tuple[int, int]:
        line = self.rule_line()
        return (line.x + 440, line.y + max(4, line.height // 2))

    def shortcut_point(self) -> tuple[int, int]:
        line = self.rule_line()
        return (line.x + 464, line.y + max(4, line.height // 2))

    def open_options(self) -> TrimOptionsDialog:
        self.op.click(*self.options_point())
        self.op.wait(1.0)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return TrimOptionsDialog(self, win)

    def open_shortcut_menu(self) -> TrimMenu:
        point = self.shortcut_point()
        line = self.rule_line()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 60 <= item.x <= line.x + 520
                 and line.y <= item.y <= line.y + 340
                 and item.text.strip()]
        if not popup:
            raise LookupError("Split Body curve HUD shortcut menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class SplitBodyCurveRow(_TrimPart):
    """A live ``Select Curve (n)`` row (Extrude / Revolve Section)."""

    def __init__(self, dialog: "SplitBodyDialog", *,
                 fold: SplitBodyFold | None = None) -> None:
        super().__init__(dialog)
        self.fold = fold or SplitBodyFold(
            dialog, "Section", ("Select Curve",))
        self.hud = SplitBodyCurveHud(dialog)

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if not self.fold.expanded():
            self.fold.expand()
        return self.find("Select Curve", contains=True, lines=lines)

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectCurve"))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 40,
                          self._row_y(line))
        self.op.wait(0.6)

    # ------------------------------------------------------------ row icons
    def sketch(self):
        """Click the **Sketch Section** (pencil) icon to create/edit the section sketch.

        Returns the sketch window when NX enters the Sketch task, otherwise
        ``None`` (the icon may instead start a face selection).
        """
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width + _SKETCH_ICON,
                      self._row_y(line))
        deadline = _now() + 10.0
        while _now() < deadline:
            sketch = next((w for w in windows()
                           if "Designcenter Sketch" in w.title), None)
            if sketch is not None:
                sketch.focus()
                self.op.wait(1.5)
                return sketch
            self.op.wait(0.3)
        return None

    def curve_rule(self) -> None:
        """Click the **Curve Rule** icon (highlights / shows the curve rule HUD)."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width + _CURVE_RULE_ICON,
                      self._row_y(line))
        self.op.wait(0.8)


class SplitBodyVectorRow(_TrimPart):
    """A ``Specify Vector`` row with its dialog icon and method palette."""

    def __init__(self, dialog: "SplitBodyDialog", label: str = "Specify Vector",
                 *, fold: SplitBodyFold | None = None,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.fold = fold
        self.occurrence = occurrence

    def line(self) -> "OcrLine":
        if self.fold is not None and not self.fold.expanded():
            self.fold.expand()
        return self.find(self.label, index=self.occurrence, contains=True)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        """Click the row label to pick the vector interactively in the viewport."""
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def _icon_point(self, offset: int) -> tuple[int, int]:
        line = self.line()
        return (self.window.rect.x + self.window.rect.width + offset,
                self._row_y(line))

    def vector_dialog(self) -> RevolveVectorDialog:
        """Open the **Vector** dialog (the ``...`` icon)."""
        self.window.focus()
        self.op.click(*self._icon_point(_VECTOR_DIALOG_ICON))
        deadline = _now() + 8.0
        while _now() < deadline:
            vector = next((w for w in windows()
                           if w.process == "ugraf.exe"
                           and w.title.strip() == "Vector"), None)
            if vector is not None:
                return RevolveVectorDialog(self.dialog, vector)
            time.sleep(0.2)
        raise RuntimeError("Split Body Vector dialog did not appear")

    def open_method_menu(self) -> None:
        """Open the icon-only vector-method palette (the dropdown arrow)."""
        self.window.focus()
        self.op.click(*self._icon_point(_METHOD_ARROW))
        self.op.wait(0.9)

    def choose_method(self, method: str) -> None:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in SPLIT_BODY_VECTOR_METHODS:
            raise ValueError("unknown vector method: %r" % method)
        line = self.line()
        arrow_x = self.window.rect.x + self.window.rect.width + _METHOD_ARROW
        anchor_y = self._row_y(line)
        self.open_method_menu()
        self.pick_method(method)

    def pick_method(self, method: str) -> None:
        """Click a palette entry after :meth:`open_method_menu` is already open."""
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in SPLIT_BODY_VECTOR_METHODS:
            raise ValueError("unknown vector method: %r" % method)
        line = self.line()
        arrow_x = self.window.rect.x + self.window.rect.width + _METHOD_ARROW
        anchor_y = self._row_y(line)
        self.op.click(arrow_x - 20, anchor_y + SPLIT_BODY_VECTOR_METHODS[key])
        self.op.wait(0.6)

    def choose_axis(self, axis: str) -> None:
        key = axis.strip().lower()
        if key not in ("xc", "yc", "zc", "-xc", "-yc", "-zc"):
            raise ValueError("unknown axis: %r" % axis)
        self.choose_method(key)


class SplitBodyPointRow(_TrimPart):
    """A ``Specify Point`` row with its dialog icon and method palette."""

    def __init__(self, dialog: "SplitBodyDialog", label: str = "Specify Point",
                 *, fold: SplitBodyFold | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.fold = fold

    def line(self) -> "OcrLine":
        if self.fold is not None and not self.fold.expanded():
            self.fold.expand()
        return self.find(self.label, contains=True)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def _icon_point(self, offset: int) -> tuple[int, int]:
        line = self.line()
        return (self.window.rect.x + self.window.rect.width + offset,
                self._row_y(line))

    def point_dialog(self) -> RevolvePointDialog:
        """Open the **Point** dialog (the ``...`` icon)."""
        self.window.focus()
        self.op.click(*self._icon_point(_POINT_DIALOG_ICON))
        deadline = _now() + 8.0
        while _now() < deadline:
            point = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == "Point"), None)
            if point is not None:
                return RevolvePointDialog(self.dialog, point)
            time.sleep(0.2)
        raise RuntimeError("Split Body Point dialog did not appear")

    def set_point(self, x: float, y: float, z: float) -> None:
        """Set the point through the Point dialog and confirm it."""
        point = self.point_dialog()
        point.set(x, y, z)

    def open_method_menu(self) -> None:
        self.window.focus()
        self.op.click(*self._icon_point(_METHOD_ARROW))
        self.op.wait(0.9)

    def choose_method(self, method: str) -> None:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in SPLIT_BODY_POINT_METHODS:
            raise ValueError("unknown point method: %r" % method)
        line = self.line()
        arrow_x = self.window.rect.x + self.window.rect.width + _METHOD_ARROW
        anchor_y = self._row_y(line)
        self.open_method_menu()
        self.pick_method(method)

    def pick_method(self, method: str) -> None:
        """Click a palette entry after :meth:`open_method_menu` is already open."""
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in SPLIT_BODY_POINT_METHODS:
            raise ValueError("unknown point method: %r" % method)
        line = self.line()
        arrow_x = self.window.rect.x + self.window.rect.width + _METHOD_ARROW
        anchor_y = self._row_y(line)
        self.op.click(arrow_x - 20, anchor_y + SPLIT_BODY_POINT_METHODS[key])
        self.op.wait(0.6)


class SplitBodySpecifyPlane(TrimPlaneRow):
    """The ``Specify Plane`` row (New Plane mode) that expands its group."""

    def __init__(self, dialog: "SplitBodyDialog", *,
                 fold: SplitBodyFold | None = None) -> None:
        super().__init__(dialog)
        self.fold = fold

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if self.fold is not None and not self.fold.expanded():
            self.fold.expand()
        return super().row(lines=lines)


class SplitBodySection(_TrimPart):
    """The Collapsible Section group of the Extrude/Revolve tool modes."""

    def __init__(self, dialog: "SplitBodyDialog") -> None:
        super().__init__(dialog)
        self.group = SplitBodyGroup(dialog, "Section", ("Select Curve",))
        self.select = SplitBodyCurveRow(dialog, fold=self.group.fold)

    def expanded(self) -> bool:
        return self.group.expanded()

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()


class SplitBodySettings(_TrimPart):
    """The Settings group: Tolerance, Keep Imprinted Edges and Show Result."""

    def __init__(self, dialog: "SplitBodyDialog") -> None:
        super().__init__(dialog)
        self.group = SplitBodyGroup(
            dialog, "Settings", ("Tolerance", "Keep Imprinted Edges"))
        self.tolerance = TrimValue(dialog, "Tolerance")
        self.keep_imprinted_edges = SplitBodyCheck(dialog, "Keep Imprinted Edges")

    def exists(self) -> bool:
        return self.group.exists()

    def expanded(self) -> bool:
        return self.group.expanded()

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.tolerance.set(value)

    def show_result(self) -> None:
        """Click the Show Result control (right of the Settings group)."""
        line = self.find("Show Result", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def values(self) -> dict[str, float | None]:
        self.expand()
        return {"tolerance": self.tolerance.value()}


class SplitBodySubmit:
    """The modal ``Split Body`` message box (``Tool body completely outside target body.``)."""

    TITLE = "Split Body"

    def __init__(self, dialog: "SplitBodyDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def text(self) -> str:
        return " ".join(line.text for line in self.op.ocr(window=self.window))

    def ok(self) -> None:
        line = self.op.find_ocr_line("OK", exact=True, window=self.window,
                                     timeout=2.0)
        self.op.click(*line.center)
        self.op.wait(0.8)
        self.dialog.refresh()


class SplitBodyDialog:
    """The whole NX Split Body dialog and its group objects."""

    TITLE = SPLIT_BODY_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else _main_window(op)
        if self.window is None:
            raise RuntimeError("Split Body dialog was not found")
        # groups first: the rows use their folds to expand before lookup
        self.target_group = SplitBodyGroup(self, "Target", ("Select Body",))
        self.target = SplitBodySelection(self, "Select Body", "SelectBody",
                                         fold=self.target_group.fold)
        self.tool_group = SplitBodyGroup(self, "Tool", ("Tool Option",))
        self.tool_option = TrimChoice(self, "Tool Option",
                                      SPLIT_BODY_TOOL_OPTIONS, y_span=260)
        self.tool = SplitBodySelection(
            self, "Select Face or Plane", "SelectFaceorPlane",
            fold=self.tool_group.fold)
        self.specify_plane = SplitBodySpecifyPlane(
            self, fold=self.tool_group.fold)
        self.section = SplitBodySection(self)
        self.direction_group = SplitBodyGroup(
            self, "Direction", ("Specify Vector",))
        self.direction = SplitBodyVectorRow(
            self, "Specify Vector", fold=self.direction_group.fold)
        self.axis_group = SplitBodyGroup(
            self, "Axis", ("Specify Vector", "Specify Point"))
        self.axis_vector = SplitBodyVectorRow(
            self, "Specify Vector", fold=self.axis_group.fold)
        self.axis_point = SplitBodyPointRow(
            self, "Specify Point", fold=self.axis_group.fold)
        self.settings = SplitBodySettings(self)
        self.hud = SplitBodyHud(self)
        self.footer = TrimFooter(self)
        self.dialog_options = SplitBodyDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "SplitBodyDialog":
        """Return the open Split Body dialog, opening it with Ctrl+Space search."""
        existing = _main_window(op)
        if existing is None:
            op.focus()
            op.invoke_search_command("Split Body")
            existing = _main_window(op, timeout=max(timeout, 20.0))
        if existing is None:
            raise RuntimeError("Split Body dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    @classmethod
    def open_from_ribbon(cls, op: "NXOperator", *,
                         timeout: float = 20.0) -> "SplitBodyDialog":
        """Open Split Body through **Home → Base → More → Trim → Split Body**."""
        existing = _main_window(op)
        if existing is None:
            op.focus()
            op.wait(0.4)
            op.click(713, 120)
            op.wait(1.4)
            lines = op.ocr(full_screen=True)
            target = next((line for line in lines
                           if _same(line.text, "Split Body")
                           and 600 <= line.x <= 1100), None)
            if target is None:
                raise LookupError("Split Body was not found in the Base More menu")
            op.click(*target.center)
            existing = _main_window(op, timeout=max(timeout, 20.0))
        if existing is None:
            raise RuntimeError("Split Body dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return _main_window(self.op) is not None

    def refresh(self) -> None:
        self.window = _main_window(self.op, timeout=3.0)
        if self.window is None:
            raise RuntimeError("Split Body dialog has closed")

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
            raise LookupError("Split Body label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # --------------------------------------------------------------- modes
    def mode(self) -> str | None:
        return self.tool_option.mode()

    def set_tool_option(self, mode: str) -> str:
        self.tool_option.set_mode(mode)
        self.op.wait(0.6)
        return self.mode() or ""

    def show_more(self) -> None:
        """Choose **Split Body (More)**: expand Settings (Tolerance etc.)."""
        menu = self.dialog_options.open_menu()
        keys = {_menu_key(item) for item in menu.items}
        if _menu_key("Split Body (More)") in keys:
            menu.choose("Split Body (More)")
            self.op.wait(0.8)
        else:
            menu.close()

    def show_less(self) -> None:
        """Choose **Split Body (Less)**: hide the Settings group."""
        menu = self.dialog_options.open_menu()
        keys = {_menu_key(item) for item in menu.items}
        if _menu_key("Split Body (Less)") in keys:
            menu.choose("Split Body (Less)")
            self.op.wait(0.8)
        else:
            menu.close()

    # ------------------------------------------------------------- helpers
    def any_groups(self) -> list[SplitBodyGroup]:
        groups = [self.target_group, self.tool_group, self.section.group,
                  self.direction_group, self.axis_group, self.settings.group]
        return [group for group in groups if group.exists()]

    def expand_all(self) -> None:
        for group in self.any_groups():
            group.expand()

    def collapse_all(self) -> None:
        for group in self.any_groups():
            group.collapse()

    def select_target(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.target.select_at(x, y, settle=settle)

    def select_tool(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.tool.select_at(x, y, settle=settle)

    def open_plane_dialog(self) -> TrimPlaneDialog:
        """Open the secondary **Plane** dialog from the New Plane row."""
        return self.specify_plane.open_plane_dialog()

    def message(self) -> SplitBodySubmit | None:
        """Return the modal error box when the last OK/Apply was rejected."""
        window = _error_window(self.op)
        return SplitBodySubmit(self, window) if window is not None else None

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def save_favorite(self) -> TrimFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> TrimFavoriteDialog:
        return self.dialog_options.save_favorite_as()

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

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


class SplitBodyDialogOptions(TrimDialogOptions):
    """Title-bar gear menu for Split Body (adds Split Body (Less)/(More))."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in SPLIT_BODY_GEAR_ITEMS}
        known.update({"splitbody(less)", "splitbody(more)",
                      "dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 230
                 and window.rect.y + 18 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Split Body Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    # The Split Body title bar packs the Reset / Help / Close icons a little
    # further right than the Trim Body dialog, so address them directly.
    def reset_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 57,
                      window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def help_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 35,
                      window.rect.y + 12)
        self.op.wait(1.0)

    def close_titlebar(self) -> None:
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 12,
                      window.rect.y + 12)
        self.op.wait(0.8)
