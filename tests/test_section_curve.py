from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.section_curve import (  # noqa: E402
    SECTION_CURVE_FAVORITE_TITLE,
    SECTION_CURVE_FIT_METHODS,
    SECTION_CURVE_GEAR_ITEMS,
    SECTION_CURVE_JOIN_OPTIONS,
    SECTION_CURVE_NO_RESULT_MESSAGE,
    SECTION_CURVE_SETTINGS,
    SECTION_CURVE_TITLE,
    SECTION_PLANE_MODES,
    SectionCurveDialog,
    SectionCurveFavoriteDialog,
    SectionCurveFooter,
    SectionCurveMode,
    SectionCurveObject,
    SectionCurvePlaneRow,
    SectionCurveSettings,
)


class Line:
    def __init__(self, text, x=0, y=0, width=40, height=14):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.score = 0.99

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class FakeWindow:
    def __init__(self, title, x=1230, y=0, width=322, height=371, handle=1):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = SimpleNamespace(x=x, y=y, width=width, height=height)
        self.handle = handle
        self.focused = 0

    def focus(self):
        self.focused += 1


class FakeOp:
    def __init__(self, window_lines=None, full_lines=None, window=None):
        self.window = window or FakeWindow(SECTION_CURVE_TITLE)
        self.window_lines = window_lines or []
        self.full_lines = full_lines or []
        self.clicks = []
        self.chords = []
        self.typed = []
        self.waits = 0

    def ocr(self, window=None, full_screen=False, region=None):
        if full_screen or region is not None:
            return list(self.full_lines)
        return list(self.window_lines)

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def double_click(self, x, y):
        self.clicks.append((x, y))

    def wait(self, *_args, **_kwargs):
        self.waits += 1

    def chord(self, name):
        self.chords.append(name)

    def type_text(self, text):
        self.typed.append(text)

    def move(self, *args, **kwargs):
        pass

    def find_window(self, *args, **kwargs):
        return self.window


def dialog_lines(mode="Selected Planes", objects=0, expanded=False,
                 join="No", tolerance="0.010 mm", result=False,
                 select_plane=None, start=None, copies=None):
    lines = [
        Line(SECTION_CURVE_TITLE, 1286, 4, 70, 16),
        Line(mode, 1260, 42, 110, 16),
        Line("Object to Section", 1280, 80, 100, 14),
        Line("Select Object (%d)" % objects, 1280, 112, 100, 16),
        Line("Section Plane", 1270, 152, 86, 14),
    ]
    if mode == "Selected Planes":
        lines.append(Line("Select Plane (%d)" % (select_plane or 0),
                          1280, 186, 100, 16))
        lines.append(Line("Specify Plane", 1275, 220, 90, 16))
    elif mode == "Parallel Planes":
        lines.append(Line("Base Plane", 1275, 152, 80, 14))
        lines.append(Line("Specify Plane", 1275, 186, 90, 16))
    elif mode == "Radial Planes":
        lines.append(Line("Radial Axis", 1275, 152, 80, 14))
        lines.append(Line("Specify Vector", 1275, 186, 100, 16))
        lines.append(Line("Point on Reference Plane", 1275, 224, 170, 14))
        lines.append(Line("Specify Point", 1275, 260, 100, 16))
    elif mode == "Planes Perpendicular to Curve":
        lines.append(Line("Curve or Edge", 1275, 152, 90, 14))
        lines.append(Line("Select Curve or Edge (%d)" % objects, 1275, 186, 160, 16))
    if mode in ("Parallel Planes", "Radial Planes", "Planes Perpendicular to Curve"):
        lines.append(Line("Plane Location", 1275, 224, 100, 14))
        lines.append(Line("Start", 1245, 250, 40, 14))
        lines.append(Line(start if start is not None else "0.0000", 1480, 250, 50, 16))
        lines.append(Line("End", 1245, 274, 30, 14))
        lines.append(Line("10.0000", 1480, 274, 60, 16))
    if mode in ("Parallel Planes", "Radial Planes"):
        lines.append(Line("Step", 1245, 298, 34, 14))
        lines.append(Line("5.0000", 1480, 298, 50, 16))
    if mode == "Planes Perpendicular to Curve":
        lines.append(Line("Spacing", 1250, 250, 56, 14))
        lines.append(Line("Equal Arc Length", 1400, 250, 110, 16))
        lines.append(Line("Number of Copies", 1270, 300, 110, 14))
        lines.append(Line(copies if copies is not None else "2", 1500, 300, 24, 16))
    lines.append(Line("Settings", 1270, 300, 54, 14))
    if expanded:
        if mode == "Selected Planes":
            y = 328
        else:
            y = 330
        lines.append(Line("Associative", 1280, y, 80, 16))
        lines.append(Line("Advanced Curve Fit", 1280, y + 24, 120, 16))
        lines.append(Line("Join Curves", 1270, y + 48, 80, 16))
        lines.append(Line(join, 1400, y + 48, 30, 16))
        lines.append(Line("Distance Tolerance", 1270, y + 74, 120, 16))
        lines.append(Line(tolerance, 1470, y + 74, 64, 16))
    lines.append(Line("Undo Result" if result else "Show Result",
                      1440, 296, 90, 16))
    lines.append(Line("OK", 1340, 338, 30, 16))
    lines.append(Line("Apply", 1410, 338, 40, 16))
    lines.append(Line("Cancel", 1480, 338, 46, 16))
    return lines


