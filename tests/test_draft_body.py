from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Rect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title: str = "Draft Body", x: int = 1230, y: int = 0,
                 w: int = 322, h: int = 555) -> None:
        self.title, self.process = title, "ugraf.exe"
        self.rect = _Rect(x, y, w, h)

    def focus(self) -> bool:
        return True


class _Line:
    def __init__(self, text: str, x: int, y: int, width: int = 100,
                 height: int = 18) -> None:
        self.text, self.x, self.y = text, x, y
        self.width, self.height = width, height

    @property
    def center(self) -> tuple[float, float]:
        return (self.x + self.width / 2, self.y + self.height / 2)


class _FakeOp:
    def __init__(self, lines, full=None, popups=None, region_lines=None):
        self.win = _Win()
        self.lines = list(lines)
        self.full = list(full if full is not None else lines)
        self.popups = list(popups or [])
        self.region_lines = list(region_lines or [])
        self.calls: list[tuple] = []
        self.typed: list[str] = []

    def find_window(self, title=None, *, exact=True, timeout=2.0, **kwargs):
        if title == self.win.title:
            return self.win
        raise LookupError("no window matched: %r" % (title,))

    def focus(self):
        return self.win

    def wait(self, *_a, **_k):
        return None

    def ocr(self, *, window=None, full_screen=False, region=None, **kwargs):
        if window is not None:
            return list(self.lines)
        if region is not None:
            return list(self.region_lines)
        if self.popups:
            return self.popups.pop(0)
        return list(self.full)

    def click(self, x, y, **kwargs):
        self.calls.append(("click", round(x), round(y)))

    def double_click(self, x, y, **kwargs):
        self.calls.append(("double_click", round(x), round(y)))

    def right_click(self, x, y):
        self.calls.append(("right_click", round(x), round(y)))

    def move(self, x, y):
        return (x, y)

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def key(self, name, **kwargs):
        self.calls.append(("key", name))

    def type_text(self, text, **kwargs):
        self.typed.append(text)
        self.calls.append(("type", text))


WINDOW_LINES = [
    _Line("Draft Body", 1259, 5, 100, 18),
    _Line("Face", 1283, 43, 40, 18),
    _Line("Parting Object", 1308, 81, 100, 18),
    _Line("Use Drafted Body as Parting Object", 1366, 109, 180, 18),
    _Line("Select Parting Object (0)", 1325, 138, 160, 18),
    _Line("Draw Direction", 1310, 177, 100, 18),
    _Line("Specify Vector", 1297, 212, 98, 18),
    _Line("Face", 1274, 251, 40, 18),
    _Line("Select Face (0)", 1297, 285, 90, 18),
    _Line("Draft Angle", 1298, 326, 80, 18),
    _Line("Angle", 1261, 357, 45, 18),
    _Line("10", 1411, 356, 20, 18),
    _Line("Match Faces at Parting Object", 1361, 393, 180, 18),
    _Line("Faces to Move to Drafted Face", 1363, 419, 180, 18),
    _Line("Settings", 1286, 447, 60, 18),
    _Line("Preview", 1280, 475, 55, 18),
    _Line("Show Result", 1481, 474, 90, 18),
    _Line("OK", 1356, 525, 26, 18),
    _Line("Apply", 1429, 526, 40, 18),
    _Line("Cancel", 1500, 525, 44, 18),
]

EXPANDED_FACE = WINDOW_LINES[:13] + [
    _Line("Match Type", 1279, 423, 70, 18),
    _Line("None", 1419, 423, 40, 18),
    _Line("Extreme Face Point Overrides Stationary", 1361, 442, 220, 18),
    _Line("Match Scope", 1283, 450, 80, 18),
    _Line("All", 1411, 450, 25, 18),
    _Line("Repair Parting Edges", 1307, 478, 120, 18),
    _Line("With Fillet", 1432, 478, 70, 18),
    _Line("Fillet Radius", 1279, 505, 90, 18),
    _Line("2.5", 1412, 505, 25, 18),
    _Line("Faces to Move to Drafted Face", 1363, 540, 180, 18),
    _Line("Settings", 1286, 550, 60, 18),
    _Line("Draft Method", 1284, 580, 90, 18),
    _Line("True Draft", 1434, 580, 70, 18),
    _Line("Tolerance", 1273, 606, 70, 18),
    _Line("0.010", 1484, 606, 50, 18),
    _Line("mm", 1520, 607, 24, 18),
    _Line("Preview", 1280, 640, 55, 18),
    _Line("OK", 1356, 690, 26, 18),
]

