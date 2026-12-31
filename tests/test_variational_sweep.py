from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.variational_sweep import (  # noqa: E402
    VARIATIONAL_SWEEP_BOOLEAN_OPTIONS,
    VARIATIONAL_SWEEP_BODY_TYPES,
    VARIATIONAL_SWEEP_FITTING_METHODS,
    VARIATIONAL_SWEEP_GEAR_ITEMS,
    VARIATIONAL_SWEEP_LIMIT_MODES,
    VARIATIONAL_SWEEP_ONPATH_TITLE,
    VARIATIONAL_SWEEP_POSITION_METHODS,
    VARIATIONAL_SWEEP_SECTION_RULES,
    VARIATIONAL_SWEEP_TITLE,
    SketchOnPathDialog,
    VariationalSweepBoolean,
    VariationalSweepDialog,
    VariationalSweepLimit,
    VariationalSweepLimits,
    VariationalSweepSecondary,
    VariationalSweepSection,
    VariationalSweepSettings,
)
from nxoperator.trim import _label_key  # noqa: E402


class Line:
    def __init__(self, text, x=0, y=0, w=80, h=20):
        self.text = text
        self.x = x
        self.y = y
        self.width = w
        self.height = h

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Op:
    def wait(self, _value):
        pass

    def move(self, *_args):
        pass


def make_dialog(lines, *, rect=None):
    dialog = SimpleNamespace(
        op=Op(),
        window=SimpleNamespace(rect=rect or SimpleNamespace(x=1230, y=0, width=322, height=900,
                                                           right=1552)),
        _lines=list(lines),
    )
    dialog.read_lines = lambda: list(dialog._lines)
    dialog.refresh = lambda: None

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
    return dialog


