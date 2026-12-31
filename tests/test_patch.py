from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nxoperator.patch as patch_module  # noqa: E402
from nxoperator.patch import (  # noqa: E402
    PATCH_ALERT_TITLE,
    PATCH_DEFAULT_TOLERANCE,
    PATCH_DIALOG_OPTIONS,
    PATCH_ERRORS,
    PATCH_GEAR_ITEMS,
    PATCH_SETTINGS_ITEMS,
    PATCH_TITLE,
    PatchCheck,
    PatchDialog,
    PatchDialogOptions,
    PatchFaceFold,
    PatchFooter,
    PatchMenu,
    PatchSelection,
    PatchSettings,
    PatchTargetRegion,
    PatchValue,
    _compact,
    _first_number,
    _key,
    _row_count,
)


class _Rect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title: str = "Patch", x: int = 1230, y: int = 0,
                 w: int = 322, h: int = 445) -> None:
        self.title, self.process = title, "ugraf.exe"
        self.rect = _Rect(x, y, w, h)

    def focus(self) -> bool:
        return True


class _Line:
    def __init__(self, text: str, x: int, y: int, width: int = 100,
                 height: int = 18) -> None:
        self.text, self.x, self.y = text, x, y
        self.width, self.height = width, height

    @property
    def center(self) -> tuple[float, float]:
        return (self.x + self.width / 2, self.y + self.height / 2)


class _Shot:
    def __init__(self, pixels: dict[tuple[int, int], tuple[int, int, int]]):
        self.rect = _Rect(0, 0, 1832, 1026)
        self._pixels = pixels

    def pixel(self, x: int, y: int):
        return self._pixels.get((int(x), int(y)), (243, 243, 240))


class _FakeOp:
    def __init__(self, windows):
        self._windows = list(windows)
        self.lines = {w.title: [] for w in windows}
        self.by_id: dict[int, list] = {}
        self.full = []
        self.pixels: dict[tuple[int, int], tuple[int, int, int]] = {}
        self.calls: list[tuple] = []
        self.typed: list[str] = []

    def find_window(self, title=None, *, exact=True, timeout=2.0, **kwargs):
        for w in self._windows:
            if w.title == title or (not exact and title and title in w.title):
                return w
        raise LookupError("no window %r" % title)

    def wait_for_window(self, title, *, exact=True, timeout=2.0, **kwargs):
        return self.find_window(title, exact=exact, timeout=timeout)

    def focus(self):
        return self._windows[-1] if self._windows else None

    def wait(self, *_a, **_k):
        return None

    def ocr(self, *, window=None, full_screen=False, region=None, **kwargs):
        if window is not None:
            if id(window) in self.by_id:
                return list(self.by_id[id(window)])
            return list(self.lines.get(window.title, []))
        return list(self.full)

    def click(self, x, y, **kwargs):
        self.calls.append(("click", round(x), round(y), kwargs.get("button", "left")))

    def double_click(self, x, y, **kwargs):
        self.calls.append(("double_click", round(x), round(y)))

    def modified_click(self, x, y, modifiers=("shift",), **kwargs):
        self.calls.append(("modified_click", round(x), round(y), tuple(modifiers)))

    def chord(self, name, **kwargs):
        self.calls.append(("chord", name))

    def key(self, name, **kwargs):
        self.calls.append(("key", name))

    def move(self, x, y, **kwargs):
        self.calls.append(("move", round(x), round(y)))

    def type_text(self, text, **kwargs):
        self.typed.append(text)
        self.calls.append(("type", text))

    def screenshot(self, *args, **kwargs):
        return _Shot(self.pixels)

    def search(self, query, **kwargs):
        return []


DLG_LINES = [
    _Line("Patch", 1277, 3, 50, 18),
    _Line("Target", 1255, 32, 45, 18),
    _Line("* Select Body (1)", 1244, 65, 120, 19),
    _Line("Tool", 1255, 105, 30, 18),
    _Line("* Select Sheet Body (1)", 1244, 140, 150, 19),
    _Line("Target Region to Remove", 1244, 180, 190, 18),
    _Line("Reverse Direction", 1250, 209, 120, 18),
    _Line("X", 1510, 203, 31, 31),
    _Line("Tool Direction Face", 1244, 245, 140, 18),
    _Line("Settings", 1255, 273, 55, 18),
    _Line("Make Hole in Solid Target", 1262, 301, 178, 19),
    _Line("Tolerance", 1242, 326, 63, 18),
    _Line("0.010 mm", 1450, 325, 80, 21),
    _Line("Show Result", 1444, 361, 75, 17),
    _Line("OK", 1344, 413, 25, 17),
    _Line("Apply", 1409, 413, 41, 22),
    _Line("Cancel", 1481, 412, 43, 17),
]


