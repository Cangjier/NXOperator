"""Objects for the NX 2606 **Revolve** dialog.

The module wraps the complete Revolve command as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    revolve = op.open_revolve()          # opens the command when it is not up
    revolve.section.select_connected_curves()
    revolve.axis.vector.set_axis("xc")
    revolve.axis.point.set_point(0, 0, 0)
    revolve.limits.end.set_angle(270)
    revolve.offset.set_mode("two_sided")
    revolve.offset.set_start(2)
    revolve.offset.set_end(6)
    revolve.ok()

Everything here is pure UI automation: OCR finds labels, real pointer and
keyboard events drive the dialog, and no NX SDK is imported.  The object model
mirrors the Revolve dialog observed on Designcenter / NX 2606 (1832x1026):

``Section``, ``Axis`` (``vector`` / ``point``), ``Limits`` (``start`` / ``end`` /
Open Profile Smart Volume), ``Boolean``, ``Offset``, ``Settings`` and the
footer (``Preview`` / ``Show Result`` / ``OK`` / ``Apply`` / ``Cancel``).
"""
from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .pmi import _key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "RevolveDialog",
    "RevolveSection",
    "RevolveAxis",
    "RevolveAxisVector",
    "RevolveAxisPoint",
    "RevolvePointDialog",
    "RevolveVectorDialog",
    "RevolveLimits",
    "RevolveLimit",
    "RevolveBoolean",
    "RevolveOffset",
    "RevolveSettings",
    "RevolveFooter",
    "RevolveMenu",
]


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    compact = "".join(ch for ch in text if not ch.isspace())
    return re.sub(r"^[^0-9A-Za-z\-]+", "", compact)


