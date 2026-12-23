from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DraftObjectTests(unittest.TestCase):
    def test_draft_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_draft", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.draft import (
            DRAFT_METHODS,
            DRAFT_QUICK_VECTORS,
            DRAFT_SETTINGS_METHODS,
            DRAFT_TYPES,
            DRAFT_VECTOR_TYPES,
        )

        self.assertEqual(DRAFT_TYPES,
                         ("Face", "Edge", "Tangent to Face", "Parting Edge"))
        self.assertEqual(DRAFT_METHODS,
                         ("Stationary Face", "Parting Face",
                          "Stationary and Parting Face"))
        self.assertEqual(DRAFT_SETTINGS_METHODS,
                         ("Isocline Draft", "True Draft"))
        self.assertIn("Inferred Vector", DRAFT_QUICK_VECTORS)
        self.assertIn("By Expression", DRAFT_QUICK_VECTORS)
        for name in ("Fixed", "Two Points", "At Angle to XC",
                     "Curve/Axis Vector", "On Curve Vector",
                     "Face/Plane Normal", "View Direction",
                     "By Coefficients", "By Expression"):
            self.assertIn(name, DRAFT_VECTOR_TYPES)

    def test_label_and_menu_keys(self) -> None:
        from nxoperator.draft import _count_of, _label_key, _menu_key

        self.assertEqual(_label_key("√Select Stationary Face (2)"),
                         "selectstationaryface(2)")
        self.assertEqual(_label_key("☑Preview"), "preview")
        self.assertEqual(_label_key("< OK >"), "ok")
        self.assertEqual(_label_key("Angle 1"), "angle1")
        self.assertEqual(_menu_key("Save Favorite As..."), "SaveFavoriteAs")
        self.assertEqual(_menu_key("Stationary and Parting Face"),
                         "StationaryandPartingFace")
        self.assertEqual(_count_of("Select Face (0)", "SelectFace"), 0)
        self.assertEqual(_count_of("Select Edge (3)", "SelectEdge"), 3)

    def test_angle_label_regex(self) -> None:
        import re

        from nxoperator.draft import _label_key

        for text in ("Angle", "Angle 1", "Angle 2"):
            self.assertRegex(_label_key(text), r"angle\d*")
        for text in ("Angle Tolerance", "Symmetric Angle"):
            self.assertIsNone(re.fullmatch(r"angle\d*", _label_key(text)))


if __name__ == "__main__":
    unittest.main()
