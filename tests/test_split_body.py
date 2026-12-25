from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class SplitBodyObjectTests(unittest.TestCase):
    def test_open_split_body_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_split_body", None)))

    def test_observed_constants(self) -> None:
        from nxoperator import (
            SPLIT_BODY_BODY_RULES,
            SPLIT_BODY_CURVE_RULES,
            SPLIT_BODY_CURVE_TOGGLES,
            SPLIT_BODY_FACE_RULES,
            SPLIT_BODY_GEAR_ITEMS,
            SPLIT_BODY_POINT_METHODS,
            SPLIT_BODY_TITLE,
            SPLIT_BODY_TOOL_OPTIONS,
            SPLIT_BODY_VECTOR_METHODS,
        )

        self.assertEqual(SPLIT_BODY_TITLE, "Split Body")
        self.assertEqual(
            SPLIT_BODY_TOOL_OPTIONS,
            ("Face or Plane", "New Plane", "Extrude", "Revolve"))
        self.assertEqual(
            SPLIT_BODY_BODY_RULES,
            ("Single Body", "Feature Bodies", "Bodies in Group",
             "Tangent Sheet Bodies", "Adjacent Sheet Bodies",
             "Connected Sheet Bodies", "Sheet and Adjacent Sheet Bodies"))
        self.assertEqual(
            SPLIT_BODY_FACE_RULES,
            ("Single Face", "Tangent Faces", "Adjacent Faces", "Feature Faces",
             "Body Faces", "Region Faces", "Tangent Region Faces"))
        self.assertEqual(
            SPLIT_BODY_CURVE_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Sheet Edges",
             "Region Boundary Curves", "Curves in Group", "Infer Curves"))
        self.assertEqual(
            SPLIT_BODY_CURVE_TOGGLES,
            ("Stop at Intersection", "Follow Fillet", "Chain within Feature"))
        self.assertEqual(
            SPLIT_BODY_GEAR_ITEMS,
            ("Split Body (Less)", "Split Body (More)", "Save Favorite",
             "Save Favorite As...", "Collapse Dialog", "Reset", "Help"))
        self.assertEqual(SPLIT_BODY_VECTOR_METHODS["zc"], 261)
        self.assertEqual(SPLIT_BODY_POINT_METHODS["cursor_location"], 64)

    def test_classes_are_exported(self) -> None:
        from nxoperator import (
            SplitBodyCheck,
            SplitBodyCurveHud,
            SplitBodyCurveRow,
            SplitBodyDialog,
            SplitBodyDialogOptions,
            SplitBodyFold,
            SplitBodyGroup,
            SplitBodyHud,
            SplitBodyPointRow,
            SplitBodySection,
            SplitBodySelection,
            SplitBodySettings,
            SplitBodySpecifyPlane,
            SplitBodySubmit,
            SplitBodyVectorRow,
        )

        for cls in (SplitBodyCheck, SplitBodyCurveHud, SplitBodyCurveRow,
                    SplitBodyDialog, SplitBodyDialogOptions, SplitBodyFold,
                    SplitBodyGroup, SplitBodyHud, SplitBodyPointRow,
                    SplitBodySection, SplitBodySelection, SplitBodySettings,
                    SplitBodySpecifyPlane, SplitBodySubmit,
                    SplitBodyVectorRow):
            self.assertTrue(isinstance(cls, type))


if __name__ == "__main__":
    unittest.main()
