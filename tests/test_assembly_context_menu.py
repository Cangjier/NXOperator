from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.assembly_context_menu import (  # noqa: E402
    AssemblyContextMenu,
    AssemblyContextMenuKit,
    ContextSubmenu,
    MakeUniqueDialog,
    OpenByProximityDialog,
    SuppressionDialog,
    TOOLBAR_BUTTONS,
    VIEW_SUBMENU_ITEMS,
    COMPONENT_MENU_ITEMS,
    normalize_key,
)


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 120
    height: int = 16

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class Win:
    def __init__(self, title, rect, process="ugraf.exe"):
        self.title = title
        self.rect = rect
        self.process = process


class FakeOp:
    def __init__(self, lines_by_title=None, default_lines=None):
        self.lines_by_title = dict(lines_by_title or {})
        self.default_lines = list(default_lines or [])
        self.actions = []

    def lines_for(self, window):
        title = str(getattr(window, "title", "")).strip()
        return self.lines_by_title.get(title, self.default_lines)

    def ocr(self, window=None, region=None, full_screen=False):
        if window is not None:
            return list(self.lines_for(window))
        return list(self.default_lines)

    def move(self, x, y):
        self.actions.append(("move", x, y))

    def click(self, x, y, **kwargs):
        self.actions.append(("click", x, y))

    def right_click(self, x, y):
        self.actions.append(("right", x, y))

    def chord(self, keys):
        self.actions.append(("chord", keys))

    def wait(self, seconds=0.0):
        self.actions.append(("wait", seconds))


def menu_lines(paste=False, leaf=False, lightweight=False, constraints=True):
    rows = [
        "Select from List...", "Replace Component...", "Make Unique...", "Suppression...",
        "Replace Reference Set", "Make Work Part", "Open by Proximity...",
        "Show Lightweight" if lightweight else "Show Exact",
        "Show Only", "Isolate in New Window", "Find in Navigator",
        "Cut", "Copy",
    ]
    if constraints and not leaf:
        rows.insert(10, "Show Constraints of Component")
    if leaf:
        rows.insert(4, "Override Position")
    if paste:
        rows.append("Paste")
    rows += ["Show Degrees of Freedom", "Properties", "View"]
    return [Line(text, 900, 100 + i * 23) for i, text in enumerate(rows)]


def menu_window(title="CONTEXT_MENU::Assemblies.Component", rect=(900, 267, 223, 474)):
    return Win(title, Rect(*rect))


class NormalizeTests(unittest.TestCase):
    def test_ocr_noise_aliases(self):
        self.assertEqual(normalize_key("Make Unįque..."), "makeunique")
        self.assertEqual(normalize_key("Propertjes"), "properties")
        self.assertEqual(normalize_key("Seļect from List..."), "selectfromlist")
        self.assertEqual(normalize_key("Refreșh"), "refresh")
        self.assertEqual(normalize_key("C++X"), "ctrlx")
        self.assertEqual(normalize_key("Qverride Position"), "overrideposition")

    def test_constants_order(self):
        self.assertEqual(COMPONENT_MENU_ITEMS[0], "Select from List...")
        self.assertEqual(COMPONENT_MENU_ITEMS[-1], "View")
        self.assertIn("Show Degrees of Freedom", COMPONENT_MENU_ITEMS)
        self.assertEqual(VIEW_SUBMENU_ITEMS[:4], ("Refresh", "Fit", "Zoom", "Pan"))
        self.assertIn("Lock Rotations", VIEW_SUBMENU_ITEMS)

    def test_toolbar_specs(self):
        self.assertEqual([b.name for b in TOOLBAR_BUTTONS], [
            "Add Component", "Make Work Part", "Open in Window", "Move", "Hide", "Edit Display", "Delete"])
        self.assertEqual([b.dx for b in TOOLBAR_BUTTONS], [16, 48, 76, 105, 135, 165, 198])
        hide = TOOLBAR_BUTTONS[4]
        self.assertEqual(hide.shortcut, "Ctrl+B")
        self.assertEqual(TOOLBAR_BUTTONS[5].shortcut, "Ctrl+J")
        self.assertIn("invisible", hide.description)
        self.assertIn("translucency", TOOLBAR_BUTTONS[5].description)