class SectionCurveConstantsTests(unittest.TestCase):
    def test_modes(self):
        self.assertEqual(
            SECTION_PLANE_MODES,
            ("Selected Planes", "Parallel Planes", "Radial Planes",
             "Planes Perpendicular to Curve"),
        )

    def test_join_and_fit_options(self):
        self.assertEqual(SECTION_CURVE_JOIN_OPTIONS,
                         ("No", "Cubic", "General", "Quintic"))
        self.assertEqual(SECTION_CURVE_FIT_METHODS,
                         ("Degree and Segments", "Degree and Tolerance",
                          "Auto Fit"))

    def test_gear_items(self):
        for item in ("Section Curve (Less)", "Section Curve (More)",
                     "Hide Collapsed Groups", "Save Favorite As...",
                     "Collapse Dialog", "Reset", "Help"):
            self.assertIn(item, SECTION_CURVE_GEAR_ITEMS)
        self.assertEqual(SECTION_CURVE_TITLE, "Section Curve")
        self.assertEqual(SECTION_CURVE_FAVORITE_TITLE, "Save Favorite As")
        self.assertEqual(SECTION_CURVE_NO_RESULT_MESSAGE,
                         "No section curves or points created.")
        self.assertIn("Distance Tolerance", SECTION_CURVE_SETTINGS)

    def test_helpers_are_exposed(self):
        from nxoperator import NXOperator, section_curve

        self.assertTrue(callable(getattr(NXOperator, "open_section_curve", None)))
        self.assertTrue(callable(section_curve.open_section_curve))
        for name in ("SectionCurveDialog", "SectionCurveMode",
                     "SectionCurveObject", "SectionCurvePlaneRow",
                     "SectionCurveSettings", "SectionCurveFooter",
                     "SectionCurveFavoriteDialog",
                     "SectionCurveDialogOptions"):
            self.assertTrue(hasattr(section_curve, name), name)


