from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class GrooveObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_groove", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.groove import (
            GROOVE_ERRORS,
            GROOVE_FIELDS,
            GROOVE_FOOTER_BUTTONS,
            GROOVE_ENTRY,
            GROOVE_STATUS,
            GROOVE_TITLES,
            GROOVE_TYPES,
        )

        self.assertEqual(GROOVE_TYPES,
                         ("Rectangular", "Ball End", "U Groove"))
        self.assertEqual(GROOVE_FIELDS["Rectangular"],
                         ("Groove Diameter", "Width"))
        self.assertEqual(GROOVE_FIELDS["Ball End"],
                         ("Groove Diameter", "Ball Diameter"))
        self.assertEqual(GROOVE_FIELDS["U Groove"],
                         ("Groove Diameter", "Width", "Corner Radius"))
        self.assertEqual(GROOVE_FOOTER_BUTTONS, ("OK", "Back", "Cancel"))
        self.assertEqual(GROOVE_STATUS["placement"], "Select placement face")
        self.assertEqual(GROOVE_STATUS["position"],
                         "Select target edge or OK to accept initial position")
        self.assertEqual(GROOVE_STATUS["identify"],
                         "Select cylindrical or conical face")
        self.assertIn("Face must be cylinder or conical", GROOVE_ERRORS)
        self.assertIn("Original face cannot be replaced.", GROOVE_ERRORS)
        self.assertEqual(GROOVE_TITLES[0], "Groove")
        self.assertIn("Detail Feature", GROOVE_ENTRY)
        self.assertIn("Groove", GROOVE_ENTRY)

    def test_dialog_classes_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            GrooveDialog,
            GrooveFooter,
            GrooveIdentify,
            GrooveName,
            GrooveParameters,
            GroovePosition,
            GrooveTypeChooser,
        )

    def test_dialog_parts(self) -> None:
        import inspect

        from nxoperator.groove import (
            GrooveDialog,
            GrooveParameters,
            GroovePosition,
        )

        source = inspect.getsource(GrooveDialog)
        for name in ("select_type", "select_face", "accept_initial_position",
                     "stage", "prompt", "status", "underspecified",
                     "message", "footer", "parameters", "position"):
            self.assertIn(name, source)
        source = inspect.getsource(GrooveParameters)
        for name in ("diameter", "width", "ball_diameter", "corner_radius",
                     "values", "set"):
            self.assertIn(name, source)
        source = inspect.getsource(GroovePosition)
        for name in ("identify_solid_face", "select_target_edge",
                     "underspecified", "footer"):
            self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
