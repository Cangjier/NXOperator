from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class LineObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_line", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.line import (
            LINE_GEAR_ITEMS,
            LINE_METHODS,
            LINE_MIDPOINT_SHORTCUT_ITEMS,
            LINE_OUTPUT_TYPES,
            LINE_SETTINGS,
            LINE_SHORTCUT_ITEMS,
            LINE_UNITS,
        )

        self.assertEqual(LINE_METHODS, ("Line", "Line From Midpoint"))
        self.assertEqual(LINE_UNITS, ("mm", "in"))
        self.assertEqual(LINE_SETTINGS,
                         ("Chain Curves", "Create Reference Geometry",
                          "Line Output Type"))
        self.assertEqual(LINE_OUTPUT_TYPES,
                         ("Segment Only", "Add Infinite Line",
                          "Infinite Line Only"))
        self.assertEqual(LINE_SHORTCUT_ITEMS,
                         ("Arc", "Break Chain", "Lock Length", "Lock Angle",
                          "Chain Curves", "Create Reference Geometry",
                          "Line Output Type"))
        self.assertEqual(LINE_MIDPOINT_SHORTCUT_ITEMS,
                         ("Lock Length", "Lock Angle",
                          "Create Reference Geometry", "Line Output Type"))
        self.assertEqual(LINE_GEAR_ITEMS,
                         ("Hide Collapsed Groups", "Show Collapsed Groups",
                          "Save Favorite", "Save Favorite As...",
                          "Collapse Dialog", "Reset", "Help"))

    def test_method_normalization(self) -> None:
        from nxoperator.line import LINE_METHODS, _canonical

        self.assertEqual(_canonical("line", LINE_METHODS), "Line")
        self.assertEqual(_canonical("Line From Midpoint", LINE_METHODS),
                         "Line From Midpoint")
        self.assertEqual(_canonical("line from midpoint", LINE_METHODS),
                         "Line From Midpoint")
        self.assertIsNone(_canonical("Arc", LINE_METHODS))

    def test_dialog_classes(self) -> None:
        from nxoperator import line as module

        self.assertEqual(module.LineDialog.TITLE, "Line")
        self.assertEqual(module.LineDialog.TITLES, module.LINE_METHODS)
        for name in ("LineDialog", "LineLocation", "LineBreakChain",
                     "LineField", "LineSettings", "LineCheck",
                     "LineOutputType", "LineFooter", "LineDialogOptions",
                     "LineMenu", "LineShortcutMenu", "LineFavoriteDialog",
                     "open_line"):
            self.assertTrue(hasattr(module, name), name)

    def test_dialog_parts(self) -> None:
        import inspect

        from nxoperator.line import LineDialog, LineField

        source = inspect.getsource(LineDialog.__init__)
        for name in ("location", "break_chain", "length", "angle", "settings"):
            self.assertIn("self." + name, source)
        for name in ("value", "set", "unit", "unit_menu", "locked", "lock",
                     "set_locked", "toggle_lock"):
            self.assertTrue(callable(getattr(LineField, name, None)), name)
        for name in ("expand", "collapse", "expanded",
                     "set_output_type", "set_chain_curves",
                     "set_reference_geometry"):
            self.assertTrue(callable(getattr(
                __import__("nxoperator.line", fromlist=["LineSettings"]).LineSettings,
                name, None)), name)
        settings_source = inspect.getsource(
            __import__("nxoperator.line", fromlist=["LineSettings"]).LineSettings.__init__)
        for name in ("chain_curves", "create_reference_geometry", "output_type"):
            self.assertIn("self." + name, settings_source)

    def test_number_and_label_helpers(self) -> None:
        from nxoperator.line import _canonical, _first_number, _label_key

        self.assertEqual(_first_number("200 mm"), 200)
        self.assertEqual(_first_number("50.80"), 50.8)
        self.assertIsNone(_first_number("mm"))
        self.assertEqual(_label_key("Save Favorite As..."), "savefavoriteas")
        self.assertEqual(_label_key("Specify Point or Draw Curve"),
                         "specifypointordrawcurve")
        self.assertEqual(_canonical("line", ("Line",)), "Line")


if __name__ == "__main__":
    unittest.main()
