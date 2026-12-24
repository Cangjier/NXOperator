"""Objects for the NX 2606 **Cylinder** dialog.

The command is opened from Home > Base > More > Cylinder or from the command
search (Ctrl+Space, ``Cylinder``).  The module wraps the dialog as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    cyl = op.open_cylinder()
    cyl.type.set_type("Axis, Diameter, and Height")
    cyl.axis.vector.choice("/ZC-axis")     # Vector dialog
    cyl.axis.point.set(0, 0, 0)            # Point dialog, WCS coordinates
    cyl.dimensions.diameter.set(40)
    cyl.dimensions.height.set(50)
    cyl.boolean.set_mode("Unite")
    cyl.boolean.select_body_at(900, 500)
    cyl.settings.set_associative(True)
    cyl.footer.apply()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Cylinder``.

* **Type** - ``Axis, Diameter, and Height`` and ``Arc and Height`` (plus
  ``Show Shortcuts`` in the same dropdown).
* **Axis** (axis mode) - ``Specify Vector`` with its icon-only quick palette
  and the **Vector** dialog (Fixed, Inferred Vector, Two Points, At Angle to
  XC, Curve/Axis Vector, On Curve Vector, Face/Plane Normal, the six axes,
  View Direction, By Coefficients, By Expression), and ``Specify Point`` with
  its quick palette and the standard 15-method **Point** dialog.
* **Arc** (arc mode) - ``Select Arc (n)`` and ``Reverse Direction``.
* **Dimensions** - ``Diameter`` and ``Height`` in axis mode; only ``Height``
  in arc mode.
* **Boolean** - ``None`` / ``Unite`` / ``Subtract`` / ``Intersect``; a
  ``Select Body (n)`` row appears for the three boolean operations.
* **Settings** (axis mode) - ``Associative Axis`` and ``Show Result``.
* **Footer** - Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Cylinder (Less) / Cylinder (More), Save Favorite,
  Save Favorite As..., Collapse Dialog, Reset, Help (F1)), Help and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .block import (
    BlockFold,
    BlockFooter,
    BlockPointRow,
)
from .revolve import RevolveVectorDialog
from .trim import (
    TrimChoice,
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "CYLINDER_TYPES",
    "CYLINDER_BOOLEANS",
    "CYLINDER_GEAR_ITEMS",
    "CYLINDER_VECTOR_TYPES",
    "CYLINDER_VECTOR_MENU",
    "CYLINDER_VECTOR_QUICK_METHODS",
    "CYLINDER_POINT_QUICK_METHODS",
    "CylinderDialog",
    "CylinderType",
    "CylinderMenu",
    "CylinderAxis",
    "CylinderVector",
    "CylinderVectorDialog",
    "CylinderPointRow",
    "CylinderDimensions",
    "CylinderArc",
    "CylinderBoolean",
    "CylinderCheck",
    "CylinderSettings",
    "CylinderFooter",
    "CylinderFavoriteDialog",
    "CylinderDialogOptions",
]

#: The types offered by the top dropdown, in NX 2606 order.
CYLINDER_TYPES = ("Axis, Diameter, and Height", "Arc and Height")

#: The Boolean dropdown values.
CYLINDER_BOOLEANS = ("None", "Unite", "Subtract", "Intersect")

#: The rows of the title-bar gear menu.
CYLINDER_GEAR_ITEMS = (
    "Cylinder (Less)",
    "Cylinder (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: The methods of the Vector dialog's Type dropdown.
CYLINDER_VECTOR_TYPES = (
    "Fixed",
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

#: The Type menu also contains this toggle row.
CYLINDER_VECTOR_MENU = CYLINDER_VECTOR_TYPES + ("Show Shortcuts",)

#: Icon-only vector quick palette, in NX 2606 order, and its screen offsets
#: below the row centre on a 1832x1026 desktop.
CYLINDER_VECTOR_QUICK_METHODS = {
    "inferred": 39, "two_points": 68, "curve_axis": 99,
    "on_curve": 135, "face_normal": 165, "xc": 195, "yc": 228,
    "zc": 261, "-xc": 291, "-yc": 324, "-zc": 357,
    "view_direction": 387, "shortcuts": 417,
}

#: Icon-only point quick palette, in NX 2606 order, and its screen offsets.
CYLINDER_POINT_QUICK_METHODS = {
    "inferred": 34, "cursor_location": 64, "existing": 94,
    "end": 124, "control": 164, "intersection": 194,
    "arc_center": 224, "quadrant": 254, "on_curve": 284,
    "on_face": 324, "pole": 354, "spline_defining": 384,
    "shortcuts": 414,
}

#: Quick palette keys accepted by :meth:`CylinderVector.choose_quick_method`.
_VECTOR_QUICK_ALIASES = {
    "inferred": "inferred", "inferredvector": "inferred",
    "two points": "two_points", "twopoints": "two_points",
    "curve/axis vector": "curve_axis", "curveaxis": "curve_axis",
    "curve_axis": "curve_axis",
    "on curve vector": "on_curve", "oncurve": "on_curve",
    "face/plane normal": "face_normal", "facenormal": "face_normal",
    "xc": "xc", "xc-axis": "xc", "xcaxis": "xc",
    "yc": "yc", "yc-axis": "yc", "ycaxis": "yc",
    "zc": "zc", "zc-axis": "zc", "zcaxis": "zc",
    "-xc": "-xc", "-xc-axis": "-xc", "-xcaxis": "-xc",
    "-yc": "-yc", "-yc-axis": "-yc", "-ycaxis": "-yc",
    "-zc": "-zc", "-zc-axis": "-zc", "-zcaxis": "-zc",
    "view direction": "view_direction", "viewdirection": "view_direction",
    "show shortcuts": "shortcuts", "shortcuts": "shortcuts",
}

#: Quick palette keys accepted by :meth:`CylinderPointRow.choose_quick_method`.
_POINT_QUICK_ALIASES = {
    "inferred": "inferred", "inferredpoint": "inferred",
    "cursor location": "cursor_location", "cursorlocation": "cursor_location",
    "existing": "existing", "existingpoint": "existing",
    "end": "end", "endpoint": "end",
    "control": "control", "controlpoint": "control",
    "intersection": "intersection", "intersectionpoint": "intersection",
    "arc/ellipse/sphere center": "arc_center",
    "arcellipsespherecenter": "arc_center", "arccenter": "arc_center",
    "quadrant": "quadrant", "quadrantpoint": "quadrant",
    "on curve/edge": "on_curve", "oncurve": "on_curve",
    "point on curve/edge": "on_curve",
    "on face": "on_face", "onface": "on_face", "point on face": "on_face",
    "pole": "pole",
    "spline defining point": "spline_defining",
    "splinedefiningpoint": "spline_defining",
    "show shortcuts": "shortcuts", "shortcuts": "shortcuts",
}


def _quick_key(method: str, aliases: dict[str, str]) -> str:
    raw = str(method).strip().lower().replace("_", " ")
    key = aliases.get(raw)
    if key is None:
        key = aliases.get(raw.replace(" ", ""))
    if key is None:
        normalized = raw.replace(" ", "").replace("-", "")
        for alias, value in aliases.items():
            if alias.replace(" ", "").replace("-", "") == normalized:
                key = value
                break
    if key is None:
        raise ValueError("unknown quick method: %r" % method)
    return key


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9\-]", "", str(text).lower())


def _type_menu_match(wanted: str, text: str) -> bool:
    """Match a Type row even with OCR/icon prefixes, keeping the sign.

    NX prefixes icon-only glyphs that OCR reads as ``zq`` / ``xC``, and the
    minus variants (``-ZC-axis``) must not be confused with ``ZC-axis``.
    """
    seen = _norm(text)
    if not wanted or not seen.endswith(wanted):
        return False
    if len(seen) > len(wanted):
        previous = seen[-len(wanted) - 1]
        if previous == "-" and not wanted.startswith("-"):
            return False
    return True


def _canonical_vector_type(text: str) -> str:
    canonical = _canonical(text, CYLINDER_VECTOR_TYPES)
    if canonical is not None:
        return canonical
    key = _norm(text)
    if "fix" in key or key in ("dted", "ted", "ixed"):
        return "Fixed"
    for name in CYLINDER_VECTOR_TYPES:
        if _type_menu_match(_norm(name), text):
            return name
    return {
        "xc": "XC-axis", "yc": "YC-axis", "zc": "ZC-axis",
        "-xc": "-XC-axis", "-yc": "-YC-axis", "-zc": "-ZC-axis",
    }.get(key, text.strip())


class CylinderMenu(TrimMenu):
    """A popup menu opened from the Cylinder dialog."""


class CylinderType(_TrimPart):
    """The top dropdown (Axis, Diameter, and Height / Arc and Height)."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in CYLINDER_TYPES}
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
                raise LookupError("Cylinder type row not found")
            return after_title[0]
        return matches[0]

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self._type_line(lines=lines)

    def value(self) -> str | None:
        line = self.line()
        canonical = _canonical(line.text, CYLINDER_TYPES)
        return canonical if canonical is not None else line.text.strip()

    mode = value

    def open_menu(self) -> CylinderMenu:
        line = self.line()
        self.window.focus()
        self.op.click(int(line.center[0]) + 120,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in CYLINDER_TYPES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and line.y - 8 <= item.y <= line.y + 240
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Cylinder type menu did not open")
        return CylinderMenu(self.dialog, line.y, popup,
                            (self.window.rect.x + 36, self.window.rect.y + 12))

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), CYLINDER_TYPES)
        if canonical is None:
            raise ValueError("unknown Cylinder type: %r" % name)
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


