"""Objects for the NX 2606 **Offset Region** dialog.

The command lives in the **Home** tab, **Synchronous Modeling** group, on the
``Offset`` button (the OCR label under the icon; the synchronous-modeling
``Offset`` command opens the ``Offset Region`` dialog).  It is also exposed
through the Ctrl+Space command search as ``Offset Region``.  The dialog is a
322 px wide docked window at the right edge of a 1832x1026 screen, titled
``Offset Region``::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_offset_region()
    dlg.face.set_rule("Single Face")
    dlg.face.select_at(900, 400)             # pick one or more faces
    dlg.offset.set_distance(10)              # Distance (mm)
    dlg.settings.expand()
    dlg.settings.set_overflow("Extend Cap Face")
    dlg.face_finder.select_tab("Settings")
    dlg.face_finder.set_use_face_finder(True)
    dlg.footer.show_result()
    dlg.footer.apply()
    dlg.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

* **Face** - ``Select Face (n)`` with the viewport rule HUD whose dropdown
  lists nine rules (``Single Face`` / ``Tangent Faces`` / ``Adjacent Faces`` /
  ``Feature Faces`` / ``Region Faces`` / ``Region Boundary Faces`` /
  ``Boss or Pocket Faces`` / ``Rib Faces`` / ``Slot Faces``).  The HUD ``...``
  button opens the ``Options`` window (``Chain Between``, disabled, and
  ``Tangent Angle (Degrees)``).
* **Face Finder** - three tabs: ``Results`` (the ``Found`` list, e.g. one
  ``Offset`` candidate), ``Settings`` (``Use Face Finder`` and the seven
  criteria: Coaxial / Tangent / Coplanar / Coplanar Axes / Equal Radius /
  Symmetric / Offset) and ``Reference`` (the ``Reference`` dropdown, value
  ``Absolute - Work Part``).
* **Offset** - ``Distance`` (mm), its clear ``X`` and the viewport HUD
  ``Distance`` input (shown once a face is picked).
* **Settings** - the collapsible group with ``Overflow Behavior``
  (``Automatic`` / ``Extend Change Face`` / ``Extend Incident Face`` /
  ``Extend Cap Face``).
* **Preview / Footer** - the ``Preview`` checkbox and ``Show Result``, then
  ``OK`` / ``Apply`` / ``Cancel``.
* **Title bar** - gear menu (Dialog Options (Less)/(More), Save Favorite,
  Save Favorite As..., Collapse Dialog, Reset, Help (F1)), the question-mark
  Help and the close ``X``.

The **Reverse Direction** control is documented in the NX help, but the
NX 2606 dialog group does not show that label and the HUD direction / option
icons near x 975-1030, y 245-260 were not verified, so this module
deliberately does not invent a ``reverse_direction`` method.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimOptionsDialog,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "OFFSET_REGION_TITLE",
    "OFFSET_REGION_OPTIONS_TITLE",
    "OFFSET_REGION_RULES",
    "OFFSET_RULES",
    "OFFSET_REGION_FACE_FINDER_TABS",
    "OFFSET_FACE_FINDER_CRITERIA",
    "OFFSET_OVERFLOW_BEHAVIORS",
    "OFFSET_REGION_GEAR_ITEMS",
    "OFFSET_REGION_REFERENCES",
    "OffsetRegionMenu",
    "OffsetRegionFold",
    "OffsetRegionSelection",
    "OffsetRegionHud",
    "OffsetRegionOptions",
    "OffsetRegionFaceFinder",
    "OffsetRegionOffset",
    "OffsetRegionSettings",
    "OffsetRegionPreview",
    "OffsetRegionFooter",
    "OffsetRegionDialogOptions",
    "OffsetRegionFavoriteDialog",
    "OffsetRegionDialog",
    "normalize_gear_item",
]

#: Window title of the docked Offset Region dialog.
OFFSET_REGION_TITLE = "Offset Region"

#: Window title of the HUD ``...`` Options window.
OFFSET_REGION_OPTIONS_TITLE = "Options"

#: The nine items of the viewport selection rule dropdown, in NX 2606 order.
OFFSET_REGION_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Region Faces",
    "Region Boundary Faces",
    "Boss or Pocket Faces",
    "Rib Faces",
    "Slot Faces",
)
#: Short alias, matching the Offset Surface module naming.
OFFSET_RULES = OFFSET_REGION_RULES

#: Tabs of the Face Finder panel, in NX 2606 order.
OFFSET_REGION_FACE_FINDER_TABS = ("Results", "Settings", "Reference")

#: The seven ``Settings`` criteria of the Face Finder (NX 2606 order).
OFFSET_FACE_FINDER_CRITERIA = (
    "Select Coaxial",
    "Select Tangent",
    "Select Coplanar",
    "Select Coplanar Axes",
    "Select Equal Radius",
    "Select Symmetric",
    "Select Offset",
)

#: The ``Settings > Overflow Behavior`` dropdown values.
OFFSET_OVERFLOW_BEHAVIORS = (
    "Automatic",
    "Extend Change Face",
    "Extend Incident Face",
    "Extend Cap Face",
)

#: The items of the title-bar gear menu, in NX 2606 order.  The first two are
#: the ``(Less)`` / ``(More)`` variants of the ``Dialog Options`` entry.
OFFSET_REGION_GEAR_ITEMS = (
    "Dialog Options (Less)",
    "Dialog Options (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: The ``Reference`` tab dropdown values observed on NX 2606.
OFFSET_REGION_REFERENCES = ("Absolute - Work Part",)


def _select_face_count(text: str) -> int:
    """Parse ``Select Face (n)`` and tolerate the OCR glyphs O / l / I.

    Returns ``-1`` when the text carries no count.  The row usually reads
    ``* Select Face (0)``, ``✓ Select Face (1)`` or simply ``Select Face (3)``.
    """
    compact = "".join(ch for ch in (text or "") if not ch.isspace())
    match = re.search(r"SelectFace\(\+?([0-9OoIl|]{1,3})\)", compact,
                      re.IGNORECASE)
    if match is None:
        match = re.search(r"Face\(\+?([0-9OoIl|]{1,3})\)", compact,
                          re.IGNORECASE)
    if match is None:
        return -1
    raw = match.group(1)
    digits = raw.translate(str.maketrans({"O": "0", "o": "0", "I": "1",
                                          "l": "1", "|": "1"}))
    if not digits.isdigit():
        return -1
    return int(digits)


def _outside(line: "OcrLine", rect) -> bool:
    """True when an OCR line is not inside the dialog window rectangle."""
    return not (rect.x - 2 <= line.x <= rect.x + rect.width + 2
                and rect.y - 2 <= line.y <= rect.y + rect.height + 2)


def _strip_icon(text: str) -> str:
    """Drop a leading check-box glyph and trailing decoration, keep spacing."""
    cleaned = re.sub(r"^[^0-9A-Za-z]+", "", (text or "").strip())
    return re.sub(r"[^0-9A-Za-z\)]+$", "", cleaned)


def normalize_gear_item(text: str) -> str | None:
    """Map an OCR fragment of the gear menu to a canonical gear item.

    Windows OCR clips the shared ``Dialog Options`` prefix and only returns
    ``ess)`` / ``ore)``, and it returns ``Help`` / ``F1`` as two lines.  The
    function also accepts the full ``Dialog Options (Less)`` form.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    key = _menu_key(raw).lower().replace("(", "").replace(")", "")
    if not key:
        return None
    for item in OFFSET_REGION_GEAR_ITEMS:
        item_key = _menu_key(item).lower().replace("(", "").replace(")", "")
        if key == item_key:
            return item
    simple = {
        "savefavorite": "Save Favorite",
        "savefavoriteas": "Save Favorite As...",
        "collapsedialog": "Collapse Dialog",
        "reset": "Reset",
        "help": "Help (F1)",
        "helpf1": "Help (F1)",
        "f1": "Help (F1)",
    }
    if key in simple:
        return simple[key]
    # A heavily clipped row keeps only the tail: "ess)" -> Less, "ore)" -> More.
    for suffix, item in (("less", "Dialog Options (Less)"),
                         ("more", "Dialog Options (More)")):
        if len(key) >= 2 and suffix.endswith(key):
            return item
    return None


