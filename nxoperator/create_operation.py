"""Objects for the NX 2606 CAM **Create Operation** dialog.

NX 2606 Manufacturing -> Home > Insert -> **Create Operation** opens a docked
window at the top right (title ``Create Operation``; 386x644 for mill_planar,
taller for types with more subtypes, 322 wide for types with few/no subtype
icons).  The dialog contains

* **Type** - a dropdown of 16 CAM template types (``mill_planar``,
  ``hole_making``, ... ``cam_test_new``, ``cam_legacy``) plus ``Browse ...``
  which opens the *Template part* file picker (``*.prt``).  Selecting a type
  loads its template; a *Work in Progress* box can show for a few seconds.
* **Operation Subtype** - an icon grid (3 or 4 rows of 6 columns) with real
  NX icons.  Hovering an icon shows a large tooltip with its name and
  description.  Selecting one writes its default *System Name* and
  *User-defined Name*.  The 16 types carry 183 subtypes in total.
* **Location** - four dropdowns: Program (NC_PROGRAM / NONE / PROGRAM),
  Tool (NONE / existing tools like MILL / Browse... which opens *Tool
  Selection*), Geometry (MCS_LOCAL / MCS_LOCAL_1 / MCS_MAIN / NONE /
  WORKPIECE / WORKPIECE_1 for the manual fixture) and Method (METHOD /
  MILL_FINISH / MILL_METHOD / MILL_ROUGH / MILL_SEMI_FINISH / NONE).
* **Name** - editable ``System Name`` and ``User-defined Name``.  Clearing
  and retyping uses Home / Shift+End / Delete because Ctrl+A does not select
  the text in an NX text field.  Duplicate system names are accepted by NX.
* **OK / Apply / Cancel** - OK and Apply both create the operation (after a
  wait of about 14 s) and open its own operation dialog, whose title is
  ``<Subtype> - [<System Name>]``; Cancel closes without creating.

Example::

    from nxoperator import NXOperator
    op = NXOperator("Designcenter")
    dlg = op.open_create_operation()
    print(dlg.type.value())                      # "mill_planar"
    print(dlg.subtype.available()[:3])           # ["Face Mill Midpass", ...]
    dlg.type.select("hole_making", settle=3.0)
    dlg.subtype.select("Drilling")
    dlg.program.select("PROGRAM")
    dlg.tool.select("MILL (Milling Tool-5 Parameters)")
    dlg.geometry.select("WORKPIECE_1")
    dlg.method.select("MILL_ROUGH")
    dlg.name.system.set("QA_OP_10")
    dlg.name.user_defined.set("QA Operation 10")
    follow = dlg.ok()                            # operation dialog Window wrapper
    follow.cancel()

Every method drives the visible NX dialog with OCR and real pointer/keyboard
input; no NX SDK is used.  The subtype tables are the names observed by
hovering all 183 icons in NX 2606; the icon grid positions (including the
centred narrow-dialog layouts of ``generic_motion``, ``robot`` and
``cam_test_new``) were measured on the same 1832x1026 desktop.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "CREATE_OPERATION_TITLE",
    "CREATE_OPERATION_TYPES",
    "CREATE_OPERATION_SUBTYPES",
    "CREATE_OPERATION_SUBTYPE_IDS",
    "CREATE_OPERATION_TYPE_LAYOUT",
    "CREATE_OPERATION_BROWSE",
    "CREATE_OPERATION_TOOL_BROWSE",
    "TEMPLATE_PART_TITLE",
    "TOOL_SELECTION_TITLE",
    "CreateOperationType",
    "CreateOperationChoice",
    "CreateOperationSubtype",
    "CreateOperationName",
    "CreateOperationFooter",
    "CreateOperationLocation",
    "CreateOperationFollowUp",
    "CreateOperationDialog",
    "open_create_operation",
]

CREATE_OPERATION_TITLE = "Create Operation"
CREATE_OPERATION_TYPES = (
    'mill_planar',
    'hole_making',
    'mill_contour',
    'mill_rotary',
    'mill_multi-axis',
    'mill_multi_blade',
    'generic_motion',
    'turning',
    'centerline',
    'multi_axis_deposition',
    'fixed_axis_deposition',
    'probing',
    'inspection',
    'robot',
    'cam_test_new',
    'cam_legacy',

)
#: Display names shown by the subtype icon tooltip, per Type (in grid order).
CREATE_OPERATION_SUBTYPES = {
    'mill_planar': (
        'Face Mill Midpass',
        'Face Mill Spiral',
        'Face Mill Zigzag',
        '2D Wall Mill',
        'Floor Wall',
        'Pocketing',
        'Wall Profiling',
        'Wall Floor Profiling',
        'Planar Profiling',
        'Planar Mill',
        'Groove Milling',
        'Planar Deburring',
        'Floor Facing',
        'Face Milling Manual',
        'Planar Text',
        'Mill Control',
        'Documentation',
    ),
    'hole_making': (
        'Spot Drilling',
        'Drilling',
        'Deep Hole Drilling',
        'Sequential Drilling',
        'Spot Facing',
        'Hole Milling',
        'Boss Milling',
        'Countersinking',
        'Counterboring',
        'Back Counter Sinking',
        'Hole Chamfer Milling',
        'Radial Groove Milling',
        'Boring / Reaming',
        'Tapping',
        'Thread Milling',
        'Boss Thread Milling',
        'Mill Control',
        'Documentation',
    ),
    'mill_contour': (
        'Cavity Mill',
        '3D Adaptive Roughing',
        'Plunge Milling',
        'Quick Roughing',
        'Rest Milling',
        'Zlevel Profile Steep',
        'Zlevel Undercut',
        'Fixed Axis Guiding Curves',
        'Area Mill',
        'Flow Mill Single',
        'Flow Mill Multiple',
        'Flow Mill Ref Tool',
        'Curve Drive',
        'Solid Profile 3D',
        'Profile 3D',
        'Contour Text',
        'Streamline',
        'Contour Surface Area',
        '3 Axis Deburring',
        'Mill Control',
        'Documentation',
    ),
    'mill_rotary': (
        'Turn Milling',
        'Rotary Roughing',
        'Rotary Floor',
        'Rotary Deburring',
        'Mill Control',
        'Documentation',
    ),
    'mill_multi-axis': (
        'Multi Axis Roughing',
        'Variable Axis Guiding Curves',
        'Contour Profile',
        'Variable Streamline',
        'Variable Contour',
        'Wall Finish-Barrel Swarf',
        'Zlevel 5axis',
        'Sequential Mill',
        'Tube Rough',
        'Tube Finish',
        'Multi Axis Deburring',
        'Mill Control',
        'Documentation',
    ),
    'mill_multi_blade': (
        'Impeller Rough',
        'Impeller Hub Finish',
        'Impeller Blade Finish',
        'Impeller Blend Finish',
        'Impeller Blade Swarf',
        'Blisk Rough',
        'Blisk Hub Finish',
        'Blisk Blade Finish',
        'Blisk Blend Finish',
        'Blisk Nr Rough',
        'Blisk Nr Hub Finish',
        'Blisk Nr Blade Finish',
        'Blisk Nr Blend Finish',
        'Mill Control',
        'Documentation',
    ),
    'generic_motion': (
        'Generic Motion',
        'Generic Feature Operation',
        'Generic Motion Device',
        'Mill User',
    ),
    'turning': (
        'Face Turn',
        'Rough Turn',
        'Rough Turn Smooth',
        'Rough Back Turn',
        'Finish Turn',
        'Groove',
        'Groove Face',
        'Thread Turn',
        'Rough Turn Prime',
        'Finish Turn Prime',
        'Teach Mode',
        'Part Off',
        'Lathe Control',
        'Documentation',
        'Lathe User',
    ),
    'centerline': (
        'Centerline Spotdrill',
        'Centerline Drilling',
        'Centerline Peckdrill',
        'Centerline Breakchip',
        'Centerline Boring Reaming',
        'Centerline Tapping',
        'Turning Control',
        'Documentation',
    ),
    'multi_axis_deposition': (
        'Planar Additive Profile Zigzag Infill',
        'Planar Additive Smooth Follow Part',
        'Planar Additive Spiral',
        'Planar Additive Thinwall',
        'Rotary Additive Spiral',
        'Rotary Additive Thinwall Helical',
        'Rotary Additive Buildup Around Part',
        'Freeform Additive Coating',
        'Freeform Additive Buildup',
        'Freeform Additive Buildup Gradient',
        'Freeform Additive Track Buildup',
        'Freeform Additive Thinwall',
        'Freeform Additive Thinwall Offset',
        'Conical Additive Buildup',
        'Tube Additive Thinwall',
        'Tube Additive',
        'Curve Additive Buildup',
        'Point Welding',
    ),
    'fixed_axis_deposition': (
        'Planar Additive Fixed Axis Profile Zigzag Infill',
        'Planar Additive Fixed Axis Smooth Follow Part',
        'Planar Additive Fixed Axis Spiral',
        'Planar Additive Fixed Axis Thinwall',
        'Freeform Additive Fixed Axis Coating',
        'Freeform Additive Fixed Axis Buildup',
        'Freeform Additive Fixed Axis Track Buildup',
        'Freeform Additive Fixed Axis Thinwall',
        'Freeform Additive Fixed Axis Thinwall Offset',
    ),
    'probing': (
        'On Machine Probing',
        'Mill Part Probing',
        'Turn Part Probing',
        'Mill Tool Probing',
        'Turn Tool Probing',
        'Documentation',
    ),
    'inspection': (
        'Insp Misc',
        'Insp Sensor',
        'Insp Align',
        'Insp Feat Plane',
        'Insp Feat Curve',
        'Insp Feat Point',
        'Insp Feat Edge Point',
        'Insp Feat Surface',
        'Insp Feat Pattern',
        'Insp Feat Cone',
        'Insp Feat Sphere',
        'Insp Feat Arc',
        'Insp Feat Cylinder',
        'Insp Feat Circle',
        'Insp Feat Torus',
        'Insp Feat Cparln',
        'Insp Feat Parpln',
        'Insp Feat Line',
        'Insp Path',
        'Insp Const',
        'Insp Tol',
        'Insp Output',
    ),
    'robot': (
        'Robot Generic Motion',
    ),
    'cam_test_new': (
        'Floor Finish-Barrel Swarf',
        'Planar Additive Fixed Axis Sparse',
        'Planar Additive Fixed Axis Shells',
    ),
    'cam_legacy': (
        'Thread Vtl Legacy',
        'Thread Legacy',
        'Legacy Flowcut Ref Tool',
        'Legacy Chamfering Modeled',
        'Legacy Facing',
        'Legacy Facing Vtl',
        'Legacy Adaptive Milling',
    ),
}
#: System Name written when a subtype is selected, per Type (same order).
CREATE_OPERATION_SUBTYPE_IDS = {
    'mill_planar': (
        'FACE_MILL_MIDPASS_1',
        'FACE_MILL_SPIRAL',
        'FACE_MILL_ZIGZAG',
        '2D_WALL_MILL',
        'FLOOR_WALL',
        'POCKETING',
        'WALL_PROFILING',
        'WALL_FLOOR_PROFILING',
        'PLANAR_PROFILING',
        'PLANAR_MILL',
        'GROOVE_MILLING',
        'PLANAR_DEBURRING',
        'FLOOR_FACING',
        'FACE_MILLING_MANUAL',
        'PLANAR_TEXT',
        'MILL_CONTROL',
        'DOCUMENTATION',
    ),
    'hole_making': (
        'SPOT_DRILLING',
        'DRILLING',
        'DEEP_HOLE_DRILLING',
        'SEQUENTIAL_DRILLING',
        'SPOT_FACING',
        'HOLE_MILLING',
        'BOSS_MILLING',
        'COUNTERSINKING',
        'COUNTERBORING',
        'BACK_COUNTER_SINKING',
        'HOLE_CHAMFER_MILLING',
        'RADIAL_GROOVE_MILLING',
        'BORING_REAMING',
        'TAPPING',
        'THREAD_MILLING',
        'BOSS_THREAD_MILLING',
        'MILL_CONTROL',
        'DOCUMENTATION',
    ),
    'mill_contour': (
        'CAVITY_MILL',
        '3D_ADAPTIVE_ROUGHING',
        'PLUNGE_MILLING',
        'QUICK_ROUGHING',
        'REST_MILLING',
        'ZLEVEL_PROFILE_STEEP',
        'ZLEVEL_UNDERCUT',
        'FIXED_AXIS_GUIDING_CURVES',
        'AREA_MILL',
        'FLOW_MILL_SINGLE',
        'FLOW_MILL_MULTIPLE',
        'FLOW_MILL_REF_TOOL',
        'CURVE_DRIVE',
        'SOLID_PROFILE_3D',
        'PROFILE_3D',
        'CONTOUR_TEXT',
        'STREAMLINE',
        'CONTOUR_SURFACE_AREA',
        '3_AXIS_DEBURRING',
        'MILL_CONTROL',
        'DOCUMENTATION',
    ),
    'mill_rotary': (
        'TURN_MILLING',
        'ROTARY_ROUGHING',
        'ROTARY_FLOOR',
        'ROTARY_DEBURRING',
        'MILL_CONTROL',
        'DOCUMENTATION',
    ),
    'mill_multi-axis': (
        'MULTI_AXIS_ROUGHING',
        'VARIABLE_AXIS_GUIDING_CURVES',
        'CONTOUR_PROFILE',
        'VARIABLE_STREAMLINE',
        'VARIABLE_CONTOUR',
        'WALL_FINISH-BARREL_SWARF',
        'ZLEVEL_5AXIS',
        'SEQUENTIAL_MILL',
        'TUBE_ROUGH',
        'TUBE_FINISH',
        'MULTI_AXIS_DEBURRING',
        'MILL_CONTROL',
        'DOCUMENTATION',
    ),
    'mill_multi_blade': (
        'IMPELLER_ROUGH',
        'IMPELLER_HUB_FINISH',
        'IMPELLER_BLADE_FINISH',
        'IMPELLER_BLEND_FINISH',
        'IMPELLER_BLADE_SWARF',
        'BLISK_ROUGH',
        'BLISK_HUB_FINISH',
        'BLISK_BLADE_FINISH',
        'BLISK_BLEND_FINISH',
        'BLISK_NR_ROUGH',
        'BLISK_NR_HUB_FINISH',
        'BLISK_NR_BLADE_FINISH',
        'BLISK_NR_BLEND_FINISH',
        'MILL_CONTROL',
        'DOCUMENTATION',
    ),
    'generic_motion': (
        'GENERIC_MOTION',
        'GENERIC_FEATURE_OPERATION',
        'GENERIC_MOTION_DEVICE',
        'MILL_USER',
    ),
    'turning': (
        'FACE_TURN',
        'ROUGH_TURN',
        'ROUGH_TURN_SMOOTH',
        'ROUGH_BACK_TURN',
        'FINISH_TURN',
        'GROOVE',
        'GROOVE_FACE',
        'THREAD_TURN',
        'ROUGH_TURN_PRIME',
        'FINISH_TURN_PRIME',
        'TEACH_MODE',
        'PART_OFF',
        'LATHE_CONTROL',
        'DOCUMENTATION',
        'LATHE_USER',
    ),
    'centerline': (
        'CENTERLINE_SPOTDRILL',
        'CENTERLINE_DRILLING',
        'CENTERLINE_PECKDRILL',
        'CENTERLINE_BREAKCHIP',
        'CENTERLINE_BORING_REAMING',
        'CENTERLINE_TAPPING',
        'TURNING_CONTROL',
        'DOCUMENTATION',
    ),
    'multi_axis_deposition': (
        'PLANAR_ADDITIVE_PROFILE_ZIGZAG_INFILL',
        'PLANAR_ADDITIVE_SMOOTH_FOLLOW_PART',
        'PLANAR_ADDITIVE_SPIRAL',
        'PLANAR_ADDITIVE_THINWALL',
        'ROTARY_ADDITIVE_SPIRAL',
        'ROTARY_ADDITIVE_THINWALL_HELICAL',
        'ROTARY_ADDITIVE_BUILDUP_AROUND_PART',
        'FREEFORM_ADDITIVE_COATING',
        'FREEFORM_ADDITIVE_BUILDUP',
        'FREEFORM_ADDITIVE_BUILDUP_GRADIENT',
        'FREEFORM_ADDITIVE_TRACK_BUILDUP',
        'FREEFORM_ADDITIVE_THINWALL',
        'FREEFORM_ADDITIVE_THINWALL_OFFSET',
        'CONICAL_ADDITIVE_BUILDUP',
        'TUBE_ADDITIVE_THINWALL',
        'TUBE_ADDITIVE_BUILDUP',
        'CURVE_ADDITIVE_BUILDUP',
        'POINT_WELDING',
    ),
    'fixed_axis_deposition': (
        'PLANAR_ADDITIVE_FIXED_AXIS_PROFILE_ZIGZAG_INFILL',
        'PLANAR_ADDITIVE_FIXED_AXIS_SMOOTH_FOLLOW_PART',
        'PLANAR_ADDITIVE_FIXED_AXIS_SPIRAL',
        'PLANAR_ADDITIVE_FIXED_AXIS_THINWALL',
        'FREEFORM_ADDITIVE_FIXED_AXIS_COATING',
        'FREEFORM_ADDITIVE_FIXED_AXIS_BUILDUP',
        'FREEFORM_ADDITIVE_FIXED_AXIS_TRACK_BUILDUP',
        'FREEFORM_ADDITIVE_FIXED_AXIS_THINWALL',
        'FREEFORM_ADDITIVE_FIXED_AXIS_THINWALL_OFFSET',
    ),
    'probing': (
        'ON_MACHINE_PROBING',
        'MILL_PART_PROBING',
        'TURN_PART_PROBING',
        'MILL_TOOL_PROBING',
        'TURN_TOOL_PROBING',
        'DOCUMENTATION',
    ),
    'inspection': (
        'INSP_MISC',
        'INSP_SENSOR',
        'INSP_ALIGN',
        'INSP_FEAT_PLANE',
        'INSP_FEAT_CURVE',
        'INSP_FEAT_POINT',
        'INSP_FEAT_EDGE_POINT',
        'INSP_FEAT_SURFACE',
        'INSP_FEAT_PATTERN',
        'INSP_FEAT_CONE',
        'INSP_FEAT_SPHERE',
        'INSP_FEAT_ARC',
        'INSP_FEAT_CYLINDER',
        'INSP_FEAT_CIRCLE',
        'INSP_FEAT_TORUS',
        'INSP_FEAT_CPARLN',
        'INSP_FEAT_PARPLN',
        'INSP_FEAT_LINE',
        'INSP_PATH',
        'INSP_CONST',
        'INSP_TOL',
        'INSP_OUTPUT',
    ),
    'robot': (
        'ROBOT_GENERIC_MOTION',
    ),
    'cam_test_new': (
        'FLOOR_FINISH-BARREL_SWARF',
        'PLANAR_ADDITIVE_FIXED_AXIS_SPARSE',
        'PLANAR_ADDITIVE_FIXED_AXIS_SHELLS',
    ),
    'cam_legacy': (
        'THREAD_VTL_LEGACY',
        'THREAD_LEGACY',
        'LEGACY_FLOWCUT_REF_TOOL',
        'LEGACY_CHAMFERING_MODELED',
        'LEGACY_FACING',
        'LEGACY_FACING_VTL',
        'LEGACY_ADAPTIVE_MILLING',
    ),
}
#: (unused first field, column offset) for type rows shorter than 6 icons.
CREATE_OPERATION_TYPE_LAYOUT = {
    "generic_motion": (0, 0),
    "robot": (0, 2),
    "cam_test_new": (0, 1),
}
CREATE_OPERATION_BROWSE = "Browse ..."
CREATE_OPERATION_TOOL_BROWSE = "Browse..."
TEMPLATE_PART_TITLE = "Template part"
TOOL_SELECTION_TITLE = "Tool Selection"
#: Dropdown row centres (screen y) for the fixed 16-type + Browse... list.
_TYPE_ROW_Y = (95, 113, 132, 151, 170, 189, 208, 227, 246, 265, 284, 303, 323, 341, 361, 380, 398)


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9+%]+", "", (text or "").lower())


class _Part:
    def __init__(self, dialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    @property
    def window(self) -> Window:
        return self.dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()


class CreateOperationType(_Part):
    """The ``Type`` combo of the Create Operation dialog."""

    def _combo_line(self) -> "OcrLine | None":
        rect = self.window.rect
        cand = [line for line in self.lines()
                if rect.x + 10 <= line.x < rect.x + 170
                and rect.y + 45 <= line.y < rect.y + 90]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def value(self) -> str:
        line = self._combo_line()
        if line is None:
            raise LookupError("Create Operation Type combo not found")
        return line.text.strip()

    def _open(self) -> "OcrLine":
        line = self._combo_line()
        if line is None:
            raise LookupError("Create Operation Type combo not found")
        self.op.click(int(self.window.rect.x + 290), int(line.center[1]))
        self.op.wait(0.9)
        return line

    @staticmethod
    def _match(text: str) -> str | None:
        k = _key(text)
        if k.startswith("browse"):
            return CREATE_OPERATION_BROWSE
        for name in CREATE_OPERATION_TYPES:
            if _key(name) == k:
                return name
        # NX OCR renders the underscore of cam_test_new oddly.
        if k in ("camtsetnew", "camtestnew"):
            return "cam_test_new"
        return None

    def options(self) -> list[str]:
        """The fixed list of 16 Types plus the ``Browse ...`` row."""
        return list(CREATE_OPERATION_TYPES) + [CREATE_OPERATION_BROWSE]

    def select(self, name: str, *, settle: float = 2.5) -> None:
        """Pick a Type; waits for the *Work in Progress* box and resizes."""
        if name not in CREATE_OPERATION_TYPES:
            raise ValueError("unknown Create Operation type: %r" % name)
        line = self._open()
        rect = self.window.rect
        hits = []
        for row in self.op.ocr(full_screen=True):
            if not (rect.x + 5 <= row.x < rect.x + 240):
                continue
            if not (line.y + 4 < row.y < line.y + 430):
                continue
            if self._match(row.text) == name:
                hits.append(row)
        if hits:
            hit = sorted(hits, key=lambda item: item.y)[0]
            self.op.move(*hit.center)
            self.op.wait(0.25)
            self.op.click(*hit.center)
        else:
            # OCR may miss cam_test_new; fall back to its fixed row position.
            index = CREATE_OPERATION_TYPES.index(name)
            self.op.click(int(rect.x + 90), int(rect.y + _TYPE_ROW_Y[index]))
        self.op.wait(1.0)
        deadline = time.time() + max(20.0, settle + 18.0)
        while time.time() < deadline:
            lines = self.op.ocr(full_screen=True)
            if any(("Work in Progress" in item.text) or ("Loading" in item.text)
                   for item in lines):
                self.op.wait(0.5)
                continue
            self.dialog.refresh_window()
            try:
                if _key(self.value()) == _key(name):
                    break
            except Exception:  # pragma: no cover - transient OCR / resize
                pass
            self.op.wait(0.5)
        self.op.wait(settle)

    def browse(self, *, settle: float = 4.0):
        """Click ``Browse ...`` (opens the *Template part* file picker).

        The Create Operation dialog closes and the picker appears after a
        *Building File Selection Dialog* delay.  Returns the picker window when
        it is already visible, otherwise None.
        """
        line = self._open()
        rect = self.window.rect
        rows = [row for row in self.op.ocr(full_screen=True)
                if rect.x + 5 <= row.x < rect.x + 220
                and row.y > line.y + 4 and row.y < line.y + 440
                and _key(row.text).startswith("browse")]
        if not rows:
            self.op.click(*line.center)
            self.op.wait(0.4)
            raise LookupError("Create Operation Browse ... row not found")
        self.op.move(*rows[0].center)
        self.op.wait(0.25)
        self.op.click(*rows[0].center)
        deadline = time.time() + max(6.0, settle + 10.0)
        while time.time() < deadline:
            self.op.wait(0.6)
            picker = next((w for w in windows() if w.title.strip() == TEMPLATE_PART_TITLE), None)
            if picker is not None:
                return picker
        return None


class CreateOperationChoice(_Part):
    """One dropdown in the Location group (Program / Tool / Geometry / Method)."""

    def __init__(self, dialog: "CreateOperationDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def _lab(self) -> "OcrLine | None":
        wanted = _key(self.label)
        rect = self.window.rect
        return next((line for line in self.lines()
                     if _key(line.text) == wanted
                     and line.x < rect.x + 160
                     and line.y > rect.y + 300), None)

    def _value_line(self) -> "OcrLine | None":
        lab = self._lab()
        if lab is None:
            return None
        rect = self.window.rect
        cand = [line for line in self.lines()
                if rect.x + 110 <= line.x < rect.x + 340
                and lab.y - 16 <= line.y <= lab.y + 23]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def value(self) -> str:
        line = self._value_line()
        if line is None:
            raise LookupError("Create Operation choice not found: %r" % self.label)
        return line.text.strip()

    def _open(self) -> "OcrLine":
        line = self._value_line()
        if line is None:
            raise LookupError("Create Operation choice not found: %r" % self.label)
        self.op.click(int(self.window.rect.x + 290), int(line.center[1]))
        self.op.wait(0.9)
        return line

    @staticmethod
    def _is_button(text: str) -> bool:
        return _key(text) in ("ok", "apply", "cancel", "browse")

    def _items(self, *, below: int) -> list["OcrLine"]:
        rect = self.window.rect
        rows = [line for line in self.op.ocr(full_screen=True)
                if rect.x + 105 < line.x < rect.x + 360
                and below + 4 < line.y < below + 300
                and line.text.strip() and not self._is_button(line.text)]
        return sorted(rows, key=lambda item: item.y)

    def options_(self) -> list[str]:
        """Open the dropdown, read its items and close it again."""
        line = self._open()
        try:
            return [item.text.strip() for item in self._items(below=line.y)]
        finally:
            self.op.click(*line.center)
            self.op.wait(0.6)

    available = options_

    def select(self, name: str, *, settle: float = 1.0) -> None:
        wanted = _key(name)
        line = self._open()
        hit = [item for item in self._items(below=line.y)
               if _key(item.text) == wanted]
        if not hit:
            self.op.click(*line.center)
            self.op.wait(0.4)
            raise LookupError("option %r not found in %s dropdown" % (name, self.label))
        self.op.click(*hit[0].center)
        self.op.wait(settle)

    def browse(self, *, settle: float = 8.0):
        """For the Tool dropdown: choose ``Browse...`` -> *Tool Selection* dialog."""
        line = self._open()
        rows = [row for row in self.op.ocr(full_screen=True)
                if row.x > self.window.rect.x + 100
                and line.y + 4 < row.y < line.y + 300
                and _key(row.text) == "browse"]
        if not rows:
            self.op.click(*line.center)
            self.op.wait(0.4)
            raise LookupError("%s dropdown has no Browse... row" % self.label)
        self.op.click(*rows[0].center)
        deadline = time.time() + settle
        while time.time() < deadline:
            self.op.wait(0.6)
            picker = next((w for w in windows() if w.title.strip() == TOOL_SELECTION_TITLE), None)
            if picker is not None:
                return picker
        return None


class CreateOperationSubtype(_Part):
    """The *Operation Subtype* icon grid (3-4 rows x 6 columns)."""

    def available(self) -> list[str]:
        return list(CREATE_OPERATION_SUBTYPES.get(self.dialog.type.value(), ()))

    icon_names = available

    def _point(self, type_name: str, index: int) -> tuple[int, int]:
        names = CREATE_OPERATION_SUBTYPES.get(type_name, ())
        if not 0 <= index < len(names):
            raise ValueError("subtype index out of range for %r: %r" % (type_name, index))
        offset = CREATE_OPERATION_TYPE_LAYOUT.get(type_name, (0, 0))[1]
        row, col = divmod(index, 6)
        if row == 0:
            col += offset
        rect = self.window.rect
        return int(rect.x + 56 + 55 * col), int(rect.y + 154 + 56 * row)

    def select(self, name: str, *, type_name: str | None = None,
               settle: float = 1.1) -> None:
        """Select a subtype by tooltip display name (or by System Name)."""
        t = type_name or self.dialog.type.value()
        names = CREATE_OPERATION_SUBTYPES.get(t)
        if names is None:
            raise ValueError("unknown Create Operation type: %r" % t)
        ids = CREATE_OPERATION_SUBTYPE_IDS.get(t, ())
        if name not in names:
            if name in ids:
                name = names[ids.index(name)]
            else:
                raise ValueError("subtype %r is not available for %r (choices: %r)"
                                 % (name, t, list(names)))
        index = names.index(name)
        x, y = self._point(t, index)
        self.op.move(x, y)
        self.op.wait(0.25)
        self.op.click(x, y)
        self.op.wait(settle)
        # Leave the icon and click a neutral canvas point: NX keeps the large
        # hover tooltip open for several seconds otherwise, and it covers the
        # Location / Name controls so full-screen OCR cannot see them.
        self.op.move(900, 500)
        self.op.wait(0.25)
        self.op.click(900, 500)
        self.op.wait(0.45)

    def select_index(self, index: int, *, type_name: str | None = None,
                     settle: float = 1.1) -> None:
        t = type_name or self.dialog.type.value()
        x, y = self._point(t, index)
        self.op.move(x, y)
        self.op.wait(0.25)
        self.op.click(x, y)
        self.op.wait(settle)
        self.op.move(900, 500)
        self.op.wait(0.25)
        self.op.click(900, 500)
        self.op.wait(0.45)


class CreateOperationName(_Part):
    """System Name and User-defined Name fields."""

    def __init__(self, dialog: "CreateOperationDialog") -> None:
        super().__init__(dialog)
        self.system = _CreateOperationField(dialog, "System Name")
        self.user_defined = _CreateOperationField(dialog, "User-defined Name")
        self.system_name = self.system
        self.user_defined_name = self.user_defined

    def values(self) -> dict[str, str]:
        return {"system_name": self.system.value(),
                "user_defined_name": self.user_defined.value()}


class _CreateOperationField(_Part):
    def __init__(self, dialog: "CreateOperationDialog", label: str, *,
                 x_offset: int = 150) -> None:
        super().__init__(dialog)
        self.label = label
        self.x_offset = x_offset

    def _lab(self) -> "OcrLine | None":
        wanted = _key(self.label)
        return next((line for line in self.lines()
                     if _key(line.text) == wanted
                     and line.x < self.window.rect.x + 160), None)

    def _value_line(self) -> "OcrLine | None":
        lab = self._lab()
        if lab is None:
            return None
        rect = self.window.rect
        cand = [line for line in self.lines()
                if rect.x + 5 <= line.x < rect.x + 200
                and lab.y + 8 <= line.y <= lab.y + 48]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def value(self) -> str:
        line = self._value_line()
        if line is None:
            raise LookupError("Create Operation field not found: %r" % self.label)
        return line.text.strip()

    def click(self, *, settle: float = 0.4) -> None:
        line = self._value_line()
        if line is None:
            raise LookupError("Create Operation field not found: %r" % self.label)
        self.op.click(int(self.window.rect.x + self.x_offset), int(line.center[1]))
        self.op.wait(settle)

    def set(self, text: str, *, settle: float = 0.8) -> None:
        self.click(settle=0.4)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.08)
        self.op.type_text(str(text))
        self.op.wait(0.25)
        self.op.chord("tab")
        self.op.wait(settle)


class CreateOperationFooter(_Part):
    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        rect = self.window.rect
        hits = [line for line in self.lines() if _key(line.text) == wanted
                and line.y > rect.y + rect.height - 140]
        if not hits:
            raise LookupError("Create Operation %s button not found" % label)
        return max(hits, key=lambda item: item.y)

    def ok(self, *, settle: float = 1.0) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def apply(self, *, settle: float = 1.0) -> None:
        self.op.click(*self._button("Apply").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 2.0) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel


class CreateOperationLocation:
    """Namespace for the four Location dropdowns."""

    def __init__(self, dialog: "CreateOperationDialog") -> None:
        self.program = CreateOperationChoice(dialog, "Program")
        self.tool = CreateOperationChoice(dialog, "Tool")
        self.geometry = CreateOperationChoice(dialog, "Geometry")
        self.method = CreateOperationChoice(dialog, "Method")


class CreateOperationFollowUp:
    """The operation dialog that OK/Apply opens after creating the operation."""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    @property
    def title(self) -> str:
        return self.window.title

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def button(self, label: str) -> None:
        wanted = _key(label)
        hits = [line for line in self.lines() if _key(line.text) == wanted]
        if not hits:
            raise LookupError("follow-up %s button not found" % label)
        hit = max(hits, key=lambda item: item.y)
        self.op.click(*hit.center)

    def ok(self, *, settle: float = 3.0) -> None:
        self.button("OK")
        self.op.wait(settle)

    def cancel(self, *, settle: float = 2.0) -> None:
        self.button("Cancel")
        self.op.wait(settle)

    close = cancel


class CreateOperationDialog:
    """The NX 2606 CAM ``Create Operation`` docked window."""

    TITLE = CREATE_OPERATION_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.type = CreateOperationType(self)
        self.subtype = CreateOperationSubtype(self)
        self.location = CreateOperationLocation(self)
        self.program = self.location.program
        self.tool = self.location.tool
        self.geometry = self.location.geometry
        self.method = self.location.method
        self.name = CreateOperationName(self)
        self.footer = CreateOperationFooter(self)
        self._lines_cache = None
        self._lines_time = 0.0

    def lines(self) -> list["OcrLine"]:
        # RapidOCR costs seconds per full-screen pass; values() and every
        # part ask for lines several times in a row.  Reuse one pass for a
        # very short window (all interactions wait longer than this).
        now = time.time()
        if self._lines_cache is not None and now - self._lines_time < 0.25:
            return self._lines_cache
        rect = self.window.rect
        result = [line for line in self.op.ocr(full_screen=True)
                  if rect.x - 4 <= line.x <= rect.x + rect.width + 4
                  and rect.y - 4 <= line.y <= rect.y + rect.height + 4]
        self._lines_cache = result
        self._lines_time = time.time()
        return result

    def text(self) -> str:
        return "\n".join(line.text for line in self.lines())

    def values(self) -> dict[str, str]:
        result = {
            "type": self.type.value(),
            "program": self.program.value(),
            "tool": self.tool.value(),
            "geometry": self.geometry.value(),
            "method": self.method.value(),
        }
        result.update(self.name.values())
        return result

    def refresh_window(self) -> None:
        found = self.find(self.op)
        if found is not None:
            self.window = found

    def follow_up(self) -> "CreateOperationFollowUp | None":
        window = next((w for w in windows()
                       if w.process == "ugraf.exe"
                       and " - [" in w.title
                       and "Designcenter" not in w.title
                       and w.title.strip() != self.TITLE), None)
        return None if window is None else CreateOperationFollowUp(self.op, window)

    def wait_follow_up(self, *, timeout: float = 60.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            follow = self.follow_up()
            if follow is not None:
                return follow
            self.op.wait(0.6)
        return None

    def ok(self, *, timeout: float = 60.0):
        """Press OK; returns the operation dialog wrapper or None."""
        self.footer.ok()
        return self.wait_follow_up(timeout=timeout)

    def apply(self, *, timeout: float = 60.0):
        """Press Apply; observed to behave like OK (creates and opens the op)."""
        self.footer.apply()
        return self.wait_follow_up(timeout=timeout)

    def cancel(self, *, settle: float = 2.0) -> None:
        self.footer.cancel(settle=settle)

    close = cancel

    @classmethod
    def find(cls, op: "NXOperator") -> Window | None:
        return next((window for window in windows()
                     if window.title.strip() == cls.TITLE), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 45.0) -> "CreateOperationDialog":
        window = cls.find(op)
        if window is None:
            op.focus()
            op.wait(0.4)
            # Manufacturing Home > Insert > Create Operation (second button)
            op.click(125, 112)
            deadline = time.time() + timeout
            while time.time() < deadline:
                op.wait(0.7)
                window = cls.find(op)
                if window is not None:
                    break
            if window is None and hasattr(op, "invoke_search_command"):
                try:
                    op.invoke_search_command("Create Operation")
                except Exception:  # pragma: no cover - best effort
                    pass
                deadline = time.time() + min(15.0, timeout)
                while time.time() < deadline:
                    op.wait(0.6)
                    window = cls.find(op)
                    if window is not None:
                        break
        if window is None:
            raise LookupError(
                "Create Operation dialog did not open; activate the Manufacturing "
                "application on a CAM part and use Home > Insert > Create Operation")
        dialog = cls(op, window)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if dialog.type._combo_line() is not None:
                    break
            except Exception:  # pragma: no cover
                pass
            op.wait(0.5)
        return dialog


def open_create_operation(op: "NXOperator", *, timeout: float = 45.0) -> CreateOperationDialog:
    return CreateOperationDialog.open(op, timeout=timeout)
