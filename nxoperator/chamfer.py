"""Objects for the NX 2606 **Chamfer** dialog.

The module wraps the complete Chamfer command interface as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    chamfer = op.open_chamfer()
    chamfer.cross_section.set_mode("asymmetric")
    chamfer.distance.set_distance1(4)
    chamfer.distance.set_distance2(2)
    chamfer.edge.add_new_set()
    chamfer.edge.select_at(1350, 770)
    chamfer.settings.set_offset_method("offset_face")
    chamfer.length_limit.expand()
    chamfer.footer.ok()

Everything is pure UI automation built on OCR, real pointer and keyboard
events; no NX SDK is imported.  The dialog is docked and grows as groups
(``List`` / ``Length Limit``) are expanded, so every object refreshes the
window rectangle before it reads labels.

The controls observed on Designcenter / NX 2606 (1832x1026):

* **Edge** - ``Select Edge (n)``, ``Add New Set`` (+), ``List`` of sets.
* **Cross Section** - ``Symmetric`` / ``Asymmetric`` / ``Offset and Angle``
  and ``Show Shortcuts``; ``Reverse Direction`` for the asymmetric modes.
* **Distance** - ``Distance`` (symmetric, offset+angle), ``Distance 1`` and
  ``Distance 2`` (asymmetric), ``Angle`` (offset+angle).
* **Length Limit** - ``Limit Object = Point``, ``Specify Point`` picker,
  ``Reverse Direction``, ``Location`` (``Arc Length`` / ``Through Point``),
  the length field, another ``Add New Set`` and ``List``.
* **Settings** - ``Tolerance`` and ``Offset Method`` (``Apex`` /
  ``Offset Face``).
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu with ``Chamfer (More)`` / ``Chamfer (Less)``,
  ``Hide/Show Collapsed Groups``, ``Save Favorite``, ``Save Favorite As...``,
  ``Collapse Dialog``, ``Reset`` and ``Help``.
* **Viewport overlays** - the edge-rule toolbar (``Tangent Edges``) with its
  rules, the ``...`` selection Options window (``Chain Between`` /
  ``Tangent Angle``) and the quick ``Cross Section`` / ``Distance`` popup.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "ChamferDialog",
    "ChamferEdge",
    "ChamferCrossSection",
    "ChamferDistance",
    "ChamferLengthLimit",
    "ChamferSettings",
    "ChamferFooter",
    "ChamferMenu",
    "ChamferFavoriteDialog",
    "ChamferSelectionOptions",
    "ChamferQuickEdit",
    "CHAMFER_CROSS_SECTIONS",
    "CHAMFER_TANGENT_RULES",
    "CHAMFER_LOCATIONS",
    "CHAMFER_OFFSET_METHODS",
]


CHAMFER_CROSS_SECTIONS = (
    "Symmetric",
    "Asymmetric",
    "Offset and Angle",
)

CHAMFER_TANGENT_RULES = (
    "Single Edge",
    "Connected Edges",
    "Tangent Edges",
    "Feature Edges",
    "Face Edges",
    "Feature Intersection Edges",
    "Body Edges",
    "Vertex Edges",
    "Vertex Tangent Edges",
)

CHAMFER_LOCATIONS = ("Arc Length", "Through Point")

CHAMFER_OFFSET_METHODS = ("Apex", "Offset Face")


def _now() -> float:
    return time.time()


def _menu_key(text: str) -> str:
    """Popup item key: whitespace removed, decoration signs stripped."""
    compact = "".join(ch for ch in text if not ch.isspace())
    compact = re.sub(r"^[^0-9A-Za-z\-]+", "", compact)
    return re.sub(r"[^0-9A-Za-z\)\-]+$", "", compact)


def _label_key(text: str) -> str:
    """Label key: case/space insensitive, leading and trailing icons removed."""
    compact = re.sub(r"\s+", "", text).lower().replace("_", "").replace("-", "")
    compact = re.sub(r"^[^0-9a-z(\[]+", "", compact)
    compact = re.sub(r"[^0-9a-z)\]]+$", "", compact)
    return compact


def _parse_count(texts: Sequence[str], prefix: str) -> int:
    compact = "".join(ch for line in texts for ch in line if not ch.isspace())
    match = re.search(re.escape(prefix) + r"\(+(\d+)", compact, re.IGNORECASE)
    return int(match.group(1)) if match else 0


class ChamferMenu:
    """A popup menu opened from a Chamfer dialog control."""

    def __init__(self, dialog: "ChamferDialog", anchor_y: int,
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
        if not matches:
            for line in ordered:
                seen = _menu_key(line.text)
                if len(seen) >= 5 and wanted and (
                        wanted.startswith(seen) or seen.startswith(wanted)):
                    matches.append(line)
        if len(matches) <= index:
            raise LookupError(
                "Chamfer menu item %r not found; visible items: %s"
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

    def __enter__(self) -> "ChamferMenu":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class _ChamferPart:
    """Base class for Chamfer dialog-group objects."""

    def __init__(self, dialog: "ChamferDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    # ------------------------------------------------------------------ OCR
    def refresh(self) -> None:
        self.dialog.refresh()
        self.window = self.dialog.window

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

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
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Chamfer label %r not found" % needle)
        return matches[index]

    def find_left(self, needle: str, *, exact: bool = True, index: int = 0,
                  contains: bool = False) -> "OcrLine":
        """Find a label in the label column (excludes list-value columns)."""
        lines = self.lines()
        wanted = _label_key(needle)
        limit = self.window.rect.x + 120
        matches = [line for line in lines if line.x < limit and
                   (_label_key(line.text) == wanted if exact and not contains
                    else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Chamfer label %r not found" % needle)
        return matches[index]

    def _arrow_x(self) -> int:
        return self.window.rect.x + self.window.rect.width - 18

    def _control_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    def _right_button(self, line: "OcrLine", *, offset: int = 25) -> None:
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - offset,
                      self._control_y(line))
        self.op.wait(0.6)

    # --------------------------------------------------------------- menus
    def open_menu(self, label: str, *, occurrence: int = 0,
                  contains: bool = False, y_span: int = 340,
                  x_pad: int = 360) -> ChamferMenu:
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
            raise LookupError("Chamfer menu for %r did not open" % label)
        return ChamferMenu(self.dialog, line.y, popup, point)

    def choose(self, label: str, item: str, *, occurrence: int = 0,
               contains: bool = False, item_exact: bool = True) -> None:
        menu = self.open_menu(label, occurrence=occurrence, contains=contains)
        menu.choose(item, exact=item_exact)

    # -------------------------------------------------------------- numbers
    def set_number(self, label: str, value: float | int | str, *,
                   occurrence: int = 0, exact: bool = True,
                   settle: float = 0.2, left: bool = False) -> "OcrLine":
        lines = self.lines()
        line = (self.find_left(label, exact=exact, index=occurrence) if left
                else self.find(label, exact=exact, index=occurrence, lines=lines))
        # Prefer the value OCR line on the same row: the entry field is not at
        # a fixed offset (Tolerance starts further right than Distance) and a
        # click outside the field makes the following Enter press OK instead.
        value_line = None
        for other in lines:
            if other is line or other.x <= line.x + 40:
                continue
            if abs(other.y - line.y) > 10:
                continue
            if other.x > self.window.rect.x + self.window.rect.width:
                continue
            if re.search(r"\d", other.text) or re.search(r"[A-Za-z]", other.text):
                value_line = other
                break
        if value_line is not None and (
                re.search(r"\d", value_line.text) or
                value_line.text.strip().lower() in ("mm", "in", "deg")):
            x = int(value_line.center[0])
            y = int(value_line.center[1])
        else:
            x = int(line.x + 197)
            y = int(line.y + max(4, line.height // 2))
        self.op.double_click(x, y)
        self.op.wait(0.15)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)
        return line


class ChamferEdge(_ChamferPart):
    """Edge group: Select Edge, Add New Set, List, and the selection rules."""

    def line(self) -> "OcrLine":
        return self.find("Select Edge", contains=True)

    def count(self) -> int:
        return _parse_count([line.text for line in self.lines()], "SelectEdge")

    def activate(self) -> None:
        line = self.line()
        self.op.click(*line.center)
        self.op.wait(0.4)

    def select_at(self, x: int, y: int, *, settle: float = 0.8) -> int:
        """Click a viewport point to add (or remove) an edge."""
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()

    def add_new_set(self) -> None:
        """Click the ``+`` of the Edge group's Add New Set row."""
        self.window.focus()
        lines = self.lines()
        matches = [line for line in lines
                   if "addnewset" in _label_key(line.text)]
        if matches:
            line = sorted(matches, key=lambda item: (item.y, item.x))[0]
        else:
            # OCR occasionally mangles this row; it sits 28 px above List.
            list_line = self.find("List", exact=True)
            line = list_line
            y = list_line.y - 28
        y = line.y + max(4, line.height // 2)
        self.op.click(self.window.rect.x + self.window.rect.width - 25, y)
        self.op.wait(0.9)

    # ------------------------------------------------------------------ List
    def _list_row_lines(self) -> list["OcrLine"]:
        return [line for line in self.lines()
                if re.match(r"^chamfer\d", _label_key(line.text))]

    def list_open(self) -> bool:
        return bool(self._list_row_lines())

    def open_list(self) -> None:
        if not self.list_open():
            header = self.find("List", exact=True, index=0)
            self.op.click(*header.center)
            self.op.wait(0.6)

    def close_list(self) -> None:
        if self.list_open():
            header = self.find("List", exact=True, index=0)
            self.op.click(*header.center)
            self.op.wait(0.6)

    def sets(self) -> list[str]:
        """Open the List and return one text row per chamfer set."""
        self.open_list()
        rows = []
        for line in sorted(self._list_row_lines(), key=lambda item: item.y):
            text = line.text.strip()
            if text:
                rows.append(text)
        # A set row is split by OCR into name/mode/distance fragments; join
        # fragments that share the same line.
        merged: list[tuple[int, list[str]]] = []
        for line in sorted(self._list_row_lines(), key=lambda item: item.y):
            if merged and abs(line.y - merged[-1][0]) <= 10:
                merged[-1][1].append(line.text.strip())
            else:
                merged.append((line.y, [line.text.strip()]))
        return [" ".join(parts) for _y, parts in merged]

    def delete_set(self, index: int = 0) -> None:
        """Delete a set using the X at the right of its List row."""
        self.open_list()
        rows = sorted(self._list_row_lines(), key=lambda item: item.y)
        # Keep one row per set (the row start carries the Chamfer label).
        starts = [row for row in rows
                  if _label_key(row.text).startswith("chamfer") and
                  re.match(r"^chamfer\d", _label_key(row.text))]
        if index >= len(starts):
            raise IndexError("chamfer set %d not found" % index)
        row = starts[index]
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 37,
                      self._control_y(row))
        self.op.wait(0.8)

    # -------------------------------------------------------- selection rules
    def _toolbar_line(self) -> "OcrLine":
        lines = self.op.ocr(full_screen=True)
        matches = [line for line in lines
                   if _label_key(line.text) == "tangentedges"
                   and 600 <= line.x <= 1200 and 180 <= line.y <= 300]
        if not matches:
            raise LookupError("edge-rule toolbar (Tangent Edges) not found")
        return sorted(matches, key=lambda item: (item.y, item.x))[0]

    def tangent_rule_menu(self) -> ChamferMenu:
        """Open the viewport edge-rule dropdown (Tangent Edges)."""
        line = self._toolbar_line()
        point = (line.x + line.width + 58, line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(800, 800)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if 650 <= item.x <= 1150 and line.y - 5 <= item.y <= line.y + 240]
        if not popup:
            raise LookupError("edge-rule menu did not open")
        return ChamferMenu(self.dialog, line.y, popup, point)

    def set_tangent_rule(self, rule: str) -> None:
        """Choose one of :data:`CHAMFER_TANGENT_RULES`."""
        wanted = _label_key(rule)
        name = next((item for item in CHAMFER_TANGENT_RULES
                     if _label_key(item) == wanted), None)
        if name is None:
            raise ValueError("unknown chamfer edge rule: %r" % rule)
        self.tangent_rule_menu().choose(name)

    def selection_options(self) -> "ChamferSelectionOptions":
        """Open the ``...`` selection Options window."""
        line = self._toolbar_line()
        point = (line.x + line.width + 100, line.y + line.height // 2)
        self.op.click(*point)
        self.op.wait(0.8)
        win = self.op.find_window("Options", exact=True, timeout=3.0)
        return ChamferSelectionOptions(self.dialog, win)


class ChamferSelectionOptions(_ChamferPart):
    """The viewport ``...`` Options window (Chain Between / Tangent Angle)."""

    TITLE = "Options"

    def __init__(self, dialog: "ChamferDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def chain_between(self) -> bool:
        for line in self.lines():
            if _label_key(line.text) == "chainbetween":
                return any(ch in line.text for ch in "☑✓\u221a")
        return False

    def toggle_chain_between(self) -> None:
        line = self.find("Chain Between")
        self.window.focus()
        self.op.click(self.window.rect.x + 14, self._control_y(line))
        self.op.wait(0.4)

    def set_tangent_angle(self, value: float | int | str) -> None:
        self.set_number("Tangent Angle (Degrees)", value, exact=False)

    def close(self) -> None:
        line = self.find("Close")
        self.op.click(*line.center)
        self.op.wait(0.5)


class ChamferCrossSection(_ChamferPart):
    """Cross Section group."""

    def mode(self) -> str | None:
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "crosssection"), None)
        if label is None:
            return None
        best = None
        for line in lines:
            if abs(line.y - label.y) <= 12 and line.x > label.x + 100:
                seen = _label_key(line.text)
                if not seen:
                    continue
                for mode in CHAMFER_CROSS_SECTIONS:
                    wanted = _label_key(mode)
                    if (wanted == seen
                            or (len(seen) >= 8 and wanted.startswith(seen))
                            or (len(wanted) >= 8 and seen.startswith(wanted))):
                        best = mode
        return best

    def open_menu(self) -> ChamferMenu:
        return self._part_open_menu()

    def _part_open_menu(self) -> ChamferMenu:
        return self.open_menu_y("Cross Section", 260)

    def open_menu_y(self, label: str, y_span: int) -> ChamferMenu:
        line = self.find(label)
        self.window.focus()
        point = (self._arrow_x(), self._control_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 380 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 8 <= item.y <= line.y + y_span]
        if not popup:
            raise LookupError("Chamfer menu for %r did not open" % label)
        return ChamferMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> None:
        """Set ``symmetric`` / ``asymmetric`` / ``offset_angle``."""
        wanted = _label_key(mode).replace("_", "").replace("-", "")
        mapping = {
            "symmetric": "Symmetric",
            "asymmetric": "Asymmetric",
            "offsetangle": "Offset and Angle",
            "offsetandangle": "Offset and Angle",
        }
        name = mapping.get(wanted)
        if name is None:
            raise ValueError("unknown chamfer cross section: %r" % mode)
        self.open_menu_y("Cross Section", 260).choose(name)

    def toggle_shortcuts(self) -> None:
        self.open_menu_y("Cross Section", 260).choose("Show Shortcuts")

    def reverse_direction(self) -> None:
        """Click Reverse Direction (Asymmetric / Offset and Angle)."""
        line = self.find("Reverse Direction")
        self._right_button(line, offset=25)


