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
    def __init__(self, x=1230, y=0, width=587, height=744):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Face Mill Midpass - [FACE_MILL_MIDPASS]", rect=None):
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


NAV = [
    Line("Prediction", 1260, 61),
    Line("Main", 1258, 81, 41, 22),
    Line("Geometry", 1259, 101, 67, 23),
    Line("Axis & Avoidance", 1259, 122, 110, 20),
    Line("Feeds & Speeds", 1258, 140, 106, 23),
    Line("Strategy", 1258, 160, 59, 25),
    Line("Non Cutting Moves", 1257, 180, 124, 20),
    Line("Engage/Retract", 1279, 203, 98, 20),
    Line("Traverse", 1278, 222, 60, 21),
    Line("Region Start Point", 1279, 242, 114, 21),
    Line("Avoidance Points", 1277, 260, 109, 24),
    Line("Tol. & Clearance", 1260, 283, 104, 20),
    Line("Tool, Prg & Machine Cor", 1260, 303, 152, 20),
    Line("Options", 1260, 322, 55, 22),
]

TITLE = Line("Face Mill Midpass - [FACE_MILL_MIDPASS]", 1233, 2, 314, 20)

MAIN_LINES = [TITLE] + NAV + [
    Line("Main", 1421, 62, 59, 23),
    Line("Tool", 1421, 94, 37, 22), Line("MILL (Milling Tc", 1609, 92, 114, 25),
    Line("Specify Cut Area", 1423, 136, 103, 20),
    Line("Use Final Floor Stock Same As Part", 1423, 160, 229, 21),
    Line("Containment", 1421, 194, 109, 23),
    Line("Blank", 1422, 225, 43, 22), Line("Thickness", 1657, 225, 67, 21),
    Line("Floor Blank Thickness", 1422, 250, 135, 23), Line("0.0000", 1664, 250, 68, 25),
    Line("mm", 1732, 255, 32, 19),
    Line("Range Definition", 1422, 290, 136, 20),
    Line("Cut Levels Mode", 1424, 322, 104, 17), Line("Constant Depth", 1658, 321, 99, 20),
    Line("Number of Levels", 1656, 360, 110, 20),
    Line("Depth Per Cut", 1423, 347, 91, 20), Line("30.0000", 1654, 345, 79, 24),
    Line("%Flute", 1732, 347, 50, 21),
    Line("Pattern", 1421, 380, 74, 25),
    Line("Pattern Type", 1421, 414, 84, 22), Line("Mid Pass", 1657, 414, 64, 21),
    Line("Extension Distance", 1424, 442, 114, 17), Line("0.0000", 1665, 439, 67, 24),
    Line("mm", 1734, 445, 29, 15),
    Line("Offset", 1421, 475, 67, 23),
    Line("Pattern Offset", 1423, 509, 88, 17), Line("0.0000", 1664, 506, 69, 24),
    Line("mm", 1733, 510, 32, 18),
    Line("Direction", 1422, 544, 86, 20),
    Line("Reverse Direction", 1426, 574, 123, 17),
    Line("Actions", 1245, 610, 72, 20),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 45, 18),
]

GEOMETRY_LINES = [TITLE] + NAV + [
    Line("Geometry", 1421, 63, 90, 22),
    Line("Geometry", 1422, 93, 67, 25), Line("MCS_LOCAL", 1610, 93, 80, 24),
    Line("Specify Part", 1422, 134, 77, 21),
    Line("Part Stock", 1422, 162, 70, 20), Line("0.0000", 1703, 160, 67, 24),
    Line("Optional Geometry", 1422, 196, 151, 24),
    Line("Select Check Wall", 1423, 235, 110, 20),
    Line("Wall Stock", 1422, 262, 72, 21), Line("0.0000", 1730, 261, 68, 24),
    Line("Specify Check", 1423, 295, 89, 21),
    Line("Check Stock", 1423, 321, 80, 21), Line("0.00001", 1730, 321, 67, 24),
    Line("Circular Holes", 1422, 356, 119, 20),
    Line("☑Ignore Holes", 1423, 384, 104, 23),
    Line("Hole Size <=", 1422, 409, 85, 20), Line("150.0000", 1646, 408, 86, 24),
    Line("%Tool", 1732, 409, 61, 21),
    Line("%Tool Diameter", 1730, 451, 101, 23),
    Line("Holes", 1422, 446, 62, 21),
    Line("Exclude Edges", 1422, 482, 93, 23),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1744, 709, 46, 21),
]

