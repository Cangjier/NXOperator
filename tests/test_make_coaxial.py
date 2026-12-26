from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MakeCoaxialObjectTests(unittest.TestCase):
    def test_make_coaxial_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_make_coaxial", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.make_coaxial import (
            MAKE_COAXIAL_GEAR_ITEMS,
            MAKE_COAXIAL_GROUPS,
            MAKE_COAXIAL_HUD_FILTERS,
            MAKE_COAXIAL_OVERFLOW_BEHAVIORS,
            MAKE_COAXIAL_REFERENCES,
            MAKE_COAXIAL_RELATIONS,
        )

        self.assertEqual(
            MAKE_COAXIAL_GROUPS,
            ("Motion Face", "Stationary Face", "Motion Group"),
        )
        self.assertEqual(
            MAKE_COAXIAL_HUD_FILTERS,
            ("Single Face", "Tangent Faces", "Adjacent Faces",
             "Feature Faces", "Region Faces", "Boss or Pocket Faces",
             "Rib Faces", "Slot Faces"),
        )
        self.assertEqual(
            MAKE_COAXIAL_RELATIONS,
            ("Select Coaxial", "Select Tangent", "Select Coplanar",
             "Select Coplanar Axes", "Select Equal Radius",
             "Select Symmetric", "Select Offset", "Select Same Orbit"),
        )
        self.assertEqual(
            MAKE_COAXIAL_REFERENCES,
            ("Absolute - Work Part", "Absolute - Displayed Part",
             "WCS - Displayed Part", "New CSYS"),
        )
        self.assertEqual(
            MAKE_COAXIAL_OVERFLOW_BEHAVIORS,
            ("Automatic", "Extend Change Face", "Extend Incident Face",
             "Extend Cap Face"),
        )
        self.assertIn("Make Coaxial (Less)", MAKE_COAXIAL_GEAR_ITEMS)
        self.assertIn("Make Coaxial (More)", MAKE_COAXIAL_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", MAKE_COAXIAL_GEAR_ITEMS)
        self.assertIn("Reset", MAKE_COAXIAL_GEAR_ITEMS)
        self.assertIn("Help", MAKE_COAXIAL_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            MakeCoaxialDialog,
            MakeCoaxialDialogOptions,
            MakeCoaxialFaceFinder,
            MakeCoaxialFooter,
            MakeCoaxialFoundEntry,
            MakeCoaxialHud,
            MakeCoaxialHudOptions,
            MakeCoaxialMenu,
            MakeCoaxialReference,
            MakeCoaxialResults,
            MakeCoaxialSelection,
            MakeCoaxialSettings,
        )

        self.assertEqual(MakeCoaxialDialog.TITLE, "Make Coaxial")
        self.assertEqual(MakeCoaxialHudOptions.TITLE, "Options")

    def test_found_label_cleanup(self) -> None:
        from nxoperator import MakeCoaxialResults

        self.assertEqual(MakeCoaxialResults._clean_label("Coaxial (2)"), "Coaxial")
        self.assertEqual(MakeCoaxialResults._clean_label("Coaxial"), "Coaxial")
        self.assertEqual(MakeCoaxialResults._clean_label("Coplanar Axes (3)"),
                         "Coplanar Axes")


if __name__ == "__main__":
    unittest.main()
