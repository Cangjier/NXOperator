"""Objects for the NX 2606 **Simple Interference** dialog.

The command checks whether two bodies intersect.  On this build it is reached
through the command search (Ctrl+Space, ``Simple Interference``); the search
reports it as ``In Commands > Modeling``.  The module wraps the whole dialog::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    check = op.open_simple_interference()
    check.first_body.select_at(760, 560)     # pick the first body once
    check.second_body.select_at(1130, 600)   # the command auto-advances here
    check.resulting.set_mode("Interference Body")
    check.footer.ok()                        # closes and creates the body

    # Visual-only result: no OK / Apply, the face pairs are highlighted
    check.resulting.set_mode("Highlighted Face Pairs")
    check.faces.set_mode("First Pair Only")  # or "Cycle Through All Pairs"
    check.footer.cancel()

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Simple Interference``.

* **First Body** / **Second Body** - one ``Select Body`` row each.  Picking the
  first body auto-advances to Second Body, so a body cannot be added to the
  First Body list; the status bar shows ``Select first body`` /
  ``Select second body`` while picking.
* **Interference Check Results** - ``Resulting Object`` is
  ``Highlighted Face Pairs`` or ``Interference Body``.  ``Faces to Highlight``
  (``First Pair Only`` / ``Cycle Through All Pairs``) only exists while the
  resulting object is ``Highlighted Face Pairs`` and vanishes for
  ``Interference Body``.
* When the resulting object is ``Highlighted Face Pairs`` the viewport
  highlights the interfering face pairs immediately and OK / Apply stay
  disabled.  With ``Interference Body`` OK / Apply create the interference
  body; OK closes the dialog and Apply keeps it open and clears the picks.
* A non-interfering pair raises a modal ``Simple Interference`` message box
  ``There are no interfering faces.`` (OK).  :meth:`SimpleInterferenceDialog.message`
  exposes it without blocking.
* The dialog remembers the last ``Resulting Object`` (and the body picks)
  between invocations; Reset (gear menu) restores ``Highlighted Face Pairs``
  and ``First Pair Only``.
* **Title bar** - gear menu (Simple Interference (Less) / (More), Save
  Favorite, Save Favorite As..., Collapse Dialog, Reset, Help), Help and Close.
"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    _count_of,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "SIMPLE_INTERFERENCE_RESULTING",
    "SIMPLE_INTERFERENCE_FACES",
    "SIMPLE_INTERFERENCE_GEAR_ITEMS",
    "SIMPLE_INTERFERENCE_MESSAGE",
    "InterferenceMenu",
    "InterferenceSelection",
    "InterferenceFooter",
    "InterferenceFavoriteDialog",
    "InterferenceDialogOptions",
    "InterferenceMessage",
    "SimpleInterferenceDialog",
]

#: ``Resulting Object`` dropdown, in NX 2606 order.
SIMPLE_INTERFERENCE_RESULTING = ("Highlighted Face Pairs", "Interference Body")

#: ``Faces to Highlight`` dropdown (only with Highlighted Face Pairs).
SIMPLE_INTERFERENCE_FACES = ("First Pair Only", "Cycle Through All Pairs")

#: The title-bar gear menu, in NX 2606 order.  Help carries the F1 shortcut
#: which OCR reports on its own line.
SIMPLE_INTERFERENCE_GEAR_ITEMS = (
    "Simple Interference (Less)",
    "Simple Interference (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Lower-case menu keys accepted from the gear OCR.
SIMPLE_INTERFERENCE_GEAR_KEYS = {
    "simpleinterference(less)", "simpleinterference(more)",
    "savefavorite", "savefavoriteas", "collapsedialog", "reset", "help",
}

#: The modal message shown for a pair that does not interfere.
SIMPLE_INTERFERENCE_MESSAGE = "There are no interfering faces."


def _is_interference_window(window: Window) -> bool:
    return window.process == "ugraf.exe" and window.title.strip() == "Simple Interference"


def _interference_windows() -> list[Window]:
    return [window for window in windows() if _is_interference_window(window)]


def _dialog_window() -> Window | None:
    """The docked dialog (the widest ``Simple Interference`` window)."""
    candidates = _interference_windows()
    if not candidates:
        return None
    return max(candidates, key=lambda item: item.rect.width * item.rect.height)


class InterferenceMenu(TrimMenu):
    """A popup menu opened from the Simple Interference dialog."""


class InterferenceSelection(TrimSelection):
    """A ``Select Body`` row, addressed by occurrence.

    Index 0 is First Body, index 1 is Second Body.  Once the first body is
    picked the command advances to Second Body by itself, so both rows can
    still be addressed explicitly.
    """

    def __init__(self, dialog: "SimpleInterferenceDialog", index: int,
                 name: str) -> None:
        super().__init__(dialog, "Select Body", "SelectBody")
        self.index = index
        self.name = name

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if "selectbody" in _label_key(item.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.index:
            raise LookupError("Simple Interference %s row %d not found"
                              % (self.name, self.index))
        return matches[self.index]

    def label_text(self) -> str:
        return "Select Body"

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SelectBody"))

    def row_count(self) -> int:
        """Number of selection rows visible (2 for Simple Interference)."""
        return len([item for item in self.lines()
                    if "selectbody" in _label_key(item.text)])

    def clear(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(line.x - 17, self._row_y(line))
        self.op.wait(0.6)


class InterferenceFooter(TrimFooter):
    """Footer: OK, Apply, Cancel.

    With ``Resulting Object = Highlighted Face Pairs`` OK / Apply are
    disabled (the highlight is the result).  With ``Interference Body`` they
    create the interference body; OK closes the dialog, Apply keeps it open.
    """

    def _wait_idle(self, timeout: float = 60.0) -> None:
        start = time.time()
        deadline = start + timeout
        seen_busy = False
        self.op.wait(1.0)
        while time.time() < deadline:
            busy = any(window.process == "ugraf.exe"
                       and window.title.strip() == "Work in Progress"
                       for window in windows())
            if busy:
                seen_busy = True
            elif seen_busy or time.time() - start > 8.0:
                break
            self.op.wait(0.5)
        self.op.wait(0.6)

    def _click(self, label: str) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        self._wait_idle()

    def ok(self) -> None:
        self._click("OK")

    def apply(self) -> None:
        self._click("Apply")

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)


class InterferenceFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class InterferenceDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, style, Reset / Help / Close icons."""

    def open_menu(self) -> InterferenceMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 230
                 and window.rect.y + 16 <= item.y <= window.rect.y + 300
                 and (_label_key(item.text) in SIMPLE_INTERFERENCE_GEAR_KEYS
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Simple Interference Dialog Options menu did not open")
        return InterferenceMenu(self.dialog, window.rect.y, popup, point)

    def set_style(self, style: str) -> None:
        """``Less`` or ``More`` (the two gear-menu presentation styles)."""
        name = str(style).strip()
        if name.lower() not in ("less", "more"):
            raise ValueError("unknown Simple Interference dialog style: %r" % style)
        self.open_menu().choose("Simple Interference (%s)"
                                % name.capitalize())
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.2)

    def save_favorite(self) -> InterferenceFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            window = self.op.find_window("Save Favorite As", exact=True,
                                         timeout=1.5)
        except LookupError:
            return None
        return InterferenceFavoriteDialog(self.dialog, window)

    def save_favorite_as(self) -> InterferenceFavoriteDialog:
        self.open_menu().choose("Save Favorite As...")
        window = self.op.find_window("Save Favorite As", exact=True,
                                     timeout=3.0)
        return InterferenceFavoriteDialog(self.dialog, window)


