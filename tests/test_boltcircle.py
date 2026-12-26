"""Offline tests for the Bolt Circle Centerline helper module (no NX required)."""

from types import SimpleNamespace

from nxoperator.boltcircle import (
    BOLT_CIRCLE_FULL_CIRCLE,
    BOLT_CIRCLE_OK,
    BOLT_CIRCLE_RIBBON,
    _selected_count,
    add_bolt_circle,
    dialog_text,
)


class _Rect:
    def __init__(self):
        self.x = -8
        self.y = -8
        self.width = 1848
        self.height = 994


class _Dialog:
    def __init__(self):
        self.rect = SimpleNamespace(x=362, y=0, width=322, height=339)


class _Line:
    def __init__(self, text, x, y):
        self.text = text
        self.center = (x, y)


class _FakeOp:
    """State machine mimicking the NX 2606 title menu / ribbon / dialog flow."""

    def __init__(self):
        self.target = SimpleNamespace(rect=_Rect())
        self.dialog = _Dialog()
        self.state = "model"
        self.picked = 0
        self.type = "Through 3 or More Points"
        self.full_circle = True
        self.clicks = []

    def find_window(self, title, timeout=2.0, exact=False):
        if "Bolt Circle Centerline" in title and self.state in ("dialog", "picked", "type_menu"):
            return self.dialog
        raise LookupError(title)

    def ocr(self, full_screen=True, region=None):
        rx = self.target.rect.x
        ry = self.target.rect.y
        title = _Line("Designcenter Modeling", rx + 1068, ry + 21)
        lines = []
        if self.state in ("pmi", "ribbon", "dialog", "picked", "type_menu", "done"):
            lines.append(_Line("PMI", rx + 690, ry + 47))
        if self.state in ("ribbon", "dialog", "picked", "type_menu", "done"):
            lines.append(_Line("Supplemental Geom...", rx + 750, ry + 147))
        if self.state in ("dialog", "picked", "type_menu"):
            lines += [
                _Line("Placement", rx + 426, ry + 85),
                _Line("Select Object (%d)" % self.picked, rx + 436, ry + 121),
                _Line("Full Circle", rx + 420, ry + 149),
                _Line(self.type, rx + 468, ry + 49),
            ]
            if self.state == "type_menu":
                lines += [
                    _Line("Through 3 or More Points", rx + 476, ry + 75),
                    _Line("Center Point", rx + 429, ry + 93),
                ]
        if self.state == "model":
            lines.append(title)
        elif self.state == "menu":
            lines += [title, _Line("Modeling", rx + 1058, ry + 74), _Line("PMI", rx + 1058, ry + 202)]
        elif self.state == "pmi":
            lines.append(title)
        return lines

    def click(self, x, y, **_kwargs):
        self.clicks.append((int(x), int(y)))
        win = self.target
        rel = (int(x) - win.rect.x, int(y) - win.rect.y)
        if self.state == "model" and rel == (1158, 21):
            self.state = "menu"
            return
        if self.state == "menu" and rel == (1058, 202):
            self.state = "pmi"
            return
        if self.state == "pmi" and rel == (690, 47):
            self.state = "ribbon"
            return
        if self.state == "ribbon" and rel == BOLT_CIRCLE_RIBBON:
            self.state = "dialog"
            return
        if self.state in ("dialog", "picked"):
            if (int(x), int(y)) == (self.dialog.rect.x + 160, self.dialog.rect.y + 50):
                self.state = "type_menu"
                return
            if (int(x), int(y)) == (self.dialog.rect.x + 31, self.dialog.rect.y + 141):
                self.full_circle = not self.full_circle
                return
            if rel == BOLT_CIRCLE_FULL_CIRCLE:
                self.full_circle = not self.full_circle
                return
            if rel == BOLT_CIRCLE_OK:
                self.state = "done"
                return
            self.picked += 1
            self.state = "picked"
            return
        if self.state == "type_menu":
            if rel == (429, 93):
                self.type = "Center Point"
                self.picked = 0
                self.state = "dialog"
            elif rel == (476, 75):
                self.type = "Through 3 or More Points"
                self.picked = 0
                self.state = "dialog"

    def wait(self, _seconds):
        pass


def test_dialog_text_reads_only_the_dialog_area():
    op = _FakeOp()
    op.state = "dialog"
    text = dialog_text(op)
    assert "Placement" in text
    assert "Select Object (0)" in text
    assert "Designcenter" not in text


def test_selected_count_parses_ocr_count():
    op = _FakeOp()
    op.state = "dialog"
    assert _selected_count(op) == 0
    op.picked = 3
    assert _selected_count(op) == 3


def test_add_bolt_circle_through_points_runs_the_validated_sequence():
    op = _FakeOp()
    count = add_bolt_circle(op, [(700, 500), (720, 520), (740, 540)])
    assert count == 3
    assert op.state == "done"
    assert op.picked == 3
    win = op.target
    assert (win.rect.x + BOLT_CIRCLE_RIBBON[0], win.rect.y + BOLT_CIRCLE_RIBBON[1]) in op.clicks
    assert (win.rect.x + BOLT_CIRCLE_OK[0], win.rect.y + BOLT_CIRCLE_OK[1]) in op.clicks
    assert op.full_circle is True


def test_add_bolt_circle_center_point_switches_type_and_picks_two():
    op = _FakeOp()
    count = add_bolt_circle(op, [(700, 500), (720, 520)], kind="Center Point")
    assert count == 2
    assert op.type == "Center Point"
    assert op.state == "done"
    assert op.picked == 2


def test_add_bolt_circle_full_circle_false_toggles_checkbox():
    op = _FakeOp()
    count = add_bolt_circle(op, [(700, 500), (720, 520), (740, 540)], full_circle=False)
    assert count == 3
    assert op.full_circle is False
    assert (op.dialog.rect.x + 31, op.dialog.rect.y + 141) in op.clicks


def test_add_bolt_circle_rejects_too_few_objects():
    op = _FakeOp()
    for call in (
        lambda: add_bolt_circle(op, [(700, 500), (720, 520)]),
        lambda: add_bolt_circle(op, [(700, 500)], kind="Center Point"),
        lambda: add_bolt_circle(op, []),
    ):
        try:
            call()
        except ValueError:
            continue
        raise AssertionError("expected ValueError")
