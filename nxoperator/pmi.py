"""Reusable PMI (Product and Manufacturing Information) UI helpers for NX.

The helpers below wrap the click / OCR sequences that were validated against
Designcenter / NX 2606 (1832x1026 desktop, PMI application, ``bearing_cap_ui.prt``)
while building the ordinate-dimension (coordinate dimension) parity evidence for
ai-cad.  They live outside :class:`nxoperator.NXOperator` so the core operator
stays small; callers pass the operator instance in.

Everything here is still pure UI automation: OCR locates labels, real mouse and
keyboard events are sent, and nothing imports an NX SDK.
"""

from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

__all__ = [
    "click_window",
    "activate_application",
    "open_pmi_command",
    "switch_document_tab",
    "change_dialog_type",
    "status_text",
    "probe_arc_center",
    "pick_arc_center",
    "exit_nx_without_saving",
]


def _key(text: str) -> str:
    """Whitespace/case-insensitive comparison key (OCR splits words apart)."""
    return re.sub(r"\s+", "", text).lower()


def click_window(op, x: int, y: int, window=None) -> None:
    """Click at window-relative pixels of ``window`` (default: the operator target)."""
    win = window if window is not None else op.target
    op.click(int(win.rect.x + x), int(win.rect.y + y))


def activate_application(op, label: str = "PMI", settle: float = 4.0) -> None:
    """Activate an application from the title-bar application dropdown.

    NX 2606 exposes the application switcher through the small chevron at the
    right of the window title (``Designcenter Modeling``); the dropdown lists
    Modeling, Sheet Metal, Drafting, Assemblies, PMI and Explore All
    Applications.  The chevron is located with OCR from the title line (a fixed
    fallback is used when OCR misses it); the label text itself is clicked
    because that is what toggles the application in NX 2606.
    """
    win = op.target
    titles = [l for l in op.ocr(full_screen=True)
              if l.center[1] < win.rect.y + 30 and _key("designcenter") in _key(l.text)]
    if titles:
        arrow = (int(titles[0].center[0] + 90), int(titles[0].center[1]))
    else:
        arrow = (win.rect.x + 1158, win.rect.y + 21)
    op.click(arrow[0], arrow[1])
    op.wait(1.2)
    lines = [l for l in op.ocr(full_screen=True)
             if win.rect.x + 900 < l.center[0] < win.rect.x + 1400 and l.center[1] < win.rect.y + 320
             and _key(label) in _key(l.text) and "explore" not in _key(l.text)]
    if not lines:
        raise LookupError("application %r not found in the application dropdown" % label)
    line = lines[0]
    op.click(int(line.center[0]), int(line.center[1]))
    op.wait(settle)


def open_pmi_command(op, name: str, document_tab: str | None = None, settle: float = 2.2) -> None:
    """Run a PMI command through the real Ctrl+Space command search.

    The search tab replaces the part view; when ``document_tab`` is given the
    helper clicks the document tab (matched by OCR text) to bring the model back
    while the command dialog stays open.
    """
    op.chord("ctrl+space")
    op.wait(0.6)
    op.chord("home")
    op.chord("shift+end")
    op.chord("delete")
    op.wait(0.2)
    op.type_text(name)
    op.wait(1.2)
    op.chord("enter")
    op.wait(settle)
    if document_tab:
        switch_document_tab(op, document_tab)


def switch_document_tab(op, title: str) -> None:
    """Click the document tab whose OCR text contains ``title``."""
    lines = [l for l in op.ocr(full_screen=True) if l.center[1] < op.target.rect.y + 240 and title in l.text]
    if not lines:
        raise LookupError("document tab %r not found" % title)
    op.click(lines[0].center[0], lines[0].center[1])
    op.wait(1.5)


def change_dialog_type(op, dialog, choice: str, dropdown_local: tuple[int, int] = (160, 50)) -> None:
    """Pick ``choice`` from the Type list at the top of an open NX dialog window."""
    click_window(op, dropdown_local[0], dropdown_local[1], dialog)
    op.wait(1.0)
    lines = [l for l in op.ocr(full_screen=True) if _key(choice) in _key(l.text)]
    if not lines:
        raise LookupError("type choice %r not found" % choice)
    op.click(*lines[0].center)
    op.wait(1.2)


def status_text(op) -> str:
    """Return the NX status / prompt line drawn at the bottom of the window."""
    win = op.target
    lines = [l.text for l in op.ocr(full_screen=True)
             if win.rect.y + 955 < l.center[1] < win.rect.y + 990
             and win.rect.x + 200 < l.center[0] < win.rect.x + 1400]
    return " ".join(lines)


def probe_arc_center(op, candidates: Iterable[Sequence[int]]) -> tuple[int, int]:
    """Move the pointer over candidate pixels until NX reports an Arc Center snap.

    Returns the first candidate for which the status line contains ``Arc
    Center``; raises when no candidate hits a circular edge.
    """
    for point in candidates:
        x, y = int(point[0]), int(point[1])
        op.move(x, y)
        op.wait(0.5)
        if "arccenter" in _key(status_text(op)):
            return (x, y)
    raise LookupError("no Arc Center snap at the candidate points")


def pick_arc_center(op, candidates: Iterable[Sequence[int]]) -> tuple[int, int]:
    """Hover to the Arc Center snap and click it (used for origin / object picks)."""
    point = probe_arc_center(op, candidates)
    op.move(*point)
    op.wait(0.4)
    op.click(*point)
    op.wait(1.0)
    return point


def exit_nx_without_saving(op, timeout: float = 8.0) -> None:
    """Alt+F4, answer the unsaved-changes prompt with No and wait for NX to exit.

    Matches ``No - Exit`` / ``No - Close`` regardless of OCR spacing and clicks
    it, leaving the part file on disk untouched.
    """
    op.chord("alt+f4")
    deadline = time.time() + timeout
    clicked = False
    while time.time() < deadline:
        op.wait(0.3)
        lines = [l for l in op.ocr(full_screen=True) if _key(l.text).startswith(("no-exit", "no-close"))]
        if lines:
            op.click(*lines[0].center)
            clicked = True
            break
    if not clicked:
        raise LookupError("unsaved-changes prompt with 'No - Exit' did not appear")
    op.wait(3.0)
