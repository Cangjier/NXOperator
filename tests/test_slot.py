"""Offline tests for the NX 2606 Slot (Legacy) dialog objects (work-3)."""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nxoperator import slot as slot_mod  # noqa: E402
from nxoperator.slot import (  # noqa: E402
    SLOT_ENTRY,
    SLOT_ERRORS,
    SLOT_FIELDS,
    SLOT_FOOTER_BUTTONS,
    SLOT_METHOD_IDENTIFY,
    SLOT_METHOD_PROMPTS,
    SLOT_METHOD_WINDOWS,
    SLOT_PLACEMENT_ROWS,
    SLOT_POSITIONING_ICONS,
    SLOT_POSITIONING_METHODS,
    SLOT_REFERENCE_PROMPTS,
    SLOT_REFERENCE_TYPES,
    SLOT_STATUS,
    SLOT_THROUGH_FIELDS,
    SLOT_TITLE,
    SLOT_TITLES,
    SLOT_TYPES,
    SLOT_UNDERSPECIFIED,
    SLOT_WINDOW_TITLES,
    SlotDialog,
    SlotFooter,
    SlotMethod,
    SlotName,
    SlotParameters,
    SlotPlacement,
    SlotPositioning,
    SlotReference,
    SlotSelectObject,
    SlotTypeChooser,
    _fields_for,
    _match_type,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    def __init__(self, title="Slot"):
        self.title = title
        self.process = "ugraf.exe"
        self.rect = _Rect(1230, 0, 322, 193)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=80, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)


class _FakeOp:
    def __init__(self, lines, *, status=None):
        self.lines = list(lines)
        self.status = list(status or [])
        self.calls = []
        self.window = _Win()

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        if region is not None:
            return list(self.status)
        return list(self.lines)

    def focus(self):
        return self.window

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))

    def type_text(self, *args, **kwargs):
        self.calls.append(("type_text", args))

    def key(self, *args, **kwargs):
        self.calls.append(("key", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))


_WINDOWS = []
_PATCHER = None


def setUpModule():
    global _PATCHER
    _PATCHER = mock.patch.object(slot_mod, "windows",
                                 side_effect=lambda: list(_WINDOWS))
    _PATCHER.start()


def tearDownModule():
    if _PATCHER is not None:
        _PATCHER.stop()


def _dialog(title, lines, status=None):
    win = _Win(title)
    _WINDOWS[:] = [win]
    op = _FakeOp(lines, status=status)
    dialog = SlotDialog(op, win)
    return op, dialog


