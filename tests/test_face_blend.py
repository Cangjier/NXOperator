from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FaceBlendObjectTests(unittest.TestCase):
    def test_face_blend_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_face_blend", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.face_blend import (
            FACE_BLEND_EDGE_FILTERS,
            FACE_BLEND_FACE_FILTERS,
            FACE_BLEND_ORIENTATIONS,
            FACE_BLEND_RADIUS_METHODS,
            FACE_BLEND_SETTINGS,
            FACE_BLEND_SHAPES,
            FACE_BLEND_TRIM_BLEND,
            FACE_BLEND_TYPES,
            FACE_BLEND_WIDTH_METHODS,
        )

        self.assertEqual(FACE_BLEND_TYPES,
                         ("Two-face", "Three-face", "Feature Intersection Edge"))
        self.assertEqual(FACE_BLEND_ORIENTATIONS, ("Rolling Ball", "Swept Disc"))
        self.assertEqual(FACE_BLEND_WIDTH_METHODS,
                         ("Automatic", "Constant", "Contact Curve"))
        self.assertEqual(FACE_BLEND_SHAPES,
                         ("Circular", "Tangent Symmetric", "Tangent Asymmetric",
                          "Curvature Symmetric", "Curvature Asymmetric"))
        self.assertEqual(FACE_BLEND_RADIUS_METHODS,
                         ("Constant", "Variable", "Limit Curve"))
        self.assertIn("Single Face", FACE_BLEND_FACE_FILTERS)
        self.assertIn("Region Faces", FACE_BLEND_FACE_FILTERS)
        self.assertIn("Feature Intersection Edges", FACE_BLEND_EDGE_FILTERS)
        self.assertEqual(FACE_BLEND_TRIM_BLEND, ("To All", "To Short", "To Long", "None"))
        self.assertIn("Blend across Tangent Edges", FACE_BLEND_SETTINGS)
        self.assertIn("Remove Self-intersections", FACE_BLEND_SETTINGS)

    def test_label_and_menu_keys(self) -> None:
        from nxoperator.face_blend import _label_key, _matches_option, _menu_key

        self.assertEqual(_label_key("\u2611Select Face 1 (2)"),
                         "selectface1(2)")
        self.assertEqual(_label_key("\u2611Enable Length Limit"),
                         "enablelengthlimit")
        self.assertEqual(_menu_key("Face Blend (More)"), "FaceBlend(More)")
        self.assertEqual(_menu_key("? Offset and Angle"), "OffsetandAngle")
        self.assertTrue(_matches_option("Tangent Symme", "Tangent Symmetric"))
        self.assertTrue(_matches_option("Curvature Asym", "Curvature Asymmetric"))
        self.assertFalse(_matches_option("Circular", "Conic"))


if __name__ == "__main__":
    unittest.main()
