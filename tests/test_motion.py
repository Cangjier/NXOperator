from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.motion import (  # noqa: E402
    MOTION_APP_TITLE,
    MOTION_BODY_TITLE,
    MOTION_CONSTRAINT_COLUMNS,
    MOTION_ENVIRONMENT_TITLE,
    MOTION_GROUNDING_TITLE,
    MOTION_JOINT_WIZARD_TITLE,
    MOTION_NEW_SIMULATION_TITLE,
    MOTION_SOLVER_OPTIONS,
    MOTION_TEMPLATE,
    MotionBodyDialog,
    MotionEnvironmentDialog,
    MotionGroundingPrompt,
    MotionJointWizardDialog,
    MotionNewSimulationDialog,
    group_wizard_rows,
    parse_grounding_body,
)


class Line:
    def __init__(self, text, x=0, y=0, width=40, height=14):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class FakeWindow:
    def __init__(self, title, x=0, y=0, width=913, height=775, handle=1):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = SimpleNamespace(x=x, y=y, width=width, height=height)
        self.handle = handle
        self.focused = 0

    def focus(self):
        self.focused += 1


class FakeOp:
    def __init__(self, window_lines=None, full_lines=None):
        self.window_lines = window_lines or []
        self.full_lines = full_lines or []
        self.clicks = []
        self.chords = []
        self.typed = []

    def ocr(self, window=None, full_screen=False, region=None):
        if full_screen:
            return list(self.full_lines)
        return list(self.window_lines)

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def wait(self, *_args, **_kwargs):
        pass

    def chord(self, name):
        self.chords.append(name)

    def type_text(self, text):
        self.typed.append(text)


