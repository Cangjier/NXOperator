"""Objects for the NX 2606 **Sew** dialog.

The command is opened from Surface > Combine > Sew, or from the command
search (Ctrl+Space, ``Sew``).  The module wraps the dialog as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    sew = op.open_sew()
    sew.type.set_type("Sheet")          # Sheet / Solid
    sew.target.select_at(1005, 565)     # Select Sheet Body (n)
    sew.tool.select_at(955, 625)        # one or more tool sheet bodies
    sew.settings.expand()
    sew.settings.keep_target.set_checked(True)
    sew.settings.body_type.set_mode("Sheet")
    sew.settings.tolerance.set(0.02)
    sew.sheet_boundaries.expand()
    sew.sheet_boundaries.set_display("Temporary")
    sew.footer.toggle_preview()
    sew.footer.apply()
    sew.footer.ok()

    # Type = Solid: face rows, Search Common Faces, Tolerance only
    sew.type.set_type("Solid")
    sew.target.select_at(1005, 565)
    sew.tool.select_at(955, 625)
    sew.common_faces.click()
    sew.settings.set_tolerance(0.01)
    sew.footer.ok()

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Sew``.

* **Type** - ``Sheet`` and ``Solid`` plus the ``Show Shortcuts`` /
  ``Hide Shortcuts`` item of the arrow menu.  ``Sheet`` sews sheet bodies into
  one sheet (or, with Body Type Solid, into a closed solid); ``Solid`` sews
  the faces of solid bodies.
* **Target** / **Tool** - ``Select Sheet Body (n)`` (Sheet) or
  ``Select Face (n)`` (Solid) rows.  In Sheet type both rows carry the
  viewport rule HUD ``Single Body`` with its ``...`` Options window
  (``Chain Between``, ``Tangent Angle (Degrees)``).
* **Sheet Boundaries** (Sheet only) - ``Boundary Display``
  (None / Temporary / Persistent).
* **Settings** - ``Keep Target``, ``Keep Tool``, ``Optimize Faces``,
  ``Check Tangency``, ``Body Type`` (Solid / Sheet) and ``Tolerance``; the
  Solid type of the command only exposes ``Tolerance``.
* **Search Common Faces** (Solid only) - the button under the Tool row.
* **Footer** - Preview (Sheet only), Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Sew Less / More, collapsed groups, favorites,
  collapse / expand, Reset, Help) and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "SEW_TYPES",
    "SEW_BOUNDARY_DISPLAYS",
    "SEW_BODY_TYPES",
    "SEW_RULES",
    "SEW_GEAR_ITEMS",
    "SEW_DIALOG_KEYS",
    "SewDialog",
    "SewType",
    "SewSelection",
    "SewHud",
    "SewHudOptions",
    "SewMenu",
    "SewFold",
    "SewSheetBoundaries",
    "SewSettings",
    "SewCheck",
    "SewFooter",
    "SewDialogOptions",
]

#: The top Type dropdown of the Sew dialog.
SEW_TYPES = ("Sheet", "Solid")

#: Sheet Boundaries > Boundary Display dropdown.
SEW_BOUNDARY_DISPLAYS = ("None", "Temporary", "Persistent")

#: Settings > Body Type dropdown (Sheet type only).
SEW_BODY_TYPES = ("Solid", "Sheet")

#: The single viewport selection rule of the Sheet type.
SEW_RULES = ("Single Body",)

#: The items of the title-bar gear menu, in NX 2606 order (expanded form).
SEW_GEAR_ITEMS = (
    "Sew (Less)",
    "Sew (More)",
    "Show Collapsed Groups",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Expand Dialog",
    "Reset",
    "Help (F1)",
)

#: Lower-case menu keys accepted from the gear OCR.
SEW_DIALOG_KEYS = {
    "sew(less)", "sew(more)",
    "hidecollapsedgroups", "showcollapsedgroups",
    "savefavorite", "savefavoriteas",
    "collapsedialog", "expanddialog",
    "reset", "help", "help(f1)",
}


def _selection_prefix(text: str) -> str:
    """Return the count prefix (``SelectSheetBody`` / ``SelectFace``)."""
    compact = _label_key(text)
    if "selectsheetbody" in compact:
        return "SelectSheetBody"
    if "selectface" in compact:
        return "SelectFace"
    return ""


class SewMenu(TrimMenu):
    """A popup menu opened from the Sew dialog."""


class SewFold(_TrimPart):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "SewDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog)
        self.label = label
        self.children = tuple(children)

    def header(self, *, lines: Sequence["OcrLine"] | None = None):
        return self.find(self.label, exact=True, lines=lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(
            item.y > header.y and item.y <= header.y + 320
            and any(_label_key(item.text).startswith(key) for key in keys)
            and abs(item.x - header.x) < 180
            for item in lines
        )

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class SewCheck(TrimCheck):
    """A Sew checkbox read from the check-box fill, not the row border.

    NX draws a Sew checkbox as a plain white square with a grey outline when
    clear and as a mint/teal square with a white tick when checked.  The
    shared :class:`TrimCheck` heuristic counts the blue-grey outline as a
    check and reports every checkbox as checked, so the interior of the box
    is sampled here for the checked fill (green minus red >= 25).
    """

    def checked(self) -> bool:
        line = self.line()
        shot = self.op.screenshot(window=self.window)
        rect = shot.rect
        hits = 0
        for y in range(line.y + 2, line.y + 9):
            for x in range(line.x - 14, line.x - 3):
                try:
                    r, g, b = shot.pixel(x - rect.x, y - rect.y)
                except Exception:
                    continue
                if g - r >= 25 and g >= 170 and b >= 160:
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(line.x - 9, line.y + 5)
        # The rollover description of Optimize Faces covers the rows below
        # it; move the pointer off the dialog so the OCR sees the real rows.
        self.op.move(900, 700)
        self.op.wait(0.45)


class SewType(_TrimPart):
    """The top Type dropdown: ``Sheet`` / ``Solid`` plus shortcuts."""

    def _type_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in SEW_TYPES}
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 70
                   and _label_key(item.text) in keys]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def mode(self) -> str | None:
        line = self._type_line()
        if line is None:
            return None
        return _canonical(line.text, SEW_TYPES) or line.text.strip()

    def shortcuts_shown(self) -> bool:
        if self.dialog.dialog_options.collapsed():
            return False
        return self._type_line() is None

    def open_menu(self) -> SewMenu:
        self.refresh()
        self.window.focus()
        if self.dialog.dialog_options.collapsed():
            self.dialog.dialog_options.expand()
            self.refresh()
        line = self._type_line()
        rect = self.window.rect
        if line is not None:
            row_top = line.y
            row_y = self._row_y(line)
            point = (rect.x + rect.width - 25, row_y)
            y_span = 380
        else:
            row_top = rect.y + 40
            row_y = rect.y + 50
            point = (rect.x + rect.width - 20, row_y)
            # With shortcut icons the dropdown is taller (Hide Shortcuts at
            # the bottom) and reaches ~455 px below the top of the dialog.
            y_span = 470
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(row_top, y_offset=8, y_span=y_span,
                                  left=rect.x - 40, right=rect.x + 250)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(row_top, y_offset=8, y_span=y_span,
                                      left=rect.x - 40, right=rect.x + 250)
        if not popup:
            raise LookupError("Sew Type menu did not open")
        return SewMenu(self.dialog, row_top, popup, point)

    def _shortcuts_item(self, menu: SewMenu) -> str:
        keys = {_menu_key(item) for item in menu.items}
        if _menu_key("Show Shortcuts") in keys:
            return "Show Shortcuts"
        if _menu_key("Hide Shortcuts") in keys:
            return "Hide Shortcuts"
        raise LookupError("Shortcuts item not found; visible items: %s"
                          % ", ".join(menu.items)[:200])

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        menu.choose(self._shortcuts_item(menu))
        self.op.wait(0.8)
        self.dialog.refresh()

    def set_type(self, name: str) -> None:
        match = _canonical(name, SEW_TYPES)
        if match is None:
            raise ValueError("unknown Sew type: %r" % name)
        if self.mode() == match and not self.shortcuts_shown():
            return
        if self.shortcuts_shown():
            # Shortcut icons hide the type text: hide them from the arrow menu.
            rect = self.window.rect
            self.window.focus()
            self.op.click(rect.x + rect.width - 20, rect.y + 50)
            self.op.wait(0.8)
            self.op.move(900, 950)
            self.op.wait(0.3)
            full = self.op.ocr(full_screen=True)
            hide = next((item for item in full
                         if _menu_key(item.text) == _menu_key("Hide Shortcuts")
                         and item.x > rect.x - 60), None)
            if hide is not None:
                self.op.click(*hide.center)
                self.op.wait(0.7)
        self.open_menu().choose(match)
        self.op.wait(1.0)
        self.dialog.refresh()

    set = set_type


class SewHudOptions(_TrimPart):
    """The ``...`` options window of the selection HUD.

    NX titles this small window ``Options``; it holds ``Chain Between`` and
    ``Tangent Angle (Degrees)`` plus a ``Close`` button.
    """

    TITLE = "Options"

    def __init__(self, dialog: "SewDialog") -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def chain_between_checked(self) -> bool:
        return self._checkbox_checked(self.find("Chain Between"))

    def toggle_chain_between(self) -> None:
        line = self.find("Chain Between")
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.4)

    def tangent_angle(self) -> float | None:
        line = self.find("Tangent Angle (Degrees)", contains=True)
        value = self._value_line(line, numeric=True)
        if value is None:
            return None
        text = re.sub(r"[^0-9.\-]", "", value.text)
        try:
            return float(text)
        except ValueError:
            return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self.find("Tangent Angle (Degrees)", contains=True)
        value_line = self._value_line(line, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(line.x + 180), self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value)

    def close(self) -> None:
        line = self.find("Close")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def __enter__(self) -> "SewHudOptions":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()


class SewHud:
    """The viewport selection rule (``Single Body``) and its ``...`` options."""

    def __init__(self, dialog: "SewDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        for item in self.op.ocr(full_screen=True):
            if _label_key(item.text) in {_label_key(name) for name in SEW_RULES}:
                return item
        return None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, SEW_RULES)
        if canonical is None:
            raise ValueError("unknown Sew selection rule: %r" % rule)
        current = self._rule_line()
        if current is None:
            raise LookupError("Sew selection HUD is not visible")
        if _label_key(current.text) == _label_key(canonical):
            return canonical
        self.op.click(current.x + 122, current.y + current.height // 2)
        self.op.wait(0.7)
        full = self.op.ocr(full_screen=True)
        wanted = _label_key(canonical)
        matches = [item for item in full
                   if _label_key(item.text) == wanted
                   and item.y > current.y + 12]
        if matches:
            self.op.click(*sorted(matches, key=lambda item: (item.y, item.x))[0].center)
        else:
            index = list(SEW_RULES).index(canonical)
            self.op.click(900, 247 + index * 22)
        self.op.wait(0.6)
        self.dialog.refresh()
        return canonical

    def options(self) -> SewHudOptions:
        """Open the HUD ``...`` Options window."""
        line = self._rule_line()
        if line is None:
            raise LookupError("Sew selection HUD is not visible")
        self.op.click(line.x + 172, line.y + line.height // 2)
        self.op.wait(1.0)
        return SewHudOptions(self.dialog)


class SewSelection(TrimSelection):
    """A ``Select Sheet Body`` / ``Select Face`` row, addressed by occurrence.

    Index 0 is Target, index 1 is Tool.  The label (and the count prefix)
    follows the current Type: ``Select Sheet Body (n)`` in Sheet type and
    ``Select Face (n)`` in Solid type.
    """

    def __init__(self, dialog: "SewDialog", index: int, name: str) -> None:
        super().__init__(dialog, "Select Sheet Body")
        self.index = index
        self.name = name
        self.hud = SewHud(dialog)

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if _selection_prefix(item.text) != ""
                   and "searchcommonfaces" not in _label_key(item.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.index:
            raise LookupError("Sew %s row %d not found" % (self.name, self.index))
        return matches[self.index]

    def label_text(self) -> str:
        text = self.row().text
        if "selectsheetbody" in _label_key(text):
            return "Select Sheet Body"
        return "Select Face"

    def count(self) -> int:
        row = self.row()
        prefix = _selection_prefix(row.text)
        if prefix == "":
            return 0
        return max(0, _count_of(row.text, prefix))

    def row_count(self) -> int:
        """Number of selection rows visible (2 for Sew)."""
        return len([item for item in self.lines()
                    if _selection_prefix(item.text) != ""])


class SewSheetBoundaries:
    """The ``Sheet Boundaries`` group (Sheet type only)."""

    def __init__(self, dialog: "SewDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = SewFold(dialog, "Sheet Boundaries", ("Boundary Display",))
        self.boundary_display = TrimChoice(
            dialog, "Boundary Display", SEW_BOUNDARY_DISPLAYS)

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def display(self) -> str | None:
        self.fold.expand()
        return self.boundary_display.mode()

    def set_display(self, name: str) -> None:
        self.fold.expand()
        self.boundary_display.set_mode(name)


class SewSettings:
    """The ``Settings`` group: keep flags, Optimize Faces, tangency, body
    type and Tolerance (the Solid type exposes Tolerance only)."""

    def __init__(self, dialog: "SewDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = SewFold(
            dialog, "Settings",
            ("Keep Target", "Keep Tool", "Optimize Faces", "Check Tangency",
             "Body Type", "Tolerance"))
        self.keep_target = SewCheck(dialog, "Keep Target")
        self.keep_tool = SewCheck(dialog, "Keep Tool")
        self.optimize_faces = SewCheck(dialog, "Optimize Faces")
        self.check_tangency = SewCheck(dialog, "Check Tangency")
        self.body_type = TrimChoice(dialog, "Body Type", SEW_BODY_TYPES)
        self.tolerance = TrimValue(dialog, "Tolerance")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def tolerance_value(self) -> float | None:
        self.fold.expand()
        return self.tolerance.value()

    def set_tolerance(self, value: float | int | str) -> None:
        self.fold.expand()
        self.tolerance.set(value)

    def body_type_value(self) -> str | None:
        self.fold.expand()
        try:
            return self.body_type.mode()
        except LookupError:
            return None

    def set_body_type(self, name: str) -> None:
        self.fold.expand()
        self.body_type.set_mode(name)

    def _flag(self, name: str) -> bool | None:
        self.fold.expand()
        check = getattr(self, name)
        try:
            return check.checked()
        except LookupError:
            return None

    def _set_flag(self, name: str, state: bool) -> None:
        self.fold.expand()
        getattr(self, name).set_checked(state)

    def values(self) -> dict:
        self.fold.expand()
        return {
            "keep_target": self._flag("keep_target"),
            "keep_tool": self._flag("keep_tool"),
            "optimize_faces": self._flag("optimize_faces"),
            "check_tangency": self._flag("check_tangency"),
            "body_type": self.body_type_value(),
            "tolerance": self.tolerance.value(),
        }


class SewFooter(TrimFooter):
    """Footer: Preview (Sheet only), Show Result, OK, Apply, Cancel."""

    def _preview_line(self):
        return self.find("Preview")

    def preview_enabled(self) -> bool | None:
        """Read the Preview checkbox; ``None`` when it is not offered.

        The Solid type of the command has no Preview checkbox.  NX renders an
        unchecked Preview box with a light green fill; the shared pixel
        heuristic mistakes that fill for a checked box.  A checked box carries
        a dark teal check stroke, so look for dark teal pixels inside the box.
        """
        try:
            line = self._preview_line()
        except LookupError:
            return None
        shot = self.op.screenshot(window=self.window)
        rect = shot.rect
        x0 = max(rect.x, line.x - 20)
        x1 = min(rect.x + rect.width - 1, line.x - 2)
        y0 = max(rect.y, line.y - 3)
        y1 = min(rect.y + rect.height - 1, line.y + line.height)
        hits = 0
        for y in range(y0, y1, 1):
            for x in range(x0, x1, 1):
                r, g, b = shot.pixel(x - rect.x, y - rect.y)
                if g > 110 and r < 200 and (b - r > 45 or g - r > 45):
                    hits += 1
        return hits >= 3

    def toggle_preview(self) -> None:
        line = self._preview_line()
        x, y = line.x - 8, line.y + 5
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.5)

    def _wait_idle(self, timeout: float = 40.0) -> None:
        start = time.time()
        deadline = start + timeout
        seen_busy = False
        self.op.wait(1.0)
        while time.time() < deadline:
            busy = any(w.process == "ugraf.exe"
                       and w.title.strip() == "Work in Progress"
                       for w in windows())
            if busy:
                seen_busy = True
            elif seen_busy or time.time() - start > 8.0:
                break
            self.op.wait(0.5)
        self.op.wait(0.8)

    def apply(self) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self._wait_idle()

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self._wait_idle()
        self.op.wait(0.6)


class SewDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, style, Reset / Help / Close icons."""

    def open_menu(self) -> SewMenu:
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
                 if window.rect.x - 60 <= item.x <= window.rect.x + 220
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and (_label_key(item.text) in SEW_DIALOG_KEYS
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Sew Dialog Options menu did not open")
        return SewMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        if self.collapsed():
            self.expand()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if ("settings" in keys or "keeptarget" in keys) else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Sew dialog style: %r" % style)
        self.open_menu().choose("Sew (%s)" % match)
        self.op.wait(1.0)
        self.dialog.refresh()

    def expand(self) -> None:
        if not self.collapsed():
            return
        menu = self.open_menu()
        try:
            menu.choose("Expand Dialog")
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(1.0)
        self.dialog.refresh()

    def save_favorite(self) -> TrimFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window("Save Favorite As", exact=True,
                                      timeout=1.5)
        except LookupError:
            return None
        return TrimFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> TrimFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window("Save Favorite As", exact=True, timeout=3.0)
        return TrimFavoriteDialog(self.dialog, win)

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.2)

    def close(self) -> None:
        window = self.dialog.window
        self.op.click(window.rect.x + 297, window.rect.y + 12)
        self.op.wait(0.8)


class SewDialog:
    """The whole NX Sew dialog and its group objects."""

    TITLE = "Sew"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = SewType(self)
        self.hud = SewHud(self)
        self.target = SewSelection(self, 0, "target")
        self.tool = SewSelection(self, 1, "tool")
        self.sheet_boundaries = SewSheetBoundaries(self)
        self.settings = SewSettings(self)
        self.common_faces = TrimRowButton(self, "Search Common Faces")
        self.footer = SewFooter(self)
        self.dialog_options = SewDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "SewDialog":
        """Return the open Sew dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for query in ("Sew", "Sew Body"):
                try:
                    op.invoke_search_command(query)
                except Exception:
                    continue
                deadline = time.time() + max(timeout, 8.0)
                while time.time() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.25)
                if existing is not None:
                    break
            if existing is None:
                raise RuntimeError("Sew dialog did not appear")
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

    def set_type(self, name: str) -> None:
        self.type.set_type(name)

    def is_sheet(self) -> bool:
        return self.type.mode() == "Sheet"

    def is_solid(self) -> bool:
        return self.type.mode() == "Solid"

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
            raise LookupError("Sew label %r not found" % needle)
        return matches[index]
