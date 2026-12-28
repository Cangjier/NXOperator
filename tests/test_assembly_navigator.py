"""Offline tests for the NX 2606 Assembly Navigator and Assemblies tab objects."""

from __future__ import annotations

import unittest

from nxoperator.assembly_navigator import (
    ASSEMBLIES_TAB_GROUPS,
    ASSEMBLIES_TAB_MORE,
    ASSEMBLY_COMPONENT_MENU,
    ASSEMBLY_CONSTRAINT_CONVERT,
    ASSEMBLY_CONSTRAINT_MENU,
    ASSEMBLY_CONSTRAINTS_FOLDER_MENU,
    ASSEMBLY_JOINTS_GALLERY,
    ASSEMBLY_NAVIGATOR_COLUMNS,
    ASSEMBLY_NAVIGATOR_OPTIONS,
    ASSEMBLY_NAVIGATOR_ORDER,
    ASSEMBLY_ROOT_MENU,
    ASSEMBLY_SECTIONS_MENU,
    AssembliesTab,
    AssemblyNavigator,
)


class _Rect:
    x, y, width, height = -8, -8, 1848, 994


class _Window:
    title = "Designcenter Modeling"
    rect = _Rect()

    def focus(self, settle=0.25):
        return True


class _Line:
    def __init__(self, text, x=0, y=0, width=100, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return self.x + self.width // 2, self.y + self.height // 2


NAV_LINES = [
    _Line("Assembly Navigator", 43, 185, 143, 24),
    _Line("Descriptive Part Name", 51, 214, 136, 17),
    _Line("Inf", 279, 212, 24, 20),
    _Line("Sections", 62, 232, 78, 20),
    _Line("nx_ac_manual_result (Orde...", 66, 252, 210, 21),
    _Line("Constraints", 79, 271, 96, 23),
    _Line("Distance (NX_AC_POS...", 101, 292, 150, 18),
    _Line("nx_ac_base x 2", 84, 295, 125, 17),
    _Line("nx_ac_cap", 117, 336, 80, 18),
    _Line("nx_ac_post", 113, 355, 80, 18),
    _Line("Preview", 64, 905, 64, 20),
    _Line("Dependencies", 66, 929, 106, 20),
]

MENU_LINES = [
    _Line("Make Work Part", 165, 313, 98, 17),
    _Line("Open in Window", 166, 337, 95, 17),
    _Line("Update Structure...", 165, 409, 105, 17),
    _Line("Hide", 163, 641, 35, 19),
    _Line("Expand All Components", 186, 338, 150, 17),
    _Line("Delete", 164, 787, 42, 18),
    _Line("Properties", 164, 819, 63, 20),
    _Line("Columns", 183, 686, 57, 20),
    _Line("Descriptive Part Name", 280, 16, 130, 18),
    _Line("Navigator Order", 280, 990, 100, 18),
]


class _FakeOp:
    def __init__(self):
        self.target = _Window()
        self.clicks = []
        self.chords = []
        self.typed = []
        self.waits = 0
        self.menu_open = False
        self.windows = []

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if full_screen or region is not None:
            return list(NAV_LINES) + (list(MENU_LINES) if self.menu_open else [])
        return list(MENU_LINES)

    def find_window(self, title, timeout=0.0, exact=False):
        for window in self.windows:
            if window.title == title:
                return window
        raise LookupError(title)

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y, kwargs.get("button", "left")))

    def right_click(self, x, y, **kwargs):
        self.clicks.append((x, y, "right"))
        self.menu_open = True

    def move(self, x, y):
        self.clicks.append((x, y, "move"))

    def chord(self, keys, **kwargs):
        self.chords.append(keys)
        if keys == "esc":
            self.menu_open = False

    def type_text(self, text, **kwargs):
        self.typed.append(text)

    def wait(self, seconds):
        self.waits += 1

    def focus(self):
        return self.target


