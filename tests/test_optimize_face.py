from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nxoperator.optimize_face as optimize_face_module  # noqa: E402
from nxoperator.optimize_face import (  # noqa: E402
    OPTIMIZE_FACE_DEFAULT_TOLERANCE,
    OPTIMIZE_FACE_RULES,
    OptimizeFaceCheck,
    OptimizeFaceColorDialog,
    OptimizeFaceDialog,
    OptimizeFaceHud,
    OptimizeFaceOptions,
    OptimizeFaceRuleMenu,
    OptimizeFaceValue,
    _canonical,
    _first_number,
)


class _Rect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title: str = "Optimize Face", x: int = 1230, y: int = 0,
                 w: int = 322, h: int = 417) -> None:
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
    def __init__(self, windows, screens=None):
        self._windows = list(windows)
        self.lines = {w.title: [] for w in windows}
        self.full = []
        self.pixels: dict[tuple[int, int], tuple[int, int, int]] = {}
        self.window_pixels: dict[str, dict[tuple[int, int], tuple[int, int, int]]] = {}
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
            return list(self.lines.get(window.title, []))
        return list(self.full)

    def click(self, x, y, **kwargs):
        self.calls.append(("click", round(x), round(y)))

    def double_click(self, x, y, **kwargs):
        self.calls.append(("double_click", round(x), round(y)))

    def chord(self, name, **kwargs):
        self.calls.append(("chord", name))

    def type_text(self, text, **kwargs):
        self.typed.append(text)
        self.calls.append(("type", text))

    def screenshot(self, *args, **kwargs):
        return _Shot(self.pixels)

    def search(self, query, **kwargs):
        return []


DLG_LINES = [
    _Line("Optimize Face", 1255, 3, 102, 19),
    _Line("Face", 1255, 31, 38, 18),
    _Line("X Select Face (2)", 1244, 65, 106, 19),
    _Line("Find Interesting Faces", 1326, 99, 131, 17),
    _Line("Settings", 1256, 137, 60, 18),
    _Line("Emphasize Faces and Edges", 1258, 166, 172, 18),
    _Line("High Interest", 1243, 189, 81, 18),
    _Line("Medium Interest", 1243, 212, 100, 16),
    _Line("Check Faces", 1260, 234, 77, 18),
    _Line("Clean Body before Optimize", 1259, 258, 171, 17),
    _Line("Body last cleaned: Unknown", 1244, 282, 168, 16),
    _Line("]Report", 1257, 304, 50, 17),
    _Line("Tolerance", 1242, 327, 63, 18),
    _Line("0.010 mm", 1455, 326, 82, 21),
    _Line("OK", 1344, 385, 25, 17),
    _Line("Apply", 1409, 383, 41, 22),
    _Line("Cancel", 1481, 384, 43, 17),
]


class OptimizeFaceConstants(unittest.TestCase):
    def test_rule_list_order(self):
        self.assertEqual(OPTIMIZE_FACE_RULES, (
            "Single Face", "Tangent Faces", "Feature Faces", "Body Faces",
            "Region Faces", "Boss or Pocket Faces", "Rib Faces", "Slot Faces",
        ))

    def test_default_tolerance(self):
        self.assertAlmostEqual(OPTIMIZE_FACE_DEFAULT_TOLERANCE, 0.01)

    def test_helper_canonical(self):
        self.assertEqual(_canonical("Tangent Faces", OPTIMIZE_FACE_RULES), "Tangent Faces")
        self.assertEqual(_canonical("Boss or Pocket Face", OPTIMIZE_FACE_RULES),
                         "Boss or Pocket Faces")
        self.assertIsNone(_canonical("Nonsense", OPTIMIZE_FACE_RULES))

    def test_helper_first_number(self):
        self.assertEqual(_first_number("0.010 mm"), 0.01)
        self.assertIsNone(_first_number("no digits"))


