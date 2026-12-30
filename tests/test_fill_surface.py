"""Offline tests for the NX 2606 Fill Surface dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.fill_surface import (  # noqa: E402
    FILL_SURFACE_CONTINUITIES,
    FILL_SURFACE_EDGE_CONTINUITIES,
    FILL_SURFACE_GEAR_ITEMS,
    FILL_SURFACE_METHODS,
    FILL_SURFACE_RULES,
    FILL_SURFACE_SLIDER_MAX,
    FillSurfaceBoundary,
    FillSurfaceChoice,
    FillSurfaceDialog,
    FillSurfaceFacet,
    FillSurfaceFullness,
    FillSurfaceMenu,
    FillSurfaceSelection,
    FillSurfaceShapeControl,
    FillSurfaceSlider,
    FillSurfaceValue,
    _continuity_text,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Fill Surface"
    process = "ugraf.exe"
    rect = _Rect(1230, 0, 322, 486)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=80, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _Shot:
    def __init__(self, rect=None):
        self.rect = rect

    def pixel(self, x, y):
        return (255, 255, 255)


class _FakeOp:
    def __init__(self, lines):
        self.lines = list(lines)
        self.calls = []
        self.window = _Win()

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(self.lines)

    def screenshot(self, window=None, path=None):
        return _Shot(self.window.rect)

    def screenshot_full(self, path=None):
        return _Shot()

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))

    def double_click(self, *args, **kwargs):
        self.calls.append(("double_click", args))

    def type_text(self, *args, **kwargs):
        self.calls.append(("type_text", args))

    def right_click(self, *args, **kwargs):
        self.calls.append(("right_click", args))


def _lines():
    return [
        _Line("Fill Surface", 1260, 4, 92, 16),
        _Line("Boundary", 1255, 30, 70, 20),
        _Line("Select Curve (4)", 1255, 62, 116, 23),
        _Line("Curve", 1247, 95, 44, 21),
        _Line("Continuity", 1397, 92, 68, 25),
        _Line("Curve1", 1245, 115, 60, 20),
        _Line("G0", 1395, 115, 25, 22),
        _Line("Curve2", 1245, 136, 60, 20),
        _Line("G0", 1395, 136, 25, 22),
        _Line("Curve3", 1245, 156, 60, 20),
        _Line("G0", 1395, 156, 25, 22),
        _Line("Curve4", 1245, 176, 60, 20),
        _Line("G0", 1395, 176, 25, 22),
        _Line("Shape Control", 1241, 307, 118, 19),
        _Line("Method", 1241, 337, 54, 20),
        _Line("Fit to Curves", 1398, 336, 83, 22),
        _Line("Select Curve (0)", 1241, 365, 119, 25),
        _Line("Settings", 1239, 405, 79, 26),
        _Line("Preview", 1236, 434, 70, 23),
        _Line("Show Result", 1441, 434, 80, 22),
        _Line("OK", 1343, 486, 28, 21),
        _Line("Apply", 1407, 483, 45, 28),
        _Line("Cancel", 1477, 484, 50, 24),
    ]


def _settings_lines():
    return [
        _Line("Fill Surface", 1260, 4, 92, 16),
        _Line("Boundary", 1255, 30, 70, 20),
        _Line("Select Curve (4)", 1255, 62, 116, 23),
        _Line("Curve", 1247, 95, 44, 21),
        _Line("Continuity", 1397, 92, 68, 25),
        _Line("Edge1", 1245, 115, 60, 20),
        _Line("G1", 1395, 115, 25, 22),
        _Line("Shape Control", 1241, 307, 118, 19),
        _Line("Method", 1241, 337, 54, 20),
        _Line("None", 1399, 337, 42, 22),
        _Line("Settings", 1239, 371, 79, 25),
        _Line("Patch into Part", 1240, 400, 112, 24),
        _Line("Default Edge Continuity", 1241, 427, 144, 22),
        _Line("G1 (Tangent)", 1397, 425, 87, 25),
        _Line("G0 Tolerance", 1241, 452, 86, 22),
        _Line("0.010 mm", 1451, 450, 89, 28),
        _Line("Preview", 1236, 488, 71, 23),
        _Line("Show Result", 1441, 488, 80, 23),
        _Line("OK", 1326, 538, 57, 24),
        _Line("Apply", 1406, 537, 48, 28),
        _Line("Cancel", 1476, 537, 50, 24),
    ]


class FillSurfaceObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_fill_surface", None)))

    def test_observed_catalogues(self) -> None:
        self.assertEqual(
            FILL_SURFACE_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Sheet Edges",
             "Region Boundary Curves", "Curves in Group", "Infer Curves"))
        self.assertEqual(
            FILL_SURFACE_METHODS,
            ("None", "Fullness", "Fit to Curves", "Fit to Facet Body"))
        self.assertEqual(FILL_SURFACE_CONTINUITIES, ("G0", "G1", "G2"))
        self.assertEqual(
            FILL_SURFACE_EDGE_CONTINUITIES,
            ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)"))
        self.assertEqual(FILL_SURFACE_SLIDER_MAX, 100)
        for item in ("Dialog Options", "Save Favorite",
                     "Save Favorite As...", "Collapse Dialog", "Reset",
                     "Help"):
            self.assertIn(item, FILL_SURFACE_GEAR_ITEMS)
        self.assertIn("Fill Surface (Less)", FILL_SURFACE_GEAR_ITEMS)
        self.assertIn("Fill Surface (More)", FILL_SURFACE_GEAR_ITEMS)

    def test_continuity_normalises_ocr(self) -> None:
        self.assertEqual(_continuity_text("GO"), "G0")
        self.assertEqual(_continuity_text("09"), "G0")
        self.assertEqual(_continuity_text("G1"), "G1")
        self.assertEqual(_continuity_text("G2"), "G2")
        self.assertIsNone(_continuity_text("Delete"))

    def test_rows_read_the_curve_continuity_table(self) -> None:
        dialog = FillSurfaceDialog(_FakeOp(_lines()), _Win())
        self.assertEqual(
            dialog.boundary.rows(),
            [{"curve": "Curve1", "continuity": "G0"},
             {"curve": "Curve2", "continuity": "G0"},
             {"curve": "Curve3", "continuity": "G0"},
             {"curve": "Curve4", "continuity": "G0"}])
        self.assertEqual(dialog.boundary.continuity(0), "G0")

    def test_rows_accept_go_ocr_and_delta_edges(self) -> None:
        lines = _settings_lines()
        dialog = FillSurfaceDialog(_FakeOp(lines), _Win())
        self.assertEqual(dialog.boundary.rows(),
                         [{"curve": "Edge1", "continuity": "G1"}])

    def test_selection_count_prefers_parenthesised_count(self) -> None:
        dialog = FillSurfaceDialog(_FakeOp(_lines()), _Win())
        self.assertEqual(dialog.boundary.select.count(), 4)
        self.assertEqual(dialog.boundary.count(), 4)

    def test_method_and_interior_selection_row(self) -> None:
        dialog = FillSurfaceDialog(_FakeOp(_lines()), _Win())
        self.assertEqual(dialog.shape_control.method.mode(), "Fit to Curves")
        # boundary row is the first Select Curve; the Fit to Curves row is second
        self.assertEqual(dialog.boundary.select.count(), 4)
        self.assertEqual(dialog.shape_control.fit_curves.select.count(), 0)

    def test_settings_values(self) -> None:
        dialog = FillSurfaceDialog(_FakeOp(_settings_lines()), _Win())
        values = dialog.settings.values()
        self.assertFalse(values["patch_into_part"])
        self.assertEqual(values["default_edge_continuity"], "G1 (Tangent)")
        self.assertEqual(values["g0_tolerance"], 0.01)

    def test_settings_choice_normalises_ocr_menu(self) -> None:
        class _MenuOp(_FakeOp):
            def ocr(self, window=None, full_screen=False, region=None, **kwargs):
                lines = list(self.lines)
                lines.append(_Line("GO (Position)", 1419, 447, 85, 20))
                lines.append(_Line("G2 (Curvature)", 1398, 488, 90, 20))
                return lines

        op = _MenuOp(_settings_lines())
        dialog = FillSurfaceDialog(op, _Win())
        choice = dialog.settings.default_edge_continuity
        menu = choice.open_menu()
        self.assertTrue(any("GO (Position)" == item for item in menu.items))
        choice.set_mode("G0 (Position)")
        self.assertTrue(any(call[0] == "click" for call in op.calls))

    def test_fullness_reads_and_sets_the_offset(self) -> None:
        lines = _settings_lines()
        lines += [
            _Line("Fullness", 1398, 337, 56, 22),
            _Line("Control Point Offset", 1242, 365, 122, 19),
            _Line("5", 1402, 366, 11, 15),
            _Line("mm", 1479, 368, 30, 15),
        ]
        op = _FakeOp(lines)
        dialog = FillSurfaceDialog(op, _Win())
        self.assertEqual(dialog.shape_control.fullness.value(), 5.0)
        dialog.shape_control.fullness.set(7)
        self.assertTrue(any(call[0] in ("click", "double_click", "type_text")
                            for call in op.calls))

    def test_facet_sliders_read_above_values(self) -> None:
        lines = _settings_lines()
        lines += [
            _Line("Fit to Facet Body", 1398, 337, 106, 22),
            _Line("Select Facet Body (1)", 1242, 365, 149, 25),
            _Line("50", 1455, 395, 24, 20),
            _Line("Area of Control", 1242, 417, 97, 20),
            _Line("1", 1405, 414, 10, 18),
            _Line("100", 1511, 430, 31, 20),
            _Line("50", 1456, 462, 22, 19),
            _Line("Attraction", 1240, 482, 66, 23),
            _Line("1", 1405, 480, 10, 18),
            _Line("100", 1511, 498, 31, 21),
            _Line("Maximum Error:", 1240, 527, 103, 22),
            _Line("Average Error:", 1240, 552, 96, 24),
        ]
        dialog = FillSurfaceDialog(_FakeOp(lines), _Win())
        facet = dialog.shape_control.facet
        self.assertEqual(facet.facet_body.count(), 1)
        self.assertEqual(facet.area_of_control.value(), 50.0)
        self.assertEqual(facet.attraction.value(), 50.0)
        op = _FakeOp(lines)
        dialog = FillSurfaceDialog(op, _Win())
        dialog.shape_control.facet.area_of_control.set(75)
        self.assertTrue(any(call[0] == "click" for call in op.calls))

    def test_slider_rejects_out_of_range(self) -> None:
        dialog = FillSurfaceDialog(_FakeOp(_settings_lines()), _Win())
        slider = FillSurfaceSlider(dialog, "Area of Control")
        with self.assertRaises(ValueError):
            slider.set(101)

    def test_continuity_menu_normalises_go(self) -> None:
        lines = _settings_lines()
        lines += [
            _Line("09", 1420, 130, 30, 20),
            _Line("G1", 1420, 150, 30, 20),
            _Line("G2", 1420, 170, 30, 20),
            _Line("Delete", 1420, 190, 50, 20),
        ]
        op = _FakeOp(lines)
        dialog = FillSurfaceDialog(op, _Win())
        menu = FillSurfaceMenu(dialog, 100, lines[-4:], (1300, 10))
        self.assertEqual(menu.items, ["09", "G1", "G2", "Delete"])
        line = menu._line("G0", exact=True, index=0)
        self.assertEqual(line.text, "09")


if __name__ == "__main__":
    unittest.main()
