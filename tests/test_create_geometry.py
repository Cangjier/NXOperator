from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 20
    height: int = 16

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Rect:
    def __init__(self, x=1230, y=0, width=322, height=505):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Create Geometry", rect=None):
        self.title = title
        self.rect = rect or Rect()
        self.process = "ugraf.exe"


class FakeOp:
    def __init__(self, lines):
        self._lines = list(lines)
        self.actions = []

    def ocr(self, **kwargs):
        return list(self._lines)

    def click(self, x, y, **kwargs):
        self.actions.append(("click", int(x), int(y)))

    def wait(self, seconds=0):
        self.actions.append(("wait", seconds))

    def chord(self, key, **kwargs):
        self.actions.append(("key", key))

    def type_text(self, text, **kwargs):
        self.actions.append(("type", text))

    def scroll(self, notches, **kwargs):
        self.actions.append(("scroll", notches))

    def focus(self):
        self.actions.append(("focus",))

    def move(self, x, y):
        self.actions.append(("move", int(x), int(y)))


# Default Create Geometry state observed on the fixture part.
CG_LINES = [
    Line("Create Geometry", 1252, 1, 141, 20),
    Line("Type", 1255, 31, 34, 20),
    Line("mill_planar", 1245, 61, 71, 21),
    Line("Geometry Subtype", 1252, 96, 132, 20),
    Line("MCS", 1286, 126, 36, 19),
    Line("Location", 1250, 254, 71, 21),
    Line("Geometry", 1240, 284, 66, 24),
    Line("GEOMETRY", 1400, 286, 72, 17),
    Line("Name", 1240, 322, 63, 20),
    Line("System Name", 1241, 351, 88, 20),
    Line("MCS", 1245, 375, 37, 24),
    Line("User-defined Name", 1241, 402, 123, 20),
    Line("MCS", 1243, 427, 40, 22),
    Line("OK", 1343, 471, 27, 20),
    Line("Apply", 1408, 471, 42, 23),
    Line("Cancel", 1479, 471, 45, 21),
]

# The same dialog with the Type dropdown open (hole_making hovered).
CG_DROPDOWN_LINES = CG_LINES[:2] + [
    Line("mill_planar", 1243, 84, 72, 21),
    Line("hole_making", 1243, 103, 81, 21),
    Line("mill_contour", 1243, 122, 80, 21),
    Line("turning", 1243, 217, 51, 22),
    Line("cam_legacy", 1243, 371, 75, 21),
    Line("Browse ...", 1242, 387, 66, 23),
] + CG_LINES[3:]

# Location dropdown opened for the MCS subtype (options from the probe).
CG_LOCATION_LINES = CG_LINES[:8] + [
    Line("MCS_LOCAL", 1398, 328, 77, 18),
    Line("GEOMETRY", 1399, 309, 77, 18),
    Line("MCS_MAIN", 1398, 347, 70, 18),
    Line("NONE", 1397, 365, 40, 18),
    Line("WORKPIECE", 1398, 386, 78, 18),
] + CG_LINES[8:]

# MCS dialog Main page (window x=1230, 587x573).
MCS_MAIN_LINES = [
    Line("MCS", 1231, 0, 64, 24),
    Line("Main", 1258, 61, 41, 22),
    Line("Settings", 1258, 81, 56, 21),
    Line("Description", 1257, 99, 79, 26),
    Line("Options", 1258, 121, 56, 22),
    Line("Machine Coordinate System", 1422, 63, 209, 22),
    Line("Details", 1431, 130, 52, 22),
    Line("Specify MCS", 1436, 98, 85, 22),
    Line("Purpose", 1431, 161, 57, 21),
    Line("Local", 1648, 160, 39, 21),
    Line("Special Output", 1432, 189, 96, 21),
    Line("CSYS Rotation", 1649, 189, 89, 21),
    Line("Fixture Offset", 1432, 214, 86, 22),
    Line("1", 1735, 214, 13, 22),
    Line("Save MCS", 1432, 245, 67, 22),
    Line("Clearance Plane", 1422, 294, 104, 20),
    Line("Clearance", 1431, 325, 67, 20),
    Line("Clearance Option", 1432, 359, 103, 20),
    Line("Automatic Plane", 1649, 359, 112, 20),
    Line("Safe Clearance Distance", 1431, 384, 146, 20),
    Line("10.0000", 1711, 383, 68, 22),
    Line("Tool Axis", 1422, 428, 56, 21),
    Line("Tool Axis", 1422, 459, 56, 20),
    Line("All Axes", 1657, 459, 63, 21),
    Line("OK", 1680, 539, 27, 20),
    Line("Cancel", 1744, 539, 46, 21),
]

