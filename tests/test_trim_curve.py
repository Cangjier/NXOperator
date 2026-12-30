from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class TrimCurveObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_trim_curve", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.trim_curve import (
            TRIM_CURVE_CURVE_RULES,
            TRIM_CURVE_DIRECTIONS,
            TRIM_CURVE_EXTENSIONS,
            TRIM_CURVE_FACE_RULES,
            TRIM_CURVE_GEAR_ITEMS,
            TRIM_CURVE_INPUT_CURVES,
            TRIM_CURVE_OBJECT_TYPES,
            TRIM_CURVE_OPERATIONS,
            TRIM_CURVE_SECTIONS,
            TRIM_CURVE_VECTOR_TYPES,
        )

        self.assertEqual(TRIM_CURVE_OBJECT_TYPES, ("Selected Object", "Plane"))
        self.assertEqual(TRIM_CURVE_OPERATIONS, ("Trim", "Divide"))
        self.assertEqual(TRIM_CURVE_DIRECTIONS,
                         ("Shortest 3D Distance", "Along Direction"))
        self.assertEqual(TRIM_CURVE_INPUT_CURVES,
                         ("Keep", "Hide", "Delete", "Replace"))
        self.assertEqual(TRIM_CURVE_EXTENSIONS,
                         ("Natural", "Linear", "Circular", "None"))
        self.assertEqual(TRIM_CURVE_CURVE_RULES, (
            "Single Curve", "Connected Curves", "Tangent Curves",
            "Feature Curves", "Face Edges", "Sheet Edges",
            "Curves in Group", "Infer Curves"))
        self.assertEqual(TRIM_CURVE_FACE_RULES, (
            "Single Face", "Tangent Faces", "Adjacent Faces",
            "Face and Adjacent Faces", "Feature Faces", "Body Faces",
            "Region Faces", "Tangent Region Faces"))
        self.assertEqual(TRIM_CURVE_SECTIONS, (
            "Curve to Trim", "Bounding Object", "Trim or Divide", "Settings"))
        self.assertIn("Trim Curve (Less)", TRIM_CURVE_GEAR_ITEMS)
        self.assertIn("Trim Curve (More)", TRIM_CURVE_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", TRIM_CURVE_GEAR_ITEMS)
        self.assertIn("Help (F1)", TRIM_CURVE_GEAR_ITEMS)
        self.assertEqual(len(TRIM_CURVE_VECTOR_TYPES), 16)
        self.assertEqual(TRIM_CURVE_VECTOR_TYPES[0], "Inferred Vector")
        self.assertEqual(TRIM_CURVE_VECTOR_TYPES[-1], "Fixed")

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            TrimCurveDialog,
            TrimCurveDialogOptions,
            TrimCurveGroup,
            TrimCurveHud,
            TrimCurveList,
            TrimCurveRadio,
            TrimCurveSettings,
            TrimCurveVectorDialog,
            TrimCurveVectorRow,
            TrimCurveVectorType,
        )

    def test_group_children_cover_observed_controls(self) -> None:
        from nxoperator.trim_curve import _GROUP_CHILDREN

        self.assertIn("Select Curve", _GROUP_CHILDREN["Curve to Trim"])
        self.assertIn("Object Type", _GROUP_CHILDREN["Bounding Object"])
        self.assertIn("Specify Plane", _GROUP_CHILDREN["Bounding Object"])
        self.assertIn("Operation", _GROUP_CHILDREN["Trim or Divide"])
        self.assertIn("Select Region", _GROUP_CHILDREN["Trim or Divide"])
        self.assertIn("Associative", _GROUP_CHILDREN["Settings"])
        self.assertIn("Curve Extension", _GROUP_CHILDREN["Settings"])

    def test_choices_canonicalise_values(self) -> None:
        from nxoperator.trim import _canonical
        from nxoperator.trim_curve import (
            TRIM_CURVE_DIRECTIONS,
            TRIM_CURVE_OBJECT_TYPES,
        )

        self.assertEqual(_canonical("Along Direction",
                                    TRIM_CURVE_DIRECTIONS),
                         "Along Direction")
        self.assertEqual(_canonical("Selected Object",
                                    TRIM_CURVE_OBJECT_TYPES),
                         "Selected Object")
        self.assertIsNone(_canonical("Bogus", TRIM_CURVE_DIRECTIONS))

    def test_dialog_title(self) -> None:
        from nxoperator.trim_curve import TRIM_CURVE_DIALOG_TITLE

        self.assertEqual(TRIM_CURVE_DIALOG_TITLE, "Trim Curve")


if __name__ == "__main__":
    unittest.main()
