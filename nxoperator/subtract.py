"""Objects for the NX 2606 **Subtract** (Boolean) dialog.

The module wraps the Subtract command (Home > Base > Subtract) as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    sub = op.open_subtract()
    sub.target.select_at(600, 700)       # target body
    sub.tool.select_at(950, 400)         # tool body
    sub.settings.keep_tool.set_checked(True)
    sub.settings.tolerance.set(0.02)
    sub.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen.

* **Target** / **Tool** - ``Select Body (n)`` rows with the viewport selection
  HUD.  Both pickers accept one body; the Tool picker can collect several
  tool bodies.  The HUD exposes a body filter dropdown
  (``Single Body`` / ``Feature Bodies`` / ``Bodies in Group``).
* **Settings** - ``Keep Target``, ``Keep Tool`` and ``Tolerance``
  (default ``0.010 mm``).  The group can be collapsed.
* **Footer** - ``Preview`` (checkbox), ``Show Result``, ``OK``, ``Apply``,
  ``Cancel``.
* **Title bar** - gear menu (Subtract (Less) / Subtract (More),
  Hide/Show Collapsed Groups, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help (F1)), Help and Close.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _CHECK_MARKS,
    _TrimPart,
    _canonical,
    _count_of,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "SubtractDialog",
    "SubtractSelection",
    "SubtractSettings",
    "SubtractCheck",
    "SubtractFold",
    "SubtractFooter",
    "SubtractDialogOptions",
    "SubtractHud",
    "SubtractFavoriteDialog",
    "SUBTRACT_BODY_FILTERS",
    "SUBTRACT_GEAR_ITEMS",
    "SUBTRACT_STYLES",
]

#: The items of the viewport body filter dropdown on Target / Tool.
SUBTRACT_BODY_FILTERS = ("Single Body", "Feature Bodies", "Bodies in Group")

#: The items of the title-bar gear menu, in NX 2606 order.
SUBTRACT_GEAR_ITEMS = (
    "Subtract (Less)",
    "Subtract (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

SUBTRACT_STYLES = ("Less", "More")


class SubtractSelection(_TrimPart):
    """A ``Select Body (n)`` row (Target is occurrence 0, Tool occurrence 1)."""

    def __init__(self, dialog: "SubtractDialog", occurrence: int) -> None:
        super().__init__(dialog)
        self.occurrence = occurrence
        self.label = "Select Body"
        self.prefix = "SelectBody"

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, index=self.occurrence,
                         lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return max(0, _count_of(self.row().text, self.prefix))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Activate this picker, click a body in the viewport and read the count."""
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        elif line.text.strip().startswith(("X ", "× ", "✕ ")):
            self.op.click(line.x + 3, self._row_y(line))
        else:
            self.op.click(self.window.rect.x + self.window.rect.width - 40,
                          self._row_y(line))
        self.op.wait(0.6)


class SubtractFold(TrimFold):
    """The collapsible Settings group."""

    _CHILD_LABELS = (
        "Keep Target",
        "Keep Tool",
        "Tolerance",
    )


