"""Objects for the NX 2606 **Draft Body** dialog (Base > Draft Body).

The command is reached through the Ctrl+Space command search (``Draft Body``).
On the 1832 x 1026 English NX 2606 UI the docked dialog is 322 px wide at the
right edge and starts at about 555 px high::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_draft_body()
    dlg.type.set("Face")                              # Edge / Face
    dlg.parting.use_drafted_body.set_checked(False)
    dlg.parting.object.select_at(620, 250)           # datum plane / sheet / face
    dlg.draw_direction.set_axis("ZC-axis")           # full Vector dialog
    dlg.face.set_rule("Body Faces")
    dlg.face.select_at(850, 650)
    dlg.angle.set(10)
    dlg.match.set_match_type("To Isocline")          # None / To Isocline / Tangent to Face
    dlg.match.set_repair("With Fillet")               # None / With Fillet / With Lines and Fillet
    dlg.match.fillet_radius.set(2.5)
    dlg.move_faces.expand()
    dlg.move_faces.selection.select_at(900, 700)
    dlg.settings.expand()
    dlg.settings.method.set("True Draft")             # Isocline Draft / True Draft
    dlg.settings.tolerance.set(0.01)
    dlg.preview.set_checked(True)
    dlg.footer.show_result()
    dlg.footer.apply()
    dlg.footer.cancel()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Groups and controls observed on NX 2606 (English UI):

* **Type** - top dropdown with ``Edge`` and ``Face`` (plus ``Show Shortcuts``).
  ``Face`` drafts selected faces; ``Edge`` drafts the faces inferred from
  selected stationary edges.  The two types expose different groups.
* **Parting Object** - ``Use Drafted Body as Parting Object`` checkbox (when
  on, the parting row is hidden) and the ``Select Parting Object (n)`` row
  (datum plane, sheet body or planar face).  The picker is activated by the
  active row and committed by clicking another dialog control.
* **Draw Direction** - ``Specify Vector`` row.  Clicking its text starts
  viewport inference; the row icons open the standard inline ``Vector``
  dialog (15 types, including the six signed axes), the quick palette, or
  clear the vector.  The Vector dialog replaces Draft Body while open.
* **Face** (Face type) - ``Select Face (n)`` row, seven HUD rules (Single
  Face, Adjacent Faces, Tangent Faces, Feature Faces, Body Faces, Region
  Faces, Tangent Region Faces), the HUD ellipsis Options window (Chain
  Between, Tangent Angle (Degrees) 0.5000, Close) and the Selection Scene
  Bar menu (Selection Group, Reset Scene Bar, Customize... Ctrl+1).
* **Stationary Edges** (Edge type) - Location list (Above and Below, Above
  Parting Only, Below Parting Only), ``Select Edges above Parting (n)`` and
  ``Select Edges below Parting (n)``.
* **Draft Angle** - collapsible group with the ``Angle`` value in degrees
  (default 10).  Its drop-down is the standard NX value menu (Measure,
  Formula, f(x) Function, Extended Text, Reference, recent values, Make
  Constant).
* **Match Faces at Parting Object** - accordion with ``Match Type``
  (Face: None / To Isocline / Tangent to Face; Edge: None / From Edges).
  With None, ``Extreme Face Point Overrides Stationary`` is offered.  With a
  matching type, ``Match Scope`` (All / All but Selected) and ``Repair
  Parting Edges`` (None / With Fillet / With Lines and Fillet) appear;
  choosing a fillet repair adds ``Fillet Radius`` (2.5 mm).
* **Faces / Edges to Move to Drafted Face** - accordions that reveal
  ``Select Face (n)`` (Face type) or ``Select Edge (n)`` (Edge type).
* **Settings** - collapsible group with ``Draft Method`` (Isocline Draft /
  True Draft) and ``Tolerance`` (0.010 mm default on this machine).
* **Preview / Show Result** - Preview checkbox and Show Result button.
* **Footer** - OK, Apply, Cancel.  Apply commits a ``Draft Body (n)``
  feature and keeps the dialog open; Cancel closes it.  Errors such as
  ``Cannot draft a face from a reference edge.`` and ``A drafted face does
  not intersect the parting object. The parting object might be too small.``
  appear as modal Draft Body alerts.
* **Title bar** - gear menu with Draft Body (Less)/(More), Hide Collapsed
  Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help
  (F1).  Less hides Match Faces / Faces to Move / Settings, leaving a
  474 px high dialog; More restores the 555 px layout.
"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .cylinder import (
    CYLINDER_VECTOR_QUICK_METHODS,
    _VECTOR_QUICK_ALIASES,
    _quick_key,
)
from .revolve import RevolveVectorDialog
from .trim import (
    TrimChoice,
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimOptionsDialog,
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

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "DRAFT_BODY_TITLE",
    "DRAFT_BODY_TYPES",
    "DRAFT_BODY_FACE_RULES",
    "DRAFT_BODY_MATCH_TYPES",
    "DRAFT_BODY_FACE_MATCH_TYPES",
    "DRAFT_BODY_EDGE_MATCH_TYPES",
    "DRAFT_BODY_MATCH_SCOPES",
    "DRAFT_BODY_REPAIR_OPTIONS",
    "DRAFT_BODY_LOCATIONS",
    "DRAFT_BODY_DRAFT_METHODS",
    "DRAFT_BODY_VECTOR_TYPES",
    "DRAFT_BODY_GEAR_ITEMS",
    "DRAFT_BODY_VALUE_MENU",
    "DRAFT_BODY_FOOTER",
    "DRAFT_BODY_HUD_OPTIONS",
    "DRAFT_BODY_SCENE_BAR_ITEMS",
    "DRAFT_BODY_ERRORS",
    "DraftBodyDialog",
    "DraftBodyType",
    "DraftBodySelection",
    "DraftBodyVector",
    "DraftBodyVectorDialog",
    "DraftBodyHud",
    "DraftBodyOptions",
    "DraftBodyParting",
    "DraftBodyStationary",
    "DraftBodyMatch",
    "DraftBodyMove",
    "DraftBodySettings",
    "DraftBodyAngle",
    "DraftBodyDialogOptions",
    "DraftBodyFavoriteDialog",
    "DraftBodyFold",
    "DraftBodyChoice",
    "DraftBodyValue",
    "DraftBodyGapCheck",
]

DRAFT_BODY_TITLE = "Draft Body"
DRAFT_BODY_TYPES = ("Edge", "Face")
DRAFT_BODY_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)
DRAFT_BODY_FACE_MATCH_TYPES = ("None", "To Isocline", "Tangent to Face")
DRAFT_BODY_EDGE_MATCH_TYPES = ("None", "From Edges")
DRAFT_BODY_MATCH_TYPES = ("None", "From Edges", "To Isocline", "Tangent to Face")
DRAFT_BODY_MATCH_SCOPES = ("All", "All but Selected")
DRAFT_BODY_REPAIR_OPTIONS = ("None", "With Fillet", "With Lines and Fillet")
DRAFT_BODY_LOCATIONS = ("Above and Below", "Above Parting Only", "Below Parting Only")
DRAFT_BODY_DRAFT_METHODS = ("Isocline Draft", "True Draft")
DRAFT_BODY_VECTOR_TYPES = (
    "Inferred Vector",
    "Two Points",
    "At Angle to XC",
    "Curve/Axis Vector",
    "On Curve Vector",
    "Face/Plane Normal",
    "XC-axis",
    "YC-axis",
    "ZC-axis",
    "-XC-axis",
    "-YC-axis",
    "-ZC-axis",
    "View Direction",
    "By Coefficients",
    "By Expression",
)
DRAFT_BODY_VECTOR_MENU = DRAFT_BODY_VECTOR_TYPES + ("Show Shortcuts",)
DRAFT_BODY_GEAR_ITEMS = (
    "Draft Body (Less)",
    "Draft Body (More)",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)
DRAFT_BODY_VALUE_MENU = (
    "Measure...",
    "Formula...",
    "f(x) Function...",
    "Extended Text...",
    "Reference",
    "Make Constant",
)
DRAFT_BODY_FOOTER = ("OK", "Apply", "Cancel")
DRAFT_BODY_HUD_OPTIONS = ("Chain Between", "Tangent Angle (Degrees)", "Close")
DRAFT_BODY_SCENE_BAR_ITEMS = (
    "Selection Group",
    "Reset Scene Bar",
    "Customize...",
)
DRAFT_BODY_ERRORS = (
    "Cannot draft a face from a reference edge.",
    "A drafted face does not intersect the parting object. The parting object might be too small.",
    "A reference edge is parallel to the draw direction so the isocline draft method is not possible. Try the true draft method.",
)

_GEAR_KEYS = {
    "DraftBody(Less)": "Draft Body (Less)",
    "DraftBody(More)": "Draft Body (More)",
    "HideCollapsedGroups": "Hide Collapsed Groups",
    "ShowCollapsedGroups": "Show Collapsed Groups",
    "SaveFavorite": "Save Favorite",
    "SaveFavoriteAs": "Save Favorite As...",
    "CollapseDialog": "Collapse Dialog",
    "Reset": "Reset",
    "Help": "Help",
    "Help(F1)": "Help",
}
_ROW_BASE = lambda text: _label_key(text).split("(", 1)[0]  # noqa: E731


def _button_key(text: str) -> str:
    return _menu_key(text).lower()


def _selection_row(line: "OcrLine", wanted: str) -> bool:
    return _ROW_BASE(line.text) == _label_key(wanted)


class DraftBodyMenu(TrimMenu):
    """A popup owned by Draft Body (close by clicking its title bar)."""


class DraftBodyChoice(TrimChoice):
    """A label + value dropdown whose popup is OCRed as a cropped region."""

    def open_menu(self) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        line = self.label_line()
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        rect = self.window.rect
        # Start inside the drop-down column so the left dialog rows do not
        # get OCR-merged with the last popup entry.
        region = (rect.x + 160, line.y + 8, rect.width - 150, self.y_span)
        popup = [item for item in self.op.ocr(region=region)
                 if item.text.strip() and item.y >= line.y + 8]
        if self.values:
            filtered = [item for item in popup
                        if _canonical(item.text.strip(), self.values) is not None]
            if filtered:
                popup = filtered
        if not popup:
            popup = self._popup_lines(line.y, y_span=self.y_span,
                                      x_frac=self.x_frac)
        if not popup:
            raise LookupError("Draft Body menu for %r did not open" % self.label)
        return DraftBodyMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> str:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        if self.mode() != name:
            self.open_menu().choose(name)
            self.op.wait(0.8)
        return name

    set = set_mode


class DraftBodyValue(TrimValue):
    """A numeric field (Angle, Tolerance, Fillet Radius)."""

    def open_value_menu(self) -> TrimMenu:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True) or line
        point = (self.window.rect.x + self.window.rect.width - 24,
                 self._row_y(value_line))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if item.center[0] > self.window.rect.x + 290
                 and value_line.y - 10 <= item.center[1] <= value_line.y + 280
                 and item.text.strip()]
        if not popup:
            raise LookupError("Draft Body %s value menu did not open" % self.label)
        return DraftBodyMenu(self.dialog, value_line.y, popup, point)

    def value_menu(self) -> list[str]:
        menu = self.open_value_menu()
        items = menu.items
        menu.close()
        return items


class DraftBodyAngle(DraftBodyValue):
    """The Draft Angle ``Angle`` value (degrees)."""

    def open_value_menu(self) -> TrimMenu:
        return super().open_value_menu()


class DraftBodyGapCheck(TrimCheck):
    """A checkbox whose OCR label starts far right of the actual box."""

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        return (self.window.rect.x + 29, self._row_y(line))

    def checked(self) -> bool:
        screenshot = getattr(self.op, "screenshot", None)
        if not callable(screenshot):
            return super().checked()
        try:
            line = self.line()
            shot = screenshot(window=self.window)
        except Exception:
            return False
        rect = self.window.rect
        hits = 0
        # Only the white interior (box border is rel. x 15..31, y 108..122
        # on an unchecked row): sampling the border / focus dashes made an
        # unchecked box read as checked and flipped it on.
        for y in range(line.y + 4, line.y + max(5, line.height - 4)):
            for x in range(rect.x + 18, rect.x + 29):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 120 and g < 120 and b < 140:
                    hits += 1
        return hits >= 2


class DraftBodyFold(_TrimPart):
    """A collapsible Draft Body group / accordion header."""

    def __init__(self, dialog: "DraftBodyDialog", label: str,
                 children: Sequence[str] = ()) -> None:
        super().__init__(dialog)
        self.label = label
        self.children = tuple(children)

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, lines=lines, contains=True)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = tuple(_label_key(name) for name in self.children)
        return any(item.y > header.y and item.y <= header.y + 170
                   and any(_label_key(item.text).startswith(key)
                           for key in keys)
                   and abs(item.x - header.x) < 220
                   for item in lines)

    def click(self) -> None:
        line = self.header()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def toggle(self) -> None:
        self.click()

    def expand(self) -> None:
        if not self.expanded():
            self.click()
            self.op.wait(0.3)

    def collapse(self) -> None:
        if self.expanded():
            self.click()
            self.op.wait(0.3)


class DraftBodyFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class DraftBodyDialogOptions(TrimDialogOptions):
    """Title-bar gear menu: styles, favorites, Collapse Dialog, Reset, Help."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup: list["OcrLine"] = []
        seen: set[str] = set()
        for item in sorted(full, key=lambda line: (line.y, line.x)):
            if not (window.rect.x - 60 <= item.x <= window.rect.x + 250):
                continue
            if not (window.rect.y + 18 <= item.y <= window.rect.y + 340):
                continue
            canonical = _GEAR_KEYS.get(_menu_key(item.text))
            if canonical and canonical not in seen:
                seen.add(canonical)
                popup.append(item)
        if not popup:
            raise LookupError("Draft Body gear menu did not open")
        return DraftBodyMenu(self.dialog, window.rect.y, popup, point)

    def items(self) -> list[str]:
        menu = self.open_menu()
        items = list(menu.items)
        menu.close()
        return items

    def style(self) -> str:
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "Less" if "matchfacesatpartingobject" not in keys else "More"

    def set_style(self, style: str) -> str:
        wanted = "Draft Body (%s)" % style.strip().title()
        if wanted not in ("Draft Body (Less)", "Draft Body (More)"):
            raise ValueError("unknown Draft Body dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose(wanted)
        except LookupError:
            # In Less style the gear menu initially shows only a
            # ``Dialog Options`` row; the two styles appear in its hover
            # submenu.  Hovering across the row opens that submenu.
            rect = self.dialog.window.rect
            self.op.move(rect.x + 60, rect.y + 50)
            self.op.wait(0.7)
            self.op.move(rect.x + 90, rect.y + 50)
            self.op.wait(1.3)
            full = self.op.ocr(full_screen=True)
            target = _menu_key(wanted)
            hit = next((item for item in full
                        if _menu_key(item.text) == target
                        and rect.x - 20 <= item.center[0] <= rect.x + 260
                        and rect.y + 20 <= item.center[1] <= rect.y + 100), None)
            if hit is None:
                raise
            self.op.click(*hit.center)
        self.op.wait(0.9)
        self.dialog.refresh()
        return style.strip().title()

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = {_menu_key(item): item for item in menu.items}
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                self.op.wait(0.8)
                self.dialog.refresh()
                return
        menu.close()

    def save_favorite_as(self) -> DraftBodyFavoriteDialog:
        self.open_menu().choose("Save Favorite As...")
        win = self.op.find_window(DraftBodyFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return DraftBodyFavoriteDialog(self.dialog, win)


class DraftBodyOptions(TrimOptionsDialog):
    """The HUD ``...`` Options window (Tangent Angle (Degrees) / Close)."""

    TITLE = "Options"

    def lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(6):
            lines = self.op.ocr(window=self.window)
            if any("tangentangle" in _label_key(item.text) for item in lines):
                return lines
            self.op.wait(0.35)
        return lines

    def close(self) -> None:
        self.window.focus()
        rect = self.window.rect
        # The bottom Close button (rel. 272, 98 on the 322 x 126 window) is
        # safer than OCR: after editing Tangent Angle the field keeps focus
        # and the OCR lines can be stale.  The title-bar X would close the
        # whole command instead of returning to Draft Body.
        self.op.click(rect.x + rect.width - 50, rect.y + rect.height - 28)
        deadline = time.time() + 8.0
        while time.time() < deadline:
            if DraftBodyDialog._dialog_window() is not None:
                break
            self.op.wait(0.25)
        self.op.wait(0.4)
        self.hud.dialog.refresh()


class DraftBodyVectorDialog(RevolveVectorDialog):
    """The inline **Vector** window opened from the Draw Direction row."""

    TITLE = "Vector"

    def type(self) -> str:
        for line in sorted(self.lines(), key=lambda item: (item.y, item.x)):
            if line.y <= self.window.rect.y + 22:
                continue
            text = line.text.strip()
            if not text:
                continue
            if "shortcut" in _label_key(text):
                return text
            canonical = _canonical(text, DRAFT_BODY_VECTOR_TYPES)
            if canonical is not None:
                return canonical
            key = _label_key(text)
            for value in DRAFT_BODY_VECTOR_TYPES:
                if key.endswith(_label_key(value)):
                    return value
            return text
        return ""

    def open_type_menu(self) -> TrimMenu:
        point = (self.window.rect.x + 150, self.window.rect.y + 49)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        region = (self.window.rect.x - 20, self.window.rect.y + 55,
                  self.window.rect.width + 60, 380)
        popup = [item for item in self.op.ocr(region=region)
                 if item.text.strip()
                 and (_canonical(item.text, DRAFT_BODY_VECTOR_TYPES) is not None
                      or "shortcuts" in _label_key(item.text))]
        if not popup:
            raise LookupError("Draft Body Vector type menu did not open")
        return DraftBodyMenu(self.dialog, self.window.rect.y + 49, popup, point)

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), DRAFT_BODY_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown Draft Body vector type: %r" % name)
        if self.type() != canonical:
            self.open_type_menu().choose(canonical)
            self.op.wait(0.8)
            self.refresh()
        return canonical

    set = set_type
    set_mode = set_type

    def _wait_for_body(self) -> None:
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if DraftBodyDialog._dialog_window() is not None:
                break
            self.op.wait(0.25)
        # The docked Draft Body window is re-created after the inline Vector
        # dialog closes; its rows paint a couple of seconds after the HWND
        # appears (observed with OCR on NX 2606).
        self.op.wait(2.5)
        self.dialog.refresh()

    def ok(self) -> None:
        self.refresh()
        line = self.find("OK")
        self.op.click(*line.center)
        self._wait_for_body()

    def cancel(self) -> None:
        self.refresh()
        line = self.find("Cancel")
        self.op.click(*line.center)
        self._wait_for_body()

    def set_axis(self, name: str) -> str:
        canonical = self.set_type(name)
        self.ok()
        return canonical


class DraftBodyVector(_TrimPart):
    """The ``Specify Vector`` row of Draw Direction."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Vector", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def open_dialog(self) -> DraftBodyVectorDialog:
        """Open the inline Vector dialog (replaces the Draft Body window)."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      line.y + max(4, line.height // 2))
        deadline = time.time() + 8.0
        while time.time() < deadline:
            win = next((w for w in windows()
                        if w.process == "ugraf.exe" and w.title.strip() == "Vector"),
                       None)
            if win is not None:
                return DraftBodyVectorDialog(self.dialog, win)
            self.op.wait(0.25)
        raise RuntimeError("Draft Body: Vector window did not appear")

    def set_axis(self, name: str) -> str:
        return self.open_dialog().set_axis(name)

    def set_zc_axis(self) -> str:
        return self.set_axis("ZC-axis")

    def open_quick_menu(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.9)

    def choose_quick_method(self, method: str) -> str:
        key = _quick_key(method, _VECTOR_QUICK_ALIASES)
        offset = CYLINDER_VECTOR_QUICK_METHODS[key]
        line = self.row()
        self.window.focus()
        arrow_x = self.window.rect.x + self.window.rect.width - 22
        anchor_y = line.y + max(4, line.height // 2)
        self.op.click(arrow_x, anchor_y)
        self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + offset)
        self.op.wait(0.8)
        return key

    def clear(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 103,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.6)


class DraftBodySelection(TrimSelection):
    """A ``Select ... (n)`` row with exact label matching and selectable occurrence."""

    def __init__(self, dialog: "DraftBodyDialog", label: str, *, occurrence: int = 0) -> None:
        super().__init__(dialog, label, prefix="".join(label.split()))
        self.occurrence = occurrence

    def rows(self, *, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source if _selection_row(line, self.label)]
        return sorted(matches, key=lambda item: (item.y, item.x))

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        matches: list["OcrLine"] = []
        for attempt in range(3 if lines is None else 1):
            matches = self.rows(lines=lines)
            if len(matches) > self.occurrence:
                return matches[self.occurrence]
            if lines is None:
                self.op.wait(0.35)
        raise LookupError("Draft Body row %r not found (occurrence %d)"
                          % (self.label, self.occurrence))

    def select_points(self, points: Sequence[tuple[int, int]], *,
                      settle: float = 1.0) -> int:
        for x, y in points:
            self.select_at(int(x), int(y), settle=settle)
        return self.count()


class DraftBodyHud(_TrimPart):
    """Viewport HUD: face-rule dropdown, ellipsis Options and scene-bar menu."""

    def rule_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        full = self.op.ocr(full_screen=True) if lines is None else list(lines)
        matches = []
        for item in full:
            canonical = _canonical(item.text.strip(), DRAFT_BODY_FACE_RULES)
            if (canonical is not None and 900 <= item.center[0] <= 1250
                    and 200 <= item.center[1] <= 290):
                matches.append(item)
        return sorted(matches, key=lambda item: (item.y, item.x))[0] if matches else None

    def rule(self) -> str | None:
        line = self.rule_line()
        if line is None:
            return None
        return _canonical(line.text.strip(), DRAFT_BODY_FACE_RULES) or line.text.strip()

    def visible(self) -> bool:
        return self.rule_line() is not None

    def _open_rule_popup(self) -> tuple["OcrLine", list["OcrLine"]]:
        line = self.rule_line()
        if line is None:
            raise LookupError("Draft Body HUD face rule is not visible")
        point = (int(line.center[0]), int(line.center[1]))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        region = (900, point[1] + 5, 300, 200)
        popup = [item for item in self.op.ocr(region=region)
                 if _canonical(item.text.strip(), DRAFT_BODY_FACE_RULES) is not None]
        if not popup:
            raise LookupError("Draft Body HUD face-rule menu did not open")
        return line, sorted(popup, key=lambda item: (item.y, item.x))

    def open_rule_menu(self) -> list[str]:
        line, popup = self._open_rule_popup()
        items = [item.text.strip() for item in popup]
        self.window.focus()
        self.op.click(self.window.rect.x + 100, self.window.rect.y + 12)
        self.op.wait(0.4)
        return items

    def set_rule(self, name: str) -> str:
        canonical = _canonical(name, DRAFT_BODY_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown Draft Body face rule: %r" % name)
        if self.rule() == canonical:
            return canonical
        line, popup = self._open_rule_popup()
        hit = next((item for item in popup
                    if _canonical(item.text.strip(), DRAFT_BODY_FACE_RULES) == canonical),
                   None)
        if hit is None:
            raise LookupError("Draft Body face rule %r not offered" % name)
        self.op.click(*hit.center)
        self.op.wait(0.8)
        return canonical

    def options(self) -> DraftBodyOptions:
        line = self.rule_line()
        if line is None:
            raise LookupError("Draft Body HUD is not visible")
        point = (int(self.window.rect.x) - 84, int(line.center[1]))
        self.op.click(*point)
        deadline = time.time() + 6.0
        win = None
        while time.time() < deadline:
            win = next((w for w in windows()
                        if w.process == "ugraf.exe" and w.title.strip() == "Options"),
                       None)
            if win is not None:
                break
            self.op.wait(0.25)
        if win is None:
            raise RuntimeError("Draft Body HUD Options window did not appear")
        return DraftBodyOptions(self, win)

    def open_scene_bar_menu(self) -> TrimMenu:
        line = self.rule_line()
        if line is not None:
            point = (int(self.window.rect.x) - 42, int(line.center[1]))
        else:
            # When the user hides the Selection Group, the HUD collapses to
            # just its scene-bar menu button at the right edge of the old bar.
            point = (int(self.window.rect.x) - 150, 232)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        region = (980, point[1] - 10, 260, 170)
        popup = [item for item in self.op.ocr(region=region)
                 if item.text.strip()]
        if not popup:
            raise LookupError("Draft Body Selection Scene Bar menu did not open")
        return DraftBodyMenu(self.dialog, point[1], popup, point)

    def scene_bar_items(self) -> list[str]:
        menu = self.open_scene_bar_menu()
        items = list(menu.items)
        menu.close()
        return items

    def reset_scene_bar(self) -> None:
        """Show every HUD component again through Reset Scene Bar."""
        menu = self.open_scene_bar_menu()
        hit = next((item for item in menu._lines
                    if "resetscenebar" in _label_key(item.text)), None)
        if hit is None:
            menu.close()
            raise LookupError("Reset Scene Bar is not available")
        menu.choose(hit.text)
        self.op.wait(0.8)


class DraftBodyType(_TrimPart):
    """The top Type dropdown (Edge / Face / Show Shortcuts)."""

    def value(self) -> str | None:
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        for item in lines:
            if item.y <= self.window.rect.y + 25:
                continue
            canonical = _canonical(item.text.strip(), DRAFT_BODY_TYPES)
            if canonical is not None:
                return canonical
            if item.y > self.window.rect.y + 70:
                break
        # OCR occasionally loses the tiny Type glyph after a switch; the
        # Edge-only Stationary Edges group is an unambiguous fallback.
        keys = {_label_key(item.text) for item in lines}
        if "stationaryedges" in keys:
            return "Edge"
        if any(key.startswith("selectface") for key in keys):
            return "Face"
        return None

    def open_menu(self) -> TrimMenu:
        point = (self.window.rect.x + 170, self.window.rect.y + 49)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        rect = self.window.rect
        region = (rect.x - 10, rect.y + 55, rect.width + 30, 130)
        popup = [item for item in self.op.ocr(region=region)
                 if item.text.strip()
                 and (_canonical(item.text.strip(), DRAFT_BODY_TYPES) is not None
                      or "shortcuts" in _label_key(item.text))]
        if not popup:
            raise LookupError("Draft Body Type menu did not open")
        return DraftBodyMenu(self.dialog, rect.y + 49, popup, point)

    def set(self, name: str) -> str:
        canonical = _canonical(str(name), DRAFT_BODY_TYPES)
        if canonical is None:
            raise ValueError("unknown Draft Body type: %r" % name)
        if self.value() != canonical:
            self.open_menu().choose(canonical)
            self.op.wait(1.1)
            self.dialog.refresh()
        return canonical

    set_mode = set

    def show_shortcuts(self) -> None:
        self.open_menu().choose("Show Shortcuts")
        self.op.wait(0.8)
        self.dialog.refresh()

    def hide_shortcuts(self) -> None:
        self.open_menu().choose("Hide Shortcuts")
        self.op.wait(0.8)
        self.dialog.refresh()


class DraftBodyParting(_TrimPart):
    """Parting Object group: drafted-body checkbox and parting selection."""

    def __init__(self, dialog: "DraftBodyDialog") -> None:
        super().__init__(dialog)
        self.use_drafted_body = DraftBodyGapCheck(
            dialog, "Use Drafted Body as Parting Object", contains=True)
        self.object = DraftBodySelection(dialog, "Select Parting Object")

    def use_checked(self) -> bool:
        return self.use_drafted_body.checked()

    def set_use_drafted_body(self, state: bool) -> bool:
        self.use_drafted_body.set_checked(bool(state))
        self.op.wait(0.7)
        return self.use_checked()

    def select_object_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self.use_drafted_body.set_checked(False)
        self.op.wait(0.5)
        return self.object.select_at(x, y, settle=settle)

    def clear_object(self) -> None:
        self.object.clear()

    def object_count(self) -> int:
        try:
            return self.object.count()
        except LookupError:
            return 0


class DraftBodyStationary(_TrimPart):
    """Stationary Edges group (Edge type only)."""

    def __init__(self, dialog: "DraftBodyDialog") -> None:
        super().__init__(dialog)
        self.location = DraftBodyChoice(
            dialog, "Location", DRAFT_BODY_LOCATIONS, y_span=130)
        self.above = DraftBodySelection(dialog, "Select Edges above Parting")
        self.below = DraftBodySelection(dialog, "Select Edges below Parting")

    def exists(self) -> bool:
        try:
            self.location.label_line()
            return True
        except LookupError:
            return False

    def set_location(self, name: str) -> str:
        return self.location.set_mode(name)

    def above_count(self) -> int:
        try:
            return self.above.count()
        except LookupError:
            return 0

    def below_count(self) -> int:
        try:
            return self.below.count()
        except LookupError:
            return 0

    def select_above_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.above.select_at(x, y, settle=settle)

    def select_below_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.below.select_at(x, y, settle=settle)


class DraftBodyMatch(_TrimPart):
    """Match Faces at Parting Object accordion."""

    def __init__(self, dialog: "DraftBodyDialog") -> None:
        super().__init__(dialog)
        self.fold = DraftBodyFold(dialog, "Match Faces at Parting Object",
                                  ("Match Type", "Match Scope", "Repair Parting Edges"))
        self.match_type = DraftBodyChoice(
            dialog, "Match Type", DRAFT_BODY_MATCH_TYPES, y_span=150)
        self.match_scope = DraftBodyChoice(
            dialog, "Match Scope", DRAFT_BODY_MATCH_SCOPES, y_span=120)
        self.repair = DraftBodyChoice(
            dialog, "Repair Parting Edges", DRAFT_BODY_REPAIR_OPTIONS, y_span=130)
        self.fillet_radius = DraftBodyValue(dialog, "Fillet Radius")
        self.extreme_point = DraftBodyGapCheck(
            dialog, "Extreme Face Point Overrides Stationary", contains=True)

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def type(self) -> str | None:
        self.expand()
        return self.match_type.mode()

    def set_match_type(self, name: str) -> str:
        self.expand()
        result = self.match_type.set_mode(name)
        self.op.wait(0.6)
        return result

    def scope(self) -> str | None:
        self.expand()
        return self.match_scope.mode()

    def set_scope(self, name: str) -> str:
        self.expand()
        return self.match_scope.set_mode(name)

    def repair_mode(self) -> str | None:
        self.expand()
        return self.repair.mode()

    def set_repair(self, name: str) -> str:
        self.expand()
        result = self.repair.set_mode(name)
        self.op.wait(0.6)
        return result

    def set_extreme_point(self, state: bool) -> bool:
        self.expand()
        self.extreme_point.set_checked(bool(state))
        self.op.wait(0.5)
        return self.extreme_point.checked()


class DraftBodyMove(_TrimPart):
    """Faces/Edges to Move to Drafted Face accordion."""

    def __init__(self, dialog: "DraftBodyDialog", label: str,
                 child_label: str, occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.fold = DraftBodyFold(dialog, label, (child_label,))
        self.selection = DraftBodySelection(dialog, child_label,
                                            occurrence=occurrence)

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def count(self) -> int:
        self.expand()
        return self.selection.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self.expand()
        return self.selection.select_at(x, y, settle=settle)


class DraftBodySettings(_TrimPart):
    """Settings group: Draft Method and Tolerance."""

    def __init__(self, dialog: "DraftBodyDialog") -> None:
        super().__init__(dialog)
        self.fold = DraftBodyFold(dialog, "Settings", ("Draft Method", "Tolerance"))
        self.method = DraftBodyChoice(
            dialog, "Draft Method", DRAFT_BODY_DRAFT_METHODS, y_span=120)
        self.tolerance = DraftBodyValue(dialog, "Tolerance")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def draft_method(self) -> str | None:
        self.expand()
        return self.method.mode()

    def set_method(self, name: str) -> str:
        self.expand()
        return self.method.set_mode(name)

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.tolerance.set(value)

    def values(self) -> dict[str, float | None]:
        self.expand()
        return {"tolerance": self.tolerance.value()}


class DraftBodyDialog:
    """The whole NX 2606 Draft Body dialog and its group objects."""

    TITLE = DRAFT_BODY_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = DraftBodyType(self)
        self.parting = DraftBodyParting(self)
        self.draw_direction = DraftBodyVector(self)
        self.face = DraftBodySelection(self, "Select Face", occurrence=0)
        self.hud = DraftBodyHud(self)
        self.stationary = DraftBodyStationary(self)
        self.angle = DraftBodyAngle(self, "Angle")
        self.match = DraftBodyMatch(self)
        self.move_faces = DraftBodyMove(
            self, "Faces to Move to Drafted Face", "Select Face", occurrence=1)
        self.move_edges = DraftBodyMove(
            self, "Edges to Move to Drafted Face", "Select Edge", occurrence=0)
        self.settings = DraftBodySettings(self)
        self.preview = TrimCheck(self, "Preview")
        self.footer = TrimFooter(self)
        self.dialog_options = DraftBodyDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _dialog_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == DRAFT_BODY_TITLE), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 15.0,
             attempts: int = 4) -> "DraftBodyDialog":
        existing = cls._dialog_window()
        for _attempt in range(attempts):
            if existing is not None:
                break
            op.focus()
            results = op.search("Draft Body", settle=1.8, timeout=8.0)
            hit = next((r for r in results
                        if _label_key(r.name) == "draftbody"
                        and "command" in (getattr(r, "category", "") or "").lower()),
                       None)
            if hit is None:
                op.key("escape")
                op.wait(0.4)
                op.click(430, 600)
                op.wait(0.5)
                continue
            op.click(int(hit.center[0]), int(hit.center[1]))
            deadline = time.time() + min(timeout, 15.0)
            while time.time() < deadline:
                existing = cls._dialog_window()
                if existing is not None:
                    break
                time.sleep(0.3)
            if existing is None:
                op.key("escape")
                op.wait(0.4)
                op.click(430, 600)
                op.wait(0.5)
        if existing is None:
            raise RuntimeError("Draft Body dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return self._dialog_window() is not None

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.25)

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
            raise LookupError("Draft Body label %r not found" % needle)
        return matches[index]

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    # ----------------------------------------------------------- convenience
    def set_type(self, name: str) -> str:
        return self.type.set(name)

    def set_face_rule(self, name: str) -> str:
        return self.hud.set_rule(name)

    def select_faces_at(self, points: Sequence[tuple[int, int]], *,
                        settle: float = 1.0) -> int:
        return self.face.select_points(points, settle=settle)

    def apply(self) -> None:
        self.footer.apply()

    def ok(self) -> None:
        self.footer.ok()

    def cancel(self) -> None:
        self.footer.cancel()
        self.op.wait(0.5)

    def reset(self) -> None:
        self.dialog_options.reset()
