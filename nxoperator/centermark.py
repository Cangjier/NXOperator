"""NX 2606 PMI Center Mark UI objects.

The module wraps the NX 2606 **PMI → Supplemental Geometry → Center Mark**
command as objects, while keeping the original function helpers that earlier
evidence used:

    from nxoperator import NXOperator
    from nxoperator.centermark import add_center_mark

    op = NXOperator("Designcenter")
    add_center_mark(op, [(592, 566)], position_point=(592, 584))

Object API (preferred for documentation / repeatable captures)::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    cm = op.open_center_mark()
    cm.location.select((592, 566))
    cm.location.define_position((592, 584))
    cm.settings.dimensions.set_gap(2.0)
    cm.settings.dimensions.set_center_cross(4.0)
    cm.settings.dimensions.set_extension(7.0)
    cm.settings.angle.set_value(30)
    cm.settings.style.open_width_menu()
    cm.footer.apply()

Observed on NX 2606 (1832×1026 desktop, PMI application, English UI,
``bearing_cap_ui.prt``):

* The dialog is a 322 px wide docked window titled ``Center Mark``.  NX may
  dock it on the **left or the right** edge (this run found it at x=1493, the
  right edge), so the dialog rectangle is always found by window title rather
  than assuming the older left dock position.  The panel height reported by
  Windows can lag behind a just-expanded group; OCR therefore scans the whole
  vertical extent below the title bar using the window's horizontal bounds.
* **Location**: ``Select Object (n)`` (a circular edge / arc) and
  ``Create Multiple Center Marks``.  Selecting an edge then clicking the
  center position is the accepted two-click sequence; ``< OK >`` only becomes
  enabled after the position click.
* **Orientation**: Lock Plane / Alternate Plane / Specify Plane (and the
  remaining annotation-plane options) — these were disabled for the fixture
  used here.
* **Associated Objects**: a second ``Select Object (n)`` row.
* **Settings**: ``Legend`` (A/B/C legend), ``Dimensions`` — ``(A) Gap``,
  ``(B) Center Cross``, ``(C) Extension``, ``Set Extension Individually``,
  ``Display as Center Point`` — ``Angle`` (Value / Associative), and
  ``Style`` (Color / Width).  ``Display as Center Point`` and ``Set Extension
  Individually`` disable the dimension fields while active.
* **Footer**: ``OK`` / ``Apply`` / ``Cancel``; OK text becomes ``< OK >``
  when the pending mark is valid.
* **Title bar**: gear (Dialog Options), Help, Close.

Only real mouse / keyboard input is sent and every step is verified through
OCR of the visible dialog.  No NX SDK is imported.
"""

from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

from .pmi import _key, activate_application, click_window

__all__ = [
    "CENTER_MARK_TITLE",
    "CENTER_MARK_RIBBON",
    "CENTER_MARK_OK",
    "CENTER_MARK_MULTIPLE_CHECKBOX",
    "CENTER_MARK_GROUP_CHILDREN",
    "CENTER_MARK_GEAR_ITEMS",
    "dialog_lines",
    "dialog_text",
    "open_center_mark",
    "expand_group",
    "toggle_multiple_center_marks",
    "pick_center_mark_object",
    "define_center_mark_position",
    "confirm_center_mark",
    "add_center_mark",
    "CenterMarkDialog",
    "CenterMarkMenu",
    "CenterMarkColorDialog",
]

#: Window title of the docked NX 2606 dialog.
CENTER_MARK_TITLE = "Center Mark"

#: Fallbacks for the 1832x1026 layout used by the rest of the library.
CENTER_MARK_RIBBON = (811, 81)
CENTER_MARK_OK = (496, 251)
CENTER_MARK_MULTIPLE_CHECKBOX = (393, 112)

