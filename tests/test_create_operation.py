from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.create_operation import (  # noqa: E402
    CREATE_OPERATION_SUBTYPE_IDS,
    CREATE_OPERATION_SUBTYPES,
    CREATE_OPERATION_TYPES,
    CreateOperationDialog,
    CreateOperationFollowUp,
    open_create_operation,
)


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
    def __init__(self, x=1230, y=0, width=386, height=644):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Create Operation", rect=None):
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

    def focus(self):
        self.actions.append(("focus",))

    def move(self, x, y):
        self.actions.append(("move", int(x), int(y)))


CO_LINES = [
    Line("Create Operation", 1252, 3, 122, 20),
    Line("Type", 1256, 31, 39, 20),
    Line("mill_planar", 1246, 62, 70, 20),
    Line("Operation Subtype", 1256, 98, 133, 19),
    Line("Location", 1257, 315, 62, 14),
    Line("Program", 1241, 345, 58, 19),
    Line("NC_PROGRAM", 1465, 346, 91, 16),
    Line("Tool", 1242, 371, 32, 18),
    Line("NONE", 1464, 372, 44, 17),
    Line("Geometry", 1242, 399, 62, 19),
    Line("MCS_LOCAL", 1465, 399, 75, 16),
    Line("Method", 1242, 426, 51, 16),
    Line("METHOD", 1465, 426, 59, 16),
    Line("Name", 1255, 462, 46, 17),
    Line("System Name", 1243, 491, 85, 18),
    Line("FACE_MILL_MIDPASS", 1248, 518, 136, 16),
    Line("User-defined Name", 1243, 542, 120, 17),
    Line("Face Mill Midpass 1", 1248, 570, 136, 16),
    Line("OK", 1408, 611, 26, 19),
    Line("Apply", 1473, 611, 41, 21),
    Line("Cancel", 1544, 612, 43, 17),
]

PROGRAM_OPEN = CO_LINES + [
    Line("NC_PROGRAM", 1464, 368, 92, 17),
    Line("NONE", 1461, 385, 47, 21),
    Line("PROGRAM", 1463, 406, 68, 17),
]

TOOL_OPEN = CO_LINES + [
    Line("NONE", 1462, 395, 45, 18),
    Line("MILL (Milling Tool-5 Parameters)", 1460, 412, 199, 21),
    Line("Browse...", 1463, 434, 59, 17),
]


