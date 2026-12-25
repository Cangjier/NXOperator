"""Objects for the NX 2606 **Pull Face** dialog.

The command is reached from the Ctrl+Space command search result ``Pull Face``
(Home > Synchronous Modeling > More > Move > Pull Face on the ribbon).  The
returned :class:`PullFaceDialog` wraps the real UI controls as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    pf = op.open_pull_face()
    pf.face.select_face.select_at(820, 585)   # Select Face (n)
    pf.transform.expand()
    pf.transform.motion.set("Distance")       # Distance / Distance between Points / Radial Distance / Point to Point
    pf.transform.vector.vector_dialog()       # Specify Vector > ... (standard Vector dialog)
    pf.transform.distance.set(10)             # Distance value
    pf.transform.reverse_direction.click()    # Reverse Direction
    pf.preview.toggle()                       # Preview checkbox
    pf.footer.ok()                            # OK / Apply / Cancel

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Face** - the ``Select Face (n)`` row, its viewport ``Region Boundary Faces``
  rule HUD (``Single Face`` / ``Region Boundary Faces``), the HUD ``...``
  Options window (``Chain Between`` / ``Tangent Angle (Degrees)``) and the
  scene-bar menu.
* **Transform** - the ``Motion`` list with four linear motions, the
  ``Show Shortcuts`` icon row, the dynamic ``Specify Vector`` / ``Specify Origin
  Point`` / ``Specify Measurement Point`` / ``Specify Axis Point`` / ``Specify
  From Point`` / ``Specify To Point`` rows with their standard Vector / Point
  dialogs and quick palettes, the ``Distance`` value, ``Reverse Direction`` and
  the ``Specify Vector`` reverse icon.
* **Preview / Show Result** and the ``OK`` / ``Apply`` / ``Cancel`` footer.
* **Title bar** - gear menu (``Pull Face (Less)``, ``Pull Face (More)``,
  ``Save Favorite``, ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``,
  ``Help``), Help and Close.

The dialog remembers the last motion and its fields between invocations.  A
modal Vector / Point window hides the Pull Face window; close the child before
reading the parent again.  The first Vector dialog can take a few seconds to
appear.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .move_face import (
    MoveFacePointDialog,
    MoveFacePointRow,
    MoveFaceVectorDialog,
    MoveFaceVectorRow,
)
from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _CHECK_MARKS,
    _TrimPart,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "PULL_FACE_TITLE",
    "PULL_FACE_MOTIONS",
    "PULL_FACE_MOTION_MENU",
    "PULL_FACE_FACE_RULES",
    "PULL_FACE_GEAR_ITEMS",
    "PullFaceDialog",
    "PullFaceFace",
    "PullFaceHud",
    "PullFaceHudOptions",
    "PullFaceTransform",
    "PullFaceChoice",
    "PullFaceValue",
    "PullFaceRow",
    "PullFaceVectorRow",
    "PullFacePointRow",
    "PullFaceDialogOptions",
    "PullFaceMessage",
]

#: Window title of the command.
PULL_FACE_TITLE = "Pull Face"

#: The Motion list, observed in NX 2606 order.
PULL_FACE_MOTIONS = (
    "Distance",
    "Distance between Points",
    "Radial Distance",
    "Point to Point",
)

#: The Motion menu also carries the shortcut toggle.
PULL_FACE_MOTION_MENU = PULL_FACE_MOTIONS + ("Show Shortcuts",)

#: The Face rule list of the selection HUD.
PULL_FACE_FACE_RULES = ("Single Face", "Region Boundary Faces")

#: Title-bar gear menu items (the first row is the menu style).
PULL_FACE_GEAR_ITEMS = (
    "Pull Face (Less)",
    "Pull Face (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _dialog_window() -> "Window | None":
    return next((w for w in windows()
                 if w.process == "ugraf.exe"
                 and w.title.strip() == PULL_FACE_TITLE
                 and w.rect.width >= 300), None)


def _popup_windows(title: str) -> "Window | None":
    return next((w for w in windows()
                 if w.process == "ugraf.exe" and w.title.strip() == title), None)


class PullFaceMessage(_TrimPart):
    """A validation message box whose title is also ``Pull Face``."""

    def __init__(self, dialog: "PullFaceDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def text(self) -> str:
        return " ".join(line.text.strip() for line in self.lines())

    def ok(self) -> None:
        line = self.find("OK", exact=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.4)


class PullFaceHud(_TrimPart):
    """The viewport selection HUD of the **Select Face** row."""

    def __init__(self, dialog: "PullFaceDialog") -> None:
        super().__init__(dialog)
        self.rule = TrimChoice(dialog, "Region Boundary Faces",
                               PULL_FACE_FACE_RULES)

    def label_line(self) -> "OcrLine":
        """The current rule text line (``Single Face`` or
        ``Region Boundary Faces``) in the viewport."""
        full = self.op.ocr(full_screen=True)
        ignore = self.window.rect
        candidates = [
            line for line in full
            if not (ignore.x <= line.x <= ignore.x + ignore.width
                    and ignore.y <= line.y <= ignore.y + ignore.height)
            and (_label_key(line.text) in {_label_key(name) for name in
                                           PULL_FACE_FACE_RULES}
                 or "regionboundary" in _label_key(line.text))
        ]
        if not candidates:
            raise LookupError("Pull Face selection HUD not found")
        candidates.sort(key=lambda line: (line.y, line.x))
        return candidates[0]

    def rule_name(self) -> str:
        text = self.label_line().text.strip()
        return _canonical(text, PULL_FACE_FACE_RULES) or text

    def open_rule_menu(self) -> TrimMenu:
        line = self.label_line()
        self.window.focus()
        self.op.click(line.x + line.width + 22, line.y + max(4, line.height // 2))
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        wanted = {_label_key(name) for name in PULL_FACE_FACE_RULES}
        popup = [item for item in full
                 if wanted & {_label_key(part) for part in item.text.split("|")}
                 or _label_key(item.text) in wanted]
        if not popup:
            raise LookupError("Pull Face face-rule menu did not open")
        return TrimMenu(self.dialog, line.y, popup, (line.x + 30, line.y))

    def set_rule(self, name: str) -> None:
        match = _canonical(name, PULL_FACE_FACE_RULES)
        if match is None:
            raise ValueError("unknown Pull Face face rule: %r" % name)
        if self.rule_name() == match:
            return
        self.open_rule_menu().choose(match)
        self.op.wait(0.7)

    def options(self) -> "PullFaceHudOptions":
        """Open the HUD ``...`` Options window."""
        line = self.label_line()
        self.window.focus()
        self.op.click(line.x + line.width + 42, line.y + max(4, line.height // 2))
        deadline = time.time() + 8.0
        while time.time() < deadline:
            found = _popup_windows("Options")
            if found is not None:
                found.focus()
                self.op.wait(0.3)
                return PullFaceHudOptions(self.dialog, found)
            self.op.wait(0.2)
        raise LookupError("Pull Face HUD Options window did not open")

    def open_scene_bar_menu(self) -> TrimMenu:
        """The small arrow at the right of the HUD."""
        line = self.label_line()
        point = (line.x + line.width + 78, line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {
            "selectionscenebar", "selectiongroup", "resetscenebar",
            "customize", "show", "hide", "selection",
        }
        popup = [item for item in full
                 if 0 <= item.y <= 600
                 and (item.x > 700)
                 and (_label_key(item.text) in known
                      or "scenebar" in _label_key(item.text)
                      or "customize" in _label_key(item.text)
                      or "selectiongroup" in _label_key(item.text))]
        if not popup:
            raise LookupError("Pull Face scene-bar menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)


class PullFaceHudOptions:
    """The HUD ``...`` Options window: Tangent Angle / Chain Between.

    Opening it hides the parent Pull Face dialog, so this object reads its own
    window directly and only touches the parent again when closing.
    """

    def __init__(self, dialog: "PullFaceDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def find(self, needle: str, *, exact: bool = True, index: int = 0):
        wanted = _label_key(needle)
        matches = [line for line in self.lines()
                   if (_label_key(line.text) == wanted if exact
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Options label %r not found" % needle)
        return matches[index]

    def tangent_angle_value(self) -> float | None:
        line = self.find("Tangent Angle (Degrees)")
        for other in self.lines():
            if other is not line and abs(other.y - line.y) <= 10 \
                    and other.x > line.x + 40:
                try:
                    return float(other.text.strip().replace(",", "."))
                except ValueError:
                    continue
        return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        line = self.find("Tangent Angle (Degrees)")
        target = None
        for other in self.lines():
            if other is not line and abs(other.y - line.y) <= 10 \
                    and other.x > line.x + 40:
                target = other
                break
        if target is None:
            x = self.window.rect.x + self.window.rect.width - 120
            y = line.y + line.height // 2
        else:
            x, y = target.center
        self.window.focus()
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
        found = next((w for w in windows()
                      if w.process == "ugraf.exe"
                      and w.title.strip() == "Options"), None)
        if found is not None:
            try:
                line = self.find("Close", exact=True)
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(0.6)
            except LookupError:
                pass
        self.dialog.refresh()


class PullFaceFace(TrimSelection):
    """The **Face** group: ``Select Face (n)`` and the selection HUD."""

    def __init__(self, dialog: "PullFaceDialog") -> None:
        super().__init__(dialog, "Select Face")
        self.hud = PullFaceHud(dialog)


class PullFaceChoice(TrimChoice):
    """A dropdown inside the Pull Face dialog."""

    def __init__(self, dialog: "PullFaceDialog", label: str,
                 values: Sequence[str] | None = None, *, min_y: int = 0,
                 y_span: int = 340, x_frac: float = 0.4) -> None:
        super().__init__(dialog, label, values, y_span=y_span, x_frac=x_frac)
        self.min_y = min_y

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if _label_key(line.text) == wanted
                   and line.y >= self.window.rect.y + self.min_y]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Pull Face label %r not found" % self.label)
        return matches[0]

    def mode(self) -> str | None:
        """The visible value, canonicalized to the known motion names.

        NX prefixes the value with a small direction glyph (``→ Distance``)
        and appends an arrow (``Distance between Points ↑``); match the name
        inside the OCR text instead of requiring an exact line.
        """
        lines = self.lines()
        try:
            label = self.label_line(lines=lines)
        except LookupError:
            return None
        texts = [label.text] + [item.text for item in
                                self._same_row(label, lines=lines)]
        joined = " ".join(texts)
        lowered = joined.lower().replace(" ", "")
        # The 322 px dialog truncates "Distance between Points" in OCR.
        if "radial" in lowered:
            return "Radial Distance"
        if "between" in lowered or "betwee" in lowered:
            return "Distance between Points"
        if "pointtopoint" in lowered or "from point" in lowered:
            return "Point to Point"
        for name in sorted(self.values or (), key=len, reverse=True):
            if name.lower() in joined.lower():
                return name
        raw = self.value()
        return raw


class PullFaceValue(TrimValue):
    """A numeric field below the Motion row (Distance)."""

    def __init__(self, dialog: "PullFaceDialog", label: str, *,
                 min_y: int = 170) -> None:
        super().__init__(dialog, label)
        self.min_y = min_y

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [line for line in source
                   if _label_key(line.text) == wanted
                   and line.y >= self.window.rect.y + self.min_y]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Pull Face value %r not found" % self.label)
        return matches[0]

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        """Fill the value field below the Motion row (not the Motion list)."""
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = self._row_y(line)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)


class PullFaceRow(_TrimPart):
    """A dynamic ``Specify ...`` row."""

    def __init__(self, dialog: "PullFaceDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(self.label)
        source = self.lines() if lines is None else list(lines)
        for item in sorted(source, key=lambda l: (l.y, l.x)):
            text = _label_key(item.text.lstrip(_CHECK_MARKS + " "))
            if text == wanted:
                return item
        raise LookupError("Pull Face row %r not found" % self.label)

    def activate(self) -> None:
        self.window.focus()
        line = self.line()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def _control(self, second: str, *, timeout: float = 10.0) -> Window:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      self._row_y(line))
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == second), None)
            if found is not None:
                found.focus()
                self.op.wait(0.4)
                return found
            time.sleep(0.25)
        raise RuntimeError("Pull Face %s dialog did not open" % second)


class PullFaceVectorRow(PullFaceRow):
    """The ``Specify Vector`` row: reverse icon, Vector dialog, palette."""

    #: Icon-only vector palette offsets below the row centre (NX 2606).
    QUICK_METHODS = MoveFaceVectorRow.QUICK_METHODS

    def vector_dialog(self) -> MoveFaceVectorDialog:
        return MoveFaceVectorDialog(self.dialog, self._control("Vector", timeout=10.0))

    def open_menu(self) -> None:
        """Open the icon-only vector-method palette."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      self._row_y(line))
        self.op.wait(0.9)

    def choose_method(self, method: str) -> None:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key == "face/plane_normal":
            key = "face_normal"
        if key == "curve/axis_vector":
            key = "curve_axis"
        if key not in self.QUICK_METHODS:
            raise ValueError("unknown vector method %r" % method)
        line = self.line()
        self.window.focus()
        arrow_x = self.window.rect.x + self.window.rect.width - 25
        anchor_y = self._row_y(line)
        self.op.click(arrow_x, anchor_y)
        self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + self.QUICK_METHODS[key])
        self.op.wait(0.6)

    def reverse(self) -> None:
        """Click the double-arrow reverse icon of the row."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 106,
                      self._row_y(line))
        self.op.wait(0.6)


class PullFacePointRow(PullFaceRow):
    """A ``Specify ... Point`` row; the ``...`` icon opens the Point dialog."""

    def point_dialog(self) -> MoveFacePointDialog:
        return MoveFacePointDialog(self.dialog, self._control("Point", timeout=10.0))


class PullFaceTransform(_TrimPart):
    """The **Transform** group."""

    def __init__(self, dialog: "PullFaceDialog") -> None:
        super().__init__(dialog)
        self.motion = PullFaceChoice(dialog, "Motion", PULL_FACE_MOTIONS)
        self.vector = PullFaceVectorRow(dialog, "Specify Vector")
        self.distance = PullFaceValue(dialog, "Distance")
        self.reverse_direction = TrimRowButton(dialog, "Reverse Direction")

    # ------------------------------------------------------------- group fold
    def header(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        rows = [line for line in source
                if _label_key(line.text) == "transform"
                and line.y < self.window.rect.y + 200]
        if not rows:
            raise LookupError("Pull Face Transform header not found")
        rows.sort(key=lambda item: item.y)
        return rows[0]

    def row_labels(self) -> list[str]:
        labels: list[str] = []
        for line in sorted(self.lines(), key=lambda l: l.y):
            text = line.text.lstrip(_CHECK_MARKS + " ").strip()
            if text.lower().startswith("specify ") and text not in labels:
                labels.append(text)
        return labels

    def expanded(self) -> bool:
        return bool(self.row_labels())

    def ensure_expanded(self, *, attempts: int = 4) -> bool:
        """Expand Transform and verify, tolerating NX collapsing it again."""
        for _attempt in range(attempts):
            if self.expanded():
                return True
            line = self.header()
            self.window.focus()
            self.op.click(self.window.rect.x + 22, self._row_y(line))
            self.op.wait(0.9)
            self.dialog.refresh()
            self.op.wait(0.2)
        return self.expanded()

    def expand(self) -> None:
        if self.expanded():
            return
        line = self.header()
        self.window.focus()
        self.op.click(self.window.rect.x + 22, self._row_y(line))
        self.op.wait(0.9)
        self.dialog.refresh()

    def collapse(self) -> None:
        if not self.expanded():
            return
        line = self.header()
        self.window.focus()
        self.op.click(self.window.rect.x + 22, self._row_y(line))
        self.op.wait(0.9)
        self.dialog.refresh()

    def toggle(self) -> None:
        line = self.header()
        self.window.focus()
        self.op.click(self.window.rect.x + 22, self._row_y(line))
        self.op.wait(0.9)
        self.dialog.refresh()

    # ---------------------------------------------------------------- motions
    def shortcuts_shown(self) -> bool:
        """True while the Motion row is replaced by its shortcut icons."""
        lines = self.lines()
        try:
            label = self.motion.label_line(lines=lines)
        except LookupError:
            return False
        value = self._value_line(label, lines=lines)
        if value is None:
            return True
        return not any(name.lower() in value.text.lower()
                       for name in PULL_FACE_MOTIONS)

    def show_shortcuts(self) -> None:
        if not self.shortcuts_shown():
            self.motion.open_menu().choose("Show Shortcuts")
            self.op.wait(0.8)

    def hide_shortcuts(self) -> None:
        if self.shortcuts_shown():
            try:
                self.motion.open_menu().choose("Hide Shortcuts")
            except (LookupError, ValueError):
                # The shortcut arrow itself opens the same menu.
                self._click_shortcut_arrow()
                self.op.wait(0.9)
            self.op.wait(0.8)

    def _click_shortcut_arrow(self) -> None:
        line = self.motion.label_line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 25,
                      self._row_y(line))
        self.op.wait(0.8)

    def choose_shortcut(self, name: str) -> None:
        """Click one of the four motion shortcut icons (shortcuts shown)."""
        match = _canonical(str(name), PULL_FACE_MOTIONS)
        if match is None:
            raise ValueError("unknown Pull Face motion: %r" % name)
        if not self.shortcuts_shown():
            self.show_shortcuts()
        index = PULL_FACE_MOTIONS.index(match)
        line = self.motion.label_line()
        # Four 24 px icons start at the Motion value; arrow is at the far right.
        x = self.window.rect.x + 168 + index * 22
        self.window.focus()
        self.op.click(x, self._row_y(line))
        self.op.wait(0.9)

    def mode(self) -> str | None:
        if not self.row_labels():
            self.ensure_expanded()
        labels = {label.lower() for label in self.row_labels()}
        if "specify from point" in labels:
            return "Point to Point"
        if "specify axis point" in labels:
            return "Radial Distance"
        if "specify origin point" in labels:
            return "Distance between Points"
        if labels:
            return "Distance"
        try:
            return self.motion.mode()
        except LookupError:
            return None

    def set_mode(self, name: str, *, _retry_radial: bool = True) -> str:
        match = _canonical(str(name), PULL_FACE_MOTIONS)
        if match is None:
            raise ValueError("unknown Pull Face motion: %r" % name)
        self.ensure_expanded()
        self.hide_shortcuts()
        self.ensure_expanded()
        current = self.mode()
        if current != match:
            last_error: Exception | None = None
            for attempt in range(3):
                try:
                    self._choose_motion(match)
                except Exception as exc:  # OCR-free click can still miss
                    last_error = exc
                self.op.wait(1.0)
                self.dialog.refresh()
                self.ensure_expanded()
                if self.mode() == match:
                    break
                # Fall back to the OCR menu for this attempt.
                menu = self.motion.open_menu()
                try:
                    menu.choose(match)
                except LookupError:
                    menu.close()
                self.op.wait(1.0)
                self.dialog.refresh()
                self.ensure_expanded()
                if self.mode() == match:
                    break
            else:
                raise LookupError(
                    "could not switch Pull Face Motion to %r" % match) from last_error
            self.op.wait(1.0)
            self.dialog.refresh()
            # NX collapses the dynamic rows after a Motion change.
            self.ensure_expanded()
        return match

    set_motion = set_mode

    def _motion_popup(self, *, timeout: float = 2.5) -> Window | None:
        """The Motion popup window below the dialog's top-right corner."""
        rect = self.window.rect
        deadline = time.time() + timeout
        while time.time() < deadline:
            for found in windows():
                if found.process != "ugraf.exe":
                    continue
                title = found.title.strip()
                if title not in ("", "CONTEXT_MENU@@::NO_NAME"):
                    continue
                if not (rect.x + 80 <= found.rect.x <= rect.x + rect.width):
                    continue
                if not (rect.y + 80 <= found.rect.y <= rect.y + 340):
                    continue
                if not (100 <= found.rect.width <= 260
                        and 60 <= found.rect.height <= 200):
                    continue
                return found
            time.sleep(0.15)
        return None

    def _choose_motion(self, name: str) -> None:
        """Choose a Motion list item by its fixed position.

        OCR occasionally drops the ``Radial Distance`` item (or merges the
        direction glyph into ``Distance``), so the popup is read from its own
        window rectangle and the item is clicked by index instead.
        """
        index = PULL_FACE_MOTIONS.index(name)
        self.window.focus()
        self.motion.open_menu()
        popup = self._motion_popup()
        if popup is None:
            raise LookupError("Pull Face Motion menu did not open")
        item_height = popup.rect.height / (len(PULL_FACE_MOTIONS) + 1)
        x = popup.rect.x + popup.rect.width // 2
        y = int(popup.rect.y + item_height * (index + 0.5))
        self.op.click(x, y)

    def reverse(self) -> None:
        """Reverse the pull direction with the vector row's double-arrow icon."""
        self.ensure_expanded()
        self.vector.reverse()

    def _row(self, label: str):
        if "vector" in label.lower():
            return PullFaceVectorRow(self.dialog, label)
        if "point" in label.lower():
            return PullFacePointRow(self.dialog, label)
        return PullFaceRow(self.dialog, label)

    def row(self, label: str):
        wanted = _label_key(label)
        for line in self.lines():
            if _label_key(line.text.lstrip(_CHECK_MARKS + " ")) == wanted:
                return self._row(label)
        raise LookupError("Pull Face row %r not found" % label)

    def rows(self):
        return [self._row(label) for label in self.row_labels()]

    def value(self, label: str) -> PullFaceValue:
        return PullFaceValue(self.dialog, label)


