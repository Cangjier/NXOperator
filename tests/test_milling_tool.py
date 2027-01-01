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
    def __init__(self, x=1230, y=0, width=322, height=978):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Milling Tool-5 Parameters", rect=None):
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


TOOL_LINES = [
    Line("Milling Tool-5 Parameters", 1256, 4, 180),
    Line("Tool", 1253, 38), Line("Shank", 1300, 39),
    Line("Holder", 1350, 39), Line("More", 1410, 39),
    Line("Dimensions", 1266, 212),
    Line("(D) Diameter", 1251, 241),
    Line("30.0000", 1456, 240, 72, 19),
    Line("(R1) Lower Radius", 1252, 267),
    Line("0.0000", 1465, 265, 62, 19),
    Line("(L) Length", 1251, 341),
    Line("75.0000", 1456, 340, 72, 19),
    Line("Flutes", 1251, 391), Line("2", 1510, 391, 15, 18),
    Line("Description", 1266, 477),
    Line("Milling Tool-5 Parameters", 1257, 507, 155, 16),
    Line("Material : HSM END MILL INSERTED", 1253, 536, 215, 14),
    Line("Numbers", 1266, 576),
    Line("Tool Number", 1252, 606), Line("0", 1511, 605, 13, 17),
    Line("Adjust Register", 1252, 631), Line("0", 1511, 630, 13, 17),
    Line("Cutcom Register", 1252, 656), Line("0", 1511, 655, 13, 17),
    Line("Offsets", 1266, 689),
    Line("Information", 1266, 718),
    Line("Library", 1265, 742),
    Line("Preview", 1263, 810),
    Line("Display", 1430, 808),
    Line("OK", 1417, 899, 25, 17), Line("Cancel", 1481, 899, 43, 17),
]

MORE_LINES = [
    Line("Tool", 1253, 38), Line("Shank", 1300, 39),
    Line("Holder", 1350, 39), Line("More", 1410, 39),
    Line("Machine Control", 1266, 69),
    Line("Direction", 1251, 100), Line("CLW", 1392, 100),
    Line("Manual Tool Change", 1269, 125),
    Line("Coolant Through", 1268, 147),
    Line("Holder Number", 1252, 172), Line("0", 1511, 172),
    Line("Text", 1251, 196),
    Line("Tracking", 1265, 254),
    Line("Tracking Points", 1252, 289),
    Line("Simulation", 1266, 330),
    Line("Z Mount", 1251, 360), Line("0.0000", 1465, 358),
    Line("Tool Color", 1252, 383),
    Line("Operation Parameters", 1266, 418),
    Line("Ramp Angle", 1260, 480), Line("15.0000", 1448, 479),
    Line("Helical Diameter", 1261, 506), Line("90.0000", 1383, 504),
    Line("%Tool", 1458, 506),
    Line("Min Ramp Length", 1260, 532), Line("70.0000", 1383, 530),
    Line("Max Cut Width", 1261, 602), Line("50.0000", 1383, 600),
    Line("Preview", 1263, 856), Line("Display", 1430, 855),
    Line("OK", 1417, 898, 25, 18), Line("Cancel", 1498, 945, 44, 18),
]


