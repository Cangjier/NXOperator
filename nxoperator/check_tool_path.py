"""Objects for the NX 2606 CAM **Check Tool Path** dialog.

The command lives in Manufacturing -> Home -> Actions -> **Check Tool Path**.
It is enabled only while an operation (for example the generated
``FACE_MILL_MIDPASS``) is selected in the Operation Navigator.  The dialog is a
docked chrome at the top-right of the screen (x=1230, y=0, 322x381 on a
1832x1026 desktop) and drives the gouge / collision check of the selected
operation's tool path::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_check_tool_path(row=(190, 335))
    print(dlg.state())
    dlg.checks.gouge_check.set(True)
    dlg.checks.collision_part.set(True)
    dlg.checks.collision_ipw.set(True)         # needs a Blank/IPW: raises an
                                               # Alerts message and disables OK
    print(dlg.alerts.text())                   # "Blank/IPW must be defined ..."
    dlg.checks.collision_ipw.set(False)
    dlg.gouge_settings.stock.set_mode("User Defined")
    dlg.gouge_settings.stock.set_value(0.5)    # "0.5000"
    dlg.gouge_settings.stop_when_limit_reached.set(True)
    dlg.gouge_settings.maximum_limit.set_value(25)   # "25"
    result = dlg.footer.ok()                   # Work in Progress -> Tool Path
                                               # Report opens (~15 s)
    print(result.report_opened)                # True

Observed NX 2606 behaviour (English UI, 1832x1026 desktop):

* **Title bar** - Reset (circular arrow, tooltip ``Reset``; restores Gouge
  Check on, Collision Check against Part on, Collision Check against IPW off,
  Stop when Limit Reached on and Maximum Limit 10, while the Gouge Check
  Stock mode/value are kept), Help (``?``, tooltip ``Help``) and Close
  (``X``).
* **Gouge and Collision Checking** - three check boxes:
  ``Gouge Check`` (default on; tooltip "Check for gouges using parameters
  defined in Gouge Settings"), ``Collision Check against Part`` (default on;
  tooltip "Check for Collisions between Tool and Part") and
  ``Collision Check against IPW`` (default off; tooltip "Check for Collisions
  between Tool and IPW and Tool Rapid motions against IPW").
* **Gouge Settings** - ``Gouge Check Stock`` radio group ``Automatic``
  (default) / ``User Defined`` plus the stock distance field (default
  ``0.0000``; greyed / read-only while *Automatic* is selected, editable with
  *User Defined*).  ``Stop when Limit Reached`` (check box, default on) and
  ``Maximum Limit`` (default ``10``; the row is hidden while *Stop when Limit
  Reached* is off).  Text fields are NX numeric fields: double-click selects
  the value, type and Enter commits; NX shows ``0.5000`` after typing ``0.5``.
* **Alerts** - bottom-right message box.  Checking *Collision Check against
  IPW* when no Blank/IPW is defined adds the alert "Blank/IPW must be defined
  and up to date before running the IPW collision check." and disables OK;
  unchecking it clears the alert and re-enables OK.
* **Input Validation** - typing a malformed number (e.g. ``0.00.5``) and
  leaving the field opens an ``Input Validation`` message box ("Incorrect
  value in Gouge Check Stock ... Replacing with the value:
  0.0000000000000000"); the status bar shows "Gouge Check Stock: Incorrect
  entry: changing to 0.0000000000000000" after dismissing it.
* **Footer** - OK runs the check: a ``Work in Progress`` window shows up for
  ~10 s and the **Tool Path Report** window opens afterwards (Show Findings
  shows the findings of this run; the *Operation Validity Report* window then
  shows the per-operation Gouge / Tool Part Collision marks).  Cancel (or Esc)
  closes the dialog without running the check.  Reopening the dialog resets
  the check boxes and the stock mode to their defaults; the *Maximum Limit*
  field keeps the NX dialog-memory value of the session (observed 25 after an
  earlier OK with 25), so read it back instead of assuming 10.
* While the dialog is open the viewport overlays the stock of the check in
  translucent red (removed when the dialog closes).
"""
from __future__ import annotations

