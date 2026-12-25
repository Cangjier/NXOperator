from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DatumAxisObjectTests(unittest.TestCase):
    def test_open_method_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_datum_axis", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.datum_axis import (
            DATUM_AXIS_DIRECTIONS,
            DATUM_AXIS_LOCATIONS,
            DATUM_AXIS_MENU,
            DATUM_AXIS_ORIENTATIONS,
            DATUM_AXIS_TITLE,
            DATUM_AXIS_TYPES,
        )

        self.assertEqual(DATUM_AXIS_TITLE, "Datum Axis")
        self.assertEqual(DATUM_AXIS_TYPES, (
            "Inferred", "Intersection", "Curve/Face Axis", "On Curve Vector",
            "XC-axis", "YC-axis", "ZC-axis", "Point and Direction",
            "Two Points"))
        self.assertEqual(DATUM_AXIS_MENU, DATUM_AXIS_TYPES + ("Show Shortcuts",))
        self.assertEqual(DATUM_AXIS_LOCATIONS,
                         ("Arc Length", "% Arc Length", "Through Point"))
        self.assertEqual(DATUM_AXIS_ORIENTATIONS, (
            "Tangent", "Normal", "Bi-normal", "Perpendicular to Object",
            "Parallel to Object"))
        self.assertEqual(DATUM_AXIS_DIRECTIONS,
                         ("Parallel to Vector", "Perpendicular to Vector"))

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            DATUM_AXIS_DIRECTIONS,
            DATUM_AXIS_LOCATIONS,
            DATUM_AXIS_ORIENTATIONS,
            DATUM_AXIS_TITLE,
            DATUM_AXIS_TYPES,
            DatumAxisAxisOrientation,
            DatumAxisDialog,
            DatumAxisDialogOptions,
            DatumAxisDirectionChoice,
            DatumAxisLocationChoice,
            DatumAxisMenu,
            DatumAxisOnCurve,
            DatumAxisPointRow,
            DatumAxisSelection,
            DatumAxisSettings,
            DatumAxisType,
            DatumAxisVectorRow,
        )

    def test_type_name_mapping(self) -> None:
        from nxoperator.datum_axis import _type_name

        self.assertEqual(_type_name("Inferred"), "Inferred")
        self.assertEqual(_type_name("zq ZC-axis"), "ZC-axis")
        self.assertEqual(_type_name("Show Shortcuts"), "Show Shortcuts")
        self.assertEqual(_type_name("Hide Shortcuts"), "Hide Shortcuts")
        self.assertIsNone(_type_name("Select Object (0)"))

    def test_location_name_mapping(self) -> None:
        from nxoperator.datum_axis import _location_name

        self.assertEqual(_location_name("Arc Length"), "Arc Length")
        self.assertEqual(_location_name("% % Arc Length"), "% Arc Length")
        self.assertEqual(_location_name("Through Point"), "Through Point")


if __name__ == "__main__":
    unittest.main()
