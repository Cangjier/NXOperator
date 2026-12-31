from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.isocline import (  # noqa: E402
    ISOCLINE_ANGLE_MODES,
    ISOCLINE_CURVE_TITLE,
    ISOCLINE_FACE_RULES,
    ISOCLINE_FIT_METHODS,
    ISOCLINE_GEAR_ITEMS,
    ISOCLINE_JOIN_CURVES,
    IsoclineAngle,
    IsoclineAngleMode,
    IsoclineCurveDialog,
    IsoclineCurveSettings,
    IsoclineFace,
    IsoclineFaceHud,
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


class IsoclineCurveConstantsTests(unittest.TestCase):
    def test_open_helper_is_exposed(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_isocline_curve", None)))

    def test_observed_constants(self):
        self.assertEqual(ISOCLINE_CURVE_TITLE, "Isocline Curve")
        self.assertEqual(ISOCLINE_ANGLE_MODES, ("Single", "Multiple"))
        self.assertEqual(ISOCLINE_JOIN_CURVES, ("No", "General"))
        self.assertEqual(
            ISOCLINE_FIT_METHODS,
            ("Degree and Segments", "Degree and Tolerance", "Auto Fit"),
        )
        self.assertEqual(len(ISOCLINE_FACE_RULES), 10)
        self.assertEqual(ISOCLINE_FACE_RULES[:3],
                         ("Single Face", "Tangent Faces", "Adjacent Faces"))
        self.assertEqual(ISOCLINE_FACE_RULES[-3:],
                         ("Boss or Pocket Faces", "Rib Faces", "Slot Faces"))
        self.assertEqual(ISOCLINE_GEAR_ITEMS[0], "Isocline Curve (Less)")
        self.assertEqual(ISOCLINE_GEAR_ITEMS[1], "Isocline Curve (More)")
        self.assertIn("Save Favorite As...", ISOCLINE_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", ISOCLINE_GEAR_ITEMS)
        self.assertEqual(ISOCLINE_GEAR_ITEMS[-1], "Help")

    def test_objects_import_from_package(self):
        from nxoperator import (  # noqa: F401
            ISOCLINE_ANGLE_MODES,
            ISOCLINE_CURVE_TITLE,
            ISOCLINE_FACE_RULES,
            ISOCLINE_FIT_METHODS,
            ISOCLINE_GEAR_ITEMS,
            ISOCLINE_JOIN_CURVES,
            IsoclineAngle,
            IsoclineAngleMode,
            IsoclineCurveCheck,
            IsoclineCurveDialog,
            IsoclineCurveMenu,
            IsoclineCurveSettings,
            IsoclineDialogOptions,
            IsoclineDirection,
            IsoclineFace,
            IsoclineFaceHud,
            IsoclineFavoriteDialog,
            IsoclineFooter,
            IsoclineVector,
            IsoclineVectorDialog,
        )


class IsoclineCurveObjectTests(unittest.TestCase):
    def test_angle_fields_and_setters(self):
        obj = IsoclineAngle.__new__(IsoclineAngle)
        obj.angle = _Field(45.0)
        obj.interval = _Field(None)
        obj.start = _Field(None)
        obj.end = _Field(None)
        self.assertEqual(obj.values(),
                         {"angle": 45.0, "interval": None,
                          "start": None, "end": None})
        obj.set(30)
        obj.set_interval(15)
        obj.set_start(-45)
        obj.set_end(60)
        self.assertEqual(obj.angle.set_calls[0][0], 30)
        self.assertEqual(obj.interval.set_calls[0][0], 15)
        self.assertEqual(obj.start.set_calls[0][0], -45)
        self.assertEqual(obj.end.set_calls[0][0], 60)

    def test_angle_mode_detection_uses_interval_row(self):
        dialog = SimpleNamespace(
            op=SimpleNamespace(),
            read_lines=lambda: [SimpleNamespace(text="Angle")],
            refresh=lambda: None,
        )
        mode = IsoclineAngleMode(dialog)
        self.assertEqual(mode.mode(), "Single")
        dialog.read_lines = lambda: [
            SimpleNamespace(text="Interval"),
            SimpleNamespace(text="Start"),
            SimpleNamespace(text="End"),
        ]
        self.assertEqual(mode.mode(), "Multiple")

    def test_angle_mode_validation(self):
        dialog = SimpleNamespace(op=SimpleNamespace(wait=lambda _: None))
        mode = IsoclineAngleMode(dialog)
        with self.assertRaises(ValueError):
            mode.set_mode("Both")

    def test_settings_expose_all_advanced_fields(self):
        class Op:
            def wait(self, _value):
                pass

        dialog = SimpleNamespace(op=Op(), window=None)
        settings = IsoclineCurveSettings(dialog)
        self.assertEqual(
            settings.fold.children,
            ("Associative", "Optimize Curve", "Advanced Curve Fit",
             "Join Curves", "Distance Tolerance", "Show Result"),
        )
        self.assertIsInstance(settings.distance_threshold, object)
        self.assertIsInstance(settings.minimum_degree, object)
        self.assertIsInstance(settings.maximum_degree, object)
        self.assertIsInstance(settings.maximum_segments, object)
        self.assertEqual(settings.join_curves.values, ISOCLINE_JOIN_CURVES)
        self.assertEqual(settings.method.values, ISOCLINE_FIT_METHODS)

    def test_distance_threshold_enables_optimize_curve(self):
        settings = IsoclineCurveSettings.__new__(IsoclineCurveSettings)
        settings.fold = SimpleNamespace(expand=lambda: None)
        settings.optimize_curve = _Check(False)
        settings.distance_threshold = _Field(None)
        settings.set_distance_threshold(0.5)
        self.assertEqual(settings.optimize_curve.calls, [True])
        self.assertEqual(settings.distance_threshold.set_calls[0][0], 0.5)

    def test_set_method_returns_canonical_value(self):
        settings = IsoclineCurveSettings.__new__(IsoclineCurveSettings)
        settings.fold = SimpleNamespace(expand=lambda: None)
        settings.op = SimpleNamespace(wait=lambda _: None)
        def choose(name):
            if name not in ISOCLINE_FIT_METHODS:
                raise ValueError(name)

        settings.method = SimpleNamespace(
            mode=lambda: "Degree and Segments",
            set_mode=choose,
        )
        self.assertEqual(settings.set_method("Degree and Segments"),
                         "Degree and Segments")
        with self.assertRaises(ValueError):
            settings.set_method("Unknown")

    def test_advanced_value_accessors(self):
        settings = IsoclineCurveSettings.__new__(IsoclineCurveSettings)
        settings.fold = SimpleNamespace(expand=lambda: None)
        for attr in ("degree", "segments", "minimum_degree", "maximum_degree",
                     "maximum_segments"):
            setattr(settings, attr, _Field(None))
        settings.set_degree(5)
        settings.set_segments(2)
        settings.set_minimum_degree(4)
        settings.set_maximum_degree(8)
        settings.set_maximum_segments(3)
        self.assertEqual(settings.degree_value(), 5)
        self.assertEqual(settings.segments_value(), 2)
        self.assertEqual(settings.minimum_degree_value(), 4)
        self.assertEqual(settings.maximum_degree_value(), 8)
        self.assertEqual(settings.maximum_segments_value(), 3)

    def test_face_hud_family_covers_all_ten_rules(self):
        class Op:
            def __init__(self):
                self.lines = []

            def ocr(self, **kwargs):
                return list(self.lines)

            def wait(self, _value):
                pass

            def click(self, *args):
                pass

            def chord(self, *args):
                pass

        dialog = SimpleNamespace(
            op=Op(),
            window=SimpleNamespace(rect=SimpleNamespace(
                x=1230, y=0, width=322, height=523)),
        )
        face = IsoclineFace(dialog)
        hud = face.hud()
        self.assertIsInstance(hud, IsoclineFaceHud)
        self.assertEqual(hud._family("Slot Faces"), ISOCLINE_FACE_RULES)

    def test_dialog_has_face_direction_angle_and_footer_objects(self):
        class Op:
            def find_window(self, *args, **kwargs):
                raise AssertionError("constructor should use supplied window")

            def wait(self, _value):
                pass

        dialog = IsoclineCurveDialog(Op(), window=SimpleNamespace())
        self.assertIsInstance(dialog.face, IsoclineFace)
        self.assertIs(dialog.vector, dialog.direction.vector)
        self.assertEqual(dialog.window, dialog.direction.dialog.window)
        self.assertIs(dialog.footer.dialog, dialog)
        self.assertIs(dialog.settings.dialog, dialog)


if __name__ == "__main__":
    unittest.main()
