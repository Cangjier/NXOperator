"""Offline tests for the NX 2606 Trim Sheet dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.trim_sheet import (  # noqa: E402
    TRIM_SHEET_CURVE_RULES,
    TRIM_SHEET_FACE_RULES,
    TRIM_SHEET_GEAR_ITEMS,
    TRIM_SHEET_PROJECTION_DIRECTIONS,
    TRIM_SHEET_REGION_MODES,
    TRIM_SHEET_SETTINGS,
    TRIM_SHEET_STYLES,
    TRIM_SHEET_VALIDATION_ALERT,
    TRIM_SHEET_VECTOR_TYPES,
    TrimSheetDialog,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Trim Sheet"
    process = "ugraf.exe"
    rect = _Rect(1235, 0, 322, 586)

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
    def __init__(self, rect=None, blue_x=None):
        self.rect = rect
        self.blue_x = blue_x

    def pixel(self, x, y):
        if self.blue_x is not None and self.blue_x[0] <= x + self.rect.x <= self.blue_x[1]:
            return (0, 121, 147)
        return (255, 255, 255)


class _FakeOp:
    def __init__(self, lines, full=None, blue_x=None):
        self.lines = list(lines)
        self.full = list(full) if full is not None else list(lines)
        self.blue_x = blue_x
        self.calls = []
        self.window = _Win()

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(self.full) if full_screen else list(self.lines)

    def screenshot_full(self, path=None):
        return _Shot()

    def screenshot(self, window=None, path=None):
        return _Shot(self.window.rect, self.blue_x)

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


def _default_lines():
    return [
        _Line("Trim Sheet", 1262, 3, 77, 17),
        _Line("Target", 1261, 32, 52, 19),
        _Line("Select Sheet Body (0)", 1249, 66, 146, 18),
        _Line("Boundary", 1262, 105, 69, 19),
        _Line("Select Object (0)", 1249, 140, 118, 18),
        _Line("Allow Target Edges as Tool Objects", 1265, 169, 213, 18),
        _Line("Projection Direction", 1263, 204, 138, 16),
        _Line("Projection Direction", 1248, 234, 119, 17),
        _Line("Normal to Face", 1426, 235, 95, 15),
        _Line("Region", 1261, 271, 54, 19),
        _Line("Select Region (0)", 1249, 305, 120, 18),
        _Line("Keep", 1262, 333, 40, 20),
        _Line("Discard", 1324, 331, 68, 21),
        _Line("Settings", 1261, 368, 60, 19),
        _Line("Show Result", 1449, 396, 75, 17),
        _Line("OK", 1350, 448, 23, 15),
        _Line("Apply", 1414, 445, 41, 23),
        _Line("Cancel", 1486, 447, 43, 17),
    ]


def _expanded_lines():
    return _default_lines() + [
        _Line("Keep Target", 1265, 398, 100, 18),
        _Line("Output Exact Geometry", 1266, 420, 160, 18),
        _Line("Extend Boundary Object to Target Edges", 1265, 443, 240, 18),
        _Line("Tolerance", 1247, 466, 60, 18),
        _Line("0.010 mm", 1461, 466, 70, 15),
    ]


class TrimSheetObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_trim_sheet", None)))

    def test_observed_catalogues(self) -> None:
        self.assertEqual(
            TRIM_SHEET_PROJECTION_DIRECTIONS,
            ("Normal to Face", "Normal to Curve Plane", "Along Vector"))
        self.assertEqual(
            TRIM_SHEET_FACE_RULES,
            ("Single Face", "Tangent Faces", "Adjacent Faces", "Feature Faces",
             "Body Faces", "Region Faces", "Tangent Region Faces"))
        self.assertIn("Single Curve", TRIM_SHEET_CURVE_RULES)
        self.assertIn("Infer Curves", TRIM_SHEET_CURVE_RULES)
        self.assertEqual(TRIM_SHEET_REGION_MODES, ("Keep", "Discard"))
        self.assertEqual(
            TRIM_SHEET_SETTINGS,
            ("Keep Target", "Output Exact Geometry",
             "Extend Boundary Object to Target Edges", "Tolerance"))
        self.assertEqual(TRIM_SHEET_STYLES, ("Less", "More"))
        self.assertEqual(TRIM_SHEET_GEAR_ITEMS[0], "Trim Sheet (Less)")
        self.assertEqual(TRIM_SHEET_GEAR_ITEMS[1], "Trim Sheet (More)")
        self.assertIn("Save Favorite As...", TRIM_SHEET_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", TRIM_SHEET_GEAR_ITEMS)
        self.assertEqual(TRIM_SHEET_GEAR_ITEMS[-1], "Help (F1)")
        self.assertIn("XC-axis", TRIM_SHEET_VECTOR_TYPES)
        self.assertEqual(len(TRIM_SHEET_VECTOR_TYPES), 15)
        self.assertIn("do not trim the selected target sheet body",
                      TRIM_SHEET_VALIDATION_ALERT)

    def test_default_dialog_counts(self) -> None:
        dialog = TrimSheetDialog(_FakeOp(_default_lines(), blue_x=(1250, 1260)), _Win())
        self.assertEqual(dialog.target.count(), 0)
        self.assertEqual(dialog.boundary.count(), 0)
        self.assertEqual(dialog.region.count(), 0)
        self.assertEqual(dialog.projection.mode(), "Normal to Face")
        self.assertFalse(dialog.settings.expanded())
        self.assertTrue(dialog.target_group.expanded())
        self.assertTrue(dialog.boundary_group.expanded())
        self.assertTrue(dialog.projection_group.expanded())
        self.assertTrue(dialog.region_group.expanded())
        self.assertFalse(dialog.vector.exists())
        self.assertFalse(dialog.project_both_sides.exists())
        self.assertEqual(dialog.region_mode.mode(), "Keep")

    def test_settings_values(self) -> None:
        dialog = TrimSheetDialog(_FakeOp(_expanded_lines()), _Win())
        self.assertTrue(dialog.settings.expanded())
        values = dialog.settings.values()
        self.assertEqual(values["tolerance"], 0.01)
        self.assertFalse(values["keep_target"])
        self.assertFalse(values["output_exact_geometry"])
        self.assertFalse(values["extend_boundary"])

    def test_along_vector_rows(self) -> None:
        lines = _default_lines()
        lines[8] = _Line("Along Vector", 1426, 234, 95, 15)
        lines.insert(9, _Line("Specify Vector", 1249, 264, 110, 18))
        lines.insert(10, _Line("X", 1440, 261, 12, 18))
        lines.insert(11, _Line("Project Both Sides", 1266, 294, 130, 18))
        dialog = TrimSheetDialog(_FakeOp(lines), _Win())
        self.assertEqual(dialog.projection.mode(), "Along Vector")
        self.assertTrue(dialog.vector.exists())
        self.assertEqual(dialog.vector.count(), 0)
        self.assertIsNone(dialog.vector.direction())
        self.assertTrue(dialog.project_both_sides.exists())

    def test_radio_mode_detection(self) -> None:
        lines = _default_lines()
        # Keep radio dot at ~x=1250..1260 when selected.
        dialog = TrimSheetDialog(_FakeOp(lines, blue_x=(1250, 1260)), _Win())
        self.assertEqual(dialog.region_mode.mode(), "Keep")
        dialog = TrimSheetDialog(_FakeOp(lines, blue_x=(1310, 1325)), _Win())
        self.assertEqual(dialog.region_mode.mode(), "Discard")

    def test_hud_rules(self) -> None:
        full = [
            _Line("Body Faces", 716, 222, 80, 18),
            _Line("Infer Curves", 880, 222, 90, 18),
        ]
        op = _FakeOp(_default_lines(), full=full)
        dialog = TrimSheetDialog(op, _Win())
        self.assertTrue(dialog.hud.visible())
        self.assertEqual(dialog.hud.face_rule(), "Body Faces")
        self.assertEqual(dialog.hud.curve_rule(), "Infer Curves")

    def test_radio_click_toggles(self) -> None:
        op = _FakeOp(_default_lines(), blue_x=(1250, 1260))
        dialog = TrimSheetDialog(op, _Win())
        dialog.region_mode.set_mode("Keep")
        self.assertNotIn(("click", (1255, 342)), op.calls)
        self.assertEqual(dialog.region_mode.mode(), "Keep")

    def test_clear_boundary_clicks_x(self) -> None:
        lines = _default_lines()
        lines[4] = _Line("X Select Object (2)", 1249, 140, 118, 18)
        op = _FakeOp(lines)
        dialog = TrimSheetDialog(op, _Win())
        dialog.boundary.clear()
        self.assertTrue(any(call[0] == "click" for call in op.calls))


if __name__ == "__main__":
    unittest.main()
