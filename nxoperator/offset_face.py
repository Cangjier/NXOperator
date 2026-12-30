"""Objects for the NX 2606 **Offset Face** dialog (Synchronous Modeling).

``Offset Face`` is a synchronous-modeling command that moves the selected
faces along their normal by a signed distance, extending the adjacent faces.
On the 1832x1026 English NX 2606 UI it is reached through the Ctrl+Space
command search (``Offset Face``; the sibling results are ``Offset Curve in
Face`` and ``Variable Offset Face``).  Selecting a face opens the viewport
**Predicted Objects** overlay: the blue normal arrow, the floating ``Offset``
value box, and the docked 322 x 257 px dialog titled ``Offset Face``.

The dialog is wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    dlg = op.open_offset_face()
    dlg.face.select_at(900, 380)          # pick the top face (Select Face (1))
    dlg.hud.set_rule("Single Face")        # face rule dropdown
    dlg.offset.set(15)                     # signed distance in mm
    dlg.offset.value.value()               # 15.0
    dlg.footer.apply()                     # commit an Offset Face feature
    dlg.footer.ok()
    dlg.footer.cancel()

Groups and controls observed on NX 2606 (English UI):

* **Title bar** - gear menu (``Offset Face (Less)`` / ``Offset Face (More)``,
  ``Dialog Options``, ``Save Favorite`` (disabled until a favorite exists),
  ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``, ``Help`` F1),
  ``?`` help and ``X`` close.
* **Face to Offset** - ``Select Face (n)`` row with a red required
  asterisk until a face is picked and a green check after the pick is
  confirmed.  The viewport **face rule** HUD lists eight rules:
  ``Single Face``, ``Tangent Faces``, ``Adjacent Faces``,
  ``Face and Adjacent Faces``, ``Feature Faces``, ``Body Faces``,
  ``Region Faces``, ``Tangent Region Faces``.  The HUD ``...`` button opens
  the ``Options`` window with ``Chain Between`` (disabled) and
  ``Tangent Angle (Degrees)`` (0.5000) plus ``Close``.
* **Offset** - ``Offset`` numeric field (mm, default 10) with its clear
  ``X`` and its value menu: ``Measure...``, ``Formula...``, ``f(x) Function...``,
  ``Extended Text...``, ``Reference``, recent values (``10.0000[mm]``,
  ``25.0000[mm]``) and ``Make Constant``.  The popup value box on the
  predicted-objects overlay mirrors this field.
* **Preview / Show Result** - the ``Preview`` checkbox (on by default) and
  the ``Show Result`` button.
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.  ``Apply`` commits the current
  offset as a new ``Offset Face`` feature in Model History and the dialog
  stays open with the selection; ``OK`` completes the pending preview and
  resets the dialog to ``Select Face (0)``; ``Cancel`` closes the dialog.
  A committed feature is removed with ``Ctrl+Z`` after the dialog closes.
"""

from __future__ import annotations

import re
import time
from typing import Sequence, TYPE_CHECKING

from .trim import (
    TrimCheck,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "OFFSET_FACE_TITLE",
    "OFFSET_FACE_ENTRY",
    "OFFSET_FACE_RULES",
    "OFFSET_FACE_GEAR_ITEMS",
    "OFFSET_FACE_DIALOG_OPTIONS",
    "OFFSET_FACE_VALUE_MENU",
    "OFFSET_FACE_FOOTER",
    "OFFSET_FACE_HUD_OPTIONS",
    "OFFSET_FACE_DEFAULT",
    "OffsetFaceDialog",
    "OffsetFaceFace",
    "OffsetFaceHud",
    "OffsetFaceHudOptions",
    "OffsetFaceOffset",
    "OffsetFaceValue",
    "OffsetFaceDialogOptions",
]

#: Window title of the docked NX 2606 dialog.
OFFSET_FACE_TITLE = "Offset Face"

#: Entry paths observed on NX 2606.
OFFSET_FACE_ENTRY = (
    "Ctrl+Space command search 'Offset Face' -> Commands row",
    "Home > Synchronous Modeling > More (command list)",
)