class PullFaceDialogOptions:
    """Title-bar gear menu (style, favorites, collapse, reset)."""

    def __init__(self, dialog: "PullFaceDialog") -> None:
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
        known = {_label_key(name) for name in PULL_FACE_GEAR_ITEMS}
        known.update({"dialogoptions", "pullface(less)", "pullface(more)",
                      "hidecollapsedgroups", "showcollapsedgroups",
                      "savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 20 <= item.y <= window.rect.y + 400
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Pull Face Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def set_style(self, style: str) -> None:
        menu = self.open_menu()
        for name in ("Pull Face (Less)", "Pull Face (More)"):
            if name.replace(" ", "").lower() in {
                    "".join(item.split()).lower() for item in menu.items}:
                if name.lower().endswith(style.lower() + ")"):
                    menu.choose(name)
                    self.op.wait(0.8)
                    return
        menu.close()

    def save_favorite(self) -> None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(0.8)

    def save_favorite_as(self) -> Window:
        self.open_menu().choose("Save Favorite As...")
        deadline = time.time() + 6.0
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and "favorite" in w.title.lower()), None)
            if found is not None:
                found.focus()
                self.op.wait(0.4)
                return found
            self.op.wait(0.25)
        raise LookupError("Save Favorite As dialog did not open")

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = {"".join(item.split()).lower() for item in menu.items}
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if name.replace(" ", "").lower() in keys:
                menu.choose(name)
                return
        menu.close()

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 200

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

    def close(self) -> None:
        self.open_menu().choose("Close")
        self.op.wait(0.8)


