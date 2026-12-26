"""Objects for the NX 2606 **Delete Body** dialog.

Delete Body removes solid or sheet bodies from the work part.  On NX 2606 the
docked dialog is titled ``Delete Body`` and contains:

* **Body to Delete** group - ``Select Body to Delete (n)`` (required) and
  ``Select Body to Keep (n)``.  The Keep row stays disabled until at least one
  body is selected to delete; it lists *exceptions* from the bodies selected
  to delete (bodies that must not be removed).
* **Show Result** - previews the deletion by ghosting the bodies that would be
  removed.
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.
* **Title bar** - the hamburger menu with Delete Body (Less)/(More),
  Dialog Options, Save Favorite, Save Favorite As..., Collapse Dialog, Reset
  and Help; Help (F1) and Close buttons.
* **Viewport HUD** - the body rule dropdown with **Single Body**,
  **Feature Bodies** and **Bodies in Group**, plus ``...`` whose **Options**
  window holds **Chain Between** and **Tangent Angle (Degrees)**.

Observed behaviours worth remembering:

* A plain click on an already selected body does not deselect it; a
  **Shift+click** does.  ``Reset`` clears both rows.
* ``Apply`` deletes the selected bodies, clears both rows and keeps the dialog
  open.  ``Cancel`` after Apply leaves the applied deletion in place.  Ctrl+Z
  undoes it.  ``OK`` commits and closes the dialog.

Every action is real pointer / keyboard input located through OCR; no NX SDK
is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    db = op.open_delete_body()
    db.hud.set_body_rule("Single Body")
    db.body_to_delete.select_at(800, 430)
    db.body_to_delete.select_at(1000, 620)
    db.body_to_keep.select_at(1000, 620)     # keep the slab
    db.footer.show_result()
    db.footer.ok()
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimDialogOptions,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "DELETE_BODY_TITLE",
    "DELETE_BODY_BODY_RULES",
    "DELETE_BODY_GEAR_ITEMS",
    "DELETE_BODY_HUD_OPTIONS",
    "DELETE_BODY_STATUS",
    "DeleteBodyGroup",
    "DeleteBodyHud",
    "DeleteBodyHudOptions",
    "DeleteBodySelection",
    "DeleteBodyFooter",
    "DeleteBodyDialogOptions",
    "DeleteBodyDialog",
]

DELETE_BODY_TITLE = "Delete Body"

#: Body rules offered by the viewport selection HUD (observed on NX 2606).
DELETE_BODY_BODY_RULES = (
    "Single Body",
    "Feature Bodies",
    "Bodies in Group",
)

#: Title-bar hamburger menu entries (the first entry depends on the state).
DELETE_BODY_GEAR_ITEMS = (
    "Delete Body (Less)",
    "Delete Body (More)",
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: The HUD ``...`` Options window entries.
DELETE_BODY_HUD_OPTIONS = (
    "Chain Between",
    "Tangent Angle (Degrees)",
)

#: Status-bar prompts observed for the two selection rows.
DELETE_BODY_STATUS = (
    "Select bodies to delete",
    "Select exceptions from the bodies that are selected to be deleted",
)


class DeleteBodyGroup(TrimFold):
    """The collapsible **Body to Delete** group header."""

    _CHILD_LABELS = (
        "Select Body to Delete",
        "Select Body to Keep",
    )


class DeleteBodyHudOptions(_TrimPart):
    """The small ``Options`` window opened by the HUD ``...`` button."""

    TITLE = "Options"

    def __init__(self, dialog: "DeleteBodyDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        # The Options window replaces the command dialog while it is open, so
        # it must be read directly instead of refreshing the hidden dialog.
        self.window.focus()
        return self.op.ocr(window=self.window)

    def read(self) -> list["OcrLine"]:
        return self.lines()

    def texts(self) -> list[str]:
        return [item.text for item in self.lines()]

    def has_chain_between(self) -> bool:
        return any(_label_key(item.text) == "chainbetween" for item in self.lines())

    def tangent_angle(self) -> float | None:
        """The **Tangent Angle (Degrees)** value (0.5000 on this build)."""
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        for index, item in enumerate(lines):
            if "tangentangle" in _label_key(item.text):
                for other in lines[index + 1:]:
                    match = re.search(r"-?\d+(?:\.\d+)?", other.text)
                    if match:
                        return float(match.group(0))
        for item in lines:
            match = re.search(r"\d+\.\d+", item.text)
            if match and "angle" not in item.text.lower():
                return float(match.group(0))
        return None

    def close(self) -> None:
        line = self.find("Close")
        self.op.click(*line.center)
        self.op.wait(0.8)


class DeleteBodyHud:
    """Viewport selection HUD: body rule dropdown and ``...`` Options."""

    def __init__(self, dialog: "DeleteBodyDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.op.ocr(full_screen=True)

    def _rule_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self._lines() if lines is None else list(lines)
        known = {_label_key(name): name for name in DELETE_BODY_BODY_RULES}
        hits = [item for item in source
                if _label_key(item.text) in known
                and 150 <= item.y <= 320
                and item.x > 600]
        if not hits:
            raise LookupError("Delete Body HUD body rule dropdown not found")
        return sorted(hits, key=lambda item: (item.y, item.x))[0]

    def body_rule(self, *, lines: Sequence["OcrLine"] | None = None) -> str | None:
        known = {_label_key(name): name for name in DELETE_BODY_BODY_RULES}
        try:
            return known.get(_label_key(self._rule_line(lines=lines).text))
        except LookupError:
            return None

    def set_body_rule(self, rule: str) -> str:
        canonical = _canonical(str(rule), DELETE_BODY_BODY_RULES)
        if canonical is None:
            raise ValueError("unknown body rule: %r" % rule)
        line = self._rule_line()
        self.op.click(line.x + 70, line.y + line.height // 2)
        self.op.wait(0.8)
        index = DELETE_BODY_BODY_RULES.index(canonical)
        self.op.chord("home")
        self.op.wait(0.2)
        for _ in range(index):
            self.op.chord("down")
            self.op.wait(0.12)
        self.op.chord("enter")
        self.op.wait(0.8)
        return canonical

    def options(self) -> "DeleteBodyHudOptions":
        """Open the HUD ``...`` Options window."""
        line = self._rule_line()
        # The ``...`` button sits right of the rule combo (about 190 px to the
        # right of the OCR text origin on this 1832x1026 layout).
        self.op.click(line.x + 190, line.y + line.height // 2)
        self.op.wait(0.9)
        for win in windows():
            if win.process == "ugraf.exe" and win.title.strip() == "Options":
                return DeleteBodyHudOptions(self.dialog, win)
        raise LookupError("Delete Body HUD Options window did not open")


class DeleteBodySelection(TrimSelection):
    """A ``Select Body to Delete (n)`` / ``Select Body to Keep (n)`` row."""

    def deselect_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Remove a body from this row with a Shift+click (NX deselect)."""
        before = self.count()
        self.activate()
        self.op.modified_click(int(x), int(y), modifiers=("shift",))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value < before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        """NX 2606 has no clear icon on these rows; use Reset instead.

        Use :meth:`deselect_at` for one body or
        ``dialog.dialog_options.reset()`` for the whole dialog.
        """
        raise NotImplementedError(
            "Delete Body rows have no clear icon; use deselect_at(x, y) "
            "with Shift+click or dialog_options.reset()"
        )


