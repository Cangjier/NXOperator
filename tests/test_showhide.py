"""Offline tests for the Show and Hide dialog object API."""

from types import SimpleNamespace

from nxoperator.showhide import ShowHideDialog, dialog_text


class _Rect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class _Win:
    def __init__(self, title, rect):
        self.title = title
        self.rect = rect
        self.process = "ugraf.exe"

    def focus(self):
        return True


class _Line:
    def __init__(self, text, x, y):
        self.text = text
        self.center = (x, y)
        self.x = x - 10
        self.y = y - 8
        self.width = 20
        self.height = 16


class _FakeOp:
    """The real right-docked dialog geometry with a tiny state machine."""

    ROWS = (
        ("All", 55),
        ("Geometry", 75),
        ("Bodies", 95),
        ("Solid Bodies", 115),
        ("Sketches", 135),
        ("Datums", 155),
        ("Coordinate Systems", 175),
        ("PMI Objects", 195),
    )

    def __init__(self, open_dialog=True):
        self.target = SimpleNamespace(rect=_Rect(-8, -8, 1848, 994))
        self.dialog = _Win("Show and Hide", _Rect(1493, 0, 362, 422))
        self.open = open_dialog
        self.ribbon_view = False
        self.expanded = False
        self.hidden = set()
        self.actions = []
        self.clicks = []
        self.moves = []
        self.last_status = None
        self.collapsed = False
        self.inline_marker = True
        self.rapid_misses_sketches = False

    def find_window(self, title, *, timeout=0.0, exact=False):
        if title == "Show and Hide" and self.open:
            return self.dialog
        raise LookupError(title)

    # ------------------------------------------------------------------ OCR
    def ocr(self, full_screen=True, **kwargs):
        engine = kwargs.get("ocr_engine")
        lines = [
            _Line("Designcenter Modeling", 1060, 12),
            _Line("View", 373, 46),
        ]
        if self.open and not self.collapsed:
            x = 1493
            lines += [
                _Line("Show and Hide", x + 70, 12),
                _Line("Type", x + 40, 35),
                _Line("Show", x + 243, 35),
                _Line("Hide", x + 301, 35),
                _Line("[] All", x + 40, 55),
            ]
            for name, y in self.ROWS[1:]:
                if (name == "Sketches" and self.rapid_misses_sketches
                        and engine != "windows"):
                    continue
                if name == "PMI Objects":
                    if self.inline_marker:
                        marker = "-" if self.expanded else "+"
                        lines.append(_Line(marker + name, x + 70, y))
                    else:
                        lines.append(_Line(name, x + 70, y))
                        lines.append(_Line("-" if self.expanded else "+",
                                          x + 15, y + 5))
                else:
                    lines.append(_Line(name, x + 60, y))
            if self.expanded:
                lines.append(_Line("PMI Dimensions", x + 66, 215))
            lines.append(_Line("Close", x + 300, 387))
        elif self.open and self.collapsed:
            lines.append(_Line("Show and Hide", 1470 + 70, 12))
        elif self.ribbon_view:
            lines += [
                _Line("Show", 625, 109),
                _Line("and Hide", 635, 126),
            ]
        if self.last_status:
            lines.append(_Line(self.last_status, 150, 982))
        return lines

    # ---------------------------------------------------------------- input
    def _row(self, y):
        rows = list(self.ROWS)
        if self.expanded:
            rows.append(("PMI Dimensions", 215))
        for name, row_y in rows:
            if abs(y - row_y) <= 12:
                return name
        return None

    def click(self, x, y, **_kwargs):
        x, y = int(x), int(y)
        self.clicks.append((x, y))
        if not self.open:
            if self.ribbon_view and abs(x - 635) <= 30 and abs(y - 110) <= 12:
                self.open = True
            elif abs(x - 373) <= 25 and abs(y - 46) <= 12:
                self.ribbon_view = True
            return
        if abs(x - 1493 - 300) <= 25 and abs(y - 387) <= 12:
            self.open = False
            return
        if abs(x - 1493 - 15) <= 10 and abs(y - 200) <= 12:
            self.expanded = not self.expanded
            return
        if abs(x - (1493 + 20)) <= 12 and abs(y - 195) <= 12:
            self.expanded = not self.expanded
            return
        name = self._row(y)
        if name is None:
            return
        if abs(x - (1493 + 233)) <= 15:
            self.actions.append("show:" + name)
            if name == "All":
                self.hidden.clear()
            else:
                self.hidden.discard(name)
            self.last_status = "%d objects shown" % (19 if name == "All" else len(self.hidden) or 1)
        elif abs(x - (1493 + 291)) <= 15:
            self.actions.append("hide:" + name)
            if name == "All":
                self.hidden = {"All"}
            else:
                self.hidden.add(name)
            self.last_status = "%d objects hidden" % (19 if name == "All" else len(self.hidden))

    def double_click(self, x, y, **_kwargs):
        if self.open and abs(x - (1493 + 120)) <= 80 and y <= 20:
            self.collapsed = not self.collapsed
            self.dialog.rect = _Rect(1470, 0, 362, 24 if self.collapsed else 422)

    def move(self, x, y):
        self.moves.append((int(x), int(y)))

    def wait(self, _seconds):
        return None

    def focus(self):
        return self.target

    def key(self, _name):
        return None

    def click_text(self, _text, **_kwargs):
        raise AssertionError("not used")


