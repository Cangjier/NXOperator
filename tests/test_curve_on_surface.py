from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.curve_on_surface import (  # noqa: E402
    CURVE_ON_SURFACE_ALERTS,
    CURVE_ON_SURFACE_CONSTRAINT_DIRECTIONS,
    CURVE_ON_SURFACE_FACE_RULES,
    CURVE_ON_SURFACE_FIT_METHODS,
    CURVE_ON_SURFACE_GEAR_ITEMS,
    CURVE_ON_SURFACE_HEADER_ITEMS,
    CURVE_ON_SURFACE_POINT_MENU_ITEMS,
    CURVE_ON_SURFACE_TITLE,
    CurveOnSurfaceDialog,
    CurveOnSurfaceMethod,
    CurveOnSurfaceMicroposition,
    _locate_checkbox,
    _point_menu_name,
)


class Rect:
    x = 1230
    y = 0
    width = 322
    height = 434


class Win:
    process = "ugraf.exe"
    title = "Curve on Surface"
    rect = Rect()

    def focus(self):
        return True


class Line:
    def __init__(self, text, x, y, width=80, height=16):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.score = 0.99

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class FakeShot:
    class _R:
        x = 0
        y = 0
        width = 1832
        height = 1026

    rect = _R()

    def pixel(self, x, y):
        return (255, 255, 255)


class FakeOp:
    def __init__(self, lines):
        self.lines = list(lines)
        self.clicks = []
        self.waits = 0
        self.texts = []

    def wait(self, seconds=0.0):
        self.waits += 1

    def ocr(self, window=None, region=None, full_screen=False):
        return list(self.lines)

    def click(self, x, y, button="left", count=1):
        self.clicks.append((int(x), int(y), button))

    def move(self, *args):
        pass

    def chord(self, *args, **kwargs):
        pass

    def type_text(self, text):
        self.texts.append(text)

    def screenshot(self, window=None, **kwargs):
        return FakeShot()

    def screenshot_full(self, path=None):
        return FakeShot()

    def pixel(self, x, y):
        return (255, 255, 255)

    def drag(self, *args):
        pass

    def double_click(self, *args):
        pass

    def modified_click(self, *args, **kwargs):
        pass


def make_dialog(lines):
    op = FakeOp(lines)
    # The dialog re-locates its window on every refresh; keep the fake lookup
    # active for the lifetime of the test process.
    patcher = mock.patch(
        "nxoperator.curve_on_surface.find_curve_on_surface_window",
        return_value=Win(),
    )
    patcher.start()
    dialog = CurveOnSurfaceDialog(op, Win())
    return dialog, op


