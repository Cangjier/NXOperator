"""Offline tests for nxoperator.tool_path_animation (NX 2606 Tool Path Animation)."""
from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import tool_path_animation as tpa  # noqa: E402
from nxoperator.tool_path_animation import (  # noqa: E402
    TOOL_PATH_ANIMATION_BUTTONS,
    TOOL_PATH_ANIMATION_END_ITEMS,
    TOOL_PATH_ANIMATION_MORE_ITEMS,
    TOOL_PATH_ANIMATION_SPEED_DEFAULT,
    TOOL_PATH_ANIMATION_SPEED_RANGE,
    TOOL_PATH_ANIMATION_START_ITEMS,
    ToolPathAnimation,
    open_tool_path_animation,
)


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 40
    height: int = 18

    @property
    def center(self):
        return self.x + self.width // 2, self.y + self.height // 2


class Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class Win:
    def __init__(self, title, x, y, width, height, handle, process="ugraf.exe"):
        self.title = title
        self.rect = Rect(x, y, width, height)
        self.handle = handle
        self.process = process


class FakeOp:
    def __init__(self):
        self.direction = None
        self.knob_x = TOOL_PATH_ANIMATION_SPEED_DEFAULT
        self.menu_open = None
        self.more_open = False
        self.clicked = []
        self.drags = []
        self.moves = []
        self.waits = 0
        self.status = "total 1"
        self.selected = False

    def focus(self):
        return True

    def wait(self, seconds=0):
        self.waits += 1

    def move(self, x, y):
        self.moves.append((x, y))
        return x, y

    def chord(self, keys, **kwargs):
        self.clicked.append(("chord", keys))
        if keys == "esc":
            self.menu_open = None
            self.more_open = False

    # ---- windows ---------------------------------------------------------
    def windows(self):
        items = [Win("Designcenter Manufacturing", -8, -8, 1848, 994, 1)]
        if self.menu_open == "start":
            items.append(Win("Play to Start of Motion", 1320, 134, 37, 96, 2))
        if self.menu_open == "end":
            items.append(Win("Play to End of Motion", 1368, 134, 37, 96, 2))
        if self.more_open:
            items.append(Win("", 1524, 138, 176, 103, 3))
        return items

    # ---- OCR -------------------------------------------------------------
    def ocr(self, full_screen=False, **kwargs):
        lines = [
            Line("Speed", 1445, 94, 39),
            Line("Tool Path Animation", 1374, 137, 114),
        ]
        if self.status:
            lines.append(Line(self.status, 900, 965, 300))
        return lines

    # ---- pixels ----------------------------------------------------------
    def screenshot(self, region=None, **kwargs):
        x, y, w, h = region
        if (x, y) == (1368, 66):
            val = 0 if self.direction == "forward" else 250
            rgb = bytes([val, val, val]) * (w * h)
        elif (x, y) == (1322, 66):
            val = 0 if self.direction == "backward" else 250
            rgb = bytes([val, val, val]) * (w * h)
        elif region == tpa._SPEED_REGION or (x, y, w, h) == (1380, 62, 190, 36):
            data = bytearray([250, 250, 250] * (w * h))
            left = int(round(self.knob_x)) - 4
            for yy in range(h):
                for xx in range(max(0, left - x), min(w, left - x + 8)):
                    off = (yy * w + xx) * 3
                    data[off:off + 3] = bytes([0, 120, 140])
            rgb = bytes(data)
        else:
            rgb = bytes([250, 250, 250]) * (w * h)
        return SimpleNamespace(rgb=rgb, width=w, height=h, region=region)

    # ---- input -----------------------------------------------------------
    def click(self, x, y, **kwargs):
        self.clicked.append(("click", int(x), int(y)))
        if (x, y) == (1383, 82):
            self.direction = None if self.direction == "forward" else "forward"
        elif (x, y) == (1337, 82):
            self.direction = None if self.direction == "backward" else "backward"
        elif (x, y) in ((1360, 117), (1407, 117)):
            self.menu_open = "start" if x == 1360 else "end"
        elif (x, y) == (1537, 112):
            self.more_open = True
        elif (x, y) == (190, 335):
            self.selected = True
        elif self.menu_open is not None:
            base_x = 1320 if self.menu_open == "start" else 1368
            if base_x + 5 <= x <= base_x + 35 and 134 <= y <= 230:
                row = (int(y) - 134 - 16) // 32
                self.clicked.append(("menu", self.menu_open, row))
                self.menu_open = None
        elif self.more_open and 1524 <= x <= 1700 and 138 <= y <= 241:
            row = round((y - 138 - 34) / 23)
            self.clicked.append(("more", row))
            self.more_open = False

    def drag(self, x1, y1, x2, y2, **kwargs):
        self.drags.append((x1, y1, x2, y2, kwargs))
        low, high = TOOL_PATH_ANIMATION_SPEED_RANGE
        self.knob_x = max(low, min(high, x2 - 9))


