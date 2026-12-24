from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class OffsetCurveObjectTests(unittest.TestCase):
    def test_offset_curve_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_offset_curve", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.offset_curve import (
            OFFSET_CURVE_AXES,
            OFFSET_CURVE_FIT_METHODS,
            OFFSET_CURVE_GEAR_ITEMS,
            OFFSET_CURVE_JOIN_CURVES,
            OFFSET_CURVE_RULES,
            OFFSET_CURVE_VECTOR_METHODS,
        )

        self.assertEqual(
            OFFSET_CURVE_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Sheet Edges",
             "Region Boundary Curves", "Curves in Group", "Infer Curves"),
        )
        self.assertEqual(OFFSET_CURVE_JOIN_CURVES,
                         ("No", "Cubic", "General", "Quintic"))
        self.assertEqual(
            OFFSET_CURVE_FIT_METHODS,
            ("Degree and Segments", "Degree and Tolerance",
             "Keep Parameterization", "Auto Fit"),
        )
        self.assertEqual(OFFSET_CURVE_AXES,
                         ("XC", "YC", "ZC", "-XC", "-YC", "-ZC"))
        self.assertIn("inferred", OFFSET_CURVE_VECTOR_METHODS)
        self.assertIn("face_normal", OFFSET_CURVE_VECTOR_METHODS)
        self.assertIn("Offset 3D Curve (Less)", OFFSET_CURVE_GEAR_ITEMS)
        self.assertIn("Offset 3D Curve (More)", OFFSET_CURVE_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", OFFSET_CURVE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", OFFSET_CURVE_GEAR_ITEMS)
        self.assertIn("Reset", OFFSET_CURVE_GEAR_ITEMS)
        self.assertIn("Help (F1)", OFFSET_CURVE_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            OffsetCurveDialog,
            OffsetCurveDialogOptions,
            OffsetCurveDirection,
            OffsetCurveFooter,
            OffsetCurveHud,
            OffsetCurveHudOptions,
            OffsetCurveMenu,
            OffsetCurveOffset,
            OffsetCurveSelection,
            OffsetCurveSettings,
            OffsetCurveVectorDialog,
        )

        self.assertEqual(OffsetCurveDialog.TITLE, "Offset 3D Curve")
        self.assertEqual(OffsetCurveVectorDialog.TITLE, "Vector")
        self.assertEqual(OffsetCurveHudOptions.TITLE, "Options")


if __name__ == "__main__":
    unittest.main()
