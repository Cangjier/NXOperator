from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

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
    def __init__(self, x=1230, y=0, width=322, height=694):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Tool Path Report", rect=None, handle=101):
        self.title = title
        self.rect = rect or Rect()
        self.process = "ugraf.exe"
        self.handle = handle

    def focus(self):
        return True


class FakeOp:
    def __init__(self, lines, shot_rgb=b""):
        self._lines = list(lines)
        self.actions = []
        self.shot_rgb = shot_rgb

    def ocr(self, **kwargs):
        return list(self._lines)

    def click(self, x, y, **kwargs):
        self.actions.append(("click", int(x), int(y)))

    def double_click(self, x, y, **kwargs):
        self.actions.append(("double_click", int(x), int(y)))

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

    def screenshot(self, region=None, **kwargs):
        return SimpleNamespace(rgb=self.shot_rgb, region=region)


# Observed NX 2606 Tool Path Report dialog (1832x1026, x=1230, width 322),
# records tree expanded to Level-1.
REPORT_LINES = [
    Line("Tool Path Report", 1232, 0, 144, 23),
    Line("x", 1522, 1, 26, 21),
    Line("Report View", 1244, 33, 107, 23),
    Line("Show Findings", 1245, 68, 91, 21),
    Line("Reset Report", 1244, 101, 86, 23),
    Line("Tool Path Records", 1246, 145, 145, 17),
    Line("Name / Index", 1252, 175, 90, 20),
    Line("CL", 1379, 176, 18, 20),
    Line("LEVEL", 0, 0, 1, 1),  # ignored (outside the dialog)
]

TREE_LINES = [
    Line("+PROGRAM", 1252, 195, 103, 20),
    Line("FACE_MI...", 1271, 213, 100, 23),
    Line("Start", 1291, 235, 68, 21),
    Line("+Level-1", 1291, 255, 79, 21),
]

RECORD_LINES = [
    Line("Level-1", 1291, 194, 80, 21),
    Line("7", 1327, 217, 12, 15),
    Line("GOTO/X-31.820,Y-0.00..", 1377, 216, 139, 17),
    Line("10", 1324, 276, 25, 20),
    Line("CIRCLE/CX-15.910,CY1..", 1375, 273, 142, 23),
    Line("12", 1325, 296, 24, 20),
    Line("GOTO/X29.780,Y29.78..", 1377, 297, 139, 17),
]

SETTINGS_LINES = [
    Line("Select Path Segment", 1246, 431, 125, 20),
    Line("Selection Shift", 1245, 472, 118, 17),
    Line("Selection Shift", 1244, 499, 91, 20),
    Line("Settings", 1243, 543, 79, 22),
    Line("Non-motion Events", 1248, 573, 134, 20),
    Line("Display", 1243, 597, 53, 25),
    Line("Operation", 1396, 598, 67, 21),
    Line("OK", 1416, 660, 27, 20),
    Line("Cancel", 1478, 661, 46, 18),
]

SWEEP_LINES = [
    Line("Tool Sweep", 1244, 542, 101, 24),
    Line("Create Tool Sweep", 1244, 578, 118, 22),
    Line("Intersect with Part", 1246, 614, 110, 17),
    Line("Sweep Tool and Holder", 1249, 641, 160, 20),
]

GEAR_LINES = [
    Line("Dialog Options", 1242, 39, 110, 20),
    Line("Save Favorite", 1261, 83, 100, 20),
    Line("Save Favorite As...", 1258, 107, 130, 20),
    Line("Collapse Dialog", 1258, 139, 110, 20),
    Line("Help", 1254, 170, 40, 20),
]

STATUS_LINES = [
    Line("Feed Rate= 250.000, XM= 29.780, YM= 29.780, ZM= 30.000, i= 0.000, j= 0.000, k= 1.000", 887, 959, 482, 19),
]