AXIS_LINES = [TITLE] + NAV + [
    Line("Avoidance", 1422, 64, 93, 20),
    Line("Avoidance Type", 1422, 93, 101, 23), Line("Degouge", 1657, 96, 65, 21),
    Line("Trim", 1655, 136, 36, 22),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 44, 18),
]

FEEDS_LINES = [TITLE] + NAV + [
    Line("Automatic Settings", 1421, 63, 150, 22),
    Line("Set Machining Data", 1422, 96, 122, 23),
    Line("Surface Speed (smm)", 1423, 128, 132, 20), Line("100.0000", 1687, 128, 83, 21),
    Line("Feed per Tooth", 1423, 153, 98, 20), Line("0.1178", 1703, 151, 66, 24),
    Line("More", 1432, 181, 61, 21), Line("Reset from Table", 1432, 215, 109, 20),
    Line("Spindle Speed", 1423, 217, 119, 20),
    Line("Spindle Speed (rpm)", 1448, 246, 129, 24), Line("1061.000", 1686, 245, 85, 25),
    Line("More", 1432, 276, 62, 21),
    Line("Output Mode", 1432, 354, 87, 20), Line("RPM", 1696, 352, 39, 22),
    Line("Direction", 1432, 380, 61, 21), Line("CLW", 1697, 379, 37, 22),
    Line("Range Status", 1433, 406, 102, 20), Line("Text Status", 1440, 429, 82, 20),
    Line("Feed Rates", 1421, 309, 99, 23),
    Line("cut", 1423, 342, 28, 20), Line("250.0000", 1586, 340, 85, 24),
    Line("mmpm", 1672, 345, 50, 18),
    Line("Rapid", 1431, 370, 66, 24),
    Line("More", 1441, 402, 52, 18),
    Line("Approach", 1432, 517, 66, 21), Line("Rapid", 1671, 517, 44, 22),
    Line("Engage", 1431, 543, 55, 24), Line("100.0000", 1588, 544, 81, 21),
    Line("First Cut", 1433, 571, 54, 18), Line("100.0000", 1589, 571, 81, 21),
    Line("Set Non Cut Units", 1433, 549, 109, 17), Line("mmpm", 1672, 550, 50, 17),
    Line("Set Cut Units", 1433, 576, 81, 17), Line("mmpm", 1672, 577, 50, 18),
    Line("Units", 1432, 429, 60, 21),
    Line("Automatic Feed Rate Optimization", 1427, 456, 219, 17),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1744, 709, 46, 21),
]

STRATEGY_LINES = [TITLE] + NAV + [
    Line("Cut Order", 1422, 64, 91, 20),
    Line("Cut Order Between Levels", 1423, 95, 157, 20), Line("Maintain", 1657, 95, 61, 21),
    Line("Region Sequencing", 1423, 123, 119, 20), Line("Standard", 1656, 120, 65, 24),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 44, 18),
]

ENGAGE_LINES = [TITLE] + NAV + [
    Line("Open Area", 1423, 66, 94, 17),
    Line("Engage Type", 1423, 96, 84, 20), Line("Arc - Normal to To", 1658, 95, 133, 20),
    Line("Height", 1421, 119, 50, 25), Line("3.0000", 1663, 119, 70, 24),
    Line("mm", 1732, 124, 33, 18),
    Line("Radius", 1422, 147, 49, 22), Line("75.0000", 1654, 146, 79, 24),
    Line("%Tool", 1732, 148, 62, 21),
    Line("Arc Angle", 1421, 173, 67, 24), Line("90.0000", 1721, 173, 76, 24),
    Line("Ramp Angle", 1422, 200, 80, 21), Line("0.0000", 1730, 198, 68, 24),
    Line("Extend before Arc", 1423, 225, 114, 20), Line("0.0000", 1664, 224, 68, 24),
    Line("mm", 1732, 227, 33, 19),
    Line("Extend after Arc", 1423, 252, 102, 21), Line("0.0000", 1664, 250, 69, 25),
    Line("mm", 1732, 255, 33, 19),
    Line("Retract Type", 1421, 319, 84, 24), Line("Same as Engage", 1657, 319, 107, 23),
    Line("Linear", 1655, 362, 44, 21),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1744, 709, 46, 21),
]