MCS_PURPOSE_LINES = MCS_MAIN_LINES + [
    Line("Local", 1645, 184, 41, 22),
    Line("Main", 1645, 203, 39, 22),
]

# MCS Settings page (top).
MCS_SETTINGS_LINES = [
    Line("MCS", 1231, 0, 64, 24),
    Line("Main", 1258, 61, 41, 22),
    Line("Settings", 1258, 81, 56, 21),
    Line("Description", 1257, 99, 79, 26),
    Line("Options", 1258, 121, 56, 22),
    Line("Lower Limit Plane", 1423, 64, 131, 21),
    Line("Lower Limit Option", 1423, 95, 136, 21),
    Line("None", 1640, 95, 41, 21),
    Line("Avoidance", 1423, 131, 85, 21),
    Line("From Point", 1431, 164, 83, 21),
    Line("Point Option", 1432, 195, 93, 21),
    Line("None", 1630, 194, 41, 21),
    Line("Tool Axis", 1431, 221, 56, 21),
    Line("None", 1630, 220, 41, 21),
    Line("Start Point", 1431, 261, 79, 21),
    Line("Point Option", 1431, 292, 93, 21),
    Line("None", 1630, 291, 41, 21),
    Line("Return Point", 1432, 331, 87, 21),
    Line("Point Option", 1430, 360, 93, 21),
    Line("None", 1630, 360, 41, 21),
    Line("Go Home Point", 1432, 400, 100, 21),
    Line("Point Option", 1431, 430, 93, 21),
    Line("None", 1630, 429, 41, 21),
    Line("Tool Axis", 1431, 456, 56, 21),
    Line("None", 1629, 454, 41, 21),
    Line("OK", 1680, 539, 27, 20),
    Line("Cancel", 1744, 539, 46, 21),
]

MCS_DESCRIPTION_LINES = [
    Line("MCS", 1231, 0, 64, 24),
    Line("Main", 1258, 61, 41, 22),
    Line("Settings", 1260, 82, 56, 21),
    Line("Description", 1258, 102, 79, 22),
    Line("Options", 1260, 122, 56, 22),
    Line("Description", 1423, 64, 79, 21),
    Line("MCS", 1426, 93, 37, 22),
    Line("OK", 1680, 539, 27, 20),
    Line("Cancel", 1745, 540, 46, 21),
]

MCS_OPTIONS_LINES = [
    Line("MCS", 1231, 0, 64, 24),
    Line("Main", 1258, 61, 41, 22),
    Line("Settings", 1260, 82, 56, 21),
    Line("Description", 1257, 99, 79, 26),
    Line("Options", 1260, 122, 56, 22),
    Line("Save", 1435, 66, 42, 21),
    Line("Save Layer Settings", 1424, 92, 139, 21),
    Line("Layout Name", 1423, 117, 87, 20),
    Line("SYSNAME_LAY1", 1427, 140, 121, 21),
    Line("Save Layout/Layer", 1423, 170, 121, 21),
    Line("OK", 1680, 539, 27, 20),
    Line("Cancel", 1744, 539, 46, 21),
]

WORKPIECE_LINES = [
    Line("Workpiece", 1232, 0, 85, 21),
    Line("Workpiece Geometry", 1239, 28, 150, 20),
    Line("Specify Part", 1241, 68, 76, 21),
    Line("Specify Blank", 1241, 101, 84, 21),
    Line("Check Geometry", 1239, 137, 111, 21),
    Line("Specify Check", 1241, 175, 89, 21),
    Line("Offsets", 1238, 209, 54, 21),
    Line("Part Offset", 1240, 242, 78, 21),
    Line("0.0000", 1445, 242, 68, 21),
    Line("Description", 1240, 279, 87, 21),
    Line("WORKPIECE", 1244, 309, 88, 21),
    Line("Material: CARBON STEEL", 1242, 339, 171, 21),
    Line("Layout and Layer", 1240, 377, 115, 21),
    Line("OK", 1417, 426, 25, 20),
    Line("Cancel", 1479, 427, 45, 21),
]


