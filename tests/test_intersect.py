from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class IntersectObjectTests(unittest.TestCase):
    def test_intersect_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_intersect", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.intersect import (
            INTERSECT_BODY_FILTERS,
            INTERSECT_GEAR_ITEMS,
            INTERSECT_STYLES,
        )

        self.assertEqual(INTERSECT_BODY_FILTERS,
                         ("Single Body", "Feature Bodies", "Bodies in Group"))
        self.assertEqual(INTERSECT_STYLES, ("Less", "More"))
        for item in ("Intersect (Less)", "Intersect (More)",
                     "Hide Collapsed Groups", "Show Collapsed Groups",
                     "Save Favorite As...", "Collapse Dialog", "Reset",
                     "Help (F1)"):
            self.assertIn(item, INTERSECT_GEAR_ITEMS)

    def test_label_and_count_helpers(self) -> None:
        from nxoperator.intersect import IntersectSelection
        from nxoperator.trim import _count_of, _label_key, _menu_key

        self.assertEqual(_label_key("Select Body (1)"), "selectbody(1)")
        self.assertEqual(_menu_key("Save Favorite As..."), "SaveFavoriteAs")
        self.assertEqual(_count_of("Select Body (1)", "SelectBody"), 1)
        self.assertEqual(_count_of("Select Body (0)", "SelectBody"), 0)
        self.assertTrue(hasattr(IntersectSelection, "select_at"))
        self.assertTrue(hasattr(IntersectSelection, "clear"))

    def test_dialog_classes(self) -> None:
        from nxoperator import intersect

        self.assertTrue(hasattr(intersect, "IntersectDialog"))
        self.assertTrue(hasattr(intersect, "IntersectSettings"))
        self.assertTrue(hasattr(intersect, "IntersectDialogOptions"))
        self.assertTrue(hasattr(intersect, "IntersectHud"))
        self.assertTrue(hasattr(intersect, "IntersectFooter"))
        self.assertEqual(intersect.IntersectDialog.TITLE, "Intersect")

    def test_subclass_relationships(self) -> None:
        from nxoperator.intersect import (
            IntersectDialog,
            IntersectDialogOptions,
            IntersectFooter,
        )
        from nxoperator.subtract import (
            SubtractDialog,
            SubtractDialogOptions,
            SubtractFooter,
        )

        self.assertTrue(issubclass(IntersectDialog, SubtractDialog))
        self.assertTrue(issubclass(IntersectDialogOptions,
                                   SubtractDialogOptions))
        self.assertTrue(issubclass(IntersectFooter, SubtractFooter))


if __name__ == "__main__":
    unittest.main()
