from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class SweepObjectTests(unittest.TestCase):
    def test_sweep_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(
            getattr(NXOperator, "open_sweep_along_guide", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.sweep import (
            SWEEP_BODY_TYPES,
            SWEEP_BOOLEANS,
            SWEEP_GEAR_ITEMS,
        )

        self.assertEqual(SWEEP_BOOLEANS,
                         ("None", "Unite", "Subtract", "Intersect"))
        self.assertEqual(SWEEP_BODY_TYPES, ("Solid", "Sheet"))
        self.assertIn("Sweep Along Guide (Less)", SWEEP_GEAR_ITEMS)
        self.assertIn("Sweep Along Guide (More)", SWEEP_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", SWEEP_GEAR_ITEMS)
        self.assertIn("Reset", SWEEP_GEAR_ITEMS)

    def test_selection_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            SweepBoolean,
            SweepCheck,
            SweepDialog,
            SweepDialogOptions,
            SweepFavoriteDialog,
            SweepFooter,
            SweepHud,
            SweepMenu,
            SweepOffsets,
            SweepSelection,
            SweepSettings,
        )

        from nxoperator.sweep import _canonical
        self.assertEqual(_canonical("unite", ("None", "Unite")), "Unite")


if __name__ == "__main__":
    unittest.main()
