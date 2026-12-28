"""Offline tests for the Assign Material dialog objects."""

from nxoperator.assign_material import (
    ASSIGN_MATERIAL_LIBRARIES,
    ASSIGN_MATERIAL_MODES,
    ASSIGN_MATERIAL_TYPES,
    ASSIGN_MATERIAL_VIEWS,
    AssignMaterialDialog,
    MaterialRow,
)


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    def __init__(self):
        self.title = "Assign Material"
        self.process = "ugraf.exe"
        self.rect = _Rect(833, 0, 999, 811)

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y, width=80, height=18):
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.center = (x + width / 2, y + height / 2)


class _FakeOp:
    def __init__(self, lines):
        self._lines = lines
        self.calls = []
        self.window = _Win()

    def find_window(self, title, *, timeout=0.0, exact=False):
        return self.window

    def ocr(self, window=None, full_screen=False, **kwargs):
        return list(self._lines)

    def wait(self, seconds):
        return None

    def click(self, *args, **kwargs):
        self.calls.append(args)


def _table_lines():
    return [
        _Line("Bodies", 842, 27),
        _Line("Select Body (0)", 845, 61),
        _Line("Material List", 843, 208),
        _Line("Materials", 856, 283),
        _Line("Name", 886, 313),
        _Line("Used", 986, 313),
        _Line("Category", 1086, 313),
        _Line("Library", 1186, 313),
        _Line("1", 865, 344),
        _Line("2", 863, 369),
        _Line("ABS", 881, 369),
        _Line("Loaded", 984, 367),
        _Line("PLASTIC", 1084, 366),
        _Line("physicalmateri...", 1184, 365),
        _Line("3", 865, 397),
        _Line("NX_WORK3_A... Assigned", 883, 394),
        _Line("New Material", 853, 660),
    ]


def test_catalogues_match_nx_2606():
    assert ASSIGN_MATERIAL_TYPES[0] == "Isotropic"
    assert ASSIGN_MATERIAL_TYPES[-1] == "Neo Hooke Test Data"
    assert len(ASSIGN_MATERIAL_TYPES) == 18
    assert ASSIGN_MATERIAL_MODES == ("Library Materials", "Local Materials")
    assert ASSIGN_MATERIAL_VIEWS == ("Design", "All Properties")
    assert ASSIGN_MATERIAL_LIBRARIES == (
        "Default Material Library", "Site MatML Library", "User MatML Library")


def test_material_rows_parse_and_split_joined_used():
    dialog = AssignMaterialDialog(_FakeOp(_table_lines()), _Win())
    rows = dialog.material_rows()
    assert [row.name for row in rows] == ["ABS", "NX_WORK3_A..."]
    assert rows[0].used == "Loaded"
    assert rows[0].category == "PLASTIC"
    assert rows[0].library == "physicalmateri..."
    assert rows[1].used == "Assigned"


def test_find_matches_truncated_material_name():
    dialog = AssignMaterialDialog(_FakeOp(_table_lines()), _Win())
    rows = dialog.material_rows()
    wanted = dialog._match_row(rows, "NX_WORK3_ALLOY")
    assert wanted is not None and wanted.name == "NX_WORK3_A..."
    row = MaterialRow("NX_WORK3_A...", "Assigned", "", "", 400, rows[1].name_line)
    assert dialog._match_row([row], "NX_WORK3_ALLOY") is row
