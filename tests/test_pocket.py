from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class PocketObjectTests(unittest.TestCase):
    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_pocket", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.pocket import (
            POCKET_ARC_POSITIONS,
            POCKET_FIELDS,
            POCKET_FOOTER_BUTTONS,
            POCKET_GENERAL_BUTTONS,
            POCKET_GENERAL_CHECKS,
            POCKET_GENERAL_FIELDS,
            POCKET_GENERAL_TITLE,
            POCKET_METHOD_PROMPTS,
            POCKET_METHOD_WINDOWS,
            POCKET_POSITIONING_ICONS,
            POCKET_POSITIONING_METHODS,
            POCKET_REFERENCE_TYPES,
            POCKET_STATUS,
            POCKET_TITLES,
            POCKET_TYPES,
            POCKET_UNDERSPECIFIED,
        )

        self.assertEqual(POCKET_TYPES, ("Cylindrical", "Rectangular", "General"))
        self.assertEqual(POCKET_FIELDS["Cylindrical"],
                         ("Pocket Diameter", "Depth", "Floor Radius",
                          "Taper Angle"))
        self.assertEqual(POCKET_FIELDS["Rectangular"],
                         ("Length", "Width", "Depth", "Corner Radius",
                          "Floor Radius", "Taper Angle"))
        self.assertEqual(POCKET_FOOTER_BUTTONS, ("OK", "Back", "Cancel"))
        self.assertEqual(
            POCKET_POSITIONING_METHODS,
            ("Horizontal", "Vertical", "Parallel", "Perpendicular",
             "Parallel at Distance", "Angular", "Point onto Point",
             "Point onto Line", "Line onto Line"),
        )
        self.assertEqual(tuple(POCKET_POSITIONING_ICONS),
                         POCKET_POSITIONING_METHODS)
        self.assertEqual(POCKET_METHOD_WINDOWS["Horizontal"],
                         "Horizontal Reference")
        self.assertEqual(POCKET_METHOD_WINDOWS["Vertical"],
                         "Horizontal Reference")
        self.assertEqual(POCKET_METHOD_WINDOWS["Point onto Point"],
                         "Point onto Point")
        self.assertEqual(POCKET_METHOD_PROMPTS["Parallel"],
                         "Select target object")
        self.assertEqual(POCKET_METHOD_PROMPTS["Perpendicular"],
                         "Select target edge/datum")
        self.assertEqual(
            POCKET_REFERENCE_TYPES,
            ("End Point", "Solid Face", "Datum Axis", "Datum Plane",
             "Vertical Reference", "Horizontal Reference"),
        )
        self.assertEqual(POCKET_ARC_POSITIONS,
                         ("End Point", "Arc Center", "Tangent Point"))
        self.assertEqual(POCKET_STATUS["type"], "Choose Pocket type")
        self.assertEqual(POCKET_STATUS["placement"],
                         "Select planar placement face")
        self.assertEqual(POCKET_STATUS["parameters"],
                         "Enter Pocket parameters")
        self.assertEqual(POCKET_UNDERSPECIFIED,
                         "Feature position is underspecified")
        self.assertEqual(POCKET_GENERAL_TITLE, "General Pocket")
        self.assertEqual(POCKET_GENERAL_FIELDS,
                         ("Placement Radius", "Floor Radius", "Corner Radius"))
        self.assertEqual(
            POCKET_GENERAL_CHECKS,
            ("Reverse Pocket Region", "Attach Pocket", "Confirm Upon Apply"),
        )
        self.assertEqual(POCKET_GENERAL_BUTTONS, ("OK", "Apply", "Cancel"))
        self.assertIn("Pocket", POCKET_TITLES)
        self.assertIn("General Pocket", POCKET_TITLES)
        self.assertIn("Identify Solid Face", POCKET_TITLES)
        self.assertEqual(POCKET_STATUS["identify"],
                         "Select cylindrical or conical face")

    def test_dialog_classes_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            PocketDialog,
            PocketDropdown,
            PocketFooter,
            PocketGeneral,
            PocketMethod,
            PocketName,
            PocketParameters,
            PocketPlacement,
            PocketPositioning,
            PocketTypeChooser,
        )

    def test_dialog_parts(self) -> None:
        import inspect

        from nxoperator.pocket import (
            PocketDialog,
            PocketGeneral,
            PocketMethod,
            PocketParameters,
            PocketPositioning,
        )

        source = inspect.getsource(PocketDialog)
        for name in ("select_type", "select_face", "stage", "prompt",
                     "status", "underspecified", "message", "footer",
                     "parameters", "placement", "positioning", "method",
                     "general", "chooser"):
            self.assertIn(name, source)
        source = inspect.getsource(PocketParameters)
        for name in ("diameter", "depth", "floor_radius", "taper_angle",
                     "length", "width", "corner_radius", "values", "set"):
            self.assertIn(name, source)
        source = inspect.getsource(PocketPositioning)
        for name in ("choose", "reverse_normal", "horizontal", "vertical",
                     "parallel", "perpendicular", "parallel_at_distance",
                     "angular", "point_onto_point", "point_onto_line",
                     "line_onto_line"):
            self.assertIn(name, source)
        source = inspect.getsource(PocketMethod)
        for name in ("references", "choose_reference", "arc_positions",
                     "choose_arc_position", "identify_solid_face",
                     "select_at", "ok", "back", "cancel"):
            self.assertIn(name, source)
        source = inspect.getsource(PocketGeneral)
        for name in ("filter", "outline_alignment_method", "placement_radius",
                     "floor_radius", "corner_radius", "reverse_pocket_region",
                     "attach_pocket", "confirm_upon_apply", "radii", "ok",
                     "apply", "cancel"):
            self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
