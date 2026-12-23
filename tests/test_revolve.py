from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class RevolveObjectTests(unittest.TestCase):
    def test_revolve_dialog_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_revolve", None)))

    def test_mode_keys_match_nx_2606(self) -> None:
        from nxoperator.revolve import RevolveBoolean, RevolveLimit, RevolveOffset

        self.assertEqual(set(RevolveLimit.MODES), {"value", "symmetric", "until_selected"})
        self.assertEqual(set(RevolveBoolean.MODES),
                         {"none", "unite", "subtract", "intersect"})
        self.assertEqual(set(RevolveOffset.MODES), {"none", "two_sided"})

    def test_icon_palette_keys(self) -> None:
        from nxoperator.revolve import RevolveAxisPoint, RevolveAxisVector

        for key in ("inferred", "two_points", "curve_axis", "on_curve",
                    "face_normal", "xc", "yc", "zc", "-xc", "-yc", "-zc",
                    "view_direction", "shortcuts"):
            self.assertIn(key, RevolveAxisVector.QUICK_METHODS)
        for key in ("inferred", "cursor_location", "existing", "end", "control",
                    "intersection", "arc_center", "quadrant", "on_curve",
                    "on_face", "pole", "spline_defining", "shortcuts"):
            self.assertIn(key, RevolveAxisPoint.QUICK_METHODS)


if __name__ == "__main__":
    unittest.main()
