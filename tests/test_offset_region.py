"""Offline tests for the NX 2606 Offset Region dialog objects.

No NX process is started: the operator, windows and OCR lines are fakes and
only the object model, the OCR normalisation helpers and the click targets
are exercised.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.offset_region import (  # noqa: E402
    OFFSET_FACE_FINDER_CRITERIA,
    OFFSET_OVERFLOW_BEHAVIORS,
    OFFSET_REGION_FACE_FINDER_TABS,
    OFFSET_REGION_GEAR_ITEMS,
    OFFSET_REGION_REFERENCES,
    OFFSET_REGION_RULES,
    OFFSET_RULES,
    OffsetRegionDialog,
    _label_key,
    _select_face_count,
    normalize_gear_item,
)


class _Rect:
    def __init__(self, x=0, y=0, width=322, height=478):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    process = "ugraf.exe"

    def __init__(self, title="Offset Region", x=1243, y=0,
                 width=322, height=478):
        self.title = title
        self.rect = _Rect(x, y, width, height)
        self.client = self.rect

    @property
    def center(self):
        return (self.rect.x + self.rect.width // 2,
                self.rect.y + self.rect.height // 2)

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
    def __init__(self, dialog_lines, full_lines=None, pixels=None):
        self.window = _Win()
        self.main = _Win("Designcenter Modeling", 0, 0, 1832, 1026)
        self.options_window = _Win("Options", 1243, 0, 312, 122)
        self.dialog_lines = list(dialog_lines)
        self.full_lines = (list(full_lines)
                           if full_lines is not None
                           else list(dialog_lines))
        self.shot = _Shot(pixels)
        self.calls = []

    # window layer -----------------------------------------------------
    def find_window(self, title, *, timeout=0.0, exact=False):
        if title == "Options":
            return self.options_window
        if title == self.main.title:
            return self.main
        return self.window

    def focus(self, settle=0.25):
        return self.main

    # OCR --------------------------------------------------------------
    def ocr(self, *, window=None, full_screen=False, **kwargs):
        if full_screen:
            return list(self.full_lines)
        return list(self.dialog_lines)

    def screenshot(self, window=None, **kwargs):
        return self.shot

    def screenshot_full(self, path=None):
        return self.shot

    def pixel(self, x, y, **kwargs):
        return self.shot.pixel(x, y)

    # input ------------------------------------------------------------
    def wait(self, seconds):
        return None

    def move(self, x, y, **kwargs):
        self.calls.append(("move", x, y))

    def click(self, x, y, *, button="left", count=1, **kwargs):
        self.calls.append(("click", int(x), int(y), button))

    def double_click(self, x, y):
        self.calls.append(("double_click", int(x), int(y)))

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def type_text(self, text, **kwargs):
        self.calls.append(("type_text", str(text)))

    def clicked(self, x, y) -> bool:
        return any(call[0] == "click" and abs(call[1] - x) <= 1
                   and abs(call[2] - y) <= 1 for call in self.calls)


def _dialog(dialog_lines, full_lines=None, pixels=None):
    op = _FakeOp(dialog_lines, full_lines, pixels)
    return OffsetRegionDialog(op, op.window), op


def _base_lines():
    """A minimal Results-tab dialog (dialog-window OCR)."""
    return [
        _Line("Offset Region", 1250, 6, 110, 18),
        _Line("Face", 1257, 32, 40, 16),
        _Line("Select Face (1)", 1275, 64, 100, 18),
        _Line("Results", 1265, 106, 50, 16),
        _Line("Settings", 1320, 106, 58, 16),
        _Line("Reference", 1390, 106, 70, 16),
        _Line("Found", 1257, 133, 50, 16),
        _Line("Offset", 1272, 160, 50, 16),
        _Line("Offset", 1257, 325, 50, 16),
        _Line("Distance", 1257, 349, 60, 16),
    ]


def _menu_lines():
    """The gear menu as Windows OCR sees it: clipped (Less)/(More) rows."""
    return [
        _Line("Dialog Options", 1250, 40, 110, 16),
        _Line("ess)", 1365, 40, 34, 16),
        _Line("ore)", 1365, 67, 34, 16),
        _Line("Save Favorite", 1260, 101, 120, 16),
        _Line("Save Favorite As...", 1260, 128, 140, 16),
        _Line("Collapse Dialog", 1260, 177, 105, 16),
        _Line("Reset", 1260, 211, 50, 16),
        _Line("Help", 1260, 239, 40, 16),
        _Line("F1", 1420, 239, 20, 16),
    ]


class ConstantTests(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(OFFSET_REGION_RULES, (
            "Single Face", "Tangent Faces", "Adjacent Faces",
            "Feature Faces", "Region Faces", "Region Boundary Faces",
            "Boss or Pocket Faces", "Rib Faces", "Slot Faces"))
        self.assertEqual(len(OFFSET_REGION_RULES), 9)
        self.assertIs(OFFSET_RULES, OFFSET_REGION_RULES)

    def test_face_finder_and_overflow_lists(self):
        self.assertEqual(OFFSET_REGION_FACE_FINDER_TABS,
                         ("Results", "Settings", "Reference"))
        self.assertEqual(OFFSET_FACE_FINDER_CRITERIA, (
            "Select Coaxial", "Select Tangent", "Select Coplanar",
            "Select Coplanar Axes", "Select Equal Radius", "Select Symmetric",
            "Select Offset"))
        self.assertEqual(OFFSET_OVERFLOW_BEHAVIORS, (
            "Automatic", "Extend Change Face", "Extend Incident Face",
            "Extend Cap Face"))
        self.assertEqual(OFFSET_REGION_REFERENCES, ("Absolute - Work Part",))

    def test_gear_items(self):
        self.assertEqual(OFFSET_REGION_GEAR_ITEMS, (
            "Dialog Options (Less)", "Dialog Options (More)",
            "Save Favorite", "Save Favorite As...", "Collapse Dialog",
            "Reset", "Help (F1)"))


class NormalisationTests(unittest.TestCase):
    def test_label_key_strips_ocred_marks(self):
        self.assertEqual(_label_key("\u2611 Select Face (3)"),
                         "selectface(3)")
        self.assertEqual(_label_key("\u2715 Select Face (0)"),
                         "selectface(0)")
        self.assertEqual(_label_key("Use Face finder"),
                         _label_key("Use Face Finder"))
        self.assertEqual(_label_key("Overflow Behavior"),
                         "overflowbehavior")

    def test_select_face_count(self):
        self.assertEqual(_select_face_count("Select Face (3)"), 3)
        self.assertEqual(_select_face_count("* Select Face (12)"), 12)
        self.assertEqual(_select_face_count("SelectFace(4)"), 4)
        self.assertEqual(_select_face_count("Select Face (O)"), 0)
        self.assertEqual(_select_face_count("Select Face (l)"), 1)
        self.assertEqual(_select_face_count("Select Face"), -1)

    def test_gear_item_normalisation(self):
        self.assertEqual(normalize_gear_item("Dialog Options (Less)"),
                         "Dialog Options (Less)")
        self.assertEqual(normalize_gear_item("Dialog Options (More)"),
                         "Dialog Options (More)")
        self.assertEqual(normalize_gear_item("ess)"),
                         "Dialog Options (Less)")
        self.assertEqual(normalize_gear_item("ore)"),
                         "Dialog Options (More)")
        self.assertEqual(normalize_gear_item("Save Favorite As..."),
                         "Save Favorite As...")
        self.assertEqual(normalize_gear_item("Collapse Dialog"),
                         "Collapse Dialog")
        self.assertEqual(normalize_gear_item("Help"), "Help (F1)")
        self.assertEqual(normalize_gear_item("F1"), "Help (F1)")
        # "Dialog Options" alone is only the parent row, not an item.
        self.assertIsNone(normalize_gear_item("Dialog Options"))
        self.assertIsNone(normalize_gear_item("Face"))


class SelectionTests(unittest.TestCase):
    def test_count_and_rule(self):
        lines = _base_lines()
        rule = _Line("Single Face", 823, 218, 60, 18)
        dialog, op = _dialog(lines, lines + [rule])
        self.assertEqual(dialog.face.count(), 1)
        self.assertEqual(dialog.face.rule(), "Single Face")
        self.assertEqual(dialog.hud.rule(), "Single Face")
        self.assertEqual(dialog.rule(), "Single Face")

    def test_rule_without_hud_is_none(self):
        dialog, _op = _dialog(_base_lines())
        self.assertIsNone(dialog.face.rule())

    def test_rule_menu_lists_nine_items(self):
        rule = _Line("Single Face", 823, 218, 60, 18)
        popup = [_Line(name, 823, 240 + index * 21, 150, 18)
                 for index, name in enumerate(OFFSET_REGION_RULES)]
        dialog, op = _dialog(_base_lines(), _base_lines() + [rule] + popup)
        self.assertEqual(dialog.face.open_rule_menu(),
                         list(OFFSET_REGION_RULES))

    def test_set_rule_clicks_menu_row(self):
        rule = _Line("Single Face", 823, 218, 60, 18)
        popup = [_Line(name, 823, 240 + index * 21, 150, 18)
                 for index, name in enumerate(OFFSET_REGION_RULES)]
        dialog, op = _dialog(_base_lines(), _base_lines() + [rule] + popup)
        self.assertEqual(dialog.face.set_rule("Slot Faces"), "Slot Faces")
        # index 8 -> y = 240 + 8 * 21 = 408, center (898, 417)
        self.assertTrue(op.clicked(898, 417))

    def test_clear_with_no_face_is_a_noop(self):
        lines = _base_lines()
        lines[2] = _Line("Select Face (0)", 1275, 64, 100, 18)
        dialog, op = _dialog(lines)
        dialog.face.clear()
        self.assertFalse(any(call[0] == "click" for call in op.calls))


class FaceFinderTests(unittest.TestCase):
    def test_results_tab_and_found_list(self):
        lines = _base_lines()
        dialog, op = _dialog(lines)
        self.assertEqual(dialog.face_finder.tab(), "Results")
        self.assertEqual(dialog.face_finder.found(), ["Offset"])

    def test_toggle_found_clicks_checkbox(self):
        lines = _base_lines()
        dialog, op = _dialog(lines)
        dialog.face_finder.toggle_found("Offset")
        # checkbox left of the row text at x = 1272, y = 160
        self.assertTrue(op.clicked(1258, 168))

    def test_settings_tab_criteria(self):
        lines = [
            _Line("Results", 1265, 106, 50, 16),
            _Line("Settings", 1320, 106, 58, 16),
            _Line("Reference", 1390, 106, 70, 16),
            _Line("Use Face Finder", 1290, 142, 120, 18),
        ]
        for index, name in enumerate(OFFSET_FACE_FINDER_CRITERIA):
            lines.append(_Line(name, 1290, 167 + index * 25, 130, 18))
        dialog, _op = _dialog(lines)
        self.assertEqual(dialog.face_finder.tab(), "Settings")
        self.assertEqual(dialog.face_finder.criteria(),
                         list(OFFSET_FACE_FINDER_CRITERIA))
        self.assertFalse(dialog.face_finder.use_face_finder())

    def test_use_face_finder_tick_is_read(self):
        lines = [
            _Line("Results", 1265, 106, 50, 16),
            _Line("Settings", 1320, 106, 58, 16),
            _Line("Reference", 1390, 106, 70, 16),
            _Line("Use Face Finder", 1290, 142, 120, 18),
        ]
        # The pixel reader samples the checkbox on an even-pixel grid.
        pixels = {(1278, 147): (0, 121, 147), (1280, 149): (0, 121, 147)}
        dialog, _op = _dialog(lines, pixels=pixels)
        self.assertTrue(dialog.face_finder.use_face_finder())

    def test_reference_tab_and_clipped_value(self):
        lines = [
            _Line("Results", 1265, 106, 50, 16),
            _Line("Settings", 1320, 106, 58, 16),
            _Line("Reference", 1390, 106, 70, 16),
            _Line("Reference", 1257, 137, 70, 16),
            _Line("Absolute - Work Pa", 1410, 137, 120, 16),
        ]
        dialog, _op = _dialog(lines)
        self.assertEqual(dialog.face_finder.tab(), "Reference")
        self.assertEqual(dialog.face_finder.reference(),
                         "Absolute - Work Part")


class OffsetAndSettingsTests(unittest.TestCase):
    def test_distance_read_and_clear_x(self):
        lines = _base_lines() + [
            _Line("10", 1423, 349, 15, 16),
        ]
        dialog, op = _dialog(lines)
        self.assertEqual(dialog.offset.distance(), 10.0)
        self.assertEqual(dialog.distance(), 10.0)
        dialog.offset.clear_distance()
        # The X sits immediately left of the numeric field; the row centre is
        # y = 349 + 16 // 2.
        self.assertTrue(op.clicked(1391, 357))

    def test_set_distance_types_and_commits(self):
        lines = _base_lines() + [_Line("0", 1423, 349, 15, 16)]
        dialog, op = _dialog(lines)
        dialog.offset.set_distance(15)
        self.assertIn(("type_text", "15"), op.calls)
        self.assertIn(("chord", "enter"), op.calls)
        self.assertTrue(any(call[0] == "double_click"
                            and abs(call[1] - 1430) <= 1
                            and abs(call[2] - 357) <= 1
                            for call in op.calls))

    def test_hud_distance_reads_merged_line(self):
        hud = _Line("Distance 10", 800, 288, 80, 16)
        dialog, op = _dialog(_base_lines(),
                             _base_lines() + [hud])
        self.assertEqual(dialog.offset.hud_distance(), 10.0)
        self.assertTrue(dialog.offset.hud_visible())
        dialog.offset.set_hud_distance(20)
        self.assertIn(("type_text", "20"), op.calls)

    def test_overflow_behaviour(self):
        lines = _base_lines() + [
            _Line("Settings", 1257, 400, 60, 16),
            _Line("Overflow Behavior", 1257, 434, 130, 16),
            _Line("Automatic", 1410, 434, 70, 16),
        ]
        dialog, _op = _dialog(lines)
        self.assertTrue(dialog.settings.expanded())
        self.assertEqual(dialog.settings.overflow(), "Automatic")
        self.assertEqual(dialog.overflow(), "Automatic")


class PreviewTests(unittest.TestCase):
    def test_preview_label_and_show_result(self):
        lines = _base_lines() + [
            _Line("Preview", 1259, 411, 57, 16),
            _Line("Show Result", 1455, 411, 80, 16),
        ]
        dialog, op = _dialog(lines)
        self.assertEqual(dialog.preview(), "Preview")
        self.assertEqual(dialog.preview_text(), "Preview")
        self.assertFalse(dialog.preview_enabled())
        dialog.show_result()
        self.assertTrue(op.clicked(1495, 419))

    def test_preview_checked_and_toggle(self):
        lines = _base_lines() + [
            _Line("Preview", 1259, 411, 57, 16),
        ]
        pixels = {(1251, 420): (0, 121, 147), (1255, 422): (0, 121, 147)}
        dialog, op = _dialog(lines, pixels=pixels)
        self.assertTrue(dialog.preview_enabled())
        dialog.toggle_preview()
        # The checkbox column is clamped to 5 px inside the dialog edge.
        self.assertTrue(op.clicked(1248, 419))


class DialogOptionsTests(unittest.TestCase):
    def _style_dialog(self):
        lines = [
            _Line("Offset Region", 1250, 6, 110, 18),
            _Line("Face", 1257, 32, 40, 16),
            _Line("Select Face (0)", 1275, 64, 100, 18),
            _Line("Settings", 1257, 400, 60, 16),
        ]
        return _dialog(lines, _menu_lines())

    def test_gear_menu_items(self):
        dialog, _op = self._style_dialog()
        self.assertEqual(dialog.gear_menu(),
                         list(OFFSET_REGION_GEAR_ITEMS))
        self.assertEqual(dialog.dialog_options.gear_menu(),
                         list(OFFSET_REGION_GEAR_ITEMS))

    def test_style_and_toggle_less_more(self):
        dialog, op = self._style_dialog()
        self.assertEqual(dialog.style(), "Less")
        self.assertEqual(dialog.toggle_less_more(), "More")
        # The clipped "(More)" row centre is (1382, 75).
        self.assertTrue(op.clicked(1382, 75))

    def test_reset_and_help_click_their_rows(self):
        dialog, op = self._style_dialog()
        dialog.dialog_options.reset()
        self.assertTrue(op.clicked(1285, 219))   # Reset row
        op.calls.clear()
        dialog.dialog_options.help()
        self.assertTrue(op.clicked(1280, 247))   # Help row


class PublicSurfaceTests(unittest.TestCase):
    def test_operator_entry_point_is_callable(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_offset_region",
                                        None)))

    def test_objects_are_exported(self):
        import nxoperator

        for name in ("OffsetRegionDialog", "OffsetRegionSelection",
                     "OffsetRegionHud", "OffsetRegionFaceFinder",
                     "OffsetRegionOffset", "OffsetRegionSettings",
                     "OffsetRegionPreview", "OffsetRegionOptions",
                     "OffsetRegionFooter", "OffsetRegionDialogOptions",
                     "OFFSET_FACE_FINDER_CRITERIA",
                     "OFFSET_OVERFLOW_BEHAVIORS",
                     "OFFSET_REGION_RULES"):
            self.assertTrue(hasattr(nxoperator, name), name)


if __name__ == "__main__":
    unittest.main()