#: Face rule dropdown items, in NX 2606 order.
OFFSET_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Face and Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: Title-bar gear menu items (Offset Face), in NX 2606 order.
OFFSET_FACE_GEAR_ITEMS = (
    "Offset Face (Less)",
    "Offset Face (More)",
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: Dialog Options submenu.
OFFSET_FACE_DIALOG_OPTIONS = ("Offset Face (Less)", "Offset Face (More)")

#: Value field drop-down (context menu) items.
OFFSET_FACE_VALUE_MENU = (
    "Measure...",
    "Formula...",
    "f(x) Function...",
    "Extended Text...",
    "Reference",
    "Make Constant",
)

#: Footer buttons.
OFFSET_FACE_FOOTER = ("OK", "Apply", "Cancel")

#: HUD '...' Options window controls.
OFFSET_FACE_HUD_OPTIONS = ("Chain Between", "Tangent Angle (Degrees)", "Close")

#: Observed defaults when the command opens in a fresh session.
OFFSET_FACE_DEFAULT = {
    "offset": 10.0,
    "unit": "mm",
    "preview": True,
    "select_face": 0,
}


class OffsetFaceFace(_TrimPart):
    """The **Face to Offset** group: the ``Select Face (n)`` row."""

    def __init__(self, dialog: "OffsetFaceDialog") -> None:
        super().__init__(dialog)
        self.select_face = TrimSelection(dialog, "Select Face")

    def count(self) -> int:
        return self.select_face.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick the face at a viewport point; returns the new ``n``."""
        return self.select_face.select_at(x, y, settle=settle)

    def activate(self) -> None:
        self.select_face.activate()

    def clear(self) -> None:
        """Clear the face selection (the ``X`` of the row, if shown)."""
        self.select_face.clear()
        self.op.wait(0.5)


class OffsetFaceValue(TrimValue):
    """The ``Offset`` numeric field (below the Offset group header)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [item for item in source
                   if _label_key(item.text) == wanted
                   and item.y >= self.window.rect.y + 120]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Offset Face field %r not found" % self.label)
        return matches[0]

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x = int(value_line.center[0])
            y = int(value_line.center[1])
        else:
            x = self.window.rect.x + 181
            y = self.window.rect.y + 144
        self.window.focus()
        # Click the value cell once, select its content with line keys, type
        # the new number and commit with Tab (verified on NX 2606; a
        # double-click opens the cell editor differently).
        self.op.click(x, y)
        self.op.wait(0.4)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.3)
        self.op.key("tab")
        self.op.wait(max(settle, 1.0))


class OffsetFaceOffset(_TrimPart):
    """The **Offset** group: numeric field, clear X and the value menu."""

    def __init__(self, dialog: "OffsetFaceDialog") -> None:
        super().__init__(dialog)
        self.value = OffsetFaceValue(dialog, "Offset")

    def distance(self) -> float | None:
        return self.value.value()

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        self.value.set(value, settle=settle)

    def clear(self) -> None:
        """Clear the Offset field via its ``X`` (the field becomes empty)."""
        lines = self.lines()
        line = self.value.line(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        else:
            self.op.click(self.window.rect.x + 156, self.window.rect.y + 144)
        self.op.wait(0.5)

    def open_value_menu(self) -> TrimMenu:
        """Open the value field drop-down (formula / reference / recent)."""
        window = self.dialog.window
        point = (window.rect.x + window.rect.width - 18, window.rect.y + 144)
        window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if window.rect.x - 80 <= item.x <= window.rect.x + 480
                 and window.rect.y + 120 <= item.y <= window.rect.y + 440]
        if not popup:
            raise LookupError("Offset Face value menu did not open")
        return TrimMenu(self.dialog, window.rect.y + 144, popup, point)


class OffsetFaceHudOptions(_TrimPart):
    """The ``Options`` window opened from the face rule HUD ``...`` button."""

    TITLE = "Options"

    def __init__(self, dialog: "OffsetFaceDialog", window: Window) -> None:
        super().__init__(dialog)
        self._options_window = window
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self._options_window)

    def refresh(self) -> None:
        self._options_window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)
        self.window = self._options_window

    def tangent_angle(self) -> float | None:
        """Read ``Tangent Angle (Degrees)`` (NX default 0.5000)."""
        for line in self.lines():
            for token in re.findall(r"-?\d+(?:\.\d+)?", line.text):
                value = float(token)
                if 0 < value < 90:
                    return value
        return None

    def close(self) -> None:
        self.refresh()
        line = next((item for item in self.lines()
                     if _label_key(item.text) == "close"), None)
        if line is not None:
            self.op.click(*line.center)
            self.op.wait(0.6)
        else:
            self._options_window.focus()
            self.op.key("escape")
            self.op.wait(0.5)