import difflib
import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "CHECK_TOOL_PATH_TITLE",
    "CHECK_TOOL_PATH_CHECKS_TITLE",
    "CHECK_TOOL_PATH_SETTINGS_TITLE",
    "CHECK_TOOL_PATH_CHECKS",
    "CHECK_TOOL_PATH_TOOLTIPS",
    "CHECK_TOOL_PATH_STOCK_MODES",
    "CHECK_TOOL_PATH_DEFAULTS",
    "CHECK_TOOL_PATH_IPW_ALERT",
    "CHECK_TOOL_PATH_RESET_TOOLTIP",
    "CHECK_TOOL_PATH_HELP_TOOLTIP",
    "CHECK_TOOL_PATH_DIALOG_SIZE",
    "CheckToolPathResult",
    "CheckToolPathCheck",
    "CheckToolPathChecks",
    "CheckToolPathStock",
    "CheckToolPathMaximumLimit",
    "CheckToolPathGougeSettings",
    "CheckToolPathAlerts",
    "CheckToolPathFooter",
    "CheckToolPathValidation",
    "CheckToolPathTitleButton",
    "CheckToolPathDialog",
    "open_check_tool_path",
]

CHECK_TOOL_PATH_TITLE = "Check Tool Path"
CHECK_TOOL_PATH_CHECKS_TITLE = "Gouge and Collision Checking"
CHECK_TOOL_PATH_SETTINGS_TITLE = "Gouge Settings"
CHECK_TOOL_PATH_CHECKS = (
    "Gouge Check",
    "Collision Check against Part",
    "Collision Check against IPW",
)
CHECK_TOOL_PATH_TOOLTIPS = {
    "Gouge Check": "Check for gouges using parameters defined in Gouge Settings",
    "Collision Check against Part": "Check for Collisions between Tool and Part",
    "Collision Check against IPW": "Check for Collisions between Tool and IPW and Tool Rapid motions against IPW",
}
CHECK_TOOL_PATH_STOCK_MODES = ("Automatic", "User Defined")
CHECK_TOOL_PATH_DEFAULTS = {
    "Gouge Check": True,
    "Collision Check against Part": True,
    "Collision Check against IPW": False,
    "Gouge Check Stock mode": "Automatic",
    "Gouge Check Stock": 0.0,
    "Stop when Limit Reached": True,
    "Maximum Limit": 10.0,
}
CHECK_TOOL_PATH_IPW_ALERT = (
    "Blank/IPW must be defined and up to date before running the IPW collision check.",
)
CHECK_TOOL_PATH_RESET_TOOLTIP = "Reset"
CHECK_TOOL_PATH_HELP_TOOLTIP = "Help"
CHECK_TOOL_PATH_DIALOG_SIZE = (322, 381)


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _contains(window: Window, line: "OcrLine", pad: int = 4) -> bool:
    rect = window.rect
    return (rect.x - pad <= line.x <= rect.x + rect.width + pad
            and rect.y - pad <= line.y <= rect.y + rect.height + pad)


def _window_lines(op: "NXOperator", window: Window, *, pad: int = 4) -> list["OcrLine"]:
    return [line for line in op.ocr(full_screen=True)
            if _contains(window, line, pad)]


def _number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", (text or "").replace(" ", ""))
    if match is None:
        return None
    try:
        return float(match.group(0))
    except ValueError:  # pragma: no cover - regex guarantees a number
        return None


def _canonical(value: str, options: Sequence[str]) -> str | None:
    key = _key(value)
    for option in options:
        if _key(option) == key:
            return option
    return None


