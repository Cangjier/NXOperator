"""Objects for the NX 2606 **Scale Body** dialog.

The command is reached from Home > Base > More > Offset > Scale Body, or
through the ``Scale Body`` Ctrl+Space search result.  The returned
:class:`ScaleBodyDialog` wraps the real UI controls as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    sb = op.open_scale_body()
    sb.type.set("Uniform")            # Uniform / Axisymmetric / Non-uniform
    sb.body.select_at(950, 420)       # Select Body (n) viewport pick
    sb.factor.uniform.set(2)          # Scale Factor (Uniform)
    sb.preview.set_checked(True)      # Preview
    sb.footer.ok()                    # OK / Apply / Cancel

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Type** - the top dropdown: ``Uniform``, ``Axisymmetric``, ``Non-uniform``
  and ``Show Shortcuts``.  With shortcuts shown the three types are icon
  buttons plus a small dropdown arrow (``Hide Shortcuts``).
* **Body to Scale** - the ``Select Body (n)`` selection row, the viewport
  ``Single Body`` rule HUD, its ``...`` Options window (``Chain Between`` /
  ``Tangent Angle (Degrees)``) and its scene-bar menu (``Selection Scene Bar``,
  ``Selection Group``, ``Reset Scene Bar``, ``Customize...``).
* **Scale Point / Scale Axis / Scale CSYS** - ``Specify Point`` /
  ``Specify Vector`` / ``Specify CSYS`` rows with their ``...`` dialogs
  (Point 15 methods, Vector constructors incl. By Coefficients /
  By Expression, CSYS 19 types) and icon quick
  palettes.  Uniform scales around the point, Axisymmetric around the axis,
  Non-uniform about the coordinate system.
* **Scale Factor** - ``Uniform``; ``Along Axis`` / ``Other Directions`` for
  Axisymmetric; ``X Direction`` / ``Y Direction`` / ``Z Direction`` for
  Non-uniform; every field has a slider below it.
* **Preview / Show Result** and the ``OK`` / ``Apply`` / ``Cancel`` footer.
* **Title bar** - gear menu (``Save Favorite``, ``Save Favorite As...``,
  ``Collapse Dialog``, ``Reset``, ``Help``), Help and Close.

The dialog remembers the last type and its fields between invocations.  Note
that a modal Point / Vector / CSYS window hides the Scale Body window; close
the child before reading the parent again.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .datum_csys import (
    DatumCsysPointRow,
    DatumCsysRow,
    DatumCsysVectorRow,
    _DIALOG_DOTS,
    _DIALOG_QUICK,
)
from .block import BlockPointDialog
from .revolve import RevolveVectorDialog
from .text import TextCsysDialog
from .trim import (
    TrimCheck,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _CHECK_MARKS,
    _TrimPart,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "SCALE_BODY_TITLE",
    "SCALE_BODY_TYPES",
    "SCALE_BODY_MENU",
    "SCALE_BODY_GEAR_ITEMS",
    "SCALE_BODY_GROUPS",
    "SCALE_BODY_GROUP_CHILDREN",
    "SCALE_BODY_HUD_RULES",
    "SCALE_BODY_SCENE_ITEMS",
    "ScaleBodyDialog",
    "ScaleBodyType",
    "ScaleBodySelection",
    "ScaleBodyHud",
    "ScaleBodyHudOptions",
    "ScaleBodyPointRow",
    "ScaleBodyVectorRow",
    "ScaleBodyCsysRow",
    "ScaleBodyCsysQuickPalette",
    "ScaleBodyValue",
    "ScaleBodyFactor",
    "ScaleBodySlider",
    "ScaleBodyGroup",
    "ScaleBodyFooter",
    "ScaleBodyDialogOptions",
    "ScaleBodyFavoriteDialog",
    "ScaleBodyMessage",
]

#: Window title of the command.
SCALE_BODY_TITLE = "Scale Body"

#: The Type dropdown, observed in NX 2606 order.
SCALE_BODY_TYPES = ("Uniform", "Axisymmetric", "Non-uniform")

#: The Type menu also carries the shortcut toggle.
SCALE_BODY_MENU = SCALE_BODY_TYPES + ("Show Shortcuts",)

#: Title-bar gear menu items (the first row is the menu heading).
SCALE_BODY_GEAR_ITEMS = (
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Collapsible groups, top to bottom.
SCALE_BODY_GROUPS = (
    "Body to Scale",
    "Scale Point",
    "Scale Axis",
    "Scale CSYS",
    "Scale Factor",
)

#: A child label that proves a group is expanded (depends on Type).
SCALE_BODY_GROUP_CHILDREN = {
    "Body to Scale": ("Select Body",),
    "Scale Point": ("Specify Point",),
    "Scale Axis": ("Specify Vector", "Specify Point"),
    "Scale CSYS": ("Specify CSYS",),
    "Scale Factor": (
        "Uniform",
        "Along Axis",
        "Other Directions",
        "X Direction",
        "Y Direction",
        "Z Direction",
    ),
}

#: The selection rule fixed for this command.
SCALE_BODY_HUD_RULES = ("Single Body",)

#: Items of the HUD scene-bar menu.
SCALE_BODY_SCENE_ITEMS = (
    "Selection Scene Bar",
    "Selection Group",
    "Reset Scene Bar",
    "Customize...",
)

#: Icon-only shortcut buttons (left to right) and their Type.
SCALE_BODY_SHORTCUTS = (
    ("Uniform", 197),
    ("Axisymmetric", 228),
    ("Non-uniform", 258),
)

_GEAR_KEYS = {
    _menu_key(name).lower() for name in SCALE_BODY_GEAR_ITEMS
}
_GEAR_KEYS.add("f1")
_HUD_OPTION_KEYS = {"chainbetween", "tangentangle(degrees)", "tangentangle", "close"}


def _compact(text: str) -> str:
    return "".join(text.split()).lower()


def _type_of(text: str) -> str | None:
    """Canonical Type from an OCR row (tolerates a leading icon glyph)."""
    key = _compact(text)
    for name in sorted(SCALE_BODY_TYPES, key=len, reverse=True):
        wanted = _compact(name)
        if key == wanted or key.endswith(wanted):
            return name
    return None


def _row_state(op, window: Window, line: "OcrLine") -> str | None:
    """Read the green check / red asterisk left of a row label."""
    shot = op.screenshot(window=window)
    rect = window.rect
    x0 = max(rect.x + 2, line.x - 26)
    x1 = min(rect.x + rect.width - 1, line.x - 1)
    y0 = max(rect.y, line.y + 1)
    y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
    green = red = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            try:
                r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
            except Exception:
                continue
            if g > 150 and r < 120 and b < 150:
                green += 1
            elif r > 180 and g < 90 and b < 120:
                red += 1
    if green >= 3:
        return "ok"
    if red >= 3:
        return "required"
    if any(ch in line.text for ch in _CHECK_MARKS):
        return "ok"
    return None


def _dialog_window() -> Window | None:
    """The dialog (not its narrower validation message box) titled Scale Body."""
    candidates = [w for w in windows()
                  if w.process == "ugraf.exe"
                  and w.title.strip() == SCALE_BODY_TITLE
                  and w.rect.width >= 300]
    if not candidates:
        return None
    return max(candidates, key=lambda w: w.rect.width * w.rect.height)


class ScaleBodyDialog:
    """The NX 2606 **Scale Body** window."""

    TITLE = SCALE_BODY_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.type = ScaleBodyType(self)
        self.body = ScaleBodySelection(self)
        self.point = ScaleBodyPointRow(self, group="Scale Point")
        self.vector = ScaleBodyVectorRow(self, group="Scale Axis")
        self.axis_point = ScaleBodyPointRow(self, group="Scale Axis")
        self.csys = ScaleBodyCsysRow(self, group="Scale CSYS")
        self.factor = ScaleBodyFactor(self)
        self.preview = ScaleBodyCheck(self, "Preview")
        self.footer = ScaleBodyFooter(self)
        self.options = ScaleBodyDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 25.0,
             use_search: bool = True) -> "ScaleBodyDialog":
        existing = _dialog_window()
        if existing is not None:
            dialog = cls(op, existing)
            dialog.window.focus()
            return dialog
        if not use_search:
            raise LookupError("Scale Body dialog is not open")
        op.invoke_search_command(SCALE_BODY_TITLE)
        deadline = time.time() + timeout
        found = None
        while time.time() < deadline:
            found = _dialog_window()
            if found is not None:
                break
            op.wait(0.25)
        if found is None:
            raise LookupError("Scale Body dialog did not appear")
        found.focus()
        op.wait(0.8)
        return cls(op, found)

    def refresh(self, *, timeout: float = 5.0) -> None:
        """Re-read the window (its height changes with the Type)."""
        deadline = time.time() + timeout
        found = None
        while time.time() < deadline:
            found = _dialog_window()
            if found is not None:
                break
            self.op.wait(0.2)
        if found is None:
            raise LookupError("Scale Body dialog window not found")
        self.window = found
        self.type.window = self.window
        self.body.window = self.window
        self.point.window = self.window
        self.vector.window = self.window
        self.axis_point.window = self.window
        self.csys.window = self.window
        self.factor.window = self.window
        self.preview.window = self.window
        self.footer.window = self.window

    def exists(self) -> bool:
        return _dialog_window() is not None

    def message(self, *, timeout: float = 3.0) -> "ScaleBodyMessage | None":
        """Return an open ``Scale Body`` message box (validation), if any."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            box = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == self.TITLE
                        and w.rect.width < 310), None)
            if box is not None:
                return ScaleBodyMessage(self, box)
            self.op.wait(0.2)
        return None

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def read_lines(self) -> list["OcrLine"]:
        return self.lines()

    def close_if_open(self) -> None:
        """Cancel the dialog when it is open (never Escape: that may close NX)."""
        if not self.exists():
            return
        try:
            self.footer.cancel()
        except LookupError:
            self.window.focus()
            self.op.key("esc")
        self.op.wait(1.0)

    def values(self) -> dict[str, object]:
        """A small snapshot of the dialog state (for reports)."""
        result: dict[str, object] = {
            "type": None, "body": None, "point": None, "vector": None,
            "csys": None,
        }
        try:
            result["type"] = self.type.value()
        except LookupError:
            pass
        try:
            result["body"] = self.body.count()
        except LookupError:
            pass
        try:
            result["point"] = self.point.state()
        except LookupError:
            pass
        try:
            result["vector"] = self.vector.state()
        except LookupError:
            pass
        try:
            result["csys"] = self.csys.state()
        except LookupError:
            pass
        for key in ("uniform", "along", "other", "x", "y", "z"):
            try:
                result[key] = getattr(self.factor, key).value()
            except LookupError:
                pass
        return result


