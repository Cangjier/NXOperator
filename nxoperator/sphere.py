"""Objects for the NX 2606 **Sphere** dialog.

The command is opened from Home > Base > More > Sphere or from the command
search (Ctrl+Space, ``Sphere``).  The module wraps the dialog as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    sphere = op.open_sphere()
    sphere.type.set_type("Center Point and Diameter")
    sphere.center.point.set(0, 0, 0)        # Point dialog, WCS coordinates
    sphere.dimensions.diameter.set(60)
    sphere.boolean.set_mode("Unite")
    sphere.boolean.select_body_at(900, 500)
    sphere.settings.set_associative(True)
    sphere.footer.apply()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Sphere``.

* **Type** - ``Center Point and Diameter`` and ``Arc`` (plus
  ``Show Shortcuts`` in the same dropdown).
* **Center Point** (Diameter type) - ``Specify Point`` with its icon-only
  quick palette and the standard 15-method **Point** dialog.
* **Arc** (Arc type) - ``Select Arc (n)``.
* **Dimension** - ``Diameter``.
* **Boolean** - ``None`` / ``Unite`` / ``Subtract`` / ``Intersect``; a
  ``Select Body (n)`` row appears for the three boolean operations.
* **Settings** (Diameter type) - ``Associative Center Point`` and
  ``Show Result``; the Arc type shows only ``Show Result``.
* **Footer** - Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Sphere (Less) / Sphere (More), Save Favorite,
  Save Favorite As..., Collapse Dialog, Reset, Help (F1)), Help and Close.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .cylinder import (
    CYLINDER_BOOLEANS,
    CYLINDER_POINT_QUICK_METHODS,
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
)
from .cone import ConeSelection
from .trim import (
    TrimSelection,
    TrimValue,
    _canonical,
    _label_key,
)
from .window import Window

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "SPHERE_TITLE",
    "SPHERE_TYPES",
    "SPHERE_BOOLEANS",
    "SPHERE_GEAR_ITEMS",
    "SPHERE_POINT_QUICK_METHODS",
    "SphereDialog",
    "SphereType",
    "SphereMenu",
    "SphereCenter",
    "SpherePointRow",
    "SphereDimensions",
    "SphereArc",
    "SphereBoolean",
    "SphereCheck",
    "SphereSettings",
    "SphereFooter",
    "SphereFavoriteDialog",
    "SphereDialogOptions",
]

SPHERE_TITLE = "Sphere"

#: The types offered by the top dropdown, in NX 2606 order.
SPHERE_TYPES = ("Center Point and Diameter", "Arc")

#: The Boolean dropdown values.
SPHERE_BOOLEANS = CYLINDER_BOOLEANS

#: The rows of the title-bar gear menu.
SPHERE_GEAR_ITEMS = (
    "Sphere (Less)",
    "Sphere (More)",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: The Point row's icon-only quick palette; the Sphere dialog uses the same
#: 322 px layout as Cylinder, so the observed offsets are shared.
SPHERE_POINT_QUICK_METHODS = CYLINDER_POINT_QUICK_METHODS


class SphereMenu(CylinderMenu):
    """A popup menu opened from the Sphere dialog."""


class SphereType(CylinderType):
    """The top dropdown (Center Point and Diameter / Arc)."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in SPHERE_TYPES}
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
                raise LookupError("Sphere type row not found")
            return after_title[0]
        return matches[0]

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self._type_line(lines=lines)

    def value(self) -> str | None:
        line = self.line()
        canonical = _canonical(line.text, SPHERE_TYPES)
        return canonical if canonical is not None else line.text.strip()

    mode = value

    def open_menu(self) -> SphereMenu:
        line = self.line()
        self.window.focus()
        self.op.click(int(line.center[0]) + 120,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in SPHERE_TYPES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if self.window.rect.x - 40 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and line.y - 8 <= item.y <= line.y + 240
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Sphere type menu did not open")
        return SphereMenu(self.dialog, line.y, popup,
                          (self.window.rect.x + 36, self.window.rect.y + 12))

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), SPHERE_TYPES)
        if canonical is None:
            raise ValueError("unknown Sphere type: %r" % name)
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