class OptimizeFaceDialogObjects(unittest.TestCase):
    def setUp(self):
        self.win = _Win()
        self.options_win = _Win("Options", 1230, 0, 322, 126)
        self.color_win = _Win("Object Color", 1230, 0, 322, 683)
        self.op = _FakeOp([self.win])
        self.op.lines["Optimize Face"] = list(DLG_LINES)
        optimize_face_module.windows = lambda: self.op._windows
        self.dialog = OptimizeFaceDialog(self.op, self.win)

    def test_line_lookup_and_count(self):
        self.assertEqual(self.dialog.face.count(), 2)
        self.assertIn("Select Face (2)", self.dialog.text())
        self.assertEqual(self.dialog.settings.tolerance.value(), 0.01)
        self.assertEqual(self.dialog.settings.body_last_cleaned(), "Unknown")

    def test_find_interesting_button(self):
        line = self.dialog.face.button_line()
        self.assertEqual(line.text, "Find Interesting Faces")
        self.dialog.find_interesting_faces()
        self.assertIn(("click", 1392, 108), self.op.calls)

    def test_checkboxes_default_pixels(self):
        # all unchecked by default in the fake screenshot
        self.assertFalse(self.dialog.settings.check_faces.checked())
        # paint a blue tick into the Emphasize check box region
        for y in (170, 172, 174, 176):
            self.op.pixels[(1250, y)] = (0, 120, 215)
        self.assertTrue(self.dialog.settings.emphasize_faces_and_edges.checked())

    def test_check_toggle_and_set_checked(self):
        for y in (238, 240, 242, 244):
            self.op.pixels[(1250, y)] = (0, 120, 215)
        self.assertTrue(self.dialog.settings.check_faces.checked())
        self.dialog.settings.check_faces.toggle()
        # fake op pixels unchanged, but the click must land at label.x - 2
        self.assertIn(("click", 1258, 243), self.op.calls)

    def test_tolerance_set_types_and_enters(self):
        self.dialog.settings.tolerance.set(0.05)
        self.assertIn(("double_click", 1496, 336), self.op.calls)
        self.assertIn(("chord", "ctrl+a"), self.op.calls)
        self.assertIn("0.05", self.op.typed)
        self.assertIn(("chord", "enter"), self.op.calls)

    def test_footer_enabled_pixel(self):
        # white background -> disabled
        self.assertFalse(self.dialog.footer.enabled("OK"))
        self.op.pixels[(1356, 393)] = (0, 121, 147)
        self.assertTrue(self.dialog.footer.enabled("OK"))

    def test_swatch_color_and_center(self):
        self.op.pixels[(1491, 198)] = (255, 0, 0)
        self.assertEqual(self.dialog.settings.color_rgb("High Interest"), (255, 0, 0))
        self.assertEqual(self.dialog.settings.swatch_center("Medium Interest"), (1491, 220))

    def test_alert_text_and_dismiss(self):
        alert = _Win("Input Validation", 700, 470, 430, 120)
        self.op._windows.append(alert)
        self.op.lines["Input Validation"] = [
            _Line("Input Validation", 720, 482, 150, 18),
            _Line("Tolerance:", 730, 505, 70, 18),
            _Line("OK", 905, 548, 30, 18),
        ]
        self.assertIn("Tolerance:", self.dialog.alert_text())
        self.assertTrue(self.dialog.dismiss_alert())
        self.assertIn(("click", 920, 557), self.op.calls)


class OptimizeFaceMenus(unittest.TestCase):
    def setUp(self):
        self.win = _Win()
        self.options_win = _Win("Options", 1230, 0, 322, 126)
        self.color_win = _Win("Object Color", 1230, 0, 322, 683)
        self.op = _FakeOp([self.win])
        self.op.lines["Optimize Face"] = list(DLG_LINES)
        optimize_face_module.windows = lambda: self.op._windows
        self.dialog = OptimizeFaceDialog(self.op, self.win)

    def test_rule_menu_choose(self):
        class _Caret:
            center = (1125, 232)
        self.op.full = [_Line("Single Face", 977, 222, 69, 21)]
        entries = [(name, _Line(name, 980, 250 + i * 22, 150, 18))
                   for i, name in enumerate(OPTIMIZE_FACE_RULES)]
        menu = OptimizeFaceRuleMenu(self.dialog.hud, entries)
        self.assertEqual(menu.items[0], "Single Face")
        self.assertEqual(menu.choose("Slot Faces"), "Slot Faces")
        self.assertEqual(self.op.calls[-1][0], "click")
        with self.assertRaises(ValueError):
            menu.choose("Bogus")

    def test_options_tangent_angle(self):
        self.op._windows.append(self.options_win)
        self.op.lines["Options"] = [
            _Line("Options", 1255, 3, 60, 19),
            _Line("Chain Between", 1263, 34, 96, 18),
            _Line("Tangent Angle (Degrees)", 1258, 58, 170, 18),
            _Line("0.5000", 1447, 53, 62, 21),
            _Line("Close", 1470, 89, 45, 18),
        ]
        options = OptimizeFaceOptions(self.op, self.options_win)
        self.assertEqual(options.tangent_angle(), 0.5)
        options.set_tangent_angle(0.25)
        self.assertIn("0.25", self.op.typed)
        self.assertFalse(options.chain_between_checked())
        self.assertTrue(options.exists())

    def test_color_dialog_select_rgb_and_ok(self):
        self.op._windows.append(self.color_win)
        self.op.lines["Object Color"] = [
            _Line("Object Color", 1255, 3, 80, 19),
            _Line("Palette", 1255, 34, 50, 18),
            _Line("Find", 1256, 62, 30, 18),
            _Line("Subsets", 1379, 62, 50, 18),
            _Line("All (By Color)", 1443, 64, 90, 18),
            _Line("Inherit", 1255, 555, 45, 18),
            _Line("Select Object", 1256, 590, 90, 18),
            _Line("OK", 1420, 651, 25, 17),
            _Line("Cancel", 1490, 651, 40, 17),
        ]
        options = OptimizeFaceColorDialog(self.op, self.color_win)
        # one green palette swatch
        for dx in (-3, 0, 3):
            for dy in (-3, 0, 3):
                self.op.pixels[(1300 + dx, 200 + dy)] = (0, 255, 0)
        point = options.select_rgb((0, 255, 0), tolerance=20)
        self.assertEqual(point, (1300, 200))
        options.ok()
        self.assertEqual(self.op.calls[-1][0], "click")


if __name__ == "__main__":
    unittest.main()
