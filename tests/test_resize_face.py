from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Rect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title: str = "Resize Face", x: int = 1230, y: int = 0,
                 w: int = 322, h: int = 468) -> None:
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


class _FakeOp:
    def __init__(self, lines, full=None, popups=None):
        self.win = _Win()
        self.lines = list(lines)
        self.full = list(full if full is not None else lines)
        self.popups = list(popups or [])
        self.calls: list[tuple] = []
        self.typed: list[str] = []

    def find_window(self, title=None, *, exact=True, timeout=2.0, **kwargs):
        if title == self.win.title:
            return self.win
        raise LookupError("no window matched: %r" % (title,))

    def focus(self):
        return self.win

    def wait(self, *_a, **_k):
        return None

    def ocr(self, *, window=None, full_screen=False, region=None, **kwargs):
        if window is not None:
            return list(self.lines)
        if self.popups:
            return self.popups.pop(0)
        return list(self.full)

    def click(self, x, y, **kwargs):
        self.calls.append(("click", round(x), round(y)))

    def double_click(self, x, y, **kwargs):
        self.calls.append(("double_click", round(x), round(y)))

    def move(self, x, y):
        return (x, y)

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def key(self, name, **kwargs):
        self.calls.append(("key", name))

    def type_text(self, text, **kwargs):
        self.typed.append(text)
        self.calls.append(("type", text))


WINDOW_LINES = [
    _Line("Resize Face", 1259, 5, 100, 18),
    _Line("Face", 1274, 34, 40, 18),
    _Line("Select Face (1)", 1290, 66, 130, 18),
    _Line("Face", 1274, 34, 40, 18),
    _Line("Results", 1279, 108, 50, 18),
    _Line("Settings", 1335, 109, 55, 18),
    _Line("Reference", 1403, 109, 65, 18),
    _Line("Found", 1270, 138, 40, 18),
    _Line("Size", 1272, 325, 40, 18),
    _Line("Diameter", 1271, 356, 60, 18),
    _Line("30", 1407, 355, 20, 18),
    _Line("mm", 1493, 357, 24, 18),
    _Line("Show Result", 1481, 393, 90, 18),
    _Line("OK", 1356, 444, 26, 18),
    _Line("Apply", 1429, 445, 40, 18),
    _Line("Cancel", 1500, 444, 44, 18),
]
HUD = [_Line("Single Face", 1011, 232, 72, 18)]
RULE_POPUP = [_Line("Single Face", 1011, 257, 72, 18), _Line("Single Face", 1050, 232, 72, 18)]


