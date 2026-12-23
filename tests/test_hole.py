from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.operator import OcrLine


class FakeRect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class FakeWindow:
    def __init__(self, title: str = "Hole", *, process: str = "ugraf.exe",
                 x: int = 1493, y: int = 0, width: int = 322,
                 height: int = 730) -> None:
        self.title = title
        self.process = process
        self.rect = FakeRect(x, y, width, height)
        self.handle = 1
        self.focused = 0

    def focus(self, settle: float = 0.25) -> bool:
        self.focused += 1
        return True


class FakeShot:
    def __init__(self, rect: FakeRect, color: tuple[int, int, int]) -> None:
        self.rect = rect
        self.color = color

    def pixel(self, x: int, y: int) -> tuple[int, int, int]:
        return self.color


class FakeOp:
    """Records pointer/keyboard calls and serves canned OCR lines."""

    def __init__(self, window: FakeWindow, lines: list[OcrLine]) -> None:
        self.window = window
        self.window_lines = list(lines)
        self.full_lines: list[OcrLine] = []
        self.popup_queue: list[list[OcrLine]] = []
        self.window_queue: list[list[OcrLine]] = []
        self.calls: list[tuple] = []
        self.pixel_color = (255, 255, 255)

    def ocr(self, *, window=None, full_screen: bool = False,
            region=None, language=None, scale=None) -> list[OcrLine]:
        if full_screen:
            if self.popup_queue:
                return list(self.popup_queue.pop(0))
            return list(self.full_lines)
        if self.window_queue:
            return list(self.window_queue.pop(0))
        return list(self.window_lines)

    def find_window(self, title: str, *, timeout: float = 0.0,
                    exact: bool = False) -> FakeWindow:
        if title != self.window.title:
            raise LookupError(title)
        return self.window

    def focus(self):
        self.calls.append(("focus",))
        return self.window

    def wait(self, seconds: float) -> None:
        self.calls.append(("wait", round(seconds, 3)))

    def click(self, x: int, y: int, **kwargs) -> None:
        self.calls.append(("click", int(x), int(y)))

    def double_click(self, x: int, y: int) -> None:
        self.calls.append(("double_click", int(x), int(y)))

    def move(self, x: int, y: int):
        self.calls.append(("move", int(x), int(y)))
        return int(x), int(y)

    def chord(self, keys, *, settle: float = 0.05) -> None:
        self.calls.append(("chord", keys))

    def type_text(self, text: str, **kwargs) -> None:
        self.calls.append(("type_text", text))

    def pixel(self, x: int, y: int) -> tuple[int, int, int]:
        return self.pixel_color

    def screenshot(self, path=None, *, window=None, region=None,
                   full_screen: bool = False):
        return FakeShot(self.window.rect, self.pixel_color)

    # ------------------------------------------------------------ assertions
    def clicks(self) -> list[tuple[int, int]]:
        return [(call[1], call[2]) for call in self.calls
                if call[0] == "click"]

    def action_names(self) -> list[str]:
        return [call[0] for call in self.calls]


def line(text: str, x: int, y: int, width: int = 80,
         height: int = 18) -> OcrLine:
    return OcrLine(text=text, x=x, y=y, width=width, height=height)


