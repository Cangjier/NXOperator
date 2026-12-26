from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DeleteBodyObjectTests(unittest.TestCase):
    def test_delete_body_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_delete_body", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.delete_body import (
            DELETE_BODY_BODY_RULES,
            DELETE_BODY_GEAR_ITEMS,
            DELETE_BODY_HUD_OPTIONS,
            DELETE_BODY_STATUS,
            DELETE_BODY_TITLE,
        )

        self.assertEqual(DELETE_BODY_TITLE, "Delete Body")
        self.assertEqual(
            DELETE_BODY_BODY_RULES,
            ("Single Body", "Feature Bodies", "Bodies in Group"),
        )
        self.assertIn("Delete Body (Less)", DELETE_BODY_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", DELETE_BODY_GEAR_ITEMS)
        self.assertIn("Reset", DELETE_BODY_GEAR_ITEMS)
        self.assertIn("Help", DELETE_BODY_GEAR_ITEMS)
        self.assertIn("Chain Between", DELETE_BODY_HUD_OPTIONS)
        self.assertIn("Tangent Angle (Degrees)", DELETE_BODY_HUD_OPTIONS)
        self.assertIn("Select bodies to delete", DELETE_BODY_STATUS)
        self.assertIn(
            "Select exceptions from the bodies that are selected to be deleted",
            DELETE_BODY_STATUS,
        )

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            DeleteBodyDialog,
            DeleteBodyDialogOptions,
            DeleteBodyFooter,
            DeleteBodyGroup,
            DeleteBodyHud,
            DeleteBodyHudOptions,
            DeleteBodySelection,
        )

    def test_selection_clear_is_documented(self) -> None:
        from nxoperator.delete_body import DeleteBodySelection

        self.assertTrue(callable(DeleteBodySelection.deselect_at))
        self.assertTrue(callable(DeleteBodySelection.clear))
        self.assertTrue(callable(DeleteBodySelection.count))


if __name__ == "__main__":
    unittest.main()