class SlotConstantsTests(unittest.TestCase):
    def test_entry_and_types(self):
        self.assertEqual(SLOT_TITLE, "Slot")
        self.assertIn("Slot (Legacy)", SLOT_ENTRY)
        self.assertEqual(SLOT_TYPES, ("Rectangular", "Ball-End", "U-Slot",
                                      "T-Slot", "Dove-Tail"))

    def test_window_titles(self):
        self.assertEqual(SLOT_WINDOW_TITLES["Rectangular"], "Rectangular Slot")
        self.assertEqual(SLOT_WINDOW_TITLES["Ball-End"], "Ball Slot")
        self.assertEqual(SLOT_WINDOW_TITLES["U-Slot"], "U Slot")
        self.assertEqual(SLOT_WINDOW_TITLES["T-Slot"], "T Slot")
        self.assertEqual(SLOT_WINDOW_TITLES["Dove-Tail"], "Dove Tail Slot")
        for title in ("Slot", "Positioning", "Horizontal Reference",
                      "Vertical Reference", "Select Object",
                      "Identify Solid Face"):
            self.assertIn(title, SLOT_TITLES)

    def test_fields_per_type(self):
        self.assertEqual(SLOT_FIELDS["Rectangular"], ("Length", "Width", "Depth"))
        self.assertEqual(SLOT_FIELDS["Ball-End"],
                         ("Ball Diameter", "Depth", "Length"))
        self.assertEqual(SLOT_FIELDS["U-Slot"],
                         ("Width", "Depth", "Corner Radius", "Length"))
        self.assertEqual(SLOT_FIELDS["T-Slot"],
                         ("Top Width", "Top Depth", "Bottom Width",
                          "Bottom Depth", "Length"))
        self.assertEqual(SLOT_FIELDS["Dove-Tail"],
                         ("Width", "Depth", "Angle", "Length"))

    def test_through_variant_omits_length(self):
        self.assertEqual(SLOT_THROUGH_FIELDS["Rectangular"], ("Width", "Depth"))
        self.assertEqual(_fields_for("Rectangular", False),
                         ("Length", "Width", "Depth"))
        self.assertEqual(_fields_for("Rectangular", True), ("Width", "Depth"))
        for name in SLOT_TYPES:
            self.assertNotIn("Length", _fields_for(name, True))

    def test_positioning_methods_and_icons(self):
        self.assertEqual(
            SLOT_POSITIONING_METHODS,
            ("Horizontal", "Vertical", "Parallel", "Perpendicular",
             "Parallel at Distance", "Angular", "Point onto Point",
             "Point onto Line", "Line onto Line"),
        )
        self.assertEqual(tuple(SLOT_POSITIONING_ICONS),
                         SLOT_POSITIONING_METHODS)
        for name in SLOT_POSITIONING_METHODS:
            self.assertEqual(SLOT_METHOD_WINDOWS[name], name)

    def test_method_prompts(self):
        self.assertEqual(SLOT_METHOD_PROMPTS["Horizontal"], "Select target object")
        self.assertEqual(SLOT_METHOD_PROMPTS["Vertical"], "Select target object")
        self.assertEqual(SLOT_METHOD_PROMPTS["Parallel"], "Select target object")
        self.assertEqual(SLOT_METHOD_PROMPTS["Point onto Point"],
                         "Select target object")
        for name in ("Perpendicular", "Parallel at Distance", "Angular",
                     "Point onto Line", "Line onto Line"):
            self.assertEqual(SLOT_METHOD_PROMPTS[name],
                             "Select target edge/datum")
        self.assertEqual(SLOT_METHOD_IDENTIFY,
                         ("Horizontal", "Vertical", "Parallel",
                          "Point onto Point"))

    def test_reference_rows_and_prompts(self):
        self.assertEqual(SLOT_REFERENCE_TYPES,
                         ("End Point", "Solid Face", "Datum Axis",
                          "Datum Plane", "Vertical Reference",
                          "Horizontal Reference"))
        self.assertEqual(SLOT_REFERENCE_PROMPTS["End Point"], "Select end point")
        self.assertEqual(SLOT_REFERENCE_PROMPTS["Solid Face"], "Select solid face")
        self.assertEqual(SLOT_REFERENCE_PROMPTS["Datum Axis"], "Select Datum Axis")
        self.assertEqual(SLOT_REFERENCE_PROMPTS["Datum Plane"], "Select Datum Plane")
        self.assertEqual(SLOT_PLACEMENT_ROWS, ("Solid Face", "Datum Plane"))

    def test_status_and_messages(self):
        self.assertEqual(SLOT_STATUS["type"], "Choose Slot type")
        self.assertEqual(SLOT_STATUS["placement"], "Select planar placement face")
        self.assertEqual(SLOT_STATUS["through_start"],
                         "Select starting through face")
        self.assertEqual(SLOT_STATUS["through_end"], "Select ending through face")
        self.assertEqual(SLOT_STATUS["parameters"], "Enter Slot parameters")
        self.assertEqual(SLOT_STATUS["positioning"], "Choose Positioning method")
        self.assertEqual(SLOT_UNDERSPECIFIED, "Feature position is underspecified")
        self.assertIn("Placement Face Must Be Planar", SLOT_ERRORS)
        self.assertIn("Selected face parallel with horizontal direction",
                      SLOT_ERRORS)
        self.assertEqual(SLOT_FOOTER_BUTTONS, ("OK", "Back", "Cancel"))


class SlotOcrMappingTests(unittest.TestCase):
    def test_type_matching_tolerates_radio_ocr_artifacts(self):
        self.assertEqual(_match_type("Rectangular"), "Rectangular")
        self.assertEqual(_match_type("Ball-End"), "Ball-End")
        self.assertEqual(_match_type("OU-Slot"), "U-Slot")
        self.assertEqual(_match_type("Ou-Slot"), "U-Slot")
        self.assertEqual(_match_type("OT-Slot"), "T-Slot")
        self.assertEqual(_match_type("O Dove-Tail"), "Dove-Tail")
        self.assertEqual(_match_type("Dove-Tail"), "Dove-Tail")
        self.assertIsNone(_match_type("Through Slot"))
        self.assertIsNone(_match_type("Slot"))


