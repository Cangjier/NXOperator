"""Offline tests for the NX 2606 Wrap/Unwrap Curve dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nxoperator.wrap_unwrap as ww  # noqa: E402
from nxoperator.wrap_unwrap import (  # noqa: E402
    WRAP_UNWRAP_NO_OUTPUT,
    WRAP_UNWRAP_RULES,
    WRAP_UNWRAP_TITLE,
    WRAP_UNWRAP_TYPES,
    WrapUnwrapDialog,
    WrapUnwrapHud,
)


class Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class Win:
    def __init__(self, title=WRAP_UNWRAP_TITLE, x=1230, y=0, width=322, height=444,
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
        self.screen_windows = [self.window]

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if full_screen:
            return list(self.full_lines)
        if window is not None and getattr(window, "title", "") == "":
            return list(self.popup_lines)
        return list(self.dialog_lines)

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, x, y, **kwargs):
        self.calls.append(("click", int(x), int(y)))
        if hasattr(self, "on_click"):
            self.on_click(int(x), int(y))

    def move(self, x, y):
        self.calls.append(("move", int(x), int(y)))

    def chord(self, key):
        self.calls.append(("chord", key))

    def type_text(self, text):
        self.calls.append(("type", text))

    def screenshot(self, window=None, path=None):
        return Shot(window.rect if window else self.window.rect)

    def screenshot_full(self, path=None):
        return Shot(Rect(0, 0, 1832, 1026))

    def invoke_search_command(self, name, **kwargs):
        self.calls.append(("search", name))
        return None

    def set_number_field(self, *args, **kwargs):
        self.calls.append(("set_number", args))


def dialog_lines(wrap=True, curve=0, face=0, plane=0, settings=False):
    lines = [
        Line("Wrap/Unwrap Curve", 1300, 8),
        Line("Wrap" if wrap else "Unwrap", 1265, 42, 60, 18),
        Line("Curve or Point", 1308, 78),
        Line("Select Curve or Point (%d)" % curve, 1262, 108, 160, 16),
        Line("Face", 1274, 150),
        Line("Select Face (%d)" % face, 1262, 184, 130, 16),
        Line("Plane", 1277, 224),
        Line("Select Object (%d)" % plane, 1262, 258, 140, 16),
        Line("Specify Plane", 1293, 293, 120, 16),
        Line("Settings", 1286, 334),
        Line("Preview", 1260, 360, 70, 16),
        Line("Show Result", 1460, 360, 100, 16),
        Line("OK", 1340, 412, 48, 16),
        Line("Apply", 1410, 412, 48, 16),
        Line("Cancel", 1480, 412, 56, 16),
    ]
    if settings:
        lines[9:10] = [
            Line("Settings", 1286, 334),
            Line("Associative", 1290, 362, 90, 16),
            Line("Cut Line Angle", 1280, 388, 130, 16),
            Line("180", 1420, 388, 50, 16),
            Line("Distance Tolerance", 1280, 414, 150, 16),
            Line("0.010", 1460, 414, 60, 16),
            Line("Angle Tolerance", 1280, 440, 130, 16),
            Line("0.500", 1460, 440, 60, 16),
        ]
    return lines


class WrapUnwrapTests(unittest.TestCase):
    def setUp(self):
        self._real = ww.windows
        ww.windows = lambda: []

    def tearDown(self):
        ww.windows = self._real

    def make(self, **kwargs):
        op = FakeOp(dialog_lines(**kwargs))
        ww.windows = lambda: list(op.screen_windows)
        dlg = WrapUnwrapDialog(op, op.window)
        return op, dlg

    def test_constants(self):
        self.assertEqual(WRAP_UNWRAP_TITLE, "Wrap/Unwrap Curve")
        self.assertEqual(WRAP_UNWRAP_TYPES, ("Wrap", "Unwrap"))
        self.assertEqual(len(WRAP_UNWRAP_RULES), 9)
        self.assertEqual(WRAP_UNWRAP_RULES[0], "Single Curve")
        self.assertIn("Connected Curves", WRAP_UNWRAP_RULES)
        self.assertEqual(WRAP_UNWRAP_RULES[-1], "Infer Curves")
        self.assertEqual(WRAP_UNWRAP_NO_OUTPUT,
                         "Wrap/Unwrap: No output curves produced.")

    def test_type_value_and_set(self):
        op, dlg = self.make()
        self.assertEqual(dlg.type.mode(), "Wrap")
        # same type is a no-op
        calls = len(op.calls)
        self.assertEqual(dlg.type.set_type("wrap"), "Wrap")
        self.assertEqual(len(op.calls), calls)
        # switch to Unwrap through the dropdown
        op.full_lines = [Line("Unwrap", 1244, 83, 53, 18)]
        self.assertEqual(dlg.type.set_type("Unwrap"), "Unwrap")
        self.assertTrue(any(c[0] == "click" for c in op.calls))
        with self.assertRaises(ValueError):
            dlg.type.set_type("Twist")

    def test_counts(self):
        op, dlg = self.make(curve=2, face=1, plane=1)
        self.assertEqual(dlg.curve.count(), 2)
        self.assertEqual(dlg.face.count(), 1)
        self.assertEqual(dlg.plane.count(), 1)
        self.assertEqual(dlg.plane.select.count(), 1)
        self.assertEqual(dlg.type.value(), "Wrap")

    def test_select_at_updates_count(self):
        op, dlg = self.make(curve=0)
        op.full_lines = [Line("Single Curve", 938, 220, 160, 20)]

        def click(x, y):
            if (x, y) == (880, 745):
                op.dialog_lines = dialog_lines(plane=1)

        op.on_click = click
        self.assertEqual(dlg.plane.select_at(880, 745), 1)
        self.assertIn(("click", 880, 745), op.calls)

    def test_settings_values(self):
        op, dlg = self.make(settings=True)
        self.assertTrue(dlg.settings.expanded())
        self.assertEqual(dlg.settings.distance_tolerance.value(), 0.01)
        self.assertEqual(dlg.settings.angle_tolerance.value(), 0.5)
        self.assertEqual(dlg.settings.cut_line_angle.value(), 180.0)
        self.assertTrue(dlg.settings.cut_line_angle_visible())

    def test_settings_expand_collapse(self):
        op, dlg = self.make(settings=False)
        self.assertFalse(dlg.settings.expanded())
        dlg.settings.expand()
        self.assertTrue(any(c[0] == "click" for c in op.calls))

    def test_footer_buttons_click_labels(self):
        op, dlg = self.make(curve=2, face=1, plane=1)
        dlg.footer.show_result()
        self.assertIn(("click", 1510, 368), op.calls)
        dlg.footer.cancel()
        self.assertIn(("click", 1508, 420), op.calls)

    def test_apply_waits_for_cleared_selection(self):
        op, dlg = self.make(curve=2, face=1, plane=1)

        def click(x, y):
            if (x, y) == (1434, 420):
                op.dialog_lines = dialog_lines(curve=0, face=0, plane=0)

        op.on_click = click
        dlg.footer.apply()
        self.assertEqual(dlg.curve.count(), 0)
        self.assertEqual(dlg.face.count(), 0)

    def test_ok_closes_when_window_disappears(self):
        op, dlg = self.make(curve=2, face=1, plane=1)

        def click(x, y):
            if (x, y) == (1364, 420):
                op.screen_windows = []

        op.on_click = click
        dlg.footer.ok()
        self.assertFalse(dlg.exists())

    def test_hud_filter_and_choose_current(self):
        op, dlg = self.make()
        op.full_lines = [Line("Connected Curves", 930, 220, 150, 20)]
        hud = WrapUnwrapHud(dlg)
        self.assertEqual(hud.filter(), "Connected Curves")
        self.assertEqual(hud.rules(), list(WRAP_UNWRAP_RULES))
        calls = len(op.calls)
        self.assertEqual(hud.choose_rule("connected curves"), "Connected Curves")
        # already current: no menu interaction needed
        self.assertFalse(any(c[0] == "chord" for c in op.calls[calls:]))
        with self.assertRaises(ValueError):
            hud.choose_rule("No Such Rule")

    def test_alert_window_detection(self):
        op, dlg = self.make()
        alert = Win(width=333, height=115, y=432)
        op.screen_windows = [op.window, alert]
        self.assertTrue(dlg.has_alert())
        self.assertIs(dlg.alert_window(), alert)
        self.assertIsNotNone(dlg.alerts())

    def test_open_uses_search_when_missing(self):
        op = FakeOp(dialog_lines())
        op.screen_windows = []

        def on_search(*args, **kwargs):
            op.screen_windows = [op.window]

        op.invoke_search_command = lambda name, **kw: (op.calls.append(("search", name)),
                                                       on_search())[0]
        ww.windows = lambda: list(op.screen_windows)
        dlg = WrapUnwrapDialog.open(op, timeout=2.0)
        self.assertTrue(any(c == ("search", "Wrap/Unwrap Curve") for c in op.calls))
        self.assertTrue(dlg.exists())


if __name__ == "__main__":
    unittest.main()
