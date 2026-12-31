from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.offset_edge import (  # noqa: E402
    OFFSET_EDGE_END_FACE_BEHAVIORS,
    OFFSET_EDGE_GEAR_ITEMS,
    OFFSET_EDGE_METHODS,
    OFFSET_EDGE_SELECTION_TYPES,
    OFFSET_EDGE_TITLE,
    OffsetEdgeDialog,
    OffsetEdgeHud,
)


class Line:
    def __init__(self, text, x=0, y=0, width=40, height=14):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.score = 0.99

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class FakeWindow:
    def __init__(self, title, x=1230, y=0, width=322, height=337, handle=1):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = SimpleNamespace(x=x, y=y, width=width, height=height)
        self.handle = handle
        self.focused = 0

    def focus(self):
        self.focused += 1


class FakeOp:
    def __init__(self, window_lines=None, full_lines=None):
        self.window_lines = window_lines or []
        self.full_lines = full_lines or []
        self.clicks = []
        self.chords = []
        self.typed = []
        self.waits = 0

    def ocr(self, window=None, full_screen=False, region=None):
        if full_screen:
            return list(self.full_lines)
        return list(self.window_lines)

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def double_click(self, x, y):
        self.clicks.append((x, y))

    def wait(self, *_args, **_kwargs):
        self.waits += 1

    def chord(self, name):
        self.chords.append(name)

    def type_text(self, text):
        self.typed.append(text)

    def move(self, *args, **kwargs):
        pass

    def find_window(self, *args, **kwargs):
        return self.window


def dialog_lines(selected=True, expanded=False, distance="8"):
    lines = [
        Line("Offset Edge", 1286, 4, 70, 16),
        Line("Edge", 1265, 34, 30, 14),
        Line("Select Edge (1)" if selected else "Select Edge (0)", 1280, 66, 100, 16),
        Line("Offset", 1268, 106, 40, 15),
        Line("Method", 1260, 138, 46, 14),
        Line("Along Face", 1400, 138, 80, 16),
        Line("Distance", 1260, 190, 52, 14),
        Line(distance, 1398, 190, 24, 16),
        Line("mm", 1480, 192, 24, 14),
        Line("Settings", 1268, 228, 54, 14),
        Line("✓Preview", 1262, 254, 64, 14),
        Line("Show Result", 1460, 254, 82, 16),
        Line("OK", 1342, 306, 32, 16),
        Line("Apply", 1414, 306, 38, 16),
        Line("Cancel", 1482, 306, 46, 16),
    ]
    if selected:
        lines.append(Line("Change which Face the Edge is Offset Along",
                          1300, 164, 250, 15))
    if expanded:
        lines.append(Line("End Face Behavior", 1288, 258, 120, 14))
        lines.append(Line("Morph", 1400, 258, 48, 16))
    return lines


class OffsetEdgeConstantsTests(unittest.TestCase):
    def test_selection_types(self):
        self.assertEqual(
            OFFSET_EDGE_SELECTION_TYPES,
            ("Single Edge", "Connected Edges", "Tangent Edges",
             "Feature Edges", "Face Edges"),
        )

    def test_methods_and_end_face(self):
        self.assertEqual(OFFSET_EDGE_METHODS,
                         ("Along Face", "Along Plane of Edge"))
        self.assertEqual(OFFSET_EDGE_END_FACE_BEHAVIORS, ("Extend", "Morph"))

    def test_gear_items(self):
        self.assertIn("Offset Edge (Less)", OFFSET_EDGE_GEAR_ITEMS)
        self.assertIn("Offset Edge (More)", OFFSET_EDGE_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", OFFSET_EDGE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", OFFSET_EDGE_GEAR_ITEMS)
        self.assertIn("Reset", OFFSET_EDGE_GEAR_ITEMS)
        self.assertIn("Help", OFFSET_EDGE_GEAR_ITEMS)
        self.assertEqual(OFFSET_EDGE_TITLE, "Offset Edge")

    def test_helpers_are_exposed(self):
        from nxoperator import NXOperator, offset_edge

        self.assertTrue(callable(getattr(NXOperator, "open_offset_edge", None)))
        self.assertTrue(callable(offset_edge.open_offset_edge))
        for name in (
            "OffsetEdgeDialog", "OffsetEdgeHud", "OffsetEdgeFooter",
            "OffsetEdgeDialogOptions", "OffsetEdgeSettings",
            "OffsetEdgePreview", "OffsetEdgeReverseDirection",
            "OffsetEdgeOptionsDialog", "OffsetEdgeFavoriteDialog",
        ):
            self.assertTrue(hasattr(offset_edge, name), name)


