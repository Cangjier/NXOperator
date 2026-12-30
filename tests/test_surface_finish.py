"""Offline tests for the NX 2606 Surface Finish (PMI) dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.surface_finish import (  # noqa: E402
    SURFACE_FINISH_GROUPS,
    SURFACE_FINISH_LAY_SYMBOLS,
    SURFACE_FINISH_MACHINING_VALUES,
    SURFACE_FINISH_MATERIAL_REMOVAL,
    SURFACE_FINISH_TITLE,
    SURFACE_FINISH_TOLERANCE_STYLES,
    SurfaceFinishDialog,
    SurfaceFinishFold,
    SurfaceFinishLaySymbol,
    SurfaceFinishRow,
    SurfaceFinishText,
    SurfaceFinishToleranceStyle,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    def __init__(self, title="Surface Finish"):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = _Rect(1230, 0, 322, 808)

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
    def __init__(self, rect):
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
        return _Shot(_Rect(0, 0, 1832, 1026))

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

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
        _Line("Surface Finish", 1255, 2, 80, 22),
        _Line("Origin", 1255, 32, 50, 17),
        _Line("Specify Location", 1255, 60, 110, 17),
        _Line("Orientation", 1255, 96, 80, 17),
        _Line("Leader", 1255, 130, 44, 17),
        _Line("Associated Objects", 1255, 160, 140, 17),
        _Line("Select Object (0)", 1255, 190, 110, 17),
        _Line("Attributes", 1255, 230, 80, 17),
        _Line("Material Removal", 1255, 262, 120, 17),
        _Line("Material Removal Required", 1400, 262, 130, 17),
        _Line("Upper Text (a1)", 1255, 300, 110, 17),
        _Line("Ra", 1410, 300, 24, 17),
        _Line("Lower Text (a2)", 1255, 326, 110, 17),
        _Line("1.6", 1410, 326, 30, 17),
        _Line("Production Process (b)", 1255, 352, 150, 17),
        _Line("Waviness (c)", 1255, 378, 90, 17),
        _Line("Lay Symbol (d)", 1255, 404, 110, 17),
        _Line("Perpendicular", 1405, 404, 100, 17),
        _Line("Machining(e)", 1255, 430, 100, 17),
        _Line("1.5", 1405, 430, 30, 17),
        _Line("Cutoff (f1)", 1255, 456, 80, 17),
        _Line("Secondary Roughness (f2", 1255, 482, 170, 17),
        _Line("Machining Tolerance", 1255, 508, 150, 17),
        _Line("1.00", 1400, 508, 34, 17),
        _Line("None", 1470, 508, 40, 17),
        _Line("Inherit", 1255, 544, 50, 17),
        _Line("Select Surface Finish (0)", 1255, 574, 170, 17),
        _Line("Settings", 1255, 610, 60, 17),
        _Line("Settings", 1255, 640, 60, 17),
        _Line("Angle", 1255, 666, 44, 17),
        _Line("0", 1410, 666, 14, 17),
        _Line("Parentheses", 1255, 692, 90, 17),
        _Line("None", 1470, 692, 40, 17),
        _Line("Close", 1490, 780, 44, 24),
    ]


def _dialog(lines=None):
    op = _FakeOp(lines if lines is not None else _lines())
    win = _Win()
    return op, SurfaceFinishDialog(op, win)


class SurfaceFinishConstantsTests(unittest.TestCase):
    def test_title_and_groups(self):
        self.assertEqual(SURFACE_FINISH_TITLE, "Surface Finish")
        self.assertEqual(SURFACE_FINISH_GROUPS,
                         ("Origin", "Orientation", "Leader", "Associated Objects",
                          "Attributes", "Inherit", "Settings"))

    def test_material_removal_has_nine_iso_symbols(self):
        self.assertEqual(len(SURFACE_FINISH_MATERIAL_REMOVAL), 9)
        self.assertEqual(SURFACE_FINISH_MATERIAL_REMOVAL[0], "Open")
        self.assertEqual(SURFACE_FINISH_MATERIAL_REMOVAL[3],
                         "Material Removal Required")
        self.assertEqual(SURFACE_FINISH_MATERIAL_REMOVAL[8],
                         "Modifier, Material Removal Prohibited, All Around")

    def test_lay_symbols(self):
        self.assertEqual(SURFACE_FINISH_LAY_SYMBOLS,
                         ("None", "Parallel", "Perpendicular", "Cross",
                          "Multidirectional", "Circular", "Radial", "Particulate"))

    def test_machining_values(self):
        self.assertEqual(SURFACE_FINISH_MACHINING_VALUES[0], "1.5")
        self.assertEqual(SURFACE_FINISH_MACHINING_VALUES[-1], "8.5")
        self.assertEqual(len(SURFACE_FINISH_MACHINING_VALUES), 15)

    def test_tolerance_styles(self):
        self.assertEqual(SURFACE_FINISH_TOLERANCE_STYLES[0], "None")
        self.assertIn("Equal Bilateral", SURFACE_FINISH_TOLERANCE_STYLES)
        self.assertEqual(SURFACE_FINISH_TOLERANCE_STYLES[-1], "- Limit 1 Line")


class SurfaceFinishDialogTests(unittest.TestCase):
    def test_title(self):
        self.assertEqual(SurfaceFinishDialog.TITLE, "Surface Finish")

    def test_material_removal_value_is_read(self):
        _, dlg = _dialog()
        self.assertEqual(dlg.material_removal.value(), "Material Removal Required")
        self.assertEqual(dlg.material_removal.mode(), "Material Removal Required")

    def test_upper_and_lower_text_are_read(self):
        _, dlg = _dialog()
        self.assertEqual(dlg.upper_text.value_text(), "Ra")
        self.assertEqual(dlg.lower_text.value_text(), "1.6")

    def test_set_text_types_through_real_ui_calls(self):
        op, dlg = _dialog()
        dlg.upper_text.set("Ra")
        self.assertIn(("type_text", ("Ra",)), op.calls)
        self.assertIn(("chord", ("tab",)), op.calls)
        self.assertTrue(any(call[0] == "click" for call in op.calls))

    def test_lay_symbol_glyph_is_mapped_to_name(self):
        op, dlg = _dialog([
            _Line("Lay Symbol (d)", 1255, 404, 110, 17),
            _Line("=", 1405, 404, 20, 17),
        ])
        self.assertEqual(dlg.lay_symbol.mode(), "Parallel")

    def test_tolerance_style_value(self):
        _, dlg = _dialog()
        self.assertEqual(dlg.machining_tolerance_style.value(), "None")

    def test_machining_tolerance_value(self):
        _, dlg = _dialog()
        self.assertEqual(dlg.machining_tolerance.value(), 1.0)

    def test_lay_symbol_rejects_unknown_name(self):
        _, dlg = _dialog()
        with self.assertRaises(ValueError):
            dlg.lay_symbol.set("Bogus")

    def test_group_expanded_detection(self):
        op = _FakeOp([
            _Line("Orientation", 1255, 96, 80, 17),
            _Line("Lock Plane", 1255, 130, 60, 17),
        ])
        dlg = SurfaceFinishDialog(op, _Win())
        fold = SurfaceFinishFold(dlg, "Orientation", ("Lock Plane",))
        self.assertTrue(fold.expanded())
        op2 = _FakeOp([_Line("Orientation", 1255, 96, 80, 17),
                       _Line("Leader", 1255, 130, 44, 17)])
        dlg2 = SurfaceFinishDialog(op2, _Win())
        self.assertFalse(SurfaceFinishFold(dlg2, "Orientation", ("Lock Plane",)).expanded())

    def test_settings_row_uses_second_occurrence(self):
        op, dlg = _dialog()
        _ = dlg.settings_button.row()
        self.assertEqual(len([l for l in op.lines if l.text == "Settings"]), 2)

    def test_place_at_clicks_viewport(self):
        op, dlg = _dialog()
        dlg.place_at(900, 600)
        self.assertIn(("click", (900, 600)), op.calls)

    def test_open_returns_existing_window(self):
        op = _FakeOp(_lines())
        win = _Win()
        with mock.patch("nxoperator.surface_finish.windows", lambda: [win]):
            dlg = SurfaceFinishDialog.open(op)
        self.assertIs(dlg.window, win)

    def test_values_dict(self):
        _, dlg = _dialog()
        values = dlg.values()
        self.assertEqual(values["upper_text"], "Ra")
        self.assertEqual(values["lower_text"], "1.6")
        self.assertEqual(values["machining_tolerance"], 1.0)


if __name__ == "__main__":
    unittest.main()
