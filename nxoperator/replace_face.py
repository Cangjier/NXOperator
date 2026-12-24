"""Objects for the NX 2606 **Replace Face** dialog.

The synchronous-modelling command is reached from Home > Synchronous Modeling >
Replace (or from the command search ``Replace Face``).  The dialog is wrapped as
objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    rf = op.open_replace_face()

    rf.original.select_at(900, 600)        # Original Face (one or more faces)
    rf.replacement.select_at(1100, 440)    # Replacement Face (face or datum plane)
    rf.reverse_direction()                 # Reverse Direction
    rf.offset.set(10)                      # Offset in mm
    rf.settings.expand()
    rf.settings.overflow.set_mode("Extend Change Face")
    rf.settings.free_edge.set_mode("Along Vector")
    rf.settings.vector.choose_axis("ZC")   # Specify Vector row
    rf.preview.set_checked(False)
    rf.show_result()
    rf.apply()                             # creates the feature (dialog stays open)
    rf.ok()                                # creates the feature and closes

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Original Face** - ``Select Face (n)`` with the viewport HUD: ``Single Face``
  / ``Tangent Faces`` / ``Adjacent Faces`` / ``Feature Faces`` / ``Region
  Faces`` / ``Boss or Pocket Faces`` / ``Rib Faces`` / ``Slot Faces``.  The HUD
  also carries the ``...`` Options window (``Chain Between``, ``Tangent Angle
  (Degrees)``) and the vertical-dots menu (``Selection Scene Bar`` / ``Selection
  Group`` / ``Reset Scene Bar`` / ``Customize...``).
* **Replacement Face** - ``Select Face (n)`` accepts one or more faces or a
  single datum plane, from the same body or another body.
* **Reverse Direction**, **Offset** (mm).
* **Settings** - **Overflow Behavior** (``Automatic`` / ``Extend Change Face``
  / ``Extend Incident Face`` / ``Extend Cap Face``) and **Free Edge Projection**
  (``Normal to Face`` / ``Along Vector`` with a ``Specify Vector`` row whose
  palette / full Vector dialog match the NX 2606 Vector dialog).
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Replace Face (Less)/(More), Save Favorite, Save
  Favorite As..., Collapse Dialog, Reset, Help).
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "REPLACE_FACE_HUD_FILTERS",
    "REPLACE_FACE_OVERFLOW_BEHAVIORS",
    "REPLACE_FACE_FREE_EDGE_PROJECTIONS",
    "REPLACE_FACE_GEAR_ITEMS",
    "REPLACE_FACE_VECTOR_METHODS",
    "REPLACE_FACE_VECTOR_AXES",
    "REPLACE_FACE_VECTOR_TYPES",
    "ReplaceFaceMenu",
    "ReplaceFaceGroup",
    "ReplaceFaceSelection",
    "ReplaceFaceCheck",
    "ReplaceFaceHud",
    "ReplaceFaceHudOptions",
    "ReplaceFaceSettings",
    "ReplaceFaceVector",
    "ReplaceFaceVectorDialog",
    "ReplaceFaceFooter",
    "ReplaceFaceDialogOptions",
    "ReplaceFaceFavoriteDialog",
    "ReplaceFaceDialog",
]

#: The viewport face-rule dropdown of the selection HUD.
REPLACE_FACE_HUD_FILTERS = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Region Faces",
    "Boss or Pocket Faces",
    "Rib Faces",
    "Slot Faces",
)

REPLACE_FACE_OVERFLOW_BEHAVIORS = (
    "Automatic",
    "Extend Change Face",
    "Extend Incident Face",
    "Extend Cap Face",
)

REPLACE_FACE_FREE_EDGE_PROJECTIONS = ("Normal to Face", "Along Vector")

REPLACE_FACE_GEAR_ITEMS = (
    "Replace Face (Less)",
    "Replace Face (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

REPLACE_FACE_VECTOR_AXES = ("XC", "YC", "ZC", "-XC", "-YC", "-ZC")

#: Icon-only entries of the ``Specify Vector`` palette.
REPLACE_FACE_VECTOR_METHODS = {
    "inferred": "Inferred Vector",
    "two_points": "Two Points",
    "at_angle_to_xc": "At Angle to XC",
    "curve_axis": "Curve/Axis Vector",
    "face_normal": "Face/Plane Normal",
}

REPLACE_FACE_VECTOR_TYPES = (
    "Inferred Vector",
    "Two Points",
    "At Angle to XC",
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
    "By Coefficients",
    "By Expression",
)

#: Offsets inside the open icon palette, measured from the palette's top-left
#: (NX 2606 1832x1026).  The palette is a separate 36x420 window, so its
#: position relative to the dialog row changes between dialogs.
_AXIS_OFFSETS = {"XC": 171, "YC": 203, "ZC": 235,
                 "-XC": 267, "-YC": 299, "-ZC": 331}

_METHOD_OFFSETS = {
    "two_points": 48,
    "at_angle_to_xc": 80,
    "curve_axis": 113,
    "face_normal": 146,
}


class ReplaceFaceMenu(TrimMenu):
    """A popup menu opened from the Replace Face dialog."""


class ReplaceFaceCheck(TrimCheck):
    """A checkbox whose checked state is read from the NX check stroke."""

    def checked(self) -> bool:
        """Read the teal check stroke inside the box (the box border is grey)."""
        line = self.line()
        rect = self.window.rect
        shot = self.op.screenshot(window=self.window)
        x0 = max(rect.x + 4, line.x - 13)
        x1 = min(rect.x + rect.width - 1, line.x - 1)
        y0 = max(rect.y, line.y + 4)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 3)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if (g > r + 20 and b > r + 20 and g > 90 and b > 110
                        and r < 120 and g < 200 and b < 220):
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        """Toggle the box, retrying once if the first click did not land."""
        before = self.checked()
        line = self.line()
        # The box sits just left of the label; line.x moves when OCR includes
        # the check glyph, so aim at the box centre rather than at its edge.
        rect = self.window.rect
        x = max(rect.x + 5, min(line.x - 7, rect.x + rect.width - 5))
        y = self._row_y(line)
        for _attempt in range(2):
            self.window.focus()
            self.op.click(x, y)
            self.op.wait(1.2)
            if self.checked() != before:
                return


class ReplaceFaceGroup(TrimFold):
    """A collapsible group header such as ``Original Face``."""

    def click(self) -> None:
        header = self.header()
        self.window.focus()
        x = max(self.window.rect.x + 5, header.x - 7)
        self.op.click(x, self._row_y(header))
        self.op.wait(0.7)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        group_keys = {_label_key("Original Face"),
                      _label_key("Replacement Face")}
        later = [item.y for item in lines
                 if _label_key(item.text) in group_keys
                 and item.y > header.y + 2]
        limit = min(later) if later else 10 ** 6
        return any(item.y > header.y and item.y < limit
                   and _label_key(item.text).startswith("selectface")
                   for item in lines)


class ReplaceFaceSelection(_TrimPart):
    """An ``Original Face`` / ``Replacement Face`` ``Select Face (n)`` row."""

    def __init__(self, dialog: "ReplaceFaceDialog", label: str = "Select Face",
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.prefix = "".join(label.split())

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        rows = [item for item in source
                if _label_key(item.text).startswith("selectface")]
        rows.sort(key=lambda item: (item.y, item.x))
        if not rows:
            raise LookupError("Replace Face selection row %r not found"
                              % self.label)
        # A collapsed Original Face / Replacement Face group hides its row;
        # assign each visible row to its nearest group header instead of
        # relying on the visible occurrence index.
        headers = []
        for name, side in (("Original Face", 0), ("Replacement Face", 1)):
            matches = [item for item in source
                       if _label_key(item.text) == _label_key(name)]
            if matches:
                headers.append((min(item.y for item in matches), side))
        headers.sort()
        if headers:
            for candidate in rows:
                above = [header for header in headers if header[0] < candidate.y]
                if above and max(above, key=lambda h: h[0])[1] == self.occurrence:
                    return candidate
        if len(rows) > self.occurrence:
            return rows[self.occurrence]
        if self.occurrence == 1 and rows:
            return rows[-1]
        return rows[0]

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

    def _wait_count(self, before: int, *, timeout: float = 4.0) -> int:
        value = self.count()
        deadline = time.time() + timeout
        while time.time() < deadline:
            if value != before:
                return value
            self.op.wait(0.3)
            value = self.count()
        return value

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Activate the row and pick a face / datum plane, adding to the set."""
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        return self._wait_count(before)

    def deselect_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Remove a picked face / datum plane (Shift + click in NX)."""
        before = self.count()
        self.activate()
        self.op.modified_click(x, y, modifiers=("shift",))
        self.op.wait(max(settle, 1.0))
        return self._wait_count(before)


class ReplaceFaceHud:
    """The viewport selection HUD shown while a selection row is active."""

    FILTER_KEYS = {_label_key(name) for name in REPLACE_FACE_HUD_FILTERS}

    def __init__(self, dialog: "ReplaceFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if _label_key(item.text) in self.FILTER_KEYS]
        if not matches:
            raise LookupError("Replace Face selection HUD is not visible")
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
        return _canonical(line.text, REPLACE_FACE_HUD_FILTERS) or line.text.strip()

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def open_filter_menu(self) -> ReplaceFaceMenu:
        line = self.line()
        point = (line.x + 150, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 30 <= item.x <= line.x + 300
                 and line.y + 8 <= item.y <= line.y + 260
                 and _label_key(item.text) in self.FILTER_KEYS]
        if not popup:
            raise LookupError("Replace Face face-rule menu did not open")
        return ReplaceFaceMenu(self.dialog, line.y, popup, point)

    def set_filter(self, name: str) -> None:
        match = _canonical(name, REPLACE_FACE_HUD_FILTERS)
        if match is None:
            raise ValueError("unknown Replace Face face rule: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.6)

    def open_options(self) -> "ReplaceFaceHudOptions":
        line = self.line()
        point = (line.x + 189, self._row_y(line))
        self.op.click(*point)
        self.op.wait(1.0)
        return ReplaceFaceHudOptions(self.dialog)

    def open_shortcut_menu(self) -> ReplaceFaceMenu:
        line = self.line()
        point = (line.x + 205, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 420
                 and line.y <= item.y <= line.y + 320
                 and item.text.strip()]
        if not popup:
            raise LookupError("Replace Face HUD shortcut menu did not open")
        return ReplaceFaceMenu(self.dialog, line.y, popup, point)


class ReplaceFaceHudOptions(_TrimPart):
    """The ``...`` Options window of the Replace Face selection HUD."""

    TITLE = "Options"

    def __init__(self, dialog: "ReplaceFaceDialog") -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if any(_label_key(item.text) == "chainbetween" for item in lines):
                return lines
            self.op.wait(0.3)
        return lines

    def _line(self, label: str) -> "OcrLine":
        wanted = _label_key(label)
        matches = [item for item in self.lines()
                   if _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Options label %r not found" % label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        rect = self.window.rect
        shot = self.op.screenshot(window=self.window)
        x0 = max(rect.x + 4, line.x - 13)
        x1 = min(rect.x + rect.width - 1, line.x)
        y0 = max(rect.y, line.y + 4)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 3)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if (g > r + 20 and b > r + 20 and g > 90 and b > 110
                        and r < 120 and g < 200 and b < 220):
                    hits += 1
        return hits >= 3

    def chain_between_checked(self) -> bool:
        return self._checkbox_checked(self._line("Chain Between"))

    def toggle_chain_between(self) -> None:
        line = self._line("Chain Between")
        self.window.focus()
        self.op.click(line.x - 6, self._row_y(line))
        self.op.wait(0.5)

    def tangent_angle(self) -> float | None:
        line = self._line("Tangent Angle (Degrees)")
        value = self._value_line(line, numeric=True)
        if value is None:
            return None
        text = "".join(ch for ch in value.text
                       if ch.isdigit() or ch in ".-")
        try:
            return float(text)
        except ValueError:
            return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self._line("Tangent Angle (Degrees)")
        value_line = self._value_line(line, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 180), self._row_y(line)
        self.window.focus()
        _TrimPart._set_text_row(self.op, x, y, value)

    def close(self) -> None:
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "close"), None)
        self.window.focus()
        if line is not None:
            self.op.click(*line.center)
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 18,
                          self.window.rect.y + 12)
        self.op.wait(0.6)

    def __enter__(self) -> "ReplaceFaceHudOptions":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()


class ReplaceFaceVectorDialog(_TrimPart):
    """The separate **Vector** dialog opened from the ``...`` row button."""

    TITLE = "Vector"
    TYPES = REPLACE_FACE_VECTOR_TYPES

    def __init__(self, dialog: "ReplaceFaceDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(4):
            self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)
            lines = self.op.ocr(window=self.window)
            if any("vectororientation" in _label_key(item.text)
                   for item in lines):
                return lines
            self.op.wait(0.4)
        return lines

    def _type_line(self, *,
                   lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        header = self.find("Vector Orientation", lines=source)
        candidates = [item for item in source
                      if item.y < header.y and item.y >= self.window.rect.y + 20
                      and item.x >= self.window.rect.x + 10]
        candidates.sort(key=lambda item: (item.y, item.x))
        if not candidates:
            raise LookupError("Vector dialog type field not found")
        return candidates[0]

    def type(self) -> str | None:
        try:
            return self._type_line().text.strip()
        except LookupError:
            return None

    def open_type_menu(self) -> list["OcrLine"]:
        line = self._type_line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.9)
        return self.op.ocr(region=(self.window.rect.x - 60, line.y,
                                   self.window.rect.width + 120, 600))

    def set_type(self, name: str) -> str:
        canonical = _canonical(name, self.TYPES)
        if canonical is None:
            raise ValueError("unknown Vector type: %r" % name)
        menu_lines = self.open_type_menu()
        matches = [item for item in menu_lines
                   if "".join(item.text.split()).lower() ==
                   "".join(canonical.split()).lower()]
        if not matches:
            self.op.chord("escape")
            self.op.wait(0.4)
            raise LookupError("Vector type %r not found" % name)
        matches.sort(key=lambda item: (item.y, item.x))
        self.op.click(*matches[0].center)
        self.op.wait(0.6)
        return canonical

    def reverse_direction(self) -> None:
        line = self.find("Reverse Direction")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.5)

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)


class ReplaceFaceVector(_TrimPart):
    """The ``Specify Vector`` row inside Settings (Free Edge Projection)."""

    def __init__(self, dialog: "ReplaceFaceDialog") -> None:
        super().__init__(dialog)

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Vector", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def specified(self, *, timeout: float = 1.5) -> bool:
        """True once the row shows NX's green check instead of just the label."""
        deadline = time.time() + timeout
        while True:
            line = self.line()
            rect = self.window.rect
            try:
                shot = self.op.screenshot(window=self.window)
            except Exception:
                return line.x > rect.x + 20
            x0 = rect.x + 5
            x1 = min(rect.x + rect.width - 1, line.x)
            y0 = line.y + 1
            y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
            hits = 0
            for y in range(y0, y1):
                for x in range(x0, x1):
                    try:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    except Exception:
                        continue
                    if g > 150 and g > r + 25 and g > b + 25:
                        hits += 1
            if hits >= 3:
                return True
            if time.time() >= deadline:
                return False
            self.op.wait(0.3)

    def open_vector_menu(self) -> ReplaceFaceMenu:
        line = self.line()
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 22,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 380 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y - 30 <= item.y <= line.y + 420]
        if not popup:
            raise LookupError("Replace Face vector palette did not open")
        return ReplaceFaceMenu(self.dialog, line.y, popup, point)

    def _palette_point(self, *, offset: int, use_axis_x: bool) -> tuple[int, int]:
        palette = self._palette_window()
        return (palette.rect.x + palette.rect.width // 2,
                palette.rect.y + offset)

    def _palette_window(self, *, timeout: float = 3.0) -> Window:
        deadline = time.time() + timeout
        while time.time() < deadline:
            for w in windows():
                if (w.process == "ugraf.exe" and not w.title.strip()
                        and 20 <= w.rect.width <= 80
                        and 300 <= w.rect.height <= 520):
                    return w
            time.sleep(0.15)
        raise LookupError("Replace Face vector palette did not open")

    def choose_axis(self, axis: str, *, menu_open: bool = False) -> str:
        key = axis.strip().upper()
        if key not in REPLACE_FACE_VECTOR_AXES:
            raise ValueError("unknown vector axis: %r" % axis)
        line = self.line()
        arrow = (self.window.rect.x + self.window.rect.width - 22,
                 self._row_y(line))
        if not menu_open:
            self.window.focus()
            self.op.click(*arrow)
            self.op.wait(0.9)
            self._palette_window()
        self.op.click(*self._palette_point(offset=_AXIS_OFFSETS[key],
                                           use_axis_x=True))
        self.op.wait(1.2)
        return key

    def choose_method(self, method: str, *, menu_open: bool = False) -> str:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in _METHOD_OFFSETS:
            raise ValueError("unknown vector method: %r" % method)
        line = self.line()
        arrow = (self.window.rect.x + self.window.rect.width - 22,
                 self._row_y(line))
        if not menu_open:
            self.window.focus()
            self.op.click(*arrow)
            self.op.wait(0.9)
            self._palette_window()
        self.op.click(*self._palette_point(offset=_METHOD_OFFSETS[key],
                                           use_axis_x=False))
        self.op.wait(0.8)
        return REPLACE_FACE_VECTOR_METHODS[key]

    def open_vector_dialog(self, *, timeout: float = 12.0):
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 80,
                      self._row_y(line))
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == ReplaceFaceVectorDialog.TITLE),
                         None)
            if found is not None:
                return ReplaceFaceVectorDialog(self.dialog, found)
            time.sleep(0.2)
        raise RuntimeError("Vector dialog did not appear")

    def infer(self, x: int, y: int) -> None:
        """Press the lightning button, then pick the object to infer from."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 47,
                      self._row_y(line))
        self.op.wait(0.8)
        self.op.click(x, y)
        self.op.wait(1.0)

    def clear(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 105,
                      self._row_y(line))
        self.op.wait(0.6)


class ReplaceFaceSettings(TrimFold):
    """The Settings group (Overflow Behavior / Free Edge Projection)."""

    def __init__(self, dialog: "ReplaceFaceDialog") -> None:
        super().__init__(dialog, "Settings")
        self.overflow = TrimChoice(dialog, "Overflow Behavior",
                                   REPLACE_FACE_OVERFLOW_BEHAVIORS)
        self.free_edge = TrimChoice(dialog, "Free Edge Projection",
                                    REPLACE_FACE_FREE_EDGE_PROJECTIONS)
        self.vector = ReplaceFaceVector(dialog)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key("Overflow Behavior"),
                _label_key("Free Edge Projection"),
                _label_key("Specify Vector")}
        return any(item.y > header.y and item.y <= header.y + 160
                   and _label_key(item.text) in keys
                   and abs(item.x - header.x) < 160
                   for item in lines)


class ReplaceFaceFooter(TrimFooter):
    """Preview, Show Result, OK, Apply, Cancel."""


class ReplaceFaceFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""

    def _fill(self, label: str, text: str) -> None:
        # In Replace Face's Save Favorite As the entry box sits one row below
        # the label.  Avoid the inherited Delete-key clearing: when the click
        # misses the entry, Delete on the viewport starts NX's Delete command.
        line = self._field_line(label)
        x = self.window.rect.x + 200
        y = line.y + line.height + 14
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.2)
        self.op.click(x, y, count=3)
        self.op.wait(0.2)
        self.op.type_text(text)
        self.op.wait(0.2)


class ReplaceFaceDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> ReplaceFaceMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in REPLACE_FACE_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite", "savefavoriteas",
                      "collapsedialog", "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 210
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Replace Face Dialog Options menu did not open")
        return ReplaceFaceMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Replace Face dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Replace Face (%s)" % match)
        except LookupError:
            menu.close()
            raise
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> ReplaceFaceFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(ReplaceFaceFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return ReplaceFaceFavoriteDialog(self.dialog, win)


class ReplaceFaceDialog:
    """The whole NX Replace Face dialog and its group objects."""

    TITLE = "Replace Face"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.original = ReplaceFaceSelection(self, "Select Face", 0)
        self.replacement = ReplaceFaceSelection(self, "Select Face", 1)
        self.reverse = TrimRowButton(self, "Reverse Direction")
        self.offset = TrimValue(self, "Offset")
        self.settings = ReplaceFaceSettings(self)
        self.preview = ReplaceFaceCheck(self, "Preview")
        self.footer = ReplaceFaceFooter(self)
        self.dialog_options = ReplaceFaceDialogOptions(self)
        self.hud = ReplaceFaceHud(self)
        self.original_group = ReplaceFaceGroup(self, "Original Face")
        self.replacement_group = ReplaceFaceGroup(self, "Replacement Face")

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "ReplaceFaceDialog":
        """Return the open Replace Face dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            opened = False
            try:
                op.invoke_search_command("Replace Face")
                opened = True
            except Exception:
                opened = False
            deadline = time.time() + max(timeout, 4.0)
            while time.time() < deadline and existing is None:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is None:
                    time.sleep(0.25)
            if existing is None and not opened:
                main = op.focus()
                # Home > Synchronous Modeling > Replace ribbon tile.
                op.click(main.rect.x + 865, main.rect.y + 87)
                deadline = time.time() + max(timeout, 4.0)
                while time.time() < deadline and existing is None:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is None:
                        time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Replace Face dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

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
            raise LookupError("Replace Face label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    def wait_idle(self, *, timeout: float = 20.0) -> None:
        """Wait for NX's ``Work in Progress`` preview window to disappear."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            busy = any(w.process == "ugraf.exe"
                       and w.title.strip() == "Work in Progress"
                       for w in windows())
            if not busy:
                return
            self.op.wait(0.4)
        raise TimeoutError("Replace Face preview is still running")

    def reverse_direction(self) -> None:
        self.reverse.click()

    def set_offset(self, value: float | int | str) -> None:
        self.offset.set(value)

    def offset_value(self) -> float | None:
        return self.offset.value()

    def preview_enabled(self) -> bool:
        return self.preview.checked()

    def toggle_preview(self) -> None:
        self.preview.toggle()

    def show_result(self) -> None:
        self.footer.show_result()

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def set_style(self, style: str) -> str:
        return self.dialog_options.set_style(style)

    def save_favorite_as(self) -> ReplaceFaceFavoriteDialog:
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
        self.dialog_options.close()
