"""Objects for the NX 2606 **Resize Blend** dialog.

The command is reached from Home > Synchronous Modeling > Resize Blend.  The
returned :class:`ResizeBlendDialog` wraps the real UI controls as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    rb = op.open_resize_blend()
    rb.face.set_rule("Single Face")      # Single Face / Connected Blend Faces / All Blend Faces
    rb.face.select_at(380, 740)          # Select Blend Face (n)
    rb.face.find_clone.set_checked(True)
    rb.face.show_found()                 # Found / Settings / Reference
    rb.radius.set(8)                     # Radius (mm)
    rb.footer.apply()                    # keeps the dialog open
    rb.footer.ok()                       # applies and closes

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Face** - ``Select Blend Face (n)``, the viewport rule HUD
  (``Single Face`` / ``Connected Blend Faces`` / ``All Blend Faces``), the HUD
  ``...`` Options window (``Chain Between`` / ``Tangent Angle (Degrees)``),
  ``Find Clone`` and the ``Found`` list.
* **Radius** - numeric field in millimetres and the floating quick-edit Radius
  popup shown next to a picked blend face.
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Resize Blend (Less)/(More), Save Favorite, Save
  Favorite As..., Collapse Dialog, Reset, Help).
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .replace_face import ReplaceFaceHudOptions
from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _TrimPart,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "RESIZE_BLEND_TITLE",
    "RESIZE_BLEND_FACE_RULES",
    "RESIZE_BLEND_TABS",
    "RESIZE_BLEND_FOUND_KINDS",
    "RESIZE_BLEND_GEAR_ITEMS",
    "ResizeBlendMenu",
    "ResizeBlendHud",
    "ResizeBlendHudOptions",
    "ResizeBlendFace",
    "ResizeBlendRadius",
    "ResizeBlendQuickEdit",
    "ResizeBlendDialogOptions",
    "ResizeBlendDialog",
]

RESIZE_BLEND_TITLE = "Resize Blend"

#: The viewport rule dropdown of the face-selection HUD.
RESIZE_BLEND_FACE_RULES = (
    "Single Face",
    "Connected Blend Faces",
    "All Blend Faces",
)

#: Face-group tabs (the Settings tab is empty for Resize Blend).
RESIZE_BLEND_TABS = ("Found", "Settings", "Reference")

#: A geometrically identical blend face reported in the Found list.
RESIZE_BLEND_FOUND_KINDS = ("Exact Match",)

RESIZE_BLEND_GEAR_ITEMS = (
    "Dialog Options",
    "Resize Blend (Less)",
    "Resize Blend (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
    "Help (F1)",
)


def _now() -> float:
    return time.time()


def _count(text: str, prefix: str) -> int:
    label = _label_key(text)
    match = re.search(re.escape(_label_key(prefix)) + r"\((\d+)\)", label)
    return int(match.group(1)) if match else 0


def _menu_key(text: str) -> str:
    return "".join(text.split()).lower()


class ResizeBlendMenu(TrimMenu):
    """A popup menu opened from the Resize Blend dialog."""


class ResizeBlendHud:
    """The viewport face-rule HUD shown while the Pick row is active."""

    FILTER_KEYS = {_label_key(name) for name in RESIZE_BLEND_FACE_RULES}

    def __init__(self, dialog: "ResizeBlendDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if _label_key(item.text) in self.FILTER_KEYS]
        if not matches:
            raise LookupError("Resize Blend selection HUD is not visible")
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
        return line.text.strip()

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def open_filter_menu(self) -> ResizeBlendMenu:
        line = self.line()
        point = (line.x + 150, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 40 <= item.x <= line.x + 300
                 and line.y + 8 <= item.y <= line.y + 260
                 and _label_key(item.text) in self.FILTER_KEYS]
        if not popup:
            raise LookupError("Resize Blend face-rule menu did not open")
        return ResizeBlendMenu(self.dialog, line.y, popup, point)

    def set_filter(self, name: str) -> None:
        wanted = _label_key(name)
        match = next((item for item in RESIZE_BLEND_FACE_RULES
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown Resize Blend face rule: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.7)

    def open_options(self) -> "ResizeBlendHudOptions":
        line = self.line()
        point = (line.x + 189, self._row_y(line))
        self.op.click(*point)
        self.op.wait(1.0)
        return ResizeBlendHudOptions(self.dialog)


class ResizeBlendHudOptions(ReplaceFaceHudOptions):
    """The ``...`` Options window of the face-selection HUD."""

    TITLE = "Options"


class ResizeBlendFace(_TrimPart):
    """The Face group: selection row, HUD, Find Clone and Found list."""

    def __init__(self, dialog: "ResizeBlendDialog") -> None:
        super().__init__(dialog)
        self.find_clone = TrimCheck(dialog, "Find Clone")

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Select Blend Face", contains=True, lines=lines)

    def count(self) -> int:
        return _count(self.row().text, "Select Blend Face")

    def activate(self) -> None:
        self.window.focus()
        self.op.click(*self.row().center)
        self.op.wait(0.5)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Click a viewport point to select a blend face; returns the count."""
        self.op.click(x, y)
        self.op.wait(settle)
        count = self.count()
        if count == 0:
            self.op.wait(0.6)
            count = self.count()
        return count

    def select_all(self, *, settle: float = 1.0) -> int:
        """Use the viewport Select All shortcut for the active Pick row."""
        self.window.focus()
        self.op.chord("ctrl+a")
        self.op.wait(settle)
        return self.count()

    # ---------------------------------------------------------- face-rule HUD
    def hud(self) -> ResizeBlendHud:
        return ResizeBlendHud(self.dialog)

    def rule(self) -> str | None:
        try:
            return self.hud().current()
        except LookupError:
            self.activate()
            self.op.wait(0.5)
            return self.hud().current()

    def set_rule(self, name: str) -> None:
        try:
            self.hud().set_filter(name)
        except LookupError:
            self.activate()
            self.op.wait(0.5)
            self.hud().set_filter(name)

    def selection_options(self) -> "ResizeBlendHudOptions":
        return self.hud().open_options()

    # ------------------------------------------------------------- Found tabs
    def _tabs(self) -> list["OcrLine"]:
        radius = self.find("Radius", index=1)
        return [item for item in self.lines()
                if item.text.strip() in RESIZE_BLEND_TABS
                and item.y < radius.y]

    def show_tab(self, name: str) -> None:
        tabs = [item for item in self._tabs() if item.text.strip() == name]
        if not tabs:
            raise LookupError("Resize Blend tab %r not found" % name)
        line = sorted(tabs, key=lambda item: item.y)[0]
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def show_found(self) -> None:
        self.show_tab("Found")

    def show_settings(self) -> None:
        self.show_tab("Settings")

    def show_reference(self) -> None:
        self.show_tab("Reference")

    def found_items(self) -> list[str]:
        """Return the visible rows in the Found tab (for example Exact Match)."""
        self.show_found()
        lines = self.lines()
        tabs = [item for item in lines
                if item.text.strip() in RESIZE_BLEND_TABS]
        radius = next((item for item in lines
                       if item.text.strip() == "Radius" and item.y > 250), None)
        if not tabs or radius is None:
            return []
        top = min(item.y for item in tabs)
        return [item.text.strip() for item in sorted(lines, key=lambda item: item.y)
                if top + 8 < item.y < radius.y - 8
                and item.text.strip()
                and item.text.strip() not in RESIZE_BLEND_TABS]

    def focus_found(self, index: int = 0, *, settle: float = 0.8) -> None:
        """Focus a Found row, which highlights that clone in the viewport."""
        self.show_found()
        wanted = self.found_items()[index]
        line = next(item for item in self.lines()
                    if item.text.strip() == wanted)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class ResizeBlendRadius(TrimValue):
    """The Radius group field (the second ``Radius`` label below the header)."""

    def __init__(self, dialog: "ResizeBlendDialog") -> None:
        super().__init__(dialog, "Radius", occurrence=1)

    def unit(self) -> str | None:
        lines = self.lines()
        label = self.line(lines=lines)
        values = [item.text.strip() for item in self._same_row(label, lines=lines)]
        for text in values:
            if text in ("mm", "in", "inch", "deg"):
                return text
        return None


