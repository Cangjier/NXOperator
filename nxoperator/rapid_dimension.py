"""Objects for the NX 2606 PMI **Rapid Dimension** dialog.

The command lives in **PMI tab > Dimension group > Rapid** (the left-most
button of the three-icon Rapid / Linear / Radial cluster) and is also exposed
through the Ctrl+Space command search as ``Rapid Dimension``.  The dialog is a
322 px wide docked window titled ``Rapid Dimension`` on the 1832x1026
documentation desktop.

The dialog has six groups plus a title bar and a footer:

* **References** - ``Select First Object`` (and ``Select Second Object`` once
  the chosen Method needs two references).  Each row is a pick slot; after the
  first object NX marks the row with a green tick and the next slot with the
  orange required asterisk.  Plain clicks replace the current pick; the
  reference count shows up in the **Associated Objects** row.
* **Origin** - ``Specify Location`` (pick button) and ``Place Automatically``
  (checkbox).  With ``Place Automatically`` cleared the dimension is created
  only after the origin click; with it selected the second reference click
  creates the dimension at an automatically chosen origin.
* **Orientation** - ``Lock Plane`` (checkbox), ``Alternate Plane`` (cycles),
  ``Specify Plane`` (pick a plane).
* **Associated Objects** - ``Select Object (n)``: the n picked reference
  objects, also used as an explicit associativity picker.
* **Measurement** - the **Method** combo with nine methods
  (``Inferred``, ``Horizontal``, ``Vertical``, ``Point-to-Point``,
  ``Perpendicular``, ``Cylindrical``, ``Angular``, ``Radial``, ``Diametral``)
  plus its ``Show Shortcuts`` menu item.
* **Settings** - the ``Settings`` button (opens the
  ``Rapid Dimension Settings`` window) and ``Select Dimension to Inherit``
  (arm the row, then click an existing PMI dimension).
* **Footer** - ``Close`` (the command has no OK / Apply).
* **Title bar** - gear (Dialog Options), Reset, Help and Close.

The class is a thin UI object layer over :class:`nxoperator.NXOperator`: OCR
finds the labels, real mouse clicks and keys drive the controls, and pixel
probes read the checkbox / tick / required state.  No NX SDK or journal is
used.

Example::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    dlg = op.open_rapid_dimension()
    dlg.measurement.set_method("Horizontal")
    dlg.references.pick_first(445, 470)
    dlg.references.pick_second(986, 700)
    dlg.origin.pick(300, 500)
    dlg.footer.close()
"""
from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "RAPID_DIMENSION_TITLE",
    "RAPID_DIMENSION_SETTINGS_TITLE",
    "RAPID_DIMENSION_METHODS",
    "RAPID_DIMENSION_GROUPS",
    "RAPID_DIMENSION_GROUP_CHILDREN",
    "RAPID_DIMENSION_GEAR",
    "RAPID_DIMENSION_DIALOG_OPTIONS",
    "RAPID_DIMENSION_SETTINGS_TREE",
    "RapidReferenceRow",
    "RapidReferences",
    "RapidOrigin",
    "RapidOrientation",
    "RapidAssociated",
    "RapidMeasurement",
    "RapidSettings",
    "RapidFooter",
    "RapidDialogOptions",
    "RapidDimensionDialog",
    "RapidDimensionSettings",
    "open_rapid_dimension",
]

#: Window title of the docked Rapid Dimension dialog.
RAPID_DIMENSION_TITLE = "Rapid Dimension"

#: Window title of the annotation-settings window opened by ``Settings``.
RAPID_DIMENSION_SETTINGS_TITLE = "Rapid Dimension Settings"

#: The nine Measurement > Method entries (Show Shortcuts is a menu item, not
#: a method).
RAPID_DIMENSION_METHODS = (
    "Inferred",
    "Horizontal",
    "Vertical",
    "Point-to-Point",
    "Perpendicular",
    "Cylindrical",
    "Angular",
    "Radial",
    "Diametral",
)

#: Dialog groups in NX 2606 order.
RAPID_DIMENSION_GROUPS = (
    "References",
    "Origin",
    "Orientation",
    "Associated Objects",
    "Measurement",
    "Settings",
)

