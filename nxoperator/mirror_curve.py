"""Objects for the NX 2606 sketch **Mirror Curve** command.

Mirror Curve lives on the Sketch **Home > Curve** group (button ``Mirror``).
The command opens a 322 px wide docked dialog at the right edge of the screen
with three groups and a footer:

* **Curve to Mirror** - ``Select Curve``; selecting a curve picks the connected
  chain by default.  A selection-rule HUD floats in the viewport
  (``Connected Curves`` by default; its list is ``Single Curve`` /
  ``Connected Curves`` / ``Tangent Curves`` / ``Curves in Group``).
  The HUD ``...`` button opens the shared **Options** panel with
  ``Chain Between`` and ``Tangent Angle (Degrees)``.
* **Centerline** - ``Select Centerline``; a line, solid edge, reference line or
  datum axis is accepted.  The row must be armed (click it) before the pick.
* **Settings** - ``Create Persistent Relation``, ``Show Ends`` and the
  **Reference Geometry** subgroup: ``Convert Input Curves to Reference``,
  ``Convert Centerline to Reference`` and ``Create Reference Geometry``.
* **Footer** - ``OK``, ``Apply`` and ``Cancel``.  OK/Apply are disabled until
  both a curve and a centerline are selected.
* **Title bar** - gear menu (``Mirror Curve (Less)`` / ``Mirror Curve (More)``,
  Save Favorite / Save Favorite As..., Collapse Dialog, Reset, Help), Reset,
  Help and Close.

All calls are real UI input (OCR, pointer, keyboard); no NX SDK or journal is
used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    mirror = op.open_mirror_curve()
    mirror.curve.click(660, 430)        # pick the curve (or its connected chain)
    mirror.centerline.click(900, 500)   # arm Centerline and pick the line/axis
    mirror.settings.expand()
    mirror.settings.convert_centerline_to_reference.set(True)
    mirror.footer.ok()
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MIRROR_CURVE_TITLE",
    "MIRROR_CURVE_GROUPS",
    "MIRROR_CURVE_SETTINGS",
    "MIRROR_CURVE_REFERENCE_GEOMETRY",
    "MIRROR_CURVE_HUD_RULES",
    "MIRROR_CURVE_OPTIONS",
    "MIRROR_CURVE_FOOTER",
    "MIRROR_CURVE_GEAR_ITEMS",
    "MIRROR_CURVE_SHORTCUT_ITEMS",
    "MIRROR_CURVE_SEARCH",
    "MirrorCurveMenu",
    "MirrorCurveCheck",
    "MirrorCurveSettings",
    "MirrorCurveSelection",
    "MirrorCurveFooter",
    "MirrorCurveHud",
    "MirrorCurveOptionsDialog",
    "MirrorCurveDialogOptions",
    "MirrorCurveShortcutMenu",
    "MirrorCurveDialog",
    "open_mirror_curve",
]

#: Dialog title (322 px wide, docked at the right edge on a 1832x1026 screen).
MIRROR_CURVE_TITLE = "Mirror Curve"

#: Group headers, top to bottom.
MIRROR_CURVE_GROUPS = ("Curve to Mirror", "Centerline", "Settings")

#: Settings rows (``Reference Geometry`` is a collapsible subgroup header).
MIRROR_CURVE_SETTINGS = (
    "Create Persistent Relation",
    "Show Ends",
    "Reference Geometry",
)

#: Rows inside the **Reference Geometry** subgroup of Settings.
MIRROR_CURVE_REFERENCE_GEOMETRY = (
    "Convert Input Curves to Reference",
    "Convert Centerline to Reference",
    "Create Reference Geometry",
)

#: The viewport selection-rule HUD values, in NX 2606 order.
MIRROR_CURVE_HUD_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Curves in Group",
)

#: The **Options** panel opened from the HUD ``...`` button.
MIRROR_CURVE_OPTIONS = ("Chain Between", "Tangent Angle (Degrees)")

#: Footer buttons.
MIRROR_CURVE_FOOTER = ("OK", "Apply", "Cancel")

#: Title-bar gear entries (``Mirror Curve (Less)`` / ``(More)`` are added).
MIRROR_CURVE_GEAR_ITEMS = (
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: The graphics-window right-click menu while the command is active.
MIRROR_CURVE_SHORTCUT_ITEMS = (
    "Cancel",
    "Finish Sketch",
    "Orient to Sketch",
    "Display Shaded Regions",
    "Refresh",
    "Fit",
    "Zoom",
    "Pan",
    "Rotate",
    "Update Display",
    "Restore",
    "Lock Rotations",
    "Display Style",
    "Background",
    "Object View",
    "Snap View",
    "Set Rotation Reference",
    "Repeat Command",
    "Undo",
)

#: Commands that open the dialog when the ribbon button is not reachable.
MIRROR_CURVE_SEARCH = "Mirror Curve"

#: Status-bar prompts shown while the command waits for input.
MIRROR_CURVE_PROMPT_CURVE = "Select curves to mirror"
MIRROR_CURVE_PROMPT_CENTERLINE = "Select centerline"


def _now() -> float:
    return time.time()


def _label_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _header_title(text: str) -> str:
    """Strip leading glyphs (e.g. ``-``) from group/row labels."""
    return re.sub(r"^[^0-9A-Za-z]+", "", text.strip()).strip()


def _row_label(text: str) -> str:
    """Row label without a trailing ``(n)`` count or check glyphs."""
    text = _header_title(text)
    text = re.sub(r"\s*\(\s*\d+\s*\)\s*$", "", text)
    return text.strip()


def _count(text: str) -> int | None:
    match = re.search(r"\(\s*(\d+)\s*\)", text)
    return int(match.group(1)) if match else None


def _first_number(text: str) -> float | None:
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(match.group(0)) if match else None


def _canonical(text: str, values: Sequence[str]) -> str | None:
    key = _label_key(text)
    if not key:
        return None
    for value in values:
        if _label_key(value) == key:
            return value
    for value in values:
        other = _label_key(value)
        if len(key) >= 4 and (other.startswith(key) or key.startswith(other)):
            return value
    return None


class MirrorCurveMenu:
    """A popup list opened from the dialog or the viewport HUD."""

    def __init__(self, dialog: "MirrorCurveDialog", lines: Sequence["OcrLine"],
                 close_point: tuple[int, int] | None = None) -> None:
        self.dialog = dialog
        self._lines = list(lines)
        self._close_point = close_point
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def choose(self, text: str, *, exact: bool = True,
               index: int = 0) -> "OcrLine":
        wanted = _label_key(text)
        matches = sorted(
            [line for line in self._lines
             if (_label_key(line.text) == wanted if exact
                 else wanted in _label_key(line.text))],
            key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError(
                "Mirror Curve menu item %r not found; visible: %s"
                % (text, ", ".join(self.items)[:300]))
        self.dialog.op.click(*matches[index].center)
        self.dialog.op.wait(0.8)
        self._open = False
        return matches[index]

    def close(self) -> None:
        if not self._open:
            return
        # Escape closes the popup only; the docked dialog stays open.
        self.dialog.op.chord("escape")
        self.dialog.op.wait(0.5)
        self._open = False

    def __enter__(self) -> "MirrorCurveMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _MirrorCurvePart:
    """Base class for Mirror Curve dialog objects."""

    def __init__(self, dialog: "MirrorCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        lines = self.dialog.read_lines()
        self.window = self.dialog.window
        return lines

    def _park(self) -> None:
        self.op.move(900, 950)
        self.op.wait(0.2)

    def _find_in(self, source: Sequence["OcrLine"], needle: str, *,
                 exact: bool = True, contains: bool = False,
                 index: int = 0) -> "OcrLine":
        wanted = _label_key(needle)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Mirror Curve label %r not found" % needle)
        return matches[index]

    def find(self, needle: str, *, exact: bool = True, contains: bool = False,
             index: int = 0) -> "OcrLine":
        return self._find_in(self.lines(), needle, exact=exact,
                             contains=contains, index=index)

    def _row_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)


class MirrorCurveCheck(_MirrorCurvePart):
    """A labelled check box in the Settings group."""

    def __init__(self, dialog: "MirrorCurveDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self) -> "OcrLine":
        return self.find(self.label, contains=True)

    def checked(self) -> bool | None:
        lines = self.lines()
        line = self._find_in(lines, self.label, contains=True)
        self._park()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:  # noqa: BLE001
            return None
        x0 = max(self.window.rect.x + 4, line.x - 22)
        x1 = min(self.window.rect.x + self.window.rect.width - 1, line.x - 4)
        y0 = max(self.window.rect.y, line.y + 2)
        y1 = min(self.window.rect.y + self.window.rect.height - 1,
                 line.y + line.height - 2)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:  # noqa: BLE001
                    continue
                if g - r >= 8 and b - r >= 4:
                    hits += 1
        return hits >= 4

    def _click(self, *, settle: float = 0.45) -> None:
        line = self.find(self.label, contains=True)
        self.window.focus()
        self.op.click(line.x - 12, self._row_y(line))
        self.op.wait(settle)
        self.dialog.refresh()

    def set(self, checked: bool, *, settle: float = 0.45) -> None:
        current = self.checked()
        if current is None:
            raise RuntimeError("cannot read the %s state" % self.label)
        if current == bool(checked):
            return
        self._click(settle=settle)

    def toggle(self, *, settle: float = 0.45) -> None:
        current = self.checked()
        if current is None:
            raise RuntimeError("cannot read the %s state" % self.label)
        self.set(not current, settle=settle)

    # Readable aliases for the two states.
    def on(self) -> bool | None:
        return self.checked()

    def enable(self) -> None:
        self.set(True)

    def disable(self) -> None:
        self.set(False)


class MirrorCurveSettings(_MirrorCurvePart):
    """The **Settings** group and its **Reference Geometry** subgroup."""

    HEADER = "Settings"
    REFERENCE_HEADER = "Reference Geometry"

    def __init__(self, dialog: "MirrorCurveDialog") -> None:
        super().__init__(dialog)
        self.create_persistent_relation = MirrorCurveCheck(
            dialog, "Create Persistent Relation")
        self.show_ends = MirrorCurveCheck(dialog, "Show Ends")
        self.convert_input_curves_to_reference = MirrorCurveCheck(
            dialog, "Convert Input Curves to Reference")
        self.convert_centerline_to_reference = MirrorCurveCheck(
            dialog, "Convert Centerline to Reference")
        self.create_reference_geometry = MirrorCurveCheck(
            dialog, "Create Reference Geometry")

    @property
    def reference_geometry(self) -> tuple[MirrorCurveCheck, ...]:
        """The three **Reference Geometry** rows."""
        return (self.convert_input_curves_to_reference,
                self.convert_centerline_to_reference,
                self.create_reference_geometry)

    def _has_rows(self, rows: Sequence[str]) -> bool:
        known = {_label_key(row) for row in rows}
        for _attempt in range(5):
            lines = self.lines()
            if any(_label_key(_header_title(line.text)) in known
                   for line in lines):
                return True
            self.op.wait(0.35)
        return False

    def expanded(self) -> bool:
        return self._has_rows(MIRROR_CURVE_SETTINGS)

    def expand(self) -> None:
        if self.expanded():
            return
        for _attempt in range(3):
            line = self.find(self.HEADER)
            self.window.focus()
            self.op.click(line.x + 10, self._row_y(line))
            self.op.wait(0.7)
            if self.expanded():
                return
        raise RuntimeError("Mirror Curve Settings did not expand")

    def collapse(self) -> None:
        if not self.expanded():
            return
        line = self.find(self.HEADER)
        self.window.focus()
        self.op.click(line.x + 10, self._row_y(line))
        self.op.wait(0.6)
        self.dialog.refresh()

    def reference_expanded(self) -> bool:
        return self._has_rows(MIRROR_CURVE_REFERENCE_GEOMETRY)

    def expand_reference_geometry(self) -> None:
        self.expand()
        if self.reference_expanded():
            return
        for _attempt in range(3):
            line = self.find(self.REFERENCE_HEADER)
            self.window.focus()
            self.op.click(line.x + 10, self._row_y(line))
            self.op.wait(0.7)
            if self.reference_expanded():
                return
        raise RuntimeError("Mirror Curve Reference Geometry did not expand")

    def collapse_reference_geometry(self) -> None:
        if not self.reference_expanded():
            return
        line = self.find(self.REFERENCE_HEADER)
        self.window.focus()
        self.op.click(line.x + 10, self._row_y(line))
        self.op.wait(0.6)
        self.dialog.refresh()

    # Convenience proxies for the common reads/writes.
    def persistent_relation(self) -> bool | None:
        self.expand()
        return self.create_persistent_relation.checked()

    def set_persistent_relation(self, checked: bool) -> None:
        self.expand()
        self.create_persistent_relation.set(checked)

    def ends_shown(self) -> bool | None:
        self.expand()
        return self.show_ends.checked()

    def set_show_ends(self, checked: bool) -> None:
        self.expand()
        self.show_ends.set(checked)

    def set_convert_input_curves_to_reference(self, checked: bool) -> None:
        self.expand_reference_geometry()
        self.convert_input_curves_to_reference.set(checked)

    def set_convert_centerline_to_reference(self, checked: bool) -> None:
        self.expand_reference_geometry()
        self.convert_centerline_to_reference.set(checked)

    def set_create_reference_geometry(self, checked: bool) -> None:
        self.expand_reference_geometry()
        self.create_reference_geometry.set(checked)


class MirrorCurveSelection(_MirrorCurvePart):
    """A ``Select Curve`` / ``Select Centerline`` row."""

    def __init__(self, dialog: "MirrorCurveDialog", label: str,
                 prompt: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.prompt = prompt

    def row(self) -> "OcrLine":
        return self.find(self.label, contains=True)

    def count(self) -> int | None:
        return _count(self.row().text)

    def arm(self, *, settle: float = 0.6) -> None:
        """Click the row so the next viewport pick fills it."""
        line = self.row()
        self.window.focus()
        self.op.click(line.x + 20, self._row_y(line))
        self.op.wait(settle)

    def click(self, x: int, y: int, *, arm: bool = True,
              settle: float = 0.8) -> None:
        """Pick a viewport object in this row (arms the row first)."""
        if arm:
            self.arm()
        self.op.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def prompt_text(self) -> str:
        return self.op.ocr(full_screen=True, region=(0, 930, 700, 50))

    def active(self) -> bool:
        """True when the status bar shows this row's prompt."""
        text = " ".join(item.text for item in self.prompt_text())
        return _label_key(self.prompt) in _label_key(text)


