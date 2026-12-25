"""Objects for the NX 2606 **Text** dialog (Modeling -> Curve -> Text).

The command is opened from the **Curve** ribbon (Home -> Curve -> Text) or the
command search (Ctrl+Space, ``Text``).  It opens a 322 px wide docked window
titled ``Text``.  The same dialog offers three placement types::

    Planar     text on a plane: Anchor Placement = Specify Point / Specify CSYS
    On Curve   text follows a curve: Select Curve, Vertical Orientation,
               Anchor Location (Center / Right / Left), % Parameter,
               Reverse Character Direction
    On Face    text on a face: Select Face, Placement Method
               (Curves on Faces / Section Plane), Select Curve, Anchor Location,
               % Parameter, Reverse Character Direction

Every group and field of the dialog is wrapped as an object::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    text = op.open_text()
    text.type.set_type("Planar")
    text.properties.text.set("NX 2026")
    text.properties.font.set_mode("Arial")
    text.properties.script.set_mode("Western")
    text.properties.font_style.set_mode("Regular")
    text.properties.use_kerning_spaces.set_checked(True)
    text.properties.character_spacing.expand()
    text.properties.character_spacing.font_gap_factor_value.set(0.5)
    text.frame.anchor_location.set_mode("Bottom Center")
    text.frame.specify_point.set(0, 0, 0)      # Point dialog, WCS
    text.dimensions.expand()
    text.dimensions.height.set(20)
    text.dimensions.w_scale.set(100)
    text.dimensions.lock_aspect_ratio.set_checked(True)
    text.settings.expand()
    text.settings.associative.set_checked(True)
    text.footer.apply()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The group headers collapse and expand: ``Text Properties``, ``Text Frame``,
``Character Spacing``, ``Dimensions``, ``Print Mark Settings`` and
``Settings``.
"""

from __future__ import annotations

import re
import time
from typing import Sequence, TYPE_CHECKING

from .block import BlockPointDialog
from .revolve import RevolveMenu, RevolveVectorDialog
from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _now,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "TEXT_TITLE",
    "TEXT_TYPES",
    "TEXT_ANCHOR_LOCATIONS",
    "TEXT_CURVE_ANCHOR_LOCATIONS",
    "TEXT_ORIENTATION_METHODS",
    "TEXT_PLACEMENT_METHODS",
    "TEXT_SCRIPTS",
    "TEXT_FONT_STYLES",
    "TEXT_GEAR_ITEMS",
    "TEXT_CSYS_TYPES",
    "TEXT_SECTION_PLANE_METHODS",
    "TextDialog",
    "TextType",
    "TextProperties",
    "TextField",
    "TextCharacterSpacing",
    "TextFrame",
    "TextPointRow",
    "TextCsysRow",
    "TextCsysQuickPalette",
    "TextCsysDialog",
    "TextCsysPointRow",
    "TextCsysVectorRow",
    "TextDimensions",
    "TextPrintMark",
    "TextSettings",
    "TextOnCurve",
    "TextOnFace",
]

#: Window title of the docked NX 2606 dialog.
TEXT_TITLE = "Text"

#: Top dropdown, in NX 2606 order.
TEXT_TYPES = ("Planar", "On Curve", "On Face")

#: Anchor Location values in Planar type, in NX 2606 menu order.
TEXT_ANCHOR_LOCATIONS = (
    "Top Left", "Top Center", "Top Right",
    "Middle Left", "Middle Center", "Middle Right",
    "Bottom Left", "Bottom Center", "Bottom Right",
)

#: Anchor Location values in On Curve / On Face types.
TEXT_CURVE_ANCHOR_LOCATIONS = ("Center", "Right", "Left")

#: On Curve -> Orientation Method values.
TEXT_ORIENTATION_METHODS = ("Natural", "Vector")

#: On Face -> Placement Method values.
TEXT_PLACEMENT_METHODS = ("Curves on Faces", "Section Plane")

#: Script dropdown values observed on this build.
TEXT_SCRIPTS = (
    "Western", "Baltic", "Central European", "Greek", "Cyrillic",
    "Turkish", "Vietnamese", "Arabic", "Hebrew",
)

#: Font Style dropdown values for Arial.
TEXT_FONT_STYLES = ("Regular", "Italic", "Bold", "Bold Italic")

