from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class EllipseObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_ellipse", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.ellipse import (
            ELLIPSE_GEAR_ITEMS,
            ELLIPSE_GROUPS,
            ELLIPSE_POINT_TYPES,
            ELLIPSE_QUICK_POINT_METHODS,
            ELLIPSE_VALUE_MENU_ITEMS,
        )

        self.assertEqual(ELLIPSE_GROUPS,
                         ("Center", "Major Radius", "Minor Radius",
                          "Limits", "Rotation"))
        self.assertEqual(ELLIPSE_POINT_TYPES[0], "Inferred Point")
        self.assertIn("Cursor Location", ELLIPSE_POINT_TYPES)
        self.assertIn("By Expression", ELLIPSE_POINT_TYPES)
        self.assertEqual(len(ELLIPSE_POINT_TYPES), 15)
        self.assertEqual(len(ELLIPSE_QUICK_POINT_METHODS), 12)
        self.assertEqual(ELLIPSE_VALUE_MENU_ITEMS,
                         ("Measure...", "Formula...", "f(x) Function...",
                          "Extended Text...", "Reference", "Make Constant"))
        for name in ("Ellipse (Less)", "Ellipse (More)",
                     "Hide Collapsed Groups", "Save Favorite",
                     "Save Favorite As...", "Collapse Dialog", "Reset",
                     "Help"):
            self.assertIn(name, ELLIPSE_GEAR_ITEMS)

    def test_dialog_classes(self) -> None:
        from nxoperator import ellipse as module

        self.assertEqual(module.EllipseDialog.TITLE, "Ellipse")
        for name in ("EllipseDialog", "EllipseDialogOptions",
                     "EllipseFavoriteDialog", "EllipseField", "EllipseFooter",
                     "EllipseGroup", "EllipseHud", "EllipseLimits",
                     "EllipseMenu", "EllipsePointDialog", "EllipsePointRow",
                     "EllipsePointType"):
            self.assertTrue(hasattr(module, name), name)

    def test_dialog_parts(self) -> None:
        import inspect

        from nxoperator.ellipse import EllipseDialog, EllipseField

        source = inspect.getsource(EllipseDialog.__init__)
        for name in ("center", "major_point", "minor_point", "major_radius",
                     "minor_radius", "limits", "rotation", "preview",
                     "footer", "dialog_options", "groups", "hud"):
            self.assertIn("self." + name, source)
        for name in ("value", "set", "unit", "value_menu",
                     "choose_value_menu"):
            self.assertTrue(callable(getattr(EllipseField, name, None)), name)

    def test_number_and_label_helpers(self) -> None:
        from nxoperator.ellipse import _first_number, _label_key

        self.assertEqual(_first_number("60 mm"), 60)
        self.assertIsNone(_first_number("mm"))
        self.assertEqual(_label_key("Save Favorite As..."),
                         "savefavoriteas")
        self.assertEqual(_label_key("Start Angle"), "startangle")


if __name__ == "__main__":
    unittest.main()
