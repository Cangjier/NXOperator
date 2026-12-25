from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DatumCsysObjectTests(unittest.TestCase):
    def test_open_datum_csys_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_datum_csys", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.datum_csys import (
            DATUM_CSYS_EULER_SEQUENCES,
            DATUM_CSYS_MENU,
            DATUM_CSYS_OFFSET_OPTIONS,
            DATUM_CSYS_OFFSET_ORDERS,
            DATUM_CSYS_PQR_AXES,
            DATUM_CSYS_PQR_PLANES,
            DATUM_CSYS_PQR_PLANES_BY_AXIS,
            DATUM_CSYS_REFERENCES,
            DATUM_CSYS_TITLE,
            DATUM_CSYS_TYPES,
        )

        self.assertEqual(DATUM_CSYS_TITLE, "Datum CSYS")
        self.assertEqual(len(DATUM_CSYS_TYPES), 15)
        self.assertEqual(DATUM_CSYS_TYPES[0], "Dynamic")
        self.assertIn("CSYS of Object", DATUM_CSYS_TYPES)
        self.assertIn("Absolute CSYS", DATUM_CSYS_TYPES)
        self.assertIn("Euler/Tait-Bryan Angles", DATUM_CSYS_TYPES)
        self.assertEqual(DATUM_CSYS_MENU[-1], "Show Shortcuts")
        self.assertEqual(
            DATUM_CSYS_REFERENCES,
            ("WCS", "Absolute - Displayed Part", "Selected CSYS"))
        self.assertEqual(
            DATUM_CSYS_OFFSET_ORDERS, ("Translate First", "Rotate First"))
        self.assertEqual(
            DATUM_CSYS_OFFSET_OPTIONS, ("Cartesian", "At Selected Point"))
        self.assertEqual(DATUM_CSYS_PQR_AXES, ("X-axis", "Y-axis", "Z-axis"))
        self.assertEqual(
            DATUM_CSYS_PQR_PLANES,
            ("X-Y plane", "X-Z plane", "Y-Z plane"))
        self.assertEqual(
            DATUM_CSYS_PQR_PLANES_BY_AXIS["X-axis"],
            ("X-Y plane", "X-Z plane"))
        self.assertEqual(
            DATUM_CSYS_PQR_PLANES_BY_AXIS["Y-axis"],
            ("X-Y plane", "Y-Z plane"))
        self.assertEqual(
            DATUM_CSYS_PQR_PLANES_BY_AXIS["Z-axis"],
            ("X-Z plane", "Y-Z plane"))
        self.assertEqual(len(DATUM_CSYS_EULER_SEQUENCES), 12)
        self.assertEqual(DATUM_CSYS_EULER_SEQUENCES[0], "Z-X-Z (Euler)")
        self.assertEqual(
            DATUM_CSYS_EULER_SEQUENCES[-1], "Y-X-Z (Tait-Bryan)")

    def test_type_matching_handles_ocr_forms(self) -> None:
        from nxoperator.datum_csys import _type_index

        self.assertEqual(_type_index("Dynamic"), 0)
        self.assertEqual(_type_index("Origin, X-point, Y-point"), 2)
        self.assertEqual(_type_index("Euler/Tait-Bryan Angles"), 14)
        self.assertEqual(_type_index("Euler Tait Bryan Angles"), 14)
        self.assertEqual(_type_index("Show Shortcuts"), 15)
        self.assertIsNone(_type_index("nx_datum_csys_manual.prt"))

    def test_datum_csys_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            DatumCsysChoice,
            DatumCsysDialog,
            DatumCsysFold,
            DatumCsysManipulator,
            DatumCsysMenu,
            DatumCsysReference,
            DatumCsysRows,
            DatumCsysSettings,
            DatumCsysType,
        )


if __name__ == "__main__":
    unittest.main()