class RevolveMenu:
    """A popup menu opened from a Revolve dialog control."""

    def __init__(self, dialog: "RevolveDialog", anchor_y: int,
                 lines: Sequence["OcrLine"], close_point: tuple[int, int]) -> None:
        self.dialog = dialog
        self.anchor_y = anchor_y
        self._lines = list(lines)
        self._close_point = close_point
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def _line(self, text: str, *, exact: bool, index: int) -> "OcrLine":
        wanted = _menu_key(text)
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        matches: list["OcrLine"] = []
        for line in ordered:
            seen = _menu_key(line.text)
            if exact:
                if seen == wanted:
                    matches.append(line)
            elif wanted in seen:
                matches.append(line)
        if not matches and exact:
            # NX prefixes some icon-only items with the icon's own label
            # ("xC XC-axis", "Y YC-axis"); the last whitespace token is the
            # actual command name.
            for line in ordered:
                tokens = {_menu_key(token) for token in line.text.split()}
                if wanted and wanted in tokens:
                    matches.append(line)
        if not matches and exact:
            # Icon glyphs may OCR as one or two leading junk tokens
            # ("(0 Absolute CSYS", "快Plane and Vector"); drop them.
            for line in ordered:
                tokens = line.text.split()
                for start in range(1, min(3, len(tokens))):
                    if _menu_key(" ".join(tokens[start:])) == wanted:
                        matches.append(line)
                        break
        if not matches:
            for line in ordered:
                seen = _menu_key(line.text)
                if len(seen) >= 5 and seen and wanted and (
                        wanted.startswith(seen) or seen.startswith(wanted)):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Revolve menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, exact: bool = True, index: int = 0) -> "OcrLine":
        line = self._line(text, exact=exact, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line

    def close(self) -> None:
        if self._open:
            self.dialog.op.click(*self._close_point)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.5)
            self._open = False

    def __enter__(self) -> "RevolveMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _RevolvePart:
    """Base class for Revolve dialog-group objects."""

    def __init__(self, dialog: "RevolveDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    # ------------------------------------------------------------------ OCR
    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_key(line.text) == wanted if exact and not contains
                       else wanted in _key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Revolve label %r not found" % needle)
        return matches[index]

    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 25

    def _control_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # --------------------------------------------------------------- menus
    def open_menu(self, label: str, *, occurrence: int = 0,
                  contains: bool = False, y_span: int = 340,
                  x_pad: int = 360) -> RevolveMenu:
        """Open the dropdown arrow beside *label* and read the popup."""
        self.window.focus()
        self.op.wait(0.2)
        line = self.find(label, exact=not contains, index=occurrence,
                         contains=contains)
        point = (self._arrow_x(), self._control_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        text_lines = self.op.ocr(full_screen=True)
        x0 = self.window.rect.x - x_pad
        x1 = self.window.rect.x + self.window.rect.width + 4
        y0 = line.y + 8
        y1 = line.y + y_span
        popup = [item for item in text_lines
                 if x0 <= item.x <= x1 and y0 <= item.y <= y1]
        if not popup:
            raise LookupError("Revolve menu for %r did not open" % label)
        return RevolveMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True) -> None:
        menu = self.open_menu(label, occurrence=occurrence, contains=contains)
        menu.choose(item, exact=item_exact)

    # -------------------------------------------------------------- numbers
    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, exact: bool = True,
                   settle: float = 0.2) -> "OcrLine":
        line = self.find(label, exact=exact, index=occurrence)
        self.op.double_click(int(line.x + 197),
                             int(line.y + max(4, line.height // 2)))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)
        return line


class RevolveSection(_RevolvePart):
    """Section group: Select Curve, Reverse Direction, Sketch Section, Curve."""

    def expand(self) -> None:
        if any(_key(line.text) == _key("Select Curve")
               or _key("Select Curve") in _key(line.text)
               for line in self.lines()):
            return
        header = self.find("Section")
        self.op.click(*header.center)
        self.op.wait(0.5)

    def count(self) -> int:
        compact = "".join(ch for line in self.lines()
                          for ch in line.text if not ch.isspace())
        match = re.search(r"SelectCurve\(+(\d+)", compact)
        if match:
            return int(match.group(1))
        match = re.search(r"SelectCurve\(+(\d+)", self.text().replace(" ", ""))
        return int(match.group(1)) if match else 0

    def line(self) -> "OcrLine":
        self.expand()
        return self.find("Select Curve", exact=False)

    def activate(self) -> None:
        line = self.line()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def reverse_direction(self) -> None:
        """Click **Reverse Direction** in the Section row."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 97,
                      self._control_y(line))
        self.op.wait(0.5)

    def edit_section(self) -> Window:
        """Click **Sketch Section** (the pencil) to edit the section sketch."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 60,
                      self._control_y(line))
        deadline = _now() + 12.0
        while _now() < deadline:
            sketch = next((w for w in windows()
                           if "Designcenter Sketch" in w.title), None)
            if sketch is not None:
                sketch.focus()
                self.op.wait(2.5)
                return sketch
            time.sleep(0.3)
        raise RuntimeError("RevolveSection.edit_section: sketch window did not appear")

    def curve_rule(self) -> None:
        """Click the **Curve** rule button in the Section row."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 28,
                      self._control_y(line))
        self.op.wait(0.5)

    def activate_origin_curve(self) -> None:
        """Enter the **Specify Origin Curve** selection mode."""
        line = self.find("Specify Origin Curve", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def select_curves_at(self, x: int, y: int) -> int:
        self.op.focus()
        self.op.click(x, y)
        self.op.wait(1.5)
        return self.count()

    def _blue_point(self) -> tuple[int, int] | None:
        self.op.focus()
        self.op.chord("ctrl+f")
        self.op.wait(1.2)
        shot = self.op.screenshot_full()
        main = next((w for w in windows() if "Designcenter Modeling" in w.title),
                    None)
        rect = main.rect if main is not None else self.op.target.rect
        x0 = max(20, rect.x + 40)
        x1 = min(1490, rect.x + rect.width - 360)
        y0 = max(230, rect.y + 240)
        y1 = min(960, rect.y + rect.height - 40)
        points: list[tuple[int, int]] = []
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                if b > 160 and b - r > 50 and b - g > 20:
                    points.append((x, y))
        if not points:
            return None
        points.sort(key=lambda item: (item[1], item[0]))
        return points[len(points) // 2]

    def select_connected_curves(self, *, attempts: int = 4) -> int:
        """Fit the view and click a visible sketch curve."""
        if self.count() > 0:
            return self.count()
        for _ in range(attempts):
            point = self._blue_point()
            if point is None:
                break
            count = self.select_curves_at(*point)
            if count > 0:
                return count
        raise RuntimeError("RevolveSection.select_connected_curves: no curve selected")

    def select_sketch(self) -> None:
        """Select a sketch row from the Part Navigator."""
        self.op.click(18, 344)
        self.op.wait(1.0)
        lines = self.op.ocr(region=(0, 180, 360, 420))
        sketch = next((line for line in lines if _key("Sketch") in _key(line.text)
                       and re.search(r"\(\d+\)", line.text)), None)
        if sketch is None:
            raise LookupError("no Sketch row found in Part Navigator")
        self.op.click(*sketch.center)
        self.op.wait(1.5)


class RevolveVectorDialog:
    """The small **Vector** dialog opened from the Axis row."""

    TITLE = "Vector"

    def __init__(self, dialog: "RevolveDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        """Re-read the dialog window; several vector types change its height."""
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False) -> "OcrLine":
        wanted = _key(needle)
        matches = [line for line in self.lines()
                   if (_key(line.text) == wanted if exact and not contains
                       else wanted in _key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Vector dialog label %r not found" % needle)
        return matches[index]

    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 25

    def open_type_menu(self) -> RevolveMenu:
        line = self.lines()[0]
        # The type field is the first row under the title.
        type_line = next((item for item in sorted(self.lines(), key=lambda i: (i.y, i.x))
                          if item.y > 20), line)
        point = (self._arrow_x(), type_line.y + max(4, type_line.height // 2))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y + 20 <= item.y <= self.window.rect.y + 500]
        if not popup:
            raise LookupError("Vector type menu did not open")
        return RevolveMenu(self.dialog, type_line.y, popup, point)

    def choose_type(self, name: str) -> None:
        menu = self.open_type_menu()
        menu.choose(name)
        self.refresh()

    def reverse(self) -> None:
        line = self.find("Reverse Direction", contains=True)
        self.op.click(*line.center)
        self.op.wait(0.5)

    def set_coefficients(self, x: float, y: float, z: float) -> None:
        """Fill I/J/K after choosing **By Coefficients**."""
        self.refresh()
        cartesian = self.find("Cartesian", contains=True)
        field_x = self.window.rect.x + self.window.rect.width - 85
        for index, value in enumerate((x, y, z)):
            row_y = cartesian.y + 30 + index * 25
            self.op.double_click(int(field_x), int(row_y))
            self.op.wait(0.15)
            self.op.type_text(str(value))
            self.op.chord("enter")
            self.op.wait(0.2)

    def set_expression(self, text: str) -> None:
        line = self.find("Expression", contains=True)
        self.op.click(*line.center)
        self.op.wait(0.2)
        self.op.type_text(text)
        self.op.chord("enter")
        self.op.wait(0.3)

    def set_angle(self, value: float | int | str) -> None:
        line = self.find("Angle", contains=True)
        self.op.double_click(int(line.x + 197),
                             int(line.y + max(4, line.height // 2)))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.chord("enter")
        self.op.wait(0.2)

    def ok(self) -> None:
        self.refresh()
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.2)
        self.dialog.refresh()

    def cancel(self) -> None:
        self.refresh()
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(1.0)
        self.dialog.refresh()


class RevolvePointDialog:
    """The **Point** dialog opened for the axis point."""

    TITLE = "Point"

    def __init__(self, dialog: "RevolveDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def refresh(self) -> None:
        """Re-read the Point dialog window."""
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=2.0)

    def set(self, x: float, y: float, z: float) -> None:
        """Set the point to absolute WCS coordinates and confirm."""
        self.op.set_wcs_point(x, y, z, window=self.window)
        self.op.wait(1.5)
        self.dialog.refresh()

    def choose_type(self, name: str) -> None:
        """Pick a method from the Point type dropdown (read-only helper)."""
        point = (self.window.rect.x + self.window.rect.width - 25,
                 self.window.rect.y + 45)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        full = self.op.ocr(full_screen=True)
        wanted = _key(name)
        for line in sorted(full, key=lambda item: (item.y, item.x)):
            if wanted in _key(line.text) and self.window.rect.x - 360 <= line.x:
                self.op.click(*line.center)
                self.op.wait(0.6)
                return
        raise LookupError("Point type %r not found" % name)

    def cancel(self) -> None:
        self.refresh()
        for line in self.lines():
            if _key(line.text) == _key("Cancel"):
                self.op.click(*line.center)
                self.op.wait(0.8)
                self.dialog.refresh()
                return
        raise LookupError("Point Cancel button not found")


class RevolveAxisVector(_RevolvePart):
    """The Axis **Specify Vector** row."""

    # Popup palette entries, as offsets below the row centre on NX 2606.
    QUICK_METHODS = {
        "inferred": 39, "two_points": 68, "curve_axis": 99,
        "on_curve": 135, "face_normal": 165, "xc": 195, "yc": 228,
        "zc": 261, "-xc": 291, "-yc": 324, "-zc": 357,
        "view_direction": 387, "shortcuts": 417,
    }

    def line(self) -> "OcrLine":
        self.dialog.axis.expand()
        return self.find("Specify Vector")

    def reverse(self) -> None:
        """Toggle **Reverse Direction**."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 100,
                      self._control_y(line))
        self.op.wait(0.5)

    def vector_dialog(self) -> RevolveVectorDialog:
        """Open the **Vector** dialog (the Vector Dialog icon)."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 78,
                      self._control_y(line))
        self.op.wait(1.0)
        for _ in range(25):
            vector = next((w for w in windows()
                           if w.process == "ugraf.exe"
                           and w.title.strip() == "Vector"), None)
            if vector is not None:
                return RevolveVectorDialog(self.dialog, vector)
            time.sleep(0.2)
        raise RuntimeError("RevolveAxisVector.vector_dialog: Vector window did not appear")

    def open_vector_menu(self) -> None:
        """Open the icon-only vector-method palette."""
        line = self.line()
        self.window.focus()
        self.op.click(self._arrow_x(), self._control_y(line))
        self.op.wait(0.9)

    def choose_vector_method(self, method: str) -> None:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.QUICK_METHODS:
            raise ValueError("unknown vector method %r" % method)
        line = self.line()
        self.window.focus()
        arrow_x = self._arrow_x()
        anchor_y = self._control_y(line)
        self.op.click(arrow_x, anchor_y)
        self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + self.QUICK_METHODS[key])
        self.op.wait(0.6)

    def choose_axis(self, axis: str) -> None:
        key = axis.strip().lower()
        if key not in ("xc", "yc", "zc", "-xc", "-yc", "-zc"):
            raise ValueError("unknown axis %r" % axis)
        self.choose_vector_method(key)

    def face_normal(self) -> None:
        self.choose_vector_method("face_normal")

    def current_method(self) -> str:
        """Best effort read of the visible vector method (e.g. ``XC``)."""
        line = self.line()
        for item in self.lines():
            if abs(item.y - line.y) < 20 and item.x > line.x + 200:
                text = item.text.strip()
                if text and _key(text) not in (_key("Specify Vector"),):
                    return text
        return ""


class RevolveAxisPoint(_RevolvePart):
    """The Axis **Specify Point** row."""

    # Popup palette entries, as offsets below the row centre on NX 2606.
    QUICK_METHODS = {
        "inferred": 34, "cursor_location": 64, "existing": 94,
        "end": 124, "control": 164, "intersection": 194,
        "arc_center": 224, "quadrant": 254, "on_curve": 284,
        "on_face": 324, "pole": 354, "spline_defining": 384,
        "shortcuts": 414,
    }

    def line(self) -> "OcrLine":
        self.dialog.axis.expand()
        return self.find("Specify Point")

    def point_dialog(self) -> RevolvePointDialog:
        """Open the **Point** dialog (the Point Dialog icon)."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 84,
                      self._control_y(line))
        self.op.wait(0.8)
        for _ in range(40):
            point = next((w for w in windows()
                          if w.process == "ugraf.exe"
                          and w.title.strip() == "Point"), None)
            if point is not None:
                return RevolvePointDialog(self.dialog, point)
            time.sleep(0.3)
        raise RuntimeError("RevolveAxisPoint.point_dialog: Point window did not appear")

    def set_point(self, x: float, y: float, z: float) -> None:
        """Set the axis point through the Point dialog."""
        point = self.point_dialog()
        point.set(x, y, z)

    def choose_method(self, method: str) -> None:
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.QUICK_METHODS:
            raise ValueError("unknown point method %r" % method)
        line = self.line()
        self.window.focus()
        arrow_x = self._arrow_x()
        anchor_y = self._control_y(line)
        self.op.click(arrow_x, anchor_y)
        self.op.wait(0.9)
        self.op.click(arrow_x - 20, anchor_y + self.QUICK_METHODS[key])
        self.op.wait(0.6)


