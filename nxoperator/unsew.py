"""Objects for the NX 2606 **Unsew** dialog (Surface / Combine).

``Unsew`` breaks a sewn sheet body (or the faces of a solid) into separate
sheet bodies by picking either a face or an edge loop.  On the 1832 x 1026
English NX 2606 UI the command is reached through Ctrl+Space command search
(``Unsew`` -> Suggested Commands) and opens as a 322 px wide dialog docked at
the top-right of the screen::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    dlg = op.open_unsew()                    # opens the command when needed
    dlg.tool.option()                        # "Face" or "Edge"
    dlg.select_at(800, 380)                  # Select Face (1)
    dlg.hud.rule()                           # "Tangent Faces"
    dlg.hud.rules()                          # six face rules
    dlg.hud.set_rule("Single Face")
    dlg.settings.keep_original()             # False / True
    dlg.settings.set_keep_original(False)
    dlg.settings.output()                    # "One Body for Connected Faces"
    dlg.settings.set_output("One Body for Each Face")
    dlg.footer.apply()                       # Unsew (n), dialog stays open
    dlg.footer.ok()                          # commits and closes
    dlg.footer.cancel()                      # closes without committing

Everything is real pointer/keyboard UI automation located with OCR; no NX
SDK is imported.  The complete NX 2606 surface observed on this machine:

* **Tool group** - ``Tool Option`` dropdown with ``Face`` (default on a fresh
  session) and ``Edge`` plus ``Show Shortcuts``; the picker row below is
  ``Select Face (n)`` or ``Select Edge (n)`` and carries an orange star until
  a pick is made and a green tick afterwards.  The dialog remembers the last
  Tool Option, face/edge rule, Keep Original and Output across openings.
* **Viewport HUD** - one rule dropdown per tool.  Face rules (six, in menu
  order): ``Single Face``, ``Tangent Faces`` (default), ``Adjacent Faces``,
  ``Feature Faces``, ``Region Faces``, ``Tangent Region Faces``.  Edge rules
  (five): ``Single Edge``, ``Connected Edges``, ``Tangent Edges`` (default),
  ``Face Edges``, ``Outer Edges of Faces``.  Switching Tool Option inside a
  dialog leaves the other tool's greyed dropdown visible beside the active
  one; a fresh dialog shows only the active tool's dropdown.  On a 2-face
  sheet: ``Single Face`` / ``Tangent Faces`` select the clicked face (1),
  ``Adjacent Faces`` selects the face adjacent to the clicked one (1),
  ``Feature Faces`` selects both faces of the same feature (2).  The two
  region rules first collect boundary faces (count stays 0, status
  ``Select boundary faces for region, or press MB2 to finish the region``)
  and finish on MB2, after which the count is 1.
* **Settings** - collapsible group: ``Keep Original`` check box (off by
  default; the unsew is applied to a copy, so the original body survives) and
  the ``Output`` dropdown (Face tool only): ``One Body for Connected Faces``
  (default - a single body for the connected selected faces) and ``One Body
  for Each Face`` (a separate body for every selected face).
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.  Both OK and Apply stay
  disabled until at least one face/edge is selected.  ``Apply`` commits an
  ``Unsew (n)`` model-history feature and keeps the dialog open; ``OK``
  commits and closes it; ``Cancel`` closes without committing.  ``Ctrl+Z``
  undoes the committed feature.  The title bar has Help (``?``) and Close
  (``X``) only; there is no gear/Dialog Options menu on this command.
* **Semantics** - Face tool: the selected faces are unsewn along their
  boundary edges; a 2-face bent sheet body selected by one face becomes two
  sheet bodies.  Edge tool: ``Select edges to split body``; for a sheet body
  the selected edges must form a closed loop (or span the sheet from laminar
  edge to laminar edge).  A single ridge edge raises the modal alert
  ``The edges do not form a closed loop.``; using the ``Face Edges`` rule on
  the same sheet picks the four boundary edges of the face and succeeds.
  The status bar reports ``Select faces to unsew from body`` in Face mode and
  ``Select edges to split body`` in Edge mode.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "UNSEW_TITLE",
    "UNSEW_TOOL_OPTIONS",
    "UNSEW_TOOL_MENU",
    "UNSEW_FACE_RULES",
    "UNSEW_EDGE_RULES",
    "UNSEW_OUTPUTS",
    "UNSEW_ERRORS",
    "UnsewDialog",
    "UnsewTool",
    "UnsewHud",
    "UnsewRuleMenu",
    "UnsewSettings",
    "UnsewFooter",
    "UnsewMenu",
]

#: Window title of the docked NX 2606 Unsew dialog (and its modal alert).
UNSEW_TITLE = "Unsew"

#: Tool Option values.
UNSEW_TOOL_OPTIONS = ("Face", "Edge")

#: Tool Option menu entries including the trailing shortcut toggle.
UNSEW_TOOL_MENU = ("Face", "Edge", "Show Shortcuts")

#: Face rule drop-down entries in observed order.
UNSEW_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: Edge rule drop-down entries in observed order.
UNSEW_EDGE_RULES = (
    "Single Edge",
    "Connected Edges",
    "Tangent Edges",
    "Face Edges",
    "Outer Edges of Faces",
)

#: Output drop-down values (Face tool).
UNSEW_OUTPUTS = (
    "One Body for Connected Faces",
    "One Body for Each Face",
)

#: Known modal validation messages.
UNSEW_ERRORS = (
    "The edges do not form a closed loop.",
)

#: HUD rule row y on the 1832 x 1026 layout (viewport-fixed, not dialog-relative).
_HUD_Y = 232


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _key(text: str) -> str:
    return re.sub(r"\s+", "", (text or "")).lower()


def _canonical(text: str, names: Sequence[str]) -> str | None:
    """Return the canonical name matching an OCR text (exact first).

    NX clips the ``Output`` value to roughly ``One Body for Conn`` in the
    322 px dialog, so a unique prefix is accepted as well.
    """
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


def _canonical_loose(text: str, names: Sequence[str]) -> str | None:
    """Return the canonical name matching by exact or either-way prefix."""
    exact = _canonical(text, names)
    if exact is not None:
        return exact
    seen = _compact(text)
    if not seen:
        return None
    matches = [name for name in names
               if seen.startswith(_compact(name)) or _compact(name).startswith(seen)]
    if len(matches) == 1:
        return matches[0]
    return None


def _output_value(text: str) -> str | None:
    """Match the (often truncated or mis-read) Output value.

    NX clips the value to about ``One Body for Conr`` and OCR may garble the
    tail, so the distinguishing prefix / word is used instead of the whole
    string.
    """
    seen = _compact(text)
    if not seen:
        return None
    if "each" in seen:
        return "One Body for Each Face"
    if seen.startswith("onebodyforcon"):
        return "One Body for Connected Faces"
    return _canonical(text, UNSEW_OUTPUTS)


class UnsewMenu:
    """A transient dropdown of the Unsew dialog (Tool Option, Output, rule)."""

    def __init__(self, dialog: "UnsewDialog", entries: list[tuple[str, "OcrLine"]],
                 names: Sequence[str]) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.names = tuple(names)
        self.entries = entries

    @property
    def items(self) -> list[str]:
        return [name for name, _line in self.entries]

    def choose(self, name: str, *, settle: float = 0.9) -> str:
        canonical = _canonical_loose(name, self.names)
        if canonical is None:
            raise ValueError("unknown menu item %r; items are %r" % (name, self.items))
        line = next((item for item_name, item in self.entries if item_name == canonical), None)
        if line is None:
            raise LookupError("menu item %r is not visible; items are %r"
                              % (canonical, self.items))
        self.op.click(*line.center)
        self.op.wait(settle)
        self.dialog.refresh()
        return canonical


class UnsewTool:
    """Tool group: Tool Option dropdown and the Face/Edge picker row."""

    def __init__(self, dialog: "UnsewDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.dialog.lines()

    def row_line(self, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        for line in (self._lines() if lines is None else lines):
            text = _compact(line.text)
            if "selectface" in text or "selectedge" in text:
                return line
        return None

    def option(self) -> str:
        """Current Tool Option: ``"Face"`` or ``"Edge"``."""
        row = self.row_line()
        if row is not None:
            return "Edge" if "selectedge" in _compact(row.text) else "Face"
        for line in self._lines():
            text = _compact(line.text)
            if text in ("face", "edge") and line.center[1] < self.dialog.window.rect.y + 90:
                return "Edge" if text == "edge" else "Face"
        raise LookupError("Unsew Tool Option value not found")

    def _tool_option_line(self) -> "OcrLine":
        line = next((item for item in self._lines()
                     if _compact(item.text) == "tooloption"), None)
        if line is None:
            raise LookupError("Unsew Tool Option label not found")
        return line

    def open_menu(self) -> UnsewMenu:
        """Open the Tool Option dropdown and return its entries."""
        window = self.dialog.window
        label = self._tool_option_line()
        window.focus()
        self.op.click(window.rect.x + 180, int(label.center[1]))
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        entries: list[tuple[str, "OcrLine"]] = []
        for line in sorted(full, key=lambda item: (item.center[1], item.center[0])):
            if not (window.rect.x + 120 <= line.center[0]
                    <= window.rect.x + window.rect.width + 60):
                continue
            if not (label.center[1] + 8 <= line.center[1] <= label.center[1] + 120):
                continue
            canonical = _canonical(line.text, UNSEW_TOOL_MENU)
            if canonical is not None and canonical not in [name for name, _ in entries]:
                entries.append((canonical, line))
        if not entries:
            raise LookupError("Unsew Tool Option menu did not open")
        return UnsewMenu(self.dialog, entries, UNSEW_TOOL_MENU)

    def options(self) -> list[str]:
        """Return the Tool Option menu entries and close the menu."""
        menu = self.open_menu()
        items = menu.items
        self._dismiss()
        return items

    def _dismiss(self) -> None:
        window = self.dialog.window
        self.op.click(window.rect.x + 60, window.rect.y + 12)
        self.op.wait(0.5)
        self.dialog.refresh()
        self.dialog.focus()

    def set_option(self, name: str, *, settle: float = 0.9) -> str:
        """Choose ``Face`` or ``Edge``; a no-op when already selected."""
        canonical = _canonical(name, UNSEW_TOOL_OPTIONS)
        if canonical is None:
            raise ValueError("unknown Tool Option: %r" % name)
        if self.option() == canonical:
            return canonical
        self.open_menu().choose(canonical, settle=settle)
        return self.option()

    def show_shortcuts(self) -> list[str]:
        """Toggle Show Shortcuts on the Tool Option menu and return the items."""
        menu = self.open_menu()
        items = menu.items
        line = next((item for item_name, item in menu.entries
                     if item_name == "Show Shortcuts"), None)
        if line is None:
            self._dismiss()
            raise LookupError("Show Shortcuts is not present in the Tool Option menu")
        self.op.click(*line.center)
        self.op.wait(0.8)
        self._dismiss()
        return items


class UnsewRuleMenu:
    """Open viewport-HUD rule dropdown of the Unsew dialog."""

    def __init__(self, hud: "UnsewHud", entries: list[tuple[str, "OcrLine"]]) -> None:
        self.hud = hud
        self.entries = entries

    @property
    def items(self) -> list[str]:
        return [name for name, _line in self.entries]

    def choose(self, name: str, *, settle: float = 0.9) -> str:
        canonical = _canonical_loose(name, self.hud.names)
        if canonical is None:
            raise ValueError("unknown Unsew rule %r" % name)
        line = next((item for item_name, item in self.entries if item_name == canonical), None)
        if line is None:
            raise LookupError("rule %r is not in the open menu %r"
                              % (canonical, self.items))
        self.hud.op.click(*line.center)
        self.hud.op.wait(settle)
        self.hud.dialog.refresh()
        self.hud.dialog.focus()
        return canonical


class UnsewHud:
    """Viewport HUD: the face/edge selection rule dropdown."""

    def __init__(self, dialog: "UnsewDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    @property
    def names(self) -> tuple[str, ...]:
        return (UNSEW_EDGE_RULES if self.dialog.tool.option() == "Edge"
                else UNSEW_FACE_RULES)

    def rule_line(self) -> "OcrLine":
        """The active HUD rule label (face rules or edge rules)."""
        names = self.names
        for line in self.op.ocr(full_screen=True):
            if not (700 <= line.center[0] <= 1300):
                continue
            if not (_HUD_Y - 14 <= line.center[1] <= _HUD_Y + 16):
                continue
            canonical = _canonical(line.text, names)
            if canonical is not None:
                return line
        raise LookupError("active Unsew HUD rule label not found (%r)" % (names,))

    def rule(self) -> str:
        """Current rule name, e.g. ``"Tangent Faces"``."""
        canonical = _canonical(self.rule_line().text, self.names)
        if canonical is None:
            raise LookupError("Unsew HUD rule is not recognised")
        return canonical

    def open_rule_menu(self) -> UnsewRuleMenu:
        """Open the rule dropdown and return its entries."""
        line = self.rule_line()
        window = self.dialog.window
        window.focus()
        self.op.click(int(line.center[0]) + 40, _HUD_Y)
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        names = self.names
        entries: list[tuple[str, "OcrLine"]] = []
        for item in sorted(full, key=lambda line: (line.center[1], line.center[0])):
            if not (700 <= item.center[0] <= 1300):
                continue
            if not (line.center[1] + 8 <= item.center[1] <= _HUD_Y + 200):
                continue
            canonical = _canonical(item.text, names)
            if canonical is not None and canonical not in [name for name, _ in entries]:
                entries.append((canonical, item))
        if not entries:
            raise LookupError("Unsew HUD rule menu did not open")
        return UnsewRuleMenu(self, entries)

    def _dismiss(self) -> None:
        window = self.dialog.window
        self.op.click(window.rect.x + 60, window.rect.y + 12)
        self.op.wait(0.5)
        self.dialog.refresh()
        self.dialog.focus()

    def rules(self) -> list[str]:
        """Return every rule of the active tool and close the menu."""
        menu = self.open_rule_menu()
        items = menu.items
        self._dismiss()
        return items

    def set_rule(self, name: str, *, settle: float = 0.9) -> str:
        """Choose a rule of the active tool; a no-op when already active."""
        canonical = _canonical(name, self.names)
        if canonical is None:
            raise ValueError("unknown Unsew rule %r for tool %s"
                             % (name, self.dialog.tool.option()))
        if self.rule() == canonical:
            return canonical
        self.open_rule_menu().choose(canonical, settle=settle)
        return self.rule()


class UnsewSettings:
    """Settings group: Keep Original and Output."""

    def __init__(self, dialog: "UnsewDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.dialog.lines()

    def expanded(self) -> bool:
        return any("keeporiginal" in _compact(line.text) for line in self._lines())

    def expand(self) -> None:
        if self.expanded():
            return
        line = next((item for item in self._lines()
                     if _compact(item.text) == "settings"), None)
        if line is None:
            raise LookupError("Unsew Settings group not found")
        self.dialog.window.focus()
        self.op.click(self.dialog.window.rect.x + 60, int(line.center[1]))
        self.op.wait(0.8)
        self.dialog.refresh()

    def expand_settings(self) -> None:
        self.expand()

    def _keep_line(self) -> "OcrLine":
        self.expand()
        line = next((item for item in self._lines()
                     if "keeporiginal" in _compact(item.text)), None)
        if line is None:
            raise LookupError("Unsew Keep Original check box not found")
        return line

    def keep_original(self) -> bool:
        """Read the Keep Original check box from the real pixels."""
        line = self._keep_line()
        try:
            shot = self.op.screenshot(window=self.dialog.window)
        except Exception:
            return "☑" in line.text or "✓" in line.text
        rect = self.dialog.window.rect
        hits = 0
        for y in range(int(line.center[1]) - 8, int(line.center[1]) + 9):
            for x in range(rect.x + 14, rect.x + 25):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                # The tick is dark cyan/green on white.  An unchecked box
                # (with or without keyboard focus) has either a white or a
                # light-cyan fill but no dark saturated pixels, so require a
                # dark, colour-dominant pixel here.
                if r < 90 and ((g > r + 40 and g > 90) or (b > r + 40 and b > 90)):
                    hits += 1
        return hits >= 5

    def set_keep_original(self, value: bool, *, settle: float = 0.8) -> bool:
        """Set Keep Original to ``value`` and return the read-back state."""
        line = self._keep_line()
        wanted = bool(value)
        if self.keep_original() == wanted:
            return wanted
        self.dialog.window.focus()
        self.op.click(self.dialog.window.rect.x + 21, int(line.center[1]))
        self.op.wait(settle)
        self.dialog.refresh()
        return self.keep_original()

    def toggle_keep_original(self) -> bool:
        return self.set_keep_original(not self.keep_original())

    def _output_line(self) -> "OcrLine":
        self.expand()
        line = next((item for item in self._lines()
                     if _compact(item.text) in ("output", "ouput")), None)
        if line is None:
            raise LookupError("Unsew Output row not found")
        return line

    def output(self) -> str | None:
        """Current Output value (Face tool), e.g. ``One Body for Connected Faces``."""
        line = self._output_line()
        for item in self._lines():
            if abs(item.center[1] - line.center[1]) > 14:
                continue
            if item.center[0] <= line.center[0]:
                continue
            canonical = _output_value(item.text)
            if canonical is not None:
                return canonical
        return None

    def _open_output_menu(self) -> UnsewMenu:
        line = self._output_line()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 270, int(line.center[1]))
        self.op.wait(0.9)
        full = self.op.ocr(full_screen=True)
        entries: list[tuple[str, "OcrLine"]] = []
        for item in sorted(full, key=lambda line: (line.center[1], line.center[0])):
            if not (window.rect.x + 100 <= item.center[0]
                    <= window.rect.x + window.rect.width + 60):
                continue
            if not (line.center[1] + 6 <= item.center[1] <= line.center[1] + 90):
                continue
            canonical = _output_value(item.text)
            if canonical is not None and canonical not in [name for name, _ in entries]:
                entries.append((canonical, item))
        if not entries:
            raise LookupError("Unsew Output menu did not open")
        return UnsewMenu(self.dialog, entries, UNSEW_OUTPUTS)

    def outputs(self) -> list[str]:
        """Return both Output values and close the menu."""
        menu = self._open_output_menu()
        items = menu.items
        window = self.dialog.window
        self.op.click(window.rect.x + 60, window.rect.y + 12)
        self.op.wait(0.5)
        self.dialog.refresh()
        return items

    def set_output(self, name: str, *, settle: float = 0.9) -> str:
        """Choose an Output value (Face tool) and return the read-back text."""
        canonical = _canonical(name, UNSEW_OUTPUTS)
        if canonical is None:
            raise ValueError("unknown Unsew Output value: %r" % name)
        if self.output() == canonical:
            return canonical
        self._open_output_menu().choose(canonical, settle=settle)
        value = self.output()
        if value is None:
            raise LookupError("Unsew Output value not readable after choosing %r"
                              % canonical)
        return value


class UnsewFooter:
    """Footer buttons: OK / Apply / Cancel."""

    def __init__(self, dialog: "UnsewDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _button(self, label: str, *, settle: float = 1.2) -> None:
        window = self.dialog.window
        line = next((item for item in self.dialog.lines()
                     if _compact(item.text) == label), None)
        if line is None:
            raise LookupError("Unsew %s button not found" % label)
        window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        if self.dialog.exists():
            self.dialog.refresh()

    def ok(self) -> None:
        self._button("ok", settle=1.8)

    def apply(self) -> None:
        self._button("apply", settle=1.8)

    def cancel(self) -> None:
        self._button("cancel", settle=1.0)


class UnsewDialog:
    """The whole NX 2606 Unsew dialog and its group objects."""

    TITLE = UNSEW_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.tool = UnsewTool(self)
        self.hud = UnsewHud(self)
        self.settings = UnsewSettings(self)
        self.footer = UnsewFooter(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "UnsewDialog":
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                         and w.rect.height >= 150), None)
        if existing is None:
            op.focus()
            op.wait(0.3)
            results = op.search("Unsew", settle=1.4, timeout=8.0)
            hit = next((item for item in results
                        if _compact(item.name) == "unsew"), None)
            if hit is None:
                op.key("escape")
                raise RuntimeError(
                    "Unsew was not found in NX command search; rows: %r"
                    % [item.name for item in results])
            op.click(int(hit.center[0]), int(hit.center[1]))
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE
                                 and w.rect.height >= 150), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Unsew dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    # ------------------------------------------------------------- lifecycle
    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   and w.rect.height >= 150 for w in windows())

    def refresh(self) -> Window:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)
        return self.window

    def focus(self) -> None:
        self.window.focus()
        self.op.wait(0.15)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    # ------------------------------------------------------------ selections
    def row_line(self) -> "OcrLine":
        row = self.tool.row_line()
        if row is None:
            raise LookupError("Unsew selection row not found")
        return row

    def option(self) -> str:
        return self.tool.option()

    def set_option(self, name: str) -> str:
        return self.tool.set_option(name)

    def count(self) -> int:
        """Number of selected faces/edges, parsed from ``Select Face (n)``."""
        row = self.row_line()
        match = re.search(r"\((\d+)\)", row.text)
        if match is None:
            raise LookupError("Unsew selection count not readable: %r" % row.text)
        return int(match.group(1))

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Click the viewport at ``(x, y)`` and return the new selection count."""
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        self.refresh()
        return self.count()

    # ----------------------------------------------------------------- rules
    def rule(self) -> str:
        return self.hud.rule()

    def rules(self) -> list[str]:
        return self.hud.rules()

    def set_rule(self, name: str) -> str:
        return self.hud.set_rule(name)

    # -------------------------------------------------------------- settings
    def keep_original(self) -> bool:
        return self.settings.keep_original()

    def set_keep_original(self, value: bool) -> bool:
        return self.settings.set_keep_original(value)

    def output(self) -> str | None:
        return self.settings.output()

    def outputs(self) -> list[str]:
        return self.settings.outputs()

    def set_output(self, name: str) -> str:
        return self.settings.set_output(name)

    # ---------------------------------------------------------- footer/alerts
    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def _alert_window(self) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                     and w.rect.height < 150), None)

    def alert_text(self) -> str | None:
        """Return the modal validation message, or ``None`` when absent."""
        alert = self._alert_window()
        if alert is None:
            return None
        try:
            lines = self.op.ocr(window=alert)
        except LookupError:
            return None
        text = " ".join(item.text.strip() for item in lines)
        for message in UNSEW_ERRORS:
            if message.lower() in text.lower():
                return message
        return text or None

    def dismiss_alert(self) -> bool:
        """Click OK on the modal validation alert when one is present."""
        alert = self._alert_window()
        if alert is None:
            return False
        for item in self.op.ocr(window=alert):
            if _compact(item.text) == "ok":
                self.op.click(*item.center)
                self.op.wait(0.8)
                self.refresh()
                return True
        self.op.click(alert.rect.x + alert.rect.width // 2,
                      alert.rect.y + alert.rect.height - 25)
        self.op.wait(0.8)
        self.refresh()
        return True
