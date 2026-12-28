from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def line(text, x=0, y=0, width=120, height=20):
    return SimpleNamespace(text=text, x=x, y=y, width=width, height=height,
                           center=(x + width // 2, y + height // 2))


class FakeOp:
    """Minimal OCR/click double: clicks mutate the fake pick rows."""

    def __init__(self, lines):
        self.lines = list(lines)
        self.clicks = []
        self.modified = []
        self.on_click = None

    def ocr(self, **kwargs):
        return list(self.lines)

    def wait(self, seconds):
        return None

    def chord(self, *args, **kwargs):
        return None

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))
        if self.on_click is not None:
            self.on_click(x, y)

    def modified_click(self, x, y, **kwargs):
        self.modified.append((x, y, kwargs))
        if self.on_click is not None:
            self.on_click(x, y)


class PickConstantsTests(unittest.TestCase):
    def test_rule_lists_match_nx(self) -> None:
        from nxoperator.pick import (PICK_BODY_RULES, PICK_CURVE_RULES,
                                     PICK_RULES)

        self.assertEqual(PICK_CURVE_RULES[0], "Single Curve")
        self.assertEqual(PICK_CURVE_RULES[-1], "Infer Curves")
        self.assertEqual(len(PICK_CURVE_RULES), 9)
        self.assertIn("Connected Curves", PICK_CURVE_RULES)
        self.assertEqual(PICK_BODY_RULES,
                         ("Single Body", "Feature Bodies", "Bodies in Group"))
        for name in PICK_CURVE_RULES + PICK_BODY_RULES:
            self.assertIn(name, PICK_RULES)

    def test_count_and_key(self) -> None:
        from nxoperator.pick import pick_count, pick_row_key

        self.assertEqual(pick_count("X Select Curve (3)"), 3)
        self.assertEqual(pick_count("Select Body to Delete ( 12 )"), 12)
        self.assertEqual(pick_count("Select Body"), -1)
        self.assertEqual(pick_row_key("X Select Curve (0)"), "xselectcurve(0)")
        self.assertEqual(pick_row_key("Select Body (1)"), "selectbody(1)")


class PickComponentTests(unittest.TestCase):
    def test_rows_are_filtered_by_prompt(self) -> None:
        from nxoperator.pick import PickComponent

        op = FakeOp([line("X Select Curve (0)", 10, 65),
                     line("Select Body (2)", 10, 140),
                     line("Select Curve (3)", 10, 200)])
        component = PickComponent(op, "Select Curve")
        rows = component.rows()
        self.assertEqual([row.text for row in rows],
                         ["X Select Curve (0)", "Select Curve (3)"])
        self.assertEqual(component.count(), 0)
        self.assertEqual(component.prompt(), "Select Curve")

    def test_select_at_updates_the_count(self) -> None:
        from nxoperator.pick import PickComponent

        op = FakeOp([line("Select Curve (0)", 10, 65)])
        component = PickComponent(op, "Select Curve")

        def click(x, y):
            if (x, y) == (900, 500):
                op.lines[0].text = "Select Curve (1)"

        op.on_click = click
        self.assertEqual(component.select_at(900, 500), 1)
        # activate clicks the row first, then the viewport point
        self.assertEqual(len(op.clicks), 2)

    def test_shift_click_is_a_deselect(self) -> None:
        from nxoperator.pick import PickComponent

        op = FakeOp([line("Select Curve (1)", 10, 65)])
        component = PickComponent(op, "Select Curve")

        def click(x, y):
            op.lines[0].text = "Select Curve (0)"

        op.on_click = click
        self.assertEqual(component.deselect_at(900, 500), 0)
        self.assertEqual(op.modified[0][2]["modifiers"], ("shift",))

    def test_clear_clicks_empty_viewport(self) -> None:
        from nxoperator.pick import PickComponent

        op = FakeOp([line("Select Body (1)", 10, 65)])
        component = PickComponent(op, "Select Body")

        def click(x, y):
            op.lines[0].text = "Select Body (0)"

        op.on_click = click
        self.assertEqual(component.clear(point=(400, 700)), 0)
        self.assertIn((400, 700), op.clicks)


class PickHudTests(unittest.TestCase):
    def test_current_rule_and_family(self) -> None:
        from nxoperator.pick import PickComponent, PickHud

        op = FakeOp([line("Single Body", 798, 222),
                     line("Select Body (1)", 1520, 65)])
        component = PickComponent(op, "Select Body")
        hud = PickHud(component)
        self.assertEqual(hud.current(), "Single Body")
        self.assertTrue(hud.visible())
        self.assertEqual(hud._family("Bodies in Group"),
                         ("Single Body", "Feature Bodies", "Bodies in Group"))

    def test_unknown_rule_is_rejected(self) -> None:
        from nxoperator.pick import PickComponent

        op = FakeOp([line("Infer Curves", 798, 222)])
        component = PickComponent(op, "Select Curve")
        with self.assertRaises(ValueError):
            component.set_rule("Tangent Planes")


if __name__ == "__main__":
    unittest.main()