class MirrorCurveFooter(_MirrorCurvePart):
    """The footer buttons **OK**, **Apply** and **Cancel**."""

    def _button(self, label: str) -> "OcrLine":
        return self.find(label, exact=True)

    def ok(self, *, settle: float = 1.8) -> None:
        self.window.focus()
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def apply(self, *, settle: float = 1.8) -> None:
        self.window.focus()
        self.op.click(*self._button("Apply").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)


class MirrorCurveOptionsDialog:
    """The **Options** panel opened from the HUD ``...`` button."""

    TITLE = "Options"

    def __init__(self, dialog: "MirrorCurveDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _find(self, label: str) -> "OcrLine":
        wanted = _label_key(label)
        hits = [line for line in self.lines()
                if wanted in _label_key(line.text)]
        if not hits:
            raise LookupError("Options row %r not found" % label)
        return sorted(hits, key=lambda item: (item.y, item.x))[0]

    def chain_between(self) -> bool | None:
        line = self._find("Chain Between")
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:  # noqa: BLE001
            return None
        hits = 0
        for y in range(line.y + 2, line.y + line.height - 2):
            for x in range(line.x - 22, line.x - 4):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:  # noqa: BLE001
                    continue
                if g - r >= 8 and b - r >= 4:
                    hits += 1
        return hits >= 4

    def set_chain_between(self, checked: bool, *, settle: float = 0.4) -> None:
        current = self.chain_between()
        if current is None:
            raise RuntimeError("cannot read Chain Between")
        if current == bool(checked):
            return
        line = self._find("Chain Between")
        self.window.focus()
        self.op.click(line.x - 12, line.y + max(4, line.height // 2))
        self.op.wait(settle)

    def tangent_angle(self) -> float | None:
        line = self._find("Tangent Angle")
        row = [item for item in self.lines()
               if abs(item.y - line.y) <= 10 and item.x > line.x + 80
               and _first_number(item.text) is not None]
        return _first_number(row[0].text) if row else None

    def set_tangent_angle(self, value: float | int, *,
                          settle: float = 0.4) -> None:
        line = self._find("Tangent Angle")
        row = [item for item in self.lines()
               if abs(item.y - line.y) <= 10 and item.x > line.x + 80
               and _first_number(item.text) is not None]
        if not row:
            raise LookupError("Tangent Angle field not found")
        x = row[0].x + 20
        y = line.y + max(4, line.height // 2)
        self.window.focus()
        self.op.double_click(x, y)
        self.op.wait(0.15)
        self.op.chord("ctrl+a")
        self.op.wait(0.06)
        self.op.type_text(str(value))
        self.op.chord("enter")
        self.op.wait(settle)

    def close(self, *, settle: float = 0.5) -> None:
        hits = [line for line in self.lines()
                if _label_key(line.text) == "close"]
        if hits:
            self.op.click(*hits[0].center)
        else:
            self.window.focus()
            rect = self.window.rect
            self.op.click(rect.x + rect.width - 70, rect.y + 90)
        self.op.wait(settle)


class MirrorCurveHud:
    """The viewport selection-rule HUD (``Connected Curves`` + ``...``)."""

    def __init__(self, dialog: "MirrorCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self) -> "OcrLine":
        main = self.op.focus()
        top = main.rect.y + 170
        region = (main.rect.x + 600, top, main.rect.width - 900, 90)
        for _attempt in range(4):
            lines = self.op.ocr(region=region)
            hit = next((line for line in lines
                        if _label_key(line.text) in
                        {_label_key(value) for value in MIRROR_CURVE_HUD_RULES}), None)
            if hit is not None:
                return hit
            self.op.wait(0.4)
        raise LookupError("Mirror Curve selection-rule HUD not found")

    def rule(self) -> str:
        line = self._rule_line()
        canonical = _canonical(line.text, MIRROR_CURVE_HUD_RULES)
        return canonical if canonical is not None else line.text.strip()

    def rules(self) -> list[str]:
        return list(MIRROR_CURVE_HUD_RULES)

    def open_menu(self) -> MirrorCurveMenu:
        line = self._rule_line()
        self.op.click(line.x + line.width - 10, line.y + max(4, line.height // 2))
        self.op.wait(0.7)
        full = self.op.ocr(full_screen=True)
        rows = [item for item in full
                if item.x >= line.x - 40
                and item.x <= line.x + line.width + 60
                and line.y <= item.y <= line.y + 130
                and _label_key(item.text) in
                {_label_key(value) for value in MIRROR_CURVE_HUD_RULES}
                and item.text.strip() != line.text.strip()]
        if not rows:
            raise LookupError("Mirror Curve selection-rule menu did not open")
        return MirrorCurveMenu(self.dialog, rows)

    def set_rule(self, value: str, *, settle: float = 0.6) -> None:
        canonical = _canonical(value, MIRROR_CURVE_HUD_RULES)
        if canonical is None:
            raise ValueError("unknown selection rule: %r" % value)
        menu = self.open_menu()
        menu.choose(canonical)
        self.op.wait(settle)

    def options(self) -> MirrorCurveOptionsDialog:
        """Click the HUD ``...`` button and return the Options panel."""
        line = self._rule_line()
        full = self.op.ocr(full_screen=True,
                           region=(line.x + line.width - 10, line.y - 8,
                                   120, line.height + 16))
        ell = next((item for item in full
                    if item.text.strip() in ("…", "...")), None)
        if ell is not None:
            point = ell.center
        else:
            # The HUD's "..." button sits 74 px right of the rule value.
            point = (line.x + line.width + 74, line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(1.0)
        window = next((w for w in windows()
                       if w.process == "ugraf.exe"
                       and w.title.strip() == MirrorCurveOptionsDialog.TITLE), None)
        if window is None:
            raise LookupError("Mirror Curve Options panel did not open")
        return MirrorCurveOptionsDialog(self.dialog, window)


class MirrorCurveDialogOptions:
    """The title-bar gear menu, Reset, Help and Close icons."""

    def __init__(self, dialog: "MirrorCurveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _style_names(self) -> list[str]:
        title = self.dialog.window.title.strip()
        return [title + " (Less)", title + " (More)"]

    def open_menu(self) -> MirrorCurveMenu:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + 12, window.rect.y + 12)
        self.op.wait(0.8)
        self.op.move(700, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(item) for item in MIRROR_CURVE_GEAR_ITEMS}
        known.update({_label_key(item) for item in self._style_names()})
        known.update({"dialogoptions", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 280
                 and window.rect.y + 15 <= item.y <= window.rect.y + 420
                 and item.text.strip()
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Mirror Curve dialog options menu did not open")
        return MirrorCurveMenu(self.dialog, popup)

    def items(self) -> list[str]:
        menu = self.open_menu()
        try:
            return menu.items
        finally:
            menu.close()

    def choose(self, item: str, *, exact: bool = True) -> None:
        menu = self.open_menu()
        menu.choose(item, exact=exact)

    def set_style(self, style: str) -> None:
        title = self.dialog.window.title.strip()
        menu = self.open_menu()
        try:
            menu.choose("%s (%s)" % (title, style), exact=True)
        except LookupError:
            menu.close()
            raise
        self.op.wait(0.5)
        self.dialog.refresh()

    def reset(self, *, settle: float = 0.6) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(settle)
        self.dialog.refresh()

    def help(self, *, settle: float = 1.0) -> None:
        self.open_menu().choose("Help")
        self.op.wait(settle)

    def collapse(self, *, settle: float = 0.5) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(settle)
        self.dialog.refresh()

    def collapsed(self) -> bool:
        self.dialog.refresh()
        return self.dialog.window.rect.height < 100

    def expand(self, *, settle: float = 0.6) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(settle)
        self.dialog.refresh()

    def reset_titlebar(self, *, settle: float = 0.6) -> None:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 58,
                      window.rect.y + 12)
        self.op.wait(settle)
        self.dialog.refresh()

    def help_titlebar(self, *, settle: float = 1.0) -> None:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 38,
                      window.rect.y + 12)
        self.op.wait(settle)

    def close_titlebar(self, *, settle: float = 0.6) -> None:
        self.dialog.refresh()
        window = self.dialog.window
        window.focus()
        self.op.click(window.rect.x + window.rect.width - 19,
                      window.rect.y + 12)
        self.op.wait(settle)

    def close(self) -> None:
        self.close_titlebar()


class MirrorCurveShortcutMenu:
    """The graphics-window right-click menu while the command is active."""

    def __init__(self, dialog: "MirrorCurveDialog",
                 lines: Sequence["OcrLine"]) -> None:
        self.dialog = dialog
        self._lines = list(lines)
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def choose(self, text: str, *, exact: bool = True,
               index: int = 0) -> "OcrLine":
        wanted = _label_key(text)
        matches = sorted(
            [line for line in self._lines
             if (_label_key(line.text) == wanted if exact
                 else wanted in _label_key(line.text))],
            key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError(
                "Mirror Curve shortcut item %r not found; visible: %s"
                % (text, ", ".join(self.items)[:300]))
        self.dialog.op.click(*matches[index].center)
        self.dialog.op.wait(0.8)
        self._open = False
        return matches[index]

    def close(self) -> None:
        if self._open:
            self.dialog.op.chord("escape")
            self.dialog.op.wait(0.4)
            self._open = False

    def __enter__(self) -> "MirrorCurveShortcutMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class MirrorCurveDialog:
    """The whole NX 2606 sketch **Mirror Curve** dialog."""

    TITLE = MIRROR_CURVE_TITLE
    GROUPS = MIRROR_CURVE_GROUPS

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.curve = MirrorCurveSelection(self, "Select Curve",
                                           MIRROR_CURVE_PROMPT_CURVE)
        self.centerline = MirrorCurveSelection(self, "Select Centerline",
                                               MIRROR_CURVE_PROMPT_CENTERLINE)
        self.settings = MirrorCurveSettings(self)
        self.hud = MirrorCurveHud(self)
        self.footer = MirrorCurveFooter(self)
        self.dialog_options = MirrorCurveDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _dialog_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == MIRROR_CURVE_TITLE), None)

    @staticmethod
    def _sketch_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter Sketch" in w.title), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "MirrorCurveDialog":
        existing = cls._dialog_window()
        if existing is not None:
            existing.focus()
            op.wait(0.5)
            return cls(op, existing)
        if cls._sketch_window() is None:
            raise RuntimeError("Mirror Curve is a sketch command; open a sketch first")
        main = op.focus()
        full = op.ocr(full_screen=True)
        button = next((line for line in full
                       if _label_key(line.text) == "mirror"
                       and line.y < 150
                       and main.rect.x + 400 <= line.x <= main.rect.x + 720),
                      None)
        if button is not None:
            op.click(*button.center)
            op.wait(1.0)
        if cls._dialog_window() is None:
            op.chord("escape")
            op.wait(0.4)
            results = op.search(MIRROR_CURVE_SEARCH, timeout=6.0)
            choice = next((res for res in results
                           if _label_key(res.name) == _label_key(MIRROR_CURVE_SEARCH)),
                          None)
            if choice is None:
                raise LookupError("Mirror Curve not found in the ribbon or command search")
            op.click_search_result(choice)
            op.wait(1.0)
        deadline = _now() + timeout
        window = None
        while _now() < deadline:
            window = cls._dialog_window()
            if window is not None:
                break
            op.wait(0.25)
        if window is None:
            raise RuntimeError("Mirror Curve dialog did not appear")
        window.focus()
        op.wait(0.6)
        return cls(op, window)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe"
                   and w.title.strip() == MIRROR_CURVE_TITLE for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(MIRROR_CURVE_TITLE, exact=True,
                                          timeout=3.0)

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

    def find(self, needle: str, *, exact: bool = True, contains: bool = False,
             index: int = 0) -> "OcrLine":
        return _MirrorCurvePart(self)._find_in(  # type: ignore[arg-type]
            self.lines(), needle, exact=exact, contains=contains, index=index)

    # -------------------------------------------------------------- actions
    def pick_curve(self, x: int, y: int, *, arm: bool = True) -> None:
        """Select curves in the viewport (arms the Select Curve row first)."""
        self.curve.click(x, y, arm=arm)

    def pick_centerline(self, x: int, y: int) -> None:
        """Arm the Centerline row and pick a line, edge or datum axis."""
        self.centerline.click(x, y, arm=True)

    def mirror(self, curve_xy: tuple[int, int],
               centerline_xy: tuple[int, int], *,
               apply: bool = False) -> None:
        """Pick a curve and its centerline, then press OK (or Apply)."""
        self.pick_curve(*curve_xy)
        self.pick_centerline(*centerline_xy)
        if apply:
            self.footer.apply()
        else:
            self.footer.ok()

    def shortcut_menu(self, x: int | None = None,
                      y: int | None = None) -> MirrorCurveShortcutMenu:
        """Right-click the graphics window and read the context menu."""
        main = self.op.focus()
        if x is None or y is None:
            x, y = main.rect.x + 700, main.rect.y + 700
        window = None
        for _attempt in range(3):
            self.op.right_click(x, y)
            self.op.wait(1.0)
            window = next((w for w in windows()
                           if w.process == "ugraf.exe"
                           and "CONTEXT_MENU" in w.title), None)
            if window is not None:
                break
            self.op.chord("escape")
            self.op.wait(0.4)
        if window is None:
            raise LookupError("Mirror Curve shortcut menu did not open")
        full = self.op.ocr(full_screen=True)
        lines = [item for item in full
                 if window.rect.x - 5 <= item.x <=
                 window.rect.x + window.rect.width + 5
                 and window.rect.y - 5 <= item.y <=
                 window.rect.y + window.rect.height + 5
                 and item.text.strip()]
        if not lines:
            self.op.chord("escape")
            raise LookupError("Mirror Curve shortcut menu rows could not be read")
        return MirrorCurveShortcutMenu(self, lines)

    def cancel(self, *, settle: float = 0.5) -> None:
        """Press Escape to leave the command."""
        self.op.chord("escape")
        self.op.wait(settle)
        if self.exists():
            self.op.chord("escape")
            self.op.wait(settle)


def open_mirror_curve(op: "NXOperator", *,
                      timeout: float = 12.0) -> MirrorCurveDialog:
    """Open the NX 2606 sketch Mirror Curve dialog."""
    return MirrorCurveDialog.open(op, timeout=timeout)
