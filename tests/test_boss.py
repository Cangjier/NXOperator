from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class BossObjectTests(unittest.TestCase):
    def test_boss_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_boss", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.boss import (
            BOSS_ENTRY,
            BOSS_FILTERS,
            BOSS_GEAR_ITEMS,
            BOSS_POSITIONING_ICONS,
            BOSS_POSITIONING_METHODS,
            BOSS_REFERENCE_TYPES,
            BOSS_TITLES,
            BOSS_TITLE,
        )

        self.assertEqual(BOSS_TITLE, "Boss")
        self.assertIn("Boss (Legacy)", BOSS_ENTRY)
        self.assertEqual(BOSS_FILTERS, ("Any", "Face", "Datum Plane"))
        self.assertEqual(
            BOSS_POSITIONING_METHODS,
            ("Horizontal", "Vertical", "Parallel", "Perpendicular",
             "Point onto Point", "Point onto Line"),
        )
        self.assertEqual(
            tuple(BOSS_POSITIONING_METHODS),
            tuple(BOSS_POSITIONING_ICONS),
        )
        self.assertEqual(
            BOSS_REFERENCE_TYPES,
            ("End Point", "Solid Face", "Datum Axis", "Datum Plane",
             "Vertical Reference", "Horizontal Reference"),
        )
        self.assertEqual(BOSS_GEAR_ITEMS, ("Collapse Dialog", "Help"))
        self.assertIn("Positioning", BOSS_TITLES)
        self.assertIn("Horizontal Reference", BOSS_TITLES)
        self.assertIn("Vertical Reference", BOSS_TITLES)
        self.assertIn("Point onto Point", BOSS_TITLES)
        self.assertIn("Point onto Line", BOSS_TITLES)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            BossCheck,
            BossDialog,
            BossDialogOptions,
            BossExpression,
            BossFavoriteDialog,
            BossFooter,
            BossMenu,
            BossPlacement,
            BossPositioning,
            BossReverseSide,
            BossTargetSolid,
        )

        self.assertEqual(BossDialog.TITLE, "Boss")

    def test_positioning_icon_offsets_are_ordered(self) -> None:
        from nxoperator.boss import BOSS_POSITIONING_ICONS, BOSS_POSITIONING_METHODS

        offsets = [BOSS_POSITIONING_ICONS[name]
                   for name in BOSS_POSITIONING_METHODS]
        self.assertEqual(offsets, sorted(offsets))
        self.assertEqual(len(set(offsets)), len(offsets))


if __name__ == "__main__":
    unittest.main()