#: Group label -> labels that only show while that group is expanded.
CENTER_MARK_GROUP_CHILDREN = {
    "Location": (),
    "Orientation": ("Lock Plane", "Alternate Plane", "Specify Plane",
                    "Project onto Plane", "Section Plane"),
    "Associated Objects": (),
    "Settings": ("Legend", "Dimensions", "Angle", "Style"),
    "Legend": (),
    "Dimensions": ("(A) Gap", "(B) Center Cross", "(C) Extension"),
    "Angle": ("Value", "Associative"),
    "Style": ("Color", "Width"),
}

#: Known title-bar gear items observed in the PMI annotation dialogs.  Only
#: the ones OCR actually finds in the opened menu are used.
CENTER_MARK_GEAR_ITEMS = (
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


# --------------------------------------------------------------------- helpers
def _win(op):
    return op.target


def _dialog_window(op, timeout: float = 0.0):
    """Return the real dialog window, or ``None`` when it is not open."""
    finder = getattr(op, "find_window", None)
    if finder is None:
        return None
    try:
        return finder(CENTER_MARK_TITLE, timeout=timeout)
    except Exception:
        return None


def _dialog_window_required(op, timeout: float = 0.8):
    win = _dialog_window(op, timeout=timeout)
    if win is None:
        raise LookupError("Center Mark dialog did not open")
    return win


def _first_number(text: str) -> float | None:
    match = re.search(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", text)
    return float(match.group(0)) if match else None


def _matches_key(text: str, wanted: str) -> bool:
    return _key(text) == _key(wanted)


def dialog_lines(op, top: int = 900):
    """OCR lines that belong to the Center Mark dialog.

    The panel can be docked at the left **or** the right edge.  The horizontal
    bounds come from the real window title; the vertical scan deliberately
    covers the full panel-height area because the native window height can
    lag behind an expanded group.  If no titled window is available (offline
    tests), the old left-dock rectangle is used.
    """
    win = _dialog_window(op, 0.0)
    target = _win(op)
    if win is not None:
        x0 = win.rect.x - 5
        x1 = win.rect.x + win.rect.width + 20
        y0 = win.rect.y
        y1 = win.rect.y + max(top, win.rect.height)
    else:
        x0 = target.rect.x + 360
        x1 = target.rect.x + 700
        y0 = target.rect.y
        y1 = target.rect.y + top
    return [
        line for line in op.ocr(full_screen=True)
        if x0 < line.center[0] < x1 and y0 <= line.center[1] < y1
    ]


def dialog_text(op, top: int = 900) -> str:
    """All OCR text of the dialog joined into one string (for assertions)."""
    return " ".join(line.text for line in dialog_lines(op, top))


def _label_line(op, label: str):
    wanted = _key(label)
    lines = dialog_lines(op)
    exact = [line for line in lines if _key(line.text) == wanted]
    if exact:
        return exact[0]
    return next((line for line in lines if wanted in _key(line.text)), None)


# ------------------------------------------------------------------ open/close
def _click_pmi_tab(op) -> bool:
    """Click the visible PMI ribbon tab; returns False when OCR misses it."""
    target = _win(op)
    for line in op.ocr(full_screen=True):
        if (_matches_key(line.text, "PMI")
                and target.rect.y + 30 <= line.center[1] <= target.rect.y + 70
                and target.rect.x + 400 <= line.center[0] <= target.rect.x + 850):
            op.click(int(line.center[0]), int(line.center[1]))
            return True
    return False


def open_center_mark(op, settle: float = 2.0):
    """Activate the PMI application and open the Center Mark command.

    Returns the dialog OCR lines.  An already-open dialog is reused.
    """
    if _dialog_window(op, 0.0) is not None:
        return dialog_lines(op)

    target = _win(op)
    def supplemental():
        return [
            line for line in op.ocr(full_screen=True)
            if "supplemental" in _key(line.text)
            and target.rect.y + 55 <= line.center[1] <= target.rect.y + 175
        ]

    # The PMI ribbon may already be active.  Re-clicking an active tab is
    # harmless on most builds but was observed to swallow the following
    # command click, so only touch the tab when its groups are not visible.
    lines = supplemental()
    if not lines:
        if not _click_pmi_tab(op):
            # Title-bar application switcher fallback (old NX entry point).
            activate_application(op, "PMI", settle=4.0)
        else:
            op.wait(0.7)
        lines = supplemental()
    supplemental = lines
    if supplemental:
        line = supplemental[0]
        # Center Mark is the top icon of the Supplemental Geometry icon stack.
        op.click(int(line.center[0] + 89), int(line.center[1] - 64))
    else:
        click_window(op, *CENTER_MARK_RIBBON)
    op.wait(settle)

    if getattr(op, "find_window", None) is not None and _dialog_window(op, 0.4) is None:
        raise LookupError("Center Mark dialog did not open (no titled panel)")
    return dialog_lines(op)


def expand_group(op, label: str, settle: float = 0.8) -> None:
    """Expand / collapse a dialog group by clicking its OCR label."""
    line = _label_line(op, label)
    if line is None:
        raise LookupError("group %r not found in the Center Mark dialog" % label)
    op.click(int(line.center[0]), int(line.center[1]))
    op.wait(settle)


def toggle_multiple_center_marks(op, settle: float = 0.5) -> None:
    """Click the ``Create Multiple Center Marks`` checkbox (toggles state)."""
    win = _dialog_window(op, 0.0)
    line = _label_line(op, "Create Multiple Center Marks")
    if win is not None and line is not None:
        # Checkboxes sit in a fixed 35 px column at the left of the panel.
        op.click(int(win.rect.x + 35), int(line.center[1]))
    else:
        click_window(op, *CENTER_MARK_MULTIPLE_CHECKBOX)
    op.wait(settle)


def _selected_count(op) -> int:
    match = re.search(r"Select Object\s*\((\d+)\)", dialog_text(op))
    return int(match.group(1)) if match else 0


def pick_center_mark_object(op, point: Sequence[int], expected: int | None = None,
                            settle: float = 1.0) -> int:
    """Click a circular edge / arc in the graphics window and verify Select Object (N)."""
    before = _selected_count(op)
    want = expected if expected is not None else before + 1
    op.click(int(point[0]), int(point[1]))
    op.wait(settle)
    after = _selected_count(op)
    # The selection count is a small blue OCR row; on a large assembly NX can
    # repaint it a beat after the click.  Poll briefly instead of failing the
    # whole command on the first stale reading.
    deadline = time.time() + max(4.0, settle + 3.0)
    while after < want and time.time() < deadline:
        op.wait(0.4)
        after = _selected_count(op)
    if after < want:
        raise LookupError(
            "Center Mark Select Object count did not reach %d after clicking %s (got %d)"
            % (want, tuple(point), after)
        )
    return after


def define_center_mark_position(op, point: Sequence[int], settle: float = 0.9) -> None:
    """Click the center position for the center mark."""
    op.click(int(point[0]), int(point[1]))
    op.wait(settle)


def _ok_line(op):
    for line in dialog_lines(op):
        key = _key(line.text)
        if key in ("ok", "<ok>", "<ok>", "ok>", "ok»") or key.startswith("<ok"):
            return line
    return None


def confirm_center_mark(op, settle: float = 1.0) -> None:
    """Press ``< OK >`` and dismiss the dialog if NX keeps it open for another pick."""
    line = _ok_line(op)
    if line is not None:
        op.click(int(line.center[0]), int(line.center[1]))
    else:
        click_window(op, *CENTER_MARK_OK)
    op.wait(settle)
    if _dialog_window(op, 0.0) is not None:
        # NX 2606 applies the mark but keeps the command open until the next
        # viewport click (observed with the default settings).
        target = _win(op)
        # Click a blank viewport point left of the docked panel; a right-docked
        # Center Mark panel covers the old x+1650 point.
        op.click(target.rect.x + 600, target.rect.y + 250)
        op.wait(0.6)


def add_center_mark(
    op,
    object_points: Iterable[Sequence[int]],
    position_point: Sequence[int] | None = None,
    multiple: bool | None = None,
    settle: float = 1.5,
) -> int:
    """Create one PMI Center Mark through the NX UI.

    ``object_points`` is one circular-edge point, or several when
    ``multiple=True`` (Create Multiple Center Marks).  ``position_point`` is
    the graphics-window point that defines the mark center; it defaults to the
    first object point.  Returns the number of selected objects shown in the
    dialog before OK.
    """
    points = [(int(p[0]), int(p[1])) for p in object_points]
    if not points:
        raise ValueError("object_points must contain at least one point")
    open_center_mark(op)
    if multiple is True or (multiple is None and len(points) > 1):
        toggle_multiple_center_marks(op)
    count = 0
    for index, point in enumerate(points):
        count = pick_center_mark_object(op, point, expected=index + 1)
    define_center_mark_position(op, position_point if position_point is not None else points[0])
    confirm_center_mark(op)
    return count


# --------------------------------------------------------------------- objects
class _DialogPart:
    """Shared helpers for one group of the Center Mark dialog."""

    def __init__(self, dialog: "CenterMarkDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    @property
    def window(self):
        return self.dialog.window

    def lines(self):
        return dialog_lines(self.op)

    def text(self) -> str:
        return dialog_text(self.op)

    def line(self, label: str, *, exact: bool = False):
        wanted = _key(label)
        lines = self.lines()
        if exact:
            matches = [item for item in lines if _key(item.text) == wanted]
        else:
            matches = [item for item in lines if wanted in _key(item.text)]
        if not matches:
            raise LookupError("Center Mark dialog label %r not found" % label)
        return matches[0]

    def has(self, label: str, *, exact: bool = False) -> bool:
        try:
            self.line(label, exact=exact)
            return True
        except LookupError:
            return False

    def _value_line(self, label: str):
        lab = self.line(label)
        candidates = [
            item for item in self.lines()
            if abs(item.center[1] - lab.center[1]) <= 8
            and item.center[0] > lab.center[0] + 80
        ]
        numeric = [item for item in candidates if _first_number(item.text) is not None]
        pool = numeric or candidates
        if not pool:
            raise LookupError("value row for %r not found" % label)
        return pool[0]

    def _value_point(self, label: str) -> tuple[tuple[int, int], str]:
        """Return the click point and current text of a value cell.

        The Angle ``Value`` cell is a wide dropdown whose digit OCR sometimes
        drops (the header "Value" is still read).  Every value cell in this
        dialog reaches the right side of the 322 px panel, so fall back to a
        point inside that column when the numeric text was not recognized.
        """
        try:
            cell = self._value_line(label)
            return (int(cell.center[0]), int(cell.center[1])), cell.text
        except LookupError:
            lab = self.line(label)
            # Angle → Value is a wide combo box whose digit sits near the left
            # of the control; the right side is the degree-unit dropdown.
            if _key(label) == "value":
                return (int(lab.center[0] + 130), int(lab.center[1])), ""
            return (int(self.window.rect.x + 270), int(lab.center[1])), ""

    def _set_numeric(self, label: str, value: float | int | str,
                     settle: float = 0.6) -> None:
        """Double-click a value cell, clear it, type, and commit with Tab."""
        point, _ = self._value_point(label)
        self.op.double_click(*point)
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("tab")
        self.op.wait(settle)
        try:
            new_text = self._value_line(label).text
        except LookupError:
            return
        parsed = _first_number(new_text)
        wanted = _first_number(str(value))
        # OCR often adds a cursor / stray digit ("4.00001"); a 1e-3
        # tolerance keeps real failures (e.g. a disabled field) detectable.
        if wanted is not None and parsed is not None and abs(parsed - wanted) > 1e-3:
            raise RuntimeError("field %r did not accept %r (now %r)" % (label, value, new_text))

    def _toggle_checkbox(self, label: str, settle: float = 0.5) -> None:
        line = self.line(label)
        # Checkboxes sit in a fixed column 35 px from the panel's left edge.
        self.op.click(int(self.window.rect.x + 35), int(line.center[1]))
        self.op.wait(settle)


class CenterMarkLocation(_DialogPart):
    """Location group: Select Object, center position, Create Multiple."""

    def expand(self):
        return self.dialog.expand("Location")

    def count(self) -> int:
        return _selected_count(self.op)

    def select(self, point: Sequence[int], expected: int | None = None,
               settle: float = 1.0) -> int:
        return pick_center_mark_object(self.op, point, expected=expected, settle=settle)

    def define_position(self, point: Sequence[int], settle: float = 0.9) -> None:
        define_center_mark_position(self.op, point, settle=settle)

    def toggle_multiple(self, settle: float = 0.5) -> None:
        toggle_multiple_center_marks(self.op, settle=settle)

    def ok_enabled(self) -> bool:
        line = _ok_line(self.op)
        if line is None:
            return False
        key = _key(line.text)
        return "<" in key or ">" in key or "»" in key


class CenterMarkOrientation(_DialogPart):
    """Orientation group (Lock Plane / Alternate Plane / Specify Plane)."""

    def expand(self):
        return self.dialog.expand("Orientation")

    def items(self) -> list[str]:
        labels = []
        for name in ("Lock Plane", "Alternate Plane", "Specify Plane",
                     "Project onto Plane", "Section Plane"):
            if self.has(name, exact=True):
                labels.append(name)
        return labels

    def choose(self, name: str, settle: float = 1.0) -> None:
        line = self.line(name, exact=True)
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)


class CenterMarkAssociated(_DialogPart):
    """Associated Objects group (a second Select Object row)."""

    def expand(self):
        return self.dialog.expand("Associated Objects")

    def select(self, point: Sequence[int], settle: float = 1.0) -> None:
        """Pick an associated object after expanding the group.

        The group has its own ``Select Object (n)`` row; the topmost row in
        the dialog belongs to Location, so the *last* matching row is used.
        """
        self.expand()
        matches = [item for item in self.lines() if "selectobject" in _key(item.text)]
        if len(matches) < 2:
            raise LookupError("Associated Objects select row is not available")
        # Clicking the row activates it; the HUD handles the actual pick.
        row = matches[-1]
        self.op.click(int(row.center[0]), int(row.center[1]))
        self.op.wait(0.5)
        self.op.click(int(point[0]), int(point[1]))
        self.op.wait(settle)


class CenterMarkLegend(_DialogPart):
    """Legend group (A / B / C dimension legend)."""

    def expand(self):
        return self.dialog.expand("Legend")

    def labels(self) -> list[str]:
        return [item.text.strip() for item in self.lines()
                if item.text.strip() in ("A", "B", "C")]


class CenterMarkDimensions(_DialogPart):
    """Settings → Dimensions: Gap / Center Cross / Extension and two toggles."""

    def expand(self):
        self.dialog.expand("Settings")
        return self.dialog.expand("Dimensions")

    def _value(self, label: str) -> float:
        parsed = _first_number(self._value_line(label).text)
        if parsed is None:
            raise LookupError("numeric value for %r not found" % label)
        return parsed

    def gap(self) -> float:
        return self._value("Gap")

    def center_cross(self) -> float:
        return self._value("Center Cross")

    def extension(self) -> float:
        return self._value("Extension")

    def set_gap(self, value: float | int | str) -> None:
        self.expand()
        self._set_numeric("Gap", value)

    def set_center_cross(self, value: float | int | str) -> None:
        self.expand()
        self._set_numeric("Center Cross", value)

    def set_extension(self, value: float | int | str) -> None:
        self.expand()
        self._set_numeric("Extension", value)

    def toggle_set_extension_individually(self) -> None:
        self.expand()
        self._toggle_checkbox("Set Extension Individually")

    def toggle_display_as_center_point(self) -> None:
        self.expand()
        self._toggle_checkbox("Display as Center Point")


class CenterMarkAngle(_DialogPart):
    """Settings → Angle: Value and Associative."""

    def expand(self):
        self.dialog.expand("Settings")
        return self.dialog.expand("Angle")

    def value(self) -> float:
        parsed = _first_number(self._value_line("Value").text)
        if parsed is None:
            raise LookupError("Angle value not found")
        return parsed

    def set_value(self, value: float | int | str) -> None:
        self.expand()
        self._set_numeric("Value", value)

    def toggle_associative(self) -> None:
        self.expand()
        self._toggle_checkbox("Associative")


class CenterMarkStyle(_DialogPart):
    """Settings → Style: Color and Width."""

    def expand(self):
        self.dialog.expand("Settings")
        return self.dialog.expand("Style")

    def width(self) -> str:
        return self._value_line("Width").text.strip()

    def open_width_menu(self):
        self.expand()
        cell = self._value_line("Width")
        self.op.click(int(cell.center[0]), int(cell.center[1]))
        self.op.wait(0.7)
        menu = [item for item in self.op.ocr(full_screen=True)
                if item.center[1] >= self.window.rect.y + 20
                and self.window.rect.x - 40 <= item.center[0] <= self.window.rect.x + self.window.rect.width + 220]
        return CenterMarkMenu(self.op, menu, cell.center)

    def choose_width(self, label: str, settle: float = 0.8) -> None:
        menu = self.open_width_menu()
        try:
            menu.choose(label)
        finally:
            self.op.wait(settle)

    def open_color_dialog(self, timeout: float = 3.0) -> "CenterMarkColorDialog":
        self.expand()
        line = self.line("Color")
        # The Color swatch is at the right edge of the row.
        self.op.click(int(self.window.rect.x + self.window.rect.width - 60),
                      int(line.center[1]))
        self.op.wait(0.5)
        try:
            window = self.op.find_window("Object Color", timeout=timeout)
        except LookupError:
            window = self.op.find_window("Color", timeout=timeout)
        return CenterMarkColorDialog(self.op, window)

    def set_color(self, _rgb: tuple[int, int, int]) -> None:
        raise NotImplementedError(
            "NX 2606 opens the Object Color palette; use "
            "open_color_dialog().click_swatch(row, column).ok() instead."
        )


class CenterMarkColorDialog:
    """The NX 2606 ``Object Color`` dialog opened by Style → Color.

    The palette is an 11-column grid of 24×27 px swatches.  Row 1 is the
    grayscale row and row 2 column 2 is pure red (verified on the 1832×1026
    layout used by the rest of the library).  The dialog also offers
    ``Find``, ``Subsets`` (All By Color), ``Inherit → Select Object``,
    ``OK`` and ``Cancel``.
    """

    TITLE = "Object Color"
    PALETTE_ORIGIN = (26, 97)
    PALETTE_STEP = (24, 27)
    PALETTE_COLUMNS = 11

    def __init__(self, op, window) -> None:
        self.op = op
        self.window = window

    def lines(self):
        rect = self.window.rect
        return [
            item for item in self.op.ocr(full_screen=True)
            if rect.x - 5 <= item.center[0] <= rect.x + rect.width + 20
            and rect.y <= item.center[1] <= rect.y + 900
        ]

    def _button(self, label: str):
        wanted = _key(label)
        matches = [item for item in self.lines() if _key(item.text) == wanted]
        # The Center Mark dialog can still be visible behind the Object Color
        # panel; its OK / Cancel sit higher than the color dialog's buttons.
        # The color dialog's own buttons are the bottom-most matches.
        return max(matches, key=lambda item: item.center[1]) if matches else None

    def click_swatch(self, row: int, column: int, settle: float = 0.4) -> None:
        """Click a 1-based palette swatch (row 1 = grayscale, 11 columns)."""
        if row < 1 or column < 1 or column > self.PALETTE_COLUMNS:
            raise ValueError("palette swatch is outside the 1-based 11-column grid")
        x = int(self.window.rect.x + self.PALETTE_ORIGIN[0]
                + (column - 1) * self.PALETTE_STEP[0])
        y = int(self.window.rect.y + self.PALETTE_ORIGIN[1]
                + (row - 1) * self.PALETTE_STEP[1])
        self.op.click(x, y)
        self.op.wait(settle)

    def ok(self, settle: float = 0.8) -> None:
        line = self._button("OK")
        if line is None:
            raise LookupError("Object Color OK button not found")
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)

    def cancel(self, settle: float = 0.8) -> None:
        line = self._button("Cancel")
        if line is not None:
            self.op.click(int(line.center[0]), int(line.center[1]))
        else:
            self.op.chord("esc")
        self.op.wait(settle)

    def close(self) -> None:
        self.cancel()


class CenterMarkFooter(_DialogPart):
    """Footer: OK / Apply / Cancel."""

    def _button(self, *keys: str):
        wanted = {_key(key) for key in keys}
        for item in self.lines():
            key = _key(item.text)
            if key in wanted:
                return item
            # OCR reads the enabled OK button as "< OK >", "OK >" or "OK »".
            if any(key.startswith(want) for want in wanted):
                return item
        return None

    def ok_enabled(self) -> bool:
        line = self._button("OK", "< OK >", "OK>", "<OK>")
        if line is None:
            return False
        key = _key(line.text)
        return "<" in key or ">" in key or "»" in key

    def apply(self, settle: float = 1.2) -> None:
        line = self._button("Apply")
        if line is None:
            raise LookupError("Apply button not found")
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)

    def ok(self, settle: float = 1.2) -> None:
        line = self._button("OK", "< OK >", "OK>", "<OK>")
        if line is None:
            raise LookupError("OK button not found")
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)
        if _dialog_window(self.op, 0.0) is not None:
            target = self.op.target
            self.op.click(target.rect.x + 600, target.rect.y + 250)
            self.op.wait(0.6)

    def cancel(self, settle: float = 0.8) -> None:
        line = self._button("Cancel")
        if line is None:
            raise LookupError("Cancel button not found")
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)


