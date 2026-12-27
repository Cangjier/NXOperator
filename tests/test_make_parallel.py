from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MakeParallelObjectTests(unittest.TestCase):
    def test_make_parallel_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_make_parallel", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.make_parallel import (
            MAKE_PARALLEL_FOUND_GROUPS,
            MAKE_PARALLEL_GEAR_ITEMS,
            MAKE_PARALLEL_GROUPS,
            MAKE_PARALLEL_HUD_FILTERS,
            MAKE_PARALLEL_OVERFLOW_BEHAVIORS,
            MAKE_PARALLEL_REFERENCES,
            MAKE_PARALLEL_RELATIONS,
        )

        self.assertEqual(
            MAKE_PARALLEL_GROUPS,
            ("Motion Face", "Stationary Face", "Through Point", "Motion Group"),
        )
        self.assertEqual(
            MAKE_PARALLEL_HUD_FILTERS,
            ("Single Face", "Tangent Faces", "Adjacent Faces",
             "Feature Faces", "Region Faces", "Boss or Pocket Faces",
             "Rib Faces", "Slot Faces"),
        )
        self.assertEqual(
            MAKE_PARALLEL_RELATIONS,
            ("Select Coaxial", "Select Tangent", "Select Coplanar",
             "Select Coplanar Axes", "Select Equal Radius",
             "Select Symmetric", "Select Offset", "Select Same Orbit"),
        )
        self.assertEqual(
            MAKE_PARALLEL_REFERENCES,
            ("Absolute - Work Part", "Absolute - Displayed Part",
             "WCS - Displayed Part", "New CSYS"),
        )
        self.assertEqual(
            MAKE_PARALLEL_OVERFLOW_BEHAVIORS,
            ("Automatic", "Extend Change Face", "Extend Incident Face",
             "Extend Cap Face"),
        )
        self.assertEqual(
            MAKE_PARALLEL_FOUND_GROUPS,
            ("Coaxial", "Tangent", "Coplanar", "Coplanar Axes",
             "Equal Radius", "Symmetric", "Offset", "Same Orbit"),
        )
        self.assertEqual(
            MAKE_PARALLEL_GEAR_ITEMS,
            ("Make Parallel (Less)", "Make Parallel (More)", "Save Favorite",
             "Save Favorite As...", "Collapse Dialog", "Reset", "Help"),
        )

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            MakeParallelDialog,
            MakeParallelDialogOptions,
            MakeParallelFaceFinder,
            MakeParallelFooter,
            MakeParallelFoundEntry,
            MakeParallelHud,
            MakeParallelHudOptions,
            MakeParallelMenu,
            MakeParallelReference,
            MakeParallelResults,
            MakeParallelSelection,
            MakeParallelSettings,
            MakeParallelThroughPoint,
        )

        self.assertEqual(MakeParallelDialog.TITLE, "Make Parallel")
        self.assertEqual(MakeParallelHudOptions.TITLE, "Options")
        self.assertEqual(MakeParallelThroughPoint.ROW, "Specify Point")
        self.assertEqual(MakeParallelThroughPoint.PROMPT,
                         "Select object to infer point")

    def test_hud_options_expose_chain_between(self) -> None:
        from nxoperator import MakeParallelHudOptions

        self.assertTrue(callable(getattr(MakeParallelHudOptions,
                                         "chain_between", None)))
        self.assertTrue(callable(getattr(MakeParallelHudOptions,
                                         "tangent_angle", None)))

    def test_through_point_group_children(self) -> None:
        from nxoperator.make_parallel import _MakeParallelGroup

        self.assertEqual(_MakeParallelGroup._CHILDREN["Through Point"],
                         ("Specify Point",))
        self.assertIn("Motion Face", _MakeParallelGroup._CHILDREN)
        self.assertIn("Motion Group", _MakeParallelGroup._CHILDREN)

    def test_found_label_cleanup(self) -> None:
        from nxoperator import MakeParallelResults

        self.assertEqual(MakeParallelResults._clean_label("Offset (2)"), "Offset")
        self.assertEqual(MakeParallelResults._clean_label("Tangent (3)"), "Tangent")


if __name__ == "__main__":
    unittest.main()
