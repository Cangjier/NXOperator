from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MoveFaceObjectTests(unittest.TestCase):
    def test_move_face_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_move_face", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.move_face import (
            MOVE_FACE_GEAR_ITEMS,
            MOVE_FACE_MOTIONS,
            MOVE_FACE_MOVE_BEHAVIORS,
            MOVE_FACE_OVERFLOW_BEHAVIORS,
            MOVE_FACE_POINT_TYPES,
            MOVE_FACE_REFERENCES,
            MOVE_FACE_RELATED_SETTINGS,
            MOVE_FACE_STEP_FACES,
            MOVE_FACE_TABS,
            MOVE_FACE_VECTOR_TYPES,
        )

        self.assertEqual(len(MOVE_FACE_MOTIONS), 10)
        self.assertEqual(MOVE_FACE_MOTIONS[0], "Distance-Angle")
        self.assertEqual(MOVE_FACE_MOTIONS[-1], "Delta XYZ")
        self.assertEqual(
            MOVE_FACE_REFERENCES,
            ("Absolute - Work Part", "Absolute - Displayed Part",
             "WCS - Displayed Part", "New CSYS"))
        self.assertEqual(MOVE_FACE_MOVE_BEHAVIORS,
                         ("Move and Adapt", "Cut and Paste"))
        self.assertEqual(len(MOVE_FACE_OVERFLOW_BEHAVIORS), 4)
        self.assertEqual(MOVE_FACE_STEP_FACES,
                         ("None", "Extend Neighbors at Smooth Edge"))
        self.assertEqual(len(MOVE_FACE_RELATED_SETTINGS), 7)
        self.assertEqual(MOVE_FACE_TABS, ("Found", "Settings", "Reference"))
        self.assertEqual(len(MOVE_FACE_VECTOR_TYPES), 15)
        self.assertEqual(len(MOVE_FACE_POINT_TYPES), 15)
        self.assertIn("Move Face (Less)", MOVE_FACE_GEAR_ITEMS)
        self.assertIn("Move Face (More)", MOVE_FACE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", MOVE_FACE_GEAR_ITEMS)
        self.assertIn("Help (F1)", MOVE_FACE_GEAR_ITEMS)

    def test_move_face_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            MoveFaceChoice,
            MoveFaceDialog,
            MoveFaceDialogOptions,
            MoveFaceFace,
            MoveFacePointDialog,
            MoveFacePointRow,
            MoveFaceReference,
            MoveFaceRow,
            MoveFaceSettings,
            MoveFaceTransform,
            MoveFaceValue,
            MoveFaceVectorDialog,
            MoveFaceVectorRow,
        )


if __name__ == "__main__":
    unittest.main()