class OffsetFaceHud(_TrimPart):
    """The viewport face-rule HUD and its ``...`` Options window."""

    def __init__(self, dialog: "OffsetFaceDialog") -> None:
        super().__init__(dialog)

    def rule_line(self, *, lines: Sequence["OcrLine"] | None = None):
        """Find the rule dropdown line on the full screen (viewport HUD)."""
        full = self.op.ocr(full_screen=True) if lines is None else list(lines)
        rect = self.dialog.window.rect
        for item in full:
            match = _canonical(item.text.strip(), OFFSET_FACE_RULES)
            if (match is not None
                    and rect.x - 600 <= item.center[0] <= rect.x + 60
                    and rect.y + 180 <= item.center[1] <= rect.y + 330):
                return item
        raise LookupError("Offset Face face-rule HUD not visible")

    def rule(self) -> str | None:
        try:
            line = self.rule_line()
        except LookupError:
            return None
        return _canonical(line.text.strip(), OFFSET_FACE_RULES) or line.text.strip()

    def open_rule_menu(self, *, timeout: float = 8.0) -> TrimMenu:
        """Click the rule HUD drop-down arrow and return the popup menu."""
        line = self.rule_line()
        rect = self.dialog.window.rect
        point = (rect.x - 102, int(line.center[1]))
        self.window.focus()
        self.op.click(*point)
        deadline = _now() + timeout
        popup: list["OcrLine"] = []
        while _now() < deadline:
            self.op.wait(0.5)
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if rect.x - 420 <= item.center[0] <= rect.x + 80
                     and rect.y + 220 <= item.center[1] <= rect.y + 500
                     and item.center[1] > line.center[1] + 8
                     and _canonical(item.text.strip(), OFFSET_FACE_RULES)]
            if len(popup) >= 5:
                break
        if not popup:
            raise LookupError("Offset Face face-rule menu did not open")
        return TrimMenu(self.dialog, int(line.center[1]), popup,
                        (rect.x + 40, rect.y + 12))

    def set_rule(self, name: str, *, settle: float = 0.8) -> str:
        """Choose one of :data:`OFFSET_FACE_RULES` from the rule menu."""
        match = _canonical(name, OFFSET_FACE_RULES)
        if match is None:
            raise ValueError("unknown Offset Face face rule: %r" % name)
        menu = self.open_rule_menu()
        menu.choose(match, exact=False)
        self.op.wait(settle)
        self.dialog.refresh()
        return match

    def confirm(self, *, settle: float = 0.8) -> None:
        """Confirm the current pick: open the rule menu and dismiss it by
        clicking the dialog title bar (the pick is accepted by the menu
        interaction, the dialog stays open)."""
        menu = self.open_rule_menu()
        menu.close()
        self.op.wait(settle)
        self.dialog.refresh()

    def options(self, *, timeout: float = 8.0) -> OffsetFaceHudOptions:
        """Open the HUD ``...`` Options window (Tangent Angle / Close)."""
        rect = self.dialog.window.rect
        line = self.rule_line()
        self.window.focus()
        self.op.click(rect.x - 80, int(line.center[1]))
        deadline = _now() + timeout
        while _now() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == "Options"), None)
            if found is not None:
                self.op.wait(0.3)
                return OffsetFaceHudOptions(self.dialog, found)
            self.op.wait(0.3)
        raise RuntimeError("Offset Face HUD Options window did not open")


