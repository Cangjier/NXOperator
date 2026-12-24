from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class SimpleInterferenceObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_simple_interference", None)))
        self.assertTrue(callable(getattr(NXOperator, "open_interference", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.interference import (
            SIMPLE_INTERFERENCE_FACES,
            SIMPLE_INTERFERENCE_GEAR_ITEMS,
            SIMPLE_INTERFERENCE_MESSAGE,
            SIMPLE_INTERFERENCE_RESULTING,
        )

        self.assertEqual(
            SIMPLE_INTERFERENCE_RESULTING,
            ("Highlighted Face Pairs", "Interference Body"),
        )
        self.assertEqual(
            SIMPLE_INTERFERENCE_FACES,
            ("First Pair Only", "Cycle Through All Pairs"),
        )
        self.assertEqual(
            SIMPLE_INTERFERENCE_MESSAGE, "There are no interfering faces."
        )
        self.assertIn("Simple Interference (Less)", SIMPLE_INTERFERENCE_GEAR_ITEMS)
        self.assertIn("Simple Interference (More)", SIMPLE_INTERFERENCE_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", SIMPLE_INTERFERENCE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", SIMPLE_INTERFERENCE_GEAR_ITEMS)
        self.assertIn("Reset", SIMPLE_INTERFERENCE_GEAR_ITEMS)
        self.assertIn("Help", SIMPLE_INTERFERENCE_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            InterferenceDialogOptions,
            InterferenceFavoriteDialog,
            InterferenceFooter,
            InterferenceMenu,
            InterferenceMessage,
            InterferenceSelection,
            SimpleInterferenceDialog,
        )

    def test_body_count_prefix(self) -> None:
        from nxoperator.trim import _count_of, _label_key

        self.assertEqual(_count_of("Select Body (2)", "SelectBody"), 2)
        self.assertIn("selectbody", _label_key("Select Body (0)"))


if __name__ == "__main__":
    unittest.main()
