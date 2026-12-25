"""Objects for the NX 2606 **Ruled** (Ruled Surface) dialog.

The command is reached from **Surface > Base > More > Mesh > Ruled** or from
the command search (Ctrl+Space, ``Ruled``); its dialog title is ``Ruled``.

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    ruled = op.open_ruled()
    ruled.set_curve_rule("Single Curve")
    ruled.section1.select_at(920, 255)
    ruled.section2.select_at(1166, 840)
    ruled.alignment.set_mode("Parameter")
    ruled.settings.expand()
    ruled.settings.body_type.set_mode("Sheet")
    ruled.settings.g0.set(0.02)
    ruled.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Ruled``.

* **Section 1** - ``Select Curve or Point (n)`` (``Select Curve (n)`` under
  By Points alignment) with its section HUD (curve rule dropdown, Stop at
  Intersection toggle, More, Snap Point) and the ``Specify Origin Curve``
  row.
* **Section 2** - ``Select Curve (n)`` with its own section HUD and
  ``Specify Origin Curve`` row.
* **Alignment** - ``Preserve Shape`` and ``Alignment`` (Parameter, Arc
  Length, By Points, Distance, Angle, Spine Curve, Developable).  By Points
  adds ``Specify Points`` + ``Reset``; Distance adds ``Specify Vector``;
  Angle adds ``Axis`` with ``Specify Vector`` + ``Specify Point``; Spine
  Curve adds ``Select Spine Curve``; Developable adds ``Start Filler Surface
  Type`` + ``End Filler Surface Type`` (No Filler, Generalized Cone,
  Generalized Cylinder, Extrapolate and Trim).
* **Settings** - ``Body Type`` (Solid / Sheet), ``Split Output along Boundary
  Curves``, ``G0 (Position)`` tolerance, ``Preview`` and ``Show Result``.
* **Footer** - OK, Apply, Cancel.
* **Title bar** - gear menu (Ruled (Less) / Ruled (More), Show/Hide Collapsed
  Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset,
  Help (F1)), Help and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .split_body import SPLIT_BODY_POINT_METHODS, SPLIT_BODY_VECTOR_METHODS
from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFavoriteDialog,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
    _now,
    _CHECK_MARKS,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine
    from .revolve import RevolvePointDialog, RevolveVectorDialog
    from .capture import Shot

__all__ = [
    "RULED_ALIGNMENTS",
    "RULED_BODY_TYPES",
    "RULED_CURVE_RULES",
    "RULED_FILLER_TYPES",
    "RULED_GEAR_ITEMS",
    "RULED_HUD_TOGGLES",
    "RULED_TITLE",
    "RuledAlignment",
    "RuledByPoints",
    "RuledDialog",
    "RuledDialogOptions",
    "RuledFooter",
    "RuledHud",
    "RuledOriginCurve",
    "RuledPointRow",
    "RuledSection",
    "RuledSettings",
    "RuledSpineCurve",
    "RuledVectorRow",
]

RULED_TITLE = "Ruled"

RULED_CURVE_RULES = (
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

RULED_ALIGNMENTS = (
    "Parameter",
    "Arc Length",
    "By Points",
    "Distance",
    "Angle",
    "Spine Curve",
    "Developable",
)

RULED_BODY_TYPES = ("Solid", "Sheet")

RULED_FILLER_TYPES = (
    "No Filler",
    "Generalized Cone",
    "Generalized Cylinder",
    "Extrapolate and Trim",
)

RULED_GEAR_ITEMS = (
    "Ruled (Less)",
    "Ruled (More)",
    "Show Collapsed Groups",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

RULED_HUD_TOGGLES = ("Stop at Intersection",)

#: Offsets from the left edge of the HUD curve-rule label (``Infer Curves``).
_HUD_STOP = 175
_HUD_MORE = 219
_HUD_SNAP = 245
_HUD_ARROW = 305

#: Right-edge icon offsets of a ``Specify Vector`` / ``Specify Point`` row.
_VECTOR_DIALOG_ICON = -75
_POINT_DIALOG_ICON = -75
_METHOD_ARROW = -27


def _section_rows(lines: Sequence["OcrLine"]) -> list["OcrLine"]:
    rows = []
    for item in lines:
        compact = "".join(item.text.split())
        if re.search(r"SelectCurve(?:orPoint)?\(\d+\)", compact, re.IGNORECASE):
            rows.append(item)
    return sorted(rows, key=lambda item: (item.y, item.x))


def _row_count(text: str) -> int:
    match = re.search(r"\((\d+)\)", text)
    return int(match.group(1)) if match else -1


class RuledSection(TrimSelection):
    """One of the two section rows (``Select Curve or Point (n)`` /
    ``Select Curve (n)``), identified by its position in the dialog."""

    def __init__(self, dialog: "RuledDialog", index: int) -> None:
        super().__init__(dialog, "Select Curve", "SelectCurve")
        self.index = index

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        rows = _section_rows(source)
        if len(rows) <= self.index:
            raise LookupError("Ruled section row %d not found" % (self.index + 1))
        return rows[self.index]

    def count(self) -> int:
        return _row_count(self.row().text)

    @property
    def hud(self) -> "RuledHud":
        return RuledHud(self.dialog)

    @property
    def origin(self) -> "RuledOriginCurve":
        return RuledOriginCurve(self.dialog, self.index)


class RuledOriginCurve(_TrimPart):
    """The ``Specify Origin Curve`` row below a section row."""

    def __init__(self, dialog: "RuledDialog", index: int) -> None:
        super().__init__(dialog)
        self.index = index

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        rows = sorted(
            [item for item in source if "specify origin curve" in
             _label_key(item.text)],
            key=lambda item: (item.y, item.x),
        )
        if len(rows) <= self.index:
            raise LookupError("Specify Origin Curve row not found")
        return rows[self.index]

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def select_at(self, x: int, y: int) -> None:
        self.activate()
        self.op.click(x, y)
        self.op.wait(1.0)


class RuledHud:
    """The section selection HUD shown while a section row is active."""

    def __init__(self, dialog: "RuledDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rule_line(self, *, wait: float = 0.0) -> "OcrLine":
        keys = {_label_key(value) for value in RULED_CURVE_RULES}
        deadline = _now() + max(0.0, wait)
        while True:
            matches = [
                item for item in self.op.ocr(full_screen=True)
                if _label_key(item.text) in keys
                and 190 <= item.y <= 270
                and 600 <= item.x <= 1100
            ]
            if matches:
                matches.sort(key=lambda item: (item.y, item.x))
                return matches[0]
            if _now() >= deadline:
                raise LookupError("Ruled section HUD is not visible")
            self.op.wait(0.25)

    def visible(self) -> bool:
        try:
            self.rule_line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        line = self.rule_line(wait=0.8)
        return _canonical(line.text, RULED_CURVE_RULES) or line.text.strip()

    def open_rule_menu(self) -> TrimMenu:
        line = self.rule_line(wait=2.5)
        point = line.center
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        keys = {_label_key(value) for value in RULED_CURVE_RULES}
        full = self.op.ocr(full_screen=True)
        popup = [
            item for item in full
            if line.x - 40 <= item.x <= line.x + 230
            and line.y + 10 <= item.y <= line.y + 230
            and _label_key(item.text) in keys
        ]
        if not popup:
            raise LookupError("Ruled curve rule menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_rule(self, name: str) -> None:
        canonical = _canonical(name, RULED_CURVE_RULES)
        if canonical is None:
            raise ValueError("unknown curve rule: %r" % name)
        self.open_rule_menu().choose(canonical)
        self.op.wait(0.6)

    set = set_rule

    def _point(self, offset: int) -> tuple[int, int]:
        line = self.rule_line()
        return (line.x + offset, line.y + max(4, line.height // 2))

    def toggle_stop_at_intersection(self) -> None:
        self.op.click(*self._point(_HUD_STOP))
        self.op.wait(0.6)

    def more(self) -> None:
        self.op.click(*self._point(_HUD_MORE))
        self.op.wait(0.6)

    def toggle_snap_point(self) -> None:
        self.op.click(*self._point(_HUD_SNAP))
        self.op.wait(0.6)

    def open_options(self) -> None:
        self.op.click(*self._point(_HUD_ARROW))
        self.op.wait(0.6)


class RuledSectionHudCheck(_TrimPart):
    """Read-only helper for the current HUD rule name."""

    def __init__(self, dialog: "RuledDialog") -> None:
        super().__init__(dialog)

    def rule(self) -> str | None:
        return RuledHud(self.dialog).current()


class RuledCheck(TrimCheck):
    """A Ruled checkbox.

    RapidOCR reads an *unchecked* NX 2606 box as ``]``, which the shared
    TrimCheck treats as a check mark.  Ruled therefore reads the box colour
    instead: a checked box has blue pixels, an unchecked one is grey.
    """

    def checked(self) -> bool:
        line = self.line()
        if any(ch in line.text for ch in "☑✓√\u221a●"):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
        # Every Ruled group checkbox sits at the same left inset (about
        # 15..30 px from the dialog's left edge).  Sampling that column
        # avoids both the blue label text on the right and the OCR box
        # glyph, which may or may not be part of the recognized line.
        x0 = rect.x + 15
        x1 = rect.x + 31
        y0 = max(rect.y, line.y + 2)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 2)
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


class RuledByPoints(_TrimPart):
    """The ``Specify Points`` target row and its ``Reset`` button."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Points", lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def select_at(self, x: int, y: int) -> None:
        self.activate()
        self.op.click(x, y)
        self.op.wait(1.0)

    def reset(self) -> None:
        line = self.find("Reset")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)


