from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.nside_surface import (  # noqa: E402
    NSIDE_CONTINUITIES,
    NSIDE_FAVORITE_TITLE,
    NSIDE_GEAR_ITEMS,
    NSIDE_TITLE,
    NSIDE_TOP_MODES,
    NSIDE_UV_ORIENTATIONS,
    NsideConstraintFaces,
    NsideDefineRectangle,
    NsideDialog,
    NsideFooter,
    NsideInteriorCurves,
    NsideOuterLoop,
    NsidePickRow,
    NsideSettings,
    NsideShapeControl,
    NsideTopMode,
    NsideUvOrientation,
    _canonical_g,
    _norm_g,
)
from nxoperator.trim import _label_key  # noqa: E402


class Line:
    def __init__(self, text, x=0, y=0, w=120, h=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = w
        self.height = h

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Op:
    """Records real-UI calls and replays OCR lines."""

    def __init__(self):
        self.clicks = []
        self.doubles = []
        self.chords = []
        self.typed = []
        self.moves = []
        self.region_lines = []
        self.full_lines = []
        self.on_click = None
        self._lines = []

    def wait(self, _v):
        pass

    def move(self, *args):
        self.moves.append(args)

    def click(self, x, y, **kwargs):
        self.clicks.append((int(x), int(y)))
        if self.on_click is not None:
            self.on_click(int(x), int(y))

    def double_click(self, x, y):
        self.doubles.append((int(x), int(y)))

    def chord(self, key):
        self.chords.append(key)

    def type_text(self, text):
        self.typed.append(text)

    def ocr(self, *, window=None, region=None, full_screen=False):
        if full_screen:
            return list(self.full_lines)
        if region is not None:
            return list(self.region_lines)
        return list(self._lines)


def make_dialog(lines, *, rect=None, op=None):
    op = op or Op()
    op._lines = list(lines)
    dialog = SimpleNamespace(
        op=op,
        window=SimpleNamespace(rect=rect or SimpleNamespace(x=1230, y=0, width=322,
                                                           height=900, right=1552)),
        _lines=list(lines),
    )
    dialog.read_lines = lambda: list(dialog._lines)
    dialog.refresh = lambda: None
    dialog.exists = lambda: True
    dialog.window.focus = lambda: None

    def choose_item(x, y, names, *, settle=1.0):
        op.click(int(x), int(y))
        op.wait(0.9)
        op.move(900, 950)
        op.wait(0.25)
        full = op.ocr(full_screen=True)
        wanted = {_label_key(name): name for name in names}
        for item in sorted(full, key=lambda l: (l.y, l.x)):
            key = _label_key(item.text)
            if key in wanted:
                op.click(*item.center)
                op.wait(settle)
                return wanted[key]
        raise LookupError("popup item not found among %s" % list(names))

    dialog._choose_item = choose_item

    def find(needle, *, exact=True, index=0, contains=False, lines=None):
        wanted = _label_key(needle)
        source = dialog.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError(needle)
        return matches[index]

    dialog.find = find
    return dialog, op


def set_lines(dialog, op, lines):
    dialog._lines = list(lines)
    op._lines = list(lines)


class NsideConstantsTests(unittest.TestCase):
    def test_open_helper_is_exposed(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_nside_surface", None)))

    def test_observed_constants(self):
        self.assertEqual(NSIDE_TITLE, "N-Sided Surface")
        self.assertEqual(NSIDE_TOP_MODES, ("Trimmed", "Triangular"))
        self.assertEqual(NSIDE_UV_ORIENTATIONS, ("Area", "Spine", "Vector"))
        self.assertEqual(NSIDE_CONTINUITIES,
                         ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)"))
        self.assertEqual(NSIDE_GEAR_ITEMS,
                         ("N-Sided Surface (Less)", "N-Sided Surface (More)",
                          "Hide Collapsed Groups", "Show Collapsed Groups",
                          "Save Favorite", "Save Favorite As...",
                          "Collapse Dialog", "Reset", "Help"))
        self.assertEqual(NSIDE_FAVORITE_TITLE, "Save Favorite As")

    def test_objects_import_from_package(self):
        from nxoperator import (  # noqa: F401
            NsideCheck as C,
            NsideConstraintFaces as F,
            NsideDefineRectangle as R,
            NsideDialog as D,
            NsideDialogOptions as O,
            NsideFooter as T,
            NsideInteriorCurves as I,
            NsideMenu as M,
            NsideOuterLoop as L,
            NsidePickRow as P,
            NsideSettings as S,
            NsideShapeControl as H,
            NsideTopMode as B,
            NsideUvOrientation as U,
            open_nside_surface as f,
        )

    def test_continuity_normalisation(self):
        self.assertEqual(_norm_g("GO (Position)"), "G0 (Position)")
        self.assertEqual(_canonical_g("GO (Position)"), "G0 (Position)")
        self.assertEqual(_canonical_g("G1 (Tangent)"), "G1 (Tangent)")
        self.assertEqual(_canonical_g("G2 (Curvature)"), "G2 (Curvature)")
        self.assertEqual(_canonical_g("G1"), "G1 (Tangent)")
        self.assertIsNone(_canonical_g("G9 (Whatever)"))


class NsideDialogTests(unittest.TestCase):
    def test_find_exact_and_contains(self):
        dialog, _ = make_dialog([
            Line("N-Sided Surface", 1260, 4), Line("Select Curve (1)", 1260, 112),
            Line("Specify Point 2", 1260, 300), Line("List", 1260, 360)])
        self.assertEqual(dialog.find("Select Curve (1)").text, "Select Curve (1)")
        self.assertEqual(dialog.find("Point", contains=True).text, "Specify Point 2")
        with self.assertRaises(LookupError):
            dialog.find("Nothing")

    def test_top_mode_value_and_set(self):
        dialog, op = make_dialog([
            Line("N-Sided Surface", 1260, 4), Line("Triangular", 1260, 40),
            Line("Outer Loop", 1260, 80), Line("Select Curve (0)", 1260, 112)])
        top = NsideTopMode(dialog)
        self.assertEqual(top.value(), "Triangular")

        def top_click(x, y):
            if not op.full_lines:
                op.full_lines.extend([
                    Line("Trimmed", 1260, 60), Line("Triangular", 1260, 80),
                    Line("Show Shortcuts", 1260, 100), Line("Constraint Faces", 1260, 150)])
            if (x, y) == (1320, 69):
                dialog._lines = [Line("N-Sided Surface", 1260, 4),
                                 Line("Trimmed", 1260, 40)]
        op.on_click = top_click
        self.assertEqual(top.set_mode("Trimmed"), "Trimmed")
        self.assertEqual(top.value(), "Trimmed")
        self.assertTrue(any(op.clicks))

    def test_outer_loop_count_select_clear(self):
        dialog, op = make_dialog([
            Line("Outer Loop", 1260, 80), Line("Select Curve (1)", 1260, 112),
            Line("Constraint Faces", 1260, 152)])
        outer = NsideOuterLoop(dialog)
        self.assertEqual(outer.count(), 1)
        op.full_lines = []

        def click(x, y):
            if (x, y) == (1082, 431):
                set_lines(dialog, op, [Line("Select Curve (2)", 1260, 112)])
        op.on_click = click
        self.assertEqual(outer.select_at(1082, 431), 2)
        self.assertIn((1082, 431), op.clicks)
        outer.clear()
        self.assertIn((1230 + 322 - 42, 120), op.clicks)

    def test_outer_loop_ocr_split_fallback_region(self):
        dialog, op = make_dialog([Line("Outer Loop", 1260, 80)])
        op.region_lines = [Line("Select Curve (3)", 1260, 112)]
        self.assertEqual(NsideOuterLoop(dialog).count(), 3)
        self.assertEqual(NsideOuterLoop(dialog).row().text, "Select Curve (3)")

    def test_constraint_faces_count_and_select(self):
        dialog, op = make_dialog([
            Line("Constraint Faces", 1260, 152), Line("Select Face (0)", 1260, 186),
            Line("UV Orientation", 1260, 220)])
        faces = NsideConstraintFaces(dialog)
        self.assertTrue(faces.expanded())
        self.assertEqual(faces.count(), 0)

        def click(x, y):
            if (x, y) == (1082, 500):
                set_lines(dialog, op, [Line("Select Face (1)", 1260, 186)])
        op.on_click = click
        self.assertEqual(faces.select_at(1082, 500), 1)
        self.assertEqual(faces.values(), {"faces": 1})

    def test_pick_row_parses_split_ocr(self):
        dialog, _ = make_dialog([Line("Select Face", 1260, 180, w=90),
                                 Line("(4)", 1340, 180, w=30)])
        row = NsidePickRow(dialog, "Select Face")
        self.assertEqual(row.count(), 4)

    def test_shape_control_continuity_and_center(self):
        dialog, op = make_dialog([
            Line("Shape Control", 1260, 390), Line("Center Control", 1260, 420),
            Line("Center Flat", 1260, 450), Line("0", 1420, 450),
            Line("Reset Center Control", 1260, 500), Line("Continuity", 1260, 580),
            Line("G1 (Tangent)", 1390, 580)])
        shape = NsideShapeControl(dialog)
        self.assertTrue(shape.expanded())
        self.assertEqual(shape.continuity.value(), "G1 (Tangent)")
        self.assertEqual(shape.center_value(), 0.0)
        self.assertIsNone(shape.g0_tolerance())
        op.on_click = lambda x, y: op.full_lines.extend([
            Line("G0 (Position)", 1400, 600, w=100),
            Line("G1 (Tangent)", 1400, 620, w=100),
            Line("G2 (Curvature)", 1400, 640, w=110)])
        self.assertEqual(shape.continuity.set("G0 (Position)"), "G0 (Position)")
        self.assertEqual(len(op.clicks), 2)

    def test_shape_control_bad_continuity(self):
        dialog, _ = make_dialog([Line("Continuity", 1260, 580),
                                 Line("G0 (Position)", 1390, 580)])
        shape = NsideShapeControl(dialog)
        with self.assertRaises(ValueError):
            shape.continuity.set("G9 (Nope)")

    def test_settings_trim_and_tolerances(self):
        dialog, _ = make_dialog([
            Line("Settings", 1260, 420), Line("Trim to Boundary", 1260, 448),
            Line("Tolerance", 1260, 476), Line("G0 (Position)", 1260, 505),
            Line("0.025", 1440, 505, w=50), Line("mm", 1500, 505, w=24),
            Line("G1 (Tangent)", 1260, 532), Line("0.500", 1440, 532, w=50),
            Line("deg", 1500, 532, w=30)])
        settings = NsideSettings(dialog)
        self.assertTrue(settings.expanded())
        self.assertEqual(settings.g0_tolerance(), 0.025)
        self.assertEqual(settings.g1_tolerance(), 0.5)
        # OCR sometimes renders G0 as GO
        dialog._lines = [
            Line("Settings", 1260, 420), Line("Trim to Boundary", 1260, 448),
            Line("GO (Position)", 1260, 505), Line("0.010", 1440, 505, w=50)]
        self.assertEqual(settings.g0_tolerance(), 0.010)
        self.assertIsNone(settings.g1_tolerance())

    def test_uv_orientation_and_values(self):
        dialog, op = make_dialog([
            Line("UV Orientation", 1260, 180), Line("UV Orientation", 1260, 210),
            Line("Area", 1390, 210), Line("Interior Curves", 1260, 240),
            Line("Select Curve (1)", 1260, 276), Line("Specify Origin Curve", 1260, 310),
            Line("Add New Set", 1260, 342), Line("List", 1260, 370),
            Line("Define Rectangle", 1260, 400), Line("Specify Point 1", 1260, 436)])
        uv = NsideUvOrientation(dialog)
        self.assertTrue(uv.expanded())
        self.assertEqual(uv.orientation(), "Area")
        self.assertEqual(uv.interior.count(), 1)
        self.assertEqual(uv.rectangle.point_state(), "Specify Point 1")
        self.assertEqual(uv.values()["interior_curves"], 1)
        # switch orientation through the popup
        def click(x, y):
            if not op.full_lines:
                op.full_lines.extend([
                    Line("Spine", 1400, 230, w=60), Line("Vector", 1400, 250, w=60)])
            if (x, y) == (1430, 259):
                dialog._lines = [
                    Line("UV Orientation", 1260, 180), Line("UV Orientation", 1260, 210),
                    Line("Vector", 1390, 210), Line("Vector", 1260, 240),
                    Line("Specify Vector", 1260, 276)]
        op.on_click = click
        self.assertEqual(uv.set_orientation("Vector"), "Vector")
        self.assertEqual(uv.orientation(), "Vector")
        self.assertTrue(uv.values()["vector_row"])
        with self.assertRaises(ValueError):
            uv.set_orientation("Nope")

    def test_interior_curve_add_set_and_list(self):
        dialog, op = make_dialog([
            Line("Interior Curves", 1260, 240), Line("Select Curve (0)", 1260, 276),
            Line("Specify Origin Curve", 1260, 310), Line("Ad w e", 1260, 342),
            Line("List", 1260, 370)])
        interior = NsideInteriorCurves(dialog)
        self.assertTrue(interior.expanded())
        self.assertEqual(interior.count(), 0)
        interior.add_new_set()
        self.assertIn((1230 + 100, 310 + 30), op.clicks)
        interior.toggle_list()
        self.assertIn((1260 + 60, 370 + 9), op.clicks)

    def test_rectangle_points_and_reset(self):
        dialog, op = make_dialog([
            Line("Define Rectangle", 1260, 270), Line("Specify Point 1", 1260, 306),
            Line("Reset Rectangle", 1260, 340)])

        def click(x, y):
            if (x, y) == (1190, 490):
                set_lines(dialog, op, [
                    Line("Define Rectangle", 1260, 270),
                    Line("Specify Point 2", 1260, 306),
                    Line("Reset Rectangle", 1260, 340)])
        op.on_click = click
        rect = NsideDefineRectangle(dialog)
        self.assertTrue(rect.expanded())
        self.assertEqual(rect.specify_point(1190, 490), "Specify Point 2")
        self.assertEqual(rect.point_state(), "Specify Point 2")
        rect.reset()
        self.assertIn((1320, 349), op.clicks)

    def test_footer_button_state(self):
        dialog, _ = make_dialog([Line("OK >", 1340, 490, w=44), Line("Apply", 1410, 490),
                                 Line("Cancel", 1480, 490)])
        footer = NsideFooter(dialog)
        self.assertTrue(footer.ok_enabled())
        dialog._lines = [Line("OK", 1340, 490, w=30)]
        self.assertFalse(footer.ok_enabled())


if __name__ == "__main__":
    unittest.main()
