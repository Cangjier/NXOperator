from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ThreadObjectTests(unittest.TestCase):
    def test_thread_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_thread", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.thread import (
            THREAD_GEAR_ITEMS,
            THREAD_HANDS,
            THREAD_HOLE_PREFERENCES,
            THREAD_INPUTS,
            THREAD_LIMITS,
            THREAD_METHODS,
            THREAD_SHAFT_PREFERENCES,
            THREAD_STANDARDS,
            THREAD_TITLE,
            THREAD_TYPES,
        )

        self.assertEqual(THREAD_TITLE, "Thread")
        self.assertEqual(THREAD_TYPES, ("Symbolic", "Detailed"))
        self.assertEqual(THREAD_INPUTS, ("Thread Table", "Manual"))
        self.assertEqual(len(THREAD_STANDARDS), 31)
        self.assertEqual(THREAD_STANDARDS[0], "Metric Coarse")
        self.assertEqual(THREAD_STANDARDS[-1], "GJB119.3")
        self.assertIn("Inch UNC", THREAD_STANDARDS)
        self.assertIn("Inch BSPT", THREAD_STANDARDS)
        self.assertEqual(THREAD_HANDS, ("Right Hand", "Left Hand"))
        self.assertEqual(THREAD_METHODS,
                         ("Cut", "Rolled", "Ground", "Milled"))
        self.assertEqual(THREAD_LIMITS,
                         ("Value", "Full", "Short of Full"))
        self.assertEqual(THREAD_HOLE_PREFERENCES,
                         ("Tap Drill Diameter", "Major Diameter"))
        self.assertEqual(THREAD_SHAFT_PREFERENCES,
                         ("Major Diameter", "Shaft Diameter"))
        self.assertIn("Dialog Options", THREAD_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", THREAD_GEAR_ITEMS)
        self.assertIn("Reset", THREAD_GEAR_ITEMS)
        self.assertIn("Help (F1)", THREAD_GEAR_ITEMS)

    def test_thread_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            THREAD_GEAR_ITEMS,
            THREAD_HANDS,
            THREAD_HOLE_PREFERENCES,
            THREAD_INPUTS,
            THREAD_LIMITS,
            THREAD_METHODS,
            THREAD_SHAFT_PREFERENCES,
            THREAD_STANDARDS,
            THREAD_TITLE,
            THREAD_TYPES,
            ThreadCheck,
            ThreadChoice,
            ThreadDetails,
            ThreadDialog,
            ThreadDialogOptions,
            ThreadFace,
            ThreadFavoriteDialog,
            ThreadFold,
            ThreadFooter,
            ThreadHud,
            ThreadInput,
            ThreadLimit,
            ThreadMenu,
            ThreadSettings,
            ThreadSize,
            ThreadStandard,
            ThreadStart,
            ThreadType,
            ThreadValue,
        )

    def test_settings_and_details_groups(self) -> None:
        from nxoperator.thread import ThreadDetails, ThreadSettings

        class Op:
            pass

        class Dialog:
            window = None
            op = Op()

        settings = ThreadSettings(Dialog())
        self.assertEqual(settings.fold.children,
                         ("Hole Size Preference", "Shaft Size Preference",
                          "Extend Start"))
        self.assertEqual(settings.hole_preference.label,
                         "Hole Size Preference")
        self.assertEqual(settings.shaft_preference.label,
                         "Shaft Size Preference")
        self.assertEqual(settings.extend_start.label, "Extend Start")
        details = ThreadDetails(Dialog())
        self.assertEqual(details.fold.children,
                         ("Handedness", "Number of Starts", "Method",
                          "Taper"))
        self.assertEqual(details.handedness.label, "Handedness")
        self.assertEqual(details.method.label, "Method")
        self.assertEqual(details.starts.label, "Number of Starts")
        self.assertEqual(details.taper.label, "Taper")

    def test_limits_and_fields(self) -> None:
        from nxoperator.thread import ThreadLimit

        class Op:
            pass

        class Dialog:
            window = None
            op = Op()

        limit = ThreadLimit(Dialog())
        self.assertEqual(limit.limit.label, "Thread Limit")
        self.assertEqual(limit.length.label, "Thread Length")

    def test_hud_parses_the_length(self) -> None:
        from nxoperator.thread import ThreadHud

        hud = ThreadHud.__new__(ThreadHud)
        hud.current = lambda: "Thread Length 12.5"  # type: ignore[method-assign]
        self.assertEqual(hud.value(), 12.5)


if __name__ == "__main__":
    unittest.main()