def simple_lines() -> list[OcrLine]:
    """OCR rows from the Simple / Custom dialog in probe11-type-simple.txt."""
    return [
        line("Hole", 1518, 2, 40, 20),
        line("X", 1789, 3, 18, 16),
        line("Simple", 1528, 40, 48, 20),
        line("Form", 1519, 78, 41, 17),
        line("Hole Size", 1505, 108, 60, 18),
        line("Custom", 1684, 108, 50, 18),
        line("Hole Diameter", 1505, 137, 90, 16),
        line("25", 1664, 136, 20, 16),
        line("mm", 1742, 141, 27, 11),
        line("Chamfer", 1530, 165, 63, 18),
        line("Position", 1519, 201, 61, 17),
        line("Specify Point (2)", 1507, 235, 116, 19),
        line("Project Point onto Target", 1522, 265, 153, 18),
        line("Direction", 1520, 298, 66, 17),
        line("Hole Direction", 1506, 330, 88, 16),
        line("Normal to Face", 1684, 330, 96, 16),
        line("Limit", 1519, 366, 40, 18),
        line("Depth Limit", 1506, 398, 71, 17),
        line("Value", 1664, 396, 58, 20),
        line("Hole Depth", 1505, 426, 71, 17),
        line("50", 1664, 425, 21, 17),
        line("Depth To", 1505, 452, 61, 19),
        line("Shoulder", 1663, 450, 80, 22),
        line("Tip Angle", 1505, 480, 61, 20),
        line("118", 1665, 480, 26, 16),
        line("Boolean", 1506, 548, 52, 16),
        line("Subtract", 1683, 547, 56, 17),
        line("Select Body (0)", 1506, 579, 111, 18),
        line("Settings", 1518, 619, 62, 18),
        line("Preview", 1517, 646, 51, 18),
        line("Show Result", 1707, 647, 75, 16),
        line("OK", 1608, 698, 24, 16),
        line("Apply", 1672, 697, 41, 21),
        line("Cancel", 1743, 697, 45, 18),
    ]


def threaded_lines() -> list[OcrLine]:
    """Threaded fields (probe12-type-threaded.txt), top row set to Simple."""
    return [
        line("Hole", 1518, 2, 40, 20),
        line("X", 1789, 3, 18, 16),
        line("Simple", 1528, 40, 48, 20),
        line("Form", 1519, 77, 41, 18),
        line("Standard", 1505, 108, 59, 18),
        line("Metric Coarse", 1664, 109, 88, 17),
        line("Size", 1504, 134, 30, 19),
        line("M10 x 1.5", 1665, 137, 61, 14),
        line("Radial Engage", 1505, 162, 90, 19),
        line("0.75", 1664, 163, 30, 16),
        line("Tap Drill Diameter", 1506, 190, 110, 17),
        line("8.5", 1664, 189, 23, 16),
        line("mm", 1742, 194, 26, 11),
        line("Thread Depth Type", 1505, 216, 118, 19),
        line("Custom", 1664, 218, 50, 15),
        line("Thread Depth", 1506, 243, 84, 19),
        line("15", 1664, 243, 21, 17),
        line("mm", 1742, 248, 27, 11),
        line("\u2611Thread Both Ends of Through Hole", 1523, 269, 209, 17),
        line("Left Handed", 1616, 291, 97, 19),
        line("Right Handed", 1522, 292, 87, 17),
        line("Relief", 1531, 319, 44, 16),
        line("Chamfer", 1531, 348, 62, 16),
        line("Position", 1520, 384, 59, 16),
        line("Specify Point (0)", 1507, 418, 116, 17),
        line("Project Point onto Target", 1523, 448, 152, 16),
        line("Direction", 1520, 481, 66, 16),
        line("Hole Direction", 1506, 512, 88, 16),
        line("Normal to Face", 1684, 513, 95, 15),
        line("Limit", 1519, 548, 40, 18),
        line("Relate Hole Depth To Thread Depth", 1523, 578, 214, 17),
        line("Depth Limit", 1506, 603, 71, 17),
        line("Value", 1662, 600, 61, 22),
        line("Hole Depth", 1505, 631, 71, 17),
        line("20", 1663, 629, 22, 17),
        line("mm", 1742, 635, 27, 11),
        line("Depth To", 1505, 658, 60, 17),
        line("Shoulder", 1663, 656, 79, 20),
        line("Tip Angle", 1505, 685, 61, 20),
        line("118", 1664, 685, 27, 16),
        line("Boolean", 1505, 752, 53, 18),
        line("Subtract", 1684, 753, 55, 16),
        line("Select Body (0)", 1507, 784, 110, 17),
        line("Settings", 1518, 824, 62, 19),
        line("Preview", 1516, 851, 53, 18),
        line("Show Result", 1707, 852, 75, 16),
        line("OK", 1608, 903, 24, 16),
        line("Apply", 1672, 903, 41, 21),
        line("Cancel", 1743, 903, 45, 17),
    ]