class OffsetRegionMenu(TrimMenu):
    """A popup menu opened from the Offset Region dialog or its HUD.

    ``labels`` holds the canonical item names when the OCR text is clipped
    (``ess)`` instead of ``Dialog Options (Less)``).  The OCR lines keep their
    on-screen boxes so choosing an item still clicks the real row.
    """

    def __init__(self, dialog: "OffsetRegionDialog", anchor_y: int,
                 lines: Sequence["OcrLine"],
                 close_point: tuple[int, int],
                 labels: Sequence[str] | None = None) -> None:
        super().__init__(dialog, anchor_y, lines, close_point)
        self._labels = list(labels) if labels is not None else None

    @property
    def labels(self) -> list[str]:
        if self._labels is not None and len(self._labels) == len(self._lines):
            return list(self._labels)
        return self.items

    def line_for(self, label: str) -> "OcrLine":
        """Return the OCR line of the item whose canonical name is *label*."""
        wanted = _label_key(label)
        labels = self.labels
        for index, text in enumerate(labels):
            if (_label_key(text) == wanted
                    or _menu_key(text).lower() == _menu_key(label).lower()):
                if index < len(self._lines):
                    return self._lines[index]
        return self._line(label, exact=False, index=0)

    def choose_canonical(self, label: str) -> "OcrLine":
        """Click the line that carries the canonical *label*."""
        try:
            index = self.labels.index(label)
        except ValueError:
            return self.choose(label, exact=False)
        if index >= len(self._lines):
            return self.choose(label, exact=False)
        line = self._lines[index]
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line


