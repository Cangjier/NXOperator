"""Objects for the NX 2606 Motion application and its joint wizard.

The NX 2606 *Motion* application (``Designcenter Motion``, reached from the
Ctrl+Space command ``Motion``) creates a motion simulation (``.sim``) from the
active assembly.  When the assembly already carries assembly constraints and
the *Start Joint Wizard upon New Simulation* option is on, NX maps the master
constraints onto motion joints through the **Motion Joint Wizard** and asks
whether an ungrounded motion body should be fixed (Yes / No).

Wrap of the real UI sequence::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    op.open_motion()                                # switch to Motion
    dlg = op.open_motion_new_simulation()           # Home > New Simulation
    dlg.set_name("constrained_motion.sim")
    dlg.ok()
    env = MotionEnvironmentDialog.wait(op)          # Environment dialog
    env.set_solver_option("Designcenter Motion")    # Simcenter 3D Motion / Designcenter Motion
    env.set_component_based(True)                   # Component-based Simulation
    env.set_start_joint_wizard(True)                # Start Joint Wizard upon New Simulation
    env.ok()
    wiz = MotionJointWizardDialog.wait(op)          # Motion Joint Wizard
    wiz.rows()                                      # ["NX_AC_POST->NX_AC_BASE |MAPP001 (Planar)"]
    wiz.select_row(0)
    wiz.toggle_active_status()                      # row becomes "<inactive>"
    wiz.toggle_active_status()                      # toggles back
    wiz.ok()
    prompt = MotionGroundingPrompt.wait(op)         # grounding question
    prompt.motion_body()                            # "NX_AC_POST"
    prompt.yes()                                    # adds a fixed joint; prompt.no() leaves it ungrounded

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
Observed complete surface in NX 2606 (1832x1026):

* **Motion application** - title ``Designcenter Motion``; Home ribbon groups
  Solution (New Simulation, Solve, to Initial Conditions, Solution),
  Mechanism (Motion Body, Joint, Compound Joint, Driver, Marker, Profile,
  MDF Only Elements), Coupler, Connector, Contact, Load, Submechanism,
  Control, Vehicle.  An active simulation replaces the big ``New Simulation``
  button by the collapsed Solution group.
* **New Simulation** dialog - Templates (``Simcenter 3D Motion``, Type Motion
  Sim, Units Millimeters, Relationship Reference Existing, Owner none),
  Preview / Properties, New File Name (Name ``<part>_motion1.sim``, Folder,
  browse buttons), Part to Reference (Name ``<part>``), OK / Cancel.
* **Environment** dialog - Solver Option (``Simcenter 3D Motion`` /
  ``Designcenter Motion``), Component Options > ``Component-based Simulation``
  (checkbox, default off), Joint Wizard > ``Start Joint Wizard upon New
  Simulation`` (checkbox, default on), OK / Cancel.
* **Motion Joint Wizard** - list of ``Mating Conditions/Constraints mapped to
  Motion Joints`` rows (``COMP_A->COMP_B |MAPP001 (<JointType>)``),
  ``Toggle Active Status`` (selected row gets ``<inactive>`` appended),
  OK / Cancel.  The window opens partly off-screen at the right edge and is
  moved on-screen by :meth:`MotionJointWizardDialog.ensure_on_screen`.
* **Master to Simulation Mating Conditions/Constraints Conversion** prompt -
  ``Currently no motion body is grounded in the mechanism. Do you want to
  ground the Motion Body <name> by attaching a fixed joint to it?`` Yes / No.
* **Motion Navigator** - after conversion: ``Motion Bodies`` (every component),
  ``Joints`` (``J001`` ...; Yes adds the fixed joint, No leaves only the mapped
  joints), ``Custom Groups``.  The ``Motion Body`` dialog edits a body
  (Motion Body Objects ``Select Object (n)``, Primitive Geometry, Mass
  Properties Option, Mass and Inertia, Initial Translation / Rotation
  Velocity, Settings, ``Fix the Motion Body without Joint``, Name, OK / Cancel).
"""

from __future__ import annotations

