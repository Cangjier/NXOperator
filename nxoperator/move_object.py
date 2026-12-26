"""Objects for the NX 2606 **Move Object** dialog.

Move Object transforms (moves or copies) selected objects of the work part.
On NX 2606 the command is reached from **Home > Move** (the *Modify* group)
or the ``Ctrl+Space`` command search result ``Move Object``.  The dialog is
a 322 px wide top-level window titled ``Move Object`` docked at the right
edge of the 1832x1026 layout:

* **Objects** - ``Select Object (n)`` (multi-select; OK / Apply stay disabled
  until at least one object is selected).
* **Transform** - ``Motion`` dropdown with ten modes:
  ``Dynamic`` (default), ``Distance``, ``Angle``, ``Distance between Points``,
  ``Radial Distance``, ``Point to Point``, ``Rotate by Three Points``,
  ``Align Axis to Vector``, ``CSYS to CSYS`` and ``Delta XYZ``; each mode
  shows its own ``Specify ...`` rows (Vector / Point / CSYS), numeric values
  and, for the vector-based modes, a ``Reverse Direction`` row.
  ``Dynamic`` additionally shows ``Specify Orientation`` and
  ``Move Handles Only``.
* **Result** - ``Move Original`` / ``Copy Original`` radio buttons,
  ``Layer Option`` (Original / Work / As Specified) and
  ``Distance/Angle Divisions``.
* **Settings** - ``Move Parents`` (default checked), ``Associative``,
  ``Update Dependent Features`` and ``Create Trace Lines``.
* **Footer** - ``Preview``, ``Show Result``, ``OK`` / ``Apply`` / ``Cancel``.
* **Title bar** - the gear (Dialog Options) menu with favorites, Collapse
  Dialog, Reset and Help, plus Help and Close.

All actions are real pointer / keyboard input located through OCR; no NX
SDK is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    move = op.open_move_object()
    move.objects.select_at(800, 500)          # pick the solid body
    move.transform.set_motion("Distance")
    move.transform.vector_row("Specify Vector").set(vector=(1, 0, 0))
    move.transform.distance.set(25)
    move.result.set_mode("Move Original")
    move.footer.ok()

The Vector / Point / CSYS rows open the standard secondary dialogs
(:class:`nxoperator.move_face.MoveFaceVectorDialog`,
:class:`nxoperator.move_face.MoveFacePointDialog` and
:class:`nxoperator.text.TextCsysDialog`); ``MoveObjectRow`` exposes them as
``vector_dialog()`` / ``point_dialog()`` / ``csys_dialog()``.
"""

from __future__ import annotations

import re
import time
from typing import Sequence, TYPE_CHECKING

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _first_number,
    _label_key,
    _now,
)
from .move_face import MoveFacePointDialog, MoveFaceVectorDialog
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MOVE_OBJECT_TITLE",
    "MOVE_OBJECT_MOTIONS",
    "MOVE_OBJECT_MOTION_MENU",
    "MOVE_OBJECT_RESULTS",
    "MOVE_OBJECT_LAYER_OPTIONS",
    "MOVE_OBJECT_REFERENCES",
    "MOVE_OBJECT_SETTINGS",
    "MOVE_OBJECT_GEAR_ITEMS",
    "MOVE_OBJECT_MOTION_ROWS",
    "MoveObjectDialog",
    "MoveObjectSelection",
    "MoveObjectTransform",
    "MoveObjectTab",
    "MoveObjectRow",
    "MoveObjectValue",
    "MoveObjectChoice",
    "MoveObjectCheck",
    "MoveObjectMode",
    "MoveObjectResult",
    "MoveObjectSettings",
    "MoveObjectFooter",
    "MoveObjectDialogOptions",
    "MoveObjectMenu",
    "MoveObjectFavoriteDialog",
    "MoveObjectVectorDialog",
    "MoveObjectPointDialog",
]

