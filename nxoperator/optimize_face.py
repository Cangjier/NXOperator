"""Objects for the NX 2606 **Optimize Face** dialog (Home / Synchronous Modeling).

``Optimize Face`` cleans up faces of a body so that later modelling operations
are more robust.  On the 1832 x 1026 English NX 2606 UI the command is reached
through the Ctrl+Space command search (``Optimize Face`` -> Commands) or the
Synchronous Modeling ``More`` menu and opens as a 322 px wide window docked at
the top-right of the main window::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    dlg = op.open_optimize_face()           # opens the command when needed
    dlg.hud.rule()                          # "Single Face"
    dlg.hud.rules()                         # all eight face rules
    dlg.hud.set_rule("Feature Faces")
    dlg.face.select_at(900, 430)            # Select Face (1)
    dlg.face.count()                        # selected faces
    dlg.face.find_interesting_faces()       # Find Interesting Faces mode
    dlg.settings.tolerance.value()          # 0.01 (mm)
    dlg.settings.tolerance.set(0.03)
    dlg.settings.report.checked()           # True
    dlg.settings.report.toggle()
    dlg.settings.clean_body_before_optimize.set_checked(True)
    color = dlg.settings.open_color("High Interest")   # Object Color dialog
    color.select_rgb((0, 255, 0)); color.ok()
    options = dlg.hud.open_options()        # Options window (Chain Between ...)
    options.tangent_angle(); options.close()
    dlg.footer.apply()                      # applies and keeps the dialog
    dlg.footer.ok()                         # applies and closes
    dlg.footer.cancel()                     # closes without applying

Everything is real pointer / keyboard UI automation located with OCR and
pixel sampling; no NX SDK is imported.  Complete surface observed in NX 2606
on this machine:

* **Window** - title ``Optimize Face``, 322 x 417 px.  Title bar has Help
  (``?``) and Close (``X``) only; there is no gear / Dialog Options menu.
* **Face group** - ``Select Face (n)`` picker row plus the
  ``Find Interesting Faces`` button.  The viewport HUD shows the face rule
  drop-down (eight rules, see ``OPTIMIZE_FACE_RULES``) with its ``...``
  button that swaps the dialog for the ``Options`` window (``Chain Between``,
  ``Tangent Angle (Degrees)`` default ``0.5000``, ``Close``).
  A freshly opened command uses ``Single Face``: clicking a face of the
  fixture Block selects one face; ``Feature Faces`` / ``Body Faces`` select
  all six faces of the Block (feature / body scope).  The status bar shows
  ``Select faces to optimize`` and, after a pick, ``Face selected``.
* **Settings group** - check boxes ``Emphasize Faces and Edges`` (off),
  ``Check Faces`` (off), ``Clean Body before Optimize`` (on), ``Report``
  (on); the colour swatches ``High Interest`` (red) and ``Medium Interest``
  (yellow) open the ``Object Color`` window (Palette grid, Find, Subsets:
  All (By Color) / Favorites / All (By Index), Inherit -> Select Object,
  OK / Cancel); the read-only line ``Block (n) last cleaned: ...`` appears
  once a body is selected (``Unknown`` before the first clean); ``Tolerance``
  numeric field default ``0.010 mm`` (value 0 is clamped to ``0.001``;
  non-numeric input raises the modal ``Input Validation`` window).
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.  OK and Apply are disabled
  until at least one face is selected; ``Apply`` commits and keeps the
  dialog open, ``OK`` commits and closes, ``Cancel`` closes without commit.
  A committed result appears in Model History as ``Optimize Face (n)`` and
  Ctrl+Z undoes it in one step.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Callable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "OPTIMIZE_FACE_TITLE",
    "OPTIMIZE_FACE_RULES",
    "OPTIMIZE_FACE_CHECKS",
    "OPTIMIZE_FACE_COLOR_TITLE",
    "OPTIMIZE_FACE_COLOR_SUBSETS",
    "OPTIMIZE_FACE_OPTIONS_TITLE",
    "OPTIMIZE_FACE_OPTIONS_ITEMS",
    "OPTIMIZE_FACE_DEFAULT_TOLERANCE",
    "OptimizeFaceDialog",
    "OptimizeFaceFace",
    "OptimizeFaceHud",
    "OptimizeFaceRuleMenu",
    "OptimizeFaceSettings",
    "OptimizeFaceCheck",
    "OptimizeFaceValue",
    "OptimizeFaceFooter",
    "OptimizeFaceColorDialog",
    "OptimizeFaceOptions",
]

#: Window title of the docked NX 2606 Optimize Face dialog.
OPTIMIZE_FACE_TITLE = "Optimize Face"

#: Face rule drop-down entries in observed order (viewport HUD).
OPTIMIZE_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Boss or Pocket Faces",
    "Rib Faces",
    "Slot Faces",
)

#: Settings check boxes (label, default checked).
OPTIMIZE_FACE_CHECKS = (
    ("Emphasize Faces and Edges", False),
    ("Check Faces", False),
    ("Clean Body before Optimize", True),
    ("Report", True),
)

#: Object Color window (opened by the High/Medium Interest swatches).
OPTIMIZE_FACE_COLOR_TITLE = "Object Color"
OPTIMIZE_FACE_COLOR_SUBSETS = ("All (By Color)", "Favorites", "All (By Index)")

#: Options window opened by the HUD ``...`` button.
OPTIMIZE_FACE_OPTIONS_TITLE = "Options"
OPTIMIZE_FACE_OPTIONS_ITEMS = ("Chain Between", "Tangent Angle (Degrees)")

#: Default tolerance in mm.
OPTIMIZE_FACE_DEFAULT_TOLERANCE = 0.01

#: HUD row y position on the 1832 x 1026 layout.
_HUD_Y = 232

_CHECK_LABELS = {
    "emphasize": "Emphasize Faces and Edges",
    "emphasize faces and edges": "Emphasize Faces and Edges",
    "check faces": "Check Faces",
    "checkfaces": "Check Faces",
    "clean body before optimize": "Clean Body before Optimize",
    "cleanbodybeforeoptimize": "Clean Body before Optimize",
    "report": "Report",
}


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _key(text: str) -> str:
    return re.sub(r"\s+", "", (text or "")).lower()


def _canonical(text: str, names: Sequence[str]) -> str | None:
    seen = _compact(text)
    if not seen:
        return None
    for name in names:
        if _compact(name) == seen:
            return name
    matches = [name for name in names if _compact(name).startswith(seen)]
    if len(matches) == 1:
        return matches[0]
    return None


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text or "")
    return float(match.group(0)) if match else None


def _is_text(data: Sequence[tuple[int, int, int]]) -> bool:  # pragma: no cover - helper
    return bool(data)


def _win_popup_rects() -> list[Window]:
    """Untitled NX popup windows (rule menu, search rows...)."""
    out: list[Window] = []
    for w in windows():
        if (w.process == "ugraf.exe" and not w.title.strip()
                and 30 <= w.rect.width <= 700 and 20 <= w.rect.height <= 700):
            out.append(w)
    return out


def _dialog_window(op: "NXOperator", *, timeout: float = 2.0) -> Window:
    """Return the docked Optimize Face dialog window (322 x 417), skipping modals.

    NX titles both the dialog and its confirmation modal ``Optimize Face``;
    the modal (``... removes parameters ... Yes / No``) is only 390 x 116, so
    the real dialog is recognised by its height.
    """
    deadline = time.time() + timeout
    while True:
        for w in windows():
            if (w.process == "ugraf.exe" and w.title.strip() == OPTIMIZE_FACE_TITLE
                    and w.rect.height >= 250):
                return w
        if time.time() >= deadline:
            raise LookupError("no window matched: Optimize Face dialog")
        time.sleep(0.2)


class OptimizeFaceRuleMenu:
    """The face-rule popup opened from the viewport HUD."""

    def __init__(self, hud: "OptimizeFaceHud",
                 entries: list[tuple[str, "OcrLine"]]) -> None:
        self.hud = hud
        self.op = hud.op
        self.entries = entries

    @property
    def items(self) -> list[str]:
        return [name for name, _line in self.entries]

    def choose(self, name: str, *, settle: float = 0.9) -> str:
        canonical = _canonical(name, OPTIMIZE_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown Optimize Face rule %r; rules are %r"
                             % (name, self.items))
        line = next((item for item_name, item in self.entries
                     if item_name == canonical), None)
        if line is None:
            raise LookupError("rule %r is not in the open menu %r"
                              % (canonical, self.items))
        self.op.click(*line.center)
        self.op.wait(settle)
        self.hud.dialog.refresh()
        self.hud.dialog.focus()
        return canonical


class OptimizeFaceHud:
    """Viewport HUD of Optimize Face: face rule and its ``...`` options."""

    def __init__(self, dialog: "OptimizeFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.op.ocr(full_screen=True)

    def rule_line(self) -> "OcrLine":
        for line in self._lines():
            if not (600 <= line.center[0] <= 1260):
                continue
            if not (_HUD_Y - 18 <= line.center[1] <= _HUD_Y + 18):
                continue
            if _canonical(line.text, OPTIMIZE_FACE_RULES) is not None:
                return line
        raise LookupError("Optimize Face HUD rule label not found")

    def rule(self) -> str:
        canonical = _canonical(self.rule_line().text, OPTIMIZE_FACE_RULES)
        if canonical is None:
            raise LookupError("Optimize Face HUD rule is not recognised")
        return canonical

    def _caret(self, line: "OcrLine" | None = None) -> tuple[int, int]:
        line = line or self.rule_line()
        return int(line.center[0]) + 114, int(line.center[1])

    def _menu_entries_from(self, lines: Sequence["OcrLine"], *,
                           hud_area: bool = True) -> list[tuple[str, "OcrLine"]]:
        found: list[tuple[str, "OcrLine"]] = []
        for item in sorted(lines, key=lambda it: (it.y, it.x)):
            if hud_area and not (600 <= item.center[0] <= 1350
                                 and 200 <= item.center[1] <= 700):
                continue
            canonical = _canonical(item.text, OPTIMIZE_FACE_RULES)
            if canonical is not None and canonical not in [n for n, _ in found]:
                found.append((canonical, item))
        return found

    def _poll_rule_entries(self, seconds: float) -> list[tuple[str, "OcrLine"]]:
        end = time.time() + seconds
        while time.time() < end:
            for popup in _win_popup_rects():
                try:
                    rows = self.op.ocr(window=popup)
                except Exception:
                    continue
                found = self._menu_entries_from(rows, hud_area=False)
                if len(found) >= 2:
                    return found
            try:
                rows = self.op.ocr(full_screen=True)
                found = self._menu_entries_from(rows)
                if len(found) >= 2:
                    return found
            except Exception:
                pass
            self.op.wait(0.25)
        return []

    def open_rule_menu(self, *, timeout: float = 14.0) -> OptimizeFaceRuleMenu:
        """Click the rule drop-down and collect the eight rules from the popup."""
        entries = self._poll_rule_entries(0.5)
        deadline = time.time() + timeout
        while time.time() < deadline and not entries:
            try:
                line = self.rule_line()
            except LookupError:
                line = None
            if line is not None:
                self.dialog.window.focus()
                self.op.click(*self._caret(line))
            self.op.wait(1.0)
            entries = self._poll_rule_entries(6.0)
        if not entries:
            raise LookupError("Optimize Face HUD rule menu did not open")
        return OptimizeFaceRuleMenu(self, entries)

    def rules(self) -> list[str]:
        """Return all rules and close the menu by re-picking the current rule."""
        menu = self.open_rule_menu()
        items = list(menu.items)
        try:
            current = _canonical(self.rule_line().text, OPTIMIZE_FACE_RULES)
        except LookupError:
            current = items[0]
        if current in items:
            menu.choose(current)
        return items

    def set_rule(self, name: str, *, settle: float = 0.9) -> str:
        canonical = _canonical(name, OPTIMIZE_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown Optimize Face rule %r" % name)
        try:
            if self.rule() == canonical:
                return canonical
        except LookupError:
            pass
        self.open_rule_menu().choose(canonical, settle=settle)
        for _ in range(8):
            try:
                if self.rule() == canonical:
                    return canonical
            except LookupError:
                pass
            self.op.wait(0.3)
        return canonical

    def _dots_point(self) -> tuple[int, int]:
        try:
            line = self.rule_line()
            return int(line.x + line.width) + 108, int(line.center[1])
        except LookupError:
            return 1154, _HUD_Y

    def open_options(self, *, timeout: float = 8.0) -> "OptimizeFaceOptions":
        """Click the HUD ``...`` button and return the Options sub-window.

        NX swaps the dialog in place: the ``Optimize Face`` window disappears
        and is replaced by the 322 x 126 ``Options`` window (Chain Between,
        Tangent Angle (Degrees), Close).
        """
        self.dialog.window.focus()
        self.op.click(*self._dots_point())
        deadline = time.time() + timeout
        while time.time() < deadline:
            for w in windows():
                if w.process == "ugraf.exe" and w.title.strip() == OPTIMIZE_FACE_OPTIONS_TITLE:
                    w.focus()
                    self.op.wait(0.4)
                    return OptimizeFaceOptions(self.op, w)
            self.op.wait(0.3)
        raise LookupError("Optimize Face Options window did not open")

    def options(self) -> "OptimizeFaceOptions":
        """Open the Options window, read its rows and close it again."""
        options = self.open_options()
        try:
            return options
        finally:
            try:
                options.close()
            except Exception:  # pragma: no cover - close is best effort
                pass


class OptimizeFaceOptions:
    """The ``Options`` window opened from the HUD ``...`` button."""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def refresh(self) -> Window:
        self.window = self.op.find_window(OPTIMIZE_FACE_OPTIONS_TITLE, exact=True,
                                          timeout=3.0)
        return self.window

    def exists(self) -> bool:
        try:
            self.refresh()
            return True
        except LookupError:
            return False

    def focus(self) -> None:
        self.window.focus()

    def lines(self) -> list["OcrLine"]:
        try:
            return self.op.ocr(window=self.window)
        except Exception:  # pragma: no cover - window may have vanished
            self.refresh()
            return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def row(self, needle: str) -> "OcrLine":
        wanted = _key(needle)
        for line in self.lines():
            if wanted in _key(line.text):
                return line
        raise LookupError("Options row %r not found" % needle)

    def _value_line(self) -> "OcrLine":
        label = self.row("Tangent Angle")
        for line in self.lines():
            number = _first_number(line.text)
            if number is not None and line.center[1] >= label.center[1] - 4 \
                    and line.center[1] <= label.center[1] + 24:
                return line
        raise LookupError("Tangent Angle value line not found")

    def tangent_angle(self) -> float | None:
        return _first_number(self._value_line().text)

    def tangent_angle_text(self) -> str:
        return self._value_line().text.strip()

    def set_tangent_angle(self, value: float | int | str, *,
                          settle: float = 0.6) -> None:
        line = self._value_line()
        self.window.focus()
        self.op.double_click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.2)
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)

    def _check_point(self) -> tuple[int, int]:
        line = self.row("Chain Between")
        return int(line.x) + 6, int(line.center[1])

    def chain_between_checked(self) -> bool:
        line = self.row("Chain Between")
        shot = self.op.screenshot()
        hits = 0
        rect = self.window.rect
        for dy in range(-6, 8, 2):
            for dx in range(-14, 12, 2):
                x, y = int(line.x) + dx, int(line.y) + 7 + dy
                if not (rect.x <= x < rect.x + rect.width and rect.y <= y < rect.y + rect.height):
                    continue
                try:
                    r, g, b = shot.pixel(x, y)
                except Exception:
                    continue
                if (b > 120 and b > r + 30) or (g > 150 and g > r + 40 and g > b + 60):
                    hits += 1
        return hits >= 2

    def set_chain_between(self, value: bool) -> bool:
        if self.chain_between_checked() != bool(value):
            self.op.click(*self._check_point())
            self.op.wait(0.5)
        return self.chain_between_checked()

    def close(self, *, timeout: float = 8.0) -> "OptimizeFaceDialog":
        """Close the Options window and wait for the Optimize Face dialog."""
        button = next((line for line in self.lines() if _key(line.text) == "close"), None)
        if button is None:
            raise LookupError("Options Close button not found")
        self.op.click(*button.center)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                return OptimizeFaceDialog(self.op, _dialog_window(self.op, timeout=0.3))
            except LookupError:
                self.op.wait(0.2)
        raise LookupError("Optimize Face dialog did not return after Options Close")


class OptimizeFaceFace:
    """Face group: ``Select Face (n)`` picker and ``Find Interesting Faces``."""

    def __init__(self, dialog: "OptimizeFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine":
        for line in self.dialog.lines():
            if "selectface" in _compact(line.text):
                return line
        raise LookupError("Optimize Face Select Face row not found")

    def count(self) -> int:
        match = re.search(r"\((\d+)\)", self.line().text)
        if match is None:
            raise LookupError("Optimize Face Select Face count not found")
        return int(match.group(1))

    def activate(self, *, settle: float = 0.6) -> None:
        """Click the ``Select Face (n)`` row to (re)arm the viewport HUD picker."""
        line = self.line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Click a face in the viewport and return the new ``Select Face (n)``."""
        self.dialog.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(settle)
        return self.count()

    def find_interesting_faces(self, *, settle: float = 1.0) -> None:
        """Press ``Find Interesting Faces`` (enters the analysis pick mode)."""
        line = self.button_line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def button_line(self) -> "OcrLine":
        for line in self.dialog.lines():
            if "findinterestingfaces" in _compact(line.text):
                return line
        raise LookupError("Optimize Face Find Interesting Faces button not found")

    def button_tooltip(self) -> str | None:
        """Return the hover tooltip text, if the button is hovered long enough."""
        line = self.button_line()
        self.op.move(int(line.center[0]), int(line.center[1]))
        self.op.wait(1.5)
        text = []
        for w in windows():
            if w.process == "ugraf.exe" and not w.title.strip() \
                    and 100 <= w.rect.width <= 600 and 20 <= w.rect.height <= 400:
                try:
                    rows = self.op.ocr(window=w)
                except Exception:
                    continue
                if any("Find" in r.text for r in rows):
                    text.extend(r.text for r in rows)
        return " ".join(text) if text else None