import ctypes
import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MOTION_APP_TITLE",
    "MOTION_NEW_SIMULATION_TITLE",
    "MOTION_ENVIRONMENT_TITLE",
    "MOTION_JOINT_WIZARD_TITLE",
    "MOTION_GROUNDING_TITLE",
    "MOTION_BODY_TITLE",
    "MOTION_SOLVER_OPTIONS",
    "MOTION_TEMPLATE",
    "MOTION_CONSTRAINT_COLUMNS",
    "group_wizard_rows",
    "parse_grounding_body",
    "is_motion",
    "open_motion",
    "MotionNewSimulationDialog",
    "MotionEnvironmentDialog",
    "MotionJointWizardDialog",
    "MotionGroundingPrompt",
    "MotionBodyDialog",
]

MOTION_APP_TITLE = "Designcenter Motion"
MOTION_NEW_SIMULATION_TITLE = "New Simulation"
MOTION_ENVIRONMENT_TITLE = "Environment"
MOTION_JOINT_WIZARD_TITLE = "Motion Joint Wizard"
MOTION_GROUNDING_TITLE = "Master to Simulation Mating Conditions/Constraints Conversion"
MOTION_BODY_TITLE = "Motion Body"

#: Solver Option choices of the Environment dialog (NX 2606 order).
MOTION_SOLVER_OPTIONS = ("Simcenter 3D Motion", "Designcenter Motion")
#: Only template offered by New Simulation for a motion simulation.
MOTION_TEMPLATE = "Simcenter 3D Motion"
#: Column titles of the Motion Joint Wizard list.
MOTION_CONSTRAINT_COLUMNS = ("Mating Conditions/Constraints mapped to Motion Joints",)


# --------------------------------------------------------------------------- #
# pure helpers (unit-testable without NX)
# --------------------------------------------------------------------------- #
def _find_window(title: str, *, contains: bool = False) -> Window | None:
    for window in windows():
        if window.process != "ugraf.exe":
            continue
        name = window.title.strip()
        if (title in name) if contains else (name == title):
            return window
    return None


def _wait_window(title: str, *, contains: bool = False,
                 timeout: float = 30.0) -> Window | None:
    deadline = time.time() + max(0.0, timeout)
    while True:
        found = _find_window(title, contains=contains)
        if found is not None:
            return found
        if time.time() >= deadline:
            return None
        time.sleep(0.25)


def group_wizard_rows(lines: Sequence["OcrLine"]) -> list[tuple[int, str]]:
    """Group the OCR lines of the Motion Joint Wizard list into rows.

    Returns ``(y_center, text)`` pairs in screen coordinates.  A row is made of
    all list lines whose centres share the same y (within 10 px), joined in
    x order.  The header line (``Mating Conditions/Constraints mapped to
    Motion Joints``) and the buttons are not rows.
    """
    header_y = None
    for line in lines:
        if "Mating Conditions" in line.text:
            header_y = line.y
            break
    candidates = []
    for line in lines:
        text = line.text.strip()
        if not text:
            continue
        if "Mating Conditions" in text or text in (
                "Motion Joint Wizard", "Toggle Active Status", "OK", "Cancel",
                "?", "o"):
            continue
        if header_y is not None and line.y <= header_y + 4:
            continue
        candidates.append(line)
    candidates.sort(key=lambda item: (item.y, item.x))
    rows: list[list] = []
    for line in candidates:
        if rows and abs(rows[-1][0] - line.y) <= 10:
            rows[-1][1].append(line)
        else:
            rows.append([line.y, [line]])
    out: list[tuple[int, str]] = []
    for y, items in rows:
        items.sort(key=lambda item: item.x)
        text = " ".join(item.text.strip() for item in items)
        out.append((int(y), text))
    return out


def parse_grounding_body(text: str) -> str | None:
    """Extract the motion body name from the grounding prompt text."""
    match = re.search(r"ground\s+the\s+Motion\s+Body\s+([A-Za-z0-9_\-\.]+)",
                      text, re.IGNORECASE)
    return match.group(1) if match else None