class ResizeFaceObjectTests(unittest.TestCase):
    def test_open_resize_face_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_resize_face", None)))

    def test_observed_constants(self) -> None:
        from nxoperator.resize_face import (
            RESIZE_FACE_DIALOG_OPTIONS,
            RESIZE_FACE_ERRORS,
            RESIZE_FACE_FACE_FINDER_CRITERIA,
            RESIZE_FACE_FOOTER,
            RESIZE_FACE_GEAR_ITEMS,
            RESIZE_FACE_HUD_OPTIONS,
            RESIZE_FACE_REFERENCES,
            RESIZE_FACE_RULES,
            RESIZE_FACE_TABS,
            RESIZE_FACE_TITLE,
            RESIZE_FACE_VALUE_MENU,
        )

        self.assertEqual(RESIZE_FACE_TITLE, "Resize Face")
        self.assertEqual(RESIZE_FACE_RULES, ("Single Face",))
        self.assertEqual(RESIZE_FACE_TABS, ("Results", "Settings", "Reference"))
        self.assertEqual(RESIZE_FACE_FACE_FINDER_CRITERIA,
                         ("Select Equal Radius", "Select Symmetric"))
        self.assertEqual(RESIZE_FACE_REFERENCES[0], "Absolute - Work Part")
        self.assertIn("New CSYS", RESIZE_FACE_REFERENCES)
        self.assertEqual(RESIZE_FACE_DIALOG_OPTIONS,
                         ("Resize Face (Less)", "Resize Face (More)"))
        self.assertIn("Collapse Dialog", RESIZE_FACE_GEAR_ITEMS)
        self.assertIn("Reset", RESIZE_FACE_GEAR_ITEMS)
        self.assertNotIn("Dialog Options", RESIZE_FACE_GEAR_ITEMS)
        self.assertEqual(RESIZE_FACE_FOOTER, ("OK", "Apply", "Cancel"))
        self.assertEqual(RESIZE_FACE_HUD_OPTIONS,
                         ("Chain Between", "Tangent Angle (Degrees)", "Close"))
        self.assertIn("Formula...", RESIZE_FACE_VALUE_MENU)
        self.assertIn("Make Constant", RESIZE_FACE_VALUE_MENU)
        self.assertIn("A face does not intersect properly and its edges cannot adapt.",
                      RESIZE_FACE_ERRORS)

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ResizeFaceDialog,
            ResizeFaceDialogOptions,
            ResizeFaceDiameter,
            ResizeFaceFaceFinder,
            ResizeFaceFavoriteDialog,
            ResizeFaceHud,
            ResizeFaceOptions,
            ResizeFaceSelection,
        )

    def test_dialog_reads_face_count_diameter_and_rule(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD)
        dlg = ResizeFaceDialog(op, op.win)
        self.assertEqual(dlg.face_count(), 1)
        self.assertEqual(dlg.diameter.value(), 30.0)
        self.assertEqual(dlg.hud.rule(), "Single Face")
        self.assertIn("Select Face (1)", dlg.text())
        self.assertTrue(dlg.footer is not None)

    def test_default_dialog_reads_zero_and_no_rule(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        lines = list(WINDOW_LINES)
        lines[2] = _Line("Select Face (0)", 1290, 66, 130, 18)
        lines[10] = _Line("0", 1407, 355, 20, 18)
        op = _FakeOp(lines, full=[])
        dlg = ResizeFaceDialog(op, op.win)
        self.assertEqual(dlg.face_count(), 0)
        self.assertEqual(dlg.diameter.value(), 0.0)
        self.assertIsNone(dlg.hud.rule())
        self.assertFalse(dlg.hud.visible())

    def test_set_diameter_types_into_the_value_cell(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD)
        dlg = ResizeFaceDialog(op, op.win)
        dlg.diameter.set(40)
        self.assertEqual(op.typed, ["40"])
        self.assertIn(("double_click", 1417, 364), op.calls)
        self.assertIn(("chord", "home"), op.calls)
        self.assertIn(("chord", "shift+end"), op.calls)
        self.assertIn(("chord", "delete"), op.calls)
        self.assertIn(("chord", "enter"), op.calls)

    def test_rule_menu_lists_single_face_and_rejects_unknown(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD, popups=[HUD, RULE_POPUP])
        dlg = ResizeFaceDialog(op, op.win)
        self.assertEqual(dlg.hud.open_rule_menu(), ["Single Face"])
        op2 = _FakeOp(WINDOW_LINES, full=HUD)
        dlg2 = ResizeFaceDialog(op2, op2.win)
        with self.assertRaises(ValueError):
            dlg2.hud.set_rule("Tangent Faces")

    def test_set_rule_clicks_only_single_face_entry(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD, popups=[HUD, RULE_POPUP])
        dlg = ResizeFaceDialog(op, op.win)
        self.assertEqual(dlg.hud.set_rule("Single Face"), "Single Face")
        clicks = [c for c in op.calls if c[0] == "click"]
        self.assertIn(("click", 1047, 241), clicks)
        self.assertIn(("click", 1047, 266), clicks)

    def test_value_menu_items(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        menu_lines = [
            _Line("Measure...", 1573, 384, 70, 18),
            _Line("= Formula...", 1565, 408, 80, 18),
            _Line("f(x) Function...", 1563, 432, 100, 18),
            _Line("Extended Text...", 1576, 455, 100, 18),
            _Line("Reference", 1573, 480, 70, 18),
            _Line("0.0000[mm]", 1576, 513, 80, 18),
            _Line("100.0000[mm]", 1582, 537, 90, 18),
            _Line("60.0000[mm]", 1580, 560, 80, 18),
            _Line("40.0000[mm]", 1580, 584, 80, 18),
            _Line("Make Constant", 1586, 617, 100, 18),
        ]
        op = _FakeOp(WINDOW_LINES, popups=[menu_lines])
        dlg = ResizeFaceDialog(op, op.win)
        items = dlg.diameter.value_menu()
        self.assertIn("Measure...", items)
        self.assertIn("= Formula...", items)
        self.assertIn("Make Constant", items)
        self.assertIn(("click", 1527, 365), [c for c in op.calls if c[0] == "click"])

    def test_gear_menu_items_and_reset(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        gear = [
            _Line("Resize Face (Less)", 1290, 34, 150, 18),
            _Line("Resize Face (More)", 1290, 58, 150, 18),
            _Line("Save Favorite", 1290, 91, 110, 18),
            _Line("Save Favorite As...", 1290, 115, 150, 18),
            _Line("Collapse Dialog", 1290, 149, 120, 18),
            _Line("Reset", 1277, 181, 50, 18),
            _Line("Help", 1274, 205, 40, 18),
        ]
        op = _FakeOp(WINDOW_LINES, popups=[gear, gear])
        dlg = ResizeFaceDialog(op, op.win)
        self.assertIn("Collapse Dialog", dlg.dialog_options.items())
        dlg.dialog_options.reset()
        clicks = [c for c in op.calls if c[0] == "click"]
        self.assertTrue(any(c == ("click", 1302, 190) for c in clicks), clicks)

    def test_collapsed_state_reads_title_bar_height(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD)
        op.win.rect.height = 24
        dlg = ResizeFaceDialog(op, op.win)
        self.assertTrue(dlg.dialog_options.collapsed())

    def test_face_finder_tab_and_reference(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        ref_lines = [
            _Line("Resize Face", 1259, 5, 100, 18),
            _Line("Face", 1274, 34, 40, 18),
            _Line("Select Face (1)", 1290, 66, 130, 18),
            _Line("Results", 1279, 108, 50, 18),
            _Line("Settings", 1335, 109, 55, 18),
            _Line("Reference", 1403, 109, 65, 18),
            _Line("Reference", 1281, 140, 60, 18),
            _Line("Absolute - Work Pa", 1455, 140, 110, 18),
            _Line("Size", 1272, 325, 40, 18),
            _Line("Diameter", 1271, 356, 60, 18),
            _Line("30", 1407, 355, 20, 18),
        ]
        op = _FakeOp(ref_lines, full=HUD)
        dlg = ResizeFaceDialog(op, op.win)
        self.assertEqual(dlg.face_finder.reference(), "Absolute - Work Part")
        self.assertEqual(dlg.face_finder.select_tab("Reference"), "Reference")
        self.assertEqual(dlg.face_finder.tab(), "Reference")

    def test_reference_menu_lists_four_entries(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        popup = [
            _Line("Absolute - Work Part", 1456, 163, 110, 18),
            _Line("Absolute - Displayed Part", 1469, 182, 130, 18),
            _Line("WCS - Displayed Part", 1457, 201, 110, 18),
            _Line("New CSYS", 1424, 220, 60, 18),
        ]
        ref_lines = [line for line in WINDOW_LINES
                     if line.text not in ("Found", "Results", "Settings", "Reference")]
        ref_lines += [
            _Line("Results", 1279, 108, 50, 18),
            _Line("Settings", 1335, 109, 55, 18),
            _Line("Reference", 1403, 109, 65, 18),
            _Line("Reference", 1281, 140, 60, 18),
            _Line("Absolute - Work Pa", 1455, 140, 110, 18),
        ]
        op = _FakeOp(ref_lines, popups=[popup])
        dlg = ResizeFaceDialog(op, op.win)
        self.assertEqual(dlg.face_finder.open_reference_menu(),
                         ["Absolute - Work Part", "Absolute - Displayed Part",
                          "WCS - Displayed Part", "New CSYS"])

    def test_settings_tab_validation(self) -> None:
        from nxoperator.resize_face import ResizeFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD)
        dlg = ResizeFaceDialog(op, op.win)
        with self.assertRaises(ValueError):
            dlg.face_finder.set_criterion("Select Coplanar", True)
        with self.assertRaises(ValueError):
            dlg.face_finder.select_tab("Nope")


if __name__ == "__main__":
    unittest.main()
