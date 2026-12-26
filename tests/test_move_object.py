from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MoveObjectConstantsTests(unittest.TestCase):
    def test_motion_list_is_the_observed_nx_2606_list(self) -> None:
        from nxoperator.move_object import MOVE_OBJECT_MOTIONS

        self.assertEqual(MOVE_OBJECT_MOTIONS, (
            "Dynamic", "Distance", "Angle", "Distance between Points",
            "Radial Distance", "Point to Point", "Rotate by Three Points",
            "Align Axis to Vector", "CSYS to CSYS", "Delta XYZ",
        ))

    def test_motion_rows_cover_every_motion(self) -> None:
        from nxoperator.move_object import (
            MOVE_OBJECT_MOTION_ROWS,
            MOVE_OBJECT_MOTIONS,
        )

        self.assertEqual(tuple(MOVE_OBJECT_MOTION_ROWS), MOVE_OBJECT_MOTIONS)
        self.assertEqual(MOVE_OBJECT_MOTION_ROWS["Dynamic"], ())
        self.assertIn("Specify Vector",
                      MOVE_OBJECT_MOTION_ROWS["Distance"])
        self.assertIn("Specify From CSYS",
                      MOVE_OBJECT_MOTION_ROWS["CSYS to CSYS"])
        self.assertIn("Reverse Direction",
                      MOVE_OBJECT_MOTION_ROWS["Distance"])

    def test_result_layer_and_settings_lists(self) -> None:
        from nxoperator.move_object import (
            MOVE_OBJECT_GEAR_ITEMS,
            MOVE_OBJECT_LAYER_OPTIONS,
            MOVE_OBJECT_REFERENCES,
            MOVE_OBJECT_RESULTS,
            MOVE_OBJECT_SETTINGS,
        )

        self.assertEqual(MOVE_OBJECT_RESULTS, ("Move Original", "Copy Original"))
        self.assertEqual(MOVE_OBJECT_LAYER_OPTIONS,
                         ("Original", "Work", "As Specified"))
        self.assertEqual(MOVE_OBJECT_REFERENCES, (
            "Absolute - Work Part", "Absolute - Displayed Part",
            "WCS - Displayed Part"))
        self.assertEqual(MOVE_OBJECT_SETTINGS, (
            "Move Parents", "Associative", "Update Dependent Features",
            "Create Trace Lines"))
        self.assertIn("Collapse Dialog", MOVE_OBJECT_GEAR_ITEMS)
        self.assertIn("Reset", MOVE_OBJECT_GEAR_ITEMS)


class MoveObjectObjectTests(unittest.TestCase):
    def test_open_move_object_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_move_object", None)))

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            MoveObjectCheck,
            MoveObjectChoice,
            MoveObjectDialog,
            MoveObjectDialogOptions,
            MoveObjectFavoriteDialog,
            MoveObjectFooter,
            MoveObjectMenu,
            MoveObjectMode,
            MoveObjectPointDialog,
            MoveObjectResult,
            MoveObjectRow,
            MoveObjectSelection,
            MoveObjectSettings,
            MoveObjectTransform,
            MoveObjectValue,
            MoveObjectVectorDialog,
        )


if __name__ == "__main__":
    unittest.main()
