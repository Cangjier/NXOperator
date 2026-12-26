from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DivideFaceObjectTests(unittest.TestCase):
    def test_divide_face_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_divide_face", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.divide_face import (
            DIVIDE_FACE_CURVE_RULES,
            DIVIDE_FACE_FACE_RULES,
            DIVIDE_FACE_GEAR_ITEMS,
            DIVIDE_FACE_POINT_METHODS,
            DIVIDE_FACE_PROJECTIONS,
            DIVIDE_FACE_SETTINGS,
            DIVIDE_FACE_TOOL_OPTIONS,
        )

        self.assertEqual(
            DIVIDE_FACE_FACE_RULES,
            ("Single Face", "Tangent Faces", "Adjacent Faces", "Feature Faces",
             "Body Faces", "Region Faces", "Tangent Region Faces"),
        )
        self.assertEqual(
            DIVIDE_FACE_TOOL_OPTIONS,
            ("Object", "Line by Two Points", "Offset Curve in Face",
             "Iso-parametric Curve"),
        )
        self.assertEqual(
            DIVIDE_FACE_PROJECTIONS,
            ("Normal to Face", "Normal to Curve Plane", "Along Vector"),
        )
        self.assertEqual(
            DIVIDE_FACE_CURVE_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Curves in Group", "Infer Curves"),
        )
        self.assertEqual(
            DIVIDE_FACE_SETTINGS,
            ("Hide Dividing Objects", "Do Not Project Curves That Lie in Faces",
             "Extend Dividing Object to Meet Face Edge"),
        )
        self.assertIn("Divide Face (Less)", DIVIDE_FACE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", DIVIDE_FACE_GEAR_ITEMS)
        self.assertIn("Reset", DIVIDE_FACE_GEAR_ITEMS)
        self.assertIn("Help", DIVIDE_FACE_GEAR_ITEMS)
        self.assertIn("Inferred Point", DIVIDE_FACE_POINT_METHODS)
        self.assertIn("Point on Face", DIVIDE_FACE_POINT_METHODS)
        self.assertIn("Show Shortcuts", DIVIDE_FACE_POINT_METHODS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            DivideFaceDialog,
            DivideFaceDialogOptions,
            DivideFaceFooter,
            DivideFaceHud,
            DivideFaceHudOptions,
            DivideFacePointRow,
            DivideFaceProjection,
            DivideFaceSettings,
        )
        from nxoperator.divide_face import DIVIDE_FACE_POINT_METHOD_OFFSETS

        self.assertEqual(DIVIDE_FACE_POINT_METHOD_OFFSETS["Point on Face"], 250)
        self.assertEqual(DIVIDE_FACE_POINT_METHOD_OFFSETS["Existing Point"], 74)
        self.assertEqual(DIVIDE_FACE_POINT_METHOD_OFFSETS["Inferred Point"], 30)


if __name__ == "__main__":
    unittest.main()
