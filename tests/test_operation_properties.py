from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.operation_properties import (  # noqa: E402
    OPERATION_PROPERTIES_TITLE,
    AttributeRow,
    ExpressionFormulaDialog,
    OperationPropertiesDialog,
    parse_attribute_rows,
    parse_bulk_rows,
    parse_expression_dialog,
    parse_general,
)


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 30
    height: int = 18

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Rect:
    def __init__(self, x=730, y=0, width=700, height=911):
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height


class Win:
    def __init__(self, title=OPERATION_PROPERTIES_TITLE, rect=None, handle=200):
        self.title = title
        self.rect = rect or Rect()
        self.process = "ugraf.exe"
        self.handle = handle

    def focus(self):
        return True


class FakeOp:
    def __init__(self, lines, window_lines=None):
        self._lines = list(lines)
        self._window_lines = list(window_lines or [])
        self.actions = []
        self._lines = list(lines)

    def ocr(self, **kwargs):
        if kwargs.get("window") is not None:
            return list(self._window_lines)
        return list(self._lines)

    def click(self, x, y, **kwargs):
        self.actions.append(("click", int(x), int(y), kwargs.get("button", "left"),
                             kwargs.get("count", 1)))

    def chord(self, key, **kwargs):
        self.actions.append(("key", key))

    def key(self, name, **kwargs):
        self.actions.append(("keyname", name))

    def type_text(self, text, **kwargs):
        self.actions.append(("type", text))

    def wait(self, seconds=0):
        self.actions.append(("wait", seconds))

    def focus(self):
        self.actions.append(("focus",))

    def move(self, x, y):
        self.actions.append(("move", int(x), int(y)))


TRADITIONAL_LINES = [
    Line("CAM Machining Operation Properties", 732, 0, 284, 25),
    Line("Attributes", 745, 34, 73, 25),
    Line("General", 818, 38, 54, 20),
    Line("Context", 747, 64, 78, 25),
    Line("Interaction Method", 750, 99, 119, 19),
    Line("Traditional", 1265, 95, 77, 26),
    Line("CAM Machining Operation Attributes", 748, 132, 274, 23),
    Line("All Required Unset", 751, 162, 172, 22),
    Line("Managed Only", 750, 184, 112, 25),
    Line("Title/Alias", 757, 210, 69, 22),
    Line("Value", 1055, 209, 46, 24),
    Line("Units", 1175, 209, 45, 24),
    Line("T...", 1235, 210, 30, 22),
    Line("Type", 1264, 210, 43, 25),
    Line("R...", 1325, 210, 35, 22),
    Line("<No Category>", 756, 230, 118, 23),
    Line("GENERATED ON", 794, 251, 103, 19),
    Line("Designcenter 260...", 1054, 250, 119, 21),
    Line("String", 1261, 246, 52, 31),
    Line("NX$CAM_TEMPLATE", 757, 268, 160, 24),
    Line("CAM_PICTURE", 791, 289, 93, 22),
    Line("oper_facing_midp...", 1054, 290, 122, 23),
    Line("String", 1263, 287, 49, 28),
    Line("CAM_TEXT", 792, 310, 72, 23),
    Line("KEY:OPERATION_...", 1055, 310, 120, 22),
    Line("String", 1262, 307, 49, 28),
    Line("CAM_TOOLTIP", 791, 329, 94, 22),
    Line("KEY:FACE_MILL_...", 1054, 329, 113, 25),
    Line("String", 1264, 328, 47, 28),
    Line("Allow Multiple Values", 750, 610, 150, 22),
    Line("Category (optional)", 749, 647, 122, 22),
    Line("Title/Alias", 748, 672, 68, 24),
    Line("Data Type", 749, 700, 69, 24),
    Line("String", 1265, 698, 49, 28),
    Line("Value Expression Formula", 749, 724, 195, 25),
    Line("Value", 748, 749, 44, 23),
    Line("Add New Attribute", 749, 778, 116, 22),
    Line("Export", 748, 817, 71, 27),
    Line("OK", 1218, 874, 33, 27),
    Line("Apply", 1284, 873, 47, 29),
    Line("Cancel", 1355, 873, 50, 28),
]

GENERAL_LINES = [
    Line("CAM Machining Operation Properties", 731, 0, 286, 26),
    Line("Attributes", 745, 35, 68, 25),
    Line("General", 818, 36, 55, 23),
    Line("General", 748, 65, 77, 23),
    Line("Name", 748, 95, 46, 23),
    Line("FACE_MILL_MIDPASS", 754, 120, 131, 21),
    Line("Information", 751, 154, 75, 20),
    Line("OK", 1218, 874, 32, 27),
    Line("Apply", 1284, 873, 46, 29),
    Line("Cancel", 1356, 873, 49, 28),
]