class SubtractCheck(TrimCheck):
    """A Subtract checkbox whose tick is teal (unchecked fill is pale cyan)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if lines is not None:
            return super().line(lines=lines)
        for attempt in range(8):
            try:
                return super().line()
            except LookupError:
                if attempt == 7:
                    raise
                self.dialog.refresh()
                self.window = self.dialog.window
                self.op.wait(0.5)
        raise LookupError("checkbox label not found")

    def _point(self) -> tuple[int, int]:
        line = self.line()
        # OCR sometimes folds the checkbox glyph into the label line, which
        # shifts line.x.  The checkbox column is fixed in the docked dialog.
        return self.window.rect.x + 17, self.dialog._row_y(line)

    def checked(self) -> bool:
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return super().checked()
        cx, cy = self._point()
        hits = 0
        for y in range(cy - 6, cy + 7):
            for x in range(cx - 6, cx + 7):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 100 and g > 80 and b > 90 and b > r + 30:
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        x, y = self._point()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.45)


class SubtractSettings(_TrimPart):
    """Settings group: Keep Target, Keep Tool and Tolerance."""

    def __init__(self, dialog: "SubtractDialog") -> None:
        super().__init__(dialog)
        self.fold = SubtractFold(dialog, "Settings")
        self.keep_target = SubtractCheck(dialog, "Keep Target")
        self.keep_tool = SubtractCheck(dialog, "Keep Tool")
        self.tolerance = TrimValue(dialog, "Tolerance")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def toggle(self) -> None:
        self.fold.toggle()

    def available(self) -> bool:
        try:
            self.fold.header()
            return True
        except LookupError:
            return False


class SubtractFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _click_and_wait(self, label: str, *, closes: bool,
                        timeout: float = 60.0) -> None:
        line = self.find(label)
        point = line.center
        self.window.focus()
        self.op.click(*point)
        deadline = time.time() + timeout
        started = False
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if "Work in Progress" in titles:
                started = True
            if closes and "Subtract" not in titles:
                self.op.wait(0.6)
                return
            if not closes and not titles & {"Subtract", "Work in Progress"}:
                self.op.wait(0.6)
                return
            if not closes and started and "Work in Progress" not in titles:
                self.op.wait(0.6)
                return
            time.sleep(0.4)
        if closes:
            raise RuntimeError(
                "Subtract OK did not finish; windows: %s"
                % sorted(w.title for w in windows()
                         if w.process == "ugraf.exe"))

    def ok(self, *, timeout: float = 60.0) -> None:
        self._click_and_wait("OK", closes=True, timeout=timeout)

    def apply(self, *, timeout: float = 60.0) -> None:
        self._click_and_wait("Apply", closes=False, timeout=timeout)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe" and w.title.strip() == "Subtract"
                       for w in windows()):
                self.op.wait(0.5)
                return
            time.sleep(0.3)
        raise RuntimeError("Subtract Cancel did not close the dialog")


class SubtractFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class SubtractDialogOptions:
    """Title-bar gear menu and the Help / Close icons."""

    def __init__(self, dialog: "SubtractDialog") -> None:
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
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in SUBTRACT_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Subtract Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> SubtractFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(SubtractFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return SubtractFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> SubtractFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(SubtractFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return SubtractFavoriteDialog(self.dialog, win)

    def style(self) -> str:
        """Return ``"Less"`` or ``"More"`` from the dialog's visible controls."""
        self._rebind()
        style = "Less" if not self.dialog.settings.available() else "More"
        return style

    def set_style(self, style: str) -> None:
        match = _canonical(style, SUBTRACT_STYLES)
        if match is None:
            raise ValueError("unknown Subtract dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Subtract (%s)" % match)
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
            raise RuntimeError("Subtract dialog did not switch to %s" % match)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def _title_lines(self) -> list["OcrLine"]:
        self._rebind()
        rect = self.dialog.window.rect
        lines = self.dialog.read_lines()
        return [item for item in lines if item.y <= rect.y + 28
                and item.x > rect.x + rect.width // 2]

    def close_titlebar(self) -> None:
        line = next((item for item in sorted(self._title_lines(),
                                             key=lambda i: i.x)
                     if item.text.strip() in ("X", "x", "×", "✕", "✖")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 18, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def help_titlebar(self) -> None:
        line = next((item for item in self._title_lines()
                     if item.text.strip() in ("?", "？")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 42, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(1.0)

    def close(self) -> None:
        self.close_titlebar()


class SubtractHud:
    """The viewport selection HUD shown while a Target / Tool row is active."""

    FILTER_KEYS = {_label_key(name) for name in SUBTRACT_BODY_FILTERS}

    def __init__(self, dialog: "SubtractDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self, *, full_screen: bool = True) -> "OcrLine":
        lines = self.op.ocr(full_screen=full_screen)
        matches = [item for item in lines
                   if _label_key(item.text) in self.FILTER_KEYS]
        if not matches:
            raise LookupError("Subtract selection HUD not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def visible(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        line = self.line()
        return _canonical(line.text, SUBTRACT_BODY_FILTERS) or line.text.strip()

    def open_filter_menu(self) -> TrimMenu:
        line = self.line()
        point = line.center
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 60 <= item.x <= line.x + 320
                 and line.y + 8 <= item.y <= line.y + 240
                 and _label_key(item.text) in self.FILTER_KEYS]
        if not popup:
            raise LookupError("Subtract body filter menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_filter(self, name: str) -> None:
        match = _canonical(name, SUBTRACT_BODY_FILTERS)
        if match is None:
            raise ValueError("unknown Subtract body filter: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.6)

    def open_options(self) -> "SubtractOptionsDialog":
        """Open the ``...`` selection options dialog of the HUD."""
        line = self.line()
        y = line.y + max(4, line.height // 2)
        self.op.click(line.x + 205, y)
        self.op.wait(1.0)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return SubtractOptionsDialog(self, win)


class SubtractOptionsDialog:
    """The HUD ``...`` selection Options window."""

    def __init__(self, hud: SubtractHud, window: Window) -> None:
        self.hud = hud
        self.op = hud.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines() if line.text.strip()]

    def close(self) -> None:
        if not any(w.process == "ugraf.exe" and w.title.strip() == "Options"
                   for w in windows()):
            return
        try:
            line = self.op.find_ocr_line("Close", window=self.window,
                                         exact=True, timeout=1.5)
            self.op.click(*line.center)
        except LookupError:
            self.op.chord("escape")
        self.op.wait(0.6)
        self.op.wait(0.4)

    def set_tangent_angle(self, value: float | int | str) -> None:
        """Fill ``Tangent Angle (Degrees)`` (default 0.5000)."""
        line = next((item for item in self.lines()
                     if "Tangent Angle" in item.text), None)
        if line is None:
            raise LookupError("Tangent Angle row not found")
        self.window.focus()
        self.op.double_click(self.window.rect.x + 276,
                             self._row_y(line))
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.3)

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)


class SubtractDialog:
    """The whole NX Subtract dialog and its group objects."""

    TITLE = "Subtract"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.target = SubtractSelection(self, 0)
        self.tool = SubtractSelection(self, 1)
        self.settings = SubtractSettings(self)
        self.preview = SubtractCheck(self, "Preview")
        self.footer = SubtractFooter(self)
        self.dialog_options = SubtractDialogOptions(self)
        self.hud = SubtractHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "SubtractDialog":
        """Return the open Subtract dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Subtract")
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Subtract dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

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
            raise LookupError("Subtract label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def style(self) -> str:
        return self.dialog_options.style()

    def set_style(self, style: str) -> None:
        self.dialog_options.set_style(style)

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self) -> SubtractFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> SubtractFavoriteDialog:
        return self.dialog_options.save_favorite_as()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def expand_dialog(self) -> None:
        self.dialog_options.expand()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    # -------------------------------------------------------------- helpers
    def select_target(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.target.select_at(x, y, settle=settle)

    def select_tool(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.tool.select_at(x, y, settle=settle)

    def keep_target(self) -> bool:
        self.settings.expand()
        return self.settings.keep_target.checked()

    def keep_tool(self) -> bool:
        self.settings.expand()
        return self.settings.keep_tool.checked()

    def set_keep_target(self, state: bool) -> None:
        self.settings.expand()
        self.settings.keep_target.set_checked(state)

    def set_keep_tool(self, state: bool) -> None:
        self.settings.expand()
        self.settings.keep_tool.set_checked(state)

    def tolerance(self) -> float | None:
        self.settings.expand()
        return self.settings.tolerance.value()

    def set_tolerance(self, value: float | int | str) -> None:
        self.settings.expand()
        self.settings.tolerance.set(value)

    def preview_enabled(self) -> bool:
        return self.preview.checked()

    def toggle_preview(self) -> None:
        self.preview.toggle()

    def show_result(self) -> None:
        self.footer.show_result()

    def ok(self, *, timeout: float = 60.0) -> None:
        self.footer.ok(timeout=timeout)

    def apply(self, *, timeout: float = 60.0) -> None:
        self.footer.apply(timeout=timeout)

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
