"""Objects for the NX 2606 **Make Parallel** dialog.

Make Parallel is the synchronous-modelling face-relation command reached from
Home -> Synchronous Modeling -> More -> Relate -> Make Parallel (the command
search also lists it).  On NX 2606 the dialog is titled ``Make Parallel`` and
contains:

* **Motion Face** - the planar face to move (``Select Face (n)``); the viewport
  prompt is *Select planar face to make parallel*.
* **Stationary Face** - one planar face or datum plane that stays fixed; the
  prompt is *Select planar face or datum plane to remain stationary*.
* **Through Point** - optional *Specify Point* row.  Activating it prompts
  *Select object to infer point* and a picked point constrains the moved face
  to pass through that point.
* **Motion Group** - the motion face (seed) plus additional faces on the same
  body that move with it, selected directly or through Face Finder.  Its
  ``Results`` / ``Settings`` / ``Reference`` tabs expose the found face groups,
  the Face Finder relation checkboxes and the reference coordinate system.
* **Settings** - ``Overflow Behavior`` (Automatic / Extend Change Face /
  Extend Incident Face / Extend Cap Face).
* **Footer** - Preview, Show Result, OK, Apply, Cancel.

The viewport selection HUD offers the face rule dropdown (Single Face /
Tangent Faces / Adjacent Faces / Feature Faces / Region Faces / Boss or Pocket
Faces / Rib Faces / Slot Faces) and a ``...`` button whose **Options** window
holds ``Chain Between`` and ``Tangent Angle (Degrees)`` (0.5000).

Every action is real pointer / keyboard input located through OCR; no NX SDK
is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    mp = op.open_make_parallel()
    mp.motion_face.select_at(770, 420)        # tapered prism side face
    mp.stationary_face.select_at(1320, 850)   # block end face
    mp.motion_group.count()                   # 1 (the seed motion face)
    mp.through_point.activate()               # Select object to infer point
    mp.through_point.specify(700, 300)        # optional Through Point
    mp.footer.show_result()
    mp.settings.expand()
    mp.settings.overflow.set_mode("Extend Incident Face")
    mp.reference_tab.show()
    mp.reference.set_mode("WCS - Displayed Part")
    mp.footer.ok()
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    _TrimPart,
    _canonical,
    _count_of,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MAKE_PARALLEL_TITLE",
    "MAKE_PARALLEL_GROUPS",
    "MAKE_PARALLEL_HUD_FILTERS",
    "MAKE_PARALLEL_FOUND_GROUPS",
    "MAKE_PARALLEL_RELATIONS",
    "MAKE_PARALLEL_REFERENCES",
    "MAKE_PARALLEL_OVERFLOW_BEHAVIORS",
    "MAKE_PARALLEL_GEAR_ITEMS",
    "MakeParallelMenu",
    "MakeParallelSelection",
    "MakeParallelThroughPoint",
    "MakeParallelFoundEntry",
    "MakeParallelResults",
    "MakeParallelFaceFinder",
    "MakeParallelReference",
    "MakeParallelSettings",
    "MakeParallelFooter",
    "MakeParallelHud",
    "MakeParallelHudOptions",
    "MakeParallelDialogOptions",
    "MakeParallelDialog",
]

MAKE_PARALLEL_TITLE = "Make Parallel"

MAKE_PARALLEL_GROUPS = ("Motion Face", "Stationary Face", "Through Point",
                       "Motion Group")

#: Face rules offered by the viewport selection HUD (observed on NX 2606).
MAKE_PARALLEL_HUD_FILTERS = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Region Faces",
    "Boss or Pocket Faces",
    "Rib Faces",
    "Slot Faces",
)

#: Labels of the Face Finder ``Results`` groups (the same relation list as Make
#: Coaxial / Make Coplanar; filled only when the fixture has found faces).
MAKE_PARALLEL_FOUND_GROUPS = (
    "Coaxial",
    "Tangent",
    "Coplanar",
    "Coplanar Axes",
    "Equal Radius",
    "Symmetric",
    "Offset",
    "Same Orbit",
)

#: Face Finder ``Settings`` tab checkboxes, top to bottom (partly scrolled).
MAKE_PARALLEL_RELATIONS = (
    "Select Coaxial",
    "Select Tangent",
    "Select Coplanar",
    "Select Coplanar Axes",
    "Select Equal Radius",
    "Select Symmetric",
    "Select Offset",
    "Select Same Orbit",
)

MAKE_PARALLEL_REFERENCES = (
    "Absolute - Work Part",
    "Absolute - Displayed Part",
    "WCS - Displayed Part",
    "New CSYS",
)

MAKE_PARALLEL_OVERFLOW_BEHAVIORS = (
    "Automatic",
    "Extend Change Face",
    "Extend Incident Face",
    "Extend Cap Face",
)

#: Items observed in the Make Parallel Dialog Options (gear) menu.
MAKE_PARALLEL_GEAR_ITEMS = (
    "Make Parallel (Less)",
    "Make Parallel (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_TITLE = MAKE_PARALLEL_TITLE


def _dialog_window() -> Window | None:
    return next((w for w in windows()
                 if w.process == "ugraf.exe"
                 and w.title.strip() == _TITLE), None)


def _header_lines(source: Sequence["OcrLine"]) -> list[tuple[int, str]]:
    headers: list[tuple[int, str]] = []
    for name in MAKE_PARALLEL_GROUPS:
        matches = [item for item in source
                   if _label_key(item.text) == _label_key(name)]
        if matches:
            headers.append((min(item.y for item in matches), name))
    headers.sort()
    return headers


class MakeParallelMenu(TrimMenu):
    """A popup menu opened from the Make Parallel dialog."""


class MakeParallelSelection(_TrimPart):
    """A ``Select Face (n)`` row belonging to one of the face groups."""

    def __init__(self, dialog: "MakeParallelDialog", group: str,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.group = group
        self.occurrence = occurrence
        self.prefix = "SelectFace"

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        headers = _header_lines(source)
        mine = [(y, name) for y, name in headers if name == self.group]
        if not mine:
            raise LookupError("Make Parallel group %r not found" % self.group)
        top = mine[0][0]
        later = [y for y, _name in headers if y > top + 2]
        bottom = min(later) if later else 10 ** 6
        rows = [item for item in source
                if "selectface" in _label_key(item.text)
                and top < item.y < bottom]
        if not rows:
            raise LookupError("Make Parallel selection row %r not found"
                              % self.group)
        rows.sort(key=lambda item: (item.y, item.x))
        return rows[min(self.occurrence, len(rows) - 1)]

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return max(0, _count_of(self.row().text, self.prefix))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Activate the row and pick a planar face (or datum plane)."""
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(6):
            if value != before:
                break
            self.op.wait(0.4)
            value = self.count()
        return value