class ScaleBodyType(_TrimPart):
    """The top Type dropdown (Uniform / Axisymmetric / Non-uniform)."""

    def __init__(self, dialog: ScaleBodyDialog) -> None:
        super().__init__(dialog)
        self._shortcuts: bool | None = None

    def _top(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        return [item for item in source
                if item.y <= self.window.rect.y + 70 and item.text.strip()]

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        for item in sorted(self._top(lines=lines), key=lambda i: (i.y, i.x)):
            if _type_of(item.text) is not None:
                return item
        return None

    def value(self) -> str | None:
        line = self._type_line()
        return _type_of(line.text) if line is not None else None

    # ----------------------------------------------------------- shortcuts
    def shortcuts_visible(self) -> bool:
        self.refresh()
        if self._shortcuts is not None:
            return self._shortcuts
        if self._type_line() is not None:
            self._shortcuts = False
            return False
        # No type text in the top row: the icon buttons are shown.
        self._shortcuts = True
        return True

    def _arrow_point(self) -> tuple[int, int]:
        return (self.window.rect.x + self.window.rect.width - 25,
                self.window.rect.y + 48)

    def open_menu(self) -> TrimMenu:
        point = self._arrow_point()
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_compact(name) for name in SCALE_BODY_MENU}
        known.add("hideshortcuts")
        popup = [item for item in full
                 if self.window.rect.x - 30 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 30
                 and self.window.rect.y + 30 <= item.y
                 <= self.window.rect.y + 330
                 and _compact(item.text) in known]
        if not popup:
            raise LookupError("Scale Body Type menu did not open")
        return TrimMenu(self.dialog, self.window.rect.y + 40, popup, point)

    def show_shortcuts(self) -> None:
        if self.shortcuts_visible():
            return
        self.open_menu().choose("Show Shortcuts")
        self.op.wait(1.0)
        self.refresh()
        self._shortcuts = True

    def hide_shortcuts(self) -> None:
        if not self.shortcuts_visible():
            return
        self.open_menu().choose("Hide Shortcuts")
        self.op.wait(1.0)
        self.refresh()
        self._shortcuts = False

    def set(self, name: str) -> str:
        """Switch the Type (uses the dropdown, not the shortcut icons)."""
        match = _canonical(str(name), SCALE_BODY_TYPES)
        if match is None:
            raise ValueError("unknown Scale Body Type: %r" % name)
        self.shortcuts_visible()
        if self._shortcuts:
            self.hide_shortcuts()
        if self.value() == match:
            return match
        self.open_menu().choose(match)
        self.op.wait(1.0)
        expected = {
            "Uniform": "Specify Point",
            "Axisymmetric": "Specify Vector",
            "Non-uniform": "Specify CSYS",
        }[match]
        deadline = time.time() + 6.0
        while time.time() < deadline:
            try:
                self.refresh()
                if any(_compact(expected) in _compact(line.text)
                       for line in self.lines()):
                    break
            except LookupError:
                pass
            self.op.wait(0.3)
        return match

    def choose_shortcut(self, name: str) -> str:
        """Click one of the icon buttons while Show Shortcuts is on."""
        match = _canonical(str(name), SCALE_BODY_TYPES)
        if match is None:
            raise ValueError("unknown Scale Body Type: %r" % name)
        if not self.shortcuts_visible():
            self.show_shortcuts()
        offset = next(item[1] for item in SCALE_BODY_SHORTCUTS if item[0] == match)
        self.window.focus()
        self.op.click(self.window.rect.x + offset, self.window.rect.y + 46)
        self.op.wait(1.2)
        self.refresh()
        return match


