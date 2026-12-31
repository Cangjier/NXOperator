"""Objects for the NX 2606 **Intersection Curve** dialog.

The command creates curves where two sets of objects meet: each set is either a
set of faces or a plane.  It is available from the Curve tab (Derived group,
``Intersection Curve``) and wrapped here as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    curve = op.open_intersection_curve()
    curve.set1.face.pick(1080, 700)          # one sphere face
    curve.set2.face.pick(1080, 380)          # the block (Body Faces rule -> 6 faces)
    curve.settings.set_advanced_curve_fit(True)
    curve.settings.set_method("Auto Fit")
    curve.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Intersection Curve`` and 402 px high in the default state
(368 px after a set is collapsed; it grows as Settings / Advanced Curve Fit
rows appear).

Observed complete surface in NX 2606:

* **Set 1** and **Set 2** - identical groups.  Each has
  ``Select Face (n)`` backed by :class:`PickComponent` (activate, select,
  deselect, toggle, clear, count, viewport HUD).  The HUD offers the seven
  standard face rules: ``Single Face``, ``Tangent Faces``, ``Adjacent Faces``,
  ``Feature Faces``, ``Body Faces``, ``Region Faces`` and
  ``Tangent Region Faces`` (``INTERSECTION_FACE_RULES``).  Picking the first
  set does not advance to the second automatically: the same picker stays
  active until the Set 2 ``Select Face`` row is clicked.  ``Keep Selected``
  (checkbox, one per set) keeps the picked objects selected.
  ``Specify Plane`` is the alternative object for a set: its icon button
  starts plane definition (status ``Select objects to define plane``), and
  picking a planar face defines the plane in place (the row then carries a
  green tick).  The plane type drop-down shows ``Inferred``.  When neither
  set yields a curve the status bar reports ``No Intersection Curve found``;
  a non-empty result reports ``N Intersection Curves found`` and enables
  OK / Apply.
* **Settings** - folded group.  ``Associative`` (on by default),
  ``Advanced Curve Fit`` (off) and ``Distance Tolerance`` (``0.010 mm``).
  With ``Advanced Curve Fit`` checked the direct Distance Tolerance row is
  replaced by ``Method`` plus the method's own fields:
  ``Degree and Segments`` (Degree 7, Segments 1),
  ``Degree and Tolerance`` (Degree 7, Distance Tolerance 0.010 mm) and
  ``Auto Fit`` (Minimum Degree 5, Maximum Degree 7, Maximum Segments 1,
  Distance Tolerance 0.010 mm).  ``INTERSECTION_FIT_METHODS`` lists the three
  methods.  A non-numeric Distance Tolerance is rejected inline: the status
  bar reads ``Distance Tolerance: Incorrect entry ('abc')``.
* **Preview** - check box (on).  OK and Apply are greyed out while no
  intersection curves exist (or a value is invalid), and enabled once curves
  are found.
* **Footer** - ``OK`` closes and creates the feature, ``Apply`` creates the
  feature and keeps the dialog open (selections stay in place), ``Cancel``
  closes without creating.
* **Title bar** - gear menu with ``Intersection Curve (Less)`` /
  ``Intersection Curve (More)`` (Less hides the Settings group and the
  Specify Plane rows), ``Hide Collapsed Groups``, ``Save Favorite`` (disabled
  until a favourite exists), ``Save Favorite As...`` (the dialog collapses
  and the status bar asks ``Enter new favorite name``), ``Collapse Dialog``,
  ``Reset`` and ``Help`` (F1); plus the Help ``?`` and Close ``X`` icons.
* **Undo** - ``Ctrl+Z`` removes the created feature in one step.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .block import BlockFold
from .cylinder import CylinderCheck, CylinderMenu
from .pick import PickComponent, PickHud
from .trim import (
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimValue,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "INTERSECTION_CURVE_TITLE",
    "INTERSECTION_FACE_RULES",
    "INTERSECTION_FIT_METHODS",
    "INTERSECTION_GEAR_ITEMS",
    "IntersectionCurveDialog",
    "IntersectionCurveMenu",
    "IntersectionCurveCheck",
    "IntersectionCurveSettings",
    "IntersectionDialogOptions",
    "IntersectionFace",
    "IntersectionFaceHud",
    "IntersectionFavoriteDialog",
    "IntersectionFooter",
    "IntersectionPlane",
    "IntersectionSet",
]

INTERSECTION_CURVE_TITLE = "Intersection Curve"

#: Face rules offered by the viewport HUD of either Select Face picker
#: (NX 2606 order, observed).
INTERSECTION_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: Advanced Curve Fit -> Method choices.
INTERSECTION_FIT_METHODS = (
    "Degree and Segments",
    "Degree and Tolerance",
    "Auto Fit",
)

#: Rows of the title-bar gear menu (observed in NX 2606).
INTERSECTION_GEAR_ITEMS = (
    "Intersection Curve (Less)",
    "Intersection Curve (More)",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


class IntersectionCurveMenu(CylinderMenu):
    """A popup menu opened from the Intersection Curve dialog."""


class IntersectionFavoriteDialog(TrimFavoriteDialog):
    """The Save Favorite As prompt opened from the gear menu."""


class IntersectionFooter(TrimFooter):
    """Footer: OK, Apply, Cancel."""


class IntersectionCurveCheck(CylinderCheck):
    """A check box in the Intersection Curve dialog (teal check box style)."""


class IntersectionFaceHud(PickHud):
    """The Intersection Curve face-picker HUD (seven standard face rules)."""

    def _family(self, name: str) -> tuple[str, ...]:
        return INTERSECTION_FACE_RULES


class IntersectionFace(PickComponent):
    """One ``Select Face (n)`` row of a set.

    The dialog has two rows with the same label; ``occurrence`` selects which
    one (0 for Set 1, 1 for Set 2).
    """

    def __init__(self, dialog: "IntersectionCurveDialog", occurrence: int = 0
                 ) -> None:
        super().__init__(dialog.op, "Select Face", window=dialog.window)
        self.dialog = dialog
        self.occurrence = occurrence

    def row(self, *, full_screen: bool | None = None) -> "OcrLine":
        rows = self.rows(full_screen=full_screen)
        if len(rows) <= self.occurrence:
            raise LookupError(
                "Select Face row %d not found; visible rows: %s"
                % (self.occurrence, [line.text.strip() for line in rows]))
        return rows[self.occurrence]

    def hud(self) -> IntersectionFaceHud:
        return IntersectionFaceHud(self)

    def pick(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Activate this set's picker, click (x, y) and return the count."""
        return self.select_at(x, y, settle=settle)

    def clear(self, *, point: tuple[int, int] | None = None) -> int:
        """Clear this set's picked faces (click empty viewport space)."""
        if point is not None:
            return super().clear(point=point)
        return super().clear()


