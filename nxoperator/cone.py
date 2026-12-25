"""Objects for the NX 2606 **Cone** dialog.

The command is opened from Home > Base > More > Cone or from the command
search (Ctrl+Space, ``Cone``).  The module wraps the dialog as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    cone = op.open_cone()
    cone.type.set_type("Diameters and Height")
    cone.axis.vector.choice("/ZC-axis")     # Vector dialog
    cone.axis.point.set(0, 0, 0)            # Point dialog, WCS coordinates
    cone.dimensions.base_diameter.set(50)
    cone.dimensions.top_diameter.set(20)
    cone.dimensions.height.set(40)
    cone.boolean.set_mode("Unite")
    cone.boolean.select_body_at(900, 500)
    cone.settings.set_associative(True)
    cone.footer.apply()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Cone``.

* **Type** - ``Diameters and Height``, ``Diameters and Half Angle``,
  ``Base Diameter, Height and Half Angle``,
  ``Top Diameter, Height and Half Angle`` and ``Two Coaxial Arcs`` (plus
  ``Show Shortcuts`` in the same dropdown).
* **Axis** (all but Two Coaxial Arcs) - ``Specify Vector`` with its icon-only
  quick palette and the **Vector** dialog (Fixed, Inferred Vector, Two Points,
  At Angle to XC, Curve/Axis Vector, On Curve Vector, Face/Plane Normal, the
  six axes, View Direction, By Coefficients, By Expression), and
  ``Specify Point`` with its quick palette and the standard 15-method
  **Point** dialog.
* **Dimensions** - Base Diameter / Top Diameter / Height / Half Angle; which
  rows appear depends on the Type:
  ``Diameters and Height`` (Base, Top, Height),
  ``Diameters and Half Angle`` (Base, Top, Half Angle),
  ``Base Diameter, Height and Half Angle`` (Base, Height, Half Angle),
  ``Top Diameter, Height and Half Angle`` (Top, Height, Half Angle).
* **Base Arc / Top Arc** (Two Coaxial Arcs) - ``Select Arc (n)`` for each arc.
* **Boolean** - ``None`` / ``Unite`` / ``Subtract`` / ``Intersect``; a
  ``Select Body (n)`` row appears for the three boolean operations.
* **Settings** (all but Two Coaxial Arcs) - ``Associative Axis`` and
  ``Show Result``.
* **Footer** - Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Cone (Less) / Cone (More), Save Favorite,
  Save Favorite As..., Collapse Dialog, Reset, Help (F1)), Help and Close.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .cylinder import (
    CYLINDER_BOOLEANS,
    CYLINDER_GEAR_ITEMS,
    CYLINDER_POINT_QUICK_METHODS,
    CYLINDER_VECTOR_MENU,
    CYLINDER_VECTOR_QUICK_METHODS,
    CYLINDER_VECTOR_TYPES,
    CylinderAxis,
    CylinderBoolean,
    CylinderCheck,
    CylinderDialog,
    CylinderDialogOptions,
    CylinderFavoriteDialog,
    CylinderFooter,
    CylinderMenu,
    CylinderPointRow,
    CylinderSettings,
    CylinderType,
    CylinderVector,
    CylinderVectorDialog,
)
from .trim import (
    TrimSelection,
    TrimValue,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "CONE_TITLE",
    "CONE_TYPES",
    "CONE_BOOLEANS",
    "CONE_GEAR_ITEMS",
    "CONE_ARCS",
    "ConeDialog",
    "ConeType",
    "ConeMenu",
    "ConeAxis",
    "ConeVector",
    "ConeVectorDialog",
    "ConePointRow",
    "ConeDimensions",
    "ConeArc",
    "ConeArcs",
    "ConeBoolean",
    "ConeSelection",
    "ConeCheck",
    "ConeSettings",
    "ConeFooter",
    "ConeFavoriteDialog",
    "ConeDialogOptions",
]

CONE_TITLE = "Cone"

#: The types offered by the top dropdown, in NX 2606 order.
CONE_TYPES = (
    "Diameters and Height",
    "Diameters and Half Angle",
    "Base Diameter, Height and Half Angle",
    "Top Diameter, Height and Half Angle",
    "Two Coaxial Arcs",
)

#: The Boolean dropdown values.
CONE_BOOLEANS = CYLINDER_BOOLEANS

#: The rows of the title-bar gear menu.
CONE_GEAR_ITEMS = (
    "Cone (Less)",
    "Cone (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: The two arc pickers of the Two Coaxial Arcs type.
CONE_ARCS = ("Base Arc", "Top Arc")

#: The two arc pickers are the same picker as Cylinder's; the Vector and Point
#: dialogs are the standard NX windows, so their constants are shared.
CONE_VECTOR_TYPES = CYLINDER_VECTOR_TYPES
CONE_VECTOR_MENU = CYLINDER_VECTOR_MENU
CONE_VECTOR_QUICK_METHODS = CYLINDER_VECTOR_QUICK_METHODS
CONE_POINT_QUICK_METHODS = CYLINDER_POINT_QUICK_METHODS


class ConeMenu(CylinderMenu):
    """A popup menu opened from the Cone dialog."""


class ConeType(CylinderType):
    """The top dropdown (five creation types plus Show Shortcuts)."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in CONE_TYPES}
        matches = [item for item in source
                   if _label_key(item.text) in keys
                   or any(_label_key(item.text).startswith(key[:10])
                          for key in keys if len(key) >= 10)]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            ordered = sorted(source, key=lambda item: (item.y, item.x))
            after_title = [item for item in ordered
                           if item.y > self.window.rect.y + 24]
            if not after_title:
                raise LookupError("Cone type row not found")
            return after_title[0]
        return matches[0]

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self._type_line(lines=lines)

    def value(self) -> str | None:
        line = self.line()
        canonical = _canonical(line.text, CONE_TYPES)
        return canonical if canonical is not None else line.text.strip()

    mode = value

    def open_menu(self) -> ConeMenu:
        line = self.line()
        self.window.focus()
        self.op.click(int(line.center[0]) + 120,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in CONE_TYPES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and line.y - 8 <= item.y <= line.y + 260
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Cone type menu did not open")
        return ConeMenu(self.dialog, line.y, popup,
                        (self.window.rect.x + 36, self.window.rect.y + 12))

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), CONE_TYPES)
        if canonical is None:
            raise ValueError("unknown Cone type: %r" % name)
        if _label_key(self.line().text) == _label_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(1.0)
        self.dialog.refresh()
        return canonical

    set = set_type
    set_mode = set_type

    def show_shortcuts(self) -> None:
        self.open_menu().choose("Show Shortcuts")


