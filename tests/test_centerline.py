"""Offline tests for the PMI Centerline helper module (no NX required)."""

from types import SimpleNamespace

from nxoperator.centerline import (
    CENTERLINE_RESET,
    CENTERLINE_RIBBON,
    _selected_count,
    add_centerline,
    confirm_centerline,
    dialog_text,
    open_centerline,
    reset_centerline,
    select_centerline_faces,
)


class _Rect:
    def __init__(self):
        self.x = -8
        self.y = -8
        self.width = 1848
        self.height = 994


class _Dialog:
    def __init__(self):
        self.rect = SimpleNamespace(x=362, y=0, width=322, height=214)


class _Line:
    def __init__(self, text, x, y):
        self.text = text
        self.center = (x, y)


class _FakeOp:
    """State machine mimicking the NX 2606 PMI ribbon and Centerline dialog."""

    def __init__(self):
        self.target = SimpleNamespace(rect=_Rect())
        self.dialog = _Dialog()
        self.state = "pmi"
        self.picked = 0
        self.clicks = []

    def find_window(self, title, timeout=2.0, exact=False):
        if "Centerline" in title and self.state in ("dialog", "picked"):
            return self.dialog
        raise LookupError(title)

    def ocr(self, full_screen=False, region=None, **_kwargs):
        rx = self.target.rect.x
        ry = self.target.rect.y
        lines = []
        if self.state in ("pmi", "dialog", "picked", "done"):
            lines.append(_Line("PMI", rx + 690, ry + 47))
            lines.append(_Line("Supplemental Geom...", rx + 750, ry + 147))
        if self.state in ("dialog", "picked"):
            # The docked panel is its own top-level window and may sit anywhere on screen.
            dx = self.dialog.rect.x
            dy = self.dialog.rect.y
            lines += [
                _Line("Face", dx + 45, dy + 41),
                _Line("Select Object (%d)" % self.picked, dx + 83, dy + 75),
                _Line("Associated Objects", dx + 87, dy + 115),
                _Line("Settings", dx + 57, dy + 143),
                _Line("< OK >" if self.picked > 0 else "OK", dx + 126, dy + 401),
            ]
        lines.append(_Line("Designcenter Modeling", rx + 1068, ry + 21))
        return lines

    def click(self, x, y, **_kwargs):
        self.clicks.append((int(x), int(y)))
        win = self.target
        rel = (int(x) - win.rect.x, int(y) - win.rect.y)
        dialog_rel = (int(x) - self.dialog.rect.x, int(y) - self.dialog.rect.y)
        if self.state == "pmi" and rel == (690, 47):
            return
        if self.state == "pmi" and rel == CENTERLINE_RIBBON:
            self.state = "dialog"
            return
        if self.state in ("dialog", "picked"):
            if dialog_rel == CENTERLINE_RESET:
                self.picked = 0
                return
            if dialog_rel == (126, 401) and self.picked > 0:
                self.state = "done"
                return
            self.picked += 1
            self.state = "picked"

    def wait(self, _seconds):
        pass


def test_dialog_text_reads_only_the_dialog_area():
    op = _FakeOp()
    op.state = "dialog"
    text = dialog_text(op)
    assert "Select Object (0)" in text
    assert "Designcenter" not in text


def test_selected_count_parses_ocr_count():
    op = _FakeOp()
    op.state = "dialog"
    assert _selected_count(op) == 0
    op.picked = 2
    assert _selected_count(op) == 2


def test_add_centerline_runs_the_validated_sequence():
    op = _FakeOp()
    count = add_centerline(op, [(700, 500), (720, 520)])
    assert count == 2
    assert op.state == "done"
    assert op.picked == 2
    win = op.target
    assert (win.rect.x + CENTERLINE_RIBBON[0], win.rect.y + CENTERLINE_RIBBON[1]) in op.clicks
    assert any(click[0] == op.dialog.rect.x + 126 and click[1] == op.dialog.rect.y + 401 for click in op.clicks)


def test_dialog_object_api_is_exposed():
    from nxoperator import NXOperator
    from nxoperator.centerline import (
        CenterlineAssociated,
        CenterlineDialog,
        CenterlineDimensions,
        CenterlineFooter,
        CenterlineLegend,
        CenterlineSettings,
        CenterlineStyle,
    )

    assert callable(getattr(NXOperator, "open_centerline", None))
    for cls in (CenterlineDialog, CenterlineAssociated, CenterlineDimensions,
                CenterlineFooter, CenterlineLegend, CenterlineSettings,
                CenterlineStyle):
        assert isinstance(cls, type)


def test_single_face_and_empty_rejection():
    op = _FakeOp()
    assert add_centerline(op, [(700, 500)]) == 1
    op2 = _FakeOp()
    try:
        add_centerline(op2, [])
    except ValueError:
        pass
    else:
        raise AssertionError("empty face_points must raise")
    assert op2.state == "pmi"


def test_reset_centerline_clicks_titlebar_reset():
    op = _FakeOp()
    open_centerline(op)
    select_centerline_faces(op, [(700, 500), (720, 520)])
    assert op.picked == 2
    reset_centerline(op)
    assert op.picked == 0
    assert (op.dialog.rect.x + CENTERLINE_RESET[0], op.dialog.rect.y + CENTERLINE_RESET[1]) in op.clicks


def test_confirm_uses_ok_line_found_by_ocr():
    op = _FakeOp()
    open_centerline(op)
    select_centerline_faces(op, [(700, 500)])
    confirm_centerline(op)
    assert op.state == "done"


def test_dialog_lines_follow_a_moved_dock_panel():
    # NX remembers the docked panel position; the helper must read it from the dialog window rect.
    op = _FakeOp()
    op.state = "dialog"
    op.dialog.rect.x = 39
    text = dialog_text(op)
    assert "Select Object (0)" in text
    assert "Designcenter" not in text
    count = select_centerline_faces(op, [(700, 500)], settle=0.0)
    assert count == 1
    confirm_centerline(op, settle=0.0)
    assert op.state == "done"