EDGE_LINES = [
    _Line("Draft Body", 1259, 5, 100, 18),
    _Line("Edge", 1284, 43, 40, 18),
    _Line("Parting Object", 1308, 81, 100, 18),
    _Line("Use Drafted Body as Parting Object", 1366, 109, 180, 18),
    _Line("Select Parting Object (0)", 1325, 138, 160, 18),
    _Line("Draw Direction", 1310, 177, 100, 18),
    _Line("Specify Vector", 1297, 212, 98, 18),
    _Line("Stationary Edges", 1316, 252, 120, 18),
    _Line("Location", 1269, 282, 60, 18),
    _Line("Above and Below", 1455, 282, 90, 18),
    _Line("Select Edges above Parting (0)", 1325, 313, 190, 18),
    _Line("Select Edges below Parting (0)", 1324, 346, 190, 18),
    _Line("Draft Angle", 1298, 386, 80, 18),
    _Line("Match Faces at Parting Object", 1361, 454, 180, 18),
    _Line("Match Type", 1279, 484, 70, 18),
    _Line("From Edges", 1430, 484, 70, 18),
    _Line("Edges to Move to Drafted Face", 1365, 575, 180, 18),
    _Line("Settings", 1286, 602, 60, 18),
    _Line("Draft Method", 1284, 632, 90, 18),
    _Line("True Draft", 1434, 631, 70, 18),
    _Line("Tolerance", 1273, 658, 70, 18),
    _Line("0.010", 1484, 658, 50, 18),
    _Line("Preview", 1280, 694, 55, 18),
    _Line("OK", 1356, 745, 26, 18),
    _Line("Apply", 1429, 746, 40, 18),
    _Line("Cancel", 1500, 745, 44, 18),
]

HUD = [_Line("Tangent Faces", 1019, 225, 90, 18)]
RULE_POPUP = [
    _Line("Single Face", 1014, 250, 80, 18),
    _Line("Adjacent Faces", 1014, 272, 95, 18),
    _Line("Tangent Faces", 1014, 294, 90, 18),
    _Line("Feature Faces", 1014, 316, 90, 18),
    _Line("Body Faces", 1014, 338, 75, 18),
    _Line("Region Faces", 1014, 360, 85, 18),
    _Line("Tangent Region Faces", 1014, 382, 140, 18),
]


