"""Objects for the NX 2606 CAM **Milling Tool - 5 Parameters** dialog.

The CAM workflow is discovered through the Manufacturing application:
Ctrl+Space -> ``Manufacturing``, then OK in **Machining Environment**
(``cam_general`` + ``mill_planar``).  Home -> **Create Tool** opens either the
tool chooser or, when the last subtype is remembered, the parameter dialog
directly.  Confirming the first mill subtype opens the dialog wrapped here::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    tool = op.open_milling_tool()
    tool.dimensions.diameter.set(20)
    tool.dimensions.length.set(80)
    tool.dimensions.flute_length.set(45)
    tool.numbers.tool_number.set(1)
    tool.tabs.click("Holder")
    tool.holder.source.set("Specify")
    tool.holder.lower_diameter.set(40)
    tool.holder.length.set(20)
    tool.holder.add_step()
    tool.tabs.click("More")
    tool.more.open_group("Machine Control")
    tool.more.direction.set("CLW")
    tool.more.text.set("FINISH_EM")
    tool.footer.ok()

All methods drive the visible NX dialog with OCR and real pointer/keyboard
input; no NX SDK is used.

Observed NX 2606 layout (1832x1026 desktop, dialog at x=1230, width 322):

* **Tool** - Legend (D, R1, B, A, L, FL, RD, RL), collapsible groups
  ``Dimensions``, ``Description``, ``Numbers``, ``Offsets``, ``Information``,
  ``Library`` and ``Preview``.  Defaults for the selected five-parameter end
  mill: D=30, R1=0, B=0, A=0, L=75, FL=50, Flutes=2, RD=30, RL=0 mm;
  Tool Number / Adjust Register / Cutcom Register = 0; Z Offset = 0.0000.
  Description defaults to ``Milling Tool-5 Parameters`` and the material line
  reads ``Material : HSM END MILL INSERTED`` beside a wrench button.
  Offsets reveals ``Z Offset``; Information reveals ``Catalog Number``;
  Library reveals ``Library Reference``, an ``Export Tool Part File`` check
  box and ``Export Tool to Library``.
* **Shank** - only ``Define Shank`` (a check box; checking it previews the
  automatically derived shank, no extra numeric fields appear).
* **Holder** - ``Holder Source`` choices ``Specify`` and ``Solid Body`` (the
  fields stay visible; Solid Body only changes the source label in NX 2606).
  ``Holder Steps`` fields: (LD) Lower Diameter, (L) Length, (UD) Upper
  Diameter, (B) Taper Angle, (R1) Corner Radius; the table has columns
  Step / Lower Diameter / Length with add (+), delete (X), move up and move
  down.  Editing a field updates the green holder preview; add commits one
  row (observed Step 1, Lower Diameter 40, Length 20).  ``Tool Insertion``
  (OS) Offset defaults to 0, followed by Description, Library and Preview.
* **More** - groups ``Machine Control`` (Direction: None / CLW / CCLW;
  Manual Tool Change; Coolant Through; Holder Number; Text), ``Tracking``
  (Tracking Points opens a separate dialog), ``Simulation`` (Z Mount 0.0000,
  Tool Color swatch opens **Object Color**) and ``Operation Parameters``
  (Non Cutting Moves - Engage: Ramp Angle 15, Helical Diameter 90 %Tool,
  Min Ramp Length 70 %Tool; Cutting Parameters: Max Cut Width 50 %Tool).
  The unit menus for Helical Diameter / Min Ramp Length / Max Cut Width offer
  ``mm`` and ``%Tool Diameter``.
* **Tracking Points** (separate 322x407 dialog) - Name ``tp``, Definition
  ``Full`` / ``By Diameter``, Diameter, Distance, Z Offset, Adjust Register,
  Cutcom Register, a Name / Diameter / Distance table with add, delete, move
  up and move down, and OK / Cancel.  In the observed NX 2606 session Cancel
  dismissed both the Tracking Points dialog and the parent milling-tool
  dialog; callers should not treat Cancel as a simple back button.
* **Footer** - OK and Cancel.  Apply is not present on this dialog.  OK
  commits the tool into the CAM setup (the operation chooser then lists
  ``MILL (Milling Tool-5 Parameters)``); Cancel discards the pending tool.
* **Title bar** - Help (?) and Close (X).

The response of this command was verified in CAM: the created MILL tool was
assigned to a ``mill_planar`` / ``FACE_MILL_MIDPASS`` operation, the top face
of a 100x60x30 mm block was selected as Cut Area, and Generate Tool Path
produced a green status check plus a visible cyan/yellow toolpath.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MILLING_TOOL_TITLE",
    "MILLING_TOOL_TABS",
    "MILLING_TOOL_DIRECTIONS",
    "MILLING_TOOL_HOLDER_SOURCES",
    "MILLING_TOOL_UNITS",
    "MILLING_TOOL_DIMENSION_DEFAULTS",
    "MILLING_TOOL_HUD",
    "MillingToolField",
    "MillingToolChoice",
    "MillingToolCheck",
    "MillingToolTabs",
    "MillingToolDimensions",
    "MillingToolDescription",
    "MillingToolNumbers",
    "MillingToolOffsets",
    "MillingToolInformation",
    "MillingToolLibrary",
    "MillingToolPreview",
    "MillingToolShank",
    "MillingToolHolder",
    "MillingToolEngage",
    "MillingToolCutting",
    "MillingToolMore",
    "MillingToolFooter",
    "MillingToolColorDialog",
    "TrackingPointsDialog",
    "MillingToolDialog",
    "open_milling_tool",
]

MILLING_TOOL_TITLE = "Milling Tool-5 Parameters"
MILLING_TOOL_TABS = ("Tool", "Shank", "Holder", "More")
MILLING_TOOL_DIRECTIONS = ("None", "CLW", "CCLW")
MILLING_TOOL_HOLDER_SOURCES = ("Specify", "Solid Body")
MILLING_TOOL_UNITS = ("mm", "%Tool Diameter")
MILLING_TOOL_DIMENSION_DEFAULTS = {
    "diameter": "30.0000",
    "lower_radius": "0.0000",
    "taper_angle": "0.0000",
    "tip_angle": "0.0000",
    "length": "75.0000",
    "flute_length": "50.0000",
    "flutes": "2",
    "relief_diameter": "30.0000",
    "relief_length": "0.0000",
}
MILLING_TOOL_HUD = ("Single Body",)


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9%]+", "", (text or "").lower())


def _line_in_rect(line: "OcrLine", win: Window) -> bool:
    rect = win.rect
    return (rect.x - 5 <= line.x <= rect.x + rect.width + 10
            and rect.y - 5 <= line.y <= rect.y + rect.height + 10)


class _DialogPart:
    def __init__(self, dialog: "MillingToolDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()


class MillingToolField(_DialogPart):
    """A labelled numeric/text field.

    ``label`` is the OCR label.  Numeric fields sit to the right of their
    label; ``below=True`` is used by the Machine Control ``Text`` field whose
    edit box is under the label.  ``anchor`` / ``y_offset`` allow fields whose
    visible value row (Description name) is not on the label's row.
    """

    def __init__(self, dialog: "MillingToolDialog", label: str, *,
                 x_offset: int = 245, y_offset: int = 6,
                 below: bool = False, anchor: str | None = None,
                 name: str | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.anchor = anchor or label
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.below = below
        self.name = name or label

    def _label_line(self) -> "OcrLine":
        wanted = _key(self.anchor)
        matches = [line for line in self.lines() if _key(line.text) == wanted]
        if not matches:
            raise LookupError("Milling Tool field label not found: %r" % self.label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def _value_line(self) -> "OcrLine | None":
        anchor = self._label_line()
        if self.below or self.y_offset > 20:
            low, high = anchor.y + 10, anchor.y + self.y_offset + 22
            candidates = [line for line in self.lines()
                          if low <= line.y <= high
                          and self.window.rect.x + 15 <= line.x
                          <= self.window.rect.x + self.window.rect.width - 15]
        else:
            candidates = [line for line in self.lines()
                          if abs(line.y - anchor.y) <= 12 and line.x > anchor.x + 20]
        if not candidates:
            return None
        candidates.sort(key=lambda item: item.x)
        return candidates[0]

    def value(self) -> str | None:
        line = self._value_line()
        return None if line is None else line.text.strip()

    def click(self, *, settle: float = 0.35) -> None:
        anchor = self._label_line()
        x = int(self.window.rect.x + self.x_offset)
        y = int(anchor.y + self.y_offset)
        self.op.click(x, y)
        self.op.wait(settle)

    def set(self, value: float | int | str, *, settle: float = 0.5) -> None:
        """Replace the field contents (Home / Shift+End / Delete, type, Tab)."""
        self.click()
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(value))
        self.op.wait(0.25)
        self.op.chord("tab")
        self.op.wait(settle)

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return "<MillingToolField %s=%r>" % (self.name, self.value())


class MillingToolChoice(_DialogPart):
    """A combo box opened by clicking its visible value."""

    def __init__(self, dialog: "MillingToolDialog", label: str, *,
                 options: Sequence[str], x_offset: int = 230,
                 y_offset: int = 6, popup_y: int | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.options = tuple(options)
        self.x_offset = x_offset
        self.y_offset = y_offset

    def _label_line(self) -> "OcrLine":
        wanted = _key(self.label)
        matches = [line for line in self.lines() if wanted in _key(line.text)]
        if not matches:
            raise LookupError("Milling Tool choice label not found: %r" % self.label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self) -> str | None:
        anchor = self._label_line()
        # Displayed option text either sits on the label's row or just below
        # it (the Text field is handled separately as a plain field).
        matches = []
        for line in self.lines():
            if not (anchor.x + 40 <= line.x <= self.window.rect.x
                    + self.window.rect.width):
                continue
            if abs(line.y - anchor.y) <= 14 or 0 < line.y - anchor.y <= 35:
                matches.append(line)
        if not matches:
            return None
        matches.sort(key=lambda item: (abs(item.y - anchor.y), item.x))
        return matches[0].text.strip()

    def open(self, *, settle: float = 0.45) -> None:
        anchor = self._label_line()
        self.op.click(int(self.window.rect.x + self.x_offset),
                      int(anchor.y + self.y_offset))
        self.op.wait(settle)

    def set(self, value: str, *, settle: float = 0.55) -> None:
        """Choose an option using the popup's keyboard navigation."""
        if value not in self.options:
            raise ValueError("%s must be one of %s" % (self.label, self.options))
        self.open()
        self.op.chord("home")
        for _ in range(self.options.index(value)):
            self.op.chord("down")
        self.op.chord("enter")
        self.op.wait(settle)


