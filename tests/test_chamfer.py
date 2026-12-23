from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ChamferObjectTests(unittest.TestCase):
    def test_chamfer_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_chamfer", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.chamfer import (
            CHAMFER_CROSS_SECTIONS,
            CHAMFER_LOCATIONS,
            CHAMFER_OFFSET_METHODS,
            CHAMFER_TANGENT_RULES,
        )

        self.assertEqual(CHAMFER_CROSS_SECTIONS,
                         ("Symmetric", "Asymmetric", "Offset and Angle"))
        self.assertEqual(CHAMFER_LOCATIONS, ("Arc Length", "Through Point"))
        self.assertEqual(CHAMFER_OFFSET_METHODS, ("Apex", "Offset Face"))
        self.assertIn("Tangent Edges", CHAMFER_TANGENT_RULES)
        self.assertIn("Feature Intersection Edges", CHAMFER_TANGENT_RULES)

    def test_label_and_menu_keys(self) -> None:
        from nxoperator.chamfer import _label_key, _menu_key

        self.assertEqual(_label_key("√Select Edge (2)"), "selectedge(2)")
        self.assertEqual(_label_key("☑Preview"), "preview")
        self.assertEqual(_label_key("< OK >"), "ok")
        self.assertEqual(_menu_key("Chamfer (More)"), "Chamfer(More)")
        self.assertEqual(_menu_key("? Offset and Angle"), "OffsetandAngle")


if __name__ == "__main__":
    unittest.main()