#: Window title of the NX 2606 Move Object dialog.
MOVE_OBJECT_TITLE = "Move Object"

#: Motion dropdown values in their observed order (the popup header shows
#: the current value; the list contains the nine fixed modes and Dynamic).
MOVE_OBJECT_MOTIONS = (
    "Dynamic",
    "Distance",
    "Angle",
    "Distance between Points",
    "Radial Distance",
    "Point to Point",
    "Rotate by Three Points",
    "Align Axis to Vector",
    "CSYS to CSYS",
    "Delta XYZ",
)

#: The Motion menu also offers this toggle row.
MOVE_OBJECT_MOTION_MENU = MOVE_OBJECT_MOTIONS + ("Show Shortcuts",)

#: Result group radio buttons.
MOVE_OBJECT_RESULTS = ("Move Original", "Copy Original")

#: Result group Layer Option dropdown.
MOVE_OBJECT_LAYER_OPTIONS = ("Original", "Work", "As Specified")

#: Delta XYZ Reference dropdown.
MOVE_OBJECT_REFERENCES = (
    "Absolute - Work Part",
    "Absolute - Displayed Part",
    "WCS - Displayed Part",
)

#: Settings group check boxes, top to bottom.
MOVE_OBJECT_SETTINGS = (
    "Move Parents",
    "Associative",
    "Update Dependent Features",
    "Create Trace Lines",
)

