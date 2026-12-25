from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class RuledObjectTests(unittest.TestCase):
    def test_open_ruled_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_ruled", None)))

    def test_observed_constants(self) -> None:
        from nxoperator import (
            RULED_ALIGNMENTS,
            RULED_BODY_TYPES,
            RULED_CURVE_RULES,
            RULED_FILLER_TYPES,
            RULED_GEAR_ITEMS,
            RULED_TITLE,
        )

        self.assertEqual(RULED_TITLE, "Ruled")
        self.assertEqual(
            RULED_CURVE_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Sheet Edges",
             "Region Boundary Curves", "Curves in Group", "Infer Curves"))
        self.assertEqual(
            RULED_ALIGNMENTS,
            ("Parameter", "Arc Length", "By Points", "Distance", "Angle",
             "Spine Curve", "Developable"))
        self.assertEqual(RULED_BODY_TYPES, ("Solid", "Sheet"))
        self.assertEqual(
            RULED_FILLER_TYPES,
            ("No Filler", "Generalized Cone", "Generalized Cylinder",
             "Extrapolate and Trim"))
        self.assertIn("Ruled (Less)", RULED_GEAR_ITEMS)
        self.assertIn("Ruled (More)", RULED_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", RULED_GEAR_ITEMS)

    def test_classes_are_exported(self) -> None:
        from nxoperator import (
            RuledAlignment,
            RuledByPoints,
            RuledDialog,
            RuledDialogOptions,
            RuledFooter,
            RuledHud,
            RuledOriginCurve,
            RuledPointRow,
            RuledSection,
            RuledSettings,
            RuledSpineCurve,
            RuledVectorRow,
        )

        for cls in (RuledAlignment, RuledByPoints, RuledDialog,
                    RuledDialogOptions, RuledFooter, RuledHud,
                    RuledOriginCurve, RuledPointRow, RuledSection,
                    RuledSettings, RuledSpineCurve, RuledVectorRow):
            self.assertTrue(isinstance(cls, type))


if __name__ == "__main__":
    unittest.main()
