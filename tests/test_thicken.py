from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ThickenObjectTests(unittest.TestCase):
    def test_thicken_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_thicken", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.thicken import (
            THICKEN_BOOLEANS,
            THICKEN_GEAR_ITEMS,
            THICKEN_RULES,
        )

        self.assertEqual(
            THICKEN_RULES,
            ("Single Face", "Tangent Faces", "Feature Faces", "Body Faces",
             "Region Faces", "Tangent Region Faces"),
        )
        self.assertEqual(THICKEN_BOOLEANS,
                         ("None", "Unite", "Subtract", "Intersect"))
        self.assertIn("Thicken (Less)", THICKEN_GEAR_ITEMS)
        self.assertIn("Thicken (More)", THICKEN_GEAR_ITEMS)
        self.assertIn("Hide Collapsed Groups", THICKEN_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", THICKEN_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", THICKEN_GEAR_ITEMS)
        self.assertIn("Reset", THICKEN_GEAR_ITEMS)
        self.assertIn("Help (F1)", THICKEN_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ThickenBoolean,
            ThickenBoundarySelection,
            ThickenCheckMate,
            ThickenDialog,
            ThickenDialogOptions,
            ThickenFold,
            ThickenFooter,
            ThickenHud,
            ThickenHudOptions,
            ThickenMenu,
            ThickenRegion,
            ThickenSelection,
            ThickenSelectionRule,
            ThickenSettings,
            ThickenThickness,
        )


if __name__ == "__main__":
    unittest.main()
