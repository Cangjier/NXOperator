from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MassAnalysisObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_mass_analysis", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator import mass_analysis as module

        self.assertEqual(
            module.MASS_ANALYSIS_TYPES,
            ("Rotate About XC", "Rotate About YC", "Project Along ZC",
             "Bounded by Sheets", "Thin Shell"),
        )
        self.assertEqual(
            module.MASS_ANALYSIS_BOUNDARY_METHODS, ("Permanent", "Temporary"))
        self.assertEqual(module.MASS_ANALYSIS_TITLE, "Mass Analysis")
        self.assertEqual(module.MASS_ANALYSIS_BOUNDARY_TITLE, "3D Analysis")
        self.assertAlmostEqual(module.MASS_ANALYSIS_DEFAULT_DENSITY, 7830.640)
        self.assertAlmostEqual(module.MASS_ANALYSIS_DEFAULT_TOLERANCE, 0.0100)
        self.assertIn("Face - XC-YC", module.MASS_ANALYSIS_PERMANENT_ROWS)
        self.assertIn("Boundary Type - Closed", module.MASS_ANALYSIS_PERMANENT_ROWS)
        self.assertIn("Tool Position", module.MASS_ANALYSIS_PERMANENT_ROWS)

    def test_step_detection(self) -> None:
        from nxoperator.mass_analysis import MassAnalysisDialog

        dialog = object.__new__(MassAnalysisDialog)

        def with_texts(*texts):
            dialog.texts = lambda: list(texts)
            return dialog

        self.assertEqual(
            with_texts("Mass Analysis", "Rotate About XC",
                       "Project Along ZC").step(), "solid-type")
        self.assertEqual(
            with_texts("Mass Analysis", "Density [kg/mm³]", "7830.640").step(),
            "density")
        self.assertEqual(
            with_texts("Mass Analysis", "Start ZC", "0.0000",
                       "End ZC", "1.0000").step(), "project-planes")
        self.assertEqual(
            with_texts("Mass Analysis", "Tolerance", "0.0100").step(),
            "tolerance")
        self.assertEqual(
            with_texts("Mass Analysis", "Tolerances", "Accuracy").step(),
            "accuracy")
        self.assertEqual(
            with_texts("Analysis", "Permanent", "Temporary").step(),
            "boundary-method")

    def test_dialog_parts(self) -> None:
        from nxoperator.mass_analysis import (
            MassAnalysisBoundaryDialog,
            MassAnalysisDialog,
        )

        for name in ("solid_types", "choose_type", "step", "choose_boundary_method",
                     "boundary", "next", "back", "cancel", "exists", "focus"):
            self.assertTrue(callable(getattr(MassAnalysisDialog, name, None)), name)
        for name in ("rows", "permanent_rows", "choose", "name", "set_name",
                     "prompt", "next", "back", "cancel"):
            self.assertTrue(callable(getattr(MassAnalysisBoundaryDialog, name, None)), name)
        for name in ("density", "start_zc", "end_zc", "tolerance", "accuracy"):
            self.assertIsInstance(getattr(MassAnalysisDialog, name, None), property)


if __name__ == "__main__":
    unittest.main()
