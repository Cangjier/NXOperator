from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ReflectionAnalysisObjectTests(unittest.TestCase):
    def test_reflection_analysis_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(
            getattr(NXOperator, "open_reflection_analysis", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.reflection_analysis import (
            REFLECTION_ANALYSIS_TYPES,
            REFLECTION_DISPLAY_RESOLUTIONS,
            REFLECTION_GEAR_ITEMS,
            REFLECTION_IMAGE_SIZES,
            REFLECTION_LINE_COUNTS,
            REFLECTION_LINE_ORIENTATIONS,
            REFLECTION_LINE_PATTERNS,
            REFLECTION_LINE_THICKNESSES,
            REFLECTION_SECTIONS,
        )

        self.assertEqual(REFLECTION_ANALYSIS_TYPES,
                         ("Line Images", "Scene Images", "Image From File"))
        self.assertEqual(REFLECTION_LINE_PATTERNS,
                         ("Black Lines", "Black and White Lines",
                          "Colored Lines"))
        self.assertEqual(REFLECTION_LINE_COUNTS,
                         (1, 2, 4, 8, 16, 32, 64, 128, 256))
        self.assertEqual(REFLECTION_LINE_ORIENTATIONS,
                         ("Horizontal", "Vertical", "Both"))
        self.assertEqual(REFLECTION_LINE_THICKNESSES,
                         ("Thin", "Normal", "Thick"))
        self.assertEqual(REFLECTION_IMAGE_SIZES,
                         ("Keep Current", "Reduce Scale"))
        self.assertEqual(REFLECTION_DISPLAY_RESOLUTIONS,
                         ("Coarse", "Standard", "Fine", "Extra Fine",
                          "Super Fine", "Ultra Fine", "User Defined"))
        self.assertEqual(REFLECTION_SECTIONS,
                         ("Target", "Image", "Image Orientation",
                          "Face Normals", "Settings"))
        self.assertIn("Reflection Analysis (Less)", REFLECTION_GEAR_ITEMS)
        self.assertIn("Reflection Analysis (More)", REFLECTION_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", REFLECTION_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", REFLECTION_GEAR_ITEMS)

    def test_dialog_objects_are_exposed(self) -> None:
        from nxoperator import (  # noqa: F401
            ReflectionAnalysisDialog,
            ReflectionAnalysisFooter,
            ReflectionAnalysisGroup,
            ReflectionCheck,
            ReflectionDialogOptions,
            ReflectionFaceNormals,
            ReflectionImage,
            ReflectionImageOrientation,
            ReflectionSettings,
            ReflectionTarget,
            ReflectionType,
        )

        source = inspect.getsource(ReflectionAnalysisDialog)
        for name in ("type", "target", "image", "image_orientation",
                     "face_normals", "settings", "footer",
                     "dialog_options", "groups"):
            self.assertIn("self.%s =" % name, source)

    def test_method_surface(self) -> None:
        from nxoperator.reflection_analysis import (
            ReflectionAnalysisDialog,
            ReflectionImage,
            ReflectionImageOrientation,
            ReflectionSettings,
        )

        for klass, names in (
            (ReflectionAnalysisDialog, ("open", "exists", "refresh",
                                        "show_all_groups", "reset")),
            (ReflectionImage, ("pattern", "select_pattern",
                               "number_of_lines", "set_number_of_lines",
                               "set_line_orientation", "set_line_thickness",
                               "select_scene", "select_image_file")),
            (ReflectionImageOrientation, ("move_horizontal", "move_vertical",
                                          "rotate", "slide_to", "thumb_x")),
            (ReflectionSettings, ("set_reflectivity", "set_image_size",
                                  "set_display_resolution",
                                  "set_show_facet_edges")),
        ):
            for name in names:
                self.assertTrue(callable(getattr(klass, name, None)),
                                "%s.%s" % (klass.__name__, name))


if __name__ == "__main__":
    unittest.main()
