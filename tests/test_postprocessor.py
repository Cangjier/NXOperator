from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@dataclass
class Line:
    text: str
    x: int
    y: int
    width: int = 20
    height: int = 16

    @property
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)


class Rect:
    def __init__(self, x=1230, y=0, width=322, height=733):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class Win:
    def __init__(self, title="Postprocess", rect=None, handle=100):
        self.title = title
        self.rect = rect or Rect()
        self.process = "ugraf.exe"
        self.handle = handle

    def focus(self):
        return True


class FakeOp:
    def __init__(self, lines, shot_rgb=b""):
        self._lines = list(lines)
        self.actions = []
        self.shot_rgb = shot_rgb

    def ocr(self, **kwargs):
        return list(self._lines)

    def click(self, x, y, **kwargs):
        self.actions.append(("click", int(x), int(y)))

    def double_click(self, x, y, **kwargs):
        self.actions.append(("double_click", int(x), int(y)))

    def wait(self, seconds=0):
        self.actions.append(("wait", seconds))

    def chord(self, key, **kwargs):
        self.actions.append(("key", key))

    def type_text(self, text, **kwargs):
        self.actions.append(("type", text))

    def scroll(self, notches, **kwargs):
        self.actions.append(("scroll", notches))

    def focus(self):
        self.actions.append(("focus",))

    def move(self, x, y):
        self.actions.append(("move", int(x), int(y)))

    def screenshot(self, region=None, **kwargs):
        return SimpleNamespace(rgb=self.shot_rgb, region=region)


# Full-width, expanded Postprocess panel observed on the NX 2606 fixture.
POST_LINES = [
    Line("Postprocess", 1252, 1, 90, 22),
    Line("Postprocessors", 1240, 30, 128, 21),
    Line("MILL_3_AXIS", 1245, 60, 81, 20),
    Line("MILL_4_AXIS", 1245, 80, 81, 21),
    Line("MILL_5_AXIS", 1245, 100, 82, 21),
    Line("LATHE_2_AXIS", 1245, 120, 90, 21),
    Line("MILLTURN", 1244, 140, 72, 20),
    Line("Browse for a Postprocessor", 1240, 164, 172, 23),
    Line("Post Hub", 1248, 197, 87, 23),
    Line("Browse Online for a Postprocessor", 1250, 233, 212, 20),
    Line("Install Postprocessor", 1249, 267, 130, 20),
    Line("Output Settings", 1249, 310, 130, 20),
    Line("Units", 1249, 340, 40, 22),
    Line("Post Defined", 1390, 340, 83, 20),
    Line("Output Warnings", 1249, 366, 108, 23),
    Line("Post Defined", 1389, 366, 82, 21),
    Line("Review Tools", 1250, 396, 83, 17),
    Line("Inspect Tool", 1390, 394, 82, 20),
    Line("Output Ball Center", 1250, 422, 115, 20),
    Line("On", 1390, 422, 30, 20),
    Line("Output Files", 1241, 467, 104, 20),
    Line("File Name", 1239, 493, 69, 23),
    Line("post_fixture", 1244, 520, 78, 21),
    Line("File Extension", 1241, 544, 87, 20),
    Line("nc", 1456, 546, 28, 20),
    Line("Output Directory", 1240, 566, 106, 24),
    Line("C:\\work\\nc", 1245, 591, 294, 22),
    Line("Browse for an Output File or Directory", 1240, 618, 231, 21),
    Line("List Output", 1243, 643, 88, 21),
    Line("OK", 1343, 699, 27, 20),
    Line("Apply", 1408, 698, 43, 23),
    Line("Cancel", 1478, 698, 48, 21),
]