class MotionConstantsTests(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(MOTION_APP_TITLE, "Designcenter Motion")
        self.assertEqual(MOTION_NEW_SIMULATION_TITLE, "New Simulation")
        self.assertEqual(MOTION_ENVIRONMENT_TITLE, "Environment")
        self.assertEqual(MOTION_JOINT_WIZARD_TITLE, "Motion Joint Wizard")
        self.assertIn("Mating Conditions/Constraints Conversion", MOTION_GROUNDING_TITLE)
        self.assertEqual(MOTION_BODY_TITLE, "Motion Body")
        self.assertEqual(MOTION_SOLVER_OPTIONS, ("Simcenter 3D Motion", "Designcenter Motion"))
        self.assertEqual(MOTION_TEMPLATE, "Simcenter 3D Motion")
        self.assertEqual(MOTION_CONSTRAINT_COLUMNS[0],
                         "Mating Conditions/Constraints mapped to Motion Joints")

    def test_helpers_are_exposed(self):
        from nxoperator import NXOperator, motion

        for name in (
            "open_motion",
            "open_motion_new_simulation",
            "open_motion_environment",
            "open_motion_joint_wizard",
            "open_motion_grounding_prompt",
            "open_motion_body_dialog",
        ):
            self.assertTrue(callable(getattr(NXOperator, name, None)), name)
        for name in (
            "MOTION_SOLVER_OPTIONS",
            "MotionNewSimulationDialog",
            "MotionEnvironmentDialog",
            "MotionJointWizardDialog",
            "MotionGroundingPrompt",
            "MotionBodyDialog",
            "group_wizard_rows",
            "parse_grounding_body",
        ):
            self.assertTrue(hasattr(motion, name), name)


class WizardRowTests(unittest.TestCase):
    def test_groups_split_row(self):
        lines = [
            Line("Motion Joint Wizard", x=527, y=124),
            Line("Mating Conditions/Constraints mapped to Motion Joints", x=508, y=154),
            Line("NX_AC_POST->NX_AC_BASE", x=563, y=179),
            Line("|MAPP001 (Planar)", x=734, y=179),
            Line("Toggle Active Status", x=841, y=344),
            Line("OK", x=1170, y=383),
            Line("Cancel", x=1234, y=383),
        ]
        rows = group_wizard_rows(lines)
        self.assertEqual(len(rows), 1)
        self.assertIn("MAPP001", rows[0][1])
        self.assertIn("NX_AC_POST->NX_AC_BASE", rows[0][1])
        self.assertNotIn("Toggle", rows[0][1])

    def test_inactive_row(self):
        lines = [
            Line("Mating Conditions/Constraints mapped to Motion Joints", x=507, y=154),
            Line("NX_AC_POST->NX_AC_BASE", x=562, y=179),
            Line("<inactive>", x=744, y=179),
            Line("OK", x=1170, y=383),
        ]
        rows = group_wizard_rows(lines)
        self.assertEqual(len(rows), 1)
        self.assertIn("<inactive>", rows[0][1])

    def test_ignores_lines_above_header(self):
        lines = [
            Line("Motion Joint Wizard", x=526, y=123),
            Line("Mating Conditions/Constraints mapped to Motion Joints", x=507, y=154),
            Line("NX_AC_POST->NX_AC_BASE", x=562, y=179),
        ]
        self.assertEqual(len(group_wizard_rows(lines)), 1)


class GroundingPromptTests(unittest.TestCase):
    MESSAGE = (
        "Master to Simulation Mating Conditions/Constraints Conversion "
        "Currently no motion body is grounded in the mechanism "
        "Do you want to ground the Motion Body NX_AC_POST by attaching a fixed joint to it? "
        "Yes No"
    )

    def test_parse_body(self):
        self.assertEqual(parse_grounding_body(self.MESSAGE), "NX_AC_POST")
        self.assertIsNone(parse_grounding_body("no body here"))

    def test_yes_and_no_click(self):
        window = FakeWindow(MOTION_GROUNDING_TITLE, x=628, y=431, width=576, height=116)
        lines = [
            Line("Master to Simulation Mating Conditions/Constraints Conversion", x=650, y=440),
            Line("Currently no motion body is grounded in the mechanism", x=660, y=470),
            Line("Do you want to ground the Motion Body NX_AC_POST by", x=660, y=488),
            Line("attaching a fixed joint to it?", x=800, y=488),
            Line("Yes", x=660, y=515, width=30),
            Line("No", x=1140, y=515, width=34),
        ]
        op = FakeOp(window_lines=lines)
        prompt = MotionGroundingPrompt(op, window)
        self.assertEqual(prompt.motion_body(), "NX_AC_POST")
        prompt.no()
        self.assertEqual(op.clicks[-1], (1157, 522))
        prompt.yes()
        self.assertEqual(op.clicks[-1], (675, 522))


class NewSimulationDialogTests(unittest.TestCase):
    def _dialog(self):
        window = FakeWindow(MOTION_NEW_SIMULATION_TITLE)
        lines = [
            Line("New Simulation", x=4, y=4),
            Line("Simcenter 3D Motion", x=22, y=116),
            Line("New File Name", x=20, y=539),
            Line("Name", x=18, y=572),
            Line("nx_ac_manual_result_motion1.sim", x=67, y=574, width=201),
            Line("Folder", x=18, y=604),
            Line("C:\\tmp\\motion", x=67, y=606, width=120),
            Line("Part to Reference", x=20, y=646),
            Line("Name", x=19, y=677),
            Line("nx_ac_manual_result", x=66, y=677, width=127),
            Line("OK", x=776, y=736),
            Line("Cancel", x=838, y=736),
        ]
        op = FakeOp(window_lines=lines)
        return MotionNewSimulationDialog(op, window), op

    def test_fields(self):
        dialog, op = self._dialog()
        self.assertEqual(dialog.template(), "Simcenter 3D Motion")
        self.assertEqual(dialog.name(), "nx_ac_manual_result_motion1.sim")
        self.assertEqual(dialog.folder(), "C:\\tmp\\motion")
        self.assertEqual(dialog.part_to_reference(), "nx_ac_manual_result")
        dialog.set_name("constrained_motion.sim")
        self.assertEqual(op.typed, ["constrained_motion.sim"])
        dialog.set_folder("C:\\work")
        self.assertEqual(op.typed[-1], "C:\\work")
        dialog.ok()
        dialog.cancel()
        self.assertEqual(len(op.clicks), 4)


class EnvironmentDialogTests(unittest.TestCase):
    def _dialog(self):
        window = FakeWindow(MOTION_ENVIRONMENT_TITLE, x=1230, y=0, width=322, height=279)
        lines = [
            Line("Environment", x=1257, y=4),
            Line("Solver Option", x=1256, y=31),
            Line("Simcenter 3D Motion", x=1248, y=64),
            Line("Component Options", x=1258, y=100),
            Line("Component-based Simulation", x=1260, y=127, width=178),
            Line("Joint Wizard", x=1258, y=163),
            Line("Start Joint Wizard upon New Simulation", x=1261, y=192, width=235),
            Line("OK", x=1417, y=246),
            Line("Cancel", x=1480, y=247),
        ]
        op = FakeOp(window_lines=lines)
        return MotionEnvironmentDialog(op, window), op

    def test_solver_option(self):
        dialog, op = self._dialog()
        self.assertEqual(dialog.solver_option(), "Simcenter 3D Motion")
        op.full_lines = [
            Line("Simcenter 3D Motion", x=1280, y=90),
            Line("Designcenter Motion", x=1280, y=112),
        ]
        self.assertEqual(dialog.set_solver_option("Designcenter Motion"), "Designcenter Motion")
        self.assertEqual(dialog.solver_option(), "Designcenter Motion")
        with self.assertRaises(ValueError):
            dialog.set_solver_option("Unknown")

    def test_checkbox_state_tracking(self):
        dialog, op = self._dialog()
        self.assertIsNone(dialog.component_based())
        self.assertIsNone(dialog.start_joint_wizard())
        self.assertTrue(dialog.set_component_based(True))
        self.assertTrue(dialog.component_based())
        self.assertFalse(dialog.set_component_based(False))
        self.assertTrue(dialog.set_start_joint_wizard(True))
        self.assertTrue(dialog.start_joint_wizard())
        self.assertFalse(dialog.toggle_start_joint_wizard())
        dialog.ok()
        dialog.cancel()


class WizardDialogTests(unittest.TestCase):
    def test_rows_select_toggle(self):
        window = FakeWindow(MOTION_JOINT_WIZARD_TITLE, x=500, y=120, width=805, height=295)
        base = [
            Line("Motion Joint Wizard", x=527, y=124),
            Line("Mating Conditions/Constraints mapped to Motion Joints", x=508, y=154),
            Line("NX_AC_POST->NX_AC_BASE", x=563, y=179),
            Line("|MAPP001 (Planar)", x=734, y=179),
            Line("Toggle Active Status", x=841, y=344),
            Line("OK", x=1170, y=383),
            Line("Cancel", x=1234, y=383),
        ]
        op = FakeOp(window_lines=list(base))
        dialog = MotionJointWizardDialog(op, window)
        self.assertEqual(dialog.rows(), ["NX_AC_POST->NX_AC_BASE |MAPP001 (Planar)"])
        self.assertEqual(dialog.row_state(0), "active")
        self.assertIn("MAPP001", dialog.select_row(0))
        self.assertEqual(op.clicks[-1], (560, 179))
        dialog.toggle_active_status()
        self.assertEqual(op.clicks[-1], (861, 351))
        op.window_lines = base[:3] + [Line("<inactive>", x=744, y=179)] + base[4:]
        self.assertEqual(dialog.row_state(0), "inactive")
        dialog.ok()
        dialog.cancel()
        self.assertEqual(len(op.clicks), 4)


class MotionBodyDialogTests(unittest.TestCase):
    def test_fields_and_checkbox(self):
        window = FakeWindow(MOTION_BODY_TITLE, x=500, y=120, width=322, height=465)
        lines = [
            Line("Motion Body", x=525, y=123),
            Line("Motion Body Objects", x=527, y=151),
            Line("Select Object (1)", x=531, y=185),
            Line("Primitive Geometry", x=537, y=218),
            Line("Mass Properties Option", x=527, y=256),
            Line("Automatic", x=518, y=287),
            Line("Mass and Inertia", x=527, y=323),
            Line("Initial Translation Velocity", x=527, y=348),
            Line("Initial Rotation Velocity", x=527, y=374),
            Line("Settings", x=525, y=402),
            Line("Fix the Motion Body without Joint", x=530, y=431),
            Line("Name", x=526, y=466),
            Line("NX_AC_POST", x=518, y=497),
            Line("OK", x=686, y=552),
            Line("Cancel", x=750, y=553),
        ]
        op = FakeOp(window_lines=lines)
        dialog = MotionBodyDialog(op, window)
        self.assertEqual(dialog.selection_count(), 1)
        self.assertEqual(dialog.mass_properties_option(), "Automatic")
        self.assertEqual(dialog.name(), "NX_AC_POST")
        self.assertTrue(dialog.set_fix_without_joint(True))
        self.assertEqual(op.clicks[-1], (532, 438))
        self.assertEqual(dialog.fix_without_joint(), True)
        dialog.ok()
        dialog.cancel()


if __name__ == "__main__":
    unittest.main()
