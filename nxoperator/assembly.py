"""Reusable NX 2606 Assemblies-application UI helpers.

The sequences below were validated on Designcenter / NX 2606 (1832x1026
desktop) while collecting the ai-cad Assembly parity evidence:

* the title-bar application dropdown carries **checkboxes** for the add-on
  applications (Assemblies, PMI, Advanced Assemblies).  Clicking the label's
  checkbox toggles the application; only then do the Assemblies ribbon commands
  and the Assembly Navigator become available;
* the left resource-bar icons are identified by their tooltips — on the tested
  layout ``Assembly Navigator`` is at window-relative (32, 228);
* **Add Component** is a docked panel titled ``Add Component``: expand
  ``Loaded Parts``, double-click a loaded part, set ``Assembly Location`` to
  ``WCS`` and press ``OK``;
* the first component raises the modal ``Create Fix Constraint`` prompt.

Everything is still pure UI automation: OCR finds labels, real mouse/keyboard
events are sent, and nothing imports an NX SDK.
"""

from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

__all__ = [
    "set_application",
    "open_navigator",
    "open_add_component",
    "load_loaded_part",
    "set_assembly_location",
    "confirm_add_component",
    "answer_fix_constraint",
    "add_component_from_loaded",
]


def _key(text: str) -> str:
    """Whitespace/case-insensitive comparison key (OCR splits words apart)."""
    return re.sub(r"\s+", "", text).lower()


# Resource-bar icon offsets validated by hovering and reading the tooltip on
# the 1832x1026 layout.  Offsets are relative to the operator's target window.
_NAVIGATOR_RAIL = {
    "Assembly Navigator": (32, 228),
    "Part Navigator": (32, 353),
    "MBD Navigator": (32, 478),
}


def _window_click(op, x: int, y: int, window=None) -> None:
    win = window if window is not None else op.target
    op.click(int(win.rect.x + x), int(win.rect.y + y))


def _lines_in(op, box, **kwargs):
    return [line for line in op.ocr(region=box, **kwargs)]


def set_application(op, label: str, *, settle: float = 3.0) -> None:
    """Toggle an add-on application from the title-bar application dropdown.

    ``label`` is matched exactly (``Assemblies`` must not pick
    ``Advanced Assemblies``).  The checkbox sits about 40 px left of the label,
    so the click is aimed there; the dropdown is then dismissed with a click in
    the viewport (NX keeps it open after toggling).
    """
    win = op.target
    _window_click(op, 1136, 22, win)  # title-bar application dropdown
    op.wait(1.0)
    lines = [
        line
        for line in op.ocr(full_screen=True)
        if win.rect.x + 950 < line.center[0] < win.rect.x + 1320
        and line.center[1] < win.rect.y + 320
        and _key(label) == _key(line.text)
    ]
    if not lines:
        raise LookupError("application %r not found in the application dropdown" % label)
    line = lines[0]
    op.click(int(line.center[0] - 40), int(line.center[1]))
    op.wait(0.5)
    op.click(int(win.rect.x + 1200), int(win.rect.y + 600))  # dismiss the dropdown
    op.wait(settle)


def open_navigator(op, name: str = "Assembly Navigator") -> None:
    """Open a navigator by clicking its resource-bar icon (validated offsets)."""
    if name not in _NAVIGATOR_RAIL:
        raise ValueError("no calibrated resource-bar offset for %r" % name)
    dx, dy = _NAVIGATOR_RAIL[name]
    _window_click(op, dx, dy, op.target)
    op.wait(1.5)


def _dialog(op):
    """Return the docked ``Add Component`` panel window."""
    try:
        return op.find_window("Add Component", exact=True, timeout=2.0)
    except LookupError:
        return None


def open_add_component(op, *, settle: float = 2.0):
    """Make sure the Assemblies application is on and open Add Component.

    Returns the panel window.  If the panel is already open it is reused.
    The ribbon tab at window-relative (353, 50) is the Assemblies tab on the
    tested 1832-wide layout; the large Add Component button is found by OCR.
    """
    dialog = _dialog(op)
    if dialog is not None:
        return dialog
    win = op.target
    _window_click(op, 353, 50, win)  # Assemblies ribbon tab
    op.wait(1.2)
    dialog = _dialog(op)
    if dialog is not None:
        return dialog
    lines = [
        line
        for line in op.ocr(full_screen=True)
        if line.center[1] < win.rect.y + 170
        and _key(line.text) in ("addcomponent", "addingcomponent")
    ]
    if lines:
        op.click(*lines[0].center)
        op.wait(settle)
        dialog = _dialog(op)
        if dialog is not None:
            return dialog
    op.invoke_search_command("Add Component")
    op.wait(settle)
    dialog = _dialog(op)
    if dialog is None:
        raise LookupError("Add Component panel did not open")
    return dialog