class CenterMarkMenu:
    """A popup list opened from the dialog (gear menu / Width list)."""

    def __init__(self, op, items, origin) -> None:
        self.op = op
        self.items = list(items)
        self.origin = origin
        self._open = True

    def _find(self, label: str):
        wanted = _key(label)
        exact = [item for item in self.items if _key(item.text) == wanted]
        if exact:
            return exact[0]
        return next((item for item in self.items if wanted in _key(item.text)), None)

    def labels(self) -> list[str]:
        return [item.text for item in self.items]

    def choose(self, label: str, settle: float = 0.7) -> None:
        item = self._find(label)
        if item is None:
            self.close()
            raise LookupError("menu item %r not found in %r" % (label, self.labels()))
        self.op.click(int(item.center[0]), int(item.center[1]))
        self._open = False
        self.op.wait(settle)

    def close(self) -> None:
        if self._open:
            self.op.chord("esc")
            self.op.wait(0.3)
            self._open = False


class CenterMarkDialogOptions(_DialogPart):
    """Title-bar gear menu, Help and Close."""

    def open_menu(self) -> CenterMarkMenu:
        window = self.window
        self.op.click(int(window.rect.x + 10), int(window.rect.y + 10))
        self.op.wait(0.8)
        self.op.move(900, 980)
        self.op.wait(0.2)
        known = {_key(item) for item in CENTER_MARK_GEAR_ITEMS}
        known.update({"savefavoriteas", "collapsedialog", "help(f1)", "help"})
        items = [
            item for item in self.op.ocr(full_screen=True)
            if window.rect.x - 80 <= item.center[0] <= window.rect.x + 280
            and window.rect.y + 15 <= item.center[1] <= window.rect.y + 340
            and _key(item.text) in known
        ]
        if not items:
            raise LookupError("Center Mark Dialog Options menu did not open")
        return CenterMarkMenu(self.op, items, (window.rect.x + 10, window.rect.y + 10))

    def choose(self, label: str, settle: float = 0.8) -> None:
        self.open_menu().choose(label, settle=settle)

    def reset(self) -> None:
        self.choose("Reset")

    def collapse(self) -> None:
        self.choose("Collapse Dialog")

    def help(self) -> None:
        self.choose("Help")

    def close_titlebar(self) -> None:
        window = self.window
        self.op.click(int(window.rect.x + window.rect.width - 14),
                      int(window.rect.y + 11))
        self.op.wait(0.7)

    def close(self) -> None:
        self.close_titlebar()


