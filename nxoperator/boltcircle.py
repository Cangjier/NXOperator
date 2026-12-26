"""Reusable NX 2606 PMI Bolt Circle Centerline UI objects.

The helpers wrap the UI sequence validated against Designcenter / NX 2606
(1832x1026 desktop, PMI application, ``bearing_cap_ui.prt``) while building the
PMI Bolt Circle Centerline parity evidence for ai-cad:

    PMI tab -> Supplemental Geometry -> Bolt Circle Centerline icon
    -> Type ``Through 3 or More Points`` (default) or ``Center Point``
    -> select three circular edges (or centre + radius reference for Center Point)
    -> (optional) clear ``Full Circle``
    -> ``< OK >`` (the dialog closes; click an empty viewport point if it stays open)

Only real mouse / keyboard input is sent and every selection step is verified
through OCR of the visible dialog.  Like :mod:`nxoperator.pmi`, the module is
pure UI automation and never imports an NX SDK.

Object API (preferred for documentation / repeatable captures)::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    dialog = op.open_bolt_circle()
    dialog.placement.choose_type("Center Point")
    dialog.placement.toggle_full_circle()
    dialog.expand("Settings")
    dialog.settings.dimensions.set_gap(2.0)
    dialog.settings.dimensions.set_center_cross(4.0)
    dialog.settings.dimensions.set_extension(7.0)
    dialog.placement.select([(744, 598), (834, 367), (832, 830)])
    dialog.footer.apply()

Observed groups on NX 2606: ``Placement`` (Type, Select Object (N), Full
Circle), nested ``Orientation`` (Lock Plane / Alternate Plane / Specify
Plane), ``Associated Objects``, ``Inherit`` (Select Centerline (N)),
``Settings`` (``Legend``, ``Dimensions`` — (A) Gap, (B) Center Cross,
(C) Extension, Set Extension Individually — and ``Style`` — Color / Width),
footer ``OK`` / ``Apply`` / ``Cancel`` and the title-bar Dialog Options
menu (gear / Reset / Help).
"""

from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

from .pmi import _key, activate_application, change_dialog_type, click_window

__all__ = [
    "BOLT_CIRCLE_TITLE",
    "BOLT_CIRCLE_RIBBON",
    "BOLT_CIRCLE_OK",
    "BOLT_CIRCLE_FULL_CIRCLE",
    "BOLT_CIRCLE_TYPE_THROUGH",
    "BOLT_CIRCLE_TYPE_CENTER",
    "BOLT_CIRCLE_GROUP_CHILDREN",
    "BOLT_CIRCLE_GEAR_ITEMS",
    "dialog_lines",
    "dialog_text",
    "open_bolt_circle",
    "set_bolt_circle_type",
    "toggle_full_circle",
    "select_bolt_circle_objects",
    "confirm_bolt_circle",
    "add_bolt_circle",
    "BoltCircleDialog",
    "BoltCircleMenu",
    "BoltCircleColorDialog",
]

# Window-relative positions measured on the 1832x1026 NX 2606 layout used by
# the rest of the library (the NX window itself sits at -8,-8 with 1848x994).
BOLT_CIRCLE_RIBBON = (811, 128)
BOLT_CIRCLE_TYPE_AT = (160, 50)
BOLT_CIRCLE_OK = (496, 323)
BOLT_CIRCLE_FULL_CIRCLE = (401, 153)
BOLT_CIRCLE_VIEWPORT_EMPTY = (1650, 300)
BOLT_CIRCLE_TYPE_THROUGH = "Through 3 or More Points"
BOLT_CIRCLE_TYPE_CENTER = "Center Point"

#: Window title of the docked NX 2606 dialog.
BOLT_CIRCLE_TITLE = "Bolt Circle Centerline"

