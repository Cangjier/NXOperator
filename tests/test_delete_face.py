from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DeleteFaceObjectTests(unittest.TestCase):
    def test_delete_face_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_delete_face", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.delete_face import (
            DELETE_FACE_BLEND_PREFERENCES,
            DELETE_FACE_CAP_OPTIONS,
            DELETE_FACE_GEAR_ITEMS,
            DELETE_FACE_HUD_FILTERS,
            DELETE_FACE_SETBACKS,
            DELETE_FACE_STYLES,
            DELETE_FACE_TYPES,
        )

        self.assertEqual(DELETE_FACE_TYPES,
                         ("Face", "Blend", "Hole", "Blend Size"))
        self.assertEqual(DELETE_FACE_CAP_OPTIONS,
                         ("Face or Plane", "New Plane"))
        self.assertEqual(DELETE_FACE_SETBACKS,
                         ("Selected Blend", "Neighbor Blend"))
        self.assertEqual(DELETE_FACE_BLEND_PREFERENCES,
                         ("Delete as Notch", "Delete as Cliff"))
        self.assertEqual(DELETE_FACE_HUD_FILTERS,
                         ("Single Face", "Tangent Faces", "Adjacent Faces",
                          "Feature Faces", "Region Faces",
                          "Connected Blend Faces", "All Blend Faces",
                          "Boss or Pocket Faces", "Rib Faces",
                          "Slot Faces"))
        self.assertEqual(DELETE_FACE_STYLES, ("Less", "More"))
        for item in ("Delete Face (Less)", "Delete Face (More)",
                     "Hide Collapsed Groups", "Show Collapsed Groups",
                     "Save Favorite", "Save Favorite As...",
                     "Collapse Dialog", "Reset", "Help (F1)"):
            self.assertIn(item, DELETE_FACE_GEAR_ITEMS)

    def test_label_helpers(self) -> None:
        from nxoperator.trim import _count_of, _label_key

        self.assertEqual(_label_key("]Heal"), "heal")
        self.assertEqual(_label_key("Select Face (1)"), "selectface(1)")
        self.assertEqual(_label_key("< OK >"), "ok")
        self.assertEqual(_count_of("Select Face (2)", "SelectFace"), 2)
        self.assertEqual(_count_of("Select Blend Face (0)",
                                   "SelectBlendFace"), 0)

    def test_dialog_classes(self) -> None:
        from nxoperator import delete_face

        for name in ("DeleteFaceDialog", "DeleteFaceTypeList",
                     "DeleteFaceSelection", "DeleteFaceCheck",
                     "DeleteFaceCapFace", "DeleteFaceSettings",
                     "DeleteFaceBlendPreference", "DeleteFaceHoleGroup",
                     "DeleteFaceBlendSizeGroup", "DeleteFaceFooter",
                     "DeleteFaceDialogOptions", "DeleteFaceHud",
                     "DeleteFaceOptionsDialog"):
            self.assertTrue(hasattr(delete_face, name), name)


if __name__ == "__main__":
    unittest.main()
