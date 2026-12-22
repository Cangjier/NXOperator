from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@unittest.skipUnless(os.name == "nt", "Win32 only")
class SearchResultTests(unittest.TestCase):
    def test_parser_skips_categories_and_view_all(self) -> None:
        from nxoperator import NXOperator, OcrLine

        lines = [
            OcrLine('View all results for "Dimension"', 1492, 29, 206, 23, 0.99),
            OcrLine("Suggested Commands", 1490, 54, 142, 25, 1.0),
            OcrLine("Rapid Dimension", 1491, 81, 125, 20, 1.0),
            OcrLine("Linear Dimension", 1491, 106, 126, 20, 1.0),
            OcrLine("Other Commands", 1492, 131, 110, 20, 1.0),
            OcrLine("Radial Dimension", 1491, 179, 128, 23, 0.99),
        ]
        results = NXOperator("Designcenter")._parse_search_results(lines)
        self.assertEqual(
            [item.name for item in results],
            ["Rapid Dimension", "Linear Dimension", "Radial Dimension"],
        )
        self.assertEqual(results[0].category, "Suggested Commands")
        self.assertEqual(results[2].category, "Other Commands")
        self.assertEqual([item.index for item in results], [0, 1, 2])
        self.assertEqual(results[1].center, (1554, 116))

    def test_click_result_by_name_and_index(self) -> None:
        from nxoperator import NXOperator, SearchResult

        op = NXOperator("Designcenter")
        op._last_search_results = [
            SearchResult(0, "Rapid Dimension", "Suggested Commands", 1491, 81, 125, 20),
            SearchResult(1, "Linear Dimension", "Suggested Commands", 1491, 106, 126, 20),
        ]
        with patch.object(op, "click") as click, patch.object(op, "wait"):
            selected = op.click_search_result("Linear Dimension")
            self.assertEqual(selected.index, 1)
            click.assert_called_once_with(1554, 116)
            op.click_search_result(0)
        self.assertEqual(click.call_count, 2)
        with self.assertRaises(LookupError):
            op.click_search_result("No Such Command")
        with self.assertRaises(IndexError):
            op.click_search_result(9)

    def test_result_serialises(self) -> None:
        from nxoperator import SearchResult

        result = SearchResult(0, "Rapid Dimension", "Suggested Commands", 1, 2, 3, 4)
        data = result.to_dict()
        self.assertEqual(data["name"], "Rapid Dimension")
        self.assertEqual(data["category"], "Suggested Commands")
        self.assertEqual((data["x"], data["y"]), (1, 2))


if __name__ == "__main__":
    unittest.main()