class ToolPathReportObjectTests(unittest.TestCase):
    def setUp(self):
        self._windows = patch("nxoperator.tool_path_report.windows", return_value=[])
        self._windows.start()

    def tearDown(self):
        self._windows.stop()

    def make(self, lines, *, height=694, shot_rgb=b""):
        from nxoperator.tool_path_report import ToolPathReportDialog

        op = FakeOp(lines, shot_rgb=shot_rgb)
        return op, ToolPathReportDialog(op, Win(rect=Rect(height=height)))

    def test_exports_and_operator_method(self):
        from nxoperator import (  # noqa: F401
            TOOL_PATH_REPORT_DISPLAY_OPTIONS,
            TOOL_PATH_REPORT_GEAR_ITEMS,
            TOOL_PATH_REPORT_SWEEP_ITEMS,
            ToolPathReportDialog,
            open_tool_path_report,
        )
        from nxoperator import NXOperator

        self.assertEqual(TOOL_PATH_REPORT_DISPLAY_OPTIONS, ("Operation", "Folder", "Selected Only"))
        self.assertIn("Dialog Options", TOOL_PATH_REPORT_GEAR_ITEMS)
        self.assertIn("Create Tool Sweep", TOOL_PATH_REPORT_SWEEP_ITEMS)
        self.assertTrue(hasattr(NXOperator, "open_tool_path_report"))
        self.assertTrue(callable(open_tool_path_report))

    def test_lines_are_filtered_to_dialog(self):
        op, dlg = self.make(REPORT_LINES)
        texts = [line.text for line in dlg.lines()]
        self.assertIn("Show Findings", texts)
        self.assertNotIn("LEVEL", texts)

    def test_expand_program_and_toggle_tree(self):
        op, dlg = self.make(REPORT_LINES + TREE_LINES)
        dlg.records.expand("PROGRAM")
        self.assertIn(("click", 1260, 203), op.actions)
        self.assertIn("+PROGRAM", dlg.records.texts())
        self.assertIn("+Level-1", dlg.records.texts())
        # a row without '+' is expanded through a double click on the row text
        dlg.records.expand("FACE_MI")
        self.assertIn(("double_click", 1311, 221), op.actions)

    def test_parse_records(self):
        op, dlg = self.make(REPORT_LINES + TREE_LINES + RECORD_LINES)
        rows = dlg.records.rows()
        self.assertEqual([r.index for r in rows], ["7", "10", "12"])
        self.assertEqual(rows[0].cl, "GOTO/X-31.820,Y-0.00..")
        self.assertIn("CIRCLE", rows[1].cl)
        self.assertEqual(dlg.records.record("12").cl, "GOTO/X29.780,Y29.78..")

    def test_select_record_and_select_text(self):
        op, dlg = self.make(REPORT_LINES + RECORD_LINES)
        rec = dlg.records.select_record("12")
        self.assertEqual(rec.index, "12")
        self.assertIn(("click", 1400, 305), op.actions)  # rect.x+170 (CL cell), row y+9
        r = dlg.records.select("GOTO")
        self.assertIsNone(r)
        self.assertTrue(any(a[0] == "click" for a in op.actions))

    def test_select_missing_record_raises(self):
        op, dlg = self.make(REPORT_LINES + RECORD_LINES)
        with self.assertRaises(LookupError):
            dlg.records.select_record("99")

    def test_selection_shift_buttons(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES + STATUS_LINES)
        dlg.selection_shift.up(timeout=0.15)
        dlg.selection_shift.down(timeout=0.15)
        clicks = [a for a in op.actions if a[0] == "click"]
        self.assertEqual(clicks[0], ("click", 1483, 517))
        self.assertEqual(clicks[1], ("click", 1518, 517))

    def test_selection_shift_returns_new_status(self):
        from nxoperator.tool_path_report import ToolPathReportDialog

        class MovingOp(FakeOp):
            def click(self, x, y, **kwargs):
                super().click(x, y, **kwargs)
                if (int(x), int(y)) == (1483, 517):
                    self._lines = [
                        Line("Feed Rate= 250.000, XM= 0.000, YM= 0.000, ZM= 30.000, i= 0.000, j= 0.000, k= 1.000", 887, 959, 482, 19)
                    ]

        op = MovingOp(REPORT_LINES + SETTINGS_LINES + STATUS_LINES)
        dlg = ToolPathReportDialog(op, Win(rect=Rect()))
        st = dlg.selection_shift.up(timeout=2.0)
        self.assertEqual(st["XM"], 0.0)
        self.assertEqual(st["YM"], 0.0)
        self.assertEqual(st["ZM"], 30.0)

    def test_select_path_segment_arm_pick_disarm(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES + STATUS_LINES)
        dlg.selection.arm()
        self.assertIn(("click", 1520, 443), op.actions)   # icon at rect.x+290, row y+12
        op.actions.clear()
        dlg.selection.pick(660, 397)
        self.assertIn(("click", 660, 397), op.actions)
        op.actions.clear()
        dlg.selection.disarm()
        self.assertIn(("click", 1520, 443), op.actions)

    def test_select_path_segment_pick_and_status(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES + STATUS_LINES)
        st = dlg.selection.pick_and_status(660, 397, timeout=0.4)
        self.assertEqual(st["Feed Rate"], 250.0)
        clicks = [a for a in op.actions if a[0] == "click"]
        self.assertEqual(clicks[0], ("click", 1520, 443))
        self.assertEqual(clicks[1], ("click", 660, 397))

    def test_display_value(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES)
        self.assertEqual(dlg.settings.display.value(), "Operation")

    def test_display_set_selects_option_line(self):
        lines = REPORT_LINES + SETTINGS_LINES + [
            Line("Operation", 1393, 621, 68, 21),
            Line("Folder", 1392, 639, 47, 22),
            Line("Selected Only", 1392, 658, 90, 24),
        ]
        op, dlg = self.make(lines)
        dlg.settings.display.set("Selected Only")
        self.assertIn(("click", 1520, 607), op.actions)   # dropdown arrow
        # clicked the option row centre (1392+45, 658+12)
        self.assertIn(("click", 1437, 670), op.actions)

    def test_non_motion_checkbox_pixel_probe(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES, shot_rgb=b"\x20\x20\x20" * 10)
        self.assertTrue(dlg.settings.non_motion_events.is_checked())
        op2, dlg2 = self.make(REPORT_LINES + SETTINGS_LINES, shot_rgb=b"\xff\xff\xff" * 10)
        self.assertFalse(dlg2.settings.non_motion_events.is_checked())
        before = dlg2.settings.non_motion_events.set(True, settle=0.05, attempts=1)
        self.assertFalse(before)
        self.assertIn(("click", 1257, 584), op2.actions)  # rect.x+27, label y+11
        # set(True) when already ticked must not click again
        op.actions.clear()
        self.assertTrue(dlg.settings.non_motion_events.set(True, settle=0.05, attempts=1))
        self.assertEqual([a for a in op.actions if a[0] == "click"], [])

    def test_non_motion_checkbox_retries_on_caption(self):
        from nxoperator.tool_path_report import ToolPathReportDialog

        class ToggleOp(FakeOp):
            def __init__(self, lines):
                super().__init__(lines, shot_rgb=b"\xff\xff\xff" * 10)
                self.clicks = 0

            def click(self, x, y, **kwargs):
                super().click(x, y, **kwargs)
                self.clicks += 1
                if self.clicks >= 2:
                    self.shot_rgb = b"\x20\x20\x20" * 10

        op = ToggleOp(REPORT_LINES + SETTINGS_LINES)
        dlg = ToolPathReportDialog(op, Win(rect=Rect()))
        before = dlg.settings.non_motion_events.set(True, settle=0.05, attempts=3)
        self.assertFalse(before)
        self.assertTrue(dlg.settings.non_motion_events.is_checked())
        clicks = [a for a in op.actions if a[0] == "click"]
        self.assertEqual(clicks[0], ("click", 1257, 584))
        self.assertEqual(clicks[1], ("click", 1290, 583))

    def test_show_findings_and_reset_clicks(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES)
        self.assertFalse(dlg.report_view.show_findings(timeout=0.15))
        self.assertIn(("click", 1512, 78), op.actions)
        op.actions.clear()
        self.assertFalse(dlg.report_view.reset(timeout=0.15))
        self.assertIn(("click", 1512, 111), op.actions)

    def test_reset_waits_for_rebuilt_tree(self):
        lines = REPORT_LINES + SETTINGS_LINES + [
            Line("PROGRAM", 1252, 195, 103, 20),
            Line("Face_MI...", 1271, 213, 100, 23),
        ]
        op, dlg = self.make(lines)
        self.assertTrue(dlg.report_view.reset(timeout=0.3))
        self.assertIn(("click", 1512, 111), op.actions)

    def test_show_findings_detects_tool_sweep_group(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES + SWEEP_LINES)
        self.assertTrue(dlg.report_view.show_findings(timeout=0.3))

    def test_tool_sweep_detection_and_expand(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES)
        self.assertFalse(dlg.tool_sweep.is_present())
        op2, dlg2 = self.make(REPORT_LINES + [Line("Tool Sweep", 1244, 542, 101, 24)])
        self.assertTrue(dlg2.tool_sweep.is_present())
        self.assertFalse(dlg2.tool_sweep.is_expanded())
        self.assertFalse(dlg2.tool_sweep.expand(timeout=0.15))
        self.assertIn(("click", 1256, 552), op2.actions)
        op3, dlg3 = self.make(REPORT_LINES + SWEEP_LINES)
        self.assertTrue(dlg3.tool_sweep.is_expanded())
        self.assertEqual(
            dlg3.tool_sweep.items(),
            ["Create Tool Sweep", "Intersect with Part", "Sweep Tool and Holder"],
        )

    def test_gear_menu_items_and_help_close(self):
        op, dlg = self.make(REPORT_LINES + GEAR_LINES)
        items = dlg.gear.open_menu()
        self.assertEqual(
            items,
            ["Dialog Options", "Save Favorite", "Save Favorite As...",
             "Collapse Dialog", "Help"],
        )
        self.assertIn(("click", 1242, 12), op.actions)
        dlg.gear.help()
        self.assertIn(("click", 1513, 11), op.actions)
        dlg.gear.close()
        self.assertIn(("click", 1536, 11), op.actions)

    def test_ok_cancel_coordinates_follow_height(self):
        op, dlg = self.make(REPORT_LINES + SETTINGS_LINES, height=721)
        dlg.ok()
        self.assertIn(("click", 1429, 697), op.actions)   # rect.x+199, height-24
        dlg.cancel()
        self.assertIn(("click", 1502, 697), op.actions)   # rect.x+272, height-24

    def test_status_parsing(self):
        op, dlg = self.make(REPORT_LINES + STATUS_LINES)
        parsed = dlg.status()
        self.assertEqual(parsed["Feed Rate"], 250.0)
        self.assertEqual(parsed["XM"], 29.78)
        self.assertEqual(parsed["k"], 1.0)
        self.assertIn("Feed Rate= 250.000", dlg.status_text())


if __name__ == "__main__":
    unittest.main()

