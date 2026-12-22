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
    "dialog_lines",
    "dialog_text",
    "open_centerline",
    "select_centerline_faces",
    "confirm_centerline",
    "reset_centerline",
    "add_centerline",
]

# Window-relative positions measured on the 1832x1026 NX 2606 layout used by
# the rest of the library (the NX window itself sits at -8,-8 with 1848x994).
# Supplemental Geometry stacks Center Mark / Centerline / Bolt Circle Centerline
# as three small icons; Centerline is the middle one.
CENTERLINE_RIBBON = (811, 101)
# Dialog title-bar Reset (circular arrow) at the top right of the 322-px panel.
CENTERLINE_RESET = (263, 11)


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