class MillingToolCheck(_DialogPart):
    """A check box next to a label (click the box, 16 px left of the text)."""

    def __init__(self, dialog: "MillingToolDialog", label: str, *,
                 x_offset: int | None = None, y_offset: int | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.x_offset = x_offset
        self.y_offset = y_offset

    def click(self, *, settle: float = 0.55) -> None:
        if self.x_offset is not None and self.y_offset is not None:
            self.op.click(int(self.window.rect.x + self.x_offset),
                          int(self.window.rect.y + self.y_offset))
        else:
            wanted = _key(self.label)
            matches = [line for line in self.lines() if _key(line.text) == wanted]
            if not matches:
                raise LookupError("Milling Tool check box not found: %r" % self.label)
            row = sorted(matches, key=lambda item: (item.y, item.x))[0]
            self.op.click(max(self.window.rect.x + 25, int(row.x - 16)),
                          int(row.y + 8))
        self.op.wait(settle)

    toggle = click

    def set(self, enabled: bool) -> None:
        """Toggle the box when the requested state differs from ``checked``.

        NX 2606 does not expose the check glyph through OCR; subclasses or
        callers that need idempotence should track their own desired state.
        This base method is intentionally a toggle-like helper only for
        ``enabled=True`` and raises for the unreadable False direction.
        """
        if not enabled:
            raise NotImplementedError(
                "NX 2606 check-mark state is not OCR-readable; use click()/toggle()")
        self.click()


class MillingToolTabs(_DialogPart):
    def _scroll_top(self) -> None:
        for _ in range(3):
            self.op.scroll(15, at=(self.window.rect.x + 170,
                                   min(760, self.window.rect.y + 700)))
            self.op.wait(0.2)

    def click(self, name: str) -> None:
        if name not in MILLING_TOOL_TABS:
            raise ValueError("unknown Milling Tool tab: %r" % name)
        self._scroll_top()
        # Tab captions can be OCR-merged ("Shank Holder"); the four tab
        # centres are stable for the 322 px docked dialog.
        offsets = {"Tool": 42, "Shank": 76, "Holder": 120, "More": 180}
        self.op.click(int(self.window.rect.x + offsets[name]),
                      int(self.window.rect.y + 42))
        self.op.wait(0.8)

    def active(self) -> str | None:
        keys = {_key(line.text) for line in self.lines()}
        if "defineshank" in keys:
            return "Shank"
        if "holdersteps" in keys or "holdersource" in keys:
            return "Holder"
        if "machinecontrol" in keys:
            return "More"
        if "dimensions" in keys or "legend" in keys:
            return "Tool"
        return None

class MillingToolDescription(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.name = MillingToolField(
            dialog, "Milling Tool-5 Parameters", anchor="Description",
            below=True, x_offset=100, y_offset=30)
        self.description = self.name

    def set(self, value: str) -> None:
        self.description.set(value)

    def value(self) -> str | None:
        return self.description.value()

    def material_line(self) -> str | None:
        for line in self.lines():
            if line.text.strip().lower().startswith("material"):
                return line.text.strip()
        return None

    def edit_material(self, *, settle: float = 0.8) -> Window | None:
        """Click the wrench beside the material line and return any new dialog."""
        line = self.material_line()
        if line is None:
            raise LookupError("Material line not found")
        before = {id(w) for w in windows()}
        self.op.click(int(line.x + 270), int(line.y + 5))
        self.op.wait(settle)
        for win in windows():
            if win.process == "ugraf.exe" and win.title.strip() not in (
                MILLING_TOOL_TITLE, "Designcenter Manufacturing"):
                return win
        return None


class MillingToolDimensions(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.diameter = MillingToolField(dialog, "(D) Diameter", name="diameter")
        self.lower_radius = MillingToolField(dialog, "(R1) Lower Radius", name="lower_radius")
        self.taper_angle = MillingToolField(dialog, "(B) Taper Angle", name="taper_angle")
        self.tip_angle = MillingToolField(dialog, "(A) Tip Angle", name="tip_angle")
        self.length = MillingToolField(dialog, "(L) Length", name="length")
        self.flute_length = MillingToolField(dialog, "(FL) Flute Length", name="flute_length")
        self.flutes = MillingToolField(dialog, "Flutes", name="flutes")
        self.relief_diameter = MillingToolField(dialog, "(RD) Relief Diameter", name="relief_diameter")
        self.relief_length = MillingToolField(dialog, "(RL) Relief Length", name="relief_length")

    def values(self) -> dict[str, str | None]:
        return {name: getattr(self, name).value()
                for name in MILLING_TOOL_DIMENSION_DEFAULTS}


class MillingToolNumbers(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.tool_number = MillingToolField(dialog, "Tool Number", name="tool_number")
        self.adjust_register = MillingToolField(dialog, "Adjust Register", name="adjust_register")
        self.cutcom_register = MillingToolField(dialog, "Cutcom Register", name="cutcom_register")


class MillingToolOffsets(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.z_offset = MillingToolField(dialog, "Z Offset", name="z_offset")

    def expand(self) -> None:
        self.dialog.click_group("Offsets")


class MillingToolInformation(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.catalog_number = MillingToolField(
            dialog, "Catalog Number", below=True, x_offset=100, y_offset=27,
            name="catalog_number")

    def expand(self) -> None:
        self.dialog.click_group("Information")


class MillingToolLibrary(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.reference = MillingToolField(
            dialog, "Library Reference", below=True, x_offset=100, y_offset=30,
            name="library_reference")
        self.export_part_file = MillingToolCheck(
            dialog, "Export Tool Part File")
        self._export_to_library = MillingToolButton(
            dialog, "Export Tool to Library")

    def expand(self) -> None:
        self.dialog.click_group("Library")

    def export_to_library(self) -> None:
        self._export_to_library.click()


class MillingToolPreview(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.checkbox = MillingToolCheck(dialog, "Preview")
        self.display_button = MillingToolButton(dialog, "Display")

    def toggle(self) -> None:
        self.checkbox.click()

    def display(self) -> None:
        self.display_button.click()


class MillingToolButton(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog", label: str, *,
                 row_y_tolerance: int = 10) -> None:
        super().__init__(dialog)
        self.label = label
        self.row_y_tolerance = row_y_tolerance

    def row(self) -> "OcrLine":
        wanted = _key(self.label)
        matches = [line for line in self.lines() if wanted == _key(line.text)
                   or wanted in _key(line.text)]
        if not matches:
            raise LookupError("Milling Tool button/text not found: %r" % self.label)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def click(self, *, settle: float = 0.8) -> None:
        line = self.row()
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)


class MillingToolShank(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.define = MillingToolCheck(dialog, "Define Shank")

    def toggle_define(self) -> None:
        self.define.click()


class MillingToolHolder(_DialogPart):
    """Holder source, steps and tool-insertion offset."""

    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.source = MillingToolChoice(
            dialog, "Holder Source", options=MILLING_TOOL_HOLDER_SOURCES,
            x_offset=305, y_offset=6)
        self.lower_diameter = MillingToolField(dialog, "(LD) Lower Diameter", name="lower_diameter")
        self.length = MillingToolField(dialog, "(L) Length", name="length")
        self.upper_diameter = MillingToolField(dialog, "(UD) Upper Diameter", name="upper_diameter")
        self.taper_angle = MillingToolField(dialog, "(B) Taper Angle", name="taper_angle")
        self.corner_radius = MillingToolField(dialog, "(R1) Corner Radius", name="corner_radius")
        self.offset = MillingToolField(dialog, "(OS) Offset", name="offset")

    def values(self) -> dict[str, str | None]:
        return {name: getattr(self, name).value() for name in
                ("lower_diameter", "length", "upper_diameter",
                 "taper_angle", "corner_radius", "offset")}

    def _button_at(self, dx: int, dy: int) -> None:
        self.op.click(int(self.window.rect.x + dx), int(self.window.rect.y + dy))
        self.op.wait(0.7)

    def add_step(self) -> None:
        """Click the green (+) above the Steps table."""
        self._button_at(288, 473)

    def delete_step(self) -> None:
        self._button_at(288, 497)

    def move_up(self) -> None:
        self._button_at(288, 523)

    def move_down(self) -> None:
        self._button_at(288, 545)

    def set_geometry(self, *, lower_diameter: float | int | str | None = None,
                     length: float | int | str | None = None,
                     upper_diameter: float | int | str | None = None,
                     taper_angle: float | int | str | None = None,
                     corner_radius: float | int | str | None = None) -> None:
        for field, value in (
            (self.lower_diameter, lower_diameter), (self.length, length),
            (self.upper_diameter, upper_diameter),
            (self.taper_angle, taper_angle),
            (self.corner_radius, corner_radius)):
            if value is not None:
                field.set(value)


class MillingToolEngage(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.ramp_angle = MillingToolField(dialog, "Ramp Angle", name="ramp_angle")
        self.helical_diameter = MillingToolField(dialog, "Helical Diameter", name="helical_diameter")
        self.helical_diameter_unit = MillingToolChoice(
            dialog, "Helical Diameter", options=MILLING_TOOL_UNITS,
            x_offset=258, y_offset=6)
        self.min_ramp_length = MillingToolField(dialog, "Min Ramp Length", name="min_ramp_length")
        self.min_ramp_length_unit = MillingToolChoice(
            dialog, "Min Ramp Length", options=MILLING_TOOL_UNITS,
            x_offset=258, y_offset=6)


class MillingToolCutting(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.max_cut_width = MillingToolField(dialog, "Max Cut Width", name="max_cut_width")
        self.max_cut_width_unit = MillingToolChoice(
            dialog, "Max Cut Width", options=MILLING_TOOL_UNITS,
            x_offset=258, y_offset=6)


class MillingToolMore(_DialogPart):
    def __init__(self, dialog: "MillingToolDialog") -> None:
        super().__init__(dialog)
        self.direction = MillingToolChoice(
            dialog, "Direction", options=MILLING_TOOL_DIRECTIONS,
            x_offset=235, y_offset=6)
        self.manual_tool_change = MillingToolCheck(dialog, "Manual Tool Change")
        self.coolant_through = MillingToolCheck(dialog, "Coolant Through")
        self.holder_number = MillingToolField(dialog, "Holder Number", name="holder_number")
        self.text = MillingToolField(dialog, "Text", below=True, x_offset=100,
                                     y_offset=23, name="text")
        self.tracking_points_button = MillingToolButton(dialog, "Tracking Points")
        self.z_mount = MillingToolField(dialog, "Z Mount", name="z_mount")
        self.tool_color_button = MillingToolButton(dialog, "Tool Color")
        self.engage = MillingToolEngage(dialog)
        self.cutting = MillingToolCutting(dialog)

    def open_group(self, name: str) -> None:
        self.dialog.click_group(name)

    def tracking_points(self, *, timeout: float = 8.0) -> "TrackingPointsDialog":
        line = self.tracking_points_button.row()
        # The clickable crosshair sits at the far right of the label row.
        self.op.click(int(self.window.rect.x + 288), int(line.y + 18))
        deadline = time.time() + timeout
        while time.time() < deadline:
            window = next((w for w in windows()
                           if w.title.strip() == TrackingPointsDialog.TITLE), None)
            if window is not None:
                return TrackingPointsDialog(self.op, window, self.dialog)
            self.op.wait(0.4)
        raise LookupError("Tracking Points dialog did not open")

    def open_tool_color(self, *, timeout: float = 6.0) -> "MillingToolColorDialog":
        line = self.tool_color_button.row()
        self.op.click(int(self.window.rect.x + 270), int(line.y + 5))
        deadline = time.time() + timeout
        while time.time() < deadline:
            window = next((w for w in windows()
                           if w.title.strip() == MillingToolColorDialog.TITLE), None)
            if window is not None:
                return MillingToolColorDialog(self.op, window)
            self.op.wait(0.3)
        raise LookupError("Object Color dialog did not open")


class MillingToolColorDialog:
    """The ``Object Color`` dialog opened from More -> Simulation -> Tool Color."""

    TITLE = "Object Color"
    PALETTE_ORIGIN = (26, 97)
    PALETTE_STEP = (24, 27)
    PALETTE_COLUMNS = 11

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def click_swatch(self, row: int, column: int, *, settle: float = 0.35) -> None:
        if row < 1 or column < 1 or column > self.PALETTE_COLUMNS:
            raise ValueError("palette swatch outside the 1-based 11-column grid")
        self.op.click(
            int(self.window.rect.x + self.PALETTE_ORIGIN[0]
                + (column - 1) * self.PALETTE_STEP[0]),
            int(self.window.rect.y + self.PALETTE_ORIGIN[1]
                + (row - 1) * self.PALETTE_STEP[1]))
        self.op.wait(settle)

    def _button(self, label: str) -> "OcrLine | None":
        wanted = _key(label)
        matches = [line for line in self.lines() if _key(line.text) == wanted]
        return max(matches, key=lambda item: item.y) if matches else None

    def ok(self, *, settle: float = 0.8) -> None:
        line = self._button("OK")
        if line is None:
            raise LookupError("Object Color OK not found")
        self.op.click(*line.center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 0.8) -> None:
        line = self._button("Cancel")
        if line is None:
            self.op.chord("esc")
        else:
            self.op.click(*line.center)
        self.op.wait(settle)

    close = cancel


class TrackingPointsDialog:
    """The secondary NX 2606 ``Tracking Points`` dialog."""

    TITLE = "Tracking Points"

    def __init__(self, op: "NXOperator", window: Window,
                 parent: "MillingToolDialog | None" = None) -> None:
        self.op = op
        self.window = window
        self.parent = parent
        proxy = object.__new__(MillingToolDialog)
        proxy.op = op
        proxy.window = window
        self._fields = proxy
        self.name = MillingToolField(proxy, "Name", x_offset=245, name="name")
        self.definition = MillingToolChoice(
            proxy, "Definition", options=("Full", "By Diameter"),
            x_offset=245, y_offset=6)
        self.diameter = MillingToolField(proxy, "Diameter", name="diameter")
        self.distance = MillingToolField(proxy, "Distance", name="distance")
        self.z_offset = MillingToolField(proxy, "Z Offset", name="z_offset")
        self.adjust_register = MillingToolField(proxy, "Adjust Register", name="adjust_register")
        self.cutcom_register = MillingToolField(proxy, "Cutcom Register", name="cutcom_register")
        self.add_button = MillingToolCheck(proxy, "Add", x_offset=288, y_offset=239)
        self.delete_button = MillingToolCheck(proxy, "Delete", x_offset=288, y_offset=263)
        self.move_up_button = MillingToolCheck(proxy, "Move Up", x_offset=288, y_offset=285)
        self.move_down_button = MillingToolCheck(proxy, "Move Down", x_offset=288, y_offset=308)

    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def rows(self) -> list[list[str]]:
        """OCR rows of the lower Name / Diameter / Distance table."""
        items = [line for line in self.lines()
                 if self.window.rect.y + 250 <= line.y <= self.window.rect.y + 332
                 and line.text.strip().lower() not in ("x", "个", "▲", "▼")]
        items.sort(key=lambda item: (item.y, item.x))
        rows: list[list[str]] = []
        row_y: list[int] = []
        for line in items:
            if row_y and abs(line.y - row_y[-1]) <= 6:
                rows[-1].append(line.text.strip())
            else:
                rows.append([line.text.strip()])
                row_y.append(line.y)
        return rows

    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        matches = [line for line in self.lines()
                   if _key(line.text) == wanted and line.y >= self.window.rect.y + 340]
        if not matches:
            raise LookupError("Tracking Points %s button not found" % label)
        return matches[-1]

    def ok(self, *, settle: float = 0.8) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.2) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel


class MillingToolFooter(_DialogPart):
    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        matches = [line for line in self.lines() if _key(line.text) == wanted]
        if not matches:
            raise LookupError("Milling Tool %s button not found" % label)
        return max(matches, key=lambda item: item.y)

    def ok(self, *, settle: float = 2.5) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.5) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel


class MillingToolDialog:
    """The NX 2606 CAM ``Milling Tool-5 Parameters`` dialog."""

    TITLE = MILLING_TOOL_TITLE
    CREATE_TOOL_TITLE = "Create Tool"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.tabs = MillingToolTabs(self)
        self.dimensions = MillingToolDimensions(self)
        self.description = MillingToolDescription(self)
        self.numbers = MillingToolNumbers(self)
        self.offsets = MillingToolOffsets(self)
        self.information = MillingToolInformation(self)
        self.library = MillingToolLibrary(self)
        self.preview = MillingToolPreview(self)
        self.shank = MillingToolShank(self)
        self.holder = MillingToolHolder(self)
        self.more = MillingToolMore(self)
        self.footer = MillingToolFooter(self)

    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def click_group(self, label: str, *, settle: float = 0.8) -> None:
        wanted = _key(label)
        matches = [line for line in self.lines() if _key(line.text) == wanted]
        if not matches:
            raise LookupError("Milling Tool group not found: %r" % label)
        row = sorted(matches, key=lambda item: (item.y, item.x))[0]
        self.op.click(*row.center)
        self.op.wait(settle)

    def show_tab(self, name: str) -> None:
        self.tabs.click(name)

    def help(self) -> None:
        self.op.click(int(self.window.rect.x + 280),
                      int(self.window.rect.y + 10))
        self.op.wait(0.6)

    def close(self) -> None:
        self.op.click(int(self.window.rect.x + 305),
                      int(self.window.rect.y + 10))
        self.op.wait(0.8)

    @classmethod
    def _find(cls, op: "NXOperator") -> Window | None:
        return next((window for window in windows()
                     if window.title.strip() == cls.TITLE), None)

    @classmethod
    def start_command(cls, op: "NXOperator", *, settle: float = 0.8) -> None:
        """Open Create Tool from the Manufacturing Home ribbon."""
        op.focus()
        matches = [line for line in op.ocr(full_screen=True)
                   if line.text.strip() == "Home" and 25 < line.y < 50
                   and line.x < 1225]
        if matches:
            op.click(*matches[0].center)
            op.wait(settle)
        op.click(35, 102)
        op.wait(1.0)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 40.0) -> "MillingToolDialog":
        """Return the dialog, opening Create Tool and accepting its chooser."""
        window = cls._find(op)
        if window is None:
            cls.start_command(op)
            deadline = time.time() + timeout
            chooser_clicked = False
            while time.time() < deadline:
                window = cls._find(op)
                if window is not None:
                    break
                chooser = next((w for w in windows()
                                if w.title.strip() == cls.CREATE_TOOL_TITLE), None)
                if chooser is not None and not chooser_clicked:
                    ok = next((line for line in op.ocr(window=chooser)
                               if _key(line.text) == "ok"), None)
                    if ok is not None:
                        op.click(*ok.center)
                        chooser_clicked = True
                op.wait(0.5)
        if window is None:
            raise LookupError(
                "Milling Tool-5 Parameters dialog did not open; open NX CAM "
                "(Manufacturing application and a CAM setup) and Create Tool first")
        return cls(op, window)


def open_milling_tool(op: "NXOperator", *, timeout: float = 40.0) -> MillingToolDialog:
    return MillingToolDialog.open(op, timeout=timeout)
