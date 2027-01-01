"""Objects for the NX 2606 **Curve on Surface** dialog.

The command is reached from the **Curve** ribbon tab -> **Base** group ->
**Curve on Surface** (Ctrl+Space search of the same name also lists it under
Commands once the search results have loaded).  It opens the docked *Curve on
Surface* window on the right edge (322 px wide)::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    cos = op.open_curve_on_surface()
    cos.face.select_at(1000, 650)          # pick the sphere face
    cos.face.keep_selected.set_checked(...) # Keep Selected
    cos.face.hud().set_rule("Single Face")
    cos.points.select_at(900, 620)         # Specify Points (0) -> (1)
    cos.points.add(960, 540); cos.points.add(1040, 480)
    cos.settings.expand()
    cos.settings.advanced_curve_fit.enable()
    cos.settings.method.set_mode("Auto Fit")
    cos.settings.minimum_degree.set(5)
    cos.settings.maximum_degree.set(7)
    cos.settings.maximum_segments.set(3)
    cos.footer.ok()

All automation is real mouse/keyboard input; the dialog is read with OCR and
pixels.  No NX SDK is used.

Dialog layout (NX 2606, 1832x1026 desktop, right-docked 322 px window):

* **Title bar** - gear (``Dialog Options``) at the left edge, the dialog title
  (retitled to the favorite name after ``Save Favorite As``), Undo (``↺``),
  Help (``?``) and Close (``X``).
* **Header dropdown** - ``Spline`` (the command family: ``Spline``, ``Line``,
  ``Arc/Circle``, ``Show Shortcuts``), with the tooltip *Creates a spline on
  face through specified points.*
* **Face** - ``Select Face (n)`` and the ``Keep Selected`` check box.  The
  viewport HUD of an active face row shows a rule combo with ten rules
  (``Single Face`` ... ``Slot Faces``), a ``...`` Options window (``Chain
  Between`` / ``Tangent Angle (Degrees)``) and the face-filter icons.
* **Spline Constraints** - ``Specify Points (n)``, ``Closed``, the
  ``Inferred Constraint Settings`` fold (``Surface Constraint Direction``:
  ``Isoparametric`` / ``Sectional``; ``Fix Tangent Direction``), and the
  ``Surface Parameter Direction`` fold (``Reverse U``, ``Reverse V``,
  ``Switch U/V``).
* **Settings** - ``Advanced Curve Fit`` reveals ``Method`` with three modes:
  ``Degree and Segments`` (Degree, Segments), ``Degree and Tolerance``
  (Degree) and ``Auto Fit`` (Minimum Degree, Maximum Degree, Maximum
  Segments); plus ``Distance Tolerance`` and ``Angle Tolerance``.
* **Microposition** - the ``Rate: n%`` check box and a slider whose drag
  changes the percentage (observed 2 % / 10 % / 25 % / 100 %).
* **Footer** - ``OK`` (creates the feature and closes), ``Apply`` (creates the
  feature and keeps the dialog open with the current picks), ``Cancel``
  (closes without creating).
* **Point context menu** (right-click a placed point) - endpoints offer
  ``Select from List...``, ``Infer G1``, ``Infer G2``, ``Specify Tangent
  Magnitude``, ``Switch to Isoparametric Constraint`` /
  ``Switch to Sectional Constraint``, ``Delete G1``, ``Delete G2`` and
  ``Delete Point``; interior points only offer ``Select from List...`` and
  ``Delete Point``.  A placed point shows the ``G1 | G2`` quick popup.
* **Alerts** - e.g. *Closed curve does not support tangent and curvature
  constraints.*, *Distance Tolerance must be greater than or equal to
  1e-05.*, *Degree must be between 1 and 24.*, *Curve on surface is out of
  tolerance*, *Cannot delete any point otherwise curve cannot survive*.
* **Gear menu** - ``Curve on Surface (Less)`` / ``(More)``, ``Hide/Show
  Collapsed Groups``, ``Save Favorite``, ``Save Favorite As...``,
  ``Collapse Dialog`` / ``Expand Dialog``, ``Reset`` and ``Help`` (F1).
"""

from __future__ import annotations

import os
import re
import tempfile
import time
from typing import TYPE_CHECKING, Sequence

from .block import BlockFold
from .cylinder import CylinderMenu
from .pick import PickComponent, PickHud, PickOptionsDialog, _rule_key
from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimValue,
    _canonical,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - type checkers only
    from .operator import NXOperator, OcrLine

__all__ = [
    "CURVE_ON_SURFACE_TITLE",
    "CURVE_ON_SURFACE_FACE_RULES",
    "CURVE_ON_SURFACE_CONSTRAINT_DIRECTIONS",
    "CURVE_ON_SURFACE_FIT_METHODS",
    "CURVE_ON_SURFACE_GEAR_ITEMS",
    "CURVE_ON_SURFACE_HEADER_ITEMS",
    "CURVE_ON_SURFACE_POINT_MENU_ITEMS",
    "CURVE_ON_SURFACE_ALERTS",
    "CurveOnSurfaceDialog",
    "CurveOnSurfaceMenu",
    "CurveOnSurfaceFace",
    "CurveOnSurfaceFaceHud",
    "CurveOnSurfaceHudOptions",
    "CurveOnSurfacePoints",
    "CurveOnSurfaceCheck",
    "CurveOnSurfaceInferred",
    "CurveOnSurfaceParameterDirection",
    "CurveOnSurfaceSettings",
    "CurveOnSurfaceMethod",
    "CurveOnSurfaceMicroposition",
    "CurveOnSurfaceFooter",
    "CurveOnSurfaceFavoriteDialog",
    "CurveOnSurfaceDialogOptions",
    "CurveOnSurfaceHeader",
    "CurveOnSurfacePointMenu",
    "CurveOnSurfaceContextMenu",
    "open_curve_on_surface",
]

CURVE_ON_SURFACE_TITLE = "Curve on Surface"

#: Face picker rules observed in the Curve on Surface HUD (ten rules).
CURVE_ON_SURFACE_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
    "Boss or Pocket Faces",
    "Rib Faces",
    "Slot Faces",
)

#: ``Surface Constraint Direction`` radio choices.
CURVE_ON_SURFACE_CONSTRAINT_DIRECTIONS = ("Isoparametric", "Sectional")

#: ``Advanced Curve Fit`` -> ``Method`` choices.
CURVE_ON_SURFACE_FIT_METHODS = (
    "Degree and Segments",
    "Degree and Tolerance",
    "Auto Fit",
)