#: Labels that only show while a group is expanded; used to read the state.
RAPID_DIMENSION_GROUP_CHILDREN = {
    "References": ("Select First Object", "Select Second Object"),
    "Origin": ("Specify Location", "Place Automatically"),
    "Orientation": ("Lock Plane", "Alternate Plane", "Specify Plane"),
    "Associated Objects": ("Select Object",),
    "Measurement": ("Method",),
    "Settings": ("Select Dimension to Inherit",),
}

#: Title-bar gear menu of the Rapid Dimension dialog (NX 2606).
RAPID_DIMENSION_GEAR = ("Rapid Dimension (More)", "Rapid Dimension (Less)",
                        "Save Favorite", "Save Favorite As...",
                        "Collapse Dialog", "Reset", "Help")

#: Title-bar gear menu of the Rapid Dimension Settings window (NX 2606).
RAPID_DIMENSION_DIALOG_OPTIONS = ("Hide Collapsed Groups", "Dialog Options",
                                  "Help")

#: Tree sections of the Rapid Dimension Settings window (NX 2606 order).
RAPID_DIMENSION_SETTINGS_TREE = (
    "Lettering",
    "Line/Arrow",
    "Prefix/Suffix",
    "Stacking",
    "Tolerance",
    "Dual",
    "Jog",
    "Narrow",
    "Dimension Line",
    "Text",
    "Reference",
    "Inherit",
)

_CHECK_GLYPH = ("\u2714", "\u2713", "\u221a", "\u2611")
_MARK_GLYPH = ("\u2716", "\u00d7", "*", "\u2731")


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").casefold())


