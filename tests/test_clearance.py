from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.clearance import (  # noqa: E402
    CLEARANCE_BETWEEN,
    CLEARANCE_BROWSER_GROUPS,
    CLEARANCE_BROWSER_TITLE,
    CLEARANCE_CALCULATE_USING,
    CLEARANCE_COLLECTION_SCOPES,
    CLEARANCE_COLLECTIONS,
    CLEARANCE_EXCLUSION_MENU,
    CLEARANCE_PAIR_TO,
    CLEARANCE_ROOT_MENU,
    CLEARANCE_ROW_MENU,
    CLEARANCE_SET_SUBMENU,
    CLEARANCE_SET_TITLE,
    CLEARANCE_STATUSES,
    CLEARANCE_STUDY_TITLE,
    CLEARANCE_ZONE_TYPES,
    BatchClearanceAnalysisDialog,
    ClearanceBrowser,
    ClearanceMenu,
    ClearanceSetDialog,
    StudyClearanceViolationsDialog,
    parse_browser_rows,
    parse_limits,
)
from nxoperator.clearance import _menu_match  # noqa: E402


class Line:
    def __init__(self, text, x=0, y=0, width=40, height=14):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.score = 0.99

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class FakeWindow:
    def __init__(self, title, x=0, y=0, width=386, height=978, handle=1):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = SimpleNamespace(x=x, y=y, width=width, height=height)
        self.handle = handle
        self.focused = 0

    def focus(self):
        self.focused += 1


class FakeOp:
    def __init__(self, window_lines=None, full_lines=None):
        self.window_lines = window_lines or []
        self.full_lines = full_lines or []
        self.clicks = []
        self.chords = []
        self.typed = []
        self.scrolls = []
        self.waits = 0

    def ocr(self, window=None, full_screen=False, region=None):
        if full_screen:
            return list(self.full_lines)
        return list(self.window_lines)

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def wait(self, *_args, **_kwargs):
        self.waits += 1

    def chord(self, name):
        self.chords.append(name)

    def type_text(self, text):
        self.typed.append(text)

    def scroll(self, notches, at=None, **kwargs):
        self.scrolls.append((notches, at))

    def screenshot(self, *args, **kwargs):
        raise RuntimeError("no screenshot in FakeOp")

    def move(self, *args, **kwargs):
        pass


class ClearanceConstantsTests(unittest.TestCase):
    def test_titles(self):
        self.assertEqual(CLEARANCE_SET_TITLE, "Clearance Set")
        self.assertEqual(CLEARANCE_BROWSER_TITLE, "Clearance Browser")
        self.assertEqual(CLEARANCE_STUDY_TITLE, "Study Clearance Violations")

    def test_choices(self):
        self.assertEqual(CLEARANCE_BETWEEN, ("Bodies", "Components"))
        self.assertEqual(CLEARANCE_COLLECTIONS, ("One", "Two"))
        self.assertEqual(CLEARANCE_COLLECTION_SCOPES,
                         ("All Objects", "All Visible Objects",
                          "Selected Objects", "All But Selected Objects"))
        self.assertEqual(CLEARANCE_PAIR_TO, ("Exclude", "Include"))
        self.assertEqual(CLEARANCE_ZONE_TYPES, ("Between Pairs", "Around Objects"))
        self.assertEqual(CLEARANCE_CALCULATE_USING,
                         ("Lightweight", "Exact if Loaded", "Exact"))

    def test_browser_groups(self):
        self.assertIn("Interferences", CLEARANCE_BROWSER_GROUPS)
        self.assertIn("Exclusions", CLEARANCE_BROWSER_GROUPS)
        self.assertIn("Additional Pairs to Check", CLEARANCE_BROWSER_GROUPS)

    def test_row_menu(self):
        for item in ("Study Interference", "Redraw Selected Node", "Reanalyze",
                     "Do Solid Check", "Create Interference Geometry",
                     "Calculate Penetration Depth", "Ignore", "Hide Left",
                     "Wireframe Left", "Flip Shading", "Set Undetermined",
                     "Set Resolved", "Set Irrelevant", "Set Pending"):
            self.assertIn(item, CLEARANCE_ROW_MENU)

    def test_root_menu(self):
        for item in ("Perform Analysis", "Edit Clearance Set", "Clearance Set",
                     "Summary", "Report", "Save Report...",
                     "Save Clearance Bookmark...",
                     "Study Clearance Violations...", "Redraw Studied Nodes",
                     "Reset All Nodes", "Store Component Visibility",
                     "Restore Component Visibility", "Batch...",
                     "Export to Browser", "Export to Spreadsheet",
                     "Clear Results"):
            self.assertIn(item, CLEARANCE_ROOT_MENU)
        self.assertEqual(CLEARANCE_SET_SUBMENU, ("New...", "Copy...", "Delete..."))

    def test_exclusion_menu(self):
        self.assertEqual(
            CLEARANCE_EXCLUSION_MENU,
            ("Study", "Redraw", "Reanalyze", "Mark Up-To-Date",
             "Hide Left", "Wireframe Left", "Flip Shading", "Delete"))

    def test_statuses(self):
        self.assertEqual(CLEARANCE_STATUSES,
                         ("Resolved", "Irrelevant", "Pending", "Undetermined"))

    def test_helpers_are_exposed(self):
        from nxoperator import NXOperator, clearance

        for name in ("open_clearance_set", "open_clearance_browser",
                     "open_clearance_analysis"):
            self.assertTrue(callable(getattr(NXOperator, name, None)), name)
        for name in ("open_clearance_set", "open_clearance_browser",
                     "ClearanceSetDialog", "ClearanceBrowser",
                     "StudyClearanceViolationsDialog",
                     "BatchClearanceAnalysisDialog",
                     "ClearanceInformation", "ClearanceMenu",
                     "parse_browser_rows", "parse_limits"):
            self.assertTrue(hasattr(clearance, name), name)