class PullFaceDialog:
    """The whole NX 2606 Pull Face dialog and its group objects."""

    TITLE = PULL_FACE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = PullFaceFace(self)
        self.transform = PullFaceTransform(self)
        self.preview = TrimCheck(self, "Preview")
        self.footer = TrimFooter(self)
        self.dialog_options = PullFaceDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 25.0) -> "PullFaceDialog":
        existing = _dialog_window()
        if existing is not None:
            dialog = cls(op, existing)
            dialog.window.focus()
            return dialog
        op.invoke_search_command(PULL_FACE_TITLE)
        deadline = time.time() + timeout
        found = None
        while time.time() < deadline:
            found = _dialog_window()
            if found is not None:
                break
            op.wait(0.25)
        if found is None:
            raise LookupError("Pull Face dialog did not appear")
        found.focus()
        op.wait(1.0)
        return cls(op, found)

    def refresh(self, *, timeout: float = 4.0) -> None:
        deadline = time.time() + timeout
        found = None
        while time.time() < deadline:
            found = _dialog_window()
            if found is not None:
                break
            self.op.wait(0.2)
        if found is None:
            raise LookupError("Pull Face dialog window not found")
        self.window = found
        self.face.window = found
        self.face.hud.window = found
        self.transform.window = found
        self.preview.window = found
        self.footer.window = found

    def exists(self) -> bool:
        return _dialog_window() is not None

    def message(self, *, timeout: float = 3.0) -> "PullFaceMessage | None":
        deadline = time.time() + timeout
        while time.time() < deadline:
            box = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == self.TITLE
                        and w.rect.width < 310), None)
            if box is not None:
                return PullFaceMessage(self, box)
            self.op.wait(0.2)
        return None

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def read_lines(self) -> list["OcrLine"]:
        return self.lines()

    def close_if_open(self) -> None:
        """Cancel the dialog when open (never Escape: that may close NX)."""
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
            "motion": None, "faces": None, "rows": None, "distance": None,
            "preview": None,
        }
        try:
            result["motion"] = self.transform.mode()
        except LookupError:
            pass
        try:
            result["faces"] = self.face.count()
        except LookupError:
            pass
        try:
            result["rows"] = self.transform.row_labels()
        except LookupError:
            pass
        try:
            result["distance"] = self.transform.distance.value()
        except LookupError:
            pass
        try:
            result["preview"] = self.preview.checked()
        except LookupError:
            pass
        return result