def _row_y(line: "OcrLine") -> int:
    return int(line.y + max(4, line.height // 2))


def _dialog_window(op: "NXOperator", title: str, timeout: float = 0.4) -> Window | None:
    try:
        return op.find_window(title, timeout=timeout, exact=True)
    except Exception:
        return None


def _line_of(lines: Iterable["OcrLine"], label: str) -> "OcrLine | None":
    wanted = _key(label)
    for line in lines:
        text = (line.text or "").strip()
        if _key(text) == wanted:
            return line
    for line in lines:
        if wanted and wanted in _key(line.text):
            return line
    return None


def _same_row(source: Iterable["OcrLine"], line: "OcrLine", tolerance: int = 10):
    cy = line.center[1]
    return [item for item in source if abs(item.center[1] - cy) <= tolerance]


def _group_label(lines: Iterable["OcrLine"], label: str) -> "OcrLine | None":
    wanted = _key(label)
    for line in lines:
        if _key(line.text) == wanted:
            return line
    return None


class RapidReferenceRow:
    """One ``Select First/Second Object`` pick slot of the References group."""

    def __init__(self, dialog: "RapidDimensionDialog", label: str) -> None:
        self.dialog = dialog
        self.label = label
        self.op = dialog.op

    def line(self) -> "OcrLine | None":
        return _line_of(self.dialog.lines(), self.label)

    def exists(self) -> bool:
        return self.line() is not None

    def state(self) -> dict:
        """Return ``selected`` / ``required`` / ``active`` for this slot."""
        line = self.line()
        if line is None:
            return {"selected": False, "required": False, "active": False}
        return self.dialog.row_state(line)

    def selected(self) -> bool:
        return bool(self.state()["selected"])

    def required(self) -> bool:
        return bool(self.state()["required"])

    def active(self) -> bool:
        return bool(self.state()["active"])

    def pick(self, x: int, y: int, *, settle: float = 1.6) -> dict:
        """Pick a reference at viewport screen coordinates ``(x, y)``."""
        self.op.move(int(x), int(y))
        self.op.wait(0.3)
        self.op.click(int(x), int(y))
        self.op.wait(settle)
        return self.state()


class RapidReferences:
    """The References group: the first / second object pick slots."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rows(self) -> list[RapidReferenceRow]:
        lines = self.dialog.lines()
        result: list[RapidReferenceRow] = []
        for label in ("Select First Object", "Select Second Object"):
            if _line_of(lines, label) is not None:
                result.append(RapidReferenceRow(self.dialog, label))
        return result

    def row_count(self) -> int:
        return len(self.rows())

    @property
    def first(self) -> RapidReferenceRow:
        return RapidReferenceRow(self.dialog, "Select First Object")

    @property
    def second(self) -> RapidReferenceRow:
        if not self.second_exists():
            raise LookupError("Rapid Dimension has no Select Second Object row "
                              "for the current Method")
        return RapidReferenceRow(self.dialog, "Select Second Object")

    def second_exists(self) -> bool:
        return _line_of(self.dialog.lines(), "Select Second Object") is not None

    def selected_count(self) -> int:
        return sum(1 for row in self.rows() if row.selected())

    def pick_first(self, x: int, y: int, *, settle: float = 1.6) -> dict:
        return self.first.pick(x, y, settle=settle)

    def pick_second(self, x: int, y: int, *, settle: float = 1.6) -> dict:
        return self.second.pick(x, y, settle=settle)


class RapidOrigin:
    """The Origin group: Specify Location and Place Automatically."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine | None":
        return _line_of(self.dialog.lines(), "Specify Location")

    def place_line(self) -> "OcrLine | None":
        return _line_of(self.dialog.lines(), "Place Automatically")

    def specify_location(self) -> bool:
        """True once the Specify Location row is armed (orange)."""
        line = self.line()
        return bool(line is not None and self.dialog.row_state(line)["active"])

    def pick(self, x: int, y: int, *, settle: float = 1.6) -> None:
        """Pick the dimension origin at viewport coordinates ``(x, y)``."""
        self.op.move(int(x), int(y))
        self.op.wait(0.3)
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    def place_automatically(self) -> bool:
        return self.dialog.checkbox("Place Automatically")

    def set_place_automatically(self, checked: bool) -> bool:
        return self.dialog.set_checkbox("Place Automatically", checked)


class RapidOrientation:
    """The Orientation group: Lock Plane / Alternate Plane / Specify Plane."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lock_plane(self) -> bool:
        return self.dialog.checkbox("Lock Plane")

    def set_lock_plane(self, checked: bool) -> bool:
        return self.dialog.set_checkbox("Lock Plane", checked)

    def alternate_plane(self) -> None:
        line = _line_of(self.dialog.lines(), "Alternate Plane")
        if line is None:
            raise LookupError("Alternate Plane row not found")
        self.op.click(int(self.dialog.window.rect.x + self.dialog.window.rect.width
                          - 52), _row_y(line))
        self.op.wait(1.0)

    def specify_plane(self) -> None:
        line = _line_of(self.dialog.lines(), "Specify Plane")
        if line is None:
            raise LookupError("Specify Plane row not found")
        self.op.click(int(self.dialog.window.rect.x + self.dialog.window.rect.width
                          - 52), _row_y(line))
        self.op.wait(1.0)


class RapidAssociated:
    """The Associated Objects group: Select Object (n)."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine | None":
        return _line_of(self.dialog.lines(), "Select Object")

    def count(self) -> int:
        line = self.line()
        if line is None:
            return 0
        match = re.search(r"\((\d+)\)", line.text or "")
        return int(match.group(1)) if match else 0

    def select(self, x: int, y: int, *, settle: float = 1.2) -> int:
        line = self.line()
        if line is not None:
            self.op.click(int(line.center[0]), _row_y(line))
            self.op.wait(0.4)
        self.op.click(int(x), int(y))
        self.op.wait(settle)
        return self.count()


class RapidMeasurement:
    """The Measurement group: the Method combo and its nine entries."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def label_line(self) -> "OcrLine | None":
        return _line_of(self.dialog.lines(), "Method")

    def method(self) -> str | None:
        """Current Method value, read from the dialog text."""
        lines = self.dialog.lines()
        label = _line_of(lines, "Method")
        candidates = []
        for name in RAPID_DIMENSION_METHODS:
            for line in lines:
                if _key(line.text) == _key(name):
                    score = abs(line.center[1] - (label.center[1] if label else 0))
                    candidates.append((score, name))
        if not candidates:
            return None
        candidates.sort()
        return candidates[0][1]

    def methods(self) -> tuple[str, ...]:
        return RAPID_DIMENSION_METHODS

    def open_menu(self) -> list[str]:
        """Open the Method combo and return the visible menu labels."""
        label = self.label_line()
        if label is None:
            raise LookupError("Method row not found")
        rect = self.dialog.window.rect
        self.op.click(int(rect.x + rect.width - 100), _row_y(label) + 4)
        self.op.wait(1.0)
        lines = self.op.ocr(full_screen=True)
        names = [line.text for line in lines
                 if line.center[0] > rect.x + 60
                 and abs(line.center[1] - _row_y(label)) < 260
                 and line.center[1] > _row_y(label)]
        return names

    def set_method(self, name: str) -> str:
        """Choose ``name`` in the Method combo and return the new value."""
        if _key(name) not in {_key(m) for m in RAPID_DIMENSION_METHODS}:
            raise ValueError("unknown Rapid Dimension method: %r" % (name,))
        current = self.method()
        if current is not None and _key(current) == _key(name):
            return current
        self.open_menu()
        lines = self.op.ocr(full_screen=True)
        wanted = _key(name)
        hit = None
        for line in lines:
            if _key(line.text) == wanted and line.x > self.dialog.window.rect.x + 100:
                hit = line
                break
        if hit is None:
            # Fall back to the recorded method-menu rows (window-relative):
            # the popup opens under the Method row; items are 20 px apart.
            label = self.label_line()
            if label is not None and name in RAPID_DIMENSION_METHODS:
                index = RAPID_DIMENSION_METHODS.index(name)
                self.op.click(int(self.dialog.window.rect.x + 222),
                              _row_y(label) + 22 + 20 * index)
        else:
            self.op.click(int(hit.center[0]), int(hit.center[1]))
        self.op.wait(1.2)
        return self.method() or name

    def show_shortcuts(self) -> list[str]:
        """Click ``Show Shortcuts`` in the Method menu."""
        self.open_menu()
        lines = self.op.ocr(full_screen=True)
        item = None
        for line in lines:
            if _key(line.text) == _key("Show Shortcuts"):
                item = line
                break
        if item is None:
            raise LookupError("Show Shortcuts menu item not found")
        self.op.click(int(item.center[0]), int(item.center[1]))
        self.op.wait(1.2)
        return item.text


class RapidSettings:
    """The Settings group: the Settings button and Select Dimension to Inherit."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine | None":
        return _line_of(self.dialog.lines(), "Select Dimension to Inherit")

    def inherit_active(self) -> bool:
        line = self.line()
        return bool(line is not None and self.dialog.row_state(line)["active"])

    def inherit_dimension(self, x: int, y: int, *, settle: float = 1.2) -> None:
        """Arm Select Dimension to Inherit and click an existing dimension."""
        line = self.line()
        if line is None:
            raise LookupError("Select Dimension to Inherit row not found")
        self.op.click(int(line.x + 40), _row_y(line))
        self.op.wait(0.6)
        self.op.click(int(x), int(y))
        self.op.wait(settle)

    def open(self, *, timeout: float = 12.0) -> "RapidDimensionSettings":
        return self.dialog.open_settings(timeout=timeout)


class RapidFooter:
    """The footer: Rapid Dimension only offers Close."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def close(self) -> None:
        lines = self.dialog.lines()
        line = _line_of(lines, "Close")
        if line is None:
            self.op.chord("esc")
        else:
            self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.8)

    def exists(self) -> bool:
        return _line_of(self.dialog.lines(), "Close") is not None


class RapidDialogOptions:
    """The title-bar gear / Reset / Help / Close controls."""

    def __init__(self, dialog: "RapidDimensionDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _tab_points(self) -> list[tuple[int, int]]:
        rect = self.dialog.window.rect
        return [(int(rect.x + 16), int(rect.y + 14)),
                (int(rect.x + rect.width - 46), int(rect.y + 14)),
                (int(rect.x + rect.width - 25), int(rect.y + 14)),
                (int(rect.x + rect.width - 5), int(rect.y + 14))]

    def open_gear(self) -> list[str]:
        rect = self.dialog.window.rect
        self.op.click(int(rect.x + 16), int(rect.y + 14))
        self.op.wait(0.8)
        lines = self.op.ocr(full_screen=True)
        return [line.text for line in lines
                if rect.x - 10 <= line.center[0] <= rect.x + 260
                and rect.y <= line.center[1] <= rect.y + 220]

    def items(self) -> list[str]:
        return list(RAPID_DIMENSION_GEAR)

    def click_item(self, label: str) -> None:
        lines = self.op.ocr(full_screen=True)
        wanted = _key(label)
        for line in lines:
            if _key(line.text) == wanted:
                self.op.click(int(line.center[0]), int(line.center[1]))
                self.op.wait(0.8)
                return
        raise LookupError("gear menu item not found: %r" % (label,))

    def hide_collapsed_groups(self) -> None:
        self.open_gear()
        self.click_item("Hide Collapsed Groups")

    def show_collapsed_groups(self) -> None:
        self.open_gear()
        self.click_item("Hide Show Collapsed Groups")

    def reset(self) -> None:
        rect = self.dialog.window.rect
        self.op.click(int(rect.x + rect.width - 46), int(rect.y + 14))
        self.op.wait(1.2)

    def help(self) -> None:
        rect = self.dialog.window.rect
        self.op.click(int(rect.x + rect.width - 25), int(rect.y + 14))
        self.op.wait(1.0)

    def collapse(self) -> None:
        self.open_gear()
        self.click_item("Dialog Options")
        self.click_item("Style")

    def close(self) -> None:
        self.dialog.footer.close()


class RapidDimensionDialog:
    """The NX 2606 **Rapid Dimension** dialog and all of its controls."""

    TITLE = RAPID_DIMENSION_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.references = RapidReferences(self)
        self.origin = RapidOrigin(self)
        self.orientation = RapidOrientation(self)
        self.associated = RapidAssociated(self)
        self.measurement = RapidMeasurement(self)
        self.settings = RapidSettings(self)
        self.footer = RapidFooter(self)
        self.dialog_options = RapidDialogOptions(self)

    # -- window / text -----------------------------------------------------
    def exists(self) -> bool:
        return _dialog_window(self.op, self.TITLE, 0.0) is not None

    def refresh(self) -> "RapidDimensionDialog":
        found = _dialog_window(self.op, self.TITLE, 1.5)
        if found is None:
            raise LookupError("Rapid Dimension dialog is not open")
        self.window = found
        return self

    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def has(self, label: str) -> bool:
        return _line_of(self.lines(), label) is not None

    def status(self) -> str:
        """The bottom status-bar prompt for the active step."""
        lines = self.op.ocr(full_screen=True)
        for line in sorted(lines, key=lambda l: l.center[1], reverse=True):
            text = (line.text or "").strip().lower()
            if ("rapid dimension" in text or text == "specify origin"
                    or "select dimension to inherit" in text):
                return line.text.strip()
        return ""

    # -- groups ------------------------------------------------------------
    def groups(self) -> list[str]:
        lines = self.lines()
        return [name for name in RAPID_DIMENSION_GROUPS
                if _group_label(lines, name) is not None]

    def group_children(self, name: str) -> list[str]:
        lines = self.lines()
        return [child for child in RAPID_DIMENSION_GROUP_CHILDREN.get(name, ())
                if _line_of(lines, child) is not None]

    def group_open(self, name: str) -> bool:
        return bool(self.group_children(name))

    def expand_group(self, name: str) -> bool:
        """Expand a collapsed group by clicking its header (idempotent)."""
        if self.group_open(name):
            return True
        line = _group_label(self.lines(), name)
        if line is None:
            raise LookupError("dialog group not found: %r" % (name,))
        self.op.click(int(line.center[0]), _row_y(line))
        self.op.wait(0.8)
        return self.group_open(name)

    def collapse_group(self, name: str) -> bool:
        if not self.group_open(name):
            return False
        line = _group_label(self.lines(), name)
        if line is None:
            raise LookupError("dialog group not found: %r" % (name,))
        self.op.click(int(line.center[0]), _row_y(line))
        self.op.wait(0.8)
        return not self.group_open(name)

    # -- pixel readers -----------------------------------------------------
    def row_state(self, line: "OcrLine") -> dict:
        """Tick / required / active state of a selection row."""
        shot = self.op.screenshot_full()
        rect = self.window.rect
        selected = False
        required = False
        active_hits = 0
        active_total = 0
        # tick / asterisk sit left of the row label
        x0 = max(rect.x, int(line.x) - 30)
        x1 = min(rect.x + rect.width - 1, int(line.x) + 4)
        y0 = max(rect.y, int(line.y))
        y1 = min(rect.y + rect.height - 1, int(line.y + line.height))
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                try:
                    r, g, b = shot.pixel(xx, yy)
                except Exception:
                    continue
                if g > 150 and g > r + 70 and g > b + 70:
                    selected = True
                if r > 170 and r > g + 90 and r > b + 60:
                    required = True
        # orange active-row background between the label and the dialog edge
        ax0 = min(rect.x + rect.width - 60, int(line.x) + 60)
        ax1 = rect.x + rect.width - 40
        cy = _row_y(line)
        for yy in range(max(rect.y, cy - 5), min(rect.y + rect.height, cy + 6)):
            for xx in range(max(rect.x, ax0), min(rect.x + rect.width, ax1)):
                active_total += 1
                try:
                    r, g, b = shot.pixel(xx, yy)
                except Exception:
                    continue
                if r > 225 and 150 < g < 230 and 110 < b < 200 and r > g + 15 and g > b + 10:
                    active_hits += 1
        active = active_total > 0 and active_hits > active_total * 0.3
        return {"selected": selected, "required": required, "active": active}

    def _checkbox_state(self, line: "OcrLine") -> bool:
        if any(mark in line.text for mark in _CHECK_GLYPH):
            return True
        shot = self.op.screenshot_full()
        rect = self.window.rect
        x0 = max(rect.x + 2, int(line.x) - 28)
        x1 = min(rect.x + rect.width - 1, int(line.x) + 2)
        y0 = max(rect.y, int(line.y) + 1)
        y1 = min(rect.y + rect.height - 1, int(line.y + line.height) - 1)
        hits = 0
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                try:
                    r, g, b = shot.pixel(xx, yy)
                except Exception:
                    continue
                if ((b > 80 and b > r + 35 and g > r + 20)
                        or (g > 150 and g > r + 40 and g > b + 60)):
                    hits += 1
        return hits >= 2

    def checkbox(self, label: str) -> bool:
        line = _line_of(self.lines(), label)
        if line is None:
            raise LookupError("checkbox row not found: %r" % (label,))
        return self._checkbox_state(line)

    def set_checkbox(self, label: str, checked: bool) -> bool:
        line = _line_of(self.lines(), label)
        if line is None:
            raise LookupError("checkbox row not found: %r" % (label,))
        if self._checkbox_state(line) == checked:
            return checked
        self.op.click(int(line.x) - 12, _row_y(line))
        self.op.wait(0.5)
        line = _line_of(self.lines(), label)
        if line is None:
            raise LookupError("checkbox row disappeared: %r" % (label,))
        if self._checkbox_state(line) != checked:
            self.op.click(int(line.x) - 12, _row_y(line))
            self.op.wait(0.5)
            line = _line_of(self.lines(), label)
            if line is None:
                raise LookupError("checkbox row disappeared: %r" % (label,))
        return self._checkbox_state(line)

    # -- settings window ---------------------------------------------------
    def open_settings(self, *, timeout: float = 12.0) -> "RapidDimensionSettings":
        existing = _dialog_window(self.op, RAPID_DIMENSION_SETTINGS_TITLE, 0.2)
        if existing is not None:
            return RapidDimensionSettings(self.op, existing)
        # The Settings group is collapsible; expand it before looking for its
        # (second) "Settings" label - the button row - not the header.
        try:
            self.expand_group("Settings")
        except Exception:
            pass
        candidates = [line for line in self.lines()
                      if _key(line.text) == _key("Settings")]
        candidates.sort(key=lambda l: l.center[1])
        line = candidates[-1] if len(candidates) >= 2 else None
        if line is None:
            raise LookupError("Settings row not found")
        rect = self.window.rect
        self.op.click(int(rect.x + rect.width - 36), _row_y(line) + 4)
        window = self.op.find_window(RAPID_DIMENSION_SETTINGS_TITLE,
                                     exact=True, timeout=timeout)
        self.op.wait(0.8)
        return RapidDimensionSettings(self.op, window)

    def close(self) -> None:
        self.footer.close()


class RapidDimensionSettings:
    """The **Rapid Dimension Settings** window opened by the Settings button."""

    TITLE = RAPID_DIMENSION_SETTINGS_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)

    def exists(self) -> bool:
        return _dialog_window(self.op, self.TITLE, 0.0) is not None

    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def tree_items(self) -> list[str]:
        lines = self.lines()
        return [name for name in RAPID_DIMENSION_SETTINGS_TREE
                if any(_key(line.text).lstrip("+") == _key(name) for line in lines)]

    def select(self, name: str) -> str:
        """Click a tree section and return the OCR text of the property pane."""
        lines = self.lines()
        hit = None
        for line in lines:
            if _key(line.text).lstrip("+") == _key(name):
                hit = line
                break
        if hit is None:
            raise LookupError("settings tree item not found: %r" % (name,))
        self.op.click(int(hit.center[0]), int(hit.center[1]))
        self.op.wait(1.0)
        return self.text()

    def properties(self) -> list[str]:
        """Property labels shown to the right of the tree."""
        rect = self.window.rect
        return [line.text for line in self.lines()
                if line.center[0] > rect.x + 180]

    def open_gear(self) -> list[str]:
        rect = self.window.rect
        self.op.click(int(rect.x + 16), int(rect.y + 14))
        self.op.wait(0.8)
        lines = self.op.ocr(full_screen=True)
        return [line.text for line in lines
                if rect.x - 10 <= line.center[0] <= rect.x + 260
                and rect.y <= line.center[1] <= rect.y + 220]

    def close(self) -> None:
        self.op.chord("esc")
        self.op.wait(0.8)


def open_rapid_dimension(op: "NXOperator", *, timeout: float = 15.0) -> RapidDimensionDialog:
    """Return the open NX Rapid Dimension dialog, opening it when needed."""
    existing = _dialog_window(op, RAPID_DIMENSION_TITLE, 0.3)
    if existing is not None:
        existing.focus()
        op.wait(0.3)
        return RapidDimensionDialog(op, existing)
    settings = _dialog_window(op, RAPID_DIMENSION_SETTINGS_TITLE, 0.2)
    if settings is not None:
        settings.focus()
        op.wait(0.2)
        op.chord("esc")
        op.wait(0.8)
        existing = _dialog_window(op, RAPID_DIMENSION_TITLE, 1.5)
        if existing is not None:
            existing.focus()
            op.wait(0.3)
            return RapidDimensionDialog(op, existing)

    op.focus()
    op.wait(0.3)
    target = next((w for w in windows()
                   if w.process == "ugraf.exe" and "Designcenter Modeling" in w.title
                   and w.rect.width > 800), None)
    if target is None:
        target = op.focus()

    def ribbon_lines() -> list["OcrLine"]:
        return [line for line in op.ocr(full_screen=True)
                if "rapid" in _key(line.text)
                and line.center[0] < target.rect.x + 160
                and target.rect.y + 50 <= line.center[1] <= target.rect.y + 170]

    lines = ribbon_lines()
    if not lines:
        # The PMI ribbon must be visible.  Click its tab, or activate the PMI
        # application through the title-bar dropdown when the add-on tab is
        # not loaded yet.
        tab = None
        for line in op.ocr(full_screen=True):
            if _key(line.text) == "pmi" and target.rect.y + 25 <= line.center[1] <= target.rect.y + 70:
                tab = line
                break
        if tab is not None:
            op.click(int(tab.center[0]), int(tab.center[1]))
            op.wait(1.0)
        else:
            from .pmi import activate_application
            activate_application(op, "PMI")
            op.wait(1.0)
        lines = ribbon_lines()
    clicked = False
    if lines:
        line = lines[0]
        # Rapid is the left-most icon of the group; the OCR row is the label
        # text underneath the icon.
        op.click(int(line.x + 12), int(line.y - 20))
        clicked = True
    else:
        action = op.click_action("PMI", "Rapid")
        clicked = action is not None
    if not clicked:
        raise LookupError("Rapid Dimension ribbon entry not found")
    op.wait(1.0)
    window = op.find_window(RAPID_DIMENSION_TITLE, exact=True, timeout=timeout)
    op.wait(0.6)
    return RapidDimensionDialog(op, window)
