"""Objects for the NX 2606 **Wrap/Unwrap Curve** dialog.

Wrap/Unwrap Curve wraps curves and points from a tangent plane onto a
conical, cylindrical or ruled developable face, and unwraps curves and points
from such a face back onto a tangent plane.  It is opened from the Curve
ribbon (Derived Curve group) or from the command search (Ctrl+Space
``Wrap/Unwrap Curve``); the dialog is a 322 px wide docked window at the right
edge of a 1832x1026 screen titled ``Wrap/Unwrap Curve``::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    wc = op.open_wrap_unwrap_curve()
    wc.type.set_type("Wrap")                  # Wrap | Unwrap
    wc.curve.hud.choose_rule("Connected Curves")
    wc.curve.select_at(875, 758)              # pick curves in the viewport
    wc.face.select_at(1100, 520)              # cylindrical face
    wc.plane.select.select_at(880, 745)       # tangent datum plane
    wc.settings.expand()
    wc.settings.associative.set_checked(False)
    wc.settings.distance_tolerance.set(0.02)
    wc.settings.angle_tolerance.set(0.5)
    wc.footer.toggle_preview()
    wc.footer.show_result()
    wc.footer.apply()                         # commits, clears the selections
    wc.footer.ok()                            # commits and closes
    wc.footer.cancel()
    wc.alerts()                               # e.g. "No output curves produced."

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Dialog structure (NX 2606):

* **Type** - ``Wrap`` (default) and ``Unwrap``.
* **Curve or Point** - ``Select Curve or Point (n)`` with a viewport Curve Rule
  HUD: ``Single Curve`` / ``Connected Curves`` / ``Tangent Curves`` /
  ``Feature Curves`` / ``Face Edges`` / ``Sheet Edges`` /
  ``Region Boundary Curves`` / ``Curves in Group`` / ``Infer Curves``.  Two
  icon toggles sit beside the rule list and ``...`` opens the **Options**
  window (``Chain Between``, ``Tangent Angle (Degrees)``, ``Close``).
* **Face** - ``Select Face (n)``: a conical, cylindrical or ruled developable
  face; multiple faces of the same cone/cylinder may be picked.
* **Plane** - ``Select Object (n)`` picks a datum plane / planar face tangent
  to the wrap face; ``Specify Plane`` opens the plane-constructor HUD
  (``Tangent Faces`` / ``Single Curve`` fields plus the plane dialog icons).
* **Settings** - ``Associative`` (default on), ``Cut Line Angle`` (shown when
  the plane is a constructed Specify Plane plane; default 180 and hidden when
  a datum plane object is selected), ``Distance Tolerance`` (0.010 mm) and
  ``Angle Tolerance`` (0.500 degrees).
* **Footer** - ``Preview`` (default on), ``Show Result``, ``OK`` / ``Apply`` /
  ``Cancel``.  OK/Apply are disabled until curve, face and plane are valid.
* **Title bar** - gear menu (Curve (Less)/(More), Dialog Options, Save
  Favorite, Save Favorite As..., Show/Hide Collapsed Groups, Collapse Dialog,
  Reset, Help (F1)), Help and Close.
* **Validation** - committing a wrap whose curves cannot be developed onto the
  face raises the owner-drawn alert ``Wrap/Unwrap: No output curves
  produced.`` and leaves the dialog open with the selections intact.
"""
from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "WRAP_UNWRAP_TITLE",
    "WRAP_UNWRAP_TYPES",
    "WRAP_UNWRAP_RULES",
    "WRAP_UNWRAP_GEAR_ITEMS",
    "WRAP_UNWRAP_NO_OUTPUT",
    "WrapUnwrapRuleMenu",
    "WrapUnwrapHud",
    "WrapUnwrapSelection",
    "WrapUnwrapType",
    "WrapUnwrapPlane",
    "WrapUnwrapSettings",
    "WrapUnwrapFooter",
    "WrapUnwrapDialogOptions",
    "WrapUnwrapDialog",
]

WRAP_UNWRAP_TITLE = "Wrap/Unwrap Curve"