class RuledChoice(TrimChoice):
    """A Ruled dropdown whose options may open above or below the field.

    NX opens the ``Body Type`` list upward once the field switches to
    ``Sheet``; ``TrimChoice`` only scans below the row.  Ruled scans a band
    around the field and matches the known option labels.
    """

    def open_menu(self) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.label_line(lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        values = tuple(self.values or ())
        # The dropdown is its own top-level popup window.  Its OCR text can
        # overlap the label underneath (Body Type -> "ourSolid"), so prefer
        # the popup rectangle and synthesize one row per known option.
        if values:
            popup_win = None
            deadline = _now() + 1.5
            while _now() < deadline and popup_win is None:
                for win in windows():
                    rect = win.rect
                    if win.process != "ugraf.exe":
                        continue
                    if rect.x < self.window.rect.x - 10 or rect.x > (
                            self.window.rect.x + self.window.rect.width + 80):
                        continue
                    if rect.y < line.y - 220 or rect.y > line.y + 220:
                        continue
                    if rect.width < 50 or rect.width > 500:
                        continue
                    row_height = rect.height / len(values)
                    if not (12 <= row_height <= 34):
                        continue
                    popup_win = win
                    break
                if popup_win is None:
                    self.op.wait(0.2)
            if popup_win is not None:
                from .operator import OcrLine
                rect = popup_win.rect
                row_height = rect.height / len(values)
                synthetic = [
                    OcrLine(
                        text=value,
                        x=rect.x + 8,
                        y=int(rect.y + row_height * index + row_height / 2 - 8),
                        width=rect.width - 16,
                        height=16,
                    )
                    for index, value in enumerate(values)
                ]
                return TrimMenu(self.dialog, line.y, synthetic, point)
        keys = {_label_key(value) for value in (self.values or ())}
        full = self.op.ocr(full_screen=True)
        popup = []
        for item in full:
            key = _label_key(item.text)
            value = next((value for value in (self.values or ())
                          if _label_key(value) and _label_key(value) in key), None)
            if value is None:
                continue
            if not (self.window.rect.x + 60 <= item.x
                    <= self.window.rect.x + self.window.rect.width + 40):
                continue
            if not (line.y - 190 <= item.y <= line.y + 190):
                continue
            from .operator import OcrLine
            popup.append(OcrLine(text=value, x=item.x, y=item.y,
                                 width=item.width, height=item.height))
        if not popup:
            raise LookupError("Ruled menu for %r did not open" % self.label)
        return TrimMenu(self.dialog, line.y, popup, point)


class _RuledMethodRow(_TrimPart):
    """Shared row behaviour for ``Specify Vector`` / ``Specify Point``."""

    DIALOG_TITLE = "Vector"
    DIALOG_CLASS = "RevolveVectorDialog"
    METHOD_OFFSETS: dict = {}
    DIALOG_ICON = _VECTOR_DIALOG_ICON

    def __init__(self, dialog: "RuledDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self) -> "OcrLine":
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

    def _open_dialog(self):
        self.window.focus()
        self.op.click(*self._icon_point(self.DIALOG_ICON))
        deadline = _now() + 8.0
        while _now() < deadline:
            win = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == self.DIALOG_TITLE), None)
            if win is not None:
                if self.DIALOG_CLASS == "RevolvePointDialog":
                    from .revolve import RevolvePointDialog
                    return RevolvePointDialog(self.dialog, win)
                from .revolve import RevolveVectorDialog
                return RevolveVectorDialog(self.dialog, win)
            time.sleep(0.2)
        raise RuntimeError("Ruled %s dialog did not appear" % self.DIALOG_TITLE)

    def open_method_menu(self) -> None:
        self.window.focus()
        self.op.click(*self._icon_point(_METHOD_ARROW))
        self.op.wait(0.9)

    def choose_method(self, method: str) -> None:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.METHOD_OFFSETS:
            raise ValueError("unknown %s method: %r" % (self.label, method))
        line = self.line()
        arrow_x = self.window.rect.x + self.window.rect.width + _METHOD_ARROW
        anchor_y = self._row_y(line)
        self.open_method_menu()
        self.op.click(arrow_x - 20, anchor_y + self.METHOD_OFFSETS[key])
        self.op.wait(0.6)


