from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Rect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title: str = "Offset Face", x: int = 1230, y: int = 0,
                 w: int = 322, h: int = 257) -> None:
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

    # --- dialog lookup
    def find_window(self, title=None, *, exact=True, timeout=2.0, **kwargs):
        if title == self.win.title:
            return self.win
        raise LookupError("no window matched: %r" % (title,))

    def focus(self):
        return self.win

    def wait(self, *_a, **_k):
        return None

    # --- OCR
    def ocr(self, *, window=None, full_screen=False, region=None, **kwargs):
        if window is not None:
            return list(self.lines)
        if self.popups:
            return self.popups.pop(0)
        return list(self.full)

    # --- input primitives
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
    _Line("Offset Face", 1259, 5, 100, 18),
    _Line("Face to Offset", 1275, 34, 110, 18),
    _Line("Select Face (1)", 1290, 66, 130, 18),
    _Line("Offset", 1260, 106, 60, 18),
    _Line("Offset", 1262, 136, 60, 18),
    _Line("15", 1405, 136, 20, 18),
    _Line("mm", 1480, 136, 24, 18),
    _Line("Preview", 1270, 175, 70, 18),
    _Line("Show Result", 1470, 175, 100, 18),
    _Line("OK", 1345, 226, 30, 18),
    _Line("Apply", 1415, 226, 44, 18),
    _Line("Cancel", 1490, 226, 50, 18),
]
HUD = [_Line("Tangent Faces", 978, 225, 90, 18)]
RULE_POPUP = [
    _Line("Single Face", 990, 250, 100, 20),
    _Line("Tangent Faces", 990, 273, 110, 20),
    _Line("Adjacent Faces", 990, 296, 110, 20),
    _Line("Face and Adjacent Faces", 990, 319, 170, 20),
    _Line("Feature Faces", 990, 342, 110, 20),
    _Line("Body Faces", 990, 365, 100, 20),
    _Line("Region Faces", 990, 388, 110, 20),
    _Line("Tangent Region Faces", 990, 411, 150, 20),
]


