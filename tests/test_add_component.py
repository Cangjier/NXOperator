"""Offline tests for the NX 2606 Add Component panel object (no NX instance)."""

from __future__ import annotations

import unittest

from nxoperator.add_component import (
    ADD_COMPONENT_ANCHORS,
    ADD_COMPONENT_CYCLE_COUNT,
    ADD_COMPONENT_LAYER_OPTIONS,
    ADD_COMPONENT_LOCATIONS,
    ADD_COMPONENT_REFERENCE_SETS,
    ADD_COMPONENT_VIEW_STYLES,
    AddComponentPanel,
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
    rect = _Rect(579, 0, 322, 1026)

    def pixel(self, x, y):
        return (255, 255, 255)


PANEL_LINES = [
    _Line("Add Component", 603, 3, 120, 20),
    _Line("Select Part (0)", 593, 65, 103, 19),
    _Line("Loaded Parts", 617, 100, 94, 15),
    _Line("Search", 600, 127, 45, 19),
    _Line("View Style", 600, 155, 63, 18),
    _Line("List", 759, 154, 28, 18),
    _Line("File Name", 608, 183, 64, 17),
    _Line("Description", 758, 182, 72, 19),
    _Line("nx_ac_base.prt", 621, 204, 90, 16),
    _Line("nx_ac_cap.prt", 621, 225, 83, 15),
    _Line("nx_ac_post.prt", 621, 245, 88, 16),
    _Line("Open", 590, 474, 40, 20),
    _Line("Keep Selected", 607, 505, 90, 16),
    _Line("Count", 591, 528, 41, 17),
    _Line("1", 852, 527, 12, 18),
    _Line("Location", 606, 564, 62, 15),
    _Line("Component Anchor", 592, 595, 117, 16),
    _Line("Absolute", 750, 594, 57, 17),
    _Line("Assembly Location", 592, 622, 113, 16),
    _Line("WCS", 750, 621, 33, 16),
    _Line("Cycle Orientation", 592, 652, 103, 16),
    _Line("Placement", 606, 692, 74, 15),
    _Line("Specify Orientation", 593, 726, 113, 16),
    _Line("Move Handles Only", 607, 754, 121, 18),
    _Line("Settings", 605, 787, 60, 19),
    _Line("Interaction Options", 617, 822, 136, 16),
    _Line("Scatter Components", 618, 850, 123, 17),
    _Line("Preview", 617, 872, 51, 18),
    _Line("Preview Window", 618, 896, 101, 17),
    _Line("Component Name", 592, 921, 111, 16),
    _Line("NX_AC_BASE", 751, 921, 78, 15),
    _Line("Reference Set", 592, 947, 84, 15),
    _Line('Model ("MODEL")', 751, 947, 108, 15),
    _Line("Layer Option", 592, 973, 80, 18),
    _Line("Original", 750, 972, 53, 20),
    _Line("OK", 692, 1000, 27, 19),
    _Line("Apply", 758, 1000, 41, 23),
    _Line("Cancel", 829, 1000, 45, 19),
]


class _FakeOp:
    def __init__(self):
        self.target = _Window("Designcenter Modeling",
                              _Rect(-8, -8, 1848, 994))
        self.panel = _Window("Add Component", _Rect(579, 0, 322, 1026))
        self.clicks = []
        self.double_clicks = []
        self.chords = []
        self.typed = []
        self.waits = 0
        self.lines = list(PANEL_LINES)

    def ocr(self, region=None, window=None, full_screen=False, **kwargs):
        return self.lines

    def find_window(self, title, timeout=0.0, exact=False):
        if title == "Add Component":
            return self.panel
        raise LookupError(title)

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def modified_click(self, x, y, modifiers=("ctrl",), **kwargs):
        self.clicks.append((x, y))

    def double_click(self, x, y):
        self.double_clicks.append((x, y))

    def move(self, x, y):
        self.clicks.append((x, y))

    def wait(self, seconds):
        self.waits += 1

    def chord(self, keys, **kwargs):
        self.chords.append(keys)

    def type_text(self, text, **kwargs):
        self.typed.append(text)

    def focus(self):
        return self.target

    def screenshot(self, **kwargs):
        return _Shot()


class AddComponentTests(unittest.TestCase):
    def test_open_is_exposed_on_operator(self):
        from nxoperator import NXOperator

        self.assertTrue(callable(getattr(NXOperator,
                                         "open_add_component_dialog", None)))

    def test_observed_option_lists(self):
        self.assertEqual(ADD_COMPONENT_LOCATIONS,
                         ("Snap", "Absolute - Work Part",
                          "Absolute - Displayed Part", "WCS"))
        self.assertEqual(ADD_COMPONENT_ANCHORS, ("Absolute",))
        self.assertEqual(ADD_COMPONENT_VIEW_STYLES,
                         ("List", "Tile", "Medium", "Small", "Extra Small",
                          "Show Shortcuts"))
        self.assertEqual(ADD_COMPONENT_REFERENCE_SETS,
                         ("Model", "Entire Part", "Empty"))
        self.assertEqual(ADD_COMPONENT_LAYER_OPTIONS,
                         ("Original", "Work", "As Specified"))
        self.assertEqual(ADD_COMPONENT_CYCLE_COUNT, 4)

    def test_panel_parses_fields_and_choices(self):
        op = _FakeOp()
        panel = AddComponentPanel(op, op.panel)
        self.assertEqual(panel.select_part_row.count(), 0)
        self.assertEqual(panel.loaded_parts.rows(),
                         ["nx_ac_base.prt", "nx_ac_cap.prt", "nx_ac_post.prt"])
        self.assertEqual(panel.count.value(), 1.0)
        self.assertEqual(panel.component_name.value(), "NX_AC_BASE")
        self.assertEqual(panel.assembly_location.mode(), "WCS")
        self.assertEqual(panel.component_anchor.mode(), "Absolute")
        self.assertEqual(panel.reference_set.mode(), "Model")
        self.assertEqual(panel.layer_option.mode(), "Original")
        self.assertTrue(panel.loaded_parts.expanded())
        self.assertTrue(panel.settings.expanded())

    def test_select_part_clicks_the_loaded_row(self):
        op = _FakeOp()
        panel = AddComponentPanel(op, op.panel)
        panel.select_part("nx_ac_cap.prt")
        self.assertIn((621 + 41, 225 + 7), [(int(x), int(y))
                                            for x, y in op.clicks])

    def test_select_parts_ctrl_adds_the_next_rows(self):
        op = _FakeOp()
        panel = AddComponentPanel(op, op.panel)
        panel.select_parts(["nx_ac_base.prt", "nx_ac_post.prt"])
        self.assertEqual(len(op.clicks), 2)

    def test_search_types_into_the_search_box(self):
        op = _FakeOp()
        panel = AddComponentPanel(op, op.panel)
        panel.set_search("post")
        self.assertEqual(op.double_clicks, [(700, 127 + 9)])
        self.assertEqual(op.chords[:3], ["home", "shift+end", "delete"])
        self.assertEqual(op.typed, ["post"])

    def test_component_name_uses_the_edit_field(self):
        op = _FakeOp()
        panel = AddComponentPanel(op, op.panel)
        panel.set_name("POST-A")
        self.assertEqual(op.double_clicks, [(751 + 39, 921 + 7)])
        self.assertEqual(op.typed, ["POST-A"])

    def test_keep_selected_checkbox_toggle_point(self):
        op = _FakeOp()
        panel = AddComponentPanel(op, op.panel)
        self.assertFalse(panel.keep_selected.checked())
        panel.keep_selected.toggle()
        self.assertIn((607 - 14, 505 + 8), op.clicks)

    def test_footer_ok_answers_the_fix_prompt(self):
        from nxoperator import add_component as module

        op = _FakeOp()
        seen = {}
        original = module.answer_fix_constraint

        def fake_answer(target_op, yes=True, timeout=3.0):
            seen["yes"] = yes
            return True

        module.answer_fix_constraint = fake_answer
        try:
            panel = AddComponentPanel(op, op.panel)
            prompted = panel.footer.ok()
        finally:
            module.answer_fix_constraint = original
        self.assertTrue(prompted)
        self.assertTrue(seen["yes"])
        self.assertIn((692 + 13, 1000 + 9), op.clicks)

    def test_assembly_location_choice_is_case_tolerant(self):
        from nxoperator.trim import _canonical

        self.assertEqual(_canonical("wCS", ADD_COMPONENT_LOCATIONS), "WCS")


if __name__ == "__main__":
    unittest.main()