class ScaleBodySelection(_TrimPart):
    """``Select Body (n)`` and the viewport ``Single Body`` HUD."""

    LABEL = "Select Body"

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.LABEL, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return max(0, _count_of(self.line().text, "selectbody"))

    def state(self) -> str | None:
        return _row_state(self.op, self.window, self.line())

    def selected(self) -> bool:
        return self.state() == "ok"

    def activate(self) -> None:
        self.window.focus()
        self.op.click(*self.line().center)
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        """Activate the row, pick a body in the viewport and return the count."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        self.refresh()
        return self.count()

    def clear(self) -> None:
        """Clear the picked body using the viewport HUD's clear shortcut."""
        self.window.focus()
        self.op.click(*self.line().center)
        self.op.wait(0.5)
        self.op.key("esc")
        self.op.wait(0.5)

    def hud(self, *, timeout: float = 3.0) -> "ScaleBodyHud":
        self.activate()
        hud = ScaleBodyHud(self.dialog)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                hud.line()
                return hud
            except LookupError:
                self.op.wait(0.3)
        raise LookupError("Scale Body selection HUD did not appear")


class ScaleBodyHud:
    """The floating ``Single Body`` selection rule bar in the viewport."""

    def __init__(self, dialog: ScaleBodyDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if _compact(item.text) in {_compact(n)
                                              for n in SCALE_BODY_HUD_RULES}]
        if not matches:
            raise LookupError("Scale Body selection HUD is not visible")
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
        return _canonical(line.text, SCALE_BODY_HUD_RULES) or line.text.strip()

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def set_rule(self, name: str) -> str:
        """Single Body is the only rule offered by this command."""
        match = _canonical(str(name), SCALE_BODY_HUD_RULES)
        if match is None:
            raise ValueError("unknown Scale Body body rule: %r" % name)
        if self.current() != match:
            # Clicking the combo opens the rule list; choose the requested row.
            line = self.line()
            self.op.click(line.x + 80, self._row_y(line))
            self.op.wait(0.8)
            self.op.move(900, 950)
            self.op.wait(0.3)
            full = self.op.ocr(full_screen=True)
            hits = [item for item in full
                    if _compact(item.text) == _compact(match)
                    and item.y > line.y + 5]
            if not hits:
                raise LookupError("Scale Body body rule %r not found" % name)
            self.op.click(*sorted(hits, key=lambda i: i.y)[0].center)
            self.op.wait(0.7)
        return match

    def open_options(self) -> "ScaleBodyHudOptions":
        line = self.line()
        point = (line.x + 189, self._row_y(line))
        self.op.click(*point)
        self.op.wait(1.0)
        return ScaleBodyHudOptions(self.dialog)

    def scene_bar_menu(self) -> TrimMenu:
        line = self.line()
        point = (line.x + 205, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_compact(name) for name in SCALE_BODY_SCENE_ITEMS}
        known.add("customize")
        popup = [item for item in full
                 if line.x - 60 <= item.x <= line.x + 430
                 and line.y <= item.y <= line.y + 320
                 and item.text.strip()]
        if not any(_compact(item.text) in known for item in popup):
            raise LookupError("Scale Body selection scene-bar menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class ScaleBodyHudOptions(_TrimPart):
    """The ``...`` Options window of the Selection HUD."""

    TITLE = "Options"

    def __init__(self, dialog: ScaleBodyDialog) -> None:
        super().__init__(dialog)
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=8.0)
        self.window.focus()

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=4.0)

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def read_lines(self) -> list["OcrLine"]:
        return self.lines()

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def _label(self, name: str) -> "OcrLine":
        wanted = _compact(name)
        matches = [item for item in self.lines()
                   if wanted in _compact(item.text)]
        if not matches:
            raise LookupError("Options label %r not found" % name)
        return sorted(matches, key=lambda i: (i.y, i.x))[0]

    def chain_between(self) -> bool:
        line = self._label("Chain Between")
        return _row_state(self.op, self.window, line) == "ok"

    def tangent_angle(self) -> float | None:
        line = self._label("Tangent Angle (Degrees)")
        wanted = line.y
        values = [item for item in self.lines()
                  if abs(item.y - wanted) <= 12
                  and _first_number(item.text) is not None]
        if not values:
            return None
        return _first_number(sorted(values, key=lambda i: i.x)[-1].text)

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self._label("Tangent Angle (Degrees)")
        values = [item for item in self.lines()
                  if abs(item.y - line.y) <= 12
                  and _first_number(item.text) is not None]
        if values:
            target = sorted(values, key=lambda i: i.x)[-1]
            x, y = int(target.center[0]), int(target.center[1])
        else:
            x = self.window.rect.x + self.window.rect.width - 90
            y = line.y + line.height // 2
        self.op.double_click(x, y)
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.08)
        self.op.chord("enter")
        self.op.wait(0.3)

    def close(self) -> None:
        self.refresh()
        for item in self.lines():
            if _compact(item.text) == "close":
                self.window.focus()
                self.op.click(*item.center)
                self.op.wait(0.8)
                return
        raise LookupError("Options Close button not found")