class MenuTests(unittest.TestCase):
    def _menu(self, lines=None, op=None, window=None):
        window = window or menu_window()
        op = op or FakeOp(default_lines=lines or menu_lines())
        return AssemblyContextMenu(op, window), op

    @patch("nxoperator.assembly_context_menu.windows")
    def test_open_right_clicks_and_returns_menu(self, mock_windows):
        menu = menu_window()
        op = FakeOp(default_lines=menu_lines())
        mock_windows.return_value = [Win("Designcenter Modeling", Rect(-8, -8, 1848, 994)), menu]
        result = AssemblyContextMenu.open(op, 900, 740, clear=False)
        self.assertIsInstance(result, AssemblyContextMenu)
        self.assertIn(("right", 900, 740), op.actions)
        self.assertEqual(result.title, "CONTEXT_MENU::Assemblies.Component")

    @patch("nxoperator.assembly_context_menu.windows")
    def test_open_raises_when_no_menu(self, mock_windows):
        mock_windows.return_value = [Win("Designcenter Modeling", Rect(-8, -8, 1848, 994))]
        op = FakeOp(default_lines=menu_lines())
        with self.assertRaises(TimeoutError):
            AssemblyContextMenu.open(op, 900, 740, timeout=0.0, clear=False)

    def test_variants_detected(self):
        menu, _ = self._menu(menu_lines(paste=True))
        self.assertTrue(menu.has_paste())
        self.assertEqual(menu.show_state(), "exact")
        self.assertFalse(menu.is_leaf_menu())
        self.assertTrue(menu.has_constraints_item())
        leaf, _ = self._menu(menu_lines(leaf=True))
        self.assertTrue(leaf.is_leaf_menu())
        self.assertFalse(leaf.has_constraints_item())
        light, _ = self._menu(menu_lines(lightweight=True))
        self.assertEqual(light.show_state(), "lightweight")

    def test_click_item_tolerates_ocr_noise(self):
        lines = [Line("Seect from List...", 900, 100), Line("Make Unįque...", 900, 130)]
        menu, op = self._menu(lines)
        menu.click("Make Unique...")
        self.assertIn(("click", 940, 138), op.actions)

    def test_click_item_missing_raises(self):
        menu, _ = self._menu()
        with self.assertRaises(LookupError):
            menu.click("Not A Row")

    def test_direct_actions_click_expected_rows(self):
        for method, needle in [
            ("replace_component", "Replace Component..."),
            ("override_position", "Override Position"),
            ("make_work_part", "Make Work Part"),
            ("show_exact", "Show Exact"),
            ("show_lightweight", "Show Lightweight"),
            ("show_only", "Show Only"),
            ("isolate_in_new_window", "Isolate in New Window"),
            ("show_constraints", "Show Constraints of Component"),
            ("find_in_navigator", "Find in Navigator"),
            ("cut", "Cut"),
            ("copy", "Copy"),
            ("paste", "Paste"),
            ("show_degrees_of_freedom", "Show Degrees of Freedom"),
            ("properties", "Properties"),
            ("select_from_list", "Select from List..."),
        ]:
            with self.subTest(method=method):
                lines = menu_lines(paste=True, leaf=True, constraints=True, lightweight=True)
                lines.insert(5, Line("Override Position", 900, 96))
                lines.insert(12, Line("Show Constraints of Component", 900, 260))
                lines.insert(9, Line("Show Exact", 900, 180))
                menu, op = self._menu(lines)
                line = menu.find(needle)
                self.assertIsNotNone(line, needle)
                getattr(menu, method)()
                expected = ("click", int(line.x) + 40, int(line.y) + max(8, int(line.height) // 2))
                self.assertIn(expected, op.actions)

    def test_snapshot(self):
        menu, _ = self._menu(menu_lines(paste=True))
        snap = menu.snapshot()
        self.assertEqual(snap["title"], "CONTEXT_MENU::Assemblies.Component")
        self.assertEqual(snap["rect"], [900, 267, 223, 474])
        self.assertTrue(snap["has_paste"])
        self.assertIn("View", snap["items"])

    def test_close_sends_escape(self):
        menu, op = self._menu()
        menu.close()
        self.assertIn(("chord", "esc"), op.actions)

    @patch("nxoperator.assembly_context_menu.windows")
    def test_toolbar_positions_and_click(self, mock_windows):
        menu, op = self._menu()
        mock_windows.return_value = [menu.window, Win("CONTEXT_TOOLBAR::Assemblies.Component", Rect(900, 746, 225, 38))]
        toolbar = menu.toolbar
        self.assertEqual(menu.toolbar_button("Add Component").position(), (916, 764))
        self.assertEqual(toolbar.button("Delete").position(), (1098, 764))
        toolbar.click("Make Work Part")
        self.assertIn(("click", 948, 764), op.actions)
        with self.assertRaises(LookupError):
            toolbar.button("Nope")

    def test_kit_exposes_catalogue(self):
        kit = AssemblyContextMenuKit(FakeOp())
        self.assertEqual(kit.menu, "CONTEXT_MENU::Assemblies.Component")
        self.assertEqual(kit.button("edit display").name, "Edit Display")
        self.assertIn("SELECT", "".join(["select"]).upper())


class SubmenuTests(unittest.TestCase):
    @patch("nxoperator.assembly_context_menu.windows")
    def test_refset_submenu_hover_and_choose(self, mock_windows):
        menu_win = menu_window()
        sub_win = Win("Replace Reference Set", Rect(1120, 384, 107, 78))
        sub_lines = [Line("MODEL", 1147, 391, 44, 15), Line("Entire Part", 1148, 417, 57, 12), Line("Empty", 1148, 440, 35, 15)]
        op = FakeOp({
            menu_win.title: menu_lines(),
            sub_win.title: sub_lines,
        })
        mock_windows.return_value = [menu_win, sub_win]
        menu = AssemblyContextMenu(op, menu_win)
        menu.replace_reference_set("Empty")
        self.assertIn(("click", 1188, 448), op.actions)

    @patch("nxoperator.assembly_context_menu.windows")
    def test_view_submenu_methods(self, mock_windows):
        menu_win = menu_window()
        view_win = Win("View", Rect(1120, 513, 234, 465))
        view_lines = [Line("Refresh", 1146, 520), Line("Fit", 1147, 545, 17, 15), Line("Paste Special...", 1146, 923)]
        op = FakeOp({menu_win.title: menu_lines(paste=True), "View": view_lines})
        mock_windows.return_value = [menu_win, view_win]
        menu = AssemblyContextMenu(op, menu_win)
        view = menu.view()
        self.assertIsInstance(view, ContextSubmenu)
        self.assertEqual(view.item_texts(), ["Refresh", "Fit", "Paste Special..."])
        view.fit()
        self.assertIn(("click", 1187, 553), op.actions)
        view.paste_special()
        self.assertIn(("click", 1186, 931), op.actions)

    @patch("nxoperator.assembly_context_menu.windows")
    def test_submenu_timeout(self, mock_windows):
        menu_win = menu_window()
        op = FakeOp({menu_win.title: menu_lines()})
        mock_windows.return_value = [menu_win]
        menu = AssemblyContextMenu(op, menu_win)
        with self.assertRaises(TimeoutError):
            menu.submenu("View", timeout=0.0)


class DialogTests(unittest.TestCase):
    def test_make_unique_dialog(self):
        win = Win("Make Unique", Rect(730, 0, 322, 191))
        lines = [Line("Make Unique", 756, 3, 96, 19), Line("Component to Make Unique", 758, 33, 194, 16),
                 Line("Select Component (1)", 762, 67, 129, 16), Line("Name Unique Parts", 833, 100, 117, 15),
                 Line("OK", 845, 160, 23, 15), Line("Apply", 911, 159, 38, 19), Line("Cancel", 981, 159, 43, 17)]
        op = FakeOp(default_lines=lines)
        dlg = MakeUniqueDialog(op, win)
        self.assertEqual(dlg.selected_count, 1)
        self.assertTrue(dlg.has_name_unique_parts_option)
        self.assertTrue(dlg.apply())
        self.assertIn(("click", 930, 168), op.actions)
        self.assertTrue(dlg.set_name_unique_parts(True))
        self.assertIn(("click", 815, 107), op.actions)
        self.assertTrue(dlg.cancel())
        self.assertFalse(dlg.has("Does Not Exist"))

    def test_suppression_dialog(self):
        win = Win("Suppression", Rect(730, 0, 322, 248))
        lines = [Line("State", 746, 37), Line(")Always Suppressed", 757, 59, 120, 18),
                 Line("Never Suppressed", 757, 82, 118, 18), Line("Controlled by Expression", 745, 103, 167, 20),
                 Line("Editing Component: asm_click_base", 738, 158, 210, 18),
                 Line("Currently Controlled by: asm_click_manual", 738, 181, 247, 17),
                 Line("OK", 845, 217, 24, 15), Line("Apply", 910, 216, 39, 19), Line("Cancel", 980, 216, 44, 16)]
        op = FakeOp(default_lines=lines)
        dlg = SuppressionDialog(op, win)
        self.assertEqual(dlg.editing_component, "asm_click_base")
        self.assertEqual(dlg.controlled_by, "asm_click_manual")
        self.assertEqual(dlg.options, ("Always Suppressed", "Never Suppressed", "Controlled by Expression"))
        self.assertTrue(dlg.choose("Always Suppressed"))
        self.assertIn(("click", 817, 68), op.actions)
        self.assertTrue(dlg.ok())
        self.assertTrue(dlg.cancel())
        with self.assertRaises(ValueError):
            dlg.choose("Bogus State")

    def test_open_by_proximity_dialog(self):
        win = Win("Open by Proximity", Rect(730, 0, 322, 336))
        lines = [Line("Select Component (1)", 765, 68, 130, 18), Line("Range", 745, 98, 45, 21), Line("mm", 976, 103, 26, 11),
                 Line("Calculation Method", 757, 127, 116, 14), Line(") Bounding Box", 765, 149, 94, 18),
                 Line(") True Shape", 881, 148, 75, 19), Line("Exclude Small Components", 761, 188, 186, 17),
                 Line("Size", 745, 220, 30, 16), Line("Preview", 754, 255, 51, 17),
                 Line("OK", 843, 303, 27, 19), Line("Apply", 909, 302, 41, 23), Line("Cancel", 980, 303, 45, 19)]
        op = FakeOp(default_lines=lines)
        dlg = OpenByProximityDialog(op, win)
        self.assertEqual(dlg.selected_count, 1)
        self.assertEqual(dlg.calculation_methods, ("Bounding Box", "True Shape"))
        self.assertTrue(dlg.choose_calculation_method("True Shape"))
        self.assertIn(("click", 918, 157), op.actions)
        self.assertTrue(dlg.toggle_exclude_small_components())
        self.assertIn(("click", 743, 196), op.actions)
        self.assertTrue(dlg.preview())
        self.assertTrue(dlg.apply())
        self.assertTrue(dlg.ok())
        self.assertTrue(dlg.cancel())
        with self.assertRaises(ValueError):
            dlg.choose_calculation_method("Bogus")

    def test_dialog_find_times_out(self):
        op = FakeOp(default_lines=[])
        with patch("nxoperator.assembly_context_menu.windows", return_value=[]):
            self.assertIsNone(MakeUniqueDialog.find(op, timeout=0.0))
            self.assertIsNone(SuppressionDialog.find(op, timeout=0.0))
            self.assertIsNone(OpenByProximityDialog.find(op, timeout=0.0))


if __name__ == "__main__":
    unittest.main()
