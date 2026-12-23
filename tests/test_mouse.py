from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FakeOperator:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def move(self, x, y):
        self.calls.append(("move", x, y))
        return (x, y)

    def wait(self, seconds):
        # Waiting is not a pointer action; tests inspect pointer calls only.
        return None

    def click(self, x, y, *, button="left", count=1):
        self.calls.append(("click", x, y, button, count))

    def modified_click(self, x, y, modifiers=("shift",), *, button="left"):
        self.calls.append(("modified_click", x, y, tuple(modifiers), button))

    def drag(self, x1, y1, x2, y2, *, button="left", steps=20,
             duration=0.35, modifiers=()):
        self.calls.append(("drag", x1, y1, x2, y2, button, steps, duration,
                           tuple(modifiers)))

    def chord_drag(self, x1, y1, x2, y2, *, buttons=("middle", "right"),
                   steps=20, duration=0.35, modifiers=()):
        self.calls.append(("chord_drag", x1, y1, x2, y2, tuple(buttons),
                           steps, duration, tuple(modifiers)))

    def scroll(self, notches, *, at=None, modifiers=()):
        self.calls.append(("scroll", notches, at, tuple(modifiers)))


class MouseCatalogueTests(unittest.TestCase):
    def test_catalogue_names_are_unique_and_cover_every_module(self) -> None:
        from nxoperator import ALL_MODULES, NX_MOUSE_ACTIONS, ViewportMouse

        names = [action.name for action in NX_MOUSE_ACTIONS]
        self.assertEqual(len(names), len(set(names)))
        mouse = ViewportMouse(FakeOperator())
        for module in ALL_MODULES:
            self.assertTrue(mouse.actions_for(module), module)
        self.assertTrue(all(action.evidence for action in NX_MOUSE_ACTIONS))

    def test_nx_2606_chords(self) -> None:
        from nxoperator import ViewportMouse

        mouse = ViewportMouse(FakeOperator())
        self.assertEqual(mouse.find("rotate").chord, "MB2")
        self.assertEqual(mouse.find("pan").chord, "Shift + MB2")
        self.assertEqual(mouse.find("zoom_drag").chord, "Ctrl + MB2")
        self.assertEqual(mouse.find("box_select").chord, "MB1")
        self.assertEqual(mouse.find("context_view").chord, "MB3")
        self.assertEqual(mouse.find("zoom").chord, "Wheel")
        self.assertEqual(mouse.find("pan_chord").chord, "MB2 + MB3")
        self.assertEqual(mouse.find("zoom_chord").chord, "MB1 + MB2")
        with self.assertRaises(LookupError):
            mouse.find("rotate-with-left-button")

    def test_module_filter(self) -> None:
        from nxoperator import ViewportMouse

        mouse = ViewportMouse(FakeOperator())
        sketch = {action.name for action in mouse.actions_for("Sketch")}
        self.assertIn("sketch_move_entity", sketch)
        self.assertIn("rotate", sketch)
        self.assertNotIn("pmi_move", sketch)
        drafting = {action.name for action in mouse.actions_for("Drafting")}
        self.assertIn("drafting_pan", drafting)
        self.assertNotIn("rotate", drafting)


class MouseCallTests(unittest.TestCase):
    def setUp(self) -> None:
        from nxoperator import ViewportMouse

        self.op = FakeOperator()
        self.mouse = ViewportMouse(self.op)

    def test_selection_operations(self) -> None:
        self.mouse.select(10, 20)
        self.mouse.add_select(30, 40)
        self.mouse.toggle_select(50, 60)
        self.mouse.box_select(1, 2, 3, 4)
        self.assertEqual(self.op.calls[0], ("click", 10, 20, "left", 1))
        self.assertEqual(self.op.calls[1],
                         ("modified_click", 30, 40, ("ctrl",), "left"))
        self.assertEqual(self.op.calls[2],
                         ("modified_click", 50, 60, ("shift",), "left"))
        self.assertEqual(self.op.calls[3][:6],
                         ("drag", 1, 2, 3, 4, "left"))
        self.assertEqual(self.op.calls[3][8], ())

    def test_context_and_edit(self) -> None:
        self.mouse.context_menu(70, 80)
        self.mouse.edit(90, 100)
        self.assertEqual(self.op.calls[0], ("click", 70, 80, "right", 1))
        self.assertEqual(self.op.calls[1], ("click", 90, 100, "left", 2))

    def test_navigation_operations(self) -> None:
        self.mouse.rotate(100, 200, dx=10, dy=20)
        self.mouse.pan(100, 200, dx=10, dy=20)
        self.mouse.zoom_drag(100, 200, dx=10, dy=20)
        self.mouse.zoom(3, at=(5, 6))
        self.mouse.pan_chord(100, 200, dx=10, dy=20)
        self.mouse.zoom_chord(100, 200, dx=10, dy=20)
        self.assertEqual(self.op.calls[0][:6],
                         ("drag", 100, 200, 110, 220, "middle"))
        self.assertEqual(self.op.calls[1][8], ("shift",))
        self.assertEqual(self.op.calls[2][8], ("ctrl",))
        self.assertEqual(self.op.calls[3], ("scroll", 3, (5, 6), ()))
        self.assertEqual(self.op.calls[4][5], ("middle", "right"))
        self.assertEqual(self.op.calls[5][5], ("left", "middle"))

    def test_perform_uses_catalogue_gesture(self) -> None:
        action = self.mouse.perform("rotate", 900, 500, dx=150, dy=60)
        self.assertEqual(action.name, "rotate")
        self.assertEqual(self.op.calls[0][:6],
                         ("drag", 900, 500, 1050, 560, "middle"))
        self.mouse.perform("zoom", 900, 500, notches=3)
        self.assertEqual(self.op.calls[-1], ("scroll", 3, (900, 500), ()))


class MousePropertyTests(unittest.TestCase):
    def test_operator_exposes_cached_mouse_object(self) -> None:
        from nxoperator import NXOperator, ViewportMouse

        op = NXOperator("Designcenter")
        self.assertIsInstance(op.mouse, ViewportMouse)
        self.assertIs(op.mouse, op.mouse)
        self.assertIs(op.mouse.operator, op)


if __name__ == "__main__":
    unittest.main()
