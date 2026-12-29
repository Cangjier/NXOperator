"""Objects for the NX 2606 **Extrude** dialog.

The module wraps every control of the Extrude command as an object so UI
walkthroughs and regression tests read like the dialog itself::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    extrude = op.open_extrude()          # opens the command when it is not up
    extrude.section.select_connected_curves()
    extrude.limits.end.set_mode("Value")
    extrude.limits.end.set_distance(20)
    extrude.boolean.set_mode("Unite")
    extrude.draft.set_mode("From Section")
    extrude.draft.set_angle(5)
    extrude.offset.set_mode("Symmetric")
    extrude.offset.set_offset(2)
    extrude.settings.set_tolerance(0.01)
    extrude.ok()

Everything here is pure UI automation: OCR locates labels, real pointer and
keyboard events drive the dialog, and no NX SDK is imported.  The object model
mirrors the dialog groups observed on Designcenter / NX 2606 (1832x1026):

``Section``, ``Direction``, ``Limits``, ``Boolean``, ``Draft``, ``Offset``,
``Settings``, the footer (``Preview`` / ``Show Result`` / ``OK`` / ``Apply`` /
``Cancel``) and the title bar (Dialog Options / Reset / Help / Close).

Docked dialog panels can be moved by the user, so every label is looked up in
the dialog window's own OCR instead of at fixed screen coordinates.  Controls
that open a menu are identified by their label and the menu is read/clicked
from a full-screen OCR pass, because NX draws those popups over the viewport
and they are not separate HWNDs.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Iterable, Sequence

from .measure import Image
from .pmi import _key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "ExtrudeDialog",
    "ExtrudeSection",
    "ExtrudeDirection",
    "ExtrudeLimits",
    "ExtrudeLimit",
    "ExtrudeBoolean",
    "ExtrudeDraft",
    "ExtrudeOffset",
    "ExtrudeSettings",
    "ExtrudeFooter",
    "ExtrudeMenu",
]


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    """Comparison key for popup items, ignoring OCR decoration.

    NX draws small arrows/check marks inside menu rows and the OCR backend
    sometimes returns them as leading ``|`` / ``→`` characters.  Signs such as
    a leading ``-`` are meaningful for the axis entries and are preserved.
    """
    compact = "".join(ch for ch in text if not ch.isspace())
    return re.sub(r"^[^0-9A-Za-z\-]+", "", compact)


class ExtrudeMenu:
    """A popup menu opened from an Extrude dialog control.

    ``items`` contains every OCR line observed below the anchor control while
    the popup was open.  It can include the panel rows that remain visible
    underneath the popup; :meth:`choose` always uses an exact match and the
    first (topmost) row, which is the popup entry when NX opens menus below
    the control on this layout.
    """

    def __init__(self, dialog: "ExtrudeDialog", anchor_y: int,
                 lines: Sequence["OcrLine"], close_point: tuple[int, int]) -> None:
        self.dialog = dialog
        self.anchor_y = anchor_y
        self._lines = list(lines)
        self._close_point = close_point
        self._open = True

    @property
    def items(self) -> list[str]:
        """Texts of the visible popup/panel lines, ordered top to bottom."""
        return [line.text.strip() for line in self._lines
                if line.text.strip()]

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
            for line in ordered:
                seen = _menu_key(line.text)
                if len(seen) >= 5 and (wanted.startswith(seen) or seen.startswith(wanted)):
                    matches.append(line)
        if not matches and not exact:
            for line in ordered:
                seen = _menu_key(line.text)
                if len(seen) >= 5 and (wanted.startswith(seen) or seen.startswith(wanted)):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Extrude menu item %r not found; visible items: %s"
                % (text, ", ".join(self.items)[:300]))
        return matches[index]

    def choose(self, text: str, *, exact: bool = True, index: int = 0) -> "OcrLine":
        """Click the menu item called *text* and close the popup."""
        line = self._line(text, exact=exact, index=index)
        self.dialog.op.click(*line.center)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.6)
        self._open = False
        return line

    def close(self) -> None:
        """Close the popup without choosing an item."""
        if self._open:
            self.dialog.op.click(*self._close_point)
            self.dialog.op.move(900, 950)
            self.dialog.op.wait(0.5)
            self._open = False

    def __enter__(self) -> "ExtrudeMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _ExtrudePart:
    """Base class for dialog-group objects."""

    def __init__(self, dialog: "ExtrudeDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    # ------------------------------------------------------------------ OCR
    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_key(line.text) == wanted if exact and not contains
                       else wanted in _key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Extrude label %r not found" % needle)
        return matches[index]

    def _field_line(self, label: str, *, occurrence: int = 0,
                    contains: bool = False) -> "OcrLine":
        return self.find(label, exact=not contains, index=occurrence,
                         contains=contains)

    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 18

    def _control_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # --------------------------------------------------------------- menus
    def open_menu(self, label: str, *, occurrence: int = 0,
                  contains: bool = False, y_span: int = 340,
                  x_pad: int = 340) -> ExtrudeMenu:
        """Open the dropdown arrow beside *label* and read the popup."""
        self.window.focus()
        self.op.wait(0.2)
        line = self._field_line(label, occurrence=occurrence, contains=contains)
        point = (self._arrow_x(), self._control_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        # NX's option tooltips sit on top of the popup and hide the first
        # entries.  Moving the pointer away keeps the popup open and makes
        # the whole list readable.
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
            raise LookupError("Extrude menu for %r did not open" % label)
        return ExtrudeMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True,
               y_span: int = 340, x_pad: int = 340) -> None:
        menu = self.open_menu(label, occurrence=occurrence, contains=contains,
                              y_span=y_span, x_pad=x_pad)
        menu.choose(item, exact=item_exact)

    # -------------------------------------------------------------- numbers
    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, exact: bool = True,
                   settle: float = 0.2) -> "OcrLine":
        """Fill the numeric field to the right of *label*.

        NX's modal edit fields select their contents on double-click, which is
        more reliable than Ctrl+A, so the value is replaced the same way the
        rest of the library does it.
        """
        line = self.find(label, exact=exact, index=occurrence)
        self.op.double_click(int(line.x + 197),
                             int(line.y + max(4, line.height // 2)))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)
        return line


class ExtrudeSection(_ExtrudePart):
    """Section group: Select Curve, Edit Section, and the Curve rule button."""

    def count(self) -> int:
        """Number of curves or sketches currently in the section."""
        compact = "".join(ch for line in self.lines()
                          for ch in line.text if not ch.isspace())
        match = re.search(r"SelectCurve\(+(\d+)", compact)
        if match:
            return int(match.group(1))
        match = re.search(r"SelectCurve\(+(\d+)", self.text().replace(" ", ""))
        return int(match.group(1)) if match else 0

    def line(self) -> "OcrLine":
        return self.find("Select Curve", exact=False)

    def activate(self) -> None:
        """Put keyboard/mouse focus on the Select Curve row."""
        line = self.line()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def edit_section(self) -> Window:
        """Click **Sketch Section** (the pencil) to edit the section sketch."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 62,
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
        raise RuntimeError("ExtrudeSection.edit_section: sketch window did not appear")

    def curve_rule(self) -> None:
        """Click the **Curve** rule button in the Section row."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 30,
                      self._control_y(line))
        self.op.wait(0.5)

    def select_curves_at(self, x: int, y: int) -> int:
        """Click a curve in the viewport and return the new section count."""
        self.op.focus()
        self.op.click(x, y)
        self.op.wait(1.5)
        return self.count()

    def _blue_point(self) -> tuple[int, int] | None:
        self.op.focus()
        self.op.chord("ctrl+f")
        self.op.wait(1.2)
        shot = self.op.screenshot_full()
        # screenshot_full() without a path keeps the pixels in memory and
        # leaves Shot.path None; decode those pixels instead of a file.
        image = Image(shot.width, shot.height, shot.rgb)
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
                r, g, b = image.pixel(x, y)
                if b > 160 and b - r > 50 and b - g > 20:
                    points.append((x, y))
        if not points:
            return None
        points.sort(key=lambda item: (item[1], item[0]))
        return points[len(points) // 2]

    def select_connected_curves(self, *, attempts: int = 4) -> int:
        """Fit the view and click a visible sketch curve.

        With the default **Infer Curves** rule NX selects the whole connected
        loop from one curve.  The method is deliberately idempotent: an
        already-populated section is left alone.
        """
        if self.count() > 0:
            return self.count()
        for _ in range(attempts):
            point = self._blue_point()
            if point is None:
                break
            count = self.select_curves_at(*point)
            if count > 0:
                return count
        raise RuntimeError("ExtrudeSection.select_connected_curves: no curve selected")

    def select_sketch(self) -> None:
        """Open the Part Navigator and select the sketch feature.

        Useful when a sketch is hidden in the viewport after an earlier
        feature consumed it.  The row is addressed by OCR, not by a fixed
        coordinate.
        """
        # Part Navigator is the left-dock resource-bar icon at this position
        # on the recorded 1832x1026 layout.
        self.op.click(18, 344)
        self.op.wait(1.0)
        lines = self.op.ocr(region=(0, 180, 360, 420))
        sketch = next((line for line in lines if _key("Sketch") in _key(line.text)
                       and re.search(r"\(\d+\)", line.text)), None)
        if sketch is None:
            raise LookupError("no Sketch row found in Part Navigator")
        self.op.click(*sketch.center)
        self.op.wait(1.5)


class ExtrudeDirection(_ExtrudePart):
    """Direction group: Specify Vector, Vector Dialog, Reverse Direction."""

    def line(self) -> "OcrLine":
        return self.find("Specify Vector")

    def reverse(self) -> None:
        """Toggle the **Reverse Direction** button."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 105,
                      self._control_y(line))
        self.op.wait(0.5)

    def vector_dialog(self) -> Window:
        """Open the full **Vector** dialog (the Vector Dialog button)."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 73,
                      self._control_y(line))
        self.op.wait(1.0)
        # The Vector dialog is a separate top-level NX window.
        for _ in range(20):
            vector = next((w for w in windows()
                           if w.process == "ugraf.exe" and w.title.strip() == "Vector"),
                          None)
            if vector is not None:
                return vector
            time.sleep(0.2)
        raise RuntimeError("ExtrudeDirection.vector_dialog: Vector window did not appear")

    def face_normal(self) -> None:
        """Activate the current Face/Plane Normal vector picker."""
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 41,
                      self._control_y(line))
        self.op.wait(0.5)

    def open_vector_menu(self) -> ExtrudeMenu:
        """Open the vector-method palette (the small arrow at the far right)."""
        return self.open_menu("Specify Vector", y_span=430, x_pad=360)

    # The icon-only entries of the vector palette are at fixed offsets from
    # the clicked button on the recorded NX 2606 layout.  Text-labelled axes
    # are chosen through OCR; the method entries use these offsets.
    _METHOD_OFFSETS = {
        "inferred": 48,
        "two_points": 68,
        "curve_axis": 88,
        "on_curve": 128,
        "face_normal": 148,
    }

    def choose_vector_method(self, method: str) -> None:
        """Choose an icon-only vector method from the palette.

        ``method`` is one of ``inferred``, ``two_points``, ``curve_axis``,
        ``on_curve`` or ``face_normal``.
        """
        key = method.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self._METHOD_OFFSETS:
            raise ValueError("unknown vector method %r" % method)
        line = self.line()
        self.window.focus()
        arrow_x = self._arrow_x()
        anchor_y = self._control_y(line)
        self.op.click(arrow_x, anchor_y)
        self.op.wait(0.9)
        self.op.click(arrow_x - 10, anchor_y + self._METHOD_OFFSETS[key])
        self.op.wait(0.6)

    def choose_axis(self, axis: str) -> None:
        """Choose one of ``XC``, ``YC``, ``ZC``, ``-XC``, ``-YC``, ``-ZC``."""
        menu = self.open_vector_menu()
        try:
            menu.choose(axis, exact=False)
        finally:
            menu.close()


class ExtrudeLimit(_ExtrudePart):
    """One limit row (Start or End) with its mode menu and distance field."""

    MODES = {
        "start": {
            "value": "Value",
            "symmetric": "Symmetric Value",
            "until_next": "Until Next",
            "until_selected": "Until Selected",
            "until_extended": "Until Extended",
            "offset_from_selected": "Offset from Selected",
            "through_all": "Through All",
        },
        "end": {
            "value": "Value",
            "from_start": "Value from Start Limit",
            "symmetric": "Symmetric Value",
            "until_next": "Until Next",
            "until_selected": "Until Selected",
            "until_extended": "Until Extended",
            "offset_from_selected": "Offset from Selected",
            "through_all": "Through All",
        },
    }

    def __init__(self, dialog: "ExtrudeDialog", which: str) -> None:
        super().__init__(dialog)
        self.which = which
        self._label = "Start" if which == "start" else "End"

    def label_line(self) -> "OcrLine":
        for label in (self._label, "Width"):
            try:
                return self.find(label)
            except LookupError:
                continue
        raise LookupError("Extrude %s limit label not found" % self.which)

    def open_menu(self) -> ExtrudeMenu:
        line = self.label_line()
        return super().open_menu(line.text.strip(), y_span=300, x_pad=360)

    def set_mode(self, mode: str) -> None:
        """Choose a limit mode by its key, e.g. ``"until_next"``."""
        key = mode.strip().lower().replace(" ", "_").replace("-", "_")
        modes = self.MODES[self.which]
        if key not in modes:
            raise ValueError("%s does not support limit mode %r" % (self.which, mode))
        menu = self.open_menu()
        try:
            menu.choose(modes[key])
        finally:
            menu.close()

    def mode(self) -> str | None:
        """Read back the visible mode label (best effort)."""
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        label = self.label_line()
        aliases = {_key(value): value for value in
                   set(self.MODES["start"].values()) |
                   set(self.MODES["end"].values())}
        # The mode control is the line to the right of the Start/End label.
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
            # OCR can truncate the control text ("Offset from Sele", ...).
            for alias, value in aliases.items():
                if len(seen) >= 5 and (alias.startswith(seen) or seen.startswith(alias)):
                    return value
        return None

    def distance_line(self) -> "OcrLine":
        """The Distance label belonging to this limit."""
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        label = self.label_line()
        other = "End" if self.which == "start" else "Start"
        other_lines = [line for line in lines if _key(line.text) == _key(other)
                       and line.y > label.y]
        upper = other_lines[0].y if other_lines else self.window.rect.y + self.window.rect.height
        matches = [line for line in lines
                   if _key(line.text) == _key("Distance")
                   and label.y <= line.y < upper]
        if not matches:
            raise LookupError("no Distance field for %s limit" % self.which)
        return matches[0]

    def set_distance(self, value: float | int | str) -> None:
        """Fill the distance field of this limit (requires a value mode)."""
        line = self.distance_line()
        self.op.double_click(int(line.x + 197),
                             int(line.y + max(4, line.height // 2)))
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.25)

    def quick_mode(self, mode: str) -> None:
        """Click one of the four quick icons in the limit row.

        The recorded order is Value, Until Next, Until Selected, Until
        Extended.
        """
        key = mode.strip().lower().replace(" ", "_").replace("-", "_")
        order = ["value", "until_next", "until_selected", "until_extended"]
        if key not in order:
            raise ValueError("no quick icon for %r" % mode)
        line = self.label_line()
        self.window.focus()
        x = self.window.rect.x + self.window.rect.width - 164 + 32 * order.index(key)
        self.op.click(x, self._control_y(line))
        self.op.wait(0.5)

    def toggle_shortcuts(self) -> None:
        """Choose Show Shortcuts / Hide Shortcuts from this limit menu."""
        menu = self.open_menu()
        try:
            labels = " ".join(menu.items)
            wanted = "Hide Shortcuts" if "Show Shortcuts" in labels else "Show Shortcuts"
            menu.choose(wanted)
        finally:
            menu.close()


class ExtrudeLimits(_ExtrudePart):
    """Limits group: Start, End and Open Profile Smart Volume."""

    def __init__(self, dialog: "ExtrudeDialog") -> None:
        super().__init__(dialog)
        self.start = ExtrudeLimit(dialog, "start")
        self.end = ExtrudeLimit(dialog, "end")

    def toggle_open_profile(self) -> None:
        """Toggle **Open Profile Smart Volume**."""
        line = self.find("Open Profile Smart Volume")
        self.window.focus()
        self.op.click(self.window.rect.x + 16, self._control_y(line))
        self.op.wait(0.4)


class ExtrudeBoolean(_ExtrudePart):
    """Boolean group: operation menu and Select Body row."""

    MODES = {
        "none": "None",
        "unite": "Unite",
        "subtract": "Subtract",
        "intersect": "Intersect",
        "inferred": "Inferred",
    }

    def line(self) -> "OcrLine":
        # Without a target body NX labels the row "Boolean (None)"; once a
        # body exists the row label becomes just "Boolean" and the value is
        # shown in the field.  The group header is also "Boolean", so use the
        # lower (field) occurrence.
        lines = [line for line in self.lines()
                 if _menu_key(line.text).lower().startswith("boolean")]
        if not lines:
            raise LookupError("Boolean label not found")
        lines.sort(key=lambda item: (item.y, item.x))
        return lines[-1]

    def open_menu(self) -> ExtrudeMenu:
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
        return ExtrudeMenu(self.dialog, field.y, popup, point)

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
        """Click the Select Body row to enter body-selection mode."""
        line = self.find("Select Body", exact=False)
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


class ExtrudeDraft(_ExtrudePart):
    """Draft group: mode, Angle Option, Angle / Front Angle / Back Angle."""

    MODES = {
        "none": "None",
        "from_start": "From Start Limit",
        "from_section": "From Section",
        "from_section_asymmetric": "From Section - Asymmetric Angle",
        "from_section_symmetric": "From Section - Symmetric Angle",
        "from_section_matched": "From Section - Matched Ends",
    }

    def line(self) -> "OcrLine":
        # The group header and the field label are both "Draft"; the field
        # label is the lower occurrence.
        lines = [line for line in self.lines() if _key(line.text) == _key("Draft")]
        if not lines:
            raise LookupError("Draft label not found")
        lines.sort(key=lambda item: (item.y, item.x))
        return lines[-1]

    def open_menu(self) -> ExtrudeMenu:
        lines = [line for line in self.lines() if _key(line.text) == _key("Draft")]
        lines.sort(key=lambda item: (item.y, item.x))
        if not lines:
            raise LookupError("Draft label not found")
        field = lines[-1]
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
                 and field.y + 8 <= item.y <= field.y + 260]
        if not popup:
            raise LookupError("Draft menu did not open")
        return ExtrudeMenu(self.dialog, field.y, popup, point)

    def set_mode(self, mode: str) -> None:
        key = mode.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.MODES:
            raise ValueError("unknown Draft mode %r" % mode)
        menu = self.open_menu()
        try:
            menu.choose(self.MODES[key])
        finally:
            menu.close()

    def set_angle_option(self, option: str) -> None:
        """Choose Angle Option ``Single`` or ``Multiple``."""
        label = "Single" if option.strip().lower().startswith("s") else "Multiple"
        menu = super().open_menu("Angle Option", y_span=160, x_pad=360)
        try:
            menu.choose(label)
        finally:
            menu.close()

    def set_angle(self, value: float | int | str) -> None:
        self.set_number("Angle", value)

    def set_front_angle(self, value: float | int | str) -> None:
        self.set_number("Front Angle", value)

    def set_back_angle(self, value: float | int | str) -> None:
        self.set_number("Back Angle", value)


class ExtrudeOffset(_ExtrudePart):
    """Offset group: mode and Offset / Start / End values."""

    MODES = {
        "none": "None",
        "single": "Single-Sided",
        "two_sided": "Two-Sided",
        "symmetric": "Symmetric",
    }

    def line(self) -> "OcrLine":
        lines = [line for line in self.lines() if _key(line.text) == _key("Offset")]
        if not lines:
            raise LookupError("Offset label not found")
        lines.sort(key=lambda item: (item.y, item.x))
        return lines[-1]

    def open_menu(self) -> ExtrudeMenu:
        lines = [line for line in self.lines() if _key(line.text) == _key("Offset")]
        lines.sort(key=lambda item: (item.y, item.x))
        if not lines:
            raise LookupError("Offset label not found")
        field = lines[-1]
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
        return ExtrudeMenu(self.dialog, field.y, popup, point)

    def set_mode(self, mode: str) -> None:
        key = mode.strip().lower().replace(" ", "_").replace("-", "_")
        if key not in self.MODES:
            raise ValueError("unknown Offset mode %r" % mode)
        menu = self.open_menu()
        try:
            menu.choose(self.MODES[key])
        finally:
            menu.close()

    def set_offset(self, value: float | int | str) -> None:
        # The second "Offset" label is the input field when the mode is active.
        self.set_number("Offset", value, occurrence=1)

    def set_start(self, value: float | int | str) -> None:
        self.set_number("Start", value)

    def set_end(self, value: float | int | str) -> None:
        self.set_number("End", value)


class ExtrudeSettings(_ExtrudePart):
    """Settings group: Body Type and Tolerance."""

    def set_body_type(self, body_type: str) -> None:
        value = "Sheet" if body_type.strip().lower().startswith("s") else "Solid"
        self.choose("Body Type", value, y_span=120, x_pad=360)

    def set_tolerance(self, value: float | int | str) -> None:
        self.set_number("Tolerance", value)


class ExtrudeFooter(_ExtrudePart):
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
        # OCR reads "< OK >" as OK >; compare by containment.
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


class ExtrudeDialog:
    """The whole NX Extrude dialog and its group objects."""

    TITLE = "Extrude"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.section = ExtrudeSection(self)
        self.direction = ExtrudeDirection(self)
        self.limits = ExtrudeLimits(self)
        self.boolean = ExtrudeBoolean(self)
        self.draft = ExtrudeDraft(self)
        self.offset = ExtrudeOffset(self)
        self.settings = ExtrudeSettings(self)
        self.footer = ExtrudeFooter(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "ExtrudeDialog":
        """Return the open Extrude dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE),
                        None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Extrude")
            deadline = _now() + timeout
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Extrude dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def focus(self) -> None:
        self.window.focus()
        self.op.wait(0.2)

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> ExtrudeMenu:
        """Open the title-bar gear (Dialog Options)."""
        self.window.focus()
        point = (self.window.rect.x + 10, self.window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.4)
        full = self.op.ocr(full_screen=True)
        popup = [line for line in full
                 if self.window.rect.x - 40 <= line.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y <= line.y <= self.window.rect.y + 260]
        return ExtrudeMenu(self, 0, popup, point)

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
        """Close the dialog with the title-bar X (same as Cancel)."""
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 18,
                      self.window.rect.y + 12)
        self.op.wait(0.8)

    # -------------------------------------------------------------- wrappers
    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
