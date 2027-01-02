from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import (  # noqa: E402
    ToolPathGraphDialog,
    open_tool_path_graph,
)
from nxoperator.tool_path_graph import (  # noqa: E402
    TOOL_PATH_GRAPH_AXIS_TITLES,
    TOOL_PATH_GRAPH_DATA_SOURCES,
    TOOL_PATH_GRAPH_TOOLBAR_ITEMS,
)


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 20
    height: int = 16

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Rect:
    def __init__(self, x=1160, y=209, width=672, height=575):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, rect=None, handle=303):
        self.title = "Tool Path Graph"
        self.rect = rect or Rect()
        self.process = "ugraf.exe"
        self.handle = handle


AXIS = {"Feed": "Feed [mm/min]", "Removed Volume": "Removed Volume [mm3]",
        "Material Removal Rate": "Material Removal Rate [mm3/min]"}
Y_TICKS = {"Feed": ["250.0", "200.0", "150.0", "100.0", "50.0", "0.0"],
           "Removed Volume": ["0.0000"] * 6,
           "Material Removal Rate": ["0.0000"] * 6}


def build_lines(state: dict) -> list[Line]:
    """OCR of the observed NX 2606 Tool Path Graph window for a state."""
    win = state["win"]
    r = win.rect
    lines = [Line("Tool Path Graph", r.x + 5, r.y + 4, 105, 23)]
    if not state.get("expanded", True):
        lines += [Line("Graph", r.x + 11, r.y + 30, 64, 22),
                  Line("Close", r.x + r.width - 72, r.y + 62, 43, 19)]
        return lines
    lines += [
        Line("Graph", r.x + 11, r.y + 30, 64, 22),
        Line("Data Source", r.x + 11, r.y + 62, 79, 20),
        Line(state.get("value", "Feed")[:24], r.x + 90, r.y + 61, 40, 22),
    ]
    if state.get("dropdown"):
        lines += [Line("Feed", r.x + 90, r.y + 85, 36, 19),
                  Line("Removed Volume", r.x + 87, r.y + 104, 118, 19),
                  Line("Material Removal Rate", r.x + 89, r.y + 123, 141, 20)]
    if state.get("menu"):
        lines += [Line("Show Menu", r.x + r.width - 80, r.y + 41, 77, 21),
                  Line("Close", r.x + r.width - 54, r.y + 64, 34, 15)]
    if state.get("submenu"):
        lines += [Line("Help", r.x + r.width - 57, r.y + 26, 35, 23),
                  Line("Close", r.x + r.width - 56, r.y + 61, 37, 18)]
    if state.get("tooltip"):
        label, x = state["tooltip"]
        lines.append(Line(label, x, r.y + 102, 70, 20))
    if state.get("has_plot", True):
        value = state.get("value", "Feed")
        lines.append(Line(AXIS[value], r.x + 31, r.y + 107, 77, 21))
        ys = Y_TICKS[value]
        for i, text in enumerate(ys):
            lines.append(Line(text, r.x + 84, r.y + 137 + i * 51, 40, 17))
        for i in range(11):
            lines.append(Line(str(i * 10), r.x + 123 + i * 47, r.y + 411, 20, 16))
        lines.append(Line("Event Index", r.x + 572, r.y + 428, 62, 14))
    lines.append(Line("Close", r.x + r.width - 72, r.y + r.height - 39, 43, 19))
    return lines


class FakeOp:
    def __init__(self, state, lines_fn=None):
        self.state = state
        self.lines_fn = lines_fn or (lambda: build_lines(state))
        self.actions = []
        self.click_handlers = []
        self.move_handlers = []
        self.drag_handlers = []

    def ocr(self, **kwargs):
        return list(self.lines_fn())

    def click(self, x, y, **kwargs):
        self.actions.append(("click", int(x), int(y), kwargs.get("button", "left")))
        for handler in list(self.click_handlers):
            handler(int(x), int(y))

    def right_click(self, x, y):
        self.actions.append(("right_click", int(x), int(y)))

    def double_click(self, x, y, **kwargs):
        self.actions.append(("double_click", int(x), int(y)))

    def drag(self, x1, y1, x2, y2, **kwargs):
        self.actions.append(("drag", int(x1), int(y1), int(x2), int(y2)))
        for handler in list(self.drag_handlers):
            handler(int(x1), int(y1), int(x2), int(y2))

    def move(self, x, y):
        self.actions.append(("move", int(x), int(y)))
        for handler in list(self.move_handlers):
            handler(int(x), int(y))

    def scroll(self, notches, at=None, **kwargs):
        self.actions.append(("scroll", int(notches), at))

    def wait(self, seconds=0):
        self.actions.append(("wait", seconds))

    def chord(self, key, **kwargs):
        self.actions.append(("key", key))

    def type_text(self, text, **kwargs):
        self.actions.append(("type", text))

    def focus(self):
        self.actions.append(("focus",))
        return True