def _label_key(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


# --------------------------------------------------------------------------- #
# Motion application switch
# --------------------------------------------------------------------------- #
def is_motion() -> bool:
    """True when the active NX window is the Motion application."""
    return _find_window(MOTION_APP_TITLE) is not None


def open_motion(op: "NXOperator", *, timeout: float = 40.0) -> bool:
    """Switch NX to the Motion application (Ctrl+Space command ``Motion``).

    Returns True when the window title became ``Designcenter Motion`` and the
    ribbon (Mechanism/Solution) rendered.  If already in Motion this is a
    no-op returning True.
    """
    if is_motion():
        return True
    op.focus()
    op.wait(0.3)
    results = op.search("Motion")
    target = next((item for item in results
                   if _label_key(item.name) == "motion"), None)
    if target is None:
        op.chord("esc")
        raise RuntimeError("Motion command not found in NX command search")
    op.click_search_result(target)
    deadline = time.time() + max(1.0, timeout)
    while time.time() < deadline:
        if is_motion():
            break
        time.sleep(0.3)
    if not is_motion():
        return False
    # the ribbon needs a few more seconds after the title switches
    while time.time() < deadline:
        lines = op.ocr(region=(0, 55, 900, 135))
        text = " ".join(_label_key(line.text) for line in lines)
        if "joint" in text or "mechanism" in text or "new" in text:
            break
        time.sleep(0.5)
    return True


# --------------------------------------------------------------------------- #
# New Simulation dialog
# --------------------------------------------------------------------------- #
class MotionNewSimulationDialog:
    """The NX 2606 **New Simulation** dialog (Templates / Name / Folder)."""

    TITLE = MOTION_NEW_SIMULATION_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None,
                 *, timeout: float = 30.0) -> None:
        self.op = op
        self.window = window if window is not None else _wait_window(
            self.TITLE, timeout=timeout)
        if self.window is None:
            raise LookupError("New Simulation dialog did not appear")

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 40.0
             ) -> "MotionNewSimulationDialog":
        """Return the dialog, opening Motion > Home > New Simulation if needed."""
        existing = _find_window(cls.TITLE)
        if existing is None:
            open_motion(op, timeout=timeout)
            op.focus()
            op.wait(0.6)
            # Home tab of the Motion ribbon
            tabs = op.ocr(region=(0, 30, 700, 30))
            home = next((line for line in tabs
                         if _label_key(line.text) == "home"), None)
            if home is not None:
                op.click(*home.center)
                op.wait(0.7)
            new = cls._find_new_button(op)
            if new is None:
                raise RuntimeError(
                    "New Simulation button not visible (an active simulation may "
                    "collapse the Solution group; start it from the Motion "
                    "Navigator assembly context menu instead)")
            op.click(*new.center)
            existing = _wait_window(cls.TITLE, timeout=max(5.0, timeout))
            if existing is None:
                raise LookupError("New Simulation dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    @staticmethod
    def _find_new_button(op: "NXOperator"):
        lines = op.ocr(region=(0, 55, 180, 140))
        for line in lines:
            key = _label_key(line.text)
            if key == "new" or key == "new simulation":
                return line
        return None

    def exists(self) -> bool:
        return _find_window(self.TITLE) is not None

    def refresh(self) -> None:
        found = _find_window(self.TITLE)
        if found is not None:
            self.window = found

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _ in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 4:
                return lines
            self.op.wait(0.3)
        return lines

    def find(self, needle: str, *, exact: bool = True, contains: bool = False,
             index: int = 0, lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = list(self.read_lines() if lines is None else lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("New Simulation label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def _set_field(self, line, value: str) -> None:
        self.op.click(*line.center)
        self.op.wait(0.2)
        self.op.chord("home")
        self.op.chord("shift+end")
        self.op.chord("delete")
        self.op.type_text(value)
        self.op.wait(0.3)

    def template(self) -> str | None:
        for line in self.read_lines():
            if _label_key(line.text) == _label_key(MOTION_TEMPLATE):
                return line.text.strip()
        return None

    def name(self) -> str | None:
        for _ in range(4):
            lines = self.read_lines()
            value = next((line for line in lines
                          if ".sim" in line.text.strip().lower()), None)
            if value is not None:
                return value.text.strip()
            self.op.wait(0.3)
        return None

    def set_name(self, name: str) -> None:
        lines = self.read_lines()
        value = next((line for line in lines
                      if ".sim" in line.text.strip().lower()), None)
        if value is None:
            raise LookupError("New Simulation Name field not found")
        self._set_field(value, name)

    def folder(self) -> str | None:
        for line in self.read_lines():
            text = line.text.strip()
            if text.startswith("C:\\") or text.startswith("\\\\") or text.startswith("/"):
                return text
        return None

    def set_folder(self, folder: str) -> None:
        current = self.folder()
        lines = self.read_lines()
        line = next((item for item in lines
                     if item.text.strip() == current), None) if current else None
        if line is None:
            raise LookupError("New Simulation Folder field not found")
        self._set_field(line, folder)

    def part_to_reference(self) -> str | None:
        lines = sorted(self.read_lines(), key=lambda item: (item.y, item.x))
        label = next((line for line in lines
                      if _label_key(line.text) == "part to reference"), None)
        if label is None:
            return None
        for line in lines:
            if (line.y > label.y + 8 and label.x + 10 < line.x <= label.x + 180
                    and line.x < label.x + 180):
                key = _label_key(line.text)
                if key and key != "name":
                    return line.text.strip()
        return None

    def ok(self) -> None:
        self.op.click(*self.find("OK").center)
        self.op.wait(0.5)

    def cancel(self) -> None:
        self.op.click(*self.find("Cancel").center)
        self.op.wait(0.5)

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


# --------------------------------------------------------------------------- #
# Environment dialog
# --------------------------------------------------------------------------- #
class MotionEnvironmentDialog:
    """The **Environment** dialog of a new motion simulation.

    Defaults observed in NX 2606: Solver Option ``Simcenter 3D Motion``,
    ``Component-based Simulation`` unchecked, ``Start Joint Wizard upon New
    Simulation`` checked.
    """

    TITLE = MOTION_ENVIRONMENT_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self._solver_option: str | None = None
        self._component_based: bool | None = None
        self._start_joint_wizard: bool | None = None

    @classmethod
    def wait(cls, op: "NXOperator", *, timeout: float = 300.0
             ) -> "MotionEnvironmentDialog":
        window = _wait_window(cls.TITLE, timeout=timeout)
        if window is None:
            raise LookupError("Environment dialog did not appear")
        window.focus()
        op.wait(0.4)
        return cls(op, window)

    open = wait

    def exists(self) -> bool:
        return _find_window(self.TITLE) is not None

    def refresh(self) -> None:
        found = _find_window(self.TITLE)
        if found is not None:
            self.window = found

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def find(self, needle: str, *, exact: bool = True, contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = list(self.read_lines() if lines is None else lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Environment label %r not found" % needle)
        return matches[0]

    # ---- solver option ---------------------------------------------------- #
    def solver_option(self) -> str | None:
        if self._solver_option is not None:
            return self._solver_option
        for line in self.read_lines():
            if _label_key(line.text) in [_label_key(item)
                                         for item in MOTION_SOLVER_OPTIONS]:
                self._solver_option = line.text.strip()
                return self._solver_option
        return None

    def set_solver_option(self, option: str) -> str:
        if option not in MOTION_SOLVER_OPTIONS:
            raise ValueError("unknown solver option: %r" % option)
        current = self.solver_option()
        if current == option:
            return option
        lines = self.read_lines()
        combo = next((line for line in lines
                      if _label_key(line.text) in
                      [_label_key(item) for item in MOTION_SOLVER_OPTIONS]), None)
        if combo is None:
            raise LookupError("Solver Option combo box not found")
        rect = self.window.rect
        self.op.click(rect.x + rect.width - 42, combo.center[1])
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        choices = [line for line in full
                   if _label_key(line.text) == _label_key(option)
                   and line.center[1] > combo.center[1] + 4
                   and rect.x <= line.center[0] <= rect.x + rect.width]
        choices.sort(key=lambda line: line.center[1])
        if not choices:
            raise LookupError("solver option %r not in the dropdown" % option)
        self.op.click(*choices[0].center)
        self.op.wait(0.6)
        self._solver_option = option
        return option

    # ---- check boxes ------------------------------------------------------ #
    def _checkbox(self, label: str) -> None:
        lines = self.read_lines()
        found = next((line for line in lines
                      if _label_key(label) in _label_key(line.text)), None)
        if found is None:
            raise LookupError("checkbox %r not found" % label)
        self.op.click(self.window.rect.x + 32, found.center[1])
        self.op.wait(0.5)

    def component_based(self) -> bool | None:
        return self._component_based

    def toggle_component_based(self) -> bool:
        self._checkbox("Component-based Simulation")
        self._component_based = not bool(self._component_based)
        return self._component_based

    def set_component_based(self, enabled: bool) -> bool:
        target = bool(enabled)
        if self._component_based is None:
            self._component_based = False
        if self._component_based != target:
            self._checkbox("Component-based Simulation")
            self._component_based = target
        return self._component_based

    def start_joint_wizard(self) -> bool | None:
        return self._start_joint_wizard

    def toggle_start_joint_wizard(self) -> bool:
        self._checkbox("Start Joint Wizard upon New Simulation")
        if self._start_joint_wizard is None:
            self._start_joint_wizard = True
        self._start_joint_wizard = not self._start_joint_wizard
        return self._start_joint_wizard

    def set_start_joint_wizard(self, enabled: bool) -> bool:
        target = bool(enabled)
        if self._start_joint_wizard is None:
            self._start_joint_wizard = True
        if self._start_joint_wizard != target:
            self._checkbox("Start Joint Wizard upon New Simulation")
            self._start_joint_wizard = target
        return self._start_joint_wizard

    # ---- footer ----------------------------------------------------------- #
    def ok(self) -> None:
        self.op.click(*self.find("OK").center)
        self.op.wait(0.5)

    def cancel(self) -> None:
        self.op.click(*self.find("Cancel").center)
        self.op.wait(0.5)

    def capture(self, path: str) -> None:
        self.op.screenshot_full(path)


# --------------------------------------------------------------------------- #
# Motion Joint Wizard
# --------------------------------------------------------------------------- #
class MotionJointWizardDialog:
    """The **Motion Joint Wizard** that maps constraints to motion joints."""

    TITLE = MOTION_JOINT_WIZARD_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self._selected: int | None = None

    @classmethod
    def wait(cls, op: "NXOperator", *, timeout: float = 300.0
             ) -> "MotionJointWizardDialog":
        window = _wait_window(cls.TITLE, timeout=timeout)
        if window is None:
            raise LookupError("Motion Joint Wizard did not appear")
        dialog = cls(op, window)
        dialog.ensure_on_screen()
        dialog.focus()
        return dialog

    open = wait

    def ensure_on_screen(self) -> None:
        """Move the 805 px wide wizard so its buttons are inside the screen."""
        rect = self.window.rect
        try:
            import ctypes

            user32 = ctypes.windll.user32
            screen_w = user32.GetSystemMetrics(0)
        except Exception:  # pragma: no cover - non Windows
            screen_w = rect.x + rect.width
        if rect.x + rect.width > screen_w or rect.x < 0:
            ctypes.windll.user32.SetWindowPos(
                self.window.handle, 0, 500, 120, rect.width, rect.height, 0x0004)
            self.op.wait(0.8)
            self.refresh()

    def exists(self) -> bool:
        return _find_window(self.TITLE) is not None

    def refresh(self) -> None:
        found = _find_window(self.TITLE)
        if found is not None:
            self.window = found

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.3)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _ in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def _rows(self) -> list[tuple[int, str]]:
        return group_wizard_rows(self.read_lines())

    def rows(self) -> list[str]:
        """Constraint rows, e.g. ``NX_AC_POST->NX_AC_BASE |MAPP001 (Planar)``."""
        return [text for _y, text in self._rows()]

    def select_row(self, index: int = 0) -> str:
        rows = self._rows()
        if not rows:
            raise LookupError("Motion Joint Wizard list is empty")
        y, text = rows[index]
        self.op.click(self.window.rect.x + 60, y)
        self.op.wait(0.4)
        self._selected = index
        return text

    def row_state(self, index: int = 0) -> str:
        rows = self.rows()
        if "<inactive>" in rows[index].lower():
            return "inactive"
        return "active"

    def toggle_active_status(self, index: int | None = None) -> None:
        """Press Toggle Active Status for the selected row.

        NX deselects the row after a toggle, so pass ``index`` to select the
        row again before pressing the button.
        """
        if index is not None:
            self.select_row(index)
        button = next((line for line in self.read_lines()
                       if "toggle active status" in _label_key(line.text)), None)
        if button is None:
            raise LookupError("Toggle Active Status button not found")
        self.op.click(*button.center)
        self.op.wait(0.6)

    def set_row_active(self, index: int, active: bool) -> str:
        """Make row ``index`` active / inactive and return the new state."""
        self.select_row(index)
        want = "active" if active else "inactive"
        if self.row_state(index) != want:
            self.toggle_active_status()
        return self.row_state(index)

    def ok(self) -> None:
        button = next((line for line in self.read_lines()
                       if _label_key(line.text) == "ok"), None)
        if button is None:
            raise LookupError("Motion Joint Wizard OK button not found")
        self.op.click(*button.center)
        self.op.wait(0.5)

    def cancel(self) -> None:
        button = next((line for line in self.read_lines()
                       if _label_key(line.text) == "cancel"), None)
        if button is None:
            raise LookupError("Motion Joint Wizard Cancel button not found")
        self.op.click(*button.center)
        self.op.wait(0.5)

    def capture(self, path: str) -> None:
        self.op.screenshot_full(path)


# --------------------------------------------------------------------------- #
# Grounding prompt
# --------------------------------------------------------------------------- #
class MotionGroundingPrompt:
    """The grounding question shown during the master->simulation conversion."""

    TITLE = MOTION_GROUNDING_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    @classmethod
    def wait(cls, op: "NXOperator", *, timeout: float = 300.0
             ) -> "MotionGroundingPrompt":
        window = _wait_window(cls.TITLE, contains=True, timeout=timeout)
        if window is None:
            raise LookupError("grounding prompt did not appear")
        window.focus()
        op.wait(0.4)
        return cls(op, window)

    open = wait

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def motion_body(self) -> str | None:
        return parse_grounding_body(self.text())

    def _press(self, label: str) -> None:
        button = next((line for line in self.read_lines()
                       if _label_key(line.text) == label), None)
        if button is None:
            raise LookupError("grounding prompt button %r not found" % label)
        self.op.click(*button.center)
        self.op.wait(0.6)

    def yes(self) -> None:
        self._press("yes")

    def no(self) -> None:
        self._press("no")

    def capture(self, path: str) -> None:
        self.op.screenshot_full(path)


# --------------------------------------------------------------------------- #
# Motion Body dialog
# --------------------------------------------------------------------------- #
class MotionBodyDialog:
    """The floating **Motion Body** dialog (edit / create a motion body).

    Observed defaults: Mass Properties Option ``Automatic`` and
    ``Fix the Motion Body without Joint`` unchecked.
    """

    TITLE = MOTION_BODY_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self._fix_without_joint: bool | None = False

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 10.0
             ) -> "MotionBodyDialog":
        window = _wait_window(cls.TITLE, timeout=timeout)
        if window is None:
            raise LookupError("Motion Body dialog is not open")
        window.focus()
        op.wait(0.3)
        return cls(op, window)

    def exists(self) -> bool:
        return _find_window(self.TITLE) is not None

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def _value_after(self, label: str) -> str | None:
        lines = sorted(self.read_lines(), key=lambda item: (item.y, item.x))
        head = next((line for line in lines
                     if _label_key(line.text) == _label_key(label)), None)
        if head is None:
            return None
        for line in lines:
            if line.y > head.y + 8 and line.x > head.x - 10:
                key = _label_key(line.text)
                if key and key not in ("ok", "cancel"):
                    return line.text.strip()
        return None

    def selection_count(self) -> int:
        for line in self.read_lines():
            match = re.search(r"Select Object\s*\((\d+)\)", line.text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        return 0

    def mass_properties_option(self) -> str | None:
        return self._value_after("Mass Properties Option")

    def name(self) -> str | None:
        return self._value_after("Name")

    def fix_without_joint(self) -> bool | None:
        return self._fix_without_joint

    def set_fix_without_joint(self, enabled: bool) -> bool:
        target = bool(enabled)
        if self._fix_without_joint is None:
            self._fix_without_joint = False
        if self._fix_without_joint != target:
            label = next((line for line in self.read_lines()
                          if "fix the motion body" in _label_key(line.text)), None)
            if label is None:
                raise LookupError("Fix the Motion Body checkbox not found")
            self.op.click(self.window.rect.x + 32, label.center[1])
            self.op.wait(0.4)
            self._fix_without_joint = target
        return self._fix_without_joint

    def _press(self, label: str) -> None:
        button = next((line for line in self.read_lines()
                       if _label_key(line.text) == _label_key(label)), None)
        if button is None:
            raise LookupError("Motion Body button %r not found" % label)
        self.op.click(*button.center)
        self.op.wait(0.5)

    def ok(self) -> None:
        self._press("OK")

    def cancel(self) -> None:
        self._press("Cancel")

    def capture(self, path: str) -> None:
        self.op.screenshot_full(path)
