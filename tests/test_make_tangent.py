from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MakeTangentObjectTests(unittest.TestCase):
    def test_make_tangent_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_make_tangent", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.make_tangent import (
            MAKE_TANGENT_GEAR_ITEMS,
            MAKE_TANGENT_GROUPS,
            MAKE_TANGENT_HUD_FILTERS,
            MAKE_TANGENT_OVERFLOW_BEHAVIORS,
            MAKE_TANGENT_REFERENCES,
            MAKE_TANGENT_RELATIONS,
        )

        self.assertEqual(
            MAKE_TANGENT_GROUPS,
            ("Motion Face", "Stationary Face", "Through Point", "Motion Group"),
        )
        self.assertEqual(
            MAKE_TANGENT_HUD_FILTERS,
            ("Single Face", "Tangent Faces", "Adjacent Faces",
             "Feature Faces", "Region Faces", "Boss or Pocket Faces",
             "Rib Faces", "Slot Faces"),
        )
        self.assertEqual(
            MAKE_TANGENT_RELATIONS,
            ("Select Coaxial", "Select Tangent", "Select Coplanar",
             "Select Coplanar Axes", "Select Equal Radius",
             "Select Symmetric", "Select Offset", "Select Same Orbit"),
        )
        self.assertEqual(
            MAKE_TANGENT_REFERENCES,
            ("Absolute - Work Part", "Absolute - Displayed Part",
             "WCS - Displayed Part", "New CSYS"),
        )
        self.assertEqual(
            MAKE_TANGENT_OVERFLOW_BEHAVIORS,
            ("Automatic", "Extend Change Face", "Extend Incident Face",
             "Extend Cap Face"),
        )
        self.assertIn("Make Tangent (Less)", MAKE_TANGENT_GEAR_ITEMS)
        self.assertIn("Make Tangent (More)", MAKE_TANGENT_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", MAKE_TANGENT_GEAR_ITEMS)
        self.assertIn("Reset", MAKE_TANGENT_GEAR_ITEMS)
        self.assertIn("Help", MAKE_TANGENT_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            MakeTangentDialog,
            MakeTangentDialogOptions,
            MakeTangentFaceFinder,
            MakeTangentFooter,
            MakeTangentFoundEntry,
            MakeTangentHud,
            MakeTangentHudOptions,
            MakeTangentMenu,
            MakeTangentReference,
            MakeTangentResults,
            MakeTangentSelection,
            MakeTangentSettings,
            MakeTangentThroughPoint,
        )

        self.assertEqual(MakeTangentDialog.TITLE, "Make Tangent")
        self.assertEqual(MakeTangentHudOptions.TITLE, "Options")
        self.assertEqual(MakeTangentThroughPoint.ROW, "Specify Point")
        self.assertEqual(MakeTangentThroughPoint.PROMPT,
                         "Select object to infer point")

    def test_through_point_group_children(self) -> None:
        from nxoperator.make_tangent import _MakeTangentGroup

        self.assertEqual(_MakeTangentGroup._CHILDREN["Through Point"],
                         ("Specify Point",))
        self.assertIn("Motion Face", _MakeTangentGroup._CHILDREN)
        self.assertIn("Motion Group", _MakeTangentGroup._CHILDREN)

    def test_found_label_cleanup(self) -> None:
        from nxoperator import MakeTangentResults

        self.assertEqual(MakeTangentResults._clean_label("Offset (2)"), "Offset")
        self.assertEqual(MakeTangentResults._clean_label("Tangent (3)"), "Tangent")


if __name__ == "__main__":
    unittest.main()