class OffsetRegionFold(TrimFold):
    """A collapsible group; the Settings group has ``Overflow Behavior``."""

    _CHILD_LABELS = ("Overflow Behavior",)

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        """Return the group header, not the identically named Face Finder tab.

        ``Settings`` appears twice in this dialog: as the Face Finder tab near
        the top and as the collapsible group header below the panel.  The
        group header is the lower one.
        """
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        matches = [item for item in source
                   if _label_key(item.text) == wanted]
        if not matches:
            raise LookupError("Offset Region label %r not found" % self.label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[-1]


class OffsetRegionSelection(TrimSelection):
    """The ``Select Face (n)`` row with its viewport rule HUD."""

    def __init__(self, dialog: "OffsetRegionDialog") -> None:
        super().__init__(dialog, "Select Face")
        self.hud = OffsetRegionHud(dialog)

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def count(self) -> int:
        lines = self.lines()
        row = self.row(lines=lines)
        value = _select_face_count(row.text)
        if value >= 0:
            return value
        # OCR sometimes splits the count onto a second line or drops the
        # parentheses; look at the rest of the row before giving up.
        for other in self._same_row(row, lines=lines):
            number = _select_face_count(other.text)
            if number >= 0:
                return number
            match = re.search(r"(\d{1,3})", other.text)
            if match is not None:
                return int(match.group(1))
        match = re.search(r"(\d{1,3})", row.text)
        return int(match.group(1)) if match is not None else 0

    def clear(self) -> None:
        """Remove the picked faces.

        NX 2606 does not show a clear ``X`` inside this row (the left glyph is
        only the required/satisfied marker), so this first looks for a row
        ``X`` (when OCR sees one), then the row context menu, and finally
        falls back to the gear menu ``Reset``, which also restores Distance.
        """
        try:
            count = self.count()
        except LookupError:
            return
        if count == 0:
            return
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")
                  and item.x > line.x + line.width]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
            self.op.wait(0.6)
        if self.count() == 0:
            self.dialog.refresh()
            return
        # The row context menu of a selection row offers Clear / Remove.
        self.op.click(*line.center, button="right")
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        keys = {"clear", "clearselection", "clearall", "remove", "removeall",
                "reset", "deselect", "delete"}
        menu = [item for item in full
                if _label_key(item.text) in keys
                and line.y - 5 <= item.y <= line.y + 240
                and abs(item.x - line.x) < 320]
        if menu:
            menu.sort(key=lambda item: (item.y, item.x))
            self.op.click(*menu[0].center)
            self.op.wait(0.8)
        if self.count() != 0:
            # Last resort: Reset clears every selection in the dialog.
            self.dialog.dialog_options.reset()
        self.dialog.refresh()

    def rule(self) -> str | None:
        """Current viewport rule text (``Single Face`` ...), if visible."""
        return self.hud.filter()

    def open_rule_menu(self) -> list[str]:
        """Open the HUD rule dropdown and return its canonical items."""
        return self.hud.open_rule_menu()

    def set_rule(self, name: str) -> str:
        """Choose a HUD rule and return its canonical name."""
        return self.hud.set_rule(name)

    def options(self) -> "OffsetRegionOptions":
        """Open the HUD ``...`` Options window."""
        return self.hud.options()