#: The command family of the header dropdown.
CURVE_ON_SURFACE_HEADER_ITEMS = (
    "Spline", "Line", "Arc/Circle", "Show Shortcuts",
)

#: Title-bar gear menu items (observed in NX 2606).
CURVE_ON_SURFACE_GEAR_ITEMS = (
    "Curve on Surface (Less)",
    "Curve on Surface (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Expand Dialog",
    "Reset",
    "Help",
    "Help (F1)",
)

#: Point context-menu items; endpoints and interior points expose subsets.
CURVE_ON_SURFACE_POINT_MENU_ITEMS = (
    "Select from List...",
    "Infer G1",
    "Infer G2",
    "Specify Tangent Magnitude",
    "Switch to Isoparametric Constraint",
    "Switch to Sectional Constraint",
    "Delete G1",
    "Delete G2",
    "Delete Point",
)

#: Alert texts observed in the Alerts panel / Alert Dialog window.
CURVE_ON_SURFACE_ALERTS = (
    "Closed curve does not support tangent and curvature constraints.",
    "Distance Tolerance must be greater than or equal to 1e-05.",
    "Degree must be between 1 and 24.",
    "Curve on surface is out of tolerance",
    "Cannot delete any point otherwise curve cannot survive",
)

_CHECK_CHARS = ("√", "✓", "✔", "☑", "■", "●", "◉")
_TEAL = lambda r, g, b: r < 70 and 85 <= g <= 165 and 105 <= b <= 195  # noqa: E731


def _mouse_key(text: str) -> str:
    return _menu_key(text).lower()


def _point_menu_name(text: str) -> str | None:
    key = _mouse_key(text)
    if "fromlist" in key:
        return "Select from List..."
    if key.startswith("inferg1"):
        return "Infer G1"
    if key.startswith("inferg2"):
        return "Infer G2"
    if "tangentmagnitude" in key and "specify" in key:
        return "Specify Tangent Magnitude"
    if "switchtoisoparametric" in key:
        return "Switch to Isoparametric Constraint"
    if "switchtosectional" in key:
        return "Switch to Sectional Constraint"
    if key.startswith("deleteg1"):
        return "Delete G1"
    if key.startswith("deleteg2"):
        return "Delete G2"
    if "deletepoint" in key:
        return "Delete Point"
    return None


def _small_windows(op: "NXOperator", *, min_width: int = 60,
                   max_width: int = 420, min_height: int = 20,
                   max_height: int = 420) -> list[Window]:
    return [w for w in windows()
            if getattr(w, "process", "") == "ugraf.exe"
            and min_width <= w.rect.width <= max_width
            and min_height <= w.rect.height <= max_height]