class CylinderVectorDialog(RevolveVectorDialog):
    """The small **Vector** window opened from ``Specify Vector``."""

    TITLE = "Vector"

    def type(self) -> str:
        """Read the visible Type row (Fixed when NX renders it poorly)."""
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        for item in lines:
            if item.y <= self.window.rect.y + 20:
                continue
            text = item.text.strip()
            if not text:
                continue
            return _canonical_vector_type(text)
        return ""

    def type_value(self) -> str:
        return self.type()

    def set_type(self, name: str) -> None:
        canonical = _canonical(name, CYLINDER_VECTOR_TYPES) or str(name)
        if self.type() == canonical:
            return
        menu = self.open_type_menu()
        wanted = _norm(canonical)
        matches = [line for line in menu._lines
                   if _type_menu_match(wanted, line.text)]
        if not matches:
            menu.close()
            raise LookupError("Vector type %r not found in the Type menu" % name)
        # The popup overlaps the dialog; the menu row sits below the dialog's
        # own title and the OCR often prefixes icon-free glyphs (zq, xC ...).
        line = sorted(matches, key=lambda item: (item.y, item.x))[-1]
        self.op.click(*line.center)
        self.op.move(900, 950)
        self.op.wait(0.7)
        menu._open = False
        self.refresh()

    set = set_type

    choose_type = set_type


