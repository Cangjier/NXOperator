"""Offline tests for the NX 2606 file / PMI-view objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.files_pmi import (  # noqa: E402
    ASSEMBLY_LOAD_GROUPS,
    ASSEMBLY_LOAD_OPTION,
    ASSEMBLY_LOAD_SCOPES,
    ASSEMBLY_PART_VERSIONS,
    FILE_CLOSE_ITEMS,
    FILE_MENU_ITEMS,
    FILE_PREFERENCES_ITEMS,
    FILE_SAVE_ITEMS,
    MBD_MODEL_VIEWS_MENU,
    MBD_PMI_MENU,
    MBD_STANDARD_VIEWS,
    NEW_CATEGORY_TABS,
    NEW_DRAWING_TEMPLATES,
    NEW_MODEL_TEMPLATES,
    OPEN_FILE_TYPE,
    PART_FILE_FIELDS,
    PART_PROPERTY_TABS,
    AssemblyLoadOptionsDialog,
    FileMenu,
    MbdNavigator,
    MbdView,
    PartPropertiesDialog,
    parse_file_menu,
    parse_navigator_rows,
    parse_part_file_table,
    parse_submenu,
    parse_templates,
)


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


class _FakeOp:
    def __init__(self, full=None, window_lines=None, windows=None):
        self.full = list(full or [])
        self.window_lines = list(window_lines or [])
        self.windows = dict(windows or {})
        self.target = _Win()
        self.calls = []

    def find_window(self, title, *, timeout=0.0, exact=False):
        if title in self.windows:
            return self.windows[title]
        raise LookupError(title)

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(self.full) if full_screen else list(self.window_lines)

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


class _Box:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class TestCatalogs(unittest.TestCase):
    def test_file_menu_order(self):
        self.assertEqual(FILE_MENU_ITEMS[:6],
                         ("New...", "Open...", "Close", "Save", "Preferences", "Print..."))
        self.assertIn("Properties", FILE_MENU_ITEMS)
        self.assertEqual(FILE_MENU_ITEMS[-1], "Exit")

    def test_save_submenu(self):
        self.assertEqual(FILE_SAVE_ITEMS, (
            "Save", "Save Work Part Only", "Save As...", "Save All",
            "Save Bookmark...", "Save Options...",
        ))

    def test_close_submenu(self):
        self.assertEqual(len(FILE_CLOSE_ITEMS), 8)
        self.assertIn("Save All and Close", FILE_CLOSE_ITEMS)
        self.assertIn("Save All and Exit", FILE_CLOSE_ITEMS)

    def test_preferences_submenu(self):
        self.assertEqual(FILE_PREFERENCES_ITEMS,
                         ("Modeling...", "Assembly Load Options...", "PMI...", "Assemblies..."))

    def test_templates(self):
        self.assertEqual(NEW_MODEL_TEMPLATES[:3], ("Model", "Assembly", "Shape Studio"))
        self.assertIn("Drawing", NEW_CATEGORY_TABS)
        self.assertNotIn("Drawing", NEW_MODEL_TEMPLATES)
        self.assertEqual(NEW_DRAWING_TEMPLATES[:3], ("A0 - Size", "A1 - Size", "A2 - Size"))

    def test_open_file_type(self):
        self.assertEqual(OPEN_FILE_TYPE, "Part Files (*.prt)")

    def test_properties_tabs_and_fields(self):
        self.assertEqual(PART_PROPERTY_TABS,
                         ("Attributes", "Displayed Part", "Mass", "Part File", "Preview"))
        self.assertIn("Part File Type", PART_FILE_FIELDS)
        self.assertIn("Part File Format", PART_FILE_FIELDS)

    def test_assembly_load_options(self):
        self.assertEqual(ASSEMBLY_LOAD_GROUPS[0], "Part Versions")
        self.assertEqual(ASSEMBLY_LOAD_SCOPES[0], "All Components")
        self.assertEqual(ASSEMBLY_PART_VERSIONS[0], "From Folder")
        self.assertEqual(ASSEMBLY_LOAD_OPTION[0], "Minimally Load - Lightweight")

    def test_mbd_catalogs(self):
        self.assertEqual(MBD_STANDARD_VIEWS,
                         ("Back", "Bottom", "Front", "Isometric", "Left", "Right", "Top", "Trimetric"))
        self.assertIn("Add View", MBD_MODEL_VIEWS_MENU)
        self.assertEqual(MBD_PMI_MENU, ("Hide", "Delete", "Suppress..."))


class TestParsing(unittest.TestCase):
    def test_file_menu_exact_items(self):
        lines = [
            _Line("New...", 50, 79),
            _Line("Saves the work part and any modified components.", 300, 96),
            _Line("Open...", 51, 111),
            _Line("Close", 50, 143),
            _Line("Save", 48, 184),
            _Line("Preferences", 60, 215),
            _Line("Properties", 62, 499),
            _Line("Exit", 45, 581),
        ]
        self.assertEqual(parse_file_menu(lines),
                         ["New...", "Open...", "Close", "Save", "Preferences", "Properties", "Exit"])

    def test_submenu_ignores_descriptions(self):
        lines = [
            _Line("Save", 253, 77),
            _Line("Saves the work part and any modified components.", 373, 96),
            _Line("Save Work Part Only", 296, 134),
            _Line("Join the two strings", 310, 150),
            _Line("Save As...", 265, 193),
            _Line("Save All", 261, 251),
            _Line("Save Bookmark...", 287, 309),
            _Line("Save Options...", 279, 376),
        ]
        self.assertEqual(parse_submenu(lines, FILE_SAVE_ITEMS), list(FILE_SAVE_ITEMS))

    def test_templates(self):
        lines = [
            _Line("Model", 55, 253),
            _Line("Model", 282, 253),
            _Line("Assembly", 63, 273),
            _Line("Shape Studio", 74, 293),
            _Line("Sheet Metal", 71, 313),
            _Line("Blank", 52, 394),
        ]
        self.assertEqual(parse_templates(lines, NEW_MODEL_TEMPLATES),
                         ["Model", "Assembly", "Shape Studio", "Sheet Metal", "Blank"])

    def test_part_file_table(self):
        lines = [
            _Line("Header Status", 1304, 128),
            _Line("0", 1418, 128),
            _Line("Machine Format", 1311, 168),
            _Line("NT x64", 1435, 168),
            _Line("File Compression", 1314, 188),
            _Line("On", 1424, 188),
            _Line("Part File Format", 1310, 208),
            _Line("NX 2606", 1440, 208),
            _Line("Part File Type", 1302, 228),
            _Line("Default", 1436, 228),
            _Line("Creation Date", 1304, 248),
            _Line("29-Dec-2026", 1452, 248),
            _Line("Remembered Assembly Constraints", 1362, 465),
        ]
        table = parse_part_file_table(lines)
        self.assertEqual(table["Header Status"], "0")
        self.assertEqual(table["Machine Format"], "NT x64")
        self.assertEqual(table["File Compression"], "On")
        self.assertEqual(table["Part File Format"], "NX 2606")
        self.assertEqual(table["Part File Type"], "Default")
        self.assertEqual(table["Creation Date"], "29-Dec-2026")
        self.assertNotIn("Remembered Assembly Constraints", table)

    def test_part_file_table_missing_values(self):
        lines = [
            _Line("Header Status", 1304, 128),
            _Line("Header Description", 1320, 148),
            _Line("Not Available", 1453, 148),
            _Line("Creation Time", 1305, 268),
        ]
        table = parse_part_file_table(lines)
        self.assertEqual(table, {"Header Description": "Not Available"})

    def test_navigator_rows(self):
        lines = [
            _Line("Name", 76, 227),
            _Line("Source", 277, 227),
            _Line("Status", 326, 227),
            _Line("Model Views", 127, 247),
            _Line("Standard", 135, 267),
            _Line("PMI", 96, 287),
            _Line("Dimension", 140, 307),
            _Line("Dependencies", 114, 462),
            _Line("Details", 90, 497),
            _Line("Parameter", 96, 530),
        ]
        rows = parse_navigator_rows(lines, _Box(0, 220, 340, 300))
        self.assertEqual(rows, ["Model Views", "Standard", "PMI", "Dimension"])


class TestObjects(unittest.TestCase):
    def test_file_menu_items_and_choose(self):
        base = [
            _Line("File", 20, 40),
            _Line("New...", 50, 79),
            _Line("Open...", 51, 111),
            _Line("Close", 50, 143),
            _Line("Save", 48, 184),
            _Line("Properties", 62, 499),
        ]
        submenu = base + [
            _Line("Save", 253, 77),
            _Line("Save As...", 265, 193),
            _Line("Save Work Part Only", 296, 134),
        ]
        op = _FakeOp(full=base)
        menu = FileMenu(op).open()
        self.assertTrue(any(call[0] == "click" and call[1][0] == 80 and call[1][1] == 49
                            for call in op.calls))
        self.assertEqual(menu.items()[0], "New...")
        self.assertIn("Properties", menu.items())
        op = _FakeOp(full=submenu)
        menu = FileMenu(op)
        self.assertEqual(menu.submenu("Save"),
                         ["Save", "Save Work Part Only", "Save As..."])
        menu.choose("Save", "Save As...")
        self.assertIn(("click", (325.0, 202.0)), op.calls)

    def test_new_dialog_flow(self):
        window = _Win("New", _Rect(0, 0, 913, 775))
        lines = [
            _Line("Drawing", 256, 103),
            _Line("Model", 46, 103),
            _Line("A3 - Size", 61, 313),
            _Line("Blank", 53, 353),
            _Line("Name", 42, 583),
            _Line("nx_fp_pmi_model_dwg1.prt", 189, 584),
            _Line("Folder", 43, 617),
            _Line("C:\\parts", 297, 618),
            _Line("Part to Create a Drawing of", 125, 657),
            _Line("Name", 42, 688),
            _Line("nx_fp_pmi_model", 121, 688),
            _Line("Name: Model", 713, 188),
            _Line("Type: Drawing", 713, 212),
            _Line("Relationship: Reference Existing Part", 713, 236),
            _Line("OK", 791, 748),
            _Line("Cancel", 862, 749),
        ]
        op = _FakeOp(window_lines=lines, windows={"New": window})
        dialog = FileMenu(op)  # not opened; construct the dialog directly below
        from nxoperator.files_pmi import NewFileDialog

        dialog = NewFileDialog(op, window)
        self.assertIn("Drawing", dialog.tabs())
        self.assertIn("A3 - Size", dialog.templates())
        self.assertEqual(dialog.properties()["Type"], "Drawing")
        self.assertEqual(dialog.properties()["Relationship"], "Reference Existing Part")
        self.assertEqual(dialog.name(), "nx_fp_pmi_model_dwg1.prt")
        self.assertEqual(dialog.reference_part(), "nx_fp_pmi_model")
        dialog.select_tab("Drawing")
        dialog.select_template("A3 - Size")
        self.assertTrue(any(call[0] == "click" and call[1][0] == 316 and call[1][1] == 112
                            for call in op.calls))
        self.assertTrue(any(call[0] == "click" and call[1][0] == 121 and call[1][1] == 322
                            for call in op.calls))

    def test_part_properties_dialog(self):
        window = _Win("Displayed Part Properties", _Rect(1140, 0, 700, 911))
        lines = [
            _Line("Attributes", 1287, 48),
            _Line("Part File", 1504, 48),
            _Line("Header Status", 1304, 128),
            _Line("0", 1418, 128),
            _Line("Part File Format", 1310, 208),
            _Line("NX 2606", 1440, 208),
            _Line("Part File Type", 1302, 228),
            _Line("Default", 1436, 228),
            _Line("OK", 1740, 887),
        ]
        op = _FakeOp(window_lines=lines, windows={"Displayed Part Properties": window})
        dialog = PartPropertiesDialog(op, window)
        self.assertIn("Part File", dialog.tabs())
        dialog.select_tab("Part File")
        table = dialog.part_file()
        self.assertEqual(table["Part File Format"], "NX 2606")
        self.assertEqual(table["Part File Type"], "Default")

    def test_assembly_load_options_values(self):
        window = _Win("Assembly Load Options", _Rect(0, 0, 322, 381))
        lines = [
            _Line("Part Versions", 75, 40),
            _Line("From Folder", 209, 71),
            _Line("Scope", 49, 108),
            _Line("All Components", 220, 139),
            _Line("Option", 35, 165),
            _Line("Minimally Load - Li", 231, 166),
            _Line("Load Interpart Data", 88, 190),
            _Line("Load Behavior", 78, 224),
            _Line("Reference Sets", 80, 251),
            _Line("Bookmark Restore Options", 122, 278),
            _Line("Saved Load Options", 97, 305),
            _Line("Cancel", 272, 354),
        ]
        op = _FakeOp(window_lines=lines, windows={"Assembly Load Options": window})
        dialog = AssemblyLoadOptionsDialog(op, window)
        self.assertEqual(dialog.groups(), list(ASSEMBLY_LOAD_GROUPS))
        self.assertEqual(dialog.values()["Part Versions"], "From Folder")
        self.assertEqual(dialog.values()["Scope"], "All Components")
        self.assertEqual(dialog.values()["Option"], "Minimally Load - Lightweight")
        dialog.cancel()
        self.assertIn(("click", (332.0, 363.0)), op.calls)

    def test_mbd_navigator_views(self):
        full = [
            _Line("MBD Navigator", 102, 196),
            _Line("Model Views", 128, 247),
            _Line("Standard", 136, 267),
            _Line("Back", 135, 287),
            _Line("Bottom", 148, 308),
            _Line("Front", 134, 328),
            _Line("Isometric", 147, 348),
            _Line("Left", 131, 367),
            _Line("Right", 137, 388),
            _Line("Top", 132, 408),
            _Line("Trimetric (Work, ..", 176, 428),
            _Line("PMI", 96, 450),
            _Line("Dimension", 140, 470),
        ]
        op = _FakeOp(full=full)
        nav = MbdNavigator(op).open()
        views = nav.views()
        self.assertEqual([v.name for v in views][:3], ["Back", "Bottom", "Front"])
        self.assertEqual(len(views), 8)
        trimetric = views[-1]
        self.assertEqual(trimetric, MbdView("Trimetric", active=True))
        self.assertEqual(nav.tree()[:4], ["Model Views", "Standard", "Back", "Bottom"])

    def test_mbd_navigator_context_menu(self):
        full = [
            _Line("MBD Navigator", 102, 196),
            _Line("Model Views", 128, 247),
            _Line("Add View", 182, 261),
            _Line("Add View Set...", 196, 286),
            _Line("New Folder", 188, 310),
            _Line("Organize By", 206, 334),
        ]
        op = _FakeOp(full=full)
        nav = MbdNavigator(op)
        self.assertEqual(nav.context_menu("Model Views"),
                         ["Add View", "Add View Set...", "New Folder", "Organize By"])
        self.assertTrue(any(call[0] == "right_click" for call in op.calls))

    def test_pmi_visible_scans_ocr(self):
        op = _FakeOp(full=[_Line("63,1", 453, 481), _Line("Ø40", 790, 540)])
        nav = MbdNavigator(op)
        self.assertTrue(nav.pmi_visible("63,1"))
        self.assertFalse(nav.pmi_visible("12,5"))


if __name__ == "__main__":
    unittest.main()
