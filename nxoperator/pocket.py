"""Objects for the NX 2606 **Pocket (Legacy)** command.

``Pocket (Legacy)`` is a legacy command reached through the Ctrl+Space command
search; it is not on the Home ribbon by default.  The first window is a type
chooser with ``Cylindrical`` / ``Rectangular`` / ``General``; each type has its
own docked panel at the right edge of the screen::

    from nxoperator import NXOperator

    op = NXOperator()
    pocket = op.open_pocket("Cylindrical")     # type chooser -> placement
    pocket.select_face(900, 450)               # -> Enter Pocket parameters
    p = pocket.parameters()
    p.diameter.set(20)
    p.depth.set(12)
    p.floor_radius.set(3)
    p.taper_angle.set(0)
    pocket.footer().ok()                       # -> Positioning
    pos = pocket.positioning()
    pos.point_onto_point()                     # -> Point onto Point window
    pos.ok()                                   # -> Select target object
    pos.select_target_at(834, 220)             # -> Select tool edge
    pos.select_tool_edge_at(1002, 377)         # -> Set Arc Position
    pos.choose_arc_position("Arc Center")      # created, back at placement

Stages observed on NX 2606 (1832x1026, English UI):

* **Type chooser** - window ``Pocket``: rows ``Cylindrical`` / ``Rectangular``
  / ``General``; footer ``OK`` / ``Back`` / ``Cancel``; status ``Choose Pocket
  type``.  ``Cylindrical`` and ``Rectangular`` keep the chooser until ``OK`` is
  pressed.  ``General`` launches the separate **General Pocket** command.
* **Placement** - window ``Cylindrical Pocket`` / ``Rectangular Pocket``:
  ``Name``; rows ``Solid Face`` and ``Datum Plane`` (alternative selection
  filters; ``Datum Plane`` opens a ``Select Object`` window with the prompt
  ``Select Datum Plane``); ``OK`` / ``Back`` / ``Cancel``; status ``Select
  planar placement face``.
* **Parameters (Cylindrical)** - same window: ``Pocket Diameter`` (default
  20), ``Depth`` (default 0.5), ``Floor Radius`` (default 0), ``Taper Angle``
  (default 0); status ``Enter Pocket parameters``.
* **Parameters (Rectangular)** - same window: ``Length``, ``Width``, ``Depth``,
  ``Corner Radius``, ``Floor Radius``, ``Taper Angle`` (defaults 1/1/1/0/0/0).
  For a rectangular pocket the **Horizontal Reference** chooser comes *before*
  these parameters: the rectangle needs a horizontal reference to orient it.
* **Positioning** - window ``Positioning``: nine method icons in two rows; a
  ``Reverse Normal`` button and ``OK`` / ``Back`` / ``Cancel``.  Status
  ``Choose Positioning method``; the bottom bar shows ``Feature position is
  underspecified`` until the position is constrained.
* **Method windows** - one window per method (``Horizontal Reference`` for
  Horizontal and Vertical, otherwise a window named after the method).  Each
  has a ``Name`` field and ``OK`` / ``Back`` / ``Cancel``; some also have an
  ``Identify Solid Face`` row.  After ``OK`` the status bar asks for the target
  object / edge / datum and the window stays open for the viewport pick.
* **Horizontal / Vertical Reference** - rows ``End Point``, ``Solid Face``,
  ``Datum Axis``, ``Datum Plane`` and the opposite ``Vertical Reference`` /
  ``Horizontal Reference``.  Choosing a row opens a ``Select Object`` window
  with the matching prompt (``Select end point`` ...).
* **Set Arc Position** - rows ``End Point`` / ``Arc Center`` / ``Tangent
  Point``, shown when the tool edge of a circular pocket is picked.  Choosing
  a row commits the positioning.
* **General Pocket** - the ``General`` chooser entry opens a taller
  ``General Pocket`` panel: a ``Selection Steps`` icon grid, ``Filter``
  (``Collector``), ``Outline Alignment Method`` (``Align Ends``), ``Placement
  Radius`` / ``Floor Radius`` / ``Corner Radius`` (each with a ``Constant``
  method row), ``Reverse Pocket Region``, ``Attach Pocket``, ``Confirm Upon
  Apply`` and ``OK`` / ``Apply`` / ``Cancel``.

There is no gear menu / Reset / favourite in the legacy ``Pocket`` panel: the
title bar only carries ``?`` and ``X``.  All automation is real UI input
(OCR + pointer/keyboard); no NX SDK is used.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimRowButton,
    TrimValue,
    _label_key,
    _first_number,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "POCKET_TITLE",
    "POCKET_ENTRY",
    "POCKET_TYPES",
    "POCKET_TITLES",
    "POCKET_FIELDS",
    "POCKET_FOOTER_BUTTONS",
    "POCKET_POSITIONING_METHODS",
    "POCKET_POSITIONING_ICONS",
    "POCKET_METHOD_WINDOWS",
    "POCKET_METHOD_PROMPTS",
    "POCKET_REFERENCE_TYPES",
    "POCKET_ARC_POSITIONS",
    "POCKET_STATUS",
    "POCKET_UNDERSPECIFIED",
    "POCKET_GENERAL_TITLE",
    "POCKET_GENERAL_FIELDS",
    "POCKET_GENERAL_CHECKS",
    "POCKET_GENERAL_BUTTONS",
    "PocketDialog",
    "PocketTypeChooser",
    "PocketFooter",
    "PocketName",
    "PocketPlacement",
    "PocketParameters",
    "PocketPositioning",
    "PocketMethod",
    "PocketGeneral",
    "PocketDropdown",
]

POCKET_TITLE = "Pocket"

#: Entry point of the legacy command.
POCKET_ENTRY = "Ctrl+Space command search > Pocket (Legacy)"

#: The three entries of the type chooser, in screen order.
POCKET_TYPES = ("Cylindrical", "Rectangular", "General")

#: Window titles of the legacy wizard stages.
POCKET_TITLES = (
    "Pocket",
    "Cylindrical Pocket",
    "Rectangular Pocket",
    "Positioning",
    "Horizontal Reference",
    "Vertical Reference",
    "Parallel",
    "Perpendicular",
    "Parallel at Distance",
    "Angular",
    "Point onto Point",
    "Point onto Line",
    "Line onto Line",
    "Set Arc Position",
    "Select Object",
    "General Pocket",
    "Identify Solid Face",
)

#: The separate General Pocket command opened by the ``General`` entry.
POCKET_GENERAL_TITLE = "General Pocket"

#: Numeric parameter labels per type (in screen order).
POCKET_FIELDS = {
    "Cylindrical": ("Pocket Diameter", "Depth", "Floor Radius", "Taper Angle"),
    "Rectangular": ("Length", "Width", "Depth", "Corner Radius",
                    "Floor Radius", "Taper Angle"),
}

#: Footer buttons of the legacy stages.
POCKET_FOOTER_BUTTONS = ("OK", "Back", "Cancel")

#: Positioning method titles in icon order (two rows: 6 + 3).
POCKET_POSITIONING_METHODS = (
    "Horizontal", "Vertical", "Parallel", "Perpendicular",
    "Parallel at Distance", "Angular",
    "Point onto Point", "Point onto Line", "Line onto Line",
)

#: Icon centres as (dx, dy) inside the ``Positioning`` window (322 x 183).
POCKET_POSITIONING_ICONS = {
    "Horizontal": (78, 42),
    "Vertical": (115, 42),
    "Parallel": (148, 42),
    "Perpendicular": (182, 42),
    "Parallel at Distance": (217, 42),
    "Angular": (248, 42),
    "Point onto Point": (78, 82),
    "Point onto Line": (115, 82),
    "Line onto Line": (148, 82),
}

#: Window title opened by each positioning method.
POCKET_METHOD_WINDOWS = {
    "Horizontal": "Horizontal Reference",
    "Vertical": "Horizontal Reference",
    "Parallel": "Parallel",
    "Perpendicular": "Perpendicular",
    "Parallel at Distance": "Parallel at Distance",
    "Angular": "Angular",
    "Point onto Point": "Point onto Point",
    "Point onto Line": "Point onto Line",
    "Line onto Line": "Line onto Line",
}

#: Status-bar prompt after ``OK`` in each method window.
POCKET_METHOD_PROMPTS = {
    "Parallel": "Select target object",
    "Perpendicular": "Select target edge/datum",
    "Parallel at Distance": "Select target edge/datum",
    "Angular": "Select target edge/datum",
    "Point onto Point": "Select target object",
    "Point onto Line": "Select target edge/datum",
    "Line onto Line": "Select target edge/datum",
}

#: Reference rows of the Horizontal / Vertical Reference chooser.
POCKET_REFERENCE_TYPES = (
    "End Point", "Solid Face", "Datum Axis", "Datum Plane",
    "Vertical Reference", "Horizontal Reference",
)

#: Rows of the Set Arc Position window.
POCKET_ARC_POSITIONS = ("End Point", "Arc Center", "Tangent Point")

#: Status-bar prompt of the main stages.
POCKET_STATUS = {
    "type": "Choose Pocket type",
    "placement": "Select planar placement face",
    "parameters": "Enter Pocket parameters",
    "positioning": "Choose Positioning method",
    "general": "Select placement faces of pocket.",
    "datum": "Select Datum Plane",
    "identify": "Select cylindrical or conical face",
}

#: Warning shown in the Positioning stage until the position is complete.
POCKET_UNDERSPECIFIED = "Feature position is underspecified"

#: General Pocket radius fields and method rows.
POCKET_GENERAL_FIELDS = ("Placement Radius", "Floor Radius", "Corner Radius")
POCKET_GENERAL_METHODS = ("Constant",)

#: General Pocket check boxes.
POCKET_GENERAL_CHECKS = (
    "Reverse Pocket Region", "Attach Pocket", "Confirm Upon Apply",
)

#: General Pocket footer buttons.
POCKET_GENERAL_BUTTONS = ("OK", "Apply", "Cancel")

_ALL_FIELDS = tuple(
    dict.fromkeys(label for labels in POCKET_FIELDS.values() for label in labels)
)


def _now() -> float:
    return time.time()


def _pocket_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() in POCKET_TITLES + (POCKET_GENERAL_TITLE,)]


def _current_pocket_window() -> Window | None:
    return next(iter(_pocket_windows()), None)


def _modal_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() in ("Message", "Error", "Alert Dialog")]


class PocketDialog:
    """The whole Pocket (Legacy) / General Pocket command and its stages."""

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else _current_pocket_window()
        if self.window is None:
            raise LookupError("Pocket dialog is not open")
        self._type: str | None = self.type()

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", type: str = "Cylindrical", *,
             timeout: float = 20.0) -> "PocketDialog":
        """Open the command and choose ``type`` (Cylindrical / Rectangular / General)."""
        if type not in POCKET_TYPES:
            raise ValueError("Pocket type must be one of " + ", ".join(POCKET_TYPES))
        # Close any Pocket window that is still open.
        for _attempt in range(10):
            window = _current_pocket_window()
            if window is None:
                break
            dialog = cls(op, window)
            try:
                dialog.cancel()
            except LookupError:
                op.chord("escape")
                op.wait(0.5)
            op.wait(0.5)
        if _current_pocket_window() is not None:
            raise RuntimeError("Pocket command is open and could not be cancelled")
        op.focus()
        op.wait(0.3)
        # The command search popup takes keyboard focus as soon as the first
        # characters match; type slowly and pick the single result row.
        window = None
        for _attempt in range(3):
            op.key("escape")
            op.wait(0.3)
            op.chord("ctrl+space")
            op.wait(1.0)
            for key in ("home", "shift+end", "delete"):
                op.chord(key)
                op.wait(0.05)
            op.type_text("Pocket (Legacy)", per_char=0.07)
            op.wait(1.6)
            op.key("down")
            op.wait(0.35)
            op.key("enter")
            deadline = _now() + min(max(timeout, 5.0), 10.0)
            while _now() < deadline:
                window = next((w for w in windows()
                               if w.process == "ugraf.exe"
                               and w.title.strip() == POCKET_TITLE), None)
                if window is not None:
                    break
                op.wait(0.25)
            if window is not None:
                break
            op.key("escape")
            op.wait(0.5)
        if window is None:
            raise RuntimeError("Pocket type chooser did not appear")
        window.focus()
        op.wait(0.8)
        dialog = cls(op, window)
        dialog.select_type(type)
        return dialog

    def exists(self) -> bool:
        return _current_pocket_window() is not None

    def refresh(self) -> Window:
        for _attempt in range(15):
            window = _current_pocket_window()
            if window is not None:
                self.window = window
                return window
            self.op.wait(0.2)
        raise LookupError("Pocket dialog is not open")

    def focus(self) -> None:
        self.refresh().focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 2:
                return lines
            self.op.wait(0.3)
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for attempt in range(3 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == 2:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Pocket label %r not found" % needle)
        return matches[index]

    # ---------------------------------------------------------------- stages
    def title(self) -> str:
        return self.refresh().title.strip()

    def stage(self) -> str:
        """Type / placement / parameters / positioning / method / general ..."""
        title = self.title()
        if title == POCKET_TITLE:
            return "type"
        if title == POCKET_GENERAL_TITLE:
            return "general"
        if title == "Positioning":
            return "positioning"
        if title == "Set Arc Position":
            return "arc_position"
        if title == "Select Object":
            return "select_object"
        if title == "Identify Solid Face":
            return "identify"
        if title in ("Horizontal Reference", "Vertical Reference"):
            return "reference"
        if title in POCKET_POSITIONING_METHODS:
            return "method"
        if title in ("Cylindrical Pocket", "Rectangular Pocket"):
            keys = {_label_key(line.text) for line in self.read_lines()}
            if keys & {_label_key(name) for name in _ALL_FIELDS}:
                return "parameters"
            return "placement"
        return "unknown"

    def type(self) -> str | None:
        try:
            title = self.title()
        except LookupError:
            return getattr(self, "_type", None)
        for value in ("Cylindrical", "Rectangular"):
            if title == value + " Pocket":
                return value
        if title == POCKET_GENERAL_TITLE:
            return "General"
        return getattr(self, "_type", None)

    def method_name(self) -> str | None:
        title = self.title()
        for name in POCKET_POSITIONING_METHODS:
            if title == POCKET_METHOD_WINDOWS[name]:
                return name
        return None

    # ---------------------------------------------------------------- status
    def _status_lines(self) -> list["OcrLine"]:
        # A thin status strip (46 px) is below RapidOCR's minimum text area on
        # this desktop; a 100 px strip is detected and then filtered.
        lines = self.op.ocr(region=(0, 920, 1832, 100))
        return sorted([line for line in lines if 940 <= line.y < 980],
                      key=lambda item: (item.y, item.x))

    def status(self) -> str | None:
        lines = self._status_lines()
        parts = [line.text.strip() for line in lines if line.text.strip()]
        return " | ".join(parts) if parts else None

    def prompt(self) -> str | None:
        """The current status-bar prompt / instruction (bottom left)."""
        lines = self._status_lines()
        known = list(POCKET_STATUS.values()) + list(POCKET_METHOD_PROMPTS.values())
        for prompt in known:
            if any(prompt in line.text for line in lines):
                return prompt
        left = [line.text.strip() for line in lines
                if line.x < 700 and line.text.strip()]
        return " ".join(left) if left else None

    def warning(self) -> str | None:
        """The warning line (bottom centre), e.g. underspecified position."""
        lines = [line.text.strip() for line in self._status_lines()
                 if 700 <= line.x < 1500 and line.text.strip()]
        return " ".join(lines) if lines else None

    def underspecified(self) -> bool:
        return POCKET_UNDERSPECIFIED in (self.warning() or "")

    # -------------------------------------------------------------- messages
    def message(self, *, dismiss: bool = True) -> str | None:
        modals = _modal_windows()
        if not modals:
            return None
        texts: list[str] = []
        for modal in modals:
            lines = self.op.ocr(window=modal)
            body = [line.text.strip() for line in lines
                    if line.text.strip() and line.text.strip() not in
                    (modal.title.strip(), "OK", "Yes", "No", "Cancel")]
            texts.append(" ".join(body))
            if dismiss:
                ok = next((line for line in lines
                           if line.text.strip() in ("OK", "Yes")), None)
                if ok is not None:
                    self.op.click(*ok.center)
                else:
                    self.op.click(modal.rect.x + modal.rect.width - 18,
                                  modal.rect.y + 17)
                self.op.wait(0.5)
        return " | ".join(texts)

    # -------------------------------------------------------------- subviews
    def name(self) -> "PocketName":
        return PocketName(self)

    def footer(self) -> "PocketFooter":
        return PocketFooter(self)

    def chooser(self) -> "PocketTypeChooser":
        if self.stage() != "type":
            raise LookupError("Pocket is not at its type chooser")
        return PocketTypeChooser(self)

    def placement(self) -> "PocketPlacement":
        if self.stage() != "placement":
            raise LookupError("Pocket is not waiting for its placement face")
        return PocketPlacement(self)

    def parameters(self) -> "PocketParameters":
        if self.stage() != "parameters":
            raise LookupError("Pocket is not at its parameters stage")
        return PocketParameters(self)

    def positioning(self) -> "PocketPositioning":
        return PocketPositioning(self)

    def method(self) -> "PocketMethod":
        return PocketMethod(self)

    def general(self) -> "PocketGeneral":
        if self.stage() != "general":
            raise LookupError("General Pocket is not open")
        return PocketGeneral(self)

    def help(self) -> None:
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 85, window.rect.y + 15)
        self.op.wait(0.5)

    def close_titlebar(self) -> None:
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 18, window.rect.y + 15)
        self.op.wait(0.6)

    # --------------------------------------------------------------- actions
    def select_type(self, type: str) -> "PocketDialog":
        """Choose ``Cylindrical`` / ``Rectangular`` / ``General``."""
        if type not in POCKET_TYPES:
            raise ValueError("Pocket type must be one of " + ", ".join(POCKET_TYPES))
        if self.stage() != "type":
            raise LookupError("Pocket type chooser is not showing")
        line = self.find(type)
        self.window.focus()
        self.op.click(*line.center)
        self._type = type
        self.op.wait(0.7)
        deadline = _now() + 8.0
        while _now() < deadline:
            current = _current_pocket_window()
            if current is not None and current.title.strip() != POCKET_TITLE:
                self.window = current
                self.refresh()
                return self
            # Cylindrical / Rectangular stay at the chooser until OK.
            try:
                ok = self.find("OK")
            except LookupError:
                ok = None
            if ok is not None:
                self.op.click(*ok.center)
                self.op.wait(0.6)
            self.op.wait(0.2)
        raise RuntimeError("Pocket type chooser did not advance")

    def select_face(self, x: int, y: int, *, settle: float = 1.2) -> dict:
        """Pick the planar placement face in the viewport.

        Returns ``{"stage": ..., "values": ...}``; for a cylindrical pocket the
        stage becomes ``parameters``, for a rectangular pocket it becomes
        ``reference`` (the Horizontal Reference chooser).
        """
        if self.stage() != "placement":
            raise LookupError("Pocket is not waiting for its placement face")
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        error = self.message()
        if error:
            return {"error": error, "stage": self.stage()}
        deadline = _now() + 12.0
        while _now() < deadline:
            try:
                stage = self.stage()
            except LookupError:
                stage = "placement"
            if stage != "placement":
                break
            self.op.wait(0.3)
        return {"stage": self.stage(),
                "values": (self.parameters().values()
                           if self.stage() == "parameters" else None)}

    def ok(self) -> str:
        """Press OK on the current stage; returns the stage afterwards."""
        self.footer().ok()
        try:
            return self.stage()
        except LookupError:
            return ""

    def back(self) -> str:
        self.footer().back()
        try:
            return self.stage()
        except LookupError:
            return ""

    def cancel(self) -> None:
        try:
            self.footer().cancel()
        except LookupError:
            self.op.chord("escape")
            self.op.wait(0.5)


class PocketTypeChooser:
    """Stage 1: Cylindrical / Rectangular / General."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    @property
    def items(self) -> list[str]:
        labels = {_label_key(line.text) for line in self.dialog.lines()}
        return [value for value in POCKET_TYPES if _label_key(value) in labels]

    def choose(self, type: str) -> "PocketDialog":
        return self.dialog.select_type(type)

    def ok(self) -> None:
        self.dialog.footer().ok()

    def back(self) -> None:
        self.dialog.footer().back()

    def cancel(self) -> None:
        self.dialog.footer().cancel()


