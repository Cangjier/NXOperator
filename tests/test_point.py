from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Rect:
    def __init__(self, x: int, y: int, width: int, height: int) -> None:
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title: str = "Point", x: int = 1230, y: int = 0,
                 w: int = 322, h: int = 484) -> None:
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
    def __init__(self, lines, full=None):
        self.win = _Win()
        self.lines = list(lines)
        self.full = list(full if full is not None else lines)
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
        return list(self.full)

    def click(self, x, y, **kwargs):
        self.calls.append(("click", round(x), round(y)))

    def double_click(self, x, y, **kwargs):
        self.calls.append(("double_click", round(x), round(y)))

    def move(self, x, y):
        return (x, y)

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def key(self, name, **kwargs):
        self.calls.append(("key", name))

    def type_text(self, text, **kwargs):
        self.typed.append(text)
        self.calls.append(("type", text))


def L(text, rx, ry, width=100, height=18):  # window-relative helper
    return _Line(text, 1230 + rx, ry, width, height)


BASE_LINES = [
    _Line("Point", 1259, 5, 60, 18),
    L("Cursor Location", 85, 49, 140),
    L("Point Location", 77, 86, 100),
    L("Specify Cursor Location", 84, 121, 170),
    L("Output Coordinates", 95, 161, 150),
    L("Reference", 44, 191, 70),
    L("Absolute - Work Part", 170, 191, 130),
    L("X", 18, 218, 12),
    L("0.000000000", 180, 217, 92),
    L("mm", 262, 219, 22),
    L("Y", 18, 245, 12),
    L("0.000000000", 180, 244, 92),
    L("mm", 262, 246, 22),
    L("Z", 18, 272, 12),
    L("0.000000000", 180, 271, 92),
    L("mm", 262, 273, 22),
    L("Offset", 49, 307, 50),
    L("Offset Option", 54, 339, 90),
    L("None", 180, 339, 40),
    L("Settings", 56, 376, 60),
    L("Associative", 64, 404, 80),
    L("OK", 127, 460, 30),
    L("Apply", 199, 461, 44),
    L("Cancel", 272, 460, 50),
]


class PointModuleTests(unittest.TestCase):
    def test_open_point_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_point", None)))

    def test_observed_constants(self) -> None:
        from nxoperator.point import (
            POINT_DEFAULT,
            POINT_FOOTER,
            POINT_LOCATIONS,
            POINT_LOCATION_REFERENCES,
            POINT_OFFSET_OPTIONS,
            POINT_REFERENCES,
            POINT_TITLE,
            POINT_TYPES,
            POINT_VALUE_MENU,
        )

        self.assertEqual(POINT_TITLE, "Point")
        self.assertEqual(len(POINT_TYPES), 15)
        self.assertEqual(POINT_TYPES[0], "Inferred Point")
        self.assertEqual(POINT_TYPES[1], "Cursor Location")
        self.assertEqual(POINT_TYPES[-1], "By Expression")
        self.assertIn("Arc/Ellipse/Sphere Center", POINT_TYPES)
        self.assertIn("Angle on Arc/Ellipse", POINT_TYPES)
        self.assertIn("Spline Defining Point", POINT_TYPES)
        self.assertEqual(POINT_REFERENCES,
                         ("Absolute - Work Part", "Absolute - Displayed Part", "WCS"))
        self.assertEqual(POINT_OFFSET_OPTIONS,
                         ("None", "Rectangular", "Cylindrical", "Spherical", "Along Vector"))
        self.assertEqual(POINT_LOCATION_REFERENCES, ("Start of Curve", "Start Point"))
        self.assertEqual(POINT_LOCATIONS, ("Arc Length", "% Arc Length", "% Parameter"))
        self.assertIn("Make Constant", POINT_VALUE_MENU)
        self.assertEqual(POINT_FOOTER, ("OK", "Apply", "Cancel"))
        self.assertTrue(POINT_DEFAULT["associative"])


