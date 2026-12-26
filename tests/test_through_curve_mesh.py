from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ThroughCurveMeshObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_through_curve_mesh", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.through_curve_mesh import (
            THROUGH_CURVE_MESH_BODY_TYPES,
            THROUGH_CURVE_MESH_CONSTRUCTIONS,
            THROUGH_CURVE_MESH_CONTINUITY,
            THROUGH_CURVE_MESH_EMPHASIS,
            THROUGH_CURVE_MESH_REBUILD,
            THROUGH_CURVE_MESH_SPLIT_DIRECTIONS,
            THROUGH_CURVE_MESH_TOLERANCES,
        )

        self.assertEqual(THROUGH_CURVE_MESH_CONTINUITY,
                         ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)"))
        self.assertEqual(THROUGH_CURVE_MESH_EMPHASIS,
                         ("Both", "Primary", "Cross"))
        self.assertEqual(THROUGH_CURVE_MESH_CONSTRUCTIONS,
                         ("Normal", "Spline Points", "Simple"))
        self.assertEqual(THROUGH_CURVE_MESH_BODY_TYPES, ("Solid", "Sheet"))
        self.assertEqual(THROUGH_CURVE_MESH_REBUILD,
                         ("None", "Degree and Tolerance", "Auto Fit"))
        self.assertEqual(THROUGH_CURVE_MESH_SPLIT_DIRECTIONS,
                         ("Primary", "Cross"))
        self.assertEqual(THROUGH_CURVE_MESH_TOLERANCES,
                         ("Intersection", "G0 (Position)", "G1 (Tangent)",
                          "G2 (Curvature)"))

    def test_gear_menu_items(self) -> None:
        from nxoperator.through_curve_mesh import (
            THROUGH_CURVE_MESH_GEAR_ITEMS,
            THROUGH_CURVE_MESH_STYLES,
        )

        self.assertEqual(THROUGH_CURVE_MESH_STYLES, ("Less", "More"))
        for item in ("Through Curve Mesh (Less)", "Through Curve Mesh (More)",
                     "Hide Collapsed Groups", "Save Favorite As...",
                     "Collapse Dialog", "Reset", "Help (F1)"):
            self.assertIn(item, THROUGH_CURVE_MESH_GEAR_ITEMS)

    def test_dialog_classes(self) -> None:
        from nxoperator import through_curve_mesh as module

        self.assertEqual(module.ThroughCurveMeshDialog.TITLE,
                         "Through Curve Mesh")
        for name in ("ThroughCurveMeshPrimary", "ThroughCurveMeshCross",
                     "ThroughCurveMeshContinuity", "ThroughCurveMeshSpine",
                     "ThroughCurveMeshOutput", "ThroughCurveMeshSettings",
                     "ThroughCurveMeshTolerance", "ThroughCurveMeshHud",
                     "ThroughCurveMeshFooter", "ThroughCurveMeshDialogOptions"):
            self.assertTrue(hasattr(module, name), name)

    def test_subclass_relationships(self) -> None:
        from nxoperator.through_curve_mesh import (
            ThroughCurveMeshChoice,
            ThroughCurveMeshDialog,
            ThroughCurveMeshDialogOptions,
            ThroughCurveMeshSelection,
            ThroughCurveMeshValue,
        )
        from nxoperator.trim import (
            TrimChoice,
            TrimDialog,
            TrimDialogOptions,
            TrimSelection,
            TrimValue,
        )

        self.assertTrue(issubclass(ThroughCurveMeshDialog, TrimDialog))
        self.assertTrue(issubclass(ThroughCurveMeshSelection, TrimSelection))
        self.assertTrue(issubclass(ThroughCurveMeshDialogOptions,
                                   TrimDialogOptions))
        self.assertTrue(issubclass(ThroughCurveMeshChoice, TrimChoice))
        self.assertTrue(issubclass(ThroughCurveMeshValue, TrimValue))

    def test_go_normalization(self) -> None:
        from nxoperator.through_curve_mesh import _normalize_go

        self.assertEqual(_normalize_go("GO (Position)"), "G0 (Position)")
        self.assertEqual(_normalize_go("G1 (Tangent)"), "G1 (Tangent)")


if __name__ == "__main__":
    unittest.main()
