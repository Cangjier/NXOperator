from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.validity_report import (  # noqa: E402
    VALIDITY_REPORT_COLUMNS,
    VALIDITY_REPORT_FILTER_OPERATORS,
    VALIDITY_REPORT_STATUS_COLUMNS,
    ValidityReportCell,
    ValidityReportTable,
    ValidityReportWindow,
    _canonical_column,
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
    def __init__(self, x=730, y=0, width=1032, height=378):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Operation Validity Report", rect=None, handle=202):
        self.title = title
        self.rect = rect or Rect()
        self.process = "ugraf.exe"
        self.handle = handle

    def focus(self):
        return True


class FakeShot:
    """A black/white screen with explicit coloured cells."""

    def __init__(self, marks=None, width=1832, height=1026):
        self.rect = SimpleNamespace(x=0, y=0, width=width, height=height)
        self.width = width
        self.height = height
        self.marks = marks or {}

    def pixel(self, x, y):
        for (x0, y0, x1, y1), colour in self.marks.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return colour
        return (255, 255, 255)


class FakeOp:
    def __init__(self, lines, shot=None):
        self._lines = list(lines)
        self.actions = []
        self.shot = shot or FakeShot()

    def ocr(self, **kwargs):
        return list(self._lines)

    def click(self, x, y, **kwargs):
        self.actions.append(("click", int(x), int(y), kwargs.get("button", "left")))

    def double_click(self, x, y, **kwargs):
        self.actions.append(("double_click", int(x), int(y)))

    def drag(self, x1, y1, x2, y2, **kwargs):
        self.actions.append(("drag", int(x1), int(y1), int(x2), int(y2)))

    def wait(self, seconds=0):
        self.actions.append(("wait", seconds))

    def chord(self, key, **kwargs):
        self.actions.append(("key", key))

    def type_text(self, text, **kwargs):
        self.actions.append(("type", text))

    def move(self, x, y):
        self.actions.append(("move", int(x), int(y)))

    def focus(self):
        self.actions.append(("focus",))
        return True

    def screenshot_full(self, *args, **kwargs):
        return self.shot


# Observed NX 2606 Operation Validity Report window (x=730, 1032x378) with the
# FACE_MILL_MIDPASS operation selected and the table scrolled to the left.
REPORT_LINES = [
    Line("Operation Validity Report", 731, 0, 196, 24),
    Line("Validity Status", 741, 30, 118, 20),
    Line("Name", 749, 63, 42, 18),
    Line("Summary", 948, 60, 64, 24),
    Line("Gouge", 1072, 60, 51, 24),
    Line("Tool Part Collision", 1198, 61, 116, 20),
    Line("Tool IPW Collision", 1324, 61, 117, 20),
    Line("Tool Rapid IPW C... Machine Collision", 1446, 62, 237, 18),
    Line("Machine Axis Limi... Has Tool Path", 1697, 62, 214, 18),
    Line("PROGRAM", 778, 83, 71, 17),
    Line("FACE_MILL_MIDPASS", 783, 102, 128, 17),
    Line("Close", 1691, 343, 42, 22),
    Line("Name", 20, 20, 40, 16),  # outside the window: ignored
]

# Right scrolled state (scroll offset 575 px) before freezing.
SCROLLED_LINES = [
    Line("Operation Validity Report", 731, 0, 196, 24),
    Line("Validity Status", 741, 30, 118, 20),
    Line("Tool IPW Collision", 747, 61, 115, 20),
    Line("Tool Rapid IPW C... Machine Collision", 874, 62, 234, 18),
    Line("Machine Axis Limi... Has Tool Path", 1122, 62, 213, 18),
    Line("Suspect Path", 1372, 61, 82, 20),
    Line("Feeds and Speeds", 1497, 61, 118, 20),
    Line("Robot Rules Appl...", 1623, 61, 127, 20),
    Line("PROGRAM", 778, 83, 71, 17),
    Line("FACE_MILL_MIDPASS", 783, 102, 128, 17),
]

CONTEXT_MENU_LINES = [
    Line("Configure Columns...", 796, 78, 114, 17),
    Line("Filter....", 793, 109, 45, 21),
    Line("Find...", 793, 134, 41, 18),
    Line("Freeze", 794, 192, 43, 18),
]

FILTERED_MENU_LINES = [
    Line("Configure Columns...", 796, 78, 114, 17),
    Line("Filter....", 793, 109, 45, 21),
    Line("Find...", 793, 134, 41, 18),
    Line("Clear Filters", 794, 158, 69, 17),
    Line("Freeze", 794, 192, 43, 18),
]


class ValidityReportStaticTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(len(VALIDITY_REPORT_COLUMNS), 12)
        self.assertEqual(VALIDITY_REPORT_COLUMNS[0], "Name")
        self.assertEqual(len(VALIDITY_REPORT_STATUS_COLUMNS), 11)
        self.assertIn("Machine Axis Limit Violation", VALIDITY_REPORT_COLUMNS)
        self.assertIn("Robot Rules Applied", VALIDITY_REPORT_COLUMNS)
        self.assertIn("Does Not Contain", VALIDITY_REPORT_FILTER_OPERATORS)

    def test_canonical_column(self):
        self.assertEqual(_canonical_column("Gouge"), "Gouge")
        self.assertEqual(_canonical_column("Tool Rapid IPW C..."), "Tool Rapid IPW Collision")
        self.assertEqual(_canonical_column("Machine Axis Limi..."), "Machine Axis Limit Violation")
        self.assertEqual(_canonical_column("Robot Rules Appl..."), "Robot Rules Applied")
        self.assertIsNone(_canonical_column("PROGRAM"))

    def test_cell_glyph(self):
        self.assertEqual(ValidityReportCell("row", "Gouge", "ok").glyph, "\u2713")
        self.assertEqual(ValidityReportCell("row", "Gouge", "fail").glyph, "\u2717")
        self.assertEqual(ValidityReportCell("row", "Gouge", "none").glyph, "\u2717")


class ValidityReportTableTests(unittest.TestCase):
    def setUp(self):
        self.win = Win()
        self.op = FakeOp(REPORT_LINES)
        self.report = ValidityReportWindow(self.op, self.win)
        self.table = self.report.table

    def test_header_texts_and_columns(self):
        texts = self.table.header_texts()
        self.assertIn("Name", texts)
        cols = self.table.columns()
        self.assertEqual(cols[:3], ["Name", "Summary", "Gouge"])
        self.assertIn("Tool Rapid IPW Collision", cols)
        self.assertIn("Machine Collision", cols)
        self.assertNotIn("Close", cols)

    def test_columns_scrolled_right(self):
        op = FakeOp(SCROLLED_LINES)
        table = ValidityReportWindow(op, self.win).table
        cols = table.columns()
        self.assertEqual(cols[0], "Tool IPW Collision")
        self.assertIn("Suspect Path", cols)
        self.assertIn("Feeds and Speeds", cols)
        self.assertIn("Robot Rules Applied", cols)
        self.assertNotIn("Name", cols)

    def test_scroll_offset(self):
        self.assertEqual(self.table.scroll_offset(), 0)
        table = ValidityReportWindow(FakeOp(SCROLLED_LINES), self.win).table
        self.assertEqual(table.scroll_offset(), 576)

    def test_rows(self):
        rows = self.table.rows()
        self.assertEqual([r.name for r in rows], ["PROGRAM", "FACE_MILL_MIDPASS"])
        self.assertTrue(rows[0].is_program)
        self.assertEqual(rows[1].depth, 1)
        self.assertEqual(rows[1].center_y, 110)
        self.assertEqual(self.table.names(), ["PROGRAM", "FACE_MILL_MIDPASS"])

    def test_rows_empty_when_name_column_scrolled_away(self):
        table = ValidityReportWindow(FakeOp(SCROLLED_LINES), self.win).table
        self.assertEqual(table.rows(), [])

    def test_row_lookup(self):
        self.assertIsNotNone(self.table.row("program"))
        self.assertIsNone(self.table.row("MISSING"))

    def test_cell_center_visible_and_hidden(self):
        # Gouge is the third column (index 2): left = 730+9+201+125 = 1065
        self.assertEqual(self.table.cell_center("Gouge"), (1085, 0))
        self.assertIsNone(self.table.cell_center("Robot Rules Applied"))
        self.assertIsNone(self.table.cell_center("Name"))

    def test_cell_center_scrolled(self):
        table = ValidityReportWindow(FakeOp(SCROLLED_LINES), self.win).table
        # Tool IPW Collision left = 1315 - 576 = 739 -> visible, center 759.
        self.assertEqual(table.cell_center("Tool IPW Collision"), (759, 0))
        self.assertIsNone(table.cell_center("Summary"))

    def test_state_green_red_dark(self):
        # Gouge cell of the FACE_MILL_MIDPASS row: (1071..1099, 102..119)
        green = FakeShot({(1065, 98, 1105, 125): (0, 160, 0)})
        self.op.shot = green
        row = self.table.row("FACE_MILL_MIDPASS")
        self.assertEqual(self.table.state_of(row, "Gouge", green), "ok")
        red = FakeShot({(1065, 98, 1105, 125): (220, 20, 20)})
        self.assertEqual(self.table.state_of(row, "Gouge", red), "fail")
        dark = FakeShot({(1065, 98, 1105, 125): (30, 30, 30)})
        self.assertEqual(self.table.state_of(row, "Gouge", dark), "none")
        empty = FakeShot({})
        self.assertEqual(self.table.state_of(row, "Gouge", empty), "none")

    def test_state_hidden_column_returns_none(self):
        row = self.table.row("PROGRAM")
        self.assertIsNone(self.table.state_of(row, "Robot Rules Applied", FakeShot({})))

    def test_cells_and_cell(self):
        green = FakeShot({
            (1065, 98, 1105, 125): (0, 160, 0),      # Gouge row 2
            (1190, 98, 1230, 125): (0, 160, 0),      # Tool Part Collision row 2
            (940, 98, 990, 125): (30, 30, 30),       # Summary row 2 (black x)
        })
        self.op.shot = green
        cells = self.table.cells("FACE_MILL_MIDPASS")
        self.assertEqual(cells.get("Gouge"), "ok")
        self.assertEqual(cells.get("Tool Part Collision"), "ok")
        self.assertEqual(cells.get("Summary"), "none")
        self.assertNotIn("Robot Rules Applied", cells)
        cell = self.table.cell("FACE_MILL_MIDPASS", "Gouge")
        self.assertEqual(cell.state, "ok")
        self.assertIsNone(self.table.cell("NOPE", "Gouge"))

    def test_snapshot(self):
        green = FakeShot({(1065, 98, 1105, 125): (0, 160, 0)})
        self.op.shot = green
        snap = self.table.snapshot()
        self.assertEqual([s["name"] for s in snap], ["PROGRAM", "FACE_MILL_MIDPASS"])
        self.assertEqual(snap[1]["states"]["Gouge"], "ok")

    def test_context_items_filtered(self):
        self.assertEqual(self.table.context_items(), [])  # nothing open yet
        op = FakeOp(CONTEXT_MENU_LINES)
        table = ValidityReportWindow(op, self.win).table
        self.assertEqual(table.context_items(),
                         ["Configure Columns...", "Filter...", "Find...", "Freeze"])
        op2 = FakeOp(FILTERED_MENU_LINES)
        table2 = ValidityReportWindow(op2, self.win).table
        self.assertIn("Clear Filters", table2.context_items())

    def test_sort_indicator(self):
        lines = REPORT_LINES + [Line("\u25b2", 1135, 67, 10, 9)]
        table = ValidityReportWindow(FakeOp(lines), self.win).table
        self.assertEqual(table.sort_indicator("Gouge"), "\u25b2")
        self.assertIsNone(table.sort_indicator("Summary"))

    def test_row_zero(self):
        lines = [Line("Report Root", 745, 82, 82, 20), Line("Name", 749, 63, 42, 18)]
        table = ValidityReportWindow(FakeOp(lines), self.win).table
        rows = table.rows()
        self.assertEqual([r.name for r in rows], ["Report Root"])
        self.assertTrue(rows[0].is_root)

    def test_open_returns_existing(self):
        with patch("nxoperator.validity_report.windows", return_value=[self.win]):
            rep = ValidityReportWindow.open(self.op)
            self.assertIs(rep.window, self.win)
            self.assertTrue(rep.is_open())


class ValidityReportGearTests(unittest.TestCase):
    def test_gear_items(self):
        lines = [
            Line("Operation Validity Report (Less)", 754, 34, 130, 17),
            Line("Operation Validity Report (More)", 754, 58, 130, 17),
            Line("Show Collapsed Groups", 760, 83, 130, 17),
            Line("Save Favorite", 758, 116, 78, 17),
            Line("Save Favorite As...", 758, 140, 102, 17),
            Line("Collapse Dialog", 759, 172, 89, 20),
            Line("Help", 764, 204, 40, 20),
        ]
        rep = ValidityReportWindow(FakeOp(lines), Win())
        items = rep.gear.items()
        self.assertEqual(items, ["Less", "More",
                                 "Show Collapsed Groups", "Save Favorite",
                                 "Save Favorite As...", "Collapse Dialog", "Help"])

    def test_gear_open_menu(self):
        op = FakeOp([Line("Dialog Options", 746, 35, 96, 21)])
        rep = ValidityReportWindow(op, Win())
        items = rep.gear.open_menu()
        self.assertIn("click", op.actions[0][0])
        self.assertEqual(op.actions[0][1:3], (742, 7))
        self.assertIn("Dialog Options", items)

    def test_close_button_uses_ocr(self):
        op = FakeOp([Line("Close", 1691, 343, 42, 22)])
        rep = ValidityReportWindow(op, Win())
        rep.gear.close_button()
        self.assertEqual(op.actions[0][0:3], ("click", 1712, 354))


class ValidityReportSubDialogTests(unittest.TestCase):
    def test_filter_dialog_operator_and_value(self):
        win = Win("Filter: Validity Report", Rect(43, 209, 322, 165))
        lines = [
            Line("Filter: Validity Report", 49, 214, 127, 19),
            Line("Filter: Name", 70, 241, 87, 15),
            Line("Contains", 76, 274, 53, 13),
            Line("PROG", 214, 272, 38, 14),
            Line("Match Case", 72, 296, 75, 18),
            Line("OK", 158, 340, 23, 15),
            Line("Apply", 222, 338, 40, 20),
            Line("Cancel", 294, 340, 42, 14),
        ]
        op = FakeOp(lines)
        rep = ValidityReportWindow(op, Win())
        from nxoperator.validity_report import ValidityReportFilter
        f = ValidityReportFilter(rep, win)
        self.assertEqual(f.operator(), "Contains")
        self.assertEqual(f.value(), "PROG")
        self.assertTrue(f.ok())
        self.assertEqual(op.actions[-2][0:2], ("click", 169))

    def test_find_dialog_counter(self):
        win = Win("Find: Validity Report", Rect(43, 209, 322, 191))
        lines = [
            Line("Find: Validity Report", 48, 213, 125, 20),
            Line("Find: Name", 53, 237, 100, 23),
            Line("Contains", 72, 269, 62, 24),
            Line("FACE", 211, 269, 39, 22),
            Line("Match Case", 57, 296, 92, 20),
            Line("1 of 1", 158, 318, 43, 22),
            Line("Highlight All", 253, 319, 95, 20),
            Line("Close", 296, 363, 42, 22),
        ]
        op = FakeOp(lines)
        rep = ValidityReportWindow(op, Win())
        from nxoperator.validity_report import ValidityReportFind
        f = ValidityReportFind(rep, win)
        self.assertEqual(f.counter(), "1 of 1")
        self.assertTrue(f.close())


if __name__ == "__main__":
    unittest.main()