class SectionCurveDialogStateTests(unittest.TestCase):
    def test_default_state(self):
        op = FakeOp(dialog_lines(), [])
        dlg = SectionCurveDialog(op, op.window)
        state = dlg.read_state()
        self.assertEqual(state["mode"], "Selected Planes")
        self.assertEqual(state["object_count"], 0)
        self.assertEqual(state["select_plane_count"], 0)
        self.assertFalse(state["result_shown"])
        self.assertFalse(state["settings_expanded"])
        self.assertEqual(state["style"], "More")

    def test_body_pick_state(self):
        op = FakeOp(dialog_lines(objects=1, select_plane=1), [])
        dlg = SectionCurveDialog(op, op.window)
        state = dlg.read_state()
        self.assertEqual(state["object_count"], 1)
        self.assertEqual(state["select_plane_count"], 1)

    def test_result_shown_state(self):
        op = FakeOp(dialog_lines(result=True), [])
        dlg = SectionCurveDialog(op, op.window)
        self.assertTrue(dlg.result_shown())
        self.assertEqual(dlg.read_state()["mode"], "Selected Planes")

    def test_parallel_mode_state(self):
        op = FakeOp(dialog_lines(mode="Parallel Planes", objects=1, start="0.0000"), [])
        dlg = SectionCurveDialog(op, op.window)
        state = dlg.read_state()
        self.assertEqual(state["mode"], "Parallel Planes")
        self.assertEqual(state["plane_location"]["start"], 0.0)
        self.assertEqual(state["plane_location"]["end"], 10.0)
        self.assertEqual(state["plane_location"]["step"], 5.0)

    def test_perpendicular_mode_state(self):
        op = FakeOp(dialog_lines(mode="Planes Perpendicular to Curve",
                                 copies="3"), [])
        dlg = SectionCurveDialog(op, op.window)
        state = dlg.read_state()
        self.assertEqual(state["mode"], "Planes Perpendicular to Curve")
        self.assertEqual(state["number_of_copies"], 3.0)

    def test_settings_expanded_state(self):
        op = FakeOp(dialog_lines(expanded=True, join="Cubic",
                                 tolerance="0.020 mm"), [])
        dlg = SectionCurveDialog(op, op.window)
        state = dlg.read_state()
        self.assertTrue(state["settings_expanded"])
        self.assertEqual(state["join_curves"], "Cubic")
        self.assertEqual(state["tolerance"], 0.02)

    def test_unknown_settings_values_rejected(self):
        op = FakeOp(dialog_lines(expanded=True), [])
        dlg = SectionCurveDialog(op, op.window)
        with self.assertRaises(ValueError):
            dlg.settings.set_join_curves("Spline")
        with self.assertRaises(ValueError):
            dlg.settings.set_method("None")


class SectionCurveModeTests(unittest.TestCase):
    def test_mode_and_shortcuts(self):
        op = FakeOp(dialog_lines(mode="Radial Planes"), [])
        dlg = SectionCurveDialog(op, op.window)
        self.assertEqual(dlg.mode.mode(), "Radial Planes")
        self.assertFalse(dlg.mode.shortcuts_shown())

    def test_shortcuts_shown(self):
        lines = [Line(SECTION_CURVE_TITLE, 1286, 4, 70, 16),
                 Line("Object to Section", 1280, 90, 100, 14)]
        op = FakeOp(lines, [])
        dlg = SectionCurveDialog(op, op.window)
        self.assertTrue(dlg.mode.shortcuts_shown())
        self.assertIsNone(dlg.mode.mode())

    def test_mode_menu_items(self):
        lines = dialog_lines()
        op = FakeOp(lines, [])
        dlg = SectionCurveDialog(op, op.window)
        popup = [
            Line("Selected Planes", 1305, 66, 100, 16),
            Line("Parallel Planes", 1305, 88, 100, 16),
            Line("Radial Planes", 1305, 110, 100, 16),
            Line("Planes Perpendicular to Curve", 1305, 132, 170, 16),
            Line("Show Shortcuts", 1305, 152, 100, 16),
        ]
        op.full_lines = popup
        menu = dlg.mode.open_menu()
        self.assertEqual(
            [item for item in menu.items if "Planes" in item or "Radial" in item],
            ["Selected Planes", "Parallel Planes", "Radial Planes",
             "Planes Perpendicular to Curve"],
        )
        self.assertIn("Show Shortcuts", menu.items)


