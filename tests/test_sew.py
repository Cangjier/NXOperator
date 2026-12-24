from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class SewObjectTests(unittest.TestCase):
    def test_sew_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_sew", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.sew import (
            SEW_BODY_TYPES,
            SEW_BOUNDARY_DISPLAYS,
            SEW_GEAR_ITEMS,
            SEW_RULES,
            SEW_TYPES,
        )

        self.assertEqual(SEW_TYPES, ("Sheet", "Solid"))
        self.assertEqual(SEW_BOUNDARY_DISPLAYS, ("None", "Temporary", "Persistent"))
        self.assertEqual(SEW_BODY_TYPES, ("Solid", "Sheet"))
        self.assertEqual(SEW_RULES, ("Single Body",))
        self.assertIn("Sew (Less)", SEW_GEAR_ITEMS)
        self.assertIn("Sew (More)", SEW_GEAR_ITEMS)
        self.assertIn("Hide Collapsed Groups", SEW_GEAR_ITEMS)
        self.assertIn("Show Collapsed Groups", SEW_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", SEW_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", SEW_GEAR_ITEMS)
        self.assertIn("Expand Dialog", SEW_GEAR_ITEMS)
        self.assertIn("Reset", SEW_GEAR_ITEMS)
        self.assertIn("Help (F1)", SEW_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            SewCheck,
            SewDialog,
            SewDialogOptions,
            SewFold,
            SewFooter,
            SewHud,
            SewHudOptions,
            SewMenu,
            SewSelection,
            SewSettings,
            SewSheetBoundaries,
            SewType,
        )

    def test_selection_prefix(self) -> None:
        from nxoperator.sew import _selection_prefix

        self.assertEqual(_selection_prefix("Select Sheet Body (2)"), "SelectSheetBody")
        self.assertEqual(_selection_prefix("Select Face (1)"), "SelectFace")
        self.assertEqual(_selection_prefix("Search Common Faces"), "")


if __name__ == "__main__":
    unittest.main()
