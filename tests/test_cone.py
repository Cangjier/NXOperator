from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ConeObjectTests(unittest.TestCase):
    def test_cone_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_cone", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.cone import (
            CONE_ARCS,
            CONE_BOOLEANS,
            CONE_GEAR_ITEMS,
            CONE_TITLE,
            CONE_TYPES,
        )

        self.assertEqual(CONE_TITLE, "Cone")
        self.assertEqual(CONE_TYPES, (
            "Diameters and Height",
            "Diameters and Half Angle",
            "Base Diameter, Height and Half Angle",
            "Top Diameter, Height and Half Angle",
            "Two Coaxial Arcs",
        ))
        self.assertEqual(CONE_BOOLEANS,
                         ("None", "Unite", "Subtract", "Intersect"))
        self.assertEqual(CONE_ARCS, ("Base Arc", "Top Arc"))
        self.assertEqual(CONE_GEAR_ITEMS[0], "Cone (Less)")
        self.assertEqual(CONE_GEAR_ITEMS[1], "Cone (More)")
        self.assertIn("Save Favorite As...", CONE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", CONE_GEAR_ITEMS)
        self.assertIn("Reset", CONE_GEAR_ITEMS)
        self.assertIn("Help (F1)", CONE_GEAR_ITEMS)

    def test_cone_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            CONE_ARCS,
            CONE_BOOLEANS,
            CONE_GEAR_ITEMS,
            CONE_TITLE,
            CONE_TYPES,
            ConeArc,
            ConeArcs,
            ConeAxis,
            ConeBoolean,
            ConeCheck,
            ConeDialog,
            ConeDialogOptions,
            ConeDimensions,
            ConeFavoriteDialog,
            ConeFooter,
            ConeMenu,
            ConePointRow,
            ConeSelection,
            ConeSettings,
            ConeType,
            ConeVector,
            ConeVectorDialog,
        )

    def test_two_coaxial_arc_rows(self) -> None:
        from nxoperator.cone import ConeArc

        class Dialog:
            window = None
            op = None

            def find(self, needle, *, exact=True, index=0, contains=False,
                     lines=None):
                return (needle, exact, index, contains)

        base = ConeArc(Dialog(), "Base Arc", 0)
        top = ConeArc(Dialog(), "Top Arc", 1)
        self.assertEqual(base.row(), ("Select Arc", True, 0, True))
        self.assertEqual(top.row(), ("Select Arc", True, 1, True))

    def test_body_selection_uses_the_row_icon(self) -> None:
        from nxoperator.cone import ConeSelection

        class Line:
            y = 10
            height = 20

        class Window:
            rect = type("Rect", (), {"x": 100, "width": 320})()

            def focus(self):
                pass

        class Op:
            def __init__(self):
                self.points = []

            def click(self, x, y):
                self.points.append((x, y))

            def wait(self, seconds):
                pass

        class Dialog:
            window = Window()

        selection = ConeSelection.__new__(ConeSelection)
        selection.op = Op()
        selection.window = Window()
        selection.row = lambda: Line()
        selection.activate()
        self.assertEqual(selection.op.points,
                         [(100 + 320 - 28, 20)])


if __name__ == "__main__":
    unittest.main()
