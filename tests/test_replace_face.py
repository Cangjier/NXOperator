from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ReplaceFaceObjectTests(unittest.TestCase):
    def test_replace_face_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_replace_face", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.replace_face import (
            REPLACE_FACE_FREE_EDGE_PROJECTIONS,
            REPLACE_FACE_GEAR_ITEMS,
            REPLACE_FACE_HUD_FILTERS,
            REPLACE_FACE_OVERFLOW_BEHAVIORS,
            REPLACE_FACE_VECTOR_AXES,
            REPLACE_FACE_VECTOR_METHODS,
            REPLACE_FACE_VECTOR_TYPES,
        )

        self.assertEqual(
            REPLACE_FACE_HUD_FILTERS,
            ("Single Face", "Tangent Faces", "Adjacent Faces",
             "Feature Faces", "Region Faces", "Boss or Pocket Faces",
             "Rib Faces", "Slot Faces"),
        )
        self.assertEqual(
            REPLACE_FACE_OVERFLOW_BEHAVIORS,
            ("Automatic", "Extend Change Face", "Extend Incident Face",
             "Extend Cap Face"),
        )
        self.assertEqual(REPLACE_FACE_FREE_EDGE_PROJECTIONS,
                         ("Normal to Face", "Along Vector"))
        self.assertEqual(REPLACE_FACE_VECTOR_AXES,
                         ("XC", "YC", "ZC", "-XC", "-YC", "-ZC"))
        self.assertIn("inferred", REPLACE_FACE_VECTOR_METHODS)
        self.assertIn("face_normal", REPLACE_FACE_VECTOR_METHODS)
        self.assertIn("ZC-axis", REPLACE_FACE_VECTOR_TYPES)
        self.assertIn("By Expression", REPLACE_FACE_VECTOR_TYPES)
        self.assertIn("Replace Face (Less)", REPLACE_FACE_GEAR_ITEMS)
        self.assertIn("Replace Face (More)", REPLACE_FACE_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", REPLACE_FACE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", REPLACE_FACE_GEAR_ITEMS)
        self.assertIn("Reset", REPLACE_FACE_GEAR_ITEMS)
        self.assertIn("Help", REPLACE_FACE_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ReplaceFaceCheck,
            ReplaceFaceDialog,
            ReplaceFaceDialogOptions,
            ReplaceFaceFavoriteDialog,
            ReplaceFaceFooter,
            ReplaceFaceGroup,
            ReplaceFaceHud,
            ReplaceFaceMenu,
            ReplaceFaceSelection,
            ReplaceFaceSettings,
            ReplaceFaceVector,
            ReplaceFaceVectorDialog,
        )

        self.assertEqual(ReplaceFaceDialog.TITLE, "Replace Face")
        self.assertEqual(ReplaceFaceVectorDialog.TITLE, "Vector")
        self.assertEqual(ReplaceFaceFavoriteDialog.TITLE, "Save Favorite As")


if __name__ == "__main__":
    unittest.main()
