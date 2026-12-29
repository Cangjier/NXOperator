from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.sketch_pattern import (  # noqa: E402
    SKETCH_PATTERN_GEAR_ITEMS,
    SketchPatternDialog,
    SketchPatternMenu,
    _canonical,
    _count_of,
    _label_key,
    _row_key,
)


class _Line:
    def __init__(self, text, x, y, width=60, height=16):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)

    def __repr__(self):
        return "Line(%r,%s,%s)" % (self.text, self.x, self.y)


class _Rect:
    x = 1235
    y = 0
    width = 322
    height = 552


class _Window:
    title = "Pattern Curve"
    process = "ugraf.exe"
    rect = _Rect()

    def focus(self, settle=0.25):
        return True


class _Op:
    def __init__(self, lines):
        self.lines = lines
        self.calls = []
        self.target = _Window()

    def ocr(self, **kwargs):
        return list(self.lines)

    def wait(self, seconds):
        pass

    def focus(self):
        self.calls.append(("focus",))
        return self.target

    def move(self, x, y):
        self.calls.append(("move", x, y))

    def click(self, x, y, **kwargs):
        self.calls.append(("click", x, y))

    def double_click(self, x, y):
        self.calls.append(("double_click", x, y))

    def type_text(self, text):
        self.calls.append(("type", text))

    def chord(self, keys):
        self.calls.append(("chord", keys))

    def screenshot(self, **kwargs):
        raise RuntimeError("no screenshot in this test")


def _dialog_lines():
    return [
        _Line("Pattern Curve", 1261, 3, 96, 18),
        _Line("Curve to Pattern", 1262, 32, 115, 16),
        _Line("Select Curve (4)", 1266, 65, 96, 18),
        _Line("Pattern Definition", 1262, 106, 123, 16),
        _Line("Layout", 1248, 138, 43, 17),
        _Line("Linear", 1425, 137, 43, 17),
        _Line("Direction 1", 1273, 167, 78, 16),
        _Line("Select Linear Object (1)", 1275, 201, 139, 17),
        _Line("Reverse Direction", 1257, 233, 106, 16),
        _Line("Spacing", 1256, 259, 51, 18),
        _Line("Count and Pitch", 1398, 260, 95, 15),
        _Line("Count", 1256, 286, 40, 15),
        _Line("2", 1437, 285, 12, 15),
        _Line("Pitch Distance", 1256, 310, 85, 17),
        _Line("10", 1397, 310, 20, 16),
        _Line("Use Direction 2", 1273, 378, 96, 16),
        _Line("Create Pitch Expressions", 1266, 410, 147, 17),
        _Line("Relation Finding Scope", 1248, 434, 138, 20),
        _Line("Input Curves", 1406, 436, 79, 17),
        _Line("Settings", 1261, 470, 60, 20),
        _Line("OK", 1351, 521, 22, 15),
        _Line("Apply", 1414, 518, 41, 23),
        _Line("Cancel", 1486, 520, 43, 17),
    ]


class KeyTests(unittest.TestCase):
    def test_row_key_ignores_selection_count(self):
        self.assertEqual(_row_key("Select Curve (4)"), _row_key("Select Curve"))
        self.assertEqual(_row_key("* Specify Point"), "specifypoint")
        self.assertEqual(_row_key("Specify Point (0)"), "specifypoint")
        self.assertEqual(_row_key("Select Linear Object (1)"), "selectlinearobject")

    def test_label_key_and_canonical(self):
        self.assertEqual(_label_key("Count and Pitch"), "countandpitch")
        self.assertEqual(_canonical("Count and Span", ("Count and Pitch", "Count and Span")),
                         "Count and Span")
        self.assertIsNone(_canonical("Whatever", ("Linear", "Circular")))
        self.assertEqual(_count_of("Select Curve (12)"), 12)
        self.assertEqual(_count_of("Select Curve"), 0)

    def test_gear_menu_items_include_collapsed_groups(self):
        self.assertEqual(
            SKETCH_PATTERN_GEAR_ITEMS,
            ("Pattern Curve (Less)", "Pattern Curve (More)",
             "Hide Collapsed Groups", "Show Collapsed Groups",
             "Save Favorite", "Save Favorite As...",
             "Collapse Dialog", "Reset", "Help"),
        )
        self.assertIn("Hide Collapsed Groups", SKETCH_PATTERN_GEAR_ITEMS)
        self.assertIn("Show Collapsed Groups", SKETCH_PATTERN_GEAR_ITEMS)


class DialogObjectTests(unittest.TestCase):
    def setUp(self):
        self.op = _Op(_dialog_lines())
        self.dialog = SketchPatternDialog(self.op, _Window())
        self.window_patch = patch.object(
            SketchPatternDialog, "_find_window", return_value=_Window())
        self.window_patch.start()

    def tearDown(self):
        self.window_patch.stop()

    def test_choice_values(self):
        self.assertEqual(self.dialog.layout.value(), "Linear")
        self.assertEqual(self.dialog.spacing1.value(), "Count and Pitch")
        self.assertEqual(self.dialog.scope.value(), "Input Curves")

    def test_selection_rows(self):
        self.assertEqual(self.dialog.curves.count(), 4)
        self.assertEqual(self.dialog.direction1.count(), 1)
        self.assertEqual(self.dialog.curves.line().text, "Select Curve (4)")

    def test_set_count_uses_tab_not_enter(self):
        self.dialog.set_count(3)
        kinds = [call[0] for call in self.op.calls]
        self.assertIn("double_click", kinds)
        self.assertIn(("type", "3"), self.op.calls)
        self.assertIn(("chord", "tab"), self.op.calls)
        self.assertNotIn(("chord", "enter"), self.op.calls)

    def test_menu_choose_clicks_item(self):
        menu = SketchPatternMenu(
            self.dialog,
            [_Line("Linear", 1421, 158, 47, 22),
             _Line("Circular", 1424, 180, 51, 18),
             _Line("General", 1425, 200, 50, 18)],
        )
        menu.choose("Circular")
        self.assertIn(("click", 1449, 189), self.op.calls)
        self.assertEqual(menu.items[:2], ["Linear", "Circular"])

    def test_footer_finds_apply_button(self):
        self.dialog.footer.click("Apply")
        self.assertIn(("click", 1434, 529), self.op.calls)

    def test_reverse_direction_click_is_inside_dialog(self):
        self.dialog.direction1.reverse()
        clicks = [call for call in self.op.calls if call[0] == "click"]
        self.assertTrue(clicks)
        x, y = clicks[-1][1], clicks[-1][2]
        self.assertTrue(self.dialog.window.rect.x < x < self.dialog.window.rect.x + 322)
        self.assertEqual(y, 241)

    def test_toggle_collapsed_groups_picks_visible_entry(self):
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            self.op.calls.clear()
            menu = SketchPatternMenu(
                self.dialog,
                [_Line(name, 1270, 60, 140, 22),
                 _Line("Save Favorite", 1270, 90, 80, 20)],
            )
            with patch.object(self.dialog.options, "gear_menu", return_value=menu):
                self.dialog.options.toggle_collapsed_groups()
            self.assertIn(("click", 1340, 71), self.op.calls, name)


if __name__ == "__main__":
    unittest.main()