class RevolveAxis(_RevolvePart):
    """Axis group: vector and point rows."""

    def __init__(self, dialog: "RevolveDialog") -> None:
        super().__init__(dialog)
        self.vector = RevolveAxisVector(dialog)
        self.point = RevolveAxisPoint(dialog)

    def expand(self) -> None:
        lines = self.lines()
        if any(_key("Specify Vector") in _key(line.text) for line in lines):
            return
        header = self.find("Axis")
        self.op.click(*header.center)
        self.op.wait(0.5)


class RevolveLimit(_RevolvePart):
    """One angular limit row (Start or End)."""

    MODES = {
        "value": "Value",
        "symmetric": "Symmetric Value",
        "until_selected": "Until Selected",
    }

    def __init__(self, dialog: "RevolveDialog", which: str) -> None:
        super().__init__(dialog)
        self.which = which
        self._label = "Start" if which == "start" else "End"

    def label_line(self) -> "OcrLine":
        self.dialog.limits.expand()
        # Windows OCR often clips "Start" to "Stat" / "Sat".
        aliases = {
            "start": ("Start", "Stat", "Sat", "Sta", "Sweep"),
            "end": ("End",),
        }[self.which]
        for label in aliases:
            for line in self.lines():
                seen = _key(line.text)
                wanted = _key(label)
                if seen == wanted or (len(seen) >= 3 and wanted in seen):
                    return line
        raise LookupError("Revolve %s limit label not found" % self.which)

    def open_menu(self) -> RevolveMenu:
        line = self.label_line()
        return super().open_menu(line.text.strip(), y_span=220, x_pad=360)

    def set_mode(self, mode: str) -> None:
        key = mode.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.MODES:
            raise ValueError("unknown Revolve limit mode %r" % mode)
        menu = self.open_menu()
        try:
            menu.choose(self.MODES[key])
        finally:
            menu.close()

    def mode(self) -> str | None:
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        label = self.label_line()
        aliases = {_key(value): value for value in self.MODES.values()}
        for line in lines:
            if line.y < label.y - 2:
                continue
            if line.x <= label.x + 40 or line.x >= self.window.rect.x + self.window.rect.width:
                continue
            if line.y > label.y + 30:
                break
            seen = _key(line.text)
            if seen in aliases:
                return aliases[seen]
            for alias, value in aliases.items():
                if len(seen) >= 5 and (alias.startswith(seen) or seen.startswith(alias)):
                    return value
        return None

    def angle_line(self) -> "OcrLine":
        """The Angle label belonging to this limit."""
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        label = self.label_line()
        angles = [line for line in lines
                  if _key(line.text) == _key("Angle") and line.y >= label.y]
        if self.which == "start":
            angles = [line for line in angles
                      if not (line.y > label.y and self._end_y(lines) is not None
                              and line.y > self._end_y(lines))]
        if not angles:
            raise LookupError("no Angle field for %s limit" % self.which)
        if self.which == "end":
            return angles[-1]
        return angles[0]

    def _end_y(self, lines: Sequence["OcrLine"]) -> int | None:
        ends = [line.y for line in lines if _key(line.text) == _key("End")]
        return min(ends) if ends else None

    def set_angle(self, value: float | int | str) -> None:
        line = self.angle_line()
        self.op.double_click(int(line.x + 197),
                             int(line.y + max(4, line.height // 2)))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.25)

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        try:
            labels = " ".join(menu.items)
            wanted = "Hide Shortcuts" if "Show Shortcuts" in labels else "Show Shortcuts"
            menu.choose(wanted)
        finally:
            menu.close()


class RevolveLimits(_RevolvePart):
    """Limits group: Start, End and Open Profile Smart Volume."""

    def __init__(self, dialog: "RevolveDialog") -> None:
        super().__init__(dialog)
        self.start = RevolveLimit(dialog, "start")
        self.end = RevolveLimit(dialog, "end")

    def expand(self) -> None:
        lines = self.lines()
        if any(_key("Open Profile") in _key(line.text) for line in lines):
            return
        header = self.find("Limits")
        self.op.click(*header.center)
        self.op.wait(0.5)

    def set_symmetric(self) -> None:
        self.start.set_mode("symmetric")

    def set_sweep(self, value: float | int | str) -> None:
        """Set the single Angle shown in Symmetric Value mode."""
        self.start.set_angle(value)

    def toggle_open_profile(self) -> None:
        line = self.find("Open Profile Smart Volume", contains=True)
        self.window.focus()
        self.op.click(self.window.rect.x + 16, self._control_y(line))
        self.op.wait(0.4)


class RevolveBoolean(_RevolvePart):
    """Boolean group: operation menu and Select Body row."""

    MODES = {
        "none": "None",
        "unite": "Unite",
        "subtract": "Subtract",
        "intersect": "Intersect",
    }

    def line(self) -> "OcrLine":
        self.expand()
        lines = [line for line in self.lines()
                 if _key(line.text) == _key("Boolean")]
        if not lines:
            raise LookupError("Boolean label not found")
        lines.sort(key=lambda item: (item.y, item.x))
        return lines[-1]

    def expand(self) -> None:
        lines = [line for line in self.lines()
                 if _key(line.text) == _key("Boolean")]
        if len(lines) >= 2:
            return
        lines.sort(key=lambda item: (item.y, item.x))
        self.op.click(*lines[-1].center)
        self.op.wait(0.5)

    def open_menu(self) -> RevolveMenu:
        field = self.line()
        self.window.focus()
        point = (self._arrow_x(), self._control_y(field))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and field.y + 8 <= item.y <= field.y + 220]
        if not popup:
            raise LookupError("Boolean menu did not open")
        return RevolveMenu(self.dialog, field.y, popup, point)

    def set_mode(self, mode: str) -> None:
        key = mode.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.MODES:
            raise ValueError("unknown Boolean mode %r" % mode)
        menu = self.open_menu()
        try:
            menu.choose(self.MODES[key])
        finally:
            menu.close()

    def body_count(self) -> int:
        compact = "".join(ch for line in self.lines()
                          for ch in line.text if not ch.isspace())
        match = re.search(r"SelectBody\(+(\d+)", compact)
        return int(match.group(1)) if match else 0

    def activate_body(self) -> None:
        line = self.find("Select Body", contains=True)
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 21,
                      self._control_y(line))
        self.op.wait(0.5)

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        try:
            labels = " ".join(menu.items)
            wanted = "Hide Shortcuts" if "Show Shortcuts" in labels else "Show Shortcuts"
            menu.choose(wanted)
        finally:
            menu.close()


class RevolveOffset(_RevolvePart):
    """Offset group: mode and Start / End offsets."""

    MODES = {
        "none": "None",
        "two_sided": "Two-Sided",
    }

    def line(self) -> "OcrLine":
        self.expand()
        lines = [line for line in self.lines() if _key(line.text) == _key("Offset")]
        if not lines:
            raise LookupError("Offset label not found")
        lines.sort(key=lambda item: (item.y, item.x))
        return lines[-1]

    def expand(self) -> None:
        lines = [line for line in self.lines()
                 if _key(line.text) == _key("Offset")]
        if len(lines) >= 2:
            return
        lines.sort(key=lambda item: (item.y, item.x))
        self.op.click(*lines[-1].center)
        self.op.wait(0.5)

    def open_menu(self) -> RevolveMenu:
        field = self.line()
        self.window.focus()
        point = (self._arrow_x(), self._control_y(field))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and field.y + 8 <= item.y <= field.y + 220]
        if not popup:
            raise LookupError("Offset menu did not open")
        return RevolveMenu(self.dialog, field.y, popup, point)

    def set_mode(self, mode: str) -> None:
        key = mode.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.MODES:
            raise ValueError("unknown Offset mode %r" % mode)
        menu = self.open_menu()
        try:
            menu.choose(self.MODES[key])
        finally:
            menu.close()

    def _offset_line(self, label: str) -> "OcrLine":
        header = self.line()
        candidates = [line for line in self.lines()
                      if _key(line.text) == _key(label) and line.y > header.y]
        candidates.sort(key=lambda item: (item.y, item.x))
        if not candidates:
            raise LookupError("Offset %s field not found" % label)
        return candidates[0]

    def set_start(self, value: float | int | str) -> None:
        line = self._offset_line("Start")
        self.op.double_click(int(line.x + 197),
                             int(line.y + max(4, line.height // 2)))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.25)

    def set_end(self, value: float | int | str) -> None:
        line = self._offset_line("End")
        self.op.double_click(int(line.x + 197),
                             int(line.y + max(4, line.height // 2)))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.25)


class RevolveSettings(_RevolvePart):
    """Settings group: Body Type and Tolerance."""

    def expand(self) -> None:
        lines = self.lines()
        if any(_key(line.text) == _key("Body Type") for line in lines):
            return
        header = self.find("Settings")
        self.op.click(*header.center)
        self.op.wait(0.7)

    def set_body_type(self, body_type: str) -> None:
        lowered = body_type.strip().lower()
        value = "Sheet" if lowered.startswith("she") else "Solid"
        self.expand()
        menu = super().open_menu("Body Type", y_span=140, x_pad=360)
        try:
            menu.choose(value)
        finally:
            menu.close()

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.set_number("Tolerance", value)


class RevolveFooter(_RevolvePart):
    """Footer controls: Preview, Show Result, OK, Apply, Cancel."""

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        self.window.focus()
        self.op.click(self.window.rect.x + 16, self._control_y(line))
        self.op.wait(0.4)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def _button(self, label: str) -> None:
        line = self.find(label, exact=False)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)

    def ok(self) -> None:
        self._button("OK")

    def apply(self) -> None:
        self._button("Apply")

    def cancel(self) -> None:
        self._button("Cancel")


class RevolveDialog:
    """The whole NX Revolve dialog and its group objects."""

    TITLE = "Revolve"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.section = RevolveSection(self)
        self.axis = RevolveAxis(self)
        self.limits = RevolveLimits(self)
        self.boolean = RevolveBoolean(self)
        self.offset = RevolveOffset(self)
        self.settings = RevolveSettings(self)
        self.footer = RevolveFooter(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "RevolveDialog":
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE),
                        None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Revolve")
            # Command search can take a few seconds to bring the docked
            # dialog up on a busy part; do not give up after the search.
            deadline = _now() + max(timeout, 8.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Revolve dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.window.focus()
        self.op.wait(0.2)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    # ----------------------------------------------------------- title bar
    def reset(self) -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 68,
                      self.window.rect.y + 12)
        self.op.wait(0.8)

    def help(self) -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 42,
                      self.window.rect.y + 12)
        self.op.wait(1.0)

    def close(self) -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 17,
                      self.window.rect.y + 12)
        self.op.wait(0.8)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str) -> None:
        shot = self.op.screenshot_full(path)
        return shot