class DeleteBodyFooter(TrimFooter):
    """Footer: Show Result / OK / Apply / Cancel."""


class DeleteBodyDialogOptions(TrimDialogOptions):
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
        known = {_label_key(name) for name in DELETE_BODY_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 240
                 and window.rect.y + 18 <= item.y <= window.rect.y + 340
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Delete Body Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)


class DeleteBodyDialog:
    """The whole NX Delete Body dialog and its group objects."""

    TITLE = DELETE_BODY_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.group = DeleteBodyGroup(self, "Body to Delete")
        self.body_to_delete = DeleteBodySelection(self, "Select Body to Delete")
        self.body_to_keep = DeleteBodySelection(self, "Select Body to Keep")
        self.footer = DeleteBodyFooter(self)
        self.dialog_options = DeleteBodyDialogOptions(self)
        self.hud = DeleteBodyHud(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "DeleteBodyDialog":
        """Return the open Delete Body dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Delete Body")
            deadline = time.time() + max(timeout, 5.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Delete Body dialog did not appear")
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

    def status(self) -> str:
        """The status-bar prompt at the bottom left (e.g. Select bodies to delete)."""
        lines = self.op.ocr(full_screen=True)
        hits = [item for item in lines
                if item.y >= 940 and item.x < 600 and item.text.strip()]
        hits.sort(key=lambda item: (item.y, item.x))
        return " ".join(item.text.strip() for item in hits)

    def select_to_delete(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.body_to_delete.select_at(x, y, settle=settle)

    def select_to_keep(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.body_to_keep.select_at(x, y, settle=settle)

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
