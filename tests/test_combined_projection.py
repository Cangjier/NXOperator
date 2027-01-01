from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class CombinedProjectionObjectTests(unittest.TestCase):
    def test_combined_projection_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_combined_projection", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.combined_projection import (
            COMBINED_PROJECTION_CURVE_RULES,
            COMBINED_PROJECTION_DIRECTIONS,
            COMBINED_PROJECTION_FIT_METHODS,
            COMBINED_PROJECTION_GROUPS,
            COMBINED_PROJECTION_INPUT_CURVES,
            COMBINED_PROJECTION_QUICK_VECTORS,
            COMBINED_PROJECTION_TITLE,
            COMBINED_PROJECTION_VECTOR_TYPES,
        )

        self.assertEqual(COMBINED_PROJECTION_TITLE, "Combined Projection")
        self.assertEqual(
            COMBINED_PROJECTION_DIRECTIONS,
            ("Normal to Curve Plane", "Along Vector"),
        )
        self.assertEqual(
            COMBINED_PROJECTION_CURVE_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Sheet Edges", "Curves in Group",
             "Infer Curves"),
        )
        self.assertEqual(
            COMBINED_PROJECTION_INPUT_CURVES,
            ("Keep", "Hide", "Delete", "Replace"),
        )
        self.assertEqual(
            COMBINED_PROJECTION_FIT_METHODS,
            ("Degree and Segments", "Degree and Tolerance",
             "Keep Parameterization", "Auto Fit"),
        )
        self.assertEqual(
            COMBINED_PROJECTION_GROUPS,
            ("Curve 1", "Curve 2", "Projection Direction 1",
             "Projection Direction 2", "Settings"),
        )
        self.assertEqual(
            COMBINED_PROJECTION_QUICK_VECTORS,
            ("Inferred Vector", "XC", "YC", "ZC", "-XC", "-YC", "-ZC"),
        )
        self.assertEqual(len(COMBINED_PROJECTION_VECTOR_TYPES), 15)
        self.assertEqual(COMBINED_PROJECTION_VECTOR_TYPES[0], "Inferred Vector")
        self.assertEqual(COMBINED_PROJECTION_VECTOR_TYPES[-1], "By Expression")
        self.assertIn("By Coefficients", COMBINED_PROJECTION_VECTOR_TYPES)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            CombinedProjectionCheck,
            CombinedProjectionCurveRow,
            CombinedProjectionDialog,
            CombinedProjectionDialogOptions,
            CombinedProjectionDirection,
            CombinedProjectionFooter,
            CombinedProjectionHud,
            CombinedProjectionSettings,
            CombinedProjectionSettingsFold,
            CombinedProjectionVectorDialog,
            CombinedProjectionVectorRow,
            CombinedProjectionVectorType,
        )

    def test_dialog_exposes_expected_attributes(self) -> None:
        from nxoperator.combined_projection import CombinedProjectionDialog

        # Object attributes assigned in __init__ (class does not carry them).
        attributes = ("curve1", "curve2", "direction1", "direction2",
                      "settings", "footer", "dialog_options", "hud")
        source = CombinedProjectionDialog.__init__.__code__.co_names
        for name in attributes:
            self.assertIn(name, source)

    def test_observations_are_documented(self) -> None:
        import nxoperator.combined_projection as module

        doc = module.__doc__ or ""
        for needle in (
            "Curve** tab",
            "Infer Curves",
            "Normal to Curve Plane",
            "Along Vector",
            "Input Curves",
            "Degree and Tolerance",
            "Auto Fit",
            "Projection directions are parallel.",
            "Unable to project. Check second projection",
            "Unable to combine projections. Check that the curves selected for "
            "Curve 1 form a single chain.",
            "CPROJ_C",
        ):
            self.assertIn(needle, doc)

    def test_missing_dialog_raises(self) -> None:
        from nxoperator.combined_projection import CombinedProjectionDialog

        class FakeOp:
            calls = []

            def focus(self):
                self.calls.append("focus")

            def wait(self, seconds):
                pass

            def invoke_search_command(self, name):
                self.calls.append(("search", name))

        op = FakeOp()
        with self.assertRaises(RuntimeError):
            CombinedProjectionDialog.open(op, timeout=1.0)
        self.assertEqual(op.calls[0], "focus")
        self.assertEqual(op.calls[1], ("search", "Combined Projection"))

    def test_clear_unknown_quick_vector_rejected(self) -> None:
        from nxoperator.combined_projection import CombinedProjectionVectorRow

        # _canonical check happens before any UI call; exercise it directly.
        from nxoperator.trim import _canonical
        from nxoperator.combined_projection import COMBINED_PROJECTION_QUICK_VECTORS

        self.assertEqual(
            _canonical("ZC", COMBINED_PROJECTION_QUICK_VECTORS), "ZC")
        self.assertEqual(
            _canonical("Nope", COMBINED_PROJECTION_QUICK_VECTORS), None)
        # the signed axis shortcuts are matched strictly inside quick_vector
        self.assertEqual(
            [v for v in COMBINED_PROJECTION_QUICK_VECTORS if v.startswith("-")],
            ["-XC", "-YC", "-ZC"])
        self.assertTrue(callable(CombinedProjectionVectorRow.quick_vector))


if __name__ == "__main__":
    unittest.main()