class RuledVectorRow(_RuledMethodRow):
    """A ``Specify Vector`` row with its palette and Vector dialog."""

    DIALOG_TITLE = "Vector"
    DIALOG_CLASS = "RevolveVectorDialog"
    METHOD_OFFSETS = SPLIT_BODY_VECTOR_METHODS
    DIALOG_ICON = _VECTOR_DIALOG_ICON

    def __init__(self, dialog: "RuledDialog", label: str = "Specify Vector") -> None:
        super().__init__(dialog, label)

    def vector_dialog(self) -> "RevolveVectorDialog":
        return self._open_dialog()

    def choose_axis(self, axis: str) -> None:
        key = axis.strip().lower()
        if key not in ("xc", "yc", "zc", "-xc", "-yc", "-zc"):
            raise ValueError("unknown axis: %r" % axis)
        self.choose_method(key)


class RuledPointRow(_RuledMethodRow):
    """A ``Specify Point`` row with its palette and Point dialog."""

    DIALOG_TITLE = "Point"
    DIALOG_CLASS = "RevolvePointDialog"
    METHOD_OFFSETS = SPLIT_BODY_POINT_METHODS
    DIALOG_ICON = _POINT_DIALOG_ICON

    def __init__(self, dialog: "RuledDialog", label: str = "Specify Point") -> None:
        super().__init__(dialog, label)

    def point_dialog(self) -> "RevolvePointDialog":
        return self._open_dialog()

    def set_point(self, x: float, y: float, z: float) -> None:
        self.point_dialog().set(x, y, z)