class ChamferDistance(_ChamferPart):
    """The distance / angle fields of the current cross section."""

    def fields(self) -> list[str]:
        rows = []
        for line in self.lines():
            if line.x >= self.window.rect.x + 120:
                continue
            key = _label_key(line.text)
            if key in ("distance", "distance1", "distance2", "angle"):
                rows.append(line.text.strip())
        # OCR routinely drops the "1" in "Distance 1" on the asymmetric row;
        # when Distance 2 is present the unnumbered row is Distance 1.
        if any(_label_key(row) == "distance2" for row in rows):
            for index, row in enumerate(rows):
                if _label_key(row) == "distance":
                    rows[index] = "Distance 1"
                    break
        return rows

    def set_distance(self, value: float | int | str) -> None:
        self.set_number("Distance", value)

    def set_distance1(self, value: float | int | str) -> None:
        try:
            self.set_number("Distance 1", value)
        except LookupError:
            # The label was OCR'd as just "Distance"; it is the first row.
            self.set_number("Distance", value)

    def set_distance2(self, value: float | int | str) -> None:
        self.set_number("Distance 2", value)

    def set_angle(self, value: float | int | str) -> None:
        self.set_number("Angle", value)

    def reverse_direction(self) -> None:
        self.dialog.cross_section.reverse_direction()


