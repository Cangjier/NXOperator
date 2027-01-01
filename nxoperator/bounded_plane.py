"""Objects for the NX 2606 **Bounded Plane** dialog.

Bounded Plane creates a planar sheet inside a closed, planar chain of curves or
edges.  In NX 2606 it opens from the command search (Ctrl+Space ``Bounded
Plane``); the Surface ribbon group does not have a direct button.  The dialog
is a 322 px wide docked window at the right edge of the screen, titled
``Bounded Plane``::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    bp = op.open_bounded_plane()
    bp.boundary.count()                      # Select Curve (n)
    bp.boundary.select_at(1156, 447)         # click one edge; returns new count
    bp.boundary.hud.choose_rule("Single Curve")
    bp.boundary.hud.choose_rule("Connected Curves")
    bp.footer.preview_enabled()
    bp.footer.toggle_preview()
    bp.footer.show_result()
    bp.footer.apply()                        # commits and keeps the dialog open
    bp.footer.ok()                           # commits and closes the dialog
    bp.footer.cancel()                       # closes without committing
    bp.alerts()                              # "Alert Dialog" window, if any

Everything is real UI input (OCR + pointer/keyboard); no NX SDK is imported.

Dialog structure on NX 2606:

* **Planar Section** - one ``Select Curve (n)`` pick row.  Clicking the icon
  at the right end of the row opens the viewport **Curve Rule HUD**.  Its
  rules (NX 2606 order): ``Single Curve``, ``Connected Curves``,
  ``Tangent Curves``, ``Feature Curves``, ``Face Edges``, ``Sheet Edges``,
  ``Region Boundary Curves``, ``Curves in Group``, ``Infer Curves``.
  ``Connected Curves`` is the default: one click on a rectangle edge selects
  the whole closed loop of four curves; ``Single Curve`` selects one;
  ``Feature Curves`` selects every curve of the picked sketch feature.
  The owner-drawn popup is read by OCR, which can miss the last row
  (``Infer Curves``); ``choose`` falls back to the bottom row position.
* **Footer** - ``Preview`` (default checked), ``Show Result``, ``OK``,
  ``Apply``, ``Cancel``.  With no selection OK and Apply are disabled; a
  successful Apply/OK adds ``Bounded Plane (n)`` to the Part Navigator.
* **Validation** - confirming an open or single-curve section raises the
  owner-drawn ``Alert Dialog`` (bottom right) with the message
  ``String not closed.`` and disables OK/Apply until the selection changes.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import TrimFooter, TrimSelection, _TrimPart, _canonical, _label_key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "BOUNDED_PLANE_TITLE",
    "BOUNDED_PLANE_RULES",
    "BOUNDED_PLANE_ALERT",
    "BoundedPlaneRuleMenu",
    "BoundedPlaneHud",
    "BoundedPlaneSelection",
    "BoundedPlaneFooter",
    "BoundedPlaneBoundary",
    "BoundedPlaneDialog",
]

BOUNDED_PLANE_TITLE = "Bounded Plane"

#: Selection rules shown by the viewport curve-rule HUD (NX 2606 order).
BOUNDED_PLANE_RULES = (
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

#: Message of the owner-drawn Alert Dialog shown for an open section.
BOUNDED_PLANE_ALERT = "String not closed."


def _rule_popup() -> Window | None:
    """Return the open curve-rule dropdown popup (an untitled small window)."""
    for window in windows():
        if (window.process == "ugraf.exe" and window.title.strip() == ""
                and 120 < window.rect.width < 260
                and window.rect.height > 130):
            return window
    return None


class BoundedPlaneRuleMenu:
    """The curve-rule dropdown popup of the selection HUD.

    The popup is a separate owner-drawn window with an empty title; it is
    read directly instead of from the full-screen OCR pass.  Do not focus it:
    giving it focus dismisses the menu.
    """

    def __init__(self, dialog: "BoundedPlaneDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def items(self) -> list[str]:
        keys = {_label_key(name) for name in BOUNDED_PLANE_RULES}
        found = [line.text.strip() for line in self.op.ocr(window=self.window)
                 if _label_key(line.text) in keys]
        # keep NX order, de-duplicated
        ordered = []
        for name in BOUNDED_PLANE_RULES:
            if any(_label_key(text) == _label_key(name) for text in found):
                ordered.append(name)
        return ordered

    def choose(self, rule: str, *, settle: float = 0.8) -> str:
        canonical = _canonical(rule, BOUNDED_PLANE_RULES)
        if canonical is None:
            raise ValueError("unknown Bounded Plane curve rule: %r" % rule)
        wanted = _label_key(canonical)
        for _attempt in range(4):
            for line in self.op.ocr(window=self.window):
                if _label_key(line.text) == wanted:
                    self.op.click(*line.center)
                    self.op.wait(settle)
                    return canonical
            self.op.wait(0.25)
        if canonical == BOUNDED_PLANE_RULES[-1]:
            # The owner-drawn popup's last row is not always returned by OCR
            # (the menu screenshot shows it below Curves in Group).  Click the
            # bottom row by position.
            rect = self.window.rect
            self.op.click(rect.x + rect.width // 2,
                          rect.y + rect.height - 13)
            self.op.wait(settle)
            return canonical
        raise LookupError(
            "Bounded Plane curve rule %r not found; visible: %s"
            % (rule, ", ".join(self.items())))

    def close(self) -> None:
        try:
            self.op.chord("esc")
        except Exception:
            pass
        self.op.wait(0.4)

    def __enter__(self) -> "BoundedPlaneRuleMenu":
        return self

    def __exit__(self, *_exc) -> None:
        if _rule_popup() is not None:
            self.close()


class BoundedPlaneHud:
    """The viewport curve-rule HUD of the ``Select Curve`` row."""

    def __init__(self, dialog: "BoundedPlaneDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        keys = {_label_key(name) for name in BOUNDED_PLANE_RULES}
        for _attempt in range(6):
            for line in self.op.ocr(full_screen=True):
                if _label_key(line.text) in keys:
                    return line
            self.op.wait(0.25)
        return None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    #: Back-compat name used by other dialog objects.
    current = filter

    def rules(self) -> list[str]:
        return list(BOUNDED_PLANE_RULES)

    def activate(self) -> None:
        """Click the icon at the right end of the Select Curve row."""
        row = self.dialog.boundary.select.row()
        rect = self.dialog.window.rect
        self.op.click(rect.x + rect.width - 17, int(row.center[1]))
        self.op.wait(0.9)

    def open_menu(self) -> BoundedPlaneRuleMenu:
        current = self._rule_line()
        if current is None:
            self.activate()
            current = self._rule_line()
        if current is None:
            raise LookupError("Bounded Plane curve rule HUD is not visible")
        self.op.click(*current.center)
        self.op.wait(0.8)
        popup = _rule_popup()
        if popup is None:
            # One retry; the first click may only activate the row.
            self.activate()
            current = self._rule_line()
            if current is not None:
                self.op.click(*current.center)
                self.op.wait(0.8)
                popup = _rule_popup()
        if popup is None:
            raise LookupError("Bounded Plane curve rule menu did not open")
        return BoundedPlaneRuleMenu(self.dialog, popup)

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, BOUNDED_PLANE_RULES)
        if canonical is None:
            raise ValueError("unknown Bounded Plane curve rule: %r" % rule)
        current = self._rule_line()
        if current is None:
            self.activate()
            current = self._rule_line()
        if current is not None and _label_key(current.text) == _label_key(canonical):
            return canonical
        menu = self.open_menu()
        result = menu.choose(canonical)
        self.dialog.refresh()
        return result


class BoundedPlaneSelection(TrimSelection):
    """The ``Select Curve (n)`` row."""

    def __init__(self, dialog: "BoundedPlaneDialog") -> None:
        super().__init__(dialog, "Select Curve")

    def count(self) -> int:
        text = self.row().text
        compact = "".join(ch for ch in text if not ch.isspace())
        match = re.search(r"\(+(\d+)", compact)
        return int(match.group(1)) if match else 0

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        # The row is already active in Bounded Plane; clicking it again would
        # toggle the HUD.  Just pick and read the counter back.
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > 0:
                break
            self.op.wait(0.4)
            value = self.count()
        return value


class BoundedPlaneFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        """Read the Preview check box.

        NX 2606 draws an unchecked Preview box as a light-cyan square and a
        checked one with a dark-teal check mark.  The generic Trim checkbox
        reader counts the light-cyan fill as "checked", so Bounded Plane uses
        the check-mark ink instead.
        """
        line = self.find("Preview")
        if any(ch in line.text for ch in "\u2713\u2714\u221a\u2611"):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        hits = 0
        for y in range(line.y - 2, line.y + line.height + 3):
            for x in range(line.x - 38, line.x - 2):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if r < 100 and g > 95 and b > 110 and g > r + 30:
                    hits += 1
        return hits >= 3

    def set_preview(self, state: bool, *, settle: float = 0.9) -> None:
        state = bool(state)
        if self.preview_enabled() != state:
            self.toggle_preview()
            self.op.wait(settle)

    def _wait_busy(self, timeout: float = 30.0) -> None:
        start = time.time()
        self.op.wait(0.8)
        while time.time() - start < timeout:
            busy = any(w.process == "ugraf.exe"
                       and w.title.strip() == "Work in Progress"
                       for w in windows())
            if not busy:
                break
            self.op.wait(0.4)
        self.op.wait(0.5)

    def apply(self) -> None:
        self._button("Apply", settle=0.6)
        self._wait_busy()

    def ok(self) -> None:
        self._button("OK", settle=0.6)
        self._wait_busy()
        self.op.wait(0.4)


class BoundedPlaneBoundary(_TrimPart):
    """The ``Planar Section`` group: Select Curve row + Curve Rule HUD."""

    def __init__(self, dialog: "BoundedPlaneDialog") -> None:
        super().__init__(dialog)
        self.select = BoundedPlaneSelection(dialog)
        self.hud = BoundedPlaneHud(dialog)

    def count(self) -> int:
        return self.select.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.select.select_at(x, y, settle=settle)

    def clear(self) -> None:
        """Clear the selection with the row's X button."""
        lines = self.lines()
        row = self.select.row(lines=lines)
        target = None
        for line in self._same_row(row, lines=lines):
            if line.text.strip() in ("X", "x", "×", "✕", "✖"):
                target = line
                break
        self.window.focus()
        if target is not None:
            self.op.click(*target.center)
        else:
            # The red X is drawn at the left of the row and may be OCR'd as
            # part of the label line (e.g. "× Select Curve (4)").
            self.op.click(self.window.rect.x + 15, self._row_y(row))
        self.op.wait(0.8)

    def choose_rule(self, rule: str) -> str:
        return self.hud.choose_rule(rule)