BULK_LINES = [
    Line("CAM Machining Operation Properties", 732, 1, 285, 23),
    Line("Attributes", 747, 37, 68, 21),
    Line("General", 815, 38, 57, 21),
    Line("Interaction Method", 750, 98, 118, 21),
    Line("Bulk Edit", 1216, 98, 63, 22),
    Line("CAM Machining Operation Attributes", 750, 134, 271, 21),
    Line("Table Display", 748, 162, 89, 26),
    Line("Attributes in Rows", 1218, 165, 114, 20),
    Line("Name", 783, 193, 45, 22),
    Line("Value", 1024, 191, 46, 25),
    Line("1", 760, 220, 14, 16),
    Line("<No Category>", 819, 216, 104, 26),
    Line("2", 758, 244, 18, 21),
    Line("GENERATED ON", 823, 245, 103, 18),
    Line("Designcenter 2606.1700 2027/01/01 21...", 1024, 244, 242, 21),
    Line("3", 758, 271, 18, 20),
    Line("WORK3_BULK_TEST", 821, 271, 123, 20),
    Line("draft value", 1024, 270, 69, 21),
    Line("4", 760, 298, 16, 17),
    Line("NX$CAM_TEMPLATE", 801, 294, 149, 23),
    Line("5", 758, 323, 19, 20),
    Line("CAM_PICTURE", 822, 323, 91, 20),
    Line("oper_facing_midpass_tooltip_b", 1024, 323, 184, 21),
    Line("6", 759, 348, 18, 21),
    Line("CAM_TEXT", 822, 348, 70, 21),
    Line("KEY:OPERATION_FACE_MILL_MIDPASS_.", 1025, 350, 239, 17),
    Line("7", 758, 373, 18, 21),
    Line("CAM_TOOLTIP", 822, 373, 92, 22),
    Line("KEY:FACE_MILL_MIDPASS_CONVEX_HU.", 1025, 376, 238, 18),
    Line("OK", 1168, 667, 32, 25),
    Line("Apply", 1233, 665, 48, 30),
    Line("Cancel", 1305, 668, 48, 23),
]

EXPRESSION_LINES = [
    Line("Expression Formula", 1274, 270, 136, 21),
    Line("Value", 1293, 296, 41, 16),
    Line("WORK3_BULK_TEST (p4)", 1279, 327, 144, 15),
    Line("\"bulk edited\"", 1433, 326, 80, 18),
    Line("OK", 1383, 370, 21, 15),
    Line("Apply", 1446, 369, 38, 19),
    Line("Cancel", 1517, 369, 42, 17),
]


class ParseTests(unittest.TestCase):
    def test_attribute_rows_traditional(self):
        rows = parse_attribute_rows(TRADITIONAL_LINES, 730)
        categories = [r.title for r in rows if r.kind == "category"]
        self.assertEqual(categories, ["<No Category>", "NX$CAM_TEMPLATE"])
        attributes = [r for r in rows if r.kind == "attribute"]
        self.assertEqual([r.title for r in attributes],
                         ["GENERATED ON", "CAM_PICTURE", "CAM_TEXT", "CAM_TOOLTIP"])
        self.assertEqual(attributes[0].category, "<No Category>")
        self.assertEqual(attributes[0].value, "Designcenter 260...")
        self.assertEqual(attributes[0].data_type, "String")
        self.assertEqual(attributes[1].category, "NX$CAM_TEMPLATE")
        self.assertEqual(attributes[2].value, "KEY:OPERATION_...")

    def test_bulk_rows(self):
        rows = parse_bulk_rows(BULK_LINES, 730)
        self.assertEqual([r.title for r in rows],
                         ["<No Category>", "GENERATED ON", "WORK3_BULK_TEST",
                          "NX$CAM_TEMPLATE", "CAM_PICTURE", "CAM_TEXT", "CAM_TOOLTIP"])
        attrs = [r for r in rows if r.kind == "attribute"]
        self.assertEqual(attrs[1].title, "WORK3_BULK_TEST")
        self.assertEqual(attrs[1].value, "draft value")
        self.assertEqual(attrs[1].category, "<No Category>")
        self.assertEqual(attrs[2].category, "NX$CAM_TEMPLATE")
        self.assertEqual(attrs[0].value, "Designcenter 2606.1700 2027/01/01 21...")

    def test_general(self):
        parsed = parse_general(GENERAL_LINES, 730)
        self.assertEqual(parsed["name"], "FACE_MILL_MIDPASS")
        self.assertTrue(parsed["information"])

    def test_expression_dialog(self):
        parsed = parse_expression_dialog(EXPRESSION_LINES, 1268)
        self.assertEqual(parsed["attribute"], "WORK3_BULK_TEST (p4)")
        self.assertEqual(parsed["expression"], '"bulk edited"')


