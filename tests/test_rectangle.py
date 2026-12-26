from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class RectangleObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_rectangle", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.rectangle import (
            RECTANGLE_GEAR_ITEMS,
            RECTANGLE_METHODS,
            RECTANGLE_VALUE_MENU_ITEMS,
        )

        self.assertEqual(RECTANGLE_METHODS,
                         ("Rectangle", "Rectangle from Center",
                          "Rectangle by Three Points"))
        self.assertEqual(RECTANGLE_GEAR_ITEMS,
                         ("Hide Collapsed Groups", "Show Collapsed Groups",
                          "Save Favorite", "Save Favorite As...",
                          "Collapse Dialog", "Reset", "Help"))
        self.assertEqual(RECTANGLE_VALUE_MENU_ITEMS,
                         ("Measure...", "Formula...", "Function...",
                          "Extended Text...", "Reference"))

    def test_method_normalization(self) -> None:
        from nxoperator.rectangle import RECTANGLE_METHODS, _canonical

        self.assertEqual(_canonical("rectangle", RECTANGLE_METHODS), "Rectangle")
        self.assertEqual(_canonical("Rectangle from Center", RECTANGLE_METHODS),
                         "Rectangle from Center")
        self.assertEqual(_canonical("rectangle by three points", RECTANGLE_METHODS),
                         "Rectangle by Three Points")
        self.assertIsNone(_canonical("Polyline", RECTANGLE_METHODS))

    def test_dialog_classes(self) -> None:
        from nxoperator import rectangle as module

        self.assertEqual(module.RectangleDialog.TITLE, "Rectangle")
        self.assertEqual(module.RectangleDialog.TITLES, module.RECTANGLE_METHODS)
        for name in ("RectangleDialog", "RectangleLocation", "RectangleField",
                     "RectangleSettings", "RectangleCheck", "RectangleFooter",
                     "RectangleDialogOptions", "RectangleMenu",
                     "RectangleFavoriteDialog"):
            self.assertTrue(hasattr(module, name), name)

    def test_dialog_parts(self) -> None:
        import inspect

        from nxoperator.rectangle import RectangleDialog, RectangleField

        source = inspect.getsource(RectangleDialog.__init__)
        for name in ("width", "height", "angle"):
            self.assertIn("self." + name, source)
        for name in ("value", "set", "unit", "locked", "lock", "set_locked",
                     "toggle_lock", "value_menu"):
            self.assertTrue(callable(getattr(RectangleField, name, None)), name)

    def test_number_and_label_helpers(self) -> None:
        from nxoperator.rectangle import _canonical, _first_number, _label_key

        self.assertEqual(_first_number("2000 mm"), 2000)
        self.assertEqual(_first_number("50.80"), 50.8)
        self.assertIsNone(_first_number("mm"))
        self.assertEqual(_label_key("Save Favorite As..."), "savefavoriteas")
        self.assertEqual(_label_key("Specify Point or Draw Curve"),
                         "specifypointordrawcurve")
        self.assertEqual(_canonical("rect", ("Rectangle",)), "Rectangle")


if __name__ == "__main__":
    unittest.main()
