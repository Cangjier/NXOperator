from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class PullFaceObjectTests(unittest.TestCase):
    def test_open_pull_face_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_pull_face", None)))

    def test_observed_constants(self) -> None:
        from nxoperator.pull_face import (
            PULL_FACE_FACE_RULES,
            PULL_FACE_GEAR_ITEMS,
            PULL_FACE_MOTION_MENU,
            PULL_FACE_MOTIONS,
            PULL_FACE_TITLE,
        )

        self.assertEqual(PULL_FACE_TITLE, "Pull Face")
        self.assertEqual(
            PULL_FACE_MOTIONS,
            ("Distance", "Distance between Points", "Radial Distance",
             "Point to Point"))
        self.assertEqual(PULL_FACE_MOTION_MENU[-1], "Show Shortcuts")
        self.assertEqual(
            PULL_FACE_FACE_RULES, ("Single Face", "Region Boundary Faces"))
        self.assertEqual(
            PULL_FACE_GEAR_ITEMS,
            ("Pull Face (Less)", "Pull Face (More)", "Save Favorite",
             "Save Favorite As...", "Collapse Dialog", "Reset", "Help"))

    def test_classes_are_exported(self) -> None:
        from nxoperator import (
            PullFaceDialog,
            PullFaceFace,
            PullFaceHud,
            PullFaceHudOptions,
            PullFaceMessage,
            PullFaceTransform,
        )

        for cls in (PullFaceDialog, PullFaceFace, PullFaceHud,
                    PullFaceHudOptions, PullFaceMessage, PullFaceTransform):
            self.assertTrue(isinstance(cls, type))


if __name__ == "__main__":
    unittest.main()
