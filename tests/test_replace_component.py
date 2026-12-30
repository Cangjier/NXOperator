"""Offline tests for the NX 2606 Replace Component panel objects (work-3)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import replace_component as rc  # noqa: E402
from nxoperator.replace_component import (  # noqa: E402
    REPLACE_ALERTS,
    REPLACE_COMPONENT_TITLE,
    REPLACE_FOOTER_BUTTONS,
    REPLACE_LAYER_OPTIONS,
    REPLACE_NAME_OPTIONS,
    REPLACE_PART_NAME_TITLE,
    REPLACE_PROMPTS,
    REPLACE_REFERENCE_SET_OPTIONS,
    REPLACE_VIEW_STYLES,
    ComponentNameField,
    ComponentProperties,
    ComponentSelection,
    LoadedPartsList,
    PartNameDialog,
    ReplaceComponentDialog,
    ReplaceFooter,
    ReplaceSettings,
    ReplacementPart,
    UnloadedPartsList,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height


class _Win:
    def __init__(self, title=REPLACE_COMPONENT_TITLE, x=1230, y=0, w=322, h=824):
        self.title, self.process = title, "ugraf.exe"
        self.rect = _Rect(x, y, w, h)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=80, height=18):
        self.text, self.x, self.y = text, x, y
        self.width, self.height = width, height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _FakeOp:
    def __init__(self, lines, *, status=None, by_window=None):
        self.lines = list(lines)
        self.status = list(status or [])
        self.by_window = by_window or {}
        self.calls = []
        self.window = _Win()

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if window is not None and window.title in self.by_window:
            return list(self.by_window[window.title])
        if region is not None:
            return list(self.status)
        return list(self.lines)

    def focus(self):
        return self.window

    def find_window(self, title, exact=True, timeout=3.0):
        for win in _WINDOWS:
            if win.title.strip() == title:
                return win
        raise LookupError(title)

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def right_click(self, *args, **kwargs):
        self.calls.append(("right_click", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))

    def type_text(self, *args, **kwargs):
        self.calls.append(("type_text", args))

    def key(self, *args, **kwargs):
        self.calls.append(("key", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def invoke_search_command(self, *args, **kwargs):
        self.calls.append(("invoke_search_command", args))


_WINDOWS = []
_PATCHER = None


def setUpModule():
    global _PATCHER
    _PATCHER = mock.patch.object(rc, "windows", side_effect=lambda: list(_WINDOWS))
    _PATCHER.start()


def tearDownModule():
    if _PATCHER is not None:
        _PATCHER.stop()


def _panel_lines(selected=1, part=1):
    """OCR rows of the Replace Component panel (relative -> screen)."""
    ox = 1230

    def L(text, x, y, width=160):
        return _Line(text, ox + x, y, width=width)

    return [
        L("Replace Component", 40, 5, width=120),
        L("Component To Replace", 20, 32),
        L("Select Component (%d)" % selected, 25, 65),
        L("Replacement Part", 20, 106),
        L("Select Part (%d)" % part, 25, 140),
        L("Loaded Parts", 20, 172),
        L("Search", 20, 202),
        L("View Style", 20, 230),
        L("List", 180, 230, width=40),
        L("File Name", 20, 256),
        L("Description", 190, 256),
        L("nx_ac_base.prt", 25, 278),
        L("nx_ac_cap.prt", 25, 299),
        L("nx_ac_post.prt", 25, 320),
        L("Unloaded Parts", 20, 548),
        L("nx_rc_alt.prt", 25, 577),
        L("Browse", 20, 703),
        L("OK", 110, 792, width=30),
        L("Apply", 185, 792, width=40),
        L("Cancel", 260, 792, width=45),
    ]


class ConstantsTests(unittest.TestCase):
    def test_titles_and_entry(self):
        self.assertEqual(REPLACE_COMPONENT_TITLE, "Replace Component")
        self.assertEqual(REPLACE_PART_NAME_TITLE, "Part Name")
        self.assertIn("Assemblies", rc.REPLACE_COMPONENT_ENTRY)
        self.assertEqual(REPLACE_FOOTER_BUTTONS, ("OK", "Apply", "Cancel"))

    def test_option_sets(self):
        self.assertEqual(REPLACE_NAME_OPTIONS,
                         ("Maintain", "Original", "As Specified"))
        self.assertEqual(REPLACE_REFERENCE_SET_OPTIONS,
                         ("Maintain", "MODEL", "Entire Part", "Empty"))
        self.assertEqual(REPLACE_LAYER_OPTIONS,
                         ("Maintain", "Original", "Work", "As Specified"))
        self.assertEqual(REPLACE_VIEW_STYLES,
                         ("Medium", "Tile", "Small", "Extra Small", "List", "Show Shortcuts"))

    def test_prompts_and_alerts(self):
        self.assertEqual(REPLACE_PROMPTS["component"], "Select components to replace")
        self.assertEqual(REPLACE_PROMPTS["replacement"], "Select replacement part")
        self.assertEqual(REPLACE_ALERTS["version"],
                         "Replacement part is not a version of component to replace.")
        self.assertEqual(REPLACE_ALERTS["occurrences"] % 2,
                         "Component to replace is used at 2 places in current assembly")


class PanelObjectTests(unittest.TestCase):
    def _dialog(self, lines=None, status=None, title=REPLACE_COMPONENT_TITLE):
        win = _Win(title)
        _WINDOWS[:] = [win]
        op = _FakeOp(lines if lines is not None else _panel_lines(), status=status)
        return op, ReplaceComponentDialog(op, win)

    def test_construction_exposes_every_group(self):
        _, d = self._dialog()
        self.assertIsInstance(d.component_to_replace, ComponentSelection)
        self.assertIsInstance(d.replacement_part, ReplacementPart)
        self.assertIsInstance(d.loaded_parts, LoadedPartsList)
        self.assertIsInstance(d.unloaded_parts, UnloadedPartsList)
        self.assertIsInstance(d.settings, ReplaceSettings)
        self.assertIsInstance(d.settings.component_properties, ComponentProperties)
        self.assertIsInstance(d.settings.component_properties.component_name, ComponentNameField)
        self.assertIsInstance(d.footer, ReplaceFooter)
        self.assertTrue(d.exists())
        self.assertEqual(d.title(), REPLACE_COMPONENT_TITLE)

    def test_component_selection_count_and_clear(self):
        op, d = self._dialog(_panel_lines(selected=2))
        self.assertEqual(d.component_to_replace.count(), 2)
        d.component_to_replace.clear()
        self.assertTrue(any(c[0] == "click" for c in op.calls))

    def test_select_component_activates_row_then_clicks_viewport(self):
        op, d = self._dialog()
        # count stays 1; select_at must click the row first then the viewport
        self.assertEqual(d.select_component(850, 550), 1)
        clicks = [c[1] for c in op.calls if c[0] == "click"]
        self.assertGreaterEqual(len(clicks), 2)
        self.assertEqual(clicks[-1], (850, 550))

    def test_loaded_parts_rows_and_row_lookup(self):
        _, d = self._dialog()
        self.assertEqual(d.loaded_parts.rows(),
                         ["nx_ac_base.prt", "nx_ac_cap.prt", "nx_ac_post.prt"])
        self.assertTrue(d.loaded_parts.exists("nx_ac_cap.prt"))
        d.select_part("nx_ac_cap.prt")
        self.assertEqual(d.loaded_parts.rows()[1], "nx_ac_cap.prt")

    def test_unloaded_parts_rows_and_selection(self):
        op, d = self._dialog()
        self.assertEqual(d.unloaded_parts.rows(), ["nx_rc_alt.prt"])
        self.assertTrue(d.unloaded_parts.exists("nx_rc_alt.prt"))
        d.select_unloaded_part("nx_rc_alt.prt")
        self.assertTrue(any(c[0] == "click" for c in op.calls))

    def test_replacement_part_count_and_view_style_value(self):
        _, d = self._dialog()
        self.assertEqual(d.replacement_part.count(), 1)
        self.assertEqual(d.replacement_part.view_style.value(), "List")

    def test_settings_values_and_component_properties_initial_state(self):
        _, d = self._dialog()
        # Settings rows are not visible in the compact default panel.
        self.assertFalse(d.settings.expanded())
        self.assertEqual(d.settings.values(), {"expanded": False})
        self.assertFalse(d.settings.component_properties.expanded())
        self.assertEqual(d.settings.component_properties.values(), {"expanded": False})

    def test_component_properties_values_when_expanded(self):
        lines = _panel_lines() + [
            _Line("Name Option", 1230 + 20, 808),
            _Line("As Specified", 1230 + 180, 808, width=80),
            _Line("Component Name", 1230 + 20, 834),
            _Line("NX_AC_CAP", 1230 + 180, 834, width=80),
            _Line("Reference Set", 1230 + 20, 860),
            _Line("Maintain", 1230 + 180, 860, width=60),
            _Line("Layer Option", 1230 + 20, 888),
            _Line("Maintain", 1230 + 180, 888, width=60),
        ]
        _, d = self._dialog(lines)
        cp = d.settings.component_properties
        self.assertTrue(cp.expanded())
        vals = cp.values()
        self.assertEqual(vals["name_option"], "As Specified")
        self.assertEqual(vals["component_name"], "NX_AC_CAP")
        self.assertEqual(vals["reference_set"], "Maintain")
        self.assertEqual(vals["layer_option"], "Maintain")
        self.assertEqual(cp.name_option.value(), "As Specified")
        self.assertEqual(cp.reference_set.value(), "Maintain")
        self.assertEqual(cp.layer_option.value(), "Maintain")

    def test_component_name_field_set_uses_home_shift_end_delete(self):
        lines = _panel_lines() + [
            _Line("Name Option", 1230 + 20, 808),
            _Line("As Specified", 1230 + 180, 808, width=80),
            _Line("Component Name", 1230 + 20, 834),
            _Line("NX_AC_CAP", 1230 + 180, 834, width=80),
        ]
        op, d = self._dialog(lines)
        field = d.settings.component_properties.component_name
        self.assertEqual(field.value(), "NX_AC_CAP")
        field.set("CAP-01")
        chords = [c[1][0] for c in op.calls if c[0] == "chord"]
        self.assertEqual(chords[:3], ["home", "shift+end", "delete"])
        self.assertIn(("type_text", ("CAP-01",)), op.calls)

    def test_status_prompt_and_total(self):
        status = [
            _Line("Select components to replace", 84, 960, width=200),
            _Line("selected - total 2", 900, 960, width=120),
        ]
        _, d = self._dialog(status=status)
        self.assertEqual(d.prompt(), "Select components to replace")
        self.assertEqual(d.selection_total(), 2)
        self.assertIn("total 2", d.status())

    def test_status_replacement_prompt(self):
        status = [_Line("Select replacement part", 84, 960, width=150)]
        _, d = self._dialog(status=status)
        self.assertEqual(d.prompt(), "Select replacement part")
        self.assertIsNone(d.selection_total())

    def test_alert_text_reads_floating_alert_window(self):
        _, d = self._dialog()
        alert = _Win("Alert Dialog", 1534, 869, 298, 87)
        _WINDOWS[:] = [_Win(REPLACE_COMPONENT_TITLE), alert]
        d.op.by_window["Alert Dialog"] = [
            _Line("Alerts", 1540, 880),
            _Line("Replacement part is not a version", 1580, 915),
            _Line("of component to replace.", 1580, 930),
        ]
        self.assertIn("not a version", d.alert_text() or "")
        self.assertIn("component to replace", d.alert_text() or "")

    def test_open_reuses_existing_panel(self):
        win = _Win(REPLACE_COMPONENT_TITLE)
        _WINDOWS[:] = [win]
        op = _FakeOp(_panel_lines())
        d = ReplaceComponentDialog.open(op)
        self.assertIs(d.window, win)
        self.assertFalse(any(c[0] == "chord" for c in op.calls))


class PartNameDialogTests(unittest.TestCase):
    def test_set_filename_and_ok(self):
        win = _Win(REPLACE_COMPONENT_TITLE)
        pn = _Win("Part Name", 584, 171, 916, 513)
        _WINDOWS[:] = [win, pn]
        op = _FakeOp(_panel_lines())
        op.by_window["Part Name"] = [
            _Line("Part Name", 584 + 40, 171 + 8),
            _Line("文件名(N):", 584 + 150, 171 + 443),
            _Line("Part Files (*.prt)", 584 + 730, 171 + 443),
            _Line("OK", 584 + 730, 171 + 468, width=30),
            _Line("Cancel", 584 + 830, 171 + 468, width=40),
        ]
        d = ReplaceComponentDialog(op, win)
        dialog = PartNameDialog(d, pn)
        self.assertTrue(dialog.exists())
        self.assertIn("文件名", dialog._filename_line().text)
        dialog.set_filename(r"C:\fixture\nx_rc_alt.prt")
        self.assertIn(("type_text", (r"C:\fixture\nx_rc_alt.prt",)), op.calls)
        dialog.ok()
        self.assertTrue(any(c[0] == "click" for c in op.calls))


class OperatorSurfaceTests(unittest.TestCase):
    def test_nxoperator_exposes_open_replace_component(self):
        from nxoperator.operator import NXOperator
        self.assertTrue(callable(getattr(NXOperator, "open_replace_component", None)))

    def test_package_exports_replace_component_objects(self):
        import nxoperator
        for name in ("ReplaceComponentDialog", "ReplaceSettings", "PartNameDialog",
                     "REPLACE_COMPONENT_TITLE", "REPLACE_VIEW_STYLES"):
            self.assertIn(name, nxoperator.__all__)
            self.assertTrue(hasattr(nxoperator, name))


if __name__ == "__main__":
    unittest.main()
