from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Shot:
    def __init__(self, pixels):
        self.rect = type("R", (), {"x": 1235, "y": 0, "width": 180, "height": 96})()
        self._pixels = pixels

    def pixel(self, x, y):
        return self._pixels.get((x, y), (255, 255, 255))


class _Window:
    rect = type("R", (), {"x": 1235, "y": 0, "width": 180, "height": 96})()
    title = "Fillet"
    process = "ugraf.exe"

    def focus(self, settle=0.25):
        return True


class _Op:
    def __init__(self, pixels=None):
        self.pixels = pixels or {}
        self.calls = []

    def move(self, x, y):
        self.calls.append(("move", x, y))
        return (x, y)

    def wait(self, seconds):
        pass

    def click(self, x, y, **kwargs):
        self.calls.append(("click", x, y))
        # Mutate the fake dialog so reading a toggle back after the click shows
        # the new state (Trim/Untrim are a radio pair, options are check boxes).
        radio = {
            (1235 + 23, 68): ("Trim", "Untrim"),
            (1235 + 56, 68): ("Untrim", "Trim"),
        }
        checks = {
            (1235 + 117, 68): "Delete Third Curve",
            (1235 + 153, 68): "Create Alternate Fillet",
        }
        samples = {"Trim": (11, 58), "Untrim": (47, 58),
                   "Delete Third Curve": (109, 58),
                   "Create Alternate Fillet": (165, 58)}
        if (x, y) in radio:
            on, off = radio[(x, y)]
            self.pixels[samples[on]] = (222, 222, 215)
            self.pixels[samples[off]] = (255, 255, 255)
        elif (x, y) in checks:
            key = samples[checks[(x, y)]]
            current = self.pixels.get(key, (255, 255, 255))
            self.pixels[key] = ((255, 255, 255) if current[0] < 248
                                else (222, 222, 215))

    def chord(self, keys, **kwargs):
        self.calls.append(("chord", keys))

    def key(self, name, **kwargs):
        self.calls.append(("key", name))

    def drag(self, x1, y1, x2, y2, **kwargs):
        self.calls.append(("drag", x1, y1, x2, y2))

    def focus(self):
        return _Window()

    def screenshot(self, window=None):
        return _Shot(self.pixels)

    def ocr(self, **kwargs):
        return []

    def find_window(self, *args, **kwargs):
        return _Window()


class SketchFilletTests(unittest.TestCase):
    def setUp(self) -> None:
        # The real dialog lookup goes through nxoperator.sketch_fillet.windows();
        # stub it so every test runs without NX (and without a Fillet dialog).
        from nxoperator import sketch_fillet as module

        self.module = module
        self._windows = module.windows
        module.windows = lambda: [_Window()]

    def tearDown(self) -> None:
        self.module.windows = self._windows

    def test_command_is_exposed(self) -> None:
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_sketch_fillet", None)))

    def test_observed_constants(self) -> None:
        from nxoperator.sketch_fillet import (
            SKETCH_FILLET_GEAR_ITEMS,
            SKETCH_FILLET_METHODS,
            SKETCH_FILLET_OPTIONS,
            SKETCH_FILLET_PROMPTS,
            SKETCH_FILLET_RIBBON,
            SKETCH_FILLET_TITLE,
        )

        self.assertEqual(SKETCH_FILLET_TITLE, "Fillet")
        self.assertEqual(SKETCH_FILLET_METHODS, ("Trim", "Untrim"))
        self.assertEqual(SKETCH_FILLET_OPTIONS,
                         ("Delete Third Curve", "Create Alternate Fillet"))
        self.assertEqual(SKETCH_FILLET_GEAR_ITEMS, ("Collapse Dialog", "Close"))
        self.assertEqual(SKETCH_FILLET_RIBBON,
                         ("Relax Dimensions", "Relax Relations", "Sketch Checking"))
        self.assertEqual(len(SKETCH_FILLET_PROMPTS), 3)
        self.assertIn("Place fillet", SKETCH_FILLET_PROMPTS[1])

    def test_toggle_selected_reads_pixels(self) -> None:
        from nxoperator.sketch_fillet import SketchFilletDialog

        # Trim selected (11,58), Untrim white (47,58).
        op = _Op({(11, 58): (222, 222, 215), (47, 58): (255, 255, 255),
                  (109, 58): (255, 255, 255), (165, 58): (255, 255, 255)})
        dlg = SketchFilletDialog(op, _Window())
        self.assertEqual(dlg.method(), "Trim")
        self.assertFalse(dlg.delete_third_curve_on())
        self.assertFalse(dlg.alternate_on())

    def test_toggle_hover_fill_is_not_selected(self) -> None:
        from nxoperator.sketch_fillet import SketchFilletDialog

        # Hover fill is a lighter grey; still reported selected, but white is not.
        op = _Op({(11, 58): (255, 255, 255), (47, 58): (233, 233, 229)})
        dlg = SketchFilletDialog(op, _Window())
        self.assertEqual(dlg.method(), "Untrim")

    def test_method_and_option_set_click(self) -> None:
        from nxoperator.sketch_fillet import SketchFilletDialog

        op = _Op({(11, 58): (222, 222, 215), (47, 58): (255, 255, 255),
                  (109, 58): (255, 255, 255), (165, 58): (255, 255, 255)})
        dlg = SketchFilletDialog(op, _Window())
        dlg.set_method("Untrim")
        clicks = [c for c in op.calls if c[0] == "click"]
        self.assertEqual(clicks[-1], ("click", 1235 + 56, 68))
        # selection still reads Trim; set_method does not raise on a stale read
        dlg.delete_third_curve.set(True)
        self.assertEqual([c for c in op.calls if c[0] == "click"][-1],
                         ("click", 1235 + 117, 68))

    def test_two_and_three_curve_sequences(self) -> None:
        from nxoperator.sketch_fillet import SketchFilletDialog

        op = _Op()
        dlg = SketchFilletDialog(op, _Window())
        dlg.two_curve_fillet((700, 486), (753, 500), (752, 488))
        picks = [(c[1], c[2]) for c in op.calls if c[0] == "click"]
        self.assertEqual(picks, [(700, 486), (753, 500), (752, 488)])
        op.calls.clear()
        dlg.three_curve_fillet((100, 200), (300, 200), (200, 300))
        picks = [(c[1], c[2]) for c in op.calls if c[0] == "click"]
        self.assertEqual(picks, [(100, 200), (300, 200), (200, 300)])

    def test_complement_uses_page_down(self) -> None:
        from nxoperator.sketch_fillet import SketchFilletDialog

        op = _Op()
        dlg = SketchFilletDialog(op, _Window())
        dlg.complement("pagedown")
        dlg.complement("pageup")
        keys = [c[1] for c in op.calls if c[0] == "key"]
        self.assertEqual(keys, ["pagedown", "pageup"])

    def test_classes_and_docstrings(self) -> None:
        from nxoperator import sketch_fillet as module

        for name in ("SketchFilletDialog", "SketchFilletButton",
                     "SketchFilletMethodButton", "SketchFilletOptionButton",
                     "SketchFilletRadius", "SketchFilletMenu"):
            self.assertTrue(hasattr(module, name), name)
        self.assertEqual(module.SketchFilletDialog.TITLE, "Fillet")
        self.assertEqual(module.SketchFilletDialog.METHODS, ("Trim", "Untrim"))


if __name__ == "__main__":
    unittest.main()
