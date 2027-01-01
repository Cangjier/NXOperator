"""Offline tests for the NX 2606 assembly viewport click objects (nx-must #1108)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator.assembly_viewport import (  # noqa: E402
    ASSEMBLY_VIEWPORT_ACTIONS,
    ASSEMBLY_VIEWPORT_SCOPES,
    AssemblyViewport,
    PartContext,
    SelectionScope,
    parse_part_tab,
)


class Line:
    def __init__(self, text, x=0, y=0, width=100, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return self.x + self.width // 2, self.y + self.height // 2


class FakeOp:
    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls = []
        self.ocr_calls = 0

    def move(self, x, y):
        self.calls.append(("move", x, y))
        return x, y

    def click(self, x, y, button="left"):
        self.calls.append(("click", x, y, button))

    def double_click(self, x, y):
        self.calls.append(("double_click", x, y))

    def modified_click(self, x, y, modifiers=("shift",), button="left"):
        self.calls.append(("modified_click", x, y, tuple(modifiers), button))

    def wait(self, seconds):
        self.calls.append(("wait", round(float(seconds), 3)))

    def ocr(self, full_screen=False):
        if self.responses:
            index = min(self.ocr_calls, len(self.responses) - 1)
            self.ocr_calls += 1
            return self.responses[index]
        return []


class PartContextTests(unittest.TestCase):
    def test_plain_part_tab(self):
        ctx = parse_part_tab("asm_click_manual.prt ×")
        self.assertEqual(ctx, PartContext("asm_click_manual.prt", "asm_click_manual.prt", False))

    def test_in_assembly_tab(self):
        ctx = parse_part_tab("asm_click_base.prt in Assembly asm_click_manual.prt X")
        self.assertEqual(ctx, PartContext("asm_click_base.prt", "asm_click_manual.prt", True))
        self.assertEqual(str(ctx), "asm_click_base.prt in Assembly asm_click_manual.prt")

    def test_displayed_part_is_assembly(self):
        ctx = parse_part_tab("asm_click_cap.prt in Assembly asm_click_manual.prt")
        self.assertTrue(ctx.in_assembly)
        self.assertEqual(ctx.work_part, "asm_click_cap.prt")

    def test_non_part_tab_is_none(self):
        self.assertIsNone(parse_part_tab("Discovery Center"))
        self.assertIsNone(parse_part_tab("Menu"))

    def test_to_dict(self):
        ctx = parse_part_tab("a.prt in Assembly b.prt")
        self.assertEqual(ctx.to_dict(), {"work_part": "a.prt", "displayed_part": "b.prt", "in_assembly": True})


class ScopeTests(unittest.TestCase):
    def test_three_scopes(self):
        self.assertEqual(
            ASSEMBLY_VIEWPORT_SCOPES,
            ("Entire Assembly", "Within Work Part and Components", "Within Work Part Only"),
        )
        self.assertEqual(len(SelectionScope), 3)

    def test_coerce_aliases(self):
        self.assertIs(SelectionScope.coerce("entire assembly"), SelectionScope.ENTIRE_ASSEMBLY)
        self.assertIs(SelectionScope.coerce("Within Work Part Only"), SelectionScope.WITHIN_WORK_PART_ONLY)
        with self.assertRaises(ValueError):
            SelectionScope.coerce("bogus")

    def test_selection_scope_reads_combo_line(self):
        op = FakeOp([[
            Line("Menu", 8, 160),
            Line("Entire Assembly", 274, 161, 80, 20),
            Line("asm_click_manual.prt in Assembly asm_click_manual.prt", 511, 185, 340, 20),
        ]])
        viewport = AssemblyViewport(op)
        self.assertIs(viewport.selection_scope(), SelectionScope.ENTIRE_ASSEMBLY)

    def test_set_selection_scope_clicks_option(self):
        op = FakeOp([
            [Line("Entire Assembly", 274, 161, 80, 20)],
            [
                Line("Entire Assembly", 290, 194, 110, 18),
                Line("Within Work Part and Components", 320, 215, 220, 18),
                Line("Within Work Part Only", 300, 237, 160, 18),
            ],
        ])
        viewport = AssemblyViewport(op)
        chosen = viewport.set_selection_scope(SelectionScope.WITHIN_WORK_PART_ONLY)
        self.assertIs(chosen, SelectionScope.WITHIN_WORK_PART_ONLY)
        clicks = [call for call in op.calls if call[0] == "click"]
        self.assertEqual(clicks[0], ("click", 314, 171, "left"))
        self.assertEqual(clicks[-1], ("click", 380, 246, "left"))


class CatalogueTests(unittest.TestCase):
    def test_catalogue_names(self):
        names = [action.name for action in ASSEMBLY_VIEWPORT_ACTIONS]
        self.assertEqual(len(names), 12)
        self.assertEqual(len(set(names)), 12)
        for expected in (
            "hover_component", "click_component", "click_nested_component",
            "click_nested_subassembly_scope", "click_empty", "shift_click_component",
            "ctrl_click_component", "double_click_component", "click_workpart_geometry",
            "click_other_component_in_workpart",
            "double_click_other_component_in_workpart", "double_click_workpart_geometry",
        ):
            self.assertIn(expected, names)

    def test_find_and_chord(self):
        viewport = AssemblyViewport(FakeOp())
        self.assertEqual(viewport.find("shift_click_component").chord, "Shift + click")
        self.assertEqual(viewport.find("double_click_component").chord, "double-click")
        with self.assertRaises(LookupError):
            viewport.find("nope")

    def test_actions_for_workpart_state(self):
        viewport = AssemblyViewport(FakeOp())
        names = [a.name for a in viewport.actions_for(work_part_state="component")]
        self.assertEqual(names, [
            "click_workpart_geometry", "click_other_component_in_workpart",
            "double_click_other_component_in_workpart", "double_click_workpart_geometry",
        ])
        scope_names = [a.name for a in viewport.actions_for(selection_scope="Entire Assembly")]
        self.assertIn("click_nested_component", scope_names)
        self.assertNotIn("click_nested_subassembly_scope", scope_names)
        other = [a.name for a in viewport.actions_for(selection_scope="Within Work Part Only")]
        self.assertIn("click_nested_subassembly_scope", other)

    def test_perform_dispatch(self):
        op = FakeOp()
        viewport = AssemblyViewport(op)
        viewport.perform("hover_component", 10, 20)
        viewport.perform("click_component", 11, 21)
        viewport.perform("shift_click_component", 12, 22)
        viewport.perform("ctrl_click_component", 13, 23)
        viewport.perform("double_click_component", 14, 24)
        kinds = [call[0] for call in op.calls if call[0] != "wait"]
        self.assertEqual(kinds, ["move", "click", "modified_click", "modified_click", "double_click"])
        modified = [call for call in op.calls if call[0] == "modified_click"]
        self.assertEqual(modified[0][3], ("shift",))
        self.assertEqual(modified[1][3], ("ctrl",))

    def test_high_level_aliases(self):
        op = FakeOp()
        viewport = AssemblyViewport(op)
        viewport.select(1, 2)
        viewport.clear_selection(3, 4)
        viewport.deselect(5, 6)
        viewport.make_work_part(7, 8)
        viewport.edit_feature(9, 10)
        kinds = [call[0] for call in op.calls if call[0] != "wait"]
        self.assertEqual(kinds, ["click", "click", "modified_click", "double_click", "double_click"])

    def test_part_tabs_and_current_context(self):
        lines = [
            Line("Discovery Center", 369, 185, 120, 20),
            Line("asm_click_manual.prt ×", 511, 185, 180, 20),
            Line("asm_click_base.prt in Assembly asm_click_manual.prt X", 700, 185, 347, 20),
            Line("other text", 100, 300, 100, 20),
        ]
        viewport = AssemblyViewport(FakeOp([lines]))
        tabs = viewport.part_tabs()
        self.assertEqual(len(tabs), 2)
        current = viewport.current_part_context()
        self.assertEqual(current.work_part, "asm_click_base.prt")
        self.assertTrue(current.in_assembly)

    def test_action_to_dict(self):
        data = AssemblyViewport(FakeOp()).find("click_nested_component").to_dict()
        self.assertEqual(data["selection_scope"], "Entire Assembly")
        self.assertEqual(data["gesture"], "click")
        self.assertTrue(data["evidence"])


if __name__ == "__main__":
    unittest.main()
