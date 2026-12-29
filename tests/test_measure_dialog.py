"""Offline tests for the NX 2606 Measure dialog objects."""

from nxoperator.measure_dialog import (
    MEASURE_GEAR_ITEMS,
    MEASURE_METHODS,
    MEASURE_OBJECT_TYPES,
    MEASURE_RESULT_TYPES,
    MEASURE_SETTINGS,
    MeasureChoice,
    MeasureDialog,
    MeasureFilters,
    MeasureList,
    MeasureResults,
    MeasureSelection,
    MeasureSettings,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Measure"
    process = "ugraf.exe"
    rect = _Rect(1235, 0, 322, 657)

    def focus(self):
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
        return (self.x + self.width / 2, self.y + self.height / 2)


class _Shot:
    def __init__(self, pixels=None):
        self.pixels = dict(pixels or {})

    def pixel(self, x, y):
        return self.pixels.get((int(x), int(y)), (255, 255, 255))


class _FakeOp:
    def __init__(self, lines, pixels=None):
        self.lines = list(lines)
        self.shot = _Shot(pixels)
        self.calls = []
        self.window = _Win()

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def ocr(self, window=None, full_screen=False, region=None, **kwargs):
        return list(self.lines)

    def screenshot_full(self, path=None):
        return self.shot

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))


def _teal_pixels():
    pixels = {}
    for x in range(1257, 1264):
        for y in range(68, 75):
            pixels[(x, y)] = (0, 121, 147)
    return pixels


def test_catalogues_match_nx_2606():
    assert MEASURE_OBJECT_TYPES == (
        "Object", "Point", "Vector", "Object Set", "Point Set", "CSYS")
    assert MEASURE_METHODS == (
        "Free", "Pairs of Objects", "Chain of Objects",
        "From Reference Object")
    assert MEASURE_RESULT_TYPES == (
        "Distance", "Curve/Edge", "Angle", "Face", "Body", "Extreme",
        "Others")
    assert "Show Results in the Information Window" in MEASURE_SETTINGS
    assert "Reference CSYS" in MEASURE_SETTINGS
    assert "Hide Collapsed Groups" in MEASURE_GEAR_ITEMS
    assert "Collapse Dialog" in MEASURE_GEAR_ITEMS


def test_object_type_reads_the_selected_radio():
    lines = [
        _Line("Object", 1270, 63, 52, 20),
        _Line("Point", 1361, 63, 40, 20),
        _Line("Vector", 1455, 63, 44, 20),
        _Line("Object Set", 1270, 87, 67, 20),
        _Line("Point Set", 1362, 87, 56, 20),
        _Line("CSYS", 1455, 87, 36, 20),
    ]
    dialog = MeasureDialog(_FakeOp(lines, _teal_pixels()), _Win())
    assert dialog.object_type.value() == "Object"
    assert dialog.object_type.point("Point") == (1351, 73)
    assert dialog.object_type.selected("Point") is False


def test_object_type_set_clicks_the_radio():
    lines = [_Line("Point", 1361, 63, 40, 20)]
    op = _FakeOp(lines)
    dialog = MeasureDialog(op, _Win())
    dialog.object_type.set("Point", settle=0)
    assert ("click", (1351, 73)) in op.calls


def test_method_radios():
    lines = [
        _Line("Free", 1290, 347, 33, 20),
        _Line("Pairs of Objects", 1288, 367, 120, 20),
        _Line("Chain of Objects", 1288, 388, 120, 20),
        _Line("From Reference Object", 1288, 411, 160, 20),
    ]
    pixels = {}
    for x in range(1258, 1265):
        for y in range(375, 382):
            pixels[(x, y)] = (0, 121, 147)
    dialog = MeasureDialog(_FakeOp(lines, pixels), _Win())
    assert dialog.method.value() == "Pairs of Objects"
    assert dialog.method.point("From Reference Object") == (1260, 421)


def test_selection_count_label_and_prompt():
    lines = [
        _Line("Select Object (2)", 1267, 120, 110, 18),
        _Line("Select an object", 1280, 203, 99, 18),
    ]
    dialog = MeasureDialog(_FakeOp(lines), _Win())
    selection = MeasureSelection(dialog)
    assert selection.label() == "Select Object (2)"
    assert selection.count() == 2
    assert selection.prompt() == "Select an object"


def test_selection_count_falls_back_to_list_for_bodies():
    lines = [
        _Line("Select Object (0)", 1249, 120, 110, 18),
        _Line("List", 1273, 152, 29, 18),
        _Line("Object 1", 1280, 183, 54, 18),
        _Line("(1) Single Body:", 1413, 183, 95, 18),
        _Line("Measurement Method", 1258, 326, 132, 18),
    ]
    dialog = MeasureDialog(_FakeOp(lines), _Win())
    assert dialog.selection.count() == 1


