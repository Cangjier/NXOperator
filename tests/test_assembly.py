"""Offline tests for the Assemblies application helpers (no NX instance)."""

from types import SimpleNamespace

from nxoperator.assembly import (
    _key,
    answer_fix_constraint,
    open_navigator,
    set_application,
)


class _Rect:
    def __init__(self, x, y, width=1848, height=994):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Window:
    def __init__(self, title, x=-8, y=-8, width=1848, height=994):
        self.title = title
        self.rect = _Rect(x, y, width, height)


class _Line:
    def __init__(self, text, cx, cy):
        self.text = text
        self.center = (cx, cy)


class _FakeOp:
    def __init__(self, lines, windows=None):
        self.target = _Window("Designcenter Modeling")
        self.clicks = []
        self.waits = 0
        self._lines = lines
        self._windows = windows or {}

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def double_click(self, x, y):
        self.clicks.append((x, y))

    def wait(self, seconds):
        self.waits += 1

    def ocr(self, **kwargs):
        return self._lines

    def find_window(self, title, exact=False, timeout=0.0):
        if title in self._windows:
            return self._windows[title]
        raise LookupError("no window %r" % title)

    def invoke_search_command(self, name, **kwargs):
        self.searched = name


def test_key_ignores_spacing_and_case():
    assert _key("Add  Component") == "addcomponent"


def test_set_application_matches_exact_label_not_advanced_assemblies():
    op = _FakeOp([
        _Line("Advanced Assemblies", 1068, 258),
        _Line("Assemblies", 1068, 194),
        _Line("PMI", 1054, 224),
    ])
    set_application(op, "Assemblies")
    assert op.clicks[0] == (1128, 14)   # title-bar application dropdown
    assert op.clicks[1] == (1064, 194)  # checkbox drawn at the label's left edge
    assert op.clicks[2] == (1192, 592)  # dismisses the dropdown in the viewport


def test_open_navigator_uses_the_calibrated_rail_icon():
    op = _FakeOp([])
    open_navigator(op, "Assembly Navigator")
    assert op.clicks == [(24, 220)]


def test_fix_constraint_yes_uses_no_caption_row():
    dialog = _Window("Create Fix Constraint", 722, 421, 388, 137)
    op = _FakeOp([_Line("No", 1062, 533)], {"Create Fix Constraint": dialog})
    assert answer_fix_constraint(op, yes=True) is True
    assert op.clicks == [(765, 533)]


def test_fix_constraint_returns_false_when_prompt_is_absent():
    op = _FakeOp([], {})
    assert answer_fix_constraint(op, yes=True, timeout=0.05) is False
    assert op.clicks == []