class ConeVector(CylinderVector):
    """The ``Specify Vector`` row of the Axis group."""


class ConeVectorDialog(CylinderVectorDialog):
    """The small **Vector** window opened from ``Specify Vector``."""


class ConePointRow(CylinderPointRow):
    """The ``Specify Point`` row of the Axis group, with its quick palette."""


class ConeAxis(CylinderAxis):
    """The Axis group: vector and point rows (all but Two Coaxial Arcs)."""


class ConeDimensions:
    """Base Diameter / Top Diameter / Height / Half Angle rows."""

    def __init__(self, dialog: "ConeDialog") -> None:
        self.dialog = dialog
        self.base_diameter = TrimValue(dialog, "Base Diameter")
        self.top_diameter = TrimValue(dialog, "Top Diameter")
        self.height = TrimValue(dialog, "Height")
        self.half_angle = TrimValue(dialog, "Half Angle")

    def values(self) -> dict[str, float | None]:
        def safe(field) -> float | None:
            try:
                return field.value()
            except LookupError:
                return None
        return {
            "base_diameter": safe(self.base_diameter),
            "top_diameter": safe(self.top_diameter),
            "height": safe(self.height),
            "half_angle": safe(self.half_angle),
        }


class ConeArc(TrimSelection):
    """One ``Select Arc (n)`` row of the Two Coaxial Arcs type.

    The dialog has two rows with the same OCR label (Base Arc and Top Arc), so
    the occurrence selects which one; the label is kept for documentation.
    """

    def __init__(self, dialog: "ConeDialog", label: str, occurrence: int) -> None:
        super().__init__(dialog, "Select Arc")
        self.arc_label = label
        self.occurrence = occurrence

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.dialog.find(self.label, contains=True,
                                index=self.occurrence, lines=lines)

    def label_text(self) -> str:
        return self.arc_label


class ConeArcs:
    """The Base Arc and Top Arc pickers of Two Coaxial Arcs."""

    def __init__(self, dialog: "ConeDialog") -> None:
        self.dialog = dialog
        self.base = ConeArc(dialog, "Base Arc", 0)
        self.top = ConeArc(dialog, "Top Arc", 1)
        self.base_arc = self.base
        self.top_arc = self.top


class ConeBoolean(CylinderBoolean):
    """The Boolean group: mode dropdown and the Select Body row."""

    def __init__(self, dialog: "ConeDialog") -> None:
        super().__init__(dialog)
        # On the Cone dialog the picker becomes active only through the
        # body-selection icon at the far right of the row; clicking the label
        # in the middle leaves "Specify Vector" active.
        self.body = ConeSelection(dialog, "Select Body")


class ConeSelection(TrimSelection):
    """A selection row whose picker is activated through its right-side icon."""

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        # The icon is the last button inside the row.  Clicking the label in
        # the middle does not switch NX's active picker on the Cone dialog.
        self.op.click(self.window.rect.x + self.window.rect.width - 28,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)


class ConeCheck(CylinderCheck):
    """A checkbox whose label text is teal, like ``Associative Axis``."""


class ConeSettings(CylinderSettings):
    """The Settings group: Associative Axis and Show Result."""


class ConeFooter(CylinderFooter):
    """Footer: Show Result, OK, Apply, Cancel."""


class ConeFavoriteDialog(CylinderFavoriteDialog):
    """The ``Save Favorite As`` window opened from the Cone gear menu."""


class ConeDialogOptions(CylinderDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> ConeMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in CONE_GEAR_ITEMS}
        known.update({"savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 330
                 and window.rect.y + 18 <= item.y <= window.rect.y + 320
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Cone Dialog Options menu did not open")
        return ConeMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "associativeaxis" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Cone dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Cone (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> ConeFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(ConeFavoriteDialog.TITLE, exact=True,
                                  timeout=3.0)
        return ConeFavoriteDialog(self.dialog, win)


class ConeDialog(CylinderDialog):
    """The whole NX Cone dialog and its group objects."""

    TITLE = CONE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = ConeType(self)
        self.axis = ConeAxis(self)
        self.dimensions = ConeDimensions(self)
        self.arcs = ConeArcs(self)
        self.arc = self.arcs
        self.base_arc = self.arcs.base
        self.top_arc = self.arcs.top
        self.boolean = ConeBoolean(self)
        self.settings = ConeSettings(self)
        self.footer = ConeFooter(self)
        self.dialog_options = ConeDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "ConeDialog":
        """Return the open Cone dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for query in ("Cone", "cone"):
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
                raise RuntimeError("Cone dialog did not appear")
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
            raise LookupError("Cone label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()
