"""Objects for the NX 2606 **Datum CSYS** dialog.

The command is reached from Home > Datum > Datum CSYS (the Datum group is a
dropdown under Construction) and opens a 322 px wide docked window titled
``Datum CSYS``.  The NX 2606 dialog differs from the older CSYS dialog: the
Type dropdown has fifteen types plus a **Show Shortcuts** toggle, the three
numeric/hand-picked types have Point / Vector / Plane rows with the standard
NX dialogs and icon palettes, and the Dynamic type carries a viewport
manipulator::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    csys = op.open_datum_csys()
    csys.type.set("Origin, X-point, Y-point")
    csys.rows.origin.set(0, 0, 0)          # Point dialog
    csys.rows.x_point.set(40, 0, 0)
    csys.rows.y_point.set(0, 30, 0)
    csys.settings.scale_factor.set(2)
    csys.footer.ok()

Every action is real UI input (OCR + pointer + keyboard); no NX SDK is used.

* **Type** - Dynamic, Inferred, Origin/X-point/Y-point, X-axis/Y-axis/Origin,
  Z-axis/X-axis/Origin, Z-axis/Y-axis/Origin, CSYS of Object,
  Plane/X-axis/Point, Plane/Y-axis/Point, Three Planes, Absolute CSYS,
  CSYS of Current View, Offset CSYS, PQR, Euler/Tait-Bryan Angles and the
  Show/Hide Shortcuts toggle.
* **Reference CSYS** - WCS / Absolute - Displayed Part / Selected CSYS.
  Selecting ``Selected CSYS`` adds the ``Select Reference CSYS (n)`` row and
  enables **Associative**.
* **Manipulator** - the Dynamic type's ``Specify Orientation`` row, its
  Point Dialog (``...``) button, the Manipulator show/hide button and the
  viewport origin handle's direct-entry X/Y/Z fields.
* **Rows** - every Type-specific ``Specify Point`` / ``Specify Vector`` /
  ``Specify Plane`` / ``Select Object`` / ``Select Reference CSYS`` row is an
  object with activate, pick, count, reverse, Point/Vector/Plane dialog and
  icon-palette methods.
* **Settings** - Associative (enabled for ``Selected CSYS``) and Scale Factor.
* **Footer** - OK / Apply / Cancel.  Title bar - Reset, Help, Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .block import (
    BLOCK_POINT_TYPES,
    BlockPointDialog,
)
from .cylinder import (
    CYLINDER_POINT_QUICK_METHODS,
    CYLINDER_VECTOR_QUICK_METHODS,
    _POINT_QUICK_ALIASES,
    _VECTOR_QUICK_ALIASES,
    _quick_key,
)
from .revolve import RevolveVectorDialog
from .trim import (
    TrimCheck,
    TrimFooter,
    TrimMenu,
    TrimPlaneDialog,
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
    "DATUM_CSYS_TITLE",
    "DATUM_CSYS_TYPES",
    "DATUM_CSYS_MENU",
    "DATUM_CSYS_REFERENCES",
    "DATUM_CSYS_OFFSET_ORDERS",
    "DATUM_CSYS_OFFSET_OPTIONS",
    "DATUM_CSYS_PQR_AXES",
    "DATUM_CSYS_PQR_PLANES",
    "DATUM_CSYS_PQR_PLANES_BY_AXIS",
    "DATUM_CSYS_EULER_SEQUENCES",
    "DatumCsysMenu",
    "DatumCsysType",
    "DatumCsysReference",
    "DatumCsysFold",
    "DatumCsysChoice",
    "DatumCsysSettings",
    "DatumCsysRow",
    "DatumCsysPointRow",
    "DatumCsysVectorRow",
    "DatumCsysPlaneRow",
    "DatumCsysObjectRow",
    "DatumCsysCsysRow",
    "DatumCsysPoints",
    "DatumCsysAxes",
    "DatumCsysPlanePoint",
    "DatumCsysThreePlanes",
    "DatumCsysPqr",
    "DatumCsysEuler",
    "DatumCsysOffset",
    "DatumCsysManipulator",
    "DatumCsysRows",
    "DatumCsysDialog",
]

DATUM_CSYS_TITLE = "Datum CSYS"

#: The Type dropdown of the NX 2606 Datum CSYS dialog, in menu order.  There
#: are fewer types than in the older CSYS dialog (no X-axis/Y-axis pair
#: without an Origin, no Z-axis/X-point, no Point/Perpendicular Curve and no
#: Plane and Vector).
DATUM_CSYS_TYPES = (
    "Dynamic",
    "Inferred",
    "Origin, X-point, Y-point",
    "X-axis, Y-axis, Origin",
    "Z-axis, X-axis, Origin",
    "Z-axis, Y-axis, Origin",
    "CSYS of Object",
    "Plane, X-axis, Point",
    "Plane, Y-axis, Point",
    "Three Planes",
    "Absolute CSYS",
    "CSYS of Current View",
    "Offset CSYS",
    "PQR",
    "Euler/Tait-Bryan Angles",
)

#: The Type menu and its Show/Hide Shortcuts toggle row.
DATUM_CSYS_MENU = DATUM_CSYS_TYPES + ("Show Shortcuts",)

#: Reference CSYS dropdown of the Dynamic (and Offset/Euler) types.
DATUM_CSYS_REFERENCES = (
    "WCS",
    "Absolute - Displayed Part",
    "Selected CSYS",
)

#: The Offset from CSYS order radio group.
DATUM_CSYS_OFFSET_ORDERS = ("Translate First", "Rotate First")

#: Offset dropdown of the Offset CSYS Translation group.
DATUM_CSYS_OFFSET_OPTIONS = ("Cartesian", "At Selected Point")

#: Q-Point axis radios of the PQR type.
DATUM_CSYS_PQR_AXES = ("X-axis", "Y-axis", "Z-axis")

#: R-Point plane radios of the PQR type.  Only the two planes containing the
#: chosen Q axis are shown; see :data:`DATUM_CSYS_PQR_PLANES_BY_AXIS`.
DATUM_CSYS_PQR_PLANES = ("X-Y plane", "X-Z plane", "Y-Z plane")

#: The two R-Point plane choices for each Q-Point axis.
DATUM_CSYS_PQR_PLANES_BY_AXIS = {
    "X-axis": ("X-Y plane", "X-Z plane"),
    "Y-axis": ("X-Y plane", "Y-Z plane"),
    "Z-axis": ("X-Z plane", "Y-Z plane"),
}

#: Euler/Tait-Bryan Sequence dropdown (six Euler orders then six Tait-Bryan).
DATUM_CSYS_EULER_SEQUENCES = (
    "Z-X-Z (Euler)",
    "X-Y-X (Euler)",
    "Y-Z-Y (Euler)",
    "Z-Y-Z (Euler)",
    "X-Z-X (Euler)",
    "Y-X-Y (Euler)",
    "X-Y-Z (Tait-Bryan)",
    "Z-Y-X (Tait-Bryan)",
    "Y-Z-X (Tait-Bryan)",
    "X-Z-Y (Tait-Bryan)",
    "Z-X-Y (Tait-Bryan)",
    "Y-X-Z (Tait-Bryan)",
)

#: Title-bar buttons (left to right): Reset, Help, Close.
_TITLEBAR_OFFSETS = {"reset": 64, "help": 39, "close": 18}

#: The row icon offsets from the dialog's right edge (measured on 1832x1026).
_DIALOG_DOTS = 78      # "..." Point / Vector / Plane dialog button
_DIALOG_QUICK = 22     # lightning / dropdown quick palette
_DIALOG_REVERSE = 103  # Reverse Direction (vector / plane rows only)


def _compact(text: str) -> str:
    """Letters/digits only, lower case: tolerant of OCR icons and dashes."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _type_index(text: str) -> int | None:
    """Return the Type menu index of an OCR line, or None."""
    key = _compact(text)
    if not key:
        return None
    for index, name in enumerate(DATUM_CSYS_TYPES):
        want = _compact(name)
        if key == want or (len(key) >= 8 and (key in want or want in key)):
            return index
    if "showshortcuts" in key or "hideshortcuts" in key:
        return len(DATUM_CSYS_TYPES)
    return None


