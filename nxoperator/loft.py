"""Objects for the NX 2606 **Through Curves (Loft)** dialog.

``op.open_loft()`` returns a :class:`LoftDialog` that wraps the NX 2606
``Through Curves`` command (the loft command of this build; Command Search
finds it as ``Through Curves``).  Everything is real UI automation: OCR finds
the labels, pointer/keyboard performs the actions.  No NX SDK is imported.

Observed dialog layout (322 px wide docked window on a 1832x1026 screen)::

    Sections
      Select Curve or Point (n)      active picker row + X / filter buttons
      Specify Origin Curve
      Add New Section                (+) button at the right of the row
      Section List                   shows Section 1, Section 2, ...
    Continuity
      Apply to All                   checkbox
      First Section                  G0 (Position) / G1 (Tangent) / G2 (Curvature)
      Last Section                   G0 (Position) / G1 (Tangent) / G2 (Curvature)
      Flow Direction                 Not Specified
    Alignment
      Preserve Shape                 checkbox
      Alignment                      Parameter / Arc Length / By Points /
                                     Distance / Angle / Spine Curve / By Segments
    Output Surface Options
      Patch Type                     Single / Multiple / Match / String
      Closed in V                    checkbox
      Normal to End Sections         checkbox
      Construction                   Normal / Spline Points / Simple
    Settings
      Body Type                      Solid / Sheet
      Split Output along Boundary Curves   checkbox
      Section Lofting                link
      Rebuild                        None / Degree and Tolerance / Auto Fit
      Tolerance                      G0 (Position) / G1 (Tangent) / G2 (Curvature)
    Preview (checkbox)  Show Result  OK  Apply  Cancel
    Title bar: gear (Dialog Options), Reset, Help, Close

A section is completed with MB2 (middle mouse button) in the viewport.  With
the two fixtures used by the manual (Section 1 = top circle, Section 2 = bottom
circle) the pick order is significant: top first, then bottom enables OK.
"""

from __future__ import annotations

import dataclasses
import re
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
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "LOFT_GEAR_ITEMS",
    "LOFT_STYLES",
    "LOFT_CONTINUITY",
    "LOFT_ALIGNMENT",
    "LOFT_PATCH_TYPES",
    "LOFT_CONSTRUCTIONS",
    "LOFT_BODY_TYPES",
    "LOFT_REBUILD",
    "LOFT_TOLERANCE_KINDS",
    "LoftDialog",
    "LoftSections",
    "LoftSelection",
    "LoftContinuity",
    "LoftAlignment",
    "LoftOutput",
    "LoftSettings",
    "LoftTolerance",
    "LoftRowButton",
    "LoftCheck",
    "LoftChoice",
    "LoftValue",
    "LoftFold",
    "LoftFooter",
    "LoftDialogOptions",
    "LoftFavoriteDialog",
]

#: The items of the title-bar gear menu, in the order NX 2606 shows them.
LOFT_GEAR_ITEMS = (
    "Through Curves (Less)",
    "Through Curves (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

LOFT_STYLES = ("Less", "More")

#: Continuity options of First Section / Last Section.
LOFT_CONTINUITY = ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)")

#: Alignment options of the Alignment dropdown.
LOFT_ALIGNMENT = (
    "Parameter",
    "Arc Length",
    "By Points",
    "Distance",
    "Angle",
    "Spine Curve",
    "By Segments",
)

#: Patch Type options of Output Surface Options.
LOFT_PATCH_TYPES = ("Single", "Multiple", "Match", "String")

#: Construction options of Output Surface Options.
LOFT_CONSTRUCTIONS = ("Normal", "Spline Points", "Simple")

#: Body Type options of Settings.
LOFT_BODY_TYPES = ("Solid", "Sheet")

#: Rebuild options of Settings.
LOFT_REBUILD = ("None", "Degree and Tolerance", "Auto Fit")

#: The three Tolerance rows (their labels are also continuity dropdown values).
LOFT_TOLERANCE_KINDS = ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)")


