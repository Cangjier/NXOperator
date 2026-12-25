from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DatumPlaneObjectTests(unittest.TestCase):
    def test_open_method_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_datum_plane", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.datum_plane import (
            DATUM_PLANE_ANGLE_OPTIONS,
            DATUM_PLANE_CURVES_SUBTYPES,
            DATUM_PLANE_MENU,
            DATUM_PLANE_ON_CURVE_DIRECTIONS,
            DATUM_PLANE_REFERENCES,
            DATUM_PLANE_TANGENT_SUBTYPES,
            DATUM_PLANE_TITLE,
            DATUM_PLANE_TYPES,
        )

        self.assertEqual(DATUM_PLANE_TITLE, "Datum Plane")
        self.assertEqual(DATUM_PLANE_TYPES, (
            "Inferred", "At Distance", "At Angle", "Bisector",
            "Curves and Points", "Two Lines", "Tangent", "Through Object",
            "Point and Direction", "On Curve", "YC-ZC Plane", "XC-ZC Plane",
            "XC-YC Plane", "View Plane", "By Coefficients"))
        self.assertEqual(DATUM_PLANE_MENU,
                         DATUM_PLANE_TYPES + ("Show Shortcuts",))
        self.assertEqual(DATUM_PLANE_CURVES_SUBTYPES, (
            "Curves and Points", "One Point", "Two Points", "Three Points",
            "Point and Curve/Axis", "Point and Plane/Face"))
        self.assertEqual(DATUM_PLANE_TANGENT_SUBTYPES, (
            "Tangent", "One Face", "Through Point", "Through Line",
            "Two Faces", "Angle to Plane"))
        self.assertEqual(DATUM_PLANE_ANGLE_OPTIONS,
                         ("Value", "Perpendicular", "Parallel"))
        self.assertEqual(DATUM_PLANE_ON_CURVE_DIRECTIONS, (
            "Normal to Path", "Tangent to Path", "Binormal to Path",
            "Relative to Object", "Normal to Vector", "Parallel to Vector",
            "Through Axis"))
        self.assertEqual(DATUM_PLANE_REFERENCES, ("WCS", "Absolute"))

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            DATUM_PLANE_ANGLE_OPTIONS,
            DATUM_PLANE_CURVES_SUBTYPES,
            DATUM_PLANE_MENU,
            DATUM_PLANE_ON_CURVE_DIRECTIONS,
            DATUM_PLANE_REFERENCES,
            DATUM_PLANE_TANGENT_SUBTYPES,
            DATUM_PLANE_TITLE,
            DATUM_PLANE_TYPES,
            DatumPlaneCoefficients,
            DatumPlaneDialog,
            DatumPlaneDialogOptions,
            DatumPlaneFooter,
            DatumPlaneMenu,
            DatumPlaneOffset,
            DatumPlaneOnCurve,
            DatumPlanePlaneOrientation,
            DatumPlaneReference,
            DatumPlaneRows,
            DatumPlaneSelection,
            DatumPlaneSettings,
            DatumPlaneSubtype,
            DatumPlaneType,
            DatumPlaneValue,
        )

    def test_dialog_fields_are_constructed(self) -> None:
        from nxoperator.datum_plane import DatumPlaneDialog

        # Construction is checked in the live smoke script; here the class
        # names and labels are checked without touching the desktop.
        self.assertTrue(DatumPlaneDialog.TITLE == "Datum Plane")

    def test_rows_cover_subtype_labels(self) -> None:
        from nxoperator.datum_plane import (
            DATUM_PLANE_CURVES_SUBTYPES,
            DATUM_PLANE_TANGENT_SUBTYPES,
        )

        self.assertIn("Three Points", DATUM_PLANE_CURVES_SUBTYPES)
        self.assertIn("Point and Curve/Axis", DATUM_PLANE_CURVES_SUBTYPES)
        self.assertIn("Two Faces", DATUM_PLANE_TANGENT_SUBTYPES)
        self.assertIn("Through Line", DATUM_PLANE_TANGENT_SUBTYPES)


if __name__ == "__main__":
    unittest.main()
