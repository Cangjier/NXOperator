"""Offline tests for the NX 2606 Extend Sheet dialog objects."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.extend_sheet import (  # noqa: E402
    EXTEND_SHEET_BODY_OUTPUTS,
    EXTEND_SHEET_EDGE_SHAPES,
    EXTEND_SHEET_GEAR_ITEMS,
    EXTEND_SHEET_LIMITS,
    EXTEND_SHEET_RULES,
    EXTEND_SHEET_SURFACE_SHAPES,
    ExtendSheetChoice,
    ExtendSheetDialog,
    ExtendSheetDialogOptions,
    ExtendSheetFold,
    ExtendSheetFooter,
    ExtendSheetHud,
    ExtendSheetHudOptions,
    ExtendSheetMenu,
    ExtendSheetSelection,
    ExtendSheetSelectionRule,
    ExtendSheetSettings,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Extend Sheet"
    process = "ugraf.exe"
    rect = _Rect(1235, 0, 322, 454)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=100, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _Shot:
    def __init__(self, rect=None, colour=(255, 255, 255)):
        self.rect = rect
        self.colour = colour

    def pixel(self, x, y):
        return self.colour


class _FakeOp:
    def __init__(self, lines):
        self.lines = list(lines)
        self.calls = []
        self.window = _Win()

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(self.lines)

    def screenshot_full(self, path=None):
        return _Shot()

    def screenshot(self, window=None, path=None):
        return _Shot(self.window.rect)

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))


def _settings_lines():
    return [
        _Line("Extend Sheet", 1260, 4, 92, 16),
        _Line("Edge", 1257, 30, 46, 21),
        _Line("Select Edge (0)", 1246, 61, 116, 25),
        _Line("Limit", 1245, 105, 56, 18),
        _Line("Limit", 1245, 134, 38, 22),
        _Line("Offset", 1422, 134, 47, 21),
        _Line("Offset", 1245, 160, 46, 25),
        _Line("5", 1408, 166, 9, 12),
        _Line("mm", 1482, 165, 32, 18),
        _Line("Settings", 1245, 197, 78, 25),
        _Line("Surface Extension Shape", 1246, 230, 150, 20),
        _Line("Natural Curvature", 1403, 228, 114, 23),
        _Line("Edge Extension Shape", 1245, 256, 137, 21),
        _Line("Automatic", 1404, 258, 67, 20),
        _Line("Botpy Ouput", 1246, 285, 83, 21),
        _Line("Extend Original She", 1405, 285, 123, 20),
        _Line("Copy Original Body", 1261, 310, 123, 19),
        _Line("Tolerance", 1247, 334, 67, 20),
        _Line("0.010", 1459, 334, 84, 21),
        _Line("Preview", 1250, 371, 60, 17),
        _Line("Show Result", 1449, 372, 75, 15),
        _Line("OK", 1350, 422, 24, 17),
        _Line("Apply", 1414, 420, 41, 23),
        _Line("Cancel", 1485, 422, 44, 17),
    ]


class ExtendSheetObjectTests(unittest.TestCase):
    def test_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_extend_sheet", None)))

    def test_observed_catalogues(self) -> None:
        self.assertEqual(
            EXTEND_SHEET_RULES,
            ("Single Edge", "Connected Edges", "Tangent Edges",
             "Feature Edges", "Outer Edges of Faces", "Sheet Edges",
             "Feature Intersection Edges"))
        self.assertEqual(EXTEND_SHEET_LIMITS, ("Offset", "Until Selected"))
        self.assertEqual(EXTEND_SHEET_SURFACE_SHAPES,
                         ("Natural Curvature", "Natural Tangent", "Mirrored"))
        self.assertEqual(EXTEND_SHEET_EDGE_SHAPES,
                         ("Automatic", "Tangent", "Orthogonal"))
        self.assertEqual(EXTEND_SHEET_BODY_OUTPUTS,
                         ("Extend Original Sheet", "Extend as New Face",
                          "Extend as New Sheet"))
        self.assertIn("Extend Sheet (Less)", EXTEND_SHEET_GEAR_ITEMS)
        self.assertIn("Extend Sheet (More)", EXTEND_SHEET_GEAR_ITEMS)
        self.assertIn("Hide Collapsed Groups", EXTEND_SHEET_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", EXTEND_SHEET_GEAR_ITEMS)
        self.assertIn("Reset", EXTEND_SHEET_GEAR_ITEMS)
        self.assertIn("Help (F1)", EXTEND_SHEET_GEAR_ITEMS)

    def test_limit_reads_offset_and_distance(self) -> None:
        dialog = ExtendSheetDialog(_FakeOp(_settings_lines()), _Win())
        self.assertEqual(dialog.limit.mode(), "Offset")
        self.assertEqual(dialog.offset.value(), 5.0)
        self.assertEqual(dialog.edge.count(), 0)

    def test_until_selected_adds_a_face_row(self) -> None:
        lines = [line for line in _settings_lines()
                 if line.text not in ("Offset", "5", "mm")]
        lines.append(_Line("Until Selected", 1419, 134, 91, 20))
        lines.append(_Line("Select Face (0)", 1249, 165, 110, 18))
        dialog = ExtendSheetDialog(_FakeOp(lines), _Win())
        self.assertEqual(dialog.limit.mode(), "Until Selected")
        self.assertTrue(dialog.face.exists())
        self.assertEqual(dialog.face.count(), 0)

    def test_settings_values_and_clipped_body_output_label(self) -> None:
        dialog = ExtendSheetDialog(_FakeOp(_settings_lines()), _Win())
        self.assertTrue(dialog.settings.expanded())
        values = dialog.settings.values()
        self.assertEqual(values["surface_shape"], "Natural Curvature")
        self.assertEqual(values["edge_shape"], "Automatic")
        self.assertEqual(values["body_output"], "Extend Original Sheet")
        self.assertFalse(values["copy_original_body"])
        self.assertEqual(values["tolerance"], 0.01)

    def test_copy_original_body_clicks_the_box_left_of_the_label(self) -> None:
        op = _FakeOp(_settings_lines())
        dialog = ExtendSheetDialog(op, _Win())
        dialog.settings.copy_original_body.toggle()
        # The check box is the column 20 px right of the dialog's left edge.
        self.assertIn(("click", (1255, 319)), op.calls)

    def test_copy_original_body_reads_the_teal_box(self) -> None:
        class _TealOp(_FakeOp):
            def screenshot(self, window=None, path=None):
                return _Shot(self.window.rect, (209, 255, 242))

        dialog = ExtendSheetDialog(_TealOp(_settings_lines()), _Win())
        self.assertTrue(dialog.settings.copy_original_body.checked())
        dialog = ExtendSheetDialog(_FakeOp(_settings_lines()), _Win())
        self.assertFalse(dialog.settings.copy_original_body.checked())

    def test_body_output_menu_choice(self) -> None:
        lines = _settings_lines()
        lines.append(_Line("Extend as New Face", 1404, 327, 125, 20))
        op = _FakeOp(lines)
        dialog = ExtendSheetDialog(op, _Win())
        choice = ExtendSheetChoice(
            dialog, "Body Output", EXTEND_SHEET_BODY_OUTPUTS,
            aliases=("Body Output", "Botpy Ouput", "Bopdy Oput", "Body Oput"))
        choice.set_mode("Extend as New Face")
        self.assertIn(("click", (1466.5, 337.0)), op.calls)

    def test_hud_rule_line_and_options_object(self) -> None:
        lines = _settings_lines() + [_Line("Single Edge", 816, 222, 70, 21)]
        dialog = ExtendSheetDialog(_FakeOp(lines), _Win())
        hud = ExtendSheetHud(dialog)
        self.assertEqual(hud.filter(), "Single Edge")
        self.assertTrue(issubclass(ExtendSheetHudOptions, object))

    def test_fold_expanded_detection(self) -> None:
        dialog = ExtendSheetDialog(_FakeOp(_settings_lines()), _Win())
        fold = ExtendSheetFold(dialog, "Settings",
                               ("Surface Extension Shape", "Tolerance"))
        self.assertTrue(fold.expanded())
        collapsed = [line for line in _settings_lines()
                     if not line.text.startswith(("Surface Extension", "Natural",
                                                  "Edge Extension", "Automatic",
                                                  "Botpy", "Extend Original",
                                                  "Copy Original", "Tolerance",
                                                  "0.010"))]
        dialog = ExtendSheetDialog(_FakeOp(collapsed), _Win())
        fold = ExtendSheetFold(dialog, "Settings",
                               ("Surface Extension Shape", "Tolerance"))
        self.assertFalse(fold.expanded())

    def test_selection_count_tracks_multiple_edges(self) -> None:
        lines = [line for line in _settings_lines()
                 if line.text != "Select Edge (0)"]
        lines.append(_Line("Select Edge (3)", 1246, 61, 116, 25))
        dialog = ExtendSheetDialog(_FakeOp(lines), _Win())
        self.assertEqual(dialog.edge.count(), 3)

    def test_public_classes_are_importable(self) -> None:
        for cls in (ExtendSheetChoice, ExtendSheetDialog,
                    ExtendSheetDialogOptions, ExtendSheetFold,
                    ExtendSheetFooter, ExtendSheetHud,
                    ExtendSheetHudOptions, ExtendSheetMenu,
                    ExtendSheetSelection, ExtendSheetSelectionRule,
                    ExtendSheetSettings):
            self.assertTrue(isinstance(cls, type))


if __name__ == "__main__":
    unittest.main()
