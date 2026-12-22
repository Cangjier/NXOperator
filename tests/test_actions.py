from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ActionCatalogTests(unittest.TestCase):
    def test_pmi_dimension_actions_are_recorded(self) -> None:
        from nxoperator import NXOperator

        op = NXOperator("Designcenter")
        names = [item.name for item in op.list_actions("PMI")]
        self.assertEqual(names[:2], ["Rapid", "Linear"])
        self.assertEqual([item.name for item in op.list_actions(query="linear")], ["Linear"])
        self.assertTrue(all(item.source for item in op.list_actions()))
        self.assertEqual(op.list_actions(tab="Home"), [])

    def test_application_aliases(self) -> None:
        from nxoperator.actions import find_app, normalize_app

        self.assertEqual(normalize_app("model"), "Modeling")
        self.assertEqual(normalize_app("装配"), "Assemblies")
        self.assertEqual(normalize_app("pmi"), "PMI")
        self.assertIsNone(normalize_app("not-an-application"))
        self.assertEqual(find_app("sheet metal").name, "Sheet Metal")
        self.assertEqual(find_app("Modeling").kind, "base")


class ShortcutTests(unittest.TestCase):
    def test_lookup_and_visible_app_shortcuts(self) -> None:
        from nxoperator import NXOperator

        book = NXOperator("Designcenter").shortcuts
        self.assertEqual(book.get("Modeling").chord, "ctrl+m")
        self.assertEqual(book.get("Ctrl+Shift+M").name, "Sheet Metal")
        self.assertEqual(book.get("ctrl+shift+d").name, "Drafting")
        self.assertEqual(
            [item.name for item in book.list(scope="Application")],
            ["Modeling", "Sheet Metal", "Drafting"],
        )
        self.assertIsNone(book.get("ctrl+d"))

    def test_callable_presses_a_bound_chord(self) -> None:
        from nxoperator import ShortcutBook

        class Fake:
            def __init__(self) -> None:
                self.calls = []

            def chord(self, keys, *, settle=0.05) -> None:
                self.calls.append((keys, settle))

        fake = Fake()
        book = ShortcutBook(fake)
        entry = book("Modeling")
        self.assertEqual(entry.name, "Modeling")
        self.assertEqual(fake.calls, [("ctrl+m", 0.05)])
        self.assertEqual(book["Search"].chord, "ctrl+space")
        with self.assertRaises(LookupError):
            book("Modeling with typo")


class InterfaceCaptureTests(unittest.TestCase):
    def test_window_relative_region_is_offset_by_window(self) -> None:
        from nxoperator import NXOperator
        from nxoperator._win32 import ScreenRect

        op = NXOperator("Designcenter")
        fake_window = SimpleNamespace(rect=ScreenRect(100, 200, 500, 300))
        sentinel = object()
        op.screenshot = MagicMock(return_value=sentinel)
        result = op.capture_interface(
            "out.png", window=fake_window, region=(10, 20, 30, 40)
        )
        self.assertIs(result, sentinel)
        op.screenshot.assert_called_once_with(
            path="out.png", region=ScreenRect(110, 220, 30, 40)
        )

    def test_title_lookup_and_full_window(self) -> None:
        from nxoperator import NXOperator
        from nxoperator._win32 import ScreenRect

        op = NXOperator("Designcenter")
        fake_window = SimpleNamespace(rect=ScreenRect(10, 20, 300, 400))
        sentinel = object()
        op.screenshot = MagicMock(return_value=sentinel)
        with patch.object(op, "find_window", return_value=fake_window) as finder:
            self.assertIs(op.capture_interface("dialog.png", title="Linear Dimension"), sentinel)
        finder.assert_called_once_with("Linear Dimension", exact=False)
        op.screenshot.assert_called_once_with(path="dialog.png", window=fake_window)


@unittest.skipUnless(os.name == "nt", "Win32 only")
class ClickActionTests(unittest.TestCase):
    def test_recorded_action_uses_recorded_coordinates(self) -> None:
        from nxoperator import NXOperator
        from nxoperator._win32 import ScreenRect

        op = NXOperator("Designcenter")
        fake = SimpleNamespace(rect=ScreenRect(10, 20, 800, 600))
        with patch.object(op, "focus", return_value=fake), \
                patch.object(op, "_click_ribbon_tab") as tab, \
                patch.object(op, "click") as click, \
                patch.object(op, "wait"):
            record = op.click_action("PMI", "Linear")
        self.assertEqual(record.name, "Linear")
        tab.assert_called_once_with("PMI")
        click.assert_called_once_with(100, 108)

    def test_ocr_fallback_returns_synthetic_record(self) -> None:
        from nxoperator import NXOperator
        from nxoperator._win32 import ScreenRect

        op = NXOperator("Designcenter")
        fake = SimpleNamespace(rect=ScreenRect(0, 0, 800, 600))
        with patch.object(op, "focus", return_value=fake), \
                patch.object(op, "_click_ribbon_tab"), \
                patch.object(op, "_ribbon_action_point", return_value=(123, 88)), \
                patch.object(op, "click") as click, \
                patch.object(op, "wait"):
            record = op.click_action("Home", "Sketch")
        self.assertEqual(record.name, "Sketch")
        self.assertEqual(record.source, "OCR fallback")
        self.assertEqual((record.x, record.y), (123, 88))
        click.assert_called_once_with(123, 88)


if __name__ == "__main__":
    unittest.main()