class BoundedPlaneDialog:
    """The whole NX Bounded Plane dialog and its group objects."""

    TITLE = BOUNDED_PLANE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.boundary = BoundedPlaneBoundary(self)
        self.footer = BoundedPlaneFooter(self)

    # ------------------------------------------------------------ lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 45.0) -> "BoundedPlaneDialog":
        """Return the open Bounded Plane dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Bounded Plane")
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                op.wait(0.4)
        if existing is None:
            raise RuntimeError("Bounded Plane dialog did not appear")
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

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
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
            raise LookupError("Bounded Plane label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # -------------------------------------------------------------- alerts
    def alert_window(self) -> Window | None:
        for window in windows():
            if window.process == "ugraf.exe" and window.title.strip() == "Alert Dialog":
                return window
        return None

    def alerts(self) -> list[str]:
        """Return OCR lines of the owner-drawn Alert Dialog (often empty)."""
        window = self.alert_window()
        if window is None:
            return []
        try:
            return [line.text.strip() for line in self.op.ocr(window=window)
                    if line.text.strip()]
        except Exception:
            return []

    def has_alert(self) -> bool:
        return self.alert_window() is not None

    def close_alert(self) -> bool:
        """Dismiss the Alert Dialog by clicking its X (bottom-right)."""
        window = self.alert_window()
        if window is None:
            return False
        rect = window.rect
        self.op.click(rect.x + rect.width - 9, rect.y + 9)
        self.op.wait(0.8)
        return self.alert_window() is None

    def wait_busy(self, timeout: float = 30.0) -> None:
        self.footer._wait_busy(timeout)

    def cancel(self) -> None:
        self.footer.cancel()

    def __enter__(self) -> "BoundedPlaneDialog":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.cancel()
