"""Objects for the NX 2606 **Offset Edge** dialog.

Offset Edge is a synchronous-modeling command that imprints an offset copy of
selected edges on an adjacent face (``Along Face``) or in the plane of a planar
edge (``Along Plane of Edge``).  This module wraps every visible control of the
command's real user interface.  All interaction is UI automation (OCR, real
pointer and keyboard input); no NX SDK is used.

Real UI usage::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_offset_edge()
    dlg.select_type("Single Edge")
    dlg.edge.select_at(812, 295)
    dlg.set_distance(8)
    dlg.settings.expand()
    dlg.settings.end_face_behavior.set_mode("Morph")
    dlg.preview.set_checked(True)
    dlg.show_result()
    dlg.ok()

The viewport HUD provides the five selection rules (``Single Edge``,
``Connected Edges``, ``Tangent Edges``, ``Feature Edges``, ``Face Edges``) and,
for the chain rules, an ``...`` HUD Options window with ``Chain Between`` and
``Tangent Angle (Degrees)``.
"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimHud,
    TrimMenu,
    TrimOptionsDialog,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "OFFSET_EDGE_TITLE",
    "OFFSET_EDGE_SELECTION_TYPES",
    "OFFSET_EDGE_METHODS",
    "OFFSET_EDGE_END_FACE_BEHAVIORS",
    "OFFSET_EDGE_GEAR_ITEMS",
    "OFFSET_EDGE_OPTIONS_TITLE",
    "OFFSET_EDGE_FAVORITE_TITLE",
    "OFFSET_EDGE_DEFAULT_TYPE",
    "OFFSET_EDGE_DEFAULT_METHOD",
    "OFFSET_EDGE_DEFAULT_END_FACE_BEHAVIOR",
    "OffsetEdgeDialog",
    "OffsetEdgeFooter",
    "OffsetEdgeDialogOptions",
    "OffsetEdgeFavoriteDialog",
    "OffsetEdgeSettings",
    "OffsetEdgeHud",
    "OffsetEdgeOptionsDialog",
    "OffsetEdgePreview",
    "OffsetEdgeReverseDirection",
    "OffsetEdgeUnit",
    "open_offset_edge",
]

OFFSET_EDGE_TITLE = "Offset Edge"
OFFSET_EDGE_OPTIONS_TITLE = "Options"
OFFSET_EDGE_FAVORITE_TITLE = "Save Favorite As"
OFFSET_EDGE_DEFAULT_TYPE = "Tangent Edges"
OFFSET_EDGE_DEFAULT_METHOD = "Along Face"
OFFSET_EDGE_DEFAULT_END_FACE_BEHAVIOR = "Extend"
OFFSET_EDGE_SELECTION_TYPES = (
    "Single Edge",
    "Connected Edges",
    "Tangent Edges",
    "Feature Edges",
    "Face Edges",
)
OFFSET_EDGE_METHODS = ("Along Face", "Along Plane of Edge")
OFFSET_EDGE_END_FACE_BEHAVIORS = ("Extend", "Morph")
OFFSET_EDGE_GEAR_ITEMS = (
    "Offset Edge (Less)",
    "Offset Edge (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _find_dialog_window() -> Window | None:
    return next(
        (item for item in windows()
         if item.process == "ugraf.exe"
         and item.title.strip() == OFFSET_EDGE_TITLE
         and item.rect.width >= 300),
        None,
    )


class OffsetEdgeReverseDirection:
    """The icon button to the left of ``Distance`` (reverse offset direction)."""

    def __init__(self, dialog: "OffsetEdgeDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def click(self) -> None:
        # The button is drawn as a small orange/blue arrow icon, not a text
        # label.  It is 155 px from the left edge of the 322 px dialog on the
        # Distance row.
        line = self.dialog.find("Distance")
        self.dialog.window.focus()
        self.op.click(
            self.dialog.window.rect.x + 155,
            self.dialog._row_y(line),
        )
        self.op.wait(0.8)


class OffsetEdgePreview(TrimCheck):
    """The Preview check box; the box is 13 px from the dialog's left edge."""

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        rect = self.window.rect
        return rect.x + 13, self._row_y(line)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in "☑✓√●]"):
            self.op.wait(0.05)
            return True
        shot = self.op.screenshot(window=self.window)
        rect = self.window.rect
        hits = 0
        for y in range(max(rect.y, line.y),
                       min(rect.y + rect.height - 1, line.y + line.height), 2):
            for x in range(rect.x + 4, rect.x + 24, 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if ((b > 100 and b > r + 35)
                        or (g > 80 and b > 90 and r < 120)):
                    hits += 1
        return hits >= 2


class OffsetEdgeUnit:
    """The unit dropdown at the right end of the Distance field."""

    def __init__(self, dialog: "OffsetEdgeDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def value(self) -> str | None:
        lines = self.dialog.lines()
        distance = self.dialog.find("Distance", lines=lines)
        candidates = sorted(
            (item for item in lines
             if abs(item.y - distance.y) <= 10
             and item.x > self.dialog.window.rect.x + 230
             and item.text.strip() and not any(ch.isdigit() for ch in item.text)),
            key=lambda item: item.x,
        )
        return candidates[-1].text.strip() if candidates else None

    def _popup_window(self, anchor_y: int) -> Window | None:
        rect = self.dialog.window.rect
        best = None
        for item in windows():
            if (item.process == "ugraf.exe" and not item.title.strip()
                    and rect.x + 220 <= item.rect.x <= rect.x + rect.width
                    and anchor_y - 20 <= item.rect.y <= anchor_y + 80
                    and 20 <= item.rect.width <= 160
                    and 20 <= item.rect.height <= 300):
                if best is None or item.rect.width > best.rect.width:
                    best = item
        return best

    def open_menu(self) -> TrimMenu:
        distance = self.dialog.find("Distance")
        y = self.dialog._row_y(distance)
        self.dialog.window.focus()
        self.op.click(self.dialog.window.rect.x + 286, y)
        popup = None
        for _ in range(16):
            self.op.wait(0.25)
            popup = self._popup_window(distance.y)
            if popup is not None:
                break
        if popup is None:
            raise LookupError("Offset Edge unit menu did not open")
        lines = self.op.ocr(window=popup)
        if not lines:
            raise LookupError("Offset Edge unit menu is unreadable")
        return TrimMenu(
            self.dialog, distance.y, lines,
            (self.dialog.window.rect.x + 40, self.dialog.window.rect.y + 12),
        )

    def choices(self) -> list[str]:
        menu = self.open_menu()
        try:
            return menu.items
        finally:
            menu.close()


class OffsetEdgeSettings(TrimFold):
    """The expanded Settings group with End Face Behavior."""

    _CHILD_LABELS = ("End Face Behavior",)

    def __init__(self, dialog: "OffsetEdgeDialog") -> None:
        super().__init__(dialog, "Settings")
        self.end_face_behavior = TrimChoice(
            dialog, "End Face Behavior", OFFSET_EDGE_END_FACE_BEHAVIORS,
            y_span=150,
        )

    def set_end_face_behavior(self, mode: str) -> None:
        if not self.expanded():
            self.expand()
        self.end_face_behavior.set_mode(mode)

    def end_face_behavior_mode(self) -> str | None:
        if not self.expanded():
            return None
        return self.end_face_behavior.mode()


class OffsetEdgeFooter(TrimFooter):
    """OK / Apply / Cancel of Offset Edge."""

    def ok(self, *, timeout: float = 90.0) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        # OK runs the synchronous operation asynchronously; wait until NX has
        # closed the dialog so the caller never inspects a stale preview.
        deadline = time.time() + timeout
        while time.time() < deadline:
            if _find_dialog_window() is None:
                break
            self.op.wait(0.25)
        else:
            raise TimeoutError("Offset Edge dialog did not close after OK")
        self.op.wait(0.7)

    def apply(self, *, settle: float = 2.5) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class OffsetEdgeFavoriteDialog(TrimFavoriteDialog):
    """The Save Favorite As dialog opened from the Offset Edge gear menu."""

    TITLE = OFFSET_EDGE_FAVORITE_TITLE


class OffsetEdgeDialogOptions(TrimDialogOptions):
    """Gear menu (Less / More), Save Favorite, Collapse, Reset and Help."""

    ITEMS = OFFSET_EDGE_GEAR_ITEMS

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in self.ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 210
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Offset Edge gear menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def save_favorite(self) -> OffsetEdgeFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(
                OFFSET_EDGE_FAVORITE_TITLE, exact=True, timeout=1.5)
        except LookupError:
            return None
        return OffsetEdgeFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> OffsetEdgeFavoriteDialog:
        self.open_menu().choose("Save Favorite As...")
        win = self.op.find_window(
            OFFSET_EDGE_FAVORITE_TITLE, exact=True, timeout=10.0)
        return OffsetEdgeFavoriteDialog(self.dialog, win)


class OffsetEdgeHud(TrimHud):
    """Viewport selection HUD: rule dropdown, ``...`` options and filter."""

    FILTER_KEYS = {_label_key(name) for name in OFFSET_EDGE_SELECTION_TYPES}

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        matches = [item for item in full
                   if _label_key(item.text) in self.FILTER_KEYS
                   and item.y < self.dialog.window.rect.y + 320]
        if not matches:
            raise LookupError("Offset Edge selection HUD not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def current(self) -> str | None:
        line = self.line()
        return _canonical(line.text, OFFSET_EDGE_SELECTION_TYPES) or line.text.strip()

    def _arrow_point(self) -> tuple[int, int]:
        line = self.line()
        # Text starts at line.x; the dropdown arrow is 153 px to its right on
        # the NX 2606 1832x1026 layout.
        return line.x + 153, self.dialog._row_y(line)

    def _popup_window(self) -> Window | None:
        line = self.line()
        best = None
        for item in windows():
            if (item.process == "ugraf.exe" and not item.title.strip()
                    and line.x - 40 <= item.rect.x <= line.x + 80
                    and line.y - 10 <= item.rect.y <= line.y + 80
                    and 100 <= item.rect.width <= 400
                    and 80 <= item.rect.height <= 460):
                if best is None or item.rect.width > best.rect.width:
                    best = item
        return best

    def open_filter_menu(self) -> TrimMenu:
        point = self._arrow_point()
        self.op.click(*point)
        popup = None
        for _ in range(14):
            self.op.wait(0.25)
            popup = self._popup_window()
            if popup is not None:
                break
        if popup is None:
            raise LookupError("Offset Edge selection-type menu did not open")
        lines = self.op.ocr(window=popup)
        if not lines:
            raise LookupError("Offset Edge selection-type menu is unreadable")
        return TrimMenu(self.dialog, self.line().y, lines,
                        (self.dialog.window.rect.x + 40, self.dialog.window.rect.y + 12))

    def set_filter(self, name: str) -> None:
        match = _canonical(name, OFFSET_EDGE_SELECTION_TYPES)
        if match is None:
            raise ValueError("unknown Offset Edge selection type: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.6)

    set_type = set_filter

    def open_options(self, *, timeout: float = 8.0) -> "OffsetEdgeOptionsDialog":
        line = self.line()
        # The ellipsis button sits 180 px right of the start of the rule text.
        self.op.click(line.x + 180, self.dialog._row_y(line))
        win = self.op.wait_for_window(
            OFFSET_EDGE_OPTIONS_TITLE, exact=True, timeout=timeout)
        return OffsetEdgeOptionsDialog(self, win)

    def options(self, *, timeout: float = 8.0) -> "OffsetEdgeOptionsDialog":
        return self.open_options(timeout=timeout)


class OffsetEdgeOptionsDialog(TrimOptionsDialog):
    """HUD Options window with Chain Between and Tangent Angle."""


class OffsetEdgeDialog(TrimDialog):
    """The whole NX 2606 Offset Edge dialog and its group objects."""

    TITLE = OFFSET_EDGE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        super().__init__(op, window if window is not None
                         else op.find_window(self.TITLE, exact=True, timeout=2.0))
        self.edge = TrimSelection(self, "Select Edge", "SelectEdge")
        self.method = TrimChoice(self, "Method", OFFSET_EDGE_METHODS,
                                 y_span=180)
        self.offset_method = self.method
        self.change_face = TrimRowButton(
            self, "Change which Face the Edge is Offset Along")
        self.reverse_direction = OffsetEdgeReverseDirection(self)
        self.distance = TrimValue(self, "Distance")
        self.unit = OffsetEdgeUnit(self)
        self.settings = OffsetEdgeSettings(self)
        self.preview = OffsetEdgePreview(self, "Preview")
        self.show_result_button = TrimRowButton(self, "Show Result")
        self.footer = OffsetEdgeFooter(self)  # type: ignore[assignment]
        self.dialog_options = OffsetEdgeDialogOptions(self)
        self.hud = OffsetEdgeHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0) -> "OffsetEdgeDialog":
        """Return the open Offset Edge dialog, opening it through command search."""
        existing = _find_dialog_window()
        if existing is None:
            op.focus()
            op.wait(0.2)
            try:
                op.chord("esc")
            except Exception:
                pass
            # Ctrl+Space search: the exact command row is the only fully visible
            # "Offset Edge" line below its Commands header.  NX creates the
            # dialog asynchronously (about 3-4 s on this machine).
            op.search("Offset Edge", settle=1.2, timeout=4.0)
            op.wait(0.5)
            main = next((w for w in windows()
                         if w.process == "ugraf.exe" and "Designcenter Modeling" in w.title),
                        None)
            xmin = (main.rect.x + 1380) if main is not None else 1400
            candidates = [line for line in op.ocr(full_screen=True)
                          if line.text.strip() == "Offset Edge"
                          and line.x >= xmin and 55 < line.y < 190]
            if not candidates:
                raise LookupError("visible Offset Edge command row not found")
            op.click(*candidates[0].center)
            deadline = time.time() + max(timeout, 12.0)
            while time.time() < deadline:
                existing = _find_dialog_window()
                if existing is not None:
                    break
                op.wait(0.25)
            if existing is None:
                raise RuntimeError("Offset Edge dialog did not appear")
            op.wait(0.7)  # let the dialog finish its initial layout
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    # ------------------------------------------------------------ shortcuts
    def select_type(self, name: str) -> None:
        self.hud.set_filter(name)

    def select_edge(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.edge.select_at(x, y, settle=settle)

    def set_distance(self, value: float | int | str, *,
                     settle: float = 2.2) -> None:
        self.distance.set(value)
        # Enter commits the numeric value into the live preview while leaving
        # the command open for further edits or a separate OK / Apply.
        self.op.wait(settle)

    def distance_value(self) -> float | None:
        return self.distance.value()

    def method_mode(self) -> str | None:
        return self.method.mode()

    def set_method(self, name: str) -> None:
        self.method.set_mode(name)
        self.op.wait(0.8)

    def change_offset_face(self) -> None:
        if not self.change_face.exists():
            raise RuntimeError(
                "Change which Face is only available with Method = Along Face")
        self.change_face.click()
        self.op.wait(1.0)

    def reverse(self) -> None:
        self.reverse_direction.click()

    def toggle_preview(self) -> None:
        self.preview.toggle()

    def show_result(self) -> None:
        self.show_result_button.click()
        self.op.wait(0.8)

    def ok(self, *, timeout: float = 90.0) -> None:
        self.footer.ok(timeout=timeout)

    def apply(self, *, settle: float = 2.5) -> None:
        self.footer.apply(settle=settle)

    def cancel(self) -> None:
        self.footer.cancel()

    # ---------------------------------------------------------------- state
    def edge_count(self) -> int:
        return self.edge.count()

    def alert_text(self) -> str:
        """Text of the current bottom-right NX Alerts toast, if any."""
        lines = [item for item in self.op.ocr(full_screen=True)
                 if item.x > 1380 and item.y > 855]
        lines.sort(key=lambda item: (item.y, item.x))
        skip = ("Alerts", "激活 Windows", "转到", "Select edges to offset",
                "Select an object to perform an action")
        picked: list[str] = []
        alert_seen = False
        for item in lines:
            text = item.text.strip()
            if not text or any(token in text for token in skip):
                continue
            if text == "Alerts":
                alert_seen = True
                continue
            if alert_seen or any(word in text.lower()
                                 for word in ("must", "cannot", "failed",
                                              "valid", "edge", "chain")):
                picked.append(text)
        return " ".join(picked)

    def read_state(self) -> dict[str, object]:
        state: dict[str, object] = {
            "edges": self.edge_count(),
            "method": self.method_mode(),
            "distance": self.distance_value(),
            "preview": self.preview.checked(),
            "settings_expanded": self.settings.expanded(),
        }
        try:
            state["hud_type"] = self.hud.current()
        except LookupError:
            state["hud_type"] = None
        if self.settings.expanded():
            state["end_face_behavior"] = self.settings.end_face_behavior.mode()
        return state

    def capture(self, path, *, full_screen: bool = True) -> None:
        self.refresh()
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


def open_offset_edge(op: "NXOperator", *, timeout: float = 20.0) -> OffsetEdgeDialog:
    """Open and return the NX 2606 Offset Edge dialog."""
    return OffsetEdgeDialog.open(op, timeout=timeout)
