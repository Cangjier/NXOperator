"""Offline tests for the NX 2606 Distance constraint dialog object."""

from __future__ import annotations

import unittest

from nxoperator.assembly_constraint import (
    ASSEMBLY_DISTANCE_GEAR_ITEMS,
    ASSEMBLY_DISTANCE_TITLE,
    AssemblyDistanceDialog,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Window:
    def __init__(self, title, rect, process="ugraf.exe"):
        self.title = title
        self.rect = rect
        self.process = process
        self.focused = 0

    def focus(self, settle=0.25):
        self.focused += 1
        return True


class _Line:
    def __init__(self, text, x, y, width=100, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return self.x + self.width // 2, self.y + self.height // 2


class _Shot:
    rect = _Rect(1070, 0, 322, 365)

    def pixel(self, x, y):
        return (255, 255, 255)


DIALOG_LINES = [
    _Line("Distance", 1097, 3, 62, 18),
    _Line("Select Motion Object (1)", 1084, 65, 164, 19),
    _Line("Select Stationary Object (1)", 1084, 100, 180, 18),
    _Line("\u2611Prefer Center/Axis Over Object", 1082, 126, 185, 19),
    _Line("Cycle Solution", 1082, 154, 90, 16),
    _Line("Value", 1096, 190, 44, 17),
    _Line("Distance", 1131, 221, 54, 16),
    _Line("40", 1242, 222, 11, 13),
    _Line("mm", 1319, 225, 27, 12),
    _Line("Upper Limit", 1130, 248, 74, 17),
    _Line("0", 1241, 248, 13, 15),
    _Line("Lower Limit", 1130, 276, 72, 15),
    _Line("0", 1241, 275, 13, 15),
    _Line("OK >", 1184, 333, 60, 17),
    _Line("Apply", 1249, 331, 41, 22),
    _Line("Cancel", 1319, 332, 46, 19),
]


class _FakeOp:
    def __init__(self):
        self.target = _Window("Designcenter Modeling", _Rect(-8, -8, 1848, 994))
        self.dialog = _Window("Distance", _Rect(1070, 0, 322, 365))
        self.clicks = []
        self.chords = []
        self.typed = []
        self.pasted = []
        self.waits = 0

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(DIALOG_LINES)

    def find_window(self, title, timeout=0.0, exact=False):
        if title == ASSEMBLY_DISTANCE_TITLE:
            return self.dialog
        raise LookupError(title)

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def move(self, x, y):
        self.clicks.append((x, y))

    def double_click(self, x, y):
        self.clicks.append((x, y))

    def chord(self, keys, **kwargs):
        self.chords.append(keys)

    def type_text(self, text, **kwargs):
        self.typed.append(text)

    def paste_text(self, text, **kwargs):
        self.pasted.append(text)

    def wait(self, seconds):
        self.waits += 1

    def focus(self):
        return self.target

    def pixel(self, x, y, **kwargs):
        return (255, 255, 255)

    def screenshot(self, **kwargs):
        return _Shot()


class AssemblyDistanceTests(unittest.TestCase):
    def test_open_is_exposed_on_operator(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator, "open_assembly_distance", None)))

    def test_gear_labels(self):
        self.assertEqual(ASSEMBLY_DISTANCE_GEAR_ITEMS,
                         ("Save Favorite", "Save Favorite As",
                          "Collapse Dialog", "Reset", "Help"))

    def test_rows_and_checks(self):
        op = _FakeOp()
        dialog = AssemblyDistanceDialog(op, op.dialog)
        self.assertEqual(dialog.motion.count(), 1)
        self.assertEqual(dialog.stationary.count(), 1)
        self.assertEqual(dialog.counts(), {"motion": 1, "stationary": 1})
        self.assertTrue(dialog.prefer_center_axis.checked())
        self.assertTrue(dialog.cycle_solution.exists())
        self.assertFalse(dialog.reverse_direction.exists())

    def test_distance_field_uses_label_not_title(self):
        op = _FakeOp()
        dialog = AssemblyDistanceDialog(op, op.dialog)
        self.assertEqual(dialog.distance.value(), 40.0)
        self.assertEqual(dialog.upper_limit.value(), 0.0)
        self.assertEqual(dialog.lower_limit.value(), 0.0)

    def test_footer_matches_split_ok_button(self):
        op = _FakeOp()
        dialog = AssemblyDistanceDialog(op, op.dialog)
        before = len(op.clicks)
        dialog.footer.ok()
        self.assertGreater(len(op.clicks), before)
        # the click lands on the "OK >" line (centre 1214, 341)
        self.assertEqual(op.clicks[-1], (1214, 341))

    def test_selection_click_lands_on_row(self):
        op = _FakeOp()
        dialog = AssemblyDistanceDialog(op, op.dialog)
        dialog.motion.activate()
        self.assertEqual(op.clicks[-1], (1166, 74))


if __name__ == "__main__":
    unittest.main()