class CenterMarkDialog:
    """The NX 2606 Center Mark dialog and all of its groups as objects."""

    TITLE = CENTER_MARK_TITLE

    def __init__(self, op, window=None) -> None:
        self.op = op
        self.window = window if window is not None else _dialog_window_required(op, timeout=2.0)
        self.location = CenterMarkLocation(self)
        self.orientation = CenterMarkOrientation(self)
        self.associated = CenterMarkAssociated(self)
        self.settings = CenterMarkSettings(self)
        self.footer = CenterMarkFooter(self)
        self.dialog_options = CenterMarkDialogOptions(self)

    @classmethod
    def open(cls, op, *, timeout: float = 12.0) -> "CenterMarkDialog":
        window = _dialog_window(op, 0.0)
        if window is None:
            open_center_mark(op)
            window = _dialog_window(op, timeout=timeout)
        if window is None:
            raise LookupError("Center Mark dialog did not open")
        return cls(op, window)

    def refresh(self) -> "CenterMarkDialog":
        window = _dialog_window(self.op, 0.0)
        if window is not None:
            self.window = window
        return self

    # ------------------------------------------------------------ group state
    def _group_expanded(self, group: str) -> bool:
        name = _key(group)
        lines = dialog_lines(self.op)
        texts = [_key(item.text) for item in lines]
        if name == "location":
            return True
        if name == "associatedobjects":
            return sum(1 for text in texts if "selectobject" in text) >= 2
        if name == "legend":
            return any(text.strip() in ("a", "b", "c") for text in texts)
        if name == "dimensions":
            return any("gap" in text for text in texts)
        if name == "angle":
            return any("associative" in text for text in texts)
        if name == "style":
            return any("width" in text for text in texts)
        if name == "settings":
            return any(text in ("legend", "dimensions", "angle", "style") for text in texts)
        children = CENTER_MARK_GROUP_CHILDREN.get(group, ())
        return any(_key(child) in text for child in children for text in texts)

    def expand(self, group: str, settle: float = 0.6) -> "CenterMarkDialog":
        for _ in range(2):
            if self._group_expanded(group):
                return self
            line = _label_line(self.op, group)
            if line is None:
                raise LookupError("group %r not found" % group)
            self.op.click(int(line.center[0]), int(line.center[1]))
            self.op.wait(settle)
            self.refresh()
        if not self._group_expanded(group):
            raise LookupError("group %r did not expand" % group)
        return self

    def collapse(self, group: str, settle: float = 0.6) -> "CenterMarkDialog":
        for _ in range(2):
            if not self._group_expanded(group):
                return self
            line = _label_line(self.op, group)
            if line is None:
                raise LookupError("group %r not found" % group)
            self.op.click(int(line.center[0]), int(line.center[1]))
            self.op.wait(settle)
            self.refresh()
        if self._group_expanded(group):
            raise LookupError("group %r did not collapse" % group)
        return self

    # ------------------------------------------------------------------ misc
    def lines(self):
        return dialog_lines(self.op)

    def text(self) -> str:
        return dialog_text(self.op)

    def selected_count(self) -> int:
        return _selected_count(self.op)

    def close(self) -> None:
        self.dialog_options.close()


class CenterMarkSettings(_DialogPart):
    """The Settings group and its Legend / Dimensions / Angle / Style children."""

    def __init__(self, dialog: "CenterMarkDialog") -> None:
        super().__init__(dialog)
        self.legend = CenterMarkLegend(dialog)
        self.dimensions = CenterMarkDimensions(dialog)
        self.angle = CenterMarkAngle(dialog)
        self.style = CenterMarkStyle(dialog)

    def expand(self):
        return self.dialog.expand("Settings")

    def collapse(self):
        return self.dialog.collapse("Settings")

    def all_expanded(self) -> None:
        self.expand()
        self.legend.expand()
        self.angle.expand()
        self.style.expand()
