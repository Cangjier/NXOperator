from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class LoftObjectTests(unittest.TestCase):
    def test_loft_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_loft", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.loft import (
            LOFT_ALIGNMENT,
            LOFT_BODY_TYPES,
            LOFT_CONSTRUCTIONS,
            LOFT_CONTINUITY,
            LOFT_PATCH_TYPES,
            LOFT_REBUILD,
        )

        self.assertEqual(LOFT_CONTINUITY,
                         ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)"))
        self.assertEqual(LOFT_ALIGNMENT,
                         ("Parameter", "Arc Length", "By Points", "Distance",
                          "Angle", "Spine Curve", "By Segments"))
        self.assertEqual(LOFT_PATCH_TYPES,
                         ("Single", "Multiple", "Match", "String"))
        self.assertEqual(LOFT_CONSTRUCTIONS,
                         ("Normal", "Spline Points", "Simple"))
        self.assertEqual(LOFT_BODY_TYPES, ("Solid", "Sheet"))
        self.assertEqual(LOFT_REBUILD,
                         ("None", "Degree and Tolerance", "Auto Fit"))

    def test_gear_menu_items(self) -> None:
        from nxoperator.loft import LOFT_GEAR_ITEMS, LOFT_STYLES

        self.assertEqual(LOFT_STYLES, ("Less", "More"))
        for item in ("Through Curves (Less)", "Through Curves (More)",
                     "Hide Collapsed Groups", "Save Favorite As...",
                     "Collapse Dialog", "Reset", "Help (F1)"):
            self.assertIn(item, LOFT_GEAR_ITEMS)

    def test_dialog_classes(self) -> None:
        from nxoperator import loft

        self.assertEqual(loft.LoftDialog.TITLE, "Through Curves")
        for name in ("LoftSections", "LoftSelection", "LoftContinuity",
                     "LoftAlignment", "LoftOutput", "LoftSettings",
                     "LoftTolerance", "LoftFooter", "LoftDialogOptions"):
            self.assertTrue(hasattr(loft, name), name)

    def test_subclass_relationships(self) -> None:
        from nxoperator.loft import (
            LoftChoice,
            LoftDialog,
            LoftDialogOptions,
            LoftSelection,
            LoftValue,
        )
        from nxoperator.trim import (
            TrimChoice,
            TrimDialog,
            TrimDialogOptions,
            TrimSelection,
            TrimValue,
        )

        self.assertTrue(issubclass(LoftDialog, TrimDialog))
        self.assertTrue(issubclass(LoftSelection, TrimSelection))
        self.assertTrue(issubclass(LoftDialogOptions, TrimDialogOptions))
        self.assertTrue(issubclass(LoftChoice, TrimChoice))
        self.assertTrue(issubclass(LoftValue, TrimValue))


if __name__ == "__main__":
    unittest.main()
