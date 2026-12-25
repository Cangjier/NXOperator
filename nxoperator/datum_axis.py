"""Objects for the NX 2606 **Datum Axis** dialog.

The command is reached from Home > Construction > Datum > Datum Axis (or the
Command Search) and opens a 322 px wide docked window titled ``Datum Axis``.
The NX 2606 dialog has nine Type rows plus a **Show Shortcuts** toggle, two
common groups (Axis Orientation, Settings) and a footer with OK / Apply /
Cancel::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    axis = op.open_datum_axis()
    axis.type.set("Point and Direction")
    axis.point.set(50, 30, 30)                # Point dialog (XC/YC/ZC)
    vector = axis.vector.open_dialog()
    vector.set_type("ZC-axis")
    vector.ok()
    axis.footer.ok()

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Type** - Inferred, Intersection, Curve/Face Axis, On Curve Vector,
  XC-axis, YC-axis, ZC-axis, Point and Direction and Two Points, plus the
  Show Shortcuts toggle that replaces the Type row with XC / YC / ZC
  shortcut buttons.
* **Selection rows** - Inferred / Intersection / Curve or Face expose
  ``Select Object (n)`` rows (two rows for Intersection); On Curve Vector
  exposes ``Select Curve (n)``.  Rows are real viewport pickers.
* **On Curve Vector** - Location (Arc Length, % Arc Length, Through Point,
  Show Shortcuts), the Arc Length value in mm and Orientation (Tangent,
  Normal, Bi-normal, Perpendicular to Object, Parallel to Object).
* **Point and Direction / Two Points** - ``Specify Point``, ``Specify From
  Point``, ``Specify To Point`` each open the NX Point dialog (``...``) and
  their quick-method palette; ``Specify Vector`` opens the NX Vector dialog
  and its icon-only quick palette.  Point and Direction also has Direction
  Orientation (Parallel to Vector / Perpendicular to Vector).
* **Sections** - Axis Orientation (Reverse Direction) and Settings
  (Associative).
* **Footer** - OK / Apply / Cancel.  Title bar - Reset, Help, Close (the
  leading gear glyph is the command icon, not a menu).
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .block import BlockPointRow
from .block import BlockPointDialog
from .cylinder import CylinderVector
from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
)

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "DATUM_AXIS_TITLE",
    "DATUM_AXIS_TYPES",
    "DATUM_AXIS_MENU",
    "DATUM_AXIS_LOCATIONS",
    "DATUM_AXIS_LOCATION_MENU",
    "DATUM_AXIS_ORIENTATIONS",
    "DATUM_AXIS_DIRECTIONS",
    "DatumAxisMenu",
    "DatumAxisType",
    "DatumAxisLocationChoice",
    "DatumAxisDirectionChoice",
    "DatumAxisSelection",
    "DatumAxisPointRow",
    "DatumAxisVectorRow",
    "DatumAxisOnCurve",
    "DatumAxisAxisOrientation",
    "DatumAxisSettings",
    "DatumAxisDialogOptions",
    "DatumAxisDialog",
]

DATUM_AXIS_TITLE = "Datum Axis"

#: The Type dropdown of the NX 2606 Datum Axis dialog, in menu order.
DATUM_AXIS_TYPES = (
    "Inferred",
    "Intersection",
    "Curve/Face Axis",
    "On Curve Vector",
    "XC-axis",
    "YC-axis",
    "ZC-axis",
    "Point and Direction",
    "Two Points",
)

#: The Type menu and its Show/Hide Shortcuts toggle row.
DATUM_AXIS_MENU = DATUM_AXIS_TYPES + ("Show Shortcuts",)

#: Location dropdown of the On Curve Vector type.
DATUM_AXIS_LOCATIONS = ("Arc Length", "% Arc Length", "Through Point")

#: The Location menu also carries the Show/Hide Shortcuts toggle.
DATUM_AXIS_LOCATION_MENU = DATUM_AXIS_LOCATIONS + ("Show Shortcuts",)

#: Orientation dropdown of the On Curve Vector type.
DATUM_AXIS_ORIENTATIONS = (
    "Tangent",
    "Normal",
    "Bi-normal",
    "Perpendicular to Object",
    "Parallel to Object",
)

#: Direction Orientation dropdown of the Point and Direction type.
DATUM_AXIS_DIRECTIONS = ("Parallel to Vector", "Perpendicular to Vector")

#: Title-bar buttons, measured from the dialog's right edge on 1832x1026.
_RESET_FROM_RIGHT = 58
_HELP_FROM_RIGHT = 39
_CLOSE_FROM_RIGHT = 17


def _compact(text: str) -> str:
    """Letters/digits only, lower case: tolerant of OCR icons and dashes."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _type_name(text: str) -> str | None:
    """Map one OCR line from the Type menu to a canonical Type name."""
    key = _compact(text)
    if not key:
        return None
    for name in DATUM_AXIS_TYPES:
        want = _compact(name)
        if key == want or key.endswith(want):
            return name
    if "showshortcuts" in key:
        return "Show Shortcuts"
    if "hideshortcuts" in key:
        return "Hide Shortcuts"
    return None


