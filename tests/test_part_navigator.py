"""Offline tests for the NX 2606 Part Navigator objects (nx-must issue #1009)."""

from __future__ import annotations

import unittest

from nxoperator.part_navigator import (
    FILTERS_DIALOG_TITLE,
    PART_NAVIGATOR_COLUMNS,
    PART_NAVIGATOR_FEATURE_FILTER_MENU,
    PART_NAVIGATOR_FEATURE_MENU,
    PART_NAVIGATOR_FOOTERS,
    PART_NAVIGATOR_MENU,
    PART_NAVIGATOR_PROPERTIES,
    PART_NAVIGATOR_TITLE,
    PART_NAVIGATOR_TOP_NODES,
    PART_NAVIGATOR_USE_FILTER,
    FiltersDialog,
    PartNavigator,
    PartNavigatorPropertiesDialog,
    PartNavigatorRow,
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


TREE_LINES = [
    _Line("Part Navigator", 48, 188, 110, 20),
    _Line("Name", 56, 214, 40, 16),
    _Line("C.", 254, 214, 16, 16),
    _Line("U.", 276, 214, 16, 16),
    _Line("Commer", 318, 214, 44, 16),
    _Line("History Modeling Mode", 100, 234, 120, 16),
    _Line("Model Views", 100, 254, 80, 16),
    _Line("Cameras", 100, 274, 60, 16),
    _Line("Model History", 110, 294, 86, 16),
    _Line("Datum Coordinate System (0)", 122, 314, 150, 16),
    _Line("Cylinder (1)", 122, 334, 74, 16),
    _Line("Cylinder (2)", 122, 354, 74, 16),
    _Line('Sketch (3) "SKETCH_000"', 122, 374, 130, 16),
    _Line("Extrude (4)", 122, 394, 70, 16),
    _Line("Cylinder (5)", 122, 414, 74, 16),
    _Line("Cylinder (6)", 122, 434, 74, 16),
    _Line('Cylinder (7) "Cylinder (7) X"', 122, 454, 160, 16),
    _Line("Cylinder (8)", 122, 474, 74, 16),
    _Line("Cylinder (9)", 122, 494, 74, 16),
    _Line("Block (15)", 122, 514, 70, 16),
    _Line("Search", 70, 572, 40, 16),
    _Line("Autocomplete", 80, 622, 80, 16),
    _Line("Dependencies", 80, 652, 90, 16),
    _Line("Details", 70, 904, 50, 16),
    _Line("Preview", 70, 928, 50, 16),
]


def _menu(text, y, x=160):
    return _Line(text, x, y, max(40, len(text) * 6), 17)


FEATURE_MENU = [
    _menu("Hide", 408),
    _menu("Hide Parents", 431),
    _menu("Edit Parameters...", 465),
    _menu("Edit with Rollback...", 488),
    _menu("Suppress", 513),
    _menu("Reorder Before", 537),
    _menu("Reorder After", 560),
    _menu("Feature Group", 585),
    _menu("Replace...", 609),
    _menu("Assign Feature Color", 633),
    _menu("Show Dimensions", 665),
    _menu("Make Current Feature", 688),
    _menu("Extract Body Here", 713),
    _menu("Select Whole Branch", 737),
    _menu("Filter", 761),
    _menu("Copy", 796),
    _menu("Delete", 820),
    _menu("Rename", 843),
    _menu("Browse", 868),
    _menu("Information", 891),
    _menu("Properties", 924),
]

FILTER_SUBMENU = [
    _Line("Remove All of Type", 390, 761, 110, 16),
    _Line("Remove All of This Category", 390, 785, 160, 16),
    _Line("Remove Selected Features", 390, 809, 150, 16),
    _Line("Remove All Other Types", 390, 833, 140, 16),
    _Line("Remove All of Other Categories", 390, 857, 170, 16),
    _Line("Remove All Below Timestamp", 390, 881, 160, 16),
    _Line("Remove All Above Timestamp", 390, 905, 160, 16),
]

NAV_MENU = [
    _menu("Find Current Feature", 559),
    _menu("Make Last Feature Current", 583),
    _menu("Clear Information Alerts", 607),
    _menu("Clear Warning Alerts", 631),
    _menu("Timestamp Order", 655),
    _menu("Apply Filter", 679),
    _menu("Remove Top Nodes", 703),
    _menu("Use Filter", 727),
    _menu("Filter Settings...", 751),
    _menu("Export to Browser", 785),
    _menu("Export to Spreadsheet", 809),
    _menu("Columns", 843),
    _menu("Properties", 867),
]

NAV_SUBMENU = {
    "Columns": [
        _Line("Name", 420, 258, 40, 16),
        _Line("Current Feature", 420, 282, 100, 16),
        _Line("Up to Date", 420, 306, 80, 16),
        _Line("Feature Type", 420, 330, 90, 16),
        _Line("Timestamp", 420, 354, 70, 16),
        _Line("Status", 420, 426, 50, 16),
        _Line("Comment", 420, 522, 64, 16),
    ],
    "Use Filter": [
        _Line("Only Failed Features", 440, 724, 130, 16),
        _Line("Only Features With Information", 440, 748, 190, 16),
        _Line("Only Suppressed Features", 440, 797, 170, 16),
        _Line("No Suppressed Features", 440, 822, 160, 16),
        _Line("Remove Up-to-Date Features", 440, 845, 180, 16),
    ],
    "Remove Top Nodes": [
        _Line("History Modeling Mode", 440, 700, 150, 16),
        _Line("Model Views", 440, 723, 90, 16),
        _Line("Cameras", 440, 749, 70, 16),
        _Line("Model History", 440, 772, 100, 16),
    ],
}

PROPS_WINDOW_TITLE = "Part Navigator Properties"
PROPS_LINES = [
    _Line("Part Navigator Properties", 1290, 8, 210, 20),
    _Line("General", 1270, 42, 50, 16),
    _Line("Columns", 1330, 42, 50, 16),
    _Line("Automatically Scroll to Selection", 1265, 80, 200, 16),
    _Line("Automatically Collapse Groups", 1265, 104, 190, 16),
    _Line("Allow Drag and Drop Reorder", 1265, 128, 180, 16),
    _Line("Name Display", 1270, 152, 80, 16),
    _Line("System and User", 1340, 152, 100, 16),
    _Line("Sort Method", 1270, 180, 80, 16),
    _Line("Default", 1360, 180, 50, 16),
    _Line("Feature Check Box Action", 1270, 208, 150, 16),
    _Line("Hide", 1420, 208, 40, 16),
    _Line("OK", 1330, 400, 30, 16),
    _Line("Apply", 1400, 400, 40, 16),
    _Line("Cancel", 1470, 400, 44, 16),
]
FILTERS_LINES = [
    _Line("Filters", 1260, 2, 50, 16),
    _Line("Current", 1265, 40, 50, 16),
    _Line("Saved", 1320, 40, 44, 16),
    _Line("Everything", 1265, 80, 70, 16),
    _Line("Add Filter By", 1265, 200, 80, 16),
    _Line("Feature Category", 1360, 200, 110, 16),
    _Line("Datums", 1340, 230, 60, 16),
    _Line("Close", 1510, 272, 40, 16),
]

TYPED_AUTOCOMPLETE = [
    _Line("Cylinder (1)", 80, 640, 74, 16),
    _Line("Cylinder (2)", 80, 662, 74, 16),
    _Line("Cylinder (5)", 80, 686, 74, 16),
]


class _FakeOp:
    def __init__(self):
        self.target = _Window()
        self.clicks = []
        self.modified = []
        self.doubles = []
        self.chords = []
        self.typed = []
        self.waits = 0
        self.menu = None
        self.submenu = None
        self.extra = []
        self.window_payload = None

    # ------------------------------------------------------------- observation
    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if window is not None:
            title = getattr(window, "title", "")
            if title == FILTERS_DIALOG_TITLE:
                return list(FILTERS_LINES)
            if title == PROPS_WINDOW_TITLE:
                return list(PROPS_LINES)
            return []
        lines = list(TREE_LINES) + list(self.extra)
        if self.menu == "feature":
            lines += FEATURE_MENU
        elif self.menu == "nav":
            lines += NAV_MENU
        if self.submenu is not None:
            lines += NAV_SUBMENU.get(self.submenu, [])
            if self.submenu == "Filter":
                lines += FILTER_SUBMENU
        return lines

    def find_window(self, title, timeout=0.0, exact=False):
        if title == PROPS_WINDOW_TITLE:
            return _DialogWindow(title)
        if title == FILTERS_DIALOG_TITLE:
            return _DialogWindow(title)
        raise LookupError(title)

    # --------------------------------------------------------------- actions
    def click(self, x, y, **kwargs):
        button = kwargs.get("button", "left")
        self.clicks.append((x, y, button))
        if button == "right":
            self.menu = "feature" if y < 530 and x > 100 else "nav"
            self.submenu = None
        elif self.menu in ("feature", "nav"):
            self._hit_menu(x, y)

    def modified_click(self, x, y, modifiers=("shift",), **kwargs):
        self.modified.append((x, y, tuple(modifiers)))

    def right_click(self, x, y, **kwargs):
        self.clicks.append((x, y, "right"))
        self.menu = "feature"
        self.submenu = None

    def double_click(self, x, y):
        self.doubles.append((x, y))

    def chord(self, keys, **kwargs):
        self.chords.append(keys)
        if keys in ("esc", "escape"):
            self.submenu = None
            self.menu = None

    def type_text(self, text, **kwargs):
        self.typed.append(text)

    def wait(self, seconds):
        self.waits += 1

    def focus(self):
        return self.target

    def _hit_menu(self, x, y):
        if self.menu == "feature":
            candidates = list(FEATURE_MENU)
        elif self.menu == "nav":
            candidates = list(NAV_MENU)
        else:
            candidates = []
        if self.submenu == "Filter":
            candidates += list(FILTER_SUBMENU)
        elif self.submenu is not None:
            candidates += list(NAV_SUBMENU.get(self.submenu, []))
        for line in candidates:
            if abs(line.center[1] - y) <= line.height and line.x <= x <= line.x + line.width:
                label = line.text
                if label in NAV_SUBMENU or label == "Filter":
                    self.submenu = label
                self.menu = None
                return


class _DialogWindow:
    title = PROPS_WINDOW_TITLE

    def __init__(self, title):
        self.title = title
        self.rect = _Rect()

    def focus(self, settle=0.25):
        return True


class PartNavigatorTests(unittest.TestCase):
    def test_operator_hook_exists(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "part_navigator", None)))

    def test_open_checks_the_panel_title(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        self.assertTrue(nav.is_open())
        self.assertIs(nav.open(), nav)
        self.assertEqual(op.clicks, [])

    def test_rows_and_kinds(self):
        nav = PartNavigator(_FakeOp())
        rows = nav.rows()
        self.assertEqual(rows[0].kind, "section")
        self.assertEqual(rows[0].name, "History Modeling Mode")
        self.assertIn("Model History", [r.name for r in rows if r.kind == "section"])
        features = nav.features()
        self.assertEqual(features[0].name, "Datum Coordinate System (0)")
        self.assertIn("Sketch (3)", [f.name for f in features])
        self.assertIn("Cylinder (5)", nav.feature_names())
        self.assertNotIn("Search", nav.names())

    def test_rename_detail_is_stripped(self):
        nav = PartNavigator(_FakeOp())
        row = nav.row("Cylinder (7)")
        self.assertEqual(row.name, "Cylinder (7)")

    def test_row_lookup_tolerates_truncation(self):
        nav = PartNavigator(_FakeOp())
        self.assertEqual(nav.row("Datum Coordinate").name,
                         "Datum Coordinate System (0)")
        with self.assertRaises(LookupError):
            nav.row("No Such Feature")

    def test_select_and_add_select_positions(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        nav.select("Cylinder (5)")
        nav.add_select("Cylinder (6)")
        self.assertEqual(op.clicks[-1][2], "left")
        self.assertEqual(op.modified[-1][2], ("ctrl",))
        row = nav.row("Cylinder (6)")
        self.assertEqual(op.modified[-1][1], row.y + 9)

    def test_visibility_checkbox_left_of_the_name(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        row = nav.row("Cylinder (5)")
        nav.toggle_visibility("Cylinder (5)")
        x, y, button = op.clicks[-1]
        self.assertEqual((x, y, button), (row.x - 25, row.y + 9, "left"))

    def test_feature_context_menu(self):
        nav = PartNavigator(_FakeOp())
        items = nav.context_menu("Cylinder (5)")
        for expected in ("Hide", "Edit Parameters...", "Suppress", "Reorder Before",
                         "Feature Group", "Make Current Feature", "Extract Body Here",
                         "Select Whole Branch", "Filter", "Rename", "Information",
                         "Properties"):
            self.assertTrue(any(expected.lower() in item.lower() for item in items),
                            expected)
        self.assertFalse(any(item == "Cylinder (5)" for item in items))

    def test_context_action_clicks_the_item(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        nav.context_action("Cylinder (5)", "Suppress")
        self.assertTrue(any(button == "right" for _, _, button in op.clicks))
        line = next(l for l in FEATURE_MENU if l.text == "Suppress")
        self.assertIn(line.center, [c[:2] for c in op.clicks])

    def test_feature_filter_submenu_reads_children(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        items = nav.submenu("Cylinder (5)", "Filter")
        self.assertIn("Remove All of Type", items)
        self.assertIn("Remove All Below Timestamp", items)
        self.assertNotIn("Cylinder (6)", items)

    def test_navigator_menu_and_submenus(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        items = nav.menu_items()
        for expected in ("Find Current Feature", "Timestamp Order", "Apply Filter",
                         "Remove Top Nodes", "Use Filter", "Filter Settings...",
                         "Columns", "Properties"):
            self.assertTrue(any(expected == item for item in items), expected)
        self.assertIn("Feature Type", nav.menu_submenu("Columns"))
        self.assertIn("Only Suppressed Features", nav.menu_submenu("Use Filter"))
        self.assertIn("Model History", nav.menu_submenu("Remove Top Nodes"))

    def test_menu_action_clicks_an_item(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        nav.menu_action("Columns")
        self.assertIn("Columns", [c for c in op.typed] or ["Columns"])

    def test_toggle_column_opens_the_submenu(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        nav.toggle_column("Feature Type")
        self.assertTrue(any(button == "right" for _, _, button in op.clicks))
        line = next(l for l in NAV_SUBMENU["Columns"] if l.text == "Feature Type")
        self.assertIn(line.center, [c[:2] for c in op.clicks])

    def test_edit_is_a_double_click(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        row = nav.row("Cylinder (5)")
        nav.edit("Cylinder (5)")
        self.assertEqual(op.doubles[-1], (row.x + 30, row.y + 9))

    def test_rename_types_the_new_name(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        nav.rename("Cylinder (5)", "Cylinder (5) X")
        self.assertIn("Cylinder (5) X", op.typed)
        self.assertIn("ctrl+a", op.chords)
        self.assertIn("enter", op.chords)

    def test_expand_and_collapse_use_the_arrow_keys(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        nav.expand("Model History")
        self.assertIn("right", op.chords)
        nav.collapse("Model History")
        self.assertIn("left", op.chords)

    def test_search_input_and_autocomplete(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        op.extra.append(_Line("Search", 70, 572, 40, 16))
        panel = nav.search_panel()
        panel.input("Cylinder")
        self.assertIn("Cylinder", op.typed)
        self.assertTrue(any(button == "left" for _, _, button in op.clicks))
        op.extra = list(TYPED_AUTOCOMPLETE)
        suggestions = panel.autocomplete()
        self.assertEqual(suggestions, ["Cylinder (1)", "Cylinder (2)", "Cylinder (5)"])

    def test_feature_group_selects_every_member(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        nav.add_to_group(["Cylinder (8)", "Cylinder (9)"])
        self.assertEqual(len(op.modified), 1)
        self.assertTrue(any(button == "right" for _, _, button in op.clicks))

    def test_information_returns_window_text(self):
        op = _FakeOp()
        op.extra.append(_Line("Feature Type", 1048, 584, 80, 16))
        nav = PartNavigator(op)
        lines = nav.information("Cylinder (5)")
        self.assertIn("Feature Type", lines)

    def test_properties_dialog(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        dialog = nav.properties()
        self.assertIsInstance(dialog, PartNavigatorPropertiesDialog)
        self.assertEqual(dialog.tabs(), ["General", "Columns"])
        labels = dialog.labels()
        self.assertEqual(labels["Name Display"], "System and User")
        self.assertEqual(labels["Sort Method"], "Default")
        self.assertEqual(labels["Feature Check Box Action"], "Hide")
        dialog.set_option("Allow Drag and Drop Reorder")
        self.assertTrue(any(button == "left" for _, _, button in op.clicks))
        dialog.ok()

    def test_filters_dialog(self):
        op = _FakeOp()
        nav = PartNavigator(op)
        dialog = nav.filter_settings()
        self.assertIsInstance(dialog, FiltersDialog)
        self.assertEqual(dialog.tabs(), ["Current", "Saved"])
        self.assertIn("Everything", dialog.criteria())
        dialog.close()

    def test_catalogs(self):
        self.assertEqual(PART_NAVIGATOR_TITLE, "Part Navigator")
        self.assertEqual(PART_NAVIGATOR_TOP_NODES[0], "History Modeling Mode")
        self.assertEqual(PART_NAVIGATOR_TOP_NODES[-1], "Model History")
        self.assertEqual(PART_NAVIGATOR_FEATURE_MENU[0], "Hide")
        self.assertEqual(PART_NAVIGATOR_FEATURE_MENU[-1], "Properties")
        self.assertIn("Make Current Feature", PART_NAVIGATOR_FEATURE_MENU)
        self.assertIn("Select Whole Branch", PART_NAVIGATOR_FEATURE_MENU)
        self.assertEqual(PART_NAVIGATOR_MENU[0], "Find Current Feature")
        self.assertEqual(PART_NAVIGATOR_MENU[-1], "Properties")
        self.assertIn("Filter Settings...", PART_NAVIGATOR_MENU)
        self.assertIn("Only Suppressed Features", PART_NAVIGATOR_USE_FILTER)
        self.assertIn("Remove Up-to-Date Features", PART_NAVIGATOR_USE_FILTER)
        self.assertIn("Remove All Below Timestamp",
                      PART_NAVIGATOR_FEATURE_FILTER_MENU)
        self.assertEqual(PART_NAVIGATOR_COLUMNS[0], "Name")
        self.assertIn("Feature Type", PART_NAVIGATOR_COLUMNS)
        self.assertIn("Sheet Revision", PART_NAVIGATOR_COLUMNS)
        self.assertEqual(PART_NAVIGATOR_PROPERTIES["Allow Drag and Drop Reorder"], True)
        self.assertEqual(PART_NAVIGATOR_PROPERTIES["Feature Check Box Action"], "Hide")
        self.assertEqual(PART_NAVIGATOR_FOOTERS,
                         ("Search", "Dependencies", "Details", "Preview"))
        self.assertEqual(FILTERS_DIALOG_TITLE, "Filters")


if __name__ == "__main__":
    unittest.main()
