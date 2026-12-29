"""Reusable NX 2606 PMI Centerline UI helpers.

The helpers wrap the UI sequence validated against Designcenter / NX 2606
(1832x1026 desktop, PMI application, ``bearing_cap_ui.prt``) while building the
PMI Centerline parity evidence for ai-cad:

    PMI tab -> Supplemental Geometry -> Centerline icon
    -> select one or more cylindrical / conical faces (Select Object (N))
    -> ``< OK >`` (creates one centerline per face)

The dialog groups observed on NX 2606 are ``Face`` (Select Object),
``Associated Objects`` and ``Settings`` (``Legend`` / ``Dimensions`` with
``(A) Gap``, ``(B) Short Line Length``, ``(C) Extension`` and
``Set Extension Individually`` / ``Style`` with ``Color`` and ``Width``).
Only real mouse / keyboard input is sent and every selection step is verified
through OCR of the visible dialog.  Like :mod:`nxoperator.pmi`, the module is
pure UI automation and never imports an NX SDK.
"""

from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

from .pmi import _key, click_window

__all__ = [
    "CENTERLINE_RIBBON",
    "CENTERLINE_RESET",
    "CENTERLINE_TITLE",
    "CENTERLINE_GROUP_CHILDREN",
    "CENTERLINE_GEAR_ITEMS",
    "dialog_lines",
    "dialog_text",
    "open_centerline",
    "select_centerline_faces",
    "confirm_centerline",
    "reset_centerline",
    "add_centerline",
    "CenterlineDialog",
    "CenterlineFace",
    "CenterlineAssociated",
    "CenterlineSettings",
    "CenterlineLegend",
    "CenterlineDimensions",
    "CenterlineStyle",
    "CenterlineFooter",
    "CenterlineDialogOptions",
    "CenterlineMenu",
    "CenterlineColorDialog",
]

# Window-relative positions measured on the 1832x1026 NX 2606 layout used by
# the rest of the library (the NX window itself sits at -8,-8 with 1848x994).
# Supplemental Geometry stacks Center Mark / Centerline / Bolt Circle Centerline
# as three small icons; Centerline is the middle one.
CENTERLINE_RIBBON = (811, 101)
# Dialog title-bar Reset (circular arrow) at the top right of the 322-px panel.
CENTERLINE_RESET = (263, 11)

#: Window title of the docked NX 2606 dialog.
CENTERLINE_TITLE = "Centerline"

#: Group label -> labels that only show while that group is expanded.
CENTERLINE_GROUP_CHILDREN = {
    "Face": ("Select Object",),
    "Associated Objects": (),
    "Settings": ("Legend", "Dimensions", "Style"),
    "Legend": (),
    "Dimensions": ("(A) Gap", "(B) Short Line Length", "(C) Extension",
                   "Set Extension Individually"),
    "Style": ("Color", "Width"),
}

