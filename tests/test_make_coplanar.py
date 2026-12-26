from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MakeCoplanarObjectTests(unittest.TestCase):
    def test_make_coplanar_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_make_coplanar", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.make_coplanar import (
            MAKE_COPLANAR_GEAR_ITEMS,
            MAKE_COPLANAR_GROUPS,
            MAKE_COPLANAR_HUD_FILTERS,
            MAKE_COPLANAR_OVERFLOW_BEHAVIORS,
            MAKE_COPLANAR_REFERENCES,
            MAKE_COPLANAR_RELATIONS,
        )

        self.assertEqual(
            MAKE_COPLANAR_GROUPS,
            ("Motion Face", "Stationary Face", "Motion Group"),
        )
        self.assertEqual(
            MAKE_COPLANAR_HUD_FILTERS,
            ("Single Face", "Tangent Faces", "Adjacent Faces",
             "Feature Faces", "Body Faces", "Region Faces",
             "Connected Blend Faces", "All Blend Faces",
             "Boss or Pocket Faces", "Rib Faces"),
        )
        self.assertEqual(
            MAKE_COPLANAR_RELATIONS,
            ("Select Coaxial", "Select Tangent", "Select Coplanar",
             "Select Coplanar Axes", "Select Equal Radius",
             "Select Symmetric", "Select Offset", "Select Same Orbit"),
        )
        self.assertEqual(
            MAKE_COPLANAR_REFERENCES,
            ("Absolute - Work Part", "Absolute - Displayed Part",
             "WCS - Displayed Part", "New CSYS"),
        )
        self.assertEqual(
            MAKE_COPLANAR_OVERFLOW_BEHAVIORS,
            ("Automatic", "Extend Change Face", "Extend Incident Face",
             "Extend Cap Face"),
        )
        self.assertIn("Make Coplanar (Less)", MAKE_COPLANAR_GEAR_ITEMS)
        self.assertIn("Make Coplanar (More)", MAKE_COPLANAR_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", MAKE_COPLANAR_GEAR_ITEMS)
        self.assertIn("Reset", MAKE_COPLANAR_GEAR_ITEMS)
        self.assertIn("Help", MAKE_COPLANAR_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            MakeCoplanarDialog,
            MakeCoplanarDialogOptions,
            MakeCoplanarFaceFinder,
            MakeCoplanarFooter,
            MakeCoplanarFoundEntry,
            MakeCoplanarHud,
            MakeCoplanarHudOptions,
            MakeCoplanarMenu,
            MakeCoplanarReference,
            MakeCoplanarResults,
            MakeCoplanarSelection,
            MakeCoplanarSettings,
        )

        self.assertEqual(MakeCoplanarDialog.TITLE, "Make Coplanar")
        self.assertEqual(MakeCoplanarHudOptions.TITLE, "Options")

    def test_found_label_cleanup(self) -> None:
        from nxoperator import MakeCoplanarResults

        self.assertEqual(MakeCoplanarResults._clean_label("Offset (2)"), "Offset")
        self.assertEqual(MakeCoplanarResults._clean_label("Offset"), "Offset")
        self.assertEqual(MakeCoplanarResults._clean_label("Coplanar Axes (3)"),
                         "Coplanar Axes")


if __name__ == "__main__":
    unittest.main()