class ObjectTests(unittest.TestCase):
    def make(self, lines=TRADITIONAL_LINES, **kwargs):
        op = FakeOp(lines)
        win = Win(**kwargs)
        return op, OperationPropertiesDialog(op, win)

    def test_active_tabs_and_switch(self):
        op, dlg = self.make()
        self.assertEqual(dlg.active_tab(), "Attributes")
        dlg.show_general()
        self.assertIn(("click", 845, 48, "left", 1), op.actions)
        op2, dlg2 = self.make(GENERAL_LINES)
        self.assertEqual(dlg2.active_tab(), "General")
        self.assertEqual(dlg2.general.name(), "FACE_MILL_MIDPASS")

    def test_add_attribute_sequence(self):
        op, dlg = self.make()
        dlg.traditional.add_attribute("WORK3_BULK_TEST", "manual value")
        types = [a[1] for a in op.actions if a[0] == "type"]
        self.assertEqual(types, ["WORK3_BULK_TEST", "manual value"])
        self.assertIn(("click", 1254, 622, "left", 1), op.actions)
        self.assertIn(("click", 1393, 789, "left", 1), op.actions)

    def test_select_and_edit_value(self):
        op, dlg = self.make()
        dlg.traditional.edit_value("GENERATED ON", "Designcenter 2606.1701")
        self.assertIn(("type", "Designcenter 2606.1701"), op.actions)
        self.assertIn(("click", 1393, 789, "left", 1), op.actions)
        # Row selection happened on the attribute title.
        self.assertIn(("click", 845, 260, "left", 1), op.actions)

    def test_filter_and_managed_only_clicks(self):
        op, dlg = self.make()
        dlg.traditional.set_filter("Unset")
        self.assertIn(("click", 876, 172, "left", 1), op.actions)
        dlg.traditional.set_filter("Required")
        self.assertIn(("click", 808, 172, "left", 1), op.actions)
        dlg.traditional.set_managed_only(True)
        self.assertIn(("click", 761, 196, "left", 1), op.actions)
        self.assertTrue(dlg.traditional.managed_only)

    def test_sort_and_toolbar_clicks(self):
        op, dlg = self.make()
        dlg.traditional.sort_toggle()
        self.assertIn(("click", 791, 221, "left", 1), op.actions)
        dlg.traditional.delete("GENERATED ON")
        self.assertIn(("click", 1388, 622, "left", 1), op.actions)

    def test_interaction_method_set_bulk(self):
        op, dlg = self.make()
        op._lines.append(Line("Bulk Edit", 1290, 150, 62, 21))
        dlg.interaction_method.set("Bulk Edit")
        self.assertIn(("click", 1321, 160, "left", 1), op.actions)

    def test_bulk_edit_value(self):
        op, dlg = self.make(BULK_LINES, rect=Rect(730, 0, 649, 703))
        result = dlg.bulk.edit_value("WORK3_BULK_TEST", "bulk edited")
        self.assertEqual(result["value"], "bulk edited")
        self.assertIn(("type", "bulk edited"), op.actions)
        self.assertIn(("click", 1120, 281, "left", 2), op.actions)
        self.assertEqual(dlg.bulk.table_display.value(), "Attributes in Rows")

    def test_bulk_expression_set(self):
        op, dlg = self.make(BULK_LINES, rect=Rect(730, 0, 649, 703))
        expr_op = FakeOp(EXPRESSION_LINES)
        expr = ExpressionFormulaDialog(expr_op, Win("Expression Formula",
                                               Rect(1268, 268, 318, 131), handle=201))
        expr.set('"formula result"')
        expr.ok()
        self.assertIn(("type", '"formula result"'), expr_op.actions)
        self.assertIn(("click", 1393, 377, "left", 1), expr_op.actions)

    def test_bulk_clear_and_export_clicks(self):
        op, dlg = self.make(BULK_LINES, rect=Rect(730, 0, 649, 703))
        dlg.bulk.clear_contents("WORK3_BULK_TEST")
        self.assertIn(("click", 1306, 622, "left", 1), op.actions)
        dlg.bulk.export_to_spreadsheet()
        self.assertIn(("click", 1341, 622, "left", 1), op.actions)

    def test_general_set_name(self):
        op, dlg = self.make(GENERAL_LINES)
        dlg.general.set_name("FACE_MILL_WORK3")
        self.assertIn(("type", "FACE_MILL_WORK3"), op.actions)
        self.assertIn(("click", 950, 120, "left", 1), op.actions)

    def test_footer_and_options_clicks(self):
        op, dlg = self.make()
        dlg.apply()
        self.assertIn(("click", 1307, 887, "left", 1), op.actions)
        dlg.options.close()
        self.assertIn(("click", 1403, 12, "left", 1), op.actions)

    def test_rows_use_bulk_or_traditional(self):
        op, dlg = self.make()
        self.assertEqual(dlg.rows()[0].title, "<No Category>")
        op2, dlg2 = self.make(BULK_LINES, rect=Rect(730, 0, 649, 703))
        self.assertEqual(dlg2.rows()[2].title, "WORK3_BULK_TEST")


if __name__ == "__main__":
    unittest.main()