class PostProcessObjectTests(unittest.TestCase):
    def setUp(self):
        # Keep unit tests deterministic when a real NX window happens to exist.
        self._windows = patch("nxoperator.postprocessor.windows", return_value=[])
        self._windows.start()

    def tearDown(self):
        self._windows.stop()

    def make(self, lines=None, height=733, shot_rgb=b""):
        from nxoperator.postprocessor import PostProcessDialog

        op = FakeOp(POST_LINES if lines is None else lines, shot_rgb=shot_rgb)
        return op, PostProcessDialog(op, Win(rect=Rect(height=height)))

    def test_exports_and_operator_method(self):
        from nxoperator import (  # noqa: F401
            POSTPROCESS_BALL_CENTER,
            POSTPROCESS_BUILTIN_NAMES,
            POSTPROCESS_REVIEW_TOOLS,
            POSTPROCESS_UNITS,
            POSTPROCESS_WARNINGS,
            InstallPostprocessorDialog,
            NcOutputSpecificationDialog,
            OpenPostprocessorDialog,
            PostProcessDialog,
            PostProcessResult,
            open_postprocess,
        )

        self.assertTrue(hasattr(op_class := __import__("nxoperator").NXOperator,
                                "open_postprocess"))
        self.assertEqual(POSTPROCESS_BUILTIN_NAMES,
                         ("MILL_3_AXIS", "MILL_4_AXIS", "MILL_5_AXIS",
                          "LATHE_2_AXIS", "MILLTURN"))
        self.assertEqual(POSTPROCESS_UNITS, ("Post Defined", "Inch", "Metric/PART"))
        self.assertEqual(POSTPROCESS_WARNINGS, ("Post Defined", "On", "Off"))
        self.assertEqual(POSTPROCESS_REVIEW_TOOLS,
                         ("Post Defined", "On", "Off", "Inspect Tool"))
        self.assertEqual(POSTPROCESS_BALL_CENTER, ("Off", "On"))

    def test_list_visible_names_and_select(self):
        op, dialog = self.make()
        self.assertEqual(dialog.postprocessors.names(),
                         ["MILL_3_AXIS", "MILL_4_AXIS", "MILL_5_AXIS",
                          "LATHE_2_AXIS", "MILLTURN"])
        dialog.postprocessors.select("MILL_4_AXIS")
        self.assertIn(("click", 1285, 90), op.actions)
        self.assertEqual(dialog.postprocessors.selected, "MILL_4_AXIS")
        with self.assertRaises(ValueError):
            dialog.postprocessors.select("FANUC")

    def test_output_settings_values(self):
        op, dialog = self.make()
        self.assertEqual(dialog.output_settings.values(), {
            "units": "Post Defined",
            "warnings": "Post Defined",
            "review_tools": "Inspect Tool",
            "output_ball_center": "On",
        })
        self.assertTrue(dialog.output_settings.is_expanded())
        # Windows OCR commonly reads the "Off" pill as "HO".
        lines = [Line("Output Ball Center", 1250, 422, 115, 20)
                 if l.text == "Output Ball Center" else
                 Line("HO", 1390, 422, 27, 20) if l.text == "On" else l
                 for l in POST_LINES]
        _op, dialog2 = self.make(lines)
        self.assertEqual(dialog2.output_settings.output_ball_center.value(), "Off")

    def test_output_settings_keyboard_choices(self):
        op, dialog = self.make()
        settings = dialog.output_settings
        settings.units.set("Inch")
        self.assertIn(("click", 1518, 346), op.actions)
        self.assertEqual([a for a in op.actions if a[0] == "key"][-3:],
                         [("key", "home"), ("key", "down"), ("key", "enter")])
        op.actions.clear()
        settings.review_tools.set("Inspect Tool")
        self.assertEqual([a for a in op.actions if a[0] == "key"][-5:],
                         [("key", "home"), ("key", "down"), ("key", "down"),
                          ("key", "down"), ("key", "enter")])
        settings.output_ball_center.set("On")
        self.assertEqual([a for a in op.actions if a[0] == "key"][-3:],
                         [("key", "home"), ("key", "down"), ("key", "enter")])
        with self.assertRaises(ValueError):
            settings.units.set("mm")

    def test_group_expansion_and_post_hub_actions(self):
        from nxoperator.postprocessor import InstallPostprocessorDialog

        op, dialog = self.make()
        anchor = next(l for l in POST_LINES if l.text == "Output Settings")
        dialog.output_settings.collapse()
        self.assertIn(("click", anchor.center[0], anchor.center[1]), op.actions)
        op.actions.clear()
        hub = next(l for l in POST_LINES if l.text == "Post Hub")
        dialog.post_hub.collapse()
        self.assertIn(("click", hub.center[0], hub.center[1]), op.actions)
        self.assertTrue(dialog.post_hub.is_expanded())  # static fixture is expanded
        op.actions.clear()
        dialog.post_hub.expand()
        self.assertEqual(op.actions, [])  # already expanded: idempotent

        lines = [l for l in POST_LINES if l.text not in (
            "Browse Online for a Postprocessor", "Install Postprocessor")]
        bare_op, bare = self.make(lines)
        self.assertFalse(bare.post_hub.is_expanded())
        with patch("nxoperator.postprocessor._wait_window",
                   return_value=Win("Install Postprocessor", Rect(584, 171, 916, 547))):
            file_dialog = dialog.post_hub.install_postprocessor()
        self.assertIsInstance(file_dialog, InstallPostprocessorDialog)
        icon = next(l for l in POST_LINES if l.text == "Install Postprocessor")
        self.assertIn(("click", 1520, icon.y + 11), op.actions)

    def test_output_files_values_and_extension_edit(self):
        op, dialog = self.make()
        self.assertEqual(dialog.output_files.file_name(), "post_fixture")
        self.assertEqual(dialog.output_files.name, "post_fixture")
        self.assertEqual(dialog.output_files.extension(), "nc")
        lines = [Line("ou", 1456, 546, 28, 20) if l.text == "nc" else l
                 for l in POST_LINES]
        _op, dialog2 = self.make(lines)
        self.assertEqual(dialog2.output_files.extension(), "nc")
        self.assertEqual(dialog.output_files.output_directory(), "C:\\work\\nc")
        dialog.output_files.set_extension("ptp")
        self.assertIn(("double_click", 1485, 550), op.actions)
        self.assertEqual([a for a in op.actions if a[0] == "key"][-4:],
                         [("key", "home"), ("key", "shift+end"),
                          ("key", "delete"), ("key", "tab")])
        self.assertIn(("type", "ptp"), op.actions)

    def test_list_output_checkbox_pixel_reading(self):
        op, dialog = self.make(shot_rgb=b"\xff\xff\xff" * 90)
        self.assertFalse(dialog.output_files.list_output.is_checked())
        self.assertEqual(dialog.output_files.list_output.set(True),
                         False)  # previous state, then toggles
        self.assertIn(("click", 1252, 653), op.actions)
        # A dark tick inside the 10x9 probe makes the box read as checked.
        rgb = bytearray(b"\xff\xff\xff" * 90)
        rgb[3 * (4 * 10 + 4):3 * (4 * 10 + 4) + 3] = b"\x00\x50\x50"
        op, dialog = self.make(shot_rgb=bytes(rgb))
        self.assertTrue(dialog.output_files.list_output.is_checked())
        self.assertEqual(dialog.output_files.list_output.set(True), True)

    def test_footer_buttons_and_gear_mode(self):
        gear_lines = POST_LINES + [
            Line("Postprocess (Less)", 1260, 26, 101, 17),
            Line("Postprocess (More)", 1257, 51, 110, 17),
            Line("Save Favorite As...", 1258, 107, 101, 17),
            Line("Collapse Dialog", 1258, 139, 90, 20),
            Line("Reset", 1258, 172, 38, 19),
            Line("Help", 1251, 195, 43, 21),
        ]
        op, dialog = self.make(gear_lines)
        for name, expected in (("click_apply", (1429, 709)),
                               ("click_ok", (1356, 709)),
                               ("cancel", (1502, 708))):
            op.actions.clear()
            getattr(dialog.footer, name)()
            self.assertIn(("click", expected[0], expected[1]), op.actions)
        small_op, small = self.make(height=531)
        self.assertEqual(small.dialog_options.mode(), "More")
        less_op, less = self.make(gear_lines, height=473)
        self.assertEqual(less.dialog_options.mode(), "Less")
        less.dialog_options.choose("Collapse Dialog")
        self.assertIn(("click", 1242, 11), less_op.actions)  # gear button
        self.assertIn(("click", 1303, 149), less_op.actions)  # menu item centre

    def test_file_picker_keyboard_flow(self):
        from nxoperator.postprocessor import NcOutputSpecificationDialog

        op = FakeOp([])
        picker = NcOutputSpecificationDialog(op, Win("NC Output Specification",
                                                     Rect(584, 171, 916, 513)))
        picker.choose("C:\\work\\post_fixture.nc")
        self.assertEqual(op.actions[:5], [
            ("key", "ctrl+a"), ("wait", 0.15), ("type", "C:\\work\\post_fixture.nc"),
            ("wait", 0.5), ("key", "enter"),
        ])
        self.assertEqual(picker.TITLE, "NC Output Specification")

    def test_overwrite_prompt_button_positions(self):
        from nxoperator.postprocessor import PostProcessDialog

        op, dialog = self.make()
        prompt = Win("Output File", Rect(765, 395, 303, 188))
        dialog._answer_prompt(prompt, accept=True)
        self.assertIn(("click", 813, 557), op.actions)
        op.actions.clear()
        dialog._answer_prompt(prompt, accept=False)
        self.assertIn(("click", 1021, 557), op.actions)
        op.actions.clear()
        warning = Win("Postprocessor error message", Rect(745, 431, 342, 116))
        dialog._answer_prompt(warning, accept=False)
        self.assertIn(("click", 916, 527), op.actions)

    def test_apply_result_and_listing(self):
        from nxoperator.postprocessor import PostProcessDialog, PostProcessResult

        op, dialog = self.make()
        windows_now = [Win("Postprocess"), Win("Information", Rect(983, 186, 812, 737), 101)]
        with patch("nxoperator.postprocessor.windows", return_value=windows_now), \
                patch("nxoperator.postprocessor._window_text",
                      return_value="N10 G17\nN12 T10 M6\nTool Path Listing has 24 lines."):
            result = dialog.apply_and_wait(listing_timeout=0.2)
        self.assertIsInstance(result, PostProcessResult)
        self.assertEqual(result.action, "apply")
        self.assertTrue(result.dialog_open)
        self.assertTrue(result.information_open)
        self.assertIn("T10", result.listing)
        self.assertIn(("click", 1429, 709), op.actions)

    def test_ok_warning_and_overwrite_messages(self):
        from nxoperator.postprocessor import PostProcessDialog

        op, dialog = self.make()
        changes = [
            [Win("Postprocessor error message", Rect(745, 431, 342, 116), 102),
             Win("Postprocess")],
            [Win("Output File", Rect(765, 395, 303, 188), 103), Win("Postprocess")],
            [Win("Information", Rect(983, 186, 812, 737), 104)],
        ]
        state = {"index": 0}

        def current_windows():
            index = state["index"]
            if index < len(changes) - 1:
                state["index"] += 1
            return changes[index]

        with patch("nxoperator.postprocessor.windows", side_effect=current_windows), \
                patch("nxoperator.postprocessor._window_text",
                      return_value="Tool number is missing\nN10 G17"):
            result = dialog.wait_for_result(timeout=5, listing_timeout=0.1)
        self.assertTrue(result.overwritten)
        self.assertTrue(result.information_open)
        self.assertGreaterEqual(len(result.messages), 2)
        # warning OK (centre), overwrite OK (left button), no focus on info
        self.assertIn(("click", 916, 527), op.actions)
        self.assertIn(("click", 813, 557), op.actions)


if __name__ == "__main__":
    unittest.main()