#: Type dropdown entries, top to bottom.
WRAP_UNWRAP_TYPES = ("Wrap", "Unwrap")

#: Curve Rule menu entries, top to bottom (NX 2606).
WRAP_UNWRAP_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Sheet Edges",
    "Region Boundary Curves",
    "Curves in Group",
    "Infer Curves",
)

#: Gear menu entries (both title styles of the dialog are shown).
WRAP_UNWRAP_GEAR_ITEMS = (
    "Curve (Less)",
    "Curve (More)",
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Show Collapsed Groups",
    "Hide Collapsed Groups",
    "Collapse Dialog",
    "Reset",
    "Help",
    "Help (F1)",
    "F1",
)

#: Message of the alert raised when no wrapped curve can be produced.
WRAP_UNWRAP_NO_OUTPUT = "Wrap/Unwrap: No output curves produced."


def _rule_popup() -> Window | None:
    """Return the open curve-rule dropdown (an untitled owner-drawn popup)."""
    for window in windows():
        if (window.process == "ugraf.exe" and window.title.strip() == ""
                and 120 < window.rect.width < 260
                and window.rect.height > 130):
            return window
    return None


class WrapUnwrapRuleMenu:
    """The curve-rule dropdown of the selection HUD (9 rules)."""

    def __init__(self, dialog: "WrapUnwrapDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def items(self) -> list[str]:
        keys = {_label_key(name) for name in WRAP_UNWRAP_RULES}
        found = [line.text.strip() for line in self.op.ocr(window=self.window)
                 if _label_key(line.text) in keys]
        return [name for name in WRAP_UNWRAP_RULES
                if any(_label_key(text) == _label_key(name) for text in found)]

    def choose(self, rule: str, *, settle: float = 0.8) -> str:
        canonical = _canonical(rule, WRAP_UNWRAP_RULES)
        if canonical is None:
            raise ValueError("unknown Wrap/Unwrap Curve rule: %r" % rule)
        wanted = _label_key(canonical)
        for _attempt in range(4):
            for line in self.op.ocr(window=self.window):
                if _label_key(line.text) == wanted:
                    self.op.click(*line.center)
                    self.op.wait(settle)
                    return canonical
            self.op.wait(0.25)
        if canonical == WRAP_UNWRAP_RULES[-1]:
            # The last row (Infer Curves) is often missed by OCR.
            rect = self.window.rect
            self.op.click(rect.x + rect.width // 2, rect.y + rect.height - 13)
            self.op.wait(settle)
            return canonical
        raise LookupError("Wrap/Unwrap Curve rule %r not found; visible: %s"
                          % (rule, ", ".join(self.items())))

    def close(self) -> None:
        try:
            self.op.chord("esc")
        except Exception:
            pass
        self.op.wait(0.4)


class WrapUnwrapHud:
    """Viewport selection HUD of the ``Select Curve or Point`` row."""

    def __init__(self, dialog: "WrapUnwrapDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        keys = {_label_key(name) for name in WRAP_UNWRAP_RULES}
        for _attempt in range(6):
            for line in self.op.ocr(full_screen=True):
                if _label_key(line.text) in keys:
                    return line
            self.op.wait(0.25)
        return None

    def visible(self) -> bool:
        return self._rule_line() is not None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    current = filter

    def rules(self) -> list[str]:
        return list(WRAP_UNWRAP_RULES)

    def activate(self) -> None:
        """Open the HUD by clicking the rule icon at the row's right end."""
        row = self.dialog.curve.row()
        rect = self.dialog.window.rect
        self.op.click(rect.x + rect.width - 25, int(row.center[1]))
        self.op.wait(0.9)
        if not self.visible():
            # clicking the row text also activates the picker and the HUD
            self.dialog.curve.activate()
            self.op.wait(0.6)

    def open_menu(self) -> WrapUnwrapRuleMenu:
        current = self._rule_line()
        if current is None:
            self.activate()
            current = self._rule_line()
        if current is None:
            raise LookupError("Wrap/Unwrap Curve rule HUD is not visible")
        self.op.click(current.center[0] + 60, current.center[1])
        self.op.wait(0.8)
        popup = _rule_popup()
        if popup is None:
            self.activate()
            current = self._rule_line()
            if current is not None:
                self.op.click(current.center[0] + 60, current.center[1])
                self.op.wait(0.8)
                popup = _rule_popup()
        if popup is None:
            raise LookupError("Wrap/Unwrap Curve rule menu did not open")
        return WrapUnwrapRuleMenu(self.dialog, popup)

    def choose_rule(self, rule: str) -> str:
        """Choose one of the nine rules from the HUD dropdown.

        The dropdown is owner-drawn; its rows are read from the full-screen
        OCR pass.  When OCR misses the wanted row the click falls back to the
        measured row grid (the first row sits 25 px below the rule box and the
        rows are 22 px apart).
        """
        canonical = _canonical(rule, WRAP_UNWRAP_RULES)
        if canonical is None:
            raise ValueError("unknown Wrap/Unwrap Curve rule: %r" % rule)
        current = self._rule_line()
        if current is None:
            self.activate()
            current = self._rule_line()
        if current is not None and _label_key(current.text) == _label_key(canonical):
            return canonical
        if current is None:
            raise LookupError("Wrap/Unwrap Curve rule HUD is not visible")
        index = WRAP_UNWRAP_RULES.index(canonical)
        self.op.click(current.center[0] + 60, current.center[1])
        self.op.wait(0.9)
        wanted = _label_key(canonical)
        rows = [line for line in self.op.ocr(full_screen=True)
                if _label_key(line.text) == wanted and line.y > current.y + 5]
        if rows:
            target = min(rows, key=lambda line: line.y)
            self.op.click(*target.center)
            self.op.wait(0.9)
            self.dialog.refresh()
            return canonical
        # OCR missed the row: use the measured grid of the dropdown.
        self.op.click(current.x + 30, current.y + 25 + index * 22)
        self.op.wait(0.9)
        self.dialog.refresh()
        return canonical

    def open_options(self) -> Window:
        """Click ``...`` and return the small **Options** window.

        The window shows ``Chain Between``, ``Tangent Angle (Degrees)`` and
        ``Close``; dismissing it returns to the main dialog.
        """
        current = self._rule_line()
        if current is None:
            self.activate()
            current = self._rule_line()
        if current is None:
            raise LookupError("Wrap/Unwrap Curve rule HUD is not visible")
        self.op.click(current.center[0] + 85, current.center[1])
        self.op.wait(0.9)
        for _ in range(20):
            options = next((w for w in windows()
                            if w.process == "ugraf.exe"
                            and w.title.strip() == "Options"), None)
            if options is not None:
                return options
            self.op.wait(0.25)
        raise LookupError("Wrap/Unwrap Curve HUD Options window did not open")

    def close_options(self) -> None:
        options = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == "Options"), None)
        if options is None:
            return
        for line in self.op.ocr(window=options):
            if line.text.strip().lower() == "close":
                self.op.click(*line.center)
                self.op.wait(0.8)
                return
        self.op.chord("esc")
        self.op.wait(0.5)


class WrapUnwrapSelection(TrimSelection):
    """A ``Select ... (n)`` pick row of the dialog."""

    def count(self) -> int:
        text = self.row().text
        compact = "".join(ch for ch in text if not ch.isspace())
        match = re.search(r"\(+(\d+)", compact)
        return int(match.group(1)) if match else 0


class WrapUnwrapCurve(WrapUnwrapSelection):
    """The ``Curve or Point`` group: Select Curve or Point row + HUD."""

    def __init__(self, dialog: "WrapUnwrapDialog") -> None:
        super().__init__(dialog, "Select Curve or Point")
        self.hud = WrapUnwrapHud(dialog)

    def count(self) -> int:
        return super().count()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        if not self.hud.visible():
            self.activate()
        before = self.count()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.4)
            value = self.count()
        return value

    def clear(self) -> None:
        self._clear_row(self.row())

    def choose_rule(self, rule: str) -> str:
        return self.hud.choose_rule(rule)

    def _clear_row(self, line) -> None:
        row = line
        lines = self.dialog.lines()
        for item in lines:
            if abs(item.y - row.y) < 8 and item.text.strip() in ("X", "x", "×", "✕", "✖"):
                self.op.click(*item.center)
                self.op.wait(0.8)
                return
        # red X at the far left of the row
        self.window.focus()
        self.op.click(self.window.rect.x + 15, row.y + max(4, row.height // 2))
        self.op.wait(0.8)


class WrapUnwrapFace(WrapUnwrapSelection):
    """The ``Face`` group: Select Face (n)."""

    def __init__(self, dialog: "WrapUnwrapDialog") -> None:
        super().__init__(dialog, "Select Face")


class WrapUnwrapPlane(_TrimPart):
    """The ``Plane`` group: Select Object row + Specify Plane row."""

    def __init__(self, dialog: "WrapUnwrapDialog") -> None:
        super().__init__(dialog)
        self.select = WrapUnwrapSelection(dialog, "Select Object")
        self.specify_label = "Specify Plane"

    def count(self) -> int:
        return self.select.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.select.select_at(x, y, settle=settle)

    def specify_plane(self) -> None:
        line = self.find(self.specify_label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)


class WrapUnwrapValue(TrimValue):
    """A numeric field that retries after the group repaints."""

    def value(self):
        for attempt in range(6):
            try:
                return super().value()
            except LookupError:
                if attempt == 5:
                    raise
                self.op.wait(0.4)
                self.dialog.refresh()

    def line(self, *, lines=None):
        if lines is not None:
            return super().line(lines=lines)
        for attempt in range(5):
            try:
                return super().line()
            except LookupError:
                if attempt == 4:
                    raise
                self.op.wait(0.4)
                self.dialog.refresh()


class WrapUnwrapSettings(_TrimPart):
    """The ``Settings`` group: Associative, Cut Line Angle, tolerances."""

    def __init__(self, dialog: "WrapUnwrapDialog") -> None:
        super().__init__(dialog)
        self.associative = TrimCheck(dialog, "Associative")
        self.cut_line_angle = WrapUnwrapValue(dialog, "Cut Line Angle")
        self.distance_tolerance = WrapUnwrapValue(dialog, "Distance Tolerance")
        self.angle_tolerance = WrapUnwrapValue(dialog, "Angle Tolerance")

    def expanded(self) -> bool:
        try:
            keys = {_label_key(line.text) for line in self.lines()}
            return _label_key("Distance Tolerance") in keys or _label_key("Associative") in keys
        except Exception:
            return False

    def expand(self) -> None:
        if not self.expanded():
            line = self.find("Settings")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.8)

    def collapse(self) -> None:
        if self.expanded():
            line = self.find("Settings")
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.8)

    def cut_line_angle_visible(self) -> bool:
        try:
            self.cut_line_angle.line()
            return True
        except LookupError:
            return False


class WrapUnwrapFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _wait_cleared(self, timeout: float = 20.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                text = self.dialog.text()
            except Exception:
                return True
            if (re.search(r"Curve or Point\s*\(\s*0\s*\)", text, re.I)
                    and re.search(r"Select Face\s*\(\s*0\s*\)", text, re.I)):
                return True
            self.op.wait(0.5)
        return False

    def apply(self) -> None:
        self._button("Apply", settle=0.6)
        self._wait_cleared()

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 30.0
        while time.time() < deadline:
            if not self.dialog.exists():
                break
            self.op.wait(0.5)


class WrapUnwrapDialogOptions(TrimDialogOptions):
    """Gear menu of the title bar."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        known = {_label_key(name) for name in WRAP_UNWRAP_GEAR_ITEMS}
        known.update({_label_key("Dialog Options"), _label_key("Save Favorite"),
                      _label_key("Save Favorite As..."), _label_key("Collapse Dialog"),
                      _label_key("Reset"), _label_key("Help")})
        popup = [item for item in self.op.ocr(full_screen=True)
                 if window.rect.x - 80 <= item.x <= window.rect.x + 260
                 and window.rect.y + 20 <= item.y <= window.rect.y + 400
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Wrap/Unwrap Curve Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def reset(self) -> None:
        self.open_menu().choose("Reset")

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")


class WrapUnwrapDialog:
    """The whole Wrap/Unwrap Curve dialog and its group objects."""

    TITLE = WRAP_UNWRAP_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else self._main_window()
        self.type = WrapUnwrapType(self)
        self.curve = WrapUnwrapCurve(self)
        self.face = WrapUnwrapFace(self)
        self.plane = WrapUnwrapPlane(self)
        self.settings = WrapUnwrapSettings(self)
        self.footer = WrapUnwrapFooter(self)
        self.dialog_options = WrapUnwrapDialogOptions(self)
        self.options = self.dialog_options

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 45.0) -> "WrapUnwrapDialog":
        existing = cls._existing(op)
        if existing is None:
            op.focus()
            op.invoke_search_command("Wrap/Unwrap Curve")
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = cls._existing(op)
                if existing is not None:
                    break
                op.wait(0.4)
        if existing is None:
            raise RuntimeError("Wrap/Unwrap Curve dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    @classmethod
    def _existing(cls, op: "NXOperator") -> Window | None:
        for w in windows():
            if (w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                    and w.rect.width <= 330 and w.rect.height > 160):
                return w
        return None

    def _main_window(self) -> Window:
        window = self._existing(self.op)
        if window is None:
            window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)
        return window

    def exists(self) -> bool:
        return self._existing(self.op) is not None

    def refresh(self) -> None:
        window = self._existing(self.op)
        if window is not None:
            self.window = window

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines = []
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
        matches = []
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
            raise LookupError("Wrap/Unwrap Curve label %r not found" % needle)
        return matches[index]

    # -------------------------------------------------------------- alerts
    def alert_window(self) -> Window | None:
        for window in windows():
            if (window.process == "ugraf.exe" and window.title.strip() == self.TITLE
                    and window.rect.width > 330 and window.rect.height <= 160):
                return window
        return None

    def has_alert(self) -> bool:
        return self.alert_window() is not None

    def alerts(self) -> list[str]:
        window = self.alert_window()
        if window is None:
            return []
        try:
            return [line.text.strip() for line in self.op.ocr(window=window) if line.text.strip()]
        except Exception:
            return []

    def close_alert(self) -> bool:
        window = self.alert_window()
        if window is None:
            return False
        rect = window.rect
        self.op.click(rect.x + rect.width // 2, rect.y + rect.height - 23)
        self.op.wait(0.8)
        return self.alert_window() is None

    def cancel(self) -> None:
        self.footer.cancel()

    def __enter__(self) -> "WrapUnwrapDialog":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.cancel()


class WrapUnwrapType(_TrimPart):
    """The ``Type`` dropdown (Wrap / Unwrap)."""

    VALUES = WRAP_UNWRAP_TYPES

    def line(self) -> "OcrLine":
        lines = self.lines()
        candidates = [l for l in lines if l.text.strip() in self.VALUES]
        if not candidates:
            raise LookupError("Wrap/Unwrap Curve Type field not found")
        candidates.sort(key=lambda l: l.y)
        return candidates[0]

    def value(self) -> str:
        return self.line().text.strip()

    def mode(self) -> str:
        return _canonical(self.value(), self.VALUES) or self.value()

    def set_type(self, name: str, *, settle: float = 1.0) -> str:
        canonical = _canonical(name, self.VALUES)
        if canonical is None:
            raise ValueError("unknown Wrap/Unwrap Curve type: %r" % name)
        if self.mode() == canonical:
            return canonical
        current = self.line()
        rect = self.window.rect
        self.window.focus()
        self.op.click(rect.x + rect.width - 22, current.center[1])
        self.op.wait(0.9)
        for _attempt in range(3):
            for line in self.op.ocr(full_screen=True):
                if (line.text.strip().lower() == canonical.lower()
                        and line.y > current.y and line.x >= rect.x - 20):
                    self.op.click(*line.center)
                    self.op.wait(settle)
                    self.dialog.refresh()
                    return canonical
            self.op.wait(0.3)
        raise LookupError("Wrap/Unwrap Curve Type %r not found in the dropdown" % name)