class ScaleBodyPointRow(DatumCsysPointRow):
    """A ``Specify Point`` row (Scale Point or the Axisymmetric axis point)."""

    def __init__(self, dialog: ScaleBodyDialog, *, group: str | None = None,
                 label: str = "Specify Point") -> None:
        super().__init__(dialog, label, group=group)

    def state(self) -> str | None:
        return _row_state(self.op, self.window, self.row())

    def set_point(self, x: float, y: float, z: float) -> None:
        self.set(x, y, z)

    choose_quick_method = DatumCsysRow.choose_quick_method


class ScaleBodyVectorRow(DatumCsysVectorRow):
    """The Axisymmetric ``Specify Vector`` row."""

    def __init__(self, dialog: ScaleBodyDialog, *, group: str | None = None) -> None:
        super().__init__(dialog, "Specify Vector", group=group)

    def state(self) -> str | None:
        return _row_state(self.op, self.window, self.row())

    def vector_dialog(self, timeout: float = 18.0) -> RevolveVectorDialog:
        self.window.focus()
        self.op.click(*self._icon_point(_DIALOG_DOTS))
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == RevolveVectorDialog.TITLE), None)
            if found is not None:
                found.focus()
                return RevolveVectorDialog(self.dialog, found)
            time.sleep(0.25)
        raise RuntimeError("Scale Body: Vector window did not appear")

    def set_axis(self, axis: str) -> str:
        """Pick XC / YC / ZC (or the negatives) from the icon quick palette."""
        return self.choose_quick_method(axis)


