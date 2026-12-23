from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class SubtractObjectTests(unittest.TestCase):
    def test_subtract_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_subtract", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.subtract import (
            SUBTRACT_BODY_FILTERS,
            SUBTRACT_GEAR_ITEMS,
            SUBTRACT_STYLES,
        )

        self.assertEqual(SUBTRACT_BODY_FILTERS,
                         ("Single Body", "Feature Bodies", "Bodies in Group"))
        self.assertEqual(SUBTRACT_STYLES, ("Less", "More"))
        for item in ("Subtract (Less)", "Subtract (More)",
                     "Save Favorite As...", "Collapse Dialog", "Reset",
                     "Help (F1)"):
            self.assertIn(item, SUBTRACT_GEAR_ITEMS)

    def test_label_and_count_helpers(self) -> None:
        from nxoperator.subtract import SubtractSelection
        from nxoperator.trim import _count_of, _label_key, _menu_key

        self.assertEqual(_label_key("< OK >"), "ok")
        self.assertEqual(_label_key("Select Body (1)"), "selectbody(1)")
        self.assertEqual(_menu_key("Save Favorite As..."), "SaveFavoriteAs")
        self.assertEqual(_count_of("Select Body (1)", "SelectBody"), 1)
        self.assertEqual(_count_of("Select Body (0)", "SelectBody"), 0)
        self.assertTrue(hasattr(SubtractSelection, "select_at"))
        self.assertTrue(hasattr(SubtractSelection, "clear"))

    def test_dialog_classes(self) -> None:
        from nxoperator import subtract

        self.assertTrue(hasattr(subtract, "SubtractDialog"))
        self.assertTrue(hasattr(subtract, "SubtractSettings"))
        self.assertTrue(hasattr(subtract, "SubtractDialogOptions"))
        self.assertTrue(hasattr(subtract, "SubtractHud"))
        self.assertTrue(hasattr(subtract, "SubtractFooter"))


if __name__ == "__main__":
    unittest.main()
