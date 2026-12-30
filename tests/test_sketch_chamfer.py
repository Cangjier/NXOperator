from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Rect:
    x, y, width, height = 1230, 0, 322, 351


class _Window:
    rect = _Rect()
    title = "Chamfer"
    class_name = ""
    process = "ugraf.exe"

    def focus(self, settle=0.25):
        return True


class _Line:
    def __init__(self, text, x, y, width=60, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.center = (x + width / 2, y + height / 2)


class _Shot:
    def __init__(self, pixels):
        self._pixels = pixels

    def pixel(self, x, y):
        return self._pixels.get((x, y), (255, 255, 255))


def _lines(method="Symmetric", count=0, distance="6"):
    rows = [
        _Line("Chamfer", 1252, 2),
        _Line("Curves to Chamfer", 1256, 31),
        _Line("Select Lines (%d)" % count, 1243, 64),
        _Line("Trim Input Curves", 1259, 95),
        _Line("Offsets", 1255, 128),
        _Line("Chamfer", 1242, 159),
        _Line(method, 1399, 159, 70),
        _Line("Distance", 1288, 186, 58),
        _Line(distance, 1401, 185, 14),
        _Line("mm", 1479, 190),
        _Line("Chamfer Location", 1256, 222),
        _Line("Specify Point", 1241, 255),
        _Line("Close", 1482, 316),
    ]
    if method == "Asymmetric":
        rows += [
            _Line("Distance 1", 1288, 186, 70),
            _Line(distance, 1400, 185, 14),
            _Line("Distance 2", 1288, 213, 70),
            _Line("4", 1400, 212, 14),
        ]
    elif method == "Offset and Angle":
        rows += [
            _Line("Offset and Angle", 1400, 158, 105),
            _Line("Angle", 1288, 213, 45),
            _Line("45", 1400, 212, 21),
        ]
    return rows


class _Op:
    def __init__(self, lines=None, pixels=None, menu_items=None):
        self.lines = lines if lines is not None else _lines()
        self.pixels = pixels or {}
        self.menu_items = menu_items or {}
        self.calls = []
        self.menu_open = False
        self._pending_text = ""

    def move(self, x, y):
        self.calls.append(("move", x, y))

    def wait(self, seconds):
        pass

    def focus(self):
        return _Window()

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def key(self, name, **kwargs):
        self.calls.append(("key", name))

    def type_text(self, text, **kwargs):
        self.calls.append(("type", text))
        self._pending_text = text

    def double_click(self, x, y):
        self.calls.append(("double", x, y))

    def click(self, x, y, **kwargs):
        self.calls.append(("click", x, y))
        # method combo click opens/closes the dropdown state
        if (x, y) in ((1230 + 260, 159),):
            self.menu_open = True
        if (x, y) == (1230 + 22, 101):
            key = (22, 101)
            current = self.pixels.get(key, (255, 255, 255))
            self.pixels[key] = ((255, 255, 255) if current[0] < 200
                                else (20, 20, 20))
        # global pixel for the check box: rewrite the sample to its relative point
        if self.pixels.get((22, 101)) == (20, 20, 20):
            self.pixels[(22, 101)] = (20, 20, 20)

    def screenshot(self, window=None):
        # _Check.checked samples offsets -7..7 around (18,95); provide dark pixels
        # only in the centre when the check box state is "checked".
        pixels = {}
        if self.pixels.get((22, 101), (255, 255, 255))[0] < 200:
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    pixels[(22 + dx, 101 + dy)] = (20, 20, 20)
        return _Shot(pixels)

    def ocr(self, region=None, **kwargs):
        lines = list(self.lines)
        if self.menu_open:
            for name, y in self.menu_items.get("method", []):
                lines.append(_Line(name, 1399, y, 75))
        return lines

    def find_window(self, *args, **kwargs):
        return _Window()


class SketchChamferTests(unittest.TestCase):
    def setUp(self):
        from nxoperator import sketch_chamfer as module

        self.module = module
        self._windows = module.windows
        module.windows = lambda: [_Window()]

    def tearDown(self):
        self.module.windows = self._windows

    def dialog(self, **kwargs):
        return self.module.SketchChamferDialog(_Op(**kwargs), _Window())

    def test_api_and_constants(self):
        from nxoperator import NXOperator
        from nxoperator.sketch_chamfer import (
            SKETCH_CHAMFER_FIELDS, SKETCH_CHAMFER_GEAR_ITEMS,
            SKETCH_CHAMFER_GROUPS, SKETCH_CHAMFER_METHODS,
            SKETCH_CHAMFER_PROMPTS,
        )

        self.assertTrue(callable(getattr(NXOperator, "open_sketch_chamfer", None)))
        self.assertEqual(SKETCH_CHAMFER_METHODS,
                         ("Symmetric", "Asymmetric", "Offset and Angle"))
        self.assertEqual(SKETCH_CHAMFER_FIELDS["Asymmetric"],
                         ("Distance 1", "Distance 2"))
        self.assertEqual(SKETCH_CHAMFER_FIELDS["Offset and Angle"],
                         ("Distance", "Angle"))
        self.assertEqual(len(SKETCH_CHAMFER_GROUPS), 3)
        self.assertIn("Save Favorite As...", SKETCH_CHAMFER_GEAR_ITEMS)
        self.assertIn("Select object to infer point", SKETCH_CHAMFER_PROMPTS)

    def test_select_count_and_method(self):
        dlg = self.dialog(lines=_lines(count=2, method="Asymmetric"))
        self.assertEqual(dlg.select_count(), 2)
        self.assertEqual(dlg.method(), "Asymmetric")
        self.assertEqual(dlg.fields(), ["Distance 1", "Distance 2"])

    def test_trim_checkbox_reads_pixels(self):
        dlg = self.dialog(pixels={(22, 101): (255, 255, 255)})
        self.assertFalse(dlg.trim.checked())
        dlg.trim.toggle()
        self.assertTrue(dlg.trim.checked())
        dlg.trim.set(False)
        self.assertFalse(dlg.trim.checked())

    def test_field_point_and_value(self):
        dlg = self.dialog()
        self.assertEqual(dlg.field("Distance").value(), 6.0)
        x, y = dlg.field("Distance").point()
        self.assertEqual((x, y), (1230 + 173, 195))

    def test_field_set_types_value_and_parks_focus(self):
        op = _Op()
        dlg = self.module.SketchChamferDialog(op, _Window())
        dlg.field("Distance").set(10)
        self.assertIn(("type", "10"), op.calls)
        self.assertIn(("chord", "enter"), op.calls)
        # focus is parked on the static "Chamfer" label
        self.assertEqual(op.calls[-1], ("click", 1230 + 32, 159))

    def test_set_method_opens_menu_and_clicks_item(self):
        op = _Op(menu_items={"method": [("Asymmetric", 210)]})
        dlg = self.module.SketchChamferDialog(op, _Window())
        dlg.set_method("Asymmetric")
        self.assertIn(("click", 1230 + 260, 159), op.calls)

    def test_location_mode_from_ocr(self):
        dlg = self.dialog()
        self.assertEqual(dlg.location.mode(), "Specify Point")

    def test_prompt_helpers(self):
        op = _Op()
        op.ocr = lambda region=None, **kw: [_Line("Select object to infer point", 0, 950)]
        dlg = self.module.SketchChamferDialog(op, _Window())
        self.assertTrue(dlg.at_location())
        self.assertFalse(dlg.at_first_line())

    def test_create_flow_commits_preview(self):
        # select count is 0 at first, then 1, then 2 and stays 2 until Enter
        state = {"count": 0, "clicks": 0}

        class Op(_Op):
            def ocr(self, region=None, **kw):
                if region and region[0] == 0:
                    return [_Line("Select object to infer point", 0, 950)]
                return _lines(count=state["count"])

            def click(self, x, y, **kw):
                super().click(x, y, **kw)
                if x < 1200:  # viewport pick
                    state["clicks"] += 1
                    state["count"] = min(2, state["clicks"])

            def chord(self, keys, **kw):
                super().chord(keys, **kw)
                if keys == "enter":
                    state["count"] = 0

        dlg = self.module.SketchChamferDialog(Op(), _Window())
        dlg.create((600, 300), (800, 300), (800, 300))
        self.assertEqual(state["count"], 0)
        self.assertIn(("chord", "enter"), dlg.op.calls)

    def test_reset_uses_gear_menu(self):
        class MenuWindow(_Window):
            title = "CONTEXT_MENU@@::NO_NAME"
            class_name = "CONTEXT_MENU@@::NO_NAME"

        op = _Op()
        op.ocr = lambda region=None, window=None, **kw: (
            [_Line("Reset", 1259, 173)] if window is not None else _lines())
        self.module.windows = lambda: [_Window(), MenuWindow()]
        dlg = self.module.SketchChamferDialog(op, _Window())
        menu = dlg.gear_menu()
        self.assertIn("Reset", menu.items)
        menu.choose("Reset")
        self.assertIn(("click", 1259 + 30, 173 + 9), op.calls)


if __name__ == "__main__":
    unittest.main()