def series_lines() -> list[OcrLine]:
    """Hole Series dialog (probe12-type-hole-series.txt plus the Fit row)."""
    return [
        line("Hole", 1518, 2, 39, 20),
        line("X", 1787, 4, 20, 15),
        line("Hole Series", 1530, 42, 72, 15),
        line("Position", 1520, 77, 59, 17),
        line("Specify Point (0)", 1506, 111, 117, 20),
        line("Direction", 1521, 152, 65, 16),
        line("Hole Direction", 1505, 183, 89, 16),
        line("Normal to Face", 1684, 184, 95, 15),
        line("Specification", 1518, 219, 93, 19),
        line("End", 1631, 254, 29, 18),
        line("Start", 1521, 255, 35, 15),
        line("Middle", 1568, 255, 48, 16),
        line("Form and Dimensions", 1538, 289, 150, 14),
        line("Simple", 1666, 317, 47, 20),
        line("Form", 1520, 318, 37, 18),
        line("Screw Type", 1521, 346, 72, 20),
        line("General Screw Clea", 1649, 348, 116, 14),
        line("M10", 1648, 374, 32, 16),
        line("Screw Size", 1522, 375, 66, 15),
        line("Normal (H13)", 1648, 400, 84, 19),
        line("Fit", 1522, 402, 18, 15),
        line("Dimensions", 1547, 429, 82, 14),
        line("Start Chamfer", 1546, 454, 99, 17),
        line("End Chamfer", 1547, 481, 91, 17),
        line("Boolean", 1521, 550, 54, 18),
        line("Subtract", 1668, 551, 54, 16),
        line("Select Body (0)", 1522, 582, 111, 18),
        line("Settings", 1519, 757, 60, 19),
        line("Preview", 1517, 784, 52, 18),
        line("Show Result", 1707, 785, 74, 16),
        line("OK", 1608, 837, 24, 15),
        line("Apply", 1672, 834, 41, 22),
        line("Cancel", 1743, 835, 45, 18),
    ]


class HoleTestCase(unittest.TestCase):
    def make(self, lines: list[OcrLine] | None = None):
        from nxoperator.hole import HoleDialog

        window = FakeWindow()
        op = FakeOp(window, simple_lines() if lines is None else lines)
        dialog = HoleDialog(op, window)
        return op, dialog


