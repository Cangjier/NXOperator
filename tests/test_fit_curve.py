from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FitCurveObjectTests(unittest.TestCase):
    def test_fit_curve_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_fit_curve", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.fit_curve import (
            FIT_CURVE_EXTENSION_MODES,
            FIT_CURVE_GEAR_ITEMS,
            FIT_CURVE_METHODS,
            FIT_CURVE_SOURCES,
            FIT_CURVE_TITLE,
            FIT_CURVE_TYPES,
        )

        self.assertEqual(FIT_CURVE_TITLE, "Fit Curve")
        self.assertEqual(
            FIT_CURVE_TYPES,
            ("Fit Spline", "Fit Line", "Fit Circle", "Fit Ellipse"),
        )
        self.assertEqual(
            FIT_CURVE_SOURCES,
            ("Infer", "Specified Points", "Chained Points", "Curve",
             "Face", "Facet Body"),
        )
        self.assertEqual(
            FIT_CURVE_METHODS,
            ("Degree and Segments", "Degree and Tolerance",
             "Template Curve"),
        )
        self.assertEqual(
            FIT_CURVE_EXTENSION_MODES,
            ("None", "By Value", "By Point"),
        )
        self.assertIn("Save Favorite As...", FIT_CURVE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", FIT_CURVE_GEAR_ITEMS)
        self.assertIn("Reset", FIT_CURVE_GEAR_ITEMS)
        self.assertIn("Help", FIT_CURVE_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            FitCurveDialog,
            FitCurveDialogOptions,
            FitCurveEndConstraints,
            FitCurveExtension,
            FitCurveExtensionChoice,
            FitCurveFitConditions,
            FitCurveFooter,
            FitCurveMethod,
            FitCurveParameterization,
            FitCurvePointConstraints,
            FitCurveProjection,
            FitCurveResults,
            FitCurveSettings,
            FitCurveSource,
            FitCurveTarget,
            FitCurveType,
        )

        self.assertEqual(FitCurveDialog.TITLE, "Fit Curve")
        self.assertEqual(FitCurveProjection.MODES,
                         ("XC", "YC", "ZC", "Normal", "View", "Vector"))

    def test_results_and_parameter_values_are_tolerant(self) -> None:
        from nxoperator.fit_curve import _safe

        self.assertEqual(_safe(lambda: 5), 5)
        self.assertIsNone(_safe(lambda: 1 / 0))


if __name__ == "__main__":
    unittest.main()
