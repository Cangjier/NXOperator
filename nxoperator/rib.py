"""Objects for the NX 2606 **Rib** dialog.

Rib adds a thin-walled rib / rib network to a solid body by extruding an
intersecting planar section.  On NX 2606 the docked dialog is titled ``Rib``
and contains:

* **Target** - ``Select Body (n)`` (one solid body).
* **Section** - ``Select Curve (n)`` with the two intent buttons: the left
  sketch-pencil icon enters the *Sketch Section* sketch task, the right
  curve-and-circle icon selects existing curves.  All curves must be coplanar.
* **Walls** - ``Perpendicular to Section Plane`` / ``Parallel to Section
  Plane`` (Parallel is available for a single chain), ``Reverse Rib Side``,
  ``Dimension`` (Symmetric / Asymmetric; Asymmetric for a single curve),
  ``Thickness`` and ``Combine Rib with Target``.
* **Cap** (collapsible, perpendicular walls only) - ``Geometry``
  (From Section / From Selected) and ``Offset``; From Selected adds a face
  chain / datum plane selection row.
* **Draft** (collapsible, perpendicular walls only) - ``Draft`` (From Cap)
  and ``Angle`` (0..89 degrees).
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - the menu with Rib (Less)/(More), Dialog Options, Save
  Favorite, Save Favorite As..., Collapse Dialog, Reset, Help, plus Help / Close.
* **Viewport HUD** - the body rule (``Single Body``)

A valid rib needs the target body to intersect (or properly cap) the section
volume; with a section plane that does not meet the target NX reports
``The target cannot properly cap the open profile smart volume.`` in a modal
``Rib`` message box (exposed through :meth:`RibDialog.message`).

All actions are real pointer / keyboard input located through OCR; no NX SDK
is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    rib = op.open_rib()
    rib.target.select_at(800, 600)
    rib.section.select_at(900, 340)
    rib.walls.set_mode("Parallel to Section Plane")
    rib.walls.reverse_side()
    rib.dimension.set_mode("Asymmetric")
    rib.thickness.set(3)
    rib.combine.set_checked(False)
    rib.cap.expand()
    rib.cap.geometry.set_mode("From Section")
    rib.cap.offset.set(5)
    rib.draft.expand()
    rib.draft.angle.set(2)
    rib.footer.preview()
    rib.footer.ok()
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "RIB_TITLE",
    "RIB_WALLS",
    "RIB_DIMENSIONS",
    "RIB_CAP_GEOMETRY",
    "RIB_DRAFT_TYPES",
    "RIB_GEAR_ITEMS",
    "RIB_BODY_RULES",
    "RIB_STATUS",
    "RIB_CAP_MESSAGE",
    "RibSelection",
    "RibWalls",
    "RibCap",
    "RibDraft",
    "RibHud",
    "RibFooter",
    "RibDialogOptions",
    "RibDialog",
]

RIB_TITLE = "Rib"

RIB_WALLS = (
    "Perpendicular to Section Plane",
    "Parallel to Section Plane",
)

RIB_DIMENSIONS = ("Symmetric", "Asymmetric")

RIB_CAP_GEOMETRY = ("From Section", "From Selected")

RIB_DRAFT_TYPES = ("From Cap",)

RIB_BODY_RULES = ("Single Body",)

#: Title-bar hamburger menu entries (the first entry depends on the state).
RIB_GEAR_ITEMS = (
    "Rib (Less)",
    "Rib (More)",
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Status-bar prompt while the Section row is active.
RIB_STATUS = (
    "Select planar face to sketch, or select curves for section",
)

#: The modal message NX shows when the target cannot cap the section volume.
RIB_CAP_MESSAGE = "The target cannot properly cap the open profile smart volume."


class RibSelection(TrimSelection):
    """A ``Select Body (n)`` / ``Select Curve (n)`` row."""


class RibWalls(_TrimPart):
    """The **Walls** group: wall direction, Reverse Rib Side and thickness."""

    def __init__(self, dialog: "RibDialog") -> None:
        super().__init__(dialog)
        self._mode = RIB_WALLS[0]
        self.dimension = TrimChoice(dialog, "Dimension", RIB_DIMENSIONS)
        self.thickness = TrimValue(dialog, "Thickness")

    def _option_line(self, needle: str) -> "OcrLine":
        key = _label_key(needle)
        for line in self.lines():
            if key in _label_key(line.text):
                return line
        raise LookupError("Rib Wall option %r not found" % needle)

    def mode(self) -> str:
        """The last wall direction applied through this object."""
        return self._mode

    def set_mode(self, mode: str) -> str:
        wanted = str(mode).strip()
        canonical = next((name for name in RIB_WALLS
                          if _label_key(name) == _label_key(wanted)), None)
        if canonical is None:
            raise ValueError("unknown Rib wall direction: %r" % mode)
        line = self._option_line(canonical)
        self.window.focus()
        self.op.click(line.x + 12, line.y + line.height // 2)
        self.op.wait(0.8)
        self._mode = canonical
        return canonical

    set = set_mode

    def perpendicular(self) -> str:
        return self.set_mode("Perpendicular to Section Plane")

    def parallel(self) -> str:
        return self.set_mode("Parallel to Section Plane")

    def reverse_side(self) -> None:
        """Click **Reverse Rib Side** (only enabled for Parallel walls)."""
        line = self._option_line("Reverse Rib Side")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)


class RibCap(TrimFold):
    """The collapsible **Cap** group: Geometry and Offset."""

    _CHILD_LABELS = (
        "Geometry",
        "From Section",
        "From Selected",
        "Offset",
        "Select Face",
        "Select Datum Plane",
    )

    def __init__(self, dialog: "RibDialog") -> None:
        super().__init__(dialog, "Cap")
        self.geometry = TrimChoice(dialog, "Geometry", RIB_CAP_GEOMETRY)
        self.offset = TrimValue(dialog, "Offset")
        self.face = TrimSelection(dialog, "Select Face", prefix="SelectFace")

    def from_section(self) -> None:
        self.expand()
        self.geometry.set_mode("From Section")

    def from_selected(self) -> None:
        self.expand()
        self.geometry.set_mode("From Selected")


class RibDraft(TrimFold):
    """The collapsible **Draft** group: Draft (From Cap) and Angle."""

    _CHILD_LABELS = ("From Cap", "Angle")

    def __init__(self, dialog: "RibDialog") -> None:
        super().__init__(dialog, "Draft")
        self.draft_type = TrimChoice(dialog, "Draft", RIB_DRAFT_TYPES,
                                     occurrence=1)
        self.angle = TrimValue(dialog, "Angle")

    def from_cap(self) -> None:
        self.expand()
        self.draft_type.set_mode("From Cap")


class RibHud(_TrimPart):
    """Viewport HUD: body rule and the Feature Curves selection rule."""

    def _rule_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        known = {_label_key(name): name for name in RIB_BODY_RULES}
        hits = [item for item in source
                if _label_key(item.text) in known
                and 150 <= item.y <= 340
                and item.x > 500]
        if not hits:
            raise LookupError("Rib HUD body rule dropdown not found")
        return sorted(hits, key=lambda item: (item.y, item.x))[0]

    def body_rule(self) -> str | None:
        known = {_label_key(name): name for name in RIB_BODY_RULES}
        try:
            return known.get(_label_key(self._rule_line().text))
        except LookupError:
            return None

    def set_body_rule(self, rule: str) -> str:
        canonical = next((name for name in RIB_BODY_RULES
                          if _label_key(name) == _label_key(str(rule))), None)
        if canonical is None:
            raise ValueError("unknown Rib body rule: %r" % rule)
        line = self._rule_line()
        self.op.click(line.x + 70, line.y + line.height // 2)
        self.op.wait(0.8)
        index = RIB_BODY_RULES.index(canonical)
        self.op.chord("home")
        self.op.wait(0.2)
        for _ in range(index):
            self.op.chord("down")
            self.op.wait(0.12)
        self.op.chord("enter")
        self.op.wait(0.8)
        return canonical

    def feature_curves(self) -> str | None:
        """The current Feature Curves dropdown text, if the HUD is shown."""
        for item in self.op.ocr(full_screen=True):
            if "Feature Curves" in item.text and item.y < 320:
                return item.text.strip()
        return None

    def open_feature_curves(self) -> "OcrLine":
        for item in self.op.ocr(full_screen=True):
            if "Feature Curves" in item.text and item.y < 320:
                self.op.click(item.x + 80, item.y + item.height // 2)
                self.op.wait(0.8)
                return item
        raise LookupError("Rib Feature Curves HUD not found")


class RibFooter(TrimFooter):
    """Footer: Preview / Show Result / OK / Apply / Cancel."""

    def preview(self) -> None:
        self.toggle_preview()


class RibDialogOptions(TrimDialogOptions):
    """Title-bar hamburger menu, Help and Close."""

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
        known = {_label_key(name) for name in RIB_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 18 <= item.y <= window.rect.y + 340
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Rib Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)


class RibDialog:
    """The whole NX Rib dialog and its group objects."""

    TITLE = RIB_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.target = RibSelection(self, "Select Body")
        self.section = RibSelection(self, "Select Curve")
        self.walls = RibWalls(self)
        self.dimension = self.walls.dimension
        self.thickness = self.walls.thickness
        self.combine = TrimCheck(self, "Combine Rib with Target")
        self.cap = RibCap(self)
        self.draft = RibDraft(self)
        self.footer = RibFooter(self)
        self.dialog_options = RibDialogOptions(self)
        self.hud = RibHud(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "RibDialog":
        """Return the open Rib dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.chord("escape")
            op.wait(0.3)
            op.invoke_search_command("Rib")
            deadline = time.time() + max(timeout, 5.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Rib dialog did not appear")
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
        return " ".join(item.text for item in self.lines())

    def status(self) -> str:
        """The status-bar prompt at the bottom left."""
        lines = self.op.ocr(full_screen=True)
        hits = [item for item in lines
                if item.y >= 940 and item.x < 700 and item.text.strip()]
        hits.sort(key=lambda item: (item.y, item.x))
        return " ".join(item.text.strip() for item in hits)

    # ------------------------------------------------------------- selection
    def select_target(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.target.select_at(x, y, settle=settle)

    def section_select_curves(self) -> None:
        """Activate the right Section intent button (select existing curves)."""
        self.refresh()
        rect = self.window.rect
        self.window.focus()
        self.op.click(rect.x + rect.width - 35, rect.y + 149)
        self.op.wait(0.8)

    def section_sketch(self) -> None:
        """Activate the left Section intent button (Sketch Section)."""
        self.refresh()
        rect = self.window.rect
        self.window.focus()
        self.op.click(rect.x + rect.width - 63, rect.y + 149)
        self.op.wait(0.8)

    def select_section(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.section.select_at(x, y, settle=settle)

    # ---------------------------------------------------------------- message
    def _message_window(self) -> Window | None:
        """The small modal Rib message box (not the docked dialog)."""
        for win in windows():
            if win.process != "ugraf.exe" or win.title.strip() != self.TITLE:
                continue
            if win.rect.width <= 700 and win.rect.height <= 300:
                return win
        return None

    def message(self) -> str | None:
        """Text of the modal Rib message box, if one is open."""
        win = self._message_window()
        if win is None:
            return None
        return " ".join(item.text.strip() for item in self.op.ocr(window=win)
                        if item.text.strip())

    def dismiss_message(self) -> bool:
        """Click OK on the modal Rib message box, if one is open."""
        win = self._message_window()
        if win is None:
            return False
        ok = next((item for item in self.op.ocr(window=win)
                   if item.text.strip().strip("<>") == "OK"), None)
        if ok is None:
            return False
        self.op.click(*ok.center)
        self.op.wait(0.8)
        return True

    def close(self) -> None:
        """Cancel the dialog if it is open."""
        if not self.exists():
            return
        self.refresh()
        try:
            self.footer.cancel()
        except Exception:
            self.window.focus()
            self.op.chord("escape")
            self.op.wait(0.6)
