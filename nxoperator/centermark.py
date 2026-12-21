"""Reusable NX 2606 PMI Center Mark UI helpers.

The helpers wrap the UI sequence validated against Designcenter / NX 2606
(1832x1026 desktop, PMI application, ``bearing_cap_ui.prt``) while building the
PMI Center Mark parity evidence for ai-cad:

    PMI tab -> Supplemental Geometry -> Center Mark icon
    -> (optional) Create Multiple Center Marks
    -> select a circular edge / arc (Select Object (N))
    -> click the center position (status: "Define position for center mark")
    -> < OK >

Only real mouse / keyboard input is sent and every step is verified through
OCR of the visible dialog.  Like :mod:`nxoperator.pmi`, the module is pure UI
automation and never imports an NX SDK.
"""

from __future__ import annotations

import re
from typing import Iterable, Sequence

from .pmi import _key, activate_application, click_window

__all__ = [
    "CENTER_MARK_RIBBON",
    "CENTER_MARK_OK",
    "CENTER_MARK_MULTIPLE_CHECKBOX",
    "dialog_lines",
    "dialog_text",
    "open_center_mark",
    "expand_group",
    "toggle_multiple_center_marks",
    "pick_center_mark_object",
    "define_center_mark_position",
    "confirm_center_mark",
    "add_center_mark",
]

# Window-relative positions measured on the 1832x1026 NX 2606 layout used by
# the rest of the library (the NX window itself sits at -8,-8 with 1848x994).
CENTER_MARK_RIBBON = (811, 81)
CENTER_MARK_OK = (496, 251)
CENTER_MARK_MULTIPLE_CHECKBOX = (393, 112)


def _win(op):
    return op.target


def dialog_lines(op, top: int = 520):
    """OCR lines that belong to the Center Mark dialog area (left docked panel)."""
    win = _win(op)
    return [
        line for line in op.ocr(full_screen=True)
        if win.rect.x + 360 < line.center[0] < win.rect.x + 700
        and win.rect.y <= line.center[1] < win.rect.y + top
    ]


def dialog_text(op, top: int = 520) -> str:
    """All OCR text of the dialog joined into one string (for assertions)."""
    return " ".join(line.text for line in dialog_lines(op, top))


def open_center_mark(op, settle: float = 2.0):
    """Activate the PMI application and open the Center Mark command."""
    activate_application(op, "PMI", settle=4.0)
    click_window(op, *CENTER_MARK_RIBBON)
    op.wait(settle)
    lines = dialog_lines(op)
    if not any("location" in _key(line.text) for line in lines):
        raise LookupError("Center Mark dialog did not open (no Location group)")
    return lines


def expand_group(op, label: str, settle: float = 0.8) -> None:
    """Expand / collapse a dialog group by clicking its OCR label."""
    for line in dialog_lines(op):
        if _key(label) in _key(line.text):
            op.click(int(line.center[0]), int(line.center[1]))
            op.wait(settle)
            return
    raise LookupError("group %r not found in the Center Mark dialog" % label)


def toggle_multiple_center_marks(op, settle: float = 0.5) -> None:
    """Click the ``Create Multiple Center Marks`` checkbox (toggles the state)."""
    click_window(op, *CENTER_MARK_MULTIPLE_CHECKBOX)
    op.wait(settle)


def _selected_count(op) -> int:
    match = re.search(r"Select Object\s*\((\d+)\)", dialog_text(op))
    return int(match.group(1)) if match else 0


def pick_center_mark_object(op, point: Sequence[int], expected: int | None = None, settle: float = 1.0) -> int:
    """Click a circular edge / arc in the graphics window and verify Select Object (N)."""
    before = _selected_count(op)
    op.click(int(point[0]), int(point[1]))
    op.wait(settle)
    after = _selected_count(op)
    want = expected if expected is not None else before + 1
    if after < want:
        raise LookupError(
            "Center Mark Select Object count did not reach %d after clicking %s (got %d)"
            % (want, tuple(point), after)
        )
    return after


def define_center_mark_position(op, point: Sequence[int], settle: float = 0.9) -> None:
    """Click the center position for the center mark (NX prompts for it after selection)."""
    op.click(int(point[0]), int(point[1]))
    op.wait(settle)


def confirm_center_mark(op, settle: float = 1.0) -> None:
    """Press ``< OK >`` and dismiss the dialog if NX keeps it open for another pick."""
    click_window(op, *CENTER_MARK_OK)
    op.wait(settle)
    win = _win(op)
    title = [line for line in op.ocr(full_screen=True)
             if line.center[1] < win.rect.y + 30 and "centermark" in _key(line.text)]
    if title:
        # NX 2606 applies the mark but keeps the command open until the next
        # viewport click (observed with the default settings).
        op.click(win.rect.x + 1650, win.rect.y + 300)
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
