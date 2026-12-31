"""Objects for the NX 2606 **Section Curve** dialog.

The command creates curves where a section plane cuts objects (solid bodies or
faces).  It lives on the **Curve** ribbon tab (Derived group, ``More`` ->
``Section Curve``)::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_section_curve()
    dlg.mode.set_mode("Selected Planes")          # top combo
    dlg.object_to_section.pick_body("Block (1)")  # Part Navigator row
    dlg.specify_plane.activate()                  # Specify Plane row
    dlg.pick_planar_face(900, 500)                # top face -> plane from face
    dlg.set_plane_distance(-15)                   # live Distance HUD -> mid plane
    dlg.settings.expand()
    dlg.settings.set_join_curves("Cubic")
    dlg.show_result()                             # preview "Section Curves (n)"
    dlg.ok()                                      # commit, dialog closes

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide floating window at the right edge of a 1832x1026
screen, titled ``Section Curve``.  Command-search rows for this command do not
activate reliably in NX 2606 (the search click is ignored), so the command is
opened through the Curve ribbon: Curve tab -> Derived ``More`` -> ``Section
Curve``.  The command takes about 7 s to create its dialog on this machine.

Observed complete surface in NX 2606:

* **Plane-selection mode combo** - ``Selected Planes`` (default),
  ``Parallel Planes``, ``Radial Planes``, ``Planes Perpendicular to Curve``
  and the ``Show Shortcuts`` / ``Hide Shortcuts`` toggle which replaces the
  combo with four shortcut icons.
* **Object to Section** - ``Select Object (n)`` row.  Viewport clicks add faces
  (status ``Face selected - total n``); the Part Navigator body row
  (``Block (1)``) adds the whole solid (``Solid Body selected``).  The picker
  stays active until another row is clicked; empty viewport space clears it.
  No selection HUD/rules appear for this row.
* **Selected Planes** - ``Select Plane (n)`` (existing datum planes / plane
  objects picked in the viewport; a body face is not accepted by this row) and
  ``Specify Plane`` (the plane constructor icon opens the secondary **Plane**
  dialog; clicking the row and picking a planar face defines the plane in
  place, then the live viewport HUD shows ``Distance`` in mm).
* **Plane dialog** (secondary, 322x335) - Type ``Inferred`` with the 15 plane
  types plus Show Shortcuts, ``Select Object (0)``, ``Plane Orientation``:
  ``Reverse Direction``, ``Offset`` checkbox, OK / Cancel, gear menu.
* **Parallel Planes** - ``Base Plane``: ``Specify Plane``; ``Plane Location``:
  ``Start`` 0, ``End`` 10, ``Step`` 5.
* **Radial Planes** - ``Radial Axis``: ``Specify Vector``; ``Point on Reference
  Plane``: ``Specify Point``; ``Plane Location``: ``Start`` 0, ``End`` 20,
  ``Step`` 10.
* **Planes Perpendicular to Curve** - ``Curve or Edge``:
  ``Select Curve or Edge (0)``; ``Plane Location``: ``Spacing`` (Equal Arc
  Length), ``Start`` 0, ``End`` 100, ``Number of Copies`` 2.
* **Settings** - ``Associative`` (on), ``Advanced Curve Fit`` (off),
  ``Join Curves`` (``No`` / ``Cubic`` / ``General`` / ``Quintic``),
  ``Distance Tolerance`` (0.010 mm).  With ``Advanced Curve Fit`` checked a
  ``Method`` row replaces Distance Tolerance: ``Degree and Segments``
  (Degree 7, Segments 1), ``Degree and Tolerance`` (Degree 7, Distance
  Tolerance 0.010 mm), ``Auto Fit`` (Minimum Degree 5, Maximum Degree 7,
  Maximum Segments 1, Distance Tolerance 0.010 mm).  A non-numeric Distance
  Tolerance shows ``Distance Tolerance: Incorrect entry ('abc')`` in the
  status bar and an ``Input Validation`` window
  (``Incorrect value in Distance Tolerance: abc`` / ``Replacing with the
  value: 0.0100000000000000``).
* **Show Result** - runs the section and previews the result: the Part
  Navigator gains ``Section Curves (n)``, the button becomes ``Undo Result``,
  and the dialog controls grey out until Undo Result.  ``OK`` / ``Apply``
  remain enabled and commit.  When the plane does not cut the objects an alert
  ``Section Curve`` says ``No section curves or points created.``
* **Footer** - ``OK`` commits and closes, ``Apply`` commits and keeps the
  dialog, ``Cancel`` closes without creating; Ctrl+Z removes a committed
  ``Section Curves`` feature.
* **Title bar** - gear menu ``Section Curve (Less)`` / ``Section Curve
  (More)`` (Less hides the Settings group), ``Hide Collapsed Groups`` /
  ``Show Collapsed Groups``, ``Save Favorite`` (disabled until one exists),
  ``Save Favorite As...`` (322x260 **Save Favorite As** window: Save to,
  Level, Favorite Name, Description, OK / Cancel), ``Collapse Dialog``
  (title bar only, 24 px high; double-click to expand), ``Reset`` and
  ``Help`` (F1); plus Help ``?`` and Close ``X``.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .block import BlockFold, BlockPointRow
from .cylinder import CylinderCheck, CylinderMenu, CylinderVector
from .pick import PICK_BLANK_POINT, PickComponent
from .trim import (
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimPlaneRow,
    TrimValue,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "SECTION_CURVE_TITLE",
    "SECTION_CURVE_FAVORITE_TITLE",
    "SECTION_CURVE_GEAR_ITEMS",
    "SECTION_CURVE_SETTINGS",
    "SECTION_CURVE_FIT_METHODS",
    "SECTION_CURVE_JOIN_OPTIONS",
    "SECTION_CURVE_NO_RESULT_MESSAGE",
    "SECTION_CURVE_BLANK_POINT",
    "SECTION_CURVE_SELECTION_SHORTCUTS",
    "SECTION_PLANE_MODES",
    "SectionCurveDialog",
    "SectionCurveDialogOptions",
    "SectionCurveFavoriteDialog",
    "SectionCurveFooter",
    "SectionCurveCheck",
    "SectionCurveMenu",
    "SectionCurveMode",
    "SectionCurveObject",
    "SectionCurvePlaneRow",
    "SectionCurveSettings",
    "SectionCurvePlaneLocation",
    "SectionCurvePerpendicular",
    "SectionCurveRadial",
    "open_section_curve",
]

SECTION_CURVE_TITLE = "Section Curve"
SECTION_CURVE_FAVORITE_TITLE = "Save Favorite As"

#: Top combo of the dialog: how the section planes are defined (NX order).
SECTION_PLANE_MODES = (
    "Selected Planes",
    "Parallel Planes",
    "Radial Planes",
    "Planes Perpendicular to Curve",
)

#: Items appended to the mode dropdown (toggle the in-dialog shortcut icons).
SECTION_CURVE_SELECTION_SHORTCUTS = ("Show Shortcuts", "Hide Shortcuts")

#: Settings group rows (expanded).
SECTION_CURVE_SETTINGS = (
    "Associative",
    "Advanced Curve Fit",
    "Join Curves",
    "Distance Tolerance",
)

#: Advanced Curve Fit -> Method choices.
SECTION_CURVE_FIT_METHODS = (
    "Degree and Segments",
    "Degree and Tolerance",
    "Auto Fit",
)

#: Join Curves dropdown (observed): how consecutive section curves are joined.
SECTION_CURVE_JOIN_OPTIONS = ("No", "Cubic", "General", "Quintic")

#: Alert text when the section plane does not intersect the objects.
SECTION_CURVE_NO_RESULT_MESSAGE = "No section curves or points created."

#: Empty viewport point used to clear the active pick row (below the block on
#: the recorded 1832x1026 layout).
SECTION_CURVE_BLANK_POINT = (430, 880)

#: Rows of the title-bar gear menu (observed in NX 2606, first item checked).
SECTION_CURVE_GEAR_ITEMS = (
    "Section Curve (Less)",
    "Section Curve (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _now() -> float:
    return time.time()


def _dialog_windows() -> list[Window]:
    """The Section Curve command dialog (322 px wide, not the 291 px alert)."""
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == SECTION_CURVE_TITLE
            and w.rect.width >= 300]


def _find_dialog_window() -> Window | None:
    found = _dialog_windows()
    return found[0] if found else None


def _alert_windows() -> list[Window]:
    """The ``Section Curve`` alert window (291 px wide, title reused)."""
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == SECTION_CURVE_TITLE
            and 150 <= w.rect.width < 300]


class SectionCurveMenu(CylinderMenu):
    """A popup menu opened from the Section Curve dialog."""


class SectionCurveFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = SECTION_CURVE_FAVORITE_TITLE


class SectionCurveCheck(CylinderCheck):
    """A check box in the Section Curve dialog (teal box + label)."""


class SectionCurveFooter(TrimFooter):
    """Show Result / Undo Result and OK / Apply / Cancel."""

    @staticmethod
    def _result_button_point(line) -> tuple[int, int]:
        """Show Result / Undo Result: the clickable target is the right icon."""
        return (int(line.center[0] + 40), int(line.center[1]))

    def show_result(self, *, settle: float = 1.5, attempts: int = 3) -> None:
        """Click Show Result until the dialog reports ``Undo Result``.

        The button is label + magnifier icon; the icon at the right end is the
        reliable hit target (clicking the label alone did not trigger NX).
        When the live plane picker is still armed the first click can be
        consumed to finish the pick, so retries make the preview deterministic.
        """
        for _attempt in range(max(1, attempts)):
            if self.result_shown():
                return
            try:
                line = self.find("Show Result")
            except LookupError:
                return
            self.window.focus()
            self.op.click(*self._result_button_point(line))
            self.op.wait(settle)
            if self.result_shown():
                return
            self.op.wait(0.6)

    def undo_result(self, *, settle: float = 2.0) -> None:
        line = self.find("Undo Result")
        self.window.focus()
        self.op.click(*self._result_button_point(line))
        self.op.wait(settle)

    def result_shown(self) -> bool:
        """True when the button reads ``Undo Result`` (preview exists)."""
        try:
            self.find("Undo Result")
            return True
        except LookupError:
            return False

    def ok(self, *, timeout: float = 90.0) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if _find_dialog_window() is None:
                break
            if _alert_windows():
                break
            self.op.wait(0.25)
        else:
            raise TimeoutError("Section Curve dialog did not close after OK")
        self.op.wait(0.7)

    def apply(self, *, settle: float = 2.5) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 15.0
        while time.time() < deadline:
            if _find_dialog_window() is None:
                break
            self.op.wait(0.25)
        self.op.wait(settle)


class SectionCurveDialogOptions(TrimDialogOptions):
    """Gear menu: Section Curve (Less / More), favorites, collapse, reset."""

    ITEMS = SECTION_CURVE_GEAR_ITEMS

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
        known = {_label_key(name) for name in self.ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 210
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Section Curve gear menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Section Curve dialog style: %r" % style)
        if self.style() == match:
            return match
        menu = self.open_menu()
        wanted = _label_key("Section Curve (%s)" % match)
        found = next((item for item in menu.items
                      if wanted in _label_key(item)), None)
        if found is not None:
            try:
                menu.choose(found)
            except LookupError:
                found = None
        if found is None:
            # The small gear-menu rows are sometimes missed by OCR; the two
            # style rows are at fixed offsets below the menu anchor.
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> SectionCurveFavoriteDialog:
        self.open_menu().choose("Save Favorite As...")
        win = self.op.find_window(
            SECTION_CURVE_FAVORITE_TITLE, exact=True, timeout=12.0)
        return SectionCurveFavoriteDialog(self.dialog, win)  # type: ignore[arg-type]


class SectionCurveMode:
    """The top dropdown that selects how the section planes are defined."""

    def __init__(self, dialog: "SectionCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.dialog.read_lines()

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self._lines() if lines is None else list(lines)
        rect = self.dialog.window.rect
        keys = {_label_key(name) for name in SECTION_PLANE_MODES}
        matches = [item for item in source
                   if item.y <= rect.y + 70 and _label_key(item.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def shortcuts_shown(self) -> bool:
        """True when the combo is replaced by the four shortcut icons."""
        return self.row() is None

    def mode(self) -> str | None:
        line = self.row()
        if line is None:
            return None
        return _canonical(line.text, SECTION_PLANE_MODES) or line.text.strip()

    def open_menu(self) -> SectionCurveMenu:
        self.dialog.refresh()
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        line = self.row()
        if line is not None:
            row_y = self.dialog._row_y(line)
            row_top = line.y
        else:
            row_y = rect.y + 49
            row_top = rect.y + 38
        point = (rect.x + rect.width - 26, row_y)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in SECTION_PLANE_MODES}
        keys.update({_label_key(name) for name in SECTION_CURVE_SELECTION_SHORTCUTS})
        popup = [item for item in full
                 if rect.x - 40 <= item.x <= rect.x + rect.width + 40
                 and row_top + 4 <= item.y <= row_top + 160
                 and (_label_key(item.text) in keys
                      or _label_key(item.text).endswith("shortcuts"))]
        if not popup:
            raise LookupError("Section Curve mode menu did not open")
        return SectionCurveMenu(self.dialog, row_top, popup, point)  # type: ignore[arg-type]

    def toggle_shortcuts(self) -> bool:
        """Show or hide the four plane-mode shortcut icons; return shown."""
        menu = self.open_menu()
        shown = self.shortcuts_shown()
        target = "Hide Shortcuts" if shown else "Show Shortcuts"
        for item in menu.items:
            if "shortcuts" in _label_key(item):
                target = item
                break
        menu.choose(target)
        self.op.wait(0.8)
        self.dialog.refresh()
        return self.shortcuts_shown()

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), SECTION_PLANE_MODES)
        if canonical is None:
            raise ValueError("unknown Section Curve plane mode: %r" % name)
        if self.shortcuts_shown():
            self.toggle_shortcuts()
        if self.mode() != canonical:
            self.open_menu().choose(canonical)
            self.op.wait(1.4)
            self.dialog.refresh()
        return canonical


class SectionCurveObject(PickComponent):
    """The ``Select Object (n)`` row of Object to Section."""

    def __init__(self, dialog: "SectionCurveDialog") -> None:
        super().__init__(dialog.op, "Select Object", window=dialog.window)
        self.dialog = dialog

    def pick(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Activate the row, click a viewport face and return the count."""
        return self.select_at(x, y, settle=settle)

    def pick_body(self, name: str = "Block (1)", *,
                  settle: float = 1.5) -> int:
        """Add a body through its Part Navigator row (whole-body selection)."""
        before = self.count()
        self.activate()
        main = next((w for w in windows()
                     if w.process == "ugraf.exe" and "Designcenter" in w.title
                     and w.rect.width > 1500), None)
        if main is None:
            raise RuntimeError("Designcenter main window not found")
        region = (max(0, main.rect.x + 68), main.rect.y + 228, 320, 220)
        lines = self.op.ocr(region=region)
        row = next((item for item in sorted(lines, key=lambda i: (i.y, i.x))
                    if name.lower() in item.text.lower()), None)
        if row is None:
            row = next((item for item in sorted(lines, key=lambda i: (i.y, i.x))
                        if "block" in item.text.lower()), None)
        if row is None:
            raise LookupError("Part Navigator row %r not found" % name)
        self.op.click(*row.center)
        self.op.wait(max(settle, 1.2))
        value = self.count()
        deadline = _now() + 4.0
        while value <= before and _now() < deadline:
            self.op.wait(0.4)
            value = self.count()
        return value

    def clear(self, *, point: tuple[int, int] = SECTION_CURVE_BLANK_POINT,
              settle: float = 1.0) -> int:
        return super().clear(point=point, settle=settle)


