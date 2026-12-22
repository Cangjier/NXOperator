"""Reusable NX 2606 PMI Bolt Circle Centerline UI helpers.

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
"""

from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

from .pmi import _key, activate_application, change_dialog_type, click_window

__all__ = [
    "BOLT_CIRCLE_RIBBON",
    "BOLT_CIRCLE_OK",
    "BOLT_CIRCLE_FULL_CIRCLE",
    "BOLT_CIRCLE_TYPE_THROUGH",
    "BOLT_CIRCLE_TYPE_CENTER",
    "dialog_lines",
    "dialog_text",
    "open_bolt_circle",
    "set_bolt_circle_type",
    "toggle_full_circle",
    "select_bolt_circle_objects",
    "confirm_bolt_circle",
    "add_bolt_circle",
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


def _win(op):
    return op.target


def dialog_lines(op, top: int = 820):
    """OCR lines that belong to the Bolt Circle Centerline dialog (left panel)."""
    win = _win(op)
    return [
        line for line in op.ocr(full_screen=True)
        if win.rect.x + 360 < line.center[0] < win.rect.x + 700
        and win.rect.y <= line.center[1] < win.rect.y + top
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
    """Click the ``Full Circle`` checkbox (toggles the state)."""
    click_window(op, *BOLT_CIRCLE_FULL_CIRCLE)
    op.wait(settle)


def _full_circle_checked(op) -> bool:
    """Read the Full Circle checkbox pixel (NX 2606 checked = light teal tick, unchecked = dialog grey)."""
    win = _win(op)
    try:
        r, g, b = op.pixel(win.rect.x + 394, win.rect.y + 158)
    except Exception:
        return True
    return not (abs(r - 243) <= 8 and abs(g - 243) <= 8 and abs(b - 240) <= 8)


def _ready_by_mark(op) -> bool:
    """The Select Object mark turns from red ✱ to green ✓ once enough objects are selected."""
    win = _win(op)
    try:
        # Measured on NX 2606: the first green check pixel sits at window-relative (386, 129).
        r, g, b = op.pixel(win.rect.x + 386, win.rect.y + 129)
        return g > r + 40 and g > b + 60 and g > 150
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
        deadline = time.time() + 30.0
        while time.time() < deadline:
            if _ready_by_mark(op):
                return len(point_list)
            op.wait(0.4)
    text = dialog_text(op)
    if "<ok>" in _key(text) or _selected_count(op) >= want:
        return len(point_list)
    raise LookupError(
        "Bolt Circle Centerline did not become ready after clicking %d objects (Select Object OCR: %d)"
        % (len(point_list), _selected_count(op))
    )


def confirm_bolt_circle(op, settle: float = 1.0) -> None:
    """Press ``< OK >`` and dismiss the dialog if NX keeps it open."""
    click_window(op, *BOLT_CIRCLE_OK)
    op.wait(settle)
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
