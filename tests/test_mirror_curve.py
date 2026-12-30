from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class MirrorCurveObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_mirror_curve", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.mirror_curve import (
            MIRROR_CURVE_FOOTER,
            MIRROR_CURVE_GEAR_ITEMS,
            MIRROR_CURVE_GROUPS,
            MIRROR_CURVE_HUD_RULES,
            MIRROR_CURVE_OPTIONS,
            MIRROR_CURVE_REFERENCE_GEOMETRY,
            MIRROR_CURVE_SETTINGS,
            MIRROR_CURVE_SHORTCUT_ITEMS,
            MIRROR_CURVE_TITLE,
        )

        self.assertEqual(MIRROR_CURVE_TITLE, "Mirror Curve")
        self.assertEqual(MIRROR_CURVE_GROUPS,
                         ("Curve to Mirror", "Centerline", "Settings"))
        self.assertEqual(MIRROR_CURVE_SETTINGS,
                         ("Create Persistent Relation", "Show Ends",
                          "Reference Geometry"))
        self.assertEqual(MIRROR_CURVE_REFERENCE_GEOMETRY,
                         ("Convert Input Curves to Reference",
                          "Convert Centerline to Reference",
                          "Create Reference Geometry"))
        self.assertEqual(MIRROR_CURVE_HUD_RULES,
                         ("Single Curve", "Connected Curves",
                          "Tangent Curves", "Curves in Group"))
        self.assertEqual(MIRROR_CURVE_OPTIONS,
                         ("Chain Between", "Tangent Angle (Degrees)"))
        self.assertEqual(MIRROR_CURVE_FOOTER, ("OK", "Apply", "Cancel"))
        self.assertEqual(MIRROR_CURVE_GEAR_ITEMS,
                         ("Hide Collapsed Groups", "Show Collapsed Groups",
                          "Save Favorite", "Save Favorite As...",
                          "Collapse Dialog", "Reset", "Help"))
        self.assertIn("Finish Sketch", MIRROR_CURVE_SHORTCUT_ITEMS)
        self.assertIn("Undo", MIRROR_CURVE_SHORTCUT_ITEMS)

    def test_rule_normalization(self) -> None:
        from nxoperator.mirror_curve import MIRROR_CURVE_HUD_RULES, _canonical

        self.assertEqual(_canonical("connected curves", MIRROR_CURVE_HUD_RULES),
                         "Connected Curves")
        self.assertEqual(_canonical("Single Curve", MIRROR_CURVE_HUD_RULES),
                         "Single Curve")
        self.assertIsNone(_canonical("Spline", MIRROR_CURVE_HUD_RULES))

    def test_selection_count_parsing(self) -> None:
        from nxoperator.mirror_curve import _count, _row_label

        self.assertEqual(_count("Select Curve (3)"), 3)
        self.assertEqual(_count("Select Centerline (0)"), 0)
        self.assertEqual(_row_label("- Select Curve (0)"), "Select Curve")
        self.assertEqual(_row_label("✓ Select Centerline (1)"),
                         "Select Centerline")

    def test_dialog_classes(self) -> None:
        from nxoperator import mirror_curve as module

        for name in ("MirrorCurveMenu", "MirrorCurveCheck",
                     "MirrorCurveSettings", "MirrorCurveSelection",
                     "MirrorCurveFooter", "MirrorCurveHud",
                     "MirrorCurveOptionsDialog", "MirrorCurveDialogOptions",
                     "MirrorCurveShortcutMenu", "MirrorCurveDialog",
                     "open_mirror_curve"):
            self.assertTrue(hasattr(module, name), name)

    def test_dialog_parts(self) -> None:
        from nxoperator.mirror_curve import MirrorCurveDialog

        source = inspect.getsource(MirrorCurveDialog.__init__)
        for name in ("curve", "centerline", "settings", "hud", "footer",
                     "dialog_options"):
            self.assertIn("self." + name, source)
        for name in ("open", "exists", "pick_curve", "pick_centerline",
                     "mirror", "shortcut_menu", "cancel"):
            self.assertTrue(callable(getattr(MirrorCurveDialog, name, None)),
                            name)

    def test_settings_defaults_are_observed_rows(self) -> None:
        from nxoperator.mirror_curve import MirrorCurveSettings

        source = inspect.getsource(MirrorCurveSettings.__init__)
        self.assertIn("Convert Input Curves to Reference", source)
        self.assertIn("Convert Centerline to Reference", source)
        self.assertIn("Create Reference Geometry", source)
        self.assertIn("Create Persistent Relation", source)
        self.assertIn("Show Ends", source)

    def test_close_points_do_not_escape_menu(self) -> None:
        from nxoperator.mirror_curve import MirrorCurveMenu

        class FakeOp:
            def __init__(self) -> None:
                self.calls = []

            def click(self, *args):
                self.calls.append(args)

            def chord(self, *args):
                self.calls.append(args)

            def wait(self, *args):
                return None

        class FakeDialog:
            op = FakeOp()

        menu = MirrorCurveMenu(FakeDialog(), [], close_point=(10, 20))
        menu.close()
        # Escape closes the popup only and keeps the docked dialog open.
        self.assertEqual(FakeDialog.op.calls, [("escape",)])


if __name__ == "__main__":
    unittest.main()