class SectionCurveRowTests(unittest.TestCase):
    def test_specify_plane_dialog_icon_point(self):
        op = FakeOp(dialog_lines(), [])
        dlg = SectionCurveDialog(op, op.window)
        row = dlg.specify_plane
        self.assertIsInstance(row, SectionCurvePlaneRow)
        x, y = row._point(-82)
        self.assertEqual(x, op.window.rect.x + op.window.rect.width - 82)
        line = row.row()
        self.assertEqual(y, line.y + max(4, line.height // 2))

    def test_set_plane_distance_uses_hud_label(self):
        hud = [Line("Distance", 808, 470, 61, 24),
               Line("-15", 880, 472, 30, 20)]
        op = FakeOp(dialog_lines(), hud)
        dlg = SectionCurveDialog(op, op.window)
        dlg.set_plane_distance(-15)
        self.assertEqual(op.clicks[0], (808 + 97, 470 + 12))
        self.assertIn("home", op.chords)
        self.assertIn("shift+end", op.chords)
        self.assertIn("delete", op.chords)
        self.assertIn("enter", op.chords)
        self.assertIn("-15", op.typed)

    def test_set_plane_distance_fallback_point(self):
        op = FakeOp(dialog_lines(), [])
        dlg = SectionCurveDialog(op, op.window)
        dlg.set_plane_distance(15)
        self.assertEqual(op.clicks[0], (908, 482))

    def test_footer_show_result_click(self):
        op = FakeOp(dialog_lines(), [])
        dlg = SectionCurveDialog(op, op.window)
        self.assertIsInstance(dlg.footer, SectionCurveFooter)
        dlg.footer.show_result()
        line = next(item for item in dialog_lines() if item.text == "Show Result")
        self.assertEqual(op.clicks[-1], (line.center[0] + 40, line.center[1]))

    def test_footer_undo_result(self):
        op = FakeOp(dialog_lines(result=True), [])
        dlg = SectionCurveDialog(op, op.window)
        dlg.footer.undo_result()
        line = next(item for item in dialog_lines(result=True)
                    if item.text == "Undo Result")
        self.assertEqual(op.clicks[-1], (line.center[0] + 40, line.center[1]))

    def test_invalid_join_rejected(self):
        settings = SectionCurveSettings(SectionCurveDialog(FakeOp(dialog_lines(expanded=True), []),
                                                          FakeWindow(SECTION_CURVE_TITLE)))
        with self.assertRaises(ValueError):
            settings.set_join_curves("Linear")


class SectionCurveAlertAndOptionsTests(unittest.TestCase):
    def test_alert_text_and_dismiss(self):
        op = FakeOp(dialog_lines(), [])
        dlg = SectionCurveDialog(op, op.window)
        alert = FakeWindow(SECTION_CURVE_TITLE, x=771, y=432, width=291,
                           height=115, handle=2)
        alert_lines = [Line("Section Curve", 800, 438, 80, 14),
                       Line("No section curves or points created.",
                            800, 478, 220, 16),
                       Line("OK", 900, 512, 30, 16)]
        op.ocr = lambda window=None, full_screen=False, region=None: (
            alert_lines if window is alert else (op.full_lines if full_screen or region is not None else op.window_lines))
        with patch("nxoperator.section_curve.windows", return_value=[op.window, alert]):
            self.assertIn("No section curves or points created.",
                          dlg.alert_text())
            self.assertTrue(dlg.dismiss_alert())
        self.assertEqual(op.clicks[-1], (915, 520))

    def test_gear_menu_includes_less_more(self):
        op = FakeOp(dialog_lines(), [])
        dlg = SectionCurveDialog(op, op.window)
        popup = [Line("Section Curve (Less)", 1260, 26, 110, 17),
                 Line("Section Curve (More)", 1260, 50, 116, 17),
                 Line("Save Favorite As...", 1258, 140, 101, 17),
                 Line("Collapse Dialog", 1258, 172, 90, 20),
                 Line("Reset", 1258, 205, 40, 17),
                 Line("Help", 1258, 235, 30, 17)]
        op.full_lines = popup
        menu = dlg.dialog_options.open_menu()
        self.assertIn("Section Curve (Less)", menu.items)
        self.assertIn("Section Curve (More)", menu.items)
        self.assertIn("Reset", menu.items)

    def test_set_style_validation(self):
        op = FakeOp(dialog_lines(), [])
        dlg = SectionCurveDialog(op, op.window)
        with self.assertRaises(ValueError):
            dlg.dialog_options.set_style("Compact")

    def test_style_less_without_settings(self):
        lines = [line for line in dialog_lines() if line.text != "Settings"]
        op = FakeOp(lines, [])
        dlg = SectionCurveDialog(op, op.window)
        self.assertEqual(dlg.dialog_options.style(), "Less")

    def test_favorite_dialog_title(self):
        self.assertEqual(SectionCurveFavoriteDialog.TITLE, "Save Favorite As")


if __name__ == "__main__":
    unittest.main()
