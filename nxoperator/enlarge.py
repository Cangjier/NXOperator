"""Objects for the NX 2606 **Enlarge** dialog.

The command is opened from **Surface > Edit > More > Boundary > Enlarge**, or
from the command search (Ctrl+Space ``Enlarge``).  The module wraps every
control of the 322 px docked dialog:

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    en = op.open_enlarge()
    en.select_face.select_at(900, 535)          # pick a sheet face
    en.u_start.set(10)                          # % U Start
    en.u_end.set(20)                            # % U End
    en.v_start.set(30)                          # % V Start
    en.v_end.set(40)                            # % V End
    en.u_start.open_expression_menu()           # Measure../Formula.../f(x)...
    en.u_start.slider.drag(40)                  # drag the slider below the field
    en.all.set_checked(True)                    # All
    en.reset_parameters.click()                 # Reset Resize Parameters
    en.settings.expand()
    en.settings.set_mode("Linear")              # Linear / Natural
    en.settings.edit_a_copy.set_checked(True)
    en.footer.toggle_preview()
    en.footer.show_result()
    en.footer.apply()
    en.footer.ok()
    en.dialog_options.reset()

Everything is real UI input (OCR + pointer/keyboard); no NX SDK is imported.

* **Select Face** - ``Select Face (n)`` row and the viewport HUD.
* **Resize Parameters** - ``All`` check box, the four percentage fields
  ``% U Start`` / ``% U End`` / ``% V Start`` / ``% V End`` (each with a
  slider below it and an expression menu on its arrow: Measure... /
  Formula... / f(x) Function... / Extended Text... / Reference /
  Make Constant) and ``Reset Resize Parameters``.
* **Settings** - ``Mode`` (Linear / Natural) and ``Edit a Copy``.  On the
  captured NX 2606 session ``Edit a Copy`` was greyed out while a face was
  selected, and clicking the ``Mode`` radios did not change the screenshot.
  ``settings.set_mode`` verifies the radio state and ``EnlargeCheck`` makes
  ``settings.edit_a_copy.set_checked`` raise when the check box does not
  change, so a disabled control is never reported as applied.
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Enlarge (Less) / (More), Dialog Options,
  Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse
  Dialog, Reset, Help), Help and Close.
* **Viewport HUD** - the active ``% U Start`` / ``% U End`` / ``% V Start``
  / ``% V End`` value box and its slider handle; the box arrow opens the
  same expression menu.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimDialog,
    TrimDialogOptions,
    TrimFooter,
    TrimFold,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _label_key,
    _canonical,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "ENLARGE_PARAMETERS",
    "ENLARGE_MODES",
    "ENLARGE_EXPRESSION_ITEMS",
    "ENLARGE_GEAR_ITEMS",
    "EnlargeMenu",
    "EnlargeSelection",
    "EnlargeExpressionMenu",
    "EnlargeSlider",
    "EnlargeParameter",
    "EnlargeSettings",
    "EnlargeDialogOptions",
    "EnlargeHud",
    "EnlargeDialog",
]

#: The four percentage fields of Resize Parameters, in dialog order.
ENLARGE_PARAMETERS = ("% U Start", "% U End", "% V Start", "% V End")

#: Settings > Mode radio values.
ENLARGE_MODES = ("Linear", "Natural")

#: The items of the field-arrow expression menu on the four percentage fields.
ENLARGE_EXPRESSION_ITEMS = (
    "Measure...",
    "Formula...",
    "f(x) Function...",
    "Extended Text...",
    "Reference",
    "Make Constant",
)

#: The items of the title-bar gear menu.
ENLARGE_GEAR_ITEMS = (
    "Enlarge (Less)",
    "Dialog Options",
    "Enlarge (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_SLIDER_Y_OFFSET = 30  # slider track centre below the top of the value row


def _context_menus() -> list[Window]:
    return [window for window in windows()
            if window.process == "ugraf.exe" and "CONTEXT_MENU" in window.title]


class EnlargeMenu(TrimMenu):
    """A popup menu opened from the Enlarge dialog (gear / expression)."""


class EnlargeExpressionMenu(EnlargeMenu):
    """The ``% U Start`` (etc.) field-arrow menu."""

    def values(self) -> list[str]:
        return [item for item in ENLARGE_EXPRESSION_ITEMS
                if any(_label_key(item) == _label_key(line)
                       for line in self.items)]


class EnlargeSelection(TrimSelection):
    """The ``Select Face (n)`` row.

    The section header and the selection row are both spelled
    ``Select Face``; only the row carries a count, so it is matched by the
    ``(n)`` suffix instead of by the text alone.
    """

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        candidates = [item for item in source
                      if re.search(r"Select\s*Face\s*\(\d+\)", item.text)]
        if not candidates:
            raise LookupError("Enlarge Select Face row not found")
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0]


class EnlargeSlider:
    """The slider track below one percentage field.

    The track sits under its value field; the thumb is at the left edge for
    ``0``.  :meth:`drag` presses the thumb and moves it by a number of screen
    pixels so the same call works whatever the current value is when the thumb
    is at the left (the common starting point).
    """

    def __init__(self, parameter: "EnlargeParameter") -> None:
        self.parameter = parameter

    @property
    def dialog(self) -> "EnlargeDialog":
        return self.parameter.dialog

    def point(self) -> tuple[int, int]:
        line = self.parameter.line()
        rect = self.dialog.window.rect
        return (rect.x + 36, line.y + line.height + _SLIDER_Y_OFFSET - 8)

    def drag(self, dx: int, *, settle: float = 0.8) -> None:
        x, y = self.point()
        self.parameter.window.focus()
        self.parameter.op.drag(x, y, x + int(dx), y)
        self.parameter.op.wait(settle)


class EnlargeParameter(TrimValue):
    """One of ``% U Start`` / ``% U End`` / ``% V Start`` / ``% V End``."""

    def menu(self) -> EnlargeExpressionMenu:
        """Open the field-arrow expression menu and return it (left open)."""
        lines = self.lines()
        line = self.line(lines=lines)
        rect = self.window.rect
        point = (rect.x + rect.width - 25, self._row_y(line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = []
        for _attempt in range(4):
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if rect.x + rect.width * 0.5 <= item.x <= rect.x + rect.width + 320
                     and line.y - 6 <= item.y <= line.y + 340
                     and item.text.strip()]
            keys = {_label_key(name) for name in ENLARGE_EXPRESSION_ITEMS}
            if any(_label_key(item.text) in keys for item in popup):
                break
            self.op.wait(0.3)
        return EnlargeExpressionMenu(self.dialog, line.y, popup, point)

    def open_expression_menu(self) -> EnlargeExpressionMenu:
        return self.menu()

    @property
    def slider(self) -> EnlargeSlider:
        return EnlargeSlider(self)


class EnlargeCheck(TrimCheck):
    """A check box that refuses to pretend a disabled click worked.

    ``Edit a Copy`` is greyed out on NX 2606 while a face is selected (seen in
    the captured manual).  The inherited :class:`TrimCheck` toggles and
    returns silently, which would let a caller think the option was enabled.
    This subclass re-reads the box after the click and raises when the state
    did not change, so a disabled control is never reported as applied.
    """

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() == state:
            return
        self.toggle()
        self.op.wait(0.35)
        if self.checked() != state:
            raise RuntimeError(
                "Enlarge check box %r did not change to %s; it is disabled in "
                "this dialog state or the click missed it" % (self.label, state)
            )


class _EnlargeSettingsFold(TrimFold):
    """Settings group of Enlarge: its first child label is ``Mode``."""

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        child = {"mode", "linear", "natural", "editacopy"}
        return any(_label_key(item.text) in child and item.y > header.y
                   and item.y <= header.y + 140 and abs(item.x - header.x) < 120
                   for item in lines)


class EnlargeSettings:
    """The collapsible Settings group: Mode (Linear / Natural) and Edit a Copy.

    ``set_mode`` re-reads the selected radio and raises when the click did not
    switch it.  ``edit_a_copy`` is an :class:`EnlargeCheck`, so
    ``set_checked`` raises while the box is disabled (it was greyed out with
    a face selected in the captured NX 2606 session) instead of silently
    doing nothing.
    """

    def __init__(self, dialog: "EnlargeDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self._fold = _EnlargeSettingsFold(dialog, "Settings")
        self._linear = TrimCheck(dialog, "Linear")
        self._natural = TrimCheck(dialog, "Natural")
        self.edit_a_copy = EnlargeCheck(dialog, "Edit a Copy")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self._fold.header(lines=lines)

    def expanded(self) -> bool:
        return self._fold.expanded()

    def expand(self) -> None:
        self._fold.expand()

    def collapse(self) -> None:
        self._fold.collapse()

    def mode(self) -> str | None:
        """Read the selected Mode radio.

        A radio's selected state is drawn as a filled dot at the centre of the
        circle left of its label; an unselected one has a hollow (white)
        centre.  The dot is sampled at the centre of the 9x9 box around the
        radio and the two scores are compared.  When neither is clearly
        selected the result is ``None`` instead of guessing.
        """
        scores: dict[str, int] = {}
        for name in ENLARGE_MODES:
            try:
                line = (self._linear if name == "Linear"
                        else self._natural).line()
                shot = self.op.screenshot(window=self.dialog.window)
                rect = self.dialog.window.rect
                x = line.x - 15
                y = line.y + line.height // 2
                best = 0
                for dy in range(-4, 5):
                    for dx in range(-4, 5):
                        try:
                            r, g, b = shot.pixel(x + dx - rect.x,
                                                 y + dy - rect.y)
                        except Exception:  # noqa: BLE001
                            continue
                        # A filled blue radio dot vs a white hollow centre.
                        score = max(0, b - r) + max(0, 200 - (r + g + b) // 3)
                        best = max(best, score)
                scores[name] = best
            except Exception:  # noqa: BLE001
                continue
        if not scores:
            return None
        best_name = max(scores, key=lambda key: scores[key])
        other = min(scores.values())
        if scores[best_name] <= 0 or scores[best_name] - other < 10:
            return None
        return best_name

    def set_mode(self, mode: str) -> str:
        match = _canonical(str(mode), ENLARGE_MODES)
        if match is None:
            raise ValueError("unknown Enlarge mode: %r" % mode)
        target = self._linear if match == "Linear" else self._natural
        if not target.checked():
            target.toggle()
            self.op.wait(0.4)
        current = self.mode()
        if current != match:
            raise RuntimeError(
                "Enlarge Mode did not switch to %s (current=%r); the radio "
                "click was not applied" % (match, current)
            )
        return match

    def values(self) -> dict[str, object]:
        return {"mode": self.mode(),
                "edit_a_copy": self.edit_a_copy.checked()}


class EnlargeDialogOptions(TrimDialogOptions):
    """Title-bar gear menu (Enlarge (Less)/(More)) and Help / Close icons."""

    def open_menu(self) -> EnlargeMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        known = {_label_key(name) for name in ENLARGE_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset",
                      "help", "help(f1)", "f1"})
        for _attempt in range(5):
            self.op.wait(0.3)
            menu_windows = _context_menus()
            if menu_windows:
                lines = []
                for menu_window in menu_windows:
                    lines.extend(self.op.ocr(window=menu_window))
                chosen = [item for item in lines
                          if _label_key(item.text) in known
                          or "dialogoption" in _label_key(item.text)]
                if chosen:
                    return EnlargeMenu(self.dialog, window.rect.y,
                                       chosen, point)
            self.op.wait(0.2)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 260
                 and window.rect.y + 18 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Enlarge Dialog Options menu did not open")
        return EnlargeMenu(self.dialog, window.rect.y, popup, point)

    def items(self) -> list[str]:
        menu = self.open_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def style(self) -> str:
        self._rebind()
        return "More" if self.dialog.window.rect.height >= 600 else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Enlarge dialog style: %r" % style)
        wanted = "Enlarge (%s)" % match
        menu = self.open_menu()
        try:
            header = next((item for item in menu._lines
                           if _label_key(item.text) == "dialogoptions"), None)
            if header is not None and not any(
                    _label_key(item.text) == _label_key(wanted)
                    for item in menu.items):
                # Style toggles live in the Dialog Options submenu.
                self.op.move(int(header.center[0]) - 20,
                             int(header.center[1]))
                self.op.wait(1.0)
                menu_windows = _context_menus()
                if menu_windows:
                    lines = []
                    for menu_window in menu_windows:
                        lines.extend(self.op.ocr(window=menu_window))
                    menu = EnlargeMenu(self.dialog, menu.window.rect.y,
                                       lines, (0, 0))
            menu.choose(wanted, exact=False)
        finally:
            try:
                menu.close()
            except Exception:  # noqa: BLE001 - already closed by choose
                pass
        self.op.wait(0.8)
        self.dialog.refresh()
        return match


class EnlargeHud:
    """The in-viewport ``% U Start`` value box and its slider handle.

    The HUD box is drawn in the graphics window (not inside the dialog), so
    its text is read from a full-screen OCR pass limited to the viewport.
    """

    def __init__(self, dialog: "EnlargeDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _viewport(self) -> tuple[int, int, int, int]:
        main = next((w for w in windows()
                     if "Designcenter" in w.title and w.process == "ugraf.exe"), None)
        rect = main.rect if main is not None else self.dialog.window.rect
        return (rect.x, rect.y, rect.width, rect.height)

    def line(self, label: str = "% U Start") -> "OcrLine":
        x, y, width, height = self._viewport()
        wanted = _label_key(label)
        matches = [item for item in self.op.ocr(region=(x, y, width, height))
                   if wanted in _label_key(item.text)
                   and item.x < self.dialog.window.rect.x]
        if not matches:
            raise LookupError("Enlarge HUD %r not found" % label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self, label: str = "% U Start") -> str:
        text = self.line(label).text
        match = re.search(r"([-+]?\d+(?:\.\d+)?)\s*$", text.strip())
        return match.group(1) if match else text.strip()

    def set(self, label: str, value: float | int | str) -> None:
        line = self.line(label)
        rect = self.dialog.window.rect
        x = int(line.x + line.width - 60)
        y = self._row_y(line)
        self.op.double_click(x, y)
        self.op.wait(0.15)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.5)

    def open_expression_menu(self, label: str = "% U Start") -> EnlargeExpressionMenu:
        line = self.line(label)
        point = (int(line.x + line.width - 18), self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in ENLARGE_EXPRESSION_ITEMS}
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 360
                 and line.y - 10 <= item.y <= line.y + 340
                 and (item.text.strip() or _label_key(item.text) in keys)]
        return EnlargeExpressionMenu(self.dialog, line.y, popup, point)

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)


class EnlargeDialog(TrimDialog):
    """The whole NX Enlarge dialog and its group objects."""

    TITLE = "Enlarge"

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "EnlargeDialog":
        """Return the open Enlarge dialog, opening the command when needed.

        The Ctrl+Space popup for ``Enlarge`` shows a preview row first, so the
        command row is selected by name instead of by row index.
        """
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        for _attempt in range(3):
            if existing is not None:
                break
            # A previous search may have opened a suggested command dialog
            # (Trim Body).  Dismiss it before searching again.
            for stray in list(windows()):
                if (stray.process == "ugraf.exe"
                        and stray.title.strip() in ("Trim Body", "Extrude")):
                    stray.focus()
                    op.chord("esc")
                    op.wait(0.5)
            op.focus()
            results = op.search("Enlarge", settle=1.2, timeout=8.0)
            hit = next((item for item in results
                        if "enlarg" in item.name.strip().lower()),
                       None)
            if hit is None:
                op.chord("esc")
                continue
            op.click(*hit.center)
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Enlarge dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.select_face = EnlargeSelection(self, "Select Face", "SelectFace")
        self.all = TrimCheck(self, "All")
        self.u_start = EnlargeParameter(self, "% U Start")
        self.u_end = EnlargeParameter(self, "% U End")
        self.v_start = EnlargeParameter(self, "% V Start")
        self.v_end = EnlargeParameter(self, "% V End")
        self.parameters = {
            "% U Start": self.u_start,
            "% U End": self.u_end,
            "% V Start": self.v_start,
            "% V End": self.v_end,
        }
        self.reset_parameters = TrimRowButton(self, "Reset Resize Parameters")
        self.settings = EnlargeSettings(self)
        self.footer = TrimFooter(self)
        self.dialog_options = EnlargeDialogOptions(self)
        self.hud = EnlargeHud(self)

    def select(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick the sheet face at screen point (x, y)."""
        return self.select_face.select_at(x, y, settle=settle)

    def values(self) -> dict[str, float | None]:
        return {name: param.value() for name, param in self.parameters.items()}

    def all_checked(self) -> bool:
        return self.all.checked()

    def set_all(self, state: bool) -> None:
        self.all.set_checked(state)

    def reset(self) -> None:
        self.reset_parameters.click()

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def help_titlebar(self) -> None:
        self.dialog_options.help_titlebar()
