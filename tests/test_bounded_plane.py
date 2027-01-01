"""Offline tests for the NX 2606 Bounded Plane dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nxoperator.bounded_plane as bp  # noqa: E402
from nxoperator.bounded_plane import (  # noqa: E402
    BOUNDED_PLANE_ALERT,
    BOUNDED_PLANE_RULES,
    BOUNDED_PLANE_TITLE,
    BoundedPlaneDialog,
    BoundedPlaneFooter,
    BoundedPlaneHud,
    BoundedPlaneRuleMenu,
    BoundedPlaneSelection,
)


class Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class Win:
    def __init__(self, title="Bounded Plane", x=1230, y=0, width=322, height=190,
                 process="ugraf.exe"):
        self.title = title
        self.process = process
        self.rect = Rect(x, y, width, height)

    def focus(self):
        return True


class Line:
    def __init__(self, text, x, y, width=100, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Shot:
    def __init__(self, rect):
        self.rect = rect

    def pixel(self, x, y):
        return (20, 20, 20)


class FakeOp:
    def __init__(self, dialog_lines):
        self.dialog_lines = list(dialog_lines)
        self.full_lines = []
        self.popup_lines = []
        self.window = Win()
        self.calls = []
        self.searched = []
        self.screen_windows = []

    # --- OCR
    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if full_screen:
            return list(self.full_lines)
        if window is not None and getattr(window, "title", "") == "Alert Dialog":
            return []
        if window is not None and getattr(window, "title", "") == "":
            return list(self.popup_lines)
        return list(self.dialog_lines)

    # --- windows / input
    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, x, y, **kwargs):
        self.calls.append(("click", int(x), int(y)))
        self.on_click(int(x), int(y)) if hasattr(self, "on_click") else None

    def move(self, x, y):
        self.calls.append(("move", int(x), int(y)))

    def chord(self, key):
        self.calls.append(("chord", key))

    def type_text(self, text):
        self.calls.append(("type", text))

    def double_click(self, x, y):
        self.calls.append(("double", int(x), int(y)))

    def right_click(self, x, y):
        self.calls.append(("right", int(x), int(y)))

    def screenshot(self, window=None, path=None):
        return Shot(window.rect if window else self.window.rect)

    def screenshot_full(self, path=None):
        return Shot(Rect(0, 0, 1832, 1026))

    def invoke_search_command(self, name, **kwargs):
        self.searched.append(name)
        return None


def dialog_lines(count=0):
    return [
        Line("Bounded Plane", 1300, 8),
        Line("Planar Section", 1300, 36),
        Line("Select Curve (%d)" % count, 1262, 67, 94, 15),
        Line("☑Preview", 1272, 112, 80, 18),
        Line("Show Result", 1460, 112, 100, 18),
        Line("OK", 1340, 158, 48, 18),
        Line("Apply", 1410, 158, 48, 18),
        Line("Cancel", 1480, 158, 56, 18),
    ]


class BoundedPlaneTests(unittest.TestCase):
    def setUp(self):
        self._real_windows = bp.windows
        bp.windows = lambda: []

    def tearDown(self):
        bp.windows = self._real_windows

    def make(self, count=0):
        op = FakeOp(dialog_lines(count))
        bp.windows = lambda: [op.window]
        op.window = Win()
        dlg = BoundedPlaneDialog(op, op.window)
        return op, dlg

    def test_constants(self):
        self.assertEqual(BOUNDED_PLANE_TITLE, "Bounded Plane")
        self.assertEqual(len(BOUNDED_PLANE_RULES), 9)
        self.assertEqual(BOUNDED_PLANE_RULES[0], "Single Curve")
        self.assertEqual(BOUNDED_PLANE_RULES[1], "Connected Curves")
        self.assertIn("Region Boundary Curves", BOUNDED_PLANE_RULES)
        self.assertEqual(BOUNDED_PLANE_RULES[-1], "Infer Curves")
        self.assertEqual(BOUNDED_PLANE_ALERT, "String not closed.")

    def test_count_and_selection(self):
        op, dlg = self.make(4)
        self.assertEqual(dlg.boundary.count(), 4)
        self.assertEqual(dlg.boundary.select.count(), 4)

    def test_select_at_click_and_recount(self):
        op, dlg = self.make(0)

        def click(x, y):
            if (x, y) == (1156, 447):
                op.dialog_lines = dialog_lines(4)

        op.on_click = click
        self.assertEqual(dlg.boundary.select_at(1156, 447), 4)
        self.assertIn(("click", 1156, 447), op.calls)

    def test_footer_preview_state_toggle(self):
        op, dlg = self.make(0)
        self.assertTrue(dlg.footer.preview_enabled())
        calls_before = len(op.calls)
        dlg.footer.toggle_preview()
        self.assertGreater(len(op.calls), calls_before)

    def test_footer_preview_unchecked_box(self):
        op, dlg = self.make(0)
        # plain "Preview" (no check glyph) and dark screenshot => unchecked
        op.dialog_lines = [line for line in op.dialog_lines
                           if "Preview" not in line.text] + [Line("Preview", 1264, 112, 60, 18)]
        self.assertFalse(dlg.footer.preview_enabled())

    def test_footer_buttons_click_expected_labels(self):
        op, dlg = self.make(4)
        dlg.footer.show_result()
        self.assertIn(("click", 1510, 121), op.calls)
        dlg.footer.apply()
        self.assertIn(("click", 1434, 167), op.calls)
        dlg.footer.ok()
        self.assertIn(("click", 1364, 167), op.calls)
        dlg.footer.cancel()
        self.assertIn(("click", 1508, 167), op.calls)

    def test_hud_current_filter(self):
        op, dlg = self.make(0)
        op.full_lines = [Line("Connected Curves", 930, 220, 150, 20)]
        hud = BoundedPlaneHud(dlg)
        self.assertEqual(hud.filter(), "Connected Curves")
        self.assertEqual(hud.rules(), list(BOUNDED_PLANE_RULES))

    def test_choose_rule_single_curve(self):
        op, dlg = self.make(0)
        hud_line = Line("Connected Curves", 930, 220, 150, 20)
        op.full_lines = [hud_line]
        popup = Win(title="", x=929, y=244, width=156, height=202)

        def on_click(x, y):
            if (x, y) == hud_line.center:
                op.popup_lines = [
                    Line("Single Curve", 940, 250, 80, 16),
                    Line("Connected Curves", 940, 270, 110, 16),
                ]

        op.on_click = on_click

        original = bp.windows

        def windows():
            if op.popup_lines:
                return [op.window, popup]
            return [op.window]

        bp.windows = windows
        try:
            result = dlg.boundary.choose_rule("Single Curve")
        finally:
            bp.windows = original
        self.assertEqual(result, "Single Curve")
        self.assertIn(("click", 980, 258), op.calls)
        self.assertIn(("click", 940 + 40, 250 + 8), op.calls)

    def test_choose_rule_already_selected_no_popup(self):
        op, dlg = self.make(0)
        op.full_lines = [Line("Single Curve", 930, 220, 150, 20)]
        self.assertEqual(dlg.boundary.hud.choose_rule("Single Curve"), "Single Curve")
        self.assertEqual([c for c in op.calls if c[0] == "click"], [])

    def test_unknown_rule_rejected(self):
        op, dlg = self.make(0)
        with self.assertRaises(ValueError):
            dlg.boundary.hud.choose_rule("No Such Rule")

    def test_rule_menu_items_in_nx_order(self):
        op, dlg = self.make(0)
        popup = Win(title="", x=929, y=244, width=156, height=202)
        op.popup_lines = [Line(name, 940, 250 + i * 22) for i, name in enumerate(reversed(BOUNDED_PLANE_RULES))]
        menu = BoundedPlaneRuleMenu(dlg, popup)
        self.assertEqual(menu.items(), list(BOUNDED_PLANE_RULES))
        with self.assertRaises(ValueError):
            menu.choose("Bogus")

    def test_infer_curves_position_fallback(self):
        op, dlg = self.make(0)
        popup = Win(title="", x=929, y=244, width=156, height=202)
        # OCR misses the last row, as observed on the real owner-drawn popup
        op.popup_lines = [Line(name, 940, 250 + i * 22)
                          for i, name in enumerate(BOUNDED_PLANE_RULES[:-1])]
        menu = BoundedPlaneRuleMenu(dlg, popup)
        self.assertEqual(menu.choose("Infer Curves"), "Infer Curves")
        self.assertIn(("click", 929 + 156 // 2, 244 + 202 - 13), op.calls)

    def test_alert_detection_and_close(self):
        op, dlg = self.make(0)
        alert = Win(title="Alert Dialog", x=1632, y=886, width=200, height=70)
        bp.windows = lambda: [op.window, alert]
        self.assertTrue(dlg.has_alert())
        self.assertEqual(dlg.alerts(), [])

        def on_click(x, y):
            if (x, y) == (alert.rect.x + alert.rect.width - 9,
                          alert.rect.y + 9):
                bp.windows = lambda: [op.window]

        op.on_click = on_click
        self.assertTrue(dlg.close_alert())
        bp.windows = lambda: [op.window]
        self.assertFalse(dlg.has_alert())

    def test_dialog_text_and_find(self):
        op, dlg = self.make(7)
        self.assertIn("Select Curve (7)", dlg.text())
        self.assertEqual(dlg.find("Apply").text, "Apply")
        with self.assertRaises(LookupError):
            dlg.find("NoSuchLabel")

    def test_cancel_through_dialog(self):
        op, dlg = self.make(0)
        dlg.cancel()
        self.assertIn(("click", 1508, 167), op.calls)


if __name__ == "__main__":
    unittest.main()