class OffsetFaceDialogOptions:
    """Title-bar gear menu: style, favorites, Collapse Dialog, Reset, Help."""

    def __init__(self, dialog: "OffsetFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in OFFSET_FACE_GEAR_ITEMS}
        known.update({"dialogoptions", "offsetface(less)", "offsetface(more)",
                      "savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 20 <= item.y <= window.rect.y + 260
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Offset Face Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def items(self) -> list[str]:
        return self.open_menu().items

    def set_style(self, style: str) -> None:
        """Switch the dialog style: ``Less`` or ``More``."""
        wanted = "Offset Face (%s)" % style.strip().title()
        if wanted not in OFFSET_FACE_DIALOG_OPTIONS:
            raise ValueError("unknown Offset Face dialog style: %r" % style)
        self.open_menu().choose(wanted, exact=False)
        self.op.wait(0.8)
        self.dialog.refresh()

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 120

    def collapse(self) -> None:
        """Gear menu > Collapse Dialog (title-bar only, 24 px tall)."""
        self.open_menu().choose("Collapse Dialog", exact=False)
        self.op.wait(0.8)
        self.dialog.refresh()

    def expand(self) -> None:
        """Expand the collapsed title bar (double-click the title)."""
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + 100, rect.y + 12)
        self.op.wait(1.0)
        self.dialog.refresh()

    def reset(self) -> None:
        """Gear menu > Reset: restores the field values (Offset back to 10)."""
        self.open_menu().choose("Reset", exact=False)
        self.op.wait(0.9)
        self.dialog.refresh()

    def help(self) -> None:
        """Gear menu > Help (F1)."""
        self.open_menu().choose("Help", exact=False)
        self.op.wait(1.0)


class OffsetFaceDialog:
    """The whole NX 2606 Offset Face dialog and its group objects."""

    TITLE = OFFSET_FACE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = OffsetFaceFace(self)
        self.hud = OffsetFaceHud(self)
        self.offset = OffsetFaceOffset(self)
        self.preview = TrimCheck(self, "Preview")
        self.footer = TrimFooter(self)
        self.dialog_options = OffsetFaceDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0,
             attempts: int = 5) -> "OffsetFaceDialog":
        """Return the open Offset Face dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        for attempt in range(attempts):
            if existing is not None:
                break
            op.focus()
            # Real Ctrl+Space popup; click the exact "Offset Face" row (the
            # list also holds "Offset Curve in Face" and "Variable Offset
            # Face").
            # NX first shows a "Suggested Commands" dropdown while typing and
            # replaces it with the real "Commands" list a moment later; wait
            # long enough that op.search() reads the real list.
            results = op.search("Offset Face", settle=3.0, timeout=8.0)
            hit = next((r for r in results
                        if _label_key(r.name) == "offsetface"
                        and "suggested" not in (getattr(r, "category", "") or "").lower()),
                       None)
            if hit is None:
                op.key("escape")
                op.wait(0.4)
                op.click(430, 600)
                op.wait(0.5)
                continue
            op.click(int(hit.center[0]), int(hit.center[1]))
            deadline = _now() + min(timeout, 12.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
            # A different command dialog may have been opened by a shifted
            # row; close it and retry.
            other = [w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip()
                     and w.title.strip() not in (cls.TITLE, "Designcenter Modeling")
                     and "Designcenter" not in w.title]
            for w in other:
                w.focus()
                op.key("escape")
                op.wait(0.8)
            if existing is None:
                op.key("escape")
                op.wait(0.4)
                op.click(430, 600)
                op.wait(0.5)
        if existing is None:
            raise RuntimeError("Offset Face dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.25)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for attempt in range(3 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == 2:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Offset Face label %r not found" % needle)
        return matches[index]

    # ------------------------------------------------------------ convenience
    def select_face_at(self, x: int, y: int) -> int:
        """Pick the face at a viewport point (``Select Face (n)``)."""
        return self.face.select_at(x, y)

    def face_count(self) -> int:
        return self.face.count()

    def rule(self) -> str | None:
        """Current face rule in the viewport HUD (or None when not shown)."""
        return self.hud.rule()

    def set_rule(self, name: str) -> str:
        return self.hud.set_rule(name)

    def confirm_selection(self) -> None:
        """Confirm the current face pick (rule menu interaction)."""
        self.hud.confirm()

    def offset_value(self) -> float | None:
        return self.offset.distance()

    def set_offset(self, value: float | int | str) -> None:
        self.offset.set(value)

    def wait_idle(self, *, timeout: float = 90.0) -> bool:
        """Wait until the NX ``Work in Progress`` busy window is gone and
        the dialog has settled."""
        deadline = _now() + timeout
        stable = 0
        while _now() < deadline:
            busy = any(w.title.strip() == "Work in Progress" for w in windows())
            if not busy:
                stable += 1
                if stable >= 3:
                    self.op.wait(0.4)
                    self.refresh()
                    return True
            else:
                stable = 0
            self.op.wait(0.5)
        return False

    def apply(self) -> None:
        """``Apply`` commits an Offset Face feature; waits for NX to finish."""
        self.footer.apply()
        self.wait_idle()

    def ok(self) -> None:
        self.footer.ok()

    def cancel(self) -> None:
        self.footer.cancel()
