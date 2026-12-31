from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.move_edge import (  # noqa: E402
    MOVE_EDGE_END_FACE_BEHAVIOR,
    MOVE_EDGE_ERRORS,
    MOVE_EDGE_FOOTER,
    MOVE_EDGE_HUD_OPTIONS,
    MOVE_EDGE_MOTION_MENU,
    MOVE_EDGE_MOTION_ROWS,
    MOVE_EDGE_MOTIONS,
    MOVE_EDGE_REFERENCES,
    MOVE_EDGE_RULES,
    MOVE_EDGE_TITLE,
    MOVE_EDGE_VALUE_MENU,
    MOVE_EDGE_VECTOR_CHOICES,
    MOVE_EDGE_VECTOR_MENU,
    MoveEdgeCheck,
    MoveEdgeChoice,
    MoveEdgeDialog,
    MoveEdgeDialogOptions,
    MoveEdgeFavoriteDialog,
    MoveEdgeFold,
    MoveEdgeFooter,
    MoveEdgeHud,
    MoveEdgeHudOptions,
    MoveEdgeMenu,
    MoveEdgePicker,
    MoveEdgeSelection,
    MoveEdgeSettings,
    MoveEdgeTransform,
    MoveEdgeValue,
    MoveEdgeVectorDialog,
    MoveEdgeVectorMenu,
    _VECTOR_ROW_OFFSETS,
    _canonical,
    _vector_canonical,
)


class MoveEdgeTests(unittest.TestCase):
    def test_title_and_motion_order(self) -> None:
        self.assertEqual(MOVE_EDGE_TITLE, "Move Edge")
        self.assertEqual(
            MOVE_EDGE_MOTIONS,
            (
                "Distance",
                "Distance-Angle",
                "Distance between Points",
                "Radial Distance",
                "Point to Point",
                "Rotate by Three Points",
                "Align Axis to Vector",
                "CSYS to CSYS",
                "Delta XYZ",
            ),
        )
        self.assertEqual(len(MOVE_EDGE_MOTIONS), 9)
        self.assertEqual(MOVE_EDGE_MOTION_MENU[-1], "Show Shortcuts")
        self.assertEqual(len(MOVE_EDGE_MOTION_MENU), 10)

    def test_every_motion_has_observed_rows(self) -> None:
        self.assertEqual(set(MOVE_EDGE_MOTION_ROWS), set(MOVE_EDGE_MOTIONS))
        self.assertIn("Specify Distance Vector", MOVE_EDGE_MOTION_ROWS["Distance-Angle"])
        self.assertIn("Specify Start Point", MOVE_EDGE_MOTION_ROWS["Rotate by Three Points"])
        self.assertEqual(MOVE_EDGE_MOTION_ROWS["Point to Point"],
                         ("Specify From Point", "Specify To Point",
                          "End Face Behavior", "Preview"))
        for mode, rows in MOVE_EDGE_MOTION_ROWS.items():
            self.assertIn("Preview", rows, mode)
            self.assertIn("End Face Behavior", rows, mode)

    def test_five_edge_rules(self) -> None:
        self.assertEqual(
            MOVE_EDGE_RULES,
            ("Single Edge", "Connected Edges", "Tangent Edges",
             "Feature Edges", "Face Edges"),
        )
        self.assertEqual(_canonical("Tangent Edges", MOVE_EDGE_RULES), "Tangent Edges")
        self.assertEqual(_canonical("faceedges", MOVE_EDGE_RULES), "Face Edges")
        self.assertIsNone(_canonical("Solid Edge", MOVE_EDGE_RULES))

    def test_end_face_behavior_and_reference(self) -> None:
        self.assertEqual(MOVE_EDGE_END_FACE_BEHAVIOR, ("Extend", "Morph"))
        self.assertEqual(MOVE_EDGE_REFERENCES, ("Absolute - Work Part",))

    def test_vector_constructor_menu(self) -> None:
        self.assertEqual(
            MOVE_EDGE_VECTOR_CHOICES,
            ("Inferred Vector", "Two Points", "Curve/Axis Vector",
             "On Curve Vector", "Face/Plane Normal", "XC-axis", "YC-axis",
             "ZC-axis", "-XC-axis", "-YC-axis", "-ZC-axis", "View Direction"),
        )
        self.assertEqual(MOVE_EDGE_VECTOR_MENU[-1], "Show Shortcuts")
        self.assertEqual(len(_VECTOR_ROW_OFFSETS), len(MOVE_EDGE_VECTOR_CHOICES) + 1)
        self.assertEqual(_VECTOR_ROW_OFFSETS[0], 33)
        self.assertEqual(_VECTOR_ROW_OFFSETS[-1], 417)
        self.assertEqual(_vector_canonical("-XC-axis"), "-XC-axis")
        self.assertEqual(_vector_canonical("xc-axis"), "XC-axis")
        self.assertNotEqual(_vector_canonical("XC-axis"), _vector_canonical("-XC-axis"))

    def test_hud_options_value_menu_and_footer(self) -> None:
        self.assertEqual(
            MOVE_EDGE_HUD_OPTIONS,
            ("Chain Between", "Tangent Angle (Degrees)", "Close"),
        )
        self.assertEqual(
            MOVE_EDGE_VALUE_MENU,
            ("Measure...", "Formula...", "f(x) Function...", "Extended Text...",
             "Reference", "Make Constant"),
        )
        self.assertEqual(MOVE_EDGE_FOOTER, ("OK", "Apply", "Cancel"))

    def test_validation_message_is_exact(self) -> None:
        self.assertEqual(
            MOVE_EDGE_ERRORS,
            ("The edges must form a single end-connected chain.",),
        )

    def test_public_objects_are_exported(self) -> None:
        for cls in (MoveEdgeDialog, MoveEdgeSelection, MoveEdgeHud,
                    MoveEdgeHudOptions, MoveEdgeTransform, MoveEdgeSettings,
                    MoveEdgeFold, MoveEdgePicker, MoveEdgeVectorMenu,
                    MoveEdgeVectorDialog, MoveEdgeValue, MoveEdgeChoice,
                    MoveEdgeCheck, MoveEdgeFooter, MoveEdgeDialogOptions,
                    MoveEdgeFavoriteDialog, MoveEdgeMenu):
            self.assertTrue(isinstance(cls, type), cls)

    def test_inheritance_reuses_proven_ui_objects(self) -> None:
        from nxoperator.move_object import (
            MoveObjectCheck,
            MoveObjectChoice,
            MoveObjectDialog,
            MoveObjectFooter,
            MoveObjectMenu,
            MoveObjectRow,
            MoveObjectValue,
            MoveObjectVectorDialog,
        )

        self.assertTrue(issubclass(MoveEdgeDialog, MoveObjectDialog))
        self.assertTrue(issubclass(MoveEdgeMenu, MoveObjectMenu))
        self.assertTrue(issubclass(MoveEdgeChoice, MoveObjectChoice))
        self.assertTrue(issubclass(MoveEdgeValue, MoveObjectValue))
        self.assertTrue(issubclass(MoveEdgeCheck, MoveObjectCheck))
        self.assertTrue(issubclass(MoveEdgeFooter, MoveObjectFooter))
        self.assertTrue(issubclass(MoveEdgePicker, MoveObjectRow))
        self.assertTrue(issubclass(MoveEdgeVectorDialog, MoveObjectVectorDialog))


if __name__ == "__main__":
    unittest.main()
