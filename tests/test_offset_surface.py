from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class OffsetSurfaceObjectTests(unittest.TestCase):
    def test_offset_surface_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(
            getattr(NXOperator, "open_offset_surface", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.offset_surface import (
            OFFSET_GEAR_ITEMS,
            OFFSET_NORMALS,
            OFFSET_OUTPUTS,
            OFFSET_RULES,
            OFFSET_TANGENT_EDGES,
        )

        self.assertEqual(OFFSET_RULES,
                         ("Single Face", "Tangent Faces", "Adjacent Faces",
                          "Body Faces", "Region Faces"))
        self.assertEqual(OFFSET_OUTPUTS,
                         ("One Feature for All",
                          "One Feature for Each Face",
                          "One Feature for All Faces"))
        self.assertEqual(OFFSET_NORMALS,
                         ("Use Existing", "From Interior Point"))
        self.assertEqual(OFFSET_TANGENT_EDGES,
                         ("Do Not Add Shelf Face",
                          "Add Shelf Face at Tangent Edge"))
        self.assertIn("Offset Surface (Less)", OFFSET_GEAR_ITEMS)
        self.assertIn("Offset Surface (More)", OFFSET_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", OFFSET_GEAR_ITEMS)
        self.assertIn("Reset", OFFSET_GEAR_ITEMS)

    def test_selection_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            OffsetSurfaceChoice,
            OffsetSurfaceDialog,
            OffsetSurfaceDialogOptions,
            OffsetSurfaceFeature,
            OffsetSurfaceFold,
            OffsetSurfaceFooter,
            OffsetSurfaceHud,
            OffsetSurfaceMenu,
            OffsetSurfacePartial,
            OffsetSurfaceSelection,
            OffsetSurfaceSelectionRule,
            OffsetSurfaceSettings,
            OffsetSurfaceValue,
        )


if __name__ == "__main__":
    unittest.main()
