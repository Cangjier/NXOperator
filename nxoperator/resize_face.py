"""Objects for the NX 2606 **Resize Face** dialog (Synchronous Modeling).

``Resize Face`` changes the diameter of one or more cylindrical faces (a hole
or a boss) and lets the adjacent faces adapt.  On the 1832x1026 English NX
2606 UI it is opened from the Ctrl+Space command search (``Resize Face``, a
single *Commands* row) and not from the visible Synchronous Modeling ribbon
gallery.  The dialog is a 322 x 468 px docked window at the right edge of the
screen titled ``Resize Face``::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_resize_face()
    dlg.face.select_at(1070, 445)            # pick the cylindrical face
    dlg.diameter.value()                     # 30.0 (the picked diameter, mm)
    dlg.diameter.set(40)                     # preview the enlarged hole
    dlg.face_finder.select_tab("Settings")
    dlg.face_finder.set_criterion("Select Symmetric", False)
    dlg.hud.open_rule_menu()                 # ["Single Face"]
    dlg.diameter.open_value_menu().items     # Measure.../Formula.../...
    dlg.footer.show_result()
    dlg.footer.apply()                       # Resize Face (n) in Model History
    dlg.footer.cancel()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Groups and controls observed on NX 2606 (English UI):

* **Title bar** - gear menu with seven items: ``Resize Face (Less)``,
  ``Resize Face (More)``, ``Save Favorite`` (disabled until a favorite
  exists), ``Save Favorite As...``, ``Collapse Dialog``, ``Reset`` and
  ``Help`` (F1).  NX 2606 shows no ``Dialog Options`` submenu here.  There
  is no question-mark Help icon: only the gear, a refresh-like glyph and
  the close ``X``.
* **Face** - collapsible group with the ``Select Face (n)`` row (red icon
  until a valid face is picked, green check after), three tabs
  ``Results`` / ``Settings`` / ``Reference`` and the ``Found`` list.
  Only cylindrical faces are accepted; a planar-face click is ignored and
  the count stays unchanged.  Clicking an already selected face again does
  not deselect it.  Several cylindrical faces can be accumulated (count 2
  observed).
* **Viewport HUD** - the face-rule dropdown, whose popup has exactly one
  entry ``Single Face``, and the ``...`` button that opens the ``Options``
  window with ``Chain Between`` (greyed), ``Tangent Angle (Degrees)``
  (0.5000) and ``Close``.
* **Results tab** - the ``Found`` list.  With the default face finder on and
  a second equal-radius cylindrical face present, the list stayed empty in
  this session; related faces were picked manually.  The tab is still
  exposed (``face_finder.found()`` returns the rows it shows).
* **Settings tab** - ``Use Face Finder`` (on), ``Select Equal Radius`` (on)
  and ``Select Symmetric`` (off).
* **Reference tab** - a ``Reference`` dropdown with ``Absolute - Work Part``
  (default), ``Absolute - Displayed Part``, ``WCS - Displayed Part`` and
  ``New CSYS``.
* **Size** - collapsible ``Size`` group with ``Diameter`` in ``mm`` (0 with
  no face picked, the picked face's diameter after a valid pick, e.g. 30).
  The field's drop-down arrow opens the NX value menu: ``Measure...``,
  ``= Formula...``, ``f(x) Function...``, ``Extended Text...``,
  ``Reference``, recent values (``0.0000[mm]``, ``100.0000[mm]``,
  ``60.0000[mm]``, ``40.0000[mm]``) and ``Make Constant``.
* **Show Result / Footer** - the ``Show Result`` button with a magnifier
  icon, then ``OK`` / ``Apply`` / ``Cancel`` (disabled until a valid face
  is picked).  ``Apply`` commits a ``Resize Face (n)`` feature in Model
  History and keeps the dialog open with ``Select Face (0)`` and the typed
  diameter still shown.  ``Cancel`` closes the dialog and keeps the
  committed feature.  ``OK`` validates the same geometry and closes on
  success.  ``Ctrl+Z`` after closing removes the committed feature.
* **Error** - an invalid diameter (e.g. 3040 mm) or a diameter whose new
  surfaces would overlap makes ``Apply``/``OK`` raise a modal message box
  titled ``Resize Face`` reading ``A face does not intersect properly and
  its edges cannot adapt.`` with a single ``OK`` button.
* **Save Favorite As** - 322 x 275 px window with ``Save to`` ``Level``
  (``User``), ``Favorite Name``, ``Description``, ``OK`` / ``Cancel``.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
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
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "RESIZE_FACE_TITLE",
    "RESIZE_FACE_RULES",
    "RESIZE_FACE_TABS",
    "RESIZE_FACE_FACE_FINDER_CRITERIA",
    "RESIZE_FACE_REFERENCES",
    "RESIZE_FACE_DIALOG_OPTIONS",
    "RESIZE_FACE_GEAR_ITEMS",
    "RESIZE_FACE_VALUE_MENU",
    "RESIZE_FACE_FOOTER",
    "RESIZE_FACE_HUD_OPTIONS",
    "RESIZE_FACE_ERRORS",
    "ResizeFaceDialog",
    "ResizeFaceSelection",
    "ResizeFaceHud",
    "ResizeFaceOptions",
    "ResizeFaceFaceFinder",
    "ResizeFaceCheck",
    "ResizeFaceDiameter",
    "ResizeFaceDialogOptions",
    "ResizeFaceFavoriteDialog",
]

#: Window title of the docked Resize Face dialog.
RESIZE_FACE_TITLE = "Resize Face"

#: The viewport face-rule dropdown of NX 2606 Resize Face has one entry.
RESIZE_FACE_RULES = ("Single Face",)

#: Tabs of the Face Finder panel, in NX 2606 order.
RESIZE_FACE_TABS = ("Results", "Settings", "Reference")

#: The two Settings-tab criteria of the face finder.
RESIZE_FACE_FACE_FINDER_CRITERIA = ("Select Equal Radius", "Select Symmetric")

#: The four entries of the Reference dropdown.
RESIZE_FACE_REFERENCES = (
    "Absolute - Work Part",
    "Absolute - Displayed Part",
    "WCS - Displayed Part",
    "New CSYS",
)

#: The two dialog styles in the gear menu.
RESIZE_FACE_DIALOG_OPTIONS = ("Resize Face (Less)", "Resize Face (More)")

#: The seven items of the title-bar gear menu (no Dialog Options in 2606).
RESIZE_FACE_GEAR_ITEMS = (
    "Resize Face (Less)",
    "Resize Face (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Fixed entries of the Diameter value menu.
RESIZE_FACE_VALUE_MENU = (
    "Measure...",
    "Formula...",
    "f(x) Function...",
    "Extended Text...",
    "Reference",
    "Make Constant",
)

#: Footer buttons observed in the dialog.
RESIZE_FACE_FOOTER = ("OK", "Apply", "Cancel")

#: Labels inside the HUD ``...`` Options window.
RESIZE_FACE_HUD_OPTIONS = ("Chain Between", "Tangent Angle (Degrees)", "Close")

#: The modal error messages observed on Apply / OK.
RESIZE_FACE_ERRORS = (
    "A face does not intersect properly and its edges cannot adapt.",
)

_GEAR_KEYS = {
    "ResizeFace(Less)": "Resize Face (Less)",
    "ResizeFace(More)": "Resize Face (More)",
    "SaveFavorite": "Save Favorite",
    "SaveFavoriteAs": "Save Favorite As...",
    "CollapseDialog": "Collapse Dialog",
    "Reset": "Reset",
    "Help": "Help",
    "HelpF1": "Help",
}


def _gear_canonical(text: str) -> str | None:
    """Map OCR text of a gear-menu row to its canonical item name."""
    return _GEAR_KEYS.get(_menu_key(text))


class ResizeFaceFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"


class ResizeFaceDialogOptions(TrimDialogOptions):
    """Title-bar gear menu: styles, favorites, Collapse Dialog, Reset, Help."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup: list["OcrLine"] = []
        seen: set[str] = set()
        for item in sorted(full, key=lambda line: (line.y, line.x)):
            if not (window.rect.x - 60 <= item.x <= window.rect.x + 260):
                continue
            if not (window.rect.y + 18 <= item.y <= window.rect.y + 400):
                continue
            canonical = _gear_canonical(item.text)
            if canonical is None or canonical in seen:
                continue
            seen.add(canonical)
            popup.append(item)
        if not popup:
            raise LookupError("Resize Face gear menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def items(self) -> list[str]:
        """Open the gear menu and return its item labels."""
        return list(self.open_menu().items)

    def set_style(self, style: str) -> None:
        """Switch the dialog style: ``Less`` or ``More``."""
        wanted = "Resize Face (%s)" % style.strip().title()
        if wanted not in RESIZE_FACE_DIALOG_OPTIONS:
            raise ValueError("unknown Resize Face dialog style: %r" % style)
        self.open_menu().choose(wanted, exact=True)
        self.op.wait(0.8)
        self.dialog.refresh()

    def collapsed(self) -> bool:
        """True when the dialog is only its 24 px title bar."""
        self._rebind()
        return self.dialog.window.rect.height < 120

    def collapse(self) -> None:
        """Gear menu > Collapse Dialog (title bar only, 24 px tall)."""
        self.open_menu().choose("Collapse Dialog", exact=True)
        self.op.wait(0.8)
        self.dialog.refresh()

    collapse_dialog = collapse

    def expand(self) -> None:
        """Expand the collapsed title bar (double-click the title)."""
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(1.0)
        self.dialog.refresh()

    expand_dialog = expand

    def reset(self) -> None:
        """Gear menu > Reset: restores the dialog's default settings."""
        self.open_menu().choose("Reset", exact=True)
        self.op.wait(0.9)
        self.dialog.refresh()

    def help(self) -> None:
        """Gear menu > Help (F1)."""
        self.open_menu().choose("Help", exact=True)
        self.op.wait(1.0)

    def save_favorite(self) -> "ResizeFaceFavoriteDialog | None":
        """Gear menu > Save Favorite (opens Save Favorite As when none)."""
        self.open_menu().choose("Save Favorite", exact=True)
        self.op.wait(1.0)
        try:
            win = self.op.find_window(
                ResizeFaceFavoriteDialog.TITLE, exact=True, timeout=1.0)
        except LookupError:
            return None
        return ResizeFaceFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> ResizeFaceFavoriteDialog:
        """Gear menu > Save Favorite As... (returns the 322 x 275 window)."""
        self.open_menu().choose("Save Favorite As...", exact=True)
        win = self.op.find_window(ResizeFaceFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return ResizeFaceFavoriteDialog(self.dialog, win)


class ResizeFaceOptions(TrimOptionsDialog):
    """The ``Options`` window opened from the face-rule HUD ``...`` button."""

    TITLE = "Options"

    def lines(self) -> list["OcrLine"]:
        """OCR the window, retrying while NX is still painting its labels."""
        lines: list["OcrLine"] = []
        wanted = _label_key("Tangent Angle (Degrees)")
        for _attempt in range(4):
            lines = self.op.ocr(window=self.window)
            if any(_label_key(item.text) == wanted for item in lines):
                return lines
            self.op.wait(0.4)
        return lines


class ResizeFaceHud(_TrimPart):
    """The viewport face-rule HUD (``Single Face`` + ``...``) and Options."""

    def rule_line(self, *, lines: Sequence["OcrLine"] | None = None):
        """Find the rule dropdown line on the full screen (viewport HUD)."""
        full = self.op.ocr(full_screen=True) if lines is None else list(lines)
        rect = self.dialog.window.rect
        for item in full:
            if (_canonical(item.text.strip(), RESIZE_FACE_RULES) is not None
                    and rect.x - 600 <= item.center[0] <= rect.x - 60
                    and rect.y + 200 <= item.center[1] <= rect.y + 280):
                return item
        return None

    def rule(self) -> str | None:
        """Return the HUD rule text (``Single Face``) or None when hidden."""
        line = self.rule_line()
        if line is None:
            return None
        return _canonical(line.text.strip(), RESIZE_FACE_RULES) or line.text.strip()

    def visible(self) -> bool:
        return self.rule_line() is not None

    def _open_rule_menu(self) -> list["OcrLine"]:
        line = self.rule_line()
        if line is None:
            raise LookupError("Resize Face HUD rule dropdown is not visible")
        point = (int(line.center[0]), int(line.center[1]))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if _canonical(item.text.strip(), RESIZE_FACE_RULES) is not None
                 and abs(item.center[0] - point[0]) <= 160
                 and point[1] + 6 <= item.center[1] <= point[1] + 120]
        return sorted(popup, key=lambda item: (item.y, item.x))

    def open_rule_menu(self) -> list[str]:
        """Open the rule dropdown and return its entries."""
        popup = self._open_rule_menu()
        if not popup:
            raise LookupError("Resize Face rule dropdown did not open")
        items = [item.text.strip() for item in popup]
        # dismiss the popup without closing the command
        self.op.click(self.dialog.window.rect.x + 40,
                      self.dialog.window.rect.y + 12)
        self.op.wait(0.4)
        return items

    def set_rule(self, name: str) -> str:
        """Choose one of the ``RESIZE_FACE_RULES`` entries."""
        canonical = _canonical(name, RESIZE_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown Resize Face rule: %r" % name)
        popup = self._open_rule_menu()
        hit = next((item for item in popup
                    if _canonical(item.text.strip(), RESIZE_FACE_RULES) == canonical), None)
        if hit is None:
            raise LookupError("Resize Face rule %r not offered: %r" % (name, popup))
        self.op.click(*hit.center)
        self.op.wait(0.8)
        return canonical

    def options(self) -> ResizeFaceOptions:
        """Click the HUD ``...`` button and return the Options window object."""
        line = self.rule_line()
        if line is None:
            raise LookupError("Resize Face HUD is not visible")
        self.op.click(self.dialog.window.rect.x - 90, int(line.center[1]))
        win = self.op.find_window(ResizeFaceOptions.TITLE, exact=True, timeout=3.0)
        return ResizeFaceOptions(self, win)


class ResizeFaceSelection(TrimSelection):
    """The ``Select Face (n)`` row of the Face group."""

    def __init__(self, dialog: "ResizeFaceDialog") -> None:
        super().__init__(dialog, "Select Face", "SelectFace")
        self.hud = ResizeFaceHud(dialog)

    def rule(self) -> str | None:
        return self.hud.rule()

    def open_rule_menu(self) -> list[str]:
        return self.hud.open_rule_menu()

    def set_rule(self, name: str) -> str:
        return self.hud.set_rule(name)

    def options(self) -> ResizeFaceOptions:
        return self.hud.options()


class ResizeFaceCheck(TrimCheck):
    """A checkbox of the Resize Face dialog.

    Each Settings row is ``[checkbox][option icon][label]``; OCR reports the
    line box starting at the icon, so the check box sits at
    ``line.x - 31 .. line.x - 18``.  The tick is dark; a checked box has dark
    pixels in the white interior while an unchecked box's interior is empty,
    so the box is tested here directly instead of with the colour heuristic
    of the base class (which looked at the orange icon next to the box).
    """

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        rect = self.window.rect
        x = max(rect.x + 5, min(line.x - 25, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def checked(self) -> bool:
        line = self.line()
        screenshot = getattr(self.op, "screenshot", None)
        if not callable(screenshot):
            return super().checked()
        try:
            shot = screenshot(window=self.window)
        except Exception:
            return False
        rect = self.window.rect
        hits = 0
        # interior columns of the box (borders at line.x-31 and line.x-18)
        for y in range(line.y + 2, line.y + line.height - 2):
            for x in range(max(rect.x + 4, line.x - 30),
                           min(rect.x + rect.width - 1, line.x - 19) + 1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 140 and g < 140 and b < 160:
                    hits += 1
        return hits >= 5


class ResizeFaceFaceFinder(_TrimPart):
    """The Face tabs: Results (Found list), Settings (criteria), Reference."""

    def _tab_lines(self, name: str) -> list["OcrLine"]:
        lines = self.lines()
        wanted = _label_key(name)
        return sorted(
            [item for item in lines if _label_key(item.text) == wanted],
            key=lambda item: item.y)

    def select_tab(self, name: str) -> str:
        """Click a tab label (``Results`` / ``Settings`` / ``Reference``)."""
        canonical = _canonical(name, RESIZE_FACE_TABS)
        if canonical is None:
            raise ValueError("unknown Resize Face tab: %r" % name)
        matches = self._tab_lines(canonical)
        if not matches:
            raise LookupError("Resize Face tab %r not found" % name)
        self.dialog.window.focus()
        self.op.click(*matches[0].center)
        self.op.wait(1.0)
        return canonical

    def tab(self) -> str | None:
        """Best-effort read of the active tab from its visible content."""
        lines = self.lines()
        keys = {_label_key(item.text) for item in lines}
        if _label_key("Use Face Finder") in keys:
            return "Settings"
        if _label_key("Found") in keys:
            return "Results"
        if any(key in ("Absolute - Work Part", "Absolute - Work Pa",
                       "WCS - Displayed Part", "Absolute - Displayed Part")
               for key in (item.text.strip() for item in lines)):
            return "Reference"
        return None

    def found(self) -> list[str]:
        """Rows shown in the Results tab's ``Found`` list (empty when none)."""
        self.select_tab("Results")
        lines = self.lines()
        found = next((item for item in lines
                      if _label_key(item.text) == "found"), None)
        if found is None:
            return []
        upper = found.y + 185
        rows = [item.text.strip() for item in lines
                if found.y + 8 < item.y < upper
                and item.x > found.x + 20 and item.text.strip()]
        return rows

    # ------------------------------------------------------------ Settings
    def _criteria_check(self, name: str) -> ResizeFaceCheck:
        canonical = _canonical(name, RESIZE_FACE_FACE_FINDER_CRITERIA)
        if canonical is None:
            raise ValueError("unknown Resize Face face-finder criterion: %r" % name)
        return ResizeFaceCheck(self.dialog, canonical)

    def use_face_finder(self) -> bool:
        """Read ``Use Face Finder`` (on by default)."""
        return ResizeFaceCheck(self.dialog, "Use Face Finder").checked()

    def set_use_face_finder(self, state: bool) -> bool:
        box = ResizeFaceCheck(self.dialog, "Use Face Finder")
        box.enable() if state else box.disable()
        return box.checked()

    def criteria(self) -> list[str]:
        """Return the criteria currently checked on the Settings tab."""
        return [name for name in RESIZE_FACE_FACE_FINDER_CRITERIA
                if ResizeFaceCheck(self.dialog, name).checked()]

    def criterion_checked(self, name: str) -> bool:
        return self._criteria_check(name).checked()

    def set_criterion(self, name: str, state: bool) -> bool:
        box = self._criteria_check(name)
        box.enable() if state else box.disable()
        return box.checked()

    # ----------------------------------------------------------- Reference
    def _reference_line(self) -> "OcrLine | None":
        lines = self.lines()
        for item in lines:
            matched = _canonical(item.text.strip(), RESIZE_FACE_REFERENCES)
            if matched is not None:
                return item
        for item in lines:
            text = item.text.strip()
            if text.startswith("Absolute") or text.startswith("WCS") or text.startswith("New CSYS"):
                return item
        return None

    def reference(self) -> str | None:
        """Read the Reference dropdown's current value."""
        line = self._reference_line()
        if line is None:
            return None
        matched = _canonical(line.text.strip(), RESIZE_FACE_REFERENCES)
        return matched or line.text.strip()

    def open_reference_menu(self) -> list[str]:
        """Open the Reference dropdown and return its four entries."""
        line = self._reference_line()
        if line is None:
            self.select_tab("Reference")
            line = self._reference_line()
        if line is None:
            raise LookupError("Reference dropdown not found")
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 270, int(line.center[1]))
        self.op.click(*point)
        self.op.wait(1.0)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in sorted(full, key=lambda i: (i.y, i.x))
                 if _canonical(item.text.strip(), RESIZE_FACE_REFERENCES) is not None
                 and window.rect.x - 180 <= item.center[0] <= window.rect.x + 500
                 and line.center[1] - 2 <= item.center[1] <= line.center[1] + 120]
        items: list[str] = []
        for item in popup:
            name = _canonical(item.text.strip(), RESIZE_FACE_REFERENCES)
            if name and name not in items:
                items.append(name)
        if items:
            self.op.click(window.rect.x + 40, window.rect.y + 12)
            self.op.wait(0.4)
        return items

    def set_reference(self, name: str) -> str:
        """Choose a Reference dropdown entry."""
        canonical = _canonical(name, RESIZE_FACE_REFERENCES)
        if canonical is None:
            raise ValueError("unknown Resize Face reference: %r" % name)
        if self.reference() == canonical:
            return canonical
        items = self.open_reference_menu()
        if canonical not in items:
            raise LookupError("Resize Face reference %r not offered: %r" % (name, items))
        line = self._reference_line()
        window = self.dialog.window
        point = (window.rect.x + 270, int(line.center[1]))
        self.op.click(*point)
        self.op.wait(1.0)
        full = self.op.ocr(full_screen=True)
        hit = next((item for item in full
                    if _canonical(item.text.strip(), RESIZE_FACE_REFERENCES) == canonical
                    and window.rect.x - 180 <= item.center[0] <= window.rect.x + 500
                    and line.center[1] - 2 <= item.center[1] <= line.center[1] + 120), None)
        if hit is None:
            raise LookupError("Resize Face reference item %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(0.8)
        return canonical


class ResizeFaceDiameter(TrimValue):
    """The ``Diameter`` numeric field of the collapsible Size group."""

    def __init__(self, dialog: "ResizeFaceDialog") -> None:
        super().__init__(dialog, "Diameter")

    def value(self) -> float | None:
        """Read the Diameter (mm); 0.0 with no valid face picked."""
        return super().value()

    def set(self, value: float | int | str, *, settle: float = 0.4) -> None:
        """Type a new diameter (mm) into the field."""
        super().set(value, settle=settle)

    set_diameter = set

    def _value_arrow(self) -> tuple[int, int]:
        line = self.line()
        window = self.dialog.window
        return (window.rect.x + window.rect.width - 25, int(line.center[1]))

    def open_value_menu(self) -> TrimMenu:
        """Open the Diameter drop-down arrow (formula / reference / recent)."""
        point = self._value_arrow()
        window = self.dialog.window
        window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if item.center[0] > window.rect.x + 305
                 and point[1] - 6 <= item.center[1] <= point[1] + 300
                 and item.text.strip()]
        if not popup:
            raise LookupError("Resize Face Diameter value menu did not open")
        return TrimMenu(self.dialog, point[1], popup, point)

    def value_menu(self) -> list[str]:
        """Open the value menu and return its item labels."""
        return list(self.open_value_menu().items)


class ResizeFaceDialog:
    """The whole NX 2606 Resize Face dialog and its group objects."""

    TITLE = RESIZE_FACE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.face = ResizeFaceSelection(self)
        self.hud = self.face.hud
        self.face_finder = ResizeFaceFaceFinder(self)
        self.diameter = ResizeFaceDiameter(self)
        self.footer = TrimFooter(self)
        self.dialog_options = ResizeFaceDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def _dialog_window() -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == RESIZE_FACE_TITLE), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0,
             attempts: int = 5) -> "ResizeFaceDialog":
        """Return the open Resize Face dialog, opening the command if needed."""
        existing = cls._dialog_window()
        for _attempt in range(attempts):
            if existing is not None:
                break
            op.focus()
            results = op.search("Resize Face", settle=3.0, timeout=8.0)
            hit = next((r for r in results
                        if _label_key(r.name) == "resizeface"
                        and "suggested" not in (getattr(r, "category", "") or "").lower()),
                       None)
            if hit is None:
                op.key("escape")
                op.wait(0.4)
                op.click(430, 600)
                op.wait(0.5)
                continue
            op.click(int(hit.center[0]), int(hit.center[1]))
            deadline = time.time() + min(timeout, 12.0)
            while time.time() < deadline:
                existing = cls._dialog_window()
                if existing is not None:
                    break
                time.sleep(0.3)
            other = [w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip()
                     and w.title.strip() not in (cls.TITLE, "Designcenter Modeling")
                     and "Designcenter" not in w.title]
            for w in other:
                w.focus()
                op.key("escape")
                op.wait(0.8)
            if existing is None:
                op.key("escape")
                op.wait(0.4)
                op.click(430, 600)
                op.wait(0.5)
        if existing is None:
            raise RuntimeError("Resize Face dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        """Re-bind the dialog window (it may have been collapsed/expanded)."""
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
            raise LookupError("Resize Face label %r not found" % needle)
        return matches[index]

    # ----------------------------------------------------------- convenience
    def select_face_at(self, x: int, y: int) -> int:
        """Pick the cylindrical face at a viewport point."""
        return self.face.select_at(x, y)

    def face_count(self) -> int:
        return self.face.count()

    def reset(self) -> None:
        self.dialog_options.reset()

    def cancel(self) -> None:
        self.footer.cancel()
        self.op.wait(0.5)
