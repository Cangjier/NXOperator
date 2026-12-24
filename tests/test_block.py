from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class BlockObjectTests(unittest.TestCase):
    def test_block_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_block", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.block import (
            BLOCK_BOOLEANS,
            BLOCK_GEAR_ITEMS,
            BLOCK_MODES,
            BLOCK_POINT_TYPES,
        )

        self.assertEqual(BLOCK_MODES,
                         ("Origin and Edge Lengths", "Two Points and Height",
                          "Two Diagonal Points"))
        self.assertEqual(BLOCK_BOOLEANS,
                         ("None", "Unite", "Subtract", "Intersect"))
        self.assertEqual(len(BLOCK_POINT_TYPES), 15)
        self.assertEqual(BLOCK_POINT_TYPES[0], "Inferred Point")
        self.assertEqual(BLOCK_POINT_TYPES[1], "Cursor Location")
        self.assertIn("Block (Less)", BLOCK_GEAR_ITEMS)
        self.assertIn("Block (More)", BLOCK_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", BLOCK_GEAR_ITEMS)
        self.assertIn("Reset", BLOCK_GEAR_ITEMS)

    def test_block_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            BlockBoolean,
            BlockDialog,
            BlockDialogOptions,
            BlockDimensions,
            BlockFavoriteDialog,
            BlockFold,
            BlockFooter,
            BlockMenu,
            BlockMode,
            BlockOrigin,
            BlockPointDialog,
            BlockPointRow,
            BlockPointType,
            BlockSelection,
            BlockSettings,
        )


if __name__ == "__main__":
    unittest.main()