class CurveOnSurfaceConstantsTests(unittest.TestCase):
    def test_open_helper_is_exposed(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_curve_on_surface", None)))

    def test_observed_constants(self):
        self.assertEqual(CURVE_ON_SURFACE_TITLE, "Curve on Surface")
        self.assertEqual(len(CURVE_ON_SURFACE_FACE_RULES), 10)
        self.assertEqual(CURVE_ON_SURFACE_FACE_RULES[:3],
                         ("Single Face", "Tangent Faces", "Adjacent Faces"))
        self.assertEqual(CURVE_ON_SURFACE_FACE_RULES[-3:],
                         ("Boss or Pocket Faces", "Rib Faces", "Slot Faces"))
        self.assertEqual(CURVE_ON_SURFACE_CONSTRAINT_DIRECTIONS,
                         ("Isoparametric", "Sectional"))
        self.assertEqual(CURVE_ON_SURFACE_FIT_METHODS,
                         ("Degree and Segments", "Degree and Tolerance", "Auto Fit"))
        self.assertEqual(CURVE_ON_SURFACE_HEADER_ITEMS,
                         ("Spline", "Line", "Arc/Circle", "Show Shortcuts"))
        self.assertIn("Curve on Surface (Less)", CURVE_ON_SURFACE_GEAR_ITEMS)
        self.assertIn("Expand Dialog", CURVE_ON_SURFACE_GEAR_ITEMS)
        self.assertIn("Delete G1", CURVE_ON_SURFACE_POINT_MENU_ITEMS)
        self.assertIn("Specify Tangent Magnitude", CURVE_ON_SURFACE_POINT_MENU_ITEMS)
        self.assertIn("Closed curve does not support tangent and curvature constraints.",
                      CURVE_ON_SURFACE_ALERTS)

    def test_package_exports(self):
        import nxoperator

        for name in ("CurveOnSurfaceDialog", "CurveOnSurfaceFace",
                     "CurveOnSurfaceSettings", "CurveOnSurfacePointMenu",
                     "open_curve_on_surface", "CURVE_ON_SURFACE_FACE_RULES"):
            self.assertIn(name, nxoperator.__all__)


class CurveOnSurfaceReadingTests(unittest.TestCase):
    def test_face_and_points_counts(self):
        lines = [
            Line("Select Face (1)", 1244, 111, 106, 19),
            Line("Specify Points (4)", 1244, 208, 122, 20),
        ]
        dialog, _op = make_dialog(lines)
        with mock.patch(
            "nxoperator.curve_on_surface.find_curve_on_surface_window",
            return_value=Win(),
        ):
            self.assertEqual(dialog.face.count(), 1)
            self.assertEqual(dialog.points.count(), 4)

    def test_fit_method_value_maps_ocr_truncation(self):
        cases = {
            "Degree and Segme": "Degree and Segments",
            "Degree and Tolera": "Degree and Tolerance",
            "Auto Fit": "Auto Fit",
        }
        for shown, expected in cases.items():
            lines = [
                Line("Method", 1243, 513, 50, 16),
                Line(shown, 1402, 513, 118, 18),
            ]
            dialog, _op = make_dialog(lines)
            with mock.patch(
                "nxoperator.curve_on_surface.find_curve_on_surface_window",
                return_value=Win(),
            ):
                self.assertEqual(dialog.settings.method.value(), expected)

    def test_auto_fit_detected_from_rows_when_value_ocr_garbled(self):
        lines = [
            Line("Method", 1243, 513, 50, 16),
            Line("Minimum Degree", 1243, 539, 106, 18),
            Line("Maximum Degree", 1242, 564, 110, 17),
            Line("Maximum Segments", 1243, 589, 123, 18),
        ]
        dialog, _op = make_dialog(lines)
        with mock.patch(
            "nxoperator.curve_on_surface.find_curve_on_surface_window",
            return_value=Win(),
        ):
            self.assertEqual(dialog.settings.method.value(), "Auto Fit")

    def test_values_read_numeric_rows(self):
        lines = [
            Line("Degree", 1243, 540, 48, 17),
            Line("7", 1502, 538, 13, 19),
            Line("Segments", 1243, 564, 62, 19),
            Line("1", 1503, 564, 11, 18),
            Line("Distance Tolerance", 1243, 589, 114, 16),
            Line("0.010", 1456, 588, 54, 19),
            Line("Angle Tolerance", 1243, 614, 99, 17),
            Line("0.500", 1455, 612, 53, 22),
        ]
        dialog, _op = make_dialog(lines)
        with mock.patch(
            "nxoperator.curve_on_surface.find_curve_on_surface_window",
            return_value=Win(),
        ):
            values = dialog.settings.values()
        self.assertEqual(values["degree"], 7.0)
        self.assertEqual(values["segments"], 1.0)
        self.assertEqual(values["distance_tolerance"], 0.01)
        self.assertEqual(values["angle_tolerance"], 0.5)
        self.assertIsNone(values["minimum_degree"])

    def test_microposition_rate_parser(self):
        for text, expected in (("Rate: 25%", 25.0), ("Rate: 2%", 2.0),
                               ("Rate: 100%", 100.0), ("Rate: 10%", 10.0)):
            dialog, _op = make_dialog([Line(text, 1260, 382, 70, 16)])
            with mock.patch(
                "nxoperator.curve_on_surface.find_curve_on_surface_window",
                return_value=Win(),
            ):
                self.assertEqual(dialog.microposition.rate(), expected)

    def test_header_value(self):
        lines = [Line("Spline", 1265, 40, 42, 19)]
        dialog, _op = make_dialog(lines)
        with mock.patch(
            "nxoperator.curve_on_surface.find_curve_on_surface_window",
            return_value=Win(),
        ):
            self.assertEqual(dialog.header.value(), "Spline")

    def test_style_less_and_more(self):
        less_lines = [Line("Face", 1256, 78, 37, 17),
                      Line("Select Face (0)", 1244, 111, 106, 19)]
        more_lines = less_lines + [
            Line("Inferred Constraint Settings", 1257, 271, 194, 19),
            Line("Settings", 1256, 325, 61, 20),
        ]
        for lines, expected in ((less_lines, "Less"), (more_lines, "More")):
            dialog, _op = make_dialog(lines)
            with mock.patch(
                "nxoperator.curve_on_surface.find_curve_on_surface_window",
                return_value=Win(),
            ):
                self.assertEqual(dialog.dialog_options.style(), expected)

    def test_unknown_values_raise(self):
        dialog, _op = make_dialog([])
        self.assertIsNone(dialog.settings.method.value())
        with self.assertRaises(ValueError):
            dialog.dialog_options.set_style("Compact")
        with self.assertRaises(ValueError):
            dialog.inferred.set_direction("Radial")


class CurveOnSurfaceInteractionTests(unittest.TestCase):
    def test_closed_toggle_clicks_check_box(self):
        lines = [Line("Closed", 1260, 238, 46, 17)]
        dialog, op = make_dialog(lines)
        with mock.patch(
            "nxoperator.curve_on_surface.find_curve_on_surface_window",
            return_value=Win(),
        ):
            dialog.closed.toggle()
        self.assertTrue(op.clicks)
        x, y, button = op.clicks[0]
        self.assertEqual(button, "left")
        self.assertTrue(1240 <= x <= 1262)
        self.assertTrue(238 <= y <= 258)

    def test_points_add_clicks_viewport_and_counts(self):
        class GrowingOp(FakeOp):
            def __init__(self):
                super().__init__([])
                self.count = 0

            def ocr(self, window=None, region=None, full_screen=False):
                return [Line("Specify Points (%d)" % self.count, 1262, 209, 104, 18)]

            def click(self, x, y, button="left", count=1):
                super().click(x, y, button)
                if x < 1200:
                    self.count += 1

        op = GrowingOp()
        with mock.patch(
            "nxoperator.curve_on_surface.find_curve_on_surface_window",
            return_value=Win(),
        ):
            dialog = CurveOnSurfaceDialog(op, Win())
            dialog.points.activate()
            self.assertEqual(dialog.points.add(900, 620), 1)
            self.assertEqual(dialog.points.add(960, 540), 2)
        self.assertEqual(op.clicks[-1], (960, 540, "left"))

    def test_point_menu_names(self):
        self.assertEqual(_point_menu_name("Seect from List.."), "Select from List...")
        self.assertEqual(_point_menu_name("Infer G1"), "Infer G1")
        self.assertEqual(_point_menu_name("Infer G2"), "Infer G2")
        self.assertEqual(_point_menu_name("Specify Tangent Magnitude"),
                         "Specify Tangent Magnitude")
        self.assertEqual(_point_menu_name("Switch to Isoparametric Constraint"),
                         "Switch to Isoparametric Constraint")
        self.assertEqual(_point_menu_name("Switch to Sectional Constraint"),
                         "Switch to Sectional Constraint")
        self.assertEqual(_point_menu_name("Delete G1"), "Delete G1")
        self.assertEqual(_point_menu_name("Delete G2"), "Delete G2")
        self.assertEqual(_point_menu_name("Delete Point"), "Delete Point")
        self.assertIsNone(_point_menu_name("Hide Parents"))

    def test_method_object_requires_known_name(self):
        dialog, _op = make_dialog([])
        method = dialog.settings.method
        self.assertIsInstance(method, CurveOnSurfaceMethod)
        with self.assertRaises(ValueError):
            method.set_mode("Spline")

    def test_microposition_object_requires_rate_row(self):
        dialog, _op = make_dialog([])
        micro = dialog.microposition
        self.assertIsInstance(micro, CurveOnSurfaceMicroposition)
        with self.assertRaises(LookupError):
            micro.rate()

    def test_locate_checkbox_returns_none_without_box(self):
        class Shot(FakeShot):
            pass

        class Op(FakeOp):
            def screenshot(self, window=None, **kwargs):
                return Shot()

        self.assertIsNone(_locate_checkbox(Op([]), Win(), Line("Closed", 1260, 238)))


if __name__ == "__main__":
    unittest.main()
