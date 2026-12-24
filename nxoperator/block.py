"""Objects for the NX 2606 **Block** dialog.

The command is opened from Home > Base > Block or from the command search
(Ctrl+Space, ``Block``).  The module wraps the dialog as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    blk = op.open_block()
    blk.mode.set("Origin and Edge Lengths")
    blk.origin.set(0, 0, 0)               # Point dialog, WCS coordinates
    blk.dimensions.length.set(100)
    blk.dimensions.width.set(60)
    blk.dimensions.height.set(20)
    blk.boolean.set_mode("Unite")          # None / Unite / Subtract / Intersect
    blk.boolean.select_body_at(950, 530)
    blk.settings.expand()
    blk.settings.associative.set_checked(True)
    blk.settings.show_result.click()
    blk.footer.apply()
    blk.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Block``.

* **Mode** - ``Origin and Edge Lengths``, ``Two Points and Height`` and
  ``Two Diagonal Points`` (plus ``Show Shortcuts`` in the same dropdown).
* **Origin** - ``Specify Point`` row; its Point Dialog icon opens the standard
  NX **Point** window with the 15 point methods (Inferred Point, Cursor
  Location, Existing Point, ...) and XC/YC/ZC output coordinates.
* **Dimensions** - ``Length (XC)``, ``Width (YC)``, ``Height (ZC)`` in the
  Origin and Edge Lengths mode; ``Height (ZC)`` plus a second ``Specify Point``
  row (``Point XC, YC from Origin`` / ``Point XC, YC, ZC from Origin``) in the
  other two modes.
* **Boolean** - ``None`` / ``Unite`` / ``Subtract`` / ``Intersect``; a
  ``Select Body (n)`` row appears for the three boolean operations.
* **Settings** - ``Associative Origin`` (``Associative Origin and Offset`` in
  the two-point modes) and ``Show Result``.
* **Footer** - OK, Apply, Cancel.
* **Title bar** - gear menu (Block (Less) / block (More), Dialog Options,
  Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help (F1)),
  Help and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimChoice,
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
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
    "BLOCK_MODES",
    "BLOCK_BOOLEANS",
    "BLOCK_POINT_TYPES",
    "BLOCK_GEAR_ITEMS",
    "BlockDialog",
    "BlockMode",
    "BlockMenu",
    "BlockOrigin",
    "BlockPointRow",
    "BlockPointDialog",
    "BlockPointType",
    "BlockDimensions",
    "BlockBoolean",
    "BlockSettings",
    "BlockFooter",
    "BlockFold",
    "BlockFavoriteDialog",
    "BlockDialogOptions",
    "BlockSelection",
]

#: The modes offered by the top dropdown, in NX 2606 order.
BLOCK_MODES = ("Origin and Edge Lengths", "Two Points and Height",
               "Two Diagonal Points")

#: The Boolean dropdown values.
BLOCK_BOOLEANS = ("None", "Unite", "Subtract", "Intersect")

#: The Point dialog methods, in NX 2606 order.
BLOCK_POINT_TYPES = (
    "Inferred Point",
    "Cursor Location",
    "Existing Point",
    "End Point",
    "Control Point",
    "Intersection Point",
    "Arc/Ellipse/Sphere Center",
    "Angle on Arc/Ellipse",
    "Quadrant Point",
    "Point on Curve/Edge",
    "Point on Face",
    "Between Two Points",
    "Pole",
    "Spline Defining Point",
    "By Expression",
)

#: The rows of the title-bar gear menu.
BLOCK_GEAR_ITEMS = (
    "Block (Less)",
    "Block (More)",
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

_POINT_LABELS = ("Point XC, YC from Origin", "Point XC, YC, ZC from Origin",
                 "Point XC, YC, ZC from Origin")


class BlockMenu(TrimMenu):
    """A popup menu opened from the Block dialog."""


class BlockFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the Block gear menu."""

    def _field_line(self, label: str):
        wanted = _label_key(label)
        for attempt in range(6):
            lines = self.lines()
            matches = [item for item in lines
                       if _label_key(item.text) == wanted]
            if matches:
                return sorted(matches, key=lambda item: (item.y, item.x))[0]
            if attempt == 0:
                headers = [item for item in lines
                           if _label_key(item.text) == "favorite"]
                if headers:
                    self.window.focus()
                    self.op.click(*sorted(headers, key=lambda i: i.y)[0].center)
            self.op.wait(0.45)
        raise LookupError("favorite field %r not found" % label)

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
        self.window.focus()
        self.op.click(self.window.rect.x + 200,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(text)
        self.op.wait(0.2)

    def ok(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "ok":
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(1.0)
                return
        raise LookupError("Save Favorite As OK button not found")

    def cancel(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "cancel":
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(0.8)
                return
        raise LookupError("Save Favorite As Cancel button not found")


class BlockFold(TrimFold):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "BlockDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(item.y > header.y and item.y <= header.y + 170
                   and any(_label_key(item.text).startswith(key)
                           for key in keys)
                   and abs(item.x - header.x) < 160
                   for item in lines)


class BlockMode(_TrimPart):
    """The top dropdown (Origin and Edge Lengths / Two Points and ...)."""

    def _mode_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in BLOCK_MODES}
        matches = [item for item in source
                   if _label_key(item.text) in keys
                   or any(_label_key(item.text).startswith(key[:12])
                          for key in keys if len(key) >= 12)]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            # Fall back to the first line under the title bar.
            ordered = sorted(source, key=lambda item: (item.y, item.x))
            after_title = [item for item in ordered
                           if item.y > self.window.rect.y + 24]
            if not after_title:
                raise LookupError("Block mode row not found")
            return after_title[0]
        return matches[0]

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self._mode_line(lines=lines)

    def mode(self) -> str | None:
        line = self.line()
        canonical = _canonical(line.text, BLOCK_MODES)
        return canonical if canonical is not None else line.text.strip()

    def open_menu(self) -> BlockMenu:
        line = self.line()
        self.window.focus()
        self.op.click(int(line.center[0]) + 120, line.y + line.height // 2)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in BLOCK_MODES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and line.y - 8 <= item.y <= line.y + 240
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Block mode menu did not open")
        return BlockMenu(self.dialog, line.y, popup,
                         (self.window.rect.x + 36, self.window.rect.y + 12))

    def set_mode(self, mode: str) -> str:
        canonical = _canonical(str(mode), BLOCK_MODES)
        if canonical is None:
            raise ValueError("unknown Block mode: %r" % mode)
        if _label_key(self.line().text) == _label_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(1.0)
        self.dialog.refresh()
        return canonical

    set = set_mode

    def show_shortcuts(self) -> None:
        self.open_menu().choose("Show Shortcuts")
        self.op.wait(1.0)


class BlockPointType(_TrimPart):
    """The Point dialog method dropdown (``Inferred Point`` ...)."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in BLOCK_POINT_TYPES}
        matches = [item for item in source
                   if _label_key(item.text) in keys]
        if not matches:
            ordered = sorted(source, key=lambda item: (item.y, item.x))
            after_title = [item for item in ordered
                           if item.y > self.window.rect.y + 22]
            if not after_title:
                raise LookupError("Point method row not found")
            return after_title[0]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self) -> str | None:
        line = self._type_line()
        canonical = _canonical(line.text, BLOCK_POINT_TYPES)
        return canonical if canonical is not None else line.text.strip()

    def open_menu(self) -> TrimMenu:
        line = self._type_line()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 line.y + line.height // 2)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in BLOCK_POINT_TYPES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if self.window.rect.x - 20 <= item.x
                 <= self.window.rect.x + 330
                 and line.y - 4 <= item.y <= line.y + 420
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Point method menu did not open")
        return BlockMenu(self.dialog, line.y, popup, point)

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), BLOCK_POINT_TYPES)
        if canonical is None:
            raise ValueError("unknown point method: %r" % name)
        if _label_key(self._type_line().text) == _label_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(0.8)
        return canonical


class BlockPointDialog(_TrimPart):
    """The ``Point`` window opened from a ``Specify Point`` row."""

    TITLE = "Point"

    def __init__(self, dialog: "BlockDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window
        self.type = BlockPointType(self)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)
        self.window_obj = self.window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def read_lines(self) -> list["OcrLine"]:
        """OCR the Point window (used by the type dropdown helper)."""
        return self.lines()

    def value(self) -> dict[str, float | None]:
        """Read the visible XC / YC / ZC output coordinates."""
        lines = self.lines()
        result: dict[str, float | None] = {}
        for key, aliases in (("x", ("XC",)), ("y", ("YC",)),
                             ("z", ("ZC",))):
            hits = [item for item in lines
                    if _label_key(item.text) in {_label_key(a) for a in aliases}]
            if hits:
                label = sorted(hits, key=lambda i: i.y)[0]
                value = self._value_line(label, lines=lines, numeric=True)
                result[key] = _first_number(value.text) if value else None
            else:
                result[key] = None
        return result

    def set(self, x: float, y: float, z: float) -> None:
        """Switch to Cursor Location, type WCS XC/YC/ZC and press OK."""
        self.op.set_wcs_point(x, y, z, window=self.window)
        self.op.wait(1.0)
        self.dialog.refresh()

    def ok(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "ok":
                self.op.click(*line.center)
                self.op.wait(0.8)
                self.dialog.refresh()
                return
        raise LookupError("Point OK button not found")

    def cancel(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "cancel":
                self.op.click(*line.center)
                self.op.wait(0.8)
                self.dialog.refresh()
                return
        raise LookupError("Point Cancel button not found")


class BlockPointRow(_TrimPart):
    """A ``Specify Point`` row (Origin or the second point)."""

    def __init__(self, dialog: "BlockDialog", label: str = "Specify Point",
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self._group: str | None = None

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines,
                         contains=True)

    def group(self) -> str | None:
        """The point group label shown above the second point row."""
        lines = self.lines()
        row = self.line(lines=lines)
        for item in sorted(lines, key=lambda i: (i.y, i.x)):
            if item.y < row.y and item.y > row.y - 45:
                key = _label_key(item.text)
                if key.startswith("pointxcyc") or key.startswith("pointxcyczc"):
                    return item.text.strip()
        return None

    def activate(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def point_dialog(self) -> BlockPointDialog:
        """Open the Point dialog through the row's Point Dialog icon."""
        line = self.line()
        self.window.focus()
        # The "..." button beside Specify Point opens the Point dialog.
        self.op.click(self.window.rect.x + self.window.rect.width - 79,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        for _ in range(30):
            point = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == BlockPointDialog.TITLE), None)
            if point is not None:
                return BlockPointDialog(self.dialog, point)
            time.sleep(0.25)
        raise RuntimeError("Block %s: Point window did not appear"
                           % self.label)

    def set(self, x: float, y: float, z: float) -> None:
        point = self.point_dialog()
        point.set(x, y, z)
        self.op.wait(0.6)


class BlockOrigin(BlockPointRow):
    """The Origin ``Specify Point`` row."""

    def __init__(self, dialog: "BlockDialog") -> None:
        super().__init__(dialog, "Specify Point", occurrence=0)


class BlockDimensions:
    """Length / Width / Height rows (Height in every mode)."""

    def __init__(self, dialog: "BlockDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.length = TrimValue(dialog, "Length (XC)")
        self.width = TrimValue(dialog, "Width (YC)")
        self.height = TrimValue(dialog, "Height (ZC)")

    def values(self) -> dict[str, float | None]:
        def safe(field) -> float | None:
            try:
                return field.value()
            except LookupError:
                return None
        return {"length": safe(self.length), "width": safe(self.width),
                "height": safe(self.height)}


class BlockSelection(TrimSelection):
    """The ``Select Body (n)`` row shown by Boolean operations."""


class BlockBoolean:
    """The Boolean group: mode dropdown and the Select Body row."""

    def __init__(self, dialog: "BlockDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.choice = TrimChoice(dialog, "Boolean", BLOCK_BOOLEANS,
                                 occurrence=1)
        self.body = BlockSelection(dialog, "Select Body")

    def mode(self) -> str | None:
        return self.choice.mode()

    def set_mode(self, mode: str) -> str:
        canonical = _canonical(str(mode), BLOCK_BOOLEANS)
        if canonical is None:
            raise ValueError("unknown Block Boolean mode: %r" % mode)
        if canonical != self.mode():
            self.choice.set_mode(canonical)
            self.op.wait(0.8)
        return canonical

    set = set_mode

    def body_count(self) -> int:
        try:
            return self.body.count()
        except LookupError:
            return 0

    def select_body_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.body.select_at(x, y, settle=settle)

    def clear_body(self) -> None:
        try:
            self.body.clear()
        except LookupError:
            pass


class BlockSettings:
    """The Settings group: Associative Origin and Show Result."""

    def __init__(self, dialog: "BlockDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Settings",
            ("Associative Origin", "Associative Origin and Offset",
             "Show Result"))
        self.associative = TrimCheckAny(dialog, "Associative Origin")
        self.show_result = TrimRowButton(dialog, "Show Result")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def associative_label(self) -> str | None:
        try:
            return self.associative.line().text.strip()
        except LookupError:
            return None

    def associative_checked(self) -> bool | None:
        try:
            return self.associative.checked()
        except LookupError:
            return None

    def set_associative(self, checked: bool) -> None:
        self.fold.expand()
        self.associative.set_checked(checked)

    def check_result(self) -> None:
        self.fold.expand()
        self.show_result.click()


class TrimCheckAny(TrimCheck):
    """A checkbox whose label may have a mode-dependent suffix."""

    def __init__(self, dialog, label: str, **kwargs) -> None:
        kwargs.setdefault("contains", True)
        super().__init__(dialog, label, **kwargs)


class BlockFooter(TrimFooter):
    """Footer: OK, Apply, Cancel (no Preview check in this dialog)."""


class BlockDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> BlockMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in BLOCK_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "showshortcuts"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 330
                 and window.rect.y + 18 <= item.y <= window.rect.y + 320
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Block Dialog Options menu did not open")
        return BlockMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Block dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Block (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> BlockFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(BlockFavoriteDialog.TITLE, exact=True,
                                  timeout=3.0)
        return BlockFavoriteDialog(self.dialog, win)


class BlockDialog:
    """The whole NX Block dialog and its group objects."""

    TITLE = "Block"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.mode = BlockMode(self)
        self.origin = BlockOrigin(self)
        self.second_point = BlockPointRow(self, "Specify Point", occurrence=1)
        self.dimensions = BlockDimensions(self)
        self.boolean = BlockBoolean(self)
        self.settings = BlockSettings(self)
        self.footer = BlockFooter(self)
        self.dialog_options = BlockDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "BlockDialog":
        """Return the open Block dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for query in ("Block", "block"):
                try:
                    op.invoke_search_command(query)
                except Exception:
                    continue
                deadline = time.time() + max(timeout, 5.0)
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
                raise RuntimeError("Block dialog did not appear")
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
            raise LookupError("Block label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()