class CreateGeometryObjectTests(unittest.TestCase):
    def test_exports_and_operator_methods(self):
        from nxoperator import (  # noqa: F401
            CREATE_GEOMETRY_TITLE,
            CREATE_GEOMETRY_TYPES,
            CREATE_GEOMETRY_SUBTYPES,
            CreateGeometryDialog,
            McsDialog,
            WorkpieceDialog,
            open_create_geometry,
            open_mcs,
            open_workpiece,
        )
        from nxoperator import NXOperator

        self.assertEqual(CREATE_GEOMETRY_TITLE, "Create Geometry")
        self.assertEqual(len(CREATE_GEOMETRY_TYPES), 16)
        self.assertIn("mill_planar", CREATE_GEOMETRY_TYPES)
        self.assertEqual(CREATE_GEOMETRY_SUBTYPES[0], "MCS")
        for name in ("open_create_geometry", "open_mcs", "open_workpiece"):
            self.assertTrue(callable(getattr(NXOperator, name, None)))
        self.assertTrue(callable(open_create_geometry))
        self.assertTrue(callable(open_mcs))
        self.assertTrue(callable(open_workpiece))

    def test_create_geometry_values(self):
        from nxoperator.create_geometry import CreateGeometryDialog

        dlg = CreateGeometryDialog(FakeOp(CG_LINES), Win())
        values = dlg.values()
        self.assertEqual(values["type"], "mill_planar")
        self.assertEqual(values["location"], "GEOMETRY")
        self.assertEqual(values["system_name"], "MCS")
        self.assertEqual(values["user_defined_name"], "MCS")

    def test_type_value_and_select(self):
        from nxoperator.create_geometry import CreateGeometryDialog

        op = FakeOp(CG_DROPDOWN_LINES)
        dlg = CreateGeometryDialog(op, Win())
        self.assertEqual(dlg.type.value(), "mill_planar")
        dlg.type.select("hole_making")
        # the item row was clicked (x=1243..1324, y=103..124)
        self.assertIn(("move", 1283, 113), op.actions)
        self.assertIn(("click", 1283, 113), op.actions)

    def test_location_value_and_select(self):
        from nxoperator.create_geometry import CreateGeometryDialog

        op = FakeOp(CG_LOCATION_LINES)
        dlg = CreateGeometryDialog(op, Win())
        self.assertEqual(dlg.location.value(), "GEOMETRY")
        dlg.location.select("MCS_MAIN")
        self.assertIn(("click", 1433, 356), op.actions)
        self.assertFalse(any(a[0] == "type" for a in op.actions))

    def test_subtype_select_records_icon_click(self):
        from nxoperator.create_geometry import CreateGeometryDialog

        op = FakeOp(CG_LINES)
        dlg = CreateGeometryDialog(op, Win())
        dlg.subtype.select("WORKPIECE")
        self.assertIn(("click", 1360, 152), op.actions)
        dlg.subtype.select("MILL_BND")
        self.assertIn(("click", 1325, 212), op.actions)

    def test_name_fields_set(self):
        from nxoperator.create_geometry import CreateGeometryDialog

        op = FakeOp(CG_LINES)
        dlg = CreateGeometryDialog(op, Win())
        dlg.name.system_name.set("SYSNAME")
        self.assertIn(("click", 1230 + 150, 375 + 12), op.actions)
        dlg.name.user_defined.set("MCS_OP10")
        self.assertIn(("click", 1230 + 150, 427 + 11), op.actions)
        typed = [a[1] for a in op.actions if a[0] == "type"]
        self.assertEqual(typed, ["SYSNAME", "MCS_OP10"])
        keys = [a[1] for a in op.actions if a[0] == "key"]
        self.assertEqual(keys.count("home"), 2)
        self.assertEqual(keys.count("shift+end"), 2)
        self.assertEqual(keys.count("delete"), 2)
        self.assertEqual(keys.count("tab"), 2)

    def test_footer_buttons(self):
        from nxoperator.create_geometry import CreateGeometryDialog

        op = FakeOp(CG_LINES)
        dlg = CreateGeometryDialog(op, Win())
        dlg.footer.apply()
        self.assertIn(("click", 1429, 482), op.actions)
        dlg.footer.cancel()
        self.assertIn(("click", 1501, 481), op.actions)
        dlg.footer.ok()
        self.assertIn(("click", 1356, 481), op.actions)

    def test_mcs_main_values(self):
        from nxoperator.create_geometry import McsDialog

        win = Win("MCS", Rect(1230, 0, 587, 573))
        mcs = McsDialog(FakeOp(MCS_MAIN_LINES), win)
        values = mcs.main.values()
        self.assertEqual(values["purpose"], "Local")
        self.assertEqual(values["special_output"], "CSYS Rotation")
        self.assertEqual(values["fixture_offset"], "1")
        self.assertEqual(values["clearance_option"], "Automatic Plane")
        self.assertEqual(values["safe_clearance_distance"], "10.0000")
        self.assertEqual(values["tool_axis"], "All Axes")
        self.assertEqual(mcs._current_page(), "Main")

    def test_mcs_purpose_values_and_select(self):
        from nxoperator.create_geometry import McsDialog

        win = Win("MCS", Rect(1230, 0, 587, 573))
        op = FakeOp(MCS_PURPOSE_LINES)
        mcs = McsDialog(op, win)
        self.assertEqual(mcs.main.purpose.value(), "Local")
        self.assertEqual(mcs.main.purpose.options_(), ["Local", "Main"])
        mcs.main.purpose.select("Main")
        self.assertIn(("click", 1768, 170), op.actions)
        self.assertIn(("click", 1664, 214), op.actions)

    def test_mcs_settings_values(self):
        from nxoperator.create_geometry import McsDialog

        win = Win("MCS", Rect(1230, 0, 587, 573))
        mcs = McsDialog(FakeOp(MCS_SETTINGS_LINES), win)
        values = mcs.settings.values()
        self.assertEqual(values["lower_limit_option"], "None")
        self.assertEqual(values["from_point_option"], "None")
        self.assertEqual(values["from_point_tool_axis"], "None")
        self.assertEqual(values["start_point_option"], "None")
        self.assertEqual(values["return_point_option"], "None")
        self.assertEqual(values["go_home_point_option"], "None")
        self.assertEqual(values["go_home_point_tool_axis"], "None")
        self.assertEqual(mcs._current_page(), "Settings")

    def test_mcs_field_set(self):
        from nxoperator.create_geometry import McsDialog

        win = Win("MCS", Rect(1230, 0, 587, 573))
        op = FakeOp(MCS_MAIN_LINES)
        mcs = McsDialog(op, win)
        mcs.main.fixture_offset.set(2)
        self.assertIn(("click", 1230 + 488, 214 + 11), op.actions)
        self.assertIn(("type", "2"), op.actions)
        mcs.main.safe_clearance_distance.set("12.5")
        self.assertIn(("click", 1230 + 505, 383 + 11), op.actions)
        self.assertIn(("type", "12.5"), op.actions)

    def test_mcs_footer_and_buttons(self):
        from nxoperator.create_geometry import McsDialog

        win = Win("MCS", Rect(1230, 0, 587, 573))
        op = FakeOp(MCS_MAIN_LINES)
        mcs = McsDialog(op, win)
        mcs.footer.ok()
        self.assertIn(("click", 1693, 549), op.actions)
        mcs.footer.cancel()
        self.assertIn(("click", 1767, 549), op.actions)
        mcs.main.save_mcs()
        self.assertIn(("click", 1230 + 540, 257), op.actions)
        mcs.main.csys_dialog()
        self.assertIn(("click", 1230 + 500, 107), op.actions)
        mcs.main.csys_list()
        self.assertIn(("click", 1230 + 558, 108), op.actions)

    def test_mcs_description_and_options_pages(self):
        from nxoperator.create_geometry import McsDialog

        win = Win("MCS", Rect(1230, 0, 587, 573))
        mcs = McsDialog(FakeOp(MCS_DESCRIPTION_LINES), win)
        self.assertEqual(mcs._current_page(), "Description")
        self.assertEqual(mcs.description_page.value(), "MCS")
        op = FakeOp(MCS_OPTIONS_LINES)
        mcs = McsDialog(op, win)
        self.assertEqual(mcs._current_page(), "Options")
        self.assertEqual(mcs.options_page.layout_name(), "SYSNAME_LAY1")
        mcs.options_page.save_layer_settings()
        self.assertEqual(op.actions[0][0], "click")
        mcs.options_page.save_layout_layer()
        self.assertIn(("click", 1230 + 540, 180), op.actions)

    def test_workpiece_values(self):
        from nxoperator.create_geometry import WorkpieceDialog

        win = Win("Workpiece", Rect(1230, 0, 322, 460))
        op = FakeOp(WORKPIECE_LINES)
        wp = WorkpieceDialog(op, win)
        self.assertEqual(wp.part_offset, "0.0000")
        self.assertEqual(wp.description, "WORKPIECE")
        self.assertEqual(wp.material, "CARBON STEEL")
        wp.ok()
        self.assertIn(("click", 1429, 436), op.actions)
        wp.cancel()
        self.assertIn(("click", 1501, 437), op.actions)


if __name__ == "__main__":
    unittest.main()
