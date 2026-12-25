from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class TextObjectTests(unittest.TestCase):
    def test_text_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_text", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.text import (
            TEXT_ANCHOR_LOCATIONS,
            TEXT_CSYS_MENU,
            TEXT_CSYS_TYPES,
            TEXT_CURVE_ANCHOR_LOCATIONS,
            TEXT_FONT_STYLES,
            TEXT_GEAR_ITEMS,
            TEXT_ORIENTATION_METHODS,
            TEXT_PLACEMENT_METHODS,
            TEXT_SCRIPTS,
            TEXT_TYPES,
        )

        self.assertEqual(TEXT_TYPES, ("Planar", "On Curve", "On Face"))
        self.assertEqual(len(TEXT_ANCHOR_LOCATIONS), 9)
        self.assertEqual(TEXT_ANCHOR_LOCATIONS[0], "Top Left")
        self.assertEqual(TEXT_ANCHOR_LOCATIONS[-1], "Bottom Right")
        self.assertEqual(TEXT_CURVE_ANCHOR_LOCATIONS, ("Center", "Right", "Left"))
        self.assertEqual(TEXT_ORIENTATION_METHODS, ("Natural", "Vector"))
        self.assertEqual(TEXT_PLACEMENT_METHODS, ("Curves on Faces", "Section Plane"))
        self.assertEqual(len(TEXT_SCRIPTS), 9)
        self.assertEqual(TEXT_FONT_STYLES,
                         ("Regular", "Italic", "Bold", "Bold Italic"))
        self.assertEqual(len(TEXT_CSYS_TYPES), 19)
        self.assertEqual(TEXT_CSYS_MENU[-1], "Show Shortcuts")
        self.assertIn("Text (Less)", TEXT_GEAR_ITEMS)
        self.assertIn("Text (More)", TEXT_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", TEXT_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", TEXT_GEAR_ITEMS)
        self.assertIn("Reset", TEXT_GEAR_ITEMS)
        self.assertIn("Help (F1)", TEXT_GEAR_ITEMS)

    def test_text_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            TextCharacterSpacing,
            TextCheck,
            TextChoice,
            TextCsysDialog,
            TextCsysQuickPalette,
            TextCsysRow,
            TextDialog,
            TextDialogOptions,
            TextDimensions,
            TextField,
            TextFold,
            TextFrame,
            TextMenu,
            TextOnCurve,
            TextOnFace,
            TextPointRow,
            TextPrintMark,
            TextProperties,
            TextSettings,
            TextType,
        )


if __name__ == "__main__":
    unittest.main()