class CylinderVector(_TrimPart):
    """The ``Specify Vector`` row of the Axis group."""

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Vector", contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def open_dialog(self) -> CylinderVectorDialog:
        """Click the Vector Dialog (``...``) icon and return the **Vector**."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        for _ in range(40):
            win = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == CylinderVectorDialog.TITLE), None)
            if win is not None:
                return CylinderVectorDialog(self.dialog, win)
            time.sleep(0.25)
        raise RuntimeError("Cylinder: Vector window did not appear")

    def open_quick_menu(self) -> None:
        """Open the icon-only quick palette on the right of the row."""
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


class CylinderPointRow(BlockPointRow):
    """The ``Specify Point`` row of the Axis group, with its quick palette."""

    def open_quick_menu(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 22,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.9)

    def choose_quick_method(self, method: str) -> str:
        key = _quick_key(method, _POINT_QUICK_ALIASES)
        offset = CYLINDER_POINT_QUICK_METHODS[key]
        line = self.line()
        self.window.focus()
        arrow_x = self.window.rect.x + self.window.rect.width - 22
        anchor_y = line.y + max(4, line.height // 2)
        self.op.click(arrow_x, anchor_y)
        self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + offset)
        self.op.wait(0.8)
        return key


class CylinderAxis:
    """The Axis group: vector and point rows."""

    def __init__(self, dialog: "CylinderDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.vector = CylinderVector(dialog)
        self.point = CylinderPointRow(dialog, "Specify Point")

    def exists(self) -> bool:
        if self.vector.exists():
            return True
        try:
            self.expand()
        except Exception:
            pass
        return self.vector.exists()

    def expand(self) -> None:
        lines = self.dialog.read_lines()
        if any(_label_key("Specify Vector") in _label_key(line.text)
               for line in lines):
            return
        header = next((line for line in lines
                       if _label_key(line.text) == _label_key("Axis")), None)
        if header is None:
            raise LookupError("Cylinder Axis group not found")
        self.dialog.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.5)


class CylinderDimensions:
    """Diameter / Height rows (only Height in Arc and Height mode)."""

    def __init__(self, dialog: "CylinderDialog") -> None:
        self.dialog = dialog
        self.diameter = TrimValue(dialog, "Diameter")
        self.height = TrimValue(dialog, "Height")

    def values(self) -> dict[str, float | None]:
        def safe(field) -> float | None:
            try:
                return field.value()
            except LookupError:
                return None
        return {"diameter": safe(self.diameter), "height": safe(self.height)}


class CylinderArc(TrimSelection):
    """The ``Select Arc (n)`` row of the Arc group."""

    def __init__(self, dialog: "CylinderDialog") -> None:
        super().__init__(dialog, "Select Arc")
        self.reverse_direction = TrimRowButton(dialog, "Reverse Direction")

    def reverse(self) -> None:
        self.reverse_direction.click()


class CylinderCheck(TrimCheck):
    """A checkbox whose label text is teal, like ``Associative Axis``.

    The base :class:`TrimCheck` scans from the checkbox into the label, so the
    teal label glyphs would be counted as a check mark.  Cylinder labels start
    at the OCR ``x``; the box itself sits 14-24 px to the left of it, so the
    scan is limited to that box.
    """

    def _checkbox_point(self, line):
        rect = self.window.rect
        x = max(rect.x + 5, min(int(line.x) - 14, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def _checkbox_checked(self, line) -> bool:
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
        # Scan only the inside of the box: the border is dark teal too, and
        # hovering / focusing the row fills the box with a light mint tint.
        x0 = max(rect.x + 4, int(line.x) - 11)
        x1 = min(rect.x + rect.width - 1, int(line.x) - 6)
        y0 = max(rect.y, int(line.y) + 5)
        y1 = min(rect.y + rect.height - 1, int(line.y + line.height) - 4)
        hits = 0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                # The teal check mark (0,121,147) is much greener than the
                # light mint focus fill (209,255,242) and the dark grey-blue
                # box border (98,98,121).
                if g > r + 40 and g < 200 and b > 100:
                    hits += 1
        return hits >= 2


class CylinderBoolean:
    """The Boolean group: mode dropdown and the Select Body row."""

    def __init__(self, dialog: "CylinderDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.choice = TrimChoice(dialog, "Boolean", CYLINDER_BOOLEANS,
                                 occurrence=1)
        self.body = TrimSelection(dialog, "Select Body")

    def mode(self) -> str | None:
        return self.choice.mode()

    def set_mode(self, mode: str) -> str:
        canonical = _canonical(str(mode), CYLINDER_BOOLEANS)
        if canonical is None:
            raise ValueError("unknown Cylinder Boolean mode: %r" % mode)
        if canonical != self.mode():
            self.choice.set_mode(canonical)
            self.op.wait(0.8)
        return canonical

    set = set_mode

    def body_count(self) -> int:
        try:
            return self.body.count()
        except LookupError:
            return 0

    def select_body_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.body.select_at(x, y, settle=settle)

    def clear_body(self) -> None:
        try:
            self.body.clear()
        except LookupError:
            pass


class CylinderSettings:
    """The Settings group: Associative Axis and Show Result."""

    def __init__(self, dialog: "CylinderDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = BlockFold(
            dialog, "Settings",
            ("Associative Axis", "Show Result"))
        self.associative = CylinderCheck(dialog, "Associative Axis")
        self.show_result = TrimRowButton(dialog, "Show Result")

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def associative_checked(self) -> bool | None:
        try:
            return self.associative.checked()
        except LookupError:
            return None

    def set_associative(self, checked: bool) -> None:
        self.fold.expand()
        self.associative.set_checked(checked)


class CylinderFooter(BlockFooter):
    """Footer: Show Result, OK, Apply, Cancel."""


class CylinderFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the Cylinder gear menu."""


class CylinderDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> CylinderMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in CYLINDER_GEAR_ITEMS}
        known.update({"savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 330
                 and window.rect.y + 18 <= item.y <= window.rect.y + 320
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Cylinder Dialog Options menu did not open")
        return CylinderMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "associativeaxis" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Cylinder dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Cylinder (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> CylinderFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(CylinderFavoriteDialog.TITLE, exact=True,
                                  timeout=3.0)
        return CylinderFavoriteDialog(self.dialog, win)


class CylinderDialog:
    """The whole NX Cylinder dialog and its group objects."""

    TITLE = "Cylinder"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = CylinderType(self)
        self.axis = CylinderAxis(self)
        self.dimensions = CylinderDimensions(self)
        self.arc = CylinderArc(self)
        self.boolean = CylinderBoolean(self)
        self.settings = CylinderSettings(self)
        self.footer = CylinderFooter(self)
        self.dialog_options = CylinderDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "CylinderDialog":
        """Return the open Cylinder dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for query in ("Cylinder", "cylinder"):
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
                raise RuntimeError("Cylinder dialog did not appear")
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
            raise LookupError("Cylinder label %r not found" % needle)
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