class PocketFooter:
    """The OK / Back / Cancel (and General Pocket's Apply) row."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def buttons(self) -> list[str]:
        labels = {_label_key(line.text) for line in self.dialog.lines()}
        wanted = POCKET_GENERAL_BUTTONS if self.dialog.stage() == "general" \
            else POCKET_FOOTER_BUTTONS
        return [label for label in wanted if _label_key(label) in labels]

    def _button(self, label: str, *, settle: float = 1.2) -> None:
        line = self.dialog.find(label)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self) -> None:
        self._button("OK", settle=1.4)

    def apply(self) -> None:
        self._button("Apply", settle=1.8)

    def back(self) -> None:
        self._button("Back", settle=1.0)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.0)


class PocketName:
    """The ``Name`` text field shown by the placement / method / param stages."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def value(self) -> str:
        lines = self.dialog.lines()
        label = self.dialog.find("Name", lines=lines)
        same_row = [line for line in lines
                    if abs(line.y - label.y) <= 10 and line.x > label.x + 30]
        same_row.sort(key=lambda item: item.x)
        return same_row[0].text.strip() if same_row else ""

    def set(self, text: str) -> None:
        label = self.dialog.find("Name")
        window = self.dialog.window
        y = label.y + max(4, label.height // 2)
        x = int(label.x + 150)
        window.focus()
        self.op.click(x, y)
        self.op.wait(0.25)
        self.op.type_text(str(text))
        self.op.wait(0.2)
        self.op.chord("tab")
        self.op.wait(0.4)


class PocketPlacement:
    """The placement stage: Solid Face / Datum Plane selection rows."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.solid_face = TrimRowButton(dialog, "Solid Face")
        self.datum_plane = TrimRowButton(dialog, "Datum Plane")

    def prompt(self) -> str | None:
        return self.dialog.prompt()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> dict:
        """Click the placement face (or datum plane) in the viewport."""
        self.dialog.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        return {"stage": self.dialog.stage(), "prompt": self.dialog.prompt()}

    def choose_solid_face(self) -> str:
        """Press the ``Solid Face`` row (switches to the solid-face filter)."""
        self.solid_face.click()
        return self.dialog.stage()

    def choose_datum_plane(self) -> str:
        """Press the ``Datum Plane`` row -> Select Object (Select Datum Plane)."""
        self.datum_plane.click()
        self.op.wait(0.6)
        return self.dialog.stage()


class PocketParameters:
    """The numeric fields of the chosen type."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.type = dialog.type() or ""
        self.diameter = TrimValue(dialog, "Pocket Diameter")
        self.depth = TrimValue(dialog, "Depth")
        self.floor_radius = TrimValue(dialog, "Floor Radius")
        self.taper_angle = TrimValue(dialog, "Taper Angle")
        self.length = TrimValue(dialog, "Length")
        self.width = TrimValue(dialog, "Width")
        self.corner_radius = TrimValue(dialog, "Corner Radius")

    def field(self, label: str) -> TrimValue:
        value = {
            "Pocket Diameter": self.diameter,
            "Depth": self.depth,
            "Floor Radius": self.floor_radius,
            "Taper Angle": self.taper_angle,
            "Length": self.length,
            "Width": self.width,
            "Corner Radius": self.corner_radius,
        }.get(label)
        if value is None:
            raise LookupError("Pocket %s has no %r field"
                              % (self.type or "stage", label))
        return value

    def labels(self) -> list[str]:
        present = {_label_key(line.text) for line in self.dialog.lines()}
        return [label for label in POCKET_FIELDS.get(self.type, ())
                if _label_key(label) in present]

    def values(self) -> dict[str, float | None]:
        out: dict[str, float | None] = {}
        for label in POCKET_FIELDS.get(self.type, ()):
            try:
                out[label] = self.field(label).value()
            except LookupError:
                out[label] = None
        return out

    def set(self, label: str, value: float | int | str) -> None:
        self.field(label).set(value)

    @property
    def footer(self) -> PocketFooter:
        return self.dialog.footer()


class PocketPositioning:
    """The Positioning stage: nine method icons, Reverse Normal, footer."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.reverse_normal = TrimRowButton(dialog, "Reverse Normal")

    def choose(self, method: str) -> str:
        """Click a positioning method icon; returns the window title opened."""
        wanted = _label_key(method)
        canonical = next((name for name in POCKET_POSITIONING_METHODS
                          if _label_key(name) == wanted), None)
        if canonical is None:
            raise ValueError("unknown positioning method: %r" % method)
        self.dialog.refresh()
        rect = self.dialog.window.rect
        dx, dy = POCKET_POSITIONING_ICONS[canonical]
        self.dialog.window.focus()
        self.op.click(rect.x + dx, rect.y + dy)
        deadline = _now() + 10.0
        while _now() < deadline:
            self.op.wait(0.25)
            try:
                title = self.dialog.title()
            except LookupError:
                continue
            if title != "Positioning" and title not in (
                    "Cylindrical Pocket", "Rectangular Pocket"):
                return title
        return self.dialog.title()

    horizontal = lambda self: self.choose("Horizontal")  # noqa: E731
    vertical = lambda self: self.choose("Vertical")  # noqa: E731
    parallel = lambda self: self.choose("Parallel")  # noqa: E731
    perpendicular = lambda self: self.choose("Perpendicular")  # noqa: E731
    parallel_at_distance = lambda self: self.choose("Parallel at Distance")  # noqa: E731
    angular = lambda self: self.choose("Angular")  # noqa: E731
    point_onto_point = lambda self: self.choose("Point onto Point")  # noqa: E731
    point_onto_line = lambda self: self.choose("Point onto Line")  # noqa: E731
    line_onto_line = lambda self: self.choose("Line onto Line")  # noqa: E731

    def method(self) -> str | None:
        return self.dialog.method_name()

    def menu(self) -> str:
        """The current window after a method icon was pressed."""
        return self.dialog.title()

    def ok(self) -> str:
        self.dialog.footer().ok()
        return self.dialog.title()

    def back(self) -> str:
        self.dialog.footer().back()
        return self.dialog.title()

    def cancel(self) -> str:
        self.dialog.footer().cancel()
        return self.dialog.title()


class PocketMethod:
    """A positioning method window and its reference / selection steps."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def title(self) -> str:
        return self.dialog.title()

    def prompt(self) -> str | None:
        return self.dialog.prompt()

    def name(self) -> PocketName:
        return PocketName(self.dialog)

    def has_identify_solid_face(self) -> bool:
        return any(_label_key(line.text) == _label_key("Identify Solid Face")
                   for line in self.dialog.lines())

    def identify_solid_face(self) -> str:
        """Open the Identify Solid Face window (cylindrical / conical face)."""
        line = self.dialog.find("Identify Solid Face")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        return self.dialog.stage()

    def references(self) -> list[str]:
        """Rows visible in the Horizontal / Vertical Reference chooser."""
        labels = {_label_key(line.text) for line in self.dialog.lines()}
        return [row for row in POCKET_REFERENCE_TYPES
                if _label_key(row) in labels]

    def choose_reference(self, name: str) -> str:
        """Click a reference row (opens Select Object with its own prompt)."""
        wanted = _label_key(name)
        canonical = next((row for row in POCKET_REFERENCE_TYPES
                          if _label_key(row) == wanted), None)
        if canonical is None:
            raise ValueError("unknown reference row: %r" % name)
        line = self.dialog.find(canonical)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        return self.dialog.stage()

    def arc_positions(self) -> list[str]:
        labels = {_label_key(line.text) for line in self.dialog.lines()}
        return [row for row in POCKET_ARC_POSITIONS
                if _label_key(row) in labels]

    def choose_arc_position(self, name: str) -> str:
        """Click End Point / Arc Center / Tangent Point (commits the position)."""
        wanted = _label_key(name)
        canonical = next((row for row in POCKET_ARC_POSITIONS
                          if _label_key(row) == wanted), None)
        if canonical is None:
            raise ValueError("unknown arc position: %r" % name)
        line = self.dialog.find(canonical)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.6)
        return self.dialog.stage()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> dict:
        """Click a target object / edge / tool edge in the viewport."""
        self.dialog.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        return {"stage": self.dialog.stage(), "prompt": self.dialog.prompt()}

    def ok(self) -> str:
        self.dialog.footer().ok()
        return self.dialog.stage()

    def back(self) -> str:
        self.dialog.footer().back()
        return self.dialog.stage()

    def cancel(self) -> str:
        self.dialog.footer().cancel()
        return self.dialog.stage()


