from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ResizeBlendObjectTests(unittest.TestCase):
    def test_open_resize_blend_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_resize_blend", None)))

    def test_observed_option_lists(self) -> None:
        from nxoperator.resize_blend import (
            RESIZE_BLEND_FACE_RULES,
            RESIZE_BLEND_FOUND_KINDS,
            RESIZE_BLEND_GEAR_ITEMS,
            RESIZE_BLEND_TABS,
        )

        self.assertEqual(
            RESIZE_BLEND_FACE_RULES,
            ("Single Face", "Connected Blend Faces", "All Blend Faces"))
        self.assertEqual(RESIZE_BLEND_TABS, ("Found", "Settings", "Reference"))
        self.assertEqual(RESIZE_BLEND_FOUND_KINDS, ("Exact Match",))
        self.assertIn("Resize Blend (Less)", RESIZE_BLEND_GEAR_ITEMS)
        self.assertIn("Resize Blend (More)", RESIZE_BLEND_GEAR_ITEMS)
        self.assertIn("Collapse Dialog", RESIZE_BLEND_GEAR_ITEMS)
        self.assertIn("Reset", RESIZE_BLEND_GEAR_ITEMS)
        self.assertIn("Help", RESIZE_BLEND_GEAR_ITEMS)

    def test_resize_blend_objects_are_importable(self) -> None:
        from nxoperator import (  # noqa: F401
            ResizeBlendDialog,
            ResizeBlendDialogOptions,
            ResizeBlendFace,
            ResizeBlendHud,
            ResizeBlendHudOptions,
            ResizeBlendMenu,
            ResizeBlendQuickEdit,
            ResizeBlendRadius,
        )


if __name__ == "__main__":
    unittest.main()