class ToolPathAnimationTests(unittest.TestCase):
    def setUp(self):
        self.op = FakeOp()
        self.patcher = patch.object(tpa, "windows", side_effect=self.op.windows)
        self.patcher.start()
        self.anim = ToolPathAnimation(self.op)

    def tearDown(self):
        self.patcher.stop()

    # ---- metadata --------------------------------------------------------
    def test_button_captions_and_descriptions(self):
        self.assertEqual(TOOL_PATH_ANIMATION_BUTTONS["backward"][0], "Play Backward")
        self.assertEqual(TOOL_PATH_ANIMATION_BUTTONS["play"][0], "Play")
        self.assertEqual(TOOL_PATH_ANIMATION_BUTTONS["start"][0], "Play to Start of Motion")
        self.assertEqual(TOOL_PATH_ANIMATION_BUTTONS["end"][0], "Play to End of Motion")
        self.assertEqual(TOOL_PATH_ANIMATION_BUTTONS["more"][0], "More")
        self.assertIn("backward", TOOL_PATH_ANIMATION_BUTTONS["backward"][1])
        self.assertIn("current motion", TOOL_PATH_ANIMATION_BUTTONS["start"][1].lower())

    def test_menu_item_names(self):
        self.assertEqual([n for n, _ in TOOL_PATH_ANIMATION_START_ITEMS],
                         ["Play to Start of Motion", "Step Backward", "Rewind"])
        self.assertEqual([n for n, _ in TOOL_PATH_ANIMATION_END_ITEMS],
                         ["Play to End of Motion", "Step Forward", "Fast Forward"])
        self.assertEqual([n for n, _ in TOOL_PATH_ANIMATION_MORE_ITEMS],
                         ["Use Single Blank", "Pause at Each Level", "Pause at Each Operation"])
        self.assertEqual(self.anim.start_menu.names, [n for n, _ in TOOL_PATH_ANIMATION_START_ITEMS])
        self.assertEqual(self.anim.end_menu.names, [n for n, _ in TOOL_PATH_ANIMATION_END_ITEMS])
        self.assertEqual(self.anim.more.names, [n for n, _ in TOOL_PATH_ANIMATION_MORE_ITEMS])

    def test_object_attributes(self):
        self.assertEqual(self.anim.backward_button.caption, "Play Backward")
        self.assertEqual(self.anim.play_button.caption, "Play")
        self.assertEqual(self.anim.start_button.caption, "Play to Start of Motion")
        self.assertEqual(self.anim.end_button.caption, "Play to End of Motion")
        self.assertEqual(self.anim.more_button.caption, "More")
        self.assertIs(self.anim.button("Play Backward"), self.anim.backward_button)
        self.assertIs(self.anim.speed, self.anim.speed_slider)
        for item in self.anim.start_menu.items + self.anim.end_menu.items + self.anim.more.items:
            self.assertTrue(item.name)
            self.assertTrue(item.description)

    # ---- presence / direction -------------------------------------------
    def test_present_and_state(self):
        state = self.anim.state()
        self.assertTrue(state["present"])
        self.assertFalse(state["running"])
        self.assertIsNone(state["direction"])
        self.assertEqual(state["status"], "total 1")
        self.assertEqual(state["buttons"]["play"], "Play")
        self.assertEqual(state["more_items"], ["Use Single Blank", "Pause at Each Level", "Pause at Each Operation"])
        self.assertFalse(state["start_menu_open"])
        self.assertFalse(state["end_menu_open"])
        self.assertFalse(state["more_menu_open"])

    def test_direction_for_forward_and_backward(self):
        self.assertFalse(self.anim.is_running())
        self.op.direction = "forward"
        self.assertEqual(self.anim.direction(), "forward")
        self.assertTrue(self.anim.is_running())
        self.assertTrue(self.anim.play_button.is_running())
        self.assertFalse(self.anim.backward_button.is_running())
        self.op.direction = "backward"
        self.assertEqual(self.anim.direction(), "backward")
        self.assertTrue(self.anim.backward_button.is_running())
        self.assertFalse(self.anim.play_button.is_running())
        self.assertGreaterEqual(self.anim.backward_dark(), 95)

    # ---- playback --------------------------------------------------------
    def test_play_pause_toggle(self):
        self.anim.play()
        self.assertEqual(self.op.direction, "forward")
        self.assertEqual(self.op.clicked[-1], ("click", 1383, 82))
        self.assertTrue(self.anim.pause())
        self.assertIsNone(self.op.direction)
        self.assertFalse(self.anim.pause())
        self.anim.toggle()
        self.assertEqual(self.op.direction, "forward")
        self.anim.toggle()
        self.assertIsNone(self.op.direction)

    def test_play_backward_and_pause_uses_backward_button(self):
        self.anim.play_backward()
        self.assertEqual(self.op.direction, "backward")
        self.assertEqual(self.op.clicked[-1], ("click", 1337, 82))
        self.assertTrue(self.anim.pause())
        self.assertIsNone(self.op.direction)
        self.assertEqual(self.op.clicked[-1], ("click", 1337, 82))

    def test_play_to_start_and_end_buttons(self):
        self.anim.play_to_start_of_motion()
        self.assertEqual(self.op.clicked[-1], ("click", 1337, 122))
        self.anim.play_to_end_of_motion()
        self.assertEqual(self.op.clicked[-1], ("click", 1383, 122))

    def test_wait_until_idle(self):
        self.op.direction = "forward"
        self.op.wait = lambda seconds=0: setattr(self.op, "direction", None)
        elapsed = self.anim.wait_until_idle(timeout=1.0, poll=0.01)
        self.assertGreaterEqual(elapsed, 0)
        self.op.direction = "forward"
        self.op.wait = lambda seconds=0: None
        with self.assertRaises(TimeoutError):
            self.anim.wait_until_idle(timeout=0.02, poll=0.005)

    # ---- menus -----------------------------------------------------------
    def test_start_dropdown_items(self):
        for row, name in enumerate(("Play to Start of Motion", "Step Backward", "Rewind")):
            method = {"Play to Start of Motion": self.anim.start_menu.play_to_start_of_motion,
                      "Step Backward": self.anim.step_backward,
                      "Rewind": self.anim.rewind}[name]
            method()
            self.assertIn(("menu", "start", row), self.op.clicked)
            self.assertIsNone(self.op.menu_open)

    def test_end_dropdown_items(self):
        self.anim.end_menu.play_to_end_of_motion()
        self.assertIn(("menu", "end", 0), self.op.clicked)
        self.anim.step_forward()
        self.assertIn(("menu", "end", 1), self.op.clicked)
        self.anim.fast_forward()
        self.assertIn(("menu", "end", 2), self.op.clicked)

    def test_start_menu_close_and_reopen(self):
        self.anim.start_menu.open()
        self.assertTrue(self.anim.start_menu.is_open())
        self.anim.start_menu.close()
        self.assertFalse(self.anim.start_menu.is_open())
        self.anim.start_menu.open()
        self.anim.start_menu.step_backward()
        self.assertIn(("menu", "start", 1), self.op.clicked)

    def test_more_popover_items(self):
        for row, attr in enumerate(("use_single_blank", "pause_at_each_level", "pause_at_each_operation")):
            getattr(self.anim.more, attr).click()
            self.assertIn(("more", row), self.op.clicked)
            self.assertFalse(self.anim.more.is_open())
        # convenience names resolve too
        self.anim.more.click("Use Single Blank")
        self.assertIn(("more", 0), self.op.clicked)
        self.assertEqual(self.op.clicked[-1], ("more", 0))

    # ---- speed -----------------------------------------------------------
    def test_speed_knob_and_range(self):
        self.assertEqual(self.anim.speed.center_x(), TOOL_PATH_ANIMATION_SPEED_DEFAULT)
        self.assertAlmostEqual(self.anim.speed.position(), 0.443, delta=0.02)
        slow = self.anim.speed.minimum()
        self.assertAlmostEqual(slow, 0.0, places=2)
        self.assertAlmostEqual(self.op.knob_x, TOOL_PATH_ANIMATION_SPEED_RANGE[0], places=0)
        fast = self.anim.speed.maximum()
        self.assertAlmostEqual(fast, 1.0, delta=0.02)
        self.assertAlmostEqual(self.op.knob_x, TOOL_PATH_ANIMATION_SPEED_RANGE[1], places=0)
        mid = self.anim.speed.set(0.5)
        self.assertAlmostEqual(mid, 0.5, places=2)
        self.assertAlmostEqual(self.op.knob_x, 1466.5, places=0)
        self.anim.speed.reset()
        self.assertAlmostEqual(self.anim.speed.position(), 0.443, delta=0.02)
        state = self.anim.speed.state()
        self.assertEqual(set(state), {"knob_x", "fraction", "min_center", "max_center", "default_center"})

    def test_speed_set_clamps(self):
        self.assertAlmostEqual(self.anim.speed.set(-3), 0.0, places=2)
        self.assertAlmostEqual(self.anim.speed.set(5), 1.0, delta=0.02)

    def test_speed_drag_compensation(self):
        self.anim.speed.set(0.0)
        x1, y1, x2, y2, kwargs = self.op.drags[-1]
        self.assertEqual(y1, 80)
        self.assertEqual(y2, 80)
        # the drag target is the wanted knob centre + 9 px compensation
        self.assertAlmostEqual(x2, TOOL_PATH_ANIMATION_SPEED_RANGE[0] + 9, delta=1)

    # ---- status / helper -------------------------------------------------
    def test_status_text(self):
        self.assertEqual(self.anim.status_text(), "total 1")
        self.op.status = "Feed Rate= 250.000, XM= 10.0"
        self.assertEqual(self.anim.status(), "Feed Rate= 250.000, XM= 10.0")

    def test_open_with_operation_row(self):
        anim = open_tool_path_animation(self.op, row=(190, 335))
        self.assertTrue(self.op.selected)
        self.assertIn(("click", 190, 335), self.op.clicked)
        self.assertIsInstance(anim, ToolPathAnimation)

    def test_cancel_sends_escape(self):
        self.anim.cancel()
        self.assertIn(("chord", "esc"), self.op.clicked)


if __name__ == "__main__":
    unittest.main()
