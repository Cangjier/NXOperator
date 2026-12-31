from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Rect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title: str = "Unsew", x: int = 1230, y: int = 0,
                 w: int = 322, h: int = 278) -> None:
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
    def __init__(self, rect: _Rect, pixels: dict[tuple[int, int], tuple[int, int, int]]):
        self.rect = rect
        self._pixels = pixels

    def pixel(self, x: int, y: int):
        return self._pixels.get((x, y), (255, 255, 255))


class _FakeOp:
    def __init__(self, lines, full=None, popups=None, shot=None):
        self.win = _Win()
        self.lines = list(lines)
        self.full = list(full if full is not None else lines)
        self.popups = list(popups or [])
        self.shot = shot
        self.calls: list[tuple] = []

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

    def screenshot(self, *args, **kwargs):
        if self.shot is None:
            raise RuntimeError("no screenshot configured")
        return self.shot

    def key(self, name, **kwargs):
        self.calls.append(("key", name))


WINDOW_LINES = [
    _Line("Unsew", 1280, 3, 50, 18),
    _Line("Tool", 1274, 31, 35, 16),
    _Line("Tool Option", 1280, 62, 90, 18),
    _Line("Face", 1425, 62, 35, 18),
    _Line("Select Face (2)", 1296, 94, 130, 18),
    _Line("Settings", 1286, 134, 60, 18),
    _Line("Keep Original", 1302, 163, 90, 18),
    _Line("Output", 1265, 188, 45, 18),
    _Line("One Body for Conn", 1400, 188, 140, 18),
    _Line("OK", 1340, 245, 30, 18),
    _Line("Apply", 1410, 245, 40, 18),
    _Line("Cancel", 1485, 245, 48, 18),
]
HUD_FACE = [_Line("Tangent Faces", 970, 223, 110, 18)]
HUD_FACE_POPUP = [
    _Line("Tangent Faces", 970, 223, 110, 18),
    _Line("Single Face", 970, 248, 80, 18),
    _Line("Tangent Faces", 974, 270, 90, 18),
    _Line("Adjacent Faces", 962, 292, 100, 18),
    _Line("Feature Faces", 966, 314, 90, 18),
    _Line("Region Faces", 966, 336, 90, 18),
    _Line("Tangent Region Faces", 985, 358, 125, 18),
]
TOOL_POPUP = [
    _Line("Tool Option", 1280, 62, 90, 18),
    _Line("Face", 1425, 86, 35, 18),
    _Line("Edge", 1425, 105, 35, 18),
    _Line("Show Shortcuts", 1464, 125, 110, 18),
]
OUTPUT_POPUP = [
    _Line("Output", 1265, 188, 45, 18),
    _Line("One Body for Connected Faces", 1399, 211, 186, 18),
    _Line("One Body for Each Face", 1398, 228, 148, 18),
]