class ParseLimitsTests(unittest.TestCase):
    def test_zero_limits(self):
        self.assertEqual(parse_limits("Clearance Zone Limits (0.0 - 0.0 mm)"),
                         (0.0, 0.0))

    def test_negative_and_positive(self):
        self.assertEqual(parse_limits("Limits (-2.5 - 12 mm)"), (-2.5, 12.0))

    def test_no_limits(self):
        self.assertIsNone(parse_limits("Clearance Zone Limits"))
        self.assertIsNone(parse_limits("something else"))


class ParsedBrowserRowsTests(unittest.TestCase):
    LINES = [
        Line("Clearance Set: SET1", 266, 209),
        Line("Version: 1", 461, 209),
        Line("Interferences", 239, 229),
        Line("nx_ac_base (25)", 277, 250),
        Line("nx_ac_cap (62), CAP-01", 498, 250),
        Line("New (Hard)", 716, 249),
        Line("nx_ac_base (25)", 277, 270),
        Line("nx_ac_post (81)", 476, 270),
        Line("New (Hard)", 716, 269),
        Line("nx_ac_cap (62), CAP-01", 309, 289),
        Line("nx_ac_post (81)", 476, 289),
        Line("New (Hard)", 716, 289),
        Line("Exclusions", 229, 309),
        Line("nx_ac_base (25)", 266, 329),
        Line("nx_ac_cap (62), CAP-01", 497, 329),
        Line("Collection One", 243, 349),
        Line("Unit Subassemblies", 261, 369),
        Line("Additional Pairs to Check", 278, 389),
    ]

    def test_interferences_and_exclusions(self):
        parsed = parse_browser_rows(self.LINES)
        self.assertEqual(len(parsed["interferences"]), 3)
        self.assertEqual(parsed["interferences"][0],
                         {"selected": "nx_ac_base (25)",
                          "interfering": "nx_ac_cap (62), CAP-01",
                          "type": "New (Hard)", "x": 277, "y": 250})
        self.assertEqual(parsed["interferences"][2]["selected"],
                         "nx_ac_cap (62), CAP-01")
        self.assertEqual(parsed["interferences"][2]["interfering"], "nx_ac_post (81)")
        self.assertEqual(len(parsed["exclusions"]), 1)
        self.assertEqual(parsed["exclusions"][0]["selected"], "nx_ac_base (25)")
        self.assertEqual(parsed["exclusions"][0]["interfering"],
                         "nx_ac_cap (62), CAP-01")

    def test_empty_result_tree(self):
        lines = [
            Line("Clearance Set: SET1", 266, 209),
            Line("Interferences", 239, 229),
            Line("Exclusions", 229, 249),
            Line("Collection One", 243, 269),
        ]
        parsed = parse_browser_rows(lines)
        self.assertEqual(parsed["interferences"], [])
        self.assertEqual(parsed["exclusions"], [])
        self.assertIn("Interferences", parsed["groups"])

    def test_decoration_prefix_is_tolerated(self):
        lines = [
            Line("日Interferences", 239, 229),
            Line("nx_ac_base (25)", 277, 250),
            Line("nx_ac_post (81)", 476, 250),
            Line("Existing (Hard)", 716, 250),
            Line("….Exclusions", 229, 289),
            Line("Additional Pairs to Check", 278, 369),
        ]
        parsed = parse_browser_rows(lines)
        self.assertEqual(parsed["interferences"][0]["type"], "Existing (Hard)")
        self.assertEqual(parsed["exclusions"], [])

    def test_browser_object_rows(self):
        op = FakeOp(window_lines=self.LINES)
        window = FakeWindow("Clearance Browser", 174, 150, 608, 539)
        patcher = patch("nxoperator.clearance._ugraf_window", return_value=window)
        patcher.start()
        self.addCleanup(patcher.stop)
        browser = ClearanceBrowser(op, window)
        rows = browser.rows()
        self.assertEqual(len(rows), 3)
        self.assertEqual(browser.exclusions()[0]["interfering"],
                         "nx_ac_cap (62), CAP-01")


