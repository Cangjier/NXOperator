"""Offline tests for the NX 2606 Curve Analysis dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nxoperator.curve_analysis as cal  # noqa: E402
from nxoperator.curve_analysis import (  # noqa: E402
    CURVE_ANALYSIS_GEAR_ITEMS,
    CURVE_ANALYSIS_PROJECTIONS,
    CURVE_ANALYSIS_RULES,
    CURVE_ANALYSIS_TITLE,
    CurveAnalysisDialog,
)


class Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class Win:
    def __init__(self, title=CURVE_ANALYSIS_TITLE, x=1230, y=0, width=339, height=978,
                 process="ugraf.exe"):
        self.title = title
        self.process = process
        self.rect = Rect(x, y, width, height)

    def focus(self):
        return True


class Line:
    def __init__(self, text, cx, cy, width=80, height=16):
        self.text = text
        self.x = cx - width // 2
        self.y = cy - height // 2
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Shot:
    def __init__(self, rect, fn):
        self.rect = rect
        self._fn = fn

    def pixel(self, x, y):
        return self._fn(x, y)


BASE = [
    Line("Curve", 1278, 40, 48, 18),
    Line("Select Curve or Edge (1)", 1334, 75, 150, 18),
    Line("Projection", 1293, 115, 72, 16),
    Line("None", 1283, 147, 44, 18),
    Line("Curve Plane", 1401, 146, 84, 18),
    Line("Vector", 1487, 147, 48, 18),
    Line("View", 1281, 169, 38, 18),
    Line("WCS", 1375, 169, 40, 18),
    Line("Analysis Display", 1313, 209, 113, 18),
    Line("Show Comb", 1297, 237, 74, 14),
    Line("Suggest Scale Factor", 1323, 261, 127, 17),
    Line("Needle Scale", 1283, 284, 80, 14),
    Line("645.1600", 1496, 284, 81, 19),
    Line("Number of Needles", 1303, 310, 120, 15),
    Line("50", 1522, 310, 25, 22),
    Line("Interior Samples", 1293, 337, 100, 15),
    Line("0", 1527, 337, 13, 18),
    Line("Max Length", 1295, 361, 96, 18),
    Line("100.0000", 1500, 361, 80, 19),
    Line("Label Value", 1278, 393, 70, 14),
    Line("Curvature", 1432, 393, 61, 15),
    Line("Show Label", 1278, 418, 71, 16),
    Line("Minimum", 1415, 418, 61, 17),
    Line("Maximum", 1500, 418, 63, 17),
    Line("Show Needle Value", 1301, 446, 116, 14),
    Line("Comb Range", 1313, 480, 93, 18),
    Line("Apply to All", 1302, 509, 90, 16),
    Line("%Start", 1273, 533, 40, 16),
    Line("0", 1398, 533, 12, 18),
    Line("%End", 1270, 586, 40, 16),
    Line("100", 1406, 586, 24, 18),
    Line("Peaks", 1291, 646, 47, 17),
    Line("Inflections", 1385, 646, 80, 17),
    Line("Points", 1279, 680, 46, 16),
    Line("Create Peak Points", 1300, 714, 110, 17),
    Line("Create Inflection Points", 1312, 748, 120, 17),
    Line("Settings", 1285, 789, 60, 18),
    Line("Needle Direction", 1303, 819, 100, 15),
    Line("Inside", 1284, 842, 40, 17),
    Line("Outside", 1361, 842, 48, 17),
    Line("Calculation Method", 1311, 872, 100, 15),
    Line("Curvature Radius of Curvature", 1363, 896, 203, 19),
    Line("Scaling Method", 1299, 926, 100, 15),
    Line("Linear", 1284, 949, 40, 17),
    Line("Logarithmic", 1394, 949, 75, 17),
    Line("OK", 1374, 985, 40, 18),
    Line("Apply", 1446, 985, 44, 18),
    Line("Cancel", 1520, 985, 44, 18),
]


class FakeOp:
    def __init__(self, dialog_lines=None, full_lines=None, pixel=None):
        self.dialog_lines = list(BASE if dialog_lines is None else dialog_lines)
        self.full_lines = list(full_lines or [])
        self.window = Win()
        self.screen_windows = [self.window]
        self.clicks = []
        self.modified = []
        self.keys = []
        self.typed = []
        self.moves = []
        self._pixel = pixel or (lambda x, y: (255, 255, 255))
        self.searched = []

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if full_screen:
            return list(self.full_lines)
        if window is not None and window.title.strip() == CURVE_ANALYSIS_TITLE:
            return list(self.dialog_lines)
        return []

    def click(self, x, y, *, button="left", count=1, **kwargs):
        self.clicks.append((int(x), int(y)))
        return None

    def modified_click(self, x, y, modifiers=("shift",), **kwargs):
        self.modified.append((int(x), int(y), tuple(modifiers)))
        return None

    def double_click(self, x, y, **kwargs):
        self.clicks.append((int(x), int(y)))
        return None

    def chord(self, keys, **kwargs):
        self.keys.append(keys)
        return None

    def type_text(self, text, **kwargs):
        self.typed.append(str(text))
        return None

    def wait(self, seconds):
        return None

    def move(self, x, y, **kwargs):
        self.moves.append((int(x), int(y)))
        return None

    def focus(self):
        return self.window

    def find_window(self, title, *, timeout=0.0, exact=False):
        for w in self.screen_windows:
            if w.title == title:
                return w
        raise LookupError(title)

    def screenshot(self, window=None, full_screen=False):
        win = window or self.window
        return Shot(win.rect, self._pixel)

    def invoke_search_command(self, name, **kwargs):
        self.searched.append(name)

    def pixel(self, x, y):
        return self._pixel(x, y)


class CurveAnalysisDialogTests(unittest.TestCase):
    def setUp(self):
        self._real_windows = cal.windows
        self.op = FakeOp()
        cal.windows = lambda: list(self.op.screen_windows)

    def tearDown(self):
        cal.windows = self._real_windows

    # ------------------------------------------------------------ presence
    def test_open_finds_existing_dialog_and_constants(self):
        d = CurveAnalysisDialog.open(self.op)
        self.assertTrue(d.exists())
        self.assertEqual(d.window.title, CURVE_ANALYSIS_TITLE)
        self.assertEqual(d.selection.count(), 1)
        self.assertIn("WCS", CURVE_ANALYSIS_PROJECTIONS)
        self.assertIn("Single Curve", CURVE_ANALYSIS_RULES)
        self.assertIn("Curve Analysis (More)", CURVE_ANALYSIS_GEAR_ITEMS)

    def test_open_missing_dialog_raises_without_curve(self):
        self.op.screen_windows = [Win(title="Designcenter Modeling")]
        cal.windows = lambda: list(self.op.screen_windows)
        with self.assertRaises(LookupError):
            CurveAnalysisDialog.open(self.op, timeout=0.3)
        self.assertIn("Curve Analysis", self.op.searched)
        self.op.invoke_search_command = lambda name, **kw: self.op.searched.append(name)
        # restore for tearDown
        self.op.screen_windows = [self.op.window]

    # ----------------------------------------------------------- selection
    def test_selection_pick_and_remove(self):
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.selection.count(), 1)
        count = d.selection.pick(660, 520)
        self.assertEqual(count, 1)
        self.assertIn((1334, 75), self.op.clicks)   # row activates first
        self.assertIn((660, 520), self.op.clicks)
        count = d.selection.remove(660, 520)
        self.assertEqual(count, 1)
        self.assertIn((660, 520, ("shift",)), self.op.modified)

    def test_selection_clear_clicks_the_x_icon(self):
        self.op.dialog_lines = [
            Line("X Select Curve or Edge (3)", 1330, 75, 170, 18),
        ] + [l for l in BASE if not l.text.startswith("Select")]
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.selection.count(), 3)
        d.selection.clear()
        self.assertTrue(any(x < 1300 for x, y in self.op.clicks))

    # ---------------------------------------------------------- projection
    def test_projection_set_mode_clicks_option_text(self):
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.projection.set_mode("Curve Plane"), "Curve Plane")
        self.assertIn((1401, 146), self.op.clicks)
        self.assertEqual(d.projection.set_mode("WCS"), "WCS")
        self.assertIn((1375, 169), self.op.clicks)
        with self.assertRaises(ValueError):
            d.projection.set_mode("Bogus")

    def test_projection_mode_reads_selection_glyph(self):
        self.op.dialog_lines = [
            l for l in BASE if l.text not in ("None", "View", "WCS", "Vector")
        ] + [Line(") Curve Plane", 1401, 146, 84, 18),
             Line("OView", 1281, 169, 40, 18)]
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.projection.mode(), "Curve Plane")

    def test_vector_row_choose_axis_uses_lightning_quick_list(self):
        self.op.dialog_lines = [
            Line("Specify Vector", 1297, 203, 108, 18),
            Line("ZC", 1502, 197, 24, 18),
        ] + BASE
        self.op.full_lines = [
            Line("XC", 1500, 391, 24, 18),
            Line("YC", 1500, 423, 24, 18),
            Line("ZC", 1494, 452, 24, 18),
            Line("-ZC", 1502, 560, 32, 18),
        ]
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.projection.vector.value(), "ZC")
        self.assertEqual(d.projection.vector.choose("-ZC"), "-ZC")
        self.assertIn((1530, 203), self.op.clicks)     # lightning icon
        self.assertIn((1502, 560), self.op.clicks)     # -ZC menu item
        with self.assertRaises(ValueError):
            d.projection.vector.choose("XX")

    def test_vector_row_absent_when_projection_is_none(self):
        d = CurveAnalysisDialog(self.op)
        self.assertFalse(d.projection.vector.exists())

    # -------------------------------------------------------------- display
    def test_display_values(self):
        d = CurveAnalysisDialog(self.op)
        self.assertAlmostEqual(d.display.needle_scale.value(), 645.16)
        self.assertEqual(d.display.number_of_needles.value(), 50.0)
        self.assertEqual(d.display.interior_samples.value(), 0.0)
        self.assertEqual(d.display.max_length_value.value(), 100.0)
        self.assertEqual(d.display.comb_range.start_percent.value(), 0.0)
        self.assertEqual(d.display.comb_range.end_percent.value(), 100.0)
        self.assertEqual(d.display.label_value.value(), "Curvature")
        self.assertEqual(d.display.label_value.mode(), "Curvature")
        self.assertTrue(d.display.comb_range.expanded())

    def test_needle_scale_set_types_value(self):
        d = CurveAnalysisDialog(self.op)
        d.display.needle_scale.set(300)
        self.assertIn("300", self.op.typed)
        self.assertTrue(any(isinstance(k, str) and k == "enter" for k in self.op.keys))

    def test_max_length_enables_and_sets(self):
        d = CurveAnalysisDialog(self.op)
        d.display.set_max_length(40)
        # the checkbox toggle happened at the box left of the label
        label = next(l for l in BASE if l.text == "Max Length")
        box_x = max(1235, label.x - 14)   # clamped to the dialog left edge + 5
        self.assertIn((box_x, label.y + label.height // 2), self.op.clicks)
        self.assertIn("40", self.op.typed)

    def test_checkboxes_toggle_at_box(self):
        d = CurveAnalysisDialog(self.op)
        d.display.peaks.toggle()
        label = next(l for l in BASE if l.text == "Peaks")
        self.assertIn((label.x - 14, label.y + label.height // 2), self.op.clicks)

    def test_checkbox_checked_reads_pixels(self):
        self.op._pixel = lambda x, y: (0, 120, 200)
        d = CurveAnalysisDialog(self.op)
        self.assertTrue(d.display.show_comb.checked())
        self.op._pixel = lambda x, y: (255, 255, 255)
        self.assertFalse(d.display.show_comb.checked())

    def test_label_value_choice_dropdown(self):
        self.op.full_lines = [
            Line("Curvature", 1415, 440, 70, 16),
            Line("Radius of Curvature", 1460, 458, 120, 16),
        ]
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.display.set_label_value("Radius of Curvature"),
                         "Radius of Curvature")
        self.assertIn((1544, 393), self.op.clicks)     # combo arrow
        self.assertIn((1460, 458), self.op.clicks)     # menu item
        with self.assertRaises(ValueError):
            d.display.set_label_value("Bogus")

    def test_comb_range_set_range_sets_both_fields(self):
        d = CurveAnalysisDialog(self.op)
        # the range fields are visible (the fold is expanded in BASE)
        d.display.comb_range.set_range(25, 75)
        self.assertIn("25", self.op.typed)
        self.assertIn("75", self.op.typed)

    # --------------------------------------------------------------- points
    def test_create_points_buttons(self):
        d = CurveAnalysisDialog(self.op)
        d.points.create_peak_points()
        self.assertIn((1300, 714), self.op.clicks)
        d.points.create_inflection_points()
        self.assertIn((1312, 748), self.op.clicks)

    # -------------------------------------------------------------- settings
    def test_settings_radio_merged_line_first_option(self):
        self.op.dialog_lines = [
            l for l in BASE if l.text != "Curvature Radius of Curvature"
        ] + [Line("Curvature Radius of Curvature", 1363, 896, 203, 19)]
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.settings.calculation_method.set_mode("Curvature"),
                         "Curvature")
        # merged OCR line: the first option is clicked at the left part
        self.assertIn((1262 + 25, 896), self.op.clicks)

    def test_settings_radio_merged_line_second_option(self):
        self.op.dialog_lines = [
            l for l in BASE if l.text != "Curvature Radius of Curvature"
        ] + [Line("Curvature Radius of Curvature", 1363, 896, 203, 19)]
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(
            d.settings.calculation_method.set_mode("Radius of Curvature"),
            "Radius of Curvature")
        self.assertIn((1363, 896), self.op.clicks)

    def test_settings_radio_single_option_line(self):
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.settings.needle_direction.set_mode("Inside"), "Inside")
        self.assertIn((1284, 842), self.op.clicks)
        self.assertEqual(d.settings.scaling_method.set_mode("Logarithmic"),
                         "Logarithmic")
        self.assertIn((1394, 949), self.op.clicks)

    def test_settings_radio_mode_reads_glyph(self):
        self.op.dialog_lines = [
            l for l in BASE if l.text not in ("Inside", "Outside", "Linear", "Logarithmic")
        ] + [Line("OInside", 1284, 842, 46, 17), Line(")Outside", 1361, 842, 54, 17),
             Line(")Linear", 1284, 949, 46, 17), Line("OLogarithmic", 1394, 949, 82, 17)]
        d = CurveAnalysisDialog(self.op)
        self.assertEqual(d.settings.needle_direction.mode(), "Outside")
        self.assertEqual(d.settings.scaling_method.mode(), "Linear")

    # ---------------------------------------------------------------- footer
    def test_footer_buttons(self):
        d = CurveAnalysisDialog(self.op)
        d.footer.ok()
        self.assertIn((1374, 985), self.op.clicks)
        d.footer.apply()
        self.assertIn((1446, 985), self.op.clicks)
        d.footer.cancel()
        self.assertIn((1520, 985), self.op.clicks)

    # ----------------------------------------------------------- curve rule
    def test_curve_rule_hud_and_menu(self):
        hud = Line("Tangent Curves", 1022, 232, 88, 17)
        self.op.full_lines = [
            hud,
            Line("Single Curve", 1017, 256, 80, 17),
            Line("Connected Curves", 1031, 279, 100, 17),
            Line("Face Edges", 1013, 323, 66, 17),
        ]
        d = CurveAnalysisDialog(self.op)
        self.assertTrue(d.curve_rule.visible())
        self.assertEqual(d.curve_rule.current(), "Tangent Curves")
        self.assertEqual(d.curve_rule.set_rule("Single Curve"), "Single Curve")
        self.assertIn((978 + 88 - 12, 232), self.op.clicks)   # HUD arrow
        self.assertIn((1017, 256), self.op.clicks)           # menu item
        with self.assertRaises(ValueError):
            d.curve_rule.set_rule("Bogus")

    # -------------------------------------------------------- gear menu
    def test_gear_menu_style_and_collapse(self):
        gear_point = (1244, 12)
        menu_lines = [
            Line("Curve Analysis (Less)", 1317, 34, 120, 16),
            Line("Curve Analysis (More)", 1317, 58, 120, 16),
            Line("Save Favorite", 1300, 91, 80, 16),
            Line("Save Favorite As...", 1310, 115, 110, 16),
            Line("Collapse Dialog", 1300, 149, 90, 16),
            Line("Reset", 1280, 181, 40, 16),
            Line("Help", 1268, 205, 34, 16),
        ]
        # popup OCR only: dialog OCR stays BASE
        self.op.full_lines = menu_lines
        d = CurveAnalysisDialog(self.op)
        menu = d.dialog_options.open_menu()
        self.assertIn("Curve Analysis (Less)", menu.items)
        menu.choose("Curve Analysis (Less)")
        self.assertIn(gear_point, self.op.clicks)
        self.assertIn((1317, 34), self.op.clicks)

    def test_gear_menu_expand_when_collapsed(self):
        self.op.window = Win(height=24)
        self.op.screen_windows = [self.op.window]
        menu_lines = [
            Line("Expand Dialog", 1300, 60, 90, 16),
            Line("Reset", 1280, 90, 40, 16),
            Line("Help", 1268, 115, 34, 16),
        ]
        self.op.full_lines = menu_lines
        d = CurveAnalysisDialog(self.op)
        self.assertTrue(d.dialog_options.collapsed())
        d.dialog_options.expand()
        self.assertIn((1300, 60), self.op.clicks)


if __name__ == "__main__":
    unittest.main()