def load_loaded_part(op, filename: str, *, dialog=None, settle: float = 2.0):
    """Expand Loaded Parts and double-click ``filename`` in its list.

    The list row is located by the file stem because Windows OCR frequently
    reads ``base.prt`` as ``base.pn``/``base.prn``.
    """
    dialog = dialog if dialog is not None else _dialog(op)
    if dialog is None:
        raise LookupError("Add Component panel is not open")
    scope = (dialog.rect.x, dialog.rect.y, dialog.rect.width, dialog.rect.height)
    labels = [line for line in op.ocr(full_screen=True) if _key("File Name") in _key(line.text)]
    if not labels:
        _window_click(op, 56, 102, dialog)  # Loaded Parts fold header
        op.wait(1.0)
    stem = filename.rsplit(".", 1)[0]
    rows = [
        line
        for line in op.ocr(full_screen=True)
        if _key(stem) in _key(line.text)
        and scope[0] <= line.center[0] <= scope[0] + scope[2]
        and 150 <= line.center[1] <= 420
    ]
    if not rows:
        raise LookupError("loaded part %r not found in the Loaded Parts list" % filename)
    row = rows[0]
    op.double_click(int(row.center[0]), int(row.center[1]))
    op.wait(settle)


def set_assembly_location(op, choice: str, *, dialog=None, settle: float = 1.0) -> None:
    """Pick ``choice`` (Snap / Absolute… / WCS) in the Assembly Location list."""
    dialog = dialog if dialog is not None else _dialog(op)
    if dialog is None:
        raise LookupError("Add Component panel is not open")
    lines = op.ocr(full_screen=True)
    label = next((line for line in lines if _key("AssemblyLocation") in _key(line.text)), None)
    if label is None:
        raise LookupError("Assembly Location label not found")
    # The current value field is on the same row, to the right of the label.
    value = next(
        (
            line
            for line in lines
            if abs(line.center[1] - label.center[1]) <= 8
            and line.center[0] > label.center[0] + 100
            and _key(line.text) != _key("AssemblyLocation")
        ),
        None,
    )
    if value is None:
        raise LookupError("Assembly Location value field not found")
    op.click(*value.center)
    op.wait(0.8)
    options = [
        line
        for line in op.ocr(full_screen=True)
        if _key(choice) == _key(line.text)
        and dialog.rect.x <= line.center[0] <= dialog.rect.x + 520
        and line.center[1] > label.center[1] + 5
    ]
    if not options:
        raise LookupError("Assembly Location option %r not found" % choice)
    op.click(*options[0].center)
    op.wait(settle)


def confirm_add_component(op, *, dialog=None, settle: float = 1.2) -> None:
    """Press the Add Component panel's OK button (located by OCR)."""
    dialog = dialog if dialog is not None else _dialog(op)
    if dialog is None:
        raise LookupError("Add Component panel is not open")
    lines = [
        line
        for line in op.ocr(full_screen=True)
        if _key(line.text) == "ok"
        and dialog.rect.x <= line.center[0] <= dialog.rect.x + dialog.rect.width
        and line.center[1] > dialog.rect.y + dialog.rect.height * 0.55
    ]
    if not lines:
        raise LookupError("Add Component OK button not found")
    op.click(*lines[0].center)
    op.wait(settle)


def answer_fix_constraint(op, yes: bool = True, *, timeout: float = 3.0) -> bool:
    """Answer the modal ``Create Fix Constraint`` prompt; return False if absent.

    ``Yes`` is the focused teal button on the left.  Its caption is often not
    recognised by OCR on that background, so its position is derived from the
    ``No`` caption (or from the validated dialog geometry).
    """
    deadline = time.time() + timeout
    win = None
    while time.time() < deadline:
        try:
            win = op.find_window("Create Fix Constraint", exact=True, timeout=0.3)
            break
        except LookupError:
            op.wait(0.2)
    if win is None:
        return False
    no = next(
        (line for line in op.ocr(full_screen=True)
         if _key(line.text) == "no"
         and win.rect.x <= line.center[0] <= win.rect.x + win.rect.width
         and win.rect.y <= line.center[1] <= win.rect.y + win.rect.height),
        None,
    )
    y = int(no.center[1]) if no is not None else int(win.rect.y + 112)
    x = int(win.rect.x + (43 if yes else 335))
    op.click(x, y)
    op.wait(2.5)
    return True


def add_component_from_loaded(op, filename: str, *, location: str = "WCS",
                              fix: bool = True) -> None:
    """Full Add Component flow for a part already open in the session."""
    dialog = open_add_component(op)
    load_loaded_part(op, filename, dialog=dialog)
    set_assembly_location(op, location, dialog=dialog)
    confirm_add_component(op, dialog=dialog)
    if not answer_fix_constraint(op, yes=fix):
        op.wait(1.0)