class SpherePointRow(CylinderPointRow):
    """The ``Specify Point`` row of the Center Point group."""

    def open_dialog(self):
        """Alias for :meth:`point_dialog` (the standard Point window)."""
        return self.point_dialog()


class SphereCenter:
    """The Center Point group: the Specify Point row."""

    def __init__(self, dialog: "SphereDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.point = SpherePointRow(dialog, "Specify Point")

    def expand(self) -> None:
        lines = self.dialog.read_lines()
        if any(_label_key("Specify Point") in _label_key(line.text)
               for line in lines):
            return
        header = next((line for line in lines
                       if _label_key(line.text) == _label_key("Center Point")),
                      None)
        if header is None:
            raise LookupError("Sphere Center Point group not found")
        self.dialog.window.focus()
        self.op.click(*header.center)
        self.op.wait(0.5)

    def set(self, x: float, y: float, z: float) -> None:
        """Set the center through the standard Point dialog."""
        self.point.set(x, y, z)


class SphereDimensions:
    """The Dimension group: the Diameter row."""

    def __init__(self, dialog: "SphereDialog") -> None:
        self.dialog = dialog
        self.diameter = TrimValue(dialog, "Diameter")

    def values(self) -> dict[str, float | None]:
        def safe(field) -> float | None:
            try:
                return field.value()
            except LookupError:
                return None
        return {"diameter": safe(self.diameter)}


class SphereArc(TrimSelection):
    """The ``Select Arc (n)`` row of the Arc type."""


class SphereBoolean(CylinderBoolean):
    """The Boolean group: mode dropdown and the Select Body row."""

    def __init__(self, dialog: "SphereDialog") -> None:
        super().__init__(dialog)
        # As on the Cone dialog, the picker becomes active through the
        # body-selection icon at the far right of the row.
        self.body = ConeSelection(dialog, "Select Body")


class SphereCheck(CylinderCheck):
    """A checkbox whose label text is teal, like ``Associative Center``."""


class SphereSettings(CylinderSettings):
    """The Settings group: Associative Center Point and Show Result."""

    def __init__(self, dialog: "SphereDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        from .block import BlockFold
        self.fold = BlockFold(
            dialog, "Settings",
            ("Associative Center Point", "Show Result"))
        self.associative = SphereCheck(dialog, "Associative Center Point")
        self.show_result = self._show_result_button(dialog)

    @staticmethod
    def _show_result_button(dialog):
        from .trim import TrimRowButton
        return TrimRowButton(dialog, "Show Result")


class SphereFooter(CylinderFooter):
    """Footer: Show Result, OK, Apply, Cancel."""


class SphereFavoriteDialog(CylinderFavoriteDialog):
    """The ``Save Favorite As`` window opened from the Sphere gear menu."""


class SphereDialogOptions(CylinderDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> SphereMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in SPHERE_GEAR_ITEMS}
        known.update({"savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 120 <= item.x <= window.rect.x + 330
                 and window.rect.y + 18 <= item.y <= window.rect.y + 320
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Sphere Dialog Options menu did not open")
        return SphereMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if "associativecenterpoint" in keys else "Less"

    def set_style(self, style: str) -> str:
        match = _canonical(str(style), ("Less", "More"))
        if match is None:
            raise ValueError("unknown Sphere dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Sphere (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    def save_favorite_as(self) -> SphereFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(SphereFavoriteDialog.TITLE, exact=True,
                                  timeout=3.0)
        return SphereFavoriteDialog(self.dialog, win)


class SphereDialog(CylinderDialog):
    """The whole NX Sphere dialog and its group objects."""

    TITLE = SPHERE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = SphereType(self)
        self.center = SphereCenter(self)
        self.dimensions = SphereDimensions(self)
        self.arc = SphereArc(self, "Select Arc")
        self.boolean = SphereBoolean(self)
        self.settings = SphereSettings(self)
        self.footer = SphereFooter(self)
        self.dialog_options = SphereDialogOptions(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "SphereDialog":
        """Return the open Sphere dialog, opening the command if needed."""
        from .window import windows

        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            for query in ("Sphere", "sphere"):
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
                raise RuntimeError("Sphere dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)