class RuledSpineCurve(TrimSelection):
    """The ``Select Spine Curve (n)`` row of the Spine Curve alignment."""

    def __init__(self, dialog: "RuledDialog") -> None:
        super().__init__(dialog, "Select Spine Curve", "SelectSpineCurve")

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Select Spine Curve", contains=True, lines=lines)


class RuledAlignment(_TrimPart):
    """The Alignment group: Preserve Shape, the method dropdown and its rows."""

    def __init__(self, dialog: "RuledDialog") -> None:
        super().__init__(dialog)
        self.preserve_shape = RuledCheck(dialog, "Preserve Shape")
        self.mode = RuledChoice(dialog, "Alignment", RULED_ALIGNMENTS,
                                occurrence=1, y_span=330, x_frac=0.40)
        self.specify_points = RuledByPoints(dialog)
        self.specify_vector = RuledVectorRow(dialog, "Specify Vector")
        self.specify_point = RuledPointRow(dialog, "Specify Point")
        self.spine_curve = RuledSpineCurve(dialog)
        self.start_filler = RuledChoice(
            dialog, "Start Filler Surface Type", RULED_FILLER_TYPES)
        self.end_filler = RuledChoice(
            dialog, "End Filler Surface Type", RULED_FILLER_TYPES)

    def current(self) -> str | None:
        return self.mode.mode()

    def set_mode(self, mode: str) -> None:
        self.mode.set_mode(mode)
        self.op.wait(0.6)

    def preserve(self) -> bool:
        return self.preserve_shape.checked()

    def set_preserve(self, state: bool) -> None:
        self.preserve_shape.set_checked(state)

    def by_points(self) -> None:
        self.set_mode("By Points")

    def distance(self) -> None:
        self.set_mode("Distance")

    def angle(self) -> None:
        self.set_mode("Angle")

    def spine(self) -> None:
        self.set_mode("Spine Curve")

    def developable(self) -> None:
        self.set_mode("Developable")

    def parameter(self) -> None:
        self.set_mode("Parameter")

    def arc_length(self) -> None:
        self.set_mode("Arc Length")


