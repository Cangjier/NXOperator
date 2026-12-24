"""Objects for the NX 2606 **Face Blend** dialog.

The module wraps every control observed in the Face Blend command interface::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    blend = op.open_face_blend()
    blend.hud.set_face_filter("Single Face")
    blend.faces.face1.select_at(935, 340)
    blend.faces.face2.select_at(930, 520)
    blend.cross_section.orientation.set_mode("Rolling Ball")
    blend.cross_section.width_method.set_mode("Automatic")
    blend.cross_section.shape.set_mode("Circular")
    blend.cross_section.radius_method.set_mode("Constant")
    blend.cross_section.set_radius(5)
    blend.settings.set_tolerance(0.01)
    blend.footer.ok()

Everything is pure UI automation built on OCR, real pointer and keyboard
events; no NX SDK is imported.  The dialog is docked on the right and can
move a few pixels when it is reopened, so every lookup uses the live window
rectangle.  OCR of the dialog happens after the pointer is parked away from
the dialog, otherwise NX tooltips cover the labels.

The controls observed on Designcenter / NX 2606 (1832x1026):

* **Type** - ``Two-face`` / ``Three-face`` / ``Feature Intersection Edge``.
* **Faces** - ``Select Face 1``, ``Select Face 2`` and for Three-face
  ``Select Middle Face``; for Feature Intersection Edge ``Select Edge`` with
  ``Reverse Face 1`` / ``Reverse Face 2``; ``Reverse Direction`` rows.
* **Cross Section** - ``Orientation`` (Rolling Ball / Swept Disc),
  ``Width Method`` (Automatic / Constant / Contact Curve), ``Shape``
  (Circular / Tangent Symmetric / Tangent Asymmetric / Curvature Symmetric /
  Curvature Asymmetric), ``Radius Method`` (Constant / Variable / Limit
  Curve), ``Radius`` and the mode-dependent fields: ``Select Spine Curve``,
  ``Conic Method``, ``Boundary Method``, ``Boundary Radius``,
  ``Center Method``, ``Center Radius``, ``Offset 1/2 Method``,
  ``Offset 1/2 Distance``, ``Rho Method``, ``Rho``, ``Depth Law Type``,
  ``Select Contact Curve 1/2``, ``Law Type``, ``Specify New Location``,
  ``Values along Spine``.
* **Width Limits** - ``Select Sharp Limit Curve`` / ``Select Tangent Limit
  Curve``, their ``Location`` (Face 1 / Face 2).
* **Trim** - ``Trim Blend`` (To All / To Short / To Long / None),
  ``Trim Body to Blend``, ``Sew All Faces``, ``Length Limit`` ->
  ``Enable Length Limit``.
* **Settings** - ``Blend across Tangent Edges``, ``Blend across Sharp
  Edges``, ``Terminate at Sharp Edge``, ``Remove Self-intersections``,
  ``Tolerance``.
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu (``Face Blend (Less)`` / ``(More)``,
  ``Hide/Show Collapsed Groups``, ``Dialog Options``, ``Save Favorite``,
  ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``, ``Help``).
* **Viewport overlays** - the face/edge filter toolbar, the ``...`` selection
  Options window (``Chain Between`` / ``Tangent Angle (Degrees)``) and the
  floating ``Radius`` quick edit box.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "FaceBlendDialog",
    "FaceBlendType",
    "FaceBlendFaces",
    "FaceBlendSelection",
    "FaceBlendHud",
    "FaceBlendHudOptions",
    "FaceBlendCrossSection",
    "FaceBlendWidthLimits",
    "FaceBlendTrim",
    "FaceBlendSettings",
    "FaceBlendFooter",
    "FaceBlendMenu",
    "FaceBlendFavoriteDialog",
    "FaceBlendQuickEdit",
    "FACE_BLEND_TYPES",
    "FACE_BLEND_ORIENTATIONS",
    "FACE_BLEND_WIDTH_METHODS",
    "FACE_BLEND_SHAPES",
    "FACE_BLEND_RADIUS_METHODS",
    "FACE_BLEND_FACE_FILTERS",
    "FACE_BLEND_EDGE_FILTERS",
    "FACE_BLEND_TRIM_BLEND",
    "FACE_BLEND_LOCATIONS",
    "FACE_BLEND_SETTINGS",
    "FACE_BLEND_GEAR_ITEMS",
    "FACE_BLEND_LEVELS",
]


FACE_BLEND_TYPES = ("Two-face", "Three-face", "Feature Intersection Edge")

FACE_BLEND_ORIENTATIONS = ("Rolling Ball", "Swept Disc")

FACE_BLEND_WIDTH_METHODS = ("Automatic", "Constant", "Contact Curve")

FACE_BLEND_SHAPES = (
    "Circular",
    "Tangent Symmetric",
    "Tangent Asymmetric",
    "Curvature Symmetric",
    "Curvature Asymmetric",
)

FACE_BLEND_RADIUS_METHODS = ("Constant", "Variable", "Limit Curve")

FACE_BLEND_FACE_FILTERS = (
    "Single Face",
    "Tangent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
)

FACE_BLEND_EDGE_FILTERS = (
    "Single Edge",
    "Connected Edges",
    "Tangent Edges",
    "Feature Intersection Edges",
)

FACE_BLEND_TRIM_BLEND = ("To All", "To Short", "To Long", "None")

FACE_BLEND_LOCATIONS = ("Face 1", "Face 2")

FACE_BLEND_SETTINGS = (
    "Blend across Tangent Edges",
    "Blend across Sharp Edges",
    "Terminate at Sharp Edge",
    "Remove Self-intersections",
)

FACE_BLEND_GEAR_ITEMS = (
    "Face Blend (More)",
    "Face Blend (Less)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

FACE_BLEND_LEVELS = ("User", "Session")

_DIALOG_BOTTOM = 1018
_HUD_Y = 236
_HUD_FACE_X = 820
_HUD_EDGE_X = 940
_HUD_OPTIONS_X = 1064


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-]+$", "", compact)


def _label_key(text: str) -> str:
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _parse_count(texts: Sequence[str], prefix: str) -> int:
    compact = "".join(ch for line in texts for ch in line if not ch.isspace())
    match = re.search(re.escape(prefix) + r"\(+(\d+)", compact, re.IGNORECASE)
    return int(match.group(1)) if match else 0


def _matches_option(seen: str, option: str) -> bool:
    a = _label_key(seen)
    b = _label_key(option)
    if not a:
        return False
    if a == b:
        return True
    return len(a) >= 5 and (b.startswith(a) or a.startswith(b))


class FaceBlendMenu:
    """A popup menu opened from a Face Blend dialog control."""

    def __init__(self, dialog: "FaceBlendDialog", anchor_y: int,
                 lines: Sequence["OcrLine"], close_point: tuple[int, int]) -> None:
        self.dialog = dialog
        self.anchor_y = anchor_y
        self._lines = list(lines)
        self._close_point = close_point
        self._open = True

    @property
    def items(self) -> list[str]:
        return [line.text.strip() for line in self._lines if line.text.strip()]

    def _line(self, text: str, *, exact: bool = True, index: int = 0) -> "OcrLine":
        wanted = _label_key(text)
        ordered = sorted(self._lines, key=lambda item: (item.y, item.x))
        matches: list["OcrLine"] = []
        for line in ordered:
            seen = _label_key(line.text)
            if (seen == wanted) if exact else (wanted in seen):
                matches.append(line)
        if not matches:
            for line in ordered:
                if _matches_option(line.text, text):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Face Blend menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, index: int = 0) -> "OcrLine":
        line = self._line(text, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line

    def close(self) -> None:
        if self._open:
            # Dismiss the popup by clicking the dialog title bar.  Escape is
            # unsafe when NX has already auto-dismissed the popup (pointer
            # moved away): it would then cancel the whole Face Blend command.
            self.dialog.refresh()
            self.dialog.op.click(self.dialog.window.rect.x + 80,
                                 self.dialog.window.rect.y + 12)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.5)
            self._open = False

    def __enter__(self) -> "FaceBlendMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _FaceBlendPart:
    """Base class for Face Blend dialog-group objects."""

    def __init__(self, dialog: "FaceBlendDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.dialog.refresh()
        self.window = self.dialog.window
        return self.dialog.lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted if exact and not contains
                       else wanted in _label_key(line.text))]
        if not matches and exact:
            matches = [line for line in source if _matches_option(line.text, needle)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Face Blend label %r not found" % needle)
        return matches[index]

    def has(self, needle: str) -> bool:
        try:
            self.find(needle)
        except LookupError:
            return False
        return True

    def locate(self, needle: str, *, exact: bool = False, index: int = 0) -> "OcrLine":
        """Find a label, scrolling the docked dialog down when necessary.

        With several groups expanded the Face Blend dialog is taller than the
        screen and its footer scrolls out of view; NX draws a scrollbar on the
        dialog's right edge.
        """
        try:
            return self.find(needle, exact=exact, index=index)
        except LookupError:
            for _ in range(5):
                self.dialog.scroll(-4)
                try:
                    return self.find(needle, exact=exact, index=index)
                except LookupError:
                    continue
            raise

    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 18

    def _control_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def _checkbox_click(self, line: "OcrLine") -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + 16, self._control_y(line))
        self.op.wait(0.4)

    def _checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in "\u2611\u2612\u2713\u221a"):
            return True
        x0 = self.window.rect.x + 8
        x1 = self.window.rect.x + 45
        y0 = line.y - 4
        y1 = line.y + line.height + 4
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                r, g, b = self.op.pixel(x, y)
                # The NX 2606 tick is a saturated teal (about 0,121,147).
                # Unchecked boxes still have blue-grey border pixels such as
                # (98,98,121), so require both a brighter green/blue and a
                # clearly lower red channel.
                if g > 100 and b > 110 and r < 90:
                    return True
        return False

    def open_menu_y(self, label: str, y_span: int = 320, *, occurrence: int = 0,
                    contains: bool = False) -> FaceBlendMenu:
        self.window.focus()
        self.op.wait(0.2)
        line = self.find(label, exact=not contains, index=occurrence,
                         contains=contains)
        point = self._value_point(line)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 380 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 4 <= item.y <= line.y + y_span]
        if not popup:
            raise LookupError("Face Blend menu for %r did not open" % label)
        return FaceBlendMenu(self.dialog, line.y, popup, point)

    def _value_point(self, line: "OcrLine") -> tuple[int, int]:
        """Click point for a combo box: its value text, right of the label.

        The docked dialog grows a vertical scrollbar when many groups are
        open; the arrow at the far right then sits under the scrollbar.  The
        value text itself always opens the same dropdown.
        """
        for other in self.lines():
            if abs(other.y - line.y) > 10 or other.x <= line.x + 55:
                continue
            if other.x > self.window.rect.x + self.window.rect.width - 45:
                continue
            if re.search(r"[A-Za-z0-9]", other.text):
                return (int(other.center[0]), int(other.center[1]))
        return (int(line.x + 180), self._control_y(line))

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, y_span: int = 320) -> None:
        menu = self.open_menu_y(label, y_span, occurrence=occurrence,
                                contains=contains)
        menu.choose(item)

    def value_of(self, label: str, options: Sequence[str],
                 occurrence: int = 0) -> str | None:
        lines = self.lines()
        labels = [l for l in lines if _label_key(l.text) == _label_key(label)]
        labels.sort(key=lambda item: (item.y, item.x))
        if len(labels) <= occurrence:
            return None
        lab = labels[occurrence]
        for line in lines:
            if abs(line.y - lab.y) > 12 or line.x <= lab.x + 50:
                continue
            for option in options:
                if _matches_option(line.text, option):
                    return option
        return None

    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0) -> "OcrLine":
        lines = self.lines()
        line = self.find(label, index=occurrence, lines=lines)
        value_line = None
        for other in lines:
            if other is line or other.x <= line.x + 40:
                continue
            if abs(other.y - line.y) > 10:
                continue
            if other.x > self.window.rect.x + self.window.rect.width:
                continue
            if re.search(r"\d", other.text):
                value_line = other
                break
        if value_line is not None:
            x, y = int(value_line.center[0]), int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = int(line.y + max(4, line.height // 2))
        self.op.double_click(x, y)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.25)
        return line


class FaceBlendType(_FaceBlendPart):
    """Top-of-dialog type select: Two-face / Three-face / Feature Intersection Edge."""

    def _top_line(self) -> "OcrLine | None":
        lines = self.lines()
        hits = [l for l in lines if l.y < 75 and _label_key(l.text) not in
                ("faceblend", "faces")]
        for line in sorted(hits, key=lambda item: -item.y):
            for option in FACE_BLEND_TYPES:
                if _matches_option(line.text, option):
                    return line
        return None

    def mode(self) -> str | None:
        line = self._top_line()
        if line is None:
            return None
        for option in FACE_BLEND_TYPES:
            if _matches_option(line.text, option):
                return option
        return None

    def menu(self) -> FaceBlendMenu:
        line = self._top_line()
        if line is None:
            raise LookupError("Face Blend type row not found")
        self.window.focus()
        point = (int(line.center[0]), int(line.center[1]))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 380 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y - 20 <= item.y <= line.y + 200]
        if not popup:
            raise LookupError("Face Blend type menu did not open")
        return FaceBlendMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> None:
        self.menu().choose(mode)


class FaceBlendSelection(_FaceBlendPart):
    """A selection row such as ``Select Face 1 (n)``."""

    def __init__(self, dialog: "FaceBlendDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label
        self._prefix = label.replace(" ", "")

    def line(self) -> "OcrLine":
        return self.find(self.label, contains=True)

    def count(self) -> int:
        return _parse_count([line.text for line in self.lines()], self._prefix)

    def activate(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def select_at(self, x: int, y: int, *, settle: float = 1.6) -> int:
        self.activate()
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()


class FaceBlendFaces(_FaceBlendPart):
    """Faces / Edge group."""

    def __init__(self, dialog: "FaceBlendDialog") -> None:
        super().__init__(dialog)
        self.face1 = FaceBlendSelection(dialog, "Select Face 1")
        self.face2 = FaceBlendSelection(dialog, "Select Face 2")
        self.middle = FaceBlendSelection(dialog, "Select Middle Face")
        self.edge = FaceBlendSelection(dialog, "Select Edge")

    def reverse_direction(self, which: int = 1) -> None:
        lines = [l for l in self.lines()
                 if _label_key(l.text) == "reversedirection"]
        lines.sort(key=lambda item: (item.y, item.x))
        if len(lines) < which:
            raise LookupError("Reverse Direction row %d not found" % which)
        self.window.focus()
        self.op.click(*lines[which - 1].center)
        self.op.wait(0.5)

    def reverse_face(self, which: int = 1) -> None:
        line = self.find("Reverse Face %d" % which)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.5)


class FaceBlendHudOptions(_FaceBlendPart):
    """The viewport ``...`` Options window (Chain Between / Tangent Angle)."""

    TITLE = "Options"

    def __init__(self, dialog: "FaceBlendDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def chain_between(self) -> bool:
        for line in self.lines():
            if _label_key(line.text) == "chainbetween":
                return self._checked(line)
        return False

    def toggle_chain_between(self) -> None:
        line = self.find("Chain Between")
        self._checkbox_click(line)

    def tangent_angle(self) -> str | None:
        for line in self.lines():
            if _label_key(line.text) == "tangentangle(degrees)":
                for other in self.lines():
                    if abs(other.y - line.y) <= 8 and other.x > line.x + 80:
                        return other.text.strip()
        return None

    def set_tangent_angle(self, value: float | int | str) -> None:
        lines = self.lines()
        label = next((l for l in lines
                      if _label_key(l.text) == "tangentangle(degrees)"), None)
        if label is None:
            raise LookupError("Tangent Angle field not found")
        self.op.double_click(label.x + 240, label.y + max(3, label.height // 2))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.3)

    def close(self) -> None:
        line = self.find("Close")
        self.op.click(*line.center)
        self.op.wait(0.5)


class FaceBlendHud(_FaceBlendPart):
    """Viewport face/edge filter toolbar and its Options window."""

    def _filter(self, options: Sequence[str], x: int, y: int) -> str | None:
        full = self.op.ocr(region=(650, 205, 640, 60))
        for line in full:
            if abs(line.y - y) <= 22:
                for option in options:
                    if _matches_option(line.text, option):
                        return option
        return None

    def face_filter(self) -> str | None:
        return self._filter(FACE_BLEND_FACE_FILTERS, _HUD_FACE_X, _HUD_Y)

    def edge_filter(self) -> str | None:
        return self._filter(FACE_BLEND_EDGE_FILTERS, _HUD_EDGE_X, _HUD_Y)

    def set_face_filter(self, name: str, *, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.click(_HUD_FACE_X, _HUD_Y)
        self.op.wait(1.2)
        items = self.op.ocr(region=(700, 230, 340, 230))
        if not any(_matches_option(l.text, name) for l in items):
            self.op.wait(0.6)
            items = self.op.ocr(region=(700, 230, 340, 230))
        hit = next((l for l in items
                    if _label_key(l.text) == _label_key(name)), None)
        if hit is None:
            hit = next((l for l in items if _matches_option(l.text, name)), None)
        if hit is None:
            self.op.move(900, 950)
            self.op.chord("escape")
            raise LookupError("face filter %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(settle)

    def set_edge_filter(self, name: str, *, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.click(_HUD_EDGE_X, _HUD_Y)
        self.op.wait(1.2)
        items = self.op.ocr(region=(700, 230, 340, 230))
        if not any(_matches_option(l.text, name) for l in items):
            self.op.wait(0.6)
            items = self.op.ocr(region=(700, 230, 340, 230))
        hit = next((l for l in items
                    if _label_key(l.text) == _label_key(name)), None)
        if hit is None:
            hit = next((l for l in items if _matches_option(l.text, name)), None)
        if hit is None:
            self.op.move(900, 950)
            self.op.chord("escape")
            raise LookupError("edge filter %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(settle)

    def options(self) -> FaceBlendHudOptions:
        self.window.focus()
        self.op.click(_HUD_OPTIONS_X, _HUD_Y)
        self.op.wait(0.8)
        try:
            win = self.op.find_window(FaceBlendHudOptions.TITLE, exact=True,
                                      timeout=4.0)
        except LookupError:
            self.op.click(_HUD_OPTIONS_X + 2, _HUD_Y)
            win = self.op.find_window(FaceBlendHudOptions.TITLE, exact=True,
                                      timeout=4.0)
        return FaceBlendHudOptions(self.dialog, win)


class FaceBlendCrossSection(_FaceBlendPart):
    """Cross Section group with its mode-dependent fields."""

    def orientation(self) -> str | None:
        return self.value_of("Orientation", FACE_BLEND_ORIENTATIONS)

    def width_method(self) -> str | None:
        return self.value_of("Width Method", FACE_BLEND_WIDTH_METHODS)

    def shape(self) -> str | None:
        return self.value_of("Shape", FACE_BLEND_SHAPES)

    def radius_method(self) -> str | None:
        return self.value_of("Radius Method", FACE_BLEND_RADIUS_METHODS)

    def radius_value(self) -> str | None:
        return self._number_value("Radius")

    def _number_value(self, label: str, occurrence: int = 0) -> str | None:
        lines = self.lines()
        labels = [l for l in lines if _label_key(l.text) == _label_key(label)]
        labels.sort(key=lambda item: (item.y, item.x))
        if len(labels) <= occurrence:
            return None
        lab = labels[occurrence]
        for line in lines:
            if abs(line.y - lab.y) <= 10 and line.x > lab.x + 40:
                if re.search(r"\d", line.text):
                    return line.text.strip()
        return None

    def set_orientation(self, name: str) -> None:
        self.choose("Orientation", name)

    def set_width_method(self, name: str) -> None:
        self.choose("Width Method", name)

    def set_shape(self, name: str) -> None:
        self.choose("Shape", name)

    def set_radius_method(self, name: str) -> None:
        self.choose("Radius Method", name)

    def set_radius(self, value: float | int | str) -> None:
        self.set_number("Radius", value)

    # ------------------------------------------------ spine / contact curves
    def spine_count(self) -> int:
        return _parse_count([line.text for line in self.lines()],
                            "SelectSpineCurve")

    def activate_spine_curve(self) -> None:
        line = self.find("Select Spine Curve", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def select_spine_at(self, x: int, y: int) -> int:
        self.activate_spine_curve()
        self.op.click(x, y)
        self.op.wait(1.5)
        return self.spine_count()

    def contact_curve_count(self, which: int = 1) -> int:
        return _parse_count([line.text for line in self.lines()],
                            "SelectContactCurve%d" % which)

    def activate_contact_curve(self, which: int = 1) -> None:
        line = self.find("Select Contact Curve %d" % which, contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def select_contact_curve_at(self, which: int, x: int, y: int) -> int:
        self.activate_contact_curve(which)
        self.op.click(x, y)
        self.op.wait(1.5)
        return self.contact_curve_count(which)

    # ------------------------------------------------------- conditional fields
    def conic_method(self) -> str | None:
        return self.value_of("Conic Method", (
            "Boundary and Center", "Boundary and Rho", "Center and Rho"))

    def set_conic_method(self, name: str) -> None:
        self.choose("Conic Method", name)

    def boundary_method(self) -> str | None:
        return self.value_of("Boundary Method", ("Constant", "Variable"))

    def set_boundary_method(self, name: str) -> None:
        self.choose("Boundary Method", name)

    def boundary_radius_value(self) -> str | None:
        return self._number_value("Boundary Radius")

    def set_boundary_radius(self, value: float | int | str) -> None:
        self.set_number("Boundary Radius", value)

    def center_method(self) -> str | None:
        return self.value_of("Center Method", ("Constant", "Variable"))

    def set_center_method(self, name: str) -> None:
        self.choose("Center Method", name)

    def center_radius_value(self) -> str | None:
        return self._number_value("Center Radius")

    def set_center_radius(self, value: float | int | str) -> None:
        self.set_number("Center Radius", value)

    def offset1_method(self) -> str | None:
        return self.value_of("Offset 1 Method", ("Constant", "Variable"))

    def set_offset1_method(self, name: str) -> None:
        self.choose("Offset 1 Method", name)

    def offset1_distance(self) -> str | None:
        return self._number_value("Offset 1 Distance")

    def set_offset1_distance(self, value: float | int | str) -> None:
        self.set_number("Offset 1 Distance", value)

    def offset2_method(self) -> str | None:
        return self.value_of("Offset 2 Method", ("Constant", "Variable"))

    def set_offset2_method(self, name: str) -> None:
        self.choose("Offset 2 Method", name)

    def offset2_distance(self) -> str | None:
        return self._number_value("Offset 2 Distance")

    def set_offset2_distance(self, value: float | int | str) -> None:
        self.set_number("Offset 2 Distance", value)

    def rho_method(self) -> str | None:
        return self.value_of("Rho Method", ("Constant", "Law"))

    def set_rho_method(self, name: str) -> None:
        self.choose("Rho Method", name)

    def rho(self) -> str | None:
        return self._number_value("Rho")

    def set_rho(self, value: float | int | str) -> None:
        self.set_number("Rho", value)

    def law_type(self) -> str | None:
        return self.value_of("Law Type", FACE_BLEND_LAW_TYPES)

    def set_law_type(self, name: str) -> None:
        self.choose("Law Type", name)

    def depth_law_type(self) -> str | None:
        return self.value_of("Depth Law Type", FACE_BLEND_LAW_TYPES)

    def set_depth_law_type(self, name: str) -> None:
        self.choose("Depth Law Type", name)

    def specify_new_location(self) -> None:
        line = self.find("Specify New Location", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)


FACE_BLEND_LAW_TYPES = (
    "Constant",
    "Linear",
    "Quadratic",
    "Multi-transition",
    "User Defined",
)


class FaceBlendWidthLimits(_FaceBlendPart):
    """Width Limits group: sharp / tangent limit curves and their locations."""

    def expanded(self) -> bool:
        return self.has("Select Sharp Limit Curve")

    def expand(self) -> None:
        if self.expanded():
            return
        line = self.find("Width Limits")
        self.window.focus()
        self.op.click(line.x + 8, self._control_y(line))
        self.op.wait(0.8)

    def collapse(self) -> None:
        if not self.expanded():
            return
        line = self.find("Width Limits")
        self.window.focus()
        self.op.click(line.x + 8, self._control_y(line))
        self.op.wait(0.8)

    def _count(self, which: str) -> int:
        self.expand()
        prefix = ("SelectSharpLimitCurve" if which == "sharp"
                  else "SelectTangentLimitCurve")
        return _parse_count([line.text for line in self.lines()], prefix)

    def sharp_limit_curve_count(self) -> int:
        return self._count("sharp")

    def tangent_limit_curve_count(self) -> int:
        return self._count("tangent")

    def activate(self, which: str) -> None:
        label = ("Select Sharp Limit Curve" if which == "sharp"
                 else "Select Tangent Limit Curve")
        line = self.find(label, contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)

    def select_at(self, which: str, x: int, y: int) -> int:
        self.activate(which)
        self.op.click(x, y)
        self.op.wait(1.5)
        return self._count(which)

    def location(self, which: int = 1) -> str | None:
        self.expand()
        return self.value_of("Location", FACE_BLEND_LOCATIONS,
                             occurrence=which - 1)

    def set_location(self, which: int, name: str) -> None:
        self.expand()
        self.choose("Location", name, occurrence=which - 1)


class FaceBlendTrim(_FaceBlendPart):
    """Trim group with Trim Blend, checkboxes and the Length Limit subgroup."""

    def expanded(self) -> bool:
        return self.has("Trim Blend")

    def expand(self) -> None:
        if self.expanded():
            return
        settings = self.find("Settings")
        self.window.focus()
        self.op.click(self.window.rect.x + 12, settings.y - 23)
        self.op.wait(0.8)

    def collapse(self) -> None:
        if not self.expanded():
            return
        line = self.find("Trim Blend")
        self.window.focus()
        self.op.click(self.window.rect.x + 12, line.y - 28)
        self.op.wait(0.8)

    def trim_blend(self) -> str | None:
        self.expand()
        return self.value_of("Trim Blend", FACE_BLEND_TRIM_BLEND)

    def set_trim_blend(self, name: str) -> None:
        self.expand()
        self.choose("Trim Blend", name)

    def trim_body_to_blend(self) -> bool:
        self.expand()
        return self._checked(self.find("Trim Body to Blend"))

    def toggle_trim_body_to_blend(self) -> None:
        self.expand()
        self._checkbox_click(self.find("Trim Body to Blend"))

    def sew_all_faces(self) -> bool:
        self.expand()
        return self._checked(self.find("Sew All Faces"))

    def toggle_sew_all_faces(self) -> None:
        self.expand()
        self._checkbox_click(self.find("Sew All Faces"))

    # ---------------------------------------------------------- Length Limit
    def length_limit_expanded(self) -> bool:
        return self.has("Enable Length Limit")

    def expand_length_limit(self) -> None:
        if self.length_limit_expanded():
            return
        line = self.find("Length Limit")
        self.window.focus()
        self.op.click(line.x + 8, self._control_y(line))
        self.op.wait(0.8)

    def collapse_length_limit(self) -> None:
        if not self.length_limit_expanded():
            return
        line = self.find("Enable Length Limit")
        self.window.focus()
        self.op.click(self.window.rect.x + 12, line.y - 25)
        self.op.wait(0.8)

    def length_limit_enabled(self) -> bool:
        self.expand()
        self.expand_length_limit()
        return self._checked(self.find("Enable Length Limit"))

    def enable_length_limit(self) -> None:
        self.expand_length_limit()
        line = self.find("Enable Length Limit")
        if not self._checked(line):
            self._checkbox_click(line)

    def disable_length_limit(self) -> None:
        self.expand_length_limit()
        line = self.find("Enable Length Limit")
        if self._checked(line):
            self._checkbox_click(line)


class FaceBlendSettings(_FaceBlendPart):
    """Settings group: four check boxes and Tolerance."""

    def expanded(self) -> bool:
        return self.has("Blend across Tangent Edges")

    def expand(self) -> None:
        if self.expanded():
            return
        line = self.find("Settings")
        self.window.focus()
        self.op.click(line.x + 8, self._control_y(line))
        self.op.wait(0.8)

    def collapse(self) -> None:
        if not self.expanded():
            return
        line = self.find("Settings")
        self.window.focus()
        self.op.click(line.x + 8, self._control_y(line))
        self.op.wait(0.8)

    def checkbox(self, label: str) -> bool:
        self.expand()
        return self._checked(self.find(label))

    def toggle(self, label: str) -> None:
        self.expand()
        self._checkbox_click(self.find(label))

    def tolerance(self) -> str | None:
        self.expand()
        lines = self.lines()
        label = next((l for l in lines if _label_key(l.text) == "tolerance"), None)
        if label is None:
            self.dialog.scroll_to_bottom()
            lines = self.lines()
            label = next((l for l in lines
                          if _label_key(l.text) == "tolerance"), None)
            self.dialog.scroll_to_top()
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 10 and line.x > label.x + 40:
                return line.text.strip()
        return None

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        try:
            self.set_number("Tolerance", value)
        except LookupError:
            self.dialog.scroll_to_bottom()
            self.set_number("Tolerance", value)
            self.dialog.scroll_to_top()


class FaceBlendFooter(_FaceBlendPart):
    """Footer: Preview / Show Result / OK / Apply / Cancel."""

    def preview_enabled(self) -> bool:
        line = self.locate("Preview")
        checked = self._checked(line)
        self.dialog.scroll_to_top()
        return checked

    def toggle_preview(self) -> None:
        self._checkbox_click(self.locate("Preview"))
        self.dialog.scroll_to_top()

    def show_result(self) -> None:
        line = self.locate("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def _button(self, label: str) -> None:
        line = self.locate(label, exact=False)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.2)

    def ok(self) -> None:
        self._button("OK")

    def apply(self) -> None:
        self._button("Apply")
        self.dialog.scroll_to_top()

    def cancel(self) -> None:
        self._button("Cancel")


class FaceBlendFavoriteDialog(_FaceBlendPart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "FaceBlendDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        # Like the docked dialog, the favorite window can report only its
        # header height while the form is fully visible; read the rectangle
        # plus the form below it.
        x, y = self.window.rect.x, max(0, self.window.rect.y)
        width = self.window.rect.width
        height = min(1026 - y, 460)
        return self.op.ocr(region=(x, y, width, height))

    def _field_line(self, label: str) -> "OcrLine":
        matches = [line for line in self.lines()
                   if _label_key(line.text) == _label_key(label)]
        if not matches:
            raise LookupError("favorite field %r not found" % label)
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def _fill(self, label: str, text: str) -> None:
        line = self._field_line(label)
        self.window.focus()
        self.op.click(self.window.rect.x + 200, self._control_y(line))
        self.op.wait(0.2)
        self.op.chord("ctrl+a")
        self.op.wait(0.1)
        self.op.type_text(text)
        self.op.wait(0.2)

    def level(self) -> str | None:
        for line in self.lines():
            if _label_key(line.text) == "level":
                for other in self.lines():
                    if abs(other.y - line.y) <= 8 and other.x > line.x + 80:
                        for option in FACE_BLEND_LEVELS:
                            if _matches_option(other.text, option):
                                return option
        return None

    def set_level(self, name: str) -> None:
        line = self._field_line("Level")
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 18,
                      self._control_y(line))
        self.op.wait(0.8)
        items = self.op.ocr(region=(self.window.rect.x - 10, line.y - 20,
                                    self.window.rect.width + 40, 160))
        hit = next((l for l in items if _matches_option(l.text, name)), None)
        if hit is None:
            raise LookupError("favorite level %r not found" % name)
        self.op.click(*hit.center)
        self.op.wait(0.5)

    def set_name(self, text: str) -> None:
        self._fill("Name", text)

    def set_description(self, text: str) -> None:
        self._fill("Description", text)

    def ok(self) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(1.0)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(0.8)


class FaceBlendQuickEdit:
    """The floating ``Radius`` popup shown near a picked face."""

    def __init__(self, dialog: "FaceBlendDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lines(self) -> list["OcrLine"]:
        self.dialog.refresh()
        full = self.op.ocr(full_screen=True)
        out = []
        for line in full:
            if line.x > self.dialog.window.rect.x - 20:
                continue
            if _label_key(line.text) == "radius":
                out.append(line)
        return out

    def _value_line(self) -> "OcrLine | None":
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        if not lines:
            return None
        label = lines[0]
        patch = self.op.ocr(region=(label.x + label.width - 4, label.y - 6,
                                    max(80, 180), label.height + 12))
        numbers = [item for item in patch if re.search(r"\d", item.text)]
        if not numbers:
            return None
        return sorted(numbers, key=lambda item: (item.y, item.x))[0]

    def radius(self) -> str | None:
        line = self._value_line()
        return line.text.strip() if line is not None else None

    def set_radius(self, value: float | int | str) -> None:
        line = self._value_line()
        if line is None:
            raise LookupError("quick Radius field not found")
        self.op.double_click(*line.center)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.4)


class FaceBlendDialog:
    """The whole NX Face Blend dialog and its group objects."""

    TITLE = "Face Blend"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = FaceBlendType(self)
        self.faces = FaceBlendFaces(self)
        self.hud = FaceBlendHud(self)
        self.cross_section = FaceBlendCrossSection(self)
        self.width_limits = FaceBlendWidthLimits(self)
        self.trim = FaceBlendTrim(self)
        self.settings = FaceBlendSettings(self)
        self.footer = FaceBlendFooter(self)
        self.quick_edit = FaceBlendQuickEdit(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 25.0) -> "FaceBlendDialog":
        """Return the open Face Blend dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            op.chord("escape")
            op.wait(0.4)
            # Home > Base > Edge Blend / Face Blend split button.  The arrow
            # opens the command list; choosing Face Blend selects (and on this
            # build starts) the command.  Command search is deliberately not
            # used here: "Face Blend" also matches "Aesthetic Face Blend", and
            # when a dialog is open the search popup OCR can pick the wrong
            # row.
            op.click(414, 120)
            op.wait(0.8)
            hit = None
            for _ in range(3):
                items = op.ocr(region=(200, 60, 500, 300))
                hit = next((line for line in items
                            if line.text.strip() == "Face Blend"), None)
                if hit is not None:
                    break
                op.wait(0.5)
            if hit is not None:
                op.click(*hit.center)
                op.wait(0.6)
            else:
                op.chord("escape")
                op.wait(0.3)
            # Choosing the menu item switches the split button; a click on
            # the main button starts the command if it did not start already.
            for _ in range(8):
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
            if existing is None:
                op.click(413, 100)
            deadline = _now() + max(timeout, 4.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Face Blend dialog did not appear")
        existing.focus()
        op.scroll(30, at=(existing.rect.x + existing.rect.width // 2, 400))
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        # Right after the command starts NX may briefly drop the docked
        # window from enumeration while it initialises; retry instead of
        # failing the whole read.
        deadline = _now() + 8.0
        while True:
            try:
                self.window = self.op.find_window(self.TITLE, exact=True,
                                                  timeout=1.0)
                return
            except LookupError:
                if _now() >= deadline:
                    raise
                time.sleep(0.25)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def lines(self) -> list["OcrLine"]:
        """OCR the whole dialog column after parking the pointer away.

        The docked window reports only its header height while groups are
        expanded, so the column is read down to ``_DIALOG_BOTTOM``.  NX
        tooltips appear under the pointer and cover labels; moving the
        pointer to the empty viewport corner first keeps OCR stable.
        """
        self.refresh()
        self.op.move(900, 950)
        self.op.wait(0.28)
        x = self.window.rect.x
        y = max(0, self.window.rect.y)
        width = self.window.rect.width
        height = min(1026 - y, _DIALOG_BOTTOM + 8)
        region = (x, y, width, height)
        lines = self.op.ocr(region=region)
        return [line for line in lines
                if x - 8 <= line.x <= x + width + 8 and line.y <= _DIALOG_BOTTOM]

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> FaceBlendMenu:
        """Open the title-bar gear (Dialog Options)."""
        self.refresh()
        self.window.focus()
        point = (self.window.rect.x + 10, self.window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [line for line in full
                 if self.window.rect.x - 80 <= line.x <=
                 self.window.rect.x + self.window.rect.width + 180
                 and self.window.rect.y - 20 <= line.y <= self.window.rect.y + 340]
        return FaceBlendMenu(self, 0, popup, point)

    def mode(self) -> str:
        """Return ``"more"`` or ``"less"`` for the dialog layout."""
        keys = {_label_key(line.text) for line in self.lines()}
        return "more" if "widthlimits" in keys else "less"

    def set_dialog_mode(self, mode: str) -> None:
        wanted = mode.strip().lower()
        if wanted == "more":
            self.open_dialog_options().choose("Face Blend (More)")
        elif wanted == "less":
            self.open_dialog_options().choose("Face Blend (Less)")
        else:
            raise ValueError("dialog mode must be 'more' or 'less'")
        self.op.wait(0.5)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_dialog_options()
        items = menu.items
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if any(_menu_key(item) == _menu_key(name) for item in items):
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> "FaceBlendFavoriteDialog | None":
        self.open_dialog_options().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(FaceBlendFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return FaceBlendFavoriteDialog(self, win)

    def save_favorite_as(self) -> FaceBlendFavoriteDialog:
        self.open_dialog_options().choose("Save Favorite As")
        win = self.op.find_window(FaceBlendFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return FaceBlendFavoriteDialog(self, win)

    def collapse_dialog(self) -> None:
        self.open_dialog_options().choose("Collapse Dialog")
        self.op.wait(0.6)

    def restore_dialog(self) -> None:
        """Double-click the collapsed title bar to expand the dialog again."""
        self.refresh()
        self.window.focus()
        self.op.double_click(self.window.rect.x + 100,
                             self.window.rect.y + 12)
        self.op.wait(1.0)

    def reset(self) -> None:
        self.open_dialog_options().choose("Reset")
        self.op.wait(0.8)
        self.refresh()

    def help(self) -> None:
        self.open_dialog_options().choose("Help")
        self.op.wait(1.5)

    def scroll(self, notches: int, *, at: tuple[int, int] | None = None) -> None:
        """Scroll the dialog column with the wheel (positive = toward top)."""
        self.refresh()
        self.window.focus()
        top = max(0, self.window.rect.y)
        bottom = top + max(40, self.window.rect.height)
        # Stay inside the docked window even when it is compact; a wheel
        # event below it belongs to the graphics view and zooms the model.
        y = min(600, max(top + 80, bottom - 80))
        point = at if at is not None else (
            self.window.rect.x + self.window.rect.width // 2, y)
        self.op.scroll(notches, at=point)
        self.op.wait(0.5)

    def scroll_to_top(self) -> None:
        self.scroll(30)

    def scroll_to_bottom(self) -> None:
        self.scroll(-30)

    def close(self) -> None:
        """Close the dialog with the title-bar X (same as Cancel)."""
        self.refresh()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 24,
                      self.window.rect.y + 12)
        self.op.wait(0.8)

    # -------------------------------------------------------------- helpers
    def select_face1_at(self, x: int, y: int) -> int:
        return self.faces.face1.select_at(x, y)

    def select_face2_at(self, x: int, y: int) -> int:
        return self.faces.face2.select_at(x, y)

    def select_middle_face_at(self, x: int, y: int) -> int:
        return self.faces.middle.select_at(x, y)

    def select_edge_at(self, x: int, y: int) -> int:
        return self.faces.edge.select_at(x, y)

    def expand_groups(self) -> None:
        """Expand Width Limits, Trim and Settings."""
        self.width_limits.expand()
        self.trim.expand()
        self.settings.expand()

    def collapse_groups(self) -> None:
        """Collapse Settings, Trim and Width Limits."""
        self.settings.collapse()
        self.trim.collapse()
        self.width_limits.collapse()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