class AssemblyNavigatorTests(unittest.TestCase):
    def test_operator_hooks_exist(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_assembly_navigator", None)))
        self.assertTrue(callable(getattr(NXOperator, "assemblies_tab", None)))

    def test_rows_and_kinds(self):
        nav = AssemblyNavigator(_FakeOp())
        rows = nav.rows()
        names = [row.name for row in rows]
        self.assertIn("Sections", names)
        self.assertIn("Constraints", names)
        self.assertIn("nx_ac_cap", names)
        kinds = {row.name: row.kind for row in rows}
        self.assertEqual(kinds["Sections"], "sections")
        self.assertEqual(kinds["Constraints"], "constraints_folder")
        self.assertEqual(kinds["nx_ac_cap"], "component")
        self.assertEqual(kinds["Distance (NX_AC_POS..."], "constraint")

    def test_components_and_constraints(self):
        nav = AssemblyNavigator(_FakeOp())
        self.assertEqual(nav.component_names(), ["nx_ac_base x 2", "nx_ac_cap", "nx_ac_post"])
        self.assertTrue(nav.constraint_rows()[0].name.startswith("Distance"))
        self.assertEqual(nav.root_row().name, "nx_ac_manual_result (Orde...")

    def test_row_lookup_tolerates_truncation(self):
        nav = AssemblyNavigator(_FakeOp())
        self.assertEqual(nav.row_line("nx_ac_manual").name, "nx_ac_manual_result (Orde...")

    def test_context_menu_reads_the_popup(self):
        nav = AssemblyNavigator(_FakeOp())
        items = nav.context_menu("nx_ac_cap")
        self.assertIn("Make Work Part", items)
        self.assertIn("Delete", items)
        self.assertNotIn("Sections", items)

    def test_context_action_clicks_the_item(self):
        op = _FakeOp()
        nav = AssemblyNavigator(op)
        nav.context_action("nx_ac_cap", "Properties")
        self.assertTrue(any(button == "right" for _, _, button in op.clicks))
        self.assertTrue(any(x == 164 + 63 // 2 for x, _, _ in op.clicks))

    def test_visibility_checkbox_click_is_left_of_the_name(self):
        op = _FakeOp()
        nav = AssemblyNavigator(op)
        nav.toggle_visibility("nx_ac_cap")
        x, y, button = op.clicks[-1]
        self.assertEqual(button, "left")
        self.assertEqual(x, 117 - 15)
        self.assertEqual(y, 336 + 9)

    def test_catalogs_are_complete(self):
        self.assertEqual(ASSEMBLY_NAVIGATOR_OPTIONS[0], "Include Suppressed Components")
        self.assertEqual(ASSEMBLY_NAVIGATOR_OPTIONS[-1], "Properties")
        self.assertEqual(ASSEMBLY_NAVIGATOR_COLUMNS[0], "Descriptive Part Name")
        self.assertIn("Navigator Order", ASSEMBLY_NAVIGATOR_COLUMNS)
        self.assertEqual(ASSEMBLY_COMPONENT_MENU[-1], "Properties")
        self.assertIn("Show Degrees of Freedom", ASSEMBLY_COMPONENT_MENU)
        self.assertEqual(ASSEMBLY_ROOT_MENU[-1], "Properties")
        self.assertEqual(ASSEMBLY_CONSTRAINT_MENU[0], "Edit...")
        self.assertIn("New Constraint Group...", ASSEMBLY_CONSTRAINTS_FOLDER_MENU)
        self.assertEqual(ASSEMBLY_SECTIONS_MENU, ("New Section...",))
        self.assertEqual(ASSEMBLY_CONSTRAINT_CONVERT,
                         ("Touch", "Angle", "Parallel", "Perpendicular", "Align/Lock"))
        self.assertEqual(ASSEMBLY_NAVIGATOR_ORDER[0], "Chronological")

    def test_options_and_columns_open_the_blank_menu(self):
        nav = AssemblyNavigator(_FakeOp())
        items = nav.options_menu()
        self.assertIn("Columns", items)
        self.assertIn("Expand All Components", items)
        columns = nav.columns()
        self.assertIn("Navigator Order", columns)


class AssembliesTabTests(unittest.TestCase):
    def test_group_inventory(self):
        self.assertIn("Add Component", ASSEMBLIES_TAB_GROUPS["Base"])
        self.assertIn("Joints and Couplers", ASSEMBLIES_TAB_GROUPS["Position"])
        self.assertIn("Distance", ASSEMBLIES_TAB_GROUPS["Position"])
        self.assertIn("Mirror Assembly", ASSEMBLIES_TAB_GROUPS["Component"])
        self.assertEqual(ASSEMBLIES_TAB_GROUPS["Sequence"], ("Sequence",))
        self.assertEqual(ASSEMBLIES_TAB_GROUPS["Interpart Links"],
                         ("WAVE Geometry Linker",))

    def test_more_menus(self):
        self.assertIn("Update Assembly Constraints", ASSEMBLIES_TAB_MORE["Position"])
        self.assertIn("Suppress Component", ASSEMBLIES_TAB_MORE["Component"])
        self.assertIn("Save Context", ASSEMBLIES_TAB_MORE["Context"])
        self.assertIn("Synchronize Links", ASSEMBLIES_TAB_MORE["Interpart Links"])
        self.assertIn("Reset All Nodes", ASSEMBLIES_TAB_MORE["Clearance"])

    def test_gallery_inventory(self):
        self.assertEqual(ASSEMBLY_JOINTS_GALLERY[0], "Hinge")
        self.assertIn("Rack and Pinion", ASSEMBLY_JOINTS_GALLERY)
        self.assertIn("Cable", ASSEMBLY_JOINTS_GALLERY)

    def test_commands_listing(self):
        tab = AssembliesTab(_FakeOp())
        self.assertEqual(tab.commands("Base")[0], "Add Component")
        self.assertIn("Sequence", tab.commands())
        with self.assertRaises(KeyError):
            tab.commands("NoSuchGroup")

    def test_group_canonicalisation(self):
        tab = AssembliesTab(_FakeOp())
        self.assertEqual(tab._canonical_group("Interpart Links"), "Interpart Links")


if __name__ == "__main__":
    unittest.main()
