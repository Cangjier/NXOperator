"""Objects for the NX 2606 **Divide Curve** dialog.

``Divide Curve`` splits a curve into several curves.  It is opened from the
command search (``Ctrl+Space`` -> ``Divide Curve``) and appears as a 322 px
wide floating dialog on the right edge of the Designcenter Modeling window::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_divide_curve()
    dlg.segments.set_segment_length("Equal Arc Length")
    dlg.segments.set_number_of_segments(4)
    dlg.curve.pick(799, 300)          # answers the two spline prompts with Yes
    dlg.footer.ok()                   # original spline becomes 4 curves

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Observed command surface on NX 2606 (1832x1026 screen, dialog at x=1230):

* **Mode selector** (top row) - a combo with five modes.  The same five modes
  appear as five icon shortcut buttons when *Show Shortcuts* is on (it is a
  toggling row at the bottom of the selector popup; the popup label becomes
  *Hide Shortcuts* while the icons are shown):

  ``Equal Segments`` (default)
      ``Segments`` group: ``Segment Length`` combo (``Equal Parameter`` /
      ``Equal Arc Length``) and ``Number of Segments`` (default 2, minimum 2;
      1 or 0 disable OK/Apply).
  ``By Bounding Objects``
      ``Bounding Object`` group: ``Object`` combo with five choices:
      ``Existing Curve`` (default), ``Project Point``, ``Line by 2 Points``,
      ``Point and Vector``, ``By Plane``.  Below it the matching pick row
      (``Select Object (n)`` / ``Specify Point`` / ``Specify Point 1`` +
      ``Specify Point 2`` / ``Specify Point`` + ``Specify Vector`` /
      ``Specify Plane``), then a ``List`` (expandable; entries ``Object ...``
      and ``New``; an ``X`` clears it).  With ``Existing Curve`` curves that
      cross the target need an approximate point: the row changes to
      ``Specify Intersection`` (active) until the user clicks near the
      intersection; the bounding object is then added to the list and the
      picker resets for another object.
  ``Arc Length Segments``
      ``Arc Length`` (mm, default 1.0000, editable), read-only derived
      ``Number of Segments`` (floor(total/ArcLength)) and ``Partial Length``
      (remainder).  The status bar shows ``Total Arc Length = <L>``.
  ``At Knot Point``
      ``Knot Points`` group: ``Method`` combo ``By Knot Number`` (default,
      with ``Knot Number`` field, default 1), ``Select Knot Point`` (a
      ``Select Point (n)`` viewport picker) and ``All Knot Points``.
  ``At Corners``
      ``Corners`` group: ``Method`` combo ``By Corner Number`` (default, with
      ``Corner Number`` field, default 1), ``Select Corner`` (a
      ``Select Point (n)`` picker) and ``All Corners``.

* **Curve** - ``Select Curve (n)`` accepts **one** curve at a time (picking a
  second curve replaces the first).  Picking a Studio Spline that still owns
  its creation parameters raises two prompts: ``Defining points and
  associated dimensions will be deleted.`` (OK) and ``Creation parameters
  will be removed from curve. Do you want to continue?`` (Yes / No).  Yes
  proceeds, No leaves the curve unselected.
* **Footer** - ``OK`` commits and closes, ``Apply`` commits and keeps the
  dialog (selection stays visible), ``Cancel`` closes without applying.
  Ctrl+Z undoes the last divide in one step.  The result is a set of
  non-associative curves in the Part Navigator's ``Non-timestamp Geometry``
  group; the original (associated) spline feature is consumed.
* **Title bar** - undo (circular arrow), ``?`` Help and ``X`` Close.  The
  selector popup is the only menu of this dialog - there is no gear menu and
  no Reset / favorites item on NX 2606.
* **Validation** - with no curve or with an invalid field value the OK and
  Apply buttons grey out (Number of Segments < 2 does that).  Picking
  another curve while one is selected replaces the selection instead of
  adding.  Shift+click deselects through the picker HUD; clicking blank
  space clears the active pick row.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .pick import PickComponent
from .trim import _canonical, _first_number, _label_key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "DIVIDE_CURVE_TITLE",
    "DIVIDE_CURVE_MODES",
    "DIVIDE_CURVE_SEGMENT_LENGTH_METHODS",
    "DIVIDE_CURVE_KNOT_METHODS",
    "DIVIDE_CURVE_CORNER_METHODS",
    "DIVIDE_CURVE_BOUNDING_OBJECT_TYPES",
    "DIVIDE_CURVE_MESSAGES",
    "DivideCurveCurve",
    "DivideCurveSegments",
    "DivideCurveArcSegments",
    "DivideCurveKnots",
    "DivideCurveCorners",
    "DivideCurveBounding",
    "DivideCurveFooter",
    "DivideCurveTitleBar",
    "DivideCurveDialog",
    "open_divide_curve",
]

DIVIDE_CURVE_TITLE = "Divide Curve"

DIVIDE_CURVE_MODES = (
    "Equal Segments",
    "By Bounding Objects",
    "Arc Length Segments",
    "At Knot Point",
    "At Corners",
)

DIVIDE_CURVE_SEGMENT_LENGTH_METHODS = ("Equal Parameter", "Equal Arc Length")
DIVIDE_CURVE_KNOT_METHODS = ("By Knot Number", "Select Knot Point", "All Knot Points")
DIVIDE_CURVE_CORNER_METHODS = ("By Corner Number", "Select Corner", "All Corners")
DIVIDE_CURVE_BOUNDING_OBJECT_TYPES = (
    "Existing Curve",
    "Project Point",
    "Line by 2 Points",
    "Point and Vector",
    "By Plane",
)

DIVIDE_CURVE_MESSAGES = {
    "defining_points": "Defining points and associated dimensions will be deleted.",
    "creation_parameters": "Creation parameters will be removed from curve. Do you want to continue?",
}


def _cy(line) -> int:
    """Centre y of an OCR line (NXOperator OcrLine or a test stand-in)."""
    height = getattr(line, "height", 18) or 18
    return int(line.y + max(1, int(height) // 2))


def _row_count(text: str, prefix: str) -> int:
    """Count from a pick row such as ``Select Point (1)`` (whitespace tolerant)."""
    compact = re.sub(r"\s+", "", text).lower()
    pattern = re.escape(re.sub(r"\s+", "", prefix).lower()) + r"\(+(\d+)"
    match = re.search(pattern, compact)
    return int(match.group(1)) if match else -1


def _match_words(text: str | None, values: Sequence[str]) -> str | None:
    """Canonical combo value tolerant of OCR noise (e.g. ``By I Knot Number``)."""
    if not text:
        return None
    canon = _canonical(text, values)
    if canon is not None:
        return canon
    low = text.lower()
    best: str | None = None
    for value in values:
        words = [word for word in re.split(r"\W+", value.lower()) if word]
        if words and all(word in low for word in words):
            if best is None or len(value) > len(best):
                best = value
    return best or text


def _dialog_windows() -> list[Window]:
    """The Divide Curve command dialog (322 px wide, not a message box)."""
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == DIVIDE_CURVE_TITLE
            and 300 <= w.rect.width <= 360 and w.rect.height >= 200]


def _message_windows() -> list[Window]:
    """Modal OK / Yes-No prompts owned by Divide Curve (small windows)."""
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == DIVIDE_CURVE_TITLE
            and not (300 <= w.rect.width <= 360 and w.rect.height >= 200)]


def _find_dialog_window() -> Window | None:
    found = _dialog_windows()
    return found[0] if found else None


class DivideCurveDialog:
    """The NX 2606 **Divide Curve** dialog as objects."""

    TITLE = DIVIDE_CURVE_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.last_messages: list[list[str]] = []
        self.curve = DivideCurveCurve(self)
        self.segments = DivideCurveSegments(self)
        self.arc = DivideCurveArcSegments(self)
        self.knots = DivideCurveKnots(self)
        self.corners = DivideCurveCorners(self)
        self.bounding = DivideCurveBounding(self)
        self.footer = DivideCurveFooter(self)
        self.title_bar = DivideCurveTitleBar(self)
        self.dialog_options = self.title_bar

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 90.0) -> "DivideCurveDialog":
        """Return the open dialog, opening the command through command search if needed.

        NX 2606 sometimes needs a second activation of a search row: the first
        click focuses the owner-drawn popup, the next double-click runs the
        command.  The dialog is first created very short (251 px) and expands
        to its real height, so only windows >= 280 px count as the dialog.
        """
        existing = _find_dialog_window()
        deadline = time.time() + max(timeout, 5.0)
        while existing is None and time.time() < deadline:
            op.focus()
            results = op.search(DIVIDE_CURVE_TITLE, settle=1.3)
            if not results:
                op.wait(0.5)
                continue
            op.click_search_result(DIVIDE_CURVE_TITLE)
            short = time.time() + 3.0
            while time.time() < short and existing is None:
                existing = _find_dialog_window()
                if existing is None:
                    op.wait(0.3)
            if existing is None:
                target = next((item for item in results
                               if getattr(item, "name", "") == DIVIDE_CURVE_TITLE),
                              results[0])
                center = getattr(target, "center", None)
                if center is not None:
                    op.double_click(*center)
                long = min(deadline, time.time() + 10.0)
                while time.time() < long and existing is None:
                    existing = _find_dialog_window()
                    if existing is None:
                        op.wait(0.3)
        if existing is None:
            raise RuntimeError("Divide Curve dialog did not appear")
        existing.focus()
        op.wait(0.9)
        settle = time.time() + 3.0
        while time.time() < settle and existing.rect.height < 280:
            op.wait(0.3)
            existing = _find_dialog_window() or existing
        return cls(op, existing)

    def exists(self) -> bool:
        found = _find_dialog_window()
        if found is not None:
            self.window = found
        return found is not None

    def refresh(self) -> None:
        found = _find_dialog_window()
        if found is not None:
            self.window = found

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    @property
    def rect(self):
        return self.window.rect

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
             contains: bool = False, lines: Sequence["OcrLine"] | None = None,
             left: bool = False):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        if left:
            matches = [line for line in matches if line.x < self.window.rect.x + 160]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Divide Curve label %r not found" % needle)
        return matches[index]

    def texts(self) -> list[str]:
        return [line.text for line in self.read_lines()]

    # ------------------------------------------------------------- top selector
    def shortcuts_shown(self) -> bool:
        """True when the top selector shows the five icon shortcut buttons."""
        lines = self.read_lines()
        top = [line for line in lines
               if 40 <= _cy(line) - self.window.rect.y <= 64]
        keys = ("segments", "boundingobjects", "bounding", "knotpoint", "corners")
        return not any(any(key in _label_key(line.text) for key in keys) for line in top)

    def _top_menu_lines(self) -> list["OcrLine"]:
        rect = self.window.rect
        return [line for line in self.op.ocr(full_screen=True)
                if line.x > rect.x - 30
                and rect.y + 58 <= _cy(line) <= rect.y + 300]

    def open_top_menu(self) -> list[str]:
        """Open the mode selector popup and return its visible labels."""
        self.window.focus()
        self.op.click(self.window.rect.x + 300, self.window.rect.y + 51)
        self.op.wait(0.9)
        return [line.text for line in self._top_menu_lines()]

    def toggle_show_shortcuts(self) -> bool:
        """Toggle Show Shortcuts; returns the new ``shortcuts_shown()`` state."""
        self.open_top_menu()
        items = self._top_menu_lines()
        wanted = ("showshortcuts", "hideshortcuts")
        line = next((item for item in items if _label_key(item.text) in wanted), None)
        if line is None:
            try:
                self.op.chord("esc")
            except Exception:
                pass
            raise LookupError("Divide Curve Show/Hide Shortcuts item not found")
        self.op.click(*line.center)
        self.op.wait(1.0)
        self.refresh()
        return self.shortcuts_shown()

    def mode(self) -> str | None:
        """Current mode read from the top combo; None while icons are shown."""
        lines = self.read_lines()
        for line in lines:
            if 40 <= _cy(line) - self.window.rect.y <= 64:
                found = _canonical(line.text, DIVIDE_CURVE_MODES)
                if found is not None:
                    return found
        return None

    def set_mode(self, mode: str) -> str:
        """Choose one of the five top modes (works in both selector styles)."""
        canon = _canonical(str(mode), DIVIDE_CURVE_MODES)
        if canon is None:
            raise ValueError("unknown Divide Curve mode: %r" % mode)
        self.open_top_menu()
        wanted = _label_key(canon)
        line = next((item for item in self._top_menu_lines()
                     if _label_key(item.text) == wanted), None)
        if line is None:
            try:
                self.op.chord("esc")
            except Exception:
                pass
            raise LookupError("Divide Curve mode item not found: %s" % canon)
        self.op.click(*line.center)
        self.op.wait(1.4)
        self.refresh()
        return canon

    # ------------------------------------------------------------- label fields
    def field_label(self, label: str):
        """Left-column label of a numeric field or combo."""
        lines = self.read_lines()
        wanted = _label_key(label)
        matches = [line for line in lines
                   if _label_key(line.text) == wanted
                   and line.x < self.window.rect.x + 160]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Divide Curve field label not found: %s" % label)
        return matches[0]

    def text_right(self, label: str) -> str | None:
        """Text shown to the right of a label on the same row (combo value).

        NX OCR occasionally splits a combo value into two lines on the same
        row (``By`` + ``Knot Number``); joining them gives the full value.
        """
        lines = self.read_lines()
        row = self.field_label(label)
        same = [line for line in lines
                if line.x > self.window.rect.x + 150
                and abs(_cy(line) - _cy(row)) <= 6 and line.text.strip()]
        same.sort(key=lambda item: (item.x, item.y))
        return " ".join(line.text.strip() for line in same) if same else None

    def number(self, label: str) -> float | None:
        """Numeric value shown to the right of a field label."""
        lines = self.read_lines()
        row = self.field_label(label)
        nums = []
        for line in lines:
            if line.x > self.window.rect.x + 150 and abs(_cy(line) - _cy(row)) <= 6:
                value = _first_number(line.text)
                if value is not None:
                    nums.append((line.x, value))
        nums.sort()
        return nums[0][1] if nums else None

    def set_number(self, label: str, value: float | int | str, *,
                   x_offset: int = 276, commit: str = "tab", settle: float = 0.9) -> None:
        """Double-click the numeric value next to ``label``, type ``value`` and commit.

        A double click selects the existing number; typing replaces it.  Plain
        Home/End/Delete navigation is avoided because NX treats some of those
        keys as command shortcuts when focus is not in the edit field.
        """
        row = self.field_label(label)
        self.window.focus()
        self.op.click(self.window.rect.x + x_offset, _cy(row), count=2)
        self.op.wait(0.5)
        self.op.type_text(str(value))
        self.op.wait(0.35)
        self.op.chord(commit)
        self.op.wait(settle)
        self.refresh()

    def choose_combo(self, label: str, value: str, values: Sequence[str], *,
                     x_offset: int = 240) -> str:
        """Choose ``value`` in the combo labelled ``label``."""
        canon = _canonical(str(value), values)
        if canon is None:
            raise ValueError("unknown value %r for %s" % (value, label))
        row = self.field_label(label)
        self.window.focus()
        self.op.click(self.window.rect.x + x_offset, _cy(row))
        self.op.wait(0.9)
        rect = self.window.rect
        items = [line for line in self.op.ocr(full_screen=True)
                 if line.x > rect.x - 10 and rect.y + 58 <= _cy(line) <= rect.y + 320]
        wanted = _label_key(canon)
        item = next((line for line in items if _label_key(line.text) == wanted), None)
        if item is None:
            try:
                self.op.chord("esc")
            except Exception:
                pass
            raise LookupError("Divide Curve combo item not found: %s" % canon)
        self.op.click(*item.center)
        self.op.wait(1.0)
        self.refresh()
        return canon

    # ------------------------------------------------------------- prompts
    def handle_messages(self, *, answer: str = "Yes", timeout: float = 8.0,
                        settle: float = 1.0) -> list[list[str]]:
        """Dismiss Divide Curve message boxes; returns the texts seen.

        ``OK`` boxes are always confirmed.  ``Yes`` / ``No`` boxes follow
        ``answer`` (``"Yes"`` proceeds with removing the spline creation
        parameters, ``"No"`` cancels the pick).
        """
        seen: list[list[str]] = []
        started = time.time()
        last_activity = started
        deadline = started + max(timeout, 0.5)
        while time.time() < deadline:
            found = _message_windows()
            if not found:
                # A curve pick can raise two prompts: "Defining points ..." (OK)
                # and then "Creation parameters ..." (Yes/No) after a pause.
                quiet_need = 2.5 if seen else 0.8
                if time.time() - last_activity >= quiet_need:
                    break
                self.op.wait(0.25)
                continue
            box = found[0]
            lines = [line.text for line in self.op.ocr(window=box)]
            if not lines:
                self.op.wait(0.2)
                continue
            last_activity = time.time()
            self.last_messages.append(lines)
            seen.append(lines)
            button = next((line for line in self.op.ocr(window=box)
                           if line.text.strip() == "OK"), None)
            if button is None:
                button = next((line for line in self.op.ocr(window=box)
                               if line.text.strip() == answer), None)
            if button is None:
                break
            self.op.click(*button.center)
            self.op.wait(settle)
        return seen

    # ------------------------------------------------------------- convenience
    def state(self) -> dict:
        """Read a compact snapshot of the dialog (missing rows read as None)."""
        data: dict = {"texts": self.texts(), "shortcuts_shown": self.shortcuts_shown()}
        for key, getter in (
            ("mode", self.mode),
            ("curve_count", lambda: self.curve.count()),
            ("segment_length", lambda: self.segments.segment_length()),
            ("number_of_segments", lambda: self.segments.number_of_segments()),
            ("arc_length", lambda: self.arc.arc_length()),
            ("arc_number_of_segments", lambda: self.arc.number_of_segments()),
            ("partial_length", lambda: self.arc.partial_length()),
            ("knot_method", lambda: self.knots.method()),
            ("knot_number", lambda: self.knots.number()),
            ("knot_points", lambda: self.knots.points()),
            ("corner_method", lambda: self.corners.method()),
            ("corner_number", lambda: self.corners.number()),
            ("corner_points", lambda: self.corners.points()),
            ("bounding_object", lambda: self.bounding.object_type()),
            ("bounding_list", lambda: self.bounding.list_lines()),
        ):
            try:
                data[key] = getter()
            except LookupError:
                data[key] = None
        return data


class DivideCurveCurve:
    """The ``Select Curve (n)`` picker row."""

    ROW = "Select Curve"

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def row(self):
        return self.dialog.find(self.ROW, exact=False, contains=True)

    def count(self) -> int:
        try:
            return _row_count(self.row().text, self.ROW)
        except LookupError:
            return 0

    def picker(self) -> PickComponent:
        return PickComponent(self.op, self.ROW, window=self.dialog.window)

    def activate(self) -> None:
        self.dialog.window.focus()
        self.op.click(*self.row().center)
        self.op.wait(0.7)

    def pick(self, x: int, y: int, *, answer: str = "Yes", settle: float = 1.0) -> int:
        """Activate the row, click the curve and answer spline prompts.

        Returns the new selection count (0 when the pick was ignored or the
        prompt was answered No).
        """
        before = self.count()
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(0.9)
        self.dialog.handle_messages(answer=answer, timeout=10.0)
        value = self.count()
        deadline = time.time() + 4.0
        while value <= before and time.time() < deadline:
            self.op.wait(0.3)
            value = self.count()
        return value

    def deselect_at(self, x: int, y: int) -> int:
        """Shift+click a selected curve to remove it (returns the new count)."""
        return self.picker().deselect_at(int(x), int(y))

    def clear(self) -> int:
        """Clear the active pick row by clicking blank viewport space."""
        return self.picker().clear()


class DivideCurveSegments:
    """Equal Segments mode: Segment Length + Number of Segments."""

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def segment_length(self) -> str | None:
        try:
            text = self.dialog.text_right("Segment Length")
        except LookupError:
            return None
        if text is None:
            return None
        key = _label_key(text)
        for value in DIVIDE_CURVE_SEGMENT_LENGTH_METHODS:
            if _label_key(value) == key:
                return value
        return text

    def set_segment_length(self, method: str) -> str:
        return self.dialog.choose_combo("Segment Length", method,
                                        DIVIDE_CURVE_SEGMENT_LENGTH_METHODS)

    def number_of_segments(self) -> float | None:
        return self.dialog.number("Number of Segments")

    def set_number_of_segments(self, value: float | int | str) -> None:
        self.dialog.set_number("Number of Segments", value)


class DivideCurveArcSegments:
    """Arc Length Segments mode: editable Arc Length, derived totals."""

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def arc_length(self) -> float | None:
        return self.dialog.number("Arc Length")

    def set_arc_length(self, value: float | int | str) -> None:
        self.dialog.set_number("Arc Length", value)

    def number_of_segments(self) -> float | None:
        return self.dialog.number("Number of Segments")

    def partial_length(self) -> float | None:
        return self.dialog.number("Partial Length")


class DivideCurveKnots:
    """At Knot Point mode: Method + Knot Number / Select Point (n)."""

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def method(self) -> str | None:
        try:
            text = self.dialog.text_right("Method")
        except LookupError:
            return None
        if text is None:
            return None
        return _match_words(text, DIVIDE_CURVE_KNOT_METHODS)

    def set_method(self, method: str) -> str:
        return self.dialog.choose_combo("Method", method, DIVIDE_CURVE_KNOT_METHODS)

    def number(self) -> float | None:
        try:
            return self.dialog.number("Knot Number")
        except LookupError:
            return None

    def set_number(self, value: float | int | str) -> None:
        self.dialog.set_number("Knot Number", value)

    def points(self) -> int | None:
        try:
            return _row_count(self.dialog.find("Select Point", exact=False,
                                               contains=True).text, "Select Point")
        except LookupError:
            return None

    def picker(self) -> PickComponent:
        return PickComponent(self.op, "Select Point", window=self.dialog.window)

    def select_point(self, x: int, y: int) -> int:
        return self.picker().select_at(int(x), int(y))


class DivideCurveCorners:
    """At Corners mode: Method + Corner Number / Select Point (n)."""

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def method(self) -> str | None:
        try:
            text = self.dialog.text_right("Method")
        except LookupError:
            return None
        if text is None:
            return None
        return _match_words(text, DIVIDE_CURVE_CORNER_METHODS)

    def set_method(self, method: str) -> str:
        return self.dialog.choose_combo("Method", method, DIVIDE_CURVE_CORNER_METHODS)

    def number(self) -> float | None:
        try:
            return self.dialog.number("Corner Number")
        except LookupError:
            return None

    def set_number(self, value: float | int | str) -> None:
        self.dialog.set_number("Corner Number", value)

    def points(self) -> int | None:
        try:
            return _row_count(self.dialog.find("Select Point", exact=False,
                                               contains=True).text, "Select Point")
        except LookupError:
            return None

    def picker(self) -> PickComponent:
        return PickComponent(self.op, "Select Point", window=self.dialog.window)

    def select_point(self, x: int, y: int) -> int:
        return self.picker().select_at(int(x), int(y))


class DivideCurveBounding:
    """By Bounding Objects mode: Object type, pick rows, intersection, List."""

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def object_type(self) -> str | None:
        try:
            text = self.dialog.text_right("Object")
        except LookupError:
            return None
        if text is None:
            return None
        key = _label_key(text)
        for value in DIVIDE_CURVE_BOUNDING_OBJECT_TYPES:
            if _label_key(value) == key:
                return value
        return text

    def set_object_type(self, value: str) -> str:
        return self.dialog.choose_combo("Object", value,
                                        DIVIDE_CURVE_BOUNDING_OBJECT_TYPES)

    def has_row(self, name: str) -> bool:
        try:
            self.dialog.find(name, exact=False, contains=True)
            return True
        except LookupError:
            return False

    def picker(self, name: str = "Select Object") -> PickComponent:
        return PickComponent(self.op, name, window=self.dialog.window)

    def select_object(self, x: int, y: int) -> int:
        """Pick an existing curve as bounding object (Existing Curve type)."""
        return self.picker("Select Object").select_at(int(x), int(y))

    def intersection_required(self) -> bool:
        return self.has_row("Specify Intersection")

    def specify_intersection(self, x: int, y: int, *, timeout: float = 10.0) -> bool:
        """Click near the intersection while ``Specify Intersection`` is active.

        NX accepts the approximate point asynchronously (the highlighted
        intersection is resolved a moment later); the ``List`` row appears once
        a bounding object has been completed.  Returns True when that row is
        visible.
        """
        self.dialog.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(1.0)
        self.dialog.handle_messages(answer="Yes", timeout=4.0)
        deadline = time.time() + max(timeout, 1.0)
        while time.time() < deadline and not self.has_row("List"):
            self.op.wait(0.4)
        return self.has_row("List")

    def list_lines(self) -> list[str]:
        """OCR lines between the ``List`` header and the footer (when expanded)."""
        try:
            lines = self.dialog.read_lines()
            header = self.dialog.find("List", exact=True, lines=lines)
        except LookupError:
            return []
        top = _cy(header)
        footers = [_cy(line) for line in lines
                   if line.text.strip() in ("OK", "Apply", "Cancel") and _cy(line) > top]
        bottom = min(footers) if footers else self.dialog.window.rect.y + self.dialog.window.rect.height
        rows = [line.text for line in lines
                if top + 8 < _cy(line) < bottom - 4
                and line.x >= self.dialog.window.rect.x]
        return rows

    def toggle_list(self) -> None:
        header = self.dialog.field_label("List")
        self.dialog.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.8)

    def clear_list(self) -> None:
        """Click the X at the right of the List header."""
        header = self.dialog.field_label("List")
        self.dialog.window.focus()
        self.op.click(self.dialog.window.rect.x + 286, _cy(header))
        self.op.wait(0.8)


class DivideCurveFooter:
    """OK / Apply / Cancel."""

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def ok(self, *, timeout: float = 60.0, settle: float = 0.8) -> bool:
        """Click OK; returns True when the dialog closed (False if validation kept it open)."""
        line = self.dialog.find("OK")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)
        self.dialog.handle_messages(answer="Yes", timeout=4.0)
        deadline = time.time() + max(timeout, 1.0)
        while time.time() < deadline:
            if _find_dialog_window() is None:
                break
            self.op.wait(0.25)
        self.op.wait(settle)
        return _find_dialog_window() is None

    def apply(self, *, settle: float = 1.5) -> list[list[str]]:
        """Click Apply; returns any prompts that were answered."""
        line = self.dialog.find("Apply")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        messages = self.dialog.handle_messages(answer="Yes", timeout=3.0)
        self.dialog.refresh()
        return messages

    def cancel(self, *, timeout: float = 15.0, settle: float = 0.8) -> bool:
        line = self.dialog.find("Cancel")
        self.dialog.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + max(timeout, 1.0)
        while time.time() < deadline:
            if _find_dialog_window() is None:
                break
            self.op.wait(0.25)
        self.op.wait(settle)
        return _find_dialog_window() is None


class DivideCurveTitleBar:
    """Title-bar icons: undo (circular arrow), Help ``?`` and Close ``X``."""

    UNDO_OFFSET = 267
    HELP_OFFSET = 284
    CLOSE_OFFSET = 305

    def __init__(self, dialog: DivideCurveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _click(self, offset: int, settle: float = 1.0) -> None:
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + offset, rect.y + 11)
        self.op.wait(settle)

    def undo(self, *, settle: float = 1.5) -> None:
        """Title-bar Undo (undoes the last applied operation, like Ctrl+Z)."""
        self._click(self.UNDO_OFFSET, settle)

    def help(self, *, settle: float = 1.0) -> None:
        """Title-bar Help ``?`` (tooltip Help; opens NX help)."""
        self._click(self.HELP_OFFSET, settle)

    def close(self, *, settle: float = 1.0) -> bool:
        """Title-bar Close ``X``; returns True when the dialog closed."""
        self._click(self.CLOSE_OFFSET, settle)
        self.dialog.refresh()
        return not self.dialog.exists()


def open_divide_curve(op: "NXOperator", *, timeout: float = 90.0) -> DivideCurveDialog:
    """Convenience wrapper around :meth:`DivideCurveDialog.open`."""
    return DivideCurveDialog.open(op, timeout=timeout)