def make(**overrides):
    state = {"win": Win(), "value": "Feed", "expanded": True, "has_plot": True}
    state.update(overrides)
    return state, FakeOp(state)


class ToolPathGraphOfflineTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(TOOL_PATH_GRAPH_DATA_SOURCES,
                         ("Feed", "Removed Volume", "Material Removal Rate"))
        self.assertEqual(TOOL_PATH_GRAPH_TOOLBAR_ITEMS,
                         ("Shift Left", "Shift Right", "Zoom In", "Zoom Out"))
        self.assertEqual(set(TOOL_PATH_GRAPH_AXIS_TITLES), set(TOOL_PATH_GRAPH_DATA_SOURCES))
        self.assertEqual(TOOL_PATH_GRAPH_AXIS_TITLES["Feed"], "Feed [mm/min]")
        self.assertEqual(TOOL_PATH_GRAPH_AXIS_TITLES["Removed Volume"], "Removed Volume [mm3]")
        self.assertEqual(TOOL_PATH_GRAPH_AXIS_TITLES["Material Removal Rate"],
                         "Material Removal Rate [mm3/min]")

    def test_open_returns_existing_window(self):
        state, op = make()
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog.open(op)
            self.assertEqual(d.rect(), (1160, 209, 672, 575))
        self.assertEqual([a for a in op.actions if a[0] == "click"], [])

    def test_open_click_ribbon_icon(self):
        state, op = make(has_plot=False)
        state["win"].rect = Rect(0, 0, 10, 10)
        opened = {"value": False}

        def click(x, y):
            if (x, y) == (1120, 98):
                opened["value"] = True
                state["win"].rect.__init__()

        op.click_handlers.append(click)
        extra = [Line("Home", 60, 38, 40, 18), Line("Graph", 1112, 118, 40, 17)]

        def lines():
            rows = build_lines(state)
            return rows + extra

        op.lines_fn = lines
        with patch("nxoperator.tool_path_graph.windows",
                   side_effect=lambda: [state["win"]] if opened["value"] else []):
            d = ToolPathGraphDialog.open(op, timeout=2.0)
            self.assertEqual(d.rect(), (1160, 209, 672, 575))
        self.assertTrue(opened["value"])
        self.assertIn(("click", 1120, 98, "left"), op.actions)

    def test_open_selects_operation_row_first(self):
        state, op = make()
        state["win"].rect = Rect(0, 0, 10, 10)
        opened = {"value": False}

        def click(x, y):
            if (x, y) == (1120, 98):
                opened["value"] = True
                state["win"].rect.__init__()

        op.click_handlers.append(click)
        op.lines_fn = lambda: build_lines(state) + [Line("Graph", 1112, 118, 40, 17)]
        with patch("nxoperator.tool_path_graph.windows",
                   side_effect=lambda: [state["win"]] if opened["value"] else []):
            ToolPathGraphDialog.open(op, row=(190, 334), timeout=2.0)
        clicks = [a for a in op.actions if a[0] == "click"]
        self.assertEqual(clicks[0][:3], ("click", 190, 334))

    def test_data_source_value(self):
        state, op = make(value="Material Removal Rate")
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertEqual(d.data_source.value(), "Material Removal Rate")
            self.assertEqual(d.data_source.options(), TOOL_PATH_GRAPH_DATA_SOURCES)
            self.assertEqual(d.data_source.items(), [])

    def test_data_source_set_uses_visible_option(self):
        state, op = make()

        def click(x, y):
            if y < 290:
                state["dropdown"] = True
                return
            if 1200 <= x <= 1450:
                # rows: Feed ~ y 303, Removed Volume ~ 322, MRR ~ 341
                index = round((y - 303) / 19)
                state["value"] = TOOL_PATH_GRAPH_DATA_SOURCES[max(0, min(2, index))]
                state["dropdown"] = False

        op.click_handlers.append(click)
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertEqual(d.data_source.items(), [])
            op.state["dropdown"] = False
            # open the list for the items() check
            state["dropdown"] = True
            d.invalidate()
            self.assertEqual(d.data_source.items(), list(TOOL_PATH_GRAPH_DATA_SOURCES))
            state["dropdown"] = False
            d.invalidate()
            self.assertEqual(d.data_source.set("Material Removal Rate"), "Material Removal Rate")
            self.assertEqual(d.plot.axis_title(), "Material Removal Rate [mm3/min]")
            self.assertTrue(d.plot.has_plot())

    def test_data_source_set_same_value_no_click(self):
        state, op = make(value="Feed")
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            before = len(op.actions)
            self.assertEqual(d.data_source.set("Feed"), "Feed")
            self.assertEqual(len(op.actions), before)
            with self.assertRaises(ValueError):
                d.data_source.set("Speeds")

    def test_data_source_keyboard_fallback_row_point(self):
        state, op = make()
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertEqual(d.data_source.row_point("Feed"), (1291, 304))
            self.assertEqual(d.data_source.row_point("Removed Volume"), (1291, 323))
            self.assertEqual(d.data_source.row_point("Material Removal Rate"), (1291, 342))

    def test_toolbar_centers_and_tooltips(self):
        state, op = make()
        r = state["win"].rect

        def move(x, y):
            # the fake shows the tooltip caption of the hovered button
            labels = {1442: "Shift Left", 1476: "Shift Right",
                      1508: "Zoom In", 1543: "Zoom Out"}
            label = labels.get(x)
            state["tooltip"] = (label, x) if label else None

        op.move_handlers.append(move)
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertEqual(d.toolbar.shift_left.center(), (1442, 284))
            self.assertEqual(d.toolbar.shift_right.center(), (1476, 284))
            self.assertEqual(d.toolbar.zoom_in.center(), (1508, 284))
            self.assertEqual(d.toolbar.zoom_out.center(), (1543, 284))
            self.assertEqual(d.toolbar.items(), list(TOOL_PATH_GRAPH_TOOLBAR_ITEMS))
            self.assertEqual(d.toolbar.shift_left.tooltip(), "Shift Left")
            self.assertEqual(d.toolbar.zoom_in.tooltip(), "Zoom In")
            op.move_handlers.remove(move)
            tips = {}
            # simpler: verify each button centre hover is recorded
            op.click_handlers.clear()
            d.toolbar.zoom_out.click()
            self.assertIn(("click", 1543, 284, "left"), op.actions)

    def test_plot_state_feed(self):
        state, op = make()
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            s = d.state()
        self.assertEqual(s["data_source"], "Feed")
        self.assertEqual(s["axis_title"], "Feed [mm/min]")
        self.assertEqual(s["axis_unit"], "mm/min")
        self.assertEqual(s["x_label"], "Event Index")
        self.assertEqual(s["x_ticks"], [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        self.assertEqual(s["y_ticks"], [250.0, 200.0, 150.0, 100.0, 50.0, 0.0])
        self.assertTrue(s["has_plot"])
        self.assertEqual(s["rect"], [1160, 209, 672, 575])
        series = d.plot.series()
        self.assertEqual((series.y_min, series.y_max), (0.0, 250.0))
        self.assertFalse(series.empty)

    def test_plot_state_zero_sources(self):
        for value, title in (("Removed Volume", "Removed Volume [mm3]"),
                             ("Material Removal Rate", "Material Removal Rate [mm3/min]")):
            state, op = make(value=value)
            with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
                d = ToolPathGraphDialog(op, state["win"])
                self.assertEqual(d.plot.axis_title(), title)
                self.assertTrue(d.plot.has_plot())
                self.assertEqual(d.plot.y_ticks(), [0.0] * 6)
                self.assertEqual(d.plot.series().y_max, 0.0)

    def test_plot_empty_without_selection(self):
        state, op = make(has_plot=False)
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertFalse(d.plot.has_plot())
            self.assertTrue(d.plot.is_empty())
            self.assertIsNone(d.plot.axis_title())
            self.assertEqual(d.plot.y_ticks(), [])
            self.assertEqual(d.plot.x_ticks(), [])
            self.assertIsNone(d.plot.x_label())

    def test_plot_frame_and_pointer_probes(self):
        state, op = make()
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertEqual(d.plot.frame(), (1180, 309, 1795, 727))
            self.assertEqual(d.plot.point(0.5, 0.5), (1488, 518))
            d.plot.hover(0.5, 0.5)
            d.plot.click(0.4, 0.4)
            d.plot.right_click(0.6, 0.5)
            d.plot.drag(0.2, 0.8, 0.8, 0.2)
            d.plot.wheel(3)
        kinds = [a[0] for a in op.actions]
        self.assertIn("move", kinds)
        self.assertIn("click", kinds)
        self.assertIn("right_click", kinds)
        self.assertIn("drag", kinds)
        self.assertIn("scroll", kinds)
        self.assertIn(("click", 1426, 476, "left"), op.actions)
        self.assertIn(("right_click", 1549, 518), op.actions)

    def test_group_collapse_and_expand(self):
        state, op = make()

        def click(x, y):
            if abs(x - (state["win"].rect.x + 26)) <= 12 and abs(y - (state["win"].rect.y + 39)) <= 12:
                if state.get("expanded", True):
                    state["expanded"] = False
                    state["win"].rect.height = 102
                else:
                    state["expanded"] = True
                    state["win"].rect.height = 575

        op.click_handlers.append(click)
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertTrue(d.group.is_expanded())
            self.assertTrue(d.group.collapse())
            self.assertFalse(d.group.is_expanded())
            self.assertEqual(d.rect(), (1160, 209, 672, 102))
            self.assertIsNone(d.data_source.value())
            self.assertTrue(d.group.expand())
            self.assertTrue(d.group.is_expanded())
            self.assertEqual(d.rect(), (1160, 209, 672, 575))

    def test_gear_menu_submenu_and_close(self):
        state, op = make()
        r = state["win"].rect

        def click(x, y):
            if abs(x - (r.x + r.width - 60)) <= 14 and abs(y - (r.y + 13)) <= 12:
                state["menu"] = True
                return
            if state.get("menu") and abs(y - (r.y + 51)) <= 12:
                state["menu"] = False
                return
            if state.get("menu") and abs(y - (r.y + 72)) <= 12 and state.get("submenu"):
                state["menu"] = state["submenu"] = False
                state["closed"] = True
                return

        def move(x, y):
            if state.get("menu") and abs(x - (r.x + r.width - 42)) <= 30 \
                    and abs(y - (r.y + 51)) <= 12:
                state["submenu"] = True

        op.click_handlers.append(click)
        op.move_handlers.append(move)
        with patch("nxoperator.tool_path_graph.windows",
                   side_effect=lambda: [] if state.get("closed") else [state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertEqual(d.gear.items(), [])
            self.assertEqual(d.gear.open_menu(), ["Show Menu", "Close"])
            self.assertEqual(d.gear.show_menu_center()[1], 260)
            self.assertEqual(d.gear.hover_show_menu(), ["Help", "Close"])
            self.assertTrue(d.gear.close())
            self.assertFalse(d.is_open())

    def test_footer_close_button(self):
        state, op = make()

        def click(x, y):
            r = state["win"].rect
            if abs(x - (r.x + r.width - 51)) <= 25 and abs(y - (r.y + r.height - 29)) <= 12:
                state["closed"] = True

        op.click_handlers.append(click)
        with patch("nxoperator.tool_path_graph.windows",
                   side_effect=lambda: [] if state.get("closed") else [state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertTrue(d.close_button())
            self.assertFalse(d.is_open())

    def test_title_help_close_and_dismiss(self):
        state, op = make()
        r = state["win"].rect
        op.click_handlers.append(lambda x, y: state.__setitem__("closed", True)
                           if abs(x - (r.x + r.width - 12)) <= 6 else None)
        with patch("nxoperator.tool_path_graph.windows",
                   side_effect=lambda: [] if state.get("closed") else [state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            d.help()
            self.assertIn(("click", 1797, 222, "left"), op.actions)
            self.assertTrue(d.close())
        state2, op2 = make()
        with patch("nxoperator.tool_path_graph.windows", return_value=[state2["win"]]):
            d2 = ToolPathGraphDialog(op2, state2["win"])
            d2.dismiss()
        self.assertIn(("key", "esc"), op2.actions)

    def test_move_and_resize(self):
        state, op = make()
        r = state["win"].rect

        def drag(x1, y1, x2, y2):
            if abs(y1 - (r.y + r.height - 2)) <= 3:
                r.height += y2 - y1
            elif x1 >= r.x + r.width - 4:
                r.width += x2 - x1
            else:
                r.x += x2 - x1
                r.y += y2 - y1

        op.drag_handlers.append(drag)
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = ToolPathGraphDialog(op, state["win"])
            self.assertEqual(d.move_to(x=660, y=209), (660, 209, 672, 575))
            self.assertEqual(d.resize_width(width=592), (660, 209, 592, 575))
            self.assertEqual(d.resize_height(height=500), (660, 209, 592, 500))
            # the graph controls follow the moved/resized window
            self.assertEqual(d.gear.center(), (660 + 592 - 60, 209 + 13))
            self.assertEqual(d.data_source.row_point("Feed"), (660 + 11 + 120, 209 + 62 + 33))

    def test_module_open_helper_and_exports(self):
        state, op = make()
        with patch("nxoperator.tool_path_graph.windows", return_value=[state["win"]]):
            d = open_tool_path_graph(op)
            self.assertIsInstance(d, ToolPathGraphDialog)
            self.assertTrue(d.gear.center()[0] > 0)


if __name__ == "__main__":
    unittest.main()