def test_open_reuses_dialog_and_lists_type_rows():
    op = _FakeOp()
    dialog = ShowHideDialog.open(op)
    assert op.clicks == []
    assert dialog.names() == [
        "All", "Geometry", "Bodies", "Solid Bodies", "Sketches",
        "Datums", "Coordinate Systems", "PMI Objects",
    ]
    assert "Show and Hide" in dialog_text(op)


def test_open_from_view_ribbon_when_closed():
    op = _FakeOp(open_dialog=False)
    dialog = ShowHideDialog.open(op)
    assert op.open is True
    assert (373, 46) in op.clicks
    assert (635, 110) in op.clicks
    assert "Solid Bodies" in dialog.names()


def test_hide_show_type_and_all():
    op = _FakeOp()
    dialog = ShowHideDialog.open(op)
    dialog.hide("Solid Bodies")
    assert op.actions[-1] == "hide:Solid Bodies"
    assert dialog.status() == "1 objects hidden"
    dialog.show("Solid Bodies")
    assert op.actions[-1] == "show:Solid Bodies"
    dialog.hide_all()
    assert op.actions[-1] == "hide:All"
    dialog.show_all()
    assert op.actions[-1] == "show:All"


def test_expand_pmi_objects_and_hide_dimensions():
    op = _FakeOp()
    dialog = ShowHideDialog.open(op)
    assert "PMI Dimensions" not in dialog.names()
    assert dialog.expand("PMI Objects") is True
    assert dialog.expanded("PMI Objects") is True
    assert "PMI Dimensions" in dialog.names()
    dialog.hide("PMI Dimensions")
    assert op.actions[-1] == "hide:PMI Dimensions"
    assert dialog.collapse("PMI Objects") is True
    assert "PMI Dimensions" not in dialog.names()


def test_collapsed_dialog_expands_and_close():
    op = _FakeOp()
    dialog = ShowHideDialog.open(op)
    op.collapsed = True
    op.dialog.rect = _Rect(1470, 0, 362, 24)
    dialog.window = op.dialog
    assert dialog.collapsed() is True
    dialog.expand_dialog()
    assert op.collapsed is False
    assert dialog.collapsed() is False
    assert "Geometry" in dialog.names()
    dialog.close()
    assert op.open is False


def test_row_falls_back_to_windows_ocr_when_rapid_misses_row():
    op = _FakeOp()
    op.rapid_misses_sketches = True
    dialog = ShowHideDialog.open(op)
    dialog.hide("Sketches")
    assert op.actions[-1] == "hide:Sketches"
