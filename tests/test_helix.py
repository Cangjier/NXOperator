from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def line(text, x=0, y=0, width=120, height=20):
    return SimpleNamespace(text=text, x=x, y=y, width=width, height=height,
                           center=(x + width // 2, y + height // 2))


class FakeOp:
    def __init__(self, lines):
        self.lines = list(lines)

    def ocr(self, **kwargs):
        return list(self.lines)

    def wait(self, seconds):
        return None

    def focus(self):
        return None


class FakeWindow:
    def __init__(self):
        self.title = "Helix"
        self.process = "ugraf.exe"
        self.rect = SimpleNamespace(x=1350, y=0, width=322, height=619)

    def focus(self):
        return None


class HelixConstantTests(unittest.TestCase):
    def test_open_helix_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_helix", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.helix import (
            HELIX_CSYS_REFERENCES,
            HELIX_CSYS_TYPES,
            HELIX_GEAR_ITEMS,
            HELIX_LAW_TYPES,
            HELIX_LENGTH_METHODS,
            HELIX_ORIENTATION_MODES,
            HELIX_SIZE_MODES,
            HELIX_SPINE_LOCATIONS,
            HELIX_TURN_DIRECTIONS,
            HELIX_TYPES,
            HELIX_VALUE_MENU,
        )

        self.assertEqual(
            HELIX_TYPES,
            ("Along Vector", "Along Spine", "Show Shortcuts"),
        )
        self.assertEqual(
            HELIX_LAW_TYPES,
            ("Constant", "Linear", "Cubic", "Linear along Spine",
             "Cubic along Spine", "By Equation", "By Law Curve",
             "Show Shortcuts"),
        )
        self.assertEqual(HELIX_LENGTH_METHODS, ("Limits", "Turns"))
        self.assertEqual(HELIX_TURN_DIRECTIONS,
                         ("Right Hand", "Left Hand"))
        self.assertEqual(HELIX_SIZE_MODES, ("Diameter", "Radius"))
        self.assertEqual(HELIX_ORIENTATION_MODES,
                         ("Inferred", "Specified"))
        self.assertEqual(
            HELIX_SPINE_LOCATIONS,
            ("Arc Length", "% Arc Length", "Show Shortcuts"),
        )
        for name in ("Measure...", "Formula...", "f(x) Function...",
                     "Extended Text...", "Reference", "Make Constant"):
            self.assertIn(name, HELIX_VALUE_MENU)
        self.assertEqual(len(HELIX_CSYS_TYPES), 19)
        self.assertEqual(HELIX_CSYS_TYPES[0], "Dynamic")
        self.assertEqual(HELIX_CSYS_TYPES[-1], "Euler/Tait-Bryan Angles")
        self.assertEqual(
            HELIX_CSYS_REFERENCES,
            ("WCS", "Absolute - Displayed Part", "Selected CSYS"),
        )
        for name in ("Dialog Options", "Hide Collapsed Groups",
                     "Show Collapsed Groups", "Save Favorite",
                     "Save Favorite As...", "Collapse Dialog", "Reset",
                     "Help"):
            self.assertIn(name, HELIX_GEAR_ITEMS)

    def test_dialog_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            HelixCsysDialog,
            HelixCsysPalette,
            HelixCsysReference,
            HelixCsysRow,
            HelixCsysType,
            HelixDialog,
            HelixDialogOptions,
            HelixFooter,
            HelixLaw,
            HelixLength,
            HelixList,
            HelixLocationChoice,
            HelixNumber,
            HelixOrientation,
            HelixPitch,
            HelixRadio,
            HelixSettings,
            HelixSize,
            HelixText,
            HelixType,
            HelixValueMenu,
        )


class HelixObjectTests(unittest.TestCase):
    def test_type_reads_the_current_mode(self) -> None:
        from nxoperator.helix import HelixDialog

        op = FakeOp([line("Helix", 10, 10),
                     line("Along Spine", 20, 40),
                     line("Size", 20, 100)])
        dialog = HelixDialog(op, FakeWindow())
        self.assertEqual(dialog.type.current(), "Along Spine")
        self.assertEqual(dialog.mode(), "Along Spine")

    def test_type_returns_none_without_a_mode_row(self) -> None:
        from nxoperator.helix import HelixDialog

        op = FakeOp([line("Helix", 10, 10),
                     line("Size", 20, 40),
                     line("Pitch", 20, 100)])
        dialog = HelixDialog(op, FakeWindow())
        self.assertIsNone(dialog.type.current())

    def test_radio_reads_the_selected_dot(self) -> None:
        from nxoperator.helix import HELIX_SIZE_MODES, HelixRadio

        class RadioDialog:
            def __init__(self):
                self.op = FakeOp([line("Diameter", 1379, 207),
                                  line("Radius", 1448, 207)])
                self.window = FakeWindow()

            def lines(self):
                return self.op.lines

            def refresh(self):
                return None

        dialog = RadioDialog()
        radio = HelixRadio(dialog, HELIX_SIZE_MODES)

        # The observed selected dot colour of NX 2606, placed at the OCR
        # box of the Diameter row; the Radius row has no teal dot.
        def pixel(x, y):
            if 1360 <= x <= 1380 and 205 <= y <= 220:
                return (0, 121, 147)
            return (240, 240, 240)

        dialog.op.screenshot = lambda **kwargs: SimpleNamespace(
            pixel=lambda x, y: pixel(x + 1350, y),
            rect=SimpleNamespace(x=1350, y=0, width=322, height=619),
        )
        self.assertEqual(radio._selected(dialog.op.lines[0]), True)
        self.assertEqual(radio._selected(dialog.op.lines[1]), False)


if __name__ == "__main__":
    unittest.main()
