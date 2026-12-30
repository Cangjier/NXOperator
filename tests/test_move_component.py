from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import move_component as mc  # noqa: E402
from nxoperator.move_component import (  # noqa: E402
    MOVE_COMPONENT_COMPONENTS_TO_COPY,
    MOVE_COMPONENT_CONSTRAINTS,
    MOVE_COMPONENT_CONSTRAINT_DESCRIPTIONS,
    MOVE_COMPONENT_COPY_MODES,
    MOVE_COMPONENT_ENTRY,
    MOVE_COMPONENT_GEAR_ITEMS,
    MOVE_COMPONENT_MOTIONS,
    MOVE_COMPONENT_MOTION_MENU,
    MOVE_COMPONENT_MOTION_ROWS,
    MOVE_COMPONENT_PROMPTS,
    MOVE_COMPONENT_REFERENCES,
    MOVE_COMPONENT_SELECTION_AFTER_COPY,
    MOVE_COMPONENT_SETTINGS,
    MOVE_COMPONENT_SNAP_OPTIONS,
    MOVE_COMPONENT_TITLE,
    MoveComponentDialog,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, x=1230, y=0, w=322, h=343):
        self.title, self.process = MOVE_COMPONENT_TITLE, "ugraf.exe"
        self.rect = _Rect(x, y, w, h)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=100, height=18):
        self.text, self.x, self.y = text, x, y
        self.width, self.height = width, height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _FakeOp:
    def __init__(self, lines, full=None):
        self.lines = list(lines)
        self.full = list(full if full is not None else lines)
        self.calls = []

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if window is not None:
            return list(self.lines)
        return list(self.full)

    def focus(self):
        return self.window

    def wait(self, *_a, **_k):
        return None

    def click(self, x, y, **kwargs):
        self.calls.append(("click", x, y))

    def move(self, x, y):
        self.calls.append(("move", x, y))

    def type_text(self, text):
        self.calls.append(("type", text))

    def key(self, key):
        self.calls.append(("key", key))


def _dialog_lines():
    return [
        _Line("Move Component", 1290, 6, 120),
        _Line("Component to Move", 1300, 32, 140),
        _Line("Select Component (3)", 1250, 66, 160),
        _Line("Transform", 1280, 106, 80),
        _Line("Motion", 1240, 138, 56),
        _Line("Distance", 1400, 138, 70),
        _Line("Specify Vector", 1250, 168, 110),
        _Line("xC", 1450, 168, 22),
        _Line("Distance", 1240, 198, 70),
        _Line("0", 1401, 199, 12),
        _Line("mm", 1486, 200, 20),
        _Line("Copy", 1250, 236, 40),
        _Line("Mode", 1240, 266, 40),
        _Line("Copy", 1400, 266, 50),
        _Line("Components to Copy", 1310, 296, 150),
        _Line("Components", 1240, 326, 80),
        _Line("Infer", 1400, 326, 40),
        _Line("Selection After Copy", 1310, 360, 160),
        _Line("Maintain Component Selection", 1270, 392, 220),
        _Line("Change Selection to Copied Components", 1270, 416, 280),
        _Line("Intermediate Copies", 1310, 450, 150),
        _Line("Total Number of Copies", 1250, 480, 170),
        _Line("3", 1500, 480, 12),
        _Line("Settings", 1240, 520, 60),
        _Line("Move Selected Components Only", 1270, 550, 240),
        _Line("Animation Steps", 1240, 575, 110),
        _Line("1", 1500, 575, 12),
        _Line("OK", 1330, 610, 30),
        _Line("Apply", 1400, 610, 40),
        _Line("Cancel", 1480, 610, 40),
    ]