class PatchConstants(unittest.TestCase):
    def test_title_and_defaults(self):
        self.assertEqual(PATCH_TITLE, "Patch")
        self.assertAlmostEqual(PATCH_DEFAULT_TOLERANCE, 0.01)
        self.assertEqual(PATCH_SETTINGS_ITEMS, ("Make Hole in Solid Target", "Tolerance"))
        self.assertEqual(PATCH_DIALOG_OPTIONS, ("Patch (Less)", "Patch (More)"))
        self.assertEqual(PATCH_ALERT_TITLE, "Input Validation")
        self.assertIn("closed loop", PATCH_ERRORS[0])

    def test_gear_items(self):
        for name in ("Patch (Less)", "Patch (More)", "Dialog Options",
                     "Hide Collapsed Groups", "Save Favorite",
                     "Save Favorite As...", "Collapse Dialog", "Reset", "Help (F1)"):
            self.assertIn(name, PATCH_GEAR_ITEMS)

    def test_helpers(self):
        self.assertEqual(_compact("Select Facé Face"), "selectfacface")
        self.assertEqual(_key(" Reverse Direction "), "reversedirection")
        self.assertEqual(_row_count("Select Body (2)"), 2)
        self.assertEqual(_row_count("Select Face(1)"), 1)
        self.assertEqual(_row_count("Select Body (O)"), 0)
        self.assertEqual(_first_number("0.010 mm"), 0.01)
        self.assertIsNone(_first_number("abc"))


class PatchDialogObjects(unittest.TestCase):
    def setUp(self):
        self.win = _Win()
        self.op = _FakeOp([self.win])
        self.op.lines["Patch"] = list(DLG_LINES)
        patch_module.windows = lambda: self.op._windows
        self.dialog = PatchDialog(self.op, self.win)

    def tearDown(self):
        patch_module.windows = patch_module.Windows_lookup if hasattr(patch_module, "Windows_lookup") else patch_module.windows

    def test_line_lookup_and_counts(self):
        self.assertEqual(self.dialog.target.count(), 1)
        self.assertEqual(self.dialog.tool.count(), 1)
        self.assertIn("Select Sheet Body (1)", self.dialog.text())
        self.assertEqual(self.dialog.settings.tolerance.value(), 0.01)
        self.assertEqual(self.dialog.tolerance(), 0.01)

    def test_rotated_ocr_for_select_face(self):
        self.op.lines["Patch"].append(_Line("√ Select Facé Face (1)", 1244, 275, 130, 19))
        row = PatchSelection(self.dialog, "Select Face")
        self.assertEqual(row.count(), 1)
        self.assertTrue(PatchFaceFold(self.dialog).expanded())

    def test_target_select_at_activates_row_then_clicks(self):
        n = self.dialog.target.select_at(900, 800)
        self.assertEqual(n, 1)
        self.assertIn(("click", 1304, 74, "left"), self.op.calls)
        self.assertIn(("click", 900, 800, "left"), self.op.calls)

    def test_deselect_invariants(self):
        self.dialog.target.deselect_at(900, 800)
        self.assertIn(("modified_click", 900, 800, ("shift",)), self.op.calls)

    def test_reverse_enabled_and_click(self):
        # disabled background -> False
        self.assertFalse(self.dialog.region.reverse_enabled())
        # teal enabled text pixels
        for _dx in range(0, 9, 2):
            for _dy in range(0, 9):
                self.op.pixels[(1260 + _dx, 214 + _dy)] = (0, 121, 147)
        self.assertTrue(self.dialog.region.reverse_enabled())
        self.dialog.region.reverse()
        self.assertIn(("click", 1310, 218, "left"), self.op.calls)
        self.assertEqual(self.dialog.region.clear_line().text, "X")

    def test_checkbox_default_and_toggle(self):
        self.assertFalse(self.dialog.settings.make_hole.checked())
        for y in (303, 305, 307, 309):
            self.op.pixels[(1252, y)] = (0, 120, 215)
        self.assertTrue(self.dialog.settings.make_hole.checked())
        self.dialog.settings.make_hole.toggle()
        self.assertIn(("click", 1260, 310, "left"), self.op.calls)

    def test_checkbox_set_checked_uses_pixel_state(self):
        for y in (303, 305, 307, 309):
            self.op.pixels[(1252, y)] = (0, 120, 215)
        self.assertTrue(self.dialog.set_make_hole(True))
        self.dialog.set_make_hole(False)

    def test_value_set_types_and_enter(self):
        self.dialog.set_tolerance(0.02)
        self.assertIn(("double_click", 1490, 335), self.op.calls)
        self.assertIn(("chord", "ctrl+a"), self.op.calls)
        self.assertIn("0.02", self.op.typed)
        self.assertIn(("chord", "enter"), self.op.calls)

    def test_value_text_ocr_variant(self):
        self.op.lines["Patch"] = [l for l in self.op.lines["Patch"] if "mm" not in l.text]
        self.op.lines["Patch"].append(_Line("0.02", 1453, 325, 60, 21))
        value = PatchValue(self.dialog, "Tolerance")
        self.assertEqual(value.value(), 0.02)

    def test_footer_enabled_pixel(self):
        self.assertFalse(self.dialog.footer.enabled("OK"))
        self.op.pixels[(1356, 421)] = (0, 121, 147)
        self.assertTrue(self.dialog.footer.enabled("OK"))
        self.dialog.footer.apply()
        self.assertIn(("click", 1430, 424, "left"), self.op.calls)

    def test_show_result_button(self):
        self.dialog.settings.show_result()
        self.assertIn(("click", 1482, 370, "left"), self.op.calls)

    def test_settings_collapse_and_expand(self):
        self.assertTrue(self.dialog.settings.expanded())
        header = self.dialog.settings.header_line()
        self.assertEqual(header.text, "Settings")
        self.dialog.settings.collapse()
        # fake op lines unchanged so still expanded; the header click must land
        self.assertIn(("click", 1282, 282, "left"), self.op.calls)

    def test_alert_text_and_dismiss(self):
        alert = _Win("Patch", 652, 432, 528, 115)
        self.op._windows.append(alert)
        self.op.by_id[id(alert)] = [
            _Line("Patch", 677, 440, 50, 18),
            _Line("Tool sheet edges are not close to target body or do not form a closed loop.",
                  680, 480, 460, 18),
            _Line("OK", 903, 515, 30, 18),
        ]
        self.assertIn("closed loop", self.dialog.alert_text() or "")
        self.assertTrue(self.dialog.dismiss_alert())
        self.assertIn(("click", 918, 524, "left"), self.op.calls)

    def test_input_validation_alert(self):
        alert = _Win("Input Validation", 764, 431, 305, 116)
        self.op._windows.append(alert)
        self.op.lines["Input Validation"] = [
            _Line("Input Validation", 780, 441, 120, 18),
            _Line("Incorrect entry ('abc')", 780, 470, 200, 18),
            _Line("OK", 890, 512, 30, 18),
        ]
        self.assertIn("Input Validation", self.dialog.alert_text() or "")
        self.assertTrue(self.dialog.dismiss_alert())

    def test_status_text_bottom_line(self):
        self.op.full = [_Line("Select body to patch", 30, 968, 150, 18),
                        _Line("Patch", 1277, 3, 50, 18)]
        self.assertIn("Select body to patch", self.dialog.status_text())