class DraftBodyObjectTests(unittest.TestCase):
    def test_open_draft_body_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_draft_body", None)))

    def test_observed_constants(self) -> None:
        from nxoperator.draft_body import (
            DRAFT_BODY_DRAFT_METHODS,
            DRAFT_BODY_EDGE_MATCH_TYPES,
            DRAFT_BODY_FACE_MATCH_TYPES,
            DRAFT_BODY_FACE_RULES,
            DRAFT_BODY_FOOTER,
            DRAFT_BODY_GEAR_ITEMS,
            DRAFT_BODY_HUD_OPTIONS,
            DRAFT_BODY_LOCATIONS,
            DRAFT_BODY_MATCH_SCOPES,
            DRAFT_BODY_REPAIR_OPTIONS,
            DRAFT_BODY_SCENE_BAR_ITEMS,
            DRAFT_BODY_TITLE,
            DRAFT_BODY_TYPES,
            DRAFT_BODY_VALUE_MENU,
            DRAFT_BODY_VECTOR_TYPES,
        )

        self.assertEqual(DRAFT_BODY_TITLE, "Draft Body")
        self.assertEqual(DRAFT_BODY_TYPES, ("Edge", "Face"))
        self.assertEqual(DRAFT_BODY_FACE_RULES[0], "Single Face")
        self.assertEqual(DRAFT_BODY_FACE_RULES[-1], "Tangent Region Faces")
        self.assertEqual(DRAFT_BODY_FACE_MATCH_TYPES,
                         ("None", "To Isocline", "Tangent to Face"))
        self.assertEqual(DRAFT_BODY_EDGE_MATCH_TYPES, ("None", "From Edges"))
        self.assertEqual(DRAFT_BODY_MATCH_SCOPES, ("All", "All but Selected"))
        self.assertEqual(DRAFT_BODY_REPAIR_OPTIONS[1], "With Fillet")
        self.assertEqual(DRAFT_BODY_LOCATIONS[-1], "Below Parting Only")
        self.assertEqual(DRAFT_BODY_DRAFT_METHODS,
                         ("Isocline Draft", "True Draft"))
        self.assertIn("ZC-axis", DRAFT_BODY_VECTOR_TYPES)
        self.assertIn("By Expression", DRAFT_BODY_VECTOR_TYPES)
        self.assertIn("Draft Body (Less)", DRAFT_BODY_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", DRAFT_BODY_GEAR_ITEMS)
        self.assertIn("Reset", DRAFT_BODY_GEAR_ITEMS)
        self.assertEqual(DRAFT_BODY_FOOTER, ("OK", "Apply", "Cancel"))
        self.assertEqual(DRAFT_BODY_HUD_OPTIONS,
                         ("Chain Between", "Tangent Angle (Degrees)", "Close"))
        self.assertIn("Selection Group", DRAFT_BODY_SCENE_BAR_ITEMS)
        self.assertIn("Formula...", DRAFT_BODY_VALUE_MENU)
        self.assertIn("Make Constant", DRAFT_BODY_VALUE_MENU)

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            DraftBodyAngle,
            DraftBodyChoice,
            DraftBodyDialog,
            DraftBodyDialogOptions,
            DraftBodyFavoriteDialog,
            DraftBodyFold,
            DraftBodyGapCheck,
            DraftBodyHud,
            DraftBodyMatch,
            DraftBodyMove,
            DraftBodyOptions,
            DraftBodyParting,
            DraftBodySelection,
            DraftBodySettings,
            DraftBodyStationary,
            DraftBodyType,
            DraftBodyValue,
            DraftBodyVector,
            DraftBodyVectorDialog,
        )

    def test_default_dialog_reads_type_counts_angle_and_method(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        op = _FakeOp(WINDOW_LINES, full=[])
        dlg = DraftBodyDialog(op, op.win)
        self.assertEqual(dlg.type.value(), "Face")
        self.assertEqual(dlg.face.count(), 0)
        self.assertEqual(dlg.parting.object_count(), 0)
        self.assertEqual(dlg.angle.value(), 10.0)
        self.assertEqual(dlg.text().count("Draft Body"), 1)
        self.assertIsNone(dlg.hud.rule())

    def test_face_counts_and_second_select_face_occurrence(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        lines = [line for line in EXPANDED_FACE
                 if line.text != "Select Face (0)"]
        lines.append(_Line("Select Face (6)", 1297, 285, 100, 18))
        lines.append(_Line("Faces to Move to Drafted Face", 1363, 546, 180, 18))
        lines.append(_Line("Select Face (0)", 1286, 571, 90, 18))
        op = _FakeOp(lines, full=[])
        dlg = DraftBodyDialog(op, op.win)
        self.assertEqual(dlg.face.count(), 6)
        self.assertEqual(dlg.move_faces.count(), 0)
        with self.assertRaises(LookupError):
            dlg.move_edges.selection.row()

    def test_expanded_face_options_read(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        op = _FakeOp(EXPANDED_FACE, full=[])
        dlg = DraftBodyDialog(op, op.win)
        self.assertTrue(dlg.match.expanded())
        self.assertEqual(dlg.match.type(), "None")
        self.assertTrue(dlg.settings.expanded())
        self.assertEqual(dlg.settings.draft_method(), "True Draft")
        self.assertEqual(dlg.settings.tolerance.value(), 0.01)
        self.assertEqual(dlg.match.fillet_radius.value(), 2.5)

    def test_edge_type_layout(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        op = _FakeOp(EDGE_LINES, full=[])
        dlg = DraftBodyDialog(op, op.win)
        self.assertEqual(dlg.type.value(), "Edge")
        self.assertTrue(dlg.stationary.exists())
        self.assertEqual(dlg.stationary.location.mode(), "Above and Below")
        self.assertEqual(dlg.stationary.above_count(), 0)
        self.assertEqual(dlg.stationary.below_count(), 0)
        self.assertEqual(dlg.match.type(), "From Edges")
        self.assertEqual(dlg.settings.draft_method(), "True Draft")

    def test_type_validation(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        op = _FakeOp(WINDOW_LINES, full=[])
        dlg = DraftBodyDialog(op, op.win)
        with self.assertRaises(ValueError):
            dlg.type.set("Body")

    def test_hud_rule_menu_items_and_set(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        op = _FakeOp(WINDOW_LINES, full=HUD, region_lines=RULE_POPUP)
        dlg = DraftBodyDialog(op, op.win)
        self.assertEqual(dlg.hud.rule(), "Tangent Faces")
        self.assertIn("Body Faces", dlg.hud.open_rule_menu())
        self.assertEqual(dlg.hud.set_rule("Single Face"), "Single Face")
        self.assertIn(("click", 1054, 259), [c for c in op.calls if c[0] == "click"])
        op2 = _FakeOp(WINDOW_LINES, full=HUD)
        with self.assertRaises(ValueError):
            DraftBodyDialog(op2, op2.win).hud.set_rule("All Faces")

    def test_angle_value_menu_items(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        menu = [
            _Line("Measure...", 1573, 390, 70, 18),
            _Line("Formula...", 1572, 414, 70, 18),
            _Line("f(x) Function...", 1562, 438, 100, 18),
            _Line("Extended Text...", 1576, 461, 100, 18),
            _Line("Reference", 1573, 486, 70, 18),
            _Line("10.0000[degrees]", 1590, 519, 110, 18),
            _Line("Make Constant", 1586, 599, 100, 18),
        ]
        op = _FakeOp(WINDOW_LINES, full=menu)
        dlg = DraftBodyDialog(op, op.win)
        items = dlg.angle.value_menu()
        self.assertIn("Measure...", items)
        self.assertIn("Make Constant", items)
        self.assertIn(("click", 1528, 365), [c for c in op.calls if c[0] == "click"])

    def test_angle_set_types_into_value_cell(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        op = _FakeOp(WINDOW_LINES, full=[])
        dlg = DraftBodyDialog(op, op.win)
        dlg.angle.set(15)
        self.assertEqual(op.typed, ["15"])
        self.assertIn(("double_click", 1421, 365), op.calls)
        self.assertIn(("chord", "enter"), op.calls)

    def test_preview_checked_glyph(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        lines = [line for line in WINDOW_LINES
                 if line.text != "Preview"]
        lines.append(_Line("☑Preview", 1280, 475, 65, 18))
        op = _FakeOp(lines, full=[])
        dlg = DraftBodyDialog(op, op.win)
        self.assertTrue(dlg.preview.checked())

    def test_vector_dialog_type_and_axis(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog, DraftBodyVectorDialog

        vwin = _Win("Vector", h=198)
        vlines = [
            _Line("Vector", 1268, 6, 60, 18),
            _Line("zq ZC-axis", 1281, 43, 90, 18),
            _Line("Vector Orientation", 1313, 79, 120, 18),
            _Line("Reverse Direction", 1294, 110, 120, 18),
            _Line("OK", 1429, 167, 26, 18),
            _Line("Cancel", 1501, 167, 44, 18),
        ]
        op = _FakeOp(WINDOW_LINES, full=[])
        dlg = DraftBodyDialog(op, op.win)
        vd = DraftBodyVectorDialog(dlg, vwin)
        old_lines = op.lines
        op.lines = vlines
        try:
            self.assertEqual(vd.type(), "ZC-axis")
            with self.assertRaises(ValueError):
                vd.set_type("Smart Volume")
        finally:
            op.lines = old_lines

    def test_options_tangent_angle_reading(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog, DraftBodyHud, DraftBodyOptions

        optwin = _Win("Options", h=126)
        lines = [
            _Line("Chain Between", 1268, 35, 100, 18),
            _Line("Tangent Angle (Degrees)", 1251, 58, 160, 18),
            _Line("0.5000", 1468, 58, 55, 18),
            _Line("Close", 1482, 91, 42, 18),
        ]
        op = _FakeOp(WINDOW_LINES, full=lines)
        dlg = DraftBodyDialog(op, op.win)
        op.lines = lines
        opt = DraftBodyOptions(DraftBodyHud(dlg), optwin)
        self.assertEqual(opt.tangent_angle(), 0.5)
        opt.set_tangent_angle(0.25)
        self.assertEqual(op.typed, ["0.25"])

    def test_settings_and_match_validation(self) -> None:
        from nxoperator.draft_body import DraftBodyDialog

        op = _FakeOp(EXPANDED_FACE, full=[])
        dlg = DraftBodyDialog(op, op.win)
        with self.assertRaises(ValueError):
            dlg.settings.method.set_mode("Draft 99")
        with self.assertRaises(ValueError):
            dlg.match.repair.set_mode("Bad")


if __name__ == "__main__":
    unittest.main()