class MillingToolObjectTests(unittest.TestCase):
    def test_exports(self):
        from nxoperator import (  # noqa: F401
            MILLING_TOOL_DIRECTIONS,
            MILLING_TOOL_TITLE,
            MillingToolDialog,
            TrackingPointsDialog,
            open_milling_tool,
        )
        from nxoperator import NXOperator

        self.assertEqual(MILLING_TOOL_TITLE, "Milling Tool-5 Parameters")
        self.assertEqual(MILLING_TOOL_DIRECTIONS, ("None", "CLW", "CCLW"))
        self.assertTrue(callable(getattr(NXOperator, "open_milling_tool", None)))
        self.assertTrue(callable(open_milling_tool))

    def test_reads_dimensions_description_and_numbers(self):
        from nxoperator.milling_tool import MillingToolDialog

        dialog = MillingToolDialog(FakeOp(TOOL_LINES), Win())
        self.assertEqual(dialog.dimensions.diameter.value(), "30.0000")
        self.assertEqual(dialog.dimensions.length.value(), "75.0000")
        self.assertEqual(dialog.dimensions.flutes.value(), "2")
        self.assertEqual(dialog.description.value(), "Milling Tool-5 Parameters")
        self.assertIn("HSM END MILL INSERTED", dialog.description.material_line())
        self.assertEqual(dialog.numbers.tool_number.value(), "0")
        self.assertEqual(dialog.tabs.active(), "Tool")

    def test_field_set_clicks_observed_coordinate_and_clears(self):
        from nxoperator.milling_tool import MillingToolDialog

        op = FakeOp(TOOL_LINES)
        dialog = MillingToolDialog(op, Win())
        dialog.dimensions.diameter.set(20)
        self.assertIn(("click", 1230 + 245, 241 + 6), op.actions)
        keys = [a for a in op.actions if a[0] == "key"]
        self.assertEqual([k[1] for k in keys], ["home", "shift+end", "delete", "tab"])
        self.assertIn(("type", "20"), op.actions)

    def test_tabs_scroll_to_top_and_click_stable_centres(self):
        from nxoperator.milling_tool import MillingToolDialog

        op = FakeOp(TOOL_LINES)
        dialog = MillingToolDialog(op, Win())
        dialog.tabs.click("Holder")
        self.assertIn(("click", 1230 + 120, 42), op.actions)
        self.assertEqual(sum(1 for a in op.actions if a[0] == "scroll"), 3)

        op2 = FakeOp([Line("Define Shank", 1269, 98)])
        dialog2 = MillingToolDialog(op2, Win())
        self.assertEqual(dialog2.tabs.active(), "Shank")

    def test_check_and_choice(self):
        from nxoperator.milling_tool import MillingToolDialog

        op = FakeOp(TOOL_LINES)
        dialog = MillingToolDialog(op, Win())
        dialog.preview.toggle()
        self.assertIn(("click", 1230 + 25, 810 + 8), op.actions)

        op2 = FakeOp(MORE_LINES)
        dialog2 = MillingToolDialog(op2, Win())
        dialog2.more.direction.set("CLW")
        self.assertIn(("click", 1230 + 235, 100 + 6), op2.actions)
        self.assertEqual(
            [a[1] for a in op2.actions if a[0] == "key"],
            ["home", "down", "enter"],
        )
        self.assertEqual(dialog2.more.direction.value(), "CLW")
        with self.assertRaises(ValueError):
            dialog2.more.direction.set("CW")

    def test_more_fields_and_buttons_use_observed_layout(self):
        from nxoperator.milling_tool import MillingToolDialog

        op = FakeOp(MORE_LINES)
        dialog = MillingToolDialog(op, Win())
        dialog.more.text.set("FINISH_EM")
        self.assertIn(("click", 1230 + 100, 196 + 23), op.actions)
        self.assertIn(("type", "FINISH_EM"), op.actions)
        dialog.more.holder_number.set(3)
        self.assertIn(("click", 1230 + 245, 172 + 6), op.actions)
        self.assertEqual(dialog.more.z_mount.value(), "0.0000")
        self.assertEqual(dialog.more.engage.ramp_angle.value(), "15.0000")
        self.assertEqual(dialog.more.engage.helical_diameter.value(), "90.0000")
        self.assertEqual(dialog.more.cutting.max_cut_width.value(), "50.0000")
        self.assertEqual(dialog.more.direction.value(), "CLW")

    def test_holder_geometry_and_step_buttons(self):
        from nxoperator.milling_tool import MillingToolDialog

        lines = TOOL_LINES + [
            Line("Holder Source", 1252, 263), Line("Specify", 1391, 261),
            Line("Holder Steps", 1265, 298),
            Line("(LD) Lower Diameter", 1252, 329),
            Line("0.0000", 1465, 327),
            Line("(L) Length", 1251, 352), Line("0.0000", 1465, 352),
            Line("(UD) Upper Diameter", 1252, 378), Line("0.0000", 1464, 377),
            Line("(B) Taper Angle", 1252, 403), Line("0.0000", 1464, 402),
            Line("(R1) Corner Radius", 1252, 429), Line("0.0000", 1465, 427),
            Line("(OS) Offset", 1252, 644), Line("0.0000", 1465, 643),
        ]
        op = FakeOp(lines)
        dialog = MillingToolDialog(op, Win())
        dialog.holder.lower_diameter.set(40)
        self.assertIn(("click", 1230 + 245, 329 + 6), op.actions)
        dialog.holder.add_step()
        self.assertIn(("click", 1230 + 288, 473), op.actions)
        dialog.holder.delete_step()
        self.assertIn(("click", 1230 + 288, 497), op.actions)
        self.assertEqual(dialog.tabs.active(), "Holder")

    def test_group_click_footer_and_help(self):
        from nxoperator.milling_tool import MillingToolDialog

        op = FakeOp(TOOL_LINES)
        dialog = MillingToolDialog(op, Win())
        dialog.click_group("Library")
        library = next(line for line in TOOL_LINES if line.text == "Library")
        self.assertIn(("click", *library.center), op.actions)
        dialog.footer.ok()
        self.assertIn(("click", 1417 + 12, 899 + 8), op.actions)
        dialog.help()
        self.assertIn(("click", 1230 + 280, 10), op.actions)

    def test_tracking_points_dialog_fields_table_and_buttons(self):
        from nxoperator.milling_tool import TrackingPointsDialog

        lines = [
            Line("Tracking Points", 1256, 4),
            Line("Name", 1242, 62), Line("tp", 1457, 61),
            Line("Definition", 1243, 88), Line("Full", 1450, 102),
            Line("Diameter", 1242, 114), Line("0.0000", 1474, 112),
            Line("Distance", 1242, 138), Line("0.0000", 1473, 137),
            Line("Z Offset", 1241, 163), Line("0.0000", 1447, 162),
            Line("Adjust Register", 1243, 188),
            Line("Cutcom Register", 1242, 214),
            Line("New", 1246, 259), Line("X", 1513, 262, 24, 24),
            Line("OK", 1416, 374, 27, 19), Line("Cancel", 1480, 374, 45, 19),
        ]
        op = FakeOp(lines)
        window = Win("Tracking Points", Rect(height=407))
        dialog = TrackingPointsDialog(op, window)
        self.assertEqual(dialog.name.value(), "tp")
        self.assertEqual(dialog.definition.value(), "Full")
        dialog.diameter.set(2)
        self.assertIn(("click", 1230 + 245, 114 + 6), op.actions)
        dialog.ok()
        self.assertIn(("click", 1416 + 13, 374 + 9), op.actions)
        self.assertEqual(dialog.rows(), [["New"]])

    def test_tool_color_dialog_palette_and_footer(self):
        from nxoperator.milling_tool import MillingToolColorDialog

        lines = [Line("Object Color", 1233, 1), Line("OK", 1417, 651),
                 Line("Cancel", 1480, 649)]
        op = FakeOp(lines)
        window = Win("Object Color", Rect(height=683))
        dialog = MillingToolColorDialog(op, window)
        dialog.click_swatch(2, 2)
        self.assertIn(("click", 1230 + 26 + 24, 97 + 27), op.actions)
        with self.assertRaises(ValueError):
            dialog.click_swatch(1, 12)
        dialog.ok()
        self.assertIn(("click", 1417 + 10, 651 + 8), op.actions)

    def test_observed_nx_controls_are_documented(self):
        import nxoperator.milling_tool as module

        doc = module.__doc__ or ""
        for needle in (
            "Manufacturing", "Machining Environment", "mill_planar",
            "Milling Tool-5 Parameters", "Define Shank", "Holder Source",
            "Holder Steps", "Manual Tool Change", "Coolant Through",
            "Tracking Points", "Z Mount", "Tool Color", "Ramp Angle",
            "Helical Diameter", "Min Ramp Length", "Max Cut Width",
            "FACE_MILL_MIDPASS", "Generate Tool Path",
        ):
            self.assertIn(needle, doc)


if __name__ == "__main__":
    unittest.main()