class OptimizeFaceCheck:
    """A Settings check box, read by pixel sampling of the blue tick."""

    def __init__(self, dialog: "OptimizeFaceDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def line(self) -> "OcrLine":
        wanted = _compact(self.label)
        best = None
        for line in self.dialog.lines():
            seen = _compact(line.text)
            if seen == wanted or seen.startswith(wanted):
                return line
            if wanted.startswith(seen) and len(seen) >= 8 and best is None:
                best = line
        if best is not None:
            return best
        raise LookupError("Optimize Face check box %r not found" % self.label)

    def checked(self) -> bool:
        line = self.line()
        shot = self.op.screenshot()
        rect = self.dialog.window.rect
        hits = 0
        for dy in range(0, max(line.height, 16), 2):
            for dx in range(-20, 3, 2):
                x, y = line.x + dx, line.y + dy
                if not (rect.x <= x < rect.x + rect.width and rect.y <= y < rect.y + rect.height):
                    continue
                try:
                    r, g, b = shot.pixel(x, y)
                except Exception:
                    continue
                if (b > 120 and b > r + 30) or (g > 150 and g > r + 40 and g > b + 60):
                    hits += 1
        return hits >= 3

    def toggle(self, *, settle: float = 0.5) -> bool:
        before = self.checked()
        line = self.line()
        self.dialog.window.focus()
        self.op.click(line.x - 2, int(line.center[1]))
        self.op.wait(settle)
        after = self.checked()
        for _ in range(10):
            if after != before:
                break
            self.op.wait(0.25)
            after = self.checked()
        return after

    def set_checked(self, value: bool) -> bool:
        wanted = bool(value)
        if self.checked() != wanted:
            self.toggle()
            for _ in range(10):
                if self.checked() == wanted:
                    break
                self.op.wait(0.25)
        return self.checked()


class OptimizeFaceValue:
    """A numeric Settings field (Tolerance)."""

    def __init__(self, dialog: "OptimizeFaceDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def label_line(self) -> "OcrLine":
        wanted = _key(self.label)
        for line in self.dialog.lines():
            if _key(line.text) == wanted:
                return line
        raise LookupError("Optimize Face field %r not found" % self.label)

    def value_line(self) -> "OcrLine":
        for attempt in range(4):
            label = self.label_line()
            for line in self.dialog.lines():
                if (_first_number(line.text) is not None
                        and abs(line.center[1] - label.center[1]) <= 14):
                    return line
            self.op.wait(0.35)
        # fallback: the edit field right of the label (OCR may mis-read 0 as O)
        label = self.label_line()
        for line in self.dialog.lines():
            if (line.x > label.x + 120
                    and abs(line.center[1] - label.center[1]) <= 20
                    and line.text.strip().lower() not in ("mm",)):
                return line
        raise LookupError("Optimize Face value of %r not found" % self.label)

    def text(self) -> str:
        return self.value_line().text.strip()

    def value(self) -> float | None:
        text = self.text().replace("O", "0").replace("o", "0").replace("l", "1")
        return _first_number(text)

    def set(self, value: float | int | str, *, settle: float = 0.8) -> None:
        line = self.value_line()
        self.dialog.window.focus()
        self.op.double_click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.25)
        self.op.chord("ctrl+a")
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.15)
        self.op.chord("enter")
        self.op.wait(settle)