class _DialogPart:
    def __init__(self, dialog: "CheckToolPathDialog") -> None:
        self.dialog = dialog

    @property
    def op(self) -> "NXOperator":
        return self.dialog.op

    @property
    def window(self) -> Window:
        return self.dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()

    def _label(self, text: str, *, exact: bool = True) -> "OcrLine | None":
        wanted = _key(text)
        lines = self.lines()
        for line in lines:
            key = _key(line.text)
            if (key == wanted) if exact else (wanted in key):
                return line
        if exact and wanted:
            # The OCR occasionally misreads one glyph of a caption; accept a
            # close match when no exact line exists.
            best, score = None, 0.0
            for line in lines:
                key = _key(line.text)
                if not key:
                    continue
                if abs(len(key) - len(wanted)) > 2:
                    continue
                ratio = difflib.SequenceMatcher(None, key, wanted).ratio()
                if ratio > score:
                    best, score = line, ratio
            if best is not None and score >= 0.8:
                return best
        return None

    def _row_number_line(self, label: "OcrLine") -> "OcrLine | None":
        """The numeric field on the same row (right of the label)."""
        for line in self.lines():
            if line.x <= label.x + 150:
                continue
            if abs(line.y - label.y) > 14:
                continue
            if _number(line.text) is not None:
                return line
        return None

    def _dismiss_validation(self) -> bool:
        return self.dialog.dismiss_validation()

    def _park(self, *, wait: float = 0.2) -> None:
        """Move the pointer off the dialog so NX hides any hover tooltip.

        A tooltip of one control covers the rows below it, which makes OCR
        lose the labels of the following controls, so every click parks the
        pointer before the next read.
        """
        self.dialog.invalidate()
        self.op.move(1000, 500)
        self.op.wait(wait)


class CheckToolPathResult:
    """Outcome of pressing OK on the Check Tool Path dialog."""

    def __init__(self, *, ran: bool, report_opened: bool, elapsed: float) -> None:
        self.ran = ran
        self.report_opened = report_opened
        self.elapsed = elapsed

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return ("CheckToolPathResult(ran=%r, report_opened=%r, elapsed=%.1f)"
                % (self.ran, self.report_opened, self.elapsed))

    def to_dict(self) -> dict:
        return {"ran": self.ran, "report_opened": self.report_opened,
                "elapsed": round(self.elapsed, 2)}


