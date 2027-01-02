"""Offline tests for nxoperator.display_tool_path (NX 2606 Display Tool Path)."""
from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import (  # noqa: E402
    DISPLAY_TOOL_PATH_DESCRIPTION,
    DISPLAY_TOOL_PATH_FILTER_OFF,
    DISPLAY_TOOL_PATH_FILTER_ON,
    DISPLAY_TOOL_PATH_TITLE,
    DisplayToolPathCommand,
    ToolPathPoint,
    open_display_tool_path,
    parse_tool_path_readout,
)
from nxoperator.display_tool_path import (  # noqa: E402
    TOOL_MODEL_YELLOW_MIN,
    TOOL_PATH_CYAN_MIN,
)


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 30
    height: int = 16

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Rect:
    def __init__(self, x=0, y=0, width=0, height=0):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Designcenter Manufacturing", rect=None, handle=1,
                 process="ugraf.exe"):
        self.title = title
        self.rect = rect or Rect(-8, -8, 1848, 994)
        self.handle = handle
        self.process = process


READOUT = ("Feed Rate= 250.000, XM= 27.860, YM= 27.860, ZM= 30.000, "
           "i= 0.000, j= 0.000, k= 1.000")


class FakeOp:
    """A minimal NX 2606 Manufacturing window with the Display Tool Path state."""

    def __init__(self):
        self.t = 0.0
        self.selected: str | None = None
        self.display = False
        self.tool = False
        self.readout_text: str | None = None
        self.pending_until: float | None = None
        self.search = False
        self.hover: tuple[int, int] | None = None
        self.typed: str | None = None
        self.block_total: int | None = None
        self.clicks: list[tuple[int, int]] = []
        self.moves: list[tuple[int, int]] = []

    # -- time ------------------------------------------------------------
    def wait(self, seconds):
        self.t += seconds
        if self.pending_until is not None and self.t >= self.pending_until:
            self.pending_until = None
            if self.selected == "FACE_MILL_MIDPASS":
                self.display = True

    # -- windows ---------------------------------------------------------
    def _windows(self):
        rows = [Win()]
        if self.pending_until is not None and self.t < self.pending_until:
            rows.append(Win("Work in Progress", Rect(364, 843, 244, 111), handle=2))
        if self.search:
            rows.append(Win("", Rect(1489, 27, 218, 204), handle=3))
        return rows

    # -- input -----------------------------------------------------------
    def focus(self):
        pass

    def move(self, x, y):
        self.moves.append((int(x), int(y)))
        self.hover = (int(x), int(y)) if (900 <= x <= 990 and 80 <= y <= 135) else None

    def click(self, x, y, **kwargs):
        x, y = int(x), int(y)
        self.clicks.append((x, y))
        if 900 <= x <= 990 and 80 <= y <= 135:
            if self.selected == "FACE_MILL_MIDPASS":
                self.display = not self.display
                if not self.display:
                    self.tool = False
                    self.readout_text = None
            return
        if 100 <= x <= 260 and 330 <= y <= 345:
            self.selected = "FACE_MILL_MIDPASS"
            self.display = False
            self.tool = False
            self.readout_text = None
            self.pending_until = self.t + 1.2
            return
        if 100 <= x <= 260 and 310 <= y <= 325:
            self.selected = "PROGRAM"
            self.display = False
            self.tool = False
            self.readout_text = None
            self.pending_until = None
            return
        if self.search and x > 1480 and 60 <= y <= 110:
            self.search = False
            if self.selected == "FACE_MILL_MIDPASS":
                self.display = not self.display
                if not self.display:
                    self.tool = False
                    self.readout_text = None
            return
        if (self.display and 480 <= x <= 680 and 280 <= y <= 306):
            self.tool = True
            self.readout_text = (
                "Feed Rate= 250.000, XM= %.3f, YM= %.3f, ZM= 30.000, "
                "i= 0.000, j= 0.000, k= 1.000" % ((x - 380) / 10, (y - 200) / 8))

    def chord(self, keys, **kwargs):
        if keys == "ctrl+space":
            self.search = True
        elif keys == "esc":
            self.search = False
            self.selected = None
            self.display = False
            self.tool = False
            self.readout_text = None
            self.pending_until = None

    def type_text(self, text, **kwargs):
        self.typed = text

    # -- OCR -------------------------------------------------------------
    def ocr(self, **kwargs):
        lines = [
            Line("Home", 75, 36, 49, 21),
            Line("Display", 934, 100, 46, 21),
            Line("Tool Path", 929, 118, 57, 17),
            Line("Face Mill - Mid Pass without Wall", 222, 117, 136, 17),
            Line("PROGRAM", 105, 314, 87, 20),
            Line("FACE_MILL_MID...", 128, 335, 119, 17),
        ]
        filter_on = self.selected == "PROGRAM" or (
            self.selected == "FACE_MILL_MIDPASS" and self.display)
        if filter_on:
            lines.append(Line("Tool Path", 93, 161, 56, 17))
        else:
            lines.append(Line("No Selection Filter", 91, 161, 103, 17))
        if self.block_total is not None:
            lines.append(Line("Block(0) selected - total %d" % self.block_total,
                              887, 958, 147, 17))
        elif self.selected is not None:
            lines.append(Line("total 1", 886, 958, 43, 18))
        if self.readout_text is not None:
            lines.append(Line(self.readout_text, 887, 959, 492, 16))
        if self.hover is not None:
            x, y = self.hover
            lines.append(Line("Display Tool Path", x + 54, y + 26, 118, 23))
            lines.append(Line("Displays tool paths.", x + 54, y + 51, 121, 20))
        if self.search:
            lines.append(Line("Commands", 1491, 56, 74, 20))
            lines.append(Line("Display Tool Path", 1486, 77, 132, 28))
            lines.append(Line("SIEMENS", 1675, 9, 68, 17))
        return lines

    # -- screenshot ------------------------------------------------------
    def screenshot(self, region=None, **kwargs):
        x, y, w, h = region
        rgb = bytearray(bytes([170, 170, 170]) * (w * h))
        if self.display:
            for xx in range(100, 300, 2):
                yy = 80 + (xx - 100) // 8
                for dx in (0, 1):
                    for dy in (0, 1):
                        offset = ((yy + dy) * w + xx + dx) * 3
                        rgb[offset] = 0
                        rgb[offset + 1] = 255
                        rgb[offset + 2] = 255
        if self.tool:
            for yy in range(300, 400, 2):
                for xx in range(500, 660, 2):
                    offset = (yy * w + xx) * 3
                    rgb[offset] = 255
                    rgb[offset + 1] = 210
                    rgb[offset + 2] = 60
        return SimpleNamespace(rect=Rect(x, y, w, h), width=w, height=h, rgb=bytes(rgb))


