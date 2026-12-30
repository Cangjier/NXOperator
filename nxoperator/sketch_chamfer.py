"""Objects for the NX 2606 sketch **Chamfer** command.

NX 2606 exposes the sketch Chamfer command as a 322-px-wide dialog docked at
the top-right of the graphics window (``Home > Curve > Chamfer`` in the sketch
task, or ``Ctrl+Space`` -> ``Chamfer``).  The dialog has three groups:

* **Curves to Chamfer** - ``Select Lines (n)`` and ``Trim Input Curves``
* **Offsets** - the ``Chamfer`` method dropdown (``Symmetric`` /
  ``Asymmetric`` / ``Offset and Angle``) plus ``Distance`` (Symmetric),
  ``Distance 1`` / ``Distance 2`` (Asymmetric) or ``Distance`` / ``Angle``
  (Offset and Angle).  Each value row has a lock icon and an ``mm`` / unit
  dropdown.
* **Chamfer Location** - ``Specify Point`` with its point-options menu
  (``Specify Point`` / ``Inferred Point``).

The command is a continuous one: after a chamfer is placed the dialog stays
open.  A chamfer takes three viewport picks: the first line, the second line
and a **location point** (NX prompts ``Select object to infer point``).  NX
shows a live preview plus an inline Distance HUD and commits on Enter (or
immediately when the preview does not need confirmation).  The dialog has a
``Close`` footer button (not OK/Apply/Cancel), a title-bar gear menu (``Save
Favorite``, ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``,
``Help``), a Help (``?``) button and a close ``X``.  The three group headers
collapse their groups.  ``Resize Chamfer Curve`` is a separate command, not
part of this dialog.

Objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_sketch_chamfer()
    dlg.set_method("Asymmetric")
    dlg.field("Distance 1").set(10)
    dlg.field("Distance 2").set(4)
    dlg.create((first_x, first_y), (second_x, second_y), (corner_x, corner_y))
    dlg.close()

The numeric fields are edited the NX way: a double click selects the value
token (Ctrl+A is ignored by NX edit fields), type the value and press Enter,
then click a static label to give the viewport the keyboard focus back.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "SKETCH_CHAMFER_TITLE",
    "SKETCH_CHAMFER_METHODS",
    "SKETCH_CHAMFER_GEAR_ITEMS",
    "SKETCH_CHAMFER_GROUPS",
    "SKETCH_CHAMFER_PROMPTS",
    "SKETCH_CHAMFER_LOCATION_OPTIONS",
    "SKETCH_CHAMFER_FIELDS",
    "SketchChamferGearMenu",
    "SketchChamferButton",
    "SketchChamferField",
    "SketchChamferCheck",
    "SketchChamferLocation",
    "SketchChamferDialog",
]

SKETCH_CHAMFER_TITLE = "Chamfer"
SKETCH_CHAMFER_METHODS = ("Symmetric", "Asymmetric", "Offset and Angle")
SKETCH_CHAMFER_GEAR_ITEMS = (
    "Save Favorite", "Save Favorite As...", "Collapse Dialog", "Reset", "Help",
)
SKETCH_CHAMFER_GROUPS = ("Curves to Chamfer", "Offsets", "Chamfer Location")
SKETCH_CHAMFER_PROMPTS = (
    "Select first line or an intersection to chamfer",
    "Select second line to chamfer",
    "Select object to infer point",
)
SKETCH_CHAMFER_LOCATION_OPTIONS = ("Specify Point", "Inferred Point")
#: numeric fields shown per method
SKETCH_CHAMFER_FIELDS = {
    "Symmetric": ("Distance",),
    "Asymmetric": ("Distance 1", "Distance 2"),
    "Offset and Angle": ("Distance", "Angle"),
}

# Relative offsets inside the dialog (dialog rect x/y is its top-left).
_GEAR = (14, 12)
_HELP = (274, 12)
_CLOSE_X = (299, 12)
_SELECT_ROW = (60, 65)
_TRIM_BOX = (22, 101)
_METHOD_COMBO = (260, 159)
_STATIC_LABEL = (32, 159)
_DISTANCE_FIELD = (173, 186)
_UNITS_ARROW = (276, 186)
_LOCK = (14, 186)
_LOCATION_TARGET = (292, 255)
_LOCATION_MENU = (303, 255)
_GROUP_HEADERS = {
    "Curves to Chamfer": (70, 40),
    "Offsets": (50, 126),
    "Chamfer Location": (70, 222),
}


def _now() -> float:
    return time.time()


def _key(text: str) -> str:
    return re.sub(r"\s+", "", text or "").lower()


def _number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text or "")
    return float(match.group(0)) if match else None


class SketchChamferGearMenu:
    """The **Dialog Options** popup opened from the title-bar gear."""

    def __init__(self, dialog: "SketchChamferDialog", window: Window,
                 lines: Sequence["OcrLine"]) -> None:
        self.dialog = dialog
        self.window = window
        self._lines = list(lines)
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def choose(self, text: str, *, settle: float = 0.6) -> None:
        wanted = _key(text)
        hit = next((line for line in self._lines
                    if _key(line.text) == wanted), None)
        if hit is None:
            raise LookupError("Chamfer dialog option %r not found; visible: %s"
                              % (text, ", ".join(self.items)[:200]))
        self.dialog.op.click(*hit.center)
        self.dialog.op.wait(settle)
        self._open = False
        self.dialog.refresh()

    def close(self) -> None:
        """Dismiss the popup by clicking the gear again (Esc would end the command)."""
        if not self._open:
            return
        self.dialog.refresh()
        window = self.dialog.window
        self.dialog.op.click(window.rect.x + _GEAR[0], window.rect.y + _GEAR[1])
        self.dialog.op.wait(0.4)
        self._open = False


class SketchChamferButton:
    """A clickable control of the Chamfer dialog (footer, group header, ...)."""

    def __init__(self, dialog: "SketchChamferDialog", name: str,
                 offset: tuple[int, int]) -> None:
        self.dialog = dialog
        self.name = name
        self.offset = offset
        self.op = dialog.op

    def click(self, *, settle: float = 0.5) -> None:
        self.dialog.refresh()
        rect = self.dialog.window.rect
        self.op.click(rect.x + self.offset[0], rect.y + self.offset[1])
        self.op.wait(settle)
        try:
            self.dialog.refresh()
        except LookupError:
            # the footer Close button (or the title-bar X) ends the command
            pass


class SketchChamferCheck:
    """A check box of the Chamfer dialog (currently ``Trim Input Curves``)."""

    def __init__(self, dialog: "SketchChamferDialog", name: str,
                 offset: tuple[int, int]) -> None:
        self.dialog = dialog
        self.name = name
        self.offset = offset
        self.op = dialog.op

    def checked(self) -> bool:
        """Read the check mark from the pixels inside the box."""
        self.dialog.refresh()
        window = self.dialog.window
        shot = self.op.screenshot(window=window)
        ox, oy = self.offset
        dark = 0
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                try:
                    r, g, b = shot.pixel(ox + dx, oy + dy)
                except Exception:
                    continue
                if r + g + b < 330:
                    dark += 1
        return dark >= 3

    def click(self, *, settle: float = 0.45) -> None:
        self.dialog.refresh()
        rect = self.dialog.window.rect
        self.op.click(rect.x + self.offset[0], rect.y + self.offset[1])
        self.op.wait(settle)
        self.dialog.refresh()

    def toggle(self, *, settle: float = 0.45) -> bool:
        self.click(settle=settle)
        return self.checked()

    def set(self, checked: bool, *, settle: float = 0.45) -> None:
        if self.checked() != bool(checked):
            self.click(settle=settle)
        if self.checked() != bool(checked):
            raise RuntimeError("Chamfer %s did not become %s"
                               % (self.name, "checked" if checked else "clear"))


class SketchChamferField:
    """A numeric field in the Offsets group (Distance / Distance 1 / Distance 2 / Angle)."""

    def __init__(self, dialog: "SketchChamferDialog", label: str) -> None:
        self.dialog = dialog
        self.label = label
        self.op = dialog.op

    def _line(self) -> "OcrLine":
        self.dialog.refresh()
        for line in self.dialog.ocr_dialog():
            if _key(line.text) == _key(self.label):
                return line
        raise LookupError("Chamfer field label %r not found" % self.label)

    def _value_line(self) -> "OcrLine | None":
        label = self._line()
        best = None
        for line in self.dialog.ocr_dialog():
            if line is label:
                continue
            if abs(line.center[1] - label.center[1]) <= 8 and line.center[0] > label.center[0] + 80:
                if re.search(r"-?\d", line.text or ""):
                    return line
                if best is None:
                    best = line
        return best

    def value(self) -> float | None:
        """The number shown in the field (read with OCR)."""
        other = self._value_line()
        return _number(other.text) if other is not None else None

    def point(self) -> tuple[int, int]:
        """Where to double-click to select the value token."""
        self.dialog.refresh()
        rect = self.dialog.window.rect
        label = self._line()
        return (int(rect.x + _DISTANCE_FIELD[0]), int(label.center[1]))

    def set(self, value: float | int | str, *, settle: float = 0.4) -> None:
        """Double-click the value, type it and press Enter (NX ignores Ctrl+A)."""
        x, y = self.point()
        self.op.double_click(x, y)
        self.op.wait(0.2)
        self.op.type_text(str(value))
        self.op.wait(0.15)
        self.op.chord("enter")
        self.op.wait(settle)
        # Park the keyboard focus on the static "Chamfer" label so the next
        # viewport pick is not consumed by the edit field.
        self.dialog.refresh()
        rect = self.dialog.window.rect
        self.op.click(rect.x + _STATIC_LABEL[0], rect.y + _STATIC_LABEL[1])
        self.op.wait(0.25)
        self.dialog.refresh()


class SketchChamferLocation:
    """The **Chamfer Location** group: Specify Point, its menu and point pick."""

    def __init__(self, dialog: "SketchChamferDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def mode(self) -> str:
        """``Specify Point`` or ``Inferred Point`` (OCR of the row)."""
        self.dialog.refresh()
        for option in SKETCH_CHAMFER_LOCATION_OPTIONS:
            for line in self.dialog.ocr_dialog():
                if _key(option) in _key(line.text):
                    return option
        return ""

    def menu(self, *, timeout: float = 2.5) -> list[str]:
        """Open the lightning/dropdown menu and return its items (then close it)."""
        self.dialog.refresh()
        rect = self.dialog.window.rect
        self.op.click(rect.x + _LOCATION_MENU[0], rect.y + _LOCATION_MENU[1])
        self.op.wait(0.5)
        items: list[str] = []
        deadline = _now() + timeout
        while _now() < deadline:
            texts = [l.text.strip() for l in self.op.ocr(full_screen=True)]
            items = [t for t in texts if _key(t) in
                     {_key(item) for item in SKETCH_CHAMFER_LOCATION_OPTIONS}]
            if items:
                break
            self.op.wait(0.2)
        # close the menu by clicking the same dropdown button
        self.op.click(rect.x + _LOCATION_MENU[0], rect.y + _LOCATION_MENU[1])
        self.op.wait(0.4)
        return items

    def choose(self, text: str) -> None:
        self.dialog.refresh()
        rect = self.dialog.window.rect
        self.op.click(rect.x + _LOCATION_MENU[0], rect.y + _LOCATION_MENU[1])
        self.op.wait(0.6)
        hit = next((l for l in self.op.ocr(full_screen=True)
                    if _key(l.text) == _key(text)), None)
        if hit is None:
            raise LookupError("Chamfer location option %r not found" % text)
        self.op.click(*hit.center)
        self.op.wait(0.5)
        self.dialog.refresh()

    def specify_point(self) -> None:
        """Arm the Specify Point row (click its target icon)."""
        self.dialog.refresh()
        rect = self.dialog.window.rect
        self.op.click(rect.x + _LOCATION_TARGET[0], rect.y + _LOCATION_TARGET[1])
        self.op.wait(0.4)

    def clear_point(self) -> None:
        """Clear the picked location point (the X / delete key on the active row)."""
        rect = self.dialog.window.rect
        self.op.click(rect.x + _LOCATION_TARGET[0], rect.y + _LOCATION_TARGET[1])
        self.op.wait(0.3)
        self.op.key("delete")
        self.op.wait(0.4)


class SketchChamferDialog:
    """The NX 2606 sketch **Chamfer** dialog."""

    TITLE = SKETCH_CHAMFER_TITLE
    METHODS = SKETCH_CHAMFER_METHODS
    DIALOG_WIDTH = 322

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else self._find_window()
        if self.window is None:
            raise RuntimeError("Chamfer dialog is not open")
        self.trim = SketchChamferCheck(self, "Trim Input Curves", _TRIM_BOX)
        self.location = SketchChamferLocation(self)
        self.close_button = SketchChamferButton(
            self, "Close", (252, self.window.rect.height - 35))
        self.groups = {name: SketchChamferButton(self, name, offset)
                       for name, offset in _GROUP_HEADERS.items()}

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _find_window() -> Window | None:
        for w in windows():
            if (w.process == "ugraf.exe" and w.rect.x >= 1200
                    and w.rect.width == SketchChamferDialog.DIALOG_WIDTH
                    and 150 <= w.rect.height <= 600):
                if w.title.strip() in (SKETCH_CHAMFER_TITLE, ""):
                    return w
        return None

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0) -> "SketchChamferDialog":
        """Return the open Chamfer dialog, or open it through Ctrl+Space search."""
        existing = cls._find_window()
        if existing is None:
            op.focus()
            op.wait(0.3)
            op.chord("ctrl+space")
            op.wait(0.7)
            op.type_text("Chamfer")
            op.wait(1.2)
            op.chord("enter")
            deadline = _now() + timeout
            while _now() < deadline:
                op.wait(0.15)
                existing = cls._find_window()
                if existing is not None:
                    break
        if existing is None:
            raise RuntimeError("Chamfer dialog did not appear (is a sketch active?)")
        op.wait(0.6)
        dialog = cls(op, existing)
        dialog.refresh()
        return dialog

    def exists(self) -> bool:
        return self._find_window() is not None

    def refresh(self) -> None:
        window = self._find_window()
        if window is None:
            raise LookupError("Chamfer dialog is not open")
        self.window = window
        # keep offsets that depend on the dialog height current
        self.close_button.offset = (252, window.rect.height - 35)

    # ----------------------------------------------------------------- reading
    def ocr_dialog(self) -> list["OcrLine"]:
        """OCR lines inside the dialog rectangle."""
        self.refresh()
        rect = self.window.rect
        return self.op.ocr(region=(rect.x, rect.y, rect.x + rect.width,
                                   rect.y + rect.height + 60))

    def text(self) -> str:
        return " ".join(line.text.strip() for line in self.ocr_dialog())

    def select_count(self) -> int:
        """The number shown by ``Select Lines (n)``."""
        for line in self.ocr_dialog():
            key = _key(line.text)
            if key.startswith("selectlines("):
                match = re.search(r"\((\d+)\)", line.text)
                if match:
                    return int(match.group(1))
        return 0

    def method(self) -> str:
        """The active chamfer method (``Symmetric`` / ``Asymmetric`` / ...)."""
        for line in self.ocr_dialog():
            for name in SKETCH_CHAMFER_METHODS:
                if _key(line.text) == _key(name):
                    return name
        raise RuntimeError("cannot read the Chamfer method")

    def field(self, name: str) -> SketchChamferField:
        """A numeric field by its NX label (Distance / Distance 1 / Angle / ...)."""
        canonical = next((item for item in ("Distance", "Distance 1", "Distance 2", "Angle")
                          if _key(item) == _key(name)), None)
        if canonical is None:
            raise ValueError("unknown Chamfer field: %r" % name)
        return SketchChamferField(self, canonical)

    def fields(self) -> list[str]:
        return list(SKETCH_CHAMFER_FIELDS.get(self.method(), ()))

    def set_method(self, name: str, *, settle: float = 0.7) -> None:
        canonical = next((item for item in SKETCH_CHAMFER_METHODS
                          if _key(item) == _key(name)), None)
        if canonical is None:
            raise ValueError("unknown Chamfer method: %r" % name)
        if self.method() == canonical:
            return
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + _METHOD_COMBO[0], rect.y + _METHOD_COMBO[1])
        self.op.wait(0.7)
        hit = next((l for l in self.op.ocr(full_screen=True)
                    if _key(l.text) == _key(canonical)), None)
        if hit is None:
            raise LookupError("Chamfer method %r not found in the open menu" % canonical)
        self.op.click(*hit.center)
        self.op.wait(settle)
        self.refresh()

    def method_menu(self) -> list[str]:
        """Open the method dropdown, return its items and close it."""
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + _METHOD_COMBO[0], rect.y + _METHOD_COMBO[1])
        self.op.wait(0.7)
        items: list[str] = []
        for line in self.op.ocr(full_screen=True):
            for name in SKETCH_CHAMFER_METHODS:
                if _key(line.text) == _key(name):
                    if name not in items:
                        items.append(name)
        self.op.chord("esc")
        self.op.wait(0.4)
        return items

    def units(self) -> list[str]:
        """Open the unit dropdown of the Distance row; return the visible units."""
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + _UNITS_ARROW[0], rect.y + _UNITS_ARROW[1])
        self.op.wait(0.6)
        units = [l.text.strip() for l in self.op.ocr(full_screen=True)
                 if l.text.strip().lower() in ("mm", "in", "inch", "ft", "m", "cm")]
        self.op.chord("esc")
        self.op.wait(0.4)
        return sorted(set(units))

    def locked(self) -> bool | None:
        """Best-effort read of the padlock: a locked padlock draws a closed shackle."""
        self.refresh()
        window = self.window
        shot = self.op.screenshot(window=window)
        ox, oy = _LOCK
        dark = 0
        for dx in range(-8, 9):
            for dy in range(-9, 10):
                try:
                    r, g, b = shot.pixel(ox + dx, oy + dy)
                except Exception:
                    continue
                if r + g + b < 330:
                    dark += 1
        return dark >= 4

    def set_locked(self, locked: bool, *, settle: float = 0.4) -> None:
        """Click the padlock next to the Distance row."""
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + _LOCK[0], rect.y + _LOCK[1])
        self.op.wait(settle)
        self.refresh()

    # ------------------------------------------------------------------ prompts
    def prompt(self) -> str:
        """The status-bar prompt of the command."""
        try:
            lines = self.op.ocr(region=(0, 945, 1000, 35))
        except Exception:
            return ""
        return " ".join(line.text.strip() for line in lines if line.text.strip())

    def at_first_line(self) -> bool:
        return "Select first line" in self.prompt()

    def at_second_line(self) -> bool:
        return "Select second line" in self.prompt()

    def at_location(self) -> bool:
        return "infer point" in self.prompt()

    # ------------------------------------------------------------------ picking
    def pick(self, x: int, y: int, *, settle: float = 0.7) -> int:
        """Click a viewport point (line or chamfer location) and return the count."""
        self.op.focus()
        self.op.move(x, y)
        self.op.wait(0.2)
        self.op.click(x, y)
        self.op.wait(settle)
        try:
            self.refresh()
            return self.select_count()
        except LookupError:
            return 0

    def pick_first(self, x: int, y: int, **kwargs) -> int:
        return self.pick(x, y, **kwargs)

    def pick_second(self, x: int, y: int, **kwargs) -> int:
        return self.pick(x, y, **kwargs)

    def pick_location(self, x: int, y: int, *, settle: float = 0.8) -> bool:
        """Pick the location point; commit the preview if NX asks for Enter.

        Returns True when a chamfer was committed (the line list is empty again).
        """
        count = self.pick(x, y, settle=settle)
        if count >= 2:
            # preview: NX still lists the two lines and waits for Enter
            self.op.chord("enter")
            self.op.wait(0.8)
            self.refresh()
        return self.select_count() == 0

    # ------------------------------------------------------------------ menus
    def gear_menu(self, *, timeout: float = 3.0) -> SketchChamferGearMenu:
        """Open the title-bar gear **Dialog Options** popup."""
        self.refresh()

        def find_menu() -> Window | None:
            return next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and ("CONTEXT_MENU" in (w.title or "")
                              or "CONTEXT_MENU" in (w.class_name or ""))),
                        None)

        opened_here = False
        if find_menu() is None:
            rect = self.window.rect
            self.op.click(rect.x + _GEAR[0], rect.y + _GEAR[1])
            self.op.wait(0.6)
            opened_here = True
        deadline = _now() + timeout
        while _now() < deadline:
            menu = find_menu()
            if menu is not None:
                lines = [l for l in self.op.ocr(window=menu) if l.text.strip()]
                wanted = {_key(item) for item in SKETCH_CHAMFER_GEAR_ITEMS}
                wanted |= {_key("Dialog Options")}
                keep = [l for l in lines if _key(l.text) in wanted]
                if keep:
                    return SketchChamferGearMenu(self, menu, keep)
            self.op.wait(0.2)
        if opened_here:
            raise LookupError("Chamfer dialog gear menu did not open")
        raise LookupError("Chamfer dialog gear menu did not open")

    def gear_items(self) -> list[str]:
        menu = self.gear_menu()
        items = menu.items
        menu.close()
        return items

    def reset(self) -> None:
        menu = self.gear_menu()
        menu.choose("Reset")

    def help(self) -> None:
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + _HELP[0], rect.y + _HELP[1])
        self.op.wait(0.8)

    def toggle_group(self, name: str) -> None:
        canonical = next((item for item in SKETCH_CHAMFER_GROUPS
                          if _key(item) == _key(name)), None)
        if canonical is None:
            raise ValueError("unknown Chamfer group: %r" % name)
        self.groups[canonical].click()

    # ------------------------------------------------------------------ create
    def configure(self, *, method: str | None = None,
                  distance: float | int | str | None = None,
                  distance1: float | int | str | None = None,
                  distance2: float | int | str | None = None,
                  angle: float | int | str | None = None,
                  trim: bool | None = None) -> None:
        """Apply method / distance / trim settings before picking the two lines."""
        if method is not None:
            self.set_method(method)
        if trim is not None:
            self.trim.set(bool(trim))
        if distance is not None:
            self.field("Distance").set(distance)
        if distance1 is not None:
            self.field("Distance 1").set(distance1)
        if distance2 is not None:
            self.field("Distance 2").set(distance2)
        if angle is not None:
            self.field("Angle").set(angle)

    def create(self, first: tuple[int, int], second: tuple[int, int],
               location: tuple[int, int], *,
               method: str | None = None,
               distance: float | int | str | None = None,
               distance1: float | int | str | None = None,
               distance2: float | int | str | None = None,
               angle: float | int | str | None = None,
               trim: bool | None = None,
               settle: float = 0.8) -> None:
        """Create one chamfer: configure, pick first line, second line and location."""
        self.configure(method=method, distance=distance, distance1=distance1,
                       distance2=distance2, angle=angle, trim=trim)
        self.pick(*first)
        self.pick(*second)
        self.op.wait(0.3)
        if not self.pick_location(*location, settle=settle):
            raise RuntimeError("Chamfer was not created (Select Lines count %d)"
                               % self.select_count())

    def next_chamfer(self) -> bool:
        """True when the command is ready for another chamfer (list is empty)."""
        self.refresh()
        return self.select_count() == 0

    # ------------------------------------------------------------------ closing
    def close(self, *, settle: float = 0.6) -> None:
        """Click the footer **Close** button (ends the command)."""
        if not self.exists():
            return
        self.refresh()
        self.close_button.click(settle=settle)
        if self.exists():
            self.op.chord("esc")
            self.op.wait(settle)

    def cancel(self) -> None:
        """Escape ends the command (Esc also closes the dialog)."""
        self.op.focus()
        self.op.chord("esc")
        self.op.wait(0.5)
        if self.exists():
            self.op.chord("esc")
            self.op.wait(0.5)

    def close_x(self) -> None:
        """Click the title-bar X of the dialog."""
        if not self.exists():
            return
        self.refresh()
        rect = self.window.rect
        self.op.click(rect.x + _CLOSE_X[0], rect.y + _CLOSE_X[1])
        self.op.wait(0.5)