def _location_name(text: str) -> str | None:
    """Map a Location menu line to Arc Length / % Arc Length / Through Point."""
    raw = str(text)
    key = _compact(raw)
    if "throughpoint" in key:
        return "Through Point"
    if "arclength" in key:
        return "% Arc Length" if "%" in raw else "Arc Length"
    if "showshortcuts" in key:
        return "Show Shortcuts"
    if "hideshortcuts" in key:
        return "Hide Shortcuts"
    return None


def _orientation_name(text: str) -> str | None:
    key = _compact(text)
    for name in DATUM_AXIS_ORIENTATIONS:
        want = _compact(name)
        if key == want or key.endswith(want):
            return name
    return None


class DatumAxisMenu(TrimMenu):
    """A popup menu opened from the Datum Axis dialog."""

    def choose_type(self, name: str, *, op: "NXOperator") -> None:
        """Choose a Type row, falling back to a fitted row position.

        OCR sometimes drops a middle row from the popup.  The rows are evenly
        spaced, so a missing row can be located from the rows that were
        recognised.
        """
        match = _canonical(name, DATUM_AXIS_TYPES)
        if match is not None:
            try:
                self.choose(match)
                return
            except LookupError:
                pass
        wanted = match if match is not None else name
        known: list[tuple[int, "OcrLine"]] = []
        for line in self._lines:
            index = _type_index(line.text)
            if index is not None:
                known.append((index, line))
        if not known:
            raise LookupError("Datum Axis Type menu rows were not readable")
        target_index = _type_index(wanted)
        if target_index is None:
            raise ValueError("unknown Datum Axis type: %r" % name)
        known.sort(key=lambda item: item[0])
        target = next((line for index, line in known if index == target_index), None)
        if target is None:
            if len(known) == 1:
                y = known[0][1].y + (target_index - known[0][0]) * 21.4
            else:
                (i0, l0), (i1, l1) = known[0], known[-1]
                y = l0.y + (target_index - i0) * ((l1.y - l0.y) / (i1 - i0))
            x = known[0][1].x + 40
            op.click(x, int(round(y)))
        else:
            op.click(*target.center)
        self._open = False


def _type_index(text: str) -> int | None:
    name = _type_name(text)
    if name is None:
        return None
    if name in DATUM_AXIS_TYPES:
        return DATUM_AXIS_TYPES.index(name)
    return len(DATUM_AXIS_TYPES)