class SectionCurvePlaneRow(TrimPlaneRow):
    """``Specify Plane`` row: constructor icon + quick-shortcut dropdown.

    Clicking the row label (``activate``) arms in-place plane definition: the
    next planar face pick defines the plane and shows the live ``Distance``
    HUD.  :meth:`open_plane_dialog` opens the secondary **Plane** dialog
    (NX 2606 takes about 10 s to create it after the icon click).
    """

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def pick_at(self, x: int, y: int, *, settle: float = 2.0) -> None:
        """Activate the row, click a planar face at (x, y)."""
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    def open_plane_dialog(self, *, timeout: float = 45.0) -> "TrimPlaneDialog":
        x, y = self._point(-82)
        self.window.focus()
        self.op.click(x, y)
        from .trim import TrimPlaneDialog

        return TrimPlaneDialog.open(self.op, timeout=timeout)

    def open_menu(self) -> TrimMenu:
        """The icon-only plane shortcut popup under the dropdown arrow."""
        return super().open_menu()


class SectionCurvePlaneLocation:
    """The ``Plane Location`` rows (Start / End / Step)."""

    def __init__(self, dialog: "SectionCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.start = TrimValue(dialog, "Start")
        self.end = TrimValue(dialog, "End")
        self.step = TrimValue(dialog, "Step")

    @staticmethod
    def _value(field) -> float | None:
        try:
            return field.value()
        except LookupError:
            return None

    def values(self) -> dict[str, float | None]:
        return {"start": self._value(self.start),
                "end": self._value(self.end),
                "step": self._value(self.step)}

    def set(self, start=None, end=None, step=None) -> dict[str, float | None]:
        if start is not None:
            self.start.set(start)
        if end is not None:
            self.end.set(end)
        if step is not None:
            self.step.set(step)
        self.op.wait(0.5)
        return self.values()


class SectionCurveRadial:
    """Radial Planes group: Radial Axis, Point on Reference Plane, location."""

    def __init__(self, dialog: "SectionCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.axis = CylinderVector(dialog)          # Specify Vector row
        self.point = BlockPointRow(dialog, "Specify Point")  # type: ignore[arg-type]
        self.location = SectionCurvePlaneLocation(dialog)

    def open_vector_dialog(self):
        """Open the Vector dialog from the Radial Axis ``Specify Vector`` row."""
        return self.axis.open_dialog()

    def open_point_dialog(self):
        """Open the Point dialog from ``Point on Reference Plane``."""
        return self.point.point_dialog()


class SectionCurvePerpendicular:
    """Planes Perpendicular to Curve group."""

    def __init__(self, dialog: "SectionCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.curve = PickComponent(dialog.op, "Select Curve or Edge",
                                   window=dialog.window)
        self.spacing = TrimChoice(dialog, "Spacing")
        self.location = SectionCurvePlaneLocation(dialog)
        self.number_of_copies = TrimValue(dialog, "Number of Copies")

    def pick(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.curve.select_at(x, y, settle=settle)

    def count(self) -> int:
        return self.curve.count()


class SectionCurveSettings:
    """The Settings group (folded by default)."""

    def __init__(self, dialog: "SectionCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Settings",
            ("Associative", "Advanced Curve Fit", "Join Curves",
             "Distance Tolerance", "Method", "Degree", "Segments",
             "Minimum Degree", "Maximum Degree", "Maximum Segments"))
        self.associative = SectionCurveCheck(dialog, "Associative")
        self.advanced_curve_fit = SectionCurveCheck(dialog, "Advanced Curve Fit")
        self.join_curves = TrimChoice(
            dialog, "Join Curves", SECTION_CURVE_JOIN_OPTIONS, y_span=160)
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")
        self.method = TrimChoice(dialog, "Method", SECTION_CURVE_FIT_METHODS,
                                 y_span=160)
        self.degree = TrimValue(dialog, "Degree")
        self.segments = TrimValue(dialog, "Segments")
        self.minimum_degree = TrimValue(dialog, "Minimum Degree")
        self.maximum_degree = TrimValue(dialog, "Maximum Degree")
        self.maximum_segments = TrimValue(dialog, "Maximum Segments")

    def expanded(self) -> bool:
        try:
            return self.fold.expanded()
        except Exception:
            return False

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    @staticmethod
    def _value(field) -> float | None:
        try:
            return field.value()
        except LookupError:
            return None

    @staticmethod
    def _state(check) -> bool | None:
        try:
            return check.checked()
        except LookupError:
            return None

    def associative_checked(self) -> bool | None:
        return self._state(self.associative)

    def set_associative(self, checked: bool) -> None:
        self.expand()
        self.associative.set_checked(checked)

    def advanced_curve_fit_checked(self) -> bool | None:
        return self._state(self.advanced_curve_fit)

    def set_advanced_curve_fit(self, checked: bool) -> None:
        self.expand()
        self.advanced_curve_fit.set_checked(checked)
        self.op.wait(0.6)

    def join_mode(self) -> str | None:
        try:
            return self.join_curves.mode()
        except LookupError:
            return None

    def set_join_curves(self, mode: str) -> str:
        self.expand()
        canonical = _canonical(str(mode), SECTION_CURVE_JOIN_OPTIONS)
        if canonical is None:
            raise ValueError("unknown Join Curves value: %r" % mode)
        if self.join_mode() != canonical:
            self.join_curves.set_mode(canonical)
            self.op.wait(0.5)
        return canonical

    def tolerance_value(self) -> float | None:
        return self._value(self.distance_tolerance)

    def set_distance_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.distance_tolerance.set(value)
        self.op.wait(0.8)

    tolerance_value_alias = tolerance_value
    set_tolerance = set_distance_tolerance

    def method_mode(self) -> str | None:
        try:
            return self.method.mode()
        except LookupError:
            return None

    def set_method(self, mode: str) -> str:
        self.expand()
        canonical = _canonical(str(mode), SECTION_CURVE_FIT_METHODS)
        if canonical is None:
            raise ValueError("unknown Method value: %r" % mode)
        if self.method_mode() != canonical:
            self.method.set_mode(canonical)
            self.op.wait(0.6)
        return canonical

    def degree_value(self) -> float | None:
        return self._value(self.degree)

    def set_degree(self, value: float | int | str) -> None:
        self.expand()
        self.degree.set(value)

    def segments_value(self) -> float | None:
        return self._value(self.segments)

    def set_segments(self, value: float | int | str) -> None:
        self.expand()
        self.segments.set(value)

    def minimum_degree_value(self) -> float | None:
        return self._value(self.minimum_degree)

    def set_minimum_degree(self, value: float | int | str) -> None:
        self.expand()
        self.minimum_degree.set(value)

    def maximum_degree_value(self) -> float | None:
        return self._value(self.maximum_degree)

    def set_maximum_degree(self, value: float | int | str) -> None:
        self.expand()
        self.maximum_degree.set(value)

    def maximum_segments_value(self) -> float | None:
        return self._value(self.maximum_segments)

    def set_maximum_segments(self, value: float | int | str) -> None:
        self.expand()
        self.maximum_segments.set(value)

    def values(self) -> dict[str, object]:
        return {
            "associative": self.associative_checked(),
            "advanced_curve_fit": self.advanced_curve_fit_checked(),
            "join_curves": self.join_mode(),
            "tolerance": self.tolerance_value(),
            "method": self.method_mode(),
            "degree": self.degree_value(),
            "segments": self.segments_value(),
            "minimum_degree": self.minimum_degree_value(),
            "maximum_degree": self.maximum_degree_value(),
            "maximum_segments": self.maximum_segments_value(),
        }


class SectionCurveDialog:
    """The whole NX 2606 Section Curve dialog and its group objects."""

    TITLE = SECTION_CURVE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.mode = SectionCurveMode(self)
        self.object_to_section = SectionCurveObject(self)
        self.select_plane = PickComponent(op, "Select Plane", window=self.window)
        self.specify_plane = SectionCurvePlaneRow(self)  # type: ignore[arg-type]
        self.parallel_base_plane = SectionCurvePlaneRow(self)  # type: ignore[arg-type]
        self.location = SectionCurvePlaneLocation(self)
        self.radial = SectionCurveRadial(self)
        self.perpendicular = SectionCurvePerpendicular(self)
        self.settings = SectionCurveSettings(self)
        self.footer = SectionCurveFooter(self)  # type: ignore[assignment]
        self.dialog_options = SectionCurveDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _dialog_windows() -> list[Window]:
        return _dialog_windows()

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "SectionCurveDialog":
        """Return the open Section Curve dialog, opening it via the ribbon."""
        existing = _find_dialog_window()
        if existing is None:
            op.focus()
            op.wait(0.3)
            main = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and "Designcenter" in w.title
                         and w.rect.width > 1500), None)
            if main is None:
                raise RuntimeError("no Designcenter Modeling window")
            tabs = op.ocr(region=(main.rect.x, main.rect.y + 28, 900, 44))
            tab = next((line for line in tabs
                        if _label_key(line.text) == "curve"), None)
            if tab is None:
                raise LookupError("Curve ribbon tab not found")
            op.click(*tab.center)
            op.wait(1.0)
            rib = op.ocr(region=(main.rect.x, main.rect.y + 60,
                                 main.rect.width, 140))
            mores = sorted([line for line in rib if line.text.strip() == "More"],
                           key=lambda line: line.x)
            derived = next((line for line in mores if 820 <= line.x <= 920),
                           None)
            if derived is None:
                raise LookupError("Curve ribbon Derived More button not found")
            op.click(*derived.center)
            op.wait(1.2)
            full = op.ocr(full_screen=True)
            rows = [line for line in full
                    if line.text.strip() == "Section Curve"
                    and line.y > 180 and line.x > 860]
            if not rows:
                raise LookupError("Section Curve ribbon menu row not found")
            op.click(*rows[0].center)
            # NX 2606 creates the dialog asynchronously (~7 s) and can briefly
            # expose a transient window first; require a stable window.
            deadline = time.time() + max(timeout, 10.0)
            stable = 0
            while time.time() < deadline:
                op.wait(0.4)
                if _find_dialog_window() is not None:
                    stable += 1
                    if stable >= 4:
                        break
                else:
                    stable = 0
            existing = _find_dialog_window()
            if existing is None:
                raise RuntimeError("Section Curve dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return _find_dialog_window() is not None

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
        return " ".join(line.text for line in self.read_lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Section Curve label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # -------------------------------------------------------------- helpers
    def select_mode(self, name: str) -> str:
        return self.mode.set_mode(name)

    def pick_object_face(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.object_to_section.pick(x, y, settle=settle)

    def pick_object_body(self, name: str = "Block (1)") -> int:
        return self.object_to_section.pick_body(name)

    def pick_select_plane(self, x: int, y: int, *, settle: float = 1.5) -> int:
        return self.select_plane.select_at(x, y, settle=settle)

    def pick_planar_face(self, x: int, y: int, *, settle: float = 2.0) -> None:
        """Define the plane in place through the Specify Plane row."""
        self.specify_plane.pick_at(x, y, settle=settle)

    def open_plane_dialog(self, *, timeout: float = 45.0):
        return self.specify_plane.open_plane_dialog(timeout=timeout)

    def _distance_hud_line(self):
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if "distance" in item.text.lower()
                   and 420 <= item.y <= 570
                   and 650 <= item.x <= 1150]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def distance_hud_visible(self) -> bool:
        return self._distance_hud_line() is not None

    def set_plane_distance(self, value: float | int | str, *,
                           settle: float = 2.0) -> None:
        """Type a value into the live ``Distance`` HUD of Specify Plane.

        The HUD value box sits ~97 px right of the ``Distance`` label; when
        the OCR misses the label (transparent HUD), the calibrated point
        ``(908, 482)`` on the recorded layout is used.  Negative values move
        the plane into the body when the top face defines the plane.
        """
        main = next((w for w in windows()
                     if w.process == "ugraf.exe" and "Designcenter" in w.title
                     and w.rect.width > 1500), None)
        line = self._distance_hud_line()
        if line is not None:
            x = int(line.x + 97)
            y = int(line.y + max(6, line.height // 2))
        elif main is not None:
            x, y = main.rect.x + 916, main.rect.y + 490
        else:
            x, y = 908, 482
        self.op.click(x, y)
        self.op.wait(0.4)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.08)
        self.op.type_text(str(value))
        self.op.wait(0.25)
        self.op.chord("enter")
        self.op.wait(settle)
        # Enter leaves the HUD focused; a title-bar click commits/defocuses it
        # so the dialog buttons respond to the next click.
        try:
            self.window.focus()
        except Exception:
            pass

    def commit_distance_hud(self) -> None:
        """Click the dialog title bar to dismiss the live Distance HUD."""
        self.refresh()
        self.op.click(self.window.rect.x + 45, self.window.rect.y + 12)
        self.op.wait(0.5)

    def show_result(self) -> None:
        self.footer.show_result()

    def undo_result(self) -> None:
        self.footer.undo_result()

    def result_shown(self) -> bool:
        return self.footer.result_shown()

    def alerts(self) -> list[Window]:
        return _alert_windows()

    def alert_text(self) -> str:
        texts: list[str] = []
        for window in _alert_windows():
            try:
                lines = sorted(self.op.ocr(window=window),
                               key=lambda item: (item.y, item.x))
                texts.extend(item.text.strip() for item in lines
                             if item.text.strip())
            except Exception:
                continue
        return " ".join(texts)

    def dismiss_alert(self) -> bool:
        """Click OK on the Section Curve alert; return True when one existed."""
        alerts = _alert_windows()
        if not alerts:
            return False
        window = alerts[0]
        window.focus()
        self.op.wait(0.3)
        try:
            line = next((item for item in self.op.ocr(window=window)
                         if item.text.strip() == "OK"), None)
        except Exception:
            line = None
        if line is not None:
            self.op.click(*line.center)
        else:
            self.op.chord("enter")
        self.op.wait(0.8)
        return True

    def read_state(self) -> dict[str, object]:
        lines = self.read_lines()
        keys = [_label_key(item.text) for item in lines]
        state: dict[str, object] = {
            "mode": self.mode.mode(),
            "shortcuts": self.mode.shortcuts_shown(),
            "object_count": (self.object_to_section.count()
                             if any("selectobject" in k for k in keys) else 0),
            "result_shown": any(k == "undoresult" for k in keys),
            "settings_expanded": any(k == "associative" for k in keys)
                                 or any(k == "advancedcurvefit" for k in keys),
            "style": "More" if "settings" in keys else "Less",
        }
        if any("selectplane" in k for k in keys):
            try:
                state["select_plane_count"] = self.select_plane.count()
            except LookupError:
                state["select_plane_count"] = None
        if state["settings_expanded"]:
            state.update(self.settings.values())
        if any(k == "start" for k in keys):
            state["plane_location"] = self.location.values()
        if any(k == "numberofcopies" for k in keys):
            try:
                state["number_of_copies"] = self.number_of_copies_value()
            except Exception:
                pass
        return state

    def number_of_copies_value(self) -> float | None:
        try:
            return self.perpendicular.number_of_copies.value()
        except LookupError:
            return None

    def ok(self, *, timeout: float = 90.0) -> None:
        self.footer.ok(timeout=timeout)

    def apply(self, *, settle: float = 2.5) -> None:
        self.footer.apply(settle=settle)

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


def open_section_curve(op: "NXOperator", *, timeout: float = 30.0
                       ) -> SectionCurveDialog:
    """Open and return the NX 2606 Section Curve dialog."""
    return SectionCurveDialog.open(op, timeout=timeout)
