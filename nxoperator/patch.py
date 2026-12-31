"""Objects for the NX 2606 **Patch** dialog (Surface > Combine > More > Patch).

``Patch`` replaces a region of a target solid / sheet body with faces of a
tool sheet body.  The tool sheet edges must lie on (or be close to) the target
faces and must form a closed loop.  On the 1832 x 1026 English NX 2606 UI the
command is reached through:

* **Surface** tab > **Combine** group > **More** > **Patch** (the same More
  menu lists *Unsew*), or
* the Ctrl+Space command search: ``Patch`` (Commands / Suggested Commands).

The command opens a 322 px wide window docked at the top-right of the main
window::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    dlg = op.open_patch()                    # opens the command when needed
    dlg.target.select_at(1400, 500)          # Target: Select Body -> block
    dlg.tool.select_at(800, 350)             # Tool: Select Sheet Body -> sheet
    dlg.target.count(), dlg.tool.count()     # (1, 1)
    dlg.region.reverse_enabled()             # True once a tool is selected
    dlg.region.reverse()                     # flip the region to remove
    dlg.direction_face.expand()              # Tool Direction Face group
    dlg.direction_face.select_at(800, 350)   # Select Face (1)
    dlg.settings.expand()                    # Make Hole / Tolerance / Show Result
    dlg.settings.make_hole.checked()         # False
    dlg.settings.make_hole.set_checked(True)
    dlg.settings.tolerance.value()           # 0.010
    dlg.settings.tolerance.set(0.02)          # displayed as 0.020 mm
    dlg.settings.show_result()               # Show Result preview
    dlg.footer.apply()                       # creates Patch (n), dialog stays
    dlg.footer.ok()                          # creates Patch (n), dialog closes
    dlg.footer.cancel()                      # closes without creating
    dlg.dialog_options.reset()               # gear menu > Reset
    dlg.dialog_options.set_style("Less")     # gear > Dialog Options > Patch (Less)
    dlg.alert_text(); dlg.dismiss_alert()    # "Input Validation" / loop alert

Everything is real pointer / keyboard UI automation located with OCR and
pixel sampling; no NX SDK is imported.  Complete surface observed in NX 2606
on this machine:

* **Window** - title ``Patch``, 322 x 384 px with Settings collapsed (445 px
  expanded, 352 px in the "Less" style after Show Result).  Title bar has a
  gear (Dialog Options menu), Help (``?``, F1) and Close (``X``).
* **Target** - ``Select Body (n)`` picker row (solid or sheet), red required
  asterisk until selected, green tick after.  Prompt ``Select body to patch``.
* **Tool** - ``Select Sheet Body (n)`` picker row.  Prompt ``Select body to
  patch with`` once a target is picked.  No viewport rule HUD is shown for
  either body picker in NX 2606.
* **Target Region to Remove** - ``Reverse Direction`` toggles the removal
  direction (disabled until a tool sheet is selected) and an ``X`` clear
  button on the group.  Selecting target + tool shows the preview
  automatically: target face/removal region orange, body green and a
  ``Target`` flag with the conehead vector in the viewport.
* **Tool Direction Face** - collapsible group with ``Select Face (n)``.
  Selecting a face of a multi-face tool sheet takes its normal as the new
  removal direction.
* **Settings** - collapsible: ``Make Hole in Solid Target`` check box
  (default off), ``Tolerance`` text field (default ``0.010 mm``).  With an
  open planar sheet the Make Hole box is cleared again when Apply does not
  produce a feature (closed sheets are required).  Tolerance accepts decimals
  (``0.02`` is shown as ``0.020 mm``); non-numeric input raises the modal
  ``Input Validation`` window and the status bar shows
  ``Tolerance: Incorrect entry ('abc')``.
* **Show Result** - button (icon with magnifier) that displays the result
  preview.
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.  OK and Apply are disabled
  until both a target and a tool are selected.  ``Apply`` creates a
  ``Patch (n)`` feature and keeps the dialog open, clearing both selections;
  ``OK`` creates the feature and closes the dialog; ``Cancel`` closes without
  applying.  ``Ctrl+Z`` undoes the committed feature.
* **Errors** - a tool sheet whose edges are not on/near the target or do not
  form a closed loop raises the modal alert ``Tool sheet edges are not close
  to target body or do not form a closed loop.`` (title ``Patch``, 528 x 115).
* **Gear menu** - ``Patch (Less)`` / ``Patch (More)`` under ``Dialog
  Options`` (plus ``Hide Collapsed Groups``, ``Save Favorite``, ``Save
  Favorite As...``, ``Collapse Dialog``, ``Reset``, ``Help F1``).  Collapsing
  turns the window into its 24 px title bar; Escape closes the dialog.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "PATCH_TITLE",
    "PATCH_DEFAULT_TOLERANCE",
    "PATCH_SETTINGS_ITEMS",
    "PATCH_GEAR_ITEMS",
    "PATCH_DIALOG_OPTIONS",
    "PATCH_ALERT_TITLE",
    "PATCH_ERRORS",
    "PATCH_STATUS",
    "PatchDialog",
    "PatchSelection",
    "PatchTargetRegion",
    "PatchFaceFold",
    "PatchSettings",
    "PatchCheck",
    "PatchValue",
    "PatchFooter",
    "PatchMenu",
    "PatchDialogOptions",
]

#: Window title of the NX 2606 Patch dialog.
PATCH_TITLE = "Patch"
PATCH_DEFAULT_TOLERANCE = 0.01
PATCH_SETTINGS_ITEMS = ("Make Hole in Solid Target", "Tolerance")
PATCH_GEAR_ITEMS = (
    "Patch (Less)",
    "Patch (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)
PATCH_DIALOG_OPTIONS = ("Patch (Less)", "Patch (More)")
PATCH_ALERT_TITLE = "Input Validation"
PATCH_ERRORS = (
    "Tool sheet edges are not close to target body or do not form a closed loop.",
)
PATCH_STATUS = {
    "select_target": "Select body to patch",
    "select_tool": "Select body to patch with",
}

_KNOWN_TITLES = {"Designcenter Modeling", PATCH_TITLE, PATCH_ALERT_TITLE}


def _key(text: str) -> str:
    return re.sub(r"\s+", "", text or "").lower()


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text or "")
    return float(match.group(0)) if match else None


def _row_count(text: str) -> int:
    match = re.search(r"\((\d+)\)", text or "")
    if match:
        return int(match.group(1))
    match = re.search(r"[（(]?\s*(\d+)\s*[）)]?", text or "")
    return int(match.group(1)) if match else 0


def _dialog_window(op: "NXOperator", *, timeout: float = 2.0) -> Window:
    """Return the Patch dialog window (322 px wide, excludes the 528 px alert)."""
    deadline = time.time() + timeout
    while True:
        for w in windows():
            if (w.process == "ugraf.exe" and w.title.strip() == PATCH_TITLE
                    and w.rect.width < 400):
                return w
        if time.time() >= deadline:
            raise LookupError("no window matched: Patch dialog")
        time.sleep(0.2)


class PatchMenu:
    """A popup menu of the Patch gear (entries + choose/close)."""

    def __init__(self, dialog: "PatchDialog",
                 entries: list[tuple[str, "OcrLine"]]) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.entries = entries

    @property
    def items(self) -> list[str]:
        return [name for name, _line in self.entries]

    def line(self, name: str) -> "OcrLine":
        wanted = _key(name)
        line = next((item for item_name, item in self.entries
                     if _key(item_name) == wanted), None)
        if line is None:
            raise LookupError("Patch menu item %r not found in %r"
                              % (name, self.items))
        return line

    def choose(self, name: str, *, settle: float = 0.9) -> str:
        line = self.line(name)
        self.op.click(*line.center)
        self.op.wait(settle)
        self.dialog.refresh()
        return name

    def close(self, *, settle: float = 0.4) -> None:
        self.op.key("escape")
        self.op.wait(settle)


class PatchSelection:
    """A selection row (``Select Body (n)`` / ``Select Sheet Body (n)`` /
    ``Select Face (n)``)."""

    def __init__(self, dialog: "PatchDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def _matches(self, text: str) -> bool:
        seen = _compact(text)
        if self.label == "Select Body":
            return seen.startswith("selectbody")
        if self.label == "Select Sheet Body":
            return "selectsheetbody" in seen
        if self.label == "Select Face":
            return seen.startswith("selectfac")
        return _compact(self.label) in seen

    def line(self) -> "OcrLine":
        for attempt in range(4):
            for line in self.dialog.lines():
                if self._matches(line.text):
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch selection row %r not found" % self.label)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return _row_count(self.line().text)

    def activate(self, *, settle: float = 0.5) -> None:
        line = self.line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        self.dialog.refresh()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self.activate()
        self.op.click(x, y)
        self.op.wait(settle)
        self.dialog.refresh()
        return self.count()

    def deselect_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Shift-click an already selected object (activate its row first)."""
        self.activate()
        self.op.modified_click(x, y, modifiers=("shift",))
        self.op.wait(settle)
        self.dialog.refresh()
        return self.count()