TRAVERSE_LINES = [TITLE] + NAV + [
    Line("Clearance", 1422, 64, 89, 19),
    Line("Part Safe Clearance", 1431, 96, 157, 21),
    Line("Part Safe Clearance", 1432, 127, 121, 20), Line("3.0000", 1655, 125, 68, 24),
    Line("mm", 1724, 130, 31, 18),
    Line("Common Clearance", 1431, 165, 155, 21),
    Line("Smoothing", 1424, 202, 93, 21),
    Line("Smooth Engage/Retract Corners", 1444, 265, 203, 20),
    Line("Smooth Transfer Move Corners", 1444, 286, 198, 22),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 44, 18),
]

REGION_LINES = [TITLE] + NAV + [
    Line("Region Start Points", 1423, 66, 151, 17),
    Line("Select Points", 1433, 98, 109, 17),
    Line("Specify Point", 1432, 131, 83, 21),
    Line("Add New Set", 1432, 162, 85, 20),
    Line("List", 1441, 190, 49, 18),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 44, 18),
]

AVOID_LINES = [TITLE] + NAV + [
    Line("Avoidance", 1421, 62, 94, 22),
    Line("From Point", 1432, 97, 99, 20),
    Line("Point Option", 1432, 128, 82, 21), Line("None", 1647, 126, 44, 25),
    Line("Specify", 1647, 170, 49, 22),
    Line("Tool Axis", 1431, 155, 63, 20), Line("None", 1648, 154, 42, 22),
    Line("Start Point", 1432, 193, 97, 20),
    Line("Point Option", 1432, 224, 82, 20), Line("None", 1648, 224, 42, 22),
    Line("Return Point", 1432, 264, 108, 17),
    Line("Point Option", 1432, 294, 82, 20), Line("None", 1648, 294, 42, 21),
    Line("Go Home Point", 1432, 333, 126, 17),
    Line("Point Option", 1432, 363, 82, 20), Line("None", 1647, 362, 43, 22),
    Line("Tool Axis", 1431, 389, 63, 21), Line("None", 1647, 390, 43, 21),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 44, 18),
]

TOL_LINES = [TITLE] + NAV + [
    Line("Method Group", 1421, 61, 123, 24),
    Line("Method", 1422, 94, 55, 21), Line("METHOD", 1611, 95, 62, 21),
    Line("Tolerances", 1421, 137, 98, 21),
    Line("Intol", 1421, 167, 37, 22), Line("0.0300", 1704, 166, 68, 24),
    Line("Outol", 1423, 192, 45, 21), Line("0.0300", 1703, 191, 69, 25),
    Line("Clearance", 1421, 227, 91, 23),
    Line("Tool Holder", 1423, 258, 79, 21), Line("2.0000", 1663, 256, 69, 26),
    Line("mm", 1732, 261, 32, 19),
    Line("Tool Shank", 1423, 286, 75, 20), Line("0.5000", 1664, 284, 68, 24),
    Line("mm", 1732, 289, 33, 18),
    Line("Tool Neck", 1422, 312, 71, 20), Line("0.0000", 1664, 311, 69, 24),
    Line("mm", 1732, 315, 32, 19),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 44, 18),
]

MACHINE_LINES = [TITLE] + NAV + [
    Line("Program Group", 1421, 63, 129, 23),
    Line("Program", 1422, 97, 58, 18), Line("PROGRAM", 1611, 95, 70, 20),
    Line("NC_PROGRAM", 1609, 119, 92, 17),
    Line("User Defined Events", 1422, 136, 159, 22),
    Line("Start of Path Events", 1423, 167, 122, 20),
    Line("End of Path Events", 1423, 201, 116, 20),
    Line("Motion Output", 1422, 246, 124, 21),
    Line("Arc - Perp to Tool", 1657, 278, 129, 20),
    Line("Line", 1657, 311, 40, 20),
    Line("Output", 1436, 314, 57, 21),
    Line("Tool Change Settings", 1423, 339, 166, 24),
    Line("Description", 1422, 366, 101, 23),
    Line("Notes", 1422, 433, 63, 20),
    Line("Notes", 1423, 468, 43, 18),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1744, 709, 46, 21),
]

