"""Offline tests for nxoperator.check_tool_path (NX 2606 Check Tool Path dialog)."""
from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import check_tool_path as ctp  # noqa: E402
from nxoperator.check_tool_path import (  # noqa: E402
    CHECK_TOOL_PATH_DEFAULTS,
    CheckToolPathDialog,
)


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 20
    height: int = 16

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Rect:
    def __init__(self, x=1230, y=0, width=322, height=381):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Check Tool Path", rect=None, handle=101):
        self.title = title
        self.rect = rect or Rect()
        self.process = "ugraf.exe"
        self.handle = handle

    def focus(self):
        return True


DIALOG_LINES = [
    Line("Check Tool Path", 1257, 4, 114, 17),
    Line("Gouge and Collision Checking", 1257, 31, 208, 19),
    Line("Gouge Check", 1260, 61, 84, 17),
    Line("Collision Check against Part", 1261, 84, 166, 17),
    Line("Collision Check against IPW", 1260, 107, 166, 17),
    Line("Gouge Settings", 1258, 142, 107, 17),
    Line("Gouge Check Stock", 1268, 173, 136, 18),
    Line("Automatic User Defined", 1257, 205, 180, 19),
    Line("Gouge Check Stock", 1252, 234, 119, 18),
    Line("0.0000", 1465, 234, 63, 19),
    Line("Stop when Limit Reached", 1259, 268, 151, 16),
    Line("Maximum Limit", 1243, 293, 92, 15),
    Line("10", 1510, 290, 25, 21),
    Line("OK", 1417, 348, 26, 18),
    Line("Cancel", 1480, 348, 45, 18),
]

ALERT_LINES = [
    Line("Alerts", 1560, 855, 40, 16),
    Line("Blank/IPW must be defined and", 1563, 876, 190, 15),
    Line("up to date before running the", 1563, 893, 190, 15),
    Line("IPW collision check.", 1563, 910, 140, 15),
]

CHECK_ROWS = {61: True, 84: True, 107: False, 268: True}


class FakeOp:
    def __init__(self, lines=None, *, mode="Automatic", ok_enabled=True,
                 stock=0.0, limit=10.0):
        self.lines = list(DIALOG_LINES if lines is None else lines)
        self.actions = []
        self.mode = mode
        self.ok_enabled = ok_enabled
        self.checks = dict(CHECK_ROWS)
        self.stock = stock
        self.limit = limit
        self.typed = ""
        self.editing = None
        self.mouse = (1000, 500)
        self.tooltip = None
        self.tooltip_zone = None
        self.tooltip_pos = (1313, 96)
        self.waits = 0
        self.ok_clicked = False
        self.extra_windows = []
        self.on_click = None

    # ---- OCR -------------------------------------------------------------
    def ocr(self, full_screen=False, region=None, **kwargs):
        items = list(self.lines)
        if self.tooltip is not None and self.tooltip_zone is not None:
            x0, y0, x1, y1 = self.tooltip_zone
            if x0 <= self.mouse[0] <= x1 and y0 <= self.mouse[1] <= y1:
                items.append(Line(self.tooltip, self.tooltip_pos[0], self.tooltip_pos[1], 280, 18))
        for line in self.extra_windows:
            items.extend(line)
        return items

    # ---- pixel probes ----------------------------------------------------
    def screenshot(self, region=None, **kwargs):
        x, y, w, h = region
        if h <= 8 and w <= 10:           # tick interior of a check box
            top = y - 7
            state = self.checks.get(top, False)
            rgb = b"\x00\x51\x59" if state else b"\xd1\xff\xf2"
            return SimpleNamespace(rgb=rgb * (w * h), region=region)
        if h == 24 and w in (40, 36):    # radio circle strip
            selected = ("Automatic" if x == 1255 else "User Defined") == self.mode
            rgb = b"\x00\x79\x93" if selected else b"\xf3\xf3\xf0"
            return SimpleNamespace(rgb=rgb * (w * h), region=region)
        if h == 28 and w == 40:          # OK caption
            rgb = b"\x00\x00\x00" if self.ok_enabled else b"\xb6\xb6\xb6"
            return SimpleNamespace(rgb=rgb * (w * h), region=region)
        return SimpleNamespace(rgb=b"\xff\xff\xff" * (w * h), region=region)

    # ---- input -----------------------------------------------------------
    def click(self, x, y, **kwargs):
        self.actions.append(("click", int(x), int(y)))
        if 1240 <= x <= 1272:
            for top in list(self.checks):
                if top - 3 <= y <= top + 22:
                    self.checks[top] = not self.checks[top]
                    self._sync_lines()
                    break
            if 200 <= y <= 230:
                self.mode = "Automatic"
                self.stock = 0.0
                self._sync_lines()
        elif 1335 <= x <= 1355 and 200 <= y <= 230:
            self.mode = "User Defined"
            self._sync_lines()
        if (x, y) == (1218, 0):
            pass
        if self.on_click is not None:
            self.on_click(self, int(x), int(y))

    def _sync_lines(self):
        for line in self.lines:
            if line.text in ("0.0000", "0.5000"):
                line.text = ("%.4f" % self.stock) if self.mode == "User Defined" or self.stock else "0.0000"
            if line.text in ("10", "25", "0.0000") and line.y == 290:
                line.text = str(int(self.limit))
        # drop max-limit row when stopped-limit is unchecked
        if not self.checks.get(268, True):
            self.lines = [l for l in self.lines if l.text not in ("Maximum Limit", "10", "25")]
            for l in self.lines:
                if l.text in ("OK", "Cancel"):
                    l.y = 323
        else:
            if not any(l.text == "Maximum Limit" for l in self.lines):
                self.lines = list(DIALOG_LINES)
                self._sync_lines()

    def double_click(self, x, y, **kwargs):
        self.actions.append(("double_click", int(x), int(y)))
        self.editing = "stock" if 230 <= y <= 256 else ("max" if 282 <= y <= 315 else None)

    def type_text(self, text, **kwargs):
        self.actions.append(("type", text))
        self.typed = text

    def chord(self, key, **kwargs):
        self.actions.append(("key", key))
        if key == "enter" and self.editing is not None:
            try:
                value = float(self.typed)
            except ValueError:
                value = 0.0
            if self.editing == "stock":
                self.stock = value
            else:
                self.limit = value
            self.editing = None
            self._sync_lines()

    def move(self, x, y):
        self.actions.append(("move", int(x), int(y)))
        self.mouse = (int(x), int(y))

    def focus(self):
        self.actions.append(("focus",))
        return True

    def wait(self, seconds=0):
        self.actions.append(("wait", seconds))
        self.waits += 1