class MoveComponentConstantsTests(unittest.TestCase):
    def test_motion_list_is_the_observed_nx_2606_list(self) -> None:
        self.assertEqual(MOVE_COMPONENT_TITLE, "Move Component")
        self.assertEqual(MOVE_COMPONENT_MOTIONS, (
            "Distance", "Angle", "Point to Point", "Rotate by Three Points",
            "Align Axis to Vector", "CSYS to CSYS", "Dynamic",
            "By Constraints", "Delta XYZ", "Projected Distance"))
        self.assertEqual(MOVE_COMPONENT_MOTION_MENU,
                         MOVE_COMPONENT_MOTIONS + ("Show Shortcuts",))
        self.assertIn("Assemblies", MOVE_COMPONENT_ENTRY)
        self.assertIn("Ctrl+Space", MOVE_COMPONENT_ENTRY)

    def test_motion_rows_cover_every_motion(self) -> None:
        self.assertEqual(tuple(MOVE_COMPONENT_MOTION_ROWS), MOVE_COMPONENT_MOTIONS)
        self.assertIn("Specify Vector", MOVE_COMPONENT_MOTION_ROWS["Distance"])
        self.assertIn("Reverse Direction", MOVE_COMPONENT_MOTION_ROWS["Distance"])
        self.assertIn("Specify Orientation", MOVE_COMPONENT_MOTION_ROWS["Dynamic"])
        self.assertEqual(MOVE_COMPONENT_MOTION_ROWS["By Constraints"],
                         ("Constraint Type",))
        self.assertEqual(
            MOVE_COMPONENT_MOTION_ROWS["Delta XYZ"],
            ("Reference", "XC", "YC", "ZC"))
        self.assertIn("Select Start Point or Object",
                      MOVE_COMPONENT_MOTION_ROWS["Projected Distance"])

    def test_copy_settings_reference_lists(self) -> None:
        self.assertEqual(MOVE_COMPONENT_COPY_MODES,
                         ("No Copy", "Copy", "Manual Copy"))
        self.assertEqual(MOVE_COMPONENT_COMPONENTS_TO_COPY, ("Infer", "Select"))
        self.assertEqual(MOVE_COMPONENT_SELECTION_AFTER_COPY, (
            "Maintain Component Selection",
            "Change Selection to Copied Components"))
        self.assertEqual(MOVE_COMPONENT_REFERENCES, (
            "Absolute - Displayed Part", "WCS - Displayed Part"))
        self.assertEqual(MOVE_COMPONENT_SETTINGS, (
            "Move Selected Components Only", "Animation Steps"))
        self.assertIn("Collapse Dialog", MOVE_COMPONENT_GEAR_ITEMS)
        self.assertIn("Reset", MOVE_COMPONENT_GEAR_ITEMS)
        self.assertIn("Move Component (Less)", MOVE_COMPONENT_GEAR_ITEMS)

    def test_constraint_gallery_and_snap_options(self) -> None:
        self.assertEqual(MOVE_COMPONENT_CONSTRAINTS, (
            "Fix", "Touch", "Parallel", "Concentric", "Distance", "Bond",
            "Auto Align", "Align", "Perpendicular", "Align/Lock", "Angle",
            "Center"))
        self.assertEqual(set(MOVE_COMPONENT_CONSTRAINT_DESCRIPTIONS),
                         set(MOVE_COMPONENT_CONSTRAINTS))
        self.assertIn("Fix", MOVE_COMPONENT_CONSTRAINT_DESCRIPTIONS["Fix"])
        for name in ("End Point", "Midpoint", "Control Point", "Defining Point",
                     "Intersection", "Arc Center", "Existing Point",
                     "Point on Curve", "Point on Face", "Point on Bounded Grid",
                     "Enable Snap Point"):
            self.assertIn(name, MOVE_COMPONENT_SNAP_OPTIONS)
        self.assertIn("You have unapplied changes.",
                      MOVE_COMPONENT_PROMPTS["unapplied"])