#: Title-bar gear menu items, in NX 2606 order.
TEXT_GEAR_ITEMS = (
    "Text (Less)", "Text (More)", "Hide Collapsed Groups", "Save Favorite",
    "Save Favorite As...", "Collapse Dialog", "Reset", "Help (F1)",
)

#: CSYS dialog Type dropdown values, in NX 2606 order (plus Show Shortcuts).
TEXT_CSYS_TYPES = (
    "Dynamic", "Inferred", "Origin, X-point, Y-point", "X-axis, Y-axis",
    "X-axis, Y-axis, Origin", "Z-axis, X-axis, Origin",
    "Z-axis, Y-axis, Origin", "Z-axis, X-point", "CSYS of Object",
    "Point, Perpendicular Curve", "Plane and Vector", "Plane, X-axis, Point",
    "Plane, Y-axis, Point", "Three Planes", "Absolute CSYS",
    "CSYS of Current View", "Offset CSYS", "PQR",
    "Euler/Tait-Bryan Angles",
)

#: CSYS type menu also has this toggle row.
TEXT_CSYS_MENU = TEXT_CSYS_TYPES + ("Show Shortcuts",)

#: On Face -> Section Plane placement: the rows that appear.
TEXT_SECTION_PLANE_METHODS = ("Specify Plane", "Select Plane")

_CHECK_MARKS = "☑✓√\u221a"

#: Child labels used to decide whether a collapsible group is expanded.
_GROUP_CHILDREN = {
    "Text Properties": ("Reference Text", "Character Spacing"),
    "Text Frame": ("Anchor Location", "Anchor Placement"),
    "Character Spacing": ("Font Gap Factor", "At Caret Position"),
    "Dimensions": ("Length", "Height", "W Scale", "Shear"),
    "Print Mark Settings": ("Create Print Mark",),
    "Settings": ("Associative", "Join Curves", "Create Bounding Box Curves"),
}


def _count_in(text: str, label: str) -> int:
    compact = "".join(ch for ch in text if not ch.isspace())
    match = re.search(re.escape(label) + r"\(+(\d+)", compact, re.IGNORECASE)
    return int(match.group(1)) if match else 0


class _TextPart(_TrimPart):
    """Base for Text dialog group objects.

    The Text dialog puts the checkbox tick at the left of the label inside the
    OCR line extent (``Reference Text`` starts at the box edge), so the
    inherited checkbox point (14 px left of the label) misses it.  This base
    scans the checkbox 2..24 px right of the line start instead.
    """

    def _box_center_x(self, line: "OcrLine") -> int:
        """Horizontal centre of the checkbox that belongs to ``line``.

        Unchecked OCR lines start at the label text (box ~8 px to the left);
        checked lines include the tick (box ~10 px right of the line start).
        The indented Character Spacing children start their label 8 px
        further right; in both cases ``line.x - 8`` lands on the box.  When
        OCR starts the line at the box itself (non-indented group rows) the
        formula falls left of the dialog and the fixed inset is used.
        """
        rect = self.window.rect
        x = int(line.x) - 8
        if x < rect.x + 18 or x > rect.x + rect.width - 18:
            x = rect.x + 23
        return x

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        return self._box_center_x(line), self._row_y(line)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
        center = self._box_center_x(line)
        x0 = max(rect.x + 2, center - 5)
        x1 = min(rect.x + rect.width - 1, center + 5)
        y0 = max(rect.y, line.y + 2)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 2)
        hits = 0
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                # The NX tick is teal (0,121,147); the box border is grey.
                if b > r + 40 and g > 90:
                    hits += 1
        return hits >= 2


class TextMenu(TrimMenu):
    """A popup menu opened from a Text dialog control."""