class CheckToolPathCheck(_DialogPart):
    """One check box of the dialog (tick read with a pixel probe)."""

    def __init__(self, dialog: "CheckToolPathDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def label_line(self) -> "OcrLine | None":
        line = self._label(self.label)
        for _ in range(2):
            if line is not None:
                break
            # A hover tooltip / the dotted focus rectangle of the previous
            # click may hide this row from the OCR for a moment.
            self._park(wait=0.4)
            line = self._label(self.label)
        if line is not None:
            rect = self.window.rect
            self._last_box = (rect.x + 19, line.y + 7)
        return line

    def exists(self) -> bool:
        return self.label_line() is not None

    def _box(self) -> tuple[int, int]:
        line = self.label_line()
        if line is None:
            last = getattr(self, "_last_box", None)
            if last is not None:
                return last
            raise LookupError("Check box %r is not visible" % (self.label,))
        # Interior of the 15 px checkbox, inset from the border: the tick is
        # dark teal (~ (0, 81, 89)), the empty interior is light (~ (209, 255, 242)).
        return self._last_box

    def is_checked(self) -> bool:
        x, y = self._box()
        shot = self.op.screenshot(region=(x, y, 8, 6))
        rgb = getattr(shot, "rgb", b"")
        for index in range(0, len(rgb) - 2, 3):
            if rgb[index] < 150 and rgb[index + 1] < 150 and rgb[index + 2] < 150:
                return True
        return False

    checked = is_checked

    def _points(self) -> list[tuple[int, int]]:
        line = self.label_line()
        if line is not None:
            rect = self.window.rect
            return [(rect.x + 24, line.y + 9),
                    (line.x + line.width // 2, line.y + line.height // 2),
                    (rect.x + 24, line.y + 9)]
        last = getattr(self, "_last_box", None)
        if last is None:
            raise LookupError("Check box %r is not visible" % (self.label,))
        return [(last[0] + 5, last[1] + 2), (last[0] + 5, last[1] + 2),
                (last[0] + 5, last[1] + 2)]

    def click(self, *, settle: float = 0.9) -> None:
        x, y = self._points()[0]
        self.op.click(int(x), int(y))
        self.op.wait(settle)
        self._park()

    def toggle(self, *, settle: float = 0.9) -> bool:
        """Click the check box and return the new state."""
        before = self.is_checked()
        self.click(settle=settle)
        return before if self.is_checked() == before else self.is_checked()

    def set(self, enabled: bool, *, settle: float = 0.9, attempts: int = 3) -> bool:
        """Set the check box and verify it with the pixel probe.

        Returns the state before the call.  NX occasionally ignores the first
        click on a check box; retries click the caption and the box again.
        """
        self._park()
        before = self.is_checked()
        if before == bool(enabled):
            return before
        for index in range(max(1, attempts)):
            self._park()
            points = self._points()
            x, y = points[min(index, len(points) - 1)]
            self.op.click(int(x), int(y))
            self.op.wait(settle)
            self._park()
            if self.is_checked() == bool(enabled):
                break
        return before

    def tooltip(self, *, wait: float = 1.8) -> str:
        """Hover the caption and return the tooltip text NX shows."""
        line = self.label_line()
        if line is None:
            raise LookupError("Check box %r is not visible" % (self.label,))
        base = set(_key(item.text) for item in self.lines())
        self.op.move(int(line.x + 30), int(line.y + line.height // 2))
        self.op.wait(wait)
        rect = self.window.rect
        texts: list[str] = []
        for item in self.op.ocr(full_screen=True):
            if item.x <= line.x + 30:
                continue
            if not (rect.x - 10 <= item.x <= rect.x + rect.width + 50):
                continue
            if not (rect.y + 15 <= item.y <= rect.y + 260):
                continue
            if _key(item.text) in base:
                continue
            texts.append(item.text.strip())
        self.op.move(1000, 500)
        self.op.wait(0.2)
        return " ".join(texts).strip()


class CheckToolPathChecks(_DialogPart):
    """The **Gouge and Collision Checking** group."""

    def __init__(self, dialog: "CheckToolPathDialog") -> None:
        super().__init__(dialog)
        self.gouge_check = CheckToolPathCheck(dialog, "Gouge Check")
        self.collision_part = CheckToolPathCheck(dialog, "Collision Check against Part")
        self.collision_ipw = CheckToolPathCheck(dialog, "Collision Check against IPW")

    def all(self) -> list[CheckToolPathCheck]:
        return [self.gouge_check, self.collision_part, self.collision_ipw]

    def state(self) -> dict[str, bool]:
        return {check.label: check.is_checked() for check in self.all()}

    def set(self, *, gouge: bool | None = None, collision_part: bool | None = None,
            collision_ipw: bool | None = None, settle: float = 0.9) -> dict[str, bool]:
        before = self.state()
        if gouge is not None:
            self.gouge_check.set(gouge, settle=settle)
        if collision_part is not None:
            self.collision_part.set(collision_part, settle=settle)
        if collision_ipw is not None:
            self.collision_ipw.set(collision_ipw, settle=settle)
        return before


class CheckToolPathStock(_DialogPart):
    """The **Gouge Check Stock** sub-group: radio mode and stock distance."""

    LABEL = "Gouge Check Stock"
    MODES = CHECK_TOOL_PATH_STOCK_MODES

    def _mode_row(self) -> "OcrLine | None":
        for line in self.lines():
            key = _key(line.text)
            if "automatic" in key or "userdefined" in key:
                return line
        return None

    def _teal(self, x: int, y: int, width: int, height: int = 24) -> int:
        shot = self.op.screenshot(region=(x, y, width, height))
        rgb = getattr(shot, "rgb", b"")
        count = 0
        for index in range(0, len(rgb) - 2, 3):
            r, g, b = rgb[index], rgb[index + 1], rgb[index + 2]
            if r < 80 and 90 <= g <= 170 and 110 <= b <= 180:
                count += 1
        return count

    def mode(self) -> str | None:
        """Current radio selection: ``Automatic`` / ``User Defined`` / None."""
        row = self._mode_row()
        if row is None:
            return None
        rect = self.window.rect
        automatic = self._teal(rect.x + 25, row.y, 40)
        user_defined = self._teal(rect.x + 105, row.y, 36)
        if automatic > 5 and automatic >= user_defined:
            return "Automatic"
        if user_defined > 5:
            return "User Defined"
        return None

    def set_mode(self, mode: str, *, settle: float = 0.9) -> str | None:
        """Click the *Automatic* / *User Defined* radio and return the mode."""
        wanted = _canonical(mode, self.MODES)
        if wanted is None:
            raise ValueError("stock mode must be one of %r, got %r" % (self.MODES, mode))
        current = self.mode()
        if current == wanted:
            return current
        row = self._mode_row()
        if row is None:
            raise LookupError("Gouge Check Stock radio group is not visible")
        rect = self.window.rect
        points = ([(rect.x + 35, row.y + 9), (rect.x + 30, row.y + 8)]
                  if wanted == "Automatic"
                  else [(rect.x + 115, row.y + 9), (rect.x + 110, row.y + 8)])
        for x, y in points:
            self.op.click(int(x), int(y))
            self.op.wait(settle)
            self._park()
            if self.mode() == wanted:
                break
        return self.mode()

    def automatic(self) -> str | None:
        return self.set_mode("Automatic")

    def user_defined(self) -> str | None:
        return self.set_mode("User Defined")

    def _row_label(self) -> "OcrLine | None":
        wanted = _key(self.LABEL)
        for line in self.lines():
            key = _key(line.text)
            if key != wanted:
                continue
            if self._row_number_line(line) is not None or self.mode() is not None:
                # the sub-group header ("Gouge Check Stock" group box caption)
                # has no numeric value on its row
                if self._row_number_line(line) is not None:
                    return line
        # fall back: the last label below the radio row
        row = self._mode_row()
        if row is None:
            return None
        # the OCR sometimes merges the caption and the value into one line
        for line in self.lines():
            key = _key(line.text)
            if key.startswith(wanted) and line.y > row.y and any(ch.isdigit() for ch in key[len(wanted):]):
                return line
        candidates = [line for line in self.lines()
                      if _key(line.text) == wanted and line.y > row.y]
        return candidates[-1] if candidates else None

    def editable(self) -> bool:
        return self.mode() == "User Defined"

    def value(self) -> float | None:
        line = self._row_label()
        if line is None:
            return None
        number = self._row_number_line(line)
        if number is not None:
            return _number(number.text)
        # merged OCR line ("Gouge Check Stock 0.5000")
        numbers = re.findall(r"-?\d+(?:\.\d+)?", line.text)
        if numbers and len(_key(line.text)) > len(_key(self.LABEL)):
            try:
                return float(numbers[-1])
            except ValueError:  # pragma: no cover
                return None
        return None

    def set_value(self, value: float | int | str, *, settle: float = 1.0) -> float | None:
        """Type a stock distance (numeric field; needs *User Defined*)."""
        if not self.editable():
            raise RuntimeError("Gouge Check Stock is read-only with Automatic; "
                               "switch to User Defined first")
        line = self._row_label()
        if line is None:
            raise LookupError("Gouge Check Stock field is not visible")
        rect = self.window.rect
        x = rect.x + 268
        y = int(line.y + line.height // 2)
        self.op.double_click(x, y)
        self.op.wait(0.25)
        self.op.type_text(str(value))
        self.op.wait(0.2)
        self.op.chord("enter")
        self.op.wait(0.4)
        # Leaving the field commits and reformats the number ("0.5000") and
        # triggers the Input Validation box for a malformed entry.
        self.op.chord("tab")
        self.op.wait(settle)
        self._park()
        if self.dialog.validation.is_open():
            self.op.wait(0.3)
            self.dialog.validation.ok()
            self.dialog.invalidate()
        value_now = self.value()
        if value_now is None:
            self.op.wait(0.4)
            self.dialog.invalidate()
            value_now = self.value()
        return value_now


class CheckToolPathMaximumLimit(_DialogPart):
    """The **Maximum Limit** numeric field (visible only with the stop check)."""

    LABEL = "Maximum Limit"

    def label_line(self) -> "OcrLine | None":
        return self._label(self.LABEL)

    def present(self) -> bool:
        line = self.label_line()
        if line is None:
            return False
        return self._row_number_line(line) is not None or line is not None

    def editable(self) -> bool:
        return (self.label_line() is not None
                and self.dialog.gouge_settings.stop_when_limit_reached.is_checked())

    def value(self) -> float | None:
        line = self.label_line()
        if line is None:
            return None
        number = self._row_number_line(line)
        if number is not None:
            return _number(number.text)
        numbers = re.findall(r"-?\d+(?:\.\d+)?", line.text)
        if numbers and len(_key(line.text)) > len(_key(self.LABEL)):
            try:
                return float(numbers[-1])
            except ValueError:  # pragma: no cover
                return None
        return None

    def set_value(self, value: float | int | str, *, settle: float = 1.0) -> float | None:
        line = self.label_line()
        if line is None:
            raise LookupError("Maximum Limit is hidden: enable Stop when Limit Reached")
        if not self.editable():
            raise RuntimeError("Maximum Limit is disabled: enable Stop when Limit Reached")
        rect = self.window.rect
        x = rect.x + 280
        y = int(line.y + line.height // 2)
        self.op.double_click(x, y)
        self.op.wait(0.25)
        self.op.type_text(str(value))
        self.op.wait(0.2)
        self.op.chord("enter")
        self.op.wait(0.4)
        self.op.chord("tab")
        self.op.wait(settle)
        self._park()
        if self.dialog.validation.is_open():
            self.op.wait(0.3)
            self.dialog.validation.ok()
            self.dialog.invalidate()
        return self.value()


class CheckToolPathGougeSettings(_DialogPart):
    """The **Gouge Settings** group."""

    def __init__(self, dialog: "CheckToolPathDialog") -> None:
        super().__init__(dialog)
        self.stock = CheckToolPathStock(dialog)
        self.stop_when_limit_reached = CheckToolPathCheck(dialog, "Stop when Limit Reached")
        self.maximum_limit = CheckToolPathMaximumLimit(dialog)


class CheckToolPathAlerts(_DialogPart):
    """The bottom-right **Alerts** message box."""

    def _alert_lines(self) -> list["OcrLine"]:
        lines = [line for line in self.op.ocr(full_screen=True)
                 if line.x > 1500 and 820 < line.y < 960]
        return lines

    def is_visible(self) -> bool:
        return any(_key(line.text) == "alerts" for line in self._alert_lines())

    def text(self) -> str:
        lines = self._alert_lines()
        if not any(_key(line.text) == "alerts" for line in lines):
            return ""
        texts = [line.text.strip() for line in lines
                 if _key(line.text) not in ("alerts", "x", "×")]
        return " ".join(texts).strip()

    def messages(self) -> list[str]:
        text = self.text()
        return [text] if text else []

    def dismiss(self, *, settle: float = 0.8) -> bool:
        lines = self._alert_lines()
        anchor = next((line for line in lines if _key(line.text) == "alerts"), None)
        if anchor is None:
            return False
        close = next((line for line in lines
                      if line.x > anchor.x + 150 and abs(line.y - anchor.y) < 30), None)
        if close is not None:
            self.op.click(*close.center)
        else:
            self.op.click(int(anchor.x + 250), int(anchor.y + 2))
        self.op.wait(settle)
        return not self.is_visible()


class CheckToolPathValidation(_DialogPart):
    """The **Input Validation** message box of an invalid numeric entry."""

    TITLE = "Input Validation"

    def window(self) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == self.TITLE), None)

    def is_open(self) -> bool:
        return self.window() is not None

    def text(self) -> str:
        win = self.window()
        if win is None:
            return ""
        return " ".join(line.text.strip() for line in self.op.ocr(full_screen=True)
                        if _contains(win, line))

    def ok(self, *, settle: float = 0.9) -> bool:
        win = self.window()
        if win is None:
            return False
        rect = win.rect
        target = next((line for line in self.op.ocr(full_screen=True)
                       if _contains(win, line) and _key(line.text) in ("ok", "qk")), None)
        if target is not None:
            self.op.click(*target.center)
        else:
            self.op.click(int(rect.x + rect.width // 2),
                          int(rect.y + rect.height - 26))
        self.op.wait(settle)
        return not self.is_open()


class CheckToolPathTitleButton(_DialogPart):
    """A title-bar icon: ``Reset`` (circular arrow) or ``Help`` (``?``)."""

    OFFSETS = {"reset": (264, 9), "help": (288, 9)}

    def __init__(self, dialog: "CheckToolPathDialog", name: str) -> None:
        super().__init__(dialog)
        self.name = name.lower()

    def _point(self) -> tuple[int, int]:
        dx, dy = self.OFFSETS[self.name]
        rect = self.window.rect
        return rect.x + dx, rect.y + dy

    def tooltip(self, *, wait: float = 1.8) -> str:
        rect = self.window.rect
        base = set(_key(item.text) for item in self.op.ocr(full_screen=True))
        self.op.move(*self._point())
        self.op.wait(wait)
        texts = []
        for item in self.op.ocr(full_screen=True):
            if not (rect.x + 240 <= item.x <= rect.x + rect.width + 20):
                continue
            if not (rect.y + 28 <= item.y <= rect.y + 64):
                continue
            if _key(item.text) in base:
                continue
            texts.append(item.text.strip())
        self.op.move(1000, 500)
        self.op.wait(0.2)
        return " ".join(texts).strip()

    def click(self, *, settle: float = 1.2) -> None:
        self.op.click(*self._point())
        self.op.wait(settle)

    def new_windows(self, *, settle: float = 1.5) -> list[str]:
        """Click the icon and return titles of windows that appeared."""
        before = {w.handle for w in windows()}
        self.click(settle=settle)
        return [w.title for w in windows()
                if w.handle not in before and w.process == "ugraf.exe"]


class CheckToolPathFooter(_DialogPart):
    """OK / Cancel."""

    def _button_point(self, kind: str) -> tuple[int, int]:
        rect = self.window.rect
        x = rect.x + (199 if kind == "ok" else 272)
        y = rect.y + rect.height - 24
        return int(x), int(y)

    def ok_enabled(self) -> bool:
        """Read the OK caption with a pixel probe (enabled: dark text)."""
        rect = self.window.rect
        shot = self.op.screenshot(region=(rect.x + 182, rect.y + rect.height - 38, 40, 28))
        rgb = getattr(shot, "rgb", b"")
        dark = 0
        for index in range(0, len(rgb) - 2, 3):
            r, g, b = rgb[index], rgb[index + 1], rgb[index + 2]
            if r < 140 and g < 180 and b < 200:
                dark += 1
        return dark >= 50

    def ok(self, *, timeout: float = 90.0) -> CheckToolPathResult:
        """Press OK and wait for the check to finish (Tool Path Report opens)."""
        if not self.ok_enabled():
            raise RuntimeError("OK is disabled (see alerts: %r)" % (self.dialog.alerts.text(),))
        started = time.time()
        self.op.click(*self._button_point("ok"))
        saw_progress = False
        report_opened = False
        deadline = started + timeout
        while time.time() < deadline:
            self.op.wait(0.5)
            titles = [w.title.strip() for w in windows() if w.process == "ugraf.exe"]
            if any(title == "Work in Progress" for title in titles):
                saw_progress = True
            if any(title == "Tool Path Report" for title in titles):
                report_opened = True
                if not any(title == "Work in Progress" for title in titles):
                    break
            elif (saw_progress and not self.dialog.is_open()
                  and any(title == "Designcenter Manufacturing" for title in titles)
                  and time.time() - started > 3.0 and report_opened):
                break
        self.dialog.refresh()
        return CheckToolPathResult(ran=saw_progress, report_opened=report_opened,
                                   elapsed=time.time() - started)

    def cancel(self, *, settle: float = 1.2) -> None:
        self.op.click(*self._button_point("cancel"))
        self.op.wait(settle)

    close = cancel


class CheckToolPathDialog:
    """The NX 2606 CAM **Check Tool Path** dialog."""

    TITLE = CHECK_TOOL_PATH_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.checks = CheckToolPathChecks(self)
        self.gouge_settings = CheckToolPathGougeSettings(self)
        self.alerts = CheckToolPathAlerts(self)
        self.footer = CheckToolPathFooter(self)
        self.validation = CheckToolPathValidation(self)
        self.reset_button = CheckToolPathTitleButton(self, "reset")
        self.help = CheckToolPathTitleButton(self, "help")

    # --------------------------------------------------------------- discovery
    @classmethod
    def _find(cls) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                     and 290 <= w.rect.width <= 400), None)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "CheckToolPathDialog":
        """Return the dialog, opening it from Manufacturing Home -> Actions.

        ``row`` optionally clicks the operation row first (e.g. the generated
        FACE_MILL_MIDPASS row).  The command is disabled until an operation is
        selected.  The Home tab is clicked when its caption is not visible.
        """
        window = cls._find()
        if window is not None:
            return cls(op, window)
        op.focus()
        if row is not None:
            op.click(int(row[0]), int(row[1]))
            op.wait(1.2)
        deadline = time.time() + timeout
        attempts = 0
        while time.time() < deadline:
            window = cls._find()
            if window is not None:
                return cls(op, window)
            lines = op.ocr(full_screen=True)
            home = next((line for line in lines
                         if _key(line.text) == "home" and line.y < 60), None)
            if home is not None:
                op.click(int(home.x + 25), int(home.y + 10))
                op.wait(0.8)
                lines = op.ocr(full_screen=True)
            caption = next((line for line in lines
                            if _key(line.text) == "check"
                            and 640 <= line.x <= 800 and 80 <= line.y <= 150), None)
            if caption is None:
                caption = next((line for line in lines
                                if "checktoolpath" in _key(line.text)
                                and 640 <= line.x <= 800 and 80 <= line.y <= 160), None)
            if caption is not None and attempts < 6:
                attempts += 1
                op.click(int(caption.x + caption.width // 2),
                         int(caption.y + caption.height // 2))
                wait_until = time.time() + 8.0
                while time.time() < wait_until:
                    op.wait(0.4)
                    window = cls._find()
                    if window is not None:
                        return cls(op, window)
            else:
                op.wait(0.5)
        raise LookupError(
            "Check Tool Path dialog did not open; the Manufacturing application "
            "must be active and an operation selected in the Operation Navigator "
            "(Home -> Actions -> Check Tool Path)")

    def refresh(self) -> None:
        found = next((w for w in windows() if w.handle == self.window.handle), None)
        if found is None:
            found = self._find()
        if found is not None:
            self.window = found

    def is_open(self) -> bool:
        return self._find() is not None

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        cache = getattr(self, "_lines_cache", None)
        if cache is not None and cache[0] == self.window.handle and time.time() - cache[1] < 3.0:
            return list(cache[2])
        lines = _window_lines(self.op, self.window)
        self._lines_cache = (self.window.handle, time.time(), list(lines))
        return lines

    def invalidate(self) -> None:
        """Drop the OCR cache (call after any click / key / typed text)."""
        self._lines_cache = None

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines() if line.text.strip()]

    def text(self) -> str:
        return " ".join(self.texts())

    def state(self) -> dict:
        """Snapshot of every option plus the OK / Alerts state."""
        self.op.move(1000, 500)
        self.op.wait(0.2)
        self.refresh()
        return {
            "checks": self.checks.state(),
            "stock_mode": self.gouge_settings.stock.mode(),
            "gouge_check_stock": self.gouge_settings.stock.value(),
            "stop_when_limit_reached": self.gouge_settings.stop_when_limit_reached.is_checked(),
            "maximum_limit": self.gouge_settings.maximum_limit.value(),
            "ok_enabled": self.footer.ok_enabled(),
            "alerts": self.alerts.text() if self.alerts.is_visible() else "",
        }

    def status_text(self) -> str:
        items = [line for line in self.op.ocr(full_screen=True)
                 if line.y > 940 and line.x < 1300]
        items.sort(key=lambda item: (item.y, item.x))
        return " ".join(item.text.strip() for item in items if item.text.strip())

    # ------------------------------------------------------------------ actions
    def dismiss_validation(self) -> bool:
        """Dismiss an open Input Validation box (invalid numeric entry)."""
        return self.validation.ok()

    def reset(self, *, settle: float = 3.2) -> None:
        self.reset_button.click(settle=settle)

    def ok(self, *, timeout: float = 90.0) -> CheckToolPathResult:
        return self.footer.ok(timeout=timeout)

    def cancel(self, *, settle: float = 1.2) -> None:
        self.footer.cancel(settle=settle)


def open_check_tool_path(op: "NXOperator", *, row: tuple[int, int] | None = None,
                         timeout: float = 45.0) -> CheckToolPathDialog:
    return CheckToolPathDialog.open(op, row=row, timeout=timeout)