class MoveComponentObjectTests(unittest.TestCase):
    def setUp(self) -> None:
        self.win = _Win()
        self.op = _FakeOp(_dialog_lines())
        self.dialog = MoveComponentDialog(self.op, self.win)

    def test_open_move_component_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_move_component", None)))

    def test_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            MoveComponentConfirm,
            MoveComponentConstraints,
            MoveComponentCopy,
            MoveComponentDialog,
            MoveComponentManipulator,
            MoveComponentOrientation,
            MoveComponentSelection,
            MoveComponentSettings,
            MoveComponentTransform,
            open_move_component,
        )

    def test_selection_count_and_motion_value(self) -> None:
        self.assertEqual(self.dialog.component.count(), 3)
        self.assertEqual(self.dialog.transform.mode(), "Distance")

    def test_rows_and_values(self) -> None:
        self.assertTrue(self.dialog.transform.row("Specify Vector").exists())
        self.assertTrue(self.dialog.transform.row("Distance").exists())
        self.assertEqual(self.dialog.transform.distance().value(), 0.0)

    def test_copy_group(self) -> None:
        copy = self.dialog.copy
        self.assertTrue(copy.expanded())
        self.assertEqual(copy.mode(), "Copy")
        self.assertEqual(copy.expand_group.__name__, "expand_group")
        # selection after copy labels are discoverable
        self.assertIsNotNone(copy.find("Maintain Component Selection",
                                       contains=True))
        self.assertIsNotNone(copy.find("Total Number of Copies", exact=True))

    def test_settings_group(self) -> None:
        settings = self.dialog.settings
        self.assertTrue(settings.expanded())
        self.assertEqual(settings.animation_steps().value(), 1.0)
        self.assertTrue(settings.move_selected_components_only.exists())


class MoveComponentConstraintsTests(unittest.TestCase):
    def test_gallery_points_follow_the_two_row_six_column_grid(self) -> None:
        win = _Win()
        lines = [_Line("Constraint Type", 1290, 168, 120, 18)]
        op = _FakeOp(lines)
        dialog = MoveComponentDialog(op, win)
        c = dialog.transform.constraints
        # _row_y = 168 + 9 = 177
        self.assertEqual(c.point("Fix"), (1230 + 29, 177 + 31))
        self.assertEqual(c.point("Bond"), (1230 + 220, 177 + 31))
        self.assertEqual(c.point("Auto Align"), (1230 + 29, 177 + 68))
        self.assertEqual(c.point("Center"), (1230 + 220, 177 + 68))
        with self.assertRaises(ValueError):
            c.point("Not A Constraint")


class MoveComponentManipulatorTests(unittest.TestCase):
    def test_hud_values_parse_three_cells(self) -> None:
        win = _Win()
        dialog_lines = _dialog_lines()
        hud = [
            _Line("X", 1310, 620, 14),
            _Line("117.80855 mm", 1340, 612, 120),
            _Line("30.00000C mm", 1340, 636, 120),
            _Line("40.00000C mm", 1340, 660, 120),
        ]
        op = _FakeOp(dialog_lines, full=dialog_lines + hud)
        dialog = MoveComponentDialog(op, win)
        values = dialog.manipulator.hud_values()
        self.assertAlmostEqual(values["X"], 117.80855)
        self.assertAlmostEqual(values["Y"], 30.0)
        self.assertAlmostEqual(values["Z"], 40.0)
        self.assertTrue(dialog.manipulator.active())

    def test_hud_absent_outside_dynamic(self) -> None:
        win = _Win()
        dialog_lines = _dialog_lines()
        op = _FakeOp(dialog_lines, full=dialog_lines)
        dialog = MoveComponentDialog(op, win)
        with self.assertRaises(LookupError):
            dialog.manipulator.hud_values()
        self.assertFalse(dialog.manipulator.active())

    def test_enter_types_into_active_hud_cell(self) -> None:
        win = _Win()
        dialog_lines = _dialog_lines()
        hud = [_Line("117.80855 mm", 1340, 612, 120),
               _Line("30.00000C mm", 1340, 636, 120),
               _Line("40.00000C mm", 1340, 660, 120)]
        op = _FakeOp(dialog_lines, full=dialog_lines + hud)
        dialog = MoveComponentDialog(op, win)
        dialog.manipulator.enter(225.6171)
        self.assertIn(("type", "225.6171"), op.calls)
        self.assertIn(("key", "enter"), op.calls)


if __name__ == "__main__":
    unittest.main()