class DatumAxisType(_TrimPart):
    """The top Type dropdown of the Datum Axis dialog."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 62
                   and _type_name(item.text) in DATUM_AXIS_TYPES]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def shortcuts_shown(self, *, lines: Sequence["OcrLine"] | None = None) -> bool:
        """Whether the shortcut row (XC / YC / ZC buttons) replaces the Type row.

        XC-axis / YC-axis / ZC-axis are often mis-read by OCR, so the Type row
        is not proof by itself.  Read the toggle label from the dropdown menu
        and leave the menu without changing it.
        """
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        self._close_menu()
        return toggle == "hide"

    def value(self) -> str | None:
        line = self._type_line()
        if line is None:
            return None
        name = _type_name(line.text)
        return name if name in DATUM_AXIS_TYPES else line.text.strip()

    mode = value

    def open_menu(self) -> DatumAxisMenu:
        line = self._type_line()
        rect = self.window.rect
        # The Type / shortcut row is always the first row under the title
        # (y = 49 on this layout).  Do not derive it from OCR: XC-axis,
        # YC-axis and ZC-axis are often mis-read, and the row must still open.
        row_y = rect.y + 42 if line is None else min(line.y, rect.y + 42)
        point = (rect.x + rect.width - 25, row_y + 8)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if rect.x - 45 <= item.x <= rect.x + rect.width + 5
                 and row_y - 4 <= item.y <= row_y + 400
                 and (_type_name(item.text) is not None)]
        if not popup:
            raise LookupError("Datum Axis Type menu did not open")
        return DatumAxisMenu(self.dialog, row_y, popup, point)

    def _shortcut_toggle(self, menu: DatumAxisMenu) -> str | None:
        """Return ``show``/``hide`` according to the menu's toggle row."""
        texts = [_compact(line.text) for line in menu._lines]
        if any("hideshortcuts" in text for text in texts):
            return "hide"
        if any("showshortcuts" in text for text in texts):
            return "show"
        return None

    def _close_menu(self) -> None:
        """Close an open popup without changing the command (click title)."""
        rect = self.window.rect
        self.op.click(rect.x + 110, rect.y + 12)
        self.op.wait(0.4)

    def set(self, name: str) -> str:
        match = _canonical(str(name), DATUM_AXIS_TYPES)
        if match is None:
            raise ValueError("unknown Datum Axis type: %r" % name)
        if self.value() == match:
            return match
        for _attempt in range(4):
            menu = self.open_menu()
            toggle = self._shortcut_toggle(menu)
            if toggle == "hide":
                # Shortcuts replace the Type row.  Restore the Type row first.
                menu.choose("Hide Shortcuts")
                self.op.wait(0.7)
                self.dialog.refresh()
                continue
            menu.choose_type(match, op=self.op)
            self.op.wait(1.0)
            self.dialog.refresh()
            if self.value() == match:
                return match
            # A mis-read short axis name (XC-axis/YC-axis/ZC-axis) still means
            # the click may have succeeded; accept it when the dialog shrank
            # to the three-row shortcut layout.
            if self.value() is None and match in ("XC-axis", "YC-axis", "ZC-axis"):
                return match
            self._close_menu()
        raise RuntimeError("could not set Datum Axis type %r" % match)

    set_type = set
    set_mode = set
    choose = set

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        if toggle is None:
            raise LookupError("Datum Axis shortcut toggle row not found")
        item = "Hide Shortcuts" if toggle == "hide" else "Show Shortcuts"
        menu.choose(item)
        self.op.wait(0.7)
        self.dialog.refresh()

    def show_shortcuts(self) -> None:
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        if toggle == "show":
            menu.choose("Show Shortcuts")
            self.op.wait(0.7)
            self.dialog.refresh()
        else:
            self._close_menu()

    def hide_shortcuts(self) -> None:
        menu = self.open_menu()
        toggle = self._shortcut_toggle(menu)
        if toggle == "hide":
            menu.choose("Hide Shortcuts")
            self.op.wait(0.7)
            self.dialog.refresh()
        else:
            self._close_menu()


class DatumAxisLocationChoice(TrimChoice):
    """The On Curve Vector Location dropdown (handles the ``%`` glyph)."""

    def value(self) -> str | None:
        line = self.value_line()
        if line is None:
            return None
        return line.text.strip()

    def mode(self) -> str | None:
        raw = self.value()
        if raw is None:
            return None
        name = _location_name(raw)
        return name if name is not None else raw

    def open_location_menu(self) -> TrimMenu:
        return self.open_menu()

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(str(mode), DATUM_AXIS_LOCATIONS)
        if canonical is None:
            raise ValueError("unknown Datum Axis location: %r" % mode)
        menu = self.open_menu()
        rows: dict[int, list["OcrLine"]] = {}
        for line in menu._lines:
            rows.setdefault(round(line.y / 10), []).append(line)
        target = None
        target_name = None
        for bucket in rows.values():
            joined = " ".join(line.text for line in sorted(bucket, key=lambda i: i.x))
            name = _location_name(joined)
            if name is not None:
                if canonical == name:
                    target = min(bucket, key=lambda i: (i.y, i.x))
                    target_name = name
                    break
        if target is None:
            # Fall back to the plain TrimMenu text match (single-line rows).
            menu.choose(canonical)
            self.op.wait(0.6)
            self.dialog.refresh()
            return
        if target_name != canonical:
            raise LookupError("Datum Axis location %r is not in the menu" % mode)
        self.op.click(*target.center)
        self.op.wait(0.6)
        self.dialog.refresh()

    set = set_mode


