from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ShellObjectTests(unittest.TestCase):
    def test_shell_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_shell", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.shell import (
            SHELL_FACE_RULES,
            SHELL_GEAR_ITEMS,
            SHELL_TANGENT_EDGE_RULES,
            SHELL_TYPES,
        )

        self.assertEqual(SHELL_TYPES, ("Open", "Closed"))
        self.assertEqual(SHELL_TANGENT_EDGE_RULES,
                         ("Extend Tangent Face", "Add Shelf Face at Tangent Edge"))
        self.assertIn("Single Face", SHELL_FACE_RULES)
        self.assertIn("Face and Adjacent Faces", SHELL_FACE_RULES)
        self.assertIn("Region Faces", SHELL_FACE_RULES)
        self.assertIn("Shell (Less)", SHELL_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", SHELL_GEAR_ITEMS)

    def test_group_objects(self) -> None:
        from nxoperator.shell import (
            ShellAlternateThickness,
            ShellBody,
            ShellDialog,
            ShellFace,
            ShellFavoriteDialog,
            ShellFooter,
            ShellMenu,
            ShellSelectionOptions,
            ShellSettings,
            ShellThickness,
            ShellType,
        )

        for cls in (ShellDialog, ShellType, ShellFace, ShellBody,
                    ShellThickness, ShellAlternateThickness, ShellSettings,
                    ShellFooter, ShellMenu, ShellFavoriteDialog,
                    ShellSelectionOptions):
            self.assertTrue(isinstance(cls, type))

    def test_label_and_menu_keys(self) -> None:
        from nxoperator.shell import _first_number, _label_key, _menu_key

        self.assertEqual(_label_key("\u2611Preview"), "preview")
        self.assertEqual(_label_key("Select Face (2)"), "selectface(2)")
        self.assertEqual(_label_key("< OK >"), "ok")
        self.assertEqual(_menu_key("Shell (More)"), "Shell(More)")
        self.assertEqual(_menu_key("Save Favorite As.."), "SaveFavoriteAs")
        self.assertEqual(_first_number("0.010 mm"), 0.01)
        self.assertIsNone(_first_number("Thickness"))


if __name__ == "__main__":
    unittest.main()