class InterferenceMessage:
    """The modal ``Simple Interference`` information box.

    A pair that does not interfere shows ``There are no interfering faces.``
    in a small modal window with an OK button.
    """

    TITLE = "Simple Interference"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def text(self) -> str:
        return " ".join(line.text for line in self.op.ocr(window=self.window))

    def ok(self) -> None:
        lines = self.op.ocr(window=self.window)
        button = next((line for line in lines
                       if _label_key(line.text) == "ok"), None)
        if button is None:
            raise LookupError("Simple Interference message OK button not found")
        self.window.focus()
        self.op.click(*button.center)
        self.op.wait(0.9)

    def close(self) -> None:
        self.ok()

    def exists(self) -> bool:
        return self.window.rect.x >= 0 and any(
            _is_interference_window(item)
            and item.rect.width == self.window.rect.width
            and item.rect.height == self.window.rect.height
            for item in windows())


class SimpleInterferenceDialog:
    """The whole NX Simple Interference dialog and its group objects."""

    TITLE = "Simple Interference"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        if window is None:
            found = _dialog_window()
            if found is None:
                raise LookupError("Simple Interference dialog is not open")
            window = found
        self.window = window
        self.first_body = InterferenceSelection(self, 0, "first")
        self.second_body = InterferenceSelection(self, 1, "second")
        self.resulting = TrimChoice(self, "Resulting Object",
                                    SIMPLE_INTERFERENCE_RESULTING)
        self.faces = TrimChoice(self, "Faces to Highlight",
                                SIMPLE_INTERFERENCE_FACES)
        self.footer = InterferenceFooter(self)
        self.dialog_options = InterferenceDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "SimpleInterferenceDialog":
        """Return the open window, opening the command through search if needed."""
        existing = _dialog_window()
        if existing is None:
            op.focus()
            try:
                results = op.search("Simple Interference")
            except Exception:
                results = []
            match = next((item for item in results
                          if _menu_key(item.name).lower()
                          == "simpleinterference"), None)
            if match is not None:
                op.click_search_result(match)
            else:
                op.invoke_search_command("Simple Interference")
            deadline = time.time() + max(timeout, 8.0)
            while time.time() < deadline:
                existing = _dialog_window()
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Simple Interference dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(_is_interference_window(window) for window in windows())

    def refresh(self) -> None:
        found = _dialog_window()
        if found is None:
            raise LookupError("Simple Interference dialog is not open")
        self.window = found

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Simple Interference label %r not found" % needle)
        return matches[index]

    def resulting_mode(self) -> str | None:
        return self.resulting.mode()

    def set_resulting(self, name: str) -> None:
        self.resulting.set_mode(name)

    def faces_available(self) -> bool:
        try:
            self.faces.value()
            return True
        except LookupError:
            return False

    def faces_mode(self) -> str | None:
        if not self.faces_available():
            return None
        return self.faces.mode()

    def set_faces(self, name: str) -> None:
        if not self.faces_available():
            raise LookupError("Faces to Highlight is not offered with the "
                              "current Resulting Object")
        self.faces.set_mode(name)

    def message(self) -> InterferenceMessage | None:
        """The open ``There are no interfering faces.`` box, if any."""
        dialog = _dialog_window()
        for window in _interference_windows():
            if dialog is not None and window.handle == dialog.handle:
                continue
            if window.rect.width < 600:
                return InterferenceMessage(self.op, window)
        return None

    def wait_message(self, timeout: float = 3.0) -> InterferenceMessage | None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = self.message()
            if found is not None:
                return found
            self.op.wait(0.2)
        return None
