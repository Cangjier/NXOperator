"""Objects for the NX 2606 sketch **Fillet** command.

NX 2606 exposes the sketch Fillet command as a small floating dialog at the
top-right of the graphics window plus a ``Radius`` head-up display (HUD) in the
viewport.  The dialog has two groups:

* **Fillet Method** - ``Trim`` (the input curves are trimmed, the default) and
  ``Untrim`` (the input curves stay as they are).
* **Options** - ``Delete Third Curve`` (remove the third curve of a three-curve
  fillet) and ``Create Alternate Fillet`` (preview the complementary fillet;
  Page Up / Page Down cycles the complement while placing).

It is not a one-shot dialog: every placed fillet leaves the command running so
several fillets can be created in a row.  A fillet is made by clicking two
curves and then clicking the wanted location (an arc is previewed under the
cursor); hovering/clicking a *third* curve instead creates a three-curve fillet.
Dragging with the left button across curves creates fillets where the dragged
stroke crosses them - the status bar always says
``Select or drag over curves to create fillet, or set trimming mode``.

Objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_sketch_fillet()
    dlg.method.set("Trim")              # FilletMethodButton
    dlg.radius.set(10)                  # Radius HUD
    dlg.pick(700, 486)                  # first curve
    dlg.pick(753, 500)                  # second curve -> "Place fillet ..."
    dlg.pick(752, 488)                  # placement point
    dlg.close()

or in one call::

    dlg.two_curve_fillet((700, 486), (753, 500), (752, 488), radius=10)

``method`` and the two option buttons are read back through their pixels (the
selected button has the pale grey fill NX 2606 paints for the active toggle);
OCR is used only for the ``Radius`` label and the status-bar prompts.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "SKETCH_FILLET_TITLE",
    "SKETCH_FILLET_METHODS",
    "SKETCH_FILLET_OPTIONS",
    "SKETCH_FILLET_GEAR_ITEMS",
    "SKETCH_FILLET_PROMPTS",
    "SKETCH_FILLET_RIBBON",
    "SketchFilletMenu",
    "SketchFilletButton",
    "SketchFilletMethodButton",
    "SketchFilletOptionButton",
    "SketchFilletRadius",
    "SketchFilletDialog",
]

SKETCH_FILLET_TITLE = "Fillet"
SKETCH_FILLET_METHODS = ("Trim", "Untrim")
SKETCH_FILLET_OPTIONS = ("Delete Third Curve", "Create Alternate Fillet")
SKETCH_FILLET_GEAR_ITEMS = ("Collapse Dialog", "Close")
#: Ribbon commands next to the Fillet dialog in the sketch Solve group.
SKETCH_FILLET_RIBBON = ("Relax Dimensions", "Relax Relations", "Sketch Checking")
#: Status-bar prompts seen while the command runs.
SKETCH_FILLET_PROMPTS = (
    "Select or drag over curves to create fillet, or set trimming mode",
    "Place fillet or browse over a curve for 3-curve fillet",
    "Use Page-Up/Page-Down for complement",
)

# Offsets inside the 180x96 mini dialog on NX 2606 (DPI 1).  They are relative
# to the dialog's top-left corner, so the object follows the window.
_TOGGLES = {
    "Trim": {"click": (23, 68), "sample": (11, 58)},
    "Untrim": {"click": (56, 68), "sample": (47, 58)},
    "Delete Third Curve": {"click": (117, 68), "sample": (109, 58)},
    "Create Alternate Fillet": {"click": (153, 68), "sample": (165, 58)},
}
_GEAR = (15, 12)
_CLOSE = (163, 12)
_TITLE_PARK = (60, 12)


def _now() -> float:
    return time.time()


def _label_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text or "").lower()
    compact = re.sub(r"^[^0-9a-z()\[\]]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text or "")
    return float(match.group(0)) if match else None


class SketchFilletMenu:
    """A menu opened from the Fillet dialog (the title-bar gear menu)."""

    def __init__(self, dialog: "SketchFilletDialog", window: Window,
                 items: Sequence["OcrLine"]) -> None:
        self.dialog = dialog
        self.window = window
        self._lines = list(items)
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def choose(self, text: str, *, settle: float = 0.6) -> None:
        wanted = _label_key(text)
        hit = next((line for line in self._lines
                    if _label_key(line.text) == wanted), None)
        if hit is None:
            raise LookupError("Fillet menu item %r not found; visible items: %s"
                              % (text, ", ".join(self.items)[:200]))
        op = self.dialog.op
        op.move(900, 300)
        op.wait(0.2)
        op.click(*hit.center)
        op.wait(settle)
        self._open = False

    def close(self) -> None:
        if self._open:
            # Clicking the title bar dismisses the menu; Escape would also end
            # the whole Fillet command on this build.
            dialog = self.dialog
            dialog.refresh()
            window = dialog.window
            dialog.op.focus()
            dialog.op.click(window.rect.x + _TITLE_PARK[0],
                            window.rect.y + _TITLE_PARK[1])
            dialog.op.wait(0.4)
            self._open = False

    def __enter__(self) -> "SketchFilletMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class SketchFilletButton:
    """One toggle button of the Fillet dialog (method or option)."""

    def __init__(self, dialog: "SketchFilletDialog", name: str) -> None:
        self.dialog = dialog
        self.name = name
        self.op = dialog.op

    @property
    def _spec(self) -> dict[str, tuple[int, int]]:
        return _TOGGLES[self.name]

    def _park(self) -> None:
        self.op.move(900, 300)
        self.op.wait(0.22)

    def selected(self) -> bool:
        """Whether this toggle is currently on (pixel read of its fill)."""
        self.dialog.refresh()
        window = self.dialog.window
        self._park()
        shot = self.op.screenshot(window=window)
        dx, dy = self._spec["sample"]
        x = window.rect.x + dx
        y = window.rect.y + dy
        try:
            r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
        except Exception:
            return False
        # Selected fill is the pale grey NX paints on the toggle; unselected is
        # pure white.  The colour test ignores the orange/cyan icon pixels.
        return r < 248 and abs(r - g) <= 12 and abs(g - b) <= 15

    def click(self, *, settle: float = 0.45) -> None:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        dx, dy = self._spec["click"]
        self.op.click(window.rect.x + dx, window.rect.y + dy)
        self.op.wait(settle)
        self.dialog.refresh()

    def toggle(self, *, settle: float = 0.45) -> bool:
        self.click(settle=settle)
        return self.selected()

    def set(self, selected: bool, *, settle: float = 0.45) -> None:
        if self.selected() != bool(selected):
            self.click(settle=settle)
        if self.selected() != bool(selected):
            raise RuntimeError("Fillet %s did not become %s"
                               % (self.name, "on" if selected else "off"))


class SketchFilletMethodButton(SketchFilletButton):
    """A **Fillet Method** button (``Trim`` or ``Untrim``)."""


class SketchFilletOptionButton(SketchFilletButton):
    """An **Options** button (``Delete Third Curve`` / ``Create Alternate Fillet``)."""


class SketchFilletRadius:
    """The ``Radius`` HUD float shown in the viewport while Fillet is active."""

    LABEL = "Radius"

    def __init__(self, dialog: "SketchFilletDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def label(self) -> "OcrLine":
        # OCR often joins the label and the value into one token ("Radius8").
        lines = [line for line in self.op.ocr(full_screen=True)
                 if re.match(r"^\s*radius", line.text, re.IGNORECASE)
                 or _label_key(line.text) == _label_key(self.LABEL)]
        if not lines:
            raise LookupError("Fillet Radius HUD is not visible")
        return sorted(lines, key=lambda item: (item.y, item.x))[0]

    def field_point(self) -> tuple[int, int]:
        line = self.label()
        return int(line.x + 75), int(line.y + max(6, line.height // 2))

    def value(self) -> float | None:
        """The typed radius, read from the OCR text right of the ``Radius`` label."""
        line = self.label()
        attached = re.search(r"radius\s*(-?\d+(?:\.\d+)?)", line.text, re.IGNORECASE)
        if attached:
            return float(attached.group(1))
        full = self.op.ocr(full_screen=True)
        for other in sorted(full, key=lambda item: item.x):
            if other is line:
                continue
            if abs(other.y - line.y) <= 8 and other.x > line.x + 40:
                number = _first_number(other.text)
                if number is not None:
                    return number
        return None

    def set(self, value: float | int | str, *, settle: float = 0.4) -> None:
        """Click the HUD, select its text, type the radius and press Enter."""
        x, y = self.field_point()
        self.op.focus()
        # A double-click selects the numeric token; Ctrl+A is unreliable in
        # NX edit fields and would append the new digits to the old value.
        self.op.double_click(x, y)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)
        # Park the keyboard focus back on the dialog title bar so the next
        # viewport pick is not eaten by the edit field.
        try:
            window = self.dialog.window
            window.focus()
            self.op.click(window.rect.x + _TITLE_PARK[0],
                          window.rect.y + _TITLE_PARK[1])
            self.op.wait(0.25)
        except Exception:
            pass

    def focus_field(self) -> None:
        x, y = self.field_point()
        self.op.focus()
        self.op.click(x, y)
        self.op.wait(0.25)

    def type_value(self, value: float | int | str) -> None:
        """Type into the already focused HUD field (no click)."""
        self.op.chord("ctrl+a")
        self.op.wait(0.06)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(0.3)


class SketchFilletDialog:
    """The NX 2606 sketch **Fillet** dialog and its Radius HUD."""

    TITLE = SKETCH_FILLET_TITLE
    METHODS = SKETCH_FILLET_METHODS

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.trim = SketchFilletMethodButton(self, "Trim")
        self.untrim = SketchFilletMethodButton(self, "Untrim")
        self.delete_third_curve = SketchFilletOptionButton(self, "Delete Third Curve")
        self.create_alternate_fillet = SketchFilletOptionButton(
            self, "Create Alternate Fillet")
        self.radius = SketchFilletRadius(self)
        self.method_buttons = {"Trim": self.trim, "Untrim": self.untrim}
        self.option_buttons = {
            "Delete Third Curve": self.delete_third_curve,
            "Create Alternate Fillet": self.create_alternate_fillet,
        }

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _find_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == SKETCH_FILLET_TITLE
                     and w.rect.width < 220),
                    None)

    @staticmethod
    def _find_message() -> Window | None:
        """The *Fillet* error box (wider than the mini dialog) when one is open."""
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == SKETCH_FILLET_TITLE
                     and w.rect.width >= 220),
                    None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "SketchFilletDialog":
        """Return the open Fillet dialog, or open it with Ctrl+Space ``Fillet``."""
        existing = cls._find_window()
        if existing is None:
            op.invoke_search_command("Fillet")
            deadline = _now() + timeout
            while _now() < deadline:
                existing = cls._find_window()
                if existing is not None:
                    break
                op.wait(0.25)
        if existing is None:
            raise RuntimeError("Fillet dialog did not appear (is a sketch active?)")
        existing.focus()
        op.wait(0.6)
        return cls(op, existing)

    def exists(self) -> bool:
        return self._find_window() is not None

    def refresh(self) -> None:
        window = self._find_window()
        if window is None:
            raise LookupError("Fillet dialog is not open")
        self.window = window

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    # ----------------------------------------------------------- method/options
    def method(self) -> str:
        for name in SKETCH_FILLET_METHODS:
            if self.method_buttons[name].selected():
                return name
        raise RuntimeError("cannot read the Fillet method (no method button active)")

    def set_method(self, name: str) -> None:
        canonical = next((item for item in SKETCH_FILLET_METHODS
                          if _label_key(item) == _label_key(name)), None)
        if canonical is None:
            raise ValueError("unknown Fillet method: %r" % name)
        self.method_buttons[canonical].set(True)

    def option(self, name: str) -> bool:
        canonical = next((item for item in SKETCH_FILLET_OPTIONS
                          if _label_key(item) == _label_key(name)), None)
        if canonical is None:
            raise ValueError("unknown Fillet option: %r" % name)
        return self.option_buttons[canonical].selected()

    def set_option(self, name: str, selected: bool) -> None:
        canonical = next((item for item in SKETCH_FILLET_OPTIONS
                          if _label_key(item) == _label_key(name)), None)
        if canonical is None:
            raise ValueError("unknown Fillet option: %r" % name)
        self.option_buttons[canonical].set(selected)

    def delete_third_curve_on(self) -> bool:
        return self.delete_third_curve.selected()

    def alternate_on(self) -> bool:
        return self.create_alternate_fillet.selected()

    # ---------------------------------------------------------------- prompts
    def prompt(self) -> str:
        """The status-bar prompt of the command (bottom-left status band)."""
        try:
            lines = self.op.ocr(region=(0, 940, 1000, 28))
        except Exception:
            return ""
        return " ".join(line.text.strip() for line in lines if line.text.strip())

    def at_placement(self) -> bool:
        prompt = self.prompt()
        return "Place fillet" in prompt or "browse over a curve" in prompt

    # ---------------------------------------------------------------- picking
    def park(self) -> None:
        self.op.move(900, 300)
        self.op.wait(0.2)

    def hover(self, x: int, y: int, *, settle: float = 0.5) -> None:
        self.op.focus()
        self.op.move(x, y)
        self.op.wait(settle)

    def pick(self, x: int, y: int, *, settle: float = 0.7) -> None:
        """Click a viewport point (a curve to select, or the placement point)."""
        self.op.focus()
        self.op.move(x, y)
        self.op.wait(0.35)
        self.op.click(x, y)
        self.op.wait(settle)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *,
             duration: float = 0.8, settle: float = 0.8) -> None:
        """Left-button drag across curves ("drag over curves to create fillet")."""
        self.op.focus()
        self.op.drag(x1, y1, x2, y2, duration=duration)
        self.op.wait(settle)

    def complement(self, direction: str = "pagedown") -> None:
        """Cycle the complementary fillet with Page Down / Page Up."""
        key = "pageup" if direction.lower() in ("pageup", "pgup", "up") else "pagedown"
        self.op.focus()
        self.op.key(key)
        self.op.wait(0.6)

    # ----------------------------------------------------------- whole fillets
    def configure(self, *, radius: float | int | str | None = None,
                  method: str | None = None,
                  delete_third: bool | None = None,
                  alternate: bool | None = None) -> None:
        """Apply the dialog settings before selecting curves."""
        if method is not None:
            self.set_method(method)
        if delete_third is not None:
            self.set_option("Delete Third Curve", bool(delete_third))
        if alternate is not None:
            self.set_option("Create Alternate Fillet", bool(alternate))
        if radius is not None:
            self.radius.set(radius)

    def two_curve_fillet(self, first: tuple[int, int], second: tuple[int, int],
                         place: tuple[int, int], *,
                         radius: float | int | str | None = None,
                         method: str | None = None,
                         delete_third: bool | None = None,
                         alternate: bool | None = None,
                         complement: str | None = None,
                         settle: float = 0.8) -> str:
        """Click two curves, move to ``place`` and click to place the fillet.

        Returns the final status-bar prompt (normally the initial
        ``Select or drag ...`` prompt again when the fillet was created).
        """
        self.configure(radius=radius, method=method,
                       delete_third=delete_third, alternate=alternate)
        self.pick(*first)
        self.pick(*second)
        self.hover(*place)
        if complement:
            self.complement(complement)
            self.hover(*place)
        self.pick(*place, settle=settle)
        return self.prompt()

    def three_curve_fillet(self, first: tuple[int, int], second: tuple[int, int],
                           third: tuple[int, int], *,
                           radius: float | int | str | None = None,
                           method: str | None = None,
                           delete_third: bool | None = None,
                           alternate: bool | None = None,
                           settle: float = 0.8) -> str:
        """Pick two curves, then hover/click a third curve for a 3-curve fillet."""
        self.configure(radius=radius, method=method,
                       delete_third=delete_third, alternate=alternate)
        self.pick(*first)
        self.pick(*second)
        self.hover(*third)
        self.pick(*third, settle=settle)
        return self.prompt()

    # ------------------------------------------------------------------- menu
    def gear_menu(self, *, timeout: float = 2.5) -> SketchFilletMenu:
        self.refresh()
        self.window.focus()
        self.op.click(self.window.rect.x + _GEAR[0], self.window.rect.y + _GEAR[1])
        self.op.wait(0.6)
        self.op.move(900, 300)
        self.op.wait(0.2)
        deadline = _now() + timeout
        while _now() < deadline:
            menu = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and "CONTEXT_MENU" in w.title), None)
            if menu is not None:
                lines = [line for line in self.op.ocr(window=menu)
                         if _label_key(line.text) in
                         {_label_key(item) for item in SKETCH_FILLET_GEAR_ITEMS}]
                if lines:
                    return SketchFilletMenu(self, menu, lines)
            self.op.wait(0.2)
        raise LookupError("Fillet dialog gear menu did not open")

    def gear_items(self) -> list[str]:
        menu = self.gear_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def collapse(self) -> None:
        menu = self.gear_menu()
        menu.choose("Collapse Dialog")
        self.op.wait(0.5)
        self.refresh()

    def expand(self) -> None:
        self.refresh()
        if self.window.rect.height >= 80:
            return
        rect = self.window.rect
        self.window.focus()
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.6)
        self.refresh()

    def closed(self) -> bool:
        return not self.exists()

    def close(self, *, settle: float = 0.5) -> None:
        """Close the dialog with its title-bar X (ends the command)."""
        if not self.exists():
            return
        self.refresh()
        self.window.focus()
        self.op.click(self.window.rect.x + _CLOSE[0], self.window.rect.y + _CLOSE[1])
        self.op.wait(settle)
        if self.exists():
            self.op.chord("esc")
            self.op.wait(settle)

    def cancel(self) -> None:
        """Escape the command (same effect as closing the dialog)."""
        self.op.focus()
        self.op.chord("esc")
        self.op.wait(0.5)
        if self.exists():
            self.op.chord("esc")
            self.op.wait(0.5)

    # ------------------------------------------------------------ error boxes
    def message_lines(self) -> list[str]:
        """Text of a *Fillet* error box when one is open (else an empty list)."""
        window = self._find_message()
        if window is None:
            return []
        return [line.text.strip() for line in self.op.ocr(window=window)
                if line.text.strip()]

    def dismiss_message(self, *, settle: float = 0.5) -> str:
        """Close a *Fillet* error box with its OK button and return its text."""
        window = self._find_message()
        if window is None:
            return ""
        lines = [line.text.strip() for line in self.op.ocr(window=window)]
        text = " ".join(item for item in lines if item)
        ok = next((line for line in self.op.ocr(window=window)
                   if _label_key(line.text) == _label_key("OK")), None)
        window.focus()
        if ok is not None:
            self.op.click(*ok.center)
        else:
            self.op.chord("enter")
        self.op.wait(settle)
        return text
