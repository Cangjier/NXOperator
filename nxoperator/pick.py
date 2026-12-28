"""The NX 2606 **pick component** (selection row + viewport selection HUD).

NX uses one reusable widget for every ``Select Curve`` / ``Select Body`` /
``Select Face`` row of a command dialog: the row owns the selected-object set,
the row icon shows the required state, the viewport HUD carries the selection
rule and the rule options, and the viewport itself turns clicks into picks for
the active row.  This module wraps that component once so Extrude, Revolve,
Unite / Subtract / Intersect and every other command share one object model::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    extrude = op.open_extrude()
    curve = op.pick_component("Select Curve", window=extrude.window)
    curve.count()                 # 0 when the section is empty
    curve.activate()              # orange row + viewport HUD
    curve.select_at(933, 509)     # click a curve in the viewport -> 1
    print(curve.hud().current())  # "Infer Curves"
    curve.set_rule("Single Curve")
    curve.deselect_at(933, 509)   # Shift+click removes one object
    curve.clear()                 # click empty viewport -> 0

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Behaviour recorded on Designcenter / NX 2606 (1832x1026):

* **Row anatomy** - leading state mark (red ``*`` / ``✗`` while empty, green
  check once an object is selected), the prompt text with the picked count in
  parentheses (``Select Curve (3)``), and tail buttons: the task-specific
  buttons of the command (Edit Section + Curve Rule for an Extrude section)
  plus icons that open the viewport HUD.
* **Active row** - clicking a pick row gives it the orange background and arms
  the viewport for that row; the status bar restates the row prompt.  Clicking
  another dialog control (a value field, a checkbox) turns the row white and
  disarms the viewport.  Only one row of a dialog is active at a time.
* **Auto advance** - when a required row is satisfied NX activates the next
  required pick row (Extrude Section -> Specify Vector, Unite Target -> Tool).
* **Picking** - a plain viewport click adds the hit object to the active row
  and increments the count; ``Shift+MB1`` removes an already selected object.
  Clicking empty viewport space clears the **active row only**.
* **HUD** - while the row is active a floating HUD appears near the selection:
  the selection-rule combo, a quick toggle icon, the ``...`` options button
  (an ``Options`` window with ``Chain Between`` / ``Tangent Angle (Degrees)``
  for the curve rules) and a caret that collapses it to a small curve badge
  (the ``UG_DM_MINIBAR`` window) which expands again when clicked.
* **Curve rule list** - Single Curve, Connected Curves, Tangent Curves, Feature
  Curves, Face Edges, Sheet Edges, Region Boundary Curves, Curves in Group,
  Infer Curves.  Body rule list - Single Body, Feature Bodies, Bodies in
  Group.
"""

from __future__ import annotations

import os
import re
import tempfile
import time
from typing import TYPE_CHECKING, Sequence

from .measure import read_png
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "PICK_CURVE_RULES",
    "PICK_BODY_RULES",
    "PICK_FACE_RULES",
    "PICK_RULES",
    "PICK_ROW_PATTERN",
    "PICK_BLANK_POINT",
    "PickComponent",
    "PickHud",
    "PickOptionsDialog",
    "pick_count",
    "pick_row_key",
]

#: Curve rule dropdown of the viewport selection HUD, NX 2606 order.
PICK_CURVE_RULES = (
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

#: Body rule dropdown (Unite / Subtract / Intersect / body collectors).
PICK_BODY_RULES = (
    "Single Body",
    "Feature Bodies",
    "Bodies in Group",
)

#: Face rule dropdown of the face collectors (e.g. the Trim tool row).
PICK_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: Every rule label the HUD can show.
PICK_RULES = PICK_CURVE_RULES + PICK_BODY_RULES + PICK_FACE_RULES

#: A pick row, e.g. ``Select Curve (3)`` or ``Select Body to Delete (0)``.
PICK_ROW_PATTERN = re.compile(r"Select[^()\[\]]*?\(\s*\d+\s*\)", re.IGNORECASE)

#: A viewport point that is empty background on the recorded 1832x1026 layout.
#: ``op.pick_component(label).clear(point=...)`` can override it.
PICK_BLANK_POINT = (330, 760)

_ORANGE_MIN = (0.78, 0.55, 0.35)


def _now() -> float:
    return time.time()


def pick_row_key(text: str) -> str:
    """Comparison key of a pick row: whitespace and icons removed."""
    compact = re.sub(r"\s+", "", text).lower()
    compact = re.sub(r"^[^0-9a-z]+", "", compact)
    return compact


def pick_count(text: str) -> int:
    """The ``(n)`` count of a pick row, or -1 when the row has no count."""
    match = re.search(r"\(\s*(\d+)\s*\)", text)
    return int(match.group(1)) if match is not None else -1


def _rule_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text).lower()
    return re.sub(r"^[^0-9a-z]+", "", compact)