class OptimizeFaceSettings:
    """Settings group of Optimize Face."""

    def __init__(self, dialog: "OptimizeFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.emphasize_faces_and_edges = OptimizeFaceCheck(dialog, "Emphasize Faces and Edges")
        self.check_faces = OptimizeFaceCheck(dialog, "Check Faces")
        self.clean_body_before_optimize = OptimizeFaceCheck(dialog, "Clean Body before Optimize")
        self.report = OptimizeFaceCheck(dialog, "Report")
        self.tolerance = OptimizeFaceValue(dialog, "Tolerance")

    def checks(self) -> dict[str, bool]:
        return {
            "Emphasize Faces and Edges": self.emphasize_faces_and_edges.checked(),
            "Check Faces": self.check_faces.checked(),
            "Clean Body before Optimize": self.clean_body_before_optimize.checked(),
            "Report": self.report.checked(),
        }

    def body_last_cleaned(self) -> str | None:
        for line in self.dialog.lines():
            if "lastcleaned" in _compact(line.text):
                match = re.search(r"last cleaned:\s*(.+)$", line.text.strip())
                if match:
                    return match.group(1).strip()
                return line.text.strip()
        return None

    def swatch_center(self, which: str) -> tuple[int, int]:
        wanted = _key(which)
        target = None
        for line in self.dialog.lines():
            if wanted in _key(line.text) and "interest" in _key(line.text):
                target = line
                break
        if target is None:
            raise LookupError("Optimize Face swatch %r not found" % which)
        rect = self.dialog.window.rect
        return int(rect.x + rect.width - 61), int(target.center[1])

    def color_rgb(self, which: str) -> tuple[int, int, int]:
        x, y = self.swatch_center(which)
        shot = self.op.screenshot()
        return tuple(int(v) for v in shot.pixel(x, y))

    def open_color(self, which: str, *, timeout: float = 8.0) -> "OptimizeFaceColorDialog":
        """Click the High/Medium Interest swatch and return the Object Color dialog."""
        x, y = self.swatch_center(which)
        self.dialog.window.focus()
        self.op.click(x, y)
        deadline = time.time() + timeout
        while time.time() < deadline:
            for w in windows():
                if w.process == "ugraf.exe" and w.title.strip() == OPTIMIZE_FACE_COLOR_TITLE:
                    w.focus()
                    self.op.wait(0.4)
                    return OptimizeFaceColorDialog(self.op, w)
            self.op.wait(0.3)
        raise LookupError("Object Color dialog did not open from %r swatch" % which)


class OptimizeFaceFooter:
    """OK / Apply / Cancel footer."""

    def __init__(self, dialog: "OptimizeFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        for line in self.dialog.lines():
            if _key(line.text) == wanted:
                return line
        raise LookupError("Optimize Face button %r not found" % label)

    def enabled(self, label: str) -> bool:
        line = self.button(label)
        shot = self.op.screenshot()
        r, g, b = shot.pixel(int(line.center[0]), int(line.center[1]))
        return r < 130 and (g > 90 or b > 110)

    def click(self, label: str, *, settle: float = 1.0) -> None:
        line = self.button(label)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self, *, settle: float = 1.2) -> None:
        self.click("OK", settle=settle)

    def apply(self, *, settle: float = 1.5) -> None:
        self.click("Apply", settle=settle)

    def cancel(self, *, settle: float = 0.9) -> None:
        self.click("Cancel", settle=settle)


class OptimizeFaceColorDialog:
    """The ``Object Color`` window opened by a High/Medium Interest swatch."""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def refresh(self) -> Window:
        self.window = self.op.find_window(OPTIMIZE_FACE_COLOR_TITLE, exact=True,
                                          timeout=3.0)
        return self.window

    def focus(self) -> None:
        self.window.focus()

    def lines(self) -> list["OcrLine"]:
        try:
            return self.op.ocr(window=self.window)
        except Exception:  # pragma: no cover
            self.refresh()
            return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def row(self, needle: str) -> "OcrLine":
        wanted = _key(needle)
        for line in self.lines():
            if wanted in _key(line.text):
                return line
        raise LookupError("Object Color row %r not found" % needle)

    def find_text(self) -> str | None:
        try:
            line = self.row("Find")
        except LookupError:
            return None
        return line.text.strip()

    def set_find(self, text: str, *, settle: float = 0.6) -> None:
        line = self.row("Find")
        # the edit field sits to the right of the Find label
        x = int(self.window.rect.x + 100)
        y = int(line.center[1])
        self.op.click(x, y)
        self.op.wait(0.2)
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
        self.op.type_text(text)
        self.op.wait(0.2)
        self.op.chord("enter")
        self.op.wait(settle)

    def _subset_lines(self, rows: Sequence["OcrLine"]) -> list[tuple[str, "OcrLine"]]:
        found: list[tuple[str, "OcrLine"]] = []
        for r in sorted(rows, key=lambda it: (it.y, it.x)):
            c = _canonical(r.text, OPTIMIZE_FACE_COLOR_SUBSETS)
            if c is not None and c not in [n for n, _ in found]:
                found.append((c, r))
        return found

    def subsets(self, *, timeout: float = 4.0) -> list[str]:
        line = self.row("Subsets")
        self.window.focus()
        self.op.click(int(self.window.rect.x + 210), int(line.center[1]))
        deadline = time.time() + timeout
        found: list[tuple[str, "OcrLine"]] = []
        while time.time() < deadline:
            rows: list["OcrLine"] = []
            try:
                rows.extend(self.op.ocr(window=self.window))
            except Exception:
                pass
            try:
                rows.extend(self.op.ocr(full_screen=True))
            except Exception:
                pass
            found = self._subset_lines(rows)
            if len(found) >= 2:
                break
            self.op.wait(0.25)
        # dismiss by clicking the dialog title area
        self.op.click(int(self.window.rect.x + 60), int(self.window.rect.y + 12))
        self.op.wait(0.5)
        if len(found) < 2:
            raise LookupError("Object Color Subsets menu did not open")
        return [n for n, _ in found]

    def set_subset(self, name: str, *, settle: float = 0.8) -> str:
        canonical = _canonical(name, OPTIMIZE_FACE_COLOR_SUBSETS)
        if canonical is None:
            raise ValueError("unknown Object Color subset %r" % name)
        line = self.row("Subsets")
        self.window.focus()
        self.op.click(int(self.window.rect.x + 210), int(line.center[1]))
        deadline = time.time() + settle + 5.0
        while time.time() < deadline:
            rows: list["OcrLine"] = []
            try:
                rows.extend(self.op.ocr(window=self.window))
            except Exception:
                pass
            try:
                rows.extend(self.op.ocr(full_screen=True))
            except Exception:
                pass
            hit = next((r for n, r in self._subset_lines(rows) if n == canonical), None)
            if hit is not None:
                self.op.click(*hit.center)
                self.op.wait(settle)
                self.refresh()
                self.focus()
                return canonical
            self.op.wait(0.25)
        raise LookupError("Object Color subset %r not found" % canonical)

    def color_at(self, x: int, y: int) -> tuple[int, int, int]:
        shot = self.op.screenshot()
        return tuple(int(v) for v in shot.pixel(int(x), int(y)))

    def palette_region(self) -> tuple[int, int, int, int]:
        rect = self.window.rect
        return rect.x + 22, rect.y + 96, rect.x + rect.width - 14, rect.y + 552

    def find_color(self, predicate: Callable[[int, int, int], bool]) -> tuple[int, int] | None:
        """Find a palette swatch whose 7x7 centre satisfies ``predicate(r,g,b)``."""
        shot = self.op.screenshot()
        x0, y0, x1, y1 = self.palette_region()
        for y in range(y0, y1, 8):
            for x in range(x0, x1, 8):
                try:
                    r, g, b = shot.pixel(x, y)
                except Exception:
                    continue
                if not predicate(r, g, b):
                    continue
                if all(predicate(*shot.pixel(x + dx, y + dy))
                       for dx in (-3, 0, 3) for dy in (-3, 0, 3)):
                    return x, y
        return None

    def select_rgb(self, rgb: tuple[int, int, int], *, tolerance: int = 40,
                   settle: float = 0.5) -> tuple[int, int]:
        """Pick the flat palette swatch closest to ``rgb`` (exact channel match first)."""
        r0, g0, b0 = rgb

        def matches(r: int, g: int, b: int) -> bool:
            return abs(r - r0) <= tolerance and abs(g - g0) <= tolerance and abs(b - b0) <= tolerance

        point = self.find_color(matches)
        if point is None:
            raise LookupError("no palette swatch matching %r" % (rgb,))
        self.op.click(*point)
        self.op.wait(settle)
        return point

    def select_color_name(self, name: str, *, settle: float = 0.5) -> tuple[int, int]:
        wanted = name.strip().lower()
        presets = {
            "red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255),
            "yellow": (255, 255, 0), "cyan": (0, 255, 255), "magenta": (255, 0, 255),
            "white": (255, 255, 255), "black": (0, 0, 0),
        }
        if wanted not in presets:
            raise ValueError("unknown palette colour name %r" % name)
        return self.select_rgb(presets[wanted], tolerance=30, settle=settle)

    def select_at(self, x: int, y: int, *, settle: float = 0.5) -> None:
        self.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    def inherit_select_object(self) -> "OcrLine":
        line = self.row("Select Object")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)
        return line

    def ok(self, *, settle: float = 1.0) -> None:
        line = next((l for l in self.lines() if _key(l.text) == "ok"), None)
        if line is None:
            raise LookupError("Object Color OK button not found")
        self.op.click(*line.center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 0.9) -> None:
        line = next((l for l in self.lines() if _key(l.text) == "cancel"), None)
        if line is None:
            raise LookupError("Object Color Cancel button not found")
        self.op.click(*line.center)
        self.op.wait(settle)