class TextFold(_TextPart):
    """A collapsible group header (Text Properties, Dimensions, Settings...)."""

    def __init__(self, dialog: "TextDialog", label: str,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def header(self, *, lines: "Sequence[OcrLine] | None" = None) -> "OcrLine":
        return self.find(self.label, index=self.occurrence, lines=lines)

    def click(self) -> None:
        line = self.header()
        self.window.focus()
        # The expander triangle is at the left edge of the group header; the
        # text label itself may not toggle Text Properties.
        self.op.click(int(line.x) + 4, int(line.y + max(4, line.height // 2)))
        self.op.wait(0.7)

    def toggle(self) -> None:
        self.click()

    def expanded(self) -> bool:
        lines = self.lines()
        try:
            header = self.header(lines=lines)
        except LookupError:
            return False
        children = {_label_key(name) for name in _GROUP_CHILDREN.get(self.label, ())}
        return any(item.y > header.y and item.y <= header.y + 150
                   and _label_key(item.text) in children
                   for item in lines)

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class TextType(_TextPart):
    """The top placement-type dropdown (Planar / On Curve / On Face)."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)

    def mode_line(self) -> "OcrLine":
        names = {_label_key(name) for name in TEXT_TYPES}
        for line in sorted(self.lines(), key=lambda item: item.y):
            if line.y <= self.window.rect.y + 70 and _label_key(line.text) in names:
                return line
        raise LookupError("Text type row not found")

    def mode(self) -> str | None:
        line = self.mode_line()
        return _canonical(line.text, TEXT_TYPES)

    def open_menu(self) -> TrimMenu:
        self.window.focus()
        line = self.mode_line()
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        popup = self._popup_lines(line.y, y_offset=8, y_span=180,
                                  x_frac=0.0)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_offset=8, y_span=180,
                                      x_frac=0.0)
        if not popup:
            raise LookupError("Text type menu did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_mode(self, name: str) -> str:
        match = _canonical(str(name), TEXT_TYPES)
        if match is None:
            raise ValueError("unknown Text type: %r" % name)
        current = self.mode()
        if current == match:
            return match
        self.open_menu().choose(match)
        self.op.wait(1.2)
        self.dialog.refresh()
        return match

    set_type = set_mode

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        keys = {"".join(item.split()).lower() for item in menu.items}
        if "showshortcuts" in keys:
            menu.choose("Show Shortcuts")
        elif "hideshortcuts" in keys:
            menu.choose("Hide Shortcuts")
        else:
            menu.close()


class TextField(_TextPart):
    """The multi-line Text entry box."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)

    def _row_y(self) -> int:
        """Vertical centre of the multi-line entry box.

        The OCR line of the box shows its *content* (``NX 2026``), not the
        label, so the row is addressed from the fixed ``Reference Text`` row
        26 px below it (the entry height does not change with the type).
        """
        for attempt in range(2):
            try:
                anchor = self.find("Reference Text")
                return int(anchor.y) - 15
            except LookupError:
                if attempt == 0:
                    self.dialog.properties.expand()
                    self.op.wait(0.5)
                    continue
                raise
        raise LookupError("Text entry box not found")

    def point(self) -> tuple[int, int]:
        return int(self.window.rect.x + 130), self._row_y()

    def focus(self) -> None:
        self.window.focus()
        self.op.click(*self.point())
        self.op.wait(0.3)

    def clear(self) -> None:
        self.focus()
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)

    def set(self, text: str) -> None:
        self.focus()
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        # type_text (not the clipboard) is what the NX Text entry accepts
        # reliably; Ctrl+V here can close the command on this build.
        self.op.type_text(str(text))
        self.op.wait(0.5)

    def value(self) -> str:
        """Read the entry through the clipboard (OCR reads only part of it)."""
        self.focus()
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
        self.op.chord("ctrl+c")
        self.op.wait(0.3)
        try:
            return self.op.get_clipboard()
        except Exception:
            return ""


class TextCharacterSpacing(_TextPart):
    """Character Spacing group: Font Gap Factor and At Caret Position."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self._fold = TextFold(dialog, "Character Spacing")
        self.font_gap_factor = TextCheck(dialog, "Font Gap Factor")
        self.font_gap_factor_value = TrimValue(dialog, "Font Gap Factor")
        self.at_caret_position = TextCheck(dialog, "At Caret Position")

    def header(self, *, lines=None) -> "OcrLine":
        return self._fold.header(lines=lines)

    def expanded(self) -> bool:
        return self._fold.expanded()

    def expand(self) -> None:
        self._fold.expand()

    def collapse(self) -> None:
        self._fold.collapse()

    def toggle(self) -> None:
        self._fold.toggle()

    def values(self) -> dict[str, int | float | None or bool]:
        return {
            "font_gap_factor": self.font_gap_factor.checked(),
            "font_gap_factor_value": self.font_gap_factor_value.value(),
            "at_caret_position": self.at_caret_position.checked(),
        }


class TextCheck(_TextPart):
    """A checkbox identified by its OCR label."""

    def __init__(self, dialog: "TextDialog", label: str, *,
                 occurrence: int = 0, contains: bool = False) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence
        self.contains = contains

    def line(self, *, lines: "Sequence[OcrLine] | None" = None) -> "OcrLine":
        try:
            return self.find(self.label, index=self.occurrence,
                             contains=self.contains, lines=lines)
        except LookupError:
            # OCR sometimes splits the label with its tick / focus rectangle.
            return self.find(self.label, index=self.occurrence,
                             contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def checked(self) -> bool:
        return self._checkbox_checked(self.line())

    def toggle(self) -> None:
        line = self.line()
        x, y = self._checkbox_point(line)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.5)

    def enable(self) -> None:
        if not self.checked():
            self.toggle()
            self.op.wait(0.3)

    def disable(self) -> None:
        if self.checked():
            self.toggle()
            self.op.wait(0.3)

    def set_checked(self, state: bool) -> None:
        state = bool(state)
        if self.checked() != state:
            self.toggle()
            self.op.wait(0.3)


class TextChoice(TrimChoice):
    """A labelled dropdown of the Text dialog (Font, Script, Anchor...)."""

    def __init__(self, dialog: "TextDialog", label: str,
                 values: Sequence[str] | None = None, *,
                 occurrence: int = 0, y_span: int = 320,
                 x_frac: float = 0.40) -> None:
        super().__init__(dialog, label, values, occurrence=occurrence,
                         y_span=y_span, x_frac=x_frac)

    def open_menu(self) -> TrimMenu:
        return self._open_dropdown(self.label, occurrence=self.occurrence,
                                   y_span=self.y_span, x_frac=self.x_frac)

    def items(self) -> list[str]:
        """Visible items of the dropdown's popup menu."""
        menu = self.open_menu()
        try:
            return list(menu.items)
        finally:
            menu.close()

    def choose_mode(self, item: str, *, exact: bool = True) -> "OcrLine":
        menu = self.open_menu()
        try:
            line = menu.choose(item, exact=exact)
        except LookupError:
            # OCR can merge the first popup row with the dialog row it
            # overlaps (Font Style "Regular" merges with "Use Kerning
            # Spaces"); match by suffix and click the same line.
            wanted = re.sub(r"[^0-9a-z]+", "", str(item).lower())
            lines = [entry for entry in menu._lines
                     if re.sub(r"[^0-9a-z]+", "", entry.text.lower()).endswith(wanted)]
            if not lines:
                menu.close()
                raise
            line = sorted(lines, key=lambda entry: entry.y)[0]
            self.op.click(*line.center)
            self.op.wait(0.6)
        self.op.wait(0.5)
        return line


class TextProperties(_TextPart):
    """Text Properties: Text, Reference Text, Font, Script, Font Style,
    Use Kerning Spaces and Character Spacing."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self.group = TextFold(dialog, "Text Properties")
        self.text = TextField(dialog)
        self.reference_text = TextCheck(dialog, "Reference Text")
        self.font = TextChoice(dialog, "Font", y_span=440)
        self.script = TextChoice(dialog, "Script", TEXT_SCRIPTS, y_span=280)
        self.font_style = TextChoice(dialog, "Font Style", TEXT_FONT_STYLES,
                                     y_span=200)
        self.use_kerning_spaces = TextCheck(dialog, "Use Kerning Spaces")
        self.character_spacing = TextCharacterSpacing(dialog)

    def expanded(self) -> bool:
        return self.group.expanded()

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def toggle(self) -> None:
        self.group.toggle()

    def values(self) -> dict[str, object]:
        result: dict[str, object] = {
            "reference_text": self.reference_text.checked(),
            "use_kerning_spaces": self.use_kerning_spaces.checked(),
        }
        for name, choice in (("font", self.font), ("script", self.script),
                             ("font_style", self.font_style)):
            try:
                result[name] = choice.mode()
            except LookupError:
                result[name] = None
        return result


class TextPointRow(_TextPart):
    """The Planar ``Specify Point (n)`` row (Anchor Placement)."""

    label = "Specify Point"

    def row(self, *, lines=None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return _count_in(self.row().text, "SpecifyPoint")

    def checked(self) -> bool:
        return any(ch in self.row().text for ch in _CHECK_MARKS)

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def point_dialog(self, timeout: float = 18.0) -> BlockPointDialog:
        """Open the Point dialog through the row's ``...`` button."""
        line = self.row()
        self.window.focus()
        self.op.click(int(self.window.rect.x + self.window.rect.width - 72),
                      int(line.y + max(4, line.height // 2)))
        deadline = time.time() + timeout
        while time.time() < deadline:
            point = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == BlockPointDialog.TITLE), None)
            if point is not None:
                return BlockPointDialog(self.dialog, point)
            time.sleep(0.3)
        raise RuntimeError("Text Specify Point: Point window did not appear")

    def set(self, x: float, y: float, z: float) -> None:
        dialog = self.point_dialog()
        self.op.set_wcs_point(x, y, z, window=dialog.window)
        # The Point dialog closes and the Text dialog comes back.
        deadline = time.time() + 20.0
        while time.time() < deadline:
            if any(w.process == "ugraf.exe" and w.title.strip() == TextDialog.TITLE
                   for w in windows()):
                break
            time.sleep(0.4)
        else:
            raise RuntimeError("Text dialog did not come back after the Point dialog")
        self.op.wait(1.0)
        self.dialog.refresh()
        self.op.wait(0.4)

    def clear(self) -> None:
        """Clear the point reference when the row shows its clear (X) icon."""
        lines = self.lines()
        line = self.row(lines=lines)
        row_items = [item for item in self._same_row(line, lines=lines)
                     if item.x > line.x + 100]
        for item in row_items:
            if item.text.strip() in ("X", "x", "×", "✕", "✖"):
                self.window.focus()
                self.op.click(*item.center)
                self.op.wait(0.6)
                return
        raise LookupError("Text Specify Point: clear icon not present")


class TextCsysQuickPalette:
    """The icon-only CSYS quick palette opened by the CSYS row's arrow."""

    def __init__(self, row: "TextCsysRow", lines: Sequence["OcrLine"],
                 point: tuple[int, int]) -> None:
        self.row = row
        self.dialog = row.dialog
        self.op = row.op
        self._lines = list(lines)
        self._point = point

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def choose(self, index: int) -> None:
        """Click the palette entry at ``index`` (top to bottom)."""
        ordered = sorted(self._lines, key=lambda item: item.y)
        if not (0 <= index < len(ordered)):
            raise IndexError("CSYS quick palette has %d entries" % len(ordered))
        self.op.click(*ordered[index].center)
        self.op.wait(0.8)

    def close(self) -> None:
        self.op.click(*self._point)
        self.op.wait(0.5)

    def __enter__(self) -> "TextCsysQuickPalette":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class TextCsysRow(_TextPart):
    """The Planar ``Specify CSYS`` row (Anchor Placement)."""

    label = "Specify CSYS"

    def row(self, *, lines=None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def checked(self) -> bool:
        return any(ch in self.row().text for ch in _CHECK_MARKS)

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def csys_dialog(self, timeout: float = 18.0) -> "TextCsysDialog":
        """Open the CSYS dialog through the row's left icon."""
        line = self.row()
        self.window.focus()
        self.op.click(int(self.window.rect.x + self.window.rect.width - 90),
                      int(line.y + max(4, line.height // 2)))
        deadline = time.time() + timeout
        while time.time() < deadline:
            csys = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == TextCsysDialog.TITLE), None)
            if csys is not None:
                return TextCsysDialog(self.dialog, csys)
            time.sleep(0.3)
        raise RuntimeError("Text Specify CSYS: CSYS window did not appear")

    def quick_palette(self, timeout: float = 6.0) -> TextCsysQuickPalette:
        """Open the icon-only CSYS quick palette with the row's arrow."""
        line = self.row()
        self.window.focus()
        point = (int(self.window.rect.x + self.window.rect.width - 32),
                 int(line.y + max(4, line.height // 2)))
        self.op.click(*point)
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.4)
        rect = self.window.rect
        lines = [item for item in self.op.ocr(full_screen=True)
                 if rect.x - 20 <= item.x <= rect.x + rect.width + 30
                 and rect.y <= item.y <= rect.y + rect.height + 40
                 and item.text.strip()]
        if not lines:
            raise LookupError("CSYS quick palette did not open")
        return TextCsysQuickPalette(self, lines, point)

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        for item in self._same_row(line, lines=lines):
            if item.x > line.x + 100 and item.text.strip() in (
                    "X", "x", "×", "✕", "✖"):
                self.window.focus()
                self.op.click(*item.center)
                self.op.wait(0.6)
                return
        raise LookupError("Text Specify CSYS: clear icon not present")


class TextCsysDialog:
    """The ``CSYS`` dialog opened from the Text Specify CSYS row.

    It carries the full NX 2606 CSYS Type dropdown (19 types), an Origin
    Point row, Z-axis / X-axis vector rows and OK / Cancel.
    """

    TITLE = "CSYS"

    def __init__(self, parent: "TextDialog", window: Window) -> None:
        self.parent = parent
        self.op = parent.op
        self.window = window

    # ------------------------------------------------------------- lifecycle
    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: "Sequence[OcrLine] | None" = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [item for item in source
                   if (_label_key(item.text) == wanted if exact and not contains
                       else wanted in _label_key(item.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("CSYS label %r not found" % needle)
        return matches[index]

    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 25

    # ------------------------------------------------------------- type menu
    def open_type_menu(self) -> RevolveMenu:
        self.window.focus()
        type_line = self.find(self.type_line_text(), contains=True)
        point = (self._arrow_x(), int(type_line.y + 8))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if item.x >= self.window.rect.x - 40
                 and item.y >= type_line.y + 8
                 and item.y <= type_line.y + 470]
        if not popup:
            raise LookupError("CSYS Type menu did not open")
        return RevolveMenu(self, type_line.y, popup, point)

    def type_line_text(self) -> str:
        keys = {_label_key(name) for name in TEXT_CSYS_TYPES}
        lines = self.lines()
        for item in sorted(lines, key=lambda i: i.y):
            if item.y <= self.window.rect.y + 60 and _label_key(item.text) in keys:
                return item.text.strip()
        return "Z-axis, X-axis, Origin"

    def type_mode(self) -> str | None:
        keys = {_label_key(name) for name in TEXT_CSYS_TYPES}
        lines = self.lines()
        for item in sorted(lines, key=lambda i: i.y):
            if item.y <= self.window.rect.y + 60 and _label_key(item.text) in keys:
                return _canonical(item.text, TEXT_CSYS_TYPES)
        return None

    def set_type(self, name: str) -> None:
        match = _canonical(str(name), TEXT_CSYS_TYPES)
        if match is None:
            raise ValueError("unknown CSYS type: %r" % name)
        if self.type_mode() == match:
            return
        menu = self.open_type_menu()
        menu.choose(match)
        self.op.wait(1.0)
        self.refresh()

    # --------------------------------------------------------------- fields
    def _field_line(self, label: str) -> "OcrLine":
        return self.find(label, contains=True)

    def origin_row(self) -> "OcrLine":
        lines = self.lines()
        return self.find("Specify Point", contains=True, lines=lines)

    def origin_point(self, x: float, y: float, z: float) -> None:
        line = self.origin_row()
        self.window.focus()
        self.op.click(int(self.window.rect.x + self.window.rect.width - 72),
                      int(line.y + max(4, line.height // 2)))
        deadline = time.time() + 15.0
        point = None
        while time.time() < deadline:
            point = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == BlockPointDialog.TITLE), None)
            if point is not None:
                break
            time.sleep(0.3)
        if point is None:
            raise RuntimeError("CSYS Origin: Point window did not appear")
        self.op.set_wcs_point(x, y, z, window=point)
        self.op.wait(1.0)
        self.refresh()

    def vector_dialog(self, axis: str, timeout: float = 18.0) -> RevolveVectorDialog:
        """Open the Vector dialog for ``Z-axis`` or ``X-axis``."""
        label = "Z-axis" if axis.lower().startswith("z") else "X-axis"
        lines = self.lines()
        header = self.find(label, exact=True, lines=lines)
        rows = [item for item in lines if item.y > header.y and item.y < header.y + 80
                and "Specify Vector" in item.text]
        if not rows:
            raise LookupError("CSYS %s Specify Vector row not found" % label)
        row = sorted(rows, key=lambda i: i.y)[0]
        self.window.focus()
        self.op.click(int(self.window.rect.x + self.window.rect.width - 72),
                      int(row.y + max(4, row.height // 2)))
        deadline = time.time() + timeout
        while time.time() < deadline:
            vector = next((w for w in windows()
                           if w.process == "ugraf.exe"
                           and w.title.strip() == RevolveVectorDialog.TITLE), None)
            if vector is not None:
                return RevolveVectorDialog(self, vector)
            time.sleep(0.3)
        raise RuntimeError("CSYS %s: Vector window did not appear" % label)

    def ok(self) -> None:
        line = self.find("OK", exact=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)
        self.parent.refresh()

    def cancel(self) -> None:
        line = self.find("Cancel", exact=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)
        self.parent.refresh()


class TextFrame(_TextPart):
    """Text Frame: Anchor Location, Anchor Placement, % Parameter,
    Reverse Character Direction."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self.group = TextFold(dialog, "Text Frame")
        self.anchor_location = TextChoice(dialog, "Anchor Location",
                                          TEXT_ANCHOR_LOCATIONS, y_span=260)
        self.specify_point = TextPointRow(dialog)
        self.specify_csys = TextCsysRow(dialog)
        self.percent_parameter = TrimValue(dialog, "% Parameter")
        self.reverse_character_direction = TextCheck(
            dialog, "Reverse Character Direction")

    def expanded(self) -> bool:
        return self.group.expanded()

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def toggle(self) -> None:
        self.group.toggle()

    def anchor_locations(self) -> tuple[str, ...]:
        mode = self.dialog.type.mode()
        if mode == "Planar":
            return TEXT_ANCHOR_LOCATIONS
        return TEXT_CURVE_ANCHOR_LOCATIONS

    def set_anchor_location(self, name: str) -> str:
        values = self.anchor_locations()
        match = _canonical(str(name), values)
        if match is None:
            raise ValueError("unknown Text Anchor Location: %r" % name)
        self.anchor_location.choose_mode(match)
        self.op.wait(0.5)
        return match


class TextDimensions(_TextPart):
    """Dimensions group: Length, Height, W Scale, Lock Aspect Ratio, Shear."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self.group = TextFold(dialog, "Dimensions")
        self.length = TrimValue(dialog, "Length")
        self.height = TrimValue(dialog, "Height")
        self.w_scale = TrimValue(dialog, "W Scale")
        self.lock_aspect_ratio = TextCheck(dialog, "Lock Aspect Ratio")
        self.shear = TrimValue(dialog, "Shear")

    def expanded(self) -> bool:
        return self.group.expanded()

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def toggle(self) -> None:
        self.group.toggle()

    def values(self) -> dict[str, float | None or bool]:
        def safe(field) -> float | None:
            try:
                return field.value()
            except LookupError:
                return None
        return {
            "length": safe(self.length),
            "height": safe(self.height),
            "w_scale": safe(self.w_scale),
            "lock_aspect_ratio": self.lock_aspect_ratio.checked(),
            "shear": safe(self.shear),
        }

    def set_height(self, value: float | int | str) -> None:
        self.expand()
        self.height.set(value)

    def set_w_scale(self, value: float | int | str) -> None:
        self.expand()
        self.w_scale.set(value)

    def set_shear(self, value: float | int | str) -> None:
        self.expand()
        self.shear.set(value)


class TextPrintMark(_TextPart):
    """Print Mark Settings group: Create Print Mark."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self.group = TextFold(dialog, "Print Mark Settings")
        self.create_print_mark = TextCheck(dialog, "Create Print Mark")

    def expanded(self) -> bool:
        return self.group.expanded()

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def toggle(self) -> None:
        self.group.toggle()


class TextSettings(_TextPart):
    """Settings group: Associative, Join Curves, Create Bounding Box Curves."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self.group = TextFold(dialog, "Settings")
        self.associative = TextCheck(dialog, "Associative")
        self.join_curves = TextCheck(dialog, "Join Curves")
        self.create_bounding_box_curves = TextCheck(
            dialog, "Create Bounding Box Curves")

    def expanded(self) -> bool:
        return self.group.expanded()

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def toggle(self) -> None:
        self.group.toggle()

    def values(self) -> dict[str, bool]:
        return {
            "associative": self.associative.checked(),
            "join_curves": self.join_curves.checked(),
            "create_bounding_box_curves": self.create_bounding_box_curves.checked(),
        }


class TextOnCurve(_TextPart):
    """On Curve placement: Select Curve and Vertical Orientation."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self.curve = TrimSelection(dialog, "Select Curve")
        self.orientation_method = TextChoice(
            dialog, "Orientation Method", TEXT_ORIENTATION_METHODS,
            y_span=160)

    def orientation(self) -> str | None:
        return self.orientation_method.mode()

    def set_orientation(self, name: str) -> str:
        match = _canonical(str(name), TEXT_ORIENTATION_METHODS)
        if match is None:
            raise ValueError("unknown Orientation Method: %r" % name)
        self.orientation_method.set_mode(match)
        return match


class TextOnFace(_TextPart):
    """On Face placement: Select Face and Location on Face."""

    def __init__(self, dialog: "TextDialog") -> None:
        super().__init__(dialog)
        self.face = TrimSelection(dialog, "Select Face")
        self.placement_method = TextChoice(
            dialog, "Placement Method", TEXT_PLACEMENT_METHODS,
            y_span=160)
        self.curve = TrimSelection(dialog, "Select Curve")
        self.specify_plane = TrimSelection(dialog, "Specify Plane")

    def method(self) -> str | None:
        return self.placement_method.mode()

    def set_method(self, name: str) -> str:
        match = _canonical(str(name), TEXT_PLACEMENT_METHODS)
        if match is None:
            raise ValueError("unknown Placement Method: %r" % name)
        self.placement_method.set_mode(match)
        self.op.wait(0.8)
        return match


class TextDialog:
    """The whole NX 2606 Text dialog and its group objects."""

    TITLE = "Text"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = TextType(self)
        self.properties = TextProperties(self)
        self.frame = TextFrame(self)
        self.dimensions = TextDimensions(self)
        self.print_mark = TextPrintMark(self)
        self.settings = TextSettings(self)
        self.on_curve = TextOnCurve(self)
        self.on_face = TextOnFace(self)
        self.footer = TrimFooter(self)
        self.dialog_options = TextDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "TextDialog":
        """Return the open Text dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Text")
            deadline = _now() + max(timeout, 20.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Text dialog did not appear")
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
             lines: "Sequence[OcrLine] | None" = None) -> "OcrLine":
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
            raise LookupError("Text label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ------------------------------------------------------------- helpers
    def mode(self) -> str | None:
        return self.type.mode()

    def set_type(self, name: str) -> str:
        return self.type.set_mode(name)

    def set_text(self, text: str) -> None:
        self.properties.expand()
        self.properties.text.set(text)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def expand_dialog(self) -> None:
        self.dialog_options.expand()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def save_favorite_as(self):
        return self.dialog_options.save_favorite_as()

    def save_favorite(self):
        return self.dialog_options.save_favorite()

    def dialog_options_menu(self) -> TextMenu:
        return self.dialog_options.open_menu()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


class TextDialogOptions:
    """Title-bar gear menu (Text (Less)/(More), favorites, collapse, reset)."""

    def __init__(self, dialog: TextDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> TextMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in TEXT_GEAR_ITEMS}
        known.update({"dialogoptions", "showcollapsedgroups", "hidecollapsedgroups",
                      "savefavorite", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)", "text(less)", "text(more)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 230
                 and window.rect.y + 20 <= item.y <= window.rect.y + 400
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Text Dialog Options menu did not open")
        return TextMenu(self.dialog, window.rect.y, popup, point)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = ["".join(item.split()).lower() for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if name.replace(" ", "").lower() in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self):
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(TrimFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return TrimFavoriteDialog(self.dialog, win)

    def save_favorite_as(self):
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(TrimFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return TrimFavoriteDialog(self.dialog, win)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def _title_lines(self) -> list["OcrLine"]:
        self._rebind()
        rect = self.dialog.window.rect
        lines = self.dialog.read_lines()
        return [item for item in lines if item.y <= rect.y + 28
                and item.x > rect.x + rect.width // 2]

    def close_titlebar(self) -> None:
        line = next((item for item in sorted(self._title_lines(),
                                             key=lambda i: i.x)
                     if item.text.strip() in ("X", "x", "×", "✕")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 18, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def close(self) -> None:
        self.close_titlebar()


# Imported late to avoid a heavy import chain when the module is imported by
# tests that only touch the constants.
from .trim import TrimFavoriteDialog  # noqa: E402
