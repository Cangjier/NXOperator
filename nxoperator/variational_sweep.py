"""Objects for the NX 2606 **Variational Sweep** dialog.

The command creates a swept surface/solid by sweeping a sketch section created
with the **Sketch on Path** option along its guide path.  It is available from
the command search (``Ctrl+Space`` -> ``Variational Sweep``; the Home ribbon
has no button for it in NX 2606)::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_variational_sweep()
    dlg.section.activate()
    dlg.section.set_rule("Feature Curves")      # HUD selection rule
    dlg.section.pick(1330, 659)                  # curve of a Sketch on Path
    dlg.limits.start.set_mode("Arc Length")
    dlg.limits.start.set_value(15)
    dlg.limits.end.set_value(80)                 # % Arc Length
    dlg.settings.expand()
    dlg.settings.set_merge_faces(True)
    dlg.secondary.expand()
    dlg.secondary.add_new_set(1300, 770)         # click a point on the guide
    dlg.show_result()                            # becomes Undo Result
    dlg.ok()                                     # commit, dialog closes

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Observed complete surface in NX 2606 (1832x1026 screen, dialog 322 px wide
floating at the right edge, title ``Variational Sweep``; default height 487 px):

* **Section** - ``Select Curve (n)`` row plus two icon buttons at its right:
  the left icon is **Sketch Section** (``sketch_section()``) and the right
  icon is the selection-rule button.  Only curves of a sketch created with
  **Sketch on Path** are accepted; a plain sketch circle is ignored.  While
  the row is active a viewport HUD shows the selection rule.  ``section.rule()``
  reads it and ``section.set_rule(name)`` chooses one of ``Single Curve``,
  ``Connected Curves``, ``Tangent Curves``, ``Feature Curves`` (default),
  ``Region Boundary Curves``, ``Curves in Group``, ``Infer Curves``.
* **Sketch Section** - enters the Sketch application and opens the **Create
  Sketch** on-path dialog (``SketchOnPathDialog``): Path ``Select Path (n)``
  (pick the guide spline), ``Plane Location`` (Location combo ``% Arc Length``
  + numeric value; the picked point's % is used by default), ``Plane
  Orientation`` (Orientation ``Normal to Path``, ``Reverse Plane Normal``
  checkbox), ``Sketch Orientation`` (Method ``Automatic``, ``Select Horizontal
  Reference (0)``, ``Reverse Direction`` checkbox), OK / Cancel.  After OK the
  Sketch task opens with a fully defined sketch; drawing a ``Diameter 12``
  circle at the sketch origin and clicking **Finish** returns to Variational
  Sweep with ``Select Curve (1)`` auto-selected and a live preview tube.
* **Limits** - Start and End each have a mode combo (``% Arc Length`` default,
  ``Arc Length``, ``Through Point``) and a value field.  ``% Arc Length``
  values are percentages (default 0 / 100), ``Arc Length`` is mm, and
  ``Through Point`` replaces the value field with a required ``Specify Point``
  row (pick the guide curve, e.g. its end point).  Values beyond 100 % extend
  the guide path (observed End 130 % produces a longer smooth sweep).  While a
  value is edited/focused a HUD shows ``% Start Limit`` / ``% End Limit``.
* **Secondary Sections** (folded) - ``Add New Set`` (+ button), ``Position
  Method`` (``% Arc Length``, ``Arc Length``, ``Through Point``) with a numeric
  value, and a ``List`` holding ``Start Section p25=0``, ``End Section
  p30=100`` and newly added entries ``Section1 p35=<position>``.  A new set is
  created by clicking ``Add New Set`` and then a position on the guide path
  (observed 63.72953869 %); the list shows the expression names.  The X button
  at the right of the list clears it.  When the section sketch has no driving
  dimension an Alerts panel says ``There is no driving dimension present in
  the sketch. Secondary section dimensions cannot be edited.``
* **Boolean** - ``None`` (default), ``Unite``, ``Subtract``, ``Intersect``,
  ``Sew``.
* **Review Sections** (folded) - checkbox ``Review Sections at Path
  Increments``; checking it enters review mode (OK/Apply/geometry fields grey
  out, Cancel enabled), shows ``Path Increment Method`` (``% Arc Length`` /
  ``Arc Length`` / ``Show Shortcuts``), ``% Path Increment`` (default 5),
  playback buttons (first / previous / play / next / last), ``Play Mode``
  (play once / loop / bounce) and a ``Step`` value + slider.  An Alerts panel
  notes ``Secondary Sections will not participate in Review Sections``.
  Escape leaves review mode through the ``Sketch`` prompt ``Canceling this
  command will cause the sketch to be deleted. Do you want to save the
  sketch?`` (Yes / No).
* **Settings** (folded) - ``Merge Faces if Possible`` (off), ``Show Sketch
  Dimensions`` (off), ``Re-Project Curves to Each Fitting Section`` (off),
  ``Fitting Section Method`` (``Automatic`` / ``User Specified``; User
  Specified adds ``Number of Fitting Sections`` = 7), ``Body Type`` (``Solid``
  / ``Sheet``), ``Distance Tolerance`` (0.010 mm), ``Angle Tolerance``
  (0.500 deg).
* **Preview** checkbox + **Show Result** - ``show_result()`` turns the button
  into ``Undo Result``, disables (greys) the dialog fields, and adds a
  ``Variational Sweep ...`` feature to the Part Navigator; the committed body
  is visible after OK.  ``undo_result()`` reverts to editable state.
* **Footer** - ``OK`` commits and closes, ``Apply`` commits and keeps the
  dialog, ``Cancel`` closes without creating.  Ctrl+Z undoes the commit (the
  owned Sketch on Path is removed with it after an undo in this version).
* **Title bar** - gear menu ``Variational Sweep (Less)`` / ``Variational
  Sweep (More)``, ``Hide Collapsed Groups`` / ``Show Collapsed Groups``,
  ``Save Favorite``, ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``,
  ``Help (F1)``; plus Help ``?`` and Close ``X``.  The Less style hides the
  Secondary Sections / Review Sections / Settings groups.  ``Reset`` returns
  the dialog to its default layout and restores the ``% Arc Length`` limit
  mode; in the recorded run with Start = 12 (entered as %) the numeric value
  stayed 12 after Reset (Reset did not zero it).  The small triangle below the
  Preview row collapses the dialog to its title bar.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .block import BlockFold
from .cylinder import CylinderCheck, CylinderMenu
from .pick import PickComponent
from .trim import (
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _canonical,
    _first_number,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "VARIATIONAL_SWEEP_TITLE",
    "VARIATIONAL_SWEEP_GEAR_ITEMS",
    "VARIATIONAL_SWEEP_SECTION_RULES",
    "VARIATIONAL_SWEEP_LIMIT_MODES",
    "VARIATIONAL_SWEEP_POSITION_METHODS",
    "VARIATIONAL_SWEEP_FITTING_METHODS",
    "VARIATIONAL_SWEEP_BODY_TYPES",
    "VARIATIONAL_SWEEP_BOOLEAN_OPTIONS",
    "VARIATIONAL_SWEEP_REVIEW_INCREMENT_MODES",
    "VARIATIONAL_SWEEP_ONPATH_TITLE",
    "VARIATIONAL_SWEEP_FAVORITE_TITLE",
    "VariationalSweepMenu",
    "VariationalSweepCheck",
    "VariationalSweepFooter",
    "VariationalSweepDialogOptions",
    "VariationalSweepSection",
    "VariationalSweepLimit",
    "VariationalSweepLimits",
    "VariationalSweepSecondary",
    "VariationalSweepReview",
    "VariationalSweepBoolean",
    "VariationalSweepSettings",
    "SketchOnPathDialog",
    "VariationalSweepDialog",
    "open_variational_sweep",
]

VARIATIONAL_SWEEP_TITLE = "Variational Sweep"
VARIATIONAL_SWEEP_FAVORITE_TITLE = "Save Favorite As"
VARIATIONAL_SWEEP_ONPATH_TITLE = "Create Sketch"

VARIATIONAL_SWEEP_GEAR_ITEMS = (
    "Variational Sweep (Less)",
    "Variational Sweep (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

VARIATIONAL_SWEEP_SECTION_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Region Boundary Curves",
    "Curves in Group",
    "Infer Curves",
)

VARIATIONAL_SWEEP_LIMIT_MODES = ("% Arc Length", "Arc Length", "Through Point")
VARIATIONAL_SWEEP_POSITION_METHODS = ("% Arc Length", "Arc Length", "Through Point")
VARIATIONAL_SWEEP_FITTING_METHODS = ("Automatic", "User Specified")
VARIATIONAL_SWEEP_BODY_TYPES = ("Solid", "Sheet")
VARIATIONAL_SWEEP_BOOLEAN_OPTIONS = ("None", "Unite", "Subtract", "Intersect", "Sew")
VARIATIONAL_SWEEP_REVIEW_INCREMENT_MODES = ("% Arc Length", "Arc Length")


def _dialog_windows() -> list[Window]:
    """The Variational Sweep command dialog (322 px wide, not the alert)."""
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == VARIATIONAL_SWEEP_TITLE
            and w.rect.width >= 300]


def _find_dialog_window() -> Window | None:
    found = _dialog_windows()
    return found[0] if found else None


def _alert_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == VARIATIONAL_SWEEP_TITLE
            and 150 <= w.rect.width < 300]


def _onpath_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == VARIATIONAL_SWEEP_ONPATH_TITLE
            and w.rect.width >= 300]


def _choose_menu_raw(menu, canonical: str) -> bool:
    """Choose a menu row matching the raw label, distinguishing ``% Arc Length``
    from ``Arc Length`` (``TrimMenu`` strips the leading ``%``).
    """
    lines = getattr(menu, "_lines", [])
    wanted_pct = canonical.strip().startswith("%")
    key = _label_key(canonical)
    for line in lines:
        text = line.text.strip()
        if _label_key(text) != key:
            continue
        if text.startswith("%") != wanted_pct:
            continue
        menu.dialog.op.click(*line.center)
        menu.dialog.op.move(900, 950)
        menu.dialog.op.wait(0.6)
        try:
            menu._open = False
        except Exception:
            pass
        return True
    return False


def _mode_canonical(mode: str, values: Sequence[str]) -> str | None:
    """Canonical mode name distinguishing ``% Arc Length`` from ``Arc Length``
    (``trim._canonical`` strips the ``%`` and would always pick the first one).
    """
    text = str(mode).strip()
    key = _label_key(text)
    want_pct = text.startswith("%")
    for value in values:
        if _label_key(value) == key and value.startswith("%") == want_pct:
            return value
    return None


class VariationalSweepMenu(CylinderMenu):
    """A popup menu opened from the Variational Sweep dialog/HUD."""


class VariationalSweepCheck(CylinderCheck):
    """A check box in the Variational Sweep dialog (teal box + label)."""


class VariationalSweepFooter(TrimFooter):
    """Show Result / Undo Result and OK / Apply / Cancel."""

    @staticmethod
    def _result_button_point(line) -> tuple[int, int]:
        return (int(line.center[0] + 40), int(line.center[1]))

    def show_result(self, *, settle: float = 2.0, attempts: int = 3) -> None:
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
        try:
            self.find("Undo Result")
            return True
        except LookupError:
            return False

    def ok(self, *, timeout: float = 120.0) -> None:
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
            raise TimeoutError("Variational Sweep dialog did not close after OK")
        self.op.wait(0.8)

    def apply(self, *, settle: float = 3.0) -> None:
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


class VariationalSweepDialogOptions(TrimDialogOptions):
    """Gear menu: Variational Sweep (Less / More), favorites, collapse, reset."""

    ITEMS = VARIATIONAL_SWEEP_GEAR_ITEMS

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
        known.update({"dialogoptions", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 220
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Variational Sweep gear menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Variational Sweep dialog style: %r" % style)
        if self.style() == match:
            return match
        menu = self.open_menu()
        wanted = _label_key("Variational Sweep (%s)" % match)
        found = next((item for item in menu.items
                      if wanted in _label_key(item)), None)
        if found is not None:
            try:
                menu.choose(found)
            except LookupError:
                found = None
        if found is None:
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match


class SketchOnPathDialog:
    """The ``Create Sketch`` on-path dialog opened by Sketch Section."""

    TITLE = VARIATIONAL_SWEEP_ONPATH_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.path = PickComponent(op, "Select Path", window=window)
        self.horizontal_reference = PickComponent(
            op, "Select Horizontal Reference", window=window)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0
             ) -> "SketchOnPathDialog":
        deadline = time.time() + max(timeout, 5.0)
        while time.time() < deadline:
            found = _onpath_windows()
            if found:
                found[0].focus()
                op.wait(0.5)
                return cls(op, found[0])
            op.wait(0.4)
        raise RuntimeError("Create Sketch (on path) dialog did not appear")

    def exists(self) -> bool:
        return bool(_onpath_windows())

    def refresh(self) -> None:
        found = _onpath_windows()
        if found:
            self.window = found[0]

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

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
            raise LookupError("Create Sketch label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line) -> int:
        return int(line.y + max(4, line.height // 2))

    def path_count(self) -> int:
        return self.path.count()

    def pick_path(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.path.select_at(x, y, settle=settle)

    def _value_under(self, label: str):
        lines = self.read_lines()
        row = self.find(label, lines=lines)
        candidates = [item for item in lines
                      if item.y > row.y + 8 and item.y <= row.y + 52
                      and item.x > self.window.rect.x + 120]
        candidates.sort(key=lambda item: (item.y, item.x))
        nums = [item for item in candidates if _first_number(item.text) is not None]
        return nums[0] if nums else None

    def location_mode(self) -> str | None:
        try:
            line = self.find("Location")
        except LookupError:
            return None
        lines = self.read_lines()
        row = self.find("Location", lines=lines)
        same = [item for item in lines
                if item.x > row.x + 60 and abs(item.y - row.y) <= 12
                and item.text.strip()]
        same.sort(key=lambda item: item.x)
        if not same:
            return None
        text = same[0].text
        return "% Arc Length" if "%" in text else "Arc Length"

    def location_value(self) -> float | None:
        line = self._value_under("Location")
        return _first_number(line.text) if line is not None else None

    def set_location(self, value: float | int | str, *,
                     settle: float = 0.8) -> None:
        line = self._value_under("Location")
        if line is None:
            raise LookupError("Location value field not found")
        self.set_number_row(line, value, settle=settle)

    def orientation(self) -> str | None:
        try:
            row = self.find("Orientation")
        except LookupError:
            return None
        lines = self.read_lines()
        same = [item for item in lines
                if item.x > row.x + 60 and abs(item.y - row.y) <= 12
                and item.text.strip()]
        same.sort(key=lambda item: item.x)
        return same[0].text.strip() if same else None

    def method(self) -> str | None:
        try:
            row = self.find("Method")
        except LookupError:
            return None
        lines = self.read_lines()
        same = [item for item in lines
                if item.x > row.x + 60 and abs(item.y - row.y) <= 12
                and item.text.strip()]
        same.sort(key=lambda item: item.x)
        return same[0].text.strip() if same else None

    def _right_checkbox(self, label: str) -> tuple[int, int]:
        row = self.find(label, contains=True)
        return (self.window.rect.x + self.window.rect.width - 26,
                self._row_y(row))

    def toggle_reverse_plane_normal(self) -> None:
        self.window.focus()
        self.op.click(*self._right_checkbox("Reverse Plane Normal"))
        self.op.wait(0.6)

    def toggle_reverse_direction(self) -> None:
        self.window.focus()
        self.op.click(*self._right_checkbox("Reverse Direction"))
        self.op.wait(0.6)

    def set_number_row(self, line, value, *, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.3)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.08)
        self.op.type_text(str(value))
        self.op.wait(0.25)
        self.op.chord("enter")
        self.op.wait(settle)

    def ok(self, *, settle: float = 3.0) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class VariationalSweepSection:
    """The Section row: Select Curve (n), selection-rule HUD and Sketch Section."""

    def __init__(self, dialog: "VariationalSweepDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.picker = PickComponent(dialog.op, "Select Curve", window=dialog.window)

    def row(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.dialog.read_lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _label_key(item.text).startswith("selectcurve")]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Select Curve row not found")
        return matches[0]

    def count(self) -> int:
        return self.picker.count()

    def activate(self) -> None:
        self.picker.activate()

    def pick(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Activate the row, click a viewport curve and return the count."""
        return self.picker.select_at(x, y, settle=settle)

    def _rule_line(self):
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in VARIATIONAL_SWEEP_SECTION_RULES}
        hits = [item for item in full
                if 880 <= item.x <= 1300 and 170 <= item.y <= 360
                and _label_key(item.text) in keys]
        hits.sort(key=lambda item: (item.y, item.x))
        return hits[0] if hits else None

    def rule(self) -> str | None:
        line = self._rule_line()
        if line is None:
            return None
        return _canonical(line.text, VARIATIONAL_SWEEP_SECTION_RULES) or line.text.strip()

    def open_rule_menu(self) -> VariationalSweepMenu:
        line = self._rule_line()
        if line is None:
            raise LookupError("Variational Sweep selection-rule HUD not visible")
        self.window_focus()
        point = (int(line.center[0]) + 100, int(line.center[1]))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in VARIATIONAL_SWEEP_SECTION_RULES}
        popup = [item for item in full
                 if 880 <= item.x <= 1300
                 and line.y - 8 <= item.y <= line.y + 230
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Variational Sweep selection-rule menu did not open")
        return VariationalSweepMenu(self.dialog, line.y, popup, point)

    def set_rule(self, name: str) -> str:
        canonical = _canonical(str(name), VARIATIONAL_SWEEP_SECTION_RULES)
        if canonical is None:
            raise ValueError("unknown Variational Sweep selection rule: %r" % name)
        if self.rule() != canonical:
            self.open_rule_menu().choose(canonical)
            self.op.wait(0.8)
            self.dialog.refresh()
        return canonical

    def window_focus(self) -> None:
        self.dialog.refresh()
        self.dialog.window.focus()
        self.op.wait(0.2)

    def sketch_section(self, *, timeout: float = 30.0) -> SketchOnPathDialog:
        """Click the Sketch Section icon (left icon of the row)."""
        self.dialog.refresh()
        row = self.row()
        point = (self.dialog.window.rect.x + self.dialog.window.rect.width - 58,
                 row.y + row.height // 2)
        self.window_focus()
        self.op.click(*point)
        return SketchOnPathDialog.open(self.op, timeout=timeout)


class VariationalSweepLimit:
    """One Limits row: Start or End (mode combo + value / Specify Point)."""

    def __init__(self, dialog: "VariationalSweepDialog", name: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.name = name

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None):
        return self.dialog.find(self.name, lines=lines)

    def _row_lines(self, label, *, lines: Sequence["OcrLine"] | None = None):
        source = self.dialog.read_lines() if lines is None else list(lines)
        items = [item for item in source
                 if item.x > self.dialog.window.rect.x + 80
                 and label.y - 4 <= item.y <= label.y + 52
                 and item.text.strip()]
        items.sort(key=lambda item: (item.y, item.x))
        return items

    def mode_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.dialog.read_lines() if lines is None else list(lines)
        label = self.label_line(lines=source)
        row = [item for item in self._row_lines(label, lines=source)
               if item.y <= label.y + 24]
        return row[0] if row else None

    def mode(self) -> str | None:
        line = self.mode_line()
        if line is None:
            return None
        text = line.text
        if "%" in text:
            return "% Arc Length"
        if "through" in text.lower():
            return "Through Point"
        if "arc" in text.lower():
            return "Arc Length"
        if "point" in text.lower():
            return "Through Point"
        return text.strip()

    def open_mode_menu(self) -> VariationalSweepMenu:
        self.dialog.refresh()
        line = self.mode_line()
        if line is None:
            raise LookupError("%s mode combo not found" % self.name)
        point = (int(line.center[0]) + 48, int(line.center[1]))
        self.dialog.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in VARIATIONAL_SWEEP_LIMIT_MODES}
        popup = [item for item in full
                 if 1200 <= item.x <= 1620
                 and line.y - 6 <= item.y <= line.y + 110
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("%s mode menu did not open" % self.name)
        return VariationalSweepMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> str:
        canonical = _mode_canonical(str(mode), VARIATIONAL_SWEEP_LIMIT_MODES)
        if canonical is None:
            raise ValueError("unknown %s limit mode: %r" % (self.name, mode))
        if self.mode() != canonical:
            menu = self.open_mode_menu()
            if not _choose_menu_raw(menu, canonical):
                # OCR occasionally misses the first popup row; fall back to
                # the calibrated row offsets of the 322 px dialog.
                try:
                    menu.choose(canonical)
                except LookupError:
                    row = self.mode_line()
                    index = VARIATIONAL_SWEEP_LIMIT_MODES.index(canonical)
                    x = self.dialog.window.rect.x + self.dialog.window.rect.width - 130
                    y = self._row_y(row) + 22 + 19 * index if row is not None else 0
                    self.op.click(x, y)
                    self.op.move(900, 950)
            self.op.wait(0.8)
            self.dialog.refresh()
        return canonical

    @staticmethod
    def _row_y(line) -> int:
        return int(line.y + max(4, line.height // 2))

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.dialog.read_lines() if lines is None else list(lines)
        label = self.label_line(lines=source)
        nums = [item for item in self._row_lines(label, lines=source)
                if item.y > label.y + 8 and _first_number(item.text) is not None]
        nums.sort(key=lambda item: (item.y, item.x))
        return nums[0] if nums else None

    def value(self) -> float | None:
        # OCR sometimes drops the single digit "0": retry the dialog OCR.
        for _attempt in range(3):
            line = self.value_line()
            if line is not None:
                return _first_number(line.text)
            self.op.wait(0.25)
            self.dialog.refresh()
        return None

    def set_value(self, value: float | int | str, *, settle: float = 0.8) -> None:
        self.dialog.refresh()
        line = None
        for _attempt in range(4):
            line = self.value_line()
            if line is not None:
                break
            self.op.wait(0.3)
            self.dialog.refresh()
        label = self.label_line()
        if line is not None:
            x, y = int(line.center[0]), int(line.center[1])
        else:
            # OCR sometimes drops the single digit "0"; fall back to the
            # value row directly below the mode combo.
            rect = self.dialog.window.rect
            x = rect.x + rect.width - 100
            y = self._row_y(label) + 26
        self.dialog.window.focus()
        self.op.click(x, y)
        self.op.wait(0.3)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.08)
        self.op.type_text(str(value))
        self.op.wait(0.25)
        self.op.chord("enter")
        self.op.wait(settle)
        self.dialog.refresh()

    def has_specify_point(self) -> bool:
        try:
            self.dialog.find("Specify Point", contains=False)
            return True
        except LookupError:
            return False

    def pick_through_point(self, x: int, y: int, *, settle: float = 1.5) -> None:
        """Activate Specify Point and click a point/curve for Through Point."""
        self.dialog.refresh()
        self.dialog.window.focus()
        try:
            row = self.dialog.find("Specify Point")
        except LookupError:
            raise LookupError("%s Through Point Specify Point row not found" % self.name)
        self.op.click(*row.center)
        self.op.wait(0.8)
        self.op.click(int(x), int(y))
        self.op.wait(settle)


class VariationalSweepLimits:
    """The Limits group with Start and End."""

    def __init__(self, dialog: "VariationalSweepDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.start = VariationalSweepLimit(dialog, "Start")
        self.end = VariationalSweepLimit(dialog, "End")

    def values(self) -> dict[str, object]:
        return {
            "start_mode": self.start.mode(), "start": self.start.value(),
            "end_mode": self.end.mode(), "end": self.end.value(),
        }

    def set_start(self, value, *, mode: str | None = None) -> None:
        if mode is not None:
            self.start.set_mode(mode)
        self.start.set_value(value)

    def set_end(self, value, *, mode: str | None = None) -> None:
        if mode is not None:
            self.end.set_mode(mode)
        self.end.set_value(value)

    def pick_through_point(self, which: str, x: int, y: int) -> None:
        row = str(which).strip().lower()
        target = self.start if row in ("start", "0") else self.end
        target.pick_through_point(x, y)


class VariationalSweepSecondary:
    """Secondary Sections: Add New Set, Position Method/value, List."""

    def __init__(self, dialog: "VariationalSweepDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Secondary Sections",
            ("Add New Set", "Position Method", "List", "Start Section",
             "End Section", "Section1"))

    def expanded(self) -> bool:
        try:
            return self.fold.expanded()
        except Exception:
            return False

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def add_set_button(self):
        return self.dialog.find("Add New Set")

    def add_new_set(self, x: int | None = None, y: int | None = None, *,
                    settle: float = 2.5) -> dict[str, object]:
        """Click ``Add New Set`` and then (when x/y given) the guide position."""
        self.expand()
        self.dialog.refresh()
        button = self.dialog.find("Add New Set")
        self.dialog.window.focus()
        self.op.click(*button.center)
        self.op.wait(0.9)
        if x is not None and y is not None:
            self.op.click(int(x), int(y))
            self.op.wait(settle)
        self.dialog.refresh()
        return self.read_state()

    def position_method_line(self):
        try:
            return self.dialog.find("Position Method")
        except LookupError:
            return None

    def position_method(self) -> str | None:
        row = self.position_method_line()
        if row is None:
            return None
        lines = self.dialog.read_lines()
        same = [item for item in lines
                if item.x > row.x + 60 and abs(item.y - row.y) <= 12
                and item.text.strip()]
        same.sort(key=lambda item: item.x)
        if not same:
            return None
        text = same[0].text
        if "%" in text:
            return "% Arc Length"
        if "through" in text.lower() or "point" in text.lower():
            return "Through Point"
        if "arc" in text.lower():
            return "Arc Length"
        return text.strip()

    def open_position_method_menu(self) -> VariationalSweepMenu:
        row = self.position_method_line()
        if row is None:
            raise LookupError("Secondary Sections Position Method not expanded")
        lines = self.dialog.read_lines()
        same = [item for item in lines
                if item.x > row.x + 60 and abs(item.y - row.y) <= 12
                and item.text.strip()]
        same.sort(key=lambda item: item.x)
        if not same:
            raise LookupError("Position Method value not found")
        value = same[0]
        point = (int(self.dialog.window.rect.x + self.dialog.window.rect.width - 24),
                 int(value.center[1]))
        self.dialog.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in VARIATIONAL_SWEEP_POSITION_METHODS}
        popup = [item for item in full
                 if 1200 <= item.x <= 1620
                 and value.y - 6 <= item.y <= value.y + 110
                 and _label_key(item.text) in keys]
        if not popup:
            raise LookupError("Position Method menu did not open")
        return VariationalSweepMenu(self.dialog, value.y, popup, point)

    def set_position_method(self, mode: str) -> str:
        canonical = _mode_canonical(str(mode), VARIATIONAL_SWEEP_POSITION_METHODS)
        if canonical is None:
            raise ValueError("unknown Position Method: %r" % mode)
        if self.position_method() != canonical:
            menu = self.open_position_method_menu()
            if not _choose_menu_raw(menu, canonical):
                try:
                    menu.choose(canonical)
                except LookupError:
                    row = self.position_method_line()
                    lines = self.dialog.read_lines()
                    same = [item for item in lines
                            if item.x > row.x + 60 and abs(item.y - row.y) <= 12
                            and item.text.strip()]
                    same.sort(key=lambda item: item.x)
                    index = VARIATIONAL_SWEEP_POSITION_METHODS.index(canonical)
                    x = self.dialog.window.rect.x + self.dialog.window.rect.width - 130
                    y = int(same[0].center[1]) + 22 + 20 * index if same else 0
                    self.op.click(x, y)
                    self.op.move(900, 950)
            self.op.wait(0.8)
            self.dialog.refresh()
        return canonical

    def position_value(self) -> float | None:
        row = self.position_method_line()
        if row is None:
            return None
        lines = self.dialog.read_lines()
        nums = [item for item in lines
                if item.x > self.dialog.window.rect.x + 120
                and row.y + 8 <= item.y <= row.y + 50
                and _first_number(item.text) is not None]
        nums.sort(key=lambda item: (item.y, item.x))
        return _first_number(nums[0].text) if nums else None

    def set_position_value(self, value: float | int | str, *,
                           settle: float = 1.2) -> None:
        row = self.position_method_line()
        if row is None:
            raise LookupError("Secondary Sections Position Method not expanded")
        lines = self.dialog.read_lines()
        nums = [item for item in lines
                if item.x > self.dialog.window.rect.x + 120
                and row.y + 8 <= item.y <= row.y + 50
                and _first_number(item.text) is not None]
        nums.sort(key=lambda item: (item.y, item.x))
        if not nums:
            raise LookupError("Secondary section position value not found")
        self.dialog.window.focus()
        self.op.click(int(nums[0].center[0]), int(nums[0].center[1]))
        self.op.wait(0.3)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.08)
        self.op.type_text(str(value))
        self.op.wait(0.25)
        self.op.chord("enter")
        self.op.wait(settle)
        self.dialog.refresh()

    def list_lines(self, *, lines: Sequence["OcrLine"] | None = None) -> list[str]:
        source = self.dialog.read_lines() if lines is None else list(lines)
        list_row = next((item for item in source
                         if _label_key(item.text) == "list"), None)
        if list_row is None:
            return []
        entries = [item.text.strip() for item in source
                   if item.y > list_row.y + 8 and item.x < self.dialog.window.rect.x + 270
                   and item.text.strip()
                   and item.text.strip().lower() not in ("x", "×", "boolean", "none",
                                                         "review sections", "settings")]
        return entries

    def clear_list(self) -> None:
        lines = self.dialog.read_lines()
        list_row = next((item for item in lines if _label_key(item.text) == "list"), None)
        if list_row is None:
            return
        xs = [item for item in lines
              if item.text.strip() in ("X", "x", "×")
              and list_row.y < item.y <= list_row.y + 60]
        self.dialog.window.focus()
        if xs:
            self.op.click(*xs[0].center)
        else:
            rect = self.dialog.window.rect
            self.op.click(rect.x + rect.width - 36, list_row.y + 30)
        self.op.wait(0.8)
        self.dialog.refresh()

    def read_state(self) -> dict[str, object]:
        return {
            "expanded": self.expanded(),
            "position_method": self.position_method(),
            "position_value": self.position_value(),
            "list": self.list_lines(),
        }


class VariationalSweepReview:
    """Review Sections: path increments, playback and step."""

    def __init__(self, dialog: "VariationalSweepDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Review Sections",
            ("Review Sections at Path Increments", "Path Increment Method",
             "% Path Increment", "Play Mode", "Step"))
        self.enabled_check = VariationalSweepCheck(
            dialog, "Review Sections at Path Increments")
        self.increment_method_choice = TrimChoice(
            dialog, "Path Increment Method", VARIATIONAL_SWEEP_REVIEW_INCREMENT_MODES,
            y_span=140)
        self.increment_value_field = TrimValue(dialog, "% Path Increment")

    def expanded(self) -> bool:
        try:
            return self.fold.expanded()
        except Exception:
            return False

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def enabled(self) -> bool:
        try:
            return self.enabled_check.checked()
        except LookupError:
            return False

    def set_enabled(self, state: bool) -> None:
        self.expand()
        self.enabled_check.set_checked(bool(state))
        self.op.wait(0.8)

    def increment_method(self) -> str | None:
        try:
            return self.increment_method_choice.mode()
        except LookupError:
            return None

    def set_increment_method(self, mode: str) -> str:
        canonical = _mode_canonical(str(mode), VARIATIONAL_SWEEP_REVIEW_INCREMENT_MODES)
        if canonical is None:
            raise ValueError("unknown Path Increment Method: %r" % mode)
        if self.increment_method() != canonical:
            menu = self.increment_method_choice.open_menu()
            if not _choose_menu_raw(menu, canonical):
                try:
                    menu.choose(canonical)
                except LookupError:
                    menu.close()
            self.op.wait(0.5)
        return canonical

    def open_increment_menu(self) -> TrimMenu:
        return self.increment_method_choice.open_menu()

    def increment_value(self) -> float | None:
        try:
            return self.increment_value_field.value()
        except LookupError:
            return None

    def set_increment_value(self, value: float | int | str) -> None:
        self.increment_value_field.set(value)
        self.op.wait(0.6)

    def _review_header_y(self) -> int:
        return self.dialog.find("Review Sections").y

    def step_forward_button(self) -> tuple[int, int]:
        # Calibrated on NX 2606 1832x1026: the > button sits 161 px right of
        # the dialog left edge and 113 px below the Review Sections header.
        return (self.dialog.window.rect.x + 161, self._review_header_y() + 113)

    def step_forward(self, *, settle: float = 1.0) -> None:
        self.dialog.window.focus()
        self.op.click(*self.step_forward_button())
        self.op.wait(settle)

    def step_value(self) -> float | None:
        try:
            return TrimValue(self.dialog, "Step").value()
        except LookupError:
            return None


class VariationalSweepBoolean:
    """The Boolean combo (None / Unite / Subtract / Intersect / Sew)."""

    def __init__(self, dialog: "VariationalSweepDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.choice = TrimChoice(dialog, "Boolean", VARIATIONAL_SWEEP_BOOLEAN_OPTIONS,
                                 occurrence=1, y_span=180)

    def mode(self) -> str | None:
        try:
            return self.choice.mode()
        except LookupError:
            return None

    def open_menu(self) -> TrimMenu:
        return self.choice.open_menu()

    def set_mode(self, mode: str) -> str:
        canonical = _canonical(str(mode), VARIATIONAL_SWEEP_BOOLEAN_OPTIONS)
        if canonical is None:
            raise ValueError("unknown Boolean mode: %r" % mode)
        if self.mode() != canonical:
            menu = self.choice.open_menu()
            try:
                menu.choose(canonical)
            except LookupError:
                menu.close()
                row = self.choice.label_line()
                index = VARIATIONAL_SWEEP_BOOLEAN_OPTIONS.index(canonical)
                x = self.dialog.window.rect.x + self.dialog.window.rect.width - 120
                y = int(row.center[1]) + 25 + 20 * index
                self.op.click(x, y)
                self.op.move(900, 950)
            self.op.wait(0.8)
        return canonical


class VariationalSweepSettings:
    """The Settings group (folded by default)."""

    def __init__(self, dialog: "VariationalSweepDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Settings",
            ("Merge Faces if Possible", "Show Sketch Dimensions",
             "Re-Project Curves to Each Fitting Section",
             "Fitting Section Method", "Body Type", "Distance Tolerance",
             "Angle Tolerance"))
        self.merge_faces = VariationalSweepCheck(dialog, "Merge Faces if Possible")
        self.show_sketch_dimensions = VariationalSweepCheck(
            dialog, "Show Sketch Dimensions")
        self.reproject = VariationalSweepCheck(
            dialog, "Re-Project Curves to Each Fitting Section")
        self.fitting_method = TrimChoice(
            dialog, "Fitting Section Method", VARIATIONAL_SWEEP_FITTING_METHODS,
            y_span=160)
        self.number_of_fitting_sections = TrimValue(
            dialog, "Number of Fitting Sections")
        self.body_type = TrimChoice(dialog, "Body Type", VARIATIONAL_SWEEP_BODY_TYPES,
                                    y_span=140)
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")
        self.angle_tolerance = TrimValue(dialog, "Angle Tolerance")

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
    def _value(field):
        try:
            return field.value()
        except LookupError:
            return None

    @staticmethod
    def _state(check):
        try:
            return check.checked()
        except LookupError:
            return None

    def merge_faces_checked(self):
        return self._state(self.merge_faces)

    def set_merge_faces(self, checked: bool) -> None:
        self.expand()
        self.merge_faces.set_checked(bool(checked))

    def show_dimensions_checked(self):
        return self._state(self.show_sketch_dimensions)

    def set_show_sketch_dimensions(self, checked: bool) -> None:
        self.expand()
        self.show_sketch_dimensions.set_checked(bool(checked))

    def reproject_checked(self):
        return self._state(self.reproject)

    def set_reproject(self, checked: bool) -> None:
        self.expand()
        self.reproject.set_checked(bool(checked))

    def fitting_method_mode(self) -> str | None:
        try:
            return self.fitting_method.mode()
        except LookupError:
            return None

    def set_fitting_method(self, mode: str) -> str:
        canonical = _canonical(str(mode), VARIATIONAL_SWEEP_FITTING_METHODS)
        if canonical is None:
            raise ValueError("unknown Fitting Section Method: %r" % mode)
        if self.fitting_method_mode() != canonical:
            self._choose_setting_combo(self.fitting_method, VARIATIONAL_SWEEP_FITTING_METHODS,
                                       canonical)
            self.op.wait(0.8)
        return canonical

    def _choose_setting_combo(self, choice, values, canonical: str) -> None:
        menu = choice.open_menu()
        try:
            menu.choose(canonical)
            return
        except LookupError:
            # OCR of the settings popup regularly drops the first row
            # ("Automatic"); click the calibrated row instead.
            menu.close()
        row = choice.label_line()
        index = values.index(canonical)
        x = self.dialog.window.rect.x + self.dialog.window.rect.width - 130
        y = int(row.center[1]) + 21 + 20 * index
        self.op.click(x, y)
        self.op.move(900, 950)
        self.op.wait(0.6)

    def fitting_sections_value(self):
        return self._value(self.number_of_fitting_sections)

    def set_number_of_fitting_sections(self, value) -> None:
        self.number_of_fitting_sections.set(value)

    def body_type_mode(self) -> str | None:
        try:
            return self.body_type.mode()
        except LookupError:
            return None

    def set_body_type(self, mode: str) -> str:
        canonical = _canonical(str(mode), VARIATIONAL_SWEEP_BODY_TYPES)
        if canonical is None:
            raise ValueError("unknown Body Type: %r" % mode)
        if self.body_type_mode() != canonical:
            self._choose_setting_combo(self.body_type, VARIATIONAL_SWEEP_BODY_TYPES,
                                       canonical)
            self.op.wait(0.8)
        return canonical

    def distance_tolerance_value(self):
        return self._value(self.distance_tolerance)

    def set_distance_tolerance(self, value) -> None:
        self.distance_tolerance.set(value)
        self.op.wait(0.6)

    def angle_tolerance_value(self):
        return self._value(self.angle_tolerance)

    def set_angle_tolerance(self, value) -> None:
        self.angle_tolerance.set(value)
        self.op.wait(0.6)

    def values(self) -> dict[str, object]:
        return {
            "merge_faces": self.merge_faces_checked(),
            "show_sketch_dimensions": self.show_dimensions_checked(),
            "reproject": self.reproject_checked(),
            "fitting_method": self.fitting_method_mode(),
            "fitting_sections": self.fitting_sections_value(),
            "body_type": self.body_type_mode(),
            "distance_tolerance": self.distance_tolerance_value(),
            "angle_tolerance": self.angle_tolerance_value(),
        }


class VariationalSweepDialog:
    """The whole NX 2606 Variational Sweep dialog and its group objects."""

    TITLE = VARIATIONAL_SWEEP_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.section = VariationalSweepSection(self)
        self.limits = VariationalSweepLimits(self)
        self.secondary = VariationalSweepSecondary(self)
        self.boolean = VariationalSweepBoolean(self)
        self.review = VariationalSweepReview(self)
        self.settings = VariationalSweepSettings(self)
        self.footer = VariationalSweepFooter(self)  # type: ignore[assignment]
        self.dialog_options = VariationalSweepDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 40.0
             ) -> "VariationalSweepDialog":
        existing = _find_dialog_window()
        if existing is None:
            op.focus()
            op.wait(0.3)
            res = op.search(VARIATIONAL_SWEEP_TITLE, settle=1.2)
            op.click_search_result(VARIATIONAL_SWEEP_TITLE)
            deadline = time.time() + max(timeout, 10.0)
            stable = 0
            while time.time() < deadline:
                op.wait(0.5)
                if _find_dialog_window() is not None:
                    stable += 1
                    if stable >= 2:
                        break
                else:
                    stable = 0
            existing = _find_dialog_window()
            if existing is None:
                raise RuntimeError("Variational Sweep dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return _find_dialog_window() is not None

    def refresh(self) -> None:
        found = _find_dialog_window()
        if found is not None:
            self.window = found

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
            raise LookupError("Variational Sweep label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line) -> int:
        return int(line.y + max(4, line.height // 2))

    # -------------------------------------------------------------- helpers
    def pick_section(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.section.pick(x, y, settle=settle)

    def sketch_section(self, *, timeout: float = 30.0) -> SketchOnPathDialog:
        return self.section.sketch_section(timeout=timeout)

    def preview_checked(self) -> bool:
        try:
            return VariationalSweepCheck(self, "Preview").checked()
        except LookupError:
            return False

    def set_preview(self, checked: bool, *, settle: float = 1.0) -> None:
        check = VariationalSweepCheck(self, "Preview")
        check.set_checked(bool(checked))
        self.op.wait(settle)

    def toggle_preview(self) -> None:
        VariationalSweepCheck(self, "Preview").toggle()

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
                texts.extend(item.text.strip() for item in lines if item.text.strip())
            except Exception:
                continue
        return " ".join(texts)

    def dismiss_alert(self) -> bool:
        alerts = _alert_windows()
        if not alerts:
            return False
        window = alerts[0]
        window.focus()
        self.op.wait(0.3)
        line = next((item for item in self.op.ocr(window=window)
                     if _label_key(item.text) == "ok"), None)
        if line is not None:
            self.op.click(*line.center)
        else:
            self.op.chord("enter")
        self.op.wait(0.8)
        return True

    def reset(self) -> None:
        self.refresh()
        win = self.window
        win.focus()
        self.op.click(win.rect.x + 14, win.rect.y + 12)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        hits = [item for item in full
                if _label_key(item.text) == "reset"
                and win.rect.x - 60 <= item.x <= win.rect.x + 220
                and win.rect.y + 20 <= item.y <= win.rect.y + 380]
        if hits:
            self.op.click(*hits[0].center)
        else:
            self.op.click(win.rect.x + 47, win.rect.y + 214)
        self.op.wait(1.2)
        self.refresh()

    def help(self) -> None:
        self.dialog_options.help()

    def read_state(self) -> dict[str, object]:
        lines = self.read_lines()
        keys = {_label_key(item.text) for item in lines}
        state: dict[str, object] = {
            "section_count": self.section.count() if any(
                k.startswith("selectcurve") for k in keys) else None,
            "limits": self.limits.values(),
            "result_shown": any(k == "undoresult" for k in keys),
            "preview_checked": self.preview_checked(),
            "style": "More" if "settings" in keys else "Less",
            "secondary": self.secondary.read_state() if any(
                k in ("addnewset", "list") for k in keys) else None,
            "review_enabled": self.review.enabled(),
            "review_expanded": self.review.expanded(),
            "settings_expanded": self.settings.expanded(),
            "boolean": self.boolean.mode(),
        }
        if state["settings_expanded"]:
            state.update(self.settings.values())
        return state

    def ok(self, *, timeout: float = 120.0) -> None:
        self.footer.ok(timeout=timeout)

    def apply(self, *, settle: float = 3.0) -> None:
        self.footer.apply(settle=settle)

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


def open_variational_sweep(op: "NXOperator", *, timeout: float = 40.0
                          ) -> VariationalSweepDialog:
    """Open and return the NX 2606 Variational Sweep dialog."""
    return VariationalSweepDialog.open(op, timeout=timeout)