class ScaleBodyCsysRow(DatumCsysRow):
    """The Non-uniform ``Specify CSYS`` row."""

    KIND = "csys"
    LABEL = "Specify CSYS"

    def __init__(self, dialog: ScaleBodyDialog, *, group: str | None = None) -> None:
        super().__init__(dialog, "Specify CSYS", group=group)

    def state(self) -> str | None:
        return _row_state(self.op, self.window, self.row())

    def csys_dialog(self, timeout: float = 18.0) -> TextCsysDialog:
        self.window.focus()
        self.op.click(*self._icon_point(_DIALOG_DOTS))
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == TextCsysDialog.TITLE), None)
            if found is not None:
                found.focus()
                return TextCsysDialog(self.dialog, found)
            time.sleep(0.25)
        raise RuntimeError("Scale Body: CSYS window did not appear")

    def quick_palette(self, timeout: float = 6.0) -> "ScaleBodyCsysQuickPalette":
        line = self.row()
        point = (self.window.rect.x + self.window.rect.width - 22,
                 line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.3)
        rect = self.window.rect
        lines = [item for item in self.op.ocr(full_screen=True)
                 if rect.x - 30 <= item.x <= rect.x + rect.width + 30
                 and rect.y <= item.y <= rect.y + rect.height + 60
                 and item.text.strip()]
        if not lines:
            raise LookupError("Scale Body CSYS quick palette did not open")
        return ScaleBodyCsysQuickPalette(self, lines, point)


