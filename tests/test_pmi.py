"""Offline tests for the PMI helper module (no NX instance required)."""

from types import SimpleNamespace

from nxoperator.pmi import click_window, probe_arc_center, status_text, _key


class _Rect:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class _Window:
    def __init__(self, x=-8, y=-8):
        self.rect = _Rect(x, y)


class _Line:
    def __init__(self, text, cx, cy):
        self.text = text
        self.center = (cx, cy)


class _FakeOp:
    def __init__(self, status_lines):
        self.target = _Window()
        self.clicks = []
        self.moves = []
        self._status = status_lines
        self.waits = 0

    def move(self, x, y):
        self.moves.append((x, y))

    def click(self, x, y, **kwargs):
        self.clicks.append((x, y))

    def wait(self, seconds):
        self.waits += 1

    def ocr(self, **kwargs):
        return self._status


def test_key_ignores_spacing_and_case():
    assert _key("Arc  Center - Edge") == "arccenter-edge"


def test_click_window_is_relative_to_target():
    op = _FakeOp([])
    click_window(op, 1136, 22)
    assert op.clicks == [(1128, 14)]


def test_status_text_reads_only_the_prompt_line():
    op = _FakeOp([_Line("Arc Center - Edge of Cylinder(9)", 360, 968),
                  _Line("Select origin", 100, 100)])
    assert status_text(op) == "Arc Center - Edge of Cylinder(9)"


def test_probe_arc_center_returns_first_candidate_when_status_reports_snap():
    op = _FakeOp([_Line("Arc Center - Edge of Cylinder(10)", 360, 968)])
    point = probe_arc_center(op, [(10, 10), (1080, 474)])
    assert point == (10, 10)
    assert op.moves == [(10, 10)]