class ResizeBlendQuickEdit:
    """The floating ``Radius`` popup shown near a picked blend face."""

    def __init__(self, dialog: "ResizeBlendDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lines(self) -> list["OcrLine"]:
        self.dialog.refresh()
        full = self.op.ocr(full_screen=True)
        return [line for line in full
                if line.x < self.dialog.window.rect.x - 20
                and _label_key(line.text).startswith("radius")]

    def _value_line(self) -> "OcrLine | None":
        lines = self.lines()
        if not lines:
            return None
        label = sorted(lines, key=lambda item: (item.y, item.x))[0]
        patch = self.op.ocr(region=(
            label.x + label.width - 4, label.y - 6,
            max(80, 180), label.height + 12))
        numbers = [item for item in patch if re.search(r"\d", item.text)]
        if not numbers:
            return None
        return sorted(numbers, key=lambda item: (item.y, item.x))[0]

    def visible(self) -> bool:
        return self._value_line() is not None

    def value(self) -> str | None:
        line = self._value_line()
        return line.text.strip() if line is not None else None

    def set(self, value: float | int | str) -> None:
        target = self._value_line()
        if target is None:
            raise LookupError("floating Radius quick edit not found")
        self.op.double_click(*target.center)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.6)


class ResizeBlendDialogOptions(TrimDialogOptions):
    """Title-bar gear menu (style, favorites, collapse, reset, help)."""

    def open_menu(self) -> ResizeBlendMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        known = {_label_key(name) for name in RESIZE_BLEND_GEAR_ITEMS}
        known.update({"dialogoptions", "resizeblend(less)", "resizeblend(more)",
                      "hidecollapsedgroups", "showcollapsedgroups",
                      "savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})

        def collect() -> list["OcrLine"]:
            full = self.op.ocr(full_screen=True)
            return [item for item in full
                    if window.rect.x - 60 <= item.x <= window.rect.x + 250
                    and window.rect.y + 20 <= item.y <= window.rect.y + 400
                    and _label_key(item.text) in known]

        popup = collect()
        if not popup:
            raise LookupError("Resize Blend Dialog Options menu did not open")
        if not any(_menu_key(item.text).startswith("resizeblend(")
                   for item in popup):
            header = next((item for item in popup
                           if _label_key(item.text) == "dialogoptions"), None)
            if header is not None:
                # Dialog Options is a submenu header; hovering reveals
                # Resize Blend (Less)/(More).  The three-dot menu and OCR
                # sometimes keep only one of the two lists visible.
                self.op.move(header.center[0] + 6, header.center[1])
                self.op.wait(0.9)
                self.op.move(900, 950)
                self.op.wait(0.3)
                extra = collect()
                keys = {_menu_key(item.text) for item in popup}
                popup.extend(item for item in extra
                             if _menu_key(item.text) not in keys)
        if not popup:
            raise LookupError("Resize Blend Dialog Options menu did not open")
        return ResizeBlendMenu(self.dialog, window.rect.y, popup, point)

    def set_style(self, style: str) -> None:
        wanted = ("Resize Blend (Less)" if style.lower() == "less"
                  else "Resize Blend (More)")
        menu = self.open_menu()
        if wanted.lower() in {item.lower() for item in menu.items}:
            menu.choose(wanted)
            self.op.wait(0.8)
            return
        menu.close()
        raise LookupError("Resize Blend style item %r not found" % wanted)

    def close(self) -> None:
        self.close_titlebar()

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)


class ResizeBlendDialog:
    """The whole NX 2606 Resize Blend dialog and its group objects."""

    TITLE = RESIZE_BLEND_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = ResizeBlendFace(self)
        self.radius = ResizeBlendRadius(self)
        self.quick_edit = ResizeBlendQuickEdit(self)
        self.footer = TrimFooter(self)
        self.dialog_options = ResizeBlendDialogOptions(self)
        self.options = self.dialog_options

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "ResizeBlendDialog":
        """Return the open dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            # Home > Synchronous Modeling > Resize Blend.
            for _attempt in range(2):
                op.click(944, 104)
                deadline = _now() + min(max(timeout, 3.0), 8.0)
                while _now() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.2)
                if existing is not None:
                    break
            if existing is None:
                try:
                    op.invoke_search_command("Resize Blend")
                except Exception:
                    pass
                deadline = _now() + max(timeout, 8.0)
                while _now() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.25)
        if existing is None:
            raise RuntimeError("Resize Blend dialog did not appear")
        existing.focus()
        return cls(op, existing)

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def read_lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def face_count(self) -> int:
        return self.face.count()

    def rule(self) -> str | None:
        return self.face.rule()

    def set_rule(self, name: str) -> None:
        self.face.set_rule(name)

    def select_face_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.face.select_at(x, y, settle=settle)

    def found_items(self) -> list[str]:
        return self.face.found_items()