#: Title-bar gear items observed on the NX 2606 Centerline dialog.
CENTERLINE_GEAR_ITEMS = (
    "Centerline (Less)",
    "Centerline (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _win(op):
    return op.target


def _dialog_window(op, timeout: float = 2.0):
    return op.find_window("Centerline", timeout=timeout)


def dialog_lines(op, top: int = 820):
    """OCR lines that belong to the Centerline dialog (left docked panel)."""
    # The docked panel is its own top-level window ("Centerline") and NX may place or remember it
    # anywhere on screen; prefer its real rectangle, falling back to the standard left-docked area.
    try:
        win = _dialog_window(op, timeout=0.2)
        x0 = win.rect.x - 5
        x1 = win.rect.x + win.rect.width + 20
        y0 = win.rect.y
        y1 = win.rect.y + max(top, win.rect.height)
    except LookupError:
        win = _win(op)
        x0 = win.rect.x + 360
        x1 = win.rect.x + 700
        y0 = win.rect.y
        y1 = win.rect.y + top
    return [
        line for line in op.ocr(full_screen=True)
        if x0 < line.center[0] < x1 and y0 <= line.center[1] < y1
    ]


def dialog_text(op, top: int = 820) -> str:
    return " ".join(line.text for line in dialog_lines(op, top))


def _selected_count(op) -> int:
    match = re.search(r"Select Object\s*\((\d+)\)", dialog_text(op))
    return int(match.group(1)) if match else 0


def _ok_line(op):
    for line in dialog_lines(op):
        key = _key(line.text)
        if key in ("ok", "<ok>", "<ok >", "ok>"):
            return line
    return None


def _ensure_pmi_ribbon(op, settle: float = 1.5) -> None:
    """Click the PMI ribbon tab when it is visible; the Supplemental Geometry group must show."""
    tabs = [line for line in op.ocr(full_screen=True)
            if line.center[1] < 60 and _key(line.text) == "pmi"]
    if tabs:
        op.click(int(tabs[0].center[0]), int(tabs[0].center[1]))
        op.wait(settle)
    ribbon = op.ocr(full_screen=True, region=(300, 55, 700, 110))
    visible = any("supplemental" in _key(line.text) or "region" in _key(line.text) for line in ribbon)
    if not visible:
        op.wait(1.0)
        ribbon = op.ocr(full_screen=True, region=(300, 55, 700, 110))
        visible = any("supplemental" in _key(line.text) or "region" in _key(line.text) for line in ribbon)
    if not visible:
        raise LookupError("PMI ribbon (Supplemental Geometry group) is not visible")


def open_centerline(op, settle: float = 2.0):
    """Open the PMI Centerline command from the Supplemental Geometry icon stack."""
    _ensure_pmi_ribbon(op)
    click_window(op, *CENTERLINE_RIBBON)
    op.wait(settle)
    lines = dialog_lines(op)
    if not any("selectobject" in _key(line.text) for line in lines):
        # The docked panel window must exist even when OCR misses the tiny blue row.
        try:
            _dialog_window(op, timeout=1.0)
        except LookupError:
            raise LookupError("Centerline dialog did not open (no Select Object row)") from None
    return lines


def reset_centerline(op, settle: float = 1.0) -> None:
    """Click the dialog title-bar Reset (restores Gap 1.5 / Short Line Length 3 / Extension 5)."""
    dialog = _dialog_window(op)
    op.click(int(dialog.rect.x) + CENTERLINE_RESET[0], int(dialog.rect.y) + CENTERLINE_RESET[1])
    op.wait(settle)


def select_centerline_faces(
    op,
    points: Iterable[Sequence[int]],
    expected: int | None = None,
    settle: float = 1.0,
) -> int:
    """Click cylindrical / conical faces in the graphics window and verify Select Object (N).

    The ``Select Object (N)`` OCR reading on this tiny blue text can misread 1 as 0, so when
    the OCR count is lower than wanted the enabled ``< OK >`` button is used as the second
    signal.  Returns the number of clicked faces.
    """
    point_list = [(int(point[0]), int(point[1])) for point in points]
    for point in point_list:
        op.click(point[0], point[1])
        op.wait(settle)
    want = expected if expected is not None else len(point_list)
    if _selected_count(op) >= want:
        return len(point_list)
    deadline = time.time() + 20.0
    while time.time() < deadline:
        if _ok_line(op) is not None and "<" in _ok_line(op).text:
            return len(point_list)
        op.wait(0.4)
    raise LookupError(
        "Centerline did not select %d face(s) after clicking %d point(s) (Select Object OCR: %d)"
        % (want, len(point_list), _selected_count(op))
    )


def confirm_centerline(op, settle: float = 1.0) -> None:
    """Press ``< OK >``; dismiss the dialog with an empty viewport click if NX keeps it open."""
    line = _ok_line(op)
    if line is None:
        raise LookupError("Centerline OK button not found in the dialog")
    op.click(int(line.center[0]), int(line.center[1]))
    op.wait(settle)
    try:
        _dialog_window(op, timeout=0.6)
    except LookupError:
        return
    click_window(op, 1650, 300)
    op.wait(0.6)


def add_centerline(
    op,
    face_points: Iterable[Sequence[int]],
    settle: float = 1.5,
) -> int:
    """Create PMI Centerline(s) through the NX UI: one per selected cylindrical / conical face."""
    points = [(int(point[0]), int(point[1])) for point in face_points]
    if not points:
        raise ValueError("face_points must contain at least one point")
    open_centerline(op)
    count = select_centerline_faces(op, points, expected=len(points))
    confirm_centerline(op, settle=settle)
    return count


# --------------------------------------------------------------------- objects
def _first_number(text: str) -> float | None:
    match = re.search(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", text)
    return float(match.group(0)) if match else None


def _label_line(op, label: str):
    wanted = _key(label)
    lines = dialog_lines(op)
    exact = [line for line in lines if _key(line.text) == wanted]
    if exact:
        return exact[0]
    return next((line for line in lines if wanted in _key(line.text)), None)


def _select_rows(op):
    """Every ``Select Object (N)`` row, top to bottom."""
    rows = [line for line in dialog_lines(op) if "selectobject" in _key(line.text)]
    return sorted(rows, key=lambda row: row.center[1])


def _row_count(line) -> int:
    match = re.search(r"Select Object\s*\((\d+)\)", line.text)
    return int(match.group(1)) if match else 0


def _dialog_window_required(op, timeout: float = 0.8):
    try:
        return _dialog_window(op, timeout=timeout)
    except LookupError:
        raise LookupError("Centerline dialog did not open") from None


class _DialogPart:
    """Shared helpers for one group of the Centerline dialog."""

    def __init__(self, dialog: "CenterlineDialog") -> None:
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
            raise LookupError("Centerline dialog label %r not found" % label)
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

    def _value_point(self, label: str):
        try:
            cell = self._value_line(label)
            return (int(cell.center[0]), int(cell.center[1])), cell.text
        except LookupError:
            lab = self.line(label)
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
        if wanted is not None and parsed is not None and abs(parsed - wanted) > 1e-3:
            raise RuntimeError("field %r did not accept %r (now %r)" % (label, value, new_text))

    def _toggle_checkbox(self, label: str, settle: float = 0.5) -> None:
        """Click the check box at the left edge of its row."""
        line = self.line(label)
        self.op.click(int(self.window.rect.x + 35), int(line.center[1]))
        self.op.wait(settle)


class CenterlineFace(_DialogPart):
    """Face group: one or more cylindrical / conical faces."""

    def count(self) -> int:
        rows = _select_rows(self.op)
        return _row_count(rows[0]) if rows else 0

    def row(self):
        rows = _select_rows(self.op)
        if not rows:
            raise LookupError("Centerline Select Object row is not available")
        return rows[0]

    def activate(self, settle: float = 0.4) -> None:
        line = self.row()
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)

    def select(self, points: Iterable[Sequence[int]], expected: int | None = None,
               settle: float = 1.0) -> int:
        self.dialog.expand("Face")
        self.activate()
        count = select_centerline_faces(self.op, points, expected=expected, settle=settle)
        self.dialog.refresh()
        return count

    def clear(self, settle: float = 0.8) -> None:
        """Deactivate the pick row and click an empty point to drop the picks."""
        self.activate()
        target = self.op.target
        self.op.click(int(target.rect.x + 600), int(target.rect.y + 250))
        self.op.wait(settle)


class CenterlineAssociated(_DialogPart):
    """Associated Objects group (the second Select Object row)."""

    def count(self) -> int:
        rows = _select_rows(self.op)
        return _row_count(rows[1]) if len(rows) >= 2 else 0

    def row(self):
        rows = _select_rows(self.op)
        if len(rows) < 2:
            raise LookupError("Associated Objects select row is not available")
        return rows[1]

    def select(self, point: Sequence[int], settle: float = 1.0) -> None:
        self.dialog.expand("Face")
        self.dialog.expand("Associated Objects")
        row = self.row()
        self.op.click(int(row.center[0]), int(row.center[1]))
        self.op.wait(0.5)
        self.op.click(int(point[0]), int(point[1]))
        self.op.wait(settle)


class CenterlineLegend(_DialogPart):
    """Legend group (A / B / C dimension legend)."""

    def labels(self) -> list[str]:
        return [item.text.strip() for item in self.lines()
                if item.text.strip() in ("A", "B", "C")]


class CenterlineDimensions(_DialogPart):
    """Settings -> Dimensions: Gap / Short Line Length / Extension."""

    def _expand(self):
        self.dialog.expand("Settings")
        self.dialog.expand("Dimensions")

    def _value(self, label: str) -> float:
        self._expand()
        parsed = _first_number(self._value_line(label).text)
        if parsed is None:
            raise LookupError("numeric value for %r not found" % label)
        return parsed

    def gap(self) -> float:
        return self._value("Gap")

    def short_line_length(self) -> float:
        return self._value("Short Line Length")

    def extension(self) -> float:
        return self._value("Extension")

    def set_gap(self, value: float | int | str) -> None:
        self._expand()
        self._set_numeric("Gap", value)

    def set_short_line_length(self, value: float | int | str) -> None:
        self._expand()
        self._set_numeric("Short Line Length", value)

    def set_extension(self, value: float | int | str) -> None:
        self._expand()
        self._set_numeric("Extension", value)

    def toggle_set_extension_individually(self, settle: float = 0.5) -> None:
        self._expand()
        self._toggle_checkbox("Set Extension Individually", settle=settle)

    def set_extension_individually(self) -> None:
        self.toggle_set_extension_individually()


class CenterlineStyle(_DialogPart):
    """Settings -> Style: Color and Width."""

    def _expand(self):
        self.dialog.expand("Settings")
        self.dialog.expand("Style")

    def width(self) -> str:
        self._expand()
        return self._value_line("Width").text.strip()

    def open_width_menu(self):
        self._expand()
        cell = self._value_line("Width")
        self.op.click(int(cell.center[0]), int(cell.center[1]))
        self.op.wait(0.7)
        menu = [item for item in self.op.ocr(full_screen=True)
                if item.center[1] >= self.window.rect.y + 20
                and self.window.rect.x - 40 <= item.center[0]
                <= self.window.rect.x + self.window.rect.width + 220]
        return CenterlineMenu(self.op, menu, cell.center)

    def choose_width(self, label: str, settle: float = 0.8) -> None:
        menu = self.open_width_menu()
        try:
            menu.choose(label)
        finally:
            self.op.wait(settle)

    def open_color_dialog(self, timeout: float = 3.0) -> "CenterlineColorDialog":
        self._expand()
        line = self.line("Color")
        self.op.click(int(self.window.rect.x + self.window.rect.width - 60),
                      int(line.center[1]))
        self.op.wait(0.5)
        try:
            window = self.op.find_window("Object Color", timeout=timeout)
        except LookupError:
            window = self.op.find_window("Color", timeout=timeout)
        return CenterlineColorDialog(self.op, window)


class CenterlineMenu:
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


class CenterlineColorDialog:
    """The NX 2606 ``Object Color`` palette opened by Style -> Color.

    The palette is laid out as a 17-column grid of 16x25 px swatches.  Use
    :meth:`click_swatch` with a 1-based row and column, or :meth:`find` with a
    colour name such as ``Red``.
    """

    TITLE = "Object Color"
    PALETTE_ORIGIN = (34, 97)
    PALETTE_STEP = (16, 25)
    PALETTE_COLUMNS = 17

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
        return max(matches, key=lambda item: item.center[1]) if matches else None

    def click_swatch(self, row: int, column: int, settle: float = 0.4) -> None:
        """Click a 1-based palette swatch (row 1 = grayscale, 17 columns)."""
        if row < 1 or column < 1 or column > self.PALETTE_COLUMNS:
            raise ValueError("palette swatch is outside the 1-based 17-column grid")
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


class CenterlineFooter(_DialogPart):
    """Footer: OK / Apply / Cancel."""

    def _button(self, *keys: str):
        wanted = {_key(key) for key in keys}
        for item in self.lines():
            key = _key(item.text)
            if key in wanted:
                return item
            if any(key.startswith(want) for want in wanted):
                return item
        return None

    def ok_enabled(self) -> bool:
        line = self._button("OK", "< OK >", "OK>", "<OK>")
        if line is None:
            return False
        key = _key(line.text)
        return "<" in key or ">" in key

    def apply_enabled(self) -> bool:
        return self._button("Apply") is not None and self.dialog.face.count() > 0

    def apply(self, settle: float = 1.2) -> None:
        line = self._button("Apply")
        if line is None:
            raise LookupError("Apply button is not available")
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)
        self.dialog.refresh()

    def ok(self, settle: float = 1.2) -> None:
        line = self._button("OK", "< OK >", "OK>", "<OK>")
        if line is None:
            raise LookupError("OK button not found")
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(max(settle, 2.5))
        # NX may keep the command open for another pick.  A click in empty
        # viewport space dismisses the command and leaves the centerline.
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
        deadline = time.time() + 5.0
        while time.time() < deadline:
            try:
                _dialog_window(self.op, 0.0)
            except LookupError:
                break
            self.op.wait(0.25)


