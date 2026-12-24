from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class CylinderObjectTests(unittest.TestCase):
    def test_cylinder_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_cylinder", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.cylinder import (
            CYLINDER_BOOLEANS,
            CYLINDER_GEAR_ITEMS,
            CYLINDER_POINT_QUICK_METHODS,
            CYLINDER_TYPES,
            CYLINDER_VECTOR_MENU,
            CYLINDER_VECTOR_QUICK_METHODS,
            CYLINDER_VECTOR_TYPES,
        )

        self.assertEqual(CYLINDER_TYPES,
                         ("Axis, Diameter, and Height", "Arc and Height"))
        self.assertEqual(CYLINDER_BOOLEANS,
                         ("None", "Unite", "Subtract", "Intersect"))
        self.assertEqual(len(CYLINDER_VECTOR_TYPES), 16)
        self.assertEqual(CYLINDER_VECTOR_TYPES[0], "Fixed")
        self.assertEqual(CYLINDER_VECTOR_TYPES[-1], "By Expression")
        self.assertIn("Show Shortcuts", CYLINDER_VECTOR_MENU)
        self.assertEqual(CYLINDER_VECTOR_TYPES[7], "XC-axis")
        self.assertEqual(len(CYLINDER_VECTOR_QUICK_METHODS), 13)
        self.assertEqual(len(CYLINDER_POINT_QUICK_METHODS), 13)
        self.assertIn("Cylinder (Less)", CYLINDER_GEAR_ITEMS)
        self.assertIn("Cylinder (More)", CYLINDER_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", CYLINDER_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", CYLINDER_GEAR_ITEMS)
        self.assertIn("Reset", CYLINDER_GEAR_ITEMS)
        self.assertNotIn("Dialog Options", CYLINDER_GEAR_ITEMS)

    def test_cylinder_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            CylinderArc,
            CylinderAxis,
            CylinderBoolean,
            CylinderCheck,
            CylinderDialog,
            CylinderDialogOptions,
            CylinderDimensions,
            CylinderFavoriteDialog,
            CylinderFooter,
            CylinderMenu,
            CylinderPointRow,
            CylinderSettings,
            CylinderType,
            CylinderVector,
            CylinderVectorDialog,
        )


if __name__ == "__main__":
    unittest.main()