class OffsetFaceObjectTests(unittest.TestCase):
    def test_open_offset_face_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_offset_face", None)))

    def test_observed_constants(self) -> None:
        from nxoperator.offset_face import (
            OFFSET_FACE_DEFAULT,
            OFFSET_FACE_DIALOG_OPTIONS,
            OFFSET_FACE_FOOTER,
            OFFSET_FACE_GEAR_ITEMS,
            OFFSET_FACE_HUD_OPTIONS,
            OFFSET_FACE_RULES,
            OFFSET_FACE_TITLE,
            OFFSET_FACE_VALUE_MENU,
        )

        self.assertEqual(OFFSET_FACE_TITLE, "Offset Face")
        self.assertEqual(len(OFFSET_FACE_RULES), 8)
        self.assertEqual(OFFSET_FACE_RULES[0], "Single Face")
        self.assertEqual(OFFSET_FACE_RULES[1], "Tangent Faces")
        self.assertEqual(OFFSET_FACE_RULES[-1], "Tangent Region Faces")
        self.assertIn("Face and Adjacent Faces", OFFSET_FACE_RULES)
        self.assertEqual(OFFSET_FACE_DIALOG_OPTIONS,
                         ("Offset Face (Less)", "Offset Face (More)"))
        self.assertIn("Collapse Dialog", OFFSET_FACE_GEAR_ITEMS)
        self.assertIn("Reset", OFFSET_FACE_GEAR_ITEMS)
        self.assertEqual(OFFSET_FACE_FOOTER, ("OK", "Apply", "Cancel"))
        self.assertEqual(OFFSET_FACE_HUD_OPTIONS,
                         ("Chain Between", "Tangent Angle (Degrees)", "Close"))
        self.assertIn("Formula...", OFFSET_FACE_VALUE_MENU)
        self.assertIn("Make Constant", OFFSET_FACE_VALUE_MENU)
        self.assertEqual(OFFSET_FACE_DEFAULT["offset"], 10.0)
        self.assertTrue(OFFSET_FACE_DEFAULT["preview"])

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            OffsetFaceDialog,
            OffsetFaceDialogOptions,
            OffsetFaceFace,
            OffsetFaceHud,
            OffsetFaceHudOptions,
            OffsetFaceOffset,
            OffsetFaceValue,
        )

    def test_dialog_reads_face_count_value_and_rule(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD)
        dlg = OffsetFaceDialog(op, op.win)
        self.assertEqual(dlg.face_count(), 1)
        self.assertEqual(dlg.offset_value(), 15.0)
        self.assertEqual(dlg.rule(), "Tangent Faces")
        self.assertIn("Select Face (1)", dlg.text())
        self.assertTrue(dlg.preview.exists())

    def test_default_dialog_reads_zero_and_ten(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        lines = [line for line in WINDOW_LINES]
        lines[2] = _Line("Select Face (0)", 1290, 66, 130, 18)
        lines[5] = _Line("10", 1405, 136, 20, 18)
        op = _FakeOp(lines, full=[])
        dlg = OffsetFaceDialog(op, op.win)
        self.assertEqual(dlg.face_count(), 0)
        self.assertEqual(dlg.offset_value(), 10.0)
        self.assertIsNone(dlg.rule())

    def test_set_offset_types_into_the_value_cell(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD)
        dlg = OffsetFaceDialog(op, op.win)
        dlg.offset.set(20)
        clicks = [c for c in op.calls if c[0] == "click"]
        self.assertTrue(clicks, op.calls)
        self.assertEqual(clicks[0], ("click", 1415, 145))
        self.assertEqual(op.typed, ["20"])
        self.assertIn(("chord", "home"), op.calls)
        self.assertIn(("chord", "shift+end"), op.calls)
        self.assertIn(("key", "tab"), op.calls)

    def test_clear_offset_clicks_the_x_row_cell(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        lines = list(WINDOW_LINES) + [_Line("X", 1380, 136, 14, 18)]
        op = _FakeOp(lines, full=HUD)
        dlg = OffsetFaceDialog(op, op.win)
        dlg.offset.clear()
        clicks = [c for c in op.calls if c[0] == "click"]
        self.assertTrue(clicks, op.calls)
        self.assertEqual(clicks[-1], ("click", 1387, 145))

    def test_set_rule_opens_and_chooses_from_the_popup(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        # first full OCR: HUD; after arrow click: popup; after choosing: HUD again
        op = _FakeOp(WINDOW_LINES, full=HUD,
                     popups=[HUD, RULE_POPUP, HUD])
        dlg = OffsetFaceDialog(op, op.win)
        chosen = dlg.hud.set_rule("Adjacent Faces")
        self.assertEqual(chosen, "Adjacent Faces")
        clicks = [c for c in op.calls if c[0] == "click"]
        self.assertIn(("click", 1128, 234), clicks)
        self.assertIn(("click", 1045, 306), clicks)

    def test_set_rule_rejects_unknown_name(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        op = _FakeOp(WINDOW_LINES, full=HUD)
        dlg = OffsetFaceDialog(op, op.win)
        with self.assertRaises(ValueError):
            dlg.hud.set_rule("Round Faces")

    def test_value_menu_items(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        menu_lines = [
            _Line("Measure...", 1560, 180, 80, 18),
            _Line("Formula...", 1560, 203, 80, 18),
            _Line("f(x) Function...", 1560, 226, 110, 18),
            _Line("Extended Text...", 1560, 249, 120, 18),
            _Line("Reference", 1560, 272, 80, 18),
            _Line("Make Constant", 1560, 330, 110, 18),
        ]
        op = _FakeOp(WINDOW_LINES, popups=[menu_lines])
        dlg = OffsetFaceDialog(op, op.win)
        menu = dlg.offset.open_value_menu()
        items = menu.items
        self.assertIn("Formula...", items)
        self.assertIn("Make Constant", items)

    def test_gear_menu_items_and_reset(self) -> None:
        from nxoperator.offset_face import OffsetFaceDialog

        gear = [
            _Line("Offset Face (Less)", 1290, 34, 150, 18),
            _Line("Dialog Options", 1290, 52, 120, 18),
            _Line("Save Favorite", 1290, 84, 110, 18),
            _Line("Save Favorite As...", 1290, 108, 150, 18),
            _Line("Collapse Dialog", 1290, 142, 120, 18),
            _Line("Reset", 1270, 174, 50, 18),
            _Line("Help", 1270, 199, 40, 18),
        ]
        op = _FakeOp(WINDOW_LINES, popups=[gear, gear])
        dlg = OffsetFaceDialog(op, op.win)
        self.assertIn("Collapse Dialog", dlg.dialog_options.items())
        dlg.dialog_options.reset()
        clicks = [c for c in op.calls if c[0] == "click"]
        self.assertIn(("click", 1295, 183), clicks)


if __name__ == "__main__":
    unittest.main()
