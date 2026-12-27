from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class BridgeCurveObjectTests(unittest.TestCase):
    def test_bridge_curve_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_bridge_curve", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.bridge_curve import (
            BRIDGE_CURVE_CONTINUITY,
            BRIDGE_CURVE_DIRECTIONS,
            BRIDGE_CURVE_END_MODES,
            BRIDGE_CURVE_HUD_OPTIONS,
            BRIDGE_CURVE_HUD_RULES,
            BRIDGE_CURVE_LOCATIONS,
            BRIDGE_CURVE_SHAPE_METHODS,
            BRIDGE_CURVE_START_MODES,
            BRIDGE_CURVE_TITLE,
        )

        self.assertEqual(BRIDGE_CURVE_TITLE, "Bridge Curve")
        self.assertEqual(BRIDGE_CURVE_START_MODES, ("Section", "Object"))
        self.assertEqual(
            BRIDGE_CURVE_END_MODES, ("Section", "Object", "Datum", "Vector"))
        self.assertEqual(
            BRIDGE_CURVE_CONTINUITY,
            ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)", "G3 (Flow)"),
        )
        self.assertEqual(
            BRIDGE_CURVE_LOCATIONS,
            ("Arc Length", "% Arc Length", "% Parameter", "Through Point",
             "Show Shortcuts"),
        )
        self.assertEqual(BRIDGE_CURVE_DIRECTIONS, ("Tangent", "Perpendicular"))
        self.assertEqual(
            BRIDGE_CURVE_SHAPE_METHODS,
            ("Tangent Magnitude", "Depth and Skew", "Template Curve"),
        )
        self.assertEqual(
            BRIDGE_CURVE_HUD_RULES,
            ("Single Curve", "Connected Curves", "Tangent Curves",
             "Feature Curves", "Face Edges", "Sheet Edges", "Body Edges"),
        )
        self.assertEqual(
            BRIDGE_CURVE_HUD_OPTIONS,
            ("Selection Scene Bar", "Selection Group", "Reset Scene Bar",
             "Customize..."),
        )

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            BridgeCheck,
            BridgeChoice,
            BridgeCurveConnectivity,
            BridgeCurveConstraintFaces,
            BridgeCurveDialog,
            BridgeCurveDialogOptions,
            BridgeCurveFooter,
            BridgeCurveHud,
            BridgeCurveMicroposition,
            BridgeCurveObject,
            BridgeCurveRadiusConstraint,
            BridgeCurveSettings,
            BridgeCurveShapeControl,
            BridgeFold,
            BridgeNumber,
        )

        from nxoperator.bridge_curve import BridgeShapeField

        self.assertEqual(BridgeCurveDialog.TITLE, "Bridge Curve")
        self.assertTrue(callable(BridgeShapeField.value))
        self.assertTrue(callable(BridgeCurveShapeControl.set_method))
        self.assertTrue(callable(BridgeCurveConnectivity.reverse_direction))


if __name__ == "__main__":
    unittest.main()
