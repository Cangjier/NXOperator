from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import divide_curve as dc  # noqa: E402
from nxoperator.divide_curve import (  # noqa: E402
    DIVIDE_CURVE_BOUNDING_OBJECT_TYPES,
    DIVIDE_CURVE_CORNER_METHODS,
    DIVIDE_CURVE_KNOT_METHODS,
    DIVIDE_CURVE_MESSAGES,
    DIVIDE_CURVE_MODES,
    DIVIDE_CURVE_SEGMENT_LENGTH_METHODS,
    DIVIDE_CURVE_TITLE,
    DivideCurveDialog,
)


class Line:
    def __init__(self, text, x=0, y=0, w=80, h=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = w
        self.height = h

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Op:
    def __init__(self):
        self.clicks = []
        self.typed = []
        self.chords = []
        self.waits = []
        self.full = []
        self.window_ocr = {}
        self.default_window_ocr = []
        self.searched = None
        self.clicked_result = None
        self.on_click = None
        self.search_results = []

    def wait(self, value):
        self.waits.append(value)

    def focus(self):
        pass

    def click(self, x, y, *, button="left", count=1):
        self.clicks.append((x, y, count))
        if self.on_click is not None:
            self.on_click(x, y)

    def type_text(self, text):
        self.typed.append(text)

    def chord(self, keys):
        self.chords.append(keys)

    def ocr(self, window=None, **kwargs):
        if kwargs.get("full_screen"):
            return list(self.full)
        if window is not None and id(window) in self.window_ocr:
            return list(self.window_ocr[id(window)])
        return list(self.default_window_ocr)

    def search(self, query, settle=0.0):
        self.searched = query
        return list(self.search_results)

    def click_search_result(self, name):
        self.clicked_result = name


def make_window(title="Divide Curve", x=1230, y=0, width=322, height=311):
    rect = SimpleNamespace(x=x, y=y, width=width, height=height,
                           right=x + width, bottom=y + height)
    return SimpleNamespace(title=title, process="ugraf.exe", rect=rect,
                           focus=lambda: None)


def make_dialog(lines, *, op=None, window=None, height=311):
    op = op or Op()
    window = window or make_window(height=height)
    op.window_ocr[id(window)] = list(lines)
    dialog = DivideCurveDialog.__new__(DivideCurveDialog)
    dialog.op = op
    dialog.window = window
    dialog.last_messages = []
    dialog.refresh = lambda: None
    dialog.curve = dc.DivideCurveCurve(dialog)
    dialog.segments = dc.DivideCurveSegments(dialog)
    dialog.arc = dc.DivideCurveArcSegments(dialog)
    dialog.knots = dc.DivideCurveKnots(dialog)
    dialog.corners = dc.DivideCurveCorners(dialog)
    dialog.bounding = dc.DivideCurveBounding(dialog)
    dialog.footer = dc.DivideCurveFooter(dialog)
    dialog.title_bar = dc.DivideCurveTitleBar(dialog)
    dialog.dialog_options = dialog.title_bar
    return dialog, op, window


class DivideCurveConstantsTests(unittest.TestCase):
    def test_open_helper_is_exposed(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_divide_curve", None)))

    def test_observed_constants(self):
        self.assertEqual(DIVIDE_CURVE_TITLE, "Divide Curve")
        self.assertEqual(DIVIDE_CURVE_MODES, (
            "Equal Segments", "By Bounding Objects", "Arc Length Segments",
            "At Knot Point", "At Corners"))
        self.assertEqual(DIVIDE_CURVE_SEGMENT_LENGTH_METHODS,
                         ("Equal Parameter", "Equal Arc Length"))
        self.assertEqual(DIVIDE_CURVE_KNOT_METHODS,
                         ("By Knot Number", "Select Knot Point", "All Knot Points"))
        self.assertEqual(DIVIDE_CURVE_CORNER_METHODS,
                         ("By Corner Number", "Select Corner", "All Corners"))
        self.assertEqual(DIVIDE_CURVE_BOUNDING_OBJECT_TYPES,
                         ("Existing Curve", "Project Point", "Line by 2 Points",
                          "Point and Vector", "By Plane"))
        self.assertIn("Defining points and associated dimensions will be deleted.",
                      DIVIDE_CURVE_MESSAGES["defining_points"])
        self.assertIn("Creation parameters will be removed from curve.",
                      DIVIDE_CURVE_MESSAGES["creation_parameters"])

    def test_objects_import_from_package(self):
        from nxoperator import (  # noqa: F401
            DivideCurveArcSegments, DivideCurveBounding, DivideCurveCorners,
            DivideCurveCurve, DivideCurveDialog as D, DivideCurveFooter,
            DivideCurveKnots, DivideCurveSegments, DivideCurveTitleBar,
            open_divide_curve,
        )
        self.assertTrue(all(x is not None for x in (
            D, DivideCurveSegments, DivideCurveArcSegments, DivideCurveKnots,
            DivideCurveCorners, DivideCurveBounding, DivideCurveFooter,
            DivideCurveTitleBar, DivideCurveCurve, open_divide_curve)))


class DivideCurveLayoutTests(unittest.TestCase):
    def test_combo_layout_and_mode(self):
        dialog, _op, _w = make_dialog([
            Line("Divide Curve", 1256, 2),
            Line("Equal Segments", 1260, 41),
            Line("Curve", 1256, 86),
            Line("Segments", 1258, 162),
            Line("Segment Length", 1258, 195),
            Line("Equal Parameter", 1450, 195),
            Line("Number of Segments", 1258, 221),
            Line("4", 1518, 221),
        ])
        self.assertFalse(dialog.shortcuts_shown())
        self.assertEqual(dialog.mode(), "Equal Segments")
        self.assertEqual(dialog.segments.segment_length(), "Equal Parameter")
        self.assertEqual(dialog.segments.number_of_segments(), 4)

    def test_icon_layout_has_no_mode_text(self):
        dialog, _op, _w = make_dialog([
            Line("Divide Curve", 1256, 2),
            Line("f", 1360, 41), Line("(7", 1420, 41),
            Line("Curve", 1256, 99),
            Line("Segments", 1258, 175),
            Line("Segment Length", 1258, 205),
            Line("Equal Arc Length", 1450, 205),
            Line("Number of Segments", 1258, 231),
            Line("3", 1518, 231),
        ])
        self.assertTrue(dialog.shortcuts_shown())
        self.assertIsNone(dialog.mode())
        self.assertEqual(dialog.segments.segment_length(), "Equal Arc Length")
        self.assertEqual(dialog.segments.number_of_segments(), 3)

    def test_field_label_prefers_left_column(self):
        dialog, _op, _w = make_dialog([
            Line("Method", 1250, 195), Line("By Knot Number", 1410, 195),
            Line("Knot Number", 1250, 221), Line("2", 1518, 221),
        ])
        self.assertEqual(dialog.field_label("Knot Number").x, 1250)
        self.assertEqual(dialog.number("Knot Number"), 2)

    def test_arc_values(self):
        dialog, _op, _w = make_dialog([
            Line("Arc Length", 1250, 195), Line("50.0000", 1480, 195),
            Line("Number of Segments", 1258, 218), Line("16", 1518, 218),
            Line("Partial Length", 1258, 242), Line("36.167425", 1480, 242),
        ])
        self.assertEqual(dialog.arc.arc_length(), 50.0)
        self.assertEqual(dialog.arc.number_of_segments(), 16.0)
        self.assertEqual(dialog.arc.partial_length(), 36.167425)

    def test_knot_method_and_number(self):
        dialog, _op, _w = make_dialog([
            Line("Method", 1250, 195), Line("By Knot Number", 1410, 195),
            Line("Knot Number", 1250, 221), Line("2", 1518, 221),
        ])
        self.assertEqual(dialog.knots.method(), "By Knot Number")
        self.assertEqual(dialog.knots.number(), 2)

    def test_method_tolerates_ocr_noise(self):
        dialog, _op, _w = make_dialog([
            Line("Method", 1250, 195), Line("By I Knot Number", 1410, 195),
            Line("Knot Number", 1250, 221), Line("1", 1518, 221),
        ])
        self.assertEqual(dialog.knots.method(), "By Knot Number")

    def test_corner_method_select_point_count(self):
        dialog, _op, _w = make_dialog([
            Line("Method", 1250, 195), Line("Select Corner", 1420, 195),
            Line("Select Point (1)", 1256, 221),
        ])
        self.assertEqual(dialog.corners.method(), "Select Corner")
        self.assertEqual(dialog.corners.points(), 1)

    def test_bounding_type_and_intersection_row(self):
        dialog, _op, _w = make_dialog([
            Line("Object", 1250, 195), Line("Existing Curve", 1420, 195),
            Line("Select Object (1)", 1256, 221),
            Line("Specify Intersection", 1256, 255),
        ])
        self.assertEqual(dialog.bounding.object_type(), "Existing Curve")
        self.assertTrue(dialog.bounding.intersection_required())
        self.assertEqual(dialog.state()["bounding_object"], "Existing Curve")


class DivideCurveInteractionTests(unittest.TestCase):
    def test_set_mode_clicks_popup_item(self):
        dialog, op, _w = make_dialog([Line("Curve", 1256, 90)])
        op.full = [Line("Equal Segments", 1280, 70),
                   Line("By Bounding Objects", 1280, 90),
                   Line("Arc Length Segments", 1280, 110)]
        result = dialog.set_mode("by bounding objects")
        self.assertEqual(result, "By Bounding Objects")
        self.assertEqual(op.clicks[-1], (1320, 99, 1))

    def test_set_mode_rejects_unknown(self):
        dialog, _op, _w = make_dialog([])
        with self.assertRaises(ValueError):
            dialog.set_mode("Split")

    def test_toggle_hide_shortcuts(self):
        dialog, op, _w = make_dialog([Line("Curve", 1256, 90)])
        op.full = [Line("Equal Segments", 1280, 70),
                   Line("Hide Shortcuts", 1280, 170)]
        shown = dialog.toggle_show_shortcuts()
        self.assertTrue(shown)
        self.assertEqual(op.clicks[-1], (1320, 179, 1))

    def test_set_segment_length_chooses_item(self):
        dialog, op, _w = make_dialog([
            Line("Segment Length", 1250, 195), Line("Equal Parameter", 1450, 195)])
        op.full = [Line("Equal Parameter", 1450, 200),
                   Line("Equal Arc Length", 1450, 222)]
        self.assertEqual(dialog.segments.set_segment_length("equal arc length"),
                         "Equal Arc Length")
        self.assertEqual(op.clicks[-1], (1490, 231, 1))

    def test_set_number_of_segments_double_click_type_tab(self):
        dialog, op, _w = make_dialog([
            Line("Number of Segments", 1258, 221), Line("2", 1518, 221)])
        dialog.segments.set_number_of_segments(4)
        self.assertEqual(op.clicks[-1], (1506, 230, 2))
        self.assertEqual(op.typed, ["4"])
        self.assertEqual(op.chords, ["tab"])

    def test_set_knot_number_uses_field_label(self):
        dialog, op, _w = make_dialog([
            Line("Method", 1250, 195), Line("By Knot Number", 1410, 195),
            Line("Knot Number", 1250, 221), Line("1", 1518, 221)])
        dialog.knots.set_number(2)
        self.assertEqual(op.clicks[-1], (1506, 230, 2))
        self.assertEqual(op.typed, ["2"])

    def test_set_corner_number_and_method(self):
        dialog, op, _w = make_dialog([
            Line("Method", 1250, 195), Line("By Corner Number", 1410, 195),
            Line("Corner Number", 1250, 221), Line("1", 1518, 221)])
        dialog.corners.set_number(2)
        self.assertEqual(op.typed, ["2"])
        op.full = [Line("By Corner Number", 1420, 200),
                   Line("Select Corner", 1420, 222),
                   Line("All Corners", 1420, 244)]
        self.assertEqual(dialog.corners.set_method("All Corners"), "All Corners")
        self.assertEqual(op.clicks[-1], (1460, 253, 1))

    def test_bounding_object_type_switch(self):
        dialog, op, _w = make_dialog([
            Line("Object", 1250, 195), Line("Existing Curve", 1420, 195)])
        op.full = [Line("Existing Curve", 1420, 200),
                   Line("Project Point", 1420, 222),
                   Line("Line by 2 Points", 1420, 244),
                   Line("Point and Vector", 1420, 266),
                   Line("By Plane", 1420, 288)]
        self.assertEqual(dialog.bounding.set_object_type("By Plane"), "By Plane")
        self.assertEqual(op.clicks[-1], (1460, 297, 1))

    def test_list_lines_filter(self):
        dialog, _op, _w = make_dialog([
            Line("List", 1256, 250),
            Line("Object Existing Curve", 1270, 275),
            Line("New", 1260, 295),
            Line("OK", 1320, 330),
        ], height=400)
        rows = dialog.bounding.list_lines()
        self.assertIn("Object Existing Curve", rows)
        self.assertIn("New", rows)
        self.assertNotIn("OK", rows)


class DivideCurvePromptAndFooterTests(unittest.TestCase):
    def test_handle_messages_ok_then_yes(self):
        dialog, op, main = make_dialog([])
        box1 = make_window(width=421, height=115, y=432)
        box2 = make_window(width=366, height=133, y=423)
        op.window_ocr[id(box1)] = [
            Line("Divide Curve", 750, 440),
            Line("Defining points and associated dimensions will be deleted.", 800, 480),
            Line("OK", 900, 515),
        ]
        op.window_ocr[id(box2)] = [
            Line("Divide Curve", 740, 430),
            Line("Creation parameters will be removed from curve.", 800, 470),
            Line("Do you want to continue?", 800, 490),
            Line("Yes", 760, 520), Line("No", 1050, 520),
        ]
        state = {"windows": [main, box1, box2]}

        def on_click(x, y):
            if (x, y) == (940, 524):
                state["windows"].remove(box1)
            elif (x, y) == (800, 529):
                state["windows"].remove(box2)

        op.on_click = on_click
        with patch.object(dc, "windows", lambda: list(state["windows"])):
            seen = dialog.handle_messages(answer="Yes", timeout=2.0)
        self.assertEqual(len(seen), 2)
        self.assertIn("Defining points and associated dimensions will be deleted.", seen[0])
        self.assertIn("Creation parameters will be removed from curve.", seen[1])
        self.assertEqual(op.clicks[-2:], [(940, 524, 1), (800, 529, 1)])

    def test_curve_pick_answers_prompt_yes(self):
        dialog, op, main = make_dialog([
            Line("Divide Curve", 1256, 2),
            Line("Select Curve (0)", 1256, 120),
        ])
        box = make_window(width=366, height=133, y=423)
        op.window_ocr[id(box)] = [
            Line("Divide Curve", 740, 430),
            Line("Creation parameters will be removed from curve.", 800, 470),
            Line("Yes", 760, 520), Line("No", 1050, 520),
        ]
        state = {"windows": [main], "count": 0}

        def on_click(x, y):
            if (x, y) == (799, 300):
                state["windows"] = [main, box]
            elif (x, y) == (800, 529):
                state["windows"] = [main]
                state["count"] = 1
                op.window_ocr[id(main)] = [
                    Line("Divide Curve", 1256, 2),
                    Line("Select Curve (1)", 1256, 120),
                ]

        op.on_click = on_click
        with patch.object(dc, "windows", lambda: list(state["windows"])):
            value = dialog.curve.pick(799, 300)
        self.assertEqual(value, 1)
        self.assertTrue(any("Creation parameters" in " ".join(m) for m in dialog.last_messages))

    def test_footer_ok_closes_dialog(self):
        dialog, op, main = make_dialog([
            Line("Divide Curve", 1256, 2), Line("OK", 1340, 270)])
        state = {"windows": [main]}

        def on_click(x, y):
            if (x, y) == (1340 + 40, 270 + 9):
                state["windows"] = []

        op.on_click = on_click
        with patch.object(dc, "windows", lambda: list(state["windows"])):
            self.assertTrue(dialog.footer.ok(timeout=2.0))

    def test_footer_ok_stays_open_when_invalid(self):
        dialog, op, main = make_dialog([
            Line("Divide Curve", 1256, 2), Line("OK", 1340, 270)])
        with patch.object(dc, "windows", lambda: [main]):
            self.assertFalse(dialog.footer.ok(timeout=0.4))

    def test_footer_apply_keeps_dialog(self):
        dialog, op, main = make_dialog([
            Line("Divide Curve", 1256, 2), Line("Apply", 1410, 270)])
        with patch.object(dc, "windows", lambda: [main]):
            messages = dialog.footer.apply(settle=0.0)
        self.assertEqual(messages, [])
        self.assertIn((1450, 279, 1), op.clicks)

    def test_title_bar_offsets(self):
        dialog, op, _w = make_dialog([])
        dialog.title_bar.undo()
        self.assertEqual(op.clicks[-1][:2], (1230 + 267, 11))
        dialog.title_bar.help()
        self.assertEqual(op.clicks[-1][:2], (1230 + 284, 11))
        dialog.title_bar.close()
        self.assertEqual(op.clicks[-1][:2], (1230 + 305, 11))

    def test_open_uses_search_and_finds_dialog(self):
        op = Op()
        window = make_window()
        state = {"windows": []}
        op.search_results = [SimpleNamespace(name="Divide Curve", center=(1540, 90))]

        def on_result(name):
            op.clicked_result = name
            state["windows"] = [window]

        op.click_search_result = on_result
        with patch.object(dc, "windows", lambda: list(state["windows"])):
            dialog = DivideCurveDialog.open(op, timeout=1.0)
        self.assertEqual(op.searched, "Divide Curve")
        self.assertEqual(op.clicked_result, "Divide Curve")
        self.assertIs(dialog.window, window)


if __name__ == "__main__":
    unittest.main()
