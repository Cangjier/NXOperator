"""Offline tests for the NX 2606 Explosions panel and Edit Explosion dialog.

No NX process is started: ``nxoperator.explode.windows`` is replaced by a
fixed window list and the operator, OCR lines and screenshots are fakes.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nxoperator.explode as ex  # noqa: E402
from nxoperator.explode import (  # noqa: E402
    EDIT_EXPLOSION_TITLE,
    EXPLOSION_TYPES,
    EXPLOSIONS_TITLE,
    PANEL_ACTIONS,
    ROW_MENU_ITEMS,
    TRACELINES_TITLE,
    EditExplosionDialog,
    ExplosionInformation,
    ExplosionsPanel,
    TracelinesDialog,
)


class _Rect:
    def __init__(self, x=0, y=0, width=362, height=362):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    process = "ugraf.exe"

    def __init__(self, title, x=1235, y=0, width=362, height=362):
        self.title = title
        self.rect = _Rect(x, y, width, height)
        self.client = self.rect

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=80, height=16):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class _Shot:
    def __init__(self, pixels=None, rect=None):
        self.pixels = dict(pixels or {})
        self.rect = rect or _Rect(0, 0, 1832, 1026)

    def pixel(self, x, y):
        return self.pixels.get((int(x), int(y)), (255, 255, 255))


class _FakeOp:
    def __init__(self, lines_by_title=None, full_lines=None, pixels=None):
        self.main = _Win("Designcenter Modeling", 0, 0, 1832, 1026)
        self.lines_by_title = dict(lines_by_title or {})
        self.full_lines = list(full_lines or [])
        self.shot = _Shot(pixels)
        self.calls = []

    def ocr(self, *, window=None, full_screen=False, **kwargs):
        if full_screen:
            return list(self.full_lines)
        if window is None:
            return list(self.full_lines)
        return list(self.lines_by_title.get(window.title, []))

    def screenshot(self, window=None, **kwargs):
        return self.shot

    def screenshot_full(self, path=None):
        return self.shot

    def focus(self, settle=0.25):
        return self.main

    def wait(self, seconds):
        return None

    def move(self, x, y, **kwargs):
        self.calls.append(("move", int(x), int(y)))

    def click(self, x, y, *, button="left", count=1, **kwargs):
        self.calls.append(("click", int(x), int(y), button))

    def double_click(self, x, y):
        self.calls.append(("double_click", int(x), int(y)))

    def right_click(self, x, y):
        self.calls.append(("right_click", int(x), int(y)))

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def type_text(self, text, **kwargs):
        self.calls.append(("type_text", str(text)))

    def paste_text(self, text, **kwargs):
        self.calls.append(("paste_text", str(text)))

    def clicked(self, x, y):
        return any(call[0] == "click" and abs(call[1] - x) <= 1
                   and abs(call[2] - y) <= 1 for call in self.calls)


def _patch_windows(*wins):
    original = ex.windows
    ex.windows = lambda: list(wins)
    return original


def _panel_lines():
    return [
        _Line("Explosions", 1261, 3, 80, 18),
        _Line("Name", 1253, 61, 44, 20),
        _Line("Used in Views", 1349, 61, 88, 20),
        _Line("Work", 1484, 60, 43, 22),
        _Line("Explosion 2", 1253, 82, 72, 19),
        _Line("Trimetric", 1347, 82, 59, 19),
        _Line("Explosion 1Explosion Demo", 1253, 102, 150, 19),
        _Line("Trimetric", 1347, 102, 59, 19),
        _Line("Close", 1526, 326, 43, 24),
    ]


def _dialog_lines():
    return [
        _Line("Edit Explosion", 1262, 3, 100, 18),
        _Line("Components to Explode", 1262, 32, 167, 18),
        _Line("Select Component (2)", 1249, 66, 130, 17),
        _Line("Move Components", 1262, 107, 131, 17),
        _Line("Explosion Type", 1249, 138, 91, 16),
        _Line("Manual", 1406, 138, 49, 15),
        _Line("Specify Orientation", 1249, 168, 113, 16),
        _Line("Move Handles Only", 1263, 196, 120, 16),
        _Line("Edit Explosion State", 1262, 230, 140, 17),
        _Line("Unexplode Selected", 1248, 264, 120, 17),
        _Line("Unexplode All", 1248, 298, 85, 17),
        _Line("Original Position", 1249, 333, 99, 16),
        _Line("Settings", 1261, 372, 60, 18),
        _Line("Explosion Name", 1249, 403, 99, 16),
        _Line("Explosion 1", 1399, 403, 72, 18),
        _Line("Auto-explode", 1273, 431, 95, 15),
        _Line("Use Additional Directions", 1275, 460, 151, 14),
        _Line("OK", 1349, 524, 25, 17),
        _Line("Apply", 1414, 522, 41, 22),
        _Line("Cancel", 1486, 524, 43, 16),
    ]


class ConstantTests(unittest.TestCase):
    def test_actions_and_types(self):
        self.assertEqual(PANEL_ACTIONS, (
            "New Explosion", "Copy to New Explosion", "Edit Explosion",
            "Create Traceline", "Show Explosion in Work View",
            "Hide Explosion in Visible View", "Delete Explosion",
            "Information"))
        self.assertEqual(EXPLOSION_TYPES, ("Manual", "Automatic"))
        self.assertEqual(ROW_MENU_ITEMS[0], "Copy Explosion")
        self.assertEqual(ROW_MENU_ITEMS[-1], "Information")
        self.assertEqual(EXPLOSIONS_TITLE, "Explosions")
        self.assertEqual(EDIT_EXPLOSION_TITLE, "Edit Explosion")
        self.assertEqual(TRACELINES_TITLE, "Tracelines")


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.panel_window = _Win(EXPLOSIONS_TITLE)
        # green check in the Work column of the second row
        self.op = _FakeOp({EXPLOSIONS_TITLE: _panel_lines()},
                          pixels={(265, 91): (40, 200, 70),
                                  (261, 87): (40, 200, 70)})
        self.op.shot.rect = self.panel_window.rect
        self._original = _patch_windows(self.panel_window)

    def tearDown(self):
        ex.windows = self._original

    def test_rows_and_truncated_row(self):
        panel = ExplosionsPanel(self.op, self.panel_window)
        self.assertEqual(panel.rows(), ["Explosion 2",
                                        "Explosion 1Explosion Demo"])
        self.assertEqual(panel.row_line("Explosion 2").text, "Explosion 2")
        # the second row is shown truncated by NX; a long name still resolves
        self.assertEqual(panel.row_line("Explosion 1Explosion Demo").text,
                         "Explosion 1Explosion Demo")

    def test_work_explosion_from_green_check(self):
        panel = ExplosionsPanel(self.op, self.panel_window)
        self.assertEqual(panel.work_explosion(), "Explosion 2")

    def test_select_and_icon_positions(self):
        panel = ExplosionsPanel(self.op, self.panel_window)
        panel.select("Explosion 2")
        self.assertTrue(self.op.clicked(1290, 92))
        index = PANEL_ACTIONS.index("Edit Explosion")
        rect = self.panel_window.rect
        self.assertEqual(panel._icon("Edit Explosion"),
                         (rect.x + panel.ICON_OFFSETS[index],
                          rect.y + panel.ICON_Y))
        self.assertEqual(panel._icon("Information"),
                         (rect.x + 268, rect.y + 275))

    def test_context_menu_lists_items(self):
        row = _Line("Explosion 2", 1253, 82, 72, 19)
        items = [
            _Line("Copy Explosion", 1376, 95),
            _Line("Rename Explosion", 1376, 120),
            _Line("Edit Explosion", 1376, 144),
            _Line("Create Traceline", 1377, 168),
            _Line("Hide Explosion", 1374, 189),
            _Line("Delete Explosion", 1377, 216),
            _Line("Information", 1375, 240),
        ]
        self.op.full_lines = [row] + items
        panel = ExplosionsPanel(self.op, self.panel_window)
        self.assertEqual(panel.context_menu("Explosion 2"),
                         list(ROW_MENU_ITEMS))


class DialogTests(unittest.TestCase):
    def setUp(self):
        self.window = _Win(EDIT_EXPLOSION_TITLE, 1235, 0, 322, 533)
        self.op = _FakeOp({EDIT_EXPLOSION_TITLE: _dialog_lines()})
        self._original = _patch_windows(self.window)

    def tearDown(self):
        ex.windows = self._original

    def test_component_count_and_footer(self):
        dlg = EditExplosionDialog(self.op, self.window)
        self.assertEqual(dlg.component_count(), 2)
        dlg.ok()
        dlg.apply()
        dlg.cancel()
        self.assertTrue(self.op.clicked(1361, 532))   # OK
        self.assertTrue(self.op.clicked(1434, 533))   # Apply
        self.assertTrue(self.op.clicked(1507, 532))   # Cancel

    def test_explosion_type_dropdown(self):
        dlg = EditExplosionDialog(self.op, self.window)
        self.assertEqual(dlg.explosion_type(), "Manual")
        # the popup shows the current value and the other option below it
        self.op.full_lines = [
            _Line("Manual", 1402, 157, 49, 15),
            _Line("Automatic", 1402, 177, 63, 15),
        ]
        self.assertEqual(dlg.set_explosion_type("Automatic"), "Automatic")
        self.assertTrue(self.op.clicked(1433, 184))

    def test_settings_name_and_checkbox(self):
        dlg = EditExplosionDialog(self.op, self.window)
        self.assertTrue(dlg.settings_expanded())
        self.assertEqual(dlg.explosion_name(), "Explosion 1")
        self.assertFalse(dlg.move_handles_only())
        dlg.set_move_handles_only(True)
        self.assertTrue(self.op.clicked(1249, 204))
        dlg.set_explosion_name("Explosion Demo")
        calls = [call for call in self.op.calls if call[0] == "paste_text"]
        self.assertEqual(calls, [("paste_text", "Explosion Demo")])

    def test_component_pick_activates_row(self):
        dlg = EditExplosionDialog(self.op, self.window)
        self.assertEqual(dlg.pick_component(950, 550), 2)
        self.assertTrue(self.op.clicked(1314, 74))
        self.assertTrue(self.op.clicked(950, 550))


class RenameAndInfoTests(unittest.TestCase):
    def setUp(self):
        self.panel_window = _Win(EXPLOSIONS_TITLE)
        row = _Line("Explosion 2", 1253, 82, 72, 19)
        self.op = _FakeOp({EXPLOSIONS_TITLE: _panel_lines()},
                          full_lines=[
                              row,
                              _Line("Rename Explosion", 1376, 120),
                          ])
        self._original = _patch_windows(self.panel_window)

    def tearDown(self):
        ex.windows = self._original

    def test_rename_uses_paste(self):
        panel = ExplosionsPanel(self.op, self.panel_window)
        panel.rename("Explosion 2", "Explosion Demo")
        calls = [call[0] for call in self.op.calls]
        self.assertIn("right_click", calls)
        self.assertIn("paste_text", calls)
        self.assertIn(("chord", "enter"), self.op.calls)

    def test_information_text_and_close(self):
        info_window = _Win("Information", 983, 186, 812, 737)
        self.op.lines_by_title["Information"] = [
            _Line("Information listing created by", 1000, 270, 150, 16),
            _Line("Explosion name", 1002, 384, 90, 16),
            _Line("Explosion Demo", 1154, 386, 120, 16),
        ]
        ex.windows = lambda: [info_window]
        info = ExplosionInformation(self.op, info_window)
        self.assertIn("Explosion Demo", info.text())
        info.close()
        self.assertIn(("chord", "alt+f4"), self.op.calls)


class TracelinesTests(unittest.TestCase):
    def setUp(self):
        self.window = _Win(TRACELINES_TITLE, 1235, 0, 322, 393)
        self.op = _FakeOp({TRACELINES_TITLE: [
            _Line("Tracelines", 1262, 3, 80, 18),
            _Line("Start", 1261, 32, 40, 16),
            _Line("Specify Point", 1249, 65, 100, 16),
            _Line("Start Direction", 1273, 100, 100, 16),
            _Line("End", 1261, 135, 40, 16),
            _Line("End Object", 1248, 166, 80, 16),
            _Line("Point", 1405, 164, 50, 16),
            _Line("Specify Point", 1248, 195, 100, 16),
            _Line("End Direction", 1273, 230, 100, 16),
            _Line("Path", 1261, 264, 40, 16),
            _Line("Alternate Solution", 1247, 298, 120, 16),
            _Line("OK", 1348, 360, 25, 17),
            _Line("Apply", 1414, 359, 41, 22),
            _Line("Cancel", 1485, 361, 43, 16),
        ]})
        self._original = _patch_windows(self.window)

    def tearDown(self):
        ex.windows = self._original

    def test_sections_and_end_object(self):
        dlg = TracelinesDialog(self.op, self.window)
        self.assertEqual(dlg.end_object(), "Point")
        self.assertIn("Specify Point", dlg.start_section())
        self.assertIn("End Object", dlg.end_section())
        self.assertIn("Alternate Solution", dlg.path_section())
        dlg.cancel()
        self.assertTrue(self.op.clicked(1506, 369))


if __name__ == "__main__":
    unittest.main()
