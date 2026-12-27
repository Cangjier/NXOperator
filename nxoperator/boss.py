"""Objects for the NX 2606 **Boss (Legacy)** command.

Boss adds a tapered cylindrical boss on a planar placement face or datum
plane.  On NX 2606 the command is a legacy command: it is not on the ribbon
by default and is reached through the Ctrl+Space command search with the
query ``Boss (Legacy)`` (the plain query ``Boss`` lists it under *Suggested
Commands*).  The docked panel is 322 px wide at the right edge of the
1832x1026 screen::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    boss = op.open_boss()
    boss.placement.select_at(750, 350)      # placement face
    boss.placement.select_at(900, 360)      # placement point
    boss.diameter.set(12)
    boss.height.set(25)
    boss.taper_angle.set(0)
    boss.ok()                               # -> Positioning
    p = boss.positioning
    p.point_onto_point()
    p.select_target_at(290, 410)            # reposition the boss onto a vertex
    boss.ok()                               # complete

All actions are real pointer / keyboard input located through OCR; no NX
SDK is used.

Dialog stages observed on NX 2606:

* **Boss** - the feature dialog.  ``Selection Steps`` (Placement Face, plus a
  Target Solid step when an absolute datum plane is selected and the part
  has more than one solid), ``Filter`` (Any / Face / Datum Plane),
  ``Diameter`` (default 20 mm), ``Height`` (default 30 mm), ``Taper Angle``
  (default 0, positive or negative), ``Reverse Side`` (a button that is only
  enabled for a datum-plane placement face), ``OK`` / ``Apply`` / ``Cancel``.
  Selecting a planar face places a preview; a second click sets the placement
  point.
* **Positioning** - opened by OK / Apply.  The six method icons are
  Horizontal, Vertical, Parallel, Perpendicular (the default), Point onto
  Point and Point onto Line.  ``Current Expression`` shows the value of the
  positioning dimension that was just created; the default is 1 mm.
* **Horizontal Reference** / **Vertical Reference** - the reference chooser
  opened by the Horizontal / Vertical method.  The rows are End Point, Solid
  Face, Datum Axis, Datum Plane and the opposite Vertical / Horizontal
  Reference; choosing the opposite reference switches the window to the
  matching reference-selection step.
* **Point onto Point** / **Point onto Line** - the constraint windows.  The
  feature centre (the boss arc centre) is selected for you; Point onto Point
  needs a target point and Point onto Line a target edge / curve / datum.

The status bar shows the current prompt (for example ``Select planar
placement face``, ``Select horizontal reference``, ``Select vertical
reference``, ``Select target object``) and the warning ``Feature position is
underspecified`` until the boss is fully positioned.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _TrimPart,
    _first_number,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "BOSS_TITLE",
    "BOSS_ENTRY",
    "BOSS_TITLES",
    "BOSS_FILTERS",
    "BOSS_POSITIONING_METHODS",
    "BOSS_POSITIONING_ICONS",
    "BOSS_REFERENCE_TYPES",
    "BOSS_REFERENCE_DIALOGS",
    "BOSS_GEAR_ITEMS",
    "BOSS_PROMPTS",
    "BOSS_POSITION_WARNING",
    "BossDialog",
    "BossPlacement",
    "BossTargetSolid",
    "BossFooter",
    "BossDialogOptions",
    "BossPositioning",
    "BossExpression",
    "BossMenu",
    "BossFavoriteDialog",
    "BossCheck",
    "BossReverseSide",
]

BOSS_TITLE = "Boss"
BOSS_ENTRY = "Ctrl+Space search Boss (Legacy)"

#: Every top-level window title of the Boss command flow.
BOSS_TITLES = (
    "Boss",
    "Positioning",
    "Horizontal Reference",
    "Vertical Reference",
    "Point onto Point",
    "Point onto Line",
)

#: The Filter dropdown (NX 2606 help).  Only Any is enabled before a face is
#: selected; Face and Datum Plane limit the placement pick to that kind.
BOSS_FILTERS = ("Any", "Face", "Datum Plane")

#: The six Positioning method icons, in dialog order.
BOSS_POSITIONING_METHODS = (
    "Horizontal",
    "Vertical",
    "Parallel",
    "Perpendicular",
    "Point onto Point",
    "Point onto Line",
)

#: Icon centre x offsets from the left edge of the Positioning panel.
BOSS_POSITIONING_ICONS = {
    "Horizontal": 70,
    "Vertical": 100,
    "Parallel": 134,
    "Perpendicular": 168,
    "Point onto Point": 200,
    "Point onto Line": 232,
}

#: Reference dialogue rows.  Horizontal Reference shows Vertical Reference as
#: the last row and vice versa.
BOSS_REFERENCE_TYPES = (
    "End Point",
    "Solid Face",
    "Datum Axis",
    "Datum Plane",
    "Vertical Reference",
    "Horizontal Reference",
)

#: Window titles that are reference choosers.
BOSS_REFERENCE_DIALOGS = ("Horizontal Reference", "Vertical Reference")

#: Title-bar gear menu entries.
BOSS_GEAR_ITEMS = (
    "Collapse Dialog",
    "Help",
)

#: Prompts observed in the status bar for each stage.
BOSS_PROMPTS = {
    "placement": "Select planar placement face",
    "target_solid": "Select target solid",
    "positioning": "Choose positioning method or select target edge/datum for Perpendicular",
    "horizontal_reference": "Select horizontal reference",
    "vertical_reference": "Select vertical reference",
    "target_object": "Select target object",
}

#: The warning shown until the boss is fully positioned.
BOSS_POSITION_WARNING = "Feature position is underspecified"


def _norm(text: str) -> str:
    return _label_key(text)


class BossCheck(TrimCheck):
    """A Boss checkbox."""


class BossReverseSide(TrimCheck):
    """The **Reverse Side** button.

    Unlike a check box this control is a push button that flips the temporary
    direction vector of a datum-plane placement.  `checked()` therefore has no
    meaning; use `enabled()` (the label is black when the placement face is a
    datum plane and grey when it is a solid face) and `press()` / `toggle()`.
    """

    def enabled(self) -> bool:
        line = self.line()
        shot = self.op.screenshot(window=self.window)
        rect = self.window.rect
        dark = 0
        for y in range(line.y, line.y + line.height, 2):
            for x in range(line.x - 6, line.x + line.width + 6, 2):
                try:
                    r, g, b = shot.pixel(x - rect.x, y - rect.y)
                except Exception:
                    continue
                if r < 120 and g < 120 and b < 120:
                    dark += 1
        return dark >= 3

    def press(self, *, settle: float = 0.7) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(line.x + line.width // 2, line.y + line.height // 2)
        self.op.wait(settle)

    def toggle(self) -> None:
        self.press()


class BossMenu(TrimMenu):
    """A popup opened from the Boss panel."""


class BossFavoriteDialog(_TrimPart):
    """The Save Favorite As window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "BossDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _fill(self, label: str, text: str) -> None:
        rows = [item for item in self.lines()
                if _norm(item.text) == _norm(label)]
        if not rows:
            raise LookupError("Boss favorite field %r not found" % label)
        line = sorted(rows, key=lambda item: (item.y, item.x))[0]
        self.window.focus()
        self.op.click(self.window.rect.x + 200, line.y + line.height // 2)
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

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class BossDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Help and Close."""

    def open_menu(self) -> BossMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_norm(name) for name in BOSS_GEAR_ITEMS}
        known.update({"collapsedialog", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 18 <= item.y <= window.rect.y + 340
                 and _norm(item.text) in known]
        if not popup:
            raise LookupError("Boss Dialog Options menu did not open")
        return BossMenu(self.dialog, window.rect.y, popup, point)

    def save_favorite(self) -> BossFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(BossFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return BossFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> BossFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(BossFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return BossFavoriteDialog(self.dialog, win)


class BossPlacement(_TrimPart):
    """The Placement Face / placement point step.

    The Boss panel has no text row for the placement face; the *Selection
    Steps* region shows a face icon and the status bar shows
    ``Select planar placement face``.  A click on a planar face selects the
    placement face; a second click on the face sets the placement point
    (centre of the boss).
    """

    def __init__(self, dialog: "BossDialog") -> None:
        super().__init__(dialog)
        self.label = "Placement Face"

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> str:
        """Pick a planar face or a placement point at *x*, *y*."""
        self.dialog.refresh()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        self.dialog.refresh()
        return self.dialog.stage()

    #: Alias kept for readability in walkthroughs.
    select_face = select_at
    select_point = select_at


class BossTargetSolid(_TrimPart):
    """The Target Solid selection step (datum-plane placement, multi-body)."""

    def __init__(self, dialog: "BossDialog") -> None:
        super().__init__(dialog)
        self.label = "Target Solid"

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> str:
        self.dialog.refresh()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        self.dialog.refresh()
        return self.dialog.stage()


class BossFooter(TrimFooter):
    """Footer: OK / Apply / Cancel (also the Positioning buttons)."""


class BossExpression(_TrimPart):
    """The ``Current Expression`` value of the positioning dimension."""

    LABEL = "Current Expression"

    def field_point(self) -> tuple[int, int]:
        rect = self.window.rect
        return rect.x + 45, rect.y + 112

    def value(self) -> float | None:
        self.dialog.refresh()
        rect = self.window.rect
        lines = self.dialog.read_lines()
        candidates = []
        for item in lines:
            if abs(item.y - (rect.y + 105)) <= 18 and item.x < rect.x + 120:
                number = _first_number(item.text)
                if number is not None:
                    candidates.append((item.x, number))
        if not candidates:
            return None
        candidates.sort()
        return candidates[0][1]

    def set(self, value: float | int | str, *, settle: float = 0.6) -> None:
        x, y = self.field_point()
        self.dialog.refresh()
        self.window.focus()
        self.op.double_click(x, y)
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)


class BossPositioning(_TrimPart):
    """The Positioning stage: six methods, target picks and expression."""

    def __init__(self, dialog: "BossDialog") -> None:
        super().__init__(dialog)
        self.expression = BossExpression(dialog)

    # ----------------------------------------------------------- method icons
    def method(self) -> str | None:
        """Best-effort reading of the armed method from the status prompt."""
        prompt = self.dialog.prompt()
        key = _norm(prompt)
        for name in BOSS_POSITIONING_METHODS:
            if _norm("for " + name) in key or _norm(name) in key:
                return name
        return None

    def choose(self, method: str) -> str:
        """Click one of the six positioning method icons."""
        wanted = _norm(method)
        canonical = next((name for name in BOSS_POSITIONING_METHODS
                          if _norm(name) == wanted), None)
        if canonical is None:
            raise ValueError("unknown positioning method: %r" % method)
        self.dialog.refresh()
        rect = self.window.rect
        self.window.focus()
        self.op.click(rect.x + BOSS_POSITIONING_ICONS[canonical],
                      rect.y + 48)
        self.op.wait(1.2)
        self.dialog.refresh()
        return self.dialog.stage()

    horizontal = lambda self: self.choose("Horizontal")  # noqa: E731
    vertical = lambda self: self.choose("Vertical")  # noqa: E731
    parallel = lambda self: self.choose("Parallel")  # noqa: E731
    perpendicular = lambda self: self.choose("Perpendicular")  # noqa: E731
    point_onto_point = lambda self: self.choose("Point onto Point")  # noqa: E731
    point_onto_line = lambda self: self.choose("Point onto Line")  # noqa: E731

    # ------------------------------------------------------------- reference
    def reference_types(self) -> list[str]:
        """The visible reference rows of the current reference chooser."""
        self.dialog.refresh()
        keys = {_norm(name) for name in BOSS_REFERENCE_TYPES}
        return [item.text.strip() for item in self.dialog.read_lines()
                if _norm(item.text) in keys]

    def reference(self, name: str) -> str:
        """Choose a Horizontal / Vertical Reference row."""
        wanted = _norm(name)
        canonical = next((row for row in BOSS_REFERENCE_TYPES
                          if _norm(row) == wanted), None)
        if canonical is None:
            raise ValueError("unknown reference type: %r" % name)
        self.dialog.refresh()
        lines = self.dialog.read_lines()
        hit = next((item for item in lines
                    if _norm(item.text) == _norm(canonical)), None)
        if hit is None:
            raise LookupError("Boss reference row %r not found" % name)
        self.window.focus()
        self.op.click(*hit.center)
        self.op.wait(1.0)
        self.dialog.refresh()
        return self.dialog.stage()

    def select_reference_at(self, x: int, y: int, *,
                            settle: float = 1.0) -> str:
        """Pick the geometry that defines the horizontal/vertical reference."""
        self.dialog.refresh()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        self.dialog.refresh()
        return self.dialog.stage()

    def select_target_at(self, x: int, y: int, *, settle: float = 1.0) -> str:
        """Pick the target point / edge / datum of the active method."""
        self.dialog.refresh()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        self.dialog.refresh()
        return self.dialog.stage()

    # -------------------------------------------------------------- buttons
    def _press(self, label: str, *, settle: float = 1.5) -> str:
        hit = None
        for _attempt in range(4):
            self.dialog.refresh()
            lines = self.dialog.read_lines()
            hit = next((item for item in lines
                        if _norm(item.text) == _norm(label)), None)
            if hit is not None:
                break
            self.op.wait(0.3)
        if hit is None:
            raise LookupError("Boss positioning button %r not found" % label)
        self.window.focus()
        self.op.click(*hit.center)
        self.op.wait(settle)
        self.dialog.refresh()
        return self.dialog.stage()

    def ok(self) -> str:
        return self._press("OK", settle=1.8)

    def apply(self) -> str:
        return self._press("Apply", settle=1.8)

    def back(self) -> str:
        return self._press("Back")

    def cancel(self) -> str:
        return self._press("Cancel")


class BossDialog:
    """The whole NX Boss command and its stages."""

    TITLE = BOSS_TITLE
    TITLES = BOSS_TITLES

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        if window is None:
            window = self._find_window()
        if window is None:
            raise LookupError("Boss command panel is not open")
        self.window = window
        self.rect = window.rect
        self._title = window.title.strip()
        self.placement = BossPlacement(self)
        self.target_solid = BossTargetSolid(self)
        self.filter = TrimChoice(self, "Filter", BOSS_FILTERS)
        self.diameter = TrimValue(self, "Diameter")
        self.height = TrimValue(self, "Height")
        self.taper_angle = TrimValue(self, "Taper Angle")
        self.reverse_side = BossReverseSide(self, "Reverse Side")
        self.footer = BossFooter(self)
        self.dialog_options = BossDialogOptions(self)
        self.positioning = BossPositioning(self)

    # ------------------------------------------------------------------ open
    @staticmethod
    def _find_window() -> Window | None:
        for window in windows():
            if window.process != "ugraf.exe":
                continue
            title = window.title.strip()
            if title in BOSS_TITLES and window.rect.x > 1000:
                return window
        return None

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0,
             query: str = "Boss (Legacy)") -> "BossDialog":
        """Return the open Boss command, opening it through command search.

        The legacy command is not on the ribbon in NX 2606; the query
        ``Boss (Legacy)`` yields it as the first search result.  The plain
        query ``Boss`` also lists it, but under *Suggested Commands* and
        together with unrelated body commands, so the exact query is used.
        """
        existing = cls._find_window()
        if existing is None:
            # The NX 2606 command search popup takes keyboard focus as soon as
            # the first characters match; typing the whole query at the
            # default 8 ms/char leaves only "Boss" in the field and the
            # suggested-command list no longer shows Boss (Legacy).  Typing
            # slowly keeps the query intact, then Down + Enter picks the
            # single Commands row.
            for _attempt in range(3):
                op.focus()
                op.key("escape")
                op.wait(0.4)
                op.chord("ctrl+space")
                op.wait(1.0)
                for key in ("home", "shift+end", "delete"):
                    op.chord(key)
                    op.wait(0.05)
                op.type_text(query, per_char=0.07)
                op.wait(1.6)
                op.key("down")
                op.wait(0.35)
                op.key("enter")
                deadline = time.time() + min(max(timeout, 5.0), 10.0)
                while time.time() < deadline:
                    existing = cls._find_window()
                    if existing is not None:
                        break
                    time.sleep(0.25)
                if existing is not None:
                    break
                op.key("escape")
                op.wait(0.5)
            if existing is None:
                raise RuntimeError("Boss command panel did not appear")
        existing.focus()
        op.wait(1.0)
        return cls(op, existing)

    # --------------------------------------------------------------- state
    def refresh(self) -> bool:
        """Refresh the panel window/title; keep the last rect if it is missed."""
        for _attempt in range(3):
            window = self._find_window()
            if window is not None:
                self.window = window
                self.rect = window.rect
                self._title = window.title.strip()
                return True
            lines = self.op.ocr(region=self.rect)
            for line in lines:
                if line.y <= self.rect.y + 24:
                    for title in BOSS_TITLES:
                        if _norm(line.text) == _norm(title):
                            self._title = title
                            return True
            self.op.wait(0.2)
        # A visible panel exists but carries a different title: the command
        # has ended (the docked area now shows the ribbon / search field).
        if self.op.ocr(region=self.rect):
            self._title = ""
        return False

    def exists(self) -> bool:
        if self._find_window() is not None:
            return True
        self.refresh()
        return self._title in BOSS_TITLES

    def stage(self) -> str:
        """The current window title: Boss / Positioning / a method dialog."""
        self.refresh()
        return self._title

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(region=self.rect)
            if lines:
                return lines
            self.op.wait(0.25)
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(item.text for item in self.lines())

    def _status_lines(self) -> list["OcrLine"]:
        lines = self.op.ocr(region=(0, 940, 1500, 46))
        return sorted(lines, key=lambda item: (item.y, item.x))

    def prompt(self) -> str:
        """The status-bar prompt (bottom left)."""
        hits = [item for item in self._status_lines() if item.x < 700]
        return " ".join(item.text.strip() for item in hits)

    def warning(self) -> str:
        """The warning line (bottom centre), e.g. underspecified position."""
        hits = [item for item in self._status_lines() if item.x >= 700]
        return " ".join(item.text.strip() for item in hits)

    def alerts_text(self) -> str:
        """Any Alert box text visible inside the panel."""
        lines = self.lines()
        return " ".join(item.text for item in lines
                        if item.y > self.rect.y + self.rect.height - 90)

    def wait_stage(self, wanted: Sequence[str], *, timeout: float = 8.0) -> str:
        wanted = tuple(wanted)
        deadline = time.time() + timeout
        while time.time() < deadline:
            stage = self.stage()
            if stage in wanted:
                return stage
            self.op.wait(0.25)
        return self.stage()

    # -------------------------------------------------------------- actions
    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> str:
        return self.placement.select_at(x, y, settle=settle)

    def _press(self, label: str, *, settle: float = 1.8) -> str:
        hit = None
        for _attempt in range(4):
            self.refresh()
            lines = self.read_lines()
            hit = next((item for item in lines
                        if _norm(item.text) == _norm(label)), None)
            if hit is not None:
                break
            self.op.wait(0.3)
        if hit is None:
            raise LookupError("Boss button %r not found" % label)
        self.window.focus()
        self.op.click(*hit.center)
        self.op.wait(settle)
        self.refresh()
        return self._title

    def ok(self) -> str:
        """OK: enters Positioning from the dialog, or completes there."""
        return self._press("OK")

    def apply(self) -> str:
        return self._press("Apply")

    def cancel(self) -> str:
        return self._press("Cancel")

    def close(self) -> None:
        self.dialog_options.close()
