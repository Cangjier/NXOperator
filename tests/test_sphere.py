from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class SphereObjectTests(unittest.TestCase):
    def test_sphere_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_sphere", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.sphere import (
            SPHERE_BOOLEANS,
            SPHERE_GEAR_ITEMS,
            SPHERE_TITLE,
            SPHERE_TYPES,
        )

        self.assertEqual(SPHERE_TITLE, "Sphere")
        self.assertEqual(SPHERE_TYPES,
                         ("Center Point and Diameter", "Arc"))
        self.assertEqual(SPHERE_BOOLEANS,
                         ("None", "Unite", "Subtract", "Intersect"))
        self.assertEqual(SPHERE_GEAR_ITEMS[0], "Sphere (Less)")
        self.assertEqual(SPHERE_GEAR_ITEMS[1], "Sphere (More)")
        self.assertIn("Save Favorite As...", SPHERE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", SPHERE_GEAR_ITEMS)
        self.assertIn("Reset", SPHERE_GEAR_ITEMS)
        self.assertIn("Help (F1)", SPHERE_GEAR_ITEMS)

    def test_sphere_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            SPHERE_BOOLEANS,
            SPHERE_GEAR_ITEMS,
            SPHERE_POINT_QUICK_METHODS,
            SPHERE_TITLE,
            SPHERE_TYPES,
            SphereArc,
            SphereBoolean,
            SphereCenter,
            SphereCheck,
            SphereDialog,
            SphereDialogOptions,
            SphereDimensions,
            SphereFavoriteDialog,
            SphereFooter,
            SphereMenu,
            SpherePointRow,
            SphereSettings,
            SphereType,
        )

    def test_center_group_sets_through_the_point_dialog(self) -> None:
        from nxoperator.sphere import SphereCenter

        class PointRow:
            def __init__(self):
                self.calls = []

            def set(self, x, y, z):
                self.calls.append((x, y, z))

        center = SphereCenter.__new__(SphereCenter)
        center.point = PointRow()
        center.set(30, -10, 5)
        self.assertEqual(center.point.calls, [(30, -10, 5)])

    def test_settings_reads_the_associative_center_label(self) -> None:
        from nxoperator.sphere import SphereSettings

        class Op:
            pass

        class Dialog:
            window = None
            op = Op()

        settings = SphereSettings(Dialog())
        self.assertEqual(settings.fold.children,
                         ("Associative Center Point", "Show Result"))
        self.assertEqual(settings.associative.label,
                         "Associative Center Point")


if __name__ == "__main__":
    unittest.main()
