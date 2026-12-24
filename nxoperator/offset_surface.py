"""Objects for the NX 2606 **Offset Surface** dialog.

The command is opened from Surface > Base > Offset Surface, or from the
command search (Ctrl+Space, ``Offset Surface``).  The module wraps the dialog
as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    off = op.open_offset_surface()
    off.face.set_rule("Single Face")      # Single / Tangent / Adjacent / Body / Region
    off.face.select_at(950, 530)          # pick the source face
    off.face.accept_pick()                # MB2 completes the current set
    off.offset.set(10)                    # current set Offset n (mm)
    off.offset.reverse_direction()
    off.add_new_set()                     # second offset set
    off.feature.set_output("One Feature for Each Face")
    off.feature.set_normals("From Interior Point")
    off.partial.expand()
    off.partial.enable_partial.set_checked(True)
    off.settings.expand()
    off.settings.tolerance.set(0.01)
    off.footer.show_result()
    off.footer.apply()
    off.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Offset Surface``.

* **Face** - ``Select Face (n)`` with the viewport rule HUD
  (``Single Face`` / ``Tangent Faces`` / ``Adjacent Faces`` / ``Body Faces`` /
  ``Region Faces``).  MB2 completes the current set.
* **Offset 1..N** - one offset value per set; ``Reverse Direction`` flips it.
* **Add New Set** / **List** - multiple offset sets with independent faces and
  distances; List rows have a remove ``X``.
* **Feature** - ``Output`` (One Feature for All / One Feature for Each Face /
  One Feature for All Faces) and, for per-face output, ``Face Normals``
  (Use Existing / From Interior Point).
* **Partial Result** - Enable Partial Offset, Dynamically Update Exclusion
  List, Maximum Objects to Exclude, Remove Problem Vertices Locally, Sphere
  Tool Radius.
* **Settings** - Tangent Edges and Tolerance.
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu, Reset, Help and Close.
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
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "OFFSET_NORMALS",
    "OFFSET_OUTPUTS",
    "OFFSET_RULES",
    "OFFSET_TANGENT_EDGES",
    "OFFSET_GEAR_ITEMS",
    "OffsetSurfaceDialog",
    "OffsetSurfaceSelection",
    "OffsetSurfaceHud",
    "OffsetSurfaceValue",
    "OffsetSurfaceFeature",
    "OffsetSurfacePartial",
    "OffsetSurfaceSettings",
    "OffsetSurfaceFooter",
    "OffsetSurfaceFold",
    "OffsetSurfaceMenu",
    "OffsetSurfaceDialogOptions",
    "OffsetSurfaceChoice",
    "OffsetSurfaceSelectionRule",
]

#: Selection rules shown by the viewport HUD dropdown.
OFFSET_RULES = ("Single Face", "Tangent Faces", "Adjacent Faces",
                "Body Faces", "Region Faces")

#: Feature > Output dropdown values.
OFFSET_OUTPUTS = ("One Feature for All", "One Feature for Each Face",
                  "One Feature for All Faces")

#: Feature > Face Normals dropdown values (per-face output only).
OFFSET_NORMALS = ("Use Existing", "From Interior Point")

#: Settings > Tangent Edges dropdown values.
OFFSET_TANGENT_EDGES = ("Do Not Add Shelf Face",
                        "Add Shelf Face at Tangent Edge")
#: The items of the title-bar gear menu, in NX 2606 order.
OFFSET_GEAR_ITEMS = (
    "Offset Surface (Less)",
    "Offset Surface (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)


class OffsetSurfaceMenu(TrimMenu):
    """A popup menu opened from the Offset Surface dialog."""


class OffsetSurfaceChoice(TrimChoice):
    """A dropdown whose OCR label is sometimes clipped (``Ouput``)."""

    def __init__(self, dialog: "OffsetSurfaceDialog", label: str,
                 values: Sequence[str] | None = None,
                 *, aliases: Sequence[str] = ()) -> None:
        super().__init__(dialog, label, values, y_span=420)
        self.aliases = tuple(aliases)

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in (self.label,) + self.aliases}
        matches = [item for item in source
                   if _label_key(item.text) in keys
                   and item.x <= self.window.rect.x + 120]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Offset Surface label %r not found" % self.label)
        return matches[0]

    def open_menu(self) -> OffsetSurfaceMenu:
        lines = self.lines()
        label = self.label_line(lines=lines)
        value = self._value_line(label, lines=lines)
        x = int((value.center[0] if value is not None else label.x + 160))
        y = self._row_y(label)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.2)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in (self.values or ())}
        popup = []
        for item in full:
            if not (self.window.rect.x - 70 <= item.x
                    <= self.window.rect.x + 330):
                continue
            if not (label.y - 10 <= item.y <= label.y + 420):
                continue
            key = _label_key(item.text)
            if key in known or (self.values is None and key):
                if item.y >= label.y + 8 or key != _label_key(label.text):
                    popup.append(item)
        # Never include the currently shown value label row itself.
        popup = [item for item in popup
                 if not (abs(item.y - label.y) <= 6
                         and abs(item.x - x) <= 6)]
        if not popup:
            raise LookupError("Offset Surface %s menu did not open" % self.label)
        return OffsetSurfaceMenu(self.dialog, label.y, popup,
                                 (self.window.rect.x + 14,
                                  self.window.rect.y + 12))


class OffsetSurfaceSelection(TrimSelection):
    """The ``Select Face (n)`` row with its viewport rule HUD."""

    def __init__(self, dialog: "OffsetSurfaceDialog") -> None:
        super().__init__(dialog, "Select Face")
        self.hud = OffsetSurfaceHud(dialog)

    def accept_pick(self) -> int:
        """Middle-click the empty viewport to complete the current set."""
        self.window.focus()
        main = self.op.focus()
        self.op.click(main.rect.x + 700, main.rect.y + 450, button="middle")
        self.op.wait(1.0)
        for _attempt in range(8):
            value = self.count()
            if value == 0:
                break
            self.op.wait(0.4)
        return value

    def clear(self) -> None:
        """Remove the selected faces (deletes the current offset set)."""
        if self.count() == 0:
            return
        try:
            self.dialog.remove_set(0)
        except (LookupError, IndexError):
            pass
        self.op.wait(0.5)
        if self.count() != 0:
            # Last resort: the title-bar Reset clears every selection.
            self.dialog.dialog_options.reset()
        self.dialog.refresh()


class OffsetSurfaceHud:
    """The viewport selection rule (``Single Face`` ...) and its ``...`` options."""

    def __init__(self, dialog: "OffsetSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rule_line(self):
        lines = self.op.ocr(full_screen=True)
        for item in lines:
            if _label_key(item.text) in {_label_key(name) for name in OFFSET_RULES}:
                return item
        return None

    def filter(self) -> str | None:
        line = self._rule_line()
        return line.text.strip() if line is not None else None

    def choose_rule(self, rule: str) -> str:
        canonical = _canonical(rule, OFFSET_RULES)
        if canonical is None:
            raise ValueError("unknown Offset Surface face rule: %r" % rule)
        current = self._rule_line()
        if current is not None and _label_key(current.text) == _label_key(canonical):
            return canonical
        if current is not None:
            self.op.click(current.x + 122, current.y + current.height // 2)
            self.op.wait(0.7)
        else:
            main = self.op.focus()
            self.op.click(main.rect.x + 890, main.rect.y + 232)
            self.op.wait(0.7)
        # The HUD popup is a fixed 5-row list; OCR does not always see the
        # popup, so click the row by index inside the open list.
        index = list(OFFSET_RULES).index(canonical)
        # Menu rows are laid out on the 1832x1026 desktop, not relative to
        # the client window origin.
        self.op.click(900, 247 + index * 22)
        self.op.wait(0.6)
        self.dialog.refresh()
        return canonical


class OffsetSurfaceSelectionRule:
    """Back-compat alias object for the HUD rule (``dialog.face.rule``)."""

    def __init__(self, dialog: "OffsetSurfaceDialog") -> None:
        self.dialog = dialog
        self.hud = dialog.face.hud

    def __call__(self) -> str | None:
        return self.hud.filter()

    def set(self, rule: str) -> str:
        return self.hud.choose_rule(rule)


class OffsetSurfaceValue(_TrimPart):
    """The current set distance row (``Offset 1`` / ``Offset 2`` ...)."""

    _PATTERN = re.compile(r"^Offset\s+\d+$", re.IGNORECASE)

    def row_line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.lines() if lines is None else list(lines)
        candidates = [item for item in source
                      if self._PATTERN.match(item.text.strip())
                      and item.x <= self.window.rect.x + 80]
        candidates.sort(key=lambda item: (item.y, item.x))
        if not candidates:
            raise LookupError("Offset Surface distance row not found")
        return candidates[0]

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        return self.row_line(lines=lines)

    def value(self) -> float | None:
        lines = self.lines()
        row = self.row_line(lines=lines)
        value = self._value_line(row, lines=lines, numeric=True)
        if value is None:
            return None
        return _first_number(value.text)

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        row = self.row_line(lines=lines)
        value_line = self._value_line(row, lines=lines, numeric=True)
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x, y = int(row.x + 160), self._row_y(row)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)

    def reverse_direction(self) -> None:
        lines = self.lines()
        row = self.find("Reverse Direction", lines=lines)
        self.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.6)


class OffsetSurfaceFold(TrimFold):
    """A collapsible group with an explicit set of child labels."""

    def __init__(self, dialog: "OffsetSurfaceDialog", label: str,
                 children: Sequence[str]) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(item.y > header.y and item.y <= header.y + 260
                   and any(_label_key(item.text).startswith(key)
                           for key in keys)
                   and abs(item.x - header.x) < 160
                   for item in lines)


class OffsetSurfaceFeature:
    """The ``Feature`` group: Output and (per-face output) Face Normals."""

    def __init__(self, dialog: "OffsetSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = OffsetSurfaceFold(
            dialog, "Feature",
            ("Ouput", "Output", "Face Normals"))
        self.output = OffsetSurfaceChoice(dialog, "Output", OFFSET_OUTPUTS,
                                          aliases=("Ouput",))
        self.normals = OffsetSurfaceChoice(dialog, "Face Normals",
                                           OFFSET_NORMALS)

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def output_value(self) -> str | None:
        self.fold.expand()
        return self.output.mode()

    def set_output(self, name: str) -> None:
        self.fold.expand()
        self.output.set_mode(name)

    def normals_value(self) -> str | None:
        self.fold.expand()
        try:
            return self.normals.mode()
        except LookupError:
            return None

    def set_normals(self, name: str) -> None:
        self.fold.expand()
        self.normals.set_mode(name)


class OffsetSurfacePartial:
    """The ``Partial Result`` group (enabled for One Feature for All)."""

    def __init__(self, dialog: "OffsetSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = OffsetSurfaceFold(
            dialog, "Partial Result",
            ("Enable Partial Offset", "Dynamically Update Exclusion List",
             "Maximum Objects to Exclude", "Remove Problem Vertices Locally",
             "Sphere Tool Radius"))
        self.enable_partial = TrimCheck(dialog, "Enable Partial Offset")
        self.dynamic_update = TrimCheck(
            dialog, "Dynamically Update Exclusion List")
        self.remove_problem_vertices = TrimCheck(
            dialog, "Remove Problem Vertices Locally")
        self.maximum_objects = TrimValue(
            dialog, "Maximum Objects to Exclude")
        self.sphere_radius = TrimValue(dialog, "Sphere Tool Radius")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def exists(self) -> bool:
        try:
            self.fold.header()
            return True
        except LookupError:
            return False

    def values(self) -> dict:
        self.fold.expand()
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None
        return {
            "enable_partial": safe(self.enable_partial.checked),
            "dynamic_update": safe(self.dynamic_update.checked),
            "remove_problem_vertices": safe(self.remove_problem_vertices.checked),
            "maximum_objects": safe(self.maximum_objects.value),
            "sphere_radius": safe(self.sphere_radius.value),
        }


class OffsetSurfaceSettings:
    """The ``Settings`` group: Tangent Edges and Tolerance."""

    def __init__(self, dialog: "OffsetSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = OffsetSurfaceFold(dialog, "Settings",
                                      ("Tangent Edges", "Tolerance"))
        self.tangent_edges = OffsetSurfaceChoice(dialog, "Tangent Edges")
        self.tolerance = TrimValue(dialog, "Tolerance")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def tangent_edge_mode(self) -> str | None:
        raw = self.tangent_edges.value()
        if raw is None:
            return None
        if raw.lower().startswith("donot") or raw.lower().startswith("do not"):
            return OFFSET_TANGENT_EDGES[0]
        if raw.lower().startswith("add shelf face"):
            return OFFSET_TANGENT_EDGES[1]
        return raw

    def set_tangent_edges(self, name: str) -> None:
        self.fold.expand()
        self.tangent_edges.set_mode(name)

    def tolerance_value(self) -> float | None:
        return self.tolerance.value()

    def set_tolerance(self, value: float | int | str) -> None:
        self.fold.expand()
        self.tolerance.set(value)


class OffsetSurfaceFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""


class OffsetSurfaceDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Reset / Help / Close icons."""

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
        known = {_label_key(name) for name in OFFSET_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 320
                 and window.rect.y + 20 <= item.y <= window.rect.y + 420
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Offset Surface Dialog Options menu did not open")
        return OffsetSurfaceMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Offset Surface dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Offset Surface (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()

    def save_favorite_as(self):
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window("Save Favorite As", exact=True, timeout=3.0)
        return win


class OffsetSurfaceDialog:
    """The whole NX Offset Surface dialog and its group objects."""

    TITLE = "Offset Surface"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = OffsetSurfaceSelection(self)
        self.rule = OffsetSurfaceSelectionRule(self)
        self.offset = OffsetSurfaceValue(self)
        self.feature = OffsetSurfaceFeature(self)
        self.partial = OffsetSurfacePartial(self)
        self.settings = OffsetSurfaceSettings(self)
        self.footer = OffsetSurfaceFooter(self)
        self.dialog_options = OffsetSurfaceDialogOptions(self)
        self.list = OffsetSurfaceFold(
            self, "List",
            ("Offset", "New", "Add New Set"))

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "OffsetSurfaceDialog":
        """Return the open Offset Surface dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for query in ("Offset Surface", "Offset surface"):
                try:
                    op.invoke_search_command(query)
                except Exception:
                    continue
                deadline = time.time() + max(timeout, 5.0)
                while time.time() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.25)
                if existing is not None:
                    break
            if existing is None:
                raise RuntimeError("Offset Surface dialog did not appear")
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

    def add_new_set(self) -> None:
        line = self.find("Add New Set")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)

    # ------------------------------------------------------------- list rows
    @staticmethod
    def _is_list_row(text: str) -> bool:
        raw = text.strip()
        if not raw:
            return False
        return bool(re.match(r"^(Offset\s*\d+|New)\b", raw, re.IGNORECASE)) \
            or bool(re.search(r"\bp\d+\s*=", raw))

    def set_count(self) -> int:
        self.list.expand()
        lines = self.read_lines()
        header = self.list.header(lines=lines)
        rows = [item for item in lines
                if item.y > header.y + 8
                and self._is_list_row(item.text)
                and not re.match(r"^Offset\s+\d+$", item.text.strip())]
        # Group entries inside the List band (until the next group header).
        later = [item.y for item in lines
                 if item.y > header.y + 8 and not self._is_list_row(item.text)
                 and _label_key(item.text) in
                 {"feature", "partialresult", "settings", "preview", "showresult"}]
        bottom = min(later) if later else header.y + 300
        rows = [item for item in rows if item.y < bottom]
        return len(rows)

    def remove_set(self, index: int = 0) -> None:
        self.list.expand()
        lines = self.read_lines()
        header = self.list.header(lines=lines)
        rows = [item for item in lines
                if item.y > header.y + 8 and self._is_list_row(item.text)
                and not re.match(r"^Offset\s+\d+$", item.text.strip())]
        later = [item.y for item in lines
                 if item.y > header.y + 8 and not self._is_list_row(item.text)
                 and _label_key(item.text) in
                 {"feature", "partialresult", "settings", "preview", "showresult"}]
        bottom = min(later) if later else header.y + 300
        rows = sorted([item for item in rows if item.y < bottom],
                      key=lambda item: item.y)
        if index >= len(rows):
            raise IndexError("Offset Surface set %d not found (have %d)"
                             % (index, len(rows)))
        row = rows[index]
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 36,
                      row.y + max(4, row.height // 2))
        self.op.wait(0.8)

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Offset Surface label %r not found" % needle)
        return matches[index]
