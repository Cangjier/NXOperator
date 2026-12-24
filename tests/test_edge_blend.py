from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class EdgeBlendObjectTests(unittest.TestCase):
    def test_edge_blend_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_edge_blend", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.edge_blend import (
            EDGE_BLEND_CONIC_METHODS,
            EDGE_BLEND_CONTINUITY,
            EDGE_BLEND_EDGE_RULES,
            EDGE_BLEND_LENGTH_LIMIT_OBJECTS,
            EDGE_BLEND_OVERFLOW_PREFERENCES,
            EDGE_BLEND_SETTINGS,
            EDGE_BLEND_SHAPES,
            EDGE_BLEND_STOP_SHORT_LIMITS,
        )

        self.assertEqual(EDGE_BLEND_CONTINUITY,
                         ("G1 (Tangent)", "G2 (Curvature)"))
        self.assertEqual(EDGE_BLEND_SHAPES, ("Circular", "Conic"))
        self.assertEqual(EDGE_BLEND_CONIC_METHODS,
                         ("Boundary and Center", "Boundary and Rho",
                          "Center and Rho"))
        self.assertEqual(EDGE_BLEND_STOP_SHORT_LIMITS,
                         ("Distance", "Blend Intersection"))
        self.assertEqual(EDGE_BLEND_LENGTH_LIMIT_OBJECTS,
                         ("Plane", "Face", "Edge"))
        self.assertEqual(EDGE_BLEND_OVERFLOW_PREFERENCES,
                         ("Roll across Smooth Edge", "Roll along Edge",
                          "Trim Blend"))
        self.assertIn("Tangent Edges", EDGE_BLEND_EDGE_RULES)
        self.assertIn("Vertex Edges", EDGE_BLEND_EDGE_RULES)
        self.assertIn("Remove Self-intersections", EDGE_BLEND_SETTINGS)
        self.assertIn("Segment Blend to Match Face Segments",
                      EDGE_BLEND_SETTINGS)

    def test_label_and_menu_keys(self) -> None:
        from nxoperator.edge_blend import _label_key, _menu_key

        self.assertEqual(_label_key("\u2611Select Edge (2)"),
                         "selectedge(2)")
        self.assertEqual(_label_key("\u2611Enable Length Limit"),
                         "enablelengthlimit")
        self.assertEqual(_menu_key("Edge Blend (More)"), "EdgeBlend(More)")
        self.assertEqual(_menu_key("? Offset and Angle"), "OffsetandAngle")


if __name__ == "__main__":
    unittest.main()
