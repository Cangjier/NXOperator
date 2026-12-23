from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class TrimObjectTests(unittest.TestCase):
    def test_trim_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_trim_body", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.trim import (
            TRIM_FACE_FILTERS,
            TRIM_PLANE_TYPES,
            TRIM_SELECTION_FILTERS,
            TRIM_TOOL_OPTIONS,
        )

        self.assertEqual(TRIM_TOOL_OPTIONS, ("Face or Plane", "New Plane"))
        self.assertEqual(TRIM_PLANE_TYPES,
                         ("Inferred", "At Distance", "At Angle", "Bisector",
                          "Curves and Points", "Two Lines", "Tangent",
                          "Through Object", "Point and Direction", "On Curve",
                          "YC-ZC Plane", "XC-ZC Plane", "XC-YC Plane",
                          "View Plane", "By Coefficients"))
        self.assertEqual(TRIM_SELECTION_FILTERS,
                         ("Single Body", "Feature Bodies", "Bodies in Group",
                          "Tangent Sheet Bodies", "Adjacent Sheet Bodies",
                          "Connected Sheet Bodies",
                          "Sheet and Adjacent Sheet Bodies"))
        self.assertEqual(TRIM_FACE_FILTERS,
                         ("Single Face", "Tangent Faces", "Adjacent Faces",
                          "Feature Faces", "Body Faces", "Region Faces",
                          "Tangent Region Faces"))

    def test_label_and_menu_keys(self) -> None:
        from nxoperator.trim import _count_of, _label_key, _menu_key

        self.assertEqual(_label_key("√ Select Body (1)"), "selectbody(1)")
        self.assertEqual(_label_key("☑Preview"), "preview")
        self.assertEqual(_label_key("< OK >"), "ok")
        self.assertEqual(_label_key("Select Face or Plane (0)"),
                         "selectfaceorplane(0)")
        self.assertEqual(_menu_key("Save Favorite As..."), "SaveFavoriteAs")
        self.assertEqual(_menu_key("Help (F1)"), "Help(F1)")
        self.assertEqual(_count_of("Select Body (1)", "SelectBody"), 1)
        self.assertEqual(
            _count_of("Select Face or Plane (0)", "SelectFaceorPlane"), 0)

    def test_dialog_classes(self) -> None:
        from nxoperator import trim

        self.assertTrue(hasattr(trim, "TrimDialog"))
        self.assertTrue(hasattr(trim, "TrimPlaneDialog"))
        self.assertTrue(hasattr(trim, "TrimHud"))
        self.assertTrue(callable(getattr(trim.TrimDialog, "open", None)))
        self.assertTrue(callable(getattr(trim.TrimPlaneDialog, "open", None)))


if __name__ == "__main__":
    unittest.main()