class UnsewTests(unittest.TestCase):
    def test_observed_constants(self) -> None:
        from nxoperator.unsew import (
            UNSEW_EDGE_RULES,
            UNSEW_ERRORS,
            UNSEW_FACE_RULES,
            UNSEW_OUTPUTS,
            UNSEW_TITLE,
            UNSEW_TOOL_MENU,
            UNSEW_TOOL_OPTIONS,
        )

        self.assertEqual(UNSEW_TITLE, "Unsew")
        self.assertEqual(UNSEW_TOOL_OPTIONS, ("Face", "Edge"))
        self.assertEqual(UNSEW_TOOL_MENU, ("Face", "Edge", "Show Shortcuts"))
        self.assertEqual(
            UNSEW_FACE_RULES,
            ("Single Face", "Tangent Faces", "Adjacent Faces",
             "Feature Faces", "Region Faces", "Tangent Region Faces"),
        )
        self.assertEqual(len(UNSEW_FACE_RULES), 6)
        self.assertEqual(
            UNSEW_EDGE_RULES,
            ("Single Edge", "Connected Edges", "Tangent Edges",
             "Face Edges", "Outer Edges of Faces"),
        )
        self.assertEqual(len(UNSEW_EDGE_RULES), 5)
        self.assertEqual(
            UNSEW_OUTPUTS,
            ("One Body for Connected Faces", "One Body for Each Face"),
        )
        self.assertEqual(UNSEW_ERRORS, ("The edges do not form a closed loop.",))

    def test_canonical_truncated_output(self) -> None:
        from nxoperator.unsew import UNSEW_OUTPUTS, _canonical
        from nxoperator.unsew import _output_value

        self.assertEqual(_canonical("One Body for Conn", UNSEW_OUTPUTS),
                         "One Body for Connected Faces")
        self.assertEqual(_canonical("One Body for Each", UNSEW_OUTPUTS),
                         "One Body for Each Face")
        self.assertEqual(_canonical("Ouput", UNSEW_OUTPUTS), None)
        self.assertEqual(_output_value("One Body for Conr"),
                         "One Body for Connected Faces")
        self.assertEqual(_output_value("One Body for Each"),
                         "One Body for Each Face")

    def test_canonical_rules(self) -> None:
        from nxoperator.unsew import UNSEW_EDGE_RULES, UNSEW_FACE_RULES, _canonical

        self.assertEqual(_canonical("Single Face", UNSEW_FACE_RULES), "Single Face")
        self.assertEqual(_canonical("faceedges", UNSEW_EDGE_RULES), "Face Edges")
        self.assertEqual(_canonical("Outer Edges of Faces", UNSEW_EDGE_RULES),
                         "Outer Edges of Faces")
        self.assertIsNone(_canonical("Single Edge", UNSEW_FACE_RULES))

    def test_dialog_reads_option_count_output_rule(self) -> None:
        from nxoperator.unsew import UnsewDialog

        op = _FakeOp(WINDOW_LINES, full=HUD_FACE)
        dlg = UnsewDialog(op, op.win)
        self.assertEqual(dlg.option(), "Face")
        self.assertEqual(dlg.count(), 2)
        self.assertEqual(dlg.hud.rule(), "Tangent Faces")
        self.assertEqual(dlg.output(), "One Body for Connected Faces")

    def test_edge_mode_reads_edge_row(self) -> None:
        from nxoperator.unsew import UnsewDialog

        lines = [line for line in WINDOW_LINES if "Select Face" not in line.text]
        lines.append(_Line("Edge", 1425, 62, 35, 18))
        lines.append(_Line("Select Edge (1)", 1296, 94, 130, 18))
        op = _FakeOp(lines, full=[_Line("Tangent Edges", 1090, 223, 110, 18)])
        dlg = UnsewDialog(op, op.win)
        self.assertEqual(dlg.option(), "Edge")
        self.assertEqual(dlg.count(), 1)
        self.assertEqual(dlg.hud.rule(), "Tangent Edges")

    def test_rule_menu_lists_six_and_sets_single_face(self) -> None:
        from nxoperator.unsew import UnsewDialog

        op = _FakeOp(WINDOW_LINES, full=HUD_FACE,
                     popups=[list(HUD_FACE), list(HUD_FACE_POPUP)])
        dlg = UnsewDialog(op, op.win)
        items = dlg.rules()
        self.assertEqual(len(items), 6)
        self.assertEqual(items[-1], "Tangent Region Faces")
        self.assertTrue(any(call[0] == "click" for call in op.calls))

        op2 = _FakeOp(WINDOW_LINES, full=HUD_FACE,
                      popups=[list(HUD_FACE), list(HUD_FACE),
                              list(HUD_FACE_POPUP)])
        dlg2 = UnsewDialog(op2, op2.win)
        # After choosing, the dialog's HUD OCR switches to the chosen rule.
        base_ocr = op2.ocr

        def ocr(*, window=None, full_screen=False, **kwargs):
            if window is None and not op2.popups:
                return [_Line("Single Face", 970, 223, 110, 18)]
            return base_ocr(window=window, full_screen=full_screen, **kwargs)

        op2.ocr = ocr  # type: ignore[method-assign]
        self.assertEqual(dlg2.set_rule("Single Face"), "Single Face")
        self.assertTrue(any(call[0] == "click" and call[2] == 232
                            for call in op2.calls))

    def test_tool_menu_and_show_shortcuts(self) -> None:
        from nxoperator.unsew import UnsewDialog

        op = _FakeOp(WINDOW_LINES, full=HUD_FACE, popups=[list(TOOL_POPUP)])
        dlg = UnsewDialog(op, op.win)
        items = dlg.tool.options()
        self.assertEqual(items, ["Face", "Edge", "Show Shortcuts"])

    def test_set_output_uses_menu_entry(self) -> None:
        from nxoperator.unsew import UnsewDialog

        lines = [line for line in WINDOW_LINES if "One Body" not in line.text]
        lines.append(_Line("One Body for Conn", 1400, 188, 140, 18))
        op = _FakeOp(lines, full=HUD_FACE, popups=[list(OUTPUT_POPUP)])
        dlg = UnsewDialog(op, op.win)
        value = dlg.set_output("One Body for Each Face")
        self.assertIn(value, ("One Body for Connected Faces",
                              "One Body for Each Face"))
        # The menu entry was clicked (x around 1472, y around 237).
        self.assertTrue(any(call[0] == "click" and 1300 <= call[1] <= 1600
                            and 220 <= call[2] <= 260 for call in op.calls))

    def test_keep_original_reads_check_box_pixels(self) -> None:
        from nxoperator.unsew import UnsewDialog

        checked: dict[tuple[int, int], tuple[int, int, int]] = {}
        for y in range(160, 182):
            for x in range(14, 25):
                checked[(x, y)] = (40, 160, 200)
        op = _FakeOp(WINDOW_LINES, full=HUD_FACE,
                     shot=_Shot(_Rect(1230, 0, 322, 278), checked))
        dlg = UnsewDialog(op, op.win)
        self.assertTrue(dlg.keep_original())
        op.shot = _Shot(_Rect(1230, 0, 322, 278), {})
        self.assertFalse(dlg.keep_original())

    def test_unknown_rule_and_output_are_rejected(self) -> None:
        from nxoperator.unsew import UnsewDialog

        op = _FakeOp(WINDOW_LINES, full=HUD_FACE)
        dlg = UnsewDialog(op, op.win)
        with self.assertRaises(ValueError):
            dlg.set_rule("Solid Edge")
        with self.assertRaises(ValueError):
            dlg.set_output("One Body")

    def test_objects_are_exported(self) -> None:
        from nxoperator import (  # noqa: F401
            UnsewDialog, UnsewFooter, UnsewHud, UnsewMenu, UnsewRuleMenu,
            UnsewSettings, UnsewTool,
        )
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_unsew", None)))


if __name__ == "__main__":
    unittest.main()