def _checkbox_checked_pixels(op: "NXOperator", window: Window,
                             line: "OcrLine") -> bool:
    """Read the *interior* of the check box left of ``line``.

    NX 2606 draws the box border in the same teal as a check mark, so scanning
    the whole box (border included) always reports "checked".  Only the
    interior pixels (x-13 .. x-2, 3 px inside the glyph top/bottom) tell the
    two states apart.
    """
    if any(ch in line.text for ch in _CHECK_CHARS):
        return True
    rect = window.rect
    shot = None
    try:
        shot = op.screenshot(window=window)
    except Exception:
        shot = None

    def pixel(x: int, y: int) -> tuple[int, int, int] | None:
        try:
            if shot is not None:
                return shot.pixel(x - shot.rect.x, y - shot.rect.y)
            return op.pixel(x, y)
        except Exception:
            return None

    # OCR x is unreliable for this checkbox: an unchecked "Closed" starts at
    # the label (x=1260, box at 1245..1259), while the checked label may be
    # read as "cloed" starting at the box itself (x=1244).  Locate the box by
    # its two vertical borders plus the horizontal top/bottom borders.
    height = int(line.height)
    top_scan, bottom_scan = int(line.y) + 1, int(line.y + height) - 1
    dark_columns: list[int] = []
    for x in range(max(rect.x + 2, int(line.x) - 32),
                   min(rect.x + rect.width - 2, int(line.x) + 42)):
        count = 0
        for y in range(top_scan, bottom_scan):
            rgb = pixel(x, y)
            if rgb is not None and sum(rgb) < 620:
                count += 1
        if count >= max(6, height - 8):
            dark_columns.append(x)
    groups: list[list[int]] = []
    for x in dark_columns:
        if groups and x - groups[-1][-1] <= 1:
            groups[-1].append(x)
        else:
            groups.append([x])

    def dark_count(y: int, c1: int, c2: int) -> int:
        count = 0
        for x in range(c1, c2 + 1):
            rgb = pixel(x, y)
            if rgb is not None and sum(rgb) < 620:
                count += 1
        return count

    for index in range(len(groups) - 1):
        c1 = groups[index][-1]
        c2 = groups[index + 1][0]
        width = c2 - c1
        if not (8 <= width <= 22):
            continue
        top_row = next((y for y in range(int(line.y), int(line.y) + max(6, height // 2) + 1)
                        if dark_count(y, c1, c2) >= width - 1), None)
        bottom_row = next((y for y in range(int(line.y + height) - 1,
                                            int(line.y) + height // 2 - 1, -1)
                           if dark_count(y, c1, c2) >= width - 1), None)
        if top_row is None or bottom_row is None or bottom_row - top_row < 6:
            continue
        hits = 0
        for y in range(top_row + 2, bottom_row - 1):
            for x in range(c1 + 2, c2 - 1):
                rgb = pixel(x, y)
                if rgb is None:
                    continue
                r, g, b = rgb
                if _TEAL(r, g, b) or (r + g + b) < 480:
                    hits += 1
        return hits >= 3
    return False


def _locate_checkbox(op: "NXOperator", window: Window,
                     line: "OcrLine") -> tuple[int, int, int, int] | None:
    """Return ``(left, right, top, bottom)`` of the box left of ``line``."""
    rect = window.rect
    shot = None
    try:
        shot = op.screenshot(window=window)
    except Exception:
        shot = None

    def pixel(x: int, y: int):
        try:
            if shot is not None:
                return shot.pixel(x - shot.rect.x, y - shot.rect.y)
            return op.pixel(x, y)
        except Exception:
            return None

    height = int(line.height)
    top_scan, bottom_scan = int(line.y) + 1, int(line.y + height) - 1
    dark_columns: list[int] = []
    for x in range(max(rect.x + 2, int(line.x) - 32),
                   min(rect.x + rect.width - 2, int(line.x) + 42)):
        count = 0
        for y in range(top_scan, bottom_scan):
            rgb = pixel(x, y)
            if rgb is not None and sum(rgb) < 620:
                count += 1
        if count >= max(6, height - 8):
            dark_columns.append(x)
    groups: list[list[int]] = []
    for x in dark_columns:
        if groups and x - groups[-1][-1] <= 1:
            groups[-1].append(x)
        else:
            groups.append([x])

    def dark_count(y: int, c1: int, c2: int) -> int:
        count = 0
        for x in range(c1, c2 + 1):
            rgb = pixel(x, y)
            if rgb is not None and sum(rgb) < 620:
                count += 1
        return count

    for index in range(len(groups) - 1):
        c1 = groups[index][-1]
        c2 = groups[index + 1][0]
        width = c2 - c1
        if not (8 <= width <= 22):
            continue
        top_row = next((y for y in range(int(line.y),
                                         int(line.y) + max(6, height // 2) + 1)
                        if dark_count(y, c1, c2) >= width - 1), None)
        bottom_row = next((y for y in range(int(line.y + height) - 1,
                                            int(line.y) + height // 2 - 1, -1)
                           if dark_count(y, c1, c2) >= width - 1), None)
        if top_row is None or bottom_row is None or bottom_row - top_row < 6:
            continue
        return c1, c2, top_row, bottom_row
    return None


def find_curve_on_surface_window(op: "NXOperator", *,
                                 timeout: float = 0.0) -> Window | None:
    """Locate the dialog window, also when a favorite renamed its title."""
    deadline = time.time() + max(0.0, timeout)
    while True:
        for w in windows():
            if getattr(w, "process", "") == "ugraf.exe" \
                    and w.title.strip() == CURVE_ON_SURFACE_TITLE:
                return w
        for w in _small_windows(op, min_width=250, max_width=420,
                                min_height=80):
            try:
                text = " ".join(item.text for item in op.ocr(window=w))
            except Exception:
                continue
            if "Specify Points" in text or "Spline Constraints" in text \
                    or ("Curve on Surface" in text and "Select Face" in text):
                return w
        if time.time() >= deadline:
            return None
        op.wait(0.4)


class CurveOnSurfaceMenu(CylinderMenu):
    """A popup menu opened from the Curve on Surface dialog."""


class CurveOnSurfaceFaceHud(PickHud):
    """The Curve on Surface face-picker HUD (ten rules, plus options)."""

    def _rule_line(self, *, lines=None):
        source = self.op.ocr(full_screen=True) if lines is None else list(lines)
        known = {_rule_key(name) for name in CURVE_ON_SURFACE_FACE_RULES}
        rect = self.component.dialog.window.rect
        matches = []
        for item in source:
            if _rule_key(item.text) not in known:
                continue
            if (rect.x - 5 <= item.x <= rect.x + rect.width + 5
                    and rect.y <= item.y <= rect.y + rect.height):
                continue
            matches.append(item)
        if not matches:
            raise LookupError("Curve on Surface face HUD rule line not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def current(self) -> str | None:
        line = self._rule_line()
        key = _rule_key(line.text)
        return next((name for name in CURVE_ON_SURFACE_FACE_RULES
                     if _rule_key(name) == key), line.text.strip())

    def _family(self, name: str) -> tuple[str, ...]:
        return CURVE_ON_SURFACE_FACE_RULES

    def open_menu(self):
        line = self._rule_line()
        self.op.click(*line.center)
        self.op.wait(1.1)
        known = {_rule_key(name) for name in CURVE_ON_SURFACE_FACE_RULES}
        items = []
        for _attempt in range(3):
            full = self.op.ocr(full_screen=True)
            items = [item for item in full
                     if _rule_key(item.text) in known
                     and line.y + 6 <= item.y <= line.y + 340
                     and line.x - 100 <= item.x <= line.x + 360]
            if len(items) >= 2:
                break
            self.op.wait(0.5)
        items.sort(key=lambda item: (item.y, item.x))
        return items

    def rules(self) -> list[str]:
        """Rule names of the menu, canonicalized (the menu is closed again)."""
        lines = self.open_menu()
        known = {_rule_key(name): name for name in CURVE_ON_SURFACE_FACE_RULES}
        out = [known.get(_rule_key(item.text), item.text.strip())
               for item in lines]
        rect = self.component.dialog.window.rect
        self.op.click(rect.x + 40, rect.y + 12)
        self.op.wait(0.5)
        return out

    def set_rule(self, name: str) -> str:
        """Choose a face rule through the HUD combo and close the menu."""
        canonical = _canonical(str(name), CURVE_ON_SURFACE_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown Curve on Surface face rule: %r" % name)
        if self.current() == canonical:
            return canonical
        line = self._rule_line()
        self.op.click(*line.center)
        self.op.wait(1.1)
        wanted = _rule_key(canonical)
        deadline = time.time() + 3.0
        hit = None
        while time.time() < deadline:
            full = self.op.ocr(full_screen=True)
            hit = next((item for item in full
                        if _rule_key(item.text) == wanted
                        and line.y + 6 <= item.y <= line.y + 340
                        and line.x - 100 <= item.x <= line.x + 360), None)
            if hit is not None:
                break
            self.op.wait(0.4)
        if hit is None:
            raise LookupError("Curve on Surface face rule %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(0.8)
        return canonical

    def options(self) -> "CurveOnSurfaceHudOptions":
        """Open the HUD ``...`` selection Options window."""
        line = self._rule_line()
        self.op.click(line.x + 168, line.y + max(4, line.height // 2))
        window = None
        deadline = time.time() + 8.0
        while time.time() < deadline:
            self.op.wait(0.4)
            window = next((w for w in windows()
                           if getattr(w, "process", "") == "ugraf.exe"
                           and w.title.strip() == "Options"), None)
            if window is not None:
                break
        if window is None:
            raise LookupError("Curve on Surface HUD Options window did not open")
        return CurveOnSurfaceHudOptions(self, window)


class CurveOnSurfaceHudOptions(PickOptionsDialog):
    """HUD Options window: ``Chain Between`` + ``Tangent Angle (Degrees)``."""

    def chain_between_line(self) -> "OcrLine":
        line = next((item for item in self.lines()
                     if "Chain Between" in item.text), None)
        if line is None:
            raise LookupError("Chain Between row not found")
        return line

    def chain_between(self) -> bool:
        line = self.chain_between_line()
        return _checkbox_checked_pixels(self.op, self.window, line)

    def set_chain_between(self, state: bool) -> None:
        if self.chain_between() == bool(state):
            return
        line = self.chain_between_line()
        self.window.focus()
        self.op.click(int(line.x) - 10, int(line.center[1]))
        self.op.wait(0.5)


class CurveOnSurfaceFace(PickComponent):
    """The ``Select Face (n)`` row of the Face group."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        super().__init__(dialog.op, "Select Face", window=dialog.window)
        self.dialog = dialog

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.dialog.find("Select Face", contains=True, lines=lines)

    def hud(self) -> CurveOnSurfaceFaceHud:
        return CurveOnSurfaceFaceHud(self)

    def clear(self, **kwargs):
        kwargs.setdefault("settle", 1.0)
        return super().clear(**kwargs)


class CurveOnSurfacePoints(PickComponent):
    """The ``Specify Points (n)`` row."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        super().__init__(dialog.op, "Specify Points", window=dialog.window)
        self.dialog = dialog

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.dialog.find("Specify Points", contains=True, lines=lines)

    def activate(self) -> None:
        line = self.row()
        self.dialog.window.focus()
        self.op.click(int(line.x) + 30, int(line.center[1]))
        self.op.wait(0.9)

    def add(self, x: int, y: int, *, settle: float = 1.3) -> int:
        """Click a point on the face (the row must already be active)."""
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        return self.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.3) -> int:
        self.activate()
        return self.add(x, y, settle=settle)

    #: alias
    pick = select_at


class CurveOnSurfaceCheck(TrimCheck):
    """A checkbox whose box sits left of its label."""

    def line(self, *, lines=None):
        try:
            return super().line(lines=lines)
        except LookupError:
            # OCR often reads the checked "Closed" label as "cloed"/"cloe"/
            # "cosoed" because the teal check glyph touches the first glyph.
            if str(self.label).strip().lower() == "closed":
                source = self.lines() if lines is None else list(lines)
                for item in sorted(source, key=lambda i: (i.y, i.x)):
                    k = _label_key(item.text)
                    if k.startswith(("clos", "cloe", "clo", "coso")):
                        return item
            raise

    def _checkbox_point(self, line):
        box = _locate_checkbox(self.op, self.window, line)
        if box is not None:
            c1, c2, top, bottom = box
            return (c1 + c2) // 2, (top + bottom) // 2
        rect = self.window.rect
        x = max(rect.x + 5,
                min(int(line.x) - 6, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def checked(self) -> bool:
        return _checkbox_checked_pixels(self.op, self.window, self.line())

    def toggle(self) -> None:
        line = self.line()
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.9)


class CurveOnSurfaceInferred:
    """The ``Inferred Constraint Settings`` fold."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Inferred Constraint Settings",
            ("Surface Constraint Direction", "Isoparametric", "Sectional",
             "Fix Tangent Direction"))
        self.fix_tangent = CurveOnSurfaceCheck(dialog, "Fix Tangent Direction")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        # Click at most once, then wait until the child rows are readable;
        # BlockFold.expand() re-checks with a fresh OCR pass and could click a
        # second time (closing the fold) when NX is slow to repaint.
        if self.fold.expanded():
            return
        self.fold.click()
        deadline = time.time() + 3.0
        while time.time() < deadline:
            if self.fold.expanded():
                return
            self.op.wait(0.35)

    def collapse(self) -> None:
        self.fold.collapse()

    def _row(self) -> "OcrLine":
        for name in ("Isoparametric", "Sectional"):
            for line in self.dialog.read_lines():
                if _label_key(name) in _label_key(line.text):
                    return line
        raise LookupError("Surface Constraint Direction radio row not found")

    def _selected(self, offset: int) -> bool:
        rect = self.dialog.window.rect
        line = self._row()
        x = rect.x + offset
        y = int(line.center[1])
        try:
            r, g, b = self.op.pixel(x, y)
            return (r + g + b) < 540
        except Exception:
            return False

    def direction(self) -> str:
        """Return the selected Surface Constraint Direction radio."""
        if self._selected(25):
            return "Isoparametric"
        if self._selected(139):
            return "Sectional"
        return "Sectional"

    def set_direction(self, name: str) -> str:
        canonical = _canonical(str(name),
                               CURVE_ON_SURFACE_CONSTRAINT_DIRECTIONS)
        if canonical is None:
            raise ValueError("unknown Surface Constraint Direction: %r" % name)
        if self.direction() == canonical:
            return canonical
        self.expand()
        rect = self.dialog.window.rect
        line = self._row()
        offset = 25 if canonical == "Isoparametric" else 139
        self.dialog.window.focus()
        self.op.click(rect.x + offset, int(line.center[1]))
        self.op.wait(0.8)
        return canonical

    def fix_tangent_checked(self) -> bool:
        return self.fix_tangent.checked()

    def set_fix_tangent(self, state: bool) -> None:
        self.expand()
        self.fix_tangent.set_checked(state)


class CurveOnSurfaceParameterDirection:
    """The ``Surface Parameter Direction`` fold: Reverse U / Reverse V / Switch U/V."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Surface Parameter Direction",
            ("Reverse U", "Reverse V", "Switch U/V"))

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        # Click at most once, then wait until the child rows are readable;
        # BlockFold.expand() re-checks with a fresh OCR pass and could click a
        # second time (closing the fold) when NX is slow to repaint.
        if self.fold.expanded():
            return
        self.fold.click()
        deadline = time.time() + 3.0
        while time.time() < deadline:
            if self.fold.expanded():
                return
            self.op.wait(0.35)

    def collapse(self) -> None:
        self.fold.collapse()

    def reverse_u(self) -> None:
        self.expand()
        line = self.dialog.find("Reverse U", contains=True)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def reverse_v(self) -> None:
        self.expand()
        lines = self.dialog.read_lines()
        ru = next((item for item in lines if "Reverse U" in item.text), None)
        rv = next((item for item in lines
                   if _label_key(item.text).startswith("reverse")
                   and "u" not in _label_key(item.text)[:9]
                   and (ru is None or item.x > ru.x + 30)), None)
        if rv is None:
            raise LookupError("Reverse V button not found")
        self.dialog.window.focus()
        self.op.click(*rv.center)
        self.op.wait(0.7)

    def switch_uv(self) -> None:
        self.expand()
        line = self.dialog.find("Switch U/V", contains=True)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)


class CurveOnSurfaceMethod:
    """The ``Advanced Curve Fit`` -> ``Method`` dropdown."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _line(self) -> "OcrLine":
        return self.dialog.find("Method")

    def _popup(self) -> list["OcrLine"]:
        for w in windows():
            if getattr(w, "process", "") != "ugraf.exe":
                continue
            if w.title.strip() not in ("", "CONTEXT_MENU@@::NO_NAME"):
                continue
            if not (100 < w.rect.width < 400 and 30 < w.rect.height < 400):
                continue
            try:
                lines = self.op.ocr(window=w)
            except Exception:
                continue
            if any(_label_key(item.text) in
                   {_label_key(name) for name in CURVE_ON_SURFACE_FIT_METHODS}
                   for item in lines):
                return lines
        return []

    def open_menu(self) -> list["OcrLine"]:
        line = self._line()
        self.dialog.window.focus()
        lines = self.dialog.read_lines()
        candidates = [item for item in lines
                      if abs(item.y - line.y) <= 10
                      and item.x > line.x + line.width + 5]
        x = int(candidates[0].center[0]) if candidates else int(line.x) + 190
        self.op.click(x, int(line.center[1]))
        deadline = time.time() + 4.0
        while time.time() < deadline:
            self.op.wait(0.4)
            popup = self._popup()
            if popup:
                return popup
        raise LookupError("Advanced Curve Fit Method menu did not open")

    def items(self) -> list[str]:
        lines = self.open_menu()
        known = {_label_key(name): name for name in CURVE_ON_SURFACE_FIT_METHODS}
        out = [known.get(_label_key(item.text), item.text.strip())
               for item in lines
               if _label_key(item.text) in known]
        self._close_menu()
        return out

    def _close_menu(self) -> None:
        rect = self.dialog.window.rect
        self.op.click(rect.x + 40, rect.y + 12)
        self.op.wait(0.4)

    def value(self) -> str | None:
        lines = self.dialog.read_lines()
        line = next((item for item in lines
                     if _label_key(item.text) == _label_key("Method")), None)
        if line is None:
            return None
        candidates = [item for item in lines
                      if abs(item.y - line.y) <= 10 and item.x > line.x + 50]
        for item in candidates:
            key = _label_key(item.text)
            for name in CURVE_ON_SURFACE_FIT_METHODS:
                target = _label_key(name)
                if key and (target.startswith(key[:12]) or key in target):
                    return name
        keys = {_label_key(item.text) for item in lines}
        if "minimumdegree" in keys or "maximumdegree" in keys:
            return "Auto Fit"
        if "segments" in keys:
            return "Degree and Segments"
        if "degree" in keys and "distancetolerance" in keys:
            return "Degree and Tolerance"
        return None

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), CURVE_ON_SURFACE_FIT_METHODS)
        if canonical is None:
            raise ValueError("unknown Advanced Curve Fit method: %r" % name)
        lines = self.open_menu()
        wanted = _label_key(canonical)
        hit = next((item for item in lines
                    if _label_key(item.text) == wanted), None)
        if hit is None:
            self._close_menu()
            raise LookupError("Advanced Curve Fit method %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(0.8)
        # Wait until the fields of the chosen mode are readable.
        required = {
            "Degree and Segments": ("Degree", "Segments"),
            "Degree and Tolerance": ("Degree",),
            "Auto Fit": ("Minimum Degree", "Maximum Degree",
                         "Maximum Segments"),
        }.get(canonical, ())
        deadline = time.time() + 4.0
        while time.time() < deadline:
            self.op.wait(0.3)
            keys = {_label_key(item.text)
                    for item in self.dialog.read_lines()}
            if all(_label_key(name) in keys for name in required):
                break
        return canonical

    set = set_mode


class CurveOnSurfaceSettings:
    """The ``Settings`` fold: Advanced Curve Fit and the tolerances."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Settings",
            ("Advanced Curve Fit", "Method", "Degree", "Segments",
             "Minimum Degree", "Maximum Degree", "Maximum Segments",
             "Distance Tolerance", "Angle Tolerance"))
        self.advanced_curve_fit = CurveOnSurfaceCheck(
            dialog, "Advanced Curve Fit")
        self.method = CurveOnSurfaceMethod(dialog)
        self.degree = TrimValue(dialog, "Degree")
        self.segments = TrimValue(dialog, "Segments")
        self.minimum_degree = TrimValue(dialog, "Minimum Degree")
        self.maximum_degree = TrimValue(dialog, "Maximum Degree")
        self.maximum_segments = TrimValue(dialog, "Maximum Segments")
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")
        self.angle_tolerance = TrimValue(dialog, "Angle Tolerance")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        # Click at most once, then wait until the child rows are readable;
        # BlockFold.expand() re-checks with a fresh OCR pass and could click a
        # second time (closing the fold) when NX is slow to repaint.
        if self.fold.expanded():
            return
        self.fold.click()
        deadline = time.time() + 3.0
        while time.time() < deadline:
            if self.fold.expanded():
                return
            self.op.wait(0.35)

    def collapse(self) -> None:
        self.fold.collapse()

    def advanced_curve_fit_checked(self) -> bool:
        return self.advanced_curve_fit.checked()

    def set_advanced_curve_fit(self, state: bool) -> None:
        self.expand()
        self.advanced_curve_fit.set_checked(state)
        self.op.wait(1.2)

    def _safe(self, field: TrimValue) -> float | None:
        try:
            return field.value()
        except LookupError:
            return None

    def values(self) -> dict[str, float | None]:
        return {
            "degree": self._safe(self.degree),
            "segments": self._safe(self.segments),
            "minimum_degree": self._safe(self.minimum_degree),
            "maximum_degree": self._safe(self.maximum_degree),
            "maximum_segments": self._safe(self.maximum_segments),
            "distance_tolerance": self._safe(self.distance_tolerance),
            "angle_tolerance": self._safe(self.angle_tolerance),
        }

    def set_degree(self, value) -> None:
        self.expand()
        self.degree.set(value)

    def set_segments(self, value) -> None:
        self.expand()
        self.segments.set(value)

    def set_minimum_degree(self, value) -> None:
        self.expand()
        self.minimum_degree.set(value)

    def set_maximum_degree(self, value) -> None:
        self.expand()
        self.maximum_degree.set(value)

    def set_maximum_segments(self, value) -> None:
        self.expand()
        self.maximum_segments.set(value)

    def set_distance_tolerance(self, value) -> None:
        self.expand()
        self.distance_tolerance.set(value)

    def set_angle_tolerance(self, value) -> None:
        self.expand()
        self.angle_tolerance.set(value)


class CurveOnSurfaceMicroposition:
    """The ``Microposition`` fold: Rate check box + slider."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(dialog, "Microposition", ("Rate:", "Rate"))

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        # Click at most once, then wait until the child rows are readable;
        # BlockFold.expand() re-checks with a fresh OCR pass and could click a
        # second time (closing the fold) when NX is slow to repaint.
        if self.fold.expanded():
            return
        self.fold.click()
        deadline = time.time() + 3.0
        while time.time() < deadline:
            if self.fold.expanded():
                return
            self.op.wait(0.35)

    def collapse(self) -> None:
        self.fold.collapse()

    def rate_line(self) -> "OcrLine":
        return self.dialog.find("Rate", contains=True)

    def rate(self) -> float | None:
        text = self.rate_line().text
        match = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
        return float(match.group(1)) if match else None

    def rate_checked(self) -> bool:
        line = self.rate_line()
        return _checkbox_checked_pixels(self.op, self.dialog.window, line)

    def toggle_rate(self) -> None:
        line = self.rate_line()
        self.dialog.window.focus()
        box = _locate_checkbox(self.op, self.dialog.window, line)
        if box is not None:
            c1, c2, top, bottom = box
            self.op.click((c1 + c2) // 2, (top + bottom) // 2)
        else:
            self.op.click(int(line.x) - 6, int(line.center[1]))
        self.op.wait(0.9)

    def handle_x(self) -> int:
        """X of the teal slider handle, found from a screenshot."""
        line = self.rate_line()
        y = int(line.center[1])
        rect = self.dialog.window.rect
        path = os.path.join(tempfile.gettempdir(), "nxoperator_cos_slider.png")
        shot = self.op.screenshot_full(path)
        xs = []
        for x in range(rect.x + 130, rect.x + rect.width - 5):
            try:
                r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
            except Exception:
                continue
            if _TEAL(r, g, b):
                xs.append(x)
        if not xs:
            raise LookupError("Microposition slider handle not found")
        return int(sum(xs) // len(xs))

    def drag(self, dx: int, *, settle: float = 1.2) -> float | None:
        line = self.rate_line()
        y = int(line.center[1])
        start = self.handle_x()
        self.op.drag(start, y, start + int(dx), y)
        self.op.wait(settle)
        return self.rate()

    def drag_to(self, x: int, *, settle: float = 1.2) -> float | None:
        line = self.rate_line()
        y = int(line.center[1])
        start = self.handle_x()
        self.op.drag(start, y, int(x), y)
        self.op.wait(settle)
        return self.rate()

    def set_rate_by_drag(self, percent: float) -> float | None:
        """Drag the handle until the shown Rate reaches ``percent``.

        The slider mapping is not linear (observed 2 / 10 / 25 / 100 % at
        different handle positions), so the method moves the handle in small
        steps and re-reads the label.
        """
        target = float(percent)
        for _ in range(40):
            current = self.rate()
            if current is None or abs(current - target) <= 1.0:
                return current
            delta = target - current
            dx = max(1, min(12, int(round(abs(delta) / 6.0))))
            if delta < 0:
                dx = -dx
            current_after = self.drag(dx, settle=0.9)
            if current_after == current:
                break
        return self.rate()


class CurveOnSurfaceFooter(TrimFooter):
    """Footer: OK / Apply / Cancel."""

    def ok(self) -> None:
        self._button("OK", settle=2.2)

    def apply(self) -> None:
        self._button("Apply", settle=2.2)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.2)


class CurveOnSurfaceFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window (Level / Name / Description)."""

    def lines(self) -> list["OcrLine"]:
        out: list["OcrLine"] = []
        for _attempt in range(4):
            out = self.op.ocr(window=self.window)
            keys = {_label_key(item.text) for item in out}
            if "name" in keys or "level" in keys or "description" in keys:
                return out
            self.op.wait(0.35)
        return out

    def _field_line(self, label: str) -> "OcrLine":
        deadline = time.time() + 3.0
        while True:
            try:
                return super()._field_line(label)
            except LookupError:
                if time.time() >= deadline:
                    raise
                self.window.focus()
                self.op.wait(0.35)

    def _fill(self, label: str, text: str) -> None:
        # This dialog puts each label *above* its input box (Name at y~128,
        # box at y~148..170; Description at y~176, box at y~195..216), while
        # TrimFavoriteDialog clicks on the label row itself - typing there
        # leaks into the NX viewport and can start another command.
        line = self._field_line(label)
        self.window.focus()
        x = int(self.window.rect.x + 150)
        y = int(line.y) + int(line.height) + 10
        self.op.click(x, y)
        self.op.wait(0.3)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(text)
        self.op.wait(0.3)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.2)
        # Saving under an existing name opens a second "Save Favorite As"
        # window (496x115) asking "Do you want to overwrite it?" with Yes/No.
        confirm = next((w for w in windows()
                        if getattr(w, "process", "") == "ugraf.exe"
                        and w.title.strip() == "Save Favorite As"
                        and w.rect.width > 400), None)
        if confirm is not None:
            confirm.focus()
            self.op.wait(0.3)
            yes = next((item for item in self.op.ocr(window=confirm)
                        if item.text.strip() == "Yes"), None)
            if yes is not None:
                self.op.click(*yes.center)
                self.op.wait(1.2)


class CurveOnSurfaceDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Undo, Help and Close."""

    def open_menu(self) -> CurveOnSurfaceMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in CURVE_ON_SURFACE_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite", "savefavoriteas",
                      "collapsedialog", "expanddialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 330
                 and window.rect.y + 18 <= item.y <= window.rect.y + 330
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Curve on Surface Dialog Options menu did not open")
        return CurveOnSurfaceMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if keys & {"inferredconstraintsettings",
                                 "surfaceparameterdirection", "settings",
                                 "microposition"} else "Less"

    def set_style(self, style: str) -> str:
        canonical = _canonical(str(style), ("Less", "More"))
        if canonical is None:
            raise ValueError("unknown Curve on Surface dialog style: %r" % style)
        menu = self.open_menu()
        needle = "(%s)" % canonical.lower()
        hit = next((item for item in menu.items
                    if needle in _label_key(item).lower()), None)
        if hit is not None:
            menu.choose(hit)
        else:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if canonical == "Less" else 58))
        self.op.wait(0.9)
        self.dialog.refresh()
        return canonical

    def save_favorite_as(self) -> CurveOnSurfaceFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(CurveOnSurfaceFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return CurveOnSurfaceFavoriteDialog(self.dialog, win)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def expand(self) -> None:
        if not self.collapsed():
            return
        menu = self.open_menu()
        hit = next((item for item in menu.items
                    if "expanddialog" in _mouse_key(item)), None)
        if hit is not None:
            menu.choose(hit)
        else:
            menu.close()
            self.dialog.window.focus()
            rect = self.dialog.window.rect
            self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.9)
        self.dialog.refresh()

    def undo_titlebar(self) -> None:
        """Click the title-bar Undo arrow (ends picking / clears points)."""
        self._rebind()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 65,
                      window.rect.y + 12)
        self.op.wait(1.0)
        self.dialog.refresh()


class CurveOnSurfaceHeader:
    """The command-family header dropdown (Spline / Line / Arc/Circle / Show Shortcuts)."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def value(self) -> str | None:
        rect = self.dialog.window.rect
        lines = [item for item in self.dialog.read_lines()
                 if rect.y + 30 <= item.y <= rect.y + 60]
        if not lines:
            return None
        line = min(lines, key=lambda item: item.x)
        for name in ("Spline", "Line", "Arc/Circle"):
            if _label_key(name) in _label_key(line.text):
                return name
        return line.text.strip()

    def _menu_window(self) -> Window | None:
        for w in _small_windows(self.op, min_width=180, max_width=380,
                                min_height=40, max_height=320):
            try:
                lines = self.op.ocr(window=w)
            except Exception:
                continue
            keys = {_label_key(item.text) for item in lines}
            if ("spline" in keys and ("showshortcuts" in keys or "line" in keys)
                    and "dialogoptions" not in keys):
                return w
        return None

    def open_menu(self) -> list["OcrLine"]:
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + rect.width - 30, rect.y + 47)
        self.op.wait(1.0)
        win = self._menu_window()
        if win is None:
            self.op.wait(0.6)
            win = self._menu_window()
        if win is None:
            raise LookupError("Curve on Surface header menu did not open")
        self._menu = win
        return self.op.ocr(window=win)

    def close_menu(self) -> None:
        rect = self.dialog.window.rect
        self.op.click(rect.x + 40, rect.y + 12)
        self.op.wait(0.4)

    def items(self) -> list[str]:
        lines = self.open_menu()
        known = {_label_key(name): name for name in CURVE_ON_SURFACE_HEADER_ITEMS}
        out = []
        for item in lines:
            key = _label_key(item.text)
            if key in known and known[key] not in out:
                out.append(known[key])
        self.close_menu()
        return out

    def choose(self, name: str) -> str:
        canonical = _canonical(str(name), CURVE_ON_SURFACE_HEADER_ITEMS)
        if canonical is None:
            raise ValueError("unknown Curve on Surface header item: %r" % name)
        lines = self.open_menu()
        wanted = _label_key(canonical)
        hit = next((item for item in lines
                    if _label_key(item.text) == wanted), None)
        if hit is None:
            self.close_menu()
            raise LookupError("Curve on Surface header item %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(1.2)
        return canonical


class CurveOnSurfaceContextMenu:
    """A point context menu of the Curve on Surface command."""

    def __init__(self, dialog: "CurveOnSurfaceDialog", window: Window,
                 lines: Sequence["OcrLine"]) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window
        self._lines = list(lines)
        self._open = True

    @property
    def raw_items(self) -> list[str]:
        return [item.text.strip() for item in self._lines if item.text.strip()]

    @property
    def items(self) -> list[str]:
        out: list[str] = []
        for item in self._lines:
            name = _point_menu_name(item.text)
            if name is not None and name not in out:
                out.append(name)
        return out

    def _line(self, name: str) -> "OcrLine | None":
        wanted = _canonical(str(name), CURVE_ON_SURFACE_POINT_MENU_ITEMS)
        if wanted is None:
            return None
        return next((item for item in self._lines
                     if _point_menu_name(item.text) == wanted), None)

    def choose(self, name: str) -> str:
        canonical = _canonical(str(name), CURVE_ON_SURFACE_POINT_MENU_ITEMS)
        if canonical is None:
            raise ValueError("unknown point context item: %r" % name)
        hit = self._line(canonical)
        if hit is None:
            raise LookupError("point context item %r not available; visible: %s"
                              % (name, ", ".join(self.raw_items)))
        self.op.click(*hit.center)
        self.op.wait(1.8)
        self._open = False
        return canonical

    def close(self) -> None:
        if self._open:
            rect = self.dialog.window.rect
            self.op.click(rect.x + 40, rect.y + 12)
            self.op.wait(0.5)
            self._open = False


class CurveOnSurfacePointMenu:
    """Opens the context menu of a placed spline point and runs its items."""

    def __init__(self, dialog: "CurveOnSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def open(self, x: int, y: int, *, wait: float = 4.0
             ) -> CurveOnSurfaceContextMenu:
        deadline = time.time() + max(wait, 1.0)
        self.dialog.window.focus()
        self.op.click(int(x), int(y), button="right")
        self.op.wait(0.6)
        while time.time() < deadline:
            for w in windows():
                if getattr(w, "process", "") != "ugraf.exe":
                    continue
                if w.title.strip() in ("Designcenter Modeling",
                                        CURVE_ON_SURFACE_TITLE):
                    continue
                if not (40 < w.rect.height < 360 and 80 < w.rect.width < 320):
                    continue
                try:
                    lines = self.op.ocr(window=w)
                except Exception:
                    continue
                joined = " ".join(item.text for item in lines)
                if any(token in joined for token in
                       ("Infer G1", "Delete Point", "from List", "Seect from List")):
                    return CurveOnSurfaceContextMenu(self.dialog, w, lines)
            self.op.wait(0.3)
        raise LookupError("Curve on Surface point context menu did not open")

    def items(self, x: int, y: int) -> list[str]:
        menu = self.open(x, y)
        try:
            return menu.items
        finally:
            menu.close()

    def choose(self, x: int, y: int, name: str) -> str:
        return self.open(x, y).choose(name)

    def infer_g1(self, x: int, y: int) -> str:
        return self.choose(x, y, "Infer G1")

    def infer_g2(self, x: int, y: int) -> str:
        return self.choose(x, y, "Infer G2")

    def specify_tangent_magnitude(self, x: int, y: int) -> str:
        return self.choose(x, y, "Specify Tangent Magnitude")

    def delete_point(self, x: int, y: int) -> str:
        return self.choose(x, y, "Delete Point")

    def delete_g1(self, x: int, y: int) -> str:
        return self.choose(x, y, "Delete G1")

    def delete_g2(self, x: int, y: int) -> str:
        return self.choose(x, y, "Delete G2")

    def switch_constraint(self, x: int, y: int, *, to: str) -> str:
        canonical = _canonical(str(to), ("Isoparametric", "Sectional"))
        if canonical is None:
            raise ValueError("unknown constraint direction: %r" % to)
        return self.choose(x, y, "Switch to %s Constraint" % canonical)

    def select_from_list(self, x: int, y: int) -> str:
        return self.choose(x, y, "Select from List...")


class CurveOnSurfaceDialog:
    """The whole NX 2606 Curve on Surface dialog and its objects."""

    TITLE = CURVE_ON_SURFACE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        if window is None:
            window = find_curve_on_surface_window(op, timeout=2.0)
            if window is None:
                raise LookupError("Curve on Surface dialog window not found")
        self.window = window
        self.face = CurveOnSurfaceFace(self)
        self.keep_selected = CurveOnSurfaceCheck(self, "Keep Selected")
        self.points = CurveOnSurfacePoints(self)
        self.closed = CurveOnSurfaceCheck(self, "Closed")
        self.inferred = CurveOnSurfaceInferred(self)
        self.direction = CurveOnSurfaceParameterDirection(self)
        self.settings = CurveOnSurfaceSettings(self)
        self.microposition = CurveOnSurfaceMicroposition(self)
        self.footer = CurveOnSurfaceFooter(self)
        self.dialog_options = CurveOnSurfaceDialogOptions(self)
        self.header = CurveOnSurfaceHeader(self)
        self.point_menu = CurveOnSurfacePointMenu(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0
             ) -> "CurveOnSurfaceDialog":
        """Return the open dialog, starting the command when needed."""
        # A HUD Options window temporarily hides the command window; close it
        # first so the dialog can be located again.
        options = next((w for w in windows()
                        if getattr(w, "process", "") == "ugraf.exe"
                        and w.title.strip() == "Options"), None)
        if options is not None:
            options.focus()
            op.wait(0.3)
            close = next((item for item in op.ocr(window=options)
                          if item.text.strip() in ("Close", "Cancel", "OK")), None)
            if close is not None:
                op.click(*close.center)
                op.wait(1.0)
        existing = find_curve_on_surface_window(op)
        if existing is None:
            op.focus()
            op.wait(0.4)
            full = op.ocr(full_screen=True)
            tab = next((line for line in full
                        if line.text.strip() == "Curve"
                        and 25 < line.y < 60), None)
            if tab is None:
                raise LookupError("NX Curve ribbon tab not found")
            op.click(*tab.center)
            op.wait(1.2)
            main = next((w for w in windows()
                         if getattr(w, "process", "") == "ugraf.exe"
                         and "Designcenter Modeling" in w.title), None)
            if main is None:
                raise LookupError("NX Modeling window not found")
            op.click(main.rect.x + 330, main.rect.y + 92)
            existing = find_curve_on_surface_window(
                op, timeout=max(timeout, 8.0))
            if existing is None:
                raise RuntimeError("Curve on Surface dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return find_curve_on_surface_window(self.op) is not None

    def refresh(self) -> None:
        window = find_curve_on_surface_window(self.op, timeout=1.5)
        if window is not None:
            self.window = window
        elif any(getattr(w, "process", "") == "ugraf.exe"
                 and w.title.strip() == "Options" for w in windows()):
            # While the HUD Options window is open NX hides the command window;
            # the background command object stays alive and returns on close.
            return
        elif not (any(getattr(w, "process", "") == "ugraf.exe"
                      and w.title.strip() == self.window.title.strip()
                      for w in windows())):
            raise LookupError("Curve on Surface dialog is not open")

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
             lines: Sequence["OcrLine"] | None = None,
             timeout: float = 3.0) -> "OcrLine":
        wanted = _label_key(needle)
        deadline = time.time() + (0.0 if lines is not None else max(0.0, timeout))
        while True:
            source = self.read_lines() if lines is None else list(lines)
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if len(matches) > index:
                return matches[index]
            if time.time() >= deadline:
                raise LookupError("Curve on Surface label %r not found" % needle)
            self.op.wait(0.3)

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    # --------------------------------------------------------------- results
    def alerts(self) -> list[str]:
        """Messages currently listed in the Alerts panel / Alert Dialog."""
        tokens = ("tolerance", "must be", "cannot", "closed curve",
                  "tangent and curvature", "out of", "between 1 and")
        out: list[str] = []
        for item in self.op.ocr(full_screen=True):
            if item.x >= 1200 and item.y >= 838:
                text = item.text.strip()
                if text and any(token in text.lower() for token in tokens):
                    out.append(text)
        if not out:
            for w in windows():
                if getattr(w, "process", "") == "ugraf.exe" \
                        and w.title.strip() == "Alert Dialog":
                    try:
                        for item in self.op.ocr(window=w):
                            text = item.text.strip()
                            if text and any(token in text.lower()
                                            for token in tokens):
                                out.append(text)
                    except Exception:
                        pass
        seen: list[str] = []
        for text in out:
            if text not in seen and text not in ("Alerts", "Windows", "×", "X"):
                seen.append(text)
        return seen

    def dismiss_alerts(self) -> None:
        for w in windows():
            if getattr(w, "process", "") == "ugraf.exe" \
                    and w.title.strip() == "Alert Dialog":
                w.focus()
                line = next((item for item in self.op.ocr(window=w)
                             if item.text.strip() in ("X", "×")), None)
                if line is not None:
                    self.op.click(*line.center)
                    self.op.wait(0.6)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()


def open_curve_on_surface(op: "NXOperator", *, timeout: float = 20.0
                          ) -> CurveOnSurfaceDialog:
    """Return (and open when necessary) the NX 2606 Curve on Surface dialog."""
    return CurveOnSurfaceDialog.open(op, timeout=timeout)