class PatchMenuTests(unittest.TestCase):
    def setUp(self):
        self.win = _Win()
        self.op = _FakeOp([self.win])
        self.op.lines["Patch"] = list(DLG_LINES)
        self.op.full = [
            _Line("Patch (Less)", 1260, 42, 120, 18),
            _Line("Dialog Options", 1250, 66, 150, 18),
            _Line("Collapse Dialog", 1250, 162, 140, 18),
            _Line("Reset", 1250, 186, 60, 18),
        ]
        patch_module.windows = lambda: self.op._windows
        self.dialog = PatchDialog(self.op, self.win)

    def test_menu_items_and_choose(self):
        entries = [(name, _Line(name, 1250, 40 + i * 24, 180, 18))
                   for i, name in enumerate(PATCH_GEAR_ITEMS)
                   if name != "Dialog Options"]
        menu = PatchMenu(self.dialog, entries)
        self.assertEqual(menu.items[0], "Patch (Less)")
        self.assertEqual(menu.choose("Reset"), "Reset")
        self.assertEqual(self.op.calls[-1][0], "click")

    def test_gear_menu_ocr(self):
        self.op.full = [
            _Line("Patch (Less)", 1260, 42, 120, 18),
            _Line("Dialog Options", 1250, 66, 150, 18),
            _Line("Hide Collapsed Groups", 1250, 90, 180, 18),
            _Line("Save Favorite", 1250, 114, 120, 18),
            _Line("Save Favorite As...", 1250, 138, 160, 18),
            _Line("Collapse Dialog", 1250, 162, 140, 18),
            _Line("Reset", 1250, 186, 60, 18),
            _Line("Help", 1250, 210, 50, 18),
        ]
        items = self.dialog.dialog_options.items()
        for name in ("Patch (Less)", "Dialog Options", "Hide Collapsed Groups",
                     "Save Favorite", "Save Favorite As...", "Collapse Dialog",
                     "Reset", "Help (F1)"):
            self.assertIn(name, items)

    def test_style_submenu(self):
        self.op.full = [
            _Line("Patch (Less)", 1260, 42, 120, 18),
            _Line("Dialog Options", 1250, 66, 150, 18),
            _Line("Reset", 1250, 186, 60, 18),
        ]
        self.assertEqual(self.dialog.dialog_options.style(), "More")
        self.assertEqual(self.dialog.dialog_options.set_style("Less"), "less")

    def test_reset_click(self):
        self.dialog.dialog_options.reset()
        self.assertTrue(any(c[0] == "click" for c in self.op.calls))

    def test_collapse_and_expand(self):
        self.dialog.dialog_options.collapse()
        self.op.calls.clear()
        self.op._windows[0] = _Win("Patch", 1230, 0, 322, 24)
        self.op.lines["Patch"] = [_Line("Patch", 1277, 3, 50, 18)]
        self.dialog.window = self.op._windows[0]
        self.dialog.dialog_options.expand()
        self.assertIn(("double_click", 1300, 12), self.op.calls)


if __name__ == "__main__":
    unittest.main()