class ChamferLengthLimit(_ChamferPart):
    """Length Limit group (point limited chamfer length)."""

    def expand(self) -> None:
        if any(_label_key(line.text) == "limitobject"
               for line in self.lines()):
            return
        header = self.find_left("Length Limit")
        self.op.click(*header.center)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if any(_label_key(line.text) == "limitobject"
               for line in self.lines()):
            header = self.find_left("Length Limit")
            self.op.click(*header.center)
            self.op.wait(0.5)

    def limit_object(self) -> str | None:
        self.expand()
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "limitobject"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 8 and line.x > label.x + 100:
                return line.text.strip()
        return None

    def specify_point(self) -> None:
        self.expand()
        line = self.find("Specify Point")
        self.window.focus()
        # The label only highlights the row; the picker is the lightning icon
        # at the row's right edge.  Click the row first so the icon is
        # enabled, then the icon.
        self.op.click(*line.center)
        self.op.wait(0.3)
        self.op.click(self.window.rect.x + self.window.rect.width - 25,
                      self._control_y(line))
        # NX takes about a second to arm the point picker.
        self.op.wait(1.8)

    def pick_point(self, x: int, y: int) -> None:
        """Click a viewport point after :meth:`specify_point`."""
        self.op.click(x, y)
        self.op.wait(1.6)

    def _reverse_line(self) -> "OcrLine" | None:
        lines = self.lines()
        anchor = next((line for line in lines
                       if _label_key(line.text) == "specifypoint"), None)
        candidates = [line for line in lines
                      if _label_key(line.text) == "reversedirection" and
                      (anchor is None or line.y > anchor.y)]
        return sorted(candidates, key=lambda item: item.y)[0] if candidates else None

    def reverse_direction(self) -> None:
        line = self._reverse_line()
        if line is None:
            raise LookupError("Length Limit Reverse Direction not visible")
        self._right_button(line, offset=25)

    def location(self) -> str | None:
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "location"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 8 and line.x > label.x + 100:
                return line.text.strip()
        return None

    def location_menu(self) -> ChamferMenu:
        line = self.find("Location")
        self.window.focus()
        point = (self._arrow_x(), self._control_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 8 <= item.y <= line.y + 220]
        if not popup:
            raise LookupError("Length Limit location menu did not open")
        return ChamferMenu(self.dialog, line.y, popup, point)

    def set_location(self, name: str) -> None:
        wanted = _label_key(name)
        match = next((item for item in CHAMFER_LOCATIONS
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown chamfer point location: %r" % name)
        self.location_menu().choose(match)

    def set_length(self, value: float | int | str) -> None:
        """Fill ``Arc Length`` (the numeric field, not the Location value)."""
        self.set_number("Arc Length", value, left=True)

    set_arc_length = set_length

    def add_new_set(self) -> None:
        self.expand()
        self.window.focus()
        lines = self.lines()
        matches = [line for line in lines
                   if "addnewset" in _label_key(line.text)]
        if matches:
            line = sorted(matches, key=lambda item: (item.y, item.x))[-1]
        else:
            list_line = self.find_left("List", index=1)
            line = list_line
        y = line.y + max(4, line.height // 2)
        self.op.click(self.window.rect.x + self.window.rect.width - 25, y)
        self.op.wait(0.9)

    def _list_rows(self) -> list["OcrLine"]:
        return [line for line in self.lines()
                if re.match(r"^chamfer\d", _label_key(line.text))]

    def open_list(self) -> None:
        if not self._list_rows():
            header = self.find_left("List", index=1)
            self.op.click(*header.center)
            self.op.wait(0.6)

    def sets(self) -> list[str]:
        self.open_list()
        merged: list[tuple[int, list[str]]] = []
        for line in sorted(self._list_rows(), key=lambda item: item.y):
            if merged and abs(line.y - merged[-1][0]) <= 10:
                merged[-1][1].append(line.text.strip())
            else:
                merged.append((line.y, [line.text.strip()]))
        return [" ".join(parts) for _y, parts in merged]


class ChamferSettings(_ChamferPart):
    """Settings group: Tolerance and Offset Method."""

    def expand(self) -> None:
        if any(_label_key(line.text) == "tolerance"
               for line in self.lines()):
            return
        header = self.find_left("Settings")
        self.op.click(*header.center)
        self.op.wait(0.6)

    def collapse(self) -> None:
        if any(_label_key(line.text) == "tolerance"
               for line in self.lines()):
            header = self.find_left("Settings")
            self.op.click(*header.center)
            self.op.wait(0.5)

    def set_tolerance(self, value: float | int | str) -> None:
        self.expand()
        self.set_number("Tolerance", value)

    def offset_method(self) -> str | None:
        self.expand()
        lines = self.lines()
        label = next((line for line in lines
                      if _label_key(line.text) == "offsetmethod"), None)
        if label is None:
            return None
        for line in lines:
            if abs(line.y - label.y) <= 8 and line.x > label.x + 100:
                return line.text.strip()
        return None

    def offset_method_menu(self) -> ChamferMenu:
        self.expand()
        line = self.find("Offset Method")
        self.window.focus()
        point = (self._arrow_x(), self._control_y(line))
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if self.window.rect.x - 360 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and line.y + 8 <= item.y <= line.y + 160]
        if not popup:
            raise LookupError("Offset Method menu did not open")
        return ChamferMenu(self.dialog, line.y, popup, point)

    def set_offset_method(self, name: str) -> None:
        wanted = _label_key(name)
        match = next((item for item in CHAMFER_OFFSET_METHODS
                      if _label_key(item) == wanted), None)
        if match is None:
            raise ValueError("unknown chamfer offset method: %r" % name)
        self.offset_method_menu().choose(match)


class ChamferFooter(_ChamferPart):
    """Footer controls: Preview, Show Result, OK, Apply, Cancel."""

    def preview_enabled(self) -> bool:
        for line in self.lines():
            if _label_key(line.text) == "preview":
                if any(ch in line.text for ch in "☑✓\u221a"):
                    return True
                # The OCR backend often drops the check mark.  Scan the small
                # checkbox area left of the label for the teal check glyph.
                x0 = self.window.rect.x + 8
                x1 = self.window.rect.x + 45
                y0 = line.y - 4
                y1 = line.y + line.height + 4
                step = 2
                for y in range(y0, y1, step):
                    for x in range(x0, x1, step):
                        r, g, b = self.op.pixel(x, y)
                        if g > 80 and b > 90 and r < 120:
                            return True
                return False
        return False

    def toggle_preview(self) -> None:
        line = self.find("Preview")
        self.window.focus()
        self.op.click(self.window.rect.x + 16, self._control_y(line))
        self.op.wait(0.4)

    def show_result(self) -> None:
        line = self.find("Show Result")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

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


class ChamferFavoriteDialog(_ChamferPart):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"

    def __init__(self, dialog: "ChamferDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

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

    def set_favorite(self, text: str) -> None:
        self._fill("Favorite", text)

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


class ChamferQuickEdit:
    """The floating Cross Section / Distance popup shown near a picked edge.

    NX draws this small quick-edit box over the viewport (outside the docked
    dialog window), so it is read with a full-screen OCR pass and picked out
    by its labels.  It mirrors the dialog's current set.
    """

    def __init__(self, dialog: "ChamferDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lines(self) -> list["OcrLine"]:
        self.dialog.refresh()
        full = self.op.ocr(full_screen=True)
        out = []
        for line in full:
            key = _label_key(line.text)
            if key in ("crosssection", "distance", "angle", "symmetric",
                       "asymmetric", "offsetandangle"):
                # Inside the docked dialog the labels are part of its window.
                if (self.dialog.window.rect.x - 10 <= line.x <=
                        self.dialog.window.rect.x +
                        self.dialog.window.rect.width + 10):
                    continue
                out.append(line)
        return out

    def values(self) -> dict[str, str]:
        result: dict[str, str] = {}
        lines = sorted(self.lines(), key=lambda item: (item.y, item.x))
        for label in ("Cross Section", "Distance", "Angle"):
            key = _label_key(label)
            for index, line in enumerate(lines):
                if _label_key(line.text) == key:
                    for other in lines[index + 1:]:
                        if abs(other.y - line.y) > 12:
                            break
                        if _label_key(other.text) != key:
                            result[label] = other.text.strip()
                            break
                    break
        return result


class ChamferDialog:
    """The whole NX Chamfer dialog and its group objects."""

    TITLE = "Chamfer"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.edge = ChamferEdge(self)
        self.cross_section = ChamferCrossSection(self)
        self.distance = ChamferDistance(self)
        self.length_limit = ChamferLengthLimit(self)
        self.settings = ChamferSettings(self)
        self.footer = ChamferFooter(self)
        self.quick_edit = ChamferQuickEdit(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "ChamferDialog":
        """Return the open Chamfer dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE),
                        None)
        if existing is None:
            op.focus()
            op.invoke_search_command("Chamfer")
            deadline = _now() + max(timeout, 8.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.2)
        if existing is None:
            raise RuntimeError("Chamfer dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> ChamferMenu:
        """Open the title-bar gear (Dialog Options)."""
        self.refresh()
        self.window.focus()
        point = (self.window.rect.x + 18, self.window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [line for line in full
                 if self.window.rect.x - 40 <= line.x <=
                 self.window.rect.x + self.window.rect.width + 4
                 and self.window.rect.y <= line.y <= self.window.rect.y + 340]
        return ChamferMenu(self, 0, popup, point)

    def mode(self) -> str:
        """Return ``"more"`` or ``"less"`` for the dialog layout."""
        keys = {_label_key(line.text) for line in self.lines()}
        return "more" if ("lengthlimit" in keys or "list" in keys) else "less"

    def set_dialog_mode(self, mode: str) -> None:
        """Switch with the gear menu: ``more`` or ``less``."""
        wanted = mode.strip().lower()
        if wanted == "more":
            self.open_dialog_options().choose("Chamfer (More)")
        elif wanted == "less":
            self.open_dialog_options().choose("Chamfer (Less)")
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

    def save_favorite(self) -> "ChamferFavoriteDialog | None":
        """Gear -> Save Favorite; may open the Save Favorite As window."""
        self.open_dialog_options().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(ChamferFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return ChamferFavoriteDialog(self, win)

    def save_favorite_as(self) -> ChamferFavoriteDialog:
        """Gear -> Save Favorite As...; returns the form window."""
        self.open_dialog_options().choose("Save Favorite As")
        win = self.op.find_window(ChamferFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return ChamferFavoriteDialog(self, win)

    def collapse_dialog(self) -> None:
        self.open_dialog_options().choose("Collapse Dialog")
        self.op.wait(0.6)

    def reset(self) -> None:
        self.open_dialog_options().choose("Reset")
        self.op.wait(0.8)
        self.refresh()

    def help(self) -> None:
        self.open_dialog_options().choose("Help")
        self.op.wait(1.5)

    def close(self) -> None:
        """Close the dialog with the title-bar X (same as Cancel)."""
        self.refresh()
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 24,
                      self.window.rect.y + 12)
        self.op.wait(0.8)

    # -------------------------------------------------------------- helpers
    def select_edge_at(self, x: int, y: int) -> int:
        return self.edge.select_at(x, y)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)
