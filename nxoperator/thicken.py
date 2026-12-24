"""Objects for the NX 2606 **Thicken** dialog.

The command is opened from Surface > Base > Thicken, or from the command
search (Ctrl+Space, ``Thicken``).  The module wraps the dialog as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    tk = op.open_thicken()
    tk.face.hud.choose_rule("Single Face")
    tk.face.select_at(900, 300)          # pick a sheet face
    tk.thickness.offset_1.set(5)
    tk.thickness.offset_2.set(1)         # two-sided
    tk.thickness.reverse_direction()
    tk.region.expand()
    tk.region.different.select_at(700, 300)
    tk.boolean.set_mode("Unite")
    tk.check_mate.execute()
    tk.settings.expand()
    tk.settings.improve_gash.set_checked(True)
    tk.settings.tolerance.set(0.02)
    tk.footer.apply()                    # create feature, keep dialog open
    tk.footer.cancel()

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen.

* **Face** - ``Select Face (n)`` with the viewport rule HUD (``Single Face`` /
  ``Tangent Faces`` / ``Feature Faces`` / ``Body Faces`` / ``Region Faces`` /
  ``Tangent Region Faces``) and its ``...`` Options window (Chain Between,
  Tangent Angle).
* **Thickness** - ``Offset 1``, ``Offset 2`` and ``Reverse Direction``.
* **Region Behavior** - ``Region to Pierce`` and ``Region of Different
  Thickness`` boundary-curve rows, their offsets, ``Add New Set`` and
  ``List``.
* **Boolean** - None / Unite / Subtract / Intersect and the conditional
  ``Select Body`` row.
* **Check-Mate** - ``Execute Check-Mate``.
* **Settings** - ``Improve Gash Topology to Enable Thickening`` and
  ``Tolerance``.
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu, Help and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "THICKEN_RULES",
    "THICKEN_BOOLEANS",
    "THICKEN_GEAR_ITEMS",
    "ThickenDialog",
    "ThickenSelection",
    "ThickenHud",
    "ThickenHudOptions",
    "ThickenSelectionRule",
    "ThickenThickness",
    "ThickenRegion",
    "ThickenBoundarySelection",
    "ThickenBoolean",
    "ThickenCheckMate",
    "ThickenSettings",
    "ThickenFooter",
    "ThickenFold",
    "ThickenMenu",
    "ThickenDialogOptions",
]

THICKEN_RULES = (
    "Single Face",
    "Tangent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

THICKEN_BOOLEANS = ("None", "Unite", "Subtract", "Intersect")

THICKEN_GEAR_ITEMS = (
    "Thicken (Less)",
    "Thicken (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)


class ThickenMenu(TrimMenu):
    """A popup menu opened from the Thicken dialog."""


class ThickenFold(_TrimPart):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "ThickenDialog", label: str,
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
            item.y > header.y and item.y <= header.y + 300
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


class ThickenSelection(TrimSelection):
    """The ``Select Face (n)`` row with its viewport rule HUD."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        super().__init__(dialog, "Select Face")
        self.hud = ThickenHud(dialog)


class ThickenHudOptions(_TrimPart):
    """The ``...`` options window of the selection HUD.

    NX titles this small window ``Options``; it holds ``Chain Between`` and
    ``Tangent Angle (Degrees)`` plus a ``Close`` button.
    """

    TITLE = "Options"

    def __init__(self, dialog: "ThickenDialog") -> None:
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
        line = self.find("Chain Between")
        return self._checkbox_checked(line)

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

    def __enter__(self) -> "ThickenHudOptions":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()


class ThickenHud:
    """The viewport selection rule (``Single Face`` ...) and its ``...`` options."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        lines = self.op.ocr(full_screen=True)
        for item in lines:
            if _label_key(item.text) in {_label_key(name) for name in THICKEN_RULES}:
                return item
        return None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, THICKEN_RULES)
        if canonical is None:
            raise ValueError("unknown Thicken face rule: %r" % rule)
        current = self._rule_line()
        if current is not None and _label_key(current.text) == _label_key(canonical):
            return canonical
        if current is not None:
            self.op.click(current.x + 122, current.y + current.height // 2)
            self.op.wait(0.7)
        else:
            main = self.op.focus()
            self.op.click(main.rect.x + 890, main.rect.y + 232)
            self.op.wait(0.7)
        # Prefer the real popup label; fall back to its fixed row geometry.
        lines = self.op.ocr(full_screen=True)
        wanted = _label_key(canonical)
        matches = [item for item in lines
                   if _label_key(item.text) == wanted
                   and (current is None or item.y > current.y + 12)]
        if matches:
            self.op.click(*sorted(matches, key=lambda item: (item.y, item.x))[0].center)
        else:
            index = list(THICKEN_RULES).index(canonical)
            self.op.click(900, 247 + index * 22)
        self.op.wait(0.6)
        self.dialog.refresh()
        return canonical

    def options(self) -> ThickenHudOptions:
        """Open the HUD ``...`` Options window."""
        line = self._rule_line()
        if line is None:
            raise LookupError("Thicken selection HUD is not visible")
        self.op.click(line.x + 172, line.y + line.height // 2)
        self.op.wait(1.0)
        return ThickenHudOptions(self.dialog)


class ThickenSelectionRule:
    """Back-compat alias object for the HUD rule (``dialog.face.rule``)."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        self.dialog = dialog
        self.hud = dialog.face.hud

    def __call__(self) -> str | None:
        return self.hud.filter()

    def set(self, rule: str) -> str:
        return self.hud.choose_rule(rule)