#: Title-bar gear menu entries observed on NX 2606.
MOVE_OBJECT_GEAR_ITEMS = (
    "Move Object (Less)",
    "Move Object (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: The rows each Motion mode shows in the Transform group.  ``Reverse
#: Direction`` appears after a vector has been specified; ``Delta XYZ`` has
#: a Reference dropdown instead of a vector row.
MOVE_OBJECT_MOTION_ROWS = {
    "Dynamic": (),
    "Distance": ("Specify Vector", "Distance", "Reverse Direction"),
    "Angle": ("Specify Vector", "Specify Axis Point", "Angle"),
    "Distance between Points": (
        "Specify Origin Point", "Specify Measurement Point",
        "Specify Vector", "Distance"),
    "Radial Distance": (
        "Specify Vector", "Specify Axis Point", "Specify Measurement Point",
        "Distance"),
    "Point to Point": ("Specify From Point", "Specify To Point"),
    "Rotate by Three Points": (
        "Specify Vector", "Specify Pivot Point", "Specify Start Point",
        "Specify End Point"),
    "Align Axis to Vector": (
        "Specify From Vector", "Specify Pivot Point", "Specify To Vector"),
    "CSYS to CSYS": ("Specify From CSYS", "Specify To CSYS"),
    "Delta XYZ": ("Reference", "X", "Y", "Z"),
}

#: Row labels whose ``...`` button opens a Point dialog.
_POINT_ROWS = (
    "Specify Axis Point", "Specify Origin Point", "Specify Measurement Point",
    "Specify From Point", "Specify To Point", "Specify Pivot Point",
    "Specify Start Point", "Specify End Point",
)

#: Row labels whose ``...`` button opens a Vector dialog.
_VECTOR_ROWS = (
    "Specify Vector", "Specify From Vector", "Specify To Vector",
)

#: Row labels whose ``...`` button opens a CSYS dialog.
_CSYS_ROWS = ("Specify From CSYS", "Specify To CSYS")

_CHECK_MARKS = "☑✓√✔✔"


def _compact(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


class MoveObjectMenu(TrimMenu):
    """Motion / Layer / Reference popup with icon-tolerant matching.

    NX prefixes the popup items with small glyphs that OCR reads as
    ``←``, ``→`` and ``↑``; the reference popup sometimes merges the
    background dialog text into one OCR line.  Matching therefore compares
    the compact alphanumeric tails as well as the exact text.
    """

    def _line(self, text: str, *, exact: bool, index: int) -> "OcrLine":
        wanted = _compact(text)
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        exact_matches = [line for line in ordered if _compact(line.text) == wanted]
        suffix = [line for line in ordered if _compact(line.text).endswith(wanted)]
        partial = [line for line in ordered
                   if wanted and wanted in _compact(line.text)]
        matches = exact_matches or suffix or partial
        if len(matches) <= index:
            raise LookupError(
                "Move Object menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]


class MoveObjectFavoriteDialog(_TrimPart):
    """The Save Favorite As dialog opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "MoveObjectDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def _field_line(self, label: str) -> "OcrLine":
        wanted = _label_key(label)
        for line in self.lines():
            if _label_key(line.text) == wanted:
                return line
        raise LookupError("Save Favorite As field %r not found" % label)

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
        self.op.click(int(line.center[0]) + 90, int(line.center[1]))
        self.op.wait(0.25)
        self.op.chord("ctrl+a")
        self.op.type_text(text)
        self.op.wait(0.2)

    def set_name(self, text: str) -> None:
        self._fill("Name", text)

    def set_description(self, text: str) -> None:
        self._fill("Description", text)

    def ok(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "ok":
                self.op.click(*line.center)
                self.op.wait(0.8)
                return
        raise LookupError("Save Favorite As OK button not found")

    def cancel(self) -> None:
        for line in self.lines():
            if _label_key(line.text) == "cancel":
                self.op.click(*line.center)
                self.op.wait(0.6)
                return
        self.op.click(self.window.rect.x + self.window.rect.width - 18,
                      self.window.rect.y + 12)
        self.op.wait(0.6)


class MoveObjectCheck(TrimCheck):
    """A Move Object check box whose state is read from NX's teal tick.

    The check boxes sit at a fixed x inside the docked dialog (about 18 px
    from the dialog's left border).  OCR often merges the box glyph into
    the label, so the state is read from the teal tick pixels inside the
    box rather than from the label text.
    """

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        rect = self.window.rect
        return (int(rect.x + 21), line.y + max(4, line.height // 2))

    def checked(self) -> bool:
        line = self.line()
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return super().checked()
        rect = self.window.rect
        x0 = int(rect.x + 16)
        x1 = int(rect.x + 29)
        y0 = line.y + 2
        y1 = line.y + max(3, line.height - 2)
        hits = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if (r < 150 and r + 25 < g and r + 25 < b
                        and g > 70 and b > 85):
                    hits += 1
        return hits >= 3


class MoveObjectValue(TrimValue):
    """A numeric field in the left label column of the dialog.

    ``Distance``, ``Angle`` and ``Distance/Angle Divisions`` can also be the
    Motion dropdown's current value; only the label column is considered.
    """

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        left = self.window.rect.x + 100
        matches = [item for item in source
                   if _label_key(item.text) == wanted and item.x < left]
        matches.sort(key=lambda item: (item.y, item.x))
        if matches:
            return matches[0]
        # In Delta XYZ mode OCR occasionally garbles the single-letter Y
        # label.  Reconstruct the X / Y / Z rows from the Reference row.
        if self.label in ("X", "Y", "Z"):
            reference = next((item for item in source
                              if _label_key(item.text) == "reference"), None)
            if reference is not None:
                from .operator import OcrLine

                offsets = {"X": 29, "Y": 58, "Z": 86}
                return OcrLine(text=self.label,
                               x=int(self.window.rect.x + 11),
                               y=reference.y + offsets[self.label] - 3,
                               width=12, height=16)
        raise LookupError("Move Object value %r not found" % self.label)

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        lines = self.lines()
        line = self.line(lines=lines)
        value_line = self._value_line(line, lines=lines, numeric=True)
        if value_line is not None:
            x = int(value_line.center[0])
            y = int(value_line.center[1])
        else:
            x = int(self.window.rect.x + 228)
            y = line.y + max(4, line.height // 2)
        self.window.focus()
        self._set_text_row(self.op, x, y, value, settle=settle)


class MoveObjectChoice(TrimChoice):
    """Dropdown of the Move Object dialog with a robust popup menu."""

    def value(self) -> str | None:
        lines = self.lines()
        label = self.label_line(lines=lines)
        row = [item for item in self._same_row(label, lines=lines)
               if item.x > label.x + 40 and item.text.strip()]
        if self.values:
            for item in sorted(row, key=lambda l: -len(l.text)):
                canonical = _canonical(item.text, self.values)
                if canonical is not None:
                    return canonical
        if not row:
            return None
        return max(row, key=lambda item: len(item.text)).text.strip()

    def mode(self) -> str | None:
        return self.value()

    def _open_dropdown(self, label: str, *, occurrence: int = 0,
                       contains: bool = False, y_span: int = 320,
                       x_frac: float = 0.40) -> TrimMenu:
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(label, index=occurrence, contains=contains, lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_span=y_span, x_frac=x_frac)
        if not popup:
            raise LookupError("Move Object menu for %r did not open" % label)
        return MoveObjectMenu(self.dialog, line.y, popup, point)


class MoveObjectVectorDialog(MoveFaceVectorDialog):
    """The standard **Vector** window with an icon-tolerant Type menu."""

    def ok(self) -> None:
        self.refresh()
        self.op.click(*self.find("OK").center)
        self.op.wait(1.4)
        # The parent dialog is briefly hidden while the Vector window closes;
        # refreshing it is best-effort.
        try:
            self.dialog.refresh()
        except Exception:
            pass

    def open_type_menu(self) -> MoveObjectMenu:
        self.window.focus()
        line = next(item for item in sorted(
            self.lines(), key=lambda l: (l.y, l.x))
            if item.y > self.window.rect.y + 20)
        point = (self.window.rect.x + self.window.rect.width - 20,
                 line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 420 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y
                 <= self.window.rect.y + 430]
        if not popup:
            raise LookupError("Vector type menu did not open")
        return MoveObjectMenu(self.dialog, line.y, popup, point)


class MoveObjectPointDialog(MoveFacePointDialog):
    """The standard **Point** window with an icon-tolerant Type menu."""

    def set(self, x: float, y: float, z: float) -> None:
        """Set absolute WCS coordinates and confirm (tolerates parent refresh)."""
        self.op.set_wcs_point(x, y, z, window=self.window)
        self.op.wait(1.5)
        for _attempt in range(20):
            if not any(w.process == "ugraf.exe"
                       and w.title.strip() == self.TITLE for w in windows()):
                break
            self.op.wait(0.25)
        try:
            self.dialog.refresh()
        except Exception:
            pass

    def open_type_menu(self) -> MoveObjectMenu:
        self.window.focus()
        line = next(item for item in sorted(
            self.lines(), key=lambda l: (l.y, l.x))
            if item.y > self.window.rect.y + 20)
        point = (self.window.rect.x + self.window.rect.width - 20,
                 line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 420 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y
                 <= self.window.rect.y + 450]
        if not popup:
            raise LookupError("Point type menu did not open")
        return MoveObjectMenu(self.dialog, line.y, popup, point)


class MoveObjectSelection(TrimSelection):
    """The ``Select Object (n)`` row."""

    def deselect_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Shift-click a selected object to remove it from the selection."""
        self.row()
        self.op.modified_click(x, y, modifiers=("shift",))
        self.op.wait(max(settle, 0.8))
        return self.count()


class MoveObjectRow(_TrimPart):
    """A dynamic ``Specify ...`` / value / group row of Transform."""

    def __init__(self, dialog: "MoveObjectDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(self.label)
        source = self.lines() if lines is None else list(lines)
        for item in sorted(source, key=lambda l: (l.y, l.x)):
            text = _label_key(item.text.lstrip(_CHECK_MARKS + " "))
            if text == wanted:
                return item
        raise LookupError("Move Object row %r not found" % self.label)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        self.window.focus()
        self.op.click(*self.line().center)
        self.op.wait(0.8)

    def _control(self, title: str, *, timeout: float = 10.0) -> Window:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      self._row_y(line))
        deadline = _now() + timeout
        while _now() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == title), None)
            if found is not None:
                found.focus()
                self.op.wait(0.4)
                return found
            time.sleep(0.25)
        raise RuntimeError("Move Object %s dialog did not open" % title)

    def vector_dialog(self):
        """Open the standard Vector dialog (``...`` of a vector row)."""
        return MoveObjectVectorDialog(self.dialog, self._control("Vector"))

    def point_dialog(self):
        """Open the standard Point dialog (``...`` of a point row)."""
        return MoveObjectPointDialog(self.dialog, self._control("Point"))

    def csys_dialog(self):
        """Open the standard CSYS dialog (``...`` of a CSYS row)."""
        from .text import TextCsysDialog

        return TextCsysDialog(self.dialog, self._control("CSYS"))

    def reverse(self) -> None:
        """XOR a vector: click the row's ellipsis (required/not-required)."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      self._row_y(line))
        self.op.wait(0.6)


class MoveObjectTransform(_TrimPart):
    """The **Transform** group: Motion, rows, values, Reference, Dynamic."""

    def __init__(self, dialog: "MoveObjectDialog") -> None:
        super().__init__(dialog)
        self.motion = MoveObjectChoice(dialog, "Motion", MOVE_OBJECT_MOTIONS,
                                       y_span=360, x_frac=0.30)
        self.orientation = MoveObjectCheck(dialog, "Specify Orientation")
        self.handles_only = MoveObjectCheck(dialog, "Move Handles Only")
        self.reference = MoveObjectChoice(dialog, "Reference",
                                          MOVE_OBJECT_REFERENCES,
                                          y_span=110)
        self.reverse_direction = TrimRowButton(dialog, "Reverse Direction")
        self.distance = MoveObjectValue(dialog, "Distance")
        self.angle = MoveObjectValue(dialog, "Angle")
        self.x = MoveObjectValue(dialog, "X")
        self.y = MoveObjectValue(dialog, "Y")
        self.z = MoveObjectValue(dialog, "Z")

    # ------------------------------------------------------------ motion
    def mode(self) -> str | None:
        return self.motion.mode()

    def set_mode(self, name: str) -> str:
        match = _canonical(str(name), MOVE_OBJECT_MOTIONS)
        if match is None:
            raise ValueError("unknown Move Object motion: %r" % name)
        current = self.motion.mode()
        if current != match:
            self.motion.open_menu().choose(match)
            self.op.wait(1.0)
            self.dialog.refresh()
        return match

    set_motion = set_mode

    # -------------------------------------------------------------- rows
    def row_labels(self) -> list[str]:
        labels: list[str] = []
        for line in sorted(self.lines(), key=lambda l: l.y):
            text = line.text.lstrip(_CHECK_MARKS + " ").strip()
            if text.lower().startswith("specify ") and text not in labels:
                labels.append(text)
        return labels

    def row(self, label: str) -> MoveObjectRow:
        if label in _VECTOR_ROWS:
            return MoveObjectRow(self.dialog, label)
        if label in _POINT_ROWS:
            return MoveObjectRow(self.dialog, label)
        if label in _CSYS_ROWS:
            return MoveObjectRow(self.dialog, label)
        return MoveObjectRow(self.dialog, label)

    def vector_row(self, label: str = "Specify Vector") -> MoveObjectRow:
        return MoveObjectRow(self.dialog, label)

    def point_row(self, label: str) -> MoveObjectRow:
        return MoveObjectRow(self.dialog, label)

    def csys_row(self, label: str) -> MoveObjectRow:
        return MoveObjectRow(self.dialog, label)

    def value(self, label: str) -> MoveObjectValue:
        return MoveObjectValue(self.dialog, label)


class MoveObjectMode(_TrimPart):
    """The Result radio buttons (Move Original / Copy Original)."""

    #: Radio button centres relative to the dialog's left border (observed at
    #: 1832x1026).  OCR merges both labels into one "Move OriginalCopy
    #: Original" line, so the radio glyphs are addressed by position.
    _OFFSETS = {"Move Original": 22, "Copy Original": 139}

    def _row_y(self) -> int:
        for item in sorted(self.lines(), key=lambda l: (l.y, l.x)):
            text = _label_key(item.text)
            if "moveoriginal" in text or "copyoriginal" in text:
                return item.y + max(4, item.height // 2)
        raise LookupError("Move Object result row not found")

    def _point(self, name: str) -> tuple[int, int]:
        rect = self.window.rect
        return (int(rect.x + self._OFFSETS[name]), self._row_y())

    def _pressed(self, name: str) -> bool:
        x, y = self._point(name)
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        hits = 0
        for yy in range(y - 6, y + 6):
            for xx in range(x - 6, x + 6):
                try:
                    r, g, b = shot.pixel(xx - shot.rect.x, yy - shot.rect.y)
                except Exception:
                    continue
                if (r < 150 and r + 25 < g and r + 25 < b
                        and g > 70 and b > 85):
                    hits += 1
        return hits >= 4

    def mode(self) -> str | None:
        for name in MOVE_OBJECT_RESULTS:
            try:
                if self._pressed(name):
                    return name
            except LookupError:
                continue
        return None

    def set_mode(self, name: str) -> None:
        match = _canonical(str(name), MOVE_OBJECT_RESULTS)
        if match is None:
            raise ValueError("unknown Move Object result: %r" % name)
        self.window.focus()
        self.op.click(*self._point(match))
        self.op.wait(0.6)

    set = set_mode


class MoveObjectResult(_TrimPart):
    """The **Result** group: result radio, Layer Option, divisions."""

    def __init__(self, dialog: "MoveObjectDialog") -> None:
        super().__init__(dialog)
        self.mode_control = MoveObjectMode(dialog)
        self.layer = MoveObjectChoice(dialog, "Layer Option",
                                      MOVE_OBJECT_LAYER_OPTIONS, y_span=130)
        self.divisions = MoveObjectValue(dialog, "Distance/Angle Divisions")
        # Shown only while Copy Original is selected.
        self.copy_count = MoveObjectValue(
            dialog, "Number of Non-associative Copies")

    def mode(self) -> str | None:
        return self.mode_control.mode()

    def set_mode(self, name: str) -> None:
        self.mode_control.set_mode(name)

    def layer_option(self) -> str | None:
        return self.layer.mode()

    def set_layer_option(self, name: str) -> None:
        self.layer.set_mode(name)


class MoveObjectSettings(_TrimPart):
    """The collapsible **Settings** group."""

    def __init__(self, dialog: "MoveObjectDialog") -> None:
        super().__init__(dialog)
        self.move_parents = MoveObjectCheck(dialog, "Move Parents")
        self.associative = MoveObjectCheck(dialog, "Associative")
        self.update_dependent = MoveObjectCheck(
            dialog, "Update Dependent Features")
        self.trace_lines = MoveObjectCheck(dialog, "Create Trace Lines")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key("Settings")
        source = self.lines() if lines is None else list(lines)
        for item in sorted(source, key=lambda l: (l.y, l.x)):
            if _label_key(item.text) == wanted:
                return item
        raise LookupError("Move Object Settings header not found")

    def _open_header(self) -> "OcrLine":
        line = self.header()
        self.window.focus()
        self.op.click(int(line.x) + 4, line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        return line

    def expanded(self) -> bool:
        try:
            self.find("Move Parents")
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self._open_header()

    def collapse(self) -> None:
        if self.expanded():
            self._open_header()

    def toggle(self) -> None:
        self._open_header()

    def states(self) -> dict[str, bool]:
        result: dict[str, bool] = {}
        for name, box in (
                ("Move Parents", self.move_parents),
                ("Associative", self.associative),
                ("Update Dependent Features", self.update_dependent),
                ("Create Trace Lines", self.trace_lines)):
            try:
                result[name] = box.checked()
            except LookupError:
                result[name] = False
        return result


class MoveObjectFooter(TrimFooter):
    """Preview, Show Result, OK, Apply, Cancel."""


class MoveObjectDialogOptions:
    """Title-bar gear menu, Help and Close icons."""

    def __init__(self, dialog: "MoveObjectDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def _gear_point(self) -> tuple[int, int]:
        rect = self.dialog.window.rect
        return (int(rect.x + 14), int(rect.y + 11))

    def open_menu(self) -> MoveObjectMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = self._gear_point()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        known = {_compact(name) for name in MOVE_OBJECT_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset",
                      "help", "help(f1)", "close"})
        popup = [item for item in full
                 if window.rect.x - 20 <= item.x <= window.rect.x + window.rect.width
                 and window.rect.y + 8 <= item.y <= window.rect.y + 360
                 and _compact(item.text) in known]
        if not popup:
            # The popup may cover the dialog itself; retry with a looser
            # region restricted to the right side of the screen.
            popup = [item for item in full
                     if item.x > 1300 and item.y < 360
                     and _compact(item.text) in known]
        if not popup:
            raise LookupError("Move Object Dialog Options menu did not open")
        return MoveObjectMenu(self.dialog, window.rect.y, popup, point)

    def set_style(self, style: str) -> None:
        menu = self.open_menu()
        name = "Move Object (%s)" % style
        try:
            menu.choose(name)
        except LookupError:
            menu.close()
            raise
        self.op.wait(0.8)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _compact(name) in {_compact(item) for item in menu.items}:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> MoveObjectFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(MoveObjectFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return MoveObjectFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> MoveObjectFavoriteDialog:
        self.open_menu().choose("Save Favorite As...")
        win = self.op.find_window(MoveObjectFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return MoveObjectFavoriteDialog(self.dialog, win)

    def collapsed(self) -> bool:
        self._rebind()
        try:
            text = self.dialog.text()
        except Exception:
            return False
        # A collapsed dialog keeps its title bar across the top right of the
        # main window; the group content (Select Object / Motion) is gone.
        return ("Select Object" not in text and "Motion" not in text)

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        rect = self.dialog.window.rect
        self.op.double_click(int(rect.x + 110),
                             int(rect.y + 11))
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def close(self) -> None:
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(int(rect.x + rect.width - 9), int(rect.y + 11))
        self.op.wait(0.8)


class MoveObjectDialog:
    """The whole NX 2606 Move Object dialog and its group objects."""

    TITLE = MOVE_OBJECT_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.objects = MoveObjectSelection(self, "Select Object", "SelectObject")
        self.transform = MoveObjectTransform(self)
        self.result = MoveObjectResult(self)
        self.settings = MoveObjectSettings(self)
        self.preview = MoveObjectCheck(self, "Preview")
        self.footer = MoveObjectFooter(self)
        self.dialog_options = MoveObjectDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "MoveObjectDialog":
        """Return the open Move Object dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Move Object")
            deadline = _now() + max(timeout, 20.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Move Object dialog did not appear")
        existing.focus()
        op.wait(0.4)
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
            raise LookupError("Move Object label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> MoveObjectMenu:
        return self.dialog_options.open_menu()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def expand_dialog(self) -> None:
        self.dialog_options.expand()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def close(self) -> None:
        self.dialog_options.close()

    # -------------------------------------------------------------- helpers
    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.objects.select_at(x, y, settle=settle)

    def mode(self) -> str | None:
        return self.transform.mode()

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        """Save a screenshot (the whole desktop by default)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