class MakeParallelThroughPoint(_TrimPart):
    """The optional ``Through Point`` group with its ``Specify Point`` row.

    Activating the row prompts *Select object to infer point*; the next click
    infers a point on the picked object.  The row keeps the caption
    ``Specify Point`` and gains a green check mark when a point is set.
    """

    ROW = "Specify Point"
    PROMPT = "Select object to infer point"

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _label_key(self.ROW) in _label_key(item.text)]
        if not matches:
            raise LookupError("Make Parallel Through Point row not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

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
        self.op.wait(0.8)

    def active(self) -> bool:
        """True while *Select object to infer point* is the current prompt."""
        for _attempt in range(3):
            try:
                main = self.op.find_window("Designcenter Modeling", exact=True,
                                           timeout=1.5)
            except LookupError:
                return False
            lines = self.op.ocr(window=main)
            bottom = [item for item in lines
                      if item.y > main.rect.y + main.rect.height - 60]
            if any(_label_key(self.PROMPT) in _label_key(item.text)
                   for item in bottom):
                return True
            self.op.wait(0.4)
        return False

    def is_set(self) -> bool:
        """True when the row shows the green check of a specified point."""
        for _attempt in range(3):
            if self._checkbox_checked(self.row()):
                return True
            self.op.wait(0.4)
        return False

    def specify(self, x: int, y: int, *, settle: float = 1.2) -> None:
        """Activate the row and infer a point at the viewport position."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))

    # Alias used in the manual's API description.
    specify_point = specify


class MakeParallelFoundEntry(_TrimPart):
    """One Face Finder ``Results`` group such as ``Offset``."""

    def __init__(self, dialog: "MakeParallelDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.results.lines() if lines is None else list(lines)
        found = self.results._found_line(source)
        bottom = self.results._bottom(source, found)
        wanted = _label_key(self.label)
        matches = [item for item in source
                   if found.y + 4 <= item.y < bottom
                   and _label_key(self.results._clean_label(item.text)) == wanted]
        if not matches:
            raise LookupError("Face Finder group %r not found" % self.label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    @property
    def results(self) -> "MakeParallelResults":
        return self.dialog.results

    def count(self) -> int:
        line = self.row()
        compact = "".join(ch for ch in line.text if not ch.isspace())
        digits = "".join(ch for ch in compact if ch.isdigit())
        return int(digits) if digits else 0

    def _checkbox_point(self) -> tuple[int, int]:
        line = self.row()
        rect = self.window.rect
        return rect.x + 29, line.y + max(4, line.height // 2)

    def checked(self) -> bool:
        line = self.row()
        rect = self.window.rect
        shot = self.op.screenshot(window=self.window)
        x0 = rect.x + 18
        x1 = rect.x + 42
        y0 = line.y + 1
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                try:
                    r, g, b = shot.pixel(xx - shot.rect.x, yy - shot.rect.y)
                except Exception:
                    continue
                if (g > r + 20 and b > r + 20 and g > 90 and b > 110
                        and r < 120 and g < 200 and b < 220):
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        point = self._checkbox_point()
        self.window.focus()
        self.op.click(*point)
        self.op.wait(1.2)

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() != state:
            self.toggle()


class MakeParallelResults(_TrimPart):
    """The Motion Group ``Results`` tab (the ``Found`` list)."""

    TAB = "Results"

    def _tab(self, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.TAB)
        matches = [item for item in source if _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Make Parallel tab %r not found" % self.TAB)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def show(self) -> None:
        self.window.focus()
        self.op.click(*self._tab().center)
        self.op.wait(0.8)

    @staticmethod
    def _clean_label(text: str) -> str:
        token = text.strip()
        while token.endswith(")") and "(" in token:
            head, _, tail = token.rpartition("(")
            if tail[:-1].strip().isdigit():
                token = head.strip()
            else:
                break
        return token.strip()

    def _found_line(self, source: Sequence["OcrLine"]) -> "OcrLine":
        matches = [item for item in source
                   if _label_key(item.text) == "found"]
        if not matches:
            raise LookupError("Make Parallel Found list not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def _bottom(self, source: Sequence["OcrLine"], found: "OcrLine") -> float:
        candidates = [item.y for item in source
                      if item.y > found.y + 4
                      and _label_key(item.text) in
                      {"settings", "preview", "showresult"}]
        return min(candidates) if candidates else found.y + 240

    def entries(self) -> list[str]:
        """Return the labels of the Face Finder groups in the Found list."""
        self.show()
        source = self.lines()
        try:
            found = self._found_line(source)
        except LookupError:
            return []
        bottom = self._bottom(source, found)
        labels: list[str] = []
        known = {_label_key(name) for name in MAKE_PARALLEL_FOUND_GROUPS}
        for item in sorted(source, key=lambda i: (i.y, i.x)):
            if not (found.y + 4 <= item.y < bottom):
                continue
            name = self._clean_label(item.text)
            if _label_key(name) in known and name not in labels:
                labels.append(name)
        return labels

    def entry(self, label: str) -> MakeParallelFoundEntry:
        self.show()
        match = _canonical(label, MAKE_PARALLEL_FOUND_GROUPS)
        if match is None:
            raise ValueError("unknown Face Finder group: %r" % label)
        return MakeParallelFoundEntry(self.dialog, match)

    def toggle(self, label: str) -> None:
        self.entry(label).toggle()

    def checked(self, label: str) -> bool:
        return self.entry(label).checked()


class MakeParallelFaceFinder(_TrimPart):
    """The Motion Group ``Settings`` tab (Face Finder options)."""

    TAB = "Settings"

    def _tab(self, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.TAB)
        matches = [item for item in source if _label_key(item.text) == wanted
                   and item.y < self.window.rect.y + 360]
        if not matches:
            raise LookupError("Make Parallel tab %r not found" % self.TAB)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def show(self) -> None:
        self.window.focus()
        self.op.click(*self._tab().center)
        self.op.wait(0.8)

    @property
    def use_face_finder(self) -> TrimCheck:
        return TrimCheck(self.dialog, "Use Face Finder")

    def relation(self, name: str) -> TrimCheck:
        match = _canonical(name, MAKE_PARALLEL_RELATIONS)
        if match is None:
            match = _canonical("Select " + name, MAKE_PARALLEL_RELATIONS)
        if match is None:
            raise ValueError("unknown Face Finder relation: %r" % name)
        return TrimCheck(self.dialog, match)

    def relations(self) -> list[str]:
        return list(MAKE_PARALLEL_RELATIONS)

    def checked(self, name: str) -> bool:
        return self.relation(name).checked()

    def set_checked(self, name: str, state: bool) -> None:
        self.show()
        self.relation(name).set_checked(state)

    def scroll(self, notches: int) -> None:
        """Scroll the relation list (positive = up)."""
        rect = self.window.rect
        self.op.move(rect.x + rect.width // 2, rect.y + 380)
        self.op.wait(0.2)
        self.op.scroll(notches, at=(rect.x + rect.width // 2, rect.y + 380))
        self.op.wait(0.8)


class MakeParallelReference(TrimChoice):
    """The Motion Group ``Reference`` tab dropdown."""

    def __init__(self, dialog: "MakeParallelDialog") -> None:
        super().__init__(dialog, "Reference", MAKE_PARALLEL_REFERENCES,
                         y_span=320)

    def value_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        for item in sorted(source, key=lambda i: (i.y, i.x)):
            if item.y <= self.window.rect.y + 260:
                continue
            if _canonical(item.text, MAKE_PARALLEL_REFERENCES) is not None:
                return item
        return None

    def value(self) -> str | None:
        line = self.value_line()
        if line is None:
            return None
        return _canonical(line.text, MAKE_PARALLEL_REFERENCES) or line.text.strip()

    def open_menu(self) -> TrimMenu:
        line = self.value_line()
        if line is None:
            raise LookupError("Make Parallel Reference value not found")
        point = (int(line.center[0]), int(line.y +
                                             max(4, line.height // 2)))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        popup = [item for item in full
                 if rect.x - 80 <= item.x <= rect.x + rect.width + 80
                 and line.y - 10 <= item.y <= line.y + 330
                 and _canonical(item.text, MAKE_PARALLEL_REFERENCES) is not None]
        if not popup:
            raise LookupError("Make Parallel Reference menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(mode, MAKE_PARALLEL_REFERENCES)
        if canonical is None:
            raise ValueError("unknown Make Parallel Reference: %r" % mode)
        self.open_menu().choose(canonical)
        self.op.wait(0.6)


class MakeParallelSettings(_TrimPart):
    """The outer ``Settings`` group holding Overflow Behavior."""

    def __init__(self, dialog: "MakeParallelDialog") -> None:
        super().__init__(dialog)
        self.overflow = TrimChoice(self.dialog, "Overflow Behavior",
                                   MAKE_PARALLEL_OVERFLOW_BEHAVIORS,
                                   y_span=180)

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key("Settings")
        matches = [item for item in source if _label_key(item.text) == wanted
                   and item.y > self.window.rect.y + 330]
        if not matches:
            raise LookupError("Make Parallel Settings group not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def expanded(self) -> bool:
        source = self.lines()
        header = self.header(lines=source)
        return any(_label_key(item.text) == _label_key("Overflow Behavior")
                   and item.y > header.y for item in source)

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)


class MakeParallelFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _button_enabled(self, label: str) -> bool:
        line = self.find(label)
        shot = self.op.screenshot(window=self.window)
        cx, cy = (int(line.center[0]), int(line.center[1]))
        hits = 0
        for xx in range(cx - 32, cx + 33):
            for yy in range(cy - 16, cy + 17):
                try:
                    r, g, b = shot.pixel(xx - shot.rect.x, yy - shot.rect.y)
                except Exception:
                    continue
                # Enabled NX 2606 buttons draw dark teal fill (OK) or dark
                # text (Apply); a disabled button only has light grey pixels.
                if (r + g + b) / 3 < 160:
                    hits += 1
        return hits >= 80

    def ok_enabled(self) -> bool:
        return self._button_enabled("OK")

    def apply_enabled(self) -> bool:
        return self._button_enabled("Apply")


class MakeParallelHudOptions(_TrimPart):
    """The small ``Options`` window opened by the HUD ``...`` button."""

    TITLE = "Options"

    def __init__(self, dialog: "MakeParallelDialog") -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def lines(self) -> list["OcrLine"]:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)
        return self.op.ocr(window=self.window)

    def chain_between(self) -> bool:
        """State of the HUD Options ``Chain Between`` check box."""
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "chainbetween"), None)
        if line is None:
            raise LookupError("HUD Options Chain Between row not found")
        shot = self.op.screenshot(window=self.window)
        rect = shot.rect
        # The check box sits left of the text; NX greys the label when the
        # option is unavailable.  A ticked box draws dark teal pixels.
        x0 = rect.x + 8
        x1 = max(x0 + 1, int(line.x) - 2)
        y0 = line.y - 2
        y1 = min(rect.y + rect.height, line.y + line.height + 2)
        hits = 0
        for yy in range(int(y0), int(y1)):
            for xx in range(int(x0), int(x1)):
                try:
                    r, g, b = shot.pixel(xx - rect.x, yy - rect.y)
                except Exception:
                    continue
                if max(r, g, b) - min(r, g, b) > 40 and r + g + b < 520:
                    hits += 1
        return hits >= 4

    def tangent_angle(self) -> float | None:
        for item in self.lines():
            if _label_key(item.text).startswith("tangentangle"):
                for other in self.lines():
                    if abs(other.y - item.y) <= 8 and other.x > item.x:
                        text = "".join(ch for ch in other.text
                                       if ch.isdigit() or ch in ".-")
                        try:
                            return float(text)
                        except ValueError:
                            return None
        return None

    def close(self) -> None:
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "close"), None)
        self.window.focus()
        if line is not None:
            self.op.click(*line.center)
        else:
            # The small window has no reliable OCR for its title-bar close
            # button (PrintWindow returns the parent frame here), so use the
            # measured title-bar X.
            self.op.click(self.window.rect.x + self.window.rect.width - 18,
                          self.window.rect.y + 12)
        self.op.wait(0.8)

    def __enter__(self) -> "MakeParallelHudOptions":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()


class MakeParallelHud:
    """The viewport selection HUD shown while a selection row is active."""

    FILTER_KEYS = {_label_key(name) for name in MAKE_PARALLEL_HUD_FILTERS}

    def __init__(self, dialog: "MakeParallelDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if _label_key(item.text) in self.FILTER_KEYS
                   and item.y < self.dialog.op.target.rect.y + 330]
        if not matches:
            raise LookupError("Make Parallel selection HUD is not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def visible(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        line = self.line()
        return _canonical(line.text, MAKE_PARALLEL_HUD_FILTERS) or line.text.strip()

    def open_filter_menu(self) -> TrimMenu:
        line = self.line()
        point = (int(line.center[0]) + 110, line.y + max(4, line.height // 2))
        # The HUD belongs to the viewport (main window); focusing the docked
        # dialog first can hide it, so click the HUD where it is visible.
        self.op.click(*point)
        self.op.wait(0.9)
        popup: list["OcrLine"] = []
        # The popup is owner-drawn and OCR can catch it mid-paint (only the
        # "Single Face" row); retry until the full eight-row list is visible.
        for _attempt in range(4):
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if line.x - 40 <= item.x <= line.x + 300
                     and line.y <= item.y <= line.y + 300
                     and _label_key(item.text) in self.FILTER_KEYS]
            if len(popup) >= len(MAKE_PARALLEL_HUD_FILTERS):
                break
            self.op.wait(0.6)
        if not popup:
            raise LookupError("Make Parallel face-rule menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_filter(self, name: str) -> None:
        match = _canonical(name, MAKE_PARALLEL_HUD_FILTERS)
        if match is None:
            raise ValueError("unknown Make Parallel face rule: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.6)

    def open_options(self) -> MakeParallelHudOptions:
        line = self.line()
        full = self.op.ocr(full_screen=True)
        dots = [item for item in full
                if item.text.strip() in ("…", "...", "..", "···", "…")
                and item.y < self.dialog.op.target.rect.y + 330
                and abs(item.y - line.y) < 40
                and item.x > line.x]
        if dots:
            dots.sort(key=lambda item: (item.y, item.x))
            point = (int(dots[0].center[0]), int(dots[0].center[1]))
        else:
            # Measured NX 2606 HUD: the "..." button sits ~141 px right of
            # the Single Face text centre (text centre 849 -> button 990).
            point = (int(line.center[0]) + 141,
                     line.y + max(4, line.height // 2))
        self.op.click(*point)
        self.op.wait(1.0)
        return MakeParallelHudOptions(self.dialog)


class MakeParallelDialogOptions(TrimDialogOptions):
    """Title-bar gear menu of Make Parallel (its own Less / More entries)."""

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
        known = {_label_key(name) for name in MAKE_PARALLEL_GEAR_ITEMS}
        known.update({_label_key("Hide Collapsed Groups"),
                      _label_key("Show Collapsed Groups"),
                      _label_key("Save Favorite"),
                      _label_key("Save Favorite As..."),
                      _label_key("Collapse Dialog"),
                      _label_key("Reset"), _label_key("Help"),
                      _label_key("Help (F1)")})
        popup = [item for item in full
                 if window.rect.x - 80 <= item.x <= window.rect.x + 260
                 and window.rect.y + 18 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Make Parallel Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)


class MakeParallelDialog(_TrimPart):
    """The whole NX 2606 Make Parallel dialog and its group objects."""

    TITLE = MAKE_PARALLEL_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.motion_face = MakeParallelSelection(self, "Motion Face")
        self.stationary_face = MakeParallelSelection(self, "Stationary Face")
        self.through_point = MakeParallelThroughPoint(self)
        self.motion_group = MakeParallelSelection(self, "Motion Group")
        self.results = MakeParallelResults(self)
        self.face_finder = MakeParallelFaceFinder(self)
        self.reference = MakeParallelReference(self)
        self.settings = MakeParallelSettings(self)
        self.footer = MakeParallelFooter(self)
        self.dialog_options = MakeParallelDialogOptions(self)
        self.hud = MakeParallelHud(self)
        # legacy-friendly aliases
        self.motion = self.motion_face
        self.stationary = self.stationary_face

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "MakeParallelDialog":
        """Return the open Make Parallel dialog, opening it when needed."""
        existing = _dialog_window()
        if existing is None:
            existing = cls._wait_window(1.5)
        if existing is None:
            op.focus()
            try:
                op._click_ribbon_tab("Home")
            except LookupError:
                pass
            source = op.ocr(window=op.target)
            more = [item for item in source
                    if _label_key(item.text) == "more"
                    and item.y < op.target.rect.y + 150]
            if not more:
                raise RuntimeError("Make Parallel: Synchronous Modeling More "
                                   "button not found")
            # The Base group also has a More button; the synchronous one is the
            # right-most one on the Home tab.
            button = max(more, key=lambda item: item.x)
            op.click(*button.center)
            op.wait(1.0)
            op.move(900, 950)
            op.wait(0.3)
            full = op.ocr(full_screen=True)
            items = [item for item in full
                     if _label_key(item.text) == "makeparallel"]
            if not items:
                raise LookupError("Make Parallel not found in the "
                                  "Synchronous Modeling More menu")
            items.sort(key=lambda item: (item.y, item.x))
            op.click(*items[0].center)
            op.wait(1.2)
            # NX 2606 can take several seconds to build the Make Parallel
            # dialog after the menu click (observed 5-20 s on a first run).
            existing = cls._wait_window(max(timeout, 30.0))
            if existing is None:
                # Fall back to the Ctrl+Space command search, which opens the
                # same docked dialog.
                op.invoke_search_command("Make Parallel")
                existing = cls._wait_window(max(timeout, 40.0))
        if existing is None:
            raise RuntimeError("Make Parallel dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    @staticmethod
    def _wait_window(timeout: float) -> Window | None:
        deadline = _now() + timeout
        while _now() < deadline:
            found = _dialog_window()
            if found is not None:
                return found
            time.sleep(0.3)
        return None

    def exists(self) -> bool:
        return _dialog_window() is not None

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
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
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
            raise LookupError("Make Parallel label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # -------------------------------------------------------------- groups
    def group(self, name: str) -> _TrimPart:
        """Collapsible Motion Face / Stationary Face / Motion Group header."""
        return _MakeParallelGroup(self, name)

    def expand(self, name: str) -> None:
        self.group(name).expand()

    def collapse(self, name: str) -> None:
        self.group(name).collapse()

    # ---------------------------------------------------------------- tabs
    def show_results(self) -> None:
        self.results.show()

    def show_face_finder(self) -> None:
        self.face_finder.show()

    def show_reference(self) -> None:
        """Switch the Motion Group panel to the Reference tab."""
        source = self.lines()
        wanted = _label_key("Reference")
        matches = [item for item in source if _label_key(item.text) == wanted
                   and item.y < self.window.rect.y + 360]
        if matches:
            matches.sort(key=lambda item: (item.y, item.x))
            self.window.focus()
            self.op.click(*matches[0].center)
            self.op.wait(0.8)

    @property
    def reference_tab(self) -> "MakeParallelReference":
        return self.reference

    def reference_value(self) -> str | None:
        self.show_reference()
        return self.reference.value()

    # ------------------------------------------------------------ operations
    def select_motion(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.motion_face.select_at(x, y, settle=settle)

    def select_stationary(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.stationary_face.select_at(x, y, settle=settle)

    def select_motion_group(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.motion_group.select_at(x, y, settle=settle)

    def specify_point(self, x: int, y: int, *, settle: float = 1.2) -> None:
        """Use the optional Through Point group and infer a point."""
        self.through_point.specify(x, y, settle=settle)

    def through_point_active(self) -> bool:
        return self.through_point.active()

    def through_point_set(self) -> bool:
        return self.through_point.is_set()

    def show_result(self) -> None:
        self.footer.show_result()
        self.op.wait(1.2)

    def preview(self, enabled: bool) -> None:
        if self.footer.preview_enabled() != bool(enabled):
            self.footer.toggle_preview()
            self.op.wait(0.4)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def close(self) -> None:
        if self.exists():
            self.footer.cancel()

    # ----------------------------------------------------------------- alert
    def alert_text(self) -> str:
        """Text of the floating NX ``Alert Dialog`` window, if one is open."""
        for window in windows():
            if (window.process == "ugraf.exe"
                    and window.title.strip() == "Alert Dialog"):
                return " ".join(item.text for item in self.op.ocr(window=window))
        return ""

    def dismiss_alert(self) -> None:
        for window in windows():
            if (window.process == "ugraf.exe"
                    and window.title.strip() == "Alert Dialog"):
                window.focus()
                self.op.click(window.rect.x + window.rect.width - 16,
                              window.rect.y + 16)
                self.op.wait(0.6)
                return


class _MakeParallelGroup(_TrimPart):
    """A collapsible group header in the Make Parallel dialog."""

    _CHILDREN = {
        "Motion Face": ("Select Face",),
        "Stationary Face": ("Select Face",),
        "Through Point": ("Specify Point",),
        "Motion Group": ("Select Face", "Results", "Settings", "Reference"),
    }

    def __init__(self, dialog: MakeParallelDialog, name: str) -> None:
        super().__init__(dialog)
        self.name = name
        self.dialog = dialog

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.name)
        matches = [item for item in source if _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Make Parallel group %r not found" % self.name)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def expanded(self) -> bool:
        source = self.lines()
        header = self.header(lines=source)
        children = {_label_key(name) for name in self._CHILDREN[self.name]}
        return any(item.y > header.y and item.y < header.y + 80
                   and _label_key(item.text) in children
                   for item in source)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.8)

    def toggle(self) -> None:
        self.click()

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()