class OffsetRegionHud:
    """The viewport face-rule HUD, its rule menu and ``...`` Options window."""

    FILTER_KEYS = {_label_key(name) for name in OFFSET_REGION_RULES}

    def __init__(self, dialog: "OffsetRegionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    # ------------------------------------------------------------- reading
    def _lines(self) -> list["OcrLine"]:
        main = self.op.focus()
        rect = self.dialog.window.rect
        full = self.op.ocr(full_screen=True)
        return [item for item in full
                if _label_key(item.text) in self.FILTER_KEYS
                and _outside(item, rect)
                and item.y > main.rect.y + 110
                and item.y < main.rect.y + main.rect.height - 80]

    def rule_line(self) -> "OcrLine":
        matches = self._lines()
        if not matches:
            raise LookupError("Offset Region selection HUD rule is not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def filter(self) -> str | None:
        """Current rule text, or ``None`` when the HUD is hidden."""
        try:
            line = self.rule_line()
        except LookupError:
            return None
        return _canonical(line.text, OFFSET_REGION_RULES) or line.text.strip()

    def rule(self) -> str | None:
        return self.filter()

    current = filter

    def visible(self) -> bool:
        return self.filter() is not None

    # ------------------------------------------------------------- rule menu
    def _open_rule_menu(self) -> OffsetRegionMenu:
        line = self.rule_line()
        point = line.center
        self.dialog.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        rect = self.dialog.window.rect
        keys = self.FILTER_KEYS
        lines: list["OcrLine"] = []
        labels: list[str] = []
        for item in sorted(full, key=lambda i: (i.y, i.x)):
            if _label_key(item.text) not in keys:
                continue
            if not _outside(item, rect):
                continue
            if not (line.y + 8 <= item.y <= line.y + 320):
                continue
            if abs(item.x - line.x) > 320:
                continue
            canonical = _canonical(item.text, OFFSET_REGION_RULES)
            if canonical is None or canonical in labels:
                continue
            labels.append(canonical)
            lines.append(item)
        if not lines:
            # OCR did not see the popup (it is owner-drawn).  The menu rows
            # sit 21 px apart directly below the current rule box.
            try:
                from .operator import OcrLine as _OcrLine
            except Exception:  # pragma: no cover - defensive
                _OcrLine = None
            if _OcrLine is not None:
                top = line.y + (line.height or 18) + 4
                for index, name in enumerate(OFFSET_REGION_RULES):
                    lines.append(_OcrLine(
                        name, line.x - 5, top + index * 21,
                        max(line.width, 140), line.height or 18))
                labels = list(OFFSET_REGION_RULES)
        if not lines:
            raise LookupError("Offset Region rule menu did not open")
        return OffsetRegionMenu(self.dialog, line.y, lines, point,
                                labels=labels)

    def open_rule_menu(self) -> list[str]:
        """Open the rule dropdown and return the nine canonical rules."""
        return list(self._open_rule_menu().labels)

    def set_rule(self, name: str) -> str:
        match = _canonical(name, OFFSET_REGION_RULES)
        if match is None:
            raise ValueError("unknown Offset Region face rule: %r" % name)
        if self.filter() == match:
            return match
        try:
            menu = self._open_rule_menu()
        except LookupError:
            # Bring up the picker HUD, then retry the dropdown.
            self.dialog.face.activate()
            menu = self._open_rule_menu()
        menu.choose_canonical(match)
        self.op.wait(0.6)
        self.dialog.refresh()
        return match

    # --------------------------------------------------------- HUD options
    def options(self) -> "OffsetRegionOptions":
        """Open the HUD ``...`` selection Options window."""
        line = self.rule_line()
        y = line.y + max(4, line.height // 2)
        last_error: Exception | None = None
        for offset in (162, 140, 185):
            self.dialog.window.focus()
            self.op.click(line.x + offset, y)
            self.op.wait(0.9)
            try:
                win = self.op.find_window(OFFSET_REGION_OPTIONS_TITLE,
                                          exact=True, timeout=1.5)
            except LookupError as exc:
                last_error = exc
                continue
            return OffsetRegionOptions(self, win)
        raise LookupError("Offset Region HUD Options window did not open") \
            from last_error

    open_options = options


class OffsetRegionOptions(TrimOptionsDialog):
    """The HUD ``...`` **Options** window.

    ``Chain Between`` is disabled in NX 2606; ``Tangent Angle (Degrees)`` is
    editable (default 0.5000) and ``Close`` closes the window.
    """

    TITLE = OFFSET_REGION_OPTIONS_TITLE

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe"
                   and w.title.strip() == self.TITLE for w in windows())

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines() if line.text.strip()]

    def chain_between(self) -> bool:
        """Best-effort checked state of the (disabled) Chain Between box."""
        try:
            return self.chain_between_checked()
        except LookupError:
            return False

    def chain_between_enabled(self) -> bool:
        """Whether the Chain Between label is drawn enabled (dark text).

        NX draws the row grey while it is disabled.  This is a pixel
        heuristic and is only informational; the control stays disabled.
        """
        try:
            line = self._line("Chain Between")
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        dark = total = 0
        for y in range(max(self.window.rect.y + 1, line.y + 1),
                       min(self.window.rect.y + self.window.rect.height,
                           line.y + line.height - 1)):
            for x in range(line.x, line.x + line.width, 2):
                total += 1
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r + g + b < 240:
                    dark += 1
        return total > 0 and dark >= max(2, total // 40)

    def toggle_chain_between(self) -> None:
        if not self.chain_between_enabled():
            raise RuntimeError("Chain Between is disabled in this dialog")
        super().toggle_chain_between()

    def close(self) -> None:
        super().close()
        self.op.wait(0.3)


class OffsetRegionFaceFinder(_TrimPart):
    """The Face Finder panel: Results / Settings / Reference tabs."""

    TABS = OFFSET_REGION_FACE_FINDER_TABS
    CRITERIA = OFFSET_FACE_FINDER_CRITERIA

    # ---------------------------------------------------------------- tabs
    def _tab_key(self, name: str) -> str:
        return _label_key(name)

    def tab(self) -> str | None:
        """Return the active tab, read from the visible page content."""
        lines = self.lines()
        keys = {_label_key(name) for name in OFFSET_FACE_FINDER_CRITERIA}
        keys.add(_label_key("Use Face Finder"))
        if any(_label_key(item.text) in keys for item in lines):
            return "Settings"
        if any(_label_key(item.text) == "found" for item in lines):
            return "Results"
        references = [item for item in lines
                      if _label_key(item.text) == "reference"]
        if len(references) >= 2:
            return "Reference"
        if any("absolute" in _label_key(item.text) for item in lines):
            return "Reference"
        return None

    def select_tab(self, name: str) -> str:
        """Click a Face Finder tab and return its canonical name."""
        canonical = _canonical(name, OFFSET_REGION_FACE_FINDER_TABS)
        if canonical is None:
            raise ValueError("unknown Offset Region Face Finder tab: %r"
                             % name)
        lines = self.lines()
        top = [item for item in lines
               if _label_key(item.text) == _label_key(canonical)
               and item.y <= self.window.rect.y + 150]
        if not top:
            raise LookupError("Offset Region Face Finder tab %r not found"
                              % name)
        # The top-most copy is the tab itself (the Reference page also has a
        # "Reference" field label lower down).
        line = min(top, key=lambda item: (item.y, item.x))
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)
        self.dialog.refresh()
        return canonical

    # ------------------------------------------------------------- Results
    def _found_header(self, lines: Sequence["OcrLine"]) -> "OcrLine":
        matches = [item for item in lines
                   if _label_key(item.text) == "found"]
        if not matches:
            raise LookupError("Face Finder Found list not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def _found_rows(self, lines: Sequence["OcrLine"]) -> list["OcrLine"]:
        header = self._found_header(lines)
        # Group headers after the Results panel are left-aligned with the
        # "Found" title, while list rows are indented by their check box.
        below = [item for item in lines
                 if item.y > header.y + 8 and item.x <= header.x + 4
                 and item.text.strip()]
        bottom = min((item.y for item in below), default=header.y + 220)
        rows = [item for item in lines
                if header.y + 8 < item.y < bottom
                and item.x > header.x + 4
                and item.text.strip()]
        rows.sort(key=lambda item: (item.y, item.x))
        return [item for item in rows if self._found_text(item)]

    def found(self) -> list[str]:
        """Labels of the Results > Found list (e.g. ``Offset``)."""
        self.select_tab("Results")
        lines = self.lines()
        return [self._found_text(item) for item in self._found_rows(lines)]

    @staticmethod
    def _found_text(line: "OcrLine") -> str:
        return _strip_icon(line.text)

    def _found_row(self, name: str, lines: Sequence["OcrLine"],
                   rows: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(name)
        candidates = list(rows) if rows is not None else self._found_rows(lines)
        exact = [item for item in candidates
                 if _label_key(self._found_text(item)) == wanted]
        if exact:
            return exact[0]
        partial = [item for item in candidates
                   if wanted and wanted in _label_key(self._found_text(item))]
        if partial:
            return partial[0]
        raise LookupError("Face Finder candidate %r not found" % name)

    def found_checked(self, name: str) -> bool:
        """Best-effort checkbox state of one Found-list row."""
        self.select_tab("Results")
        lines = self.lines()
        row = self._found_row(name, lines)
        return self._checkbox_checked(row)

    def toggle_found(self, name: str) -> bool:
        """Tick / untick a candidate in the Results > Found list."""
        self.select_tab("Results")
        lines = self.lines()
        rows = self._found_rows(lines)
        row = self._found_row(name, lines, rows)
        x, y = self._checkbox_point(row)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.6)
        lines = self.lines()
        rows = self._found_rows(lines)
        try:
            row = self._found_row(name, lines, rows)
        except LookupError:
            return False
        return self._checkbox_checked(row)

    # ------------------------------------------------------------ Settings
    def _settings_lines(self) -> list["OcrLine"]:
        self.select_tab("Settings")
        return self.lines()

    def use_face_finder(self) -> bool:
        """Read the ``Use Face Finder`` checkbox (best-effort pixel read)."""
        lines = self._settings_lines()
        line = next((item for item in lines
                     if _label_key(item.text) == "usefacefinder"), None)
        if line is None:
            raise LookupError("Face Finder Use Face Finder checkbox not found")
        return self._checkbox_checked(line)

    def set_use_face_finder(self, state: bool) -> bool:
        """Click the ``Use Face Finder`` checkbox and return its new state."""
        self.select_tab("Settings")
        check = TrimCheck(self.dialog, "Use Face Finder")
        check.set_checked(bool(state))
        return check.checked()

    def criteria(self) -> list[str]:
        """Visible criteria labels (all seven on the Settings tab)."""
        lines = self._settings_lines()
        present = {_label_key(item.text) for item in lines}
        return [name for name in OFFSET_FACE_FINDER_CRITERIA
                if _label_key(name) in present]

    def criterion(self, name: str) -> TrimCheck:
        """A ``TrimCheck`` object for one Settings criterion."""
        canonical = _canonical(name, OFFSET_FACE_FINDER_CRITERIA)
        if canonical is None:
            raise ValueError("unknown Face Finder criterion: %r" % name)
        self.select_tab("Settings")
        return TrimCheck(self.dialog, canonical)

    def criterion_checked(self, name: str) -> bool:
        """Best-effort checked state of one criterion.

        The criteria are grey / tri-state until ``Use Face Finder`` is on, so
        the pixel read can report a checked state for the indeterminate icon.
        """
        return self.criterion(name).checked()

    def set_criterion(self, name: str, state: bool) -> bool:
        check = self.criterion(name)
        check.set_checked(bool(state))
        return check.checked()

    # ----------------------------------------------------------- Reference
    def _page_label(self, label: str,
                    lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(label)
        matches = [item for item in source
                   if _label_key(item.text) == wanted
                   and item.y > self.window.rect.y + 120]
        if not matches:
            raise LookupError("Face Finder %r field not found" % label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def reference(self) -> str | None:
        """Current Reference dropdown value (``Absolute - Work Part``)."""
        self.select_tab("Reference")
        lines = self.lines()
        label = self._page_label("Reference", lines)
        value = self._value_line(label, lines=lines)
        if value is None:
            return None
        raw = value.text.strip()
        return _canonical(raw, OFFSET_REGION_REFERENCES) or raw

    def _open_reference_menu(self) -> OffsetRegionMenu:
        self.select_tab("Reference")
        label = self._page_label("Reference")
        window = self.window
        point = (window.rect.x + window.rect.width - 22,
                 self._row_y(label))
        window.focus()
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        rect = window.rect
        popup = [item for item in full
                 if label.y + 5 <= item.y <= label.y + 260
                 and rect.x - 120 <= item.x <= rect.x + rect.width + 40
                 and item.text.strip()
                 and _label_key(item.text) != "reference"]
        if not popup:
            raise LookupError("Face Finder Reference menu did not open")
        popup.sort(key=lambda item: (item.y, item.x))
        labels = []
        for item in popup:
            canonical = _canonical(item.text, OFFSET_REGION_REFERENCES)
            labels.append(canonical or item.text.strip())
        return OffsetRegionMenu(self.dialog, label.y, popup, point,
                                labels=labels)

    def open_reference_menu(self) -> list[str]:
        """Open the Reference dropdown and return its visible items."""
        return list(self._open_reference_menu().labels)

    def set_reference(self, name: str) -> str:
        """Open the Reference dropdown and choose *name*."""
        match = _canonical(name, OFFSET_REGION_REFERENCES)
        if match is None:
            raise ValueError("unknown Offset Region reference: %r" % name)
        if self.reference() == match:
            return match
        menu = self._open_reference_menu()
        menu.choose_canonical(match)
        self.op.wait(0.6)
        self.dialog.refresh()
        return self.reference() or match


class OffsetRegionOffset(_TrimPart):
    """The ``Distance`` field and the viewport HUD ``Distance`` input."""

    def __init__(self, dialog: "OffsetRegionDialog") -> None:
        super().__init__(dialog)
        self._field = TrimValue(dialog, "Distance")

    def label_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Distance", lines=lines)

    def value_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        label = self.label_line(lines=source)
        return self._value_line(label, lines=source, numeric=True)

    def distance(self) -> float | None:
        """Read the dialog ``Offset > Distance`` value in mm."""
        return self._field.value()

    def set_distance(self, value: float | int | str, *,
                     settle: float = 0.4) -> None:
        """Type a Distance value and commit it with Enter."""
        lines = self.lines()
        label = self.label_line(lines=lines)
        value_line = self._value_line(label, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            # Numeric field of the docked dialog (1832x1026 calibration).
            x, y = self.window.rect.x + 180, self._row_y(label)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)

    def clear_distance(self) -> None:
        """Click the square ``X`` immediately left of the Distance field."""
        lines = self.lines()
        label = self.label_line(lines=lines)
        clears = [item for item in self._same_row(label, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")
                  and item.x > label.x + 40]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        else:
            value_line = self._value_line(label, lines=lines, numeric=True)
            if value_line is not None:
                x = int(value_line.x) - 32
            else:
                x = int(label.x) + 133
            self.op.click(x, self._row_y(label))
        self.op.wait(0.6)

    # --------------------------------------------------------------- HUD
    def _hud_lines(self) -> list["OcrLine"]:
        main = self.op.focus()
        rect = self.dialog.window.rect
        return [item for item in self.op.ocr(full_screen=True)
                if "distance" in _label_key(item.text)
                and _outside(item, rect)
                and item.y > main.rect.y + 110
                and item.y < main.rect.y + main.rect.height - 80]

    def hud_line(self) -> "OcrLine | None":
        matches = self._hud_lines()
        if not matches:
            return None
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def hud_visible(self) -> bool:
        return self.hud_line() is not None

    def hud_distance(self) -> float | None:
        """Read the viewport HUD ``Distance 10`` input (once a face is picked)."""
        line = self.hud_line()
        if line is None:
            return None
        value = _first_number(line.text)
        if value is not None:
            return value
        main = self.op.focus()
        rect = self.dialog.window.rect
        same = [item for item in self.op.ocr(full_screen=True)
                if abs(item.y - line.y) <= 10
                and item.x > line.x + line.width - 2
                and _first_number(item.text) is not None
                and _outside(item, rect)
                and item.y > main.rect.y + 110]
        if not same:
            return None
        same.sort(key=lambda item: item.x)
        return _first_number(same[0].text)

    def set_hud_distance(self, value: float | int | str, *,
                         settle: float = 0.4) -> None:
        """Type into the viewport HUD ``Distance`` input."""
        lines = self._hud_lines()
        if not lines:
            raise LookupError("Offset Region viewport Distance HUD is not "
                              "visible (pick a face first)")
        line = sorted(lines, key=lambda item: (item.y, item.x))[0]
        numeric = [item for item in lines
                   if abs(item.y - line.y) <= 10
                   and item.x > line.x + line.width - 2
                   and _first_number(item.text) is not None]
        if numeric:
            numeric.sort(key=lambda item: item.x)
            x, y = int(numeric[0].center[0]), int(numeric[0].center[1])
        elif _first_number(line.text) is not None:
            # The HUD OCR merges "Distance" and the value into one line; the
            # editable number is at its right end.
            x = int(line.x + line.width - 12)
            y = self._row_y(line)
        else:
            x = int(line.x + 80)
            y = self._row_y(line)
        main = self.op.focus()
        main.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)


class OffsetRegionSettings(_TrimPart):
    """The collapsible ``Settings`` group with ``Overflow Behavior``."""

    def __init__(self, dialog: "OffsetRegionDialog") -> None:
        super().__init__(dialog)
        self.fold = OffsetRegionFold(dialog, "Settings")
        self.overflow_choice = TrimChoice(
            dialog, "Overflow Behavior", OFFSET_OVERFLOW_BEHAVIORS,
            y_span=200)

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.fold.header(lines=lines)

    def available(self) -> bool:
        try:
            self.fold.header()
            return True
        except LookupError:
            return False

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def toggle(self) -> None:
        self.fold.toggle()

    def overflow(self) -> str | None:
        """Read ``Settings > Overflow Behavior`` (expands the group)."""
        self.expand()
        value = self.overflow_choice.mode()
        if value is None:
            # The group may have just repainted; try one more OCR pass
            # without clicking the header again.
            self.op.wait(0.4)
            value = self.overflow_choice.mode()
        return value

    def set_overflow(self, name: str) -> None:
        """Choose an ``Overflow Behavior`` value (expands the group)."""
        match = _canonical(name, OFFSET_OVERFLOW_BEHAVIORS)
        if match is None:
            raise ValueError("unknown Overflow Behavior value: %r" % name)
        self.expand()
        self.overflow_choice.set_mode(match)


class OffsetRegionPreview(_TrimPart):
    """The ``Preview`` checkbox and the ``Show Result`` button.

    The object is callable: ``dlg.preview()`` returns the Preview label text
    when the row is present and ``None`` otherwise.
    """

    def __init__(self, dialog: "OffsetRegionDialog") -> None:
        super().__init__(dialog)
        self.check = TrimCheck(dialog, "Preview")

    def exists(self) -> bool:
        try:
            self.find("Preview")
            return True
        except LookupError:
            return False

    available = exists

    def text(self) -> str | None:
        try:
            return _strip_icon(self.find("Preview").text)
        except LookupError:
            return None

    label = text

    def checked(self) -> bool:
        return self.check.checked()

    def set_checked(self, state: bool) -> bool:
        self.check.set_checked(bool(state))
        return self.check.checked()

    def toggle(self) -> None:
        self.check.toggle()

    toggle_preview = toggle

    def show_result_exists(self) -> bool:
        try:
            self.find("Show Result")
            return True
        except LookupError:
            return False

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def __call__(self) -> str | None:
        return self.text()


class OffsetRegionFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _click_and_wait(self, label: str, *, closes: bool,
                        timeout: float = 60.0) -> "OcrLine":
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + timeout
        saw_progress = False
        while time.time() < deadline:
            titles = {w.title.strip() for w in windows()
                      if w.process == "ugraf.exe"}
            if "Work in Progress" in titles:
                saw_progress = True
            if closes and OFFSET_REGION_TITLE not in titles:
                self.op.wait(0.6)
                return line
            if (not closes and OFFSET_REGION_TITLE in titles
                    and not saw_progress):
                # Apply without a busy window: assume the update completed.
                self.op.wait(0.8)
                return line
            if saw_progress and "Work in Progress" not in titles:
                self.op.wait(0.6)
                return line
            self.op.wait(0.4)
        if closes:
            raise RuntimeError(
                "Offset Region OK did not finish; windows: %s"
                % sorted(w.title for w in windows()
                         if w.process == "ugraf.exe"))
        return line

    def ok(self, *, timeout: float = 60.0) -> None:
        self._click_and_wait("OK", closes=True, timeout=timeout)

    def apply(self, *, timeout: float = 60.0) -> None:
        self._click_and_wait("Apply", closes=False, timeout=timeout)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe"
                       and w.title.strip() == OFFSET_REGION_TITLE
                       for w in windows()):
                self.op.wait(0.5)
                return
            self.op.wait(0.3)
        raise RuntimeError("Offset Region Cancel did not close the dialog")


class OffsetRegionFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class OffsetRegionDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Help and Close icons."""

    def open_menu(self) -> OffsetRegionMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        lines: list["OcrLine"] = []
        labels: list[str] = []
        seen: set[str] = set()
        for item in sorted(full, key=lambda i: (i.y, i.x)):
            if not (window.rect.x - 80 <= item.x
                    <= window.rect.x + 260):
                continue
            if not (window.rect.y + 18 <= item.y
                    <= window.rect.y + 420):
                continue
            canonical = normalize_gear_item(item.text)
            if canonical is None or canonical in seen:
                continue
            seen.add(canonical)
            lines.append(item)
            labels.append(canonical)
        if not lines:
            raise LookupError("Offset Region Dialog Options menu did not open")
        return OffsetRegionMenu(self.dialog, window.rect.y, lines, point,
                                labels=labels)

    def gear_menu(self) -> list[str]:
        """Open the gear menu and return its canonical items."""
        return list(self.open_menu().labels)

    _menu = gear_menu

    def style(self) -> str:
        """``More`` when the Settings group is expanded, else ``Less``."""
        self._rebind()
        try:
            return "More" if self.dialog.settings.expanded() else "Less"
        except LookupError:
            return "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(style, ("Less", "More"))
        if match is None:
            raise ValueError("unknown Offset Region dialog style: %r" % style)
        menu = self.open_menu()
        menu.choose_canonical("Dialog Options (%s)" % match)
        self.op.wait(0.8)
        self.dialog.refresh()

    def toggle_less_more(self) -> str:
        """Switch between ``Dialog Options (Less)`` and ``(More)``."""
        target = "Less" if self.style() == "More" else "More"
        self.set_style(target)
        return target

    def toggle_collapsed_groups(self) -> None:
        """NX 2606 has no Hide/Show Collapsed Groups on this gear menu."""
        raise NotImplementedError(
            "NX 2606 Offset Region has no Hide/Show Collapsed Groups item")

    def save_favorite(self) -> OffsetRegionFavoriteDialog | None:
        self.open_menu().choose_canonical("Save Favorite")
        self.op.wait(1.0)
        try:
            win = self.op.find_window(
                OffsetRegionFavoriteDialog.TITLE, exact=True, timeout=1.0)
        except LookupError:
            return None
        return OffsetRegionFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> OffsetRegionFavoriteDialog:
        self.open_menu().choose_canonical("Save Favorite As...")
        win = self.op.find_window(OffsetRegionFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return OffsetRegionFavoriteDialog(self.dialog, win)

    def collapse_dialog(self) -> None:
        self.open_menu().choose_canonical("Collapse Dialog")
        self.op.wait(0.6)

    collapse = collapse_dialog

    def expand_dialog(self) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    expand = expand_dialog

    def toggle_dialog(self) -> None:
        if self.collapsed():
            self.expand_dialog()
        else:
            self.collapse_dialog()

    def reset(self) -> None:
        self.open_menu().choose_canonical("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose_canonical("Help (F1)")
        self.op.wait(1.5)


class OffsetRegionDialog:
    """The whole NX Offset Region dialog and its group objects."""

    TITLE = OFFSET_REGION_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = OffsetRegionSelection(self)
        self.face_finder = OffsetRegionFaceFinder(self)
        self.offset = OffsetRegionOffset(self)
        self.settings = OffsetRegionSettings(self)
        self.preview = OffsetRegionPreview(self)
        self.footer = OffsetRegionFooter(self)
        self.dialog_options = OffsetRegionDialogOptions(self)
        self.hud = self.face.hud

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _dialog_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == OFFSET_REGION_TITLE), None)

    @classmethod
    def _wait(cls, op: "NXOperator", timeout: float) -> Window | None:
        deadline = time.time() + timeout
        while True:
            window = cls._dialog_window()
            if window is not None:
                return window
            if time.time() >= deadline:
                return None
            op.wait(0.25)

    @staticmethod
    def _clear_title_search(op: "NXOperator", main: Window) -> None:
        """Clear the NX title-bar search text that swallows the first click."""
        try:
            op.click(main.rect.x + main.rect.width - 330,
                     main.rect.y + 16)
            op.wait(0.25)
            for key in ("home", "shift+end", "delete"):
                op.chord(key)
                op.wait(0.04)
            op.chord("esc")
            op.wait(0.35)
        except Exception:
            pass

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0) -> "OffsetRegionDialog":
        """Return the open Offset Region dialog, opening the command if needed."""
        existing = cls._dialog_window()
        if existing is None:
            main = op.focus()
            op.wait(0.25)
            cls._clear_title_search(op, main)
            hits = []
            try:
                screen_lines = op.ocr(full_screen=True)
            except Exception:
                screen_lines = []

            def offset_hits(lines):
                found = [item for item in lines
                         if _label_key(item.text) == "offset"
                         and main.rect.y + 40 <= item.y < main.rect.y + 120
                         and main.rect.x <= item.x
                         <= main.rect.x + main.rect.width]
                found.sort(key=lambda item: (item.y, item.x))
                return found

            hits = offset_hits(screen_lines)
            if not hits:
                # Another ribbon tab may be active; activate Home and retry.
                home = [item for item in screen_lines
                        if _label_key(item.text) == "home"
                        and main.rect.y + 30 <= item.y <= main.rect.y + 90]
                if home:
                    home.sort(key=lambda item: (item.y, item.x))
                    op.click(int(home[0].center[0]),
                             int(home[0].center[1]))
                    op.wait(0.7)
                    try:
                        screen_lines = op.ocr(full_screen=True)
                    except Exception:
                        screen_lines = []
                    hits = offset_hits(screen_lines)
            hits.sort(key=lambda item: (item.y, item.x))
            clicked = False
            if hits:
                try:
                    op.click(int(hits[0].center[0]),
                             int(hits[0].center[1]))
                    clicked = True
                except Exception:
                    clicked = False
            if clicked:
                existing = cls._wait(op, max(6.0, min(timeout, 10.0)))
            if existing is None:
                # Fallback: the Ctrl+Space command search.
                try:
                    op.invoke_search_command("Offset Region")
                except Exception:
                    pass
                existing = cls._wait(op, timeout)
            if existing is None:
                raise RuntimeError("Offset Region dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return self._dialog_window() is not None

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True,
                                          timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        """OCR the dialog, retrying while NX has not painted it into GDI."""
        lines: list["OcrLine"] = []
        for _attempt in range(8):
            self.refresh()
            try:
                lines = list(self.op.ocr(window=self.window))
            except Exception:
                lines = []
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
            raise LookupError("Offset Region label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> OffsetRegionMenu:
        return self.dialog_options.open_menu()

    def gear_menu(self) -> list[str]:
        return self.dialog_options.gear_menu()

    def style(self) -> str:
        return self.dialog_options.style()

    def set_style(self, style: str) -> None:
        self.dialog_options.set_style(style)

    def toggle_less_more(self) -> str:
        return self.dialog_options.toggle_less_more()

    def save_favorite(self) -> OffsetRegionFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> OffsetRegionFavoriteDialog:
        return self.dialog_options.save_favorite_as()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse_dialog()

    def expand_dialog(self) -> None:
        self.dialog_options.expand_dialog()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    def help_titlebar(self) -> None:
        """Click the title-bar question mark (Help)."""
        self.dialog_options.help_titlebar()

    def close_titlebar(self) -> None:
        """Click the title-bar close ``X``."""
        self.dialog_options.close_titlebar()

    # -------------------------------------------------------------- helpers
    def select_face(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.face.select_at(x, y, settle=settle)

    def clear_selection(self) -> None:
        self.face.clear()

    def rule(self) -> str | None:
        return self.face.rule()

    def open_rule_menu(self) -> list[str]:
        return self.face.open_rule_menu()

    def set_rule(self, name: str) -> str:
        return self.face.set_rule(name)

    def options(self) -> "OffsetRegionOptions":
        return self.face.options()

    def distance(self) -> float | None:
        return self.offset.distance()

    def set_distance(self, value: float | int | str, *,
                     settle: float = 0.4) -> None:
        self.offset.set_distance(value, settle=settle)

    def clear_distance(self) -> None:
        self.offset.clear_distance()

    def hud_distance(self) -> float | None:
        return self.offset.hud_distance()

    def set_hud_distance(self, value: float | int | str, *,
                         settle: float = 0.4) -> None:
        self.offset.set_hud_distance(value, settle=settle)

    def overflow(self) -> str | None:
        return self.settings.overflow()

    def set_overflow(self, name: str) -> None:
        self.settings.set_overflow(name)

    def preview_text(self) -> str | None:
        return self.preview.text()

    def preview_enabled(self) -> bool:
        return self.preview.checked()

    def toggle_preview(self) -> None:
        self.preview.toggle()

    def set_preview(self, state: bool) -> bool:
        return self.preview.set_checked(state)

    def show_result(self) -> None:
        self.preview.show_result()

    def ok(self, *, timeout: float = 60.0) -> None:
        self.footer.ok(timeout=timeout)

    def apply(self, *, timeout: float = 60.0) -> None:
        self.footer.apply(timeout=timeout)

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