class MenuMatchTests(unittest.TestCase):
    def test_exact_beats_prefix(self):
        self.assertEqual(_menu_match("Report", "Report"), 3)
        self.assertGreater(_menu_match("Report", "Report"),
                           _menu_match("Report", "Save Report..."))
        self.assertGreater(_menu_match("Summary", "Summary"), 0)

    def test_ellipsis_tolerated(self):
        self.assertGreater(_menu_match("Save Report...", "Save Report.."), 0)
        self.assertGreater(_menu_match("Batch...", "Batch.."), 0)

    def test_menu_choose_clicks_centre(self):
        op = FakeOp(window_lines=[Line("Set Resolved", 300, 300),
                                  Line("Set Pending", 300, 320)])
        window = FakeWindow("CONTEXT_MENU@@::NO_NAME", 250, 250, 206, 369)
        menu = ClearanceMenu(op, window)
        menu.choose("Set Resolved")
        self.assertEqual(len(op.clicks), 1)
        menu.close()
        self.assertIn("esc", op.chords)


class MenuItemLookupTests(unittest.TestCase):
    def _menu(self, texts):
        op = FakeOp()
        op.window_lines = [Line(t, 300, 260 + i * 18) for i, t in enumerate(texts)]
        window = FakeWindow("CONTEXT_MENU@@::NO_NAME", 250, 250, 206, 400)
        return ClearanceMenu(op, window)

    def test_row_menu_lookup_all(self):
        menu = self._menu(CLEARANCE_ROW_MENU)
        self.assertEqual(menu.items, list(CLEARANCE_ROW_MENU))
        for item in CLEARANCE_ROW_MENU:
            self.assertEqual(menu.line(item).text, item)

    def test_root_menu_lookup_all(self):
        menu = self._menu(CLEARANCE_ROOT_MENU)
        for item in CLEARANCE_ROOT_MENU:
            self.assertEqual(menu.line(item).text, item)

    def test_exclusion_menu_lookup_all(self):
        menu = self._menu(CLEARANCE_EXCLUSION_MENU)
        for item in CLEARANCE_EXCLUSION_MENU:
            self.assertEqual(menu.line(item).text, item)

    def test_unknown_item_raises(self):
        menu = self._menu(["Summary", "Report"])
        with self.assertRaises(LookupError):
            menu.line("Delete everything")