class IntersectionPlane:
    """The ``Specify Plane`` row of one set.

    Clicking the plane icon at the right end of the row starts plane
    definition (viewport HUD, status ``Select objects to define plane``).
    Picking a planar face then defines the plane in place.
    """

    def __init__(self, dialog: "IntersectionCurveDialog",
                 occurrence: int = 0) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.occurrence = occurrence

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.dialog.read_lines() if lines is None else list(lines)
        rows = [line for line in source
                if _label_key(line.text) == "specifyplane"]
        rows.sort(key=lambda item: (item.y, item.x))
        if len(rows) <= self.occurrence:
            raise LookupError("Specify Plane row %d not visible" % self.occurrence)
        return rows[self.occurrence]

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        """Start plane definition for this set through the row's icon."""
        row = self.line()
        window = self.dialog.window
        window.focus()
        # The plane icon button sits at the right end of the row (x + 270 on
        # the 322 px wide dialog).
        self.op.click(window.rect.x + 270, row.center[1])
        self.op.wait(1.2)

    def pick_at(self, x: int, y: int, *, settle: float = 1.5) -> None:
        """Activate plane definition and pick the defining object at (x, y)."""
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(settle)


class IntersectionSet:
    """One of the two sets: Select Face picker, Specify Plane, Keep Selected."""

    def __init__(self, dialog: "IntersectionCurveDialog", name: str,
                 occurrence: int) -> None:
        self.dialog = dialog
        self.name = name
        self.occurrence = occurrence
        self.op = dialog.op
        self.face = IntersectionFace(dialog, occurrence)
        self.plane = IntersectionPlane(dialog, occurrence)
        self.keep_selected = IntersectionCurveCheck(
            dialog, "Keep Selected", occurrence=occurrence)

    def count(self) -> int:
        return self.face.count()

    def is_set(self) -> bool:
        return self.face.is_set()

    def pick(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.face.pick(x, y, settle=settle)

    def clear(self) -> int:
        return self.face.clear()

    def rule(self) -> str | None:
        return self.face.rule()

    def set_rule(self, name: str) -> str:
        return self.face.set_rule(name)

    def keep_selected_checked(self) -> bool:
        return self.keep_selected.checked()

    def set_keep_selected(self, checked: bool) -> None:
        self.keep_selected.set_checked(checked)

    def set_plane_at(self, x: int, y: int, *, settle: float = 1.5) -> None:
        self.plane.pick_at(x, y, settle=settle)


class IntersectionCurveSettings:
    """The Settings group (Associative, Advanced Curve Fit, Distance Tolerance...)."""

    def __init__(self, dialog: "IntersectionCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Settings",
            ("Associative", "Advanced Curve Fit", "Distance Tolerance",
             "Method", "Degree", "Segments", "Minimum Degree",
             "Maximum Degree", "Maximum Segments"))
        self.associative = IntersectionCurveCheck(dialog, "Associative")
        self.advanced_curve_fit = IntersectionCurveCheck(
            dialog, "Advanced Curve Fit")
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")
        self.method = TrimChoice(dialog, "Method", INTERSECTION_FIT_METHODS)
        self.degree = TrimValue(dialog, "Degree")
        self.segments = TrimValue(dialog, "Segments")
        self.minimum_degree = TrimValue(dialog, "Minimum Degree")
        self.maximum_degree = TrimValue(dialog, "Maximum Degree")
        self.maximum_segments = TrimValue(dialog, "Maximum Segments")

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
        self.fold.expand()
        self.associative.set_checked(checked)

    def advanced_curve_fit_checked(self) -> bool | None:
        return self._state(self.advanced_curve_fit)

    def set_advanced_curve_fit(self, checked: bool) -> None:
        self.fold.expand()
        self.advanced_curve_fit.set_checked(checked)
        self.op.wait(0.5)

    def tolerance_value(self) -> float | None:
        return self._value(self.distance_tolerance)

    def set_distance_tolerance(self, value: float | int | str) -> None:
        self.fold.expand()
        self.distance_tolerance.set(value)

    #: Alias matching the observed NX row name.
    distance_tolerance_value = tolerance_value
    set_tolerance = set_distance_tolerance

    def method_mode(self) -> str | None:
        try:
            return self.method.mode()
        except LookupError:
            return None

    def set_method(self, mode: str) -> str:
        self.fold.expand()
        canonical = _canonical(str(mode), INTERSECTION_FIT_METHODS)
        if canonical is None:
            raise ValueError("unknown Method value: %r" % mode)
        if self.method_mode() != canonical:
            self.method.set_mode(canonical)
            self.op.wait(0.6)
        return canonical

    def degree_value(self) -> float | None:
        return self._value(self.degree)

    def set_degree(self, value: float | int | str) -> None:
        self.fold.expand()
        self.degree.set(value)

    def segments_value(self) -> float | None:
        return self._value(self.segments)

    def set_segments(self, value: float | int | str) -> None:
        self.fold.expand()
        self.segments.set(value)

    def minimum_degree_value(self) -> float | None:
        return self._value(self.minimum_degree)

    def set_minimum_degree(self, value: float | int | str) -> None:
        self.fold.expand()
        self.minimum_degree.set(value)

    def maximum_degree_value(self) -> float | None:
        return self._value(self.maximum_degree)

    def set_maximum_degree(self, value: float | int | str) -> None:
        self.fold.expand()
        self.maximum_degree.set(value)

    def maximum_segments_value(self) -> float | None:
        return self._value(self.maximum_segments)

    def set_maximum_segments(self, value: float | int | str) -> None:
        self.fold.expand()
        self.maximum_segments.set(value)

    def values(self) -> dict[str, object]:
        return {
            "associative": self.associative_checked(),
            "advanced_curve_fit": self.advanced_curve_fit_checked(),
            "tolerance": self.tolerance_value(),
            "method": self.method_mode(),
            "degree": self.degree_value(),
            "segments": self.segments_value(),
            "minimum_degree": self.minimum_degree_value(),
            "maximum_degree": self.maximum_degree_value(),
            "maximum_segments": self.maximum_segments_value(),
        }


class IntersectionDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Help / Close, Less / More style and Reset."""

    def open_menu(self) -> IntersectionCurveMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in INTERSECTION_GEAR_ITEMS}
        known.update({"savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 330
                 and window.rect.y + 18 <= item.y <= window.rect.y + 320
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Intersection Curve Dialog Options menu did not open")
        return IntersectionCurveMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "specifyplane" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Intersection Curve dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Intersection Curve (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> "IntersectionCurveDialog":
        self.open_menu().choose("Save Favorite As")
        self.op.wait(0.8)
        self.dialog.refresh()
        return self.dialog


class IntersectionCurveDialog:
    """The whole NX Intersection Curve dialog and its group objects."""

    TITLE = INTERSECTION_CURVE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.set1 = IntersectionSet(self, "Set 1", 0)
        self.set2 = IntersectionSet(self, "Set 2", 1)
        self.settings = IntersectionCurveSettings(self)
        self.preview = IntersectionCurveCheck(self, "Preview")
        self.footer = IntersectionFooter(self)
        self.dialog_options = IntersectionDialogOptions(self)

    @staticmethod
    def _dialog_windows() -> list[Window]:
        return [w for w in windows()
                if w.process == "ugraf.exe"
                and w.title.strip() == INTERSECTION_CURVE_TITLE
                and w.rect.width > 300]

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0
             ) -> "IntersectionCurveDialog":
        """Return the open Intersection Curve dialog, opening the command if needed.

        The command lives on the Curve ribbon tab (Derived group, Intersection
        Curve).  Command-search rows for this command do not activate reliably
        in NX 2606, so the ribbon button is used.
        """
        existing = cls._dialog_windows()
        if not existing:
            op.focus()
            main = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and "Designcenter Modeling" in w.title), None)
            if main is None:
                raise RuntimeError("no Designcenter Modeling window")
            tabs = op.ocr(region=(main.rect.x, main.rect.y + 30, 800, 40))
            tab = next((line for line in tabs
                        if _label_key(line.text) == "curve"), None)
            if tab is not None:
                op.click(*tab.center)
                op.wait(0.8)
            op.click(main.rect.x + 608, main.rect.y + 100)
            deadline = time.time() + max(timeout, 5.0)
            while time.time() < deadline:
                existing = cls._dialog_windows()
                if existing:
                    break
                time.sleep(0.25)
            if not existing:
                raise RuntimeError("Intersection Curve dialog did not appear")
        existing[0].focus()
        op.wait(0.6)
        return cls(op, existing[0])

    def exists(self) -> bool:
        return bool(self._dialog_windows())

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
            raise LookupError("Intersection Curve label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()
