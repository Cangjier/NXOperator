"""Objects for the NX 2606 **Law Extension** dialog.

``Law Extension`` (规律延伸) creates a law-controlled surface extension from
a base curve / base face (or reference vector).  It is reached from the
command search (Ctrl+Space ``Law Extension``) or Surface > Base > More.  The
docked panel is 322 px wide at the right edge of the 1832x1026 screen::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    le = op.open_law_extension()
    le.select_curve(800, 384)                  # Select Curve (1)
    le.select_face(800, 300)                   # Select Face (1), Preview on
    le.length.set_type("Linear")               # Constant / Linear / Cubic / ...
    le.length.toggles.show_shortcuts()         # Law Type becomes an icon row
    le.length.start.set(10)
    le.length.end.set(30)
    le.angle.value.set(90)
    le.angular_correction.set_checked(True)
    le.side.fold.expand()
    le.side.option.set("Symmetric")            # One-sided / Symmetric / Asymmetric
    le.footer.preview_off()
    le.footer.show_result()
    le.footer.apply()
    le.footer.ok()

Everything is real UI input (OCR + pointer/keyboard); no NX SDK is imported.

Dialog layout (NX 2606, English UI, recorded on 2026-12-31):

* **Top object type** - ``Face`` or ``Vector`` (plus ``Show Shortcuts``).
  In Face mode the ``Face`` group has ``Select Face (n)`` and
  ``Reverse Direction``; in Vector mode the ``Reference Vector`` group has a
  ``Specify Vector`` row with an in-viewport vector dial (click an arrow to
  infer a direction; the status bar reports e.g. ``Inferred Vector - vector
  direction of Z-axis``).
* **Curve** - ``Select Curve (n)`` with the curve-rule HUD (Single Curve /
  Connected Curves / Tangent Curves / Feature Curves / Face Edges / Sheet
  Edges / Body Edges) and an ``Options`` window (Chain Between, Tangent
  Angle (Degrees), Close).
* **Length Law** - ``Law Type`` (Constant / Linear / Cubic / By Equation /
  By Law Curve / Multi-transition).  ``Show Shortcuts`` turns the Law Type
  combo into a row of law-type icons and reveals the inline fields:
  Constant -> ``Value``; Linear -> ``Start`` / ``End``; By Equation ->
  ``Parameter`` / ``Function``; By Law Curve -> ``Select Law Curve (n)``,
  ``Select Base Line (n)``, ``Reverse Direction``; Multi-transition ->
  ``Specify New Location`` row and a collapsible ``Values along Spine``
  group.  ``Reset`` restores the law defaults.
* **Angle Law** - the same Law Type choices plus ``Angular Correction``.
* **Side** - ``Extension Side``: One-sided / Symmetric / Asymmetric.
* **Spine** - ``Method``: None / Curve (adds ``Select Curve (n)``) /
  Vector (adds ``Specify Vector``).
* **Miter** - ``Method``: None / Sharp / Blend.
* **Settings** - ``Project Curve onto Face``, ``Merge Faces if Possible``,
  ``Lock End Length/Angle Handles``, ``Advanced Curve Fit``; ``Tolerance``
  group with ``G0 (Position) mm`` and ``G1 (Tangent) deg``.
* **Footer** - ``Preview`` check box, ``Show Result`` (magnifier), ``OK`` /
  ``Apply`` / ``Cancel``.
* **Title bar** - gear menu (Law Extension (Less)/(More), Dialog Options,
  Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse
  Dialog, Reset, Help), Help ``?`` and Close ``X``.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimDialog,
    TrimDialogOptions,
    TrimMenu,
    TrimValue,
    _TrimPart,
    _canonical,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "LAW_EXTENSION_TITLE",
    "LAW_EXTENSION_ENTRY",
    "LAW_EXTENSION_OBJECT_TYPES",
    "LAW_EXTENSION_LAW_TYPES",
    "LAW_EXTENSION_SIDES",
    "LAW_EXTENSION_SPINE_METHODS",
    "LAW_EXTENSION_MITER_METHODS",
    "LAW_EXTENSION_SETTINGS_CHECKS",
    "LAW_EXTENSION_SETTINGS_TOLERANCE",
    "LAW_EXTENSION_CURVE_RULES",
    "LAW_EXTENSION_OPTIONS_TITLE",
    "LAW_EXTENSION_FOOTER_BUTTONS",
    "LAW_EXTENSION_GEAR_ITEMS",
    "LAW_EXTENSION_GROUP_ORDER",
    "LawExtensionDialog",
    "LawExtensionObjectType",
    "LawExtensionChoice",
    "LawExtensionField",
    "LawExtensionCheck",
    "LawExtensionFold",
    "LawExtensionSelection",
    "LawExtensionRowButton",
    "LawExtensionVectorRow",
    "LawExtensionLaw",
    "LawExtensionSide",
    "LawExtensionSpine",
    "LawExtensionMiter",
    "LawExtensionSettings",
    "LawExtensionReset",
    "LawExtensionFooter",
    "LawExtensionHud",
    "LawExtensionOptionsDialog",
    "LawExtensionDialogOptions",
    "open_law_extension",
]

LAW_EXTENSION_TITLE = "Law Extension"
LAW_EXTENSION_ENTRY = (
    "Ctrl+Space command search 'Law Extension' (or Surface > Base > More); "
    "Discovery Center also lists the command with its description"
)

#: Top object-type combo values (plus the Show Shortcuts toggle).
LAW_EXTENSION_OBJECT_TYPES = ("Face", "Vector")

#: Law Type choices of both the Length Law and the Angle Law.
LAW_EXTENSION_LAW_TYPES = (
    "Constant",
    "Linear",
    "Cubic",
    "By Equation",
    "By Law Curve",
    "Multi-transition",
)

#: Side > Extension Side values.
LAW_EXTENSION_SIDES = ("One-sided", "Symmetric", "Asymmetric")

#: Spine > Method values.
LAW_EXTENSION_SPINE_METHODS = ("None", "Curve", "Vector")

#: Miter > Method values.
LAW_EXTENSION_MITER_METHODS = ("None", "Sharp", "Blend")

#: Settings check boxes (shown when the Settings group is expanded).
LAW_EXTENSION_SETTINGS_CHECKS = (
    "Project Curve onto Face",
    "Merge Faces if Possible",
    "Lock End Length/Angle Handles",
    "Advanced Curve Fit",
)

#: Settings > Tolerance fields (OCR labels contain Position / Tangent).
LAW_EXTENSION_SETTINGS_TOLERANCE = ("Position", "Tangent")

#: Curve-rule HUD list, in screen order.
LAW_EXTENSION_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Sheet Edges",
    "Body Edges",
)

#: Window title of the HUD "..." options window.
LAW_EXTENSION_OPTIONS_TITLE = "Options"

#: Footer buttons.
LAW_EXTENSION_FOOTER_BUTTONS = ("OK", "Apply", "Cancel")

#: Title-bar gear menu items (Dialog Options submenu opens Less / More).
LAW_EXTENSION_GEAR_ITEMS = (
    "Law Extension (Less)",
    "Law Extension (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Collapsible / always-present dialog groups in screen order.
LAW_EXTENSION_GROUP_ORDER = (
    "Curve",
    "Face",
    "Reference Vector",
    "Length Law",
    "Angle Law",
    "Side",
    "Spine",
    "Miter",
    "Settings",
)

_GROUP_KEYS = {_label_key(name): name for name in LAW_EXTENSION_GROUP_ORDER}

# Child labels used to decide whether the collapsible groups are expanded.
_FOLD_CHILDREN = {
    "Side": ("Extension Side",),
    "Spine": ("Method", "Select Curve", "Specify Vector"),
    "Miter": ("Method",),
    "Settings": (
        "Project Curve onto Face",
        "Merge Faces if Possible",
        "Lock End Length/Angle Handles",
        "Advanced Curve Fit",
        "Tolerance",
        "G0 (Position)",
        "G1 (Tangent)",
    ),
}


def _headers(lines: Sequence["OcrLine"],
             rect) -> dict[str, "OcrLine"]:
    """Top-most OCR line of each dialog group header inside ``rect``."""
    found: dict[str, "OcrLine"] = {}
    for name in LAW_EXTENSION_GROUP_ORDER:
        wanted = _label_key(name)
        candidates = sorted(
            [line for line in lines
             if _label_key(line.text) == wanted
             and rect.x - 2 <= line.x <= rect.x + 140],
            key=lambda line: (line.y, line.x),
        )
        if name == "Face":
            curve = found.get("Curve")
            if curve is not None:
                candidates = [line for line in candidates
                              if line.y > curve.y + 5] or candidates
        if candidates:
            found[name] = candidates[0]
    return found


def _group_range(lines: Sequence["OcrLine"], rect, group: str
                 ) -> tuple[int, int]:
    headers = _headers(lines, rect)
    target = headers.get(group)
    if target is None:
        raise LookupError("Law Extension group %r not found" % group)
    below = sorted((header for header in headers.values()
                    if header.y > target.y + 5), key=lambda item: item.y)
    bottom = below[0].y if below else rect.y + rect.height + 500
    return target.y, bottom


def _is_checked(part: _TrimPart, line: "OcrLine") -> bool:
    return part._checkbox_checked(line)


def matching_index_ok(index: int, count: int) -> bool:
    """True when ``index`` is a valid position in a list of ``count`` items."""
    return 0 <= index < count


def _click_center(op, line: "OcrLine", *, wait: float = 0.6,
                  settle: float | None = None) -> None:
    op.click(*line.center)
    op.wait(settle if settle is not None else wait)


# --------------------------------------------------------------------------
# simple controls


class LawExtensionField(TrimValue):
    """A numeric / text field inside one group (Value, Start, End, ...).

    The dialog carries two ``Value`` labels (Length Law and Angle Law), two
    ``Method`` labels (Spine / Miter) and ``Start`` / ``End`` only appear for
    the Linear law; the label is therefore searched inside its group range.
    """

    def __init__(self, dialog: "LawExtensionDialog", label: str, *,
                 group: str, contains: bool = False) -> None:
        super().__init__(dialog, label)
        self.group = group
        self.contains = contains

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        explicit = lines is not None
        wanted = _label_key(self.label)
        for attempt in range(1 if explicit else 5):
            source = list(lines) if explicit else self.lines()
            try:
                top, bottom = _group_range(source, self.window.rect, self.group)
            except LookupError:
                if explicit:
                    raise
                self.op.wait(0.4)
                continue
            candidates = [
                line for line in source
                if ((wanted in _label_key(line.text)) if self.contains
                    else (_label_key(line.text) == wanted))
                and top < line.y < bottom
            ]
            candidates.sort(key=lambda line: (line.y, line.x))
            if candidates:
                return candidates[0]
            if not explicit:
                self.op.wait(0.4)
        raise LookupError(
            "Law Extension label %r not found in group %s"
            % (self.label, self.group)
        )

    def line(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> "OcrLine":
        return self.label_line(lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def _number_line(self, lines: Sequence["OcrLine"]
                     ) -> tuple["OcrLine", "OcrLine | None"]:
        label = self.label_line(lines=lines)
        same_row = [line for line in lines
                    if line is not label and abs(line.y - label.y) <= 12
                    and line.x > label.x + 40 and line.text.strip()]
        numbers = [line for line in same_row
                   if _first_number(line.text) is not None]
        numbers.sort(key=lambda line: line.x)
        if numbers:
            return label, numbers[0]
        same_row.sort(key=lambda line: line.x)
        return label, (same_row[0] if same_row else None)

    def value(self) -> float | None:
        lines = self.lines()
        _, number = self._number_line(lines)
        return _first_number(number.text) if number is not None else None

    def text(self) -> str:
        lines = self.lines()
        _, number = self._number_line(lines)
        return number.text.strip() if number is not None else ""

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        label, number = self._number_line(lines)
        rect = self.window.rect
        if number is not None:
            x = number.x + min(number.width // 2, 26) + 6
            y = number.y + max(4, number.height // 2)
        else:
            x = rect.x + rect.width - 62
            y = label.y + max(4, label.height // 2)
        self.window.focus()
        self.op.double_click(x, y)
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)


class LawExtensionCheck(TrimCheck):
    """A check box inside one group (Angular Correction, Settings boxes)."""

    def __init__(self, dialog: "LawExtensionDialog", label: str, *,
                 group: str) -> None:
        super().__init__(dialog, label, contains=True)
        self.group = group

    def line(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> "OcrLine":
        explicit = lines is not None
        wanted = _label_key(self.label)
        for attempt in range(1 if explicit else 5):
            source = list(lines) if explicit else self.lines()
            try:
                top, bottom = _group_range(source, self.window.rect, self.group)
            except LookupError:
                if explicit:
                    raise
                self.op.wait(0.4)
                continue
            candidates = [line for line in source
                          if wanted in _label_key(line.text)
                          and top < line.y < bottom]
            candidates.sort(key=lambda line: (line.y, line.x))
            if candidates:
                return candidates[0]
            if not explicit:
                self.op.wait(0.4)
        raise LookupError(
            "Law Extension check box %r not found in group %s"
            % (self.label, self.group)
        )

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def checked(self) -> bool:
        return _is_checked(self, self.line())

    def toggle(self) -> None:
        # The square check box sits at the dialog's left margin (about
        # rect.x + 26) on every Law Extension group row; the OCR label text
        # may start at the box or after it, so the box is clicked directly.
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 26,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.6)

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        last = None
        for _attempt in range(3):
            if self.checked() == state:
                return
            self.toggle()
            # let the check mark repaint / OCR refresh; moving the pointer
            # off the box removes the hover highlight which can confuse OCR
            self.op.move(900, 950)
            self.op.wait(0.8)
            last = self.checked()
        if last != state:
            raise RuntimeError(
                "Law Extension check box %r did not change to %s (disabled or "
                "the click missed)" % (self.label, state)
            )


class LawExtensionChoice(_TrimPart):
    """A combo box inside one group (Law Type, Extension Side, Method)."""

    def __init__(self, dialog: "LawExtensionDialog", label: str,
                 values: Sequence[str], *, group: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.values = tuple(values)
        self.group = group

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        explicit = lines is not None
        wanted = _label_key(self.label)
        for attempt in range(1 if explicit else 5):
            source = list(lines) if explicit else self.lines()
            try:
                top, bottom = _group_range(source, self.window.rect, self.group)
            except LookupError:
                if explicit:
                    raise
                self.op.wait(0.4)
                continue
            candidates = [line for line in source
                          if _label_key(line.text) == wanted
                          and top < line.y < bottom]
            candidates.sort(key=lambda line: (line.y, line.x))
            if candidates:
                return candidates[0]
            if not explicit:
                self.op.wait(0.4)
        # Fallback when the group header itself was missed by OCR: Law Type
        # appears twice (Length Law, then Angle Law) and Method twice (Spine,
        # then Miter) in screen order.
        source = list(lines) if explicit else self.lines()
        matches = sorted([line for line in source
                          if _label_key(line.text) == wanted],
                         key=lambda line: (line.y, line.x))
        if matches:
            index = {"Length Law": 0, "Spine": 0, "Angle Law": 1, "Miter": 1}.get(
                self.group, 0)
            if matching_index_ok(index, len(matches)):
                return matches[index]
            return matches[0]
        raise LookupError(
            "Law Extension combo label %r not found in group %s"
            % (self.label, self.group)
        )

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        lines = self.lines() if lines is None else list(lines)
        label = self.label_line(lines=lines)
        keys = {_label_key(value) for value in self.values}
        candidates = [line for line in lines
                      if line is not label and abs(line.y - label.y) <= 12
                      and line.x > label.x + 40
                      and _label_key(line.text) in keys]
        candidates.sort(key=lambda line: line.x)
        return candidates[0] if candidates else None

    def mode(self) -> str | None:
        lines = self.lines()
        line = self.value_line(lines=lines)
        if line is None:
            return None
        return _canonical(line.text, self.values)

    def open_menu(self) -> TrimMenu:
        # label_line() without explicit lines carries the group-header OCR
        # retry + index fallback (Law Type / Method appear twice in the dialog).
        label = self.label_line()
        rect = self.window.rect
        allowed = {_label_key(value) for value in self.values}
        allowed.update({"showshortcuts", "hideshortcuts"})
        point = (rect.x + rect.width - 26, label.y + max(4, label.height // 2))
        items: list["OcrLine"] = []
        # When Show Shortcuts is on the combo is an icon row whose dropdown
        # arrow sits a little further left; OCR of an early frame can also miss
        # the owner-drawn popup.  Try a few arrow offsets and poll for items.
        for offset in (-26, -32, -20, -38):
            point = (rect.x + rect.width + offset,
                     label.y + max(4, label.height // 2))
            self.window.focus()
            self.op.click(*point)
            items = []
            for _attempt in range(6):
                self.op.wait(0.45)
                full = self.op.ocr(full_screen=True)
                items = [line for line in full
                         if rect.x - 10 <= line.x <= rect.x + rect.width + 140
                         and label.y + 2 <= line.y <= label.y + 320
                         and _label_key(line.text) in allowed]
                if len(items) >= 2:
                    break
            if len(items) >= 2:
                break
            # dismiss a half-open popup by clicking the dialog title bar
            self.op.click(rect.x + 40, rect.y + 12)
            self.op.wait(0.4)
        items.sort(key=lambda line: (line.y, line.x))
        return TrimMenu(self.dialog, label.y, items, point)

    def set(self, item: str, *, wait: float = 0.9) -> str:
        match = _canonical(str(item), self.values)
        if match is None:
            raise ValueError(
                "unknown Law Extension %s value: %r (expected one of %s)"
                % (self.label, item, ", ".join(self.values))
            )
        menu = self.open_menu()
        menu.choose(match, exact=True)
        self.op.wait(wait)
        return match

    #: alias used by the manual: ``side.option.set(...)``
    def choose(self, item: str) -> str:
        return self.set(item)


class LawExtensionRowButton(_TrimPart):
    """A clickable row inside a group (Reverse Direction, Specify New Location)."""

    def __init__(self, dialog: "LawExtensionDialog", label: str, *,
                 group: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.group = group

    def line(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> "OcrLine":
        lines = self.lines() if lines is None else list(lines)
        top, bottom = _group_range(lines, self.window.rect, self.group)
        wanted = _label_key(self.label)
        candidates = [line for line in lines
                      if wanted in _label_key(line.text)
                      and top < line.y < bottom]
        candidates.sort(key=lambda line: (line.y, line.x))
        if not candidates:
            raise LookupError(
                "Law Extension row %r not found in group %s"
                % (self.label, self.group)
            )
        return candidates[0]

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def click(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)


class LawExtensionReset(_TrimPart):
    """The Angle Law ``Reset`` button (circular arrow at the row's right side)."""

    def __init__(self, dialog: "LawExtensionDialog") -> None:
        super().__init__(dialog)

    def line(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> "OcrLine":
        lines = self.lines() if lines is None else list(lines)
        top, bottom = _group_range(lines, self.window.rect, "Angle Law")
        candidates = [line for line in lines
                      if _label_key(line.text) == "reset"
                      and top < line.y < bottom]
        candidates.sort(key=lambda line: (line.y, line.x))
        if not candidates:
            raise LookupError("Law Extension Angle Law Reset row not found")
        return candidates[0]

    def click(self) -> None:
        line = self.line()
        rect = self.window.rect
        self.window.focus()
        self.op.click(rect.x + rect.width - 46,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)


class LawExtensionSelection(_TrimPart):
    """A ``Select Curve (n)`` / ``Select Face (n)`` / ``Select Law Curve (n)``
    / ``Select Base Line (n)`` pick row inside one group."""

    def __init__(self, dialog: "LawExtensionDialog", label: str,
                 pattern: str, *, group: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.pattern = re.compile(pattern, re.IGNORECASE)
        self.group = group

    def row(self, *, lines: Sequence["OcrLine"] | None = None
            ) -> "OcrLine":
        explicit = lines is not None
        for attempt in range(1 if explicit else 5):
            source = list(lines) if explicit else self.lines()
            try:
                top, bottom = _group_range(source, self.window.rect, self.group)
            except LookupError:
                if explicit:
                    raise
                self.op.wait(0.4)
                continue
            candidates = [line for line in source
                          if self.pattern.search(line.text)
                          and top < line.y < bottom]
            candidates.sort(key=lambda line: (line.y, line.x))
            if candidates:
                return candidates[0]
            if not explicit:
                self.op.wait(0.4)
        raise LookupError(
            "Law Extension selection row %r not found in group %s"
            % (self.label, self.group)
        )

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        text = self.row().text
        match = re.search(r"\((\d+)\)", text)
        return int(match.group(1)) if match else 0

    def active(self) -> bool:
        """True when the row is the orange (active) picker of the dialog."""
        try:
            lines = self.lines()
            row = self.row(lines=lines)
            shot = self.op.screenshot(window=self.window)
            rect = self.window.rect
            # Sample the row's orange fill right of the text: x = rect.x+25
            # would hit the red required asterisk on some OCR frames.
            x = rect.x + 95
            y = row.y + max(4, row.height // 2)
            r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
            return r > g > b and r - b > 25
        except Exception:  # noqa: BLE001
            return False

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def pick_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick in the viewport without touching the row (row already active)."""
        self.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(6):
            if value > 0:
                break
            self.op.wait(0.4)
            value = self.count()
        return value

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        before = self.count()
        # Clicking an already-active row toggles it off, so only activate the
        # row when it is not the orange picker right now.
        if not self.active():
            self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.45)
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        row = self.row(lines=lines)
        rect = self.window.rect
        before = self.count()
        # The X icon sits on the same row (Curve / Vector) or, for the Face row
        # and Select Base Line row, one line below next to Reverse Direction.
        clears = [line for line in lines
                  if line is not row
                  and row.y - 8 <= line.y <= row.y + 52
                  and line.x > row.x + 100
                  and line.text.strip() in ("X", "x", "×", "✕", "✖")]
        clears.sort(key=lambda line: (abs(line.y - row.y), -line.x))
        points = [tuple(line.center) for line in clears]
        points += [
            (rect.x + rect.width - 100, row.y + max(4, row.height // 2)),
            (rect.x + rect.width - 27, row.y + row.height + 26),
            (rect.x + rect.width - 100, row.y + row.height + 26),
        ]
        self.window.focus()
        for point in points:
            self.op.click(int(point[0]), int(point[1]))
            self.op.wait(0.8)
            try:
                if self.count() < before:
                    return
            except LookupError:
                return
        # last resort: report through count rather than silently pretending
        if self.count() >= before:
            raise RuntimeError(
                "Law Extension selection row %r could not be cleared" % self.label)


class LawExtensionVectorRow(_TrimPart):
    """The ``Specify Vector`` pick row of the Reference Vector or Spine group."""

    def __init__(self, dialog: "LawExtensionDialog", *, group: str) -> None:
        super().__init__(dialog)
        self.group = group

    def row(self, *, lines: Sequence["OcrLine"] | None = None
            ) -> "OcrLine":
        lines = self.lines() if lines is None else list(lines)
        top, bottom = _group_range(lines, self.window.rect, self.group)
        candidates = [line for line in lines
                      if "specifyvector" in _label_key(line.text)
                      and top < line.y < bottom]
        candidates.sort(key=lambda line: (line.y, line.x))
        if not candidates:
            raise LookupError(
                "Law Extension Specify Vector row not found in group %s"
                % self.group
            )
        return candidates[0]

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def pick_inferred(self, x: int, y: int, *, settle: float = 1.2) -> None:
        """Click an arrow of the in-viewport vector dial (Inferred Vector)."""
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    def clear(self) -> None:
        lines = self.lines()
        row = self.row(lines=lines)
        rect = self.window.rect
        clears = [line for line in lines
                  if line is not row
                  and row.y - 8 <= line.y <= row.y + 52
                  and line.x > row.x + 100
                  and line.text.strip() in ("X", "x", "×", "✕", "✖")]
        clears.sort(key=lambda line: (abs(line.y - row.y), -line.x))
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        else:
            self.op.click(rect.x + rect.width - 100,
                          row.y + max(4, row.height // 2))
        self.op.wait(0.7)


class LawExtensionFold(_TrimPart):
    """A collapsible group header (Side / Spine / Miter / Settings)."""

    def __init__(self, dialog: "LawExtensionDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def header(self, *, lines: Sequence["OcrLine"] | None = None
               ) -> "OcrLine":
        lines = self.lines() if lines is None else list(lines)
        if self.label in LAW_EXTENSION_GROUP_ORDER:
            headers = _headers(lines, self.window.rect)
            header = headers.get(self.label)
            if header is None:
                raise LookupError(
                    "Law Extension group header %r not found" % self.label
                )
            return header
        # nested sub-group such as Values along Spine inside a law group
        return self.dialog.find(self.label, exact=True, lines=lines)

    def expanded(self) -> bool:
        if self.label not in _FOLD_CHILDREN:
            # nested sub-groups (Values along Spine) have no fixed child label
            return False
        children = tuple(_label_key(name) for name in _FOLD_CHILDREN[self.label])
        for _attempt in range(3):
            lines = self.lines()
            headers = _headers(lines, self.window.rect)
            header = headers.get(self.label)
            if header is None:
                continue
            below = sorted((item for item in headers.values()
                            if item.y > header.y + 5), key=lambda item: item.y)
            rect = self.window.rect
            bottom = below[0].y if below else rect.y + rect.height + 60
            for line in lines:
                if not (header.y + 5 < line.y < bottom):
                    continue
                key = _label_key(line.text)
                if any(child in key for child in children):
                    return True
            self.op.wait(0.3)
        return False

    def click(self) -> None:
        header = self.header()
        self.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.7)

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class _LawExtensionToggles:
    """``Show Shortcuts`` / ``Hide Shortcuts`` entries of a Law Type combo."""

    def __init__(self, law: "LawExtensionLaw") -> None:
        self.law = law
        self.parent = law

    def menu_items(self) -> list[str]:
        menu = self.law.type.open_menu()
        try:
            return list(menu.items)
        finally:
            menu.close()

    def shortcuts_shown(self) -> bool:
        """True when the Law Type combo is the icon row (shortcuts shown)."""
        lines = self.law.type.lines()
        return self.law.type.value_line(lines=lines) is None

    def show_shortcuts(self) -> None:
        menu = self.law.type.open_menu()
        keys = [_menu_key(item).lower() for item in menu.items]
        if "showshortcuts" in keys:
            menu.choose("Show Shortcuts", exact=True)
            self.law.op.wait(0.8)
            return
        menu.close()

    def hide_shortcuts(self) -> None:
        menu = self.law.type.open_menu()
        keys = [_menu_key(item).lower() for item in menu.items]
        if "hideshortcuts" in keys:
            menu.choose("Hide Shortcuts", exact=True)
            self.law.op.wait(0.8)
            return
        menu.close()

    def toggle(self) -> None:
        if self.shortcuts_shown():
            self.hide_shortcuts()
        else:
            self.show_shortcuts()


class LawExtensionLaw:
    """One of the two law groups: ``Length Law`` or ``Angle Law``."""

    def __init__(self, dialog: "LawExtensionDialog", group: str) -> None:
        self.dialog = dialog
        self.group = group
        self.op = dialog.op
        self.type = LawExtensionChoice(dialog, "Law Type",
                                       LAW_EXTENSION_LAW_TYPES, group=group)
        self.value = LawExtensionField(dialog, "Value", group=group)
        self.start = LawExtensionField(dialog, "Start", group=group)
        self.end = LawExtensionField(dialog, "End", group=group)
        self.parameter = LawExtensionField(dialog, "Parameter", group=group)
        self.function = LawExtensionField(dialog, "Function", group=group)
        self.law_curve = LawExtensionSelection(
            dialog, "Law Curve", r"Select\s*Law\s*Curve\s*\(\d+\)", group=group)
        self.base_line = LawExtensionSelection(
            dialog, "Base Line", r"Select\s*Base\s*Line\s*\(\d+\)", group=group)
        self.reverse_direction = LawExtensionRowButton(
            dialog, "Reverse Direction", group=group)
        self.new_location = LawExtensionRowButton(
            dialog, "Specify New Location", group=group)
        self.values_along_spine = LawExtensionFold(
            dialog, "Values along Spine")
        self.toggles = _LawExtensionToggles(self)

    # lifecycle
    def refresh(self) -> None:  # pragma: no cover - thin helper
        self.dialog.refresh()

    def type_menu(self) -> TrimMenu:
        return self.type.open_menu()

    def set_type(self, name: str) -> str:
        return self.type.set(name)

    def field(self, name: str) -> LawExtensionField:
        mapping = {
            "value": self.value,
            "start": self.start,
            "end": self.end,
            "parameter": self.parameter,
            "function": self.function,
        }
        key = name.strip().lower()
        if key not in mapping:
            raise ValueError("unknown law field: %r" % name)
        return mapping[key]


class LawExtensionSide:
    """Side group: Extension Side combo."""

    def __init__(self, dialog: "LawExtensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LawExtensionFold(dialog, "Side")
        self.option = LawExtensionChoice(dialog, "Extension Side",
                                         LAW_EXTENSION_SIDES, group="Side")

    @property
    def value(self) -> str | None:
        return self.option.mode()

    def set(self, name: str) -> str:
        return self.option.set(name)


class LawExtensionSpine:
    """Spine group: Method None / Curve / Vector plus its pick rows."""

    def __init__(self, dialog: "LawExtensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LawExtensionFold(dialog, "Spine")
        self.method = LawExtensionChoice(dialog, "Method",
                                         LAW_EXTENSION_SPINE_METHODS,
                                         group="Spine")
        self.curve = LawExtensionSelection(
            dialog, "Curve", r"Select\s*Curve\s*\(\d+\)", group="Spine")
        self.vector = LawExtensionVectorRow(dialog, group="Spine")

    @property
    def value(self) -> str | None:
        return self.method.mode()

    def set(self, name: str) -> str:
        return self.method.set(name)


class LawExtensionMiter:
    """Miter group: Method None / Sharp / Blend."""

    def __init__(self, dialog: "LawExtensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LawExtensionFold(dialog, "Miter")
        self.method = LawExtensionChoice(dialog, "Method",
                                         LAW_EXTENSION_MITER_METHODS,
                                         group="Miter")

    @property
    def value(self) -> str | None:
        return self.method.mode()

    def set(self, name: str) -> str:
        return self.method.set(name)


class LawExtensionSettings:
    """Settings group: four check boxes and the Tolerance fields."""

    def __init__(self, dialog: "LawExtensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LawExtensionFold(dialog, "Settings")
        self.project_curve = LawExtensionCheck(
            dialog, "Project Curve onto Face", group="Settings")
        self.merge_faces = LawExtensionCheck(
            dialog, "Merge Faces if Possible", group="Settings")
        self.lock_end_handles = LawExtensionCheck(
            dialog, "Lock End Length/Angle Handles", group="Settings")
        self.advanced_curve_fit = LawExtensionCheck(
            dialog, "Advanced Curve Fit", group="Settings")
        self.g0 = LawExtensionField(dialog, "Position", group="Settings",
                                    contains=True)
        self.g1 = LawExtensionField(dialog, "Tangent", group="Settings",
                                    contains=True)

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict[str, object]:
        return {
            "project_curve_onto_face": self.project_curve.checked(),
            "merge_faces_if_possible": self.merge_faces.checked(),
            "lock_end_handles": self.lock_end_handles.checked(),
            "advanced_curve_fit": self.advanced_curve_fit.checked(),
            "g0_position": self.g0.value(),
            "g1_tangent": self.g1.value(),
        }


class LawExtensionObjectType(_TrimPart):
    """The top combo: ``Face`` or ``Vector`` (plus Show Shortcuts)."""

    def __init__(self, dialog: "LawExtensionDialog") -> None:
        super().__init__(dialog)

    def line(self, *, lines: Sequence["OcrLine"] | None = None
             ) -> "OcrLine":
        lines = self.lines() if lines is None else list(lines)
        rect = self.window.rect
        candidates = [line for line in lines
                      if _label_key(line.text) in ("face", "vector")
                      and rect.y + 25 <= line.y <= rect.y + 70]
        candidates.sort(key=lambda line: (line.y, line.x))
        if not candidates:
            raise LookupError("Law Extension object-type combo not found")
        return candidates[0]

    def mode(self) -> str | None:
        return _canonical(self.line().text, LAW_EXTENSION_OBJECT_TYPES)

    def open_menu(self) -> TrimMenu:
        lines = self.lines()
        line = self.line(lines=lines)
        rect = self.window.rect
        point = (rect.x + rect.width - 26, line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        allowed = {_label_key(value) for value in LAW_EXTENSION_OBJECT_TYPES}
        allowed.update({"showshortcuts", "hideshortcuts"})
        items: list["OcrLine"] = []
        for _attempt in range(6):
            self.op.wait(0.5)
            full = self.op.ocr(full_screen=True)
            items = [item for item in full
                     if rect.x - 10 <= item.x <= rect.x + rect.width + 40
                     and line.y + line.height + 2 <= item.y <= line.y + 150
                     and _label_key(item.text) in allowed]
            if items:
                break
        items.sort(key=lambda item: (item.y, item.x))
        return TrimMenu(self.dialog, line.y, items, point)

    def set(self, name: str) -> str:
        match = _canonical(str(name), LAW_EXTENSION_OBJECT_TYPES)
        if match is None:
            raise ValueError(
                "unknown Law Extension object type: %r (expected Face or Vector)"
                % name
            )
        menu = self.open_menu()
        menu.choose(match, exact=True)
        self.op.wait(0.9)
        return match


class LawExtensionFooter(_TrimPart):
    """Preview check box, Show Result, OK / Apply / Cancel."""

    def preview_enabled(self) -> bool:
        lines = self.lines()
        matches = [item for item in lines if _label_key(item.text) == "preview"]
        if not matches:
            return False
        matches.sort(key=lambda item: item.y)
        return self._checkbox_checked(matches[0])

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.9)

    def preview_on(self) -> None:
        if not self.preview_enabled():
            self.toggle_preview()

    def preview_off(self) -> None:
        if self.preview_enabled():
            self.toggle_preview()

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def _button(self, kind: str) -> "OcrLine":
        lines = self.lines()
        rect = self.window.rect
        footer = [line for line in lines
                  if line.y >= rect.y + rect.height - 85]
        chosen = None
        for line in sorted(footer, key=lambda item: (-item.y, item.x)):
            key = _label_key(line.text)
            if kind == "ok" and key.startswith("ok") and key not in ("ok",):
                chosen = line
                break
            if kind == "apply" and key == "apply":
                chosen = line
                break
            if kind == "cancel" and key == "cancel":
                chosen = line
                break
        if chosen is None:
            chosen = self.find({"ok": "OK", "apply": "Apply", "cancel": "Cancel"}[kind])
        self.window.focus()
        self.op.click(*chosen.center)
        self.op.wait(1.8 if kind != "cancel" else 1.0)
        return chosen

    def ok(self) -> None:
        self._button("ok")

    def apply(self) -> None:
        self._button("apply")

    def cancel(self) -> None:
        self._button("cancel")

    def buttons(self) -> dict[str, str]:
        lines = self.lines()
        rect = self.window.rect
        out: dict[str, str] = {}
        for line in lines:
            if line.y < rect.y + rect.height - 85:
                continue
            key = _label_key(line.text)
            if key.startswith("ok"):
                out["ok"] = line.text.strip()
            elif key == "apply":
                out["apply"] = line.text.strip()
            elif key == "cancel":
                out["cancel"] = line.text.strip()
        return out


class LawExtensionOptionsDialog:
    """Curve-rule HUD ``...`` -> ``Options`` window."""

    TITLE = LAW_EXTENSION_OPTIONS_TITLE

    def __init__(self, dialog: "LawExtensionDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " | ".join(line.text.strip() for line in self.lines())

    def close(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "close":
                self.op.click(*line.center)
                self.op.wait(0.6)
                return
        self.window.focus()
        self.op.key("escape")
        self.op.wait(0.6)


class LawExtensionHud:
    """The in-viewport curve-rule toolbar (combo, three icons, ``...``)."""

    def __init__(self, dialog: "LawExtensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rule_line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in LAW_EXTENSION_CURVE_RULES}
        dialog_left = self.dialog.window.rect.x
        candidates = [line for line in full
                      if _label_key(line.text) in keys
                      and 760 <= line.x <= dialog_left - 140
                      and 175 <= line.y <= 290]
        candidates.sort(key=lambda line: (line.y, line.x))
        if not candidates:
            raise LookupError("Law Extension curve-rule HUD not found")
        return candidates[0]

    def rule(self) -> str | None:
        return _canonical(self.rule_line().text, LAW_EXTENSION_CURVE_RULES)

    def _arrow_point(self) -> tuple[int, int]:
        line = self.rule_line()
        return (line.x + line.width + 55, line.y + max(4, line.height // 2))

    def open_rule_menu(self) -> TrimMenu:
        line = self.rule_line()
        point = self._arrow_point()
        self.op.click(*point)
        allowed = {_label_key(name) for name in LAW_EXTENSION_CURVE_RULES}
        items: list["OcrLine"] = []
        # NX paints the owner-drawn dropdown a moment after the click; OCR of
        # an early frame only sees the HUD, so poll until the items appear.
        for _attempt in range(6):
            self.op.wait(0.5)
            full = self.op.ocr(full_screen=True)
            items = [item for item in full
                     if line.x - 80 <= item.x <= line.x + line.width + 300
                     and line.y + 4 <= item.y <= line.y + 340
                     and _label_key(item.text) in allowed]
            if len(items) >= 2:
                break
        items.sort(key=lambda item: (item.y, item.x))
        return TrimMenu(self.dialog, line.y, items, point)

    def set_rule(self, name: str) -> str:
        match = _canonical(str(name), LAW_EXTENSION_CURVE_RULES)
        if match is None:
            raise ValueError("unknown curve rule: %r" % name)
        menu = self.open_rule_menu()
        menu.choose(match, exact=True)
        self.op.wait(0.8)
        return match

    def open_options(self) -> LawExtensionOptionsDialog:
        line = self.rule_line()
        point = (line.x + line.width + 180,
                 line.y + max(4, line.height // 2))
        window = None
        for _attempt in range(2):
            self.op.click(*point)
            deadline = time.time() + 5.0
            while time.time() < deadline:
                window = next((item for item in windows()
                               if item.process == "ugraf.exe"
                               and item.title.strip() == LAW_EXTENSION_OPTIONS_TITLE),
                              None)
                if window is not None:
                    break
                time.sleep(0.2)
            if window is not None:
                break
            # the HUD may have shifted after a failed first click
            line = self.rule_line()
            point = (line.x + line.width + 180,
                     line.y + max(4, line.height // 2))
        if window is None:
            raise RuntimeError("Law Extension curve HUD Options window did not open")
        return LawExtensionOptionsDialog(self.dialog, window)


class LawExtensionDialogOptions(TrimDialogOptions):
    """Title-bar gear menu with the Law Extension item names."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        known = {_label_key(name) for name in LAW_EXTENSION_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset",
                      "help", "help(f1)", "f1"})
        popup: list["OcrLine"] = []
        for _attempt in range(6):
            self.op.wait(0.5)
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if window.rect.x - 60 <= item.x <= window.rect.x + 260
                     and window.rect.y + 14 <= item.y <= window.rect.y + 420
                     and _label_key(item.text) in known]
            if popup:
                break
        popup.sort(key=lambda item: (item.y, item.x))
        if not popup:
            raise LookupError("Law Extension Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def items(self) -> list[str]:
        menu = self.open_menu()
        try:
            return list(menu.items)
        finally:
            menu.close()


# --------------------------------------------------------------------------
# the dialog


class LawExtensionDialog(TrimDialog):
    """The whole NX 2606 Law Extension dialog and its group objects."""

    TITLE = LAW_EXTENSION_TITLE

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0
             ) -> "LawExtensionDialog":
        """Return the open Law Extension dialog, opening it through Ctrl+Space."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.wait(0.3)
            results = op.search("Law Extension", settle=1.0, timeout=6.0)
            hit = next((item for item in results
                        if _label_key(item.name) == _label_key("Law Extension")),
                       None)
            if hit is None:
                op.chord("esc")
                op.wait(0.4)
                results = op.search("Law Extension", settle=1.2, timeout=8.0)
                hit = next((item for item in results
                            if _label_key(item.name)
                            == _label_key("Law Extension")), None)
            if hit is None:
                raise LookupError(
                    "NX command search did not list Law Extension: %r"
                    % [item.name for item in results]
                )
            op.click(*hit.center)
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Law Extension dialog did not appear")
        existing.focus()
        op.wait(0.8)
        return cls(op, existing)

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window)
        self.object_type = LawExtensionObjectType(self)
        self.curve = LawExtensionSelection(
            self, "Curve", r"Select\s*Curve\s*\(\d+\)", group="Curve")
        self.face = LawExtensionSelection(
            self, "Face", r"Select\s*Face\s*\(\d+\)", group="Face")
        self.reverse_direction = LawExtensionRowButton(
            self, "Reverse Direction", group="Face")
        self.length = LawExtensionLaw(self, "Length Law")
        self.angle = LawExtensionLaw(self, "Angle Law")
        self.angular_correction = LawExtensionCheck(
            self, "Angular Correction", group="Angle Law")
        self.angle_reset = LawExtensionReset(self)
        self.side = LawExtensionSide(self)
        self.spine = LawExtensionSpine(self)
        self.miter = LawExtensionMiter(self)
        self.settings = LawExtensionSettings(self)
        self.vector = LawExtensionVectorRow(self, group="Reference Vector")
        self.footer = LawExtensionFooter(self)
        self.hud = LawExtensionHud(self)
        self.dialog_options = LawExtensionDialogOptions(self)

    # ------------------------------------------------------------- helpers
    def group_range(self, lines: Sequence["OcrLine"], group: str
                    ) -> tuple[int, int]:
        self.refresh()
        return _group_range(lines, self.window.rect, group)

    def headers(self, lines: Sequence["OcrLine"]) -> dict[str, "OcrLine"]:
        self.refresh()
        return _headers(lines, self.window.rect)

    def mode(self) -> str | None:
        return self.object_type.mode()

    def set_mode(self, name: str) -> str:
        return self.object_type.set(name)

    # ---------------------------------------------------------- selections
    def select_curve(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick the base curve in the viewport.

        After opening or gear > Reset the Curve row is already the active
        orange picker, so the curve is picked directly; only when that pick
        does not register is the Select Curve row clicked first (clicking an
        already-active row would toggle the picker off).
        """
        before = self.curve.count()
        self.op.focus()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.curve.count()
        for _attempt in range(4):
            if value > before:
                return value
            self.op.wait(0.4)
            value = self.curve.count()
        self.curve.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.curve.count()
        for _attempt in range(6):
            if value > before:
                break
            self.op.wait(0.4)
            value = self.curve.count()
        return value

    def select_face(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.face.select_at(x, y, settle=settle)

    def clear_curve(self) -> None:
        """Clear the base curve (and the other selections) through gear > Reset.

        NX 2606's Curve row has no clear X: its two buttons are intent icons
        (the crossed arrows button and the curve-type button).  Gear > Reset
        is the documented way to empty both selection rows; it also restores
        the law values to their defaults.
        """
        self.dialog_options.reset()
        # NX clears the preview first and repaints the selection-row labels a
        # moment later; give the OCR a settled frame.
        self.op.move(900, 950)
        self.op.wait(1.8)

    def clear_face(self) -> None:
        """Clear the base face selection through gear > Reset.

        NX 2606 shows no clear X on the Face row: the crossed-arrow button
        under the row belongs to ``Reverse Direction`` and the cube button is
        the face-type icon.  Switching to Vector and back to Face restores the
        previous face selection, so Reset (which empties both selection rows
        and restores the law defaults) is used here as well.
        """
        self.dialog_options.reset()
        self.op.move(900, 950)
        self.op.wait(1.8)

    def reverse_face(self) -> None:
        self.reverse_direction.click()

    def vector_pick(self, x: int, y: int, *, settle: float = 1.2) -> None:
        self.vector.pick_inferred(x, y, settle=settle)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    # ------------------------------------------------------------ snapshots
    def state(self) -> dict[str, object]:
        """Read the controls the manual operator can observe through OCR."""
        lines = self.lines()
        out: dict[str, object] = {"mode": self.mode()}
        for key, reader in (
            ("curve_count", self.curve.count),
            ("face_count", self.face.count),
            ("length_type", self.length.type.mode),
            ("angle_type", self.angle.type.mode),
            ("length_value", self.length.value.value),
            ("angle_value", self.angle.value.value),
            ("angular_correction", self.angular_correction.checked),
            ("preview", self.footer.preview_enabled),
            ("footer", self.footer.buttons),
        ):
            try:
                out[key] = reader()
            except LookupError:
                out[key] = None
        return out

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        self.refresh()
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path)
        self.op.wait(0.5)


def open_law_extension(op: "NXOperator", *, timeout: float = 30.0
                       ) -> LawExtensionDialog:
    """Convenience wrapper: :meth:`LawExtensionDialog.open`."""
    return LawExtensionDialog.open(op, timeout=timeout)