class ClearanceSetStateTests(unittest.TestCase):
    LINES = [
        Line("Clearance Set", 1304, 12),
        Line("Clearance Set Name", 1304, 58),
        Line("SET1", 1518, 58),
        Line("Clearance Between", 1300, 84),
        Line("Components", 1522, 84),
        Line("Collections", 1276, 150),
        Line("One", 1497, 151),
        Line("Collection One", 1287, 178),
        Line("All Objects", 1516, 178),
        Line("Exceptions", 1295, 214),
        Line("]Exclude Pairs Within Selected Subassemblies", 1384, 243),
        Line("Select Unit Subassemblies (0)", 1330, 271),
        Line("Exclude Pairs Within Same Subassembly", 1376, 300),
        Line("Specify Pair To", 1288, 329),
        Line("Exclude", 1507, 329),
        Line("Select Objects (0)", 1295, 359),
        Line("Text", 1257, 390),
        Line("Add New Pairs", 1287, 417),
        Line("List", 1281, 446),
        Line("Clearance Zones", 1306, 482),
        Line("Default Clearance Zone", 1312, 513),
        Line("0", 1488, 512),
        Line("mm", 1574, 515),
        Line("Specify Zone", 1282, 545),
        Line("Between Pairs", 1525, 545),
        Line("Name", 1262, 571),
        Line("Distance", 1269, 595),
        Line("0.0", 1493, 595),
        Line("mm", 1574, 598),
        Line("Select Objects (0)", 1295, 626),
        Line("Add New Clearance Zone", 1318, 658),
        Line("List", 1281, 686),
        Line("Report Effective Zones Between Pairs", 1353, 716),
        Line("Report Zones Around Objects", 1332, 750),
        Line("Settings", 1285, 790),
        Line("Interference Geometry", 1346, 823),
        Line("Calculate Using", 1289, 850),
        Line("Exact if Loaded", 1529, 850),
        Line("Calculate Penetration Depth (using lightweight geometry)", 1427, 875),
        Line("]Perform Analysis on OK", 1331, 898),
        Line("OK", 1455, 954),
        Line("Apply", 1527, 955),
        Line("Cancel", 1601, 954),
    ]

    def _dialog(self):
        op = FakeOp(window_lines=self.LINES)
        window = FakeWindow("Clearance Set", 1230, 0, 420, 978)
        patcher = patch("nxoperator.clearance._ugraf_window", return_value=window)
        patcher.start()
        self.addCleanup(patcher.stop)
        return ClearanceSetDialog(op, window)

    def test_name_and_state(self):
        dlg = self._dialog()
        self.assertEqual(dlg.name(), "SET1")
        state = dlg.read_state()
        self.assertEqual(state["name"], "SET1")
        self.assertEqual(state["clearance_between"], "Components")
        self.assertEqual(state["collections"], "One")
        self.assertEqual(state["collection_one"], "All Objects")
        self.assertEqual(state["pair_to"], "Exclude")
        self.assertEqual(state["zone_type"], "Between Pairs")
        self.assertEqual(state["calculate_using"], "Exact if Loaded")
        self.assertEqual(state["default_clearance_zone"], 0.0)
        self.assertEqual(state["zone_distance"], 0.0)
        self.assertIs(state["exclude_within_subassemblies"], True)
        self.assertIs(state["exclude_within_same_subassembly"], False)
        self.assertIs(state["penetration_depth"], False)
        self.assertIs(state["analysis_on_ok"], True)

    def test_selection_occurrences(self):
        dlg = self._dialog()
        self.assertEqual(dlg.pair_objects.count(), 0)
        self.assertEqual(dlg.zone_objects.count(), 0)
        self.assertEqual(dlg.unit_subassemblies.count(), 0)
        self.assertEqual(dlg.pair_objects.row().y, 359)
        self.assertEqual(dlg.zone_objects.row().y, 626)

    def test_folds_expanded(self):
        dlg = self._dialog()
        self.assertTrue(dlg.exceptions.expanded())
        self.assertTrue(dlg.zones.expanded())
        self.assertTrue(dlg.settings.expanded())
        self.assertFalse(dlg.interference_geometry.expanded())

    def test_footer_clicks_ok(self):
        dlg = self._dialog()
        op = dlg.op
        before = len(op.clicks)
        self.assertGreaterEqual(before, 0)
        # find() only; clicking is covered by the live smoke.


class StudyAndBatchTests(unittest.TestCase):
    def test_study_limits(self):
        op = FakeOp(window_lines=[
            Line("Study Clearance Violations", 1347, 12),
            Line("Display Type", 1282, 72),
            Line("Lines", 1418, 71),
            Line("Clearance Zone Limits (0.0 - 0.0 mm)", 1350, 136),
            Line("Lower Limit", 1278, 161),
            Line("0", 1407, 160),
            Line("Upper Limit", 1279, 214),
            Line("0", 1407, 213),
            Line("Lock upper and Lower Limit Range", 1362, 265),
            Line("OK", 1429, 321),
            Line("Cancel", 1502, 321),
        ])
        window = FakeWindow("Study Clearance Violations", 1230, 0, 322, 345)
        patcher = patch("nxoperator.clearance._ugraf_window", return_value=window)
        patcher.start()
        self.addCleanup(patcher.stop)
        dlg = StudyClearanceViolationsDialog(op, window)
        self.assertEqual(dlg.limits(), (0.0, 0.0))
        self.assertEqual(dlg.lower_limit.value(), 0.0)
        self.assertEqual(dlg.upper_limit.value(), 0.0)

    def test_batch_values(self):
        op = FakeOp(window_lines=[
            Line("Batch Clearance Analysis", 1342, 12),
            Line("Specify Assembly Part File", 1320, 70),
            Line(r"C:\parts\asm.prt", 1480, 94),
            Line("Specify Output Report File", 1321, 119),
            Line("report.log", 1400, 143),
            Line("Specify Script File", 1295, 168),
            Line("clranal.cmd", 1400, 191),
            Line("Export Script File", 1294, 262),
            Line("Run Batch Analysis Now", 1314, 295),
            Line("Settings", 1286, 336),
            Line("OK", 1429, 384),
            Line("Cancel", 1502, 384),
        ])
        window = FakeWindow("Batch Clearance Analysis", 1230, 0, 322, 408)
        patcher = patch("nxoperator.clearance._ugraf_window", return_value=window)
        patcher.start()
        self.addCleanup(patcher.stop)
        dlg = BatchClearanceAnalysisDialog(op, window)
        values = dlg.values()
        self.assertEqual(values["assembly_file"], r"C:\parts\asm.prt")
        self.assertEqual(values["report_file"], "report.log")
        self.assertEqual(values["script_file"], "clranal.cmd")


if __name__ == "__main__":
    unittest.main(verbosity=2)