class ScaleBodyCsysQuickPalette:
    """The icon quick palette opened by the CSYS row's arrow."""

    def __init__(self, row: ScaleBodyCsysRow, lines: Sequence["OcrLine"],
                 point: tuple[int, int]) -> None:
        self.row = row
        self.dialog = row.dialog
        self.op = row.op
        self._lines = list(lines)
        self._point = point

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def choose(self, index: int) -> None:
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        if not (0 <= index < len(ordered)):
            raise IndexError("CSYS quick palette has %d entries" % len(ordered))
        self.op.click(*ordered[index].center)
        self.op.wait(0.8)

    def close(self) -> None:
        self.op.click(*self._point)
        self.op.wait(0.5)

    def __enter__(self) -> "ScaleBodyCsysQuickPalette":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class ScaleBodyValue(_TrimPart):
    """A Scale Factor numeric field identified inside its group."""

    def __init__(self, dialog: ScaleBodyDialog, label: str,
                 *, header: str = "Scale Factor", occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.header = header
        self.occurrence = occurrence

    def _header_line(self, *, lines: Sequence["OcrLine"] | None = None
                     ) -> "OcrLine":
        return self.find(self.header, exact=True, lines=lines)

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        header = self._header_line(lines=source)
        wanted = _compact(self.label)
        matches = []
        for item in source:
            if item.y <= header.y or item.y > header.y + 150:
                continue
            key = _compact(item.text)
            if key == wanted or key.endswith(wanted):
                if _first_number(item.text) is None:
                    matches.append(item)
        matches.sort(key=lambda i: (i.y, i.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Scale Factor label %r not found" % self.label)
        return matches[self.occurrence]

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def value(self) -> float | None:
        for _attempt in range(4):
            lines = self.lines()
            label = self.line(lines=lines)
            value_line = self._value_line(label, lines=lines, numeric=True)
            if value_line is not None:
                number = _first_number(value_line.text)
                if number is not None:
                    return number
            self.op.wait(0.3)
        return None

    def set(self, value: float | int | str, *, settle: float = 0.4) -> None:
        lines = self.lines()
        label = self.line(lines=lines)
        value_line = self._value_line(label, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(label.x + 197)
            y = self._row_y(label)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)


class ScaleBodyCheck(TrimCheck):
    """A checkbox whose state is read from the teal tick NX draws."""

    def checked(self) -> bool:
        line = self.line()
        shot = self.op.screenshot(window=self.window)
        rect = self.window.rect
        x0 = max(rect.x + 2, line.x - 22)
        x1 = min(rect.x + rect.width - 1, line.x - 1)
        y0 = max(rect.y, line.y + 1)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 80 and 80 <= g <= 180 and 100 <= b <= 200 and b > g:
                    return True
        return False


class ScaleBodyFactor(_TrimPart):
    """The Scale Factor group: fields and their sliders."""

    def __init__(self, dialog: ScaleBodyDialog) -> None:
        super().__init__(dialog)
        self.uniform = ScaleBodyValue(dialog, "Uniform")
        self.along = ScaleBodyValue(dialog, "Along Axis")
        self.other = ScaleBodyValue(dialog, "Other Directions")
        self.x = ScaleBodyValue(dialog, "X Direction")
        self.y = ScaleBodyValue(dialog, "Y Direction")
        self.z = ScaleBodyValue(dialog, "Z Direction")
        self.slider = ScaleBodySlider(dialog)

    def values(self) -> dict[str, float | None]:
        result: dict[str, float | None] = {}
        for name in ("uniform", "along", "other", "x", "y", "z"):
            field = getattr(self, name)
            try:
                result[name] = field.value()
            except LookupError:
                result[name] = None
        return result


class ScaleBodySlider(_TrimPart):
    """The factor slider below the active Scale Factor field(s).

    NX binds the slider to the numeric field of the current Type.  The thumb
    is teal; the track is the dark horizontal bar directly below the field.
    ``drag_to(fraction)`` drags the thumb to a 0..1 position of the track and
    the caller reads the resulting field value.
    """

    def __init__(self, dialog: ScaleBodyDialog) -> None:
        super().__init__(dialog)

    def _geometry(self) -> tuple[int, int, int, int, int, int]:
        shot = self.op.screenshot(window=self.window)
        rect = self.window.rect
        region_y0 = rect.y + 180
        region_y1 = rect.y + min(rect.height - 80, 360)
        dark: list[tuple[int, int]] = []
        thumb: list[tuple[int, int]] = []
        for y in range(region_y0, region_y1):
            for x in range(rect.x + 10, rect.x + rect.width - 5):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if abs(r - 76) <= 14 and abs(g - 76) <= 14 and abs(b - 104) <= 16:
                    dark.append((x, y))
                elif r < 40 and g > 90 and b > 110 and abs(g - 121) <= 20:
                    thumb.append((x, y))
        if not dark:
            raise LookupError("Scale Factor slider track not found")
        ys = sorted({y for _, y in dark})
        # The track is a long horizontal run; take the most populated row band.
        counts = {y: sum(1 for _, yy in dark if yy == y) for y in ys}
        track_y = max(counts, key=counts.get)
        track = [x for x, y in dark if abs(y - track_y) <= 3]
        left, right = min(track), max(track)
        thumb = [(x, y) for x, y in thumb if abs(y - track_y) <= 14]
        if thumb:
            thumb_x = sum(x for x, _ in thumb) / len(thumb)
            thumb_y = sum(y for _, y in thumb) / len(thumb)
        else:
            thumb_x, thumb_y = left, track_y
        return (left, right, track_y, int(thumb_x), int(thumb_y), counts[track_y])

    def position(self) -> float:
        left, right, _track_y, thumb_x, _thumb_y, _ = self._geometry()
        if right <= left:
            return 0.0
        return max(0.0, min(1.0, (thumb_x - left) / (right - left)))

    def drag_to(self, fraction: float) -> None:
        fraction = max(0.0, min(1.0, float(fraction)))
        left, right, _track_y, thumb_x, thumb_y, _ = self._geometry()
        target_x = int(round(left + fraction * (right - left)))
        self.op.drag(int(thumb_x), int(thumb_y), target_x, int(thumb_y))
        self.op.wait(1.0)
        try:
            self.dialog.refresh()
        except LookupError:
            pass


class ScaleBodyGroup(_TrimPart):
    """A collapsible group (Body to Scale / Scale Point / ...)."""

    def __init__(self, dialog: ScaleBodyDialog, label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, exact=True, lines=lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def toggle(self) -> None:
        self.click()

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_compact(name)
                for name in SCALE_BODY_GROUP_CHILDREN.get(self.label, ())}
        return any(item.y > header.y and item.y <= header.y + 150
                   and _compact(item.text) in keys
                   for item in lines)

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class ScaleBodyFooter(TrimFooter):
    """Preview, Show Result, OK, Apply, Cancel."""

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)


class ScaleBodyFavoriteDialog(TrimFavoriteDialog):
    """``Save Favorite As`` opened from the gear menu."""


class ScaleBodyMessage(_TrimPart):
    """A ``Scale Body`` validation message box (e.g. factor zero)."""

    TITLE = "Scale Body"

    def __init__(self, dialog: ScaleBodyDialog, window: Window) -> None:
        super().__init__(dialog)
        self.window = window
        self.window.focus()

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(item.text for item in self.lines())

    def exists(self) -> bool:
        return any(w.handle == self.window.handle for w in windows())

    def ok(self) -> None:
        for item in self.lines():
            if _compact(item.text) == "ok":
                self.window.focus()
                self.op.click(*item.center)
                self.op.wait(0.8)
                return
        raise LookupError("Scale Body message OK button not found")


class ScaleBodyDialogOptions:
    """Title-bar gear menu, Reset, Help and Close."""

    def __init__(self, dialog: ScaleBodyDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def open_menu(self) -> TrimMenu:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 24, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if window.rect.x - 20 <= item.x <= window.rect.x + 210
                 and window.rect.y + 20 <= item.y <= window.rect.y + 300
                 and _menu_key(item.text).lower() in _GEAR_KEYS]
        if not popup:
            raise LookupError("Scale Body gear menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def save_favorite(self) -> None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(0.8)

    def save_favorite_as(self) -> ScaleBodyFavoriteDialog:
        self.open_menu().choose("Save Favorite As...")
        window = self.op.find_window(TrimFavoriteDialog.TITLE, exact=True,
                                     timeout=8.0)
        return ScaleBodyFavoriteDialog(self.dialog, window)

    def collapsed(self) -> bool:
        self.dialog.refresh()
        return self.dialog.window.rect.height < 100

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.8)

    def expand(self) -> None:
        self.dialog.refresh()
        if not self.collapsed():
            return
        rect = self.dialog.window.rect
        self.dialog.window.focus()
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

    def close_titlebar(self) -> None:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        lines = [item for item in self.dialog.lines()
                 if item.y <= window.rect.y + 28
                 and item.x > window.rect.x + window.rect.width // 2]
        line = next((item for item in sorted(lines, key=lambda i: i.x)
                     if item.text.strip() in ("X", "x")), None)
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 20, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def reset_titlebar(self) -> None:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 66,
                      window.rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def help_titlebar(self) -> None:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 40,
                      window.rect.y + 12)
        self.op.wait(1.0)

    def close(self) -> None:
        self.close_titlebar()