class HoleExportTests(unittest.TestCase):
    def test_hole_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_hole", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.hole import (
            HOLE_BOOLEANS,
            HOLE_DEPTH_LIMITS,
            HOLE_DEPTH_TO,
            HOLE_DIRECTIONS,
            HOLE_GEAR_ITEMS,
            HOLE_SERIES_TABS,
            HOLE_SIZES,
            HOLE_TYPES,
        )

        self.assertEqual(HOLE_TYPES, ("Simple", "Counterbored", "Countersunk",
                                      "Tapered", "Threaded", "Hole Series"))
        self.assertEqual(HOLE_SIZES, ("Custom", "Drill Size", "Screw Clearance"))
        self.assertEqual(HOLE_DEPTH_LIMITS,
                         ("Value", "Until Selected", "Until Next",
                          "Through Body"))
        self.assertEqual(HOLE_DEPTH_TO, ("Shoulder", "Tip"))
        self.assertEqual(HOLE_DIRECTIONS, ("Normal to Face", "Along Vector"))
        self.assertEqual(HOLE_BOOLEANS, ("None", "Subtract"))
        self.assertEqual(HOLE_SERIES_TABS, ("Start", "Middle", "End"))
        self.assertIn("Save Favorite As...", HOLE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", HOLE_GEAR_ITEMS)

    def test_group_objects(self) -> None:
        from nxoperator.hole import (
            HoleBody,
            HoleBoolean,
            HoleCbore,
            HoleChamfer,
            HoleCheck,
            HoleChoice,
            HoleCsink,
            HoleDialog,
            HoleDialogOptions,
            HoleDirection,
            HoleFavoriteDialog,
            HoleFold,
            HoleFooter,
            HoleLimit,
            HoleMenu,
            HoleOptionalValue,
            HolePosition,
            HoleRelief,
            HoleSeries,
            HoleSettings,
            HoleSize,
            HoleTaper,
            HoleThread,
            HoleType,
            HoleValue,
            HoleVectorDialog,
        )

        for cls in (HoleDialog, HoleDialogOptions, HoleType, HoleSize,
                    HoleChoice, HoleValue, HoleCheck, HoleOptionalValue,
                    HoleChamfer, HoleRelief, HoleCbore, HoleCsink, HoleTaper,
                    HoleThread, HolePosition, HoleDirection, HoleVectorDialog,
                    HoleLimit, HoleBody, HoleBoolean, HoleSettings, HoleFooter,
                    HoleSeries, HoleFold, HoleFavoriteDialog, HoleMenu):
            self.assertTrue(isinstance(cls, type))

    def test_label_and_menu_keys(self) -> None:
        from nxoperator.hole import _canonical, _first_number, _label_key, _menu_key

        self.assertEqual(_label_key("\u2611Preview"), "preview")
        self.assertEqual(_label_key("C-Bore Diameter"), "cborediameter")
        self.assertEqual(_label_key("Select Body (2)"), "selectbody(2)")
        self.assertEqual(_menu_key("Save Favorite As.."), "SaveFavoriteAs")
        self.assertEqual(_first_number("0.010 mm"), 0.01)
        self.assertIsNone(_first_number("Hole Depth"))
        self.assertEqual(_canonical("Screw Clearan", ("Custom", "Drill Size",
                                                      "Screw Clearance")),
                         "Screw Clearance")
        self.assertIsNone(_canonical("Bogus", ("Simple", "Threaded")))

    def test_group_attributes_and_aliases(self) -> None:
        _op, dialog = HoleTestCase().make()
        for name in ("type", "form", "hole_size", "standard", "size", "fit",
                     "screw_type", "screw_size", "diameter", "clearance",
                     "cbore", "csink", "taper", "thread", "chamfer", "relief",
                     "position", "direction", "limit", "boolean", "settings",
                     "footer", "dialog_options", "hole_series"):
            self.assertTrue(hasattr(dialog, name), name)
        self.assertIs(dialog.form, dialog.hole_size)
        self.assertIs(dialog.clearance, dialog.diameter)


class HoleReadTests(unittest.TestCase):
    def test_modes_and_values(self) -> None:
        _op, dialog = HoleTestCase().make()
        self.assertEqual(dialog.type.mode(), "Simple")
        self.assertFalse(dialog.type.shortcuts_shown())
        self.assertEqual(dialog.form.mode(), "Custom")
        self.assertEqual(dialog.diameter.value(), 25.0)
        self.assertEqual(dialog.limit.depth_limit.mode(), "Value")
        self.assertEqual(dialog.limit.hole_depth.value(), 50.0)
        self.assertEqual(dialog.limit.depth_to.mode(), "Shoulder")
        self.assertEqual(dialog.limit.tip_angle.value(), 118.0)
        self.assertEqual(dialog.direction.mode(), "Normal to Face")
        self.assertEqual(dialog.boolean.mode(), "Subtract")
        self.assertEqual(dialog.boolean.body_count(), 0)
        self.assertEqual(dialog.position.count(), 2)
        self.assertEqual(dialog.position.points(), 2)

    def test_threaded_modes_and_values(self) -> None:
        _op, dialog = HoleTestCase().make(threaded_lines())
        self.assertEqual(dialog.thread.standard.mode(), "Metric Coarse")
        self.assertEqual(dialog.thread.size.mode(), "M10 x 1.5")
        self.assertEqual(dialog.thread.radial_engage.value(), 0.75)
        self.assertEqual(dialog.thread.tap_drill_diameter.value(), 8.5)
        self.assertEqual(dialog.thread.depth_type.mode(), "Custom")
        self.assertEqual(dialog.thread.depth.value(), 15.0)
        self.assertTrue(dialog.thread.both_ends_checked())
        self.assertEqual(dialog.thread.standard.mode(), "Metric Coarse")
        self.assertEqual(dialog.limit.hole_depth.value(), 20.0)
        self.assertTrue(dialog.limit.relate_thread_depth.checked() is False)

    def test_ocr_retry_returns_full_reading(self) -> None:
        from nxoperator.hole import HoleDialog

        window = FakeWindow()
        op = FakeOp(window, simple_lines())
        op.window_queue = [[], [line("Hole", 1518, 2, 40, 20)],
                           simple_lines()]
        dialog = HoleDialog(op, window)
        dialog.window_queue = op.window_queue
        lines = dialog.read_lines()
        self.assertEqual(len(lines), len(simple_lines()))
        self.assertEqual(len(op.window_queue), 0)

    def test_open_uses_existing_window(self) -> None:
        import nxoperator.hole as hole_module

        window = FakeWindow()
        op = FakeOp(window, simple_lines())
        original = hole_module.windows
        hole_module.windows = lambda: [window]
        try:
            dialog = hole_module.HoleDialog.open(op)
            self.assertIs(dialog.window, window)
            self.assertTrue(dialog.exists())
        finally:
            hole_module.windows = original


class HoleActionTests(unittest.TestCase):
    def test_numeric_set_clears_then_types(self) -> None:
        op, dialog = HoleTestCase().make()
        dialog.diameter.set(12.5)
        actions = [call for call in op.calls if call[0] not in ("wait", "focus")]
        self.assertEqual(actions[0], ("double_click", 1674, 144))
        self.assertEqual(actions[1], ("chord", "home"))
        self.assertEqual(actions[2], ("chord", "shift+end"))
        self.assertEqual(actions[3], ("chord", "delete"))
        self.assertEqual(actions[4], ("type_text", "12.5"))
        self.assertEqual(actions[5], ("chord", "enter"))

    def test_choice_menu_and_choose(self) -> None:
        op, dialog = HoleTestCase().make()
        op.full_lines = [
            line("Custom", 1680, 130, 55, 22),
            line("Drill Size", 1679, 150, 61, 21),
            line("Screw Clearance", 1681, 171, 103, 20),
            line("Show Shortcuts", 1678, 189, 102, 23),
        ]
        menu = dialog.form.open_menu()
        self.assertIn("Drill Size", menu.items)
        menu.close()
        dialog.form.set_mode("Screw Clearance")
        self.assertIn((1732, 181), op.clicks())

    def test_menu_choose_accepts_truncated_ocr(self) -> None:
        from nxoperator.hole import HoleMenu

        op, dialog = HoleTestCase().make()
        menu = HoleMenu(dialog, 346,
                        [line("General Screw Clea", 1649, 348, 116, 14)],
                        (0, 0))
        menu.choose("General Screw Clearance")
        self.assertIn((1707, 355), op.clicks())

    def test_depth_limit_set_alias(self) -> None:
        op, dialog = HoleTestCase().make()
        op.full_lines = [
            line("Until Selected", 1677, 440, 91, 20),
            line("Through Body", 1662, 478, 111, 25),
            line("Show Shortcuts", 1680, 502, 98, 17),
        ]
        dialog.limit.depth_limit.set("Through Body")
        self.assertIn((1717, 490), op.clicks())

    def test_type_menu_and_switch(self) -> None:
        op, dialog = HoleTestCase().make(threaded_lines())
        op.full_lines = [
            line("Simple", 1523, 61, 53, 25),
            line("Counterbored", 1525, 82, 91, 21),
            line("Countersunk", 1526, 102, 83, 21),
            line("Tapered", 1523, 121, 62, 24),
            line("Threaded", 1507, 140, 85, 24),
            line("Hole Series", 1506, 161, 96, 24),
            line("Show Shortcuts", 1523, 183, 101, 20),
        ]
        menu = dialog.type.open_menu()
        self.assertIn("Threaded", menu.items)
        self.assertIn("Show Shortcuts", menu.items)
        menu.close()
        dialog.type.set_mode("Threaded")
        self.assertIn((1549, 152), op.clicks())

    def test_type_shortcuts_flow(self) -> None:
        lines = [item for item in threaded_lines()
                 if not (item.text == "Simple" and item.y < 60)]
        op, dialog = HoleTestCase().make(lines)
        self.assertTrue(dialog.type.shortcuts_shown())
        op.popup_queue = [
            [line("Hide Shortcuts", 1523, 60, 101, 20)],
            [line("Simple", 1523, 61, 53, 25),
             line("Threaded", 1507, 140, 85, 24),
             line("Show Shortcuts", 1523, 183, 101, 20)],
        ]
        dialog.type.set_mode("Threaded")
        self.assertIn((1549, 152), op.clicks())
        self.assertEqual(op.popup_queue, [])

    def test_type_form_wait_ignores_common_hole_size(self) -> None:
        op, dialog = HoleTestCase().make()
        op.window_lines = simple_lines() + [
            line("C-Bore Diameter", 1505, 164, 103, 16),
        ]
        self.assertTrue(dialog.type._wait_form("Counterbored"))

    def test_checkbox_from_decoration_and_pixels(self) -> None:
        op, dialog = HoleTestCase().make()
        op.window_lines = [
            line("Hole", 1518, 2, 40, 20),
            line("\u2611Preview", 1516, 646, 60, 18),
            line("Show Result", 1707, 647, 75, 16),
        ]
        self.assertTrue(dialog.footer.preview_enabled())
        op.window_lines = [
            line("Hole", 1518, 2, 40, 20),
            line("Preview", 1516, 646, 53, 18),
            line("Show Result", 1707, 647, 75, 16),
        ]
        self.assertFalse(dialog.footer.preview_enabled())
        op.pixel_color = (0, 0, 255)
        self.assertTrue(dialog.footer.preview_enabled())

    def test_toggle_preview_clicks_checkbox(self) -> None:
        op, dialog = HoleTestCase().make()
        dialog.footer.toggle_preview()
        self.assertIn((1503, 655), op.clicks())

    def test_position_actions(self) -> None:
        op, dialog = HoleTestCase().make()
        self.assertEqual(dialog.position.select_point(900, 300), 2)
        self.assertIn((900, 300), op.clicks())
        dialog.position.sketch_section()
        self.assertIn((1753, 244), op.clicks())
        dialog.position.clear()
        self.assertIn((1723, 244), op.clicks())
        dialog.position.toggle_project_point()
        self.assertIn((1508, 274), op.clicks())

    def test_infer_points_menu_outside_dialog(self) -> None:
        op, dialog = HoleTestCase().make()
        op.full_lines = [
            line("Infer Points", 798, 220, 62, 21),
            line("Infer Points", 810, 248, 80, 20),
            line("Cursor Location", 810, 270, 110, 20),
        ]
        self.assertEqual(dialog.position.infer_points(), "Infer Points")
        menu = dialog.position.infer_points_menu()
        self.assertIn("Cursor Location", menu.items)
        self.assertIn((940, 230), op.clicks())

    def test_chamfer_expand_and_value(self) -> None:
        op, dialog = HoleTestCase().make()
        self.assertFalse(dialog.chamfer.expanded())
        dialog.chamfer.expand()
        self.assertIn((1561, 174), op.clicks())
        op.window_lines = [
            line("Hole", 1518, 2, 40, 20),
            line("Chamfer", 1530, 165, 63, 18),
            line("Start Chamfer", 1533, 195, 84, 16),
            line("End Chamfer", 1532, 218, 80, 16),
            line("Chamfer Offset", 1533, 245, 90, 16),
            line("1.5", 1664, 244, 25, 16),
            line("Preview", 1517, 270, 51, 18),
        ]
        self.assertTrue(dialog.chamfer.expanded())
        self.assertEqual(dialog.chamfer.start.value(), 1.5)

    def test_chamfer_set_enables_and_types(self) -> None:
        op, dialog = HoleTestCase().make()
        op.window_lines = [
            line("Hole", 1518, 2, 40, 20),
            line("Chamfer", 1530, 165, 63, 18),
            line("Start Chamfer", 1533, 195, 84, 16),
            line("Chamfer Offset", 1533, 245, 90, 16),
            line("1.5", 1664, 244, 25, 16),
            line("Preview", 1517, 270, 51, 18),
        ]
        dialog.chamfer.start.set(2.5)
        self.assertIn((1519, 203), op.clicks())        # checkbox
        self.assertIn(("double_click", 1676, 252), op.calls)
        self.assertIn(("type_text", "2.5"), op.calls)

    def test_settings_expand(self) -> None:
        op, dialog = HoleTestCase().make()
        self.assertFalse(dialog.settings.expanded())
        dialog.settings.expand()
        self.assertIn((1549, 628), op.clicks())

    def test_series_tabs_and_fields(self) -> None:
        op, dialog = HoleTestCase().make(series_lines())
        self.assertEqual(dialog.hole_series.tabs(), ["Start", "Middle", "End"])
        self.assertEqual(dialog.hole_series.form.mode(), "Simple")
        self.assertEqual(dialog.hole_series.screw_type.mode(),
                         "General Screw Clea")
        self.assertEqual(dialog.hole_series.screw_size.mode(), "M10")
        self.assertEqual(dialog.hole_series.fit.mode(), "Normal (H13)")
        dialog.hole_series.select_tab("Middle")
        self.assertIn((1592, 263), op.clicks())
        self.assertEqual(dialog.hole_series.current_tab(), "Middle")
        self.assertIsNone(dialog.hole_series.dimensions.expanded())

    def test_dialog_options_gear_menu(self) -> None:
        op, dialog = HoleTestCase().make()
        op.full_lines = [
            line("Dialog Options", 1509, 37, 98, 24),
            line("Hide Collapsed Groups", 1521, 79, 130, 23),
            line("Save Favorite", 1520, 114, 80, 21),
            line("Save Favorite As...", 1520, 139, 103, 20),
            line("Collapse Dialog", 1522, 171, 89, 21),
            line("Reset", 1521, 205, 38, 19),
            line("Help", 1499, 226, 58, 25),
            line("Position", 1504, 259, 77, 21),
        ]
        menu = dialog.dialog_options.open_menu()
        self.assertIn("Hide Collapsed Groups", menu.items)
        self.assertIn("Collapse Dialog", menu.items)
        self.assertNotIn("Position", menu.items)
        self.assertIn((1507, 12), op.clicks())
        menu.close()
        dialog.dialog_options.toggle_collapsed_groups()
        self.assertIn((1586, 90), op.clicks())

    def test_body_selection(self) -> None:
        op, dialog = HoleTestCase().make()
        self.assertEqual(dialog.boolean.select_body_at(1000, 400), 0)
        self.assertIn((1000, 400), op.clicks())
        dialog.boolean.activate_body()
        self.assertIn((1561, 588), op.clicks())


if __name__ == "__main__":
    unittest.main()
