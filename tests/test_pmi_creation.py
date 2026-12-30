"""Offline tests for the NX 2606 PMI creation / model-view binding objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.pmi_creation import (  # noqa: E402
    PMI_CONTEXT_FIELDS,
    PMI_CONTEXT_GROUPS,
    PMI_CONTEXT_TITLE,
    PMI_CREATION_COMMANDS,
    PMI_DISPLAY_ACTIONS,
    PMI_ITEM_CONTEXT_MENU,
    PMI_NAVIGATE_ITEM,
    PMI_RIBBON_GROUPS,
    PMI_TAB,
    PMI_VIEW_CONTEXT_MENU,
    PmiItem,
    PmiSession,
    parse_display_actions,
    parse_navigate_views,
    parse_pmi_context,
    parse_pmi_item_menu,
    parse_pmi_rows,
)


class _Line:
    def __init__(self, text, x, y, width=120, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    def __init__(self, title="Designcenter Modeling", rect=None):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = rect or _Rect(-8, -8, 1848, 994)

    def focus(self):
        return True


class _FakeOp:
    def __init__(self, full=None):
        self.full = list(full or [])
        self.target = _Win()
        self.calls = []

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(self.full)

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def right_click(self, *args, **kwargs):
        self.calls.append(("right_click", args))

    def double_click(self, *args, **kwargs):
        self.calls.append(("double_click", args))

    def key(self, name, **kwargs):
        self.calls.append(("key", name))

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def type_text(self, text, **kwargs):
        self.calls.append(("type_text", text))

    def wait(self, seconds):
        self.calls.append(("wait", seconds))

    def scroll(self, notches, **kwargs):
        self.calls.append(("scroll", notches))


class TestCatalogs(unittest.TestCase):
    def test_pmi_tab_and_groups(self):
        self.assertEqual(PMI_TAB, "PMI")
        self.assertEqual(PMI_RIBBON_GROUPS[:3], ("Dimension", "Annotation", "Table"))
        self.assertIn("Supplemental Geom.", PMI_RIBBON_GROUPS)
        self.assertIn("Context", PMI_CREATION_COMMANDS)
        self.assertIn("Rapid", PMI_CREATION_COMMANDS)

    def test_item_context_menu(self):
        self.assertEqual(PMI_ITEM_CONTEXT_MENU[:5],
                         ("Hide", "Settings...", "Edit Appended Text...", "Edit...", "Display"))
        self.assertIn(PMI_NAVIGATE_ITEM, PMI_ITEM_CONTEXT_MENU)
        self.assertIn("Suppress...", PMI_ITEM_CONTEXT_MENU)
        self.assertIn("Move To", PMI_ITEM_CONTEXT_MENU)

    def test_display_actions(self):
        self.assertEqual(PMI_DISPLAY_ACTIONS, ("in Views...", "in all Views"))

    def test_view_menu(self):
        self.assertIn("Create Section View", PMI_VIEW_CONTEXT_MENU)
        self.assertIn("Resize PMI In View", PMI_VIEW_CONTEXT_MENU)

    def test_context_dialog(self):
        self.assertEqual(PMI_CONTEXT_TITLE, "PMI Context")
        self.assertEqual(PMI_CONTEXT_GROUPS, ("Identification", "Reference", "Configuration"))
        self.assertEqual(PMI_CONTEXT_FIELDS, ("Name", "Select PMI", "Select Model View"))


class TestParsing(unittest.TestCase):
    def test_item_menu_order(self):
        lines = [
            _Line("Hide", 221, 341),
            _Line("Settings...", 223, 374),
            _Line("Edit Appended Text...", 263, 408),
            _Line("Edit...", 223, 430),
            _Line("Display", 227, 456),
            _Line("Navigate to Model View", 273, 480),
            _Line("Suppress...", 235, 513),
            _Line("Edit Annotation Pane...", 269, 536),
            _Line("Copy", 222, 571),
            _Line("Delete", 225, 594),
            _Line("Rename", 229, 627),
            _Line("Properties", 235, 660),
            _Line("Move To", 232, 683),
        ]
        self.assertEqual(parse_pmi_item_menu(lines), list(PMI_ITEM_CONTEXT_MENU))

    def test_item_menu_ignores_other_text(self):
        lines = [
            _Line("Hide", 221, 341),
            _Line("Display", 227, 456),
            _Line("Sample note text", 500, 600),
        ]
        self.assertEqual(parse_pmi_item_menu(lines), ["Hide", "Display"])

    def test_display_submenu(self):
        lines = [
            _Line("Display", 228, 456),
            _Line("in Views...", 410, 459),
            _Line("in all Views", 414, 483),
        ]
        self.assertEqual(parse_display_actions(lines), ["in Views...", "in all Views"])

    def test_context_dialog_state(self):
        lines = [
            _Line("Identification", 1296, 40),
            _Line("Name", 1282, 71),
            _Line("Context 1", 1431, 70),
            _Line("Reference", 1286, 105),
            _Line("Select PMI (0)", 1285, 139),
            _Line("Select Model View (1)", 1307, 173),
            _Line("Configuration", 1297, 213),
        ]
        state = parse_pmi_context(lines)
        self.assertEqual(state["name"], "Context 1")
        self.assertEqual(state["groups"], list(PMI_CONTEXT_GROUPS))
        self.assertEqual(state["counts"], {"Select PMI": 0, "Select Model View": 1})

    def test_navigate_views(self):
        lines = [
            _Line("Navigate to Model View", 283, 480),
            _Line("Trimetric (Work)", 433, 483),
        ]
        self.assertEqual(parse_navigate_views(lines), ["Trimetric"])

    def test_navigate_views_user_defined(self):
        lines = [
            _Line("Navigate to Model View", 283, 480),
            _Line("Trimetric#1 (Work)", 433, 483),
        ]
        self.assertEqual(parse_navigate_views(lines), ["Trimetric#1"])


class TestSessionItems(unittest.TestCase):
    def test_parse_pmi_rows_drops_groups_chrome_and_tooltips(self):
        rows = [
            "Angular Dimensi..", "Linear Dimensio...", "Linear Dimension (5)",
            "Dimension", "Dependencies", "Details", "Parameter",
        ]
        self.assertEqual(parse_pmi_rows(rows),
                         ["Angular Dimensi..", "Linear Dimensio..."])

    def test_item_lookup_handles_truncated_labels(self):
        session = PmiSession.__new__(PmiSession)
        session.op = _FakeOp()
        session.items = lambda: [
            PmiItem(session.op, session, "Angular Dimensi..", group="Dimension"),
            PmiItem(session.op, session, "Linear Dimensio...", group="Dimension"),
        ]
        self.assertEqual(session.item("Angular").label, "Angular Dimensi..")
        self.assertEqual(session.item("Linear").label, "Linear Dimensio...")
        with self.assertRaises(LookupError):
            session.item("Radial")

    def test_item_kind_is_first_word(self):
        item = PmiItem(_FakeOp(), None, "Angular Dimensi..", group="Dimension")
        self.assertEqual(item.kind, "Angular")


if __name__ == "__main__":
    unittest.main()