class ThickenBoundarySelection(TrimSelection):
    """A ``Select Boundary Curve (n)`` row, addressed by occurrence."""

    def __init__(self, dialog: "ThickenDialog", index: int) -> None:
        super().__init__(dialog, "Select Boundary Curve")
        self.index = index

    def row(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if "selectboundarycurve" in _label_key(item.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.index:
            raise LookupError("Thicken boundary curve row %d not found" % self.index)
        return matches[self.index]


class ThickenThickness:
    """The main ``Thickness`` group: Offset 1, Offset 2 and Reverse Direction."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.offset_1 = TrimValue(dialog, "Offset 1")
        self.offset_2 = TrimValue(dialog, "Offset 2")
        self.fold = ThickenFold(dialog, "Thickness",
                                ("Offset 1", "Offset 2", "Reverse Direction"))

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def reverse_direction(self) -> None:
        line = self.dialog.find("Reverse Direction")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def values(self) -> dict:
        return {"offset_1": self.offset_1.value(),
                "offset_2": self.offset_2.value()}


class ThickenRegion:
    """The ``Region Behavior`` group."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThickenFold(
            dialog, "Region Behavior",
            ("Region to Pierce", "Region of Different Thickness"))
        self.pierce = ThickenBoundarySelection(dialog, 0)
        self.different = ThickenBoundarySelection(dialog, 1)
        # The main Thickness group already owns the first Offset 1 / Offset 2.
        self.offset_1 = TrimValue(dialog, "Offset 1", occurrence=1)
        self.offset_2 = TrimValue(dialog, "Offset 2", occurrence=1)

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def reverse_direction(self) -> None:
        lines = self.dialog.read_lines()
        matches = [item for item in lines
                   if _label_key(item.text) == "reversedirection"]
        matches.sort(key=lambda item: item.y)
        if len(matches) < 2:
            raise LookupError("Thicken region Reverse Direction not found")
        self.dialog.window.focus()
        self.op.click(*matches[1].center)
        self.op.wait(0.6)

    def add_new_set(self) -> None:
        line = self.dialog.find("Add New Set")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)


class ThickenBoolean:
    """The ``Boolean`` group: None / Unite / Subtract / Intersect."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThickenFold(dialog, "Boolean",
                                ("Boolean", "Select Body"))
        self.choice = TrimChoice(dialog, "Boolean", THICKEN_BOOLEANS, occurrence=1)
        self.body = TrimSelection(dialog, "Select Body")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def mode(self) -> str | None:
        self.fold.expand()
        return self.choice.mode()

    def set_mode(self, mode: str) -> None:
        self.fold.expand()
        self.choice.set_mode(mode)

    def select_body_at(self, x: int, y: int) -> int:
        self.fold.expand()
        return self.body.select_at(x, y)

    def body_count(self) -> int:
        try:
            return self.body.count()
        except LookupError:
            return 0


class ThickenCheckMate:
    """The ``Check-Mate`` group."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThickenFold(dialog, "Check-Mate", ("Execute Check-Mate",))

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def execute(self) -> None:
        self.fold.expand()
        line = self.dialog.find("Execute Check-Mate")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)


class ThickenSettings:
    """The ``Settings`` group: Improve Gash Topology and Tolerance."""

    def __init__(self, dialog: "ThickenDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThickenFold(
            dialog, "Settings",
            ("Improve Gash Topology to Enable Thickening", "Tolerance"))
        self.improve_gash = TrimCheck(
            dialog, "Improve Gash Topology to Enable Thickening")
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


class ThickenFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _preview_line(self):
        return self.find("Preview")

    def preview_enabled(self) -> bool:
        """Read the Preview checkbox from the check mark, not the fill.

        NX renders an unchecked Preview box with a light green fill; the
        shared pixel heuristic mistakes that fill for a checked box.  A
        checked box carries a dark teal check stroke, so look for dark
        teal pixels inside the box rectangle instead.
        """
        line = self._preview_line()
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
                # The check mark is a saturated teal stroke; the box border
                # is a duller blue-grey (b - r about 28) and must not count.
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
        # The real computation starts a moment after the click and only then
        # creates the ``Work in Progress`` window.  Wait up to a few seconds
        # for it to appear; once seen, wait until it disappears.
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


class ThickenDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Reset / Help / Close icons."""

    def open_menu(self) -> ThickenMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in THICKEN_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 20 <= item.x <= window.rect.x + 220
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Thicken Dialog Options menu did not open")
        return ThickenMenu(self.dialog, window.rect.y, popup, point)

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Thicken dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Thicken (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        try:
            self.open_menu().choose("Help")
        except LookupError:
            window = self.dialog.window
            self.op.click(window.rect.x + 261, window.rect.y + 12)
        self.op.wait(1.0)

    def close(self) -> None:
        window = self.dialog.window
        self.op.click(window.rect.x + 297, window.rect.y + 12)
        self.op.wait(0.8)

    def save_favorite_as(self):
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window("Save Favorite As", exact=True, timeout=3.0)
        return win


class ThickenDialog:
    """The whole NX Thicken dialog and its group objects."""

    TITLE = "Thicken"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = ThickenSelection(self)
        self.rule = ThickenSelectionRule(self)
        self.thickness = ThickenThickness(self)
        self.region = ThickenRegion(self)
        self.boolean = ThickenBoolean(self)
        self.check_mate = ThickenCheckMate(self)
        self.settings = ThickenSettings(self)
        self.footer = ThickenFooter(self)
        self.dialog_options = ThickenDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "ThickenDialog":
        """Return the open Thicken dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            try:
                op.invoke_search_command("Thicken")
            except Exception:
                pass
            deadline = time.time() + max(timeout, 8.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Thicken dialog did not appear")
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

    def add_new_set(self) -> None:
        self.region.expand()
        self.region.add_new_set()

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
            raise LookupError("Thicken label %r not found" % needle)
        return matches[index]