class LoftSelection(TrimSelection):
    """The ``Select Curve or Point (n)`` row; completes a section with MB2."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        """Return the picker row.

        NX switches the label from ``Select Curve or Point (n)`` to
        ``Select Curve (n)`` as soon as a section curve is picked, so both
        spellings are accepted.
        """
        source = self.lines() if lines is None else list(lines)
        for attempt in range(3):
            matches = [item for item in source
                       if "selectcurve" in _label_key(item.text)
                       and re.search(r"\(\d+\)", item.text)]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == 2:
                if not matches:
                    raise LookupError("Loft selection row not found")
                return matches[0]
            self.op.wait(0.35)
            source = self.lines()
        raise LookupError("Loft selection row not found")

    def count(self) -> int:
        text = self.row().text
        match = re.search(r"\((\d+)\)", text)
        return int(match.group(1)) if match else 0

    def complete(self, at: tuple[int, int] = (1200, 850),
                 settle: float = 1.2) -> None:
        """Finish the current section with MB2 in the viewport.

        NX prompts "use MB2 to complete the section".  After MB2 the row count
        goes back to 0 and the next section can be picked (or "Add New
        Section" is used for a third section).
        """
        self.window.focus()
        self.op.click(at[0], at[1], button="middle")
        self.op.wait(settle)
        self.dialog.refresh()

    def begin_section(self, at: tuple[int, int] = (1200, 850),
                      settle: float = 1.2) -> None:
        """Alias for :meth:`complete` (MB2 finishes the current section)."""
        self.complete(at=at, settle=settle)


class LoftRowButton(TrimRowButton):
    """A clickable row such as ``Specify Origin Curve``."""


class LoftFold(TrimFold):
    """A collapsible group of the Through Curves dialog."""

    _CHILD_LABELS = (
        "Apply to All",
        "First Section",
        "Last Section",
        "Flow Direction",
        "Preserve Shape",
        "Alignment",
        "Patch Type",
        "Closed in V",
        "Normal to End Sections",
        "Construction",
        "Body Type",
        "Split Output along Boundary Curves",
        "Rebuild",
        "Tolerance",
    )

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(1.0)


class LoftCheck(TrimCheck):
    """A checkbox of the Through Curves dialog (Preview, Apply to All, ...)."""

    def checked(self) -> bool:
        """Return whether the box shows the teal check mark.

        The NX Through Curves checkboxes draw a blue focus border around the
        box as soon as a group expands; the inherited TrimCheck pixel scan
        samples that border and reports an unchecked box as checked.  Only
        the inset interior (where the check mark is drawn) is sampled here.
        """
        from .trim import _CHECK_MARKS
        line = self.line()
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 12)
        x1 = min(rect.x + rect.width - 1, line.x - 2)
        y0 = max(rect.y, line.y + 3)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 3)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if b > 90 and b > r + 30 and g > 60:
                    hits += 1
        return hits >= 2


class LoftChoice(TrimChoice):
    """A dropdown identified by its row label."""

    def set_mode(self, mode: str) -> None:
        """Choose a menu item, tolerating OCR ``GO`` for ``G0``.

        The continuity menus are read as ``GO (Position)`` on some captures;
        a failed exact match is retried against a normalized label, and the
        menu is reopened once if the OCR pass missed an item (for example
        ``Arc Length`` in the Alignment list).
        """
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        wanted = _label_key(name).replace("o", "0").lower()
        for attempt in range(2):
            menu = self.open_menu()
            for line in menu._lines:
                text = _label_key(line.text).replace("o", "0").lower()
                if text == wanted:
                    self.op.click(*line.center)
                    self.op.move(900, 950)
                    self.op.wait(0.6)
                    menu._open = False
                    return
            menu.close()
            self.op.wait(0.4)
        raise LookupError("Loft menu item %r not found" % mode)

    set = set_mode


class LoftValue(TrimValue):
    """A numeric field; OCR often reads ``G0`` as ``GO`` (normalized on read)."""


class LoftTolerance:
    """Tolerance rows of the Settings group: G0 / G1 / G2."""

    def __init__(self, dialog: "LoftDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _lines(self) -> list["OcrLine"]:
        return self.dialog.read_lines()

    def _header(self, lines: Sequence["OcrLine"]) -> "OcrLine":
        matches = [item for item in lines
                   if _label_key(item.text) == _label_key("Tolerance")]
        if not matches:
            raise LookupError("Tolerance header not found")
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def line(self, kind: str) -> "OcrLine":
        lines = self._lines()
        header = self._header(lines)
        wanted = _label_key(kind)
        matches = [item for item in lines
                   if item.y > header.y and _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Tolerance row %r not found" % kind)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def value(self, kind: str) -> float | None:
        from .trim import _first_number
        lines = self._lines()
        line = self.line(kind)
        same_row = [item for item in lines
                    if abs(item.y - line.y) <= 10 and item.x > line.x + 40]
        for item in sorted(same_row, key=lambda item: item.x):
            number = _first_number(item.text)
            if number is not None:
                return number
        return None

    def set(self, kind: str, value: float | int | str,
            *, settle: float = 0.3) -> None:
        lines = self._lines()
        line = self.line(kind)
        same_row = [item for item in lines
                    if abs(item.y - line.y) <= 10 and item.x > line.x + 40]
        numeric = [item for item in same_row
                   if re.search(r"\d", item.text)]
        if numeric:
            x, y = numeric[0].center
        else:
            x = line.x + 197
            y = line.y + max(4, line.height // 2)
        self.dialog.window.focus()
        TrimValue._set_text_row(self.op, int(x), int(y), value, settle=settle)

    def values(self) -> dict[str, float | None]:
        return {kind: self.value(kind) for kind in LOFT_TOLERANCE_KINDS}


class LoftFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _click_and_wait(self, label: str, *, closes: bool,
                        timeout: float = 120.0) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        title = self.dialog.TITLE
        deadline = time.time() + timeout
        started = False
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if "Work in Progress" in titles:
                started = True
            if closes and title not in titles:
                self.op.wait(0.6)
                return
            if not closes and not titles & {title, "Work in Progress"}:
                self.op.wait(0.6)
                return
            if not closes and started and "Work in Progress" not in titles:
                self.op.wait(0.6)
                return
            time.sleep(0.4)
        if closes:
            raise RuntimeError(
                "Through Curves %s did not finish; windows: %s"
                % (label, sorted(w.title for w in windows()
                                 if w.process == "ugraf.exe")))

    def ok(self, *, timeout: float = 120.0) -> None:
        self._click_and_wait("OK", closes=True, timeout=timeout)

    def apply(self, *, timeout: float = 120.0) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(2.0)
        deadline = time.time() + timeout
        # Apply keeps the dialog open.  Wait for a "Work in Progress" window
        # until it disappears, then return; do not wait for the dialog itself.
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if "Work in Progress" not in titles:
                break
            time.sleep(0.5)
        self.op.wait(0.8)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe"
                       and w.title.strip() == self.dialog.TITLE
                       for w in windows()):
                self.op.wait(0.5)
                return
            time.sleep(0.3)
        raise RuntimeError("Through Curves Cancel did not close the dialog")


class LoftFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class LoftDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Reset, Help and Close."""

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
        known = {_label_key(name) for name in LOFT_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "throughcurves(less)",
                      "throughcurves(more)"})
        popup = [item for item in full
                 if window.rect.x - 70 <= item.x <= window.rect.x + 240
                 and window.rect.y + 20 <= item.y <= window.rect.y + 420
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Through Curves Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        """Return ``"Less"`` or ``"More"`` from the visible groups."""
        self._rebind()
        lines = self.dialog.read_lines()
        keys = {_label_key(item.text) for item in lines}
        return "More" if _label_key("Continuity") in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(style, LOFT_STYLES)
        if match is None:
            raise ValueError("unknown Through Curves dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Through Curves (%s)" % match)
        except LookupError:
            window = self.dialog.window
            y = window.rect.y + (44 if match == "Less" else 60)
            self.op.click(window.rect.x + 126, y)
            menu._open = False
        self.op.wait(0.8)

    def save_favorite(self) -> "LoftFavoriteDialog | None":
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(LoftFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return LoftFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> "LoftFavoriteDialog":
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(LoftFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return LoftFavoriteDialog(self.dialog, win)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()


class LoftSections:
    """The **Sections** group: picker row, origin curve, add section, list."""

    def __init__(self, dialog: "LoftDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.pick = LoftSelection(dialog, "Select Curve or Point",
                                  "SelectCurveorPoint")
        self.origin_curve = LoftRowButton(dialog, "Specify Origin Curve")
        self.add_section_label = "Add New Section"

    def add_new_section(self) -> None:
        """Click the (+) button at the right of ``Add New Section``."""
        window = self.dialog.window
        window.focus()
        line = self.dialog.find("Add New Section")
        self.op.click(window.rect.x + window.rect.width - 25,
                      line.y + max(3, line.height // 2) - 3)
        self.op.wait(1.5)
        self.dialog.refresh()

    def specify_origin_curve(self) -> None:
        """Click the ``Specify Origin Curve`` row (selection of section 1's
        origin curve)."""
        self.origin_curve.click()

    def section_list(self) -> "OcrLine":
        return self.dialog.find("Section List")

    def toggle_section_list(self) -> None:
        module = self.dialog
        module.window.focus()
        self.op.click(*self.section_list().center)
        self.op.wait(0.8)

    def section_names(self) -> list[str]:
        """Return the section rows (``Section 1``, ``Section 2``, ...)."""
        lines = self.dialog.read_lines()
        names = []
        for item in sorted(lines, key=lambda line: (line.y, line.x)):
            match = re.match(r"^\s*section\s*(\d+)\s*$", item.text, re.I)
            if match:
                names.append("Section " + match.group(1))
        return names

    def list_open(self) -> bool:
        try:
            return len(self.section_names()) >= 1
        except LookupError:
            return False

    def open_list(self) -> None:
        if not self.list_open():
            self.toggle_section_list()

    def close_list(self) -> None:
        if self.list_open():
            self.toggle_section_list()


class LoftContinuity:
    """The **Continuity** group."""

    def __init__(self, dialog: "LoftDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LoftFold(dialog, "Continuity")
        self.apply_to_all = LoftCheck(dialog, "Apply to All")
        self.first = LoftChoice(dialog, "First Section", LOFT_CONTINUITY)
        self.last = LoftChoice(dialog, "Last Section", LOFT_CONTINUITY)
        self.flow_direction = LoftChoice(dialog, "Flow Direction")
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_first(self, mode: str) -> None:
        self.first.set_mode(mode)

    def set_last(self, mode: str) -> None:
        self.last.set_mode(mode)

    def values(self) -> dict[str, str | None]:
        return {"first": self.first.mode(), "last": self.last.mode(),
                "flow": self.flow_direction.value(),
                "apply_to_all": self.apply_to_all.checked()}


class LoftAlignment:
    """The **Alignment** group."""

    def __init__(self, dialog: "LoftDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LoftFold(dialog, "Alignment")
        self.preserve_shape = LoftCheck(dialog, "Preserve Shape")
        # "Alignment" appears twice: the group header (occurrence 0) and the
        # field label (occurrence 1).
        self.alignment = LoftChoice(dialog, "Alignment", LOFT_ALIGNMENT,
                                    occurrence=1)
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_alignment(self, mode: str) -> None:
        self.alignment.set_mode(mode)

    def values(self) -> dict[str, object]:
        return {"alignment": self.alignment.mode(),
                "preserve_shape": self.preserve_shape.checked()}


class LoftOutput:
    """The **Output Surface Options** group."""

    def __init__(self, dialog: "LoftDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LoftFold(dialog, "Output Surface Options")
        self.patch_type = LoftChoice(dialog, "Patch Type", LOFT_PATCH_TYPES)
        self.closed_in_v = LoftCheck(dialog, "Closed in V")
        self.normal_to_end = LoftCheck(dialog, "Normal to End Sections")
        self.construction = LoftChoice(dialog, "Construction", LOFT_CONSTRUCTIONS)
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_patch_type(self, mode: str) -> None:
        self.patch_type.set_mode(mode)

    def set_construction(self, mode: str) -> None:
        self.construction.set_mode(mode)

    def values(self) -> dict[str, object]:
        return {"patch_type": self.patch_type.mode(),
                "closed_in_v": self.closed_in_v.checked(),
                "normal_to_end": self.normal_to_end.checked(),
                "construction": self.construction.mode()}


class LoftSettings:
    """The **Settings** group: Body Type, Split, Section Lofting, Rebuild."""

    def __init__(self, dialog: "LoftDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = LoftFold(dialog, "Settings")
        self.body_type = LoftChoice(dialog, "Body Type", LOFT_BODY_TYPES)
        self.split_output = LoftCheck(dialog, "Split Output",
                                      contains=True)
        self.rebuild = LoftChoice(dialog, "Rebuild", LOFT_REBUILD)
        self.tolerance = LoftTolerance(dialog)
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_body_type(self, mode: str) -> None:
        self.body_type.set_mode(mode)

    def set_rebuild(self, mode: str) -> None:
        self.rebuild.set_mode(mode)

    def section_lofting(self) -> None:
        """Click the ``Section Lofting`` link.

        NX renders it as two OCR words (``Section`` and ``Lofting`` on the
        same row), so the click targets the row containing ``Lofting``.
        """
        lines = self.dialog.read_lines()
        rows = [item for item in lines
                if _label_key(item.text) == _label_key("Section Lofting")
                or _label_key(item.text) == _label_key("Lofting")]
        if not rows:
            candidates = [item for item in lines
                          if "lofting" in _label_key(item.text)]
            rows = candidates
        if not rows:
            raise LookupError("Section Lofting link not found")
        line = sorted(rows, key=lambda item: (item.y, item.x))[0]
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)
        self.dialog.refresh()

    def values(self) -> dict[str, object]:
        values: dict[str, object] = {"body_type": self.body_type.mode(),
                                     "rebuild": self.rebuild.mode(),
                                     "split_output": self.split_output.checked()}
        values.update(self.tolerance.values())
        return values


class LoftDialog(TrimDialog):
    """The whole NX Through Curves dialog and its group objects."""

    TITLE = "Through Curves"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.sections = LoftSections(self)
        self.continuity = LoftContinuity(self)
        self.alignment = LoftAlignment(self)
        self.output = LoftOutput(self)
        self.settings = LoftSettings(self)
        self.preview = LoftCheck(self, "Preview")
        self.footer = LoftFooter(self)
        self.dialog_options = LoftDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "LoftDialog":
        """Return the open Through Curves dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for attempt in range(2):
                try:
                    op.invoke_search_command("Through Curves")
                    break
                except RuntimeError:
                    if attempt == 1:
                        raise
                    op.wait(0.8)
                    op.focus()
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Through Curves dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def read_lines(self) -> list["OcrLine"]:
        """OCR the dialog, normalizing the frequent ``GO`` misread of ``G0``."""
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                break
            self.op.wait(0.3)
        normalized: list["OcrLine"] = []
        for line in lines:
            text = line.text
            for broken, fixed in (("GO (Position)", "G0 (Position)"),
                                  ("Go (Position)", "G0 (Position)"),
                                  ("GO(Position)", "G0(Position)")):
                text = text.replace(broken, fixed)
            if text != line.text:
                line = dataclasses.replace(line, text=text)
            normalized.append(line)
        return normalized

    def sections_table(self) -> list[str]:
        return self.sections.section_names()


def _open_loft_dialog(op: "NXOperator", *, timeout: float = 3.0) -> LoftDialog:
    """Module-level helper used by :meth:`NXOperator.open_loft`."""
    return LoftDialog.open(op, timeout=timeout)
