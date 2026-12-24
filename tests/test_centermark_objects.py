"""Offline tests for the Center Mark dialog object API."""

from types import SimpleNamespace

from nxoperator.centermark import (
    CenterMarkDialog,
    dialog_text,
)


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
    """The real dialog geometry (right docked) with a small state machine."""

    def __init__(self):
        self.target = SimpleNamespace(rect=_Rect(-8, -8, 1848, 994))
        self.dialog = _Win("Center Mark", _Rect(1493, 0, 322, 266))
        self.open = True
        self.settings = False
        self.angle = False
        self.style = False
        self.multiple = False
        self.values = {"Gap": 1.5, "Center Cross": 3.0, "Extension": 5.0, "Value": 0.0}
        self.editing = None
        self.typed = []
        self.clicks = []
        self.double_clicks = []
        self.picked = 1

    # ----------------------------------------------------------- window / OCR
    def find_window(self, title, *, timeout=0.0, exact=False):
        if title == "Center Mark" and self.open:
            return self.dialog
        raise LookupError(title)

    def ocr(self, full_screen=True):
        lines = [
            _Line("Designcenter Modeling", 1060, 12),
            _Line("PMI", 591, 46),
            _Line("Supplemental Geom..", 722, 145),
        ]
        if not self.open:
            return lines
        x = 1493
        lines += [
            _Line("Center Mark", x + 70, 12),
            _Line("Location", x + 57, 40),
            _Line("Select Object (%d)" % self.picked, x + 81, 73),
            _Line("Create Multiple Center Marks", x + 118, 103),
            _Line("Orientation", x + 77, 130),
            _Line("Associated Objects", x + 87, 166),
            _Line("Settings", x + 55, 193),
        ]
        if self.settings:
            lines += [
                _Line("Legend", x + 57, 226),
                _Line("Dimensions", x + 77, 255),
                _Line("(A) Gap", x + 45, 286),
                _Line("%.4f" % self.values["Gap"], x + 265, 286),
                _Line("(B) Center Cross", x + 72, 311),
                _Line("%.4f" % self.values["Center Cross"], x + 265, 311),
                _Line("(C) Extension", x + 61, 336),
                _Line("%.4f" % self.values["Extension"], x + 265, 336),
                _Line("Set Extension Individually", x + 114, 361),
                _Line("Display as Center Point", x + 107, 383),
                _Line("Angle", x + 51, 419),
                _Line("Style", x + 56, 447),
            ]
        if self.angle:
            lines += [
                _Line("Value", x + 39, 448),
                _Line("%g" % self.values["Value"], x + 171, 448),
                _Line("Associative", x + 74, 474),
            ]
        if self.style:
            lines += [
                _Line("Color", x + 40, 654),
                _Line("Width", x + 41, 678),
                _Line("0.35 mm", x + 253, 678),
            ]
        lines += [
            _Line("< OK >" if self.picked else "OK", x + 131, 241),
            _Line("Apply", x + 199, 243),
            _Line("Cancel", x + 272, 242),
        ]
        return lines

    # --------------------------------------------------------------- input
    def click(self, x, y, **_kwargs):
        self.clicks.append((int(x), int(y)))
        targets = {
            (1493 + 55, 193): "settings",
            (1493 + 51, 419): "angle",
            (1493 + 56, 447): "style",
        }
        for point, attr in targets.items():
            if abs(x - point[0]) <= 30 and abs(y - point[1]) <= 10:
                if attr == "settings":
                    self.settings = not self.settings
                elif attr == "angle":
                    self.angle = not self.angle
                else:
                    self.style = not self.style
                return
        if self.settings and abs(x - (1493 + 114)) <= 60 and abs(y - 361) <= 10:
            self.multiple = not self.multiple
            return
        if self.picked and abs(x - (1493 + 131)) <= 35 and abs(y - 241) <= 10:
            self.open = False
            return

    def double_click(self, x, y, **_kwargs):
        self.double_clicks.append((int(x), int(y)))
        rows = {"Gap": 286, "Center Cross": 311, "Extension": 336, "Value": 448}
        if self.settings:
            key = min(rows, key=lambda name: abs(y - rows[name]))
            if abs(y - rows[key]) <= 10:
                self.editing = key

    def chord(self, keys, **_kwargs):
        if isinstance(keys, str) and keys.lower() == "tab":
            if self.editing is not None:
                self.values[self.editing] = float(self.typed[-1])
            self.editing = None
        elif isinstance(keys, (list, tuple)):
            if keys and str(keys[-1]).lower() == "tab":
                if self.editing is not None:
                    self.values[self.editing] = float(self.typed[-1])
                self.editing = None

    def type_text(self, text, **_kwargs):
        self.typed.append(text)

    def wait(self, _seconds):
        return None

    def move(self, _x, _y):
        return None

    def screenshot(self, **_kwargs):
        raise AssertionError("not used in these tests")


def test_object_api_reuses_the_open_dialog_and_sets_gap():
    op = _FakeOp()
    dialog = CenterMarkDialog.open(op)
    assert dialog.window is op.dialog
    assert op.clicks == []  # already open: no PMI tab / ribbon click
    dialog.settings.expand()
    assert "Gap" in dialog_text(op)
    dialog.settings.dimensions.set_gap(2.0)
    assert op.values["Gap"] == 2.0


def test_object_api_angle_and_ok():
    op = _FakeOp()
    dialog = CenterMarkDialog.open(op)
    dialog.settings.angle.expand()
    dialog.settings.angle.set_value(30)
    assert op.values["Value"] == 30.0
    assert dialog.footer.ok_enabled()
    dialog.footer.ok()
    assert op.open is False
