from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ProjectCurveObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_project_curve", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.project_curve import (
            PROJECT_CURVE_ADVANCED_FIT_METHODS,
            PROJECT_CURVE_CURVE_RULES,
            PROJECT_CURVE_DIRECTIONS,
            PROJECT_CURVE_FACE_RULES,
            PROJECT_CURVE_GEAR_ITEMS,
            PROJECT_CURVE_INPUT_CURVES,
            PROJECT_CURVE_JOIN_CURVES,
            PROJECT_CURVE_PROJECTION_OPTIONS,
            PROJECT_CURVE_SECTIONS,
            PROJECT_CURVE_VECTOR_TYPES,
        )

        self.assertEqual(PROJECT_CURVE_DIRECTIONS, (
            "Along Face Normal", "Toward Point", "Toward Line",
            "Along Vector", "Angle to Vector"))
        self.assertEqual(PROJECT_CURVE_PROJECTION_OPTIONS, (
            "None", "Project Both Sides", "Equal Arc Length"))
        self.assertEqual(PROJECT_CURVE_INPUT_CURVES,
                         ("Keep", "Hide", "Delete", "Replace"))
        self.assertEqual(PROJECT_CURVE_JOIN_CURVES,
                         ("No", "Cubic", "General", "Quintic"))
        self.assertEqual(PROJECT_CURVE_ADVANCED_FIT_METHODS, (
            "Degree and Segments", "Degree and Tolerance",
            "Keep Parameterization", "Auto Fit"))
        self.assertEqual(PROJECT_CURVE_CURVE_RULES, (
            "Single Curve", "Connected Curves", "Tangent Curves",
            "Feature Curves", "Face Edges", "Feature Intersection Edges",
            "Sheet Edges", "Region Boundary Curves", "Curves in Group",
            "Infer Curves"))
        self.assertEqual(PROJECT_CURVE_FACE_RULES, (
            "Single Face", "Tangent Faces", "Adjacent Faces", "Feature Faces",
            "Body Faces", "Region Faces", "Tangent Region Faces"))
        self.assertEqual(PROJECT_CURVE_SECTIONS, (
            "Curves or Points to Project", "Objects to Project To",
            "Projection Direction", "Gaps", "Settings"))
        self.assertEqual(len(PROJECT_CURVE_VECTOR_TYPES), 15)
        self.assertEqual(PROJECT_CURVE_VECTOR_TYPES[0], "Inferred Vector")
        self.assertEqual(PROJECT_CURVE_VECTOR_TYPES[-1], "By Expression")
        self.assertIn("Project Curve (Less)", PROJECT_CURVE_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", PROJECT_CURVE_GEAR_ITEMS)
        self.assertIn("Help (F1)", PROJECT_CURVE_GEAR_ITEMS)

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ProjectCurveChoice,
            ProjectCurveDialog,
            ProjectCurveDialogOptions,
            ProjectCurveFooter,
            ProjectCurveGroup,
            ProjectCurveHud,
            ProjectCurveVectorDialog,
            ProjectCurveVectorRow,
            ProjectCurveVectorType,
        )

    def test_group_children_cover_observed_controls(self) -> None:
        from nxoperator.project_curve import _GROUP_CHILDREN

        self.assertIn("Select Curve or Point",
                      _GROUP_CHILDREN["Curves or Points to Project"])
        self.assertIn("Specify Plane", _GROUP_CHILDREN["Objects to Project To"])
        self.assertIn("Projection Option",
                      _GROUP_CHILDREN["Projection Direction"])
        self.assertIn("Create Curves to Bridge Gaps", _GROUP_CHILDREN["Gaps"])
        self.assertIn("Advanced Curve Fit", _GROUP_CHILDREN["Settings"])

    def test_direction_choice_canonicalises_values(self) -> None:
        from nxoperator.trim import _canonical
        from nxoperator.project_curve import PROJECT_CURVE_DIRECTIONS

        self.assertEqual(_canonical("Toward Point", PROJECT_CURVE_DIRECTIONS),
                         "Toward Point")
        self.assertEqual(_canonical("Along Face Normal",
                                    PROJECT_CURVE_DIRECTIONS),
                         "Along Face Normal")
        self.assertIsNone(_canonical("Bogus", PROJECT_CURVE_DIRECTIONS))

    def test_dialog_title(self) -> None:
        from nxoperator.project_curve import PROJECT_CURVE_DIALOG_TITLE

        self.assertEqual(PROJECT_CURVE_DIALOG_TITLE, "Project Curve")


if __name__ == "__main__":
    unittest.main()
