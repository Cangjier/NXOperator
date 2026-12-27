"""Offline tests for the New Parent Assembly command object (no NX instance)."""

from nxoperator.assembly import (
    NEW_PARENT_ASSEMBLY,
    NewParentAssembly,
    NewParentAssemblyResult,
)


class _Rect:
    def __init__(self, x=-8, y=-8, width=1848, height=994):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Window:
    title = "Designcenter Modeling"
    rect = _Rect()


class _Line:
    def __init__(self, text, cx, cy, width=120, height=20):
        self.text = text
        self.x = int(cx - width / 2)
        self.y = int(cy - height / 2)
        self.width = width
        self.height = height
        self.center = (cx, cy)


class _FakeOp:
    def __init__(self, lines, on_click=None):
        self.target = _Window()
        self.lines = list(lines)
        self.clicks = []
        self.waits = 0
        self.searched = []
        self._on_click = on_click

    def click(self, x, y, **kwargs):
        self.clicks.append((int(x), int(y)))
        if self._on_click is not None:
            self._on_click(self, int(x), int(y))

    def wait(self, seconds):
        self.waits += 1

    def ocr(self, *, region=None, full_screen=False, **kwargs):
        if region is None:
            return list(self.lines)
        x, y, width, height = region
        return [
            line for line in self.lines
            if x <= line.center[0] <= x + width and y <= line.center[1] <= y + height
        ]

    def invoke_search_command(self, name, **kwargs):
        self.searched.append(name)


GREEN = _Line("Assemblies", 293, 37)          # ribbon tab
COMMAND = _Line("New Parent Assembly", 230, 66)
PART1 = _Line("nx_new_parent_manual.prt", 306, 186, 180)
PART2 = _Line("assembly1.prt", 500, 186, 120)
STATUS = _Line("Displayed part successfully added on original layer", 1000, 959, 270)


def test_constants_and_hook():
    assert NEW_PARENT_ASSEMBLY == "New Parent Assembly"
    from nxoperator import NXOperator

    assert callable(getattr(NXOperator, "open_new_parent_assembly", None))


def test_run_creates_one_parent_and_reads_status():
    op = _FakeOp([GREEN, COMMAND, PART1])

    def on_click(fake, x, y):
        if (x, y) == COMMAND.center:
            fake.lines[:] = [GREEN, COMMAND, PART1, PART2, STATUS]

    op._on_click = on_click
    command = NewParentAssembly(op, settle=0.0, timeout=0.5)
    result = command.run()
    assert result.created == "assembly1.prt"
    assert result.previous == ("nx_new_parent_manual.prt",)
    assert result.tabs == ("nx_new_parent_manual.prt", "assembly1.prt")
    assert "Displayed part successfully added" in result.status
    assert isinstance(result, NewParentAssemblyResult)
    assert command.created == "assembly1.prt"
    assert COMMAND.center in op.clicks
    assert GREEN.center in op.clicks  # the Assemblies tab is activated first


def test_application_is_enabled_when_the_ribbon_tab_is_missing():
    hidden = {"enabled": False, "shown": False, "clicked_checkbox": False}

    def on_click(fake, x, y):
        if (x, y) == (1136, 22):
            # title-bar application dropdown
            fake.lines = [
                _Line("Modeling", 1040, 62),
                _Line("Assemblies", 1036, 154, 92),
                PART1,
            ]
            hidden["shown"] = True
        elif hidden["shown"] and not hidden["clicked_checkbox"]:
            if (x, y) == (996, 154):
                hidden["clicked_checkbox"] = True
                fake.lines = [GREEN, COMMAND, PART1]
        elif (x, y) == COMMAND.center:
            fake.lines = [GREEN, COMMAND, PART1, PART2, STATUS]

    op = _FakeOp([PART1], on_click)
    command = NewParentAssembly(op, settle=0.0, timeout=0.5)
    result = command.run()
    assert hidden["clicked_checkbox"] is True
    assert (1136, 22) in op.clicks
    assert (996, 154) in op.clicks
    assert result.created == "assembly1.prt"


def test_search_fallback_when_the_command_is_not_on_the_ribbon():
    seen = {"searched": False}

    def on_click(fake, x, y):
        if (x, y) == COMMAND.center:
            fake.lines = [GREEN, COMMAND, PART1, PART2, STATUS]

    op = _FakeOp([GREEN, PART1], on_click=on_click)

    def invoke_search_command(name, **kwargs):
        op.searched.append(name)
        if name == NEW_PARENT_ASSEMBLY and not op.searched.count(name) > 1:
            op.lines = [GREEN, COMMAND, PART1]
            seen["searched"] = True

    op.invoke_search_command = invoke_search_command
    command = NewParentAssembly(op, settle=0.0, timeout=0.5)
    result = command.run()
    assert seen["searched"] is True
    assert result.created == "assembly1.prt"


def test_blank_first_tab_ocr_is_retried():
    op = _FakeOp([GREEN, COMMAND, PART1])
    calls = {"full": 0}
    original = op.ocr

    def ocr(*, region=None, full_screen=False, **kwargs):
        if full_screen:
            calls["full"] += 1
            if calls["full"] == 1:
                return []
        return original(region=region, full_screen=full_screen, **kwargs)

    op.ocr = ocr

    def on_click(fake, x, y):
        if (x, y) == COMMAND.center:
            fake.lines = [GREEN, COMMAND, PART1, PART2, STATUS]

    op._on_click = on_click
    result = NewParentAssembly(op, settle=0.0, timeout=0.5).run()
    assert result.previous == ("nx_new_parent_manual.prt",)
    assert result.created == "assembly1.prt"


def test_result_to_dict():
    result = NewParentAssemblyResult(
        previous=("a.prt",), tabs=("a.prt", "b.prt"), created="b.prt", status="ok"
    )
    assert result.to_dict() == {
        "previous": ["a.prt"],
        "tabs": ["a.prt", "b.prt"],
        "created": "b.prt",
        "status": "ok",
    }
