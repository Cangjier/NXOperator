from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.intersection_curve import (  # noqa: E402
    INTERSECTION_CURVE_TITLE,
    INTERSECTION_FACE_RULES,
    INTERSECTION_FIT_METHODS,
    INTERSECTION_GEAR_ITEMS,
    IntersectionCurveDialog,
    IntersectionCurveSettings,
    IntersectionFace,
    IntersectionFaceHud,
    IntersectionPlane,
    IntersectionSet,
)


class _Field:
    def __init__(self, value=None):
        self._value = value
        self.set_calls = []

    def value(self):
        return self._value

    def set(self, value, **kwargs):
        self.set_calls.append((value, kwargs))
        self._value = value


class _Check:
    def __init__(self, state=False):
        self.state = state
        self.calls = []

    def checked(self):
        return self.state

    def set_checked(self, state):
        self.calls.append(state)
        self.state = bool(state)


class IntersectionCurveConstantsTests(unittest.TestCase):
    def test_open_helper_is_exposed(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_intersection_curve", None)))

    def test_observed_constants(self):
        self.assertEqual(INTERSECTION_CURVE_TITLE, "Intersection Curve")
        self.assertEqual(
            INTERSECTION_FACE_RULES,
            ("Single Face", "Tangent Faces", "Adjacent Faces",
             "Feature Faces", "Body Faces", "Region Faces",
             "Tangent Region Faces"),
        )
        self.assertEqual(
            INTERSECTION_FIT_METHODS,
            ("Degree and Segments", "Degree and Tolerance", "Auto Fit"),
        )
        self.assertEqual(INTERSECTION_GEAR_ITEMS[0], "Intersection Curve (Less)")
        self.assertEqual(INTERSECTION_GEAR_ITEMS[1], "Intersection Curve (More)")
        self.assertIn("Hide Collapsed Groups", INTERSECTION_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", INTERSECTION_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", INTERSECTION_GEAR_ITEMS)
        self.assertIn("Reset", INTERSECTION_GEAR_ITEMS)
        self.assertEqual(INTERSECTION_GEAR_ITEMS[-1], "Help")

    def test_objects_import_from_package(self):
        from nxoperator import (  # noqa: F401
            INTERSECTION_CURVE_TITLE,
            INTERSECTION_FACE_RULES,
            INTERSECTION_FIT_METHODS,
            INTERSECTION_GEAR_ITEMS,
            IntersectionCurveCheck,
            IntersectionCurveDialog,
            IntersectionCurveMenu,
            IntersectionCurveSettings,
            IntersectionDialogOptions,
            IntersectionFace,
            IntersectionFaceHud,
            IntersectionFavoriteDialog,
            IntersectionFooter,
            IntersectionPlane,
            IntersectionSet,
        )


class IntersectionCurveObjectTests(unittest.TestCase):
    def test_set_has_face_plane_and_keep_selected(self):
        class Op:
            def wait(self, _value):
                pass

        dialog = SimpleNamespace(op=Op(), window=None)
        one = IntersectionSet(dialog, "Set 1", 0)
        two = IntersectionSet(dialog, "Set 2", 1)
        self.assertIsInstance(one.face, IntersectionFace)
        self.assertIsInstance(one.plane, IntersectionPlane)
        self.assertEqual(one.face.occurrence, 0)
        self.assertEqual(two.face.occurrence, 1)
        self.assertEqual(one.name, "Set 1")
        self.assertEqual(two.name, "Set 2")
        self.assertEqual(one.keep_selected.label, "Keep Selected")
        self.assertEqual(two.keep_selected.occurrence, 1)

    def test_face_row_uses_occurrence(self):
        face = IntersectionFace.__new__(IntersectionFace)
        face.label = "Select Face"
        face.occurrence = 1
        face.rows = lambda **kwargs: [
            SimpleNamespace(text="Select Face (1)", y=74, x=1305),
            SimpleNamespace(text="Select Face (6)", y=171, x=1305),
        ]
        chosen = face.row()
        self.assertEqual(chosen.text, "Select Face (6)")
        face.occurrence = 2
        with self.assertRaises(LookupError):
            face.row()

    def test_face_hud_family_covers_seven_rules(self):
        class Op:
            def ocr(self, **kwargs):
                return []

            def wait(self, _value):
                pass

            def click(self, *args):
                pass

            def chord(self, *args):
                pass

        dialog = SimpleNamespace(
            op=Op(),
            window=SimpleNamespace(rect=SimpleNamespace(
                x=1230, y=0, width=322, height=402)),
        )
        face = IntersectionFace(dialog, 0)
        hud = face.hud()
        self.assertIsInstance(hud, IntersectionFaceHud)
        self.assertEqual(hud._family("Single Face"), INTERSECTION_FACE_RULES)
        self.assertEqual(hud._family("Body Faces"), INTERSECTION_FACE_RULES)

    def test_plane_activate_clicks_icon_button_on_its_row(self):
        calls = []

        class Op:
            def wait(self, _value):
                pass

            def click(self, x, y):
                calls.append((x, y))

        row = SimpleNamespace(text="Specify Plane", center=(1294, 205),
                              x=1244, y=197)
        dialog = SimpleNamespace(
            op=Op(),
            window=SimpleNamespace(
                rect=SimpleNamespace(x=1230, y=0, width=322),
                focus=lambda: None,
            ),
            read_lines=lambda: [row],
        )
        plane = IntersectionPlane(dialog, 0)
        plane.activate()
        self.assertEqual(calls, [(1500, 205)])
        plane.pick_at(950, 520)
        self.assertEqual(calls[-1], (950, 520))

    def test_plane_missing_raises(self):
        dialog = SimpleNamespace(
            op=SimpleNamespace(wait=lambda _v: None),
            read_lines=lambda: [SimpleNamespace(
                text="Select Face (0)", y=74, x=1290)])
        plane = IntersectionPlane(dialog, 0)
        self.assertFalse(plane.exists())
        with self.assertRaises(LookupError):
            plane.line()

    def test_settings_expose_all_fields(self):
        class Op:
            def wait(self, _value):
                pass

        dialog = SimpleNamespace(op=Op(), window=None)
        settings = IntersectionCurveSettings(dialog)
        self.assertEqual(
            settings.fold.children,
            ("Associative", "Advanced Curve Fit", "Distance Tolerance",
             "Method", "Degree", "Segments", "Minimum Degree",
             "Maximum Degree", "Maximum Segments"),
        )
        self.assertIsInstance(settings.distance_tolerance, object)
        self.assertIsInstance(settings.minimum_degree, object)
        self.assertIsInstance(settings.maximum_degree, object)
        self.assertIsInstance(settings.maximum_segments, object)
        self.assertEqual(settings.method.values, INTERSECTION_FIT_METHODS)

    def test_set_method_returns_canonical_and_validates(self):
        settings = IntersectionCurveSettings.__new__(IntersectionCurveSettings)
        settings.fold = SimpleNamespace(expand=lambda: None)
        settings.op = SimpleNamespace(wait=lambda _: None)

        def choose(name):
            if name not in INTERSECTION_FIT_METHODS:
                raise ValueError(name)

        settings.method = SimpleNamespace(
            mode=lambda: "Degree and Segments", set_mode=choose)
        self.assertEqual(settings.set_method("Auto Fit"), "Auto Fit")
        with self.assertRaises(ValueError):
            settings.set_method("Unknown")

    def test_settings_advanced_and_numeric_accessors(self):
        settings = IntersectionCurveSettings.__new__(IntersectionCurveSettings)
        settings.fold = SimpleNamespace(expand=lambda: None)
        settings.op = SimpleNamespace(wait=lambda _: None)
        settings.associative = _Check(True)
        settings.advanced_curve_fit = _Check(False)
        settings.distance_tolerance = _Field(0.01)
        settings.method = SimpleNamespace(mode=lambda: "Auto Fit")
        for attr in ("degree", "segments", "minimum_degree",
                     "maximum_degree", "maximum_segments"):
            setattr(settings, attr, _Field(None))
        settings.set_associative(False)
        self.assertEqual(settings.associative.calls, [False])
        settings.set_advanced_curve_fit(True)
        self.assertEqual(settings.advanced_curve_fit.calls, [True])
        self.assertEqual(settings.tolerance_value(), 0.01)
        settings.set_degree(5)
        settings.set_segments(2)
        settings.set_minimum_degree(4)
        settings.set_maximum_degree(8)
        settings.set_maximum_segments(3)
        settings.set_distance_tolerance(0.05)
        self.assertEqual(settings.degree_value(), 5)
        self.assertEqual(settings.segments_value(), 2)
        self.assertEqual(settings.minimum_degree_value(), 4)
        self.assertEqual(settings.maximum_degree_value(), 8)
        self.assertEqual(settings.maximum_segments_value(), 3)
        self.assertEqual(settings.tolerance_value(), 0.05)
        self.assertEqual(settings.values()["advanced_curve_fit"], True)

    def test_dialog_exposes_sets_settings_and_footer(self):
        class Op:
            def find_window(self, *args, **kwargs):
                raise AssertionError("constructor should use supplied window")

            def wait(self, _value):
                pass

        dialog = IntersectionCurveDialog(Op(), window=SimpleNamespace())
        self.assertIsInstance(dialog.set1, IntersectionSet)
        self.assertIsInstance(dialog.set2, IntersectionSet)
        self.assertIs(dialog.set2.dialog, dialog)
        self.assertIs(dialog.settings.dialog, dialog)
        self.assertIs(dialog.footer.dialog, dialog)
        self.assertIs(dialog.preview.dialog, dialog)
        self.assertIs(dialog.dialog_options.dialog, dialog)


if __name__ == "__main__":
    unittest.main()
