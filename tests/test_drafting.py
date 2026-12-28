from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def line(text, x=0, y=0, width=120, height=20):
    return SimpleNamespace(text=text, x=x, y=y, width=width, height=height,
                           center=(x + width // 2, y + height // 2))


class FakeOp:
    def __init__(self, lines):
        self.lines = list(lines)

    def ocr(self, **kwargs):
        return list(self.lines)

    def wait(self, seconds):
        return None

    def focus(self):
        return None


class FakeWindow:
    def __init__(self, title):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = SimpleNamespace(x=1350, y=0, width=322, height=600)

    def focus(self):
        return None


class DraftingConstantTests(unittest.TestCase):
    def test_open_methods_are_exposed(self) -> None:
        from nxoperator import NXOperator

        for name in ("open_new_sheet", "open_edit_sheet", "open_sheet_dialog",
                     "drawing_navigator", "drafting_home", "open_base_view",
                     "open_projected_view", "open_update_views",
                     "open_view_boundary", "open_secondary_geometry",
                     "open_drafting_command"):
            self.assertTrue(callable(getattr(NXOperator, name, None)), name)

    def test_sheet_sizes_and_scales(self) -> None:
        from nxoperator.drafting import (
            DRAFTING_SHEET_SCALES,
            DRAFTING_SHEET_SIZES,
            DRAFTING_SHEET_TEMPLATES,
        )

        self.assertEqual(list(DRAFTING_SHEET_SIZES),
                         ["A4", "A3", "A2", "A1", "A0"])
        self.assertEqual(DRAFTING_SHEET_SIZES["A3"], (297, 420))
        self.assertEqual(DRAFTING_SHEET_SCALES[:6],
                         ("20:1", "50:1", "10:1", "5:1", "2:1", "1:1"))
        self.assertEqual(DRAFTING_SHEET_SCALES[-2:], ("1:50", "1:100"))
        self.assertEqual(DRAFTING_SHEET_TEMPLATES, ("A0", "A1", "A2", "A3"))

    def test_home_groups_cover_all_recorded_commands(self) -> None:
        from nxoperator.drafting import (
            DRAFTING_ANNOTATION_COMMANDS,
            DRAFTING_DIMENSION_COMMANDS,
            DRAFTING_HOME_GROUPS,
            DRAFTING_TABLE_COMMANDS,
        )

        groups = {entry["group"]: entry["commands"] for entry in DRAFTING_HOME_GROUPS}
        self.assertEqual(list(groups), ["Sheet", "View", "Dimension",
                                        "Annotation", "Table", "Display"])
        for command in ("New Sheet", "Edit Sheet"):
            self.assertIn(command, groups["Sheet"])
        for command in ("Base View", "Projected View", "Section View",
                        "Detail View", "Update Views", "View Boundary",
                        "Secondary Geometry in View", "View Dependent Edit"):
            self.assertIn(command, groups["View"])
        for group, commands in (("Dimension", DRAFTING_DIMENSION_COMMANDS),
                                ("Annotation", DRAFTING_ANNOTATION_COMMANDS),
                                ("Table", DRAFTING_TABLE_COMMANDS)):
            for command in commands:
                self.assertIn(command, groups[group])
        self.assertEqual(groups["Display"], ("Edit Settings",))

    def test_view_split_menu_and_base_views(self) -> None:
        from nxoperator.drafting import (
            DRAFTING_BASE_MODEL_VIEWS,
            DRAFTING_BASE_SCALES,
            DRAFTING_VIEW_MENU,
        )

        self.assertEqual(DRAFTING_VIEW_MENU, (
            "Update Views", "Move/Copy View", "View Alignment",
            "View Boundary", "Secondary Geometry in View",
            "View Dependent Edit"))
        self.assertEqual(DRAFTING_BASE_MODEL_VIEWS,
                         ("Top", "Front", "Right", "Back", "Bottom", "Left",
                          "Isometric", "Trimetric"))
        self.assertIn("Ratio", DRAFTING_BASE_SCALES)
        self.assertIn("Expression", DRAFTING_BASE_SCALES)


class DraftingHelperTests(unittest.TestCase):
    def test_split_search_rows_are_matched_to_the_command(self) -> None:
        from nxoperator.drafting import _pick_search_result

        results = [SimpleNamespace(name="View"), SimpleNamespace(name="Projected")]
        hit = _pick_search_result(results, "Projected View")
        self.assertEqual(hit.name, "Projected")

        results = [SimpleNamespace(name="A Note"), SimpleNamespace(name="Release Notes")]
        hit = _pick_search_result(results, "Note")
        self.assertEqual(hit.name, "A Note")

    def test_sheet_dialog_reads_size_scale_and_name(self) -> None:
        from nxoperator.drafting import SheetDialog

        lines = [
            line("Sheet", 1375, 3, 46, 18),
            line("Use Template", 1364, 60, 102, 19),
            line("Standard Size", 1379, 84, 86, 16),
            line("Custom Size", 1363, 107, 93, 17),
            line("Size", 1361, 130, 31, 19),
            line("A0 - 841 x 1189", 1522, 132, 95, 14),
            line("Scale", 1362, 158, 36, 18),
            line("1:1", 1521, 158, 22, 18),
            line("Sheets in Drawing", 1361, 221, 110, 22),
            line("Drawing Sheet Name", 1362, 324, 129, 19),
            line("Sheet 1", 1366, 347, 51, 21),
            line("Sheet Number", 1363, 374, 88, 14),
            line("1", 1480, 375, 10, 14),
            line("Revision", 1363, 400, 53, 15),
            line("A", 1578, 400, 12, 15),
            line("Settings", 1376, 434, 60, 18),
            line("OK", 1463, 481, 27, 20),
            line("Apply", 1529, 482, 41, 22),
            line("Cancel", 1601, 482, 44, 17),
        ]
        dialog = SheetDialog(FakeOp(lines), FakeWindow("Sheet"))
        self.assertEqual(dialog.size(), "A0 - 841 x 1189")
        self.assertEqual(dialog.size_name(), "A0")
        self.assertEqual(dialog.scale(), "1:1")
        self.assertEqual(dialog.sheet_name(), "Sheet 1")
        self.assertEqual(dialog.sheets_in_drawing(), [])
        self.assertEqual(dialog.sheet_number.value(), 1.0)
        self.assertEqual(dialog.revision.text(), "A")
        self.assertEqual(dialog.buttons(), ["OK", "Apply", "Cancel"])

    def test_base_view_dialog_reads_model_view_and_scale(self) -> None:
        from nxoperator.drafting import BaseViewDialog

        lines = [
            line("Base View", 1306, 3, 80, 20),
            line("Part", 1306, 32, 35, 18),
            line("Scale", 1306, 360, 40, 18),
            line("Scale", 1291, 390, 40, 18),
            line("1:1", 1451, 390, 25, 18),
            line("Model View", 1306, 258, 80, 18),
            line("Model View to Use", 1292, 289, 140, 18),
            line("Top", 1446, 286, 30, 18),
            line("Close", 1533, 501, 40, 18),
        ]
        dialog = BaseViewDialog(FakeOp(lines), FakeWindow("Base View"))
        self.assertEqual(dialog.model_view.text(), "Top")
        self.assertEqual(dialog.scale.text(), "1:1")
        self.assertEqual(dialog.buttons(), ["Close"])

    def test_drafting_home_command_lookup(self) -> None:
        from nxoperator.drafting import DraftingHome

        home = DraftingHome(FakeOp([]))
        self.assertEqual(home.command("Base View"), {"group": "View",
                                                    "command": "Base View"})
        self.assertEqual(home.command("Rapid Dimension"),
                         {"group": "Dimension", "command": "Rapid Dimension"})
        self.assertIn("Edit Settings", home.commands())
        with self.assertRaises(KeyError):
            home.command("Extrude")

    def test_navigator_views_between_sheet_and_out_of_date(self) -> None:
        from nxoperator.drafting import DrawingNavigator

        lines = [
            line("Drawing", 66, 233, 87, 20),
            line('Sheet "Sheet 1" (Work)', 94, 251, 147, 21),
            line('Imported "Top@1"', 101, 271, 140, 23),
            line("Out of Date", 83, 287, 110, 25),
            line("Model History", 94, 313, 100, 20),
            line("Block (0)", 114, 333, 60, 20),
        ]
        nav = DrawingNavigator(FakeOp(lines))
        self.assertEqual(nav.views(), ['Imported "Top@1"'])
        self.assertEqual(nav.sheets(), ['Sheet "Sheet 1" (Work)'])
        self.assertEqual(nav.drawing_row(), "Drawing")


if __name__ == "__main__":
    unittest.main()