#: Group label -> labels that only show while that group is expanded.
BOLT_CIRCLE_GROUP_CHILDREN = {
    "Placement": ("Full Circle",),
    "Orientation": ("Lock Plane", "Alternate Plane", "Specify Plane",
                    "Project onto Plane", "Section Plane"),
    "Associated Objects": (),
    "Inherit": (),
    "Settings": ("Legend", "Dimensions", "Style"),
    "Legend": (),
    "Dimensions": ("(A) Gap", "(B) Center Cross", "(C) Extension"),
    "Style": ("Color", "Width"),
}

#: Known title-bar gear items observed in the PMI annotation dialogs.  Only
#: the ones OCR actually finds in the opened menu are used.
BOLT_CIRCLE_GEAR_ITEMS = (
    "Dialog Options",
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


def _dialog_window_safe(op, timeout: float = 0.0):
    """Return the real dialog window, or ``None`` when it is not open."""
    finder = getattr(op, "find_window", None)
    if finder is None:
        return None
    try:
        return finder(BOLT_CIRCLE_TITLE, timeout=timeout)
    except Exception:
        return None


def dialog_lines(op, top: int = 900):
    """OCR lines that belong to the Bolt Circle Centerline dialog.

    The panel can be docked at the left or the right edge, so the horizontal
    bounds come from the real dialog window title when it is available.  If
    no titled window is found (offline tests), the old left-dock rectangle is
    used.
    """
    win = _dialog_window_safe(op)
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


def dialog_text(op, top: int = 820) -> str:
    """All OCR text of the dialog joined into one string (for assertions)."""
    return " ".join(line.text for line in dialog_lines(op, top))


def _selected_count(op) -> int:
    match = re.search(r"Select Object\s*\((\d+)\)", dialog_text(op))
    return int(match.group(1)) if match else 0


def _ensure_pmi_ribbon(op, settle: float = 1.5) -> None:
    """Open the PMI ribbon tab if needed and verify the Supplemental Geometry group."""
    tabs = [line for line in op.ocr(region=(0, 30, 800, 30)) if line.text.strip() == "PMI"]
    if tabs:
        op.click(int(tabs[0].center[0]), int(tabs[0].center[1]))
        op.wait(settle)
    ribbon = op.ocr(region=(300, 55, 700, 110))
    visible = any(
        "supplemental" in _key(line.text) or "region" in _key(line.text) or "product" in _key(line.text)
        for line in ribbon
    )
    if not visible:
        # One retry: the PMI application switch can repaint the ribbon a moment later.
        op.wait(1.0)
        ribbon = op.ocr(region=(300, 55, 700, 110))
        visible = any(
            "supplemental" in _key(line.text) or "region" in _key(line.text) or "product" in _key(line.text)
            for line in ribbon
        )
    if not visible:
        raise LookupError("PMI ribbon (Supplemental Geometry group) is not visible")


def open_bolt_circle(op, settle: float = 2.0, application: str = "PMI"):
    """Activate the PMI application and open the Bolt Circle Centerline command."""
    # If the PMI ribbon is already visible the application dropdown does not necessarily list PMI
    # (it is an add-on toggle), so only switch when the Supplemental Geometry group is missing.
    try:
        ribbon = op.ocr(region=(0, 30, 800, 30))
        on_pmi_tab = any(line.text.strip() == "PMI" for line in ribbon)
    except Exception:
        on_pmi_tab = False
    if not on_pmi_tab:
        try:
            activate_application(op, application, settle=4.0)
        except LookupError:
            pass
    _ensure_pmi_ribbon(op)
    click_window(op, *BOLT_CIRCLE_RIBBON)
    op.wait(settle)
    lines = dialog_lines(op)
    if not any("placement" in _key(line.text) for line in lines):
        raise LookupError("Bolt Circle Centerline dialog did not open (no Placement group)")
    return lines


def _dialog_window(op, timeout: float = 2.0):
    return op.find_window("Bolt Circle Centerline", timeout=timeout)


def set_bolt_circle_type(op, choice: str, settle: float = 0.6) -> None:
    """Pick ``Through 3 or More Points`` or ``Center Point`` from the Type list."""
    normalized = _key(choice)
    if normalized not in (_key(BOLT_CIRCLE_TYPE_THROUGH), _key(BOLT_CIRCLE_TYPE_CENTER)):
        raise ValueError("choice must be %r or %r" % (BOLT_CIRCLE_TYPE_THROUGH, BOLT_CIRCLE_TYPE_CENTER))
    dialog = _dialog_window(op)
    change_dialog_type(op, dialog, choice, dropdown_local=BOLT_CIRCLE_TYPE_AT)
    op.wait(settle)
    if _key(choice) not in _key(dialog_text(op)):
        raise LookupError("Type was not switched to %r" % choice)


def toggle_full_circle(op, settle: float = 0.5) -> None:
    """Click the ``Full Circle`` checkbox (toggles the state).

    NX may dock the dialog on the left or the right edge, so the checkbox is
    located from the dialog window rectangle and the OCR ``Full Circle`` row
    instead of the window-relative fallback coordinates.
    """
    win = _dialog_window_safe(op, 0.0)
    line = _label_line(op, "Full Circle")
    if win is not None and line is not None:
        op.click(int(win.rect.x + 31), int(line.center[1]))
    else:
        click_window(op, *BOLT_CIRCLE_FULL_CIRCLE)
    op.wait(settle)


def _full_circle_checked(op) -> bool:
    """Read the Full Circle checkbox pixel (NX 2606 checked = light teal tick, unchecked = dialog grey)."""
    win = _dialog_window_safe(op, 0.0)
    if win is None:
        return True
    line = _label_line(op, "Full Circle")
    y = int(line.center[1]) if line is not None else win.rect.y + 149
    try:
        # NX draws the tick at the far left of the checkbox (24 px from the
        # panel edge); the box itself has no fill when unchecked.  Sample one
        # of the two pixel rows that carry the tick.
        r, g, b = op.pixel(win.rect.x + 24, y - 1)
    except Exception:
        return True
    # Unchecked is white (255,255,255); checked carries a dark tick / teal border.
    return (r + g + b) < 450


def _ready_by_mark(op) -> bool:
    """The Select Object mark turns from red ✱ to green ✓ once enough objects are selected."""
    win = _dialog_window_safe(op, 0.0)
    if win is None:
        return False
    line = _label_line(op, "Select Object")
    y = int(line.center[1]) if line is not None else win.rect.y + 120
    try:
        # Measured on NX 2606: the green check sits 26 px from the dialog's left
        # edge, 2 px above the Select Object row centre.
        r, g, b = op.pixel(win.rect.x + 26, y - 2)
        return g > 150 and g > r + 80 and g > b + 80
    except Exception:
        pass
    return False


def select_bolt_circle_objects(
    op,
    points: Iterable[Sequence[int]],
    expected: int | None = None,
    settle: float = 1.0,
) -> int:
    """Click circular edges / arcs and verify that the dialog reaches a valid selection state.

    The ``Select Object (N)`` OCR reading is unreliable on this small blue text (it also misreads 1
    as 0), so the authoritative check is the enabled ``< OK >`` button after all clicks.  Returns the
    number of clicked objects.
    """
    point_list = list(points)
    for point in point_list:
        op.click(int(point[0]), int(point[1]))
        op.wait(settle)
    want = expected if expected is not None else len(point_list)
    if hasattr(op, "pixel"):
        # Resolve the green check position once; polling only the pixel is much
        # faster than re-reading the whole screen with OCR on every iteration.
        win = _dialog_window_safe(op, 0.0)
        row = _label_line(op, "Select Object")
        point = (int(win.rect.x + 26), int(row.center[1]) - 2) if win is not None and row is not None else None
        deadline = time.time() + 30.0
        while time.time() < deadline:
            if point is not None:
                try:
                    r, g, b = op.pixel(*point)
                    ready = g > 150 and g > r + 80 and g > b + 80
                except Exception:
                    ready = False
            else:
                ready = _ready_by_mark(op)
            if ready:
                return len(point_list)
            op.wait(0.25)
    text = dialog_text(op)
    if "<ok>" in _key(text) or _selected_count(op) >= want:
        return len(point_list)
    raise LookupError(
        "Bolt Circle Centerline did not become ready after clicking %d objects (Select Object OCR: %d)"
        % (len(point_list), _selected_count(op))
    )


def confirm_bolt_circle(op, settle: float = 1.0) -> None:
    """Press ``< OK >`` and dismiss the dialog if NX keeps it open.

    The enabled button is found through the dialog OCR (the dialog can be
    docked at either edge); the old window-relative coordinates remain only
    as an offline fallback.  NX 2606 takes a couple of seconds to close the
    dialog after ``< OK >`` when a centerline is being computed, so the dialog
    is given time before the empty-viewport fallback click.
    """
    line = None
    try:
        win = _dialog_window(op, timeout=0.0)
        for item in dialog_lines(op):
            key = _key(item.text)
            if key in ("ok", "<ok>", "ok>", "<ok") or key.startswith("ok"):
                line = item
                break
        if line is None:
            click_window(op, *BOLT_CIRCLE_OK)
        else:
            op.click(int(line.center[0]), int(line.center[1]))
    except Exception:
        click_window(op, *BOLT_CIRCLE_OK)
    op.wait(max(settle, 2.5))
    try:
        _dialog_window(op, timeout=0.6)
    except LookupError:
        return
    click_window(op, *BOLT_CIRCLE_VIEWPORT_EMPTY)
    op.wait(0.6)


def add_bolt_circle(
    op,
    object_points: Iterable[Sequence[int]],
    kind: str = BOLT_CIRCLE_TYPE_THROUGH,
    full_circle: bool = True,
    settle: float = 1.5,
) -> int:
    """Create one PMI Bolt Circle Centerline through the NX UI.

    ``object_points`` are points on circular edges (three or more for Through 3
    or More Points; centre + radius reference for Center Point).  Returns the
    selected object count shown in the dialog before OK.
    """
    points = [(int(p[0]), int(p[1])) for p in object_points]
    if not points:
        raise ValueError("object_points must contain at least one point")
    if _key(kind) == _key(BOLT_CIRCLE_TYPE_CENTER) and len(points) < 2:
        raise ValueError("Center Point needs a centre object and a radius reference object")
    if _key(kind) != _key(BOLT_CIRCLE_TYPE_CENTER) and len(points) < 3:
        raise ValueError("Through 3 or More Points needs at least three objects")
    open_bolt_circle(op)
    # Type and Full Circle persist across NX command invocations, so normalise both explicitly.
    want_center = _key(kind) == _key(BOLT_CIRCLE_TYPE_CENTER)
    current = _key(dialog_text(op))
    if want_center and _key(BOLT_CIRCLE_TYPE_CENTER) not in current:
        set_bolt_circle_type(op, BOLT_CIRCLE_TYPE_CENTER)
    if not want_center and _key(BOLT_CIRCLE_TYPE_THROUGH) not in current:
        set_bolt_circle_type(op, BOLT_CIRCLE_TYPE_THROUGH)
    if full_circle and not _full_circle_checked(op):
        toggle_full_circle(op)
    if not full_circle and _full_circle_checked(op):
        toggle_full_circle(op)
    count = select_bolt_circle_objects(op, points, settle=settle)
    confirm_bolt_circle(op)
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


def _dialog_window_required(op, timeout: float = 0.8):
    win = _dialog_window_safe(op, timeout=timeout)
    if win is None:
        raise LookupError("Bolt Circle Centerline dialog did not open")
    return win


class _DialogPart:
    """Shared helpers for one group of the Bolt Circle Centerline dialog."""

    def __init__(self, dialog: "BoltCircleDialog") -> None:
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
            raise LookupError("Bolt Circle Centerline dialog label %r not found" % label)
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
        line = self.line(label)
        # Checkboxes sit in a fixed column 35 px from the panel's left edge.
        self.op.click(int(self.window.rect.x + 35), int(line.center[1]))
        self.op.wait(settle)


class BoltCirclePlacement(_DialogPart):
    """Placement group: Type, Select Object (N) and Full Circle."""

    def show_shortcuts(self) -> bool:
        """True when the Type field shows the two shortcut icons instead of the type name."""
        if _dialog_window_safe(self.op, 0.0) is None:
            raise LookupError("Bolt Circle Centerline dialog is not open")
        for attempt in range(4):
            text = _key(self.text())
            if _key(BOLT_CIRCLE_TYPE_THROUGH) in text or _key(BOLT_CIRCLE_TYPE_CENTER) in text:
                return False
            if attempt < 3:
                self.op.wait(0.4)
        return True

    def toggle_show_shortcuts(self, settle: float = 0.7) -> None:
        """Open the Type list and click its ``Show Shortcuts`` item."""
        win = self.window
        self.op.click(int(win.rect.x + win.rect.width - 18), int(win.rect.y + 49))
        self.op.wait(0.8)
        items = [
            item for item in self.op.ocr(full_screen=True)
            if "showshortcuts" in _key(item.text) or "hideshortcuts" in _key(item.text)
        ]
        if not items:
            self.op.chord("esc")
            raise LookupError("Show/Hide Shortcuts item not found in the Type list")
        self.op.click(int(items[0].center[0]), int(items[0].center[1]))
        self.op.wait(settle)
        self.dialog.refresh()

    def set_show_shortcuts(self, enabled: bool, settle: float = 0.7) -> None:
        if self.show_shortcuts() != enabled:
            self.toggle_show_shortcuts(settle=settle)

    def type_value(self) -> str:
        text = _key(self.text())
        for name in (BOLT_CIRCLE_TYPE_THROUGH, BOLT_CIRCLE_TYPE_CENTER):
            if _key(name) in text:
                return name
        return ""

    def choose_type(self, choice: str, settle: float = 0.6) -> None:
        set_bolt_circle_type(self.op, choice, settle=settle)
        self.dialog.refresh()

    def count(self) -> int:
        return _selected_count(self.op)

    def select(self, points: Iterable[Sequence[int]], expected: int | None = None,
               settle: float = 1.0) -> int:
        count = select_bolt_circle_objects(self.op, points, expected=expected, settle=settle)
        self.dialog.refresh()
        return count

    def full_circle(self) -> bool:
        return _full_circle_checked(self.op)

    def toggle_full_circle(self, settle: float = 0.5) -> None:
        toggle_full_circle(self.op, settle=settle)
        self.dialog.refresh()

    def ok_enabled(self) -> bool:
        return self.dialog.footer.ok_enabled()


class BoltCircleOrientation(_DialogPart):
    """Orientation group (Lock Plane / Alternate Plane / Specify Plane)."""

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


class BoltCircleAssociated(_DialogPart):
    """Associated Objects group (a second Select Object row)."""

    def select(self, point: Sequence[int], settle: float = 1.0) -> None:
        """Pick an associated object after expanding the group.

        The group has its own ``Select Object (n)`` row; the topmost row in
        the dialog belongs to Placement, so the *last* matching row is used.
        """
        self.dialog.expand("Associated Objects")
        matches = [item for item in self.lines() if "selectobject" in _key(item.text)]
        if len(matches) < 2:
            raise LookupError("Associated Objects select row is not available")
        row = matches[-1]
        self.op.click(int(row.center[0]), int(row.center[1]))
        self.op.wait(0.5)
        self.op.click(int(point[0]), int(point[1]))
        self.op.wait(settle)


class BoltCircleInherit(_DialogPart):
    """Inherit group (Select Centerline (N))."""

    def count(self) -> int:
        match = re.search(r"Select Centerline\s*\((\d+)\)", self.text())
        return int(match.group(1)) if match else 0

    def select(self, point: Sequence[int], settle: float = 1.0) -> None:
        self.dialog.expand("Inherit")
        matches = [item for item in self.lines() if "selectcenterline" in _key(item.text)]
        if not matches:
            raise LookupError("Inherit Select Centerline row is not available")
        row = matches[-1]
        self.op.click(int(row.center[0]), int(row.center[1]))
        self.op.wait(0.5)
        self.op.click(int(point[0]), int(point[1]))
        self.op.wait(settle)


class BoltCircleLegend(_DialogPart):
    """Legend group (A / B / C dimension legend)."""

    def labels(self) -> list[str]:
        return [item.text.strip() for item in self.lines()
                if item.text.strip() in ("A", "B", "C")]


class BoltCircleDimensions(_DialogPart):
    """Settings -> Dimensions: Gap / Center Cross / Extension."""

    def _value(self, label: str) -> float:
        self.dialog.expand("Settings")
        self.dialog.expand("Dimensions")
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
        self.dialog.expand("Settings")
        self.dialog.expand("Dimensions")
        self._set_numeric("Gap", value)

    def set_center_cross(self, value: float | int | str) -> None:
        self.dialog.expand("Settings")
        self.dialog.expand("Dimensions")
        self._set_numeric("Center Cross", value)

    def set_extension(self, value: float | int | str) -> None:
        self.dialog.expand("Settings")
        self.dialog.expand("Dimensions")
        self._set_numeric("Extension", value)

    def toggle_set_extension_individually(self) -> None:
        self.dialog.expand("Settings")
        self.dialog.expand("Dimensions")
        self._toggle_checkbox("Set Extension Individually")


class BoltCircleStyle(_DialogPart):
    """Settings -> Style: Color and Width."""

    def width(self) -> str:
        self.dialog.expand("Settings")
        self.dialog.expand("Style")
        return self._value_line("Width").text.strip()

    def open_width_menu(self):
        self.dialog.expand("Settings")
        self.dialog.expand("Style")
        cell = self._value_line("Width")
        self.op.click(int(cell.center[0]), int(cell.center[1]))
        self.op.wait(0.7)
        menu = [item for item in self.op.ocr(full_screen=True)
                if item.center[1] >= self.window.rect.y + 20
                and self.window.rect.x - 40 <= item.center[0]
                <= self.window.rect.x + self.window.rect.width + 220]
        return BoltCircleMenu(self.op, menu, cell.center)

    def choose_width(self, label: str, settle: float = 0.8) -> None:
        menu = self.open_width_menu()
        try:
            menu.choose(label)
        finally:
            self.op.wait(settle)

    def open_color_dialog(self, timeout: float = 3.0) -> "BoltCircleColorDialog":
        self.dialog.expand("Settings")
        self.dialog.expand("Style")
        line = self.line("Color")
        # The Color swatch is at the right edge of the row.
        self.op.click(int(self.window.rect.x + self.window.rect.width - 60),
                      int(line.center[1]))
        self.op.wait(0.5)
        try:
            window = self.op.find_window("Object Color", timeout=timeout)
        except LookupError:
            window = self.op.find_window("Color", timeout=timeout)
        return BoltCircleColorDialog(self.op, window)


class BoltCircleMenu:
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


class BoltCircleColorDialog:
    """The NX 2606 ``Object Color`` dialog opened by Style -> Color.

    The palette is an 11-column grid of 24x27 px swatches.  Row 1 is the
    grayscale row and row 2 column 2 is pure red (verified on the 1832x1026
    layout used by the rest of the library).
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


class BoltCircleFooter(_DialogPart):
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
        if _dialog_window_safe(self.op, 0.0) is not None:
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
        while time.time() < deadline and _dialog_window_safe(self.op, 0.0) is not None:
            self.op.wait(0.25)


class BoltCircleDialogOptions(_DialogPart):
    """Title-bar gear menu, Help and Close."""

    def open_menu(self) -> BoltCircleMenu:
        window = self.window
        self.op.click(int(window.rect.x + 10), int(window.rect.y + 10))
        self.op.wait(0.8)
        self.op.move(900, 980)
        self.op.wait(0.2)
        known = {_key(item) for item in BOLT_CIRCLE_GEAR_ITEMS}
        known.update({"savefavoriteas", "collapsedialog", "help(f1)", "help"})
        items = [
            item for item in self.op.ocr(full_screen=True)
            if window.rect.x - 80 <= item.center[0] <= window.rect.x + 280
            and window.rect.y + 15 <= item.center[1] <= window.rect.y + 340
            and _key(item.text) in known
        ]
        if not items:
            raise LookupError("Bolt Circle Centerline Dialog Options menu did not open")
        return BoltCircleMenu(self.op, items, (window.rect.x + 10, window.rect.y + 10))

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


class BoltCircleSettings(_DialogPart):
    """The Settings group and its Legend / Dimensions / Style children."""

    def __init__(self, dialog: "BoltCircleDialog") -> None:
        super().__init__(dialog)
        self.legend = BoltCircleLegend(dialog)
        self.dimensions = BoltCircleDimensions(dialog)
        self.style = BoltCircleStyle(dialog)

    def expand(self):
        return self.dialog.expand("Settings")

    def collapse(self):
        return self.dialog.collapse("Settings")

    def all_expanded(self) -> None:
        self.dialog.expand("Settings")
        self.dialog.expand("Legend")
        self.dialog.expand("Dimensions")
        self.dialog.expand("Style")


class BoltCircleDialog:
    """The NX 2606 Bolt Circle Centerline dialog and all of its groups as objects."""

    TITLE = BOLT_CIRCLE_TITLE

    def __init__(self, op, window=None) -> None:
        self.op = op
        self.window = window if window is not None else _dialog_window_required(op, timeout=2.0)
        self.placement = BoltCirclePlacement(self)
        self.orientation = BoltCircleOrientation(self)
        self.associated = BoltCircleAssociated(self)
        self.inherit = BoltCircleInherit(self)
        self.settings = BoltCircleSettings(self)
        self.footer = BoltCircleFooter(self)
        self.dialog_options = BoltCircleDialogOptions(self)

    @classmethod
    def open(cls, op, *, timeout: float = 12.0) -> "BoltCircleDialog":
        window = _dialog_window_safe(op, 0.0)
        if window is None:
            open_bolt_circle(op)
            window = _dialog_window_safe(op, timeout=timeout)
        if window is None:
            raise LookupError("Bolt Circle Centerline dialog did not open")
        return cls(op, window)

    def refresh(self) -> "BoltCircleDialog":
        window = _dialog_window_safe(self.op, 0.0)
        if window is not None:
            self.window = window
        return self

    # ------------------------------------------------------------ group state
    def _group_expanded(self, group: str) -> bool:
        name = _key(group)
        texts = [_key(item.text) for item in dialog_lines(self.op)]
        if name == "placement":
            return True
        if name == "orientation":
            return any(
                any(_key(child) in text for child in BOLT_CIRCLE_GROUP_CHILDREN["Orientation"])
                for text in texts
            )
        if name == "associatedobjects":
            return sum(1 for text in texts if "selectobject" in text) >= 2
        if name == "inherit":
            return any("selectcenterline" in text for text in texts)
        if name == "legend":
            # The Legend graphic itself is not readable by OCR.  When it is
            # expanded the Dimensions row is pushed ~140 px below the Legend
            # header (28 px when collapsed).
            legend = _label_line(self.op, "Legend")
            dimensions = _label_line(self.op, "Dimensions")
            if legend is None or dimensions is None:
                return False
            return dimensions.center[1] - legend.center[1] > 60
        if name == "dimensions":
            return any("gap" in text for text in texts)
        if name == "style":
            return any("width" in text for text in texts) or any("color" in text for text in texts)
        if name == "settings":
            return any(text in ("legend", "dimensions", "style") for text in texts)
        children = BOLT_CIRCLE_GROUP_CHILDREN.get(group, ())
        return any(_key(child) in text for child in children for text in texts)

    def expand(self, group: str, settle: float = 0.6) -> "BoltCircleDialog":
        name = _key(group)
        # Nested groups need their parent expanded first.
        if name in ("orientation",):
            self.expand("Placement", settle=settle)
        if name in ("legend", "dimensions", "style"):
            self.expand("Settings", settle=settle)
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

    def collapse(self, group: str, settle: float = 0.6) -> "BoltCircleDialog":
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
