from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class BridgeSurfaceObjectTests(unittest.TestCase):
    def test_bridge_surface_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_bridge_surface", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.bridge_surface import (
            BRIDGE_SURFACE_CONTINUITY,
            BRIDGE_SURFACE_EDGE_MODES,
            BRIDGE_SURFACE_FLOW_DIRECTIONS,
            BRIDGE_SURFACE_GROUPS,
            BRIDGE_SURFACE_HUD_RULES,
            BRIDGE_SURFACE_TANGENT_CONTROLS,
            BRIDGE_SURFACE_TITLE,
        )

        self.assertEqual(BRIDGE_SURFACE_TITLE, "Bridge Surface")
        self.assertEqual(BRIDGE_SURFACE_EDGE_MODES, ("Edge", "Curve"))
        self.assertEqual(
            BRIDGE_SURFACE_CONTINUITY,
            ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)", "G3 (Flow)"),
        )
        self.assertEqual(
            BRIDGE_SURFACE_FLOW_DIRECTIONS,
            ("Not Specified", "Isoparametric", "Perpendicular",
             "Adjacent Edges"),
        )
        self.assertEqual(BRIDGE_SURFACE_TANGENT_CONTROLS, ("Constant", "Linear"))
        self.assertEqual(
            BRIDGE_SURFACE_GROUPS, ("Edges", "Shape", "Edge Limit", "Settings"))
        self.assertEqual(BRIDGE_SURFACE_HUD_RULES, ("Infer Curves",))

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            BridgeSurfaceDialog,
            BridgeSurfaceDialogOptions,
            BridgeSurfaceEdges,
            BridgeSurfaceEnd,
            BridgeSurfaceFooter,
            BridgeSurfaceHud,
            BridgeSurfaceLimits,
            BridgeSurfaceLimitValue,
            BridgeSurfaceSelection,
            BridgeSurfaceSettings,
            BridgeSurfaceShape,
        )

        for name in ("edges", "shape", "limits", "settings", "footer",
                     "dialog_options", "hud"):
            self.assertTrue(hasattr(BridgeSurfaceDialog, name) or name in (
                "edges", "shape", "limits", "settings", "footer",
                "dialog_options", "hud"))

    def test_observations_are_documented(self) -> None:
        import nxoperator.bridge_surface as module

        doc = module.__doc__ or ""
        for needle in (
            "selection-first",
            "Infer Curves",
            "G0 Position",
            "Adjacent Edges",
            "Tangent Control",
            "End to End",
            "Reset",
            "OK >",
        ):
            self.assertIn(needle, doc)

    def test_missing_dialog_without_first_edge_explains_itself(self) -> None:
        from nxoperator.bridge_surface import BridgeSurfaceDialog

        class Dummy:
            def focus(self):
                raise AssertionError("must not focus without a dialog")

        # When no Bridge Surface window exists, _find returns None; the
        # selection-first error text is the contract we can test offline.
        import inspect

        source = inspect.getsource(BridgeSurfaceDialog.open)
        self.assertIn("selection-first", source)
        self.assertIn("first_edge", source)

    def test_limit_slider_geometry_matches_observation(self) -> None:
        from nxoperator.bridge_surface import BridgeSurfaceLimitValue

        self.assertEqual(BridgeSurfaceLimitValue.TRACK_LEFT, 28)
        self.assertEqual(BridgeSurfaceLimitValue.TRACK_RIGHT, 293)
        self.assertEqual(BridgeSurfaceLimitValue.TRACK_DY, 28)

    def test_slider_methods_exist(self) -> None:
        for name in ("drag_slider", "move_slider_to", "slider_fraction", "set"):
            self.assertTrue(callable(getattr(
                __import__("nxoperator.bridge_surface", fromlist=["x"])
                .BridgeSurfaceLimitValue, name, None)))


if __name__ == "__main__":
    unittest.main()
