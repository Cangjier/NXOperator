"""Offline tests for the NX 2606 Rapid Dimension dialog objects."""
from nxoperator.rapid_dimension import (
    RAPID_DIMENSION_GROUPS,
    RAPID_DIMENSION_METHODS,
    RAPID_DIMENSION_SETTINGS_TREE,
    RapidAssociated,
    RapidDimensionDialog,
    RapidMeasurement,
    RapidReferenceRow,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    title = "Rapid Dimension"
    process = "ugraf.exe"
    rect = _Rect(1493, 0, 322, 636)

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

    def ocr(self, window=None, full_screen=False, **kwargs):
        return list(self.lines)

    def screenshot_full(self, path=None):
        return self.shot

    def pixel(self, x, y, **kwargs):
        return self.shot.pixel(x, y)

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(("click", args))

    def move(self, *args, **kwargs):
        self.calls.append(("move", args))

    def chord(self, *args, **kwargs):
        self.calls.append(("chord", args))


def test_catalogues_match_nx_2606():
    assert RAPID_DIMENSION_METHODS == (
        "Inferred", "Horizontal", "Vertical", "Point-to-Point",
        "Perpendicular", "Cylindrical", "Angular", "Radial", "Diametral")
    assert RAPID_DIMENSION_GROUPS == (
        "References", "Origin", "Orientation", "Associated Objects",
        "Measurement", "Settings")
    for name in ("Lettering", "Line/Arrow", "Prefix/Suffix", "Stacking",
                 "Tolerance", "Dual", "Jog", "Narrow", "Dimension Line",
                 "Text", "Reference", "Inherit"):
        assert name in RAPID_DIMENSION_SETTINGS_TREE


def test_reference_row_reads_tick_required_and_active():
    lines = [
        _Line("References", 1521, 32),
        _Line("Select First Object", 1507, 66, 128, 17),
        _Line("Select Second Object", 1507, 100, 147, 18),
        _Line("Associated Objects", 1520, 326),
        _Line("Select Object (2)", 1505, 358, 100, 19),
    ]
    pixels = {}
    # green tick left of the first row label
    pixels[(1500, 72)] = (40, 220, 40)
    pixels[(1500, 106)] = (40, 220, 40)
    # red required asterisk on the second row
    pixels[(1499, 110)] = (240, 20, 40)
    # orange active background behind the first row
    for x in range(1567, 1776):
        for y in range(69, 80):
            pixels[(x, y)] = (240, 195, 165)
    dialog = RapidDimensionDialog(_FakeOp(lines, pixels), _Win())
    first = RapidReferenceRow(dialog, "Select First Object")
    second = RapidReferenceRow(dialog, "Select Second Object")
    assert first.selected() is True
    assert first.required() is False
    assert first.active() is True
    assert second.selected() is True
    assert second.required() is True
    assert second.active() is False
    assert dialog.references.selected_count() == 2


def test_associated_count_and_method_value():
    lines = [
        _Line("Associated Objects", 1520, 326),
        _Line("Select Object (3)", 1505, 358, 100, 19),
        _Line("Method", 1506, 437, 50, 16),
        _Line("Horizontal", 1666, 437, 83, 16),
    ]
    dialog = RapidDimensionDialog(_FakeOp(lines), _Win())
    assert RapidAssociated(dialog).count() == 3
    assert RapidMeasurement(dialog).method() == "Horizontal"


def test_checkbox_reads_teal_tick_and_ignores_grey_border():
    lines = [_Line("Place Automatically", 1522, 168, 117, 20)]
    tick = {(1510, 176): (0, 121, 147), (1516, 180): (0, 121, 147)}
    assert RapidDimensionDialog(_FakeOp(lines, tick), _Win()).checkbox(
        "Place Automatically") is True
    grey = {}
    for x in range(1508, 1524, 2):
        grey[(x, 170)] = (98, 98, 121)
        grey[(x, 184)] = (76, 76, 104)
    assert RapidDimensionDialog(_FakeOp(lines, grey), _Win()).checkbox(
        "Place Automatically") is False


def test_status_prompt_is_read_from_the_bottom_line():
    lines = [
        _Line("Select first object for rapid dimension; use press-drag to reposition annotation",
              5, 922, 700, 18),
    ]
    dialog = RapidDimensionDialog(_FakeOp(lines), _Win())
    assert dialog.status().startswith("Select first object")
    origin = RapidDimensionDialog(
        _FakeOp([_Line("Specify origin", 5, 922, 120, 18)]), _Win())
    assert origin.status() == "Specify origin"


def test_references_second_slot_absent_for_single_object_method():
    lines = [_Line("Select First Object", 1507, 66, 128, 17)]
    dialog = RapidDimensionDialog(_FakeOp(lines), _Win())
    assert dialog.references.row_count() == 1
    assert dialog.references.second_exists() is False