def _offset_name(text: str) -> str:
    """Normalize the Offset dropdown value (``Cartesian`` etc.)."""
    return _canonical(text, DATUM_CSYS_OFFSET_OPTIONS) or str(text).strip()


class DatumCsysMenu(TrimMenu):
    """A popup menu opened from the Datum CSYS dialog."""

    def choose_type(self, name: str, *, op: "NXOperator") -> None:
        """Choose a Type row, falling back to a fitted row position.

        OCR sometimes drops ``Euler/Tait-Bryan Angles`` from the popup.  The
        menu rows are evenly spaced, so the missing row can be located from
        the rows that were recognised.
        """
        match = _canonical(name, DATUM_CSYS_TYPES)
        if match is not None:
            try:
                self.choose(match)
                return
            except LookupError:
                pass
        wanted_index = _type_index(name)
        if wanted_index is None:
            raise ValueError("unknown Datum CSYS type: %r" % name)
        known: list[tuple[int, "OcrLine"]] = []
        for line in self._lines:
            index = _type_index(line.text)
            if index is not None:
                known.append((index, line))
        if not known:
            raise LookupError("Datum CSYS Type menu rows were not readable")
        known.sort(key=lambda item: item[0])
        target = next((line for index, line in known if index == wanted_index), None)
        if target is None:
            x = known[0][1].x + 40
            if len(known) == 1:
                y = known[0][1].y + (wanted_index - known[0][0]) * 21.4
            else:
                (i0, l0), (i1, l1) = known[0], known[-1]
                slope = (l1.y - l0.y) / (i1 - i0)
                y = l0.y + (wanted_index - i0) * slope
            op.click(x, int(round(y)))
        else:
            op.click(*target.center)
        self._open = False