class PatchTargetRegion:
    """``Target Region to Remove`` group: Reverse Direction + clear X."""

    def __init__(self, dialog: "PatchDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def reverse_line(self) -> "OcrLine":
        for attempt in range(4):
            for line in self.dialog.lines():
                if "reversedirection" in _compact(line.text):
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch Reverse Direction row not found")

    def enabled(self, label: str = "Reverse Direction") -> bool:
        line = (self.reverse_line() if label == "Reverse Direction"
                else self.clear_line())
        shot = self.op.screenshot()
        hits = 0
        for dy in range(0, max(int(line.height), 14)):
            for dx in range(0, max(int(line.width), 10), 2):
                try:
                    r, g, b = shot.pixel(int(line.x) + dx, int(line.y) + dy)
                except Exception:
                    continue
                if r < 140 and (g > 70 or b > 90):
                    hits += 1
        return hits >= 3

    def reverse_enabled(self) -> bool:
        return self.enabled("Reverse Direction")

    def reverse(self, *, settle: float = 0.9) -> None:
        line = self.reverse_line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        self.dialog.refresh()

    def clear_line(self) -> "OcrLine":
        rev = self.reverse_line()
        for line in self.dialog.lines():
            if (line.text.strip().upper() == "X"
                    and abs(line.center[1] - rev.center[1]) < 26):
                return line
        raise LookupError("Patch Target Region clear button not found")

    def clear(self, *, settle: float = 0.8) -> None:
        line = self.clear_line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        self.dialog.refresh()


class PatchFaceFold:
    """``Tool Direction Face`` fold containing its own ``Select Face (n)`` row."""

    def __init__(self, dialog: "PatchDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.row = PatchSelection(dialog, "Select Face")

    def header_line(self) -> "OcrLine":
        for attempt in range(4):
            for line in self.dialog.lines():
                if "tooldirectionface" in _compact(line.text):
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch Tool Direction Face group not found")

    def expanded(self) -> bool:
        return self.row.exists()

    def expand(self, *, settle: float = 0.8) -> None:
        if not self.expanded():
            line = self.header_line()
            self.dialog.window.focus()
            self.op.click(*line.center)
            self.op.wait(settle)
            self.dialog.refresh()
        if not self.expanded():
            line = self.header_line()
            self.op.click(*line.center)
            self.op.wait(settle)
            self.dialog.refresh()

    def collapse(self, *, settle: float = 0.8) -> None:
        if self.expanded():
            line = self.header_line()
            self.dialog.window.focus()
            self.op.click(*line.center)
            self.op.wait(settle)
            self.dialog.refresh()

    def count(self) -> int:
        self.expand()
        return self.row.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self.expand()
        return self.row.select_at(x, y, settle=settle)


class PatchCheck:
    """A Settings check box (``Make Hole in Solid Target``) read by pixel."""

    def __init__(self, dialog: "PatchDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def line(self) -> "OcrLine":
        wanted = _compact(self.label)
        for attempt in range(4):
            for line in self.dialog.lines():
                seen = _compact(line.text)
                if seen == wanted or seen.startswith(wanted) or wanted.startswith(seen) and len(seen) >= 8:
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch check box %r not found" % self.label)

    def checked(self) -> bool:
        line = self.line()
        shot = self.op.screenshot()
        rect = self.dialog.window.rect
        hits = 0
        for dy in range(0, max(line.height, 16), 2):
            for dx in range(-20, 3, 2):
                x, y = line.x + dx, line.y + dy
                if not (rect.x <= x < rect.x + rect.width
                        and rect.y <= y < rect.y + rect.height):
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


class PatchValue:
    """The ``Tolerance`` numeric Settings field."""

    def __init__(self, dialog: "PatchDialog", label: str = "Tolerance") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def label_line(self) -> "OcrLine":
        wanted = _key(self.label)
        for attempt in range(4):
            for line in self.dialog.lines():
                if _key(line.text) == wanted:
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch field %r not found" % self.label)

    def value_line(self) -> "OcrLine":
        for _attempt in range(4):
            label = self.label_line()
            for line in self.dialog.lines():
                if (_first_number(line.text) is not None
                        and abs(line.center[1] - label.center[1]) <= 14):
                    return line
            self.op.wait(0.3)
        label = self.label_line()
        for line in self.dialog.lines():
            if (line.x > label.x + 120
                    and abs(line.center[1] - label.center[1]) <= 20
                    and line.text.strip().lower() not in ("mm",)):
                return line
        raise LookupError("Patch Tolerance value not found")

    def text(self) -> str:
        return self.value_line().text.strip()

    def value(self) -> float | None:
        return _first_number(self.text())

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

    def focus(self) -> None:
        line = self.value_line()
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.2)


class PatchSettings:
    """``Settings`` fold: Make Hole check box, Tolerance, Show Result."""

    def __init__(self, dialog: "PatchDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.make_hole = PatchCheck(dialog, "Make Hole in Solid Target")
        self.tolerance = PatchValue(dialog, "Tolerance")

    def header_line(self) -> "OcrLine":
        for attempt in range(4):
            for line in self.dialog.lines():
                if _key(line.text) == "settings":
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch Settings group not found")

    def expanded(self) -> bool:
        try:
            self.make_hole.line()
            return True
        except LookupError:
            return False

    def expand(self, *, settle: float = 0.8) -> None:
        if not self.expanded():
            line = self.header_line()
            self.dialog.window.focus()
            self.op.click(*line.center)
            self.op.wait(settle)
            self.dialog.refresh()
        if not self.expanded():
            line = self.header_line()
            self.op.click(*line.center)
            self.op.wait(settle)
            self.dialog.refresh()

    def collapse(self, *, settle: float = 0.8) -> None:
        if self.expanded():
            line = self.header_line()
            self.dialog.window.focus()
            self.op.click(*line.center)
            self.op.wait(settle)
            self.dialog.refresh()

    def show_result_line(self) -> "OcrLine":
        for attempt in range(4):
            for line in self.dialog.lines():
                if "showresult" in _compact(line.text):
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch Show Result button not found")

    def show_result(self, *, settle: float = 1.8) -> None:
        line = self.show_result_line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        self.dialog.refresh()


class PatchFooter:
    """OK / Apply / Cancel footer."""

    def __init__(self, dialog: "PatchDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        for attempt in range(4):
            for line in self.dialog.lines():
                if _key(line.text) == wanted:
                    return line
            self.op.wait(0.3)
        raise LookupError("Patch button %r not found" % label)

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

    def ok(self, *, settle: float = 1.5) -> None:
        self.click("OK", settle=settle)

    def apply(self, *, settle: float = 1.8) -> None:
        self.click("Apply", settle=settle)

    def cancel(self, *, settle: float = 0.9) -> None:
        self.click("Cancel", settle=settle)


class PatchDialogOptions:
    """Title-bar gear menu, Dialog Options submenu and Help / Close."""

    def __init__(self, dialog: "PatchDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _gear_point(self) -> tuple[int, int]:
        self.dialog.refresh()
        rect = self.dialog.window.rect
        return (rect.x + 14, rect.y + 12)

    def open_menu(self, *, timeout: float = 4.0) -> PatchMenu:
        self.dialog.refresh()
        point = self._gear_point()
        self.op.click(*point)
        self.op.wait(0.8)
        known = {_key(name) for name in PATCH_GEAR_ITEMS}
        deadline = time.time() + timeout
        while time.time() < deadline:
            entries: list[tuple[str, "OcrLine"]] = []
            rect = self.dialog.window.rect
            for line in self.op.ocr(full_screen=True):
                compact = _compact(line.text)
                if not compact:
                    continue
                if not (rect.x - 10 <= line.x <= rect.x + 360
                        and rect.y + 15 <= line.y <= rect.y + 420):
                    continue
                name = None
                if compact in ("less", "more"):
                    name = "Patch (%s)" % ("Less" if compact == "less" else "More")
                elif "patchless" in compact:
                    name = "Patch (Less)"
                elif "patchmore" in compact:
                    name = "Patch (More)"
                elif "dialogoption" in compact:
                    name = "Dialog Options"
                elif "hidecollapsedgroup" in compact:
                    name = "Hide Collapsed Groups"
                elif "showcollapsedgroup" in compact:
                    name = "Show Collapsed Groups"
                elif "savefavoriteas" in compact:
                    name = "Save Favorite As..."
                elif compact == "savefavorite":
                    name = "Save Favorite"
                elif "collapsedialog" in compact:
                    name = "Collapse Dialog"
                elif compact == "reset":
                    name = "Reset"
                elif compact in ("help", "helpf1", "f1"):
                    name = "Help (F1)"
                if name is not None and all(name != n for n, _ in entries):
                    entries.append((name, line))
            if entries:
                return PatchMenu(self.dialog, entries)
            self.op.wait(0.3)
        self.op.key("escape")
        raise LookupError("Patch Dialog Options menu did not open")

    def items(self) -> list[str]:
        menu = self.open_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def style(self) -> str:
        self.dialog.refresh()
        return "More" if self.dialog.settings.expanded() else "Less"

    def set_style(self, style: str) -> str:
        match = str(style).strip().lower()
        if match not in ("less", "more"):
            raise ValueError("unknown Patch dialog style: %r" % style)
        wanted = "Patch (%s)" % ("Less" if match == "less" else "More")
        menu = self.open_menu()
        # Hover "Dialog Options" to unfold the style submenu when the top
        # level menu does not carry the style entries directly.
        if wanted not in menu.items:
            header = next((line for name, line in menu.entries
                           if name == "Dialog Options"), None)
            if header is not None:
                self.op.move(int(header.center[0]) + 8, int(header.center[1]))
                self.op.wait(1.0)
                menu = self._read_visible_menu()
        if wanted in menu.items:
            menu.choose(wanted)
        else:
            menu.close()
            raise LookupError("Patch style %r not found in gear menu %r"
                              % (wanted, menu.items))
        self.dialog.refresh()
        return match

    def _read_visible_menu(self) -> PatchMenu:
        entries: list[tuple[str, "OcrLine"]] = []
        for line in self.op.ocr(full_screen=True):
            compact = _compact(line.text)
            if "patchless" in compact:
                name = "Patch (Less)"
            elif "patchmore" in compact:
                name = "Patch (More)"
            elif "hidecollapsedgroup" in compact:
                name = "Hide Collapsed Groups"
            elif "savefavoriteas" in compact:
                name = "Save Favorite As..."
            elif compact == "savefavorite":
                name = "Save Favorite"
            elif "collapsedialog" in compact:
                name = "Collapse Dialog"
            elif compact == "reset":
                name = "Reset"
            elif compact in ("help", "helpf1"):
                name = "Help (F1)"
            else:
                continue
            if all(name != n for n, _ in entries):
                entries.append((name, line))
        if not entries:
            raise LookupError("Patch Dialog Options submenu did not open")
        return PatchMenu(self.dialog, entries)

    def save_favorite_as(self, *, settle: float = 1.0) -> None:
        menu = self.open_menu()
        menu.choose("Save Favorite As...")
        self.op.wait(settle)

    def _choose(self, name: str, *, settle: float = 1.0) -> None:
        menu = self.open_menu()
        menu.choose(name)
        self.op.wait(settle)
        self.dialog.refresh()

    def reset(self, *, settle: float = 1.2) -> None:
        self._choose("Reset", settle=settle)

    def collapse(self, *, settle: float = 1.0) -> None:
        self._choose("Collapse Dialog", settle=settle)

    def expand(self, *, settle: float = 1.0) -> None:
        """Restore a collapsed Patch dialog (24 px title bar)."""
        self.dialog.refresh()
        rect = self.dialog.window.rect
        if rect.height < 60:
            self.op.double_click(rect.x + 70, rect.y + 12)
            self.op.wait(settle)
            self.dialog.refresh()
            rect = self.dialog.window.rect
        if rect.height < 60:
            self.op.click(rect.x + 30, rect.y + 12)
            self.op.wait(settle)
            self.dialog.refresh()

    def help(self, *, settle: float = 1.0) -> None:
        self._choose("Help (F1)", settle=settle)

    def close_window(self, *, settle: float = 0.9) -> None:
        rect = self.dialog.window.rect
        self.op.click(int(rect.x + rect.width - 10), int(rect.y + 12))
        self.op.wait(settle)


class PatchDialog:
    """The NX 2606 Patch window and all of its controls."""

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window or _dialog_window(op, timeout=2.0)
        self.target = PatchSelection(self, "Select Body")
        self.tool = PatchSelection(self, "Select Sheet Body")
        self.region = PatchTargetRegion(self)
        self.direction_face = PatchFaceFold(self)
        self.settings = PatchSettings(self)
        self.footer = PatchFooter(self)
        self.dialog_options = PatchDialogOptions(self)

    # ----------------------------------------------------------------- open
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "PatchDialog":
        """Return the open dialog, else open it through the command search."""
        try:
            window = _dialog_window(op, timeout=1.2)
            window.focus()
            op.wait(0.3)
            dialog = cls(op, window)
            if dialog.collapsed():
                dialog.dialog_options.expand()
            return dialog
        except LookupError:
            pass
        main = next((w for w in windows() if "Designcenter Modeling" in w.title), None)
        if main is not None:
            main.focus()
            op.wait(0.3)
        hit = None
        for _attempt in range(3):
            results = op.search("Patch", settle=1.5, timeout=8.0)
            hit = next((r for r in results if _key(r.name) == "patch"), None)
            if hit is not None:
                break
            op.key("escape")
            op.wait(0.5)
            if main is not None:
                main.focus()
                op.wait(0.3)
        if hit is None:
            op.key("escape")
            raise LookupError("NX command search did not find Patch")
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
            raise LookupError("Patch dialog did not open")
        window.focus()
        op.wait(0.6)
        dialog = cls(op, window)
        if dialog.collapsed():
            dialog.dialog_options.expand()
        return dialog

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

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def collapsed(self) -> bool:
        try:
            return self.window.rect.height < 60
        except Exception:  # pragma: no cover
            return False

    def uncollapse(self) -> None:
        self.dialog_options.expand()

    # ------------------------------------------------------------- shortcuts
    def target_count(self) -> int:
        return self.target.count()

    def tool_count(self) -> int:
        return self.tool.count()

    def select_target_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.target.select_at(x, y, settle=settle)

    def select_tool_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.tool.select_at(x, y, settle=settle)

    def reverse(self, *, settle: float = 0.9) -> None:
        self.region.reverse(settle=settle)

    def tolerance(self) -> float | None:
        return self.settings.tolerance.value()

    def set_tolerance(self, value: float | int | str) -> None:
        self.settings.tolerance.set(value)

    def make_hole(self) -> bool:
        return self.settings.make_hole.checked()

    def set_make_hole(self, value: bool) -> bool:
        return self.settings.make_hole.set_checked(value)

    def show_result(self) -> None:
        self.settings.show_result()

    def ok(self, *, settle: float = 1.5) -> None:
        self.footer.ok(settle=settle)

    def apply(self, *, settle: float = 1.8) -> None:
        self.footer.apply(settle=settle)

    def cancel(self, *, settle: float = 0.9) -> None:
        self.footer.cancel(settle=settle)

    # --------------------------------------------------------------- modals
    def _alert_windows(self) -> list[Window]:
        found = []
        for w in windows():
            if w.process != "ugraf.exe" or not w.title.strip():
                continue
            title = w.title.strip()
            if title == PATCH_TITLE:
                if w.rect.width >= 400:      # 528 x 115 validation alert
                    found.append(w)
            elif title == PATCH_ALERT_TITLE:
                found.append(w)              # Input Validation modal
            elif title not in _KNOWN_TITLES and "Designcenter" not in title:
                found.append(w)
        return found

    def alert_windows(self) -> list[Window]:
        return self._alert_windows()

    def alert_text(self) -> str | None:
        found = self._alert_windows()
        if not found:
            return None
        texts = []
        for w in found:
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

    def status_text(self) -> str:
        """Status-bar prompt text of the main window (bottom of the screen)."""
        try:
            rows = self.op.ocr(full_screen=True)
        except Exception:  # pragma: no cover
            return ""
        return " ".join(l.text.strip() for l in rows
                        if l.center[1] > 950 and l.center[0] < 1200)