class VariationalSweepConstantsTests(unittest.TestCase):
    def test_open_helper_is_exposed(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_variational_sweep", None)))

    def test_observed_constants(self):
        self.assertEqual(VARIATIONAL_SWEEP_TITLE, "Variational Sweep")
        self.assertEqual(VARIATIONAL_SWEEP_ONPATH_TITLE, "Create Sketch")
        self.assertEqual(VARIATIONAL_SWEEP_LIMIT_MODES,
                         ("% Arc Length", "Arc Length", "Through Point"))
        self.assertEqual(VARIATIONAL_SWEEP_POSITION_METHODS,
                         ("% Arc Length", "Arc Length", "Through Point"))
        self.assertEqual(VARIATIONAL_SWEEP_SECTION_RULES,
                         ("Single Curve", "Connected Curves", "Tangent Curves",
                          "Feature Curves", "Region Boundary Curves",
                          "Curves in Group", "Infer Curves"))
        self.assertEqual(VARIATIONAL_SWEEP_BOOLEAN_OPTIONS,
                         ("None", "Unite", "Subtract", "Intersect", "Sew"))
        self.assertEqual(VARIATIONAL_SWEEP_FITTING_METHODS,
                         ("Automatic", "User Specified"))
        self.assertEqual(VARIATIONAL_SWEEP_BODY_TYPES, ("Solid", "Sheet"))
        self.assertEqual(VARIATIONAL_SWEEP_GEAR_ITEMS,
                         ("Variational Sweep (Less)", "Variational Sweep (More)",
                          "Hide Collapsed Groups", "Show Collapsed Groups",
                          "Save Favorite", "Save Favorite As...",
                          "Collapse Dialog", "Reset", "Help"))

    def test_objects_import_from_package(self):
        from nxoperator import (  # noqa: F401
            SketchOnPathDialog as P,
            VariationalSweepBoolean as B,
            VariationalSweepCheck as C,
            VariationalSweepDialog as D,
            VariationalSweepDialogOptions as O,
            VariationalSweepFooter as F,
            VariationalSweepLimit as L,
            VariationalSweepLimits as LS,
            VariationalSweepMenu as M,
            VariationalSweepReview as R,
            VariationalSweepSecondary as S,
            VariationalSweepSection as SC,
            VariationalSweepSettings as ST,
            open_variational_sweep as fn,
        )
        self.assertTrue(callable(fn))
        self.assertTrue(all(x is not None for x in (P, B, C, D, O, F, L, LS, M, R, S, SC, ST)))


class VariationalSweepSectionTests(unittest.TestCase):
    def test_row_and_count(self):
        dialog = make_dialog([
            Line("Variational Sweep", 1250, 5),
            Line("Select Curve (1)", 1256, 65),
        ])
        section = VariationalSweepSection(dialog)

        class Picker:
            def count(self):
                return 1

        section.picker = Picker()
        self.assertEqual(section.row().text, "Select Curve (1)")
        self.assertEqual(section.count(), 1)

    def test_row_missing_raises(self):
        dialog = make_dialog([Line("Section", 1250, 35)])
        section = VariationalSweepSection(dialog)
        with self.assertRaises(LookupError):
            section.row()

    def test_set_rule_uses_hud_menu(self):
        dialog = make_dialog([Line("Select Curve (1)", 1256, 65)])
        section = VariationalSweepSection(dialog)
        calls = []

        class Menu:
            def choose(self, name):
                calls.append(name)

        section.rule = lambda: "Feature Curves"
        section.open_rule_menu = lambda: Menu()
        self.assertEqual(section.set_rule("Single Curve"), "Single Curve")
        self.assertEqual(calls, ["Single Curve"])
        with self.assertRaises(ValueError):
            section.set_rule("No Such Rule")


class VariationalSweepLimitTests(unittest.TestCase):
    def _start_dialog(self, mode_text, value_text="0", extra=()):
        lines = [
            Line("Start", 1246, 135),
            Line(mode_text, 1398, 135),
            Line(value_text, 1398, 161),
        ] + list(extra)
        return make_dialog(lines)

    def test_default_percent_limit(self):
        limit = VariationalSweepLimit(self._start_dialog("% Arc Length", "0"), "Start")
        self.assertEqual(limit.mode(), "% Arc Length")
        self.assertEqual(limit.value(), 0.0)

    def test_arc_length_limit(self):
        limit = VariationalSweepLimit(self._start_dialog("Arc Length", "15"), "Start")
        self.assertEqual(limit.mode(), "Arc Length")
        self.assertEqual(limit.value(), 15.0)

    def test_through_point_has_no_numeric_value(self):
        dialog = make_dialog([
            Line("Start", 1246, 135), Line("Through Point", 1398, 135),
            Line("Specify Point", 1300, 165),
        ])
        limit = VariationalSweepLimit(dialog, "Start")
        self.assertEqual(limit.mode(), "Through Point")
        self.assertIsNone(limit.value())
        self.assertTrue(limit.has_specify_point())

    def test_limits_values_dict(self):
        dialog = make_dialog([
            Line("Start", 1246, 135), Line("% Arc Length", 1398, 135), Line("0", 1398, 161),
            Line("End", 1246, 190), Line("% Arc Length", 1398, 190), Line("100", 1398, 216),
        ])
        limits = VariationalSweepLimits(dialog)
        self.assertEqual(limits.values(), {
            "start_mode": "% Arc Length", "start": 0.0,
            "end_mode": "% Arc Length", "end": 100.0,
        })


class VariationalSweepSecondaryTests(unittest.TestCase):
    def test_list_lines_and_position_method(self):
        lines = [
            Line("Secondary Sections", 1250, 255),
            Line("Position Method", 1240, 285),
            Line("Arc Length", 1398, 285),
            Line("Arc Length", 1240, 311),
            Line("45", 1398, 311),
            Line("Add New Set", 1250, 339),
            Line("List", 1240, 365),
            Line("Start Section", 1260, 390),
            Line("p25=0", 1380, 390),
            Line("End Section", 1260, 410),
            Line("Section1", 1260, 430),
            Line("p35=45", 1380, 430),
            Line("X", 1505, 375),
            Line("Boolean", 1250, 510),
        ]
        dialog = make_dialog(lines)
        secondary = VariationalSweepSecondary(dialog)
        self.assertEqual(secondary.position_method(), "Arc Length")
        self.assertEqual(secondary.position_value(), 45.0)
        entries = secondary.list_lines()
        self.assertIn("Start Section", entries)
        self.assertIn("p25=0", entries)
        self.assertIn("Section1", entries)
        self.assertIn("p35=45", entries)

    def test_percent_position_method(self):
        dialog = make_dialog([
            Line("Position Method", 1240, 285),
            Line("% Arc Length", 1398, 285),
            Line("63.72953869", 1398, 311),
        ])
        secondary = VariationalSweepSecondary(dialog)
        self.assertEqual(secondary.position_method(), "% Arc Length")
        self.assertAlmostEqual(secondary.position_value(), 63.72953869)


class VariationalSweepSettingsTests(unittest.TestCase):
    class Field:
        def __init__(self, value):
            self._value = value
            self.calls = []

        def value(self):
            return self._value

        def set(self, value, **kwargs):
            self.calls.append((value, kwargs))
            self._value = value

    class Check:
        def __init__(self, state=False):
            self.state = state
            self.calls = []

        def checked(self):
            return self.state

        def set_checked(self, state):
            self.calls.append(state)
            self.state = bool(state)

    def test_values_dict_and_setters(self):
        dialog = make_dialog([Line("Settings", 1250, 560)])
        settings = VariationalSweepSettings(dialog)
        settings.number_of_fitting_sections = self.Field(7)
        settings.distance_tolerance = self.Field(0.01)
        settings.angle_tolerance = self.Field(0.5)
        settings.merge_faces = self.Check(False)
        settings.show_sketch_dimensions = self.Check(False)
        settings.reproject = self.Check(False)

        class Choice:
            def __init__(self, value, values):
                self._value = value
                self.values = values
                self.set_calls = []

            def mode(self):
                return self._value

            def set_mode(self, value):
                self.set_calls.append(value)
                self._value = value

            def open_menu(self):
                owner = self

                class Menu:
                    def choose(self, value):
                        owner.set_mode(value)

                return Menu()

        settings.fitting_method = Choice("Automatic", ("Automatic", "User Specified"))
        settings.body_type = Choice("Solid", ("Solid", "Sheet"))
        settings.expand = lambda: None
        values = settings.values()
        self.assertEqual(values["fitting_method"], "Automatic")
        self.assertEqual(values["body_type"], "Solid")
        self.assertEqual(values["fitting_sections"], 7.0)
        self.assertEqual(values["distance_tolerance"], 0.01)
        self.assertEqual(values["angle_tolerance"], 0.5)
        self.assertEqual(settings.set_body_type("Sheet"), "Sheet")
        self.assertEqual(settings.body_type.mode(), "Sheet")
        self.assertEqual(settings.set_fitting_method("User Specified"), "User Specified")
        self.assertIn("Sheet", settings.body_type.set_calls)
        self.assertIn("User Specified", settings.fitting_method.set_calls)
        with self.assertRaises(ValueError):
            settings.set_body_type("Wire")


class VariationalSweepBooleanTests(unittest.TestCase):
    def test_boolean_modes(self):
        dialog = make_dialog([Line("Boolean", 1240, 285), Line("Boolean", 1240, 315),
                              Line("None", 1398, 315)])
        boolean = VariationalSweepBoolean(dialog)

        class Choice:
            def __init__(self, value):
                self.value = value
                self.calls = []

            def mode(self):
                return self.value

            def set_mode(self, mode):
                self.calls.append(mode)
                self.value = mode

            def open_menu(self):
                owner = self

                class Menu:
                    def choose(self, mode):
                        owner.set_mode(mode)

                return Menu()

        choice = Choice("None")
        boolean.choice = choice
        self.assertEqual(boolean.mode(), "None")
        self.assertEqual(boolean.set_mode("Subtract"), "Subtract")
        self.assertEqual(choice.calls, ["Subtract"])
        with self.assertRaises(ValueError):
            boolean.set_mode("Unknown")


class SketchOnPathDialogTests(unittest.TestCase):
    def make(self, lines):
        window = SimpleNamespace(rect=SimpleNamespace(x=1230, y=0, width=322, height=476,
                                                     right=1552))
        dialog = make_dialog(lines, rect=window.rect)
        dialog.window = window
        rule = SketchOnPathDialog.__new__(SketchOnPathDialog)
        rule.op = Op()
        rule.window = window
        rule.read_lines = dialog.read_lines

        def find(needle, *, exact=True, index=0, contains=False, lines=None):
            return dialog.find(needle, exact=exact, index=index, contains=contains, lines=lines)

        rule.find = find
        rule.path = SimpleNamespace(count=lambda: 1)
        return rule

    def test_location_orientation_and_method(self):
        dlg = self.make([
            Line("Location", 1250, 138), Line("% Arc Length", 1398, 138), Line("27.45907738", 1398, 164),
            Line("Orientation", 1250, 232), Line("Normal to Path", 1398, 232),
            Line("Method", 1250, 326), Line("Automatic", 1398, 326),
        ])
        self.assertEqual(dlg.location_mode(), "% Arc Length")
        self.assertAlmostEqual(dlg.location_value(), 27.45907738)
        self.assertEqual(dlg.orientation(), "Normal to Path")
        self.assertEqual(dlg.method(), "Automatic")
        self.assertEqual(dlg.path_count(), 1)


if __name__ == "__main__":
    unittest.main()