class PocketDropdown:
    """A drop-down row whose value is printed on the next line."""

    def __init__(self, dialog: PocketDialog, label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def label_line(self) -> "OcrLine":
        return self.dialog.find(self.label)

    def value_line(self) -> "OcrLine | None":
        label = self.label_line()
        rect = self.dialog.window.rect
        lines = self.dialog.lines()
        candidates = [line for line in lines
                      if label.y < line.y <= label.y + 40
                      and line.x >= rect.x - 5
                      and line.x < rect.x + rect.width
                      and line.text.strip()
                      and _first_number(line.text) is None]
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0] if candidates else None

    def value(self) -> str | None:
        line = self.value_line()
        return line.text.strip() if line is not None else None

    def open_menu(self):
        """Open the drop-down and return its visible rows."""
        line = self.value_line() or self.label_line()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        return self

    def items(self) -> list[str]:
        """OCR the rows of the popup currently open beside the panel."""
        rect = self.dialog.window.rect
        lines = self.op.ocr(full_screen=True)
        rows = [line.text.strip() for line in lines
                if line.text.strip()
                and abs(line.y - rect.y) < 700
                and (rect.x - 420 <= line.x <= rect.x + rect.width + 5)]
        return rows


class PocketGeneral:
    """The General Pocket command (the ``General`` chooser entry)."""

    def __init__(self, dialog: PocketDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.filter = PocketDropdown(dialog, "Filter")
        self.outline_alignment_method = PocketDropdown(
            dialog, "Outline Alignment Method")
        self.placement_radius = TrimValue(dialog, "Placement Radius")
        self.floor_radius = TrimValue(dialog, "Floor Radius")
        self.corner_radius = TrimValue(dialog, "Corner Radius")
        self.reverse_pocket_region = TrimCheck(dialog, "Reverse Pocket Region")
        self.attach_pocket = TrimCheck(dialog, "Attach Pocket")
        self.confirm_upon_apply = TrimCheck(dialog, "Confirm Upon Apply")
        self.footer = PocketFooter(dialog)

    def title(self) -> str:
        return self.dialog.title()

    def prompt(self) -> str | None:
        return self.dialog.prompt()

    def radii(self) -> dict[str, float | None]:
        def safe(field) -> float | None:
            try:
                return field.value()
            except LookupError:
                return None
        return {"placement_radius": safe(self.placement_radius),
                "floor_radius": safe(self.floor_radius),
                "corner_radius": safe(self.corner_radius)}

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> dict:
        self.dialog.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        return {"stage": self.dialog.stage(), "prompt": self.dialog.prompt()}

    def ok(self) -> str:
        self.footer.ok()
        return self.dialog.stage()

    def apply(self) -> str:
        self.footer.apply()
        return self.dialog.stage()

    def cancel(self) -> None:
        self.footer.cancel()