class DatumCsysType(_TrimPart):
    """The top Type dropdown of the Datum CSYS dialog."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 62
                   and _type_index(item.text) is not None
                   and "shortcut" not in _compact(item.text)]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0] if matches else None

    def shortcuts_shown(self, *, lines: Sequence["OcrLine"] | None = None) -> bool:
        return self._type_line(lines=lines) is None

    def value(self) -> str | None:
        line = self._type_line()
        if line is None:
            return None
        for name in DATUM_CSYS_TYPES:
            if _compact(name) == _compact(line.text):
                return name
        index = _type_index(line.text)
        return DATUM_CSYS_TYPES[index] if index is not None and index < len(
            DATUM_CSYS_TYPES) else line.text.strip()

    mode = value

    def open_menu(self) -> DatumCsysMenu:
        line = self._type_line()
        rect = self.window.rect
        row_y = line.y if line is not None else rect.y + 48
        point = (rect.x + rect.width - 25, row_y + 8)
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if rect.x - 45 <= item.x <= rect.x + rect.width + 5
                 and row_y - 4 <= item.y <= row_y + 470
                 and (_type_index(item.text) is not None
                      or "shortcut" in _compact(item.text))]
        if not popup:
            raise LookupError("Datum CSYS Type menu did not open")
        return DatumCsysMenu(self.dialog, row_y, popup, point)

    def set(self, name: str) -> str:
        match = _canonical(str(name), DATUM_CSYS_TYPES)
        if match is None:
            raise ValueError("unknown Datum CSYS type: %r" % name)
        if self.shortcuts_shown():
            self.hide_shortcuts()
        if self.value() == match:
            return match
        for _attempt in range(3):
            menu = self.open_menu()
            menu.choose_type(match, op=self.op)
            self.op.wait(1.0)
            self.dialog.refresh()
            if self.value() == match:
                return match
            self.op.chord("esc")
            self.op.wait(0.4)
        raise RuntimeError("could not set Datum CSYS type %r" % match)

    set_type = set
    set_mode = set
    choose = set

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        item = "Hide Shortcuts" if any(
            "hideshortcuts" in _compact(line.text) for line in menu._lines
        ) else "Show Shortcuts"
        try:
            menu.choose(item)
        except LookupError:
            # The toggle is always the last row; use the fitted position.
            rows = sorted(menu._lines, key=lambda line: line.y)
            target = rows[-1]
            self.op.click(target.center[0], target.y + 22)
        self.op.wait(0.9)
        self.dialog.refresh()

    def show_shortcuts(self) -> None:
        if not self.shortcuts_shown():
            self.toggle_shortcuts()

    def hide_shortcuts(self) -> None:
        if self.shortcuts_shown():
            self.toggle_shortcuts()


class DatumCsysReference(_TrimPart):
    """The ``Reference`` dropdown (WCS / Absolute - Displayed Part / Selected CSYS)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        headers = [item for item in source if _label_key(item.text) == "reference"]
        if not headers:
            raise LookupError("Reference label not found")
        header = sorted(headers, key=lambda item: (item.y, item.x))[0]
        same = [item for item in source
                if abs(item.y - header.y) <= 10 and item.x > header.x + 40]
        for item in sorted(same, key=lambda item: item.x):
            if _canonical(item.text, DATUM_CSYS_REFERENCES) is not None:
                return item
        for item in source:
            if _canonical(item.text, DATUM_CSYS_REFERENCES) is not None:
                return item
        raise LookupError("Reference dropdown value not found")

    def value(self) -> str | None:
        return _canonical(self.line().text, DATUM_CSYS_REFERENCES)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def open_menu(self) -> DatumCsysMenu:
        line = self.line()
        rect = self.window.rect
        point = (rect.x + 200, line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if rect.x - 30 <= item.x <= rect.x + rect.width + 5
                 and line.y - 4 <= item.y <= line.y + 180
                 and (_canonical(item.text, DATUM_CSYS_REFERENCES) is not None
                      or "selected" in _compact(item.text))]
        if not popup:
            raise LookupError("Reference CSYS menu did not open")
        return DatumCsysMenu(self.dialog, line.y, popup, point)

    def set(self, name: str) -> str:
        match = _canonical(str(name), DATUM_CSYS_REFERENCES)
        if match is None:
            raise ValueError("unknown Reference CSYS: %r" % name)
        if self.value() == match:
            return match
        menu = self.open_menu()
        try:
            menu.choose(match)
        except LookupError:
            menu.close()
            raise
        self.op.wait(0.9)
        self.dialog.refresh()
        return match

    set_mode = set
    choose = set
    mode = value


