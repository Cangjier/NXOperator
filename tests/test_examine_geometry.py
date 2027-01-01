"""Offline tests for the NX 2606 Examine Geometry dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nxoperator.examine_geometry as egl  # noqa: E402
from nxoperator.examine_geometry import (  # noqa: E402
    EXAMINE_GEOMETRY_CHECKS,
    EXAMINE_GEOMETRY_CHECK_NAMES,
    EXAMINE_GEOMETRY_DEFAULT_ANGLE,
    EXAMINE_GEOMETRY_DEFAULT_DISTANCE,
    EXAMINE_GEOMETRY_GEAR_ITEMS,
    EXAMINE_GEOMETRY_GROUPS,
    EXAMINE_GEOMETRY_STATUSES,
    EXAMINE_GEOMETRY_TITLE,
    ExamineGeometryDialog,
)


class Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class Win:
    def __init__(self, title=EXAMINE_GEOMETRY_TITLE, x=1230, y=0, width=322, height=844,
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
        self.alert_lines = [Line("Alerts", 1560, 880, 60, 16),
                            Line("OK", 1690, 900, 40, 16)]
        self.window = Win()
        self.calls = []
        self.screen_windows = [self.window]

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if full_screen:
            return list(self.full_lines)
        if window is not None and getattr(window, "title", "") == "":
            return list(self.popup_lines)
        if window is not None and window.title.strip() != EXAMINE_GEOMETRY_TITLE:
            return list(self.alert_lines)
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

    def modified_click(self, x, y, modifiers=("shift",), **kwargs):
        self.calls.append(("modified-click", int(x), int(y), tuple(modifiers)))
        if hasattr(self, "on_modified_click"):
            self.on_modified_click(int(x), int(y))

    def double_click(self, x, y):
        self.calls.append(("double-click", int(x), int(y)))
        if hasattr(self, "on_double_click"):
            self.on_double_click(int(x), int(y))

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


def dialog_lines(sel=0, checked=(), statuses=None, distance="0.0100", angle="0.5000",
                 collapsed_groups=(), has_results=False):
    """Build the OCR lines of the NX 2606 Examine Geometry dialog."""
    statuses = statuses or {}
    ck = set(checked)
    lines = [
        Line("Examine Geometry", 1275, 5),
        Line("Objects to Examine", 1324, 32),
        Line("Select Object (%d)" % sel, 1262, 68, 140, 16),
        Line("Checks to Perform / Results to Highlight", 1397, 106),
        Line("Set All", 1272, 139, 70, 16),
        Line("Clear All", 1272, 171, 70, 16),
    ]
    if has_results:
        lines.append(Line("Highlight All", 1462, 139, 90, 16))
        lines.append(Line("Unhighlight All", 1452, 171, 110, 16))
    y = 200
    for header, names in EXAMINE_GEOMETRY_GROUPS:
        lines.append(Line(header, 1265, y, 250, 16))
        y += 30
        if header in collapsed_groups:
            continue
        for name in names:
            mark = "☑" if name in ck else ""
            lines.append(Line(mark + name, 1275, y, 150, 16))
            status = statuses.get(name)
            if status:
                lines.append(Line(status, 1460, y, 80, 16))
                if status == "Highlight Results":
                    lines.append(Line("Highlight Results", 1410, y, 140, 16))
            y += 24
        y += 12
    lines += [
        Line("Check Criteria", 1307, 600),
        Line("Distance", 1269, 625, 70, 16),
        Line(distance, 1480, 625, 60, 16),
        Line("Angle", 1261, 651, 60, 16),
        Line(angle, 1480, 651, 60, 16),
        Line("Actions", 1283, 686),
        Line("Examine Geometry", 1250, 715, 126, 16),
        Line("Close", 1470, 760, 60, 16),
    ]
    return lines


def gear_lines():
    return [
        Line("Examine Geometry (Less)", 1260, 28, 180, 16),
        Line("Examine Geometry (More)", 1260, 52, 180, 16),
        Line("Dialog Options", 1260, 76, 120, 16),
        Line("Save Favorite", 1260, 100, 120, 16),
        Line("Save Favorite As...", 1260, 124, 150, 16),
        Line("Collapse Dialog", 1260, 148, 120, 16),
        Line("Reset", 1260, 172, 60, 16),
        Line("Help", 1260, 196, 60, 16),
    ]


class ExamineGeometryTests(unittest.TestCase):
    def setUp(self):
        self._real = egl.windows
        egl.windows = lambda: []

    def tearDown(self):
        egl.windows = self._real

    def make(self, **kwargs):
        op = FakeOp(dialog_lines(**kwargs))
        egl.windows = lambda: list(op.screen_windows)
        dlg = ExamineGeometryDialog(op, op.window)
        return op, dlg

    # ---------------------------------------------------------- constants
    def test_constants(self):
        self.assertEqual(EXAMINE_GEOMETRY_TITLE, "Examine Geometry")
        self.assertEqual(len(EXAMINE_GEOMETRY_GROUPS), 4)
        self.assertEqual(len(EXAMINE_GEOMETRY_CHECKS), 11)
        self.assertEqual(EXAMINE_GEOMETRY_CHECK_NAMES,
                         ("Tiny", "Misaligned", "Data Structures", "Consistency",
                          "Face Intersections", "Sheet Boundaries", "Smoothness",
                          "Self-Intersection", "Spikes/Cuts", "Smoothness", "Tolerances"))
        self.assertEqual(EXAMINE_GEOMETRY_STATUSES,
                         ("Passed", "No Results", "Highlight Results"))
        self.assertEqual(len(EXAMINE_GEOMETRY_GEAR_ITEMS), 8)
        self.assertIn("Collapse Dialog", EXAMINE_GEOMETRY_GEAR_ITEMS)
        self.assertIn("Reset", EXAMINE_GEOMETRY_GEAR_ITEMS)
        self.assertEqual(EXAMINE_GEOMETRY_DEFAULT_DISTANCE, 0.01)
        self.assertEqual(EXAMINE_GEOMETRY_DEFAULT_ANGLE, 0.5)

    # ---------------------------------------------------------- selection
    def test_selection_count(self):
        op, dlg = self.make(sel=3)
        self.assertEqual(dlg.objects.count(), 3)
        self.assertEqual(dlg.objects.row().text, "Select Object (3)")

    def test_select_at_updates_count(self):
        op, dlg = self.make(sel=0)

        def click(x, y):
            if (x, y) == (800, 300):
                op.dialog_lines = dialog_lines(sel=1)

        op.on_click = click
        self.assertEqual(dlg.objects.select_at(800, 300), 1)
        self.assertIn(("click", 800, 300), op.calls)

    def test_select_part_navigator_row(self):
        op, dlg = self.make(sel=0)

        def click(x, y):
            if (x, y) == (140, 340):
                op.dialog_lines = dialog_lines(sel=1)

        op.on_click = click
        self.assertEqual(dlg.objects.select_part_navigator_row(140, 340), 1)
        self.assertIn(("click", 140, 340), op.calls)

    def test_deselect_at_uses_shift_click(self):
        op, dlg = self.make(sel=2)

        def on_modified_click(x, y):
            if (x, y) == (800, 300):
                op.dialog_lines = dialog_lines(sel=1)

        op.on_modified_click = on_modified_click
        self.assertEqual(dlg.objects.deselect_at(800, 300), 1)
        self.assertIn(("modified-click", 800, 300, ("shift",)), op.calls)

    # ------------------------------------------------------------- checks
    def test_checked_flags(self):
        op, dlg = self.make(checked=("Tiny", "Tolerances"))
        state = dlg.checks.checked()
        self.assertTrue(state["Tiny"])
        self.assertFalse(state["Misaligned"])
        self.assertTrue(state["Tolerances"])
        # both Smoothness rows are reported separately
        self.assertIn("Smoothness", state)
        self.assertIn("Smoothness (Edge Checks)", state)
        self.assertTrue(dlg.checks.by_name("Smoothness", group="Edge Checks") is dlg.checks.edge_smoothness)
        self.assertEqual(dlg.checks.edge_smoothness.group(), "Edge Checks")

    def test_toggle_updates_state(self):
        op, dlg = self.make(checked=())

        def click(x, y):
            if 1250 <= x <= 1285 and 225 <= y <= 255:
                op.dialog_lines = dialog_lines(checked=("Tiny",))

        op.on_click = click
        dlg.checks.tiny.set_checked(True)
        self.assertTrue(dlg.checks.checked()["Tiny"])

    def test_set_all_and_clear_all_click_buttons(self):
        op, dlg = self.make()
        dlg.checks.set_all()
        self.assertIn(("click", 1307, 147), op.calls)
        dlg.checks.clear_all()
        self.assertIn(("click", 1307, 179), op.calls)

    def test_by_name_unknown(self):
        op, dlg = self.make()
        with self.assertRaises(ValueError):
            dlg.checks.by_name("No Such Check")

    # ----------------------------------------------------------- criteria
    def test_criteria_values(self):
        op, dlg = self.make()
        self.assertEqual(dlg.criteria.distance.value(), 0.01)
        self.assertEqual(dlg.criteria.angle.value(), 0.5)
        self.assertEqual(dlg.criteria.values(), {"distance": 0.01, "angle": 0.5})

    def test_criteria_set_types_value(self):
        op, dlg = self.make()
        dlg.criteria.distance.set(50)
        self.assertTrue(any(c[0] == "double-click" for c in op.calls))
        self.assertIn(("type", "50"), op.calls)
        self.assertIn(("chord", "enter"), op.calls)

    def test_criteria_reset(self):
        op, dlg = self.make(distance="50.0000", angle="1.0")
        dlg.criteria.reset()
        types = [c for c in op.calls if c[0] == "type"]
        self.assertEqual(types, [("type", "0.01"), ("type", "0.5")])

    # ------------------------------------------------------------ actions
    def test_examine_clicks_button(self):
        op, dlg = self.make()
        dlg.actions.examine()
        self.assertIn(("click", 1313, 723), op.calls)

    def test_close_waits_for_window(self):
        op, dlg = self.make()

        def click(x, y):
            if (x, y) == (1500, 768):
                op.screen_windows = []

        op.on_click = click
        dlg.actions.close()
        self.assertFalse(dlg.exists())

    # ------------------------------------------------------------ results
    def test_status_rows(self):
        statuses = {"Tiny": "Passed", "Misaligned": "Passed",
                    "Data Structures": "No Results", "Consistency": "No Results",
                    "Smoothness": "Passed", "Self-Intersection": "Passed",
                    "Spikes/Cuts": "Passed", "Tolerances": "No Results"}
        op, dlg = self.make(checked=EXAMINE_GEOMETRY_CHECK_NAMES, statuses=statuses,
                            has_results=True)
        rows = dlg.check_rows()
        self.assertEqual(len(rows), 11)
        by_group = {(r["group"], r["name"], r["occurrence"]): r for r in rows}
        self.assertEqual(by_group[("Object", "Tiny", 0)]["status"], "Passed")
        self.assertEqual(by_group[("Face", "Smoothness", 0)]["status"], "Passed")
        self.assertEqual(by_group[("Edge", "Smoothness", 1)]["status"], "Passed")
        self.assertEqual(dlg.status("Tiny"), "Passed")
        self.assertEqual(dlg.status("Tolerances"), "No Results")
        self.assertEqual(dlg.statuses()["Spikes/Cuts"], "Passed")

    def test_status_highlight_results(self):
        op, dlg = self.make(sel=3, checked=EXAMINE_GEOMETRY_CHECK_NAMES,
                            statuses={"Tiny": "Highlight Results",
                                      "Misaligned": "Passed"},
                            has_results=True)
        rows = dlg.check_rows()
        self.assertEqual(rows[0]["status"], "Highlight Results")
        self.assertEqual(dlg.status("Tiny"), "Highlight Results")

    def test_highlight_results_clicks_status_control(self):
        op, dlg = self.make(sel=3, checked=EXAMINE_GEOMETRY_CHECK_NAMES,
                            statuses={"Tiny": "Highlight Results"},
                            has_results=True)
        dlg.highlight_results("Tiny")
        # the click lands on one of the two Highlight Results OCR lines
        self.assertTrue(any(c[0] == "click" and 1400 <= c[1] <= 1560 for c in op.calls))

    def test_highlight_all_buttons(self):
        op, dlg = self.make(sel=3, checked=EXAMINE_GEOMETRY_CHECK_NAMES,
                            statuses={"Tiny": "Passed"}, has_results=True)
        dlg.highlight_all()
        self.assertIn(("click", 1507, 147), op.calls)
        dlg.unhighlight_all()
        self.assertIn(("click", 1507, 179), op.calls)

    # ------------------------------------------------------------- groups
    def test_group_collapse_expand(self):
        op, dlg = self.make()
        self.assertFalse(dlg.object_checks.collapsed())
        self.assertFalse(dlg.face_checks.collapsed())

        def click(x, y):
            if 1265 <= x <= 1515 and 205 <= y <= 232:
                op.dialog_lines = dialog_lines(collapsed_groups=("Object Checks / Post Check Status",))

        op.on_click = click
        dlg.object_checks.collapse()
        self.assertTrue(dlg.object_checks.collapsed())
        self.assertFalse(dlg.body_checks.collapsed())

    def test_group_already_collapsed_is_noop(self):
        op, dlg = self.make(collapsed_groups=("Object Checks / Post Check Status",))
        calls = len(op.calls)
        dlg.object_checks.collapse()
        self.assertEqual(len(op.calls), calls)

    # ------------------------------------------------------------- alerts
    def test_alert_detection_and_dismiss(self):
        op, dlg = self.make()
        alert = Win(title="Input Validation", x=794, y=389, width=244, height=201)
        op.screen_windows = [op.window, alert]
        self.assertTrue(dlg.has_alert())
        texts = dlg.alerts()
        self.assertIn("OK", texts)
        op.on_click = lambda x, y: op.screen_windows.remove(alert) if alert in op.screen_windows else None
        self.assertTrue(dlg.dismiss_alert())
        op.screen_windows = [op.window]
        self.assertFalse(dlg.has_alert())

    # ------------------------------------------------------- gear options
    def test_gear_menu_items(self):
        op, dlg = self.make()
        op.full_lines = gear_lines()
        menu = dlg.dialog_options.open_menu()
        self.assertEqual(len(menu.items), 8)
        self.assertIn("Examine Geometry (Less)", menu.items)
        self.assertIn("Reset", menu.items)
        menu.close()

    def test_gear_reset_chooses_item(self):
        op, dlg = self.make()
        op.full_lines = gear_lines()
        dlg.dialog_options.reset()
        # Reset row centre (1290, 180)
        self.assertIn(("click", 1290, 180), op.calls)

    def test_less_more_suffix_fallback(self):
        op, dlg = self.make()
        lines = gear_lines()
        # simulate OCR clipping the leading word in the popup
        for l in lines:
            if "(More)" in l.text:
                l.text = "PGeometry (More)"
        op.full_lines = lines
        dlg.dialog_options.more()
        self.assertTrue(any(c[0] == "click" and c[1] > 1230 and c[2] < 100 for c in op.calls))

    def test_collapsed_dialog_and_expand(self):
        op, dlg = self.make()
        op.window.rect = Rect(1230, 0, 322, 24)
        dlg.refresh()
        self.assertTrue(dlg.collapsed())
        op.window.rect = Rect(1230, 0, 322, 844)
        dlg.refresh()
        self.assertFalse(dlg.collapsed())

    def test_open_uses_search_when_missing(self):
        op = FakeOp(dialog_lines())
        op.screen_windows = []

        def on_search(*args, **kwargs):
            op.screen_windows = [op.window]

        op.invoke_search_command = lambda name, **kw: (op.calls.append(("search", name)),
                                                       on_search())[0]
        egl.windows = lambda: list(op.screen_windows)
        dlg = ExamineGeometryDialog.open(op, timeout=2.0)
        self.assertTrue(any(c == ("search", "Examine Geometry") for c in op.calls))
        self.assertTrue(dlg.exists())


if __name__ == "__main__":
    unittest.main()
