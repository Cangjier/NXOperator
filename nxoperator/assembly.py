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
from dataclasses import dataclass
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
    "NEW_PARENT_ASSEMBLY",
    "NewParentAssemblyResult",
    "NewParentAssembly",
]

#: Ribbon label of the NX 2606 Assemblies > Base command.
NEW_PARENT_ASSEMBLY = "New Parent Assembly"


def _key(text: str) -> str:
    """Whitespace/case-insensitive comparison key (OCR splits words apart)."""
    return re.sub(r"\s+", "", text).lower()


def _same_part(left: str, right: str) -> bool:
    """Compare two OCR readings of a part tab, tolerating a dropped prefix.

    Windows OCR sometimes crops the leading characters of a tab label (for
    example ``anual.prt`` for ``nx_new_parent_manual.prt``).  Comparing only
    letters and digits, one reading being a substring of the other means they
    are the same open part.
    """
    a = re.sub(r"[^a-z0-9]", "", left.lower())
    b = re.sub(r"[^a-z0-9]", "", right.lower())
    if not a or not b:
        return False
    return a == b or a in b or b in a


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
    # The checkbox is drawn just left of the label text; on the tested NX 2606
    # layout the OCR line starts at the checkbox edge, so click a few pixels
    # into the box instead of centre-40 (which lands beside the checkbox).
    op.click(int(line.x - 4), int(line.y + line.height // 2))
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


@dataclass(frozen=True)
class NewParentAssemblyResult:
    """What the NX 2606 **New Parent Assembly** command changed on screen.

    ``previous`` and ``tabs`` are the part tabs (the ``*.prt`` labels below the
    ribbon) before and after the command.  ``created`` is the new tab that
    appeared (``assembly1.prt`` on a clean session, then ``assembly2.prt`` and
    so on).  ``status`` is the status-bar sentence NX shows for the command.
    """

    previous: tuple[str, ...]
    tabs: tuple[str, ...]
    created: str | None
    status: str

    def to_dict(self) -> dict:
        return {
            "previous": list(self.previous),
            "tabs": list(self.tabs),
            "created": self.created,
            "status": self.status,
        }


class NewParentAssembly:
    """The NX 2606 **Assemblies > Base > New Parent Assembly** command as an object.

    Unlike most commands this one has **no dialog**: a single click creates a
    new parent assembly part (``assembly1.prt``), adds the displayed part as
    its component and makes the parent the displayed part.  NX reports
    ``Displayed part successfully added on original layer`` in the status bar.
    Invoking it again wraps the new parent in ``assembly2.prt``, and so on.

    The object reads the part tabs and the status bar through OCR and drives
    the real ribbon entry::

        op = NXOperator("Designcenter")
        cmd = op.open_new_parent_assembly()
        print(cmd.created)              # assembly1.prt
        print(cmd.result.status)        # Displayed part successfully added ...

    ``NewParentAssembly(op)`` only wraps the command; ``run()`` performs it and
    returns the :class:`NewParentAssemblyResult`.  The class also guarantees
    the Assemblies add-on application and its ribbon tab are enabled first
    (the title-bar application dropdown carries Assemblies as a checkbox).
    """

    #: The ribbon tab that hosts the command.
    APPLICATION = "Assemblies"
    #: The ribbon group.
    GROUP = "Base"

    def __init__(self, op, *, label: str = NEW_PARENT_ASSEMBLY,
                 settle: float = 1.5, timeout: float = 25.0):
        self.op = op
        self.label = label
        self.settle = float(settle)
        self.timeout = float(timeout)
        self.previous: tuple[str, ...] = ()
        self.created: str | None = None
        self.status_text: str = ""
        self.result: NewParentAssemblyResult | None = None

    # -- perception -----------------------------------------------------
    def tabs(self) -> tuple[str, ...]:
        """Return the open part-file tabs under the ribbon, left to right."""
        win = self.op.target
        lines = [
            line for line in self.op.ocr(full_screen=True)
            if win.rect.y + 168 <= line.center[1] <= win.rect.y + 210
        ]
        names: list[str] = []
        for line in lines:
            text = re.sub(r"\s+", " ", line.text.replace("\u00d7", " ")).strip()
            if not text.lower().endswith(".prt"):
                continue
            if not any(_same_part(text, known) for known in names):
                names.append(text)
        return tuple(names)

    def status(self) -> str:
        """Return the status-bar sentence after the command (OCR)."""
        win = self.op.target
        lines = [
            line for line in self.op.ocr(full_screen=True)
            if win.rect.y + win.rect.height - 55 <= line.center[1] <= win.rect.y + win.rect.height - 12
            and line.center[0] < win.rect.x + win.rect.width - 300
        ]
        return " ".join(line.text.strip() for line in lines if line.text.strip())

    def _top_lines(self):
        win = self.op.target
        return [
            line for line in self.op.ocr(full_screen=True)
            if line.center[1] < win.rect.y + 180
        ]

    def _ribbon_tab(self, lines=None):
        win = self.op.target
        lines = lines if lines is not None else self._top_lines()
        return next(
            (
                line for line in lines
                if _key(line.text) == _key(self.APPLICATION)
                and win.rect.y + 25 <= line.center[1] <= win.rect.y + 70
                and line.center[0] < win.rect.x + 700
            ),
            None,
        )

    def _command_line(self, lines=None):
        win = self.op.target
        lines = lines if lines is not None else self._top_lines()
        return next(
            (
                line for line in lines
                if _key(line.text) == _key(self.label)
                and win.rect.y + 55 <= line.center[1] <= win.rect.y + 155
            ),
            None,
        )

    # -- entry points ---------------------------------------------------
    def _enable_application(self, *, settle: float | None = None) -> None:
        """Tick Assemblies in the title-bar application dropdown."""
        win = self.op.target
        self.op.click(int(win.rect.x + 1144), int(win.rect.y + 30))
        self.op.wait(1.2)
        lines = self.op.ocr(full_screen=True)
        item = next(
            (
                line for line in lines
                if _key(line.text) == _key(self.APPLICATION)
                and win.rect.x + 900 <= line.center[0] <= win.rect.x + 1330
                and win.rect.y <= line.center[1] <= win.rect.y + 360
            ),
            None,
        )
        if item is None:
            raise LookupError(
                "the %r add-on application was not found in the application dropdown"
                % self.APPLICATION
            )
        # The Assemblies entry carries a check box about 40 px left of its label.
        self.op.click(int(item.center[0] - 40), int(item.center[1]))
        self.op.wait(1.2)
        # NX keeps the dropdown open after toggling; clicking the viewport
        # dismisses it without undoing the application switch.
        self.op.click(int(win.rect.x + 900), int(win.rect.y + 700))
        self.op.wait(2.0 if settle is None else settle)

    def _ensure_ribbon(self) -> None:
        win = self.op.target
        lines = self._top_lines()
        if self._ribbon_tab(lines) is None:
            self._enable_application()
            lines = self._top_lines()
        tab = self._ribbon_tab(lines)
        if tab is None:
            raise LookupError("the %r ribbon tab did not appear" % self.APPLICATION)
        self.op.click(int(tab.center[0]), int(tab.center[1]))
        self.op.wait(1.5)
        if self._command_line() is None:
            lines = self._top_lines()
            # The command is only visible while the Assemblies tab is active.
            tab = self._ribbon_tab(lines)
            if tab is not None:
                self.op.click(int(tab.center[0]), int(tab.center[1]))
                self.op.wait(1.2)

    # -- action ---------------------------------------------------------
    def run(self, *, settle: float | None = None) -> NewParentAssemblyResult:
        """Click New Parent Assembly and wait for the new parent part tab."""
        settle = self.settle if settle is None else settle
        self.created = None
        self.status_text = ""
        self.previous = self._snapshot_tabs()
        self._ensure_ribbon()
        command = self._command_line()
        if command is None:
            self.op.invoke_search_command(self.label)
            self.op.wait(1.0)
            command = self._command_line()
        if command is None:
            raise LookupError(
                "the %r command is not on the Assemblies ribbon or in the command search"
                % self.label
            )
        self.op.click(int(command.center[0]), int(command.center[1]))
        self.op.wait(settle)
        deadline = time.time() + self.timeout
        tabs = self.tabs()
        created = self._new_tab(tabs)
        while created is None and time.time() < deadline:
            self.op.wait(0.4)
            tabs = self.tabs()
            created = self._new_tab(tabs)
        self.created = created
        self.status_text = self.status()
        self.result = NewParentAssemblyResult(
            previous=tuple(self.previous),
            tabs=tuple(tabs),
            created=created,
            status=self.status_text,
        )
        return self.result

    def _new_tab(self, tabs):
        return next(
            (
                name for name in reversed(tabs)
                if not any(_same_part(name, known) for known in self.previous)
            ),
            None,
        )

    def _snapshot_tabs(self) -> tuple[str, ...]:
        """Read the tab strip, retrying once when Windows OCR blinks."""
        tabs = self.tabs()
        if tabs:
            return tabs
        if "Modeling" not in str(getattr(self.op.target, "title", "")):
            return tabs
        for _ in range(3):
            self.op.wait(0.5)
            tabs = self.tabs()
            if tabs:
                return tabs
        raise LookupError("no open part tab could be read in the Modeling window")

    def invoke(self, *, settle: float | None = None) -> NewParentAssemblyResult:
        """Alias of :meth:`run`."""
        return self.run(settle=settle)

    @classmethod
    def open(cls, op, *, settle: float = 1.5, timeout: float = 25.0) -> "NewParentAssembly":
        """Invoke the command and return the finished command object."""
        command = cls(op, settle=settle, timeout=timeout)
        command.run()
        return command