def test_list_rows_and_buttons():
    lines = [
        _Line("List", 1273, 152, 29, 18),
        _Line("Object 1", 1280, 183, 54, 18),
        _Line("(1) Single Curve", 1413, 183, 95, 18),
        _Line("Object 2", 1280, 203, 54, 18),
        _Line("(1) Single Body:", 1413, 203, 95, 18),
        _Line("Select an object", 1280, 224, 99, 18),
        _Line("Measurement Method", 1258, 326, 132, 18),
    ]
    op = _FakeOp(lines)
    dialog = MeasureDialog(op, _Win())
    rows = dialog.list.rows()
    assert [row["name"] for row in rows] == ["Object 1", "Object 2"]
    assert rows[0]["rule"] == "(1) Single Curve"
    assert dialog.list.button("remove") == (1521, 192)
    dialog.list.move_up(settle=0)
    assert ("click", (1521, 217)) in op.calls


def test_results_counter():
    lines = [
        _Line("Result Filter", 1262, 452, 85, 18),
        _Line("Displaying 1 of 4 measurements", 1248, 480, 210, 18),
    ]
    dialog = MeasureDialog(_FakeOp(lines), _Win())
    results = MeasureResults(dialog)
    assert results.displayed() == 1
    assert results.total() == 4


def test_filter_background_reads_enabled_buttons():
    pixels = {}
    # first filter cell (Distance) is orange-on, second is orange-on too
    for index in (0, 1, 3, 4):
        x = 1235 + (30, 64, 98, 132, 166, 200, 234)[index] - 13
        for y in range(514, 521):
            for xx in range(x, x + 4):
                pixels[(xx, y)] = (240, 195, 165)
    op = _FakeOp([], pixels)
    dialog = MeasureDialog(op, _Win())
    filters = MeasureFilters(dialog)
    assert filters.point("Face") == (1367, 517)
    assert filters.enabled_types() == [
        "Distance", "Curve/Edge", "Face", "Body"]
    # toggle Body: records a click on the Body cell
    filters.toggle("Body", settle=0)
    assert ("click", (1401, 517)) in op.calls


def test_settings_expand_and_items():
    collapsed = [
        _Line("Settings", 1261, 576, 60, 18),
        _Line("Hints", 1261, 550, 39, 18),
    ]
    dialog = MeasureDialog(_FakeOp(collapsed), _Win())
    assert dialog.settings.expanded() is False
    assert dialog.settings.items() == []

    expanded = [
        _Line("Settings", 1261, 630, 60, 18),
        _Line("Associative", 1284, 667, 71, 18),
        _Line("Display Annotation", 1285, 692, 115, 18),
        _Line("Create Geometry", 1286, 714, 104, 18),
        _Line("Fix at Current Timestamp", 1264, 737, 151, 18),
        _Line("Reference CSYS", 1248, 762, 95, 18),
        _Line("Absolute - Work Pa", 1407, 762, 118, 18),
        _Line("Present Hints", 1266, 834, 80, 18),
        _Line("Preferences", 1248, 885, 72, 18),
    ]
    dialog = MeasureDialog(_FakeOp(expanded), _Win())
    assert dialog.settings.expanded() is True
    items = dialog.settings.items()
    assert items[0] == "Associative"
    assert "Present Hints" in items
    assert "Reference CSYS" in items
    csys_row = dialog.settings.row("Reference CSYS")
    assert csys_row is not None and csys_row[0] == 1435


def test_expand_clicks_the_settings_header():
    op = _FakeOp([_Line("Settings", 1261, 576, 60, 18)])
    dialog = MeasureDialog(op, _Win())
    dialog.settings.expand(settle=0)
    assert ("click", (1291, 585)) in op.calls


def test_footer_and_apply_click_buttons():
    lines = [
        _Line("OK", 1349, 625, 25, 18),
        _Line("Apply", 1413, 623, 42, 18),
        _Line("Cancel", 1486, 625, 43, 18),
    ]
    op = _FakeOp(lines)
    dialog = MeasureDialog(op, _Win())
    dialog.footer.apply()
    assert ("click", (1434, 632)) in op.calls
    dialog.footer.cancel()
    assert ("click", (1507.5, 634)) in op.calls


def test_gear_menu_items_are_recognised():
    lines = [
        _Line("Measure (Less)", 1264, 25, 86, 20),
        _Line("Measure (More)", 1262, 49, 93, 20),
        _Line("Hide Collapsed Groups", 1264, 73, 140, 20),
        _Line("Save Favorite", 1264, 82, 76, 18),
        _Line("Save Favorite As...", 1264, 107, 100, 18),
        _Line("Collapse Dialog", 1264, 139, 89, 20),
        _Line("Reset", 1264, 172, 36, 19),
        _Line("Help", 1262, 196, 35, 19),
    ]
    dialog = MeasureDialog(_FakeOp(lines), _Win())
    items = dialog.options.open_menu()
    for wanted in ("Measure (Less)", "Measure (More)",
                   "Hide Collapsed Groups", "Collapse Dialog", "Reset",
                   "Help"):
        assert wanted in items
