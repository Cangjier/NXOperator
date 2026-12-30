"""Offline tests for the NX 2606 Law Extension dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.law_extension import (  # noqa: E402
    LAW_EXTENSION_CURVE_RULES,
    LAW_EXTENSION_FOOTER_BUTTONS,
    LAW_EXTENSION_GEAR_ITEMS,
    LAW_EXTENSION_LAW_TYPES,
    LAW_EXTENSION_MITER_METHODS,
    LAW_EXTENSION_OBJECT_TYPES,
    LAW_EXTENSION_SIDES,
    LAW_EXTENSION_SPINE_METHODS,
    LawExtensionDialog,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Law Extension"
    process = "ugraf.exe"
    rect = _Rect(1230, 0, 322, 980)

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
    def __init__(self):
        self.rect = _Rect(1230, 0, 322, 980)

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
        return _Shot()

    def screenshot_full(self, path=None):
        return _Shot()

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def double_click(self, *args, **kwargs):
        self.calls.append(("double_click", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))

    def type_text(self, *args, **kwargs):
        self.calls.append(("type_text", args))

    def key(self, *args, **kwargs):
        self.calls.append(("key", args))


def _lines():
    """Default expanded dialog (all four collapsible groups open)."""
    return [
        _Line("Law Extension", 1255, 2, 60, 16),
        _Line("Face", 1270, 39, 35, 18),                 # top combo
        _Line("Curve", 1258, 76, 40, 16),                # group header
        _Line("Select Curve (0)", 1272, 107, 115, 18),
        _Line("Face", 1264, 150, 38, 16),                # group header
        _Line("Select Face (0)", 1278, 184, 110, 18),
        _Line("Reverse Direction", 1275, 214, 120, 18),
        _Line("Length Law", 1266, 250, 90, 16),
        _Line("Law Type", 1252, 281, 65, 16),
        _Line("Constant", 1395, 281, 65, 18),
        _Line("Value", 1245, 308, 45, 16),
        _Line("10", 1400, 308, 18, 16),
        _Line("mm", 1478, 308, 24, 16),
        _Line("Angle Law", 1264, 345, 85, 16),
        _Line("Law Type", 1252, 376, 65, 16),
        _Line("Constant", 1395, 376, 65, 18),
        _Line("Value", 1245, 403, 45, 16),
        _Line("90", 1400, 403, 18, 16),
        _Line("Angular Correction", 1300, 428, 120, 16),
        _Line("Reset", 1250, 456, 40, 16),
        _Line("Side", 1258, 496, 35, 16),
        _Line("Extension Side", 1262, 524, 100, 16),
        _Line("One-sided", 1390, 524, 90, 18),
        _Line("Spine", 1264, 562, 40, 16),
        _Line("Method", 1252, 593, 50, 16),
        _Line("None", 1410, 593, 40, 18),
        _Line("Miter", 1264, 628, 38, 16),
        _Line("Method", 1252, 659, 50, 16),
        _Line("Blend", 1405, 659, 45, 18),
        _Line("Settings", 1270, 694, 60, 16),
        _Line("]Project Curve onto Face", 1310, 723, 160, 16),
        _Line("Merge Faces if Possible", 1310, 746, 160, 16),
        _Line("Lock End Length/Angle Handles", 1310, 769, 190, 16),
        _Line("Advanced Curve Fit", 1310, 792, 130, 16),
        _Line("Tolerance", 1280, 818, 65, 16),
        _Line("G0 (Position)", 1275, 845, 95, 16),
        _Line("0.010", 1450, 845, 40, 16),
        _Line("G1 (Tangent)", 1275, 872, 90, 16),
        _Line("0.500", 1450, 872, 40, 16),
        _Line("]Preview", 1262, 900, 50, 16),
        _Line("Show Result", 1440, 900, 80, 16),
        _Line("OK", 1340, 950, 28, 18),
        _Line("Apply", 1420, 950, 40, 18),
        _Line("Cancel", 1495, 950, 48, 18),
    ]


def _dialog(lines=None, full_lines=None):
    op = _FakeOp(lines if lines is not None else _lines(), full_lines=full_lines)
    win = _Win()
    return op, LawExtensionDialog(op, win)


class LawExtensionConstants(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(LAW_EXTENSION_OBJECT_TYPES, ("Face", "Vector"))
        self.assertEqual(LAW_EXTENSION_LAW_TYPES,
                         ("Constant", "Linear", "Cubic", "By Equation",
                          "By Law Curve", "Multi-transition"))
        self.assertEqual(LAW_EXTENSION_SIDES,
                         ("One-sided", "Symmetric", "Asymmetric"))
        self.assertEqual(LAW_EXTENSION_SPINE_METHODS, ("None", "Curve", "Vector"))
        self.assertEqual(LAW_EXTENSION_MITER_METHODS, ("None", "Sharp", "Blend"))
        self.assertEqual(len(LAW_EXTENSION_CURVE_RULES), 7)
        self.assertIn("Single Curve", LAW_EXTENSION_CURVE_RULES)
        self.assertIn("Body Edges", LAW_EXTENSION_CURVE_RULES)
        self.assertEqual(LAW_EXTENSION_FOOTER_BUTTONS, ("OK", "Apply", "Cancel"))
        self.assertIn("Law Extension (Less)", LAW_EXTENSION_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", LAW_EXTENSION_GEAR_ITEMS)


class LawExtensionReadStates(unittest.TestCase):
    def test_headers_pick_group_header_not_top_combo(self):
        _, dialog = _dialog()
        headers = dialog.headers(dialog.lines())
        self.assertEqual(headers["Curve"].y, 76)
        self.assertEqual(headers["Face"].y, 150)
        self.assertEqual(headers["Side"].y, 496)
        self.assertEqual(headers["Settings"].y, 694)

    def test_group_ranges(self):
        _, dialog = _dialog()
        lines = dialog.lines()
        self.assertEqual(dialog.group_range(lines, "Length Law"), (250, 345))
        self.assertEqual(dialog.group_range(lines, "Angle Law"), (345, 496))
        self.assertEqual(dialog.group_range(lines, "Side"), (496, 562))

    def test_default_values(self):
        _, dialog = _dialog()
        self.assertEqual(dialog.mode(), "Face")
        self.assertEqual(dialog.length.type.mode(), "Constant")
        self.assertEqual(dialog.angle.type.mode(), "Constant")
        self.assertEqual(dialog.length.value.value(), 10.0)
        self.assertEqual(dialog.angle.value.value(), 90.0)
        self.assertFalse(dialog.angular_correction.checked())

    def test_side_spine_miter_modes(self):
        _, dialog = _dialog()
        self.assertEqual(dialog.side.option.mode(), "One-sided")
        self.assertEqual(dialog.spine.method.mode(), "None")
        self.assertEqual(dialog.miter.method.mode(), "Blend")

    def test_settings_values(self):
        _, dialog = _dialog()
        values = dialog.settings.values()
        self.assertTrue(values["project_curve_onto_face"])
        self.assertFalse(values["merge_faces_if_possible"])
        self.assertFalse(values["lock_end_handles"])
        self.assertFalse(values["advanced_curve_fit"])
        self.assertEqual(values["g0_position"], 0.010)
        self.assertEqual(values["g1_tangent"], 0.500)

    def test_footer(self):
        _, dialog = _dialog()
        self.assertTrue(dialog.footer.preview_enabled())
        buttons = dialog.footer.buttons()
        self.assertEqual(buttons.get("ok"), "OK")
        self.assertEqual(buttons.get("apply"), "Apply")
        self.assertEqual(buttons.get("cancel"), "Cancel")

    def test_selection_counts_and_rows(self):
        lines = _lines()
        for line in lines:
            if line.text == "Select Curve (0)":
                line.text = "Select Curve (1)"
            elif line.text == "Select Face (0)":
                line.text = "Select Face (1)"
        _, dialog = _dialog(lines)
        self.assertEqual(dialog.curve.count(), 1)
        self.assertEqual(dialog.face.count(), 1)

    def test_state_snapshot(self):
        _, dialog = _dialog()
        state = dialog.state()
        self.assertEqual(state["mode"], "Face")
        self.assertEqual(state["curve_count"], 0)
        self.assertEqual(state["length_type"], "Constant")
        self.assertEqual(state["length_value"], 10.0)
        self.assertEqual(state["angle_value"], 90.0)
        self.assertTrue(state["preview"])

    def test_linear_fields_are_read_by_group(self):
        lines = [line for line in _lines()
                 if line.text not in ("Value", "10", "mm")]
        # Insert Linear Start/End rows in the Length Law group.
        idx = next(i for i, line in enumerate(lines)
                   if line.text == "Constant" and line.y == 281)
        lines[idx] = _Line("Linear", 1395, 281, 65, 18)
        lines[idx + 1:idx + 1] = [
            _Line("Start", 1245, 308, 40, 16),
            _Line("10", 1400, 308, 18, 16),
            _Line("End", 1245, 335, 30, 16),
            _Line("25", 1400, 335, 18, 16),
        ]
        _, dialog = _dialog(lines)
        self.assertEqual(dialog.length.type.mode(), "Linear")
        self.assertEqual(dialog.length.start.value(), 10.0)
        self.assertEqual(dialog.length.end.value(), 25.0)
        self.assertFalse(dialog.length.value.exists())


class LawExtensionActions(unittest.TestCase):
    def test_field_set_types_value(self):
        op, dialog = _dialog()
        dialog.length.value.set(30)
        typed = [call for call in op.calls if call[0] == "type_text"]
        self.assertEqual(typed[-1][1][0], "30")
        double = [call for call in op.calls if call[0] == "double_click"]
        self.assertEqual(len(double), 1)

    def test_set_law_type_linear(self):
        base = _lines()
        popup = [
            _Line("Constant", 1419, 306, 60, 16),
            _Line("Linear", 1419, 326, 41, 18),
            _Line("Cubic", 1420, 347, 35, 16),
            _Line("By Equation", 1420, 368, 70, 16),
            _Line("By Law Curve", 1420, 388, 78, 16),
            _Line("Multi-transition", 1420, 408, 90, 16),
            _Line("Hide Shortcuts", 1420, 428, 90, 16),
        ]
        op, dialog = _dialog(base, full_lines=base + popup)
        result = dialog.length.set_type("Linear")
        self.assertEqual(result, "Linear")
        clicks = [call[1] for call in op.calls if call[0] == "click"]
        self.assertTrue(any(abs(cx - 1439) < 6 and abs(cy - 335) < 6
                            for cx, cy in clicks), clicks)

    def test_set_law_type_rejects_unknown(self):
        _, dialog = _dialog()
        with self.assertRaises(ValueError):
            dialog.length.set_type("Quadratic")

    def test_object_type_menu(self):
        base = _lines()
        full = base + [
            _Line("Face", 1270, 58, 35, 16),
            _Line("Vector", 1268, 78, 40, 16),
            _Line("Show Shortcuts", 1268, 98, 80, 16),
        ]
        op, dialog = _dialog(base, full_lines=full)
        self.assertEqual(dialog.set_mode("vector"), "Vector")
        clicks = [call[1] for call in op.calls if call[0] == "click"]
        self.assertTrue(any(abs(cx - 1288) < 6 and abs(cy - 86) < 6
                            for cx, cy in clicks), clicks)

    def test_footer_ok_accepts_ocr_decoration(self):
        lines = _lines()
        for line in lines:
            if line.text == "OK":
                line.text = "< OK >"
        op, dialog = _dialog(lines)
        dialog.ok()
        clicks = [call[1] for call in op.calls if call[0] == "click"]
        self.assertTrue(clicks)
        self.assertEqual(clicks[-1], (1354, 959))

    def test_select_face_activates_row_first(self):
        lines = _lines()
        op = _FakeOp(lines)
        dialog = LawExtensionDialog(op, _Win())

        # count() is re-read from the OCR; after the first activate click the
        # fake returns the same lines, so the method returns the initial count
        # but must still have clicked the row and then the viewport point.
        dialog.face.select_at(800, 300)
        clicks = [call[1] for call in op.calls if call[0] == "click"]
        self.assertGreaterEqual(len(clicks), 2)
        self.assertEqual(clicks[-1], (800, 300))
        self.assertTrue(1250 < clicks[0][0] < 1360)
        self.assertTrue(180 < clicks[0][1] < 205)


if __name__ == "__main__":
    unittest.main()
