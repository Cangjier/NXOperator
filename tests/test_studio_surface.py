"""Offline tests for the NX 2606 Studio Surface dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.studio_surface import (  # noqa: E402
    STUDIO_SURFACE_ALIGNMENTS,
    STUDIO_SURFACE_BODY_TYPES,
    STUDIO_SURFACE_CONTINUITY,
    STUDIO_SURFACE_FLOW_DIRECTIONS,
    STUDIO_SURFACE_GEAR_ITEMS,
    STUDIO_SURFACE_REBUILD,
    STUDIO_SURFACE_RULES,
    STUDIO_SURFACE_STYLES,
    STUDIO_SURFACE_TOLERANCES,
    STUDIO_SURFACE_TRANSITIONS,
    STUDIO_SURFACE_TRANSITIONS_GUIDED,
    StudioSurfaceDialog,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Studio Surface"
    process = "ugraf.exe"
    rect = _Rect(1235, 0, 322, 1130)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=100, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _Shot:
    def __init__(self, rect=None, colour=(255, 255, 255)):
        self.rect = rect
        self.colour = colour

    def pixel(self, x, y):
        return self.colour


class _FakeOp:
    def __init__(self, lines):
        self.lines = list(lines)
        self.calls = []
        self.window = _Win()

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(self.lines)

    def screenshot_full(self, path=None):
        return _Shot()

    def screenshot(self, window=None, path=None):
        return _Shot(self.window.rect)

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


def _default_lines():
    return [
        _Line("Studio Surface", 1240, 4, 92, 16),
        _Line("Section (Primary) Curves", 1244, 29, 180, 20),
        _Line("Select Curve (2)", 1256, 63, 118, 20),
        _Line("Specify Origin Curve", 1246, 99, 126, 20),
        _Line("Add New Section", 1245, 128, 109, 20),
        _Line("Section List", 1254, 158, 86, 20),
        _Line("Guide (Cross) Curves", 1244, 193, 170, 20),
        _Line("Select Curve (0)", 1246, 227, 118, 20),
        _Line("Specify Origin Curve", 1246, 262, 126, 20),
        _Line("Add New Guide", 1245, 293, 100, 20),
        _Line("Guide List", 1253, 322, 80, 20),
        _Line("Continuity", 1244, 355, 92, 20),
        _Line("Apply to All", 1245, 385, 95, 20),
        _Line("First Section", 1245, 413, 79, 18),
        _Line("G0 (Position)", 1403, 412, 82, 20),
        _Line("Last Section", 1246, 440, 78, 18),
        _Line("G0 (Position)", 1404, 439, 82, 20),
        _Line("First Guide", 1246, 466, 71, 18),
        _Line("G0 (Position)", 1403, 465, 84, 20),
        _Line("Last Guide", 1246, 493, 70, 18),
        _Line("G0 (Position)", 1404, 494, 82, 20),
        _Line("Flow Direction", 1247, 522, 89, 17),
        _Line("Not Specified", 1403, 519, 89, 20),
        _Line("Output Surface Options", 1245, 555, 160, 20),
        _Line("Settings", 1244, 582, 70, 20),
        _Line("Preview", 1242, 611, 58, 18),
        _Line("Show Result", 1446, 609, 80, 20),
        _Line("OK", 1348, 662, 26, 17),
        _Line("Apply", 1413, 661, 40, 20),
        _Line("Cancel", 1483, 661, 46, 18),
    ]


def _network_lines():
    return [
        _Line("Studio Surface", 1240, 4, 92, 16),
        _Line("Section (Primary) Curves", 1244, 29, 180, 20),
        _Line("Select Curve (1)", 1256, 63, 118, 20),
        _Line("Section List", 1254, 158, 86, 20),
        _Line("Section 1", 1260, 188, 60, 16),
        _Line("Section 2", 1260, 208, 60, 16),
        _Line("Guide (Cross) Curves", 1244, 308, 170, 20),
        _Line("Select Curve (1)", 1252, 342, 118, 20),
        _Line("Guide List", 1254, 437, 80, 20),
        _Line("Guide 1", 1260, 466, 50, 16),
        _Line("Guide 2", 1260, 486, 50, 16),
        _Line("New", 1260, 506, 34, 16),
        _Line("Continuity", 1244, 471 + 100, 92, 20),
        _Line("Apply to All", 1246, 502 + 100, 95, 20),
        _Line("First Section", 1246, 527 + 100, 79, 18),
        _Line("G1 (Tangent)", 1404, 527 + 100, 82, 20),
        _Line("Select Face (0)", 1244, 562 + 78, 110, 18),
        _Line("Last Section", 1245, 554 + 100, 78, 18),
        _Line("G0 (Position)", 1405, 554 + 100, 82, 20),
        _Line("First Guide", 1245, 581 + 100, 71, 18),
        _Line("G0 (Position)", 1404, 581 + 100, 84, 20),
        _Line("Last Guide", 1246, 608 + 100, 70, 18),
        _Line("G0 (Position)", 1404, 608 + 100, 82, 20),
        _Line("Flow Direction", 1246, 635 + 100, 89, 17),
        _Line("Not Specified", 1403, 635 + 100, 89, 20),
        _Line("Output Surface Options", 1245, 671, 160, 20),
        _Line("Settings", 1245, 697, 70, 20),
        _Line("Body Type", 1245, 735 + 40, 70, 18),
        _Line("Solid", 1403, 735 + 40, 40, 18),
        _Line("Split Output along Boundary Curves", 1246, 760 + 40, 220, 18),
        _Line("Single Selection", 1253, 789 + 40, 110, 18),
        _Line("Rebuild", 1251, 850 + 40, 60, 18),
        _Line("None", 1397, 850 + 40, 40, 18),
        _Line("Preview", 1244, 726 + 200, 58, 18),
        _Line("OK", 1349, 777 + 200, 26, 17),
        _Line("Apply", 1413, 777 + 200, 40, 20),
        _Line("Cancel", 1485, 777 + 200, 46, 18),
    ]


class StudioSurfaceObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_studio_surface", None)))

    def test_observed_catalogues(self) -> None:
        self.assertEqual(STUDIO_SURFACE_STYLES, ("Less", "More"))
        self.assertEqual(STUDIO_SURFACE_CONTINUITY,
                         ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)"))
        self.assertEqual(STUDIO_SURFACE_ALIGNMENTS,
                         ("Parameter", "Arc Length", "By Points"))
        self.assertEqual(STUDIO_SURFACE_BODY_TYPES, ("Solid", "Sheet"))
        self.assertEqual(STUDIO_SURFACE_REBUILD,
                         ("None", "Degree and Tolerance", "Auto Fit"))
        self.assertEqual(STUDIO_SURFACE_TOLERANCES,
                         ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)",
                          "Intersection"))
        self.assertEqual(STUDIO_SURFACE_FLOW_DIRECTIONS[0], "Not Specified")
        self.assertIn("Normal to End Sections", STUDIO_SURFACE_TRANSITIONS)
        self.assertIn("Cubic", STUDIO_SURFACE_TRANSITIONS_GUIDED)
        self.assertIn("Infer Curves", STUDIO_SURFACE_RULES)
        self.assertIn("Connected Curves", STUDIO_SURFACE_RULES)
        self.assertEqual(STUDIO_SURFACE_GEAR_ITEMS[0], "Studio Surface (Less)")
        self.assertEqual(STUDIO_SURFACE_GEAR_ITEMS[1], "Studio Surface (More)")
        self.assertIn("Hide Collapsed Groups", STUDIO_SURFACE_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", STUDIO_SURFACE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", STUDIO_SURFACE_GEAR_ITEMS)
        self.assertEqual(STUDIO_SURFACE_GEAR_ITEMS[-1], "Help (F1)")

    def test_default_dialog_counts(self) -> None:
        dialog = StudioSurfaceDialog(_FakeOp(_default_lines()), _Win())
        self.assertEqual(dialog.sections.count(), 2)
        self.assertEqual(dialog.guides.count(), 0)
        self.assertFalse(dialog.output.expanded())
        self.assertFalse(dialog.settings.expanded())
        self.assertTrue(dialog.continuity.expanded())
        self.assertEqual(dialog.continuity.first_section.value(), "G0 (Position)")
        self.assertEqual(dialog.sections.list.names(), [])

    def test_network_and_lists(self) -> None:
        dialog = StudioSurfaceDialog(_FakeOp(_network_lines()), _Win())
        self.assertEqual(dialog.sections.count(), 1)
        self.assertEqual(dialog.guides.count(), 1)
        self.assertEqual(dialog.sections.list.names(), ["Section 1", "Section 2"])
        self.assertEqual(dialog.guides.list.names(),
                         ["Guide 1", "Guide 2", "New"])

    def test_continuity_g1_face_row(self) -> None:
        dialog = StudioSurfaceDialog(_FakeOp(_network_lines()), _Win())
        row = dialog.continuity.first_section
        self.assertEqual(row.value(), "G1 (Tangent)")
        self.assertTrue(row.face_exists())
        self.assertEqual(row.face_count(), 0)
        self.assertFalse(dialog.continuity.last_section.face_exists())

    def test_settings_values(self) -> None:
        dialog = StudioSurfaceDialog(_FakeOp(_network_lines()), _Win())
        values = dialog.settings.values()
        self.assertEqual(values["body_type"], "Solid")
        self.assertEqual(values["rebuild"], "None")

    def test_origin_curve_rows_are_indexed(self) -> None:
        dialog = StudioSurfaceDialog(_FakeOp(_default_lines()), _Win())
        section_row = dialog.sections.origin_curve.row()
        guide_row = dialog.guides.origin_curve.row()
        self.assertLess(section_row.y, guide_row.y)

    def test_window_title_and_alert(self) -> None:
        dialog = StudioSurfaceDialog(_FakeOp(_default_lines()), _Win())
        self.assertEqual(dialog.TITLE, "Studio Surface")
        self.assertEqual(dialog.alert(), "")

    def test_settings_tolerance_rows(self) -> None:
        lines = [
            _Line("G0 (Position)", 1255, 757, 92, 18),
            _Line("0.010 mm", 1449, 756, 70, 18),
            _Line("G1 (Tangent)", 1255, 784, 90, 18),
            _Line("0.500", 1447, 782, 44, 18),
            _Line("G2 (Curvature)", 1255, 809, 100, 18),
            _Line("0.5000", 1467, 807, 44, 18),
            _Line("Intersection", 1253, 834, 90, 18),
            _Line("0.010 mm", 1448, 832, 70, 18),
        ]
        dialog = StudioSurfaceDialog(_FakeOp(lines), _Win())
        tol = dialog.settings.tolerance
        self.assertAlmostEqual(tol.value("G0 (Position)"), 0.010)
        self.assertAlmostEqual(tol.value("G1 (Tangent)"), 0.5)
        self.assertAlmostEqual(tol.value("G2 (Curvature)"), 0.5)
        self.assertAlmostEqual(tol.value("Intersection"), 0.010)


if __name__ == "__main__":
    unittest.main()

