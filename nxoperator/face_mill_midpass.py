"""Objects for the NX 2606 CAM **Face Mill - Mid Pass** operation dialog.

The operation is a ``mill_planar`` / ``FACE_MILL_MIDPASS`` operation created with
**Create Operation** and then opened by double-clicking ``FACE_MILL_MIDPASS``
in the Operation Navigator.  NX 2606 shows it as a separate docked window whose
title is ``Face Mill Midpass - [FACE_MILL_MIDPASS]`` and whose body has a tree
of pages on the left and a scrolling form on the right::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_face_mill_midpass()       # double-clicks the operation row
    dlg.show_page("Main")
    print(dlg.main.pattern_type.value())    # "Mid Pass"
    dlg.main.depth_per_cut.set(20)
    dlg.main.reverse_direction.toggle()
    dlg.show_page("Feeds & Speeds")
    dlg.feeds_speeds.surface_speed.set(120)
    dlg.show_page("Tol. & Clearance")
    print(dlg.tol_clearance.intol.value())  # "0.0300"
    dlg.footer.ok()

Every method drives the visible NX dialog with OCR and real pointer/keyboard
input; no NX SDK is used.

Observed NX 2606 layout (1832x1026 desktop, dialog window at x=1230, 587x744):

* **Left page tree** - ``Prediction``, ``Main``, ``Geometry``,
  ``Axis & Avoidance``, ``Feeds & Speeds``, ``Strategy``, ``Non Cutting Moves``
  (expands to ``Engage/Retract``, ``Traverse``, ``Region Start Point``,
  ``Avoidance Points``), ``Tol. & Clearance``, ``Tool, Prg & Machine Control``
  and ``Options``.  Clicking ``Prediction`` switches the dialog into a
  prediction mode whose body only asks for the Cut Area; click any other page
  to leave it.
* **Main** - ``Tool`` (current ``MILL (Milling Tool-5 Parameters)``),
  ``Specify Cut Area``, ``Use Final Floor Stock Same As Part`` (checked),
  Containment {Blank (only option ``Thickness``), Floor Blank Thickness
  ``0.0000`` mm with unit choices ``mm`` / ``%Tool Diameter``}, Range Definition
  {Cut Levels Mode ``Constant Depth`` / ``Number of Levels``, Depth Per Cut
  ``30.0000`` with units ``mm`` / ``%Tool Diameter`` / ``%Flute Length``},
  Pattern {Pattern Type ``Mid Pass`` / ``Convex Hull`` (with a preview image),
  Extension Distance ``0.0000`` mm}, Offset {Pattern Offset ``0.0000`` mm},
  Direction {Reverse Direction check box}.
* **Geometry** - ``MCS_LOCAL``, ``Specify Part``, Part Stock ``0.0000``,
  Optional Geometry {``Select Check Wall``, Wall Stock ``0.0000``,
  ``Specify Check``, Check Stock ``0.00001``}, Circular Holes
  {``Ignore Holes`` (checked), Hole Size <= ``150.0000`` with units ``mm`` /
  ``%Tool Diameter``, ``Holes``, ``Exclude Edges``}.
* **Axis & Avoidance** - Avoidance Type ``Degouge`` with choices ``None`` /
  ``Trim`` / ``Degouge`` / ``Report Collisions``.
* **Feeds & Speeds** - Automatic Settings {``Set Machining Data`` icon,
  Surface Speed (smm) ``100.0000``, Feed per Tooth ``0.1178``, More →
  ``Reset from Table``}; Spindle Speed {``Spindle Speed (rpm)`` check box,
  ``1061.000``, More → Output Mode ``RPM`` (``RPM`` / ``SMM`` / ``None``),
  Direction ``CLW`` (``None`` / ``CLW`` / ``CCLW``), ``Range Status``,
  ``Text Status``}; Feed Rates {Cut ``250.0000`` mmpm, Rapid (expandable) →
  Output ``G0 - Rapid Mode``, More → Approach ``Rapid``, Engage ``100.0000``,
  First Cut ``100.0000`` %Cut, Units → Set Non Cut Units ``mmpm``, Set Cut
  Units ``mmpm``}, Automatic Feed Rate Optimization (unchecked).
* **Strategy** - Cut Order {Cut Order Between Levels ``Maintain``,
  Region Sequencing ``Standard``}.
* **Non Cutting Moves / Engage/Retract** - Open Area {Engage Type
  ``Arc - Normal to Tool Axis`` (``Linear`` / ``Arc - Normal to Tool Axis``),
  Height ``3.0000`` mm, Radius ``75.0000`` %Tool, Arc Angle ``90.0000``,
  Ramp Angle ``0.0000``, Extend before Arc ``0.0000`` mm, Extend after Arc
  ``0.0000`` mm, Retract Type ``Same as Engage`` (``Same as Engage`` /
  ``Linear`` / ``Arc - Normal to Tool Axis``)}.
* **Non Cutting Moves / Traverse** - Clearance {Part Safe Clearance
  ``3.0000`` mm, Common Clearance}, Smoothing {``Smooth Engage/Retract
  Corners``, ``Smooth Transfer Move Corners``}.
* **Non Cutting Moves / Region Start Point** - Select Points, ``Specify Point``,
  ``Add New Set``, ``List``.
* **Non Cutting Moves / Avoidance Points** - From Point / Start Point /
  Return Point / Go Home Point with Point Option ``None`` / ``Specify``, plus
  Tool Axis choices for From Point and Go Home Point.
* **Tol. & Clearance** - Method Group {Method ``METHOD``}, Tolerances
  {Intol ``0.0300``, Outol ``0.0300``}, Clearance {Tool Holder ``2.0000`` mm,
  Tool Shank ``0.5000`` mm, Tool Neck ``0.0000`` mm}.
* **Tool, Prg & Machine Control** - Program Group {Program ``PROGRAM`` with
  choices ``PROGRAM`` / ``NC_PROGRAM`` / ``NONE``, User Defined Events
  {Start of Path Events, End of Path Events}}, Motion Output {Motion Output
  Type ``Arc - Perp to Tool Axis`` with choices ``Line`` /
  ``Arc - Perp to Tool Axis`` / ``Arc - Perp/par to Tool Axis`` / ``Nurbs`` /
  ``Sinumerik Spline``, ``Output...``}, Tool Change Settings, Description,
  Notes.
* **Options** - Edit Display, Customize Dialog, Preview (checked).
* **Actions** (bottom of every page) - icon buttons with tooltips Generate,
  Replay, Display Resulting IPW, Check Tool Path, List and Select Tool Path.
* **Footer** - OK, Cancel.  The title bar carries Help (?) and Close (X).
  Pressing Esc with the dialog focused closes the whole operation dialog after
  a popup was already closed, so use the footer buttons in scripts.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "FACE_MILL_TITLE",
    "FACE_MILL_TITLE_PREFIX",
    "FACE_MILL_PAGES",
    "FACE_MILL_NAV_LABELS",
    "FACE_MILL_PAGE_MARKERS",
    "FACE_MILL_NCM_SUBPAGES",
    "FACE_MILL_NCM_MARKERS",
    "FACE_MILL_BLANK_OPTIONS",
    "FACE_MILL_CUT_LEVELS_MODES",
    "FACE_MILL_PATTERN_TYPES",
    "FACE_MILL_DEPTH_UNITS",
    "FACE_MILL_FLOOR_BLANK_UNITS",
    "FACE_MILL_HOLE_SIZE_UNITS",
    "FACE_MILL_AVOIDANCE_TYPES",
    "FACE_MILL_ENGAGE_TYPES",
    "FACE_MILL_RETRACT_TYPES",
    "FACE_MILL_POINT_OPTIONS",
    "FACE_MILL_SPINDLE_OUTPUT_MODES",
    "FACE_MILL_SPINDLE_DIRECTIONS",
    "FACE_MILL_MOTION_OUTPUT_TYPES",
    "FACE_MILL_PROGRAM_OPTIONS",
    "FACE_MILL_ACTION_BUTTONS",
    "FaceMillField",
    "FaceMillChoice",
    "FaceMillCheck",
    "FaceMillButton",
    "FaceMillMainPage",
    "FaceMillGeometryPage",
    "FaceMillAxisAvoidancePage",
    "FaceMillFeedsSpeedsPage",
    "FaceMillStrategyPage",
    "FaceMillEngageRetractPage",
    "FaceMillTraversePage",
    "FaceMillRegionStartPointPage",
    "FaceMillAvoidancePointRow",
    "FaceMillAvoidancePointsPage",
    "FaceMillNonCuttingMoves",
    "FaceMillTolClearancePage",
    "FaceMillToolProgramMachinePage",
    "FaceMillOptionsPage",
    "FaceMillActions",
    "FaceMillFooter",
    "FaceMillDialog",
    "open_face_mill_midpass",
]

FACE_MILL_TITLE = "Face Mill Midpass - [FACE_MILL_MIDPASS]"
FACE_MILL_TITLE_PREFIX = "Face Mill Midpass"
FACE_MILL_PAGES = (
    "Prediction",
    "Main",
    "Geometry",
    "Axis & Avoidance",
    "Feeds & Speeds",
    "Strategy",
    "Non Cutting Moves",
    "Tol. & Clearance",
    "Tool, Prg & Machine Control",
    "Options",
)
#: OCR label that must be searched in the left page tree for each page.  NX
#: 2606 truncates the last page caption to ``Tool, Prg & Machine Cor``.
FACE_MILL_NAV_LABELS = {
    "Prediction": "Prediction",
    "Main": "Main",
    "Geometry": "Geometry",
    "Axis & Avoidance": "Axis & Avoidance",
    "Feeds & Speeds": "Feeds & Speeds",
    "Strategy": "Strategy",
    "Non Cutting Moves": "Non Cutting Moves",
    "Tol. & Clearance": "Tol. & Clearance",
    "Tool, Prg & Machine Control": "Tool, Prg",
    "Options": "Options",
}
#: A text that only appears in the right-hand form of each page once loaded.
FACE_MILL_PAGE_MARKERS = {
    "Main": "Containment",
    "Geometry": "Circular Holes",
    "Axis & Avoidance": "Avoidance Type",
    "Feeds & Speeds": "Automatic Settings",
    "Strategy": "Cut Order",
    "Tol. & Clearance": "Method Group",
    "Tool, Prg & Machine Control": "Program Group",
    "Options": "Customize Dialog",
}
FACE_MILL_NCM_SUBPAGES = (
    "Engage/Retract",
    "Traverse",
    "Region Start Point",
    "Avoidance Points",
)
FACE_MILL_NCM_MARKERS = {
    "Engage/Retract": "Engage Type",
    "Traverse": "Part Safe Clearance",
    "Region Start Point": "Region Start Points",
    "Avoidance Points": "Go Home Point",
}
FACE_MILL_BLANK_OPTIONS = ("Thickness",)
FACE_MILL_CUT_LEVELS_MODES = ("Constant Depth", "Number of Levels")
FACE_MILL_PATTERN_TYPES = ("Mid Pass", "Convex Hull")
FACE_MILL_DEPTH_UNITS = ("mm", "%Tool Diameter", "%Flute Length")
FACE_MILL_FLOOR_BLANK_UNITS = ("mm", "%Tool Diameter")
FACE_MILL_HOLE_SIZE_UNITS = ("mm", "%Tool Diameter")
FACE_MILL_AVOIDANCE_TYPES = ("None", "Trim", "Degouge", "Report Collisions")
FACE_MILL_ENGAGE_TYPES = ("Linear", "Arc - Normal to Tool Axis")
FACE_MILL_RETRACT_TYPES = (
    "Same as Engage",
    "Linear",
    "Arc - Normal to Tool Axis",
)
FACE_MILL_POINT_OPTIONS = ("None", "Specify")
FACE_MILL_SPINDLE_OUTPUT_MODES = ("RPM", "SMM", "None")
FACE_MILL_SPINDLE_DIRECTIONS = ("None", "CLW", "CCLW")
FACE_MILL_MOTION_OUTPUT_TYPES = (
    "Line",
    "Arc - Perp to Tool Axis",
    "Arc - Perp/par to Tool Axis",
    "Nurbs",
    "Sinumerik Spline",
)
FACE_MILL_PROGRAM_OPTIONS = ("PROGRAM", "NC_PROGRAM", "NONE")
#: Horizontal pixel offsets (from the dialog's left edge, y offset 655) of the
#: icon-only Actions buttons, identified by hovering for their tooltips.
FACE_MILL_ACTION_BUTTONS = {
    "generate": 225,
    "replay": 266,
    "display_resulting_ipw": 295,
    "check_tool_path": 322,
    "list": 350,
    "select_tool_path": 546,
}


def _key(text: str) -> str:
    """Normalise OCR text: lower case, keep alphanumerics, ``%`` and ``&``."""
    return re.sub(r"[^a-z0-9%]+", "", (text or "").lower())


class _Part:
    def __init__(self, dialog: "FaceMillDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()

    def right_lines(self) -> list["OcrLine"]:
        """OCR lines of the right-hand form (excludes the left page tree)."""
        rect = self.window.rect
        return [line for line in self.lines()
                if line.x > rect.x + 180 and line.y < rect.y + 700]


class _AnchorMixin(_Part):
    anchor: str
    row_shift: int
    label: str
    occurrence: int

    def _anchor_line(self) -> "OcrLine":
        wanted = _key(self.anchor)
        rect = self.window.rect
        # Labels are left-aligned in the form column (x <= window.x + 345);
        # the value controls and OCR'd displayed values sit further right, so
        # restrict label matching to the label column to avoid matching a
        # value with the same word as its label (e.g. Program / PROGRAM).
        lines = [line for line in self.lines()
                 if rect.x + 180 < line.x <= rect.x + 345
                 and 45 < line.y < rect.y + 700]
        exact = [line for line in lines if _key(line.text) == wanted]
        if not exact:
            exact = [line for line in lines if wanted and wanted in _key(line.text)]
        if not exact:
            raise LookupError("Face Mill control label not found: %r" % self.label)
        exact.sort(key=lambda item: (item.y, item.x))
        index = min(max(self.occurrence, 0), len(exact) - 1)
        return exact[index]

    def _row_y(self) -> int:
        return int(self._anchor_line().y + self.row_shift)

    def _row_candidates(self) -> list["OcrLine"]:
        anchor = self._anchor_line()
        y = anchor.y + self.row_shift
        cands = [line for line in self.lines()
                 if line.x > anchor.x + 80 and abs(line.y - y) <= 10]
        cands.sort(key=lambda item: item.x)
        return cands


class FaceMillField(_AnchorMixin):
    """A labelled numeric/text field in the operation form.

    ``anchor`` names the OCR label line; ``row_shift`` moves to a field whose
    label sits on another row (for example the page's ``Outol`` whose OCR text
    is unstable is anchored on ``Intol`` with ``row_shift=26``).
    """

    def __init__(self, dialog: "FaceMillDialog", label: str, *,
                 anchor: str | None = None, row_shift: int = 0,
                 x_offset: int = 245, y_offset: int = 8,
                 occurrence: int = 0, name: str | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.anchor = anchor or label
        self.row_shift = row_shift
        self.occurrence = occurrence
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.name = name or label

    def value(self) -> str | None:
        cands = self._row_candidates()
        if not cands:
            return None
        return cands[0].text.strip()

    def click(self, *, settle: float = 0.35) -> None:
        anchor = self._anchor_line()
        self.op.click(int(anchor.x + self.x_offset),
                      int(anchor.y + self.row_shift + self.y_offset))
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
        return "<FaceMillField %s=%r>" % (self.name, self.value())


class FaceMillChoice(_AnchorMixin):
    """A combo box whose visible value is the right-most OCR text on the row.

    ``options`` is the catalog observed from the NX 2606 popup; pass ``None``
    for dynamic lists (for example the tool list).  ``set()`` opens the popup
    and clicks the OCR item whose text matches ``value``; when the popup text
    cannot be located it falls back to Home + Down * index + Enter.
    """

    def __init__(self, dialog: "FaceMillDialog", label: str, *,
                 options: Sequence[str] | None = None,
                 anchor: str | None = None, row_shift: int = 0,
                 x_offset: int = 270, y_offset: int = 8,
                 occurrence: int = 0, name: str | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.anchor = anchor or label
        self.row_shift = row_shift
        self.occurrence = occurrence
        self.options = None if options is None else tuple(options)
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.name = name or label

    def value(self) -> str | None:
        cands = self._row_candidates()
        if not cands:
            return None
        return cands[-1].text.strip()

    def open(self, *, settle: float = 0.5) -> None:
        anchor = self._anchor_line()
        self.op.click(int(anchor.x + self.x_offset),
                      int(anchor.y + self.row_shift + self.y_offset))
        self.op.wait(settle)

    def set(self, value: str, *, settle: float = 0.6) -> None:
        if self.options is not None and value not in self.options:
            raise ValueError("%s must be one of %s" % (self.label, self.options))
        # Locate the label before opening: a popup can cover the label or make
        # OCR drop it while the list is showing.
        anchor = self._anchor_line()
        self.op.click(int(anchor.x + self.x_offset),
                      int(anchor.y + self.row_shift + self.y_offset))
        self.op.wait(0.5)
        y = anchor.y + self.row_shift
        rect = self.window.rect
        wanted = _key(value)
        items = [line for line in self.op.ocr(full_screen=True)
                 if line.x > rect.x + 150 and y - 4 <= line.y <= y + 360
                 and _key(line.text) == wanted]
        if items:
            # The popup item nearest below the field is the list entry; the
            # displayed (old) value also OCRs on the anchor row, so prefer a
            # line strictly below the row when one exists.
            below = [line for line in items if line.y > y + 12]
            target = sorted(below or items,
                            key=lambda item: (item.y, item.x))[0]
            self.op.click(*target.center)
            self.op.wait(settle)
            return
        if self.options is None:
            raise LookupError("popup item not found: %r" % value)
        self.op.chord("home")
        for _ in range(self.options.index(value)):
            self.op.chord("down")
        self.op.chord("enter")
        self.op.wait(settle)

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return "<FaceMillChoice %s=%r>" % (self.name, self.value())


class FaceMillCheck(_AnchorMixin):
    """A check box whose label is OCR-readable (box sits 16 px to its left)."""

    def __init__(self, dialog: "FaceMillDialog", label: str, *,
                 anchor: str | None = None, row_shift: int = 0,
                 x_offset: int = -16, y_offset: int = 8,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.anchor = anchor or label
        self.row_shift = row_shift
        self.occurrence = occurrence
        self.x_offset = x_offset
        self.y_offset = y_offset

    def click(self, *, settle: float = 0.55) -> None:
        anchor = self._anchor_line()
        x = max(self.window.rect.x + 20, int(anchor.x + self.x_offset))
        self.op.click(x, int(anchor.y + self.row_shift + self.y_offset))
        self.op.wait(settle)

    toggle = click


class FaceMillButton(_Part):
    """A text button/label inside the right-hand form (any of ``anchors``)."""

    def __init__(self, dialog: "FaceMillDialog", label: str, *,
                 anchors: Sequence[str] | None = None,
                 settle: float = 0.8) -> None:
        super().__init__(dialog)
        self.label = label
        self.anchors = tuple(anchors or (label,))
        self.settle = settle

    def row(self) -> "OcrLine":
        rect = self.window.rect
        lines = [line for line in self.lines()
                 if line.x > rect.x + 180 and 45 < line.y < rect.y + 700]
        for anchor in self.anchors:
            wanted = _key(anchor)
            exact = [line for line in lines if _key(line.text) == wanted]
            if exact:
                return sorted(exact, key=lambda item: (item.y, item.x))[0]
        for anchor in self.anchors:
            wanted = _key(anchor)
            partial = [line for line in lines if wanted and wanted in _key(line.text)]
            if partial:
                return sorted(partial, key=lambda item: (item.y, item.x))[0]
        raise LookupError("Face Mill button not found: %r" % self.label)

    def click(self, *, settle: float | None = None) -> None:
        row = self.row()
        self.op.click(*row.center)
        self.op.wait(self.settle if settle is None else settle)


class FaceMillMainPage(_Part):
    """Main page of the Face Mill - Mid Pass dialog."""

    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.tool = FaceMillChoice(dialog, "Tool", x_offset=235)
        self.specify_cut_area = FaceMillButton(dialog, "Specify Cut Area")
        self.use_final_floor_stock = FaceMillCheck(
            dialog, "Use Final Floor Stock Same As Part")
        self.blank = FaceMillChoice(dialog, "Blank",
                                    options=FACE_MILL_BLANK_OPTIONS, x_offset=235)
        self.floor_blank_thickness = FaceMillField(
            dialog, "Floor Blank Thickness", x_offset=240)
        self.floor_blank_unit = FaceMillChoice(
            dialog, "Floor Blank Thickness",
            options=FACE_MILL_FLOOR_BLANK_UNITS, x_offset=305,
            name="floor_blank_unit")
        self.cut_levels_mode = FaceMillChoice(
            dialog, "Cut Levels Mode", options=FACE_MILL_CUT_LEVELS_MODES)
        self.depth_per_cut = FaceMillField(dialog, "Depth Per Cut", x_offset=235)
        self.depth_unit = FaceMillChoice(
            dialog, "Depth Per Cut", options=FACE_MILL_DEPTH_UNITS,
            x_offset=305, name="depth_unit")
        self.pattern_type = FaceMillChoice(
            dialog, "Pattern Type", options=FACE_MILL_PATTERN_TYPES)
        self.extension_distance = FaceMillField(dialog, "Extension Distance")
        self.pattern_offset = FaceMillField(dialog, "Pattern Offset")
        self.reverse_direction = FaceMillCheck(dialog, "Reverse Direction")

    def values(self) -> dict[str, str | None]:
        return {
            "tool": self.tool.value(),
            "blank": self.blank.value(),
            "floor_blank_thickness": self.floor_blank_thickness.value(),
            "floor_blank_unit": self.floor_blank_unit.value(),
            "cut_levels_mode": self.cut_levels_mode.value(),
            "depth_per_cut": self.depth_per_cut.value(),
            "depth_unit": self.depth_unit.value(),
            "pattern_type": self.pattern_type.value(),
            "extension_distance": self.extension_distance.value(),
            "pattern_offset": self.pattern_offset.value(),
        }


class FaceMillGeometryPage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.geometry_group = FaceMillChoice(dialog, "Geometry", occurrence=1,
                                             x_offset=270)
        self.specify_part = FaceMillButton(dialog, "Specify Part")
        self.part_stock = FaceMillField(dialog, "Part Stock", x_offset=270)
        self.select_check_wall = FaceMillButton(dialog, "Select Check Wall")
        self.wall_stock = FaceMillField(dialog, "Wall Stock", x_offset=290)
        self.specify_check = FaceMillButton(dialog, "Specify Check")
        self.check_stock = FaceMillField(dialog, "Check Stock", x_offset=290)
        self.ignore_holes = FaceMillCheck(dialog, "Ignore Holes")
        self.hole_size = FaceMillField(dialog, "Hole Size <=", x_offset=220)
        self.hole_size_unit = FaceMillChoice(
            dialog, "Hole Size <=", options=FACE_MILL_HOLE_SIZE_UNITS,
            x_offset=305, name="hole_size_unit")
        self.holes = FaceMillButton(dialog, "Holes")
        self.exclude_edges = FaceMillCheck(dialog, "Exclude Edges")

    def values(self) -> dict[str, str | None]:
        return {
            "geometry_group": self.geometry_group.value(),
            "part_stock": self.part_stock.value(),
            "wall_stock": self.wall_stock.value(),
            "check_stock": self.check_stock.value(),
            "hole_size": self.hole_size.value(),
            "hole_size_unit": self.hole_size_unit.value(),
        }


class FaceMillAxisAvoidancePage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.avoidance_type = FaceMillChoice(
            dialog, "Avoidance Type", options=FACE_MILL_AVOIDANCE_TYPES)

    def values(self) -> dict[str, str | None]:
        return {"avoidance_type": self.avoidance_type.value()}


class FaceMillFeedsSpeedsPage(_Part):
    """Feeds & Speeds page, including its expandable ``More`` groups."""

    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.set_machining_data = FaceMillButton(dialog, "Set Machining Data")
        self.surface_speed = FaceMillField(dialog, "Surface Speed (smm)",
                                           x_offset=250)
        self.feed_per_tooth = FaceMillField(dialog, "Feed per Tooth", x_offset=270)
        self.reset_from_table = FaceMillButton(dialog, "Reset from Table")
        self.spindle_speed = FaceMillField(dialog, "Spindle Speed (rpm)",
                                           x_offset=240)
        self.output_mode = FaceMillChoice(
            dialog, "Output Mode", options=FACE_MILL_SPINDLE_OUTPUT_MODES)
        self.direction = FaceMillChoice(
            dialog, "Direction", options=FACE_MILL_SPINDLE_DIRECTIONS)
        self.range_status = FaceMillButton(dialog, "Range Status")
        self.text_status = FaceMillButton(dialog, "Text Status")
        self.cut = FaceMillField(dialog, "cut", x_offset=215)
        self.output = FaceMillButton(dialog, "Output", anchors=("Output", "Oupput", "Ouput"))
        self.approach = FaceMillChoice(dialog, "Approach", x_offset=245)
        self.engage = FaceMillField(dialog, "Engage", x_offset=170)
        self.first_cut = FaceMillField(dialog, "First Cut", anchor="Engage",
                                       row_shift=28, x_offset=170,
                                       name="first_cut")
        self.set_non_cut_units = FaceMillChoice(dialog, "Set Non Cut Units",
                                                x_offset=235)
        self.set_cut_units = FaceMillChoice(dialog, "Set Cut Units", x_offset=235)
        self.automatic_feed_rate_optimization = FaceMillCheck(
            dialog, "Automatic Feed Rate Optimization")

    def more_headers(self) -> list["OcrLine"]:
        """Visible ``More`` group headers of the right form, top to bottom."""
        return sorted((line for line in self.right_lines()
                       if line.text.strip() == "More"), key=lambda item: item.y)

    def click_more(self, index: int = 0, *, settle: float = 1.0) -> None:
        headers = self.more_headers()
        if not headers:
            raise LookupError("no visible 'More' group header on Feeds & Speeds")
        row = headers[index]
        self.op.click(*row.center)
        self.op.wait(settle)

    def _line(self, text: str) -> "OcrLine | None":
        wanted = _key(text)
        rows = [line for line in self.right_lines() if _key(line.text) == wanted]
        if not rows:
            return None
        return sorted(rows, key=lambda item: item.y)[0]

    def _wait_for(self, marker: str, timeout: float = 8.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.op.wait(0.6)
            if any(marker.lower() in line.text.lower()
                   for line in self.right_lines()):
                return True
        return False

    def show_automatic_details(self) -> bool:
        """Toggle the ``More`` under Automatic Settings (reveals Reset from Table)."""
        tooth = self._line("Feed per Tooth")
        headers = self.more_headers()
        pick = [h for h in headers if tooth is not None and 0 < h.y - tooth.y <= 70]
        if not pick:
            return False
        self.op.click(*pick[0].center)
        self._wait_for("Reset from Table")
        return True

    def show_spindle_details(self) -> bool:
        """Toggle the ``More`` under Spindle Speed (Output Mode / Direction)."""
        spindle = self._line("Spindle Speed")
        headers = self.more_headers()
        pick = [h for h in headers if spindle is not None and 0 < h.y - spindle.y <= 80]
        if not pick:
            return False
        self.op.click(*pick[0].center)
        self._wait_for("Output Mode")
        return True

    def show_rapid_details(self) -> bool:
        """Expand the ``Rapid`` feed group (reveals Output)."""
        rapid = None
        for line in self.right_lines():
            if (_key(line.text) == "rapid"
                    and line.x < self.window.rect.x + 230):
                rapid = line
        if rapid is None:
            return False
        self.op.click(*rapid.center)
        self._wait_for("Rapid Mode")
        return True

    def show_feed_rates_details(self) -> bool:
        """Expand the Feed Rates ``More`` group (Approach / Engage / First Cut)."""
        rapid = None
        for line in self.right_lines():
            if (_key(line.text) == "rapid" and line.y > 300
                    and line.x < self.window.rect.x + 230):
                rapid = line
        headers = [h for h in self.more_headers() if rapid is not None and h.y > rapid.y]
        if not headers:
            return False
        self.op.click(*headers[0].center)
        self._wait_for("Approach")
        return True

    def show_units_details(self) -> bool:
        """Expand the ``Units`` group (Set Non Cut / Set Cut Units).

        The group can sit below the visible area once the other groups are
        expanded, so the page is scrolled down a few notches when needed.
        """
        unit = self._line("Units")
        for _ in range(3):
            if unit is not None:
                break
            self.op.scroll(-6, at=(self.window.rect.x + 206,
                                   self.window.rect.y + 560))
            self.op.wait(1.2)
            unit = self._line("Units")
        if unit is None:
            return False
        self.op.click(*unit.center)
        self._wait_for("Set Non Cut Units")
        return True

    def values(self) -> dict[str, str | None]:
        return {
            "surface_speed": self.surface_speed.value(),
            "feed_per_tooth": self.feed_per_tooth.value(),
            "spindle_speed": self.spindle_speed.value(),
            "cut": self.cut.value(),
        }


class FaceMillStrategyPage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.cut_order_between_levels = FaceMillChoice(
            dialog, "Cut Order Between Levels", x_offset=235)
        self.region_sequencing = FaceMillChoice(
            dialog, "Region Sequencing", x_offset=235)

    def values(self) -> dict[str, str | None]:
        return {
            "cut_order_between_levels": self.cut_order_between_levels.value(),
            "region_sequencing": self.region_sequencing.value(),
        }


class FaceMillEngageRetractPage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.engage_type = FaceMillChoice(
            dialog, "Engage Type", options=FACE_MILL_ENGAGE_TYPES)
        self.height = FaceMillField(dialog, "Height", x_offset=240)
        self.radius = FaceMillField(dialog, "Radius", x_offset=230)
        self.arc_angle = FaceMillField(dialog, "Arc Angle", x_offset=270)
        self.ramp_angle = FaceMillField(dialog, "Ramp Angle", x_offset=290)
        self.extend_before_arc = FaceMillField(dialog, "Extend before Arc")
        self.extend_after_arc = FaceMillField(dialog, "Extend after Arc")
        self.retract_type = FaceMillChoice(
            dialog, "Retract Type", options=FACE_MILL_RETRACT_TYPES)

    def values(self) -> dict[str, str | None]:
        return {
            "engage_type": self.engage_type.value(),
            "height": self.height.value(),
            "radius": self.radius.value(),
            "arc_angle": self.arc_angle.value(),
            "ramp_angle": self.ramp_angle.value(),
            "extend_before_arc": self.extend_before_arc.value(),
            "extend_after_arc": self.extend_after_arc.value(),
            "retract_type": self.retract_type.value(),
        }


class FaceMillTraversePage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.part_safe_clearance = FaceMillField(
            dialog, "Part Safe Clearance", occurrence=1, x_offset=230)
        self.common_clearance = FaceMillButton(dialog, "Common Clearance")
        self.smooth_engage_retract_corners = FaceMillCheck(
            dialog, "Smooth Engage/Retract Corners")
        self.smooth_transfer_move_corners = FaceMillCheck(
            dialog, "Smooth Transfer Move Corners")

    def values(self) -> dict[str, str | None]:
        return {"part_safe_clearance": self.part_safe_clearance.value()}


class FaceMillRegionStartPointPage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.select_points = FaceMillButton(dialog, "Select Points")
        self.specify_point = FaceMillButton(dialog, "Specify Point")
        self.add_new_set = FaceMillButton(dialog, "Add New Set")
        self.list = FaceMillButton(dialog, "List")


class FaceMillAvoidancePointRow(_Part):
    """One avoidance point row (From / Start / Return / Go Home)."""

    def __init__(self, dialog: "FaceMillDialog", anchor: str, *,
                 has_tool_axis: bool = False) -> None:
        super().__init__(dialog)
        self.name = anchor
        self.point_option = FaceMillChoice(
            dialog, anchor + " Point Option", anchor=anchor, row_shift=31,
            options=FACE_MILL_POINT_OPTIONS, x_offset=215,
            name=anchor + ".point_option")
        self.tool_axis = None
        if has_tool_axis:
            # From Point's Tool Axis is the row right below its Point Option;
            # Go Home Point's Tool Axis is the row below its Point Option.
            self.tool_axis = FaceMillChoice(
                dialog, anchor + " Tool Axis", anchor=anchor, row_shift=57,
                options=FACE_MILL_POINT_OPTIONS, x_offset=215,
                name=anchor + ".tool_axis")

    def values(self) -> dict[str, str | None]:
        out = {"point_option": self.point_option.value()}
        if self.tool_axis is not None:
            out["tool_axis"] = self.tool_axis.value()
        return out


class FaceMillAvoidancePointsPage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.from_point = FaceMillAvoidancePointRow(dialog, "From Point",
                                                    has_tool_axis=True)
        self.start_point = FaceMillAvoidancePointRow(dialog, "Start Point")
        self.return_point = FaceMillAvoidancePointRow(dialog, "Return Point")
        self.go_home_point = FaceMillAvoidancePointRow(dialog, "Go Home Point",
                                                       has_tool_axis=True)

    def values(self) -> dict[str, str | None]:
        out: dict[str, str | None] = {}
        for row in (self.from_point, self.start_point, self.return_point,
                    self.go_home_point):
            for key, value in row.values().items():
                out["%s_%s" % (row.name, key)] = value
        return out


class FaceMillNonCuttingMoves(_Part):
    """The Non Cutting Moves page with its four sub-pages."""

    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.engage_retract = FaceMillEngageRetractPage(dialog)
        self.traverse = FaceMillTraversePage(dialog)
        self.region_start_point = FaceMillRegionStartPointPage(dialog)
        self.avoidance_points = FaceMillAvoidancePointsPage(dialog)

    def _visible_sub_labels(self) -> list["OcrLine"]:
        rect = self.window.rect
        out = []
        for label in FACE_MILL_NCM_SUBPAGES:
            wanted = _key(label)
            for line in self.lines():
                if (rect.x + 5 <= line.x <= rect.x + 185
                        and rect.y + 45 <= line.y <= rect.y + 380
                        and wanted in _key(line.text)):
                    out.append(line)
                    break
        return out

    def expand(self, *, timeout: float = 12.0) -> None:
        """Expand the Non Cutting Moves node in the left page tree."""
        if len(self._visible_sub_labels()) >= len(FACE_MILL_NCM_SUBPAGES):
            return
        rect = self.window.rect
        parent = None
        for line in self.lines():
            if (rect.x + 5 <= line.x <= rect.x + 185
                    and _key(line.text) == _key("Non Cutting Moves")):
                parent = line
                break
        if parent is None:
            raise LookupError("Non Cutting Moves node not found")
        self.op.click(*parent.center)
        self.op.wait(0.8)
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.op.wait(0.6)
            if len(self._visible_sub_labels()) >= len(FACE_MILL_NCM_SUBPAGES):
                return
        raise LookupError("Non Cutting Moves sub-pages did not appear")

    def show(self, name: str, *, timeout: float = 20.0) -> None:
        """Switch to a Non Cutting Moves sub-page."""
        if name not in FACE_MILL_NCM_SUBPAGES:
            raise ValueError("unknown Non Cutting Moves sub-page: %r" % name)
        self.expand()
        rect = self.window.rect
        wanted = _key(name)
        for attempt in range(3):
            row = None
            for line in self.lines():
                if (rect.x + 5 <= line.x <= rect.x + 185
                        and rect.y + 45 <= line.y <= rect.y + 380
                        and wanted in _key(line.text)):
                    row = line
                    break
            if row is None:
                self.expand()
                continue
            self.op.click(*row.center)
            self.op.wait(0.8)
            marker = FACE_MILL_NCM_MARKERS[name]
            deadline = time.time() + timeout
            while time.time() < deadline:
                self.op.wait(0.6)
                if any(marker in line.text for line in self.right_lines()):
                    self.op.wait(0.3)
                    return
        raise LookupError("Non Cutting Moves page did not become %r" % name)


class FaceMillTolClearancePage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.method = FaceMillChoice(dialog, "Method", options=("METHOD",),
                                     x_offset=220)
        self.intol = FaceMillField(dialog, "Intol", x_offset=250)
        self.outol = FaceMillField(dialog, "Outol", anchor="Intol", row_shift=26,
                                   x_offset=250, name="outol")
        self.tool_holder = FaceMillField(dialog, "Tool Holder", x_offset=245)
        self.tool_shank = FaceMillField(dialog, "Tool Shank", x_offset=245)
        self.tool_neck = FaceMillField(dialog, "Tool Neck", x_offset=245)

    def values(self) -> dict[str, str | None]:
        return {
            "method": self.method.value(),
            "intol": self.intol.value(),
            "outol": self.outol.value(),
            "tool_holder": self.tool_holder.value(),
            "tool_shank": self.tool_shank.value(),
            "tool_neck": self.tool_neck.value(),
        }


class FaceMillToolProgramMachinePage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.program = FaceMillChoice(dialog, "Program",
                                      options=FACE_MILL_PROGRAM_OPTIONS,
                                      x_offset=225)
        self.start_of_path_events = FaceMillButton(dialog, "Start of Path Events")
        self.end_of_path_events = FaceMillButton(dialog, "End of Path Events")
        self.motion_output_type = FaceMillChoice(
            dialog, "Motion Output Type", anchor="Motion Output", row_shift=32,
            options=FACE_MILL_MOTION_OUTPUT_TYPES, x_offset=235,
            name="motion_output_type")
        self.output = FaceMillButton(dialog, "Output",
                                     anchors=("Output", "Oupput", "Ouput"))
        self.tool_change_settings = FaceMillButton(dialog, "Tool Change Settings")
        self.description = FaceMillField(dialog, "Description", row_shift=28,
                                         x_offset=150, anchor="Description")
        self.notes = FaceMillField(dialog, "Notes", anchor="Notes", row_shift=28,
                                   x_offset=100, occurrence=1, name="notes")

    def values(self) -> dict[str, str | None]:
        return {
            "program": self.program.value(),
            "motion_output_type": self.motion_output_type.value(),
            "description": self.description.value(),
        }


class FaceMillOptionsPage(_Part):
    def __init__(self, dialog: "FaceMillDialog") -> None:
        super().__init__(dialog)
        self.edit_display = FaceMillButton(dialog, "Edit Display")
        self.customize_dialog = FaceMillButton(dialog, "Customize Dialog")
        self.preview = FaceMillCheck(dialog, "Preview")


class FaceMillActions(_Part):
    """Icon-only Actions row at the bottom of the operation dialog."""

    def click(self, name: str, *, settle: float = 2.0) -> None:
        if name not in FACE_MILL_ACTION_BUTTONS:
            raise ValueError("unknown Face Mill action: %r" % name)
        x = int(self.window.rect.x + FACE_MILL_ACTION_BUTTONS[name])
        y = int(self.window.rect.y + 655)
        self.op.click(x, y)
        self.op.wait(settle)

    def generate(self, *, settle: float = 20.0) -> None:
        self.click("generate", settle=settle)

    def replay(self, *, settle: float = 4.0) -> None:
        self.click("replay", settle=settle)

    def display_resulting_ipw(self, *, settle: float = 4.0) -> None:
        self.click("display_resulting_ipw", settle=settle)

    def check_tool_path(self, *, settle: float = 6.0) -> None:
        self.click("check_tool_path", settle=settle)

    def list(self, *, settle: float = 1.5) -> None:
        self.click("list", settle=settle)

    def select_tool_path(self, *, settle: float = 1.5) -> None:
        self.click("select_tool_path", settle=settle)


class FaceMillFooter(_Part):
    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        matches = [line for line in self.lines() if _key(line.text) == wanted]
        if not matches:
            raise LookupError("Face Mill %s button not found" % label)
        return max(matches, key=lambda item: item.y)

    def ok(self, *, settle: float = 4.0) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 2.0) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel


class FaceMillDialog:
    """The NX 2606 CAM ``Face Mill Midpass - [FACE_MILL_MIDPASS]`` dialog."""

    TITLE = FACE_MILL_TITLE
    TITLE_PREFIX = FACE_MILL_TITLE_PREFIX
    PAGES = FACE_MILL_PAGES
    NAV_LABELS = FACE_MILL_NAV_LABELS
    PAGE_MARKERS = FACE_MILL_PAGE_MARKERS

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.main = FaceMillMainPage(self)
        self.geometry = FaceMillGeometryPage(self)
        self.axis_avoidance = FaceMillAxisAvoidancePage(self)
        self.feeds_speeds = FaceMillFeedsSpeedsPage(self)
        self.strategy = FaceMillStrategyPage(self)
        self.non_cutting_moves = FaceMillNonCuttingMoves(self)
        self.tol_clearance = FaceMillTolClearancePage(self)
        self.tool_program_machine = FaceMillToolProgramMachinePage(self)
        self.options = FaceMillOptionsPage(self)
        self.actions = FaceMillActions(self)
        self.footer = FaceMillFooter(self)

    # -- OCR helpers -------------------------------------------------------
    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def right_lines(self) -> list["OcrLine"]:
        rect = self.window.rect
        return [line for line in self.lines()
                if line.x > rect.x + 180 and line.y < rect.y + 700]

    def right_text(self) -> str:
        return "\n".join(line.text for line in self.right_lines())

    def page(self, name: str):
        """Return the page object for ``name`` (see ``PAGES``)."""
        mapping = {
            "Main": self.main,
            "Geometry": self.geometry,
            "Axis & Avoidance": self.axis_avoidance,
            "Feeds & Speeds": self.feeds_speeds,
            "Strategy": self.strategy,
            "Non Cutting Moves": self.non_cutting_moves,
            "Tol. & Clearance": self.tol_clearance,
            "Tool, Prg & Machine Control": self.tool_program_machine,
            "Options": self.options,
        }
        if name not in mapping:
            raise ValueError("unknown Face Mill page: %r" % name)
        return mapping[name]

    def _nav_line(self, search: str) -> "OcrLine | None":
        rect = self.window.rect
        wanted = _key(search)
        cand = [line for line in self.lines()
                if rect.x + 5 <= line.x <= rect.x + 185
                and rect.y + 45 <= line.y <= rect.y + 380
                and wanted and wanted in _key(line.text)]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def show_page(self, name: str, *, timeout: float = 25.0) -> "FaceMillDialog":
        """Click the page in the left tree and wait for its form to load."""
        if name not in FACE_MILL_NAV_LABELS:
            raise ValueError("unknown Face Mill page: %r" % name)
        search = FACE_MILL_NAV_LABELS[name]
        marker = FACE_MILL_PAGE_MARKERS.get(name)
        for attempt in range(3):
            row = self._nav_line(search)
            if row is not None:
                self.op.click(*row.center)
                self.op.wait(0.8)
            deadline = time.time() + timeout
            while time.time() < deadline:
                self.op.wait(0.6)
                if marker is None or marker in self.right_text():
                    self.op.wait(0.4)
                    return self
        raise LookupError("Face Mill page did not become %r" % name)

    def click_group(self, label: str, *, settle: float = 0.8) -> None:
        wanted = _key(label)
        rect = self.window.rect
        matches = [line for line in self.lines()
                   if line.x > rect.x + 180 and _key(line.text) == wanted]
        if not matches:
            raise LookupError("Face Mill group not found: %r" % label)
        row = sorted(matches, key=lambda item: (item.y, item.x))[0]
        self.op.click(*row.center)
        self.op.wait(settle)

    def help(self) -> None:
        self.op.click(int(self.window.rect.x + 283),
                      int(self.window.rect.y + 10))
        self.op.wait(0.6)

    def close(self) -> None:
        self.op.click(int(self.window.rect.x + 305),
                      int(self.window.rect.y + 10))
        self.op.wait(0.8)

    # -- opening -----------------------------------------------------------
    @classmethod
    def _find(cls, op: "NXOperator") -> Window | None:
        return next((window for window in windows()
                     if window.title.strip().startswith(cls.TITLE_PREFIX)), None)

    @classmethod
    def operation_row(cls, op: "NXOperator") -> tuple[int, int]:
        """Find the FACE_MILL_MIDPASS row in the Operation Navigator."""
        rows = [line for line in op.ocr(full_screen=True)
                if line.x < 360 and 240 < line.y < 470
                and "FACE_MILL_MID" in line.text.upper().replace(" ", "_")]
        if not rows:
            raise LookupError(
                "FACE_MILL_MIDPASS operation row not found in the Operation "
                "Navigator; open the CAM part (Manufacturing application) first")
        row = sorted(rows, key=lambda item: item.y)[0]
        return (int(row.center[0]), int(row.center[1]))

    @classmethod
    def start_command(cls, op: "NXOperator", *,
                      row: tuple[int, int] | None = None) -> None:
        """Double-click the FACE_MILL_MIDPASS operation row to edit it."""
        op.focus()
        op.wait(0.5)
        if row is None:
            row = cls.operation_row(op)
        op.click(int(row[0]), int(row[1]), count=2)
        op.wait(1.0)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "FaceMillDialog":
        """Return the dialog, opening it from the Operation Navigator if needed."""
        window = cls._find(op)
        if window is None:
            cls.start_command(op, row=row)
            deadline = time.time() + timeout
            while time.time() < deadline:
                op.wait(0.8)
                window = cls._find(op)
                if window is not None:
                    break
        if window is None:
            raise LookupError(
                "Face Mill Midpass dialog did not open; open the NX CAM part "
                "(Manufacturing application) and double-click FACE_MILL_MIDPASS")
        dialog = cls(op, window)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if "Containment" in dialog.right_text():
                    break
            except Exception:  # pragma: no cover - OCR transient
                pass
            op.wait(0.8)
        return dialog


def open_face_mill_midpass(op: "NXOperator", *, row: tuple[int, int] | None = None,
                           timeout: float = 45.0) -> FaceMillDialog:
    return FaceMillDialog.open(op, row=row, timeout=timeout)
