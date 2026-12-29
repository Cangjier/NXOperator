"""Offline tests for the NX 2606 I-Form dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.iform import (  # noqa: E402
    I_FORM_BOUNDARY_CONSTRAINTS,
    I_FORM_DIRECTIONS,
    I_FORM_EXTRACTION_METHODS,
    I_FORM_FACE_SETTINGS,
    I_FORM_FACE_TABS,
    I_FORM_GEAR_ITEMS,
    I_FORM_HANDLE_DIRECTIONS,
    I_FORM_HANDLE_LOCATIONS,
    I_FORM_HUD_RULES,
    I_FORM_LOCATIONS,
    I_FORM_REFERENCES,
    IFormDialog,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "I-Form"
    process = "ugraf.exe"
    rect = _Rect(1235, 0, 322, 890)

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

    def scroll(self, *args, **kwargs):
        self.calls.append(("scroll", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))


def _default_lines():
    return [
        _Line("I-Form", 1240, 4, 60, 16),
        _Line("Face", 1244, 30, 40, 18),
        _Line("Select Face (1)", 1256, 64, 110, 20),
        _Line("Results", 1258, 100, 48, 18),
        _Line("Settings", 1334, 100, 56, 18),
        _Line("Reference", 1404, 100, 62, 18),
        _Line("Found", 1246, 130, 46, 18),
        _Line("Offset", 1256, 154, 46, 18),
        _Line("Iso Curve", 1244, 316, 70, 20),
        _Line("Direction", 1250, 348, 68, 18),
        _Line("U", 1424, 348, 14, 18),
        _Line("Location", 1248, 376, 60, 18),
        _Line("Uniform", 1432, 376, 62, 18),
        _Line("Number", 1248, 403, 58, 18),
        _Line("3", 1508, 403, 14, 18),
        _Line("Iso Curve Shape Control", 1244, 438, 160, 20),
        _Line("Insert Handle", 1250, 469, 84, 18),
        _Line("Uniform", 1432, 469, 62, 18),
        _Line("Number", 1248, 496, 58, 18),
        _Line("1", 1508, 496, 14, 18),
        _Line("Select Iso Curves (0)", 1250, 524, 130, 18),
        _Line("Edit Iso Curves", 1250, 559, 104, 18),
        _Line("Linear Transition", 1250, 588, 120, 18),
        _Line("Move Handle along Curve", 1250, 611, 170, 18),
        _Line("Direction", 1250, 638, 68, 18),
        _Line("WCS", 1270, 666, 34, 18),
        _Line("View", 1350, 666, 32, 18),
        _Line("Vector", 1424, 666, 42, 18),
        _Line("Plane", 1270, 690, 38, 18),
        _Line("Normal", 1350, 690, 48, 18),
        _Line("Surface Shape Control", 1244, 710, 150, 20),
        _Line("Local", 1268, 740, 36, 18),
        _Line("Global", 1348, 740, 42, 18),
        _Line("Boundary Constraint", 1244, 775, 136, 20),
        _Line("Settings", 1244, 803, 62, 20),
        _Line("Microposition", 1244, 829, 90, 20),
        _Line("OK", 1348, 870, 26, 18),
        _Line("Apply", 1420, 870, 40, 18),
        _Line("Cancel", 1492, 870, 46, 18),
    ]


def _expanded_lines():
    return [
        _Line("I-Form", 1240, 4, 60, 16),
        _Line("Face", 1244, 30, 40, 18),
        _Line("Select Face (2)", 1256, 64, 110, 20),
        _Line("Results", 1258, 100, 48, 18),
        _Line("Settings", 1334, 100, 56, 18),
        _Line("Reference", 1404, 100, 62, 18),
        _Line("Found", 1246, 130, 46, 18),
        _Line("Offset", 1256, 154, 46, 18),
        _Line("Iso Curve", 1244, 300, 70, 20),
        _Line("Direction", 1250, 330, 68, 18),
        _Line("V", 1424, 330, 14, 18),
        _Line("Location", 1248, 358, 60, 18),
        _Line("Through Points", 1412, 358, 92, 18),
        _Line("Iso Curve Shape Control", 1244, 400, 160, 20),
        _Line("Insert Handle", 1250, 432, 84, 18),
        _Line("Between Points", 1412, 432, 94, 18),
        _Line("Specify Point (0)", 1256, 460, 116, 18),
        _Line("Select Iso Curves (1)", 1250, 497, 130, 18),
        _Line("Edit Iso Curves", 1250, 531, 104, 18),
        _Line("✓ Linear Transition", 1240, 560, 130, 18),
        _Line("Move Handle along Curve", 1250, 583, 170, 18),
        _Line("Direction", 1250, 610, 68, 18),
        _Line("WCS", 1270, 638, 34, 18),
        _Line("View", 1350, 638, 32, 18),
        _Line("Vector", 1424, 638, 42, 18),
        _Line("Plane", 1270, 662, 38, 18),
        _Line("Normal", 1350, 662, 48, 18),
        _Line("Surface Shape Control", 1244, 700, 150, 20),
        _Line("Local", 1268, 733, 36, 18),
        _Line("Global", 1348, 733, 42, 18),
        _Line("Boundary Constraint", 1244, 772, 136, 20),
        _Line("Apply to All", 1244, 802, 80, 18),
        _Line("U-min", 1250, 827, 42, 18),
        _Line("G1 (Tangent)", 1412, 827, 84, 18),
        _Line("U-max", 1250, 854, 44, 18),
        _Line("G0 (Position)", 1412, 854, 90, 18),
        _Line("V-min", 1250, 881, 40, 18),
        _Line("G0 (Position)", 1412, 881, 90, 18),
        _Line("V-max", 1250, 908, 42, 18),
        _Line("Free (No Constraint)", 1402, 908, 140, 18),
        _Line("Settings", 1244, 940, 62, 18),
        _Line("Keep Parameterization", 1250, 970, 146, 18),
        _Line("Extraction Method", 1250, 994, 128, 18),
        _Line("Minimum Bounded", 1408, 994, 116, 18),
        _Line("Extract Tolerance", 1250, 1018, 112, 18),
        _Line("0.020 mm", 1478, 1018, 66, 18),
        _Line("Microposition", 1244, 1050, 90, 18),
        _Line("Rate: 25%", 1250, 1080, 76, 18),
        _Line("Step Value", 1250, 1104, 78, 18),
        _Line("1.0000", 1448, 1104, 48, 18),
        _Line("OK", 1348, 1150, 26, 18),
        _Line("Apply", 1420, 1150, 40, 18),
        _Line("Cancel", 1492, 1150, 46, 18),
    ]


class IFormObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_iform", None)))

    def test_observed_catalogues(self) -> None:
        self.assertEqual(I_FORM_DIRECTIONS, ("U", "V"))
        self.assertEqual(I_FORM_LOCATIONS,
                         ("Uniform", "Through Points", "Between Points"))
        self.assertEqual(I_FORM_HANDLE_LOCATIONS, I_FORM_LOCATIONS)
        self.assertEqual(I_FORM_HANDLE_DIRECTIONS,
                         ("WCS", "View", "Vector", "Plane", "Normal"))
        self.assertEqual(I_FORM_BOUNDARY_CONSTRAINTS,
                         ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)",
                          "Free (No Constraint)"))
        self.assertEqual(I_FORM_EXTRACTION_METHODS,
                         ("Original", "Minimum Bounded", "Fit to Boundary"))
        self.assertEqual(I_FORM_REFERENCES,
                         ("Absolute - Work Part", "Absolute - Displayed Part",
                          "WCS - Displayed Part", "New CSYS"))
        self.assertEqual(I_FORM_FACE_TABS,
                         ("Results", "Settings", "Reference"))
        self.assertEqual(I_FORM_FACE_SETTINGS,
                         ("Use Face Finder", "Select Symmetric",
                          "Select Offset"))
        self.assertEqual(I_FORM_HUD_RULES, ("Single Face",))
        self.assertEqual(I_FORM_GEAR_ITEMS,
                         ("Dialog Options", "Hide Collapsed Groups",
                          "Save Favorite", "Save Favorite As...",
                          "Collapse Dialog", "Reset", "Help (F1)"))

    def test_default_dialog_counts(self) -> None:
        dialog = IFormDialog(_FakeOp(_default_lines()), _Win())
        self.assertEqual(dialog.face.count(), 1)
        self.assertEqual(dialog.iso_curve.values(), {
            "direction": "U", "location": "Uniform", "number": 3.0})
        self.assertEqual(dialog.shape.values(), {
            "insert_handle": "Uniform", "number": 1.0,
            "select_iso_curves": 0, "linear_transition": False,
            "move_handle_along_curve": False})
        self.assertEqual(dialog.face.found(), ["Offset"])
        self.assertEqual(dialog.face.tab(), "Results")

    def test_expanded_groups(self) -> None:
        dialog = IFormDialog(_FakeOp(_expanded_lines()), _Win())
        self.assertEqual(dialog.face.count(), 2)
        self.assertEqual(dialog.shape.select_iso_curves.count(), 1)
        self.assertTrue(dialog.shape.linear_transition.checked())
        self.assertFalse(dialog.shape.move_handle_along_curve.checked())
        self.assertEqual(dialog.boundary.constraints(), {
            "u_min": "G1 (Tangent)", "u_max": "G0 (Position)",
            "v_min": "G0 (Position)", "v_max": "Free (No Constraint)"})
        self.assertEqual(dialog.settings.values(), {
            "keep_parameterization": False,
            "extraction_method": "Minimum Bounded",
            "extract_tolerance": 0.02})
        self.assertEqual(dialog.microposition.values(),
                         {"rate": 25.0, "step_value": 1.0})

    def test_group_number_is_identified_by_group(self) -> None:
        dialog = IFormDialog(_FakeOp(_default_lines()), _Win())
        self.assertEqual(dialog.iso_curve.number.value(), 3.0)
        self.assertEqual(dialog.shape.number.value(), 1.0)
        # With the Iso Curve Number row hidden the handle Number still resolves.
        lines = [line for line in _default_lines()
                 if not (line.text == "Number" and line.y < 430)]
        dialog = IFormDialog(_FakeOp(lines), _Win())
        self.assertEqual(dialog.shape.number.value(), 1.0)

    def test_radio_groups_and_checks(self) -> None:
        dialog = IFormDialog(_FakeOp(_default_lines()), _Win())
        self.assertTrue(dialog.surface_shape.radio("Local").exists())
        self.assertTrue(dialog.shape.direction.radio("Normal").exists())
        with self.assertRaises(ValueError):
            dialog.surface_shape.select("Sideways")
        dialog = IFormDialog(_FakeOp(_expanded_lines()), _Win())
        self.assertFalse(dialog.boundary.apply_to_all.checked())
        dialog.boundary.apply_to_all.toggle()
        self.assertTrue(any(call[0] == "click" for call in dialog.op.calls))

    def test_edit_iso_curves_icon_click(self) -> None:
        dialog = IFormDialog(_FakeOp(_default_lines()), _Win())
        dialog.shape.edit_iso_curves.click()
        clicks = [args for name, args in dialog.op.calls if name == "click"]
        self.assertTrue(clicks)
        x, y = clicks[-1]
        # The icon is at the right end of the row, not on the label text.
        self.assertGreater(x, dialog.window.rect.x + 200)

    def test_face_tabs_use_dialog_window(self) -> None:
        dialog = IFormDialog(_FakeOp(_default_lines()), _Win())
        self.assertEqual(dialog.face.tab(), "Results")
        dialog.face.show_settings()
        self.assertTrue(any(name == "scroll" for name, _ in dialog.op.calls))


if __name__ == "__main__":
    unittest.main()