class DatumAxisDirectionChoice(TrimChoice):
    """The Point and Direction Orientation dropdown.

    Its two rows wrap over lines in OCR, so rows are grouped by their y
    coordinate before matching.
    """

    def mode(self) -> str | None:
        raw = self.value()
        if raw is None:
            return None
        canonical = _canonical(raw.replace("to", " to "), DATUM_AXIS_DIRECTIONS)
        return canonical if canonical is not None else raw

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(str(mode), DATUM_AXIS_DIRECTIONS)
        if canonical is None:
            raise ValueError("unknown Datum Axis direction: %r" % mode)
        menu = self.open_menu()
        groups: dict[int, list["OcrLine"]] = {}
        for line in menu._lines:
            groups.setdefault(round(line.y / 8), []).append(line)
        for bucket in groups.values():
            joined = " ".join(line.text for line in sorted(bucket, key=lambda i: i.x))
            name = _canonical(joined.replace("to", " to "), DATUM_AXIS_DIRECTIONS)
            if name == canonical:
                target = min(bucket, key=lambda i: (i.y, i.x))
                self.op.click(*target.center)
                self.op.wait(0.6)
                self.dialog.refresh()
                return
        raise LookupError("Datum Axis direction %r is not in the menu" % mode)

    set = set_mode


class DatumAxisSelection(TrimSelection):
    """A ``Select Object (n)`` / ``Select Curve (n)`` row with occurrence."""

    def __init__(self, dialog: "DatumAxisDialog", label: str,
                 occurrence: int = 0) -> None:
        super().__init__(dialog, label)
        self.occurrence = occurrence

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, index=self.occurrence,
                         lines=lines)


class DatumAxisPointRow(BlockPointRow):
    """A ``Specify Point`` / ``Specify From Point`` / ``Specify To Point`` row."""

    def open_quick_menu(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.9)


class DatumAxisVectorRow(CylinderVector):
    """The ``Specify Vector`` row, reusing the NX Vector dialog objects."""


class DatumAxisOnCurve(_TrimPart):
    """The On Curve Vector fields: Location, Arc Length value, Orientation."""

    def __init__(self, dialog: "DatumAxisDialog") -> None:
        super().__init__(dialog)
        self.location = DatumAxisLocationChoice(
            dialog, "Location", DATUM_AXIS_LOCATIONS, occurrence=0, y_span=140)
        self.arc_length = TrimValue(dialog, "Arc Length", occurrence=1)
        self.orientation = TrimChoice(
            dialog, "Orientation", DATUM_AXIS_ORIENTATIONS, occurrence=0,
            y_span=180)


class DatumAxisAxisOrientation(_TrimPart):
    """The Axis Orientation group (Reverse Direction)."""

    HEADER = "Axis Orientation"

    def expanded(self) -> bool:
        lines = self.lines()
        return any("Reverse Direction" in line.text for line in lines)

    def expand(self) -> None:
        if self.expanded():
            return
        self.window.focus()
        line = self.find(self.HEADER)
        self.op.click(*line.center)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if not self.expanded():
            return
        self.window.focus()
        line = self.find(self.HEADER)
        self.op.click(*line.center)
        self.op.wait(0.6)

    def __init__(self, dialog: "DatumAxisDialog") -> None:
        super().__init__(dialog)
        self.reverse = TrimCheck(dialog, "Reverse Direction")


class DatumAxisSettings(_TrimPart):
    """The Settings group (Associative)."""

    HEADER = "Settings"

    def expanded(self) -> bool:
        lines = self.lines()
        return any(line.text.strip() == "Associative" for line in lines)

    def expand(self) -> None:
        if self.expanded():
            return
        self.window.focus()
        line = self.find(self.HEADER)
        self.op.click(*line.center)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if not self.expanded():
            return
        self.window.focus()
        line = self.find(self.HEADER)
        self.op.click(*line.center)
        self.op.wait(0.6)

    def __init__(self, dialog: "DatumAxisDialog") -> None:
        super().__init__(dialog)
        self.associative = TrimCheck(dialog, "Associative")

    def associative_checked(self) -> bool | None:
        try:
            return self.associative.checked()
        except LookupError:
            return None

    def set_associative(self, checked: bool) -> None:
        self.expand()
        self.associative.set_checked(checked)


class DatumAxisDialogOptions(_TrimPart):
    """Title-bar Reset / Help / Close buttons plus the command icon."""

    def reset(self) -> None:
        self.window.focus()
        rect = self.window.rect
        self.op.click(rect.x + rect.width - _RESET_FROM_RIGHT, rect.y + 12)
        self.op.wait(1.0)

    def help(self) -> None:
        self.window.focus()
        rect = self.window.rect
        self.op.click(rect.x + rect.width - _HELP_FROM_RIGHT, rect.y + 12)
        self.op.wait(1.0)

    def close(self) -> None:
        self.window.focus()
        rect = self.window.rect
        self.op.click(rect.x + rect.width - _CLOSE_FROM_RIGHT, rect.y + 12)
        self.op.wait(0.8)