class SlotDialogTests(unittest.TestCase):
    def test_type_chooser_stage(self):
        lines = [
            _Line("Slot", 1271, 12),
            _Line("Rectangular", 1296, 46),
            _Line("Ball-End", 1287, 68),
            _Line("OU-Slot", 1272, 91),
            _Line("OT-Slot", 1271, 114),
            _Line("O Dove-Tail", 1254, 137),
            _Line("Through Slot", 1295, 169),
            _Line("OK", 1356, 204),
            _Line("Back", 1429, 204),
            _Line("Cancel", 1501, 205),
        ]
        _, dlg = _dialog("Slot", lines)
        self.assertEqual(dlg.stage(), "type")
        chooser = dlg.chooser()
        self.assertEqual(chooser.items, list(SLOT_TYPES))

    def test_placement_stage(self):
        lines = [
            _Line("Rectangular Slot", 1315, 13),
            _Line("Name", 1257, 42),
            _Line("Solid Face", 1391, 96),
            _Line("Datum Plane", 1392, 128),
            _Line("OK", 1356, 169),
            _Line("Back", 1429, 168),
            _Line("Cancel", 1502, 169),
        ]
        _, dlg = _dialog("Rectangular Slot", lines)
        self.assertEqual(dlg.stage(), "placement")
        self.assertEqual(dlg.type(), "Rectangular")

    def test_parameters_stage_and_values(self):
        lines = [
            _Line("Rectangular Slot", 1315, 12),
            _Line("Length", 1259, 45),
            _Line("40", 1413, 44),
            _Line("mm", 1497, 46),
            _Line("Width", 1257, 70),
            _Line("14", 1417, 70),
            _Line("mm", 1498, 73),
            _Line("Depth", 1257, 99),
            _Line("10", 1417, 97),
            _Line("mm", 1498, 100),
            _Line("OK", 1356, 135),
            _Line("Back", 1429, 135),
            _Line("Cancel", 1502, 135),
        ]
        _, dlg = _dialog("Rectangular Slot", lines)
        self.assertEqual(dlg.stage(), "parameters")
        p = dlg.parameters()
        self.assertEqual(p.values(), {"Length": 40.0, "Width": 14.0,
                                      "Depth": 10.0})
        self.assertEqual(p.labels(), ["Length", "Width", "Depth"])
        self.assertEqual(p.field("Ball Diameter").label, "Ball Diameter")

    def test_through_slot_parameters_have_no_length(self):
        lines = [
            _Line("Rectangular Slot", 1315, 13),
            _Line("Width", 1257, 44),
            _Line("20", 1416, 43),
            _Line("mm", 1498, 46),
            _Line("Depth", 1257, 72),
            _Line("10", 1416, 70),
            _Line("mm", 1498, 72),
            _Line("OK", 1356, 108),
            _Line("Back", 1429, 108),
            _Line("Cancel", 1502, 108),
        ]
        _, dlg = _dialog("Rectangular Slot", lines)
        dlg._through = True
        self.assertEqual(dlg.stage(), "parameters")
        p = dlg.parameters()
        self.assertEqual(p.labels(), ["Width", "Depth"])
        self.assertEqual(p.values(), {"Width": 20.0, "Depth": 10.0})

    def test_ball_slot_fields(self):
        lines = [
            _Line("Ball Slot", 1286, 12),
            _Line("Ball Diameter", 1279, 43),
            _Line("12", 1417, 43),
            _Line("mm", 1497, 46),
            _Line("Depth", 1257, 71),
            _Line("8", 1417, 70),
            _Line("mm", 1497, 73),
            _Line("Length", 1259, 99),
            _Line("30", 1412, 97),
            _Line("mm", 1498, 100),
        ]
        _, dlg = _dialog("Ball Slot", lines)
        self.assertEqual(dlg.stage(), "parameters")
        self.assertEqual(dlg.type(), "Ball-End")
        p = dlg.parameters()
        self.assertEqual(p.values(), {"Ball Diameter": 12.0, "Depth": 8.0,
                                      "Length": 30.0})

    def test_u_slot_fields(self):
        lines = [
            _Line("U Slot", 1278, 12),
            _Line("Width", 1257, 43), _Line("16", 1417, 43),
            _Line("mm", 1498, 46),
            _Line("Depth", 1258, 72), _Line("10", 1417, 70),
            _Line("mm", 1498, 73),
            _Line("Corner Radius", 1281, 97), _Line("4", 1417, 97),
            _Line("mm", 1498, 100),
            _Line("Length", 1259, 126), _Line("36", 1412, 125),
            _Line("mm", 1498, 127),
        ]
        _, dlg = _dialog("U Slot", lines)
        self.assertEqual(dlg.stage(), "parameters")
        self.assertEqual(dlg.type(), "U-Slot")
        self.assertEqual(dlg.parameters().values(),
                         {"Width": 16.0, "Depth": 10.0,
                          "Corner Radius": 4.0, "Length": 36.0})

    def test_t_slot_fields(self):
        lines = [
            _Line("T Slot", 1278, 12),
            _Line("Top Width", 1270, 44), _Line("12", 1421, 43),
            _Line("mm", 1498, 46),
            _Line("Top Depth", 1270, 72), _Line("5", 1420, 70),
            _Line("mm", 1497, 73),
            _Line("Bottom Width", 1280, 98), _Line("24", 1417, 97),
            _Line("mm", 1498, 99),
            _Line("Bottom Depth", 1281, 125), _Line("10", 1420, 124),
            _Line("mm", 1498, 127),
            _Line("Length", 1259, 153), _Line("40", 1412, 151),
            _Line("mm", 1498, 154),
        ]
        _, dlg = _dialog("T Slot", lines)
        self.assertEqual(dlg.stage(), "parameters")
        self.assertEqual(dlg.type(), "T-Slot")
        self.assertEqual(dlg.parameters().values(),
                         {"Top Width": 12.0, "Top Depth": 5.0,
                          "Bottom Width": 24.0, "Bottom Depth": 10.0,
                          "Length": 40.0})

    def test_dovetail_fields(self):
        lines = [
            _Line("Dove Tail Slot", 1305, 12),
            _Line("Width", 1257, 44), _Line("14", 1421, 42),
            _Line("mm", 1498, 46),
            _Line("Depth", 1257, 72), _Line("10", 1417, 70),
            _Line("mm", 1498, 73),
            _Line("Angle", 1256, 99), _Line("60", 1415, 97),
            _Line("0", 1489, 96),
            _Line("Length", 1259, 126), _Line("40", 1412, 125),
            _Line("mm", 1498, 127),
        ]
        _, dlg = _dialog("Dove Tail Slot", lines)
        self.assertEqual(dlg.stage(), "parameters")
        self.assertEqual(dlg.type(), "Dove-Tail")
        self.assertEqual(dlg.parameters().values(),
                         {"Width": 14.0, "Depth": 10.0, "Angle": 60.0,
                          "Length": 40.0})

    def test_reference_and_select_object_stages(self):
        lines = [
            _Line("Horizontal Reference", 1329, 12),
            _Line("Name", 1257, 42),
            _Line("End Point", 1392, 97),
            _Line("Solid Face", 1391, 128),
            _Line("Datum Axis", 1392, 159),
            _Line("Datum Plane", 1392, 189),
            _Line("Vertical Reference", 1391, 221),
            _Line("OK", 1357, 262),
            _Line("Back", 1430, 262),
            _Line("Cancel", 1502, 262),
        ]
        _, dlg = _dialog("Horizontal Reference", lines)
        self.assertEqual(dlg.stage(), "reference")
        ref = dlg.reference()
        self.assertEqual(ref.rows(), ["End Point", "Solid Face", "Datum Axis",
                                      "Datum Plane", "Vertical Reference"])
        _, dlg2 = _dialog("Select Object", [_Line("Select Object", 1301, 13),
                                            _Line("OK", 1356, 105)])
        self.assertEqual(dlg2.stage(), "select_object")
        self.assertIsInstance(dlg2.select_object(), SlotSelectObject)

    def test_positioning_and_method_stages(self):
        lines = [
            _Line("Positioning", 1297, 13),
            _Line("Reverse Normal", 1391, 120),
            _Line("OK", 1356, 159),
            _Line("Back", 1430, 159),
            _Line("Cancel", 1502, 159),
        ]
        _, dlg = _dialog("Positioning", lines)
        self.assertEqual(dlg.stage(), "positioning")
        pos = dlg.positioning()
        self.assertIsInstance(pos, SlotPositioning)
        self.assertEqual(pos.method(), None)
        with self.assertRaises(ValueError):
            pos.choose("Bogus")
        method_lines = [
            _Line("Point onto Point", 1314, 12),
            _Line("Name", 1257, 42),
            _Line("Identify Solid Face", 1391, 97),
            _Line("OK", 1357, 138),
            _Line("Back", 1430, 138),
            _Line("Cancel", 1502, 138),
        ]
        _, dlg2 = _dialog("Point onto Point", method_lines)
        self.assertEqual(dlg2.stage(), "method")
        self.assertEqual(dlg2.method_name(), "Point onto Point")
        self.assertEqual([name for name in ("Point onto Point",)
                          if name in SLOT_METHOD_WINDOWS], ["Point onto Point"])

    def test_prompt_reads_status_bar(self):
        lines = [
            _Line("Rectangular Slot", 1315, 13),
            _Line("Name", 1257, 42),
            _Line("Solid Face", 1391, 96),
            _Line("Datum Plane", 1392, 128),
            _Line("OK", 1356, 169),
        ]
        status = [_Line("Select starting through face", 47, 967, 200, 18)]
        _, dlg = _dialog("Rectangular Slot", lines, status=status)
        self.assertEqual(dlg.prompt(), "Select starting through face")
        self.assertEqual(SlotPlacement(dlg).prompt(),
                         "Select starting through face")
        self.assertEqual(dlg.stage(), "placement")

    def test_underspecified_warning(self):
        status = [
            _Line("Choose Positioning method", 77, 967, 180, 18),
            _Line("Feature position is underspecified", 980, 967, 250, 18),
        ]
        _, dlg = _dialog("Positioning", [], status=status)
        self.assertTrue(dlg.underspecified())
        self.assertEqual(dlg.warning(), "Feature position is underspecified")

    def test_footer_buttons_and_click_through_ui(self):
        lines = [
            _Line("Rectangular Slot", 1315, 12),
            _Line("Length", 1259, 45), _Line("1", 1413, 44),
            _Line("Width", 1257, 70), _Line("0.5", 1417, 70),
            _Line("Depth", 1257, 99), _Line("0.5", 1417, 97),
            _Line("OK", 1356, 135), _Line("Back", 1429, 135),
            _Line("Cancel", 1502, 135),
        ]
        op, dlg = _dialog("Rectangular Slot", lines)
        footer = dlg.footer()
        self.assertIsInstance(footer, SlotFooter)
        self.assertEqual(footer.buttons(), ["OK", "Back", "Cancel"])
        footer.ok()
        self.assertTrue(any(call[0] == "click" for call in op.calls))

    def test_public_api_surface(self):
        for name in ("open", "select_type", "select_face", "stage", "prompt",
                     "parameters", "placement", "reference", "select_object",
                     "positioning", "method", "chooser", "footer", "name",
                     "message", "underspecified", "cancel", "ok", "back"):
            self.assertTrue(hasattr(SlotDialog, name), name)
        for cls in (SlotTypeChooser, SlotFooter, SlotName, SlotPlacement,
                    SlotParameters, SlotReference, SlotSelectObject,
                    SlotPositioning, SlotMethod):
            self.assertTrue(inspect.isclass(cls))
        src = inspect.getsource(SlotPositioning)
        for name in ("horizontal", "vertical", "parallel", "perpendicular",
                     "parallel_at_distance", "angular", "point_onto_point",
                     "point_onto_line", "line_onto_line", "choose"):
            self.assertIn(name, src)
        src = inspect.getsource(SlotMethod)
        for name in ("ok", "back", "cancel", "pick", "prompt",
                     "has_identify_solid_face", "identify_solid_face"):
            self.assertIn(name, src)

    def test_operator_exposes_open_slot_and_exports(self):
        from nxoperator import NXOperator, open_slot as exported_open_slot
        self.assertTrue(callable(getattr(NXOperator, "open_slot", None)))
        self.assertIs(exported_open_slot, slot_mod.open_slot)
        sig = inspect.signature(NXOperator.open_slot)
        self.assertIn("type", sig.parameters)
        self.assertIn("through", sig.parameters)


if __name__ == "__main__":
    unittest.main()
