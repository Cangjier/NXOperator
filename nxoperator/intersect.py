"""Objects for the NX 2606 **Intersect** (Boolean) dialog.

The module wraps the Intersect command (Home > Base > More > Intersect, also
available from Command Search as ``Intersect``) as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    inter = op.open_intersect()
    inter.target.select_at(600, 700)      # target body
    inter.tool.select_at(950, 400)        # tool body
    inter.settings.keep_tool.set_checked(True)
    inter.settings.tolerance.set(0.02)
    inter.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen and has the same layout as Subtract:

* **Target** / **Tool** - ``Select Body (n)`` rows with the viewport selection
  HUD.  Both pickers accept bodies; the Tool picker can collect several tool
  bodies.  The HUD exposes a body filter dropdown
  (``Single Body`` / ``Feature Bodies`` / ``Bodies in Group``).
* **Settings** - ``Keep Target``, ``Keep Tool`` and ``Tolerance``
  (default ``0.010 mm``).  The group can be collapsed.
* **Footer** - ``Preview`` (checkbox), ``Show Result``, ``OK``, ``Apply``,
  ``Cancel``.
* **Title bar** - gear menu (Intersect (Less) / Intersect (More),
  Hide/Show Collapsed Groups, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help (F1)), Help and Close.

The Intersect command creates the geometry common to the target and tool
bodies.  With Keep Target / Keep Tool off, both input bodies are consumed and
the result is a new single body.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .subtract import (
    SUBTRACT_BODY_FILTERS,
    SubtractCheck,
    SubtractDialog,
    SubtractDialogOptions,
    SubtractFavoriteDialog,
    SubtractFooter,
    SubtractHud,
    SubtractOptionsDialog,
    SubtractSelection,
    SubtractSettings,
)
from .trim import TrimFold, TrimMenu, TrimValue, _canonical, _label_key, _menu_key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "IntersectDialog",
    "IntersectSelection",
    "IntersectSettings",
    "IntersectCheck",
    "IntersectFold",
    "IntersectFooter",
    "IntersectDialogOptions",
    "IntersectHud",
    "IntersectOptionsDialog",
    "IntersectFavoriteDialog",
    "INTERSECT_BODY_FILTERS",
    "INTERSECT_GEAR_ITEMS",
    "INTERSECT_STYLES",
]

#: The items of the viewport body filter dropdown on Target / Tool.
INTERSECT_BODY_FILTERS = SUBTRACT_BODY_FILTERS

#: The items of the title-bar gear menu, in NX 2606 order.
INTERSECT_GEAR_ITEMS = (
    "Intersect (Less)",
    "Intersect (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

INTERSECT_STYLES = ("Less", "More")


class IntersectSelection(SubtractSelection):
    """A ``Select Body (n)`` row (Target is occurrence 0, Tool occurrence 1)."""


class IntersectFold(TrimFold):
    """The collapsible Settings group."""

    _CHILD_LABELS = (
        "Keep Target",
        "Keep Tool",
        "Tolerance",
    )


class IntersectCheck(SubtractCheck):
    """An Intersect checkbox whose tick is teal (unchecked fill is pale cyan)."""


class IntersectSettings(SubtractSettings):
    """Settings group: Keep Target, Keep Tool and Tolerance."""

    def __init__(self, dialog: "IntersectDialog") -> None:
        super().__init__(dialog)
        self.fold = IntersectFold(dialog, "Settings")
        self.keep_target = IntersectCheck(dialog, "Keep Target")
        self.keep_tool = IntersectCheck(dialog, "Keep Tool")


class IntersectFooter(SubtractFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _click_and_wait(self, label: str, *, closes: bool,
                        timeout: float = 60.0) -> None:
        line = self.find(label)
        point = line.center
        self.window.focus()
        self.op.click(*point)
        title = self.dialog.TITLE
        deadline = time.time() + timeout
        started = False
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if "Work in Progress" in titles:
                started = True
            if closes and title not in titles:
                self.op.wait(0.6)
                return
            if not closes and not titles & {title, "Work in Progress"}:
                self.op.wait(0.6)
                return
            if not closes and started and "Work in Progress" not in titles:
                self.op.wait(0.6)
                return
            time.sleep(0.4)
        if closes:
            raise RuntimeError(
                "%s OK did not finish; windows: %s"
                % (title, sorted(w.title for w in windows()
                                 if w.process == "ugraf.exe")))

    def ok(self, *, timeout: float = 60.0) -> None:
        self._click_and_wait("OK", closes=True, timeout=timeout)

    def apply(self, *, timeout: float = 60.0) -> None:
        self._click_and_wait("Apply", closes=False, timeout=timeout)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        title = self.dialog.TITLE
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe" and w.title.strip() == title
                       for w in windows()):
                self.op.wait(0.5)
                return
            time.sleep(0.3)
        raise RuntimeError("%s Cancel did not close the dialog" % title)


class IntersectFavoriteDialog(SubtractFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class IntersectOptionsDialog(SubtractOptionsDialog):
    """The HUD ``...`` selection Options window."""


class IntersectHud(SubtractHud):
    """The viewport selection HUD shown while a Target / Tool row is active."""

    def open_options(self) -> "IntersectOptionsDialog":
        """Open the ``...`` selection options dialog of the HUD."""
        line = self.line()
        y = line.y + max(4, line.height // 2)
        self.op.click(line.x + 205, y)
        self.op.wait(1.0)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return IntersectOptionsDialog(self, win)


class IntersectDialogOptions(SubtractDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in INTERSECT_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Intersect Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        """Return ``"Less"`` or ``"More"`` from the dialog's visible controls."""
        self._rebind()
        style = "Less" if not self.dialog.settings.available() else "More"
        return style

    def set_style(self, style: str) -> None:
        match = _canonical(style, INTERSECT_STYLES)
        if match is None:
            raise ValueError("unknown Intersect dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Intersect (%s)" % match)
        except LookupError:
            # The radio rows are grey and Windows OCR sometimes misses them.
            # They sit at fixed offsets below the gear button on NX 2606.
            window = self.dialog.window
            y = window.rect.y + (44 if match == "Less" else 60)
            self.op.click(window.rect.x + 92, y)
            menu._open = False
        self.op.wait(0.8)
        const = self.dialog.settings.available() if match == "More" else True
        if not const:
            raise RuntimeError("Intersect dialog did not switch to %s" % match)

    def save_favorite(self) -> IntersectFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(IntersectFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return IntersectFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> IntersectFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(IntersectFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return IntersectFavoriteDialog(self.dialog, win)


class IntersectDialog(SubtractDialog):
    """The whole NX Intersect dialog and its group objects."""

    TITLE = "Intersect"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.target = IntersectSelection(self, 0)
        self.tool = IntersectSelection(self, 1)
        self.settings = IntersectSettings(self)
        self.preview = IntersectCheck(self, "Preview")
        self.footer = IntersectFooter(self)
        self.dialog_options = IntersectDialogOptions(self)
        self.hud = IntersectHud(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "IntersectDialog":
        """Return the open Intersect dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Intersect")
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Intersect dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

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
            raise LookupError("Intersect label %r not found" % needle)
        return matches[index]