class PickComponent:
    """One ``Select ... (n)`` row of an NX command dialog."""

    def __init__(self, op: "NXOperator", label: str, *,
                 window: Window | None = None) -> None:
        self.op = op
        self.label = label
        self.window = window
        self._key = _rule_key(label)

    # ------------------------------------------------------------ reading
    def lines(self, *, full_screen: bool | None = None) -> list["OcrLine"]:
        if self.window is not None and full_screen is not True:
            return self.op.ocr(window=self.window)
        return self.op.ocr(full_screen=True)

    def _match(self, lines: Sequence["OcrLine"]) -> list["OcrLine"]:
        rows: list["OcrLine"] = []
        for line in lines:
            text = line.text.strip()
            if not PICK_ROW_PATTERN.search(text):
                continue
            if self._key and self._key not in pick_row_key(text):
                continue
            rows.append(line)
        rows.sort(key=lambda item: (item.y, item.x))
        return rows

    def rows(self, *, full_screen: bool | None = None) -> list["OcrLine"]:
        """All rows matching this component prompt (one per dialog row)."""
        return self._match(self.lines(full_screen=full_screen))

    def row(self, *, full_screen: bool | None = None) -> "OcrLine":
        rows = self.rows(full_screen=full_screen)
        if not rows:
            raise LookupError(
                "pick row %r not found; visible rows: %s"
                % (self.label, [line.text.strip() for line in self.lines()]))
        return rows[0]

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def prompt(self) -> str:
        """The row label without the ``(n)`` count, e.g. ``Select Curve``."""
        line = self.row()
        text = line.text.strip()
        # OCR merges the leading state mark into the label ("X Select Curve").
        text = re.sub(r"^[Xx×✕✖*✓√]+\s+(?=Select)", "", text)
        text = re.sub(r"\s*\(\s*\d+\s*\)\s*$", "", text).strip()
        text = re.sub(r"^[^A-Za-z]+", "", text)
        return re.sub(r"\s+", " ", text).strip()

    def count(self) -> int:
        """Number of picked objects shown in the row's parentheses."""
        value = pick_count(self.row().text)
        return max(0, value)

    def is_set(self) -> bool:
        return self.count() > 0

    def status(self) -> str | None:
        """The NX status-bar prompt restating the active row."""
        full = self.op.ocr(full_screen=True)
        main = next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter" in w.title), None)
        if main is None:
            return None
        bottom = main.rect.y + main.rect.height
        lines = [item for item in full
                 if bottom - 70 <= item.y <= bottom - 4
                 and item.x < main.rect.x + 620]
        lines.sort(key=lambda item: (item.y, item.x))
        texts = [item.text.strip() for item in lines if item.text.strip()]
        return " ".join(texts) if texts else None

    # ------------------------------------------------------------- colours
    def _shot(self):
        temp = os.path.join(tempfile.gettempdir(),
                            "nxoperator-pick-%d.png" % os.getpid())
        shot = self.op.screenshot_full(temp)
        return read_png(shot.path)

    def background(self) -> tuple[int, int, int]:
        """The median background colour of the row band (orange when active)."""
        line = self.row()
        image = self._shot()
        samples: list[tuple[int, int, int]] = []
        x0 = max(0, line.x + 4)
        x1 = min(image.width - 1, line.x + line.width + 120)
        y0 = max(0, line.y + 2)
        y1 = min(image.height - 1, line.y + line.height - 2)
        for y in range(y0, y1 + 1, 2):
            for x in range(x0, x1 + 1, 2):
                samples.append(image.pixel(x, y))
        if not samples:
            return (255, 255, 255)
        samples.sort(key=lambda item: item[0] + item[1] + item[2])
        return samples[len(samples) // 2]

    def is_active(self) -> bool:
        """True when the row carries the orange active-pick background."""
        r, g, b = self.background()
        return (r >= 200 and 150 <= g <= 235 and 120 <= b <= 210
                and r - b >= 40)

    # ------------------------------------------------------------- actions
    def activate(self) -> None:
        """Click the row: it turns orange and the viewport picks into it."""
        line = self.row()
        if self.window is not None:
            try:
                self.window.focus()
            except Exception:
                pass
        self.op.click(*line.center)
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Activate the row, click ``(x, y)`` and return the new count."""
        before = self.count()
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        deadline = _now() + 4.0
        while value <= before and _now() < deadline:
            self.op.wait(0.4)
            value = self.count()
        return value

    def deselect_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Remove one object with Shift+MB1 (NX deselect gesture)."""
        before = self.count()
        self.activate()
        self.op.modified_click(int(x), int(y), modifiers=("shift",))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        deadline = _now() + 4.0
        while value >= before and before > 0 and _now() < deadline:
            self.op.wait(0.4)
            value = self.count()
        return value

    def toggle_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Plain click on an object of the active row (adds it)."""
        before = self.count()
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        deadline = _now() + 4.0
        while value == before and _now() < deadline:
            self.op.wait(0.4)
            value = self.count()
        return value

    def clear(self, *, point: tuple[int, int] = PICK_BLANK_POINT,
              settle: float = 1.0) -> int:
        """Clear the active row by clicking empty viewport space (NX rule).

        NX clears only the row that is active; the other rows of the dialog
        keep their selections.
        """
        before = self.count()
        if before == 0:
            return 0
        self.activate()
        self.op.click(int(point[0]), int(point[1]))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        deadline = _now() + 4.0
        while value > 0 and _now() < deadline:
            self.op.wait(0.4)
            value = self.count()
        return value

    # ---------------------------------------------------------------- HUD
    def hud(self) -> "PickHud":
        return PickHud(self)

    def rule(self) -> str | None:
        return self.hud().current()

    def set_rule(self, name: str) -> str:
        return self.hud().set_rule(name)


class PickHud:
    """The floating viewport selection HUD of an active pick row."""

    def __init__(self, component: PickComponent) -> None:
        self.component = component
        self.op = component.op

    def _rule_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.op.ocr(full_screen=True) if lines is None else list(lines)
        known = {_rule_key(name): name for name in PICK_RULES}
        rect = self.component.window.rect if self.component.window is not None else None
        matches = []
        for item in source:
            text = _rule_key(item.text)
            if text not in known:
                continue
            if rect is not None and rect.x <= item.x <= rect.x + rect.width \
                    and rect.y <= item.y <= rect.y + rect.height:
                continue
            matches.append(item)
        if not matches:
            raise LookupError("pick HUD rule line not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def visible(self) -> bool:
        try:
            self._rule_line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        """The rule text currently shown by the HUD combo."""
        line = self._rule_line()
        key = _rule_key(line.text)
        for name in PICK_RULES:
            if _rule_key(name) == key:
                return name
        return line.text.strip()

    def _family(self, name: str) -> tuple[str, ...]:
        if name in PICK_BODY_RULES:
            return PICK_BODY_RULES
        if name in PICK_FACE_RULES:
            return PICK_FACE_RULES
        return PICK_CURVE_RULES

    def open_menu(self):
        """Open the rule combo and return the OCR lines it exposes."""
        line = self._rule_line()
        self.op.click(*line.center)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        known = {_rule_key(name) for name in PICK_RULES}
        items = [item for item in full
                 if _rule_key(item.text) in known
                 and line.y + 6 <= item.y <= line.y + 300
                 and line.x - 80 <= item.x <= line.x + 360]
        items.sort(key=lambda item: (item.y, item.x))
        return items

    def rules(self) -> list[str]:
        """The rule items of the currently open menu (OCR text)."""
        lines = self.open_menu()
        return [line.text.strip() for line in lines]

    def close_menu(self, *, point: tuple[int, int] | None = None) -> None:
        if point is None:
            line = self._rule_line()
            point = (line.x + 60, line.y - 14)
        self.op.click(*point)
        self.op.wait(0.4)

    def set_rule(self, name: str) -> str:
        """Choose a rule through the combo (keyboard navigation, NX order)."""
        family = self._family(name)
        canonical = next((item for item in family
                          if _rule_key(item) == _rule_key(name)), None)
        if canonical is None:
            raise ValueError("unknown pick rule %r" % name)
        line = self._rule_line()
        self.op.click(*line.center)
        self.op.wait(0.8)
        self.op.chord("home")
        self.op.wait(0.2)
        for _ in range(family.index(canonical)):
            self.op.chord("down")
            self.op.wait(0.12)
        self.op.chord("enter")
        self.op.wait(0.8)
        return canonical

    def options(self) -> "PickOptionsDialog":
        """Open the HUD ``...`` selection Options window."""
        line = self._rule_line()
        self.op.click(line.x + 205, line.y + max(4, line.height // 2))
        self.op.wait(1.0)
        window = next((w for w in windows()
                       if w.process == "ugraf.exe" and w.title.strip() == "Options"),
                      None)
        if window is None:
            raise LookupError("pick HUD Options window did not open")
        return PickOptionsDialog(self, window)

    def collapsed(self) -> bool:
        """True when the HUD shrank to its ``UG_DM_MINIBAR`` badge."""
        return any("UG_DM_MINIBAR" in w.title for w in windows())

    def expand(self) -> bool:
        """Click the collapsed badge and report whether the HUD came back."""
        badge = next((w for w in windows() if "UG_DM_MINIBAR" in w.title), None)
        if badge is None:
            return self.visible()
        rect = badge.rect
        self.op.click(rect.x + rect.width // 2, rect.y + rect.height // 2)
        self.op.wait(0.8)
        return self.visible()


class PickOptionsDialog:
    """The HUD ``...`` Options window (Chain Between / Tangent Angle)."""

    def __init__(self, hud: PickHud, window: Window) -> None:
        self.hud = hud
        self.op = hud.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines() if line.text.strip()]

    def set_tangent_angle(self, value: float | int | str) -> None:
        """Fill ``Tangent Angle (Degrees)`` (NX default 0.5000)."""
        lines = self.lines()
        line = next((item for item in lines if "Tangent Angle" in item.text), None)
        if line is None:
            raise LookupError("Tangent Angle row not found")
        self.window.focus()
        self.op.double_click(self.window.rect.x + 276, line.y + line.height // 2)
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.4)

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