class OffsetEdgeDialogStateTests(unittest.TestCase):
    def test_selected_state_and_distance(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines(), [Line("Single Edge", 975, 225, 70, 16)])
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        state = dlg.read_state()
        self.assertEqual(state["edges"], 1)
        self.assertEqual(state["method"], "Along Face")
        self.assertEqual(state["distance"], 8.0)
        self.assertTrue(state["preview"])
        self.assertFalse(state["settings_expanded"])
        self.assertEqual(state["hud_type"], "Single Edge")

    def test_settings_expand_and_morph(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines(expanded=True),
                    [Line("Connected Edges", 975, 225, 100, 16)])
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        self.assertTrue(dlg.settings.expanded())
        self.assertEqual(dlg.settings.end_face_behavior.mode(), "Morph")
        self.assertEqual(dlg.read_state()["end_face_behavior"], "Morph")

    def test_empty_state(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines(selected=False, distance="0"),
                    [Line("Tangent Edges", 975, 225, 95, 16)])
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        state = dlg.read_state()
        self.assertEqual(state["edges"], 0)
        self.assertEqual(state["distance"], 0.0)
        self.assertEqual(state["hud_type"], "Tangent Edges")

    def test_preview_checkbox_point(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines())
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        preview_line = dlg.find("Preview")
        self.assertEqual(dlg.preview._checkbox_point(preview_line),
                         (win.rect.x + 13,
                          preview_line.y + max(4, preview_line.height // 2)))

    def test_reverse_direction_click(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines())
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        dlg.reverse()
        self.assertEqual(op.clicks[-1], (win.rect.x + 155, 197))

    def test_distance_value(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines(distance="12.5"))
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        self.assertEqual(dlg.distance_value(), 12.5)
        self.assertEqual(dlg.unit.value(), "mm")


class OffsetEdgeHudTests(unittest.TestCase):
    def test_current_rule(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines(),
                    [Line("Face Edges", 975, 225, 70, 16)])
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        self.assertEqual(dlg.hud.current(), "Face Edges")

    def test_set_unknown_rule_rejected(self):
        win = FakeWindow("Offset Edge")
        op = FakeOp(dialog_lines(),
                    [Line("Single Edge", 975, 225, 70, 16)])
        op.window = win
        dlg = OffsetEdgeDialog(op, win)
        with self.assertRaises(ValueError):
            dlg.hud.set_filter("Whole Body")

    def test_open_filter_menu_uses_popup_window(self):
        win = FakeWindow("Offset Edge")
        popup = FakeWindow("", x=978, y=244, width=161, height=119, handle=2)
        popup_lines = [
            Line("Single Edge", 981, 249, 66, 16),
            Line("Connected Edges", 982, 271, 95, 16),
            Line("Tangent Edges", 982, 294, 81, 15),
            Line("Feature Edges", 982, 315, 77, 16),
            Line("Face Edges", 981, 337, 63, 16),
        ]
        popup_op = FakeOp(popup_lines,
                          [Line("Single Edge", 975, 225, 70, 16)])
        dialog_op = FakeOp(dialog_lines(), popup_op.full_lines)
        dialog_op.window = win
        # The HUD opens a separate top-level popup window; OCR is run on it.
        calls = []

        def ocr(window=None, full_screen=False, region=None):
            if window is popup:
                return list(popup_lines)
            if full_screen:
                return list(dialog_op.full_lines)
            return list(dialog_op.window_lines)

        dialog_op.ocr = ocr
        dlg = OffsetEdgeDialog(dialog_op, win)
        with patch("nxoperator.offset_edge.windows", return_value=[win, popup]):
            menu = dlg.hud.open_filter_menu()
        self.assertEqual(
            menu.items,
            ["Single Edge", "Connected Edges", "Tangent Edges",
             "Feature Edges", "Face Edges"],
        )
        self.assertEqual(dialog_op.clicks[-1][0], 975 + 153)


if __name__ == "__main__":
    unittest.main()