class DisplayToolPathTest(unittest.TestCase):
    def setUp(self):
        self.op = FakeOp()
        self.main = Win()
        self.patch = patch("nxoperator.display_tool_path.windows",
                           side_effect=lambda: list(self.op._windows()))
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def command(self):
        return DisplayToolPathCommand(self.op)

    # -- constants / pure parsing ---------------------------------------
    def test_constants(self):
        self.assertEqual(DISPLAY_TOOL_PATH_TITLE, "Display Tool Path")
        self.assertEqual(DISPLAY_TOOL_PATH_DESCRIPTION, "Displays tool paths.")
        self.assertEqual(DISPLAY_TOOL_PATH_FILTER_ON, "Tool Path")
        self.assertEqual(DISPLAY_TOOL_PATH_FILTER_OFF, "No Selection Filter")
        self.assertEqual(TOOL_PATH_CYAN_MIN, 20)
        self.assertEqual(TOOL_MODEL_YELLOW_MIN, 1800)

    def test_parse_readout(self):
        point = parse_tool_path_readout(READOUT)
        self.assertIsInstance(point, ToolPathPoint)
        self.assertEqual(point.feed_rate, 250.0)
        self.assertEqual(point.xm, 27.86)
        self.assertEqual(point.ym, 27.86)
        self.assertEqual(point.zm, 30.0)
        self.assertEqual(point.i, 0.0)
        self.assertEqual(point.j, 0.0)
        self.assertEqual(point.k, 1.0)
        self.assertEqual(point.xyz, (27.86, 27.86, 30.0))
        self.assertEqual(point.axis, (0.0, 0.0, 1.0))

    def test_parse_readout_ocr_variants_and_invalid(self):
        loose = "Feed Rate= 0.000,XM= 14.065,YM= 14.065,ZM= 30.000,i= 0.000,j= 0.000,k= 1.000"
        self.assertEqual(parse_tool_path_readout(loose).xm, 14.065)
        self.assertIsNone(parse_tool_path_readout("No Selection Filter"))
        self.assertIsNone(parse_tool_path_readout(""))
        self.assertIsNone(parse_tool_path_readout(None))

    # -- ribbon ---------------------------------------------------------
    def test_button_center(self):
        self.assertEqual(self.command().button_center(), (957, 98))

    def test_tooltip_caption_and_description(self):
        info = self.command().tooltip(settle=0.1)
        self.assertEqual(info, {"caption": "Display Tool Path",
                                "description": "Displays tool paths."})
        self.assertTrue(self.op.moves)
        self.assertNotEqual(self.op.hover, (957, 98))

    def test_button_missing_when_not_on_home_tab(self):
        op = self.op
        original = op.ocr
        op.ocr = lambda **kwargs: [Line("Geometry", 146, 36, 68, 22)]
        try:
            with self.assertRaises(LookupError):
                self.command().button_center()
        finally:
            op.ocr = original

    # -- readings -------------------------------------------------------
    def test_filter_off_and_on(self):
        cmd = self.command()
        self.assertEqual(cmd.filter(), "No Selection Filter")
        self.op.selected = "FACE_MILL_MIDPASS"
        self.op.display = True
        cmd.invalidate()
        self.assertEqual(cmd.filter(), "Tool Path")

    def test_selection_count(self):
        cmd = self.command()
        self.assertEqual(cmd.selection_count(), 0)
        self.op.selected = "FACE_MILL_MIDPASS"
        cmd.invalidate()
        self.assertEqual(cmd.selection_count(), 1)
        self.op.block_total = 2
        cmd.invalidate()
        self.assertEqual(cmd.selection_count(), 2)

    def test_operation_row_matches_truncated_name(self):
        cmd = self.command()
        self.assertEqual(cmd.operation_row("FACE_MILL_MIDPASS"), (187, 343))
        self.assertEqual(cmd.operation_row("PROGRAM"), (148, 324))

    def test_operation_row_unknown_raises(self):
        with self.assertRaises(LookupError):
            self.command().operation_row("NO_SUCH_OPERATION")

    # -- viewport probes ------------------------------------------------
    def test_scan_counts(self):
        cmd = self.command()
        empty = cmd._scan()
        self.assertEqual(empty["cyan"], [])
        self.assertLess(empty["yellow"], TOOL_MODEL_YELLOW_MIN)
        self.op.display = True
        self.op.tool = True
        scan = cmd._scan()
        self.assertGreaterEqual(len(scan["cyan"]), TOOL_PATH_CYAN_MIN)
        self.assertGreaterEqual(scan["yellow"], TOOL_MODEL_YELLOW_MIN)
        self.assertTrue(cmd.toolpath_visible())
        self.assertTrue(cmd.tool_model_visible())

    def test_find_point_strategies(self):
        self.op.display = True
        cmd = self.command()
        start = cmd.find_point(strategy="start")
        middle = cmd.find_point(strategy="middle")
        end = cmd.find_point(strategy="end")
        self.assertLessEqual(start[0], middle[0])
        self.assertLessEqual(middle[0], end[0])
        with self.assertRaises(ValueError):
            cmd.find_point(strategy="sideways")
        self.op.display = False
        with self.assertRaises(LookupError):
            cmd.find_point()

    # -- interaction ----------------------------------------------------
    def test_select_operation_waits_for_work_in_progress(self):
        cmd = self.command()
        cmd.select_operation("FACE_MILL_MIDPASS")
        self.assertTrue(cmd.toolpath_visible())
        self.assertEqual(cmd.filter(), "Tool Path")
        self.assertEqual(cmd.selection_count(), 1)
        self.assertEqual(self.op.clicks[-1], (187, 343))
        self.assertFalse(cmd.state()["work_in_progress"])

    def test_open_factory_selects_by_row(self):
        cmd = open_display_tool_path(self.op, row=(130, 335))
        self.assertIsInstance(cmd, DisplayToolPathCommand)
        self.assertTrue(cmd.toolpath_visible())

    def test_toggle_hides_and_shows(self):
        cmd = self.command()
        cmd.select_operation("FACE_MILL_MIDPASS")
        cmd.hide()
        self.assertFalse(cmd.toolpath_visible())
        self.assertEqual(cmd.filter(), "No Selection Filter")
        clicks = len(self.op.clicks)
        cmd.hide()  # idempotent: no click
        self.assertEqual(len(self.op.clicks), clicks)
        cmd.show()
        self.assertTrue(cmd.toolpath_visible())
        self.assertEqual(cmd.filter(), "Tool Path")
        cmd.set_visible(True)
        self.assertEqual(len(self.op.clicks), clicks + 1)
        cmd.set_visible(False)
        self.assertFalse(cmd.toolpath_visible())

    def test_select_already_selected_hidden_operation_toggles_on(self):
        cmd = self.command()
        cmd.select_operation("FACE_MILL_MIDPASS")
        cmd.hide()
        self.assertEqual(cmd.filter(), "No Selection Filter")
        self.assertEqual(cmd.selection_count(), 1)
        cmd.select_operation("FACE_MILL_MIDPASS")
        self.assertTrue(cmd.toolpath_visible())
        self.assertEqual(cmd.filter(), "Tool Path")

    def test_pick_point_moves_tool_and_returns_readout(self):
        cmd = self.command()
        cmd.select_operation("FACE_MILL_MIDPASS")
        self.assertFalse(cmd.tool_model_visible())
        self.assertIsNone(cmd.readout())
        point = cmd.pick_point(strategy="middle")
        self.assertIsInstance(point, ToolPathPoint)
        self.assertEqual(point.feed_rate, 250.0)
        self.assertEqual(point.zm, 30.0)
        self.assertEqual(point.k, 1.0)
        self.assertTrue(cmd.tool_model_visible())
        self.assertTrue(cmd.toolpath_visible())
        self.assertEqual(cmd.readout(), point)

    def test_pick_point_explicit_coordinates_change_readout(self):
        cmd = self.command()
        cmd.select_operation("FACE_MILL_MIDPASS")
        first = cmd.pick_point(500, 290)
        second = cmd.pick_point(600, 292)
        self.assertNotEqual(first.xm, second.xm)
        self.assertEqual(second.ym, (292 - 200) / 8)

    def test_pick_point_without_display_raises(self):
        with self.assertRaises(LookupError):
            self.command().pick_point()

    def test_program_group_does_not_display_or_toggle(self):
        cmd = self.command()
        cmd.select_operation("PROGRAM")
        self.assertEqual(cmd.selection_count(), 1)
        self.assertEqual(cmd.filter(), "Tool Path")
        self.assertFalse(cmd.toolpath_visible())
        cmd.toggle()
        self.assertFalse(cmd.toolpath_visible())
        self.op.block_total = 2
        cmd.invalidate()
        self.assertEqual(cmd.selection_count(), 2)

    def test_activate_via_search_toggles_selected_operation(self):
        cmd = self.command()
        cmd.select_operation("FACE_MILL_MIDPASS")
        self.assertTrue(cmd.toolpath_visible())
        self.assertTrue(cmd.activate_via_search())
        self.assertEqual(self.op.typed, "Display Tool Path")
        self.assertFalse(cmd.toolpath_visible())
        self.assertEqual(cmd.filter(), "No Selection Filter")

    def test_activate_via_search_missing_entry_returns_false(self):
        op = self.op
        original = op.ocr
        op.ocr = lambda **kwargs: [Line("Commands", 1491, 56, 74, 20)]
        try:
            cmd = self.command()
            cmd.activate_via_search(timeout=0.2)
            self.assertFalse(cmd.activate_via_search(timeout=0.2))
        finally:
            op.ocr = original

    def test_cancel_clears_display_and_selection(self):
        cmd = self.command()
        cmd.select_operation("FACE_MILL_MIDPASS")
        cmd.pick_point(strategy="middle")
        self.assertTrue(cmd.tool_model_visible())
        cmd.cancel()
        self.assertEqual(cmd.selection_count(), 0)
        self.assertFalse(cmd.toolpath_visible())
        self.assertFalse(cmd.tool_model_visible())
        self.assertIsNone(cmd.readout())
        self.assertEqual(cmd.filter(), "No Selection Filter")

    def test_state_dict(self):
        cmd = self.command()
        state = cmd.state()
        self.assertEqual(state["filter"], "No Selection Filter")
        self.assertEqual(state["selection_count"], 0)
        self.assertFalse(state["toolpath_visible"])
        self.assertFalse(state["tool_visible"])
        self.assertIsNone(state["readout"])
        self.assertFalse(state["work_in_progress"])
        cmd.select_operation("FACE_MILL_MIDPASS")
        cmd.pick_point(strategy="start")
        state = cmd.state()
        self.assertEqual(state["filter"], "Tool Path")
        self.assertTrue(state["toolpath_visible"])
        self.assertTrue(state["tool_visible"])
        self.assertIsInstance(state["readout"], ToolPathPoint)

    def test_wait_for_toolpath_timeout(self):
        cmd = self.command()
        self.assertFalse(cmd.wait_for_toolpath(True, timeout=0.2))


if __name__ == "__main__":
    unittest.main()
