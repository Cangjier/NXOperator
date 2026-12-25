from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ScaleBodyObjectTests(unittest.TestCase):
    def test_open_scale_body_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_scale_body", None)))

    def test_observed_constants(self) -> None:
        from nxoperator.scale_body import (
            SCALE_BODY_GEAR_ITEMS,
            SCALE_BODY_GROUP_CHILDREN,
            SCALE_BODY_GROUPS,
            SCALE_BODY_HUD_RULES,
            SCALE_BODY_MENU,
            SCALE_BODY_SCENE_ITEMS,
            SCALE_BODY_TITLE,
            SCALE_BODY_TYPES,
            SCALE_BODY_SHORTCUTS,
        )

        self.assertEqual(SCALE_BODY_TITLE, "Scale Body")
        self.assertEqual(
            SCALE_BODY_TYPES, ("Uniform", "Axisymmetric", "Non-uniform"))
        self.assertEqual(SCALE_BODY_MENU[-1], "Show Shortcuts")
        self.assertEqual(
            SCALE_BODY_GEAR_ITEMS,
            ("Dialog Options", "Save Favorite", "Save Favorite As...",
             "Collapse Dialog", "Reset", "Help"))
        self.assertEqual(
            SCALE_BODY_GROUPS,
            ("Body to Scale", "Scale Point", "Scale Axis", "Scale CSYS",
             "Scale Factor"))
        self.assertIn("Select Body", SCALE_BODY_GROUP_CHILDREN["Body to Scale"])
        self.assertIn("X Direction", SCALE_BODY_GROUP_CHILDREN["Scale Factor"])
        self.assertEqual(SCALE_BODY_HUD_RULES, ("Single Body",))
        self.assertEqual(
            SCALE_BODY_SCENE_ITEMS,
            ("Selection Scene Bar", "Selection Group", "Reset Scene Bar",
             "Customize..."))
        self.assertEqual(
            [name for name, _ in SCALE_BODY_SHORTCUTS],
            ["Uniform", "Axisymmetric", "Non-uniform"])

    def test_type_matching_tolerates_icon_glyph(self) -> None:
        from nxoperator.scale_body import _type_of

        self.assertEqual(_type_of("Uniform"), "Uniform")
        self.assertEqual(_type_of("INon-uniform"), "Non-uniform")
        self.assertEqual(_type_of("Axisymmetric"), "Axisymmetric")
        self.assertEqual(_type_of("Non-uniform"), "Non-uniform")
        self.assertIsNone(_type_of("Scale Body"))

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ScaleBodyCsysQuickPalette,
            ScaleBodyCsysRow,
            ScaleBodyDialog,
            ScaleBodyDialogOptions,
            ScaleBodyFactor,
            ScaleBodyFavoriteDialog,
            ScaleBodyFooter,
            ScaleBodyGroup,
            ScaleBodyHud,
            ScaleBodyHudOptions,
            ScaleBodyMessage,
            ScaleBodyPointRow,
            ScaleBodySelection,
            ScaleBodySlider,
            ScaleBodyType,
            ScaleBodyValue,
            ScaleBodyVectorRow,
        )

    def test_revolve_menu_matches_icon_prefixed_axis(self) -> None:
        from nxoperator.operator import OcrLine
        from nxoperator.revolve import RevolveMenu

        class _Dialog:
            op = None

        lines = [
            OcrLine("xC XC-axis", 0, 100, 80, 20),
            OcrLine("-xC -XC-axis", 0, 120, 80, 20),
            OcrLine("Fixed", 0, 140, 50, 20),
            OcrLine("(0 Absolute CSYS", 0, 160, 100, 20),
        ]
        menu = RevolveMenu(_Dialog(), 90, lines, (0, 90))
        self.assertEqual(
            menu._line("XC-axis", exact=True, index=0).text, "xC XC-axis")
        self.assertEqual(
            menu._line("-XC-axis", exact=True, index=0).text, "-xC -XC-axis")
        self.assertEqual(menu._line("Fixed", exact=True, index=0).text, "Fixed")
        self.assertEqual(
            menu._line("Absolute CSYS", exact=True, index=0).text,
            "(0 Absolute CSYS")


if __name__ == "__main__":
    unittest.main()