def make(lines=None, **kwargs):
    op = FakeOp(lines, **kwargs)
    dialog = CheckToolPathDialog(op, Win())
    return op, dialog


class DefaultsTest(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(ctp.CHECK_TOOL_PATH_DEFAULTS, CHECK_TOOL_PATH_DEFAULTS)
        self.assertEqual(ctp.CHECK_TOOL_PATH_DEFAULTS["Gouge Check"], True)
        self.assertEqual(ctp.CHECK_TOOL_PATH_DEFAULTS["Collision Check against IPW"], False)
        self.assertEqual(ctp.CHECK_TOOL_PATH_DEFAULTS["Gouge Check Stock mode"], "Automatic")
        self.assertEqual(ctp.CHECK_TOOL_PATH_DEFAULTS["Gouge Check Stock"], 0.0)
        self.assertEqual(ctp.CHECK_TOOL_PATH_DEFAULTS["Maximum Limit"], 10.0)
        self.assertIn("Blank/IPW", ctp.CHECK_TOOL_PATH_IPW_ALERT[0])

    def test_state_snapshot(self):
        op, dlg = make()
        state = dlg.state()
        self.assertEqual(state["checks"], {
            "Gouge Check": True,
            "Collision Check against Part": True,
            "Collision Check against IPW": False,
        })
        self.assertEqual(state["stock_mode"], "Automatic")
        self.assertEqual(state["gouge_check_stock"], 0.0)
        self.assertTrue(state["stop_when_limit_reached"])
        self.assertEqual(state["maximum_limit"], 10.0)
        self.assertTrue(state["ok_enabled"])
        self.assertEqual(state["alerts"], "")

    def test_checkbox_tooltip(self):
        op, dlg = make()
        op.tooltip = "Check for gouges using parameters defined in Gouge Settings"
        op.tooltip_zone = (1290, 60, 1340, 80)
        text = dlg.checks.gouge_check.tooltip(wait=0.1)
        self.assertEqual(text, op.tooltip)
        op.tooltip = "Check for Collisions between Tool and IPW and Tool Rapid motions against IPW"
        op.tooltip_zone = (1290, 100, 1340, 124)
        self.assertEqual(dlg.checks.collision_ipw.tooltip(wait=0.1), op.tooltip)
        self.assertEqual(op.mouse, (1000, 500))


class CheckBoxTest(unittest.TestCase):
    def test_set_and_toggle(self):
        op, dlg = make()
        before = dlg.checks.gouge_check.set(False)
        self.assertTrue(before)
        self.assertFalse(dlg.checks.gouge_check.is_checked())
        self.assertFalse(dlg.checks.gouge_check.set(True))
        self.assertTrue(dlg.checks.gouge_check.is_checked())
        op.checks[61] = True
        dlg.checks.gouge_check.toggle()
        self.assertFalse(dlg.checks.gouge_check.is_checked())

    def test_stop_limit_off_hides_maximum_limit(self):
        op, dlg = make()
        self.assertTrue(dlg.gouge_settings.maximum_limit.present())
        self.assertEqual(dlg.gouge_settings.maximum_limit.value(), 10.0)
        dlg.gouge_settings.stop_when_limit_reached.set(False)
        self.assertFalse(dlg.gouge_settings.maximum_limit.present())
        self.assertIsNone(dlg.gouge_settings.maximum_limit.value())
        with self.assertRaises(LookupError):
            dlg.gouge_settings.maximum_limit.set_value(25)
        dlg.gouge_settings.stop_when_limit_reached.set(True)
        self.assertEqual(dlg.gouge_settings.maximum_limit.value(), 10.0)

    def test_maximum_limit_value(self):
        op, dlg = make()
        value = dlg.gouge_settings.maximum_limit.set_value(25)
        self.assertEqual(value, 25.0)
        self.assertIn(("double_click", 1510, 300), op.actions)
        self.assertIn(("type", "25"), op.actions)
        self.assertIn(("key", "enter"), op.actions)


class StockTest(unittest.TestCase):
    def test_automatic_is_read_only(self):
        op, dlg = make()
        self.assertEqual(dlg.gouge_settings.stock.mode(), "Automatic")
        self.assertFalse(dlg.gouge_settings.stock.editable())
        with self.assertRaises(RuntimeError):
            dlg.gouge_settings.stock.set_value(0.5)

    def test_user_defined_value(self):
        op, dlg = make()
        self.assertEqual(dlg.gouge_settings.stock.set_mode("User Defined"), "User Defined")
        self.assertTrue(dlg.gouge_settings.stock.editable())
        self.assertIn(("click", 1345, 214), op.actions)
        self.assertEqual(dlg.gouge_settings.stock.set_value(0.5), 0.5)
        self.assertIn(("double_click", 1498, 243), op.actions)
        self.assertEqual(dlg.gouge_settings.stock.set_mode("Automatic"), "Automatic")
        self.assertEqual(dlg.gouge_settings.stock.value(), 0.0)

    def test_bad_mode(self):
        op, dlg = make()
        with self.assertRaises(ValueError):
            dlg.gouge_settings.stock.set_mode("Sometimes")


class AlertsTest(unittest.TestCase):
    def test_ipw_alert_disables_ok_and_clears(self):
        op, dlg = make()

        def on_click(o, x, y):
            if o.checks.get(107):
                o.lines = list(DIALOG_LINES) + ALERT_LINES
                o.ok_enabled = False
            else:
                o.lines = list(DIALOG_LINES)
                o.ok_enabled = True

        op.on_click = on_click
        dlg.checks.collision_ipw.set(True)
        self.assertTrue(dlg.alerts.is_visible())
        self.assertEqual(dlg.alerts.text(),
                         "Blank/IPW must be defined and up to date before running the IPW collision check.")
        self.assertFalse(dlg.footer.ok_enabled())
        with self.assertRaises(RuntimeError):
            dlg.footer.ok()
        self.assertTrue(dlg.alerts.messages())
        dlg.checks.collision_ipw.set(False)
        self.assertFalse(dlg.alerts.is_visible())
        self.assertEqual(dlg.alerts.text(), "")
        self.assertTrue(dlg.footer.ok_enabled())


class FooterTest(unittest.TestCase):
    def test_ok_runs_and_opens_report(self):
        op = FakeOp()
        op.on_click = lambda o, x, y: setattr(o, "ok_clicked", True) if (x, y) == (1429, 357) else None

        def windows_fn():
            if not op.ok_clicked:
                return [Win(), Win("Designcenter Manufacturing", Rect(-8, -8, 1848, 994), 1)]
            if op.waits <= 2:
                return [Win(), Win("Work in Progress", Rect(360, 840, 250, 110), 2),
                        Win("Designcenter Manufacturing", Rect(-8, -8, 1848, 994), 1)]
            return [Win("Tool Path Report", Rect(1230, 0, 322, 694), 3),
                    Win("Designcenter Manufacturing", Rect(-8, -8, 1848, 994), 1)]

        with patch.object(ctp, "windows", side_effect=windows_fn):
            dlg = CheckToolPathDialog(op, Win())
            result = dlg.footer.ok(timeout=5.0)
        self.assertTrue(result.ran)
        self.assertTrue(result.report_opened)
        self.assertEqual(result.to_dict()["report_opened"], True)

    def test_cancel_point(self):
        op, dlg = make()
        dlg.cancel()
        self.assertIn(("click", 1502, 357), op.actions)


class ValidationTest(unittest.TestCase):
    def test_input_validation_message_box(self):
        op, dlg = make()
        iv = Win("Input Validation", Rect(766, 389, 300, 201), 9)
        op.extra_windows = [[
            Line("Input Validation", 770, 392, 101, 22),
            Line("Incorrect value in Gouge Check Stock:", 823, 423, 229, 21),
            Line("0.00.5000000000000000", 824, 459, 145, 17),
            Line("Replacing with the value:", 823, 492, 151, 20),
            Line("0.0000000000000000", 824, 527, 128, 17),
            Line("OK", 903, 554, 27, 21),
        ]]
        hid = {"open": True}
        op.on_click = lambda o, x, y: hid.update(open=False) if (x, y) == (916, 564) else None

        def windows_fn():
            return ([iv] if hid["open"] else []) + [Win()]

        with patch.object(ctp, "windows", side_effect=windows_fn):
            self.assertTrue(dlg.validation.is_open())
            text = dlg.validation.text()
            self.assertIn("Incorrect value in Gouge Check Stock:", text)
            self.assertIn("0.0000000000000000", text)
            self.assertTrue(dlg.dismiss_validation())
            self.assertFalse(dlg.validation.is_open())
        self.assertIn(("click", 916, 564), op.actions)


class TitleButtonTest(unittest.TestCase):
    def test_tooltips_and_points(self):
        op, dlg = make()
        op.tooltip = "Reset"
        op.tooltip_pos = (1496, 38)
        op.tooltip_zone = (1480, 0, 1510, 25)
        self.assertEqual(dlg.reset_button.tooltip(wait=0.1), "Reset")
        op.tooltip = "Help"
        op.tooltip_zone = (1505, 0, 1530, 25)
        self.assertEqual(dlg.help.tooltip(wait=0.1), "Help")
        dlg.reset(settle=0.1)
        self.assertIn(("click", 1494, 9), op.actions)
        dlg.help.click(settle=0.1)
        self.assertIn(("click", 1518, 9), op.actions)


class OpenTest(unittest.TestCase):
    def test_open_clicks_row_and_check(self):
        op = FakeOp(list(DIALOG_LINES) + [
            Line("Home", 75, 36, 49, 21),
            Line("Check", 698, 103, 38, 14),
        ])
        opened = {"v": False}
        dlg_win = Win()
        main = Win("Designcenter Manufacturing", Rect(-8, -8, 1848, 994), 1)

        def on_click(o, x, y):
            if (x, y) == (717, 110):
                opened["v"] = True
            # clicking the operation row is harmless

        op.on_click = on_click

        def windows_fn():
            return ([dlg_win] if opened["v"] else []) + [main]

        with patch.object(ctp, "windows", side_effect=windows_fn):
            dlg = CheckToolPathDialog.open(op, row=(190, 335), timeout=5.0)
            self.assertTrue(dlg.is_open())
        self.assertIn(("click", 190, 335), op.actions)
        self.assertIn(("click", 717, 110), op.actions)

    def test_open_raises_without_dialog(self):
        op = FakeOp()
        main = Win("Designcenter Manufacturing", Rect(-8, -8, 1848, 994), 1)
        with patch.object(ctp, "windows", side_effect=lambda: [main]):
            with self.assertRaises(LookupError):
                CheckToolPathDialog.open(op, timeout=0.3)


if __name__ == "__main__":
    unittest.main()
