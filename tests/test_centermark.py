"""Offline tests for the Center Mark helper module (no NX instance required)."""

from types import SimpleNamespace

from nxoperator.centermark import (
    CENTER_MARK_MULTIPLE_CHECKBOX,
    CENTER_MARK_OK,
    CENTER_MARK_RIBBON,
    _selected_count,
    add_center_mark,
    dialog_text,
)


class _Rect:
    def __init__(self):
        self.x = -8
        self.y = -8
        self.width = 1848
        self.height = 994


class _Line:
    def __init__(self, text, x, y):
        self.text = text
        self.center = (x, y)


class _FakeOp:
    """State machine mimicking the NX 2606 title menu / ribbon / dialog flow."""

    def __init__(self):
        self.target = SimpleNamespace(rect=_Rect())
        self.state = "model"
        self.picked = 0
        self.multi = False
        self.object_points = set()
        self.clicks = []
        self.waits = 0

    def ocr(self, full_screen=True):
        win = self.target
        title = _Line("Designcenter Modeling", win.rect.x + 1068, win.rect.y + 21)
        if self.state == "model":
            return [title]
        if self.state == "menu":
            return [title, _Line("Modeling", win.rect.x + 1058, win.rect.y + 74),
                    _Line("PMI", win.rect.x + 1058, win.rect.y + 201)]
        if self.state == "pmi":
            return [title, _Line("Rapid Linear Radial", win.rect.x + 77, win.rect.y + 120)]
        if self.state in ("dialog", "picked", "positioned", "done"):
            lines = [title if self.state != "done" else _Line("Part Navigator", 100, 200)]
            if self.state != "done":
                lines += [
                    _Line("Location", win.rect.x + 428, win.rect.y + 47),
                    _Line("Select Object (%d)" % self.picked, win.rect.x + 442, win.rect.y + 83),
                    _Line("Create Multiple Center Marks", win.rect.x + 479, win.rect.y + 112),
                ]
            return lines
        return [title]

    def click(self, x, y, **_kwargs):
        self.clicks.append((int(x), int(y)))
        win = self.target
        if self.state == "model" and y < win.rect.y + 30:
            self.state = "menu"
        elif self.state == "menu" and "PMI" == "PMI" and int(x) > win.rect.x + 900:
            self.state = "pmi"
        elif self.state == "pmi":
            self.state = "dialog"
        elif self.state in ("dialog", "picked"):
            if (int(x), int(y)) == (win.rect.x + CENTER_MARK_RIBBON[0], win.rect.y + CENTER_MARK_RIBBON[1]):
                return
            if (int(x), int(y)) == (win.rect.x + CENTER_MARK_MULTIPLE_CHECKBOX[0], win.rect.y + CENTER_MARK_MULTIPLE_CHECKBOX[1]):
                self.multi = True
                return
            if self.state == "dialog":
                self.picked += 1
                self.state = "picked"
            elif self.state == "picked":
                if self.multi and (int(x), int(y)) in self.object_points:
                    self.picked += 1
                else:
                    self.state = "positioned"
        elif self.state == "positioned":
            if (int(x), int(y)) == (win.rect.x + CENTER_MARK_OK[0], win.rect.y + CENTER_MARK_OK[1]):
                self.state = "done"
        elif self.state == "done":
            pass

    def wait(self, _seconds):
        self.waits += 1


def test_dialog_text_reads_only_the_dialog_area():
    op = _FakeOp()
    op.state = "dialog"
    text = dialog_text(op)
    assert "Location" in text
    assert "Select Object (0)" in text
    assert "Designcenter" not in text


def test_selected_count_parses_ocr_count():
    op = _FakeOp()
    op.state = "dialog"
    assert _selected_count(op) == 0
    op.picked = 2
    assert _selected_count(op) == 2


def test_add_center_mark_runs_the_validated_ui_sequence():
    op = _FakeOp()
    count = add_center_mark(op, [(700, 500)], position_point=(720, 520))
    assert count == 1
    assert op.state == "done"
    win = op.target
    # application switch: title chevron then the PMI label; ribbon Center Mark; object; position; OK
    assert (win.rect.x + 1068 + 90, win.rect.y + 21) in op.clicks
    assert (win.rect.x + 1058, win.rect.y + 201) in op.clicks
    assert (win.rect.x + CENTER_MARK_RIBBON[0], win.rect.y + CENTER_MARK_RIBBON[1]) in op.clicks
    assert (700, 500) in op.clicks
    assert (720, 520) in op.clicks
    assert (win.rect.x + CENTER_MARK_OK[0], win.rect.y + CENTER_MARK_OK[1]) in op.clicks


def test_multiple_center_marks_selects_each_object_before_ok():
    op = _FakeOp()
    op.object_points = {(700, 500), (760, 530)}
    count = add_center_mark(op, [(700, 500), (760, 530)], position_point=(720, 520), multiple=True)
    assert count == 2
    assert op.state == "done"
    win = op.target
    assert (win.rect.x + CENTER_MARK_MULTIPLE_CHECKBOX[0], win.rect.y + CENTER_MARK_MULTIPLE_CHECKBOX[1]) in op.clicks
    # second object is picked once; the first object point is also reused as the position click
    assert op.clicks.count((700, 500)) == 1
    assert op.clicks.count((760, 530)) == 1
    assert (720, 520) in op.clicks