class CenterlineDialogOptions(_DialogPart):
    """Title-bar gear menu, Help and Close."""

    def open_menu(self) -> CenterlineMenu:
        window = self.window
        self.op.click(int(window.rect.x + 10), int(window.rect.y + 10))
        self.op.wait(0.8)
        self.op.move(900, 980)
        self.op.wait(0.2)
        known = {_key(item) for item in CENTERLINE_GEAR_ITEMS}
        known.update({"savefavoriteas", "collapsedialog", "help(f1)", "help",
                      "centerline(less)", "centerline(more)"})
        items = [
            item for item in self.op.ocr(full_screen=True)
            if window.rect.x - 80 <= item.center[0] <= window.rect.x + 280
            and window.rect.y + 15 <= item.center[1] <= window.rect.y + 340
            and _key(item.text) in known
        ]
        if not items:
            raise LookupError("Centerline Dialog Options menu did not open")
        return CenterlineMenu(self.op, items, (window.rect.x + 10, window.rect.y + 10))

    def choose(self, label: str, settle: float = 0.8) -> None:
        self.open_menu().choose(label, settle=settle)

    def hide_collapsed_groups(self, settle: float = 0.8) -> None:
        self.choose("Hide Collapsed Groups", settle=settle)

    def show_collapsed_groups(self, settle: float = 0.8) -> None:
        self.choose("Show Collapsed Groups", settle=settle)

    def save_favorite_as(self) -> None:
        self.choose("Save Favorite As...")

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