class DatumCsysChoice(_TrimPart):
    """A label + dropdown row such as ``Sequence`` or ``Offset``."""

    def __init__(self, dialog: "DatumCsysDialog", label: str,
                 options: Sequence[str]) -> None:
        super().__init__(dialog)
        self.label = label
        self.options = tuple(options)

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        lines = self.lines() if lines is None else list(lines)
        label = self.find(self.label, lines=lines)
        candidates = [item for item in lines
                      if abs(item.y - label.y) <= 10 and item.x > label.x + 30]
        for item in sorted(candidates, key=lambda item: item.x):
            if item.text.strip():
                return item
        raise LookupError("%s value not found" % self.label)

    def value(self) -> str | None:
        line = self.line()
        return _canonical(line.text, self.options) or line.text.strip()

    def open_menu(self) -> DatumCsysMenu:
        line = self.line()
        rect = self.window.rect
        point = (int(line.center[0]), int(line.y + max(4, line.height // 2)))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        keys = {_compact(item) for item in self.options}
        popup = [item for item in full
                 if rect.x - 40 <= item.x <= rect.x + rect.width + 5
                 and line.y - 4 <= item.y <= line.y + 380
                 and (_compact(item.text) in keys
                      or any(_compact(item.text) and
                             (_compact(item.text) in key or key in _compact(item.text))
                             for key in keys if len(key) >= 5))]
        if not popup:
            raise LookupError("%s menu did not open" % self.label)
        return DatumCsysMenu(self.dialog, line.y, popup, point)

    def set(self, name: str) -> str:
        match = _canonical(str(name), self.options)
        if match is None:
            raise ValueError("unknown %s value: %r" % (self.label, name))
        if self.value() == match:
            return match
        menu = self.open_menu()
        try:
            menu.choose(match)
        except LookupError:
            # Same evenly spaced fallback as the Type dropdown.
            wanted = self.options.index(match)
            known: list[tuple[int, "OcrLine"]] = []
            for line in menu._lines:
                for index, option in enumerate(self.options):
                    if _compact(line.text) == _compact(option):
                        known.append((index, line))
                        break
            known.sort(key=lambda item: item[0])
            if not known:
                menu.close()
                raise
            if len(known) == 1:
                index0, line0 = known[0]
                y = line0.y + (wanted - index0) * 21.4
            else:
                (i0, l0), (i1, l1) = known[0], known[-1]
                slope = (l1.y - l0.y) / max(1, i1 - i0)
                y = l0.y + (wanted - i0) * slope
            self.op.click(int(known[0][1].center[0]), int(round(y)))
            menu._open = False
        self.op.wait(0.8)
        self.dialog.refresh()
        return match

    set_mode = set
    choose = set
    mode = value


class DatumCsysFold(_TrimPart):
    """A collapsible Datum CSYS group (Settings, Translation, ...)."""

    def __init__(self, dialog: "DatumCsysDialog", label: str,
                 children: Sequence[str], *, occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.children = tuple(children)
        self.occurrence = occurrence

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def toggle(self) -> None:
        self.click()

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        wanted = {_label_key(name) for name in self.children}
        return any(item.y > header.y and item.y <= header.y + 150
                   and _label_key(item.text) in wanted
                   and abs(item.x - header.x) < 160 for item in lines)

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class DatumCsysSettings(_TrimPart):
    """The ``Settings`` group: Associative and Scale Factor."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)
        self.group = DatumCsysFold(dialog, "Settings",
                                   ("Associative", "Scale Factor"))
        self.associative = TrimCheck(dialog, "Associative")
        self.scale_factor = TrimValue(dialog, "Scale Factor")

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def expanded(self) -> bool:
        return self.group.expanded()

    def associative_available(self) -> bool:
        return self.associative.exists()

    def values(self) -> dict[str, float | None]:
        result: dict[str, float | None] = {"scale_factor": None}
        try:
            result["scale_factor"] = self.scale_factor.value()
        except LookupError:
            pass
        return result


class DatumCsysRow(_TrimPart):
    """A pick row: Specify Point / Vector / Plane or Select Object / CSYS."""

    KIND = "point"
    LABEL = "Specify Point"
    CONTAINS = True

    def __init__(self, dialog: "DatumCsysDialog", label: str | None = None,
                 *, group: str | None = None, occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label or self.LABEL
        self.group = group
        self.occurrence = occurrence
        self._prefix = "".join(self.label.split())

    # ------------------------------------------------------------- location
    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        if self.group is not None:
            wanted_group = _label_key(self.group)
            # Skip the Type combo at the top: "X-axis, Y-axis, Origin"
            # also contains "X-axis" and must not be taken as the group
            # header.
            candidates = [item for item in source
                          if item.y > self.window.rect.y + 60
                          and (_label_key(item.text) == wanted_group
                               or wanted_group in _label_key(item.text))]
            exact = [item for item in candidates
                     if _label_key(item.text) == wanted_group]
            header = (sorted(exact, key=lambda item: (item.y, item.x))[0]
                      if exact else
                      sorted(candidates, key=lambda item: (item.y, item.x))[0]
                      if candidates else None)
            if header is None:
                raise LookupError("Datum CSYS group %r not found" % self.group)
            rows = [item for item in source
                    if item.y > header.y and item.y < header.y + 90
                    and (wanted in _label_key(item.text)
                         or _label_key(item.text) == wanted)]
            rows.sort(key=lambda item: (item.y, item.x))
            if len(rows) <= self.occurrence:
                raise LookupError("Datum CSYS row %r not found" % self.label)
            return rows[self.occurrence]
        return self.find(self.label, index=self.occurrence,
                         contains=self.CONTAINS, lines=source)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        value = _count_of(self.row().text, self._prefix)
        return max(0, value)

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 0.8))
        self.dialog.refresh()
        return self.count()

    def _icon_point(self, offset: int) -> tuple[int, int]:
        line = self.row()
        return (self.window.rect.x + self.window.rect.width - offset,
                line.y + max(4, line.height // 2))

    def _wait_window(self, title: str, timeout: float = 18.0) -> Window:
        deadline = time.time() + timeout
        while time.time() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == title), None)
            if found is not None:
                return found
            time.sleep(0.25)
        raise RuntimeError("Datum CSYS %s window did not appear" % title)

    def point_dialog(self, timeout: float = 18.0) -> BlockPointDialog:
        self.window.focus()
        self.op.click(*self._icon_point(_DIALOG_DOTS))
        found = self._wait_window(BlockPointDialog.TITLE, timeout)
        found.focus()
        # The Datum CSYS dialog is hidden while the modal Point window is up;
        # do not refresh the parent until the Point dialog closes.
        return BlockPointDialog(self.dialog, found)

    def vector_dialog(self, timeout: float = 18.0) -> RevolveVectorDialog:
        self.window.focus()
        self.op.click(*self._icon_point(_DIALOG_DOTS))
        found = self._wait_window(RevolveVectorDialog.TITLE, timeout)
        found.focus()
        return RevolveVectorDialog(self.dialog, found)

    def plane_dialog(self) -> TrimPlaneDialog:
        self.window.focus()
        self.op.click(*self._icon_point(_DIALOG_DOTS))
        return TrimPlaneDialog.open(self.op)

    def reverse_direction(self) -> None:
        self.window.focus()
        self.op.click(*self._icon_point(_DIALOG_REVERSE))
        self.op.wait(0.7)

    # ------------------------------------------------------------ quick list
    def open_quick_menu(self) -> None:
        self.window.focus()
        self.op.click(*self._icon_point(_DIALOG_QUICK))
        self.op.wait(0.9)

    def choose_quick_method(self, method: str) -> str:
        if self.KIND == "point":
            key = _quick_key(method, _POINT_QUICK_ALIASES)
            offset = CYLINDER_POINT_QUICK_METHODS[key]
        else:
            key = _quick_key(method, _VECTOR_QUICK_ALIASES)
            offset = CYLINDER_VECTOR_QUICK_METHODS[key]
        arrow = self._icon_point(_DIALOG_QUICK)
        self.window.focus()
        self.op.click(*arrow)
        self.op.wait(0.9)
        self.op.click(arrow[0] - 20, arrow[1] + offset)
        self.op.wait(0.8)
        return key


class DatumCsysPointRow(DatumCsysRow):
    KIND = "point"
    LABEL = "Specify Point"

    def set(self, x: float, y: float, z: float) -> None:
        dialog = self.point_dialog()
        dialog.set(x, y, z)
        self.op.wait(0.8)
        self.dialog.refresh()

    def open_point_dialog(self) -> BlockPointDialog:
        return self.point_dialog()

    def choose_quick_method(self, method: str) -> str:
        return super().choose_quick_method(method)


class DatumCsysVectorRow(DatumCsysRow):
    KIND = "vector"
    LABEL = "Specify Vector"

    def choose_quick_method(self, method: str) -> str:
        return super().choose_quick_method(method)


class DatumCsysPlaneRow(DatumCsysRow):
    KIND = "plane"
    LABEL = "Specify Plane"


class DatumCsysObjectRow(DatumCsysRow):
    KIND = "object"
    LABEL = "Select Object"
    CONTAINS = True


class DatumCsysCsysRow(DatumCsysRow):
    KIND = "csys"
    LABEL = "Select Reference CSYS"
    CONTAINS = True


class _DatumCsysRadioGroup(_TrimPart):
    """A group of radios such as Translate First / Rotate First."""

    def __init__(self, dialog: "DatumCsysDialog", options: Sequence[str],
                 labels: Sequence[str] | None = None, *,
                 occurrence: int = 0, marker: str | None = None) -> None:
        super().__init__(dialog)
        self.options = tuple(options)
        self.labels = tuple(labels or options)
        self.occurrence = occurrence
        self.marker = marker

    def value(self) -> str | None:
        pairs = self._candidate_lines()
        if not pairs:
            return None
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        if shot is not None:
            for name, line in pairs:
                if self._radio_checked(shot, line):
                    return name
        # OCR cannot tell a filled radio from an empty one; without pixels
        # report the first candidate only as a best effort.
        return pairs[0][0]

    def _candidate_lines(self) -> list[tuple[str, "OcrLine"]]:
        lines = self.lines()
        if self.marker:
            marker = _label_key(self.marker)
            radio = [line for line in lines
                     if _label_key(line.text).endswith(marker)
                     and "specify" not in _label_key(line.text)]
            # One radio row: the OCR y values differ by a pixel between
            # columns, so order by x (left-to-right), exactly like the UI.
            radio.sort(key=lambda item: item.x)
            if len(radio) == len(self.options):
                return list(zip(self.options, radio))
            if len(radio) > 1:
                # Rows of PQR radios all share one y; filter to the first row.
                row_y = radio[0].y
                radio = [line for line in radio
                         if abs(line.y - row_y) <= 12]
                if len(radio) == len(self.options):
                    return list(zip(self.options, radio))
            return []
        pairs: list[tuple[str, "OcrLine"]] = []
        for line in lines:
            canonical = _canonical(line.text, self.options)
            if canonical is not None:
                pairs.append((canonical, line))
        return pairs

    def _radio_checked(self, shot, line: "OcrLine") -> bool:
        hits = 0
        for y in range(line.y, line.y + max(12, line.height)):
            for x in range(line.x - 24, line.x - 2):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if b > 110 and b > r + 60 and g > r + 25:
                    hits += 1
        return hits >= 2

    def set(self, name: str) -> str:
        match = _canonical(str(name), self.options)
        if match is None:
            raise ValueError("unknown option: %r" % name)
        if self.value() == match:
            return match
        candidates = self._candidate_lines()
        lines = [line for name, line in candidates if name == match]
        if not lines and self.marker:
            # OCR sometimes misreads X-Z / Y-Z (for example "X-Y plane");
            # the radios are still recognizable by their row, so pick the
            # wanted option by x order instead of by text.
            marker = _label_key(self.marker)
            lines = [line for line in self.lines()
                     if _label_key(line.text).endswith(marker)
                     and "specify" not in _label_key(line.text)]
            lines.sort(key=lambda item: item.x)
            wanted_index = self.options.index(match)
            if len(lines) > wanted_index:
                lines = [lines[wanted_index]]
        if not lines:
            raise LookupError("radio %r not found" % name)
        self.window.focus()
        self.op.click(*lines[0].center)
        self.op.wait(0.8)
        self.dialog.refresh()
        return match


class DatumCsysPoints(_TrimPart):
    """``Origin, X-point, Y-point``: three Specify Point rows."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)
        self.origin = DatumCsysPointRow(dialog, "Specify Point", group="Origin Point")
        self.x_point = DatumCsysPointRow(dialog, "Specify Point", group="X-axis Point")
        self.y_point = DatumCsysPointRow(dialog, "Specify Point", group="Y-axis Point")


class DatumCsysAxes(_TrimPart):
    """An axis-based type: Origin point plus two Specify Vector rows."""

    def __init__(self, dialog: "DatumCsysDialog", axis_groups: tuple[str, str]) -> None:
        super().__init__(dialog)
        self.origin = DatumCsysPointRow(dialog, "Specify Point", group="Origin Point")
        self.first = DatumCsysVectorRow(dialog, "Specify Vector", group=axis_groups[0])
        self.second = DatumCsysVectorRow(dialog, "Specify Vector", group=axis_groups[1])


class DatumCsysPlanePoint(_TrimPart):
    """``Plane, X-axis, Point`` / ``Plane, Y-axis, Point``."""

    def __init__(self, dialog: "DatumCsysDialog", axis_group: str) -> None:
        super().__init__(dialog)
        self.plane = DatumCsysPlaneRow(dialog, "Specify Plane", group="Plane for Z-axis")
        self.axis = DatumCsysVectorRow(dialog, "Specify Vector", group=axis_group)
        self.origin = DatumCsysPointRow(dialog, "Specify Point", group="Origin on Plane")


class DatumCsysThreePlanes(_TrimPart):
    """``Three Planes``: X/Y/Z direction plane rows."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)
        self.x = DatumCsysPlaneRow(dialog, "Specify Plane", group="Plane for X-direction")
        self.y = DatumCsysPlaneRow(dialog, "Specify Plane", group="Plane for Y-direction")
        self.z = DatumCsysPlaneRow(dialog, "Specify Plane", group="Plane for Z-direction")


class DatumCsysPqr(_TrimPart):
    """``PQR``: P point, Q point + axis radio, R point + plane radio."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)
        self.p = DatumCsysPointRow(dialog, "Specify Origin Point", group="P-Point")
        self.q = DatumCsysPointRow(dialog, "Specify Axis Point", group="Q-Point")
        self.r = DatumCsysPointRow(dialog, "Specify Plane Point", group="R-Point")
        self.q_axis = _DatumCsysRadioGroup(
            dialog, DATUM_CSYS_PQR_AXES, marker="axis")
        self.r_plane = _DatumCsysRadioGroup(
            dialog, DATUM_CSYS_PQR_PLANES, marker="plane")

    def set_q_axis(self, name: str) -> str:
        previous = self.q_axis.value()
        result = self.q_axis.set(name)
        if previous != result:
            # The R-Point plane pair follows the Q axis; keep the radio
            # object's choices in sync.
            self.r_plane.options = DATUM_CSYS_PQR_PLANES_BY_AXIS.get(
                result, DATUM_CSYS_PQR_PLANES)
        return result

    def r_plane_options(self) -> tuple[str, ...]:
        axis = self.q_axis.value() or "X-axis"
        return DATUM_CSYS_PQR_PLANES_BY_AXIS.get(axis, DATUM_CSYS_PQR_PLANES)

    def set_r_plane(self, name: str) -> str:
        options = self.r_plane_options()
        if _canonical(str(name), options) is None:
            raise ValueError(
                "R-Point plane %r is not offered for Q axis %r; choose one of %s"
                % (name, self.q_axis.value(), ", ".join(options)))
        self.r_plane.options = options
        return self.r_plane.set(name)


class DatumCsysEuler(_TrimPart):
    """``Euler/Tait-Bryan Angles``: reference, origin, sequence and angles."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)
        self.reference = DatumCsysReference(dialog)
        self.origin = DatumCsysPointRow(dialog, "Specify Origin Point", group="Origin")
        self.sequence = DatumCsysChoice(
            dialog, "Sequence", DATUM_CSYS_EULER_SEQUENCES)
        self.first_rotation = TrimValue(dialog, "First Rotation")
        self.second_rotation = TrimValue(dialog, "Second Rotation")
        self.third_rotation = TrimValue(dialog, "Third Rotation")


class DatumCsysOffset(_TrimPart):
    """``Offset CSYS``: reference, order, translation and rotation."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)
        self.reference = DatumCsysReference(dialog)
        self.order = _DatumCsysRadioGroup(dialog, DATUM_CSYS_OFFSET_ORDERS)
        self.group = DatumCsysFold(dialog, "Translation",
                                   ("Offset", "X", "Y", "Z", "Specify Point"))
        self.offset = DatumCsysChoice(
            dialog, "Offset", DATUM_CSYS_OFFSET_OPTIONS)
        self.x = TrimValue(dialog, "X")
        self.y = TrimValue(dialog, "Y")
        self.z = TrimValue(dialog, "Z")
        self.angle_x = TrimValue(dialog, "Angle X")
        self.angle_y = TrimValue(dialog, "Angle Y")
        self.angle_z = TrimValue(dialog, "Angle Z")
        self.point = DatumCsysPointRow(dialog, "Specify Point", group="Translation")


class DatumCsysManipulator(_TrimPart):
    """The Dynamic ``Specify Orientation`` row, its Point Dialog and toggle."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find("Specify Orientation", contains=True, lines=lines)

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

    def point_dialog(self, timeout: float = 18.0) -> BlockPointDialog:
        line = self.row()
        deadline = time.time() + timeout
        for _attempt in range(3):
            line = self.row()
            self.window.focus()
            self.op.click(self.window.rect.x + self.window.rect.width - 62,
                          line.y + max(4, line.height // 2))
            wait_until = min(deadline, time.time() + 6.0)
            while time.time() < wait_until:
                found = next((w for w in windows()
                              if w.process == "ugraf.exe"
                              and w.title.strip() == BlockPointDialog.TITLE), None)
                if found is not None:
                    found.focus()
                    return BlockPointDialog(self.dialog, found)
                time.sleep(0.25)
            op_deadline = min(deadline, time.time() + 0.8)
            while time.time() < op_deadline:
                time.sleep(0.1)
            if time.time() >= deadline:
                break
        raise RuntimeError("Datum CSYS Manipulator: Point window did not appear")

    def set_origin(self, x: float, y: float, z: float) -> None:
        dialog = self.point_dialog()
        dialog.set(x, y, z)
        self.op.wait(0.8)
        self.dialog.refresh()

    def toggle_manipulator(self) -> None:
        """Click the yellow Manipulator button beside Specify Orientation."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 26,
                      line.y + max(4, line.height // 2))
        self.op.wait(0.8)

    def viewport_xyz(self) -> dict[str, float | None]:
        """Read the X/Y/Z direct-entry fields next to the origin handle."""
        result: dict[str, float | None] = {"x": None, "y": None, "z": None}
        for key, label, value in self._origin_field_rows():
            result[key] = _first_number(value.text)
        return result

    def _origin_field_rows(self) -> list[tuple[str, "OcrLine", "OcrLine"]]:
        lines = self.op.ocr(full_screen=True)
        left = self.window.rect.x - 20
        pool = [item for item in lines if item.x < left]
        rows: list[tuple[str, "OcrLine", "OcrLine"]] = []
        for item in pool:
            key = _label_key(item.text)
            if key not in ("x", "y", "z"):
                continue
            value = next(
                (other for other in pool
                 if abs(other.y - item.y) <= 14
                 and other.x > item.x
                 and _first_number(other.text) is not None),
                None,
            )
            if value is not None:
                rows.append((key, item, value))
        # Keep one row per coordinate; the origin popup has X/Y/Z at the same
        # x within roughly one text row.
        chosen: dict[str, tuple[str, "OcrLine", "OcrLine"]] = {}
        for row in sorted(rows, key=lambda item: (item[1].y, item[1].x)):
            chosen.setdefault(row[0], row)
        if len(chosen) == 3:
            return list(chosen.values())
        # The tiny X/Y/Z labels are occasionally skipped by OCR while the
        # three numeric fields below them are still read.  Recover the
        # popup from three vertically stacked decimal values at one x.
        numbers = []
        for item in pool:
            if _first_number(item.text) is None:
                continue
            text = item.text.strip()
            if "." not in text or len(text) < 5:
                continue
            numbers.append(item)
        numbers.sort(key=lambda item: (item.y, item.x))
        groups: list[list["OcrLine"]] = []
        for start in range(len(numbers)):
            group = [numbers[start]]
            for other in numbers[start + 1:]:
                last = group[-1]
                if abs(other.x - last.x) <= 60 and 0 < other.y - last.y <= 40:
                    group.append(other)
                if len(group) == 3:
                    groups.append(group)
                    break
        if groups:
            triple = groups[-1]
            fallback = []
            for key, value_line in zip(("x", "y", "z"), triple):
                # A synthetic label so callers can report which key is used.
                label = type(value_line)(key.upper(), value_line.x - 25,
                                         value_line.y, 12, value_line.height)
                fallback.append((key, label, value_line))
            return fallback
        return list(chosen.values())

    def set_viewport_xyz(self, x: float, y: float, z: float) -> None:
        """Type into the origin handle's direct-entry X/Y/Z fields."""
        rows = {key: (label, value_line)
                for key, label, value_line in self._origin_field_rows()}
        if "x" not in rows:
            raise LookupError("viewport direct-entry X field not found")
        _label, value_line = rows["x"]
        self.op.double_click(int(value_line.x + value_line.width // 2),
                             int(value_line.y + value_line.height // 2))
        self.op.wait(0.15)
        self.op.chord("ctrl+a")
        self.op.type_text(str(x))
        self.op.chord("tab")
        self.op.type_text(str(y))
        self.op.chord("tab")
        self.op.type_text(str(z))
        self.op.chord("enter")
        self.op.wait(0.5)
        self.dialog.refresh()


class DatumCsysRows(_TrimPart):
    """Every Type-specific row in one place."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        super().__init__(dialog)
        self.inferred = DatumCsysObjectRow(
            dialog, "Select Object", group="Object to Define CSYS")
        self.object = DatumCsysObjectRow(
            dialog, "Select Object", group="Reference Object")
        self.reference_csys = DatumCsysCsysRow(
            dialog, "Select Reference CSYS", group="Reference CSYS")
        self.points = DatumCsysPoints(dialog)
        self.x_y_origin = DatumCsysAxes(dialog, ("X-axis", "Y-axis"))
        self.z_x_origin = DatumCsysAxes(dialog, ("Z-axis", "X-axis"))
        self.z_y_origin = DatumCsysAxes(dialog, ("Z-axis", "Y-axis"))
        self.plane_x = DatumCsysPlanePoint(dialog, "X-axis on Plane")
        self.plane_y = DatumCsysPlanePoint(dialog, "Y-axis on Plane")
        self.three_planes = DatumCsysThreePlanes(dialog)
        self.pqr = DatumCsysPqr(dialog)
        self.euler = DatumCsysEuler(dialog)
        self.offset = DatumCsysOffset(dialog)


class DatumCsysDialog:
    """The whole NX 2606 Datum CSYS dialog and its group objects."""

    TITLE = DATUM_CSYS_TITLE

    @staticmethod
    def _dialog_window() -> Window | None:
        # The Datum dropdown menu is also a top-level window titled
        # "Datum CSYS"; the real docked dialog is 322 px wide and is the
        # NX_SURFACE_WND_DIALOG class.
        return next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() == DATUM_CSYS_TITLE
                     and w.rect.width >= 250), None)

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = DatumCsysType(self)
        self.reference = DatumCsysReference(self)
        self.rows = DatumCsysRows(self)
        self.settings = DatumCsysSettings(self)
        self.manipulator = DatumCsysManipulator(self)
        self.footer = TrimFooter(self)
        self.dialog_options = DatumCsysDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "DatumCsysDialog":
        """Return the open dialog, opening Home > Datum > Datum CSYS if needed."""
        def existing() -> Window | None:
            return cls._dialog_window()

        window = existing()
        if window is None:
            op.focus()
            # Clear a leftover search popup/dropdown from an earlier attempt.
            for _ in range(2):
                op.chord("esc")
                op.wait(0.25)
            # Command search is the most stable entry: the Datum ribbon group
            # is a split button whose arrow moves with the last-used command.
            try:
                op.invoke_search_command("Datum CSYS")
            except Exception:
                pass
            deadline_search = time.time() + max(timeout, 8.0)
            while time.time() < deadline_search:
                window = existing()
                if window is not None:
                    break
                time.sleep(0.25)
        if window is None:
            # Home > Construction > Datum (the arrow beside the Datum label).
            deadline = time.time() + max(timeout, 6.0)
            for attempt in range(4):
                # The split button shows the last-used command; its arrow is
                # at x=52 for "Datum Plane" and around x=80 for "Datum CSYS".
                # Clicking the arrow opens the dropdown either way.
                arrow_x = 52 if attempt % 2 == 0 else 80
                op.click(arrow_x, 128)
                op.wait(0.7)
                if existing() is not None:
                    break
                lines = op.ocr(full_screen=True)
                items = [item for item in lines
                         if 130 <= item.y <= 260 and item.x < 200
                         and _compact(item.text) == "datumcsys"]
                if items:
                    item = sorted(items, key=lambda i: i.y)[0]
                    op.click(*item.center)
                else:
                    op.click(64, 193)
                while time.time() < deadline:
                    window = existing()
                    if window is not None:
                        break
                    other = next((w for w in windows()
                                  if w.process == "ugraf.exe"
                                  and w.title.strip() in ("Datum Plane", "Datum Axis")),
                                 None)
                    if other is not None:
                        # The Datum dropdown executed the last-used datum instead.
                        op.chord("esc")
                        op.wait(0.5)
                        break
                    time.sleep(0.2)
                if window is not None:
                    break
                op.chord("esc")
                op.wait(0.4)
            if existing() is None:
                deadline2 = time.time() + max(timeout, 8.0)
                while time.time() < deadline2:
                    window = existing()
                    if window is not None:
                        break
                    time.sleep(0.25)
        window = existing()
        if window is None:
            raise RuntimeError("Datum CSYS dialog did not appear")
        window.focus()
        op.wait(0.5)
        return cls(op, window)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        deadline = time.time() + 3.0
        while True:
            window = self._dialog_window()
            if window is not None:
                self.window = window
                return
            if time.time() >= deadline:
                raise LookupError("no window matched: title=%r" % self.TITLE)
            time.sleep(0.15)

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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.read_lines() if lines is None else list(lines)
        wanted = _label_key(needle)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Datum CSYS label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    # --------------------------------------------------------------- actions
    def set_type(self, name: str) -> str:
        return self.type.set(name)

    def set_reference(self, name: str) -> str:
        return self.reference.set(name)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()


class DatumCsysDialogOptions:
    """Title-bar Reset, Help and Close buttons (no gear menu on this dialog)."""

    def __init__(self, dialog: "DatumCsysDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _swap(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def _click(self, name: str, settle: float = 0.8) -> None:
        self._swap()
        rect = self.dialog.window.rect
        offset = _TITLEBAR_OFFSETS[name]
        self.dialog.window.focus()
        self.op.click(rect.x + rect.width - offset, rect.y + 12)
        self.op.wait(settle)

    def reset(self) -> None:
        self._click("reset", settle=1.0)
        self.dialog.refresh()

    def help(self) -> None:
        self._click("help", settle=1.5)

    def close(self) -> None:
        self._click("close", settle=0.8)

    def cancel(self) -> None:
        self.dialog.footer.cancel()