class TestCreateOperation(unittest.TestCase):
    def make(self, lines=CO_LINES):
        op = FakeOp(lines)
        win = Win()
        return CreateOperationDialog(op, win), op

    def test_exports_and_operator_method(self):
        import nxoperator
        from nxoperator import NXOperator

        for name in ("CreateOperationDialog", "CreateOperationType", "CreateOperationChoice",
                     "CreateOperationSubtype", "CreateOperationName", "CreateOperationFooter",
                     "CreateOperationFollowUp", "open_create_operation"):
            self.assertTrue(hasattr(nxoperator, name), name)
        self.assertTrue(callable(open_create_operation))
        self.assertTrue(callable(getattr(NXOperator, "open_create_operation")))

    def test_tables(self):
        self.assertEqual(len(CREATE_OPERATION_TYPES), 16)
        self.assertEqual(sum(len(v) for v in CREATE_OPERATION_SUBTYPES.values()), 183)
        self.assertEqual(CREATE_OPERATION_SUBTYPES["mill_planar"][0], "Face Mill Midpass")
        self.assertEqual(CREATE_OPERATION_SUBTYPES["hole_making"][0], "Spot Drilling")
        self.assertEqual(CREATE_OPERATION_SUBTYPES["robot"], ("Robot Generic Motion",))
        self.assertEqual(CREATE_OPERATION_SUBTYPE_IDS["mill_planar"][0], "FACE_MILL_MIDPASS_1")
        self.assertEqual(CREATE_OPERATION_SUBTYPE_IDS["hole_making"][0], "SPOT_DRILLING")
        self.assertEqual(len(CREATE_OPERATION_SUBTYPES["mill_contour"]), 21)
        self.assertEqual(len(CREATE_OPERATION_SUBTYPES["inspection"]), 22)

    def test_type_value_options_and_match(self):
        dlg, op = self.make()
        self.assertEqual(dlg.type.value(), "mill_planar")
        opts = dlg.type.options()
        self.assertEqual(opts[:2], ["mill_planar", "hole_making"])
        self.assertEqual(opts[-1], "Browse ...")
        self.assertEqual(len(opts), 17)
        self.assertEqual(dlg.type._match('camtset"new'), "cam_test_new")
        self.assertEqual(dlg.type._match("Browse .."), "Browse ...")

    def test_values(self):
        dlg, op = self.make()
        self.assertEqual(dlg.values()["type"], "mill_planar")
        self.assertEqual(dlg.program.value(), "NC_PROGRAM")
        self.assertEqual(dlg.tool.value(), "NONE")
        self.assertEqual(dlg.geometry.value(), "MCS_LOCAL")
        self.assertEqual(dlg.method.value(), "METHOD")
        self.assertEqual(dlg.name.system.value(), "FACE_MILL_MIDPASS")
        self.assertEqual(dlg.name.user_defined.value(), "Face Mill Midpass 1")

    def test_subtype_points(self):
        dlg, op = self.make()
        self.assertEqual(dlg.subtype._point("mill_planar", 0), (1286, 154))
        self.assertEqual(dlg.subtype._point("mill_planar", 5), (1561, 154))
        self.assertEqual(dlg.subtype._point("mill_planar", 6), (1286, 210))
        self.assertEqual(dlg.subtype._point("robot", 0), (1396, 154))
        self.assertEqual(dlg.subtype._point("cam_test_new", 0), (1341, 154))
        self.assertEqual(dlg.subtype._point("generic_motion", 0), (1286, 154))

    def test_subtype_available_and_select(self):
        dlg, op = self.make()
        self.assertEqual(len(dlg.subtype.available()), 17)
        self.assertEqual(dlg.subtype.available()[0], "Face Mill Midpass")
        dlg.subtype.select("Pocketing")
        self.assertIn(("click", 1561, 154), op.actions)
        op.actions.clear()
        dlg.subtype.select("PLANAR_TEXT")
        self.assertIn(("click", 1286 + 55 * 2, 210 + 56), op.actions)

    def test_choice_options_and_select(self):
        dlg, op = self.make(PROGRAM_OPEN)
        self.assertIn("PROGRAM", dlg.program.options_())
        self.assertIn("NONE", dlg.program.options_())
        op.actions.clear()
        dlg.program.select("PROGRAM")
        # first open click then the item click at the PROGRAM row
        clicks = [a for a in op.actions if a[0] == "click"]
        self.assertTrue(any(a[2] == 414 for a in clicks), clicks)

    def test_tool_options_and_browse(self):
        dlg, op = self.make(TOOL_OPEN)
        opts = dlg.tool.options_()
        self.assertIn("MILL (Milling Tool-5 Parameters)", opts)
        self.assertNotIn("Browse...", opts)
        with patch("nxoperator.create_operation.windows", return_value=[Win("Tool Selection")]):
            win = dlg.tool.browse(settle=1.0)
        self.assertIsNotNone(win)
        self.assertEqual(win.title, "Tool Selection")

    def test_name_field_set(self):
        dlg, op = self.make()
        dlg.name.system.set("QA_OP_10")
        typed = [a for a in op.actions if a[0] == "type"]
        self.assertEqual(typed, [("type", "QA_OP_10")])
        keys = [a[1] for a in op.actions if a[0] == "key"]
        self.assertEqual(keys, ["home", "shift+end", "delete", "tab"])

    def test_footer_and_follow_up(self):
        dlg, op = self.make()
        dlg.footer.apply()
        self.assertIn(("click", 1493, 621), op.actions)
        dlg.footer.cancel()
        op.actions.clear()
        follow = CreateOperationFollowUp(op, Win("Face Mill Midpass - [QA_OP_10]"))
        self.assertEqual(follow.title, "Face Mill Midpass - [QA_OP_10]")
        follow.cancel()
        self.assertTrue(any(a[0] == "click" for a in op.actions))


if __name__ == "__main__":
    unittest.main()
