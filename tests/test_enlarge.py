"""Offline tests for the NX 2606 Enlarge dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.enlarge import (  # noqa: E402
    ENLARGE_EXPRESSION_ITEMS,
    ENLARGE_GEAR_ITEMS,
    ENLARGE_MODES,
    ENLARGE_PARAMETERS,
    EnlargeCheck,
    EnlargeDialog,
    EnlargeParameter,
    EnlargeSelection,
    EnlargeSettings,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Enlarge"
    process = "ugraf.exe"
    rect = _Rect(1230, 0, 322, 526)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=80, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _Shot:
    def __init__(self, rect=None):
        self.rect = rect

    def pixel(self, x, y):
        return (255, 255, 255)


class _FakeOp:
    def __init__(self, lines, *, full_lines=None):
        self.lines = list(lines)
        self.full_lines = list(full_lines) if full_lines is not None else None
        self.calls = []
        self.window = _Win()

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if full_screen and self.full_lines is not None:
            return list(self.full_lines)
        return list(self.lines)

    def screenshot(self, window=None, path=None):
        return _Shot(self.window.rect)

    def screenshot_full(self, path=None):
        return _Shot()

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def drag(self, *args, **kwargs):
        self.calls.append(("drag", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))

    def double_click(self, *args, **kwargs):
        self.calls.append(("double_click", args))

    def type_text(self, *args, **kwargs):
        self.calls.append(("type_text", args))


def _lines():
    return [
        _Line("Enlarge", 1255, 2, 58, 22),
        _Line("Select Face", 1257, 32, 80, 17),
        _Line("Select Face (1)", 1243, 64, 107, 20),
        _Line("Resize Parameters", 1257, 106, 128, 16),
        _Line("All", 1259, 134, 21, 18),
        _Line("% U Start", 1242, 160, 61, 16),
        _Line("10", 1402, 161, 20, 13),
        _Line("% U End", 1242, 214, 55, 14),
        _Line("20", 1402, 214, 20, 13),
        _Line("% V Start", 1242, 266, 60, 16),
        _Line("30", 1402, 267, 20, 13),
        _Line("% V End", 1242, 320, 54, 15),
        _Line("40", 1402, 320, 20, 13),
        _Line("Reset Resize Parameters", 1243, 376, 147, 15),
        _Line("Settings", 1256, 415, 60, 19),
        _Line("Preview", 1254, 442, 51, 18),
        _Line("Show Result", 1444, 444, 74, 15),
        _Line("OK", 1345, 494, 24, 17),
        _Line("Apply", 1409, 493, 41, 21),
        _Line("Cancel", 1481, 494, 43, 16),
    ]


def _settings_lines():
    return _lines() + [
        _Line("Mode", 1251, 445, 41, 18),
        _Line("Linear", 1247, 467, 61, 22),
        _Line("Natural", 1323, 467, 68, 20),
        _Line("Edit a Copy", 1260, 496, 72, 19),
    ]


class EnlargeObjectTests(unittest.TestCase):
    def test_operator_exposes_open_enlarge(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_enlarge", None)))

    def test_catalogues(self) -> None:
        self.assertEqual(
            ENLARGE_PARAMETERS,
            ("% U Start", "% U End", "% V Start", "% V End"))
        self.assertEqual(ENLARGE_MODES, ("Linear", "Natural"))
        for item in ("Measure...", "Formula...", "f(x) Function...",
                     "Extended Text...", "Reference", "Make Constant"):
            self.assertIn(item, ENLARGE_EXPRESSION_ITEMS)
        for item in ("Dialog Options", "Enlarge (Less)", "Enlarge (More)",
                     "Hide Collapsed Groups", "Save Favorite",
                     "Save Favorite As...", "Collapse Dialog", "Reset",
                     "Help"):
            self.assertIn(item, ENLARGE_GEAR_ITEMS)

    def test_dialog_objects_are_wired(self) -> None:
        dialog = EnlargeDialog(_FakeOp(_lines()), _Win())
        self.assertIsInstance(dialog.select_face, EnlargeSelection)
        self.assertIsInstance(dialog.u_start, EnlargeParameter)
        self.assertIsInstance(dialog.settings, EnlargeSettings)
        self.assertEqual(set(dialog.parameters), set(ENLARGE_PARAMETERS))

    def test_selection_row_skips_the_section_header(self) -> None:
        dialog = EnlargeDialog(_FakeOp(_lines()), _Win())
        self.assertEqual(dialog.select_face.count(), 1)

    def test_four_percentage_values(self) -> None:
        dialog = EnlargeDialog(_FakeOp(_lines()), _Win())
        self.assertEqual(dialog.values(),
                         {"% U Start": 10.0, "% U End": 20.0,
                          "% V Start": 30.0, "% V End": 40.0})

    def test_slider_object_drags_the_track(self) -> None:
        op = _FakeOp(_lines())
        dialog = EnlargeDialog(op, _Win())
        dialog.u_start.slider.drag(40)
        drags = [call for call in op.calls if call[0] == "drag"]
        self.assertEqual(len(drags), 1)
        self.assertEqual(drags[0][1][2] - drags[0][1][0], 40)

    def test_expression_menu_lists_items(self) -> None:
        full = _lines() + [
            _Line("Measure...", 1545, 190, 52, 13),
            _Line("Formula...", 1544, 213, 59, 14),
            _Line("f(x) Function...", 1523, 237, 82, 14),
            _Line("Extended Text...", 1543, 260, 89, 15),
            _Line("Reference", 1545, 284, 57, 16),
            _Line("Make Constant", 1545, 351, 84, 14),
        ]
        op = _FakeOp(_lines(), full_lines=full)
        dialog = EnlargeDialog(op, _Win())
        menu = dialog.u_start.menu()
        self.assertTrue(any("Measure" in item for item in menu.items))
        self.assertEqual(
            dialog.u_start.menu().values()[:2], ["Measure...", "Formula..."])

    def test_settings_expanded_reads_mode_children(self) -> None:
        dialog = EnlargeDialog(_FakeOp(_settings_lines()), _Win())
        self.assertTrue(dialog.settings.expanded())
        # White fake pixels mean neither radio appears selected.
        self.assertIsNone(dialog.settings.mode())

    def test_unknown_mode_is_rejected(self) -> None:
        dialog = EnlargeDialog(_FakeOp(_settings_lines()), _Win())
        with self.assertRaises(ValueError):
            dialog.settings.set_mode("Cubic")

    def test_set_mode_fails_when_the_radio_does_not_switch(self) -> None:
        # _FakeOp returns white pixels, so neither radio looks selected; the
        # setter must not pretend the switch worked.
        dialog = EnlargeDialog(_FakeOp(_settings_lines()), _Win())
        with self.assertRaises(RuntimeError):
            dialog.settings.set_mode("Linear")

    def test_edit_a_copy_check_raises_when_state_does_not_change(self) -> None:
        dialog = EnlargeDialog(_FakeOp(_settings_lines()), _Win())
        self.assertIsInstance(dialog.settings.edit_a_copy, EnlargeCheck)
        with self.assertRaises(RuntimeError):
            dialog.settings.edit_a_copy.set_checked(True)


if __name__ == "__main__":
    unittest.main()