class DatumAxisDialog:
    """The whole NX 2606 Datum Axis dialog and its group objects."""

    TITLE = DATUM_AXIS_TITLE

    @staticmethod
    def _dialog_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == DATUM_AXIS_TITLE
                     and w.rect.width >= 250), None)

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = DatumAxisType(self)
        self.object = DatumAxisSelection(self, "Select Object", 0)
        self.object2 = DatumAxisSelection(self, "Select Object", 1)
        self.objects = (self.object, self.object2)
        self.curve = DatumAxisSelection(self, "Select Curve", 0)
        self.point = DatumAxisPointRow(self, "Specify Point")
        self.from_point = DatumAxisPointRow(self, "Specify From Point")
        self.to_point = DatumAxisPointRow(self, "Specify To Point")
        self.vector = DatumAxisVectorRow(self)
        self.on_curve = DatumAxisOnCurve(self)
        self.axis_orientation = DatumAxisAxisOrientation(self)
        self.settings = DatumAxisSettings(self)
        self.direction = DatumAxisDirectionChoice(
            self, "Orientation", DATUM_AXIS_DIRECTIONS, occurrence=0, y_span=140)
        self.footer = TrimFooter(self)
        self.dialog_options = DatumAxisDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "DatumAxisDialog":
        """Return the open dialog, opening Datum Axis through Command Search."""
        window = cls._dialog_window()
        if window is None:
            op.focus()
            for _ in range(2):
                op.chord("esc")
                op.wait(0.25)
            try:
                op.invoke_search_command("Datum Axis")
            except Exception:
                pass
            deadline = time.time() + max(timeout, 6.0)
            while time.time() < deadline:
                window = cls._dialog_window()
                if window is not None:
                    break
                time.sleep(0.25)
        if window is None:
            # Home > Construction > Datum split button -> Datum Axis.
            op.focus()
            op.click(99, 47)
            op.wait(0.7)
            deadline = time.time() + max(timeout, 6.0)
            for attempt in range(4):
                op.click(52 if attempt % 2 == 0 else 80, 128)
                op.wait(0.7)
                lines = op.ocr(full_screen=True)
                items = [line for line in lines
                         if 130 <= line.y <= 270 and line.x < 230
                         and _compact(line.text) == "datumaxis"]
                if items:
                    op.click(*sorted(items, key=lambda item: item.y)[0].center)
                else:
                    for name in ("Datum Axis", "Datum CSYS", "Datum Plane"):
                        hits = [line for line in lines
                                if 130 <= line.y <= 270 and line.x < 230
                                and _compact(line.text) == _compact(name)]
                        if hits:
                            op.click(*hits[0].center)
                            break
                while time.time() < deadline:
                    window = cls._dialog_window()
                    if window is not None:
                        break
                    time.sleep(0.2)
                if window is not None:
                    break
                op.chord("esc")
                op.wait(0.4)
            if window is None:
                deadline2 = time.time() + max(timeout, 6.0)
                while time.time() < deadline2:
                    window = cls._dialog_window()
                    if window is not None:
                        break
                    time.sleep(0.25)
        window = cls._dialog_window()
        if window is None:
            raise RuntimeError("Datum Axis dialog did not appear")
        window.focus()
        op.wait(0.5)
        return cls(op, window)

    def exists(self) -> bool:
        return self._dialog_window() is not None

    def refresh(self) -> None:
        deadline = time.time() + 3.0
        while True:
            window = self._dialog_window()
            if window is not None:
                self.window = window
                return
            if time.time() >= deadline:
                raise LookupError("no window matched: title=%r" % self.TITLE)
            time.sleep(0.15)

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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.read_lines() if lines is None else list(lines)
        wanted = re.sub(r"[^a-z0-9]", "", needle.lower())

        def key(text: str) -> str:
            return re.sub(r"[^a-z0-9]", "", text.lower())

        if exact and not contains:
            matches = [line for line in source if key(line.text) == wanted]
        else:
            matches = [line for line in source if wanted in key(line.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Datum Axis label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def capture(self, path, *, full_screen: bool = True):
        self.refresh()
        self.window.focus()
        return self.op.screenshot_full(path)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()