OPTIONS_LINES = [TITLE] + NAV + [
    Line("Options", 1422, 64, 77, 20),
    Line("Edit Display", 1421, 95, 80, 26),
    Line("Customize Dialog", 1422, 130, 111, 23),
    Line("Preview", 1422, 171, 76, 21),
    Line("☑Preview", 1424, 200, 70, 21),
    Line("OK", 1680, 710, 28, 20), Line("Cancel", 1745, 711, 44, 18),
]


class FaceMillMidpassObjectTests(unittest.TestCase):
    def test_exports_and_operator_method(self):
        from nxoperator import (  # noqa: F401
            FACE_MILL_AVOIDANCE_TYPES,
            FACE_MILL_CUT_LEVELS_MODES,
            FACE_MILL_PATTERN_TYPES,
            FACE_MILL_TITLE,
            FaceMillDialog,
            open_face_mill_midpass,
        )
        from nxoperator import NXOperator

        self.assertEqual(FACE_MILL_TITLE, "Face Mill Midpass - [FACE_MILL_MIDPASS]")
        self.assertEqual(FACE_MILL_PATTERN_TYPES, ("Mid Pass", "Convex Hull"))
        self.assertEqual(FACE_MILL_CUT_LEVELS_MODES,
                         ("Constant Depth", "Number of Levels"))
        self.assertEqual(FACE_MILL_AVOIDANCE_TYPES,
                         ("None", "Trim", "Degouge", "Report Collisions"))
        self.assertTrue(callable(getattr(NXOperator, "open_face_mill_midpass", None)))
        self.assertTrue(callable(open_face_mill_midpass))

    def test_main_page_values(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        dialog = FaceMillDialog(FakeOp(MAIN_LINES), Win())
        values = dialog.main.values()
        self.assertEqual(values["blank"], "Thickness")
        self.assertEqual(values["floor_blank_thickness"], "0.0000")
        self.assertEqual(values["floor_blank_unit"], "mm")
        self.assertEqual(values["cut_levels_mode"], "Constant Depth")
        self.assertEqual(values["depth_per_cut"], "30.0000")
        self.assertEqual(values["depth_unit"], "%Flute")
        self.assertEqual(values["pattern_type"], "Mid Pass")
        self.assertEqual(values["extension_distance"], "0.0000")
        self.assertEqual(values["pattern_offset"], "0.0000")
        self.assertIn("MILL", values["tool"])

    def test_main_fields_set_click_and_clear(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        op = FakeOp(MAIN_LINES)
        dialog = FaceMillDialog(op, Win())
        dialog.main.depth_per_cut.set(20)
        self.assertIn(("click", 1423 + 235, 347 + 8), op.actions)
        keys = [a[1] for a in op.actions if a[0] == "key"]
        self.assertEqual(keys[-4:], ["home", "shift+end", "delete", "tab"])
        self.assertIn(("type", "20"), op.actions)
        dialog.main.pattern_offset.set(1.5)
        self.assertIn(("click", 1423 + 245, 509 + 8), op.actions)

    def test_choice_set_uses_popup_item_and_validates_options(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        op = FakeOp(MAIN_LINES)
        dialog = FaceMillDialog(op, Win())
        dialog.main.cut_levels_mode.set("Number of Levels")
        # opens the combo at the observed value control ...
        self.assertIn(("click", 1424 + 270, 322 + 8), op.actions)
        # ... then clicks the popup item that is below the field row.
        self.assertIn(("click", 1656 + 55, 360 + 10), op.actions)
        with self.assertRaises(ValueError):
            dialog.main.pattern_type.set("Zig Zag")

        op2 = FakeOp(FEEDS_LINES)
        dialog2 = FaceMillDialog(op2, Win())
        dialog2.feeds_speeds.output_mode.set("RPM")
        self.assertEqual(dialog2.feeds_speeds.output_mode.value(), "RPM")
        dialog2.axis = dialog2.axis_avoidance
        dialog2_feeds = FaceMillDialog(FakeOp(AXIS_LINES), Win())
        dialog2_feeds.axis_avoidance.avoidance_type.set("Trim")
        self.assertIn(("click", 1422 + 270, 93 + 8), dialog2_feeds.op.actions)

    def test_show_page_clicks_tree_and_reads_marker(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        op = FakeOp(FEEDS_LINES)
        dialog = FaceMillDialog(op, Win())
        dialog.show_page("Feeds & Speeds", timeout=2.0)
        nav_row = next(line for line in FEEDS_LINES
                       if line.text == "Feeds & Speeds" and line.x < 1400)
        self.assertIn(("click", *nav_row.center), op.actions)
        with self.assertRaises(ValueError):
            dialog.show_page("Nope")

    def test_geometry_axis_strategy_tol_and_machine(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        g = FaceMillDialog(FakeOp(GEOMETRY_LINES), Win())
        self.assertEqual(g.geometry.values()["geometry_group"], "MCS_LOCAL")
        self.assertEqual(g.geometry.values()["part_stock"], "0.0000")
        self.assertEqual(g.geometry.values()["wall_stock"], "0.0000")
        self.assertEqual(g.geometry.values()["check_stock"], "0.00001")
        self.assertEqual(g.geometry.values()["hole_size"], "150.0000")
        g.geometry.hole_size.set(50)
        self.assertIn(("click", 1422 + 220, 409 + 8), g.op.actions)

        a = FaceMillDialog(FakeOp(AXIS_LINES), Win())
        self.assertEqual(a.axis_avoidance.avoidance_type.value(), "Degouge")

        s = FaceMillDialog(FakeOp(STRATEGY_LINES), Win())
        self.assertEqual(s.strategy.values(), {
            "cut_order_between_levels": "Maintain",
            "region_sequencing": "Standard",
        })

        t = FaceMillDialog(FakeOp(TOL_LINES), Win())
        vals = t.tol_clearance.values()
        self.assertEqual(vals["method"], "METHOD")
        self.assertEqual(vals["intol"], "0.0300")
        self.assertEqual(vals["outol"], "0.0300")
        self.assertEqual(vals["tool_holder"], "2.0000")
        self.assertEqual(vals["tool_shank"], "0.5000")
        self.assertEqual(vals["tool_neck"], "0.0000")
        t.tol_clearance.outol.set(0.1)
        self.assertIn(("click", 1421 + 250, 167 + 26 + 8), t.op.actions)

        m = FaceMillDialog(FakeOp(MACHINE_LINES), Win())
        self.assertEqual(m.tool_program_machine.values()["program"], "PROGRAM")
        self.assertEqual(m.tool_program_machine.values()["motion_output_type"],
                         "Arc - Perp to Tool")
        m.tool_program_machine.start_of_path_events.click()
        row = next(line for line in MACHINE_LINES if line.text == "Start of Path Events")
        self.assertIn(("click", *row.center), m.op.actions)

        o = FaceMillDialog(FakeOp(OPTIONS_LINES), Win())
        o.options.customize_dialog.click()
        row = next(line for line in OPTIONS_LINES if line.text == "Customize Dialog")
        self.assertIn(("click", *row.center), o.op.actions)

    def test_feeds_speeds_fields_more_groups(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        op = FakeOp(FEEDS_LINES)
        dialog = FaceMillDialog(op, Win())
        values = dialog.feeds_speeds.values()
        self.assertEqual(values["surface_speed"], "100.0000")
        self.assertEqual(values["feed_per_tooth"], "0.1178")
        self.assertEqual(values["spindle_speed"], "1061.000")
        self.assertEqual(values["cut"], "250.0000")
        self.assertEqual(dialog.feeds_speeds.output_mode.value(), "RPM")
        self.assertEqual(dialog.feeds_speeds.direction.value(), "CLW")
        self.assertEqual(dialog.feeds_speeds.approach.value(), "Rapid")
        self.assertEqual(dialog.feeds_speeds.set_non_cut_units.value(), "mmpm")
        self.assertEqual(dialog.feeds_speeds.set_cut_units.value(), "mmpm")
        headers = dialog.feeds_speeds.more_headers()
        self.assertEqual([h.y for h in headers], [181, 276, 402])
        dialog.feeds_speeds.click_more(1)
        self.assertIn(("click", *(1432 + 31, 276 + 10)), op.actions)
        dialog.feeds_speeds.show_spindle_details()
        dialog.feeds_speeds.show_rapid_details()
        rapid = next(line for line in FEEDS_LINES
                     if line.text == "Rapid" and line.x == 1431)
        self.assertIn(("click", *rapid.center), op.actions)
        dialog.feeds_speeds.surface_speed.set(120)
        self.assertIn(("click", 1423 + 250, 128 + 8), op.actions)

    def test_non_cutting_moves_subpages_and_values(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        e = FaceMillDialog(FakeOp(ENGAGE_LINES), Win())
        vals = e.non_cutting_moves.engage_retract.values()
        self.assertEqual(vals["engage_type"], "Arc - Normal to To")  # OCR text
        self.assertEqual(vals["height"], "3.0000")
        self.assertEqual(vals["radius"], "75.0000")
        self.assertEqual(vals["arc_angle"], "90.0000")
        self.assertEqual(vals["extend_before_arc"], "0.0000")
        self.assertEqual(vals["extend_after_arc"], "0.0000")
        self.assertEqual(vals["retract_type"], "Same as Engage")
        e.non_cutting_moves.show("Engage/Retract")
        sub = next(line for line in ENGAGE_LINES if line.text == "Engage/Retract")
        self.assertIn(("click", *sub.center), e.op.actions)
        e.non_cutting_moves.engage_retract.height.set(2)
        self.assertIn(("click", 1421 + 240, 119 + 8), e.op.actions)

        t = FaceMillDialog(FakeOp(TRAVERSE_LINES), Win())
        self.assertEqual(t.non_cutting_moves.traverse.values(),
                         {"part_safe_clearance": "3.0000"})
        t.non_cutting_moves.show("Traverse")

        r = FaceMillDialog(FakeOp(REGION_LINES), Win())
        r.non_cutting_moves.show("Region Start Point")
        r.non_cutting_moves.region_start_point.add_new_set.click()
        row = next(line for line in REGION_LINES if line.text == "Add New Set")
        self.assertIn(("click", *row.center), r.op.actions)

        v = FaceMillDialog(FakeOp(AVOID_LINES), Win())
        vals = v.non_cutting_moves.avoidance_points.values()
        self.assertEqual(vals["From Point_point_option"], "None")
        self.assertEqual(vals["From Point_tool_axis"], "None")
        self.assertEqual(vals["Start Point_point_option"], "None")
        self.assertEqual(vals["Return Point_point_option"], "None")
        self.assertEqual(vals["Go Home Point_point_option"], "None")
        self.assertEqual(vals["Go Home Point_tool_axis"], "None")
        v.non_cutting_moves.show("Avoidance Points")

    def test_actions_footer_and_title_bar(self):
        from nxoperator.face_mill_midpass import FaceMillDialog

        op = FakeOp(MAIN_LINES)
        dialog = FaceMillDialog(op, Win())
        dialog.actions.replay()
        self.assertIn(("click", 1230 + 266, 655), op.actions)
        dialog.actions.select_tool_path()
        self.assertIn(("click", 1230 + 546, 655), op.actions)
        dialog.footer.ok()
        ok = next(line for line in MAIN_LINES if line.text == "OK")
        self.assertIn(("click", *ok.center), op.actions)
        dialog.footer.cancel()
        cancel = next(line for line in MAIN_LINES if line.text == "Cancel")
        self.assertIn(("click", *cancel.center), op.actions)
        dialog.help()
        self.assertIn(("click", 1230 + 283, 10), op.actions)
        dialog.close()
        self.assertIn(("click", 1230 + 305, 10), op.actions)

    def test_open_uses_existing_window_or_operation_row(self):
        import nxoperator.face_mill_midpass as module
        from nxoperator.face_mill_midpass import FaceMillDialog

        original = module.windows
        module.windows = lambda: [Win()]
        try:
            op = FakeOp(MAIN_LINES)
            dialog = FaceMillDialog.open(op)
            self.assertIsInstance(dialog, FaceMillDialog)
            self.assertEqual(dialog.window.title, "Face Mill Midpass - [FACE_MILL_MIDPASS]")
        finally:
            module.windows = original

        row_lines = [Line("FACE_MILL_MIDPASS", 150, 343, 120, 18)]
        op2 = FakeOp(row_lines)
        self.assertEqual(FaceMillDialog.operation_row(op2), (210, 352))
        with self.assertRaises(LookupError):
            FaceMillDialog.operation_row(FakeOp([]))


if __name__ == "__main__":
    unittest.main()
