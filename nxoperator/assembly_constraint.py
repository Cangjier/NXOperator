"""Objects for the NX 2606 **Assemblies > Position > Distance** dialog.

The Distance command opens a 322 px docked dialog titled ``Distance`` with:

* **Geometry to Constrain** - ``Select Motion Object (n)``,
  ``Select Stationary Object (n)`` (both required) and the
  ``Prefer Center/Axis Over Object`` check box (checked by default);
* ``Reverse Direction`` (single-direction references) or
  ``Cycle Solution`` (two parallel planar references);
* **Value** - ``Distance`` (computed/editable), optional ``Upper Limit`` and
  ``Lower Limit`` check boxes with their numeric fields;
* **Footer** - ``OK`` / ``Apply`` / ``Cancel`` and the title-bar gear menu.

All automation is real pointer / keyboard input located through OCR; no NX
SDK is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dialog = op.open_assembly_distance()
    dialog.motion.select_at(935, 300)
    dialog.stationary.select_at(1300, 640)
    dialog.set_distance(25)
    dialog.footer.apply()
    dialog.footer.ok()

The dialog was validated against Designcenter / NX 2606 on a 1832x1026
desktop with a three-block assembly (``nx_ac_manual.prt``).
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from .trim import (
    TrimCheck,
    TrimDialog,
    TrimDialogOptions,
    TrimFooter,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator

__all__ = [
    "ASSEMBLY_DISTANCE_TITLE",
    "ASSEMBLY_DISTANCE_GEAR_ITEMS",
    "AssemblyDistanceDialog",
    "AssemblyDistanceFooter",
    "open_assembly_distance",
]

ASSEMBLY_DISTANCE_TITLE = "Distance"

#: Title-bar gear menu entries (NX 2606, validated).
ASSEMBLY_DISTANCE_GEAR_ITEMS = (
    "Save Favorite",
    "Save Favorite As",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _distance_window() -> Window | None:
    for window in windows():
        if window.process == "ugraf.exe" and window.title.strip() == ASSEMBLY_DISTANCE_TITLE:
            return window
    return None


class AssemblyDistanceFooter(TrimFooter):
    """Footer: OK / Apply / Cancel.

    NX 2606 renders the OK button with a split-button marker (OCR reads
    ``OK >`` sometimes), so the exact-match finder of :class:`TrimFooter`
    cannot be used directly.
    """

    def _button(self, label: str, *, settle: float = 1.5):
        line = self.find(label, contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return line


class _DistanceValue(TrimValue):
    """A Distance / limit field.

    The shared :class:`TrimValue` commits with ``Enter``; in the NX 2606
    Distance dialog ``Enter`` is the default OK action and closes the dialog.
    This subclass commits the edit with ``Tab`` instead, so the dialog stays
    open for further edits / Apply.
    """

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        line = self.find(self.label, index=self.occurrence,
                         contains=self.contains, lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 197), self._row_y(line)
        self.window.focus()
        self.op.double_click(x, y)
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("tab")
        self.op.wait(settle)


class AssemblyDistanceDialog(TrimDialog):
    """The whole NX 2606 Distance constraint dialog and its objects."""

    TITLE = ASSEMBLY_DISTANCE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.motion = TrimSelection(self, "Select Motion Object", "SelectMotionObject")
        self.stationary = TrimSelection(self, "Select Stationary Object",
                                        "SelectStationaryObject")
        self.prefer_center_axis = TrimCheck(self, "Prefer Center/Axis Over Object")
        self.reverse_direction = TrimRowButton(self, "Reverse Direction")
        self.cycle_solution = TrimRowButton(self, "Cycle Solution")
        # The dialog title is also "Distance"; the field label is the second
        # OCR line with that text.
        self.distance = _DistanceValue(self, "Distance", occurrence=1)
        self.upper_limit_check = TrimCheck(self, "Upper Limit")
        self.upper_limit = _DistanceValue(self, "Upper Limit")
        self.lower_limit_check = TrimCheck(self, "Lower Limit")
        self.lower_limit = _DistanceValue(self, "Lower Limit")
        self.footer = AssemblyDistanceFooter(self)
        self.dialog_options = TrimDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "AssemblyDistanceDialog":
        """Return the open Distance dialog, opening the command when needed.

        The Position-group Distance icon is icon-only in NX 2606, so the
        calibrated window-relative offset is clicked first; if that does not
        open the dialog the Ctrl+Space search result is clicked instead.
        """
        existing = _distance_window()
        if existing is None:
            from .add_component import _ensure_assemblies_application, _ribbon_tab

            op.focus()
            _ensure_assemblies_application(op)
            tab = _ribbon_tab(op, "Assemblies")
            if tab is not None:
                op.click(*tab.center)
                op.wait(0.8)
            target = op.target
            op.click(int(target.rect.x + 466), int(target.rect.y + 96))
            deadline = time.time() + 8.0
            while time.time() < deadline:
                existing = _distance_window()
                if existing is not None:
                    break
                op.wait(0.3)
            if existing is None:
                op.chord("ctrl+space")
                op.wait(0.8)
                op.chord("home")
                op.chord("shift+end")
                op.chord("delete")
                op.wait(0.15)
                op.paste_text("Distance")
                op.wait(1.8)
                rows = [line for line in op.ocr(full_screen=True)
                        if _label_key(line.text) == "distance"
                        and line.x > target.rect.x + 1300]
                if rows:
                    op.click(*rows[0].center)
                    deadline = time.time() + max(timeout, 15.0)
                    while time.time() < deadline:
                        existing = _distance_window()
                        if existing is not None:
                            break
                        op.wait(0.3)
                if existing is None:
                    op.chord("esc")
        if existing is None:
            raise RuntimeError("Distance constraint dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return _distance_window() is not None

    # ------------------------------------------------------------ selections
    def select_motion_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick the Motion object at screen point ``(x, y)``."""
        return self.motion.select_at(x, y, settle=settle)

    def select_stationary_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick the Stationary object at screen point ``(x, y)``."""
        return self.stationary.select_at(x, y, settle=settle)

    def counts(self) -> dict[str, int]:
        return {"motion": self.motion.count(), "stationary": self.stationary.count()}

    # --------------------------------------------------------------- values
    def set_distance(self, value: float | int | str) -> None:
        self.distance.set(value)

    def set_upper_limit(self, value: float | int | str, *, enable: bool = True) -> None:
        if enable:
            self.upper_limit_check.enable()
        self.upper_limit.set(value)

    def set_lower_limit(self, value: float | int | str, *, enable: bool = True) -> None:
        if enable:
            self.lower_limit_check.enable()
        self.lower_limit.set(value)

    # -------------------------------------------------------------- actions
    def cycle(self) -> None:
        """Click Cycle Solution (two parallel planar references)."""
        self.cycle_solution.click()

    def reverse(self) -> None:
        """Click Reverse Direction (single-direction references)."""
        self.reverse_direction.click()

    def apply(self) -> None:
        self.footer.apply()

    def ok(self) -> None:
        self.footer.ok()

    def cancel(self) -> None:
        self.footer.cancel()


def open_assembly_distance(op: "NXOperator", *, timeout: float = 30.0) -> AssemblyDistanceDialog:
    """Module-level shortcut for :meth:`AssemblyDistanceDialog.open`."""
    return AssemblyDistanceDialog.open(op, timeout=timeout)
