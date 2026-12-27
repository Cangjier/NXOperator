from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ExpressionsObjectTests(unittest.TestCase):
    def test_open_hook_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_expressions", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.expressions import (
            EXPRESSIONS_ACTIONS,
            EXPRESSIONS_DIMENSIONALITIES,
            EXPRESSIONS_FILTER_FIELDS,
            EXPRESSIONS_GROUP_FILTERS,
            EXPRESSIONS_IMPORT_EXPORT,
            EXPRESSIONS_LENGTH_UNITS,
            EXPRESSIONS_SETTINGS,
            EXPRESSIONS_SHOW_TYPES,
            EXPRESSIONS_TITLE,
            EXPRESSIONS_TYPES,
        )

        self.assertEqual(EXPRESSIONS_TITLE, "Expressions")
        self.assertEqual(EXPRESSIONS_SHOW_TYPES[0], "All Expressions")
        self.assertIn("User Defined Expressions", EXPRESSIONS_SHOW_TYPES)
        self.assertIn("Interpart Expressions", EXPRESSIONS_SHOW_TYPES)
        self.assertEqual(EXPRESSIONS_GROUP_FILTERS, ("Show Active Only", "Show All", "Show None"))
        self.assertEqual(EXPRESSIONS_TYPES[:2], ("Number", "String"))
        self.assertIn("List", EXPRESSIONS_TYPES)
        self.assertEqual(EXPRESSIONS_DIMENSIONALITIES[0], "Unitless")
        self.assertIn("Length", EXPRESSIONS_DIMENSIONALITIES)
        self.assertIn("Angle", EXPRESSIONS_DIMENSIONALITIES)
        self.assertEqual(EXPRESSIONS_LENGTH_UNITS[:4], ("mm", "m", "in", "ft"))
        self.assertEqual(len(EXPRESSIONS_ACTIONS), 7)
        self.assertEqual(EXPRESSIONS_IMPORT_EXPORT, ("Import Expressions", "Export Expressions"))
        self.assertEqual(EXPRESSIONS_SETTINGS[0], "Delay Expression Update")
        self.assertEqual(len(EXPRESSIONS_FILTER_FIELDS), 7)
        self.assertIn("Filter by Expression Type", EXPRESSIONS_FILTER_FIELDS)

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ExpressionsActions,
            ExpressionsDialog,
            ExpressionsFilter,
            ExpressionsFooter,
            ExpressionsImportExport,
            ExpressionsSettings,
            ExpressionsTable,
            ExpressionsVisibility,
        )


if __name__ == "__main__":
    unittest.main()
