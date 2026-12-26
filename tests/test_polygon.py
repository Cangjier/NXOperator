from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class PolygonObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_polygon", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.polygon import (
            POLYGON_GEAR_ITEMS,
            POLYGON_POINT_TYPES,
            POLYGON_SIZE_MODES,
            POLYGON_VALUE_MENU_ITEMS,
        )

        self.assertEqual(POLYGON_SIZE_MODES,
                         ("Inscribed Radius", "Circumscribed Radius",
                          "Side Length"))
        self.assertEqual(POLYGON_POINT_TYPES[0], "Inferred Point")
        self.assertIn("Cursor Location", POLYGON_POINT_TYPES)
        self.assertIn("By Expression", POLYGON_POINT_TYPES)
        self.assertEqual(len(POLYGON_POINT_TYPES), 15)
        for name in ("Polygon (Less)", "Polygon (More)", "Save Favorite",
                     "Save Favorite As...", "Collapse Dialog", "Reset",
                     "Help"):
            self.assertIn(name, POLYGON_GEAR_ITEMS)
        self.assertEqual(POLYGON_VALUE_MENU_ITEMS,
                         ("Measure...", "Formula...", "Function...",
                          "Extended Text...", "Reference", "Make Constant"))

    def test_name_normalization(self) -> None:
        from nxoperator.polygon import POLYGON_SIZE_MODES, _canonical

        self.assertEqual(_canonical("inscribed", POLYGON_SIZE_MODES),
                         "Inscribed Radius")
        self.assertEqual(_canonical("circumscribed radius", POLYGON_SIZE_MODES),
                         "Circumscribed Radius")
        self.assertEqual(_canonical("side length", POLYGON_SIZE_MODES),
                         "Side Length")
        self.assertIsNone(_canonical("Dashed", POLYGON_SIZE_MODES))

    def test_dialog_classes(self) -> None:
        from nxoperator import polygon as module

        self.assertEqual(module.PolygonDialog.TITLE, "Polygon")
        for name in ("PolygonDialog", "PolygonDialogOptions",
                     "PolygonFavoriteDialog", "PolygonField", "PolygonFooter",
                     "PolygonHud", "PolygonMenu", "PolygonPointDialog",
                     "PolygonPointRow", "PolygonPointType", "PolygonSettings",
                     "PolygonSides", "PolygonSizeChoice"):
            self.assertTrue(hasattr(module, name), name)

    def test_dialog_parts(self) -> None:
        import inspect

        from nxoperator.polygon import PolygonDialog, PolygonField

        source = inspect.getsource(PolygonDialog.__init__)
        for name in ("center", "size_point", "sides", "size_mode", "radius",
                     "rotation", "settings", "footer", "dialog_options", "hud"):
            self.assertIn("self." + name, source)
        for name in ("value", "set", "unit", "locked", "lock", "set_locked",
                     "toggle_lock", "value_menu"):
            self.assertTrue(callable(getattr(PolygonField, name, None)), name)

    def test_number_and_label_helpers(self) -> None:
        from nxoperator.polygon import _first_number, _label_key

        self.assertEqual(_first_number("120 mm"), 120)
        self.assertIsNone(_first_number("mm"))
        self.assertEqual(_label_key("Save Favorite As..."),
                         "savefavoriteas")
        self.assertEqual(_label_key("Create Persistent Relation"),
                         "createpersistentrelation")
        self.assertEqual(_label_key("Number of Sides"), "numberofsides")


if __name__ == "__main__":
    unittest.main()