class OptimizeFaceDialog:
    """The NX 2606 Optimize Face window and all of its controls."""

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window or _dialog_window(op, timeout=2.0)
        self.face = OptimizeFaceFace(self)
        self.hud = OptimizeFaceHud(self)
        self.settings = OptimizeFaceSettings(self)
        self.footer = OptimizeFaceFooter(self)

    # ----------------------------------------------------------------- open
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "OptimizeFaceDialog":
        """Return the open dialog, else open it through the command search."""
        try:
            window = _dialog_window(op, timeout=1.2)
            window.focus()
            op.wait(0.3)
            return cls(op, window)
        except LookupError:
            pass
        main = next((w for w in windows() if "Designcenter Modeling" in w.title), None)
        if main is not None:
            main.focus()
            op.wait(0.3)
        hit = None
        for _attempt in range(3):
            results = op.search("Optimize Face", settle=1.5, timeout=8.0)
            hit = next((r for r in results if _key(r.name) == _key("Optimize Face")), None)
            if hit is not None:
                break
            op.key("escape")
            op.wait(0.5)
            if main is not None:
                main.focus()
                op.wait(0.3)
        if hit is None:
            op.key("escape")
            raise LookupError("NX command search did not find Optimize Face")
        op.click(int(hit.center[0]), int(hit.center[1]))
        deadline = time.time() + timeout
        window = None
        while time.time() < deadline:
            try:
                window = _dialog_window(op, timeout=0.3)
                break
            except LookupError:
                op.wait(0.2)
        if window is None:
            raise LookupError("Optimize Face dialog did not open")
        window.focus()
        op.wait(0.6)
        return cls(op, window)

    # ------------------------------------------------------------- lifecycle
    def exists(self) -> bool:
        try:
            self.refresh()
            return True
        except LookupError:
            return False

    def refresh(self) -> Window:
        self.window = _dialog_window(self.op, timeout=2.0)
        return self.window

    def focus(self) -> None:
        self.window.focus()

    def lines(self) -> list["OcrLine"]:
        try:
            rows = self.op.ocr(window=self.window)
        except Exception:  # pragma: no cover - window may have been swapped
            self.refresh()
            rows = self.op.ocr(window=self.window)
        if not rows:
            self.refresh()
            rows = self.op.ocr(window=self.window)
        return rows

    def read_lines(self) -> list["OcrLine"]:
        """Alias used by shared Trim helpers."""
        return self.lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    # ------------------------------------------------------------- shortcuts
    def rule(self) -> str:
        return self.hud.rule()

    def rules(self) -> list[str]:
        return self.hud.rules()

    def set_rule(self, name: str) -> str:
        return self.hud.set_rule(name)

    def count(self) -> int:
        return self.face.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.face.select_at(x, y, settle=settle)

    def find_interesting_faces(self) -> None:
        self.face.find_interesting_faces()

    def tolerance(self) -> float | None:
        return self.settings.tolerance.value()

    def set_tolerance(self, value: float | int | str) -> None:
        self.settings.tolerance.set(value)

    def checks(self) -> dict[str, bool]:
        return self.settings.checks()

    def body_last_cleaned(self) -> str | None:
        return self.settings.body_last_cleaned()

    def open_color(self, which: str) -> OptimizeFaceColorDialog:
        return self.settings.open_color(which)

    def ok(self, *, settle: float = 1.2) -> None:
        self.footer.ok(settle=settle)

    def apply(self, *, settle: float = 1.5) -> None:
        self.footer.apply(settle=settle)

    def cancel(self, *, settle: float = 0.9) -> None:
        self.footer.cancel(settle=settle)

    # --------------------------------------------------------------- modals
    def _alert_windows(self) -> list[Window]:
        known = {"Designcenter Modeling", "Object Color", OPTIMIZE_FACE_OPTIONS_TITLE}
        found = []
        for w in windows():
            if w.process != "ugraf.exe" or not w.title.strip():
                continue
            title = w.title.strip()
            if title == OPTIMIZE_FACE_TITLE and w.rect.height < 250:
                found.append(w)          # confirmation modal (Yes / No)
            elif title not in known and title != OPTIMIZE_FACE_TITLE:
                found.append(w)
        return found

    def alert_windows(self) -> list[Window]:
        return self._alert_windows()

    def alert_text(self) -> str | None:
        windows_found = self._alert_windows()
        if not windows_found:
            return None
        texts = []
        for w in windows_found:
            try:
                texts.extend(l.text for l in self.op.ocr(window=w))
            except Exception:
                continue
        return " ".join(texts) if texts else None

    def dismiss_alert(self, *, settle: float = 0.6) -> bool:
        """Click OK/Close/Yes in the modal alert if one is open."""
        for w in self._alert_windows():
            try:
                rows = self.op.ocr(window=w)
            except Exception:
                continue
            button = next((l for l in rows
                           if _key(l.text) in ("ok", "close", "yes")), None)
            if button is not None:
                self.op.click(*button.center)
                self.op.wait(settle)
                return True
        return False

    # ------------------------------------------------------- confirm modal
    def _confirm_window(self) -> Window | None:
        for w in windows():
            if (w.process == "ugraf.exe" and w.title.strip() == OPTIMIZE_FACE_TITLE
                    and w.rect.height < 250):
                return w
        return None

    def confirmation_text(self) -> str | None:
        """Text of the Yes/No modal raised when the body feature is parametric."""
        w = self._confirm_window()
        if w is None:
            return None
        try:
            rows = self.op.ocr(window=w)
        except Exception:
            return None
        return " ".join(r.text for r in rows) if rows else None

    def _answer_confirm(self, label: str, *, settle: float = 1.2) -> bool:
        w = self._confirm_window()
        if w is None:
            return False
        rows = self.op.ocr(window=w)
        button = next((r for r in rows if _key(r.text) == _key(label)), None)
        if button is None:
            return False
        self.op.click(*button.center)
        self.op.wait(settle)
        return True

    def confirm_yes(self, *, settle: float = 1.2) -> bool:
        """Answer Yes to the ``This operation removes parameters ...`` modal."""
        return self._answer_confirm("Yes", settle=settle)

    def confirm_no(self, *, settle: float = 0.9) -> bool:
        return self._answer_confirm("No", settle=settle)

    # ------------------------------------------------------- report window
    def report_window(self, *, timeout: float = 3.0) -> Window | None:
        """The ``Information`` window shown when Report is checked and the
        optimisation is confirmed (Optimize Face Report for Body (n))."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            for w in windows():
                if (w.process == "ugraf.exe" and w.title.strip() == "Information"
                        and w.rect.width >= 400):
                    return w
            time.sleep(0.2)
        return None

    def report_lines(self) -> list[str]:
        w = self.report_window(timeout=1.0)
        if w is None:
            return []
        try:
            return [r.text for r in self.op.ocr(window=w)]
        except Exception:
            return []

    def close_report(self, *, settle: float = 0.8) -> bool:
        w = self.report_window(timeout=0.8)
        if w is None:
            return False
        self.op.click(int(w.rect.x + w.rect.width - 12), int(w.rect.y + 12))
        self.op.wait(settle)
        return True