class RuledSettings(_TrimPart):
    """The collapsible Settings group."""

    def __init__(self, dialog: "RuledDialog") -> None:
        super().__init__(dialog)
        self.body_type = RuledChoice(dialog, "Body Type", RULED_BODY_TYPES)
        self.split_output = RuledCheck(
            dialog, "Split Output along Boundary Curves")
        self.g0 = TrimValue(dialog, "Position", contains=True)
        self.preview = RuledCheck(dialog, "Preview")

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Settings", lines=lines)

    def expanded(self) -> bool:
        try:
            return self.body_type.label_line() is not None
        except LookupError:
            return False

    def click(self) -> None:
        line = self.header()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def expand(self) -> None:
        if self.expanded():
            return
        try:
            self.click()
        except LookupError:
            self.dialog.dialog_options.set_style("More")
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def values(self) -> dict[str, object]:
        return {
            "body_type": self.body_type.value(),
            "split_output": self.split_output.checked(),
            "g0": self.g0.value(),
            "preview": self.preview.checked(),
        }


class RuledFooter(_TrimPart):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        return self.find("Preview") is not None

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def _button(self, label: str, *, settle: float = 1.5) -> "OcrLine":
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


class RuledDialogOptions:
    """Title-bar gear menu and the dialog-style helpers."""

    def __init__(self, dialog: "RuledDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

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
        known = {_label_key(name) for name in RULED_GEAR_ITEMS}
        known.update({"dialogoptions", "help"})
        popup = [
            item for item in full
            if window.rect.x - 60 <= item.x <= window.rect.x + 210
            and window.rect.y + 20 <= item.y <= window.rect.y + 380
            and _label_key(item.text) in known
        ]
        if not popup:
            raise LookupError("Ruled Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def set_style(self, style: str) -> None:
        name = _canonical(str(style), ("Less", "More"))
        if name is None:
            raise ValueError("unknown Ruled dialog style: %r" % style)
        self.open_menu().choose("Ruled (%s)" % name)
        self.op.wait(0.8)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = ["".join(item.split()).lower() for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if "".join(name.split()).lower() in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self):
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(TrimFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return TrimFavoriteDialog(self.dialog, win)

    def save_favorite_as(self):
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(TrimFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return TrimFavoriteDialog(self.dialog, win)

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(0.8)


class RuledDialog(_TrimPart):
    """The whole NX Ruled dialog and its group objects."""

    TITLE = RULED_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.section1 = RuledSection(self, 0)
        self.section2 = RuledSection(self, 1)
        self.alignment = RuledAlignment(self)
        self.settings = RuledSettings(self)
        self.footer = RuledFooter(self)
        self.dialog_options = RuledDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "RuledDialog":
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            existing = cls._fallback_window()
        if existing is None:
            op.focus()
            results = op.search("Ruled")
            row = next(
                (item for item in results
                 if item.name.strip().lstrip("+ ").strip() == "Ruled"),
                None,
            )
            if row is None:
                raise LookupError("NX command search did not return Ruled")
            op.click_search_result(row)
            deadline = time.time() + max(timeout, 5.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                if existing is None:
                    existing = cls._fallback_window()
                op.wait(0.25)
        if existing is None:
            raise RuntimeError("Ruled dialog did not open")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def refresh(self) -> None:
        try:
            self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)
        except LookupError:
            fallback = self._fallback_window()
            if fallback is None:
                raise
            self.window = fallback

    @staticmethod
    def _fallback_window() -> Window | None:
        """Find the Ruled panel after NX renames it to a saved favorite.

        Saving a favorite with ``Save Favorite As`` replaces the dialog
        title with the favorite description, while the 322 px docked panel
        keeps its size and position.
        """
        candidates = [
            win for win in windows()
            if win.process == "ugraf.exe"
            and 300 <= win.rect.width <= 345
            and 280 <= win.rect.height <= 620
            and win.rect.x > 1000
            and win.title.strip() not in ("Designcenter Modeling",
                                          "Save Favorite As", "")
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda win: abs(win.rect.width - 322))
        return candidates[0]

    def exists(self) -> bool:
        try:
            self.refresh()
            return True
        except LookupError:
            return False

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def hud(self) -> RuledHud:
        return RuledHud(self)

    def set_curve_rule(self, rule: str) -> None:
        """Set the curve rule of the active section's HUD."""
        RuledHud(self).set_rule(rule)

    def set_style(self, style: str) -> None:
        self.dialog_options.set_style(style)

    def show_less(self) -> None:
        self.set_style("Less")

    def show_more(self) -> None:
        self.set_style("More")

    def mode(self) -> str | None:
        return self.alignment.current()

    def save_favorite(self):
        return self.dialog_options.save_favorite()

    def save_favorite_as(self):
        return self.dialog_options.save_favorite_as()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def capture(self, path: str) -> "Shot":
        return self.op.screenshot_full(path)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def close(self) -> None:
        self.footer.cancel()