class PointDialogTests(unittest.TestCase):
    def _dialog(self, lines=None, full=None):
        from nxoperator.point import PointDialog

        dlg = PointDialog(_FakeOp(lines or BASE_LINES, full=full))
        return dlg

    def test_type_value_and_menu(self) -> None:
        from nxoperator.point import POINT_TYPES, PointDialog

        popup = [L(t, 40 + i, 73 + i * 20, 120) for i, t in enumerate(POINT_TYPES)]
        popup.append(L("Show Shortcuts", 40, 380, 120))
        popup.append(L("Point", 0, 0, 60))  # title must be filtered out
        op = _FakeOp(BASE_LINES, full=popup)
        dlg = PointDialog(op)
        self.assertEqual(dlg.type.value(), "Cursor Location")
        menu = dlg.type.open_menu()
        self.assertEqual(len(menu.items), 16)
        self.assertIn("Show Shortcuts", menu.items)
        dlg.type.set("By Expression")
        self.assertIn("click", [c[0] for c in op.calls][-2:][0])
        # set() clicked the popup row for By Expression (last click)
        last_click = [c for c in op.calls if c[0] == "click"][-1]
        row = [l for l in popup if l.text == "By Expression"][0]
        self.assertEqual((last_click[1], last_click[2]),
                         (round(row.center[0]), round(row.center[1])))

    def test_output_values_and_wcs_labels(self) -> None:
        from nxoperator.point import PointDialog

        dlg = PointDialog(_FakeOp(BASE_LINES))
        self.assertEqual(dlg.output.reference.mode(), "Absolute - Work Part")
        self.assertEqual(dlg.output.values(), {"x": 0.0, "y": 0.0, "z": 0.0})
        self.assertEqual(dlg.output.labels(), ["X", "Y", "Z"])

        lines = [L(*("Reference", 44, 191, 70)),
                 L("WCS", 180, 191, 40),
                 L("XC", 18, 218, 24), L("1.5", 180, 217, 50),
                 L("YC", 18, 245, 24), L("-2.5", 180, 244, 50),
                 L("ZC", 18, 272, 24), L("3.5", 180, 271, 50),
                 L("Offset", 49, 307, 50)]
        dlg2 = PointDialog(_FakeOp(lines))
        self.assertEqual(dlg2.output.reference.mode(), "WCS")
        self.assertEqual(dlg2.output.labels(), ["XC", "YC", "ZC"])
        self.assertEqual(dlg2.output.values(), {"x": 1.5, "y": -2.5, "z": 3.5})

    def test_set_coordinates_types_values_and_tabs(self) -> None:
        from nxoperator.point import PointDialog

        op = _FakeOp(BASE_LINES)
        dlg = PointDialog(op)
        dlg.output.set(10, 20, 30)
        self.assertEqual(op.typed, ["10", "20", "30"])
        self.assertEqual([c for c in op.calls if c == ("key", "tab")], [("key", "tab")] * 3)

    def test_offset_rectangular_values(self) -> None:
        from nxoperator.point import PointDialog

        lines = BASE_LINES[:17] + [
            L("Offset Option", 54, 339, 90), L("Rectangular", 190, 339, 90),
            L("Delta X", 36, 366, 60), L("5", 170, 365, 30), L("mm", 262, 367, 22),
            L("Delta Y", 36, 392, 60), L("6", 170, 392, 30), L("mm", 262, 394, 22),
            L("Delta Z", 36, 420, 60), L("7", 170, 419, 30), L("mm", 262, 421, 22),
            L("Settings", 56, 457, 60), L("Associative", 64, 485, 80),
            L("OK", 127, 541, 30), L("Apply", 199, 542, 44), L("Cancel", 272, 541, 50),
        ]
        dlg = PointDialog(_FakeOp(lines))
        self.assertEqual(dlg.offset.option.mode(), "Rectangular")
        self.assertEqual(dlg.offset.values(), [5.0, 6.0, 7.0])
        self.assertEqual(dlg.offset.rectangular.values(),
                         {"delta_x": 5.0, "delta_y": 6.0, "delta_z": 7.0})

    def test_offset_spherical_ignores_angle_labels(self) -> None:
        from nxoperator.point import PointDialog

        lines = BASE_LINES[:17] + [
            L("Offset Option", 55, 339, 90), L("Spherical", 190, 339, 70),
            L("Radius", 34, 366, 55), L("10", 175, 365, 30), L("mm", 262, 367, 22),
            L("Angle 1", 36, 392, 66), L("30", 175, 392, 30), L("deg", 258, 394, 26),
            L("Angle 2", 36, 420, 66), L("45", 175, 419, 30), L("deg", 258, 421, 26),
            L("Settings", 56, 457, 60), L("Associative", 64, 485, 80),
            L("OK", 127, 541, 30), L("Apply", 199, 542, 44), L("Cancel", 272, 541, 50),
        ]
        dlg = PointDialog(_FakeOp(lines))
        self.assertEqual(dlg.offset.spherical.values(),
                         {"radius": 10.0, "angle1": 30.0, "angle2": 45.0})

    def test_offset_cylindrical_values(self) -> None:
        from nxoperator.point import PointDialog

        lines = BASE_LINES[:17] + [
            L("Offset Option", 55, 339, 90), L("Cylindrical", 190, 339, 80),
            L("Radius", 34, 366, 55), L("10", 170, 365, 30),
            L("Angle", 31, 394, 40), L("30", 170, 392, 30),
            L("Delta Z", 35, 420, 60), L("5", 170, 419, 30),
            L("Settings", 56, 457, 60), L("OK", 127, 541, 30),
            L("Apply", 199, 542, 44), L("Cancel", 272, 541, 50),
        ]
        dlg = PointDialog(_FakeOp(lines))
        self.assertEqual(dlg.offset.cylindrical.values(),
                         {"radius": 10.0, "angle": 30.0, "delta_z": 5.0})

    def test_between_percent_and_rows(self) -> None:
        from nxoperator.point import PointDialog

        lines = [
            _Line("Point", 1259, 5, 60, 18),
            L("Between Two Points", 98, 49, 150),
            L("Points", 49, 86, 45),
            L("Specify Point 1", 68, 120, 130),
            L("Specify Point 2", 68, 154, 130),
            L("Location Between Points", 112, 194, 180),
            L("% Location", 46, 224, 70), L("50", 215, 224, 24),
            L("Output Coordinates", 95, 260, 150),
            L("Reference", 44, 290, 70), L("Absolute - Work Part", 170, 290, 130),
            L("X", 18, 317, 12), L("0", 180, 316, 20),
            L("Y", 18, 344, 12), L("0", 180, 343, 20),
            L("Z", 18, 371, 12), L("0", 180, 370, 20),
            L("Offset", 50, 407, 50), L("Offset Option", 54, 438, 90), L("None", 180, 438, 40),
            L("Settings", 56, 475, 60), L("OK", 126, 559, 30),
        ]
        dlg = PointDialog(_FakeOp(lines))
        self.assertTrue(dlg.between.point1.exists())
        self.assertTrue(dlg.between.point2.exists())
        self.assertEqual(dlg.between.percent.value(), 50.0)

    def test_settings_associative_expanded(self) -> None:
        from nxoperator.point import PointDialog

        dlg = PointDialog(_FakeOp(BASE_LINES))
        self.assertTrue(dlg.settings.expanded())
        collapsed = [l for l in BASE_LINES if l.text != "Associative"]
        dlg2 = PointDialog(_FakeOp(collapsed))
        self.assertFalse(dlg2.settings.expanded())

    def test_by_expression_table_and_create(self) -> None:
        from nxoperator.point import PointDialog

        lines = [
            _Line("Point", 1259, 5, 60, 18),
            L("By Expression", 80, 49, 110),
            L("Choose Expression", 93, 87, 130),
            L("P1=", 280, 120, 30),
            L("Create Expression", 67, 199, 130),
            L("Output Coordinates", 95, 238, 150),
            L("Reference", 44, 269, 70), L("Absolute - Work Part", 170, 269, 130),
            L("X", 18, 296, 12), L("0", 180, 295, 20),
            L("Y", 18, 323, 12), L("0", 180, 322, 20),
            L("Z", 18, 350, 12), L("0", 180, 349, 20),
            L("Offset", 50, 385, 50), L("Offset Option", 54, 417, 90), L("None", 180, 417, 40),
            L("Settings", 56, 454, 60), L("OK", 126, 538, 30),
        ]
        op = _FakeOp(lines)
        dlg = PointDialog(op)
        self.assertEqual(dlg.by_expression.expressions(), ["P1="])
        dlg.by_expression.create_expression()
        last_click = [c for c in op.calls if c[0] == "click"][-1]
        row = [l for l in lines if l.text == "Create Expression"][0]
        self.assertEqual((last_click[1], last_click[2]),
                         (round(row.center[0]), round(row.center[1])))

    def test_point_picker_and_cursor(self) -> None:
        from nxoperator.point import PointDialog

        lines = BASE_LINES[:4] + [
            L("Existing Point", 78, 50, 120),
            L("Point Location", 78, 86, 100),
            L("Select Object (1)", 73, 120, 140),
        ] + BASE_LINES[4:]
        op = _FakeOp(lines)
        dlg = PointDialog(op)
        self.assertEqual(dlg.object.count(), 1)
        self.assertEqual(dlg.object.select_at(900, 600), 1)
        self.assertIn(("click", 900, 600), op.calls)
        dlg.cursor.activate()
        self.assertIn("click", [c[0] for c in op.calls])

    def test_point_on_curve_percent_parameter_state(self) -> None:
        from nxoperator.point import PointDialog

        lines = [
            _Line("Point", 1259, 5, 60, 18),
            L("Point on Curve/Edge", 99, 49, 160),
            L("Curve", 49, 87, 50),
            L("Select Curve (1)", 79, 120, 140),
            L("Reverse Direction", 66, 150, 130),
            L("Location on Curve", 90, 186, 130),
            L("Location Reference", 70, 217, 130), L("Start of Curve", 180, 217, 120),
            L("Location", 39, 245, 60), L("u=", 180, 249, 20), L("% Parameter", 220, 245, 100),
            L("% Parameter", 52, 273, 100), L("49.70637907", 180, 272, 100),
            L("Output Coordinates", 96, 309, 150),
            L("Reference", 44, 340, 70), L("Absolute - Work Part", 170, 340, 130),
            L("X", 18, 367, 12), L("0", 180, 366, 20),
            L("Y", 18, 394, 12), L("0", 180, 393, 20),
            L("Z", 18, 421, 12), L("0", 180, 420, 20),
            L("Offset", 50, 456, 50), L("Offset Option", 54, 488, 90), L("None", 180, 488, 40),
            L("Settings", 56, 525, 60), L("Associative", 64, 553, 80),
            L("OK", 126, 609, 30),
        ]
        dlg = PointDialog(_FakeOp(lines))
        self.assertEqual(dlg.point_on_curve.location.mode(), "% Parameter")
        self.assertEqual(dlg.point_on_curve.location_reference.mode(), "Start of Curve")
        self.assertTrue(dlg.point_on_curve.reverse.exists())
        self.assertAlmostEqual(dlg.point_on_curve.parameter.value(), 49.70637907)

    def test_title_bar_expand_and_collapse(self) -> None:
        from nxoperator.point import PointDialog

        op = _FakeOp(BASE_LINES)
        dlg = PointDialog(op)
        self.assertFalse(dlg.header.collapsed())
        op.win.rect.height = 24
        self.assertTrue(dlg.header.collapsed())
        dlg.header.expand()
        self.assertTrue(any(c[0] == "double_click" for c in op.calls))


if __name__ == "__main__":
    unittest.main()