class CenterlineSettings(_DialogPart):
    """The Settings group and its Legend / Dimensions / Style children."""

    def __init__(self, dialog: "CenterlineDialog") -> None:
        super().__init__(dialog)
        self.legend = CenterlineLegend(dialog)
        self.dimensions = CenterlineDimensions(dialog)
        self.style = CenterlineStyle(dialog)

    def expand(self):
        return self.dialog.expand("Settings")

    def collapse(self):
        return self.dialog.collapse("Settings")

    def all_expanded(self) -> None:
        self.dialog.expand("Settings")
        self.dialog.expand("Legend")
        self.dialog.expand("Dimensions")
        self.dialog.expand("Style")


class CenterlineDialog:
    """The NX 2606 Centerline dialog and all of its groups as objects."""

    TITLE = CENTERLINE_TITLE

    def __init__(self, op, window=None) -> None:
        self.op = op
        self.window = window if window is not None else _dialog_window_required(op, timeout=2.0)
        self.face = CenterlineFace(self)
        self.associated = CenterlineAssociated(self)
        self.settings = CenterlineSettings(self)
        self.footer = CenterlineFooter(self)
        self.dialog_options = CenterlineDialogOptions(self)

    @classmethod
    def open(cls, op, *, timeout: float = 12.0) -> "CenterlineDialog":
        try:
            window = _dialog_window(op, 0.0)
        except LookupError:
            window = None
        if window is None:
            open_centerline(op)
            try:
                window = _dialog_window(op, timeout=timeout)
            except LookupError:
                window = None
        if window is None:
            raise LookupError("Centerline dialog did not open")
        return cls(op, window)

    def refresh(self) -> "CenterlineDialog":
        try:
            window = _dialog_window(self.op, 0.0)
        except LookupError:
            window = None
        if window is not None:
            self.window = window
        return self

    # ------------------------------------------------------------ group state
    def _group_expanded(self, group: str) -> bool:
        name = _key(group)
        texts = [_key(item.text) for item in dialog_lines(self.op)]
        if name == "face":
            return any("selectobject" in text for text in texts)
        if name == "associatedobjects":
            return sum(1 for text in texts if "selectobject" in text) >= 2
        if name == "legend":
            legend = _label_line(self.op, "Legend")
            dimensions = _label_line(self.op, "Dimensions")
            if legend is None or dimensions is None:
                return False
            return dimensions.center[1] - legend.center[1] > 60
        if name == "dimensions":
            return any("gap" in text for text in texts)
        if name == "style":
            return any("width" in text or "color" in text for text in texts)
        if name == "settings":
            return any(text in ("legend", "dimensions", "style") for text in texts)
        children = CENTERLINE_GROUP_CHILDREN.get(group, ())
        return any(_key(child) in text for child in children for text in texts)

    def expand(self, group: str, settle: float = 0.6) -> "CenterlineDialog":
        name = _key(group)
        if name in ("legend", "dimensions", "style"):
            self.expand("Settings", settle=settle)
        for _ in range(3):
            if self._group_expanded(group):
                return self
            line = _label_line(self.op, group)
            if line is None:
                raise LookupError("group %r not found" % group)
            self.op.click(int(line.center[0]), int(line.center[1]))
            self.op.wait(max(settle, 0.8))
            self.refresh()
        if not self._group_expanded(group):
            raise LookupError("group %r did not expand" % group)
        return self

    def collapse(self, group: str, settle: float = 0.6) -> "CenterlineDialog":
        for _ in range(3):
            if not self._group_expanded(group):
                return self
            line = _label_line(self.op, group)
            if line is None:
                raise LookupError("group %r not found" % group)
            self.op.click(int(line.center[0]), int(line.center[1]))
            self.op.wait(max(settle, 0.8))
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
        return self.face.count()

    def close(self) -> None:
        self.dialog_options.close()
