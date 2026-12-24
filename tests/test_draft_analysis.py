from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class DraftAnalysisObjectTests(unittest.TestCase):
    def test_draft_analysis_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_draft_analysis", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.draft_analysis import (
            DRAFT_ANALYSIS_GEAR_ITEMS,
            DRAFT_ANALYSIS_OUTPUTS,
            DRAFT_ANALYSIS_RESOLUTIONS,
            DRAFT_ANALYSIS_SECTIONS,
            DRAFT_ANALYSIS_VECTOR_TYPES,
        )

        self.assertEqual(len(DRAFT_ANALYSIS_VECTOR_TYPES), 16)
        self.assertEqual(DRAFT_ANALYSIS_VECTOR_TYPES[0], "Fixed")
        self.assertEqual(DRAFT_ANALYSIS_VECTOR_TYPES[1], "Inferred Vector")
        self.assertEqual(DRAFT_ANALYSIS_VECTOR_TYPES[2], "Two Points")
        self.assertIn("ZC-axis", DRAFT_ANALYSIS_VECTOR_TYPES)
        self.assertIn("-ZC-axis", DRAFT_ANALYSIS_VECTOR_TYPES)
        self.assertEqual(DRAFT_ANALYSIS_VECTOR_TYPES[-1], "By Expression")
        self.assertEqual(DRAFT_ANALYSIS_OUTPUTS,
                         ("Analysis Object", "Isoclines", "Both"))
        self.assertEqual(DRAFT_ANALYSIS_RESOLUTIONS,
                         ("Coarse", "Standard", "Fine", "Extra Fine",
                          "Super Fine", "Ultra Fine", "User Defined"))
        self.assertEqual(DRAFT_ANALYSIS_SECTIONS,
                         ("Normals", "Draw Direction", "Positive Draft",
                          "Negative Draft", "Output", "Settings"))
        self.assertIn("Draft Analysis (Less)", DRAFT_ANALYSIS_GEAR_ITEMS)
        self.assertIn("Draft Analysis (More)", DRAFT_ANALYSIS_GEAR_ITEMS)
        self.assertIn("Save Favorite As...", DRAFT_ANALYSIS_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", DRAFT_ANALYSIS_GEAR_ITEMS)
        self.assertIn("Reset", DRAFT_ANALYSIS_GEAR_ITEMS)

    def test_dialog_objects_are_exposed(self) -> None:
        from nxoperator import (  # noqa: F401
            DraftAnalysisColor,
            DraftAnalysisColorsDialog,
            DraftAnalysisDialog,
            DraftAnalysisDirection,
            DraftAnalysisFooter,
            DraftAnalysisGroup,
            DraftAnalysisNormals,
            DraftAnalysisOrientation,
            DraftAnalysisOutput,
            DraftAnalysisResolution,
            DraftAnalysisSettings,
            DraftAnalysisTarget,
            DraftAnalysisVector,
            DraftAnalysisVectorDialog,
        )

        import inspect

        source = inspect.getsource(DraftAnalysisDialog)
        for name in ("target", "normals", "draw_direction", "positive",
                     "negative", "output", "settings", "footer",
                     "dialog_options", "groups"):
            self.assertIn("self.%s =" % name, source)


if __name__ == "__main__":
    unittest.main()
