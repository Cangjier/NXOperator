"""Objects for the NX 2606 **Slot (Legacy)** command.

``Slot (Legacy)`` is a legacy command reached through the Ctrl+Space command
search (query ``Slot`` lists it under *Commands*; it is not on the Home ribbon
by default).  The first window is a type chooser with ``Rectangular`` /
``Ball-End`` / ``U-Slot`` / ``T-Slot`` / ``Dove-Tail`` and a ``Through Slot``
check box; each type has its own docked panel at the right edge of the
screen::

    from nxoperator import NXOperator

    op = NXOperator()
    slot = op.open_slot("Rectangular")           # chooser -> Rectangular Slot
    slot.select_face(1400, 440)                  # pick the planar placement face
    ref = slot.reference()
    ref.choose("End Point")                      # -> Select Object
    slot.select_object().pick(1055, 222)         # pick the end point -> parameters
    p = slot.parameters()
    p.length.set(40)
    p.width.set(14)
    p.depth.set(10)
    slot.footer().ok()                           # -> Positioning
    pos = slot.positioning()
    pos.point_onto_point()                       # -> Point onto Point window
    m = slot.method()
    m.ok()                                       # -> Select target object
    m.pick(290, 410)                             # pick the target -> feature created
    slot.footer().ok()

Stages observed on NX 2606 (1832x1026, English UI):

* **Type chooser** - window ``Slot``: rows ``Rectangular`` / ``Ball-End`` /
  ``U-Slot`` / ``T-Slot`` / ``Dove-Tail``; a ``Through Slot`` check box; footer
  ``OK`` / ``Back`` / ``Cancel``; status ``Choose Slot type``.  Clicking a type
  row advances immediately to that type's placement panel (``OK`` is not
  needed when a row is clicked).
* **Placement** - window ``Rectangular Slot`` / ``Ball Slot`` / ``U Slot`` /
  ``T Slot`` / ``Dove Tail Slot``: ``Name``; rows ``Solid Face`` and
  ``Datum Plane`` (the latter opens ``Select Object`` with the prompt
  ``Select Datum Plane``); ``OK`` / ``Back`` / ``Cancel``; status
  ``Select planar placement face``.  A non-planar pick raises the modal
  ``Placement Face Must Be Planar`` message.
* **Through Slot** - with the ``Through Slot`` check box ticked the placement
  stage asks for three faces in turn: ``Select planar placement face``,
  ``Select starting through face`` and ``Select ending through face``.  The
  starting/ending faces bound the slot length; the parameter stage then no
  longer offers ``Length`` (for Rectangular only ``Width`` / ``Depth``).
  A face parallel to the horizontal direction raises
  ``Selected face parallel with horizontal direction``.
* **Horizontal Reference** - after the placement face of a blind slot the
  command asks for the horizontal direction: ``End Point`` / ``Solid Face`` /
  ``Datum Axis`` / ``Datum Plane`` / ``Vertical Reference``; each row opens
  ``Select Object`` with its own prompt (``Select end point`` /
  ``Select solid face`` / ``Select Datum Axis`` / ``Select Datum Plane``).
  ``Vertical Reference`` opens the matching ``Vertical Reference`` window
  (same rows plus ``Horizontal Reference``).
* **Parameters** - status ``Enter Slot parameters`` with the hint
  ``Arrow shows Length orientation``.  Fields per type: Rectangular
  ``Length`` / ``Width`` / ``Depth``; Ball-End (window ``Ball Slot``)
  ``Ball Diameter`` / ``Depth`` / ``Length``; U-Slot ``Width`` / ``Depth`` /
  ``Corner Radius`` / ``Length``; T-Slot ``Top Width`` / ``Top Depth`` /
  ``Bottom Width`` / ``Bottom Depth`` / ``Length``; Dove-Tail ``Width`` /
  ``Depth`` / ``Angle`` / ``Length``.
* **Positioning** - window ``Positioning``: nine method icons in two rows,
  ``Reverse Normal`` and ``OK`` / ``Back`` / ``Cancel``; status
  ``Choose Positioning method`` and the warning
  ``Feature position is underspecified`` until the position is complete.
* **Method windows** - one window per method named after the method.  The
  ``Horizontal`` / ``Vertical`` / ``Parallel`` / ``Point onto Point`` windows
  carry an ``Identify Solid Face`` row; all have ``Name`` and
  ``OK`` / ``Back`` / ``Cancel``.  ``OK`` arms the viewport pick and the
  status bar prompts ``Select target object`` (Horizontal, Vertical, Parallel,
  Point onto Point) or ``Select target edge/datum`` (Perpendicular, Parallel
  at Distance, Angular, Point onto Line, Line onto Line).
* **Result** - ``OK`` in ``Positioning`` creates the feature (``Rectangular
  Slot (n)`` / ``Ball End Slot (n)`` ...) and returns to the placement panel
  for the next slot; ``Back`` / ``Cancel`` leave or abort the wizard.

There is no gear menu / Reset / favourite in the legacy ``Slot`` panel: the
title bar only carries ``?`` and ``X``.  All automation is real UI input
(OCR + pointer/keyboard); no NX SDK is used.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimFooter,
    TrimRowButton,
    TrimValue,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "SLOT_TITLE",
    "SLOT_ENTRY",
    "SLOT_TYPES",
    "SLOT_WINDOW_TITLES",
    "SLOT_TITLES",
    "SLOT_FIELDS",
    "SLOT_THROUGH_FIELDS",
    "SLOT_FOOTER_BUTTONS",
    "SLOT_POSITIONING_METHODS",
    "SLOT_POSITIONING_ICONS",
    "SLOT_METHOD_WINDOWS",
    "SLOT_METHOD_IDENTIFY",
    "SLOT_METHOD_PROMPTS",
    "SLOT_REFERENCE_TYPES",
    "SLOT_REFERENCE_PROMPTS",
    "SLOT_PLACEMENT_ROWS",
    "SLOT_STATUS",
    "SLOT_UNDERSPECIFIED",
    "SLOT_ERRORS",
    "SlotDialog",
    "SlotTypeChooser",
    "SlotFooter",
    "SlotName",
    "SlotPlacement",
    "SlotParameters",
    "SlotReference",
    "SlotSelectObject",
    "SlotPositioning",
    "SlotMethod",
]

SLOT_TITLE = "Slot"

#: Entry point of the legacy command.
SLOT_ENTRY = "Ctrl+Space command search > Slot (Legacy)"

#: Type chooser entries, in screen order.
SLOT_TYPES = ("Rectangular", "Ball-End", "U-Slot", "T-Slot", "Dove-Tail")

#: Window title of the placement / parameter panel of each type.
SLOT_WINDOW_TITLES = {
    "Rectangular": "Rectangular Slot",
    "Ball-End": "Ball Slot",
    "U-Slot": "U Slot",
    "T-Slot": "T Slot",
    "Dove-Tail": "Dove Tail Slot",
}

#: Window titles of the legacy wizard stages.
SLOT_TITLES = (
    "Slot",
    "Rectangular Slot",
    "Ball Slot",
    "U Slot",
    "T Slot",
    "Dove Tail Slot",
    "Horizontal Reference",
    "Vertical Reference",
    "Positioning",
    "Horizontal",
    "Vertical",
    "Parallel",
    "Perpendicular",
    "Parallel at Distance",
    "Angular",
    "Point onto Point",
    "Point onto Line",
    "Line onto Line",
    "Select Object",
    "Identify Solid Face",
)

#: Numeric parameter labels per (blind) slot type, in screen order.
SLOT_FIELDS = {
    "Rectangular": ("Length", "Width", "Depth"),
    "Ball-End": ("Ball Diameter", "Depth", "Length"),
    "U-Slot": ("Width", "Depth", "Corner Radius", "Length"),
    "T-Slot": ("Top Width", "Top Depth", "Bottom Width", "Bottom Depth", "Length"),
    "Dove-Tail": ("Width", "Depth", "Angle", "Length"),
}

#: Parameter labels of the Through Slot variant (Length comes from the
#: starting/ending through faces).  Verified on NX 2606 for Rectangular:
#: only Width / Depth remain; the other types follow the same "no Length" rule.
SLOT_THROUGH_FIELDS = {
    "Rectangular": ("Width", "Depth"),
    "Ball-End": ("Ball Diameter", "Depth"),
    "U-Slot": ("Width", "Depth", "Corner Radius"),
    "T-Slot": ("Top Width", "Top Depth", "Bottom Width", "Bottom Depth"),
    "Dove-Tail": ("Width", "Depth", "Angle"),
}

#: Footer buttons of the legacy stages.
SLOT_FOOTER_BUTTONS = ("OK", "Back", "Cancel")

#: Positioning method titles in icon order (two rows: 6 + 3).
SLOT_POSITIONING_METHODS = (
    "Horizontal", "Vertical", "Parallel", "Perpendicular",
    "Parallel at Distance", "Angular",
    "Point onto Point", "Point onto Line", "Line onto Line",
)

#: Icon centres as (dx, dy) inside the ``Positioning`` window (322 x 183).
SLOT_POSITIONING_ICONS = {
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
SLOT_METHOD_WINDOWS = {name: name for name in SLOT_POSITIONING_METHODS}

#: Method windows that carry the ``Identify Solid Face`` row.
SLOT_METHOD_IDENTIFY = ("Horizontal", "Vertical", "Parallel", "Point onto Point")

#: Status-bar prompt after ``OK`` in each method window.
SLOT_METHOD_PROMPTS = {
    "Horizontal": "Select target object",
    "Vertical": "Select target object",
    "Parallel": "Select target object",
    "Perpendicular": "Select target edge/datum",
    "Parallel at Distance": "Select target edge/datum",
    "Angular": "Select target edge/datum",
    "Point onto Point": "Select target object",
    "Point onto Line": "Select target edge/datum",
    "Line onto Line": "Select target edge/datum",
}

#: Rows of the Horizontal / Vertical Reference chooser.
SLOT_REFERENCE_TYPES = (
    "End Point", "Solid Face", "Datum Axis", "Datum Plane",
    "Vertical Reference", "Horizontal Reference",
)

#: Status-bar prompt after choosing a reference row that opens Select Object.
SLOT_REFERENCE_PROMPTS = {
    "End Point": "Select end point",
    "Solid Face": "Select solid face",
    "Datum Axis": "Select Datum Axis",
    "Datum Plane": "Select Datum Plane",
}

#: Selection rows of the placement stage.
SLOT_PLACEMENT_ROWS = ("Solid Face", "Datum Plane")

#: Status-bar prompt of the main stages.
SLOT_STATUS = {
    "type": "Choose Slot type",
    "placement": "Select planar placement face",
    "through_start": "Select starting through face",
    "through_end": "Select ending through face",
    "parameters": "Enter Slot parameters",
    "positioning": "Choose Positioning method",
    "reference": "Select horizontal reference",
    "vertical_reference": "Select vertical reference",
    "end_point": "Select end point",
    "solid_face": "Select solid face",
    "datum_axis": "Select Datum Axis",
    "datum_plane": "Select Datum Plane",
}

#: Warning shown in the Positioning stage until the position is complete.
SLOT_UNDERSPECIFIED = "Feature position is underspecified"

#: Modal validation messages observed on NX 2606.
SLOT_ERRORS = (
    "Placement Face Must Be Planar",
    "Selected face parallel with horizontal direction",
)

#: Status-bar hint of the parameter stage.
SLOT_LENGTH_HINT = "Arrow shows Length orientation"

_ALL_FIELDS = tuple(
    dict.fromkeys(label for labels in SLOT_FIELDS.values() for label in labels)
)


def _now() -> float:
    return time.time()


def _fields_for(type: str, through: bool) -> tuple[str, ...]:
    source = SLOT_THROUGH_FIELDS if through else SLOT_FIELDS
    return tuple(source.get(type, ()))


def _match_type(text: str) -> str | None:
    """Canonical slot type for a chooser row read through OCR.

    The OCR text of the radio rows carries stray prefixes (``OU-Slot``,
    ``OT-Slot``, ``O Dove-Tail``); the type key is matched as a substring.
    """
    value = _label_key(text)
    if value == "throughslot":
        return None
    for name in SLOT_TYPES:
        if _label_key(name) in value:
            return name
    return None


def _slot_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() in SLOT_TITLES]


def _current_slot_window() -> Window | None:
    return next(iter(_slot_windows()), None)


def _modal_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() in ("Message", "Error", "Alert Dialog")]


class SlotDialog:
    """The whole Slot (Legacy) command and all of its wizard stages."""

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else _current_slot_window()
        if self.window is None:
            raise LookupError("Slot dialog is not open")
        self._type: str | None = self.type()
        self._through: bool | None = None

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open_chooser(cls, op: "NXOperator", *, timeout: float = 20.0) -> "SlotDialog":
        """Open Slot (Legacy) via Ctrl+Space and stop at the type chooser."""
        # Close any Slot window that is still open.
        for _attempt in range(10):
            window = _current_slot_window()
            if window is None:
                break
            try:
                dialog = cls(op, window)
                dialog.cancel()
            except LookupError:
                op.chord("escape")
                op.wait(0.5)
            op.wait(0.5)
        if _current_slot_window() is not None:
            raise RuntimeError("Slot command is open and could not be cancelled")
        op.focus()
        op.wait(0.3)
        window = None
        for _attempt in range(3):
            op.key("escape")
            op.wait(0.3)
            op.chord("ctrl+space")
            op.wait(1.0)
            for key in ("home", "shift+end", "delete"):
                op.chord(key)
                op.wait(0.05)
            op.type_text("Slot", per_char=0.07)
            op.wait(1.8)
            lines = op.ocr(full_screen=True)
            rows = [line for line in lines
                    if line.center[0] > 1100 and line.center[1] < 300
                    and _label_key(line.text) == _label_key("Slot (Legacy)")]
            if rows:
                target = sorted(rows, key=lambda item: item.center[1])[0]
                op.click(*target.center)
                deadline = _now() + min(max(timeout, 5.0), 10.0)
                while _now() < deadline:
                    window = next((w for w in windows()
                                   if w.process == "ugraf.exe"
                                   and w.title.strip() == SLOT_TITLE), None)
                    if window is not None:
                        break
                    op.wait(0.25)
            if window is not None:
                break
            op.key("escape")
            op.wait(0.5)
        if window is None:
            raise RuntimeError("Slot type chooser did not appear")
        window.focus()
        op.wait(0.8)
        return cls(op, window)

    @classmethod
    def open(cls, op: "NXOperator", type: str = "Rectangular", *,
             through: bool = False, timeout: float = 20.0) -> "SlotDialog":
        """Open the command via Ctrl+Space and choose ``type``.

        ``through=True`` ticks the ``Through Slot`` check box before the type
        row is clicked, so the placement stage asks for the starting and
        ending through faces after the placement face.
        """
        if type not in SLOT_TYPES:
            raise ValueError("Slot type must be one of " + ", ".join(SLOT_TYPES))
        dialog = cls.open_chooser(op, timeout=timeout)
        dialog._type = type
        dialog._through = bool(through)
        dialog.select_type(type, through=through)
        return dialog

    def exists(self) -> bool:
        return _current_slot_window() is not None

    def refresh(self) -> Window:
        for _attempt in range(15):
            window = _current_slot_window()
            if window is not None:
                self.window = window
                return window
            self.op.wait(0.2)
        raise LookupError("Slot dialog is not open")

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
            raise LookupError("Slot label %r not found" % needle)
        return matches[index]

    # ---------------------------------------------------------------- stages
    def title(self) -> str:
        return self.refresh().title.strip()

    def stage(self) -> str:
        """type / placement / parameters / reference / positioning / method ..."""
        title = self.title()
        if title == SLOT_TITLE:
            return "type"
        if title == "Positioning":
            return "positioning"
        if title == "Select Object":
            return "select_object"
        if title == "Identify Solid Face":
            return "identify"
        if title in SLOT_POSITIONING_METHODS:
            return "method"
        if title in ("Horizontal Reference", "Vertical Reference"):
            return "reference"
        if title in SLOT_WINDOW_TITLES.values():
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
        for value, window_title in SLOT_WINDOW_TITLES.items():
            if title == window_title:
                return value
        return getattr(self, "_type", None)

    def method_name(self) -> str | None:
        try:
            title = self.title()
        except LookupError:
            return None
        return title if title in SLOT_POSITIONING_METHODS else None

    @property
    def through(self) -> bool | None:
        """Whether the Through Slot option was chosen for this command."""
        return self._through

    # ---------------------------------------------------------------- status
    def _status_lines(self) -> list["OcrLine"]:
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
        known = (list(SLOT_STATUS.values()) + list(SLOT_METHOD_PROMPTS.values())
                 + list(SLOT_REFERENCE_PROMPTS.values()))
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
        return SLOT_UNDERSPECIFIED in (self.warning() or "")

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
    def name(self) -> "SlotName":
        return SlotName(self)

    def footer(self) -> "SlotFooter":
        return SlotFooter(self)

    def chooser(self) -> "SlotTypeChooser":
        if self.stage() != "type":
            raise LookupError("Slot is not at its type chooser")
        return SlotTypeChooser(self)

    def placement(self) -> "SlotPlacement":
        if self.stage() != "placement":
            raise LookupError("Slot is not waiting for a placement face")
        return SlotPlacement(self)

    def parameters(self) -> "SlotParameters":
        if self.stage() != "parameters":
            raise LookupError("Slot is not at its parameters stage")
        return SlotParameters(self)

    def reference(self) -> "SlotReference":
        if self.stage() != "reference":
            raise LookupError("Slot is not at a Horizontal / Vertical Reference step")
        return SlotReference(self)

    def select_object(self) -> "SlotSelectObject":
        if self.stage() != "select_object":
            raise LookupError("Slot is not waiting for a Select Object pick")
        return SlotSelectObject(self)

    def positioning(self) -> "SlotPositioning":
        if self.stage() != "positioning":
            raise LookupError("Slot Positioning is not open")
        return SlotPositioning(self)

    def method(self) -> "SlotMethod":
        if self.stage() != "method":
            raise LookupError("Slot is not at a positioning method window")
        return SlotMethod(self)

    def help(self) -> None:
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 85, window.rect.y + 15)
        self.op.wait(0.5)

    def close_titlebar(self) -> None:
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 18, window.rect.y + 15)
        self.op.wait(0.6)

    # --------------------------------------------------------------- actions
    def select_type(self, type: str, *, through: bool | None = None) -> "SlotDialog":
        """Choose a type row at the chooser (optionally ticking Through Slot).

        Clicking the row advances straight to the type's placement panel; if
        the chooser stays open the OK button is pressed as a fallback.
        """
        if type not in SLOT_TYPES:
            raise ValueError("Slot type must be one of " + ", ".join(SLOT_TYPES))
        if self.stage() != "type":
            raise LookupError("Slot type chooser is not showing")
        chooser = SlotTypeChooser(self)
        if through is not None:
            chooser.through_slot.set_checked(bool(through))
            self._through = bool(through)
        line = chooser.row(type)
        self.window.focus()
        self.op.click(*line.center)
        self._type = type
        self.op.wait(0.7)
        deadline = _now() + 8.0
        while _now() < deadline:
            current = _current_slot_window()
            if current is not None and current.title.strip() != SLOT_TITLE:
                self.window = current
                self.refresh()
                return self
            try:
                ok = self.find("OK")
            except LookupError:
                ok = None
            if ok is not None:
                self.op.click(*ok.center)
                self.op.wait(0.6)
            self.op.wait(0.2)
        raise RuntimeError("Slot type chooser did not advance")

    def select_face(self, x: int, y: int, *, settle: float = 1.2) -> dict:
        """Pick a face in the viewport at the placement / through-face stage.

        Returns ``{"stage": ..., "prompt": ..., "error": ...}``.  For a blind
        slot the stage becomes ``reference`` (Horizontal Reference); for a
        Through Slot the prompt advances to the next through face.
        """
        if self.stage() != "placement":
            raise LookupError("Slot is not waiting for a placement face")
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        error = self.message()
        if error:
            return {"error": error, "stage": self.stage(), "prompt": self.prompt()}
        deadline = _now() + 12.0
        while _now() < deadline:
            try:
                stage = self.stage()
                prompt = self.prompt()
            except LookupError:
                stage, prompt = "placement", None
            if stage != "placement" or prompt != SLOT_STATUS["placement"]:
                break
            self.op.wait(0.3)
        return {"stage": self.stage(), "prompt": self.prompt(), "values": None}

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


class SlotTypeChooser:
    """Stage 1: type rows and the Through Slot check box."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window
        self.through_slot = TrimCheck(dialog, "Through Slot")

    @property
    def items(self) -> list[str]:
        seen: list[str] = []
        for line in self.dialog.lines():
            value = _match_type(line.text)
            if value is not None and value not in seen:
                seen.append(value)
        return [name for name in SLOT_TYPES if name in seen]

    def row(self, type: str) -> "OcrLine":
        wanted = _label_key(type)
        for line in self.dialog.lines():
            if _label_key(line.text) == wanted or _match_type(line.text) == type:
                return line
        raise LookupError("Slot type row %r not found" % type)

    @property
    def through(self) -> bool:
        return self.through_slot.checked()

    def set_through(self, state: bool = True) -> None:
        self.through_slot.set_checked(bool(state))
        self.dialog._through = bool(state)

    def choose(self, type: str) -> "SlotDialog":
        return self.dialog.select_type(type)

    def ok(self) -> None:
        self.dialog.footer().ok()

    def back(self) -> None:
        self.dialog.footer().back()

    def cancel(self) -> None:
        self.dialog.footer().cancel()


class SlotFooter:
    """The OK / Back / Cancel row of the current stage."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def buttons(self) -> list[str]:
        labels = {_label_key(line.text) for line in self.dialog.lines()}
        return [label for label in SLOT_FOOTER_BUTTONS if _label_key(label) in labels]

    def _button(self, label: str, *, settle: float = 1.2) -> None:
        line = self.dialog.find(label)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self) -> None:
        self._button("OK", settle=1.4)

    def back(self) -> None:
        self._button("Back", settle=1.0)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.0)


class SlotName:
    """The ``Name`` text field shown by the placement / method stages.

    The parameter panels of NX 2606 Slot (Legacy) do not carry a ``Name`` row.
    """

    def __init__(self, dialog: SlotDialog) -> None:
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
        self.op.chord("home")
        self.op.chord("shift+end")
        self.op.chord("delete")
        self.op.type_text(str(text))
        self.op.wait(0.2)
        self.op.chord("tab")
        self.op.wait(0.4)


class SlotPlacement:
    """The placement stage: Solid Face / Datum Plane rows and face picks."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.solid_face = TrimRowButton(dialog, "Solid Face")
        self.datum_plane = TrimRowButton(dialog, "Datum Plane")

    def prompt(self) -> str | None:
        return self.dialog.prompt()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> dict:
        """Click a placement / starting / ending through face in the viewport."""
        return self.dialog.select_face(x, y, settle=settle)

    def choose_solid_face(self) -> str:
        """Press the ``Solid Face`` row (switches to the solid-face filter)."""
        self.solid_face.click()
        return self.dialog.stage()

    def choose_datum_plane(self) -> str:
        """Press the ``Datum Plane`` row -> Select Object (Select Datum Plane)."""
        self.datum_plane.click()
        self.op.wait(0.6)
        return self.dialog.stage()


class SlotParameters:
    """The numeric fields of the chosen type (Length is omitted for Through)."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.type = dialog.type() or "Rectangular"
        self.through = bool(dialog.through)
        self.length = TrimValue(dialog, "Length")
        self.width = TrimValue(dialog, "Width")
        self.depth = TrimValue(dialog, "Depth")
        self.ball_diameter = TrimValue(dialog, "Ball Diameter")
        self.corner_radius = TrimValue(dialog, "Corner Radius")
        self.top_width = TrimValue(dialog, "Top Width")
        self.top_depth = TrimValue(dialog, "Top Depth")
        self.bottom_width = TrimValue(dialog, "Bottom Width")
        self.bottom_depth = TrimValue(dialog, "Bottom Depth")
        self.angle = TrimValue(dialog, "Angle")

    def field(self, label: str) -> TrimValue:
        value = {
            "Length": self.length,
            "Width": self.width,
            "Depth": self.depth,
            "Ball Diameter": self.ball_diameter,
            "Corner Radius": self.corner_radius,
            "Top Width": self.top_width,
            "Top Depth": self.top_depth,
            "Bottom Width": self.bottom_width,
            "Bottom Depth": self.bottom_depth,
            "Angle": self.angle,
        }.get(label)
        if value is None:
            raise LookupError("Slot %s has no %r field" % (self.type or "stage", label))
        return value

    def labels(self) -> list[str]:
        present = {_label_key(line.text) for line in self.dialog.lines()}
        return [label for label in _fields_for(self.type, self.through)
                if _label_key(label) in present]

    def values(self) -> dict[str, float | None]:
        out: dict[str, float | None] = {}
        for label in _fields_for(self.type, self.through):
            try:
                out[label] = self.field(label).value()
            except LookupError:
                out[label] = None
        return out

    def set(self, label: str, value: float | int | str) -> None:
        self.field(label).set(value)

    @property
    def footer(self) -> SlotFooter:
        return self.dialog.footer()


class SlotReference:
    """The Horizontal / Vertical Reference chooser and its Select Object rows."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window
        self.end_point = TrimRowButton(dialog, "End Point")
        self.solid_face = TrimRowButton(dialog, "Solid Face")
        self.datum_axis = TrimRowButton(dialog, "Datum Axis")
        self.datum_plane = TrimRowButton(dialog, "Datum Plane")
        self.vertical_reference = TrimRowButton(dialog, "Vertical Reference")
        self.horizontal_reference = TrimRowButton(dialog, "Horizontal Reference")

    def _body_lines(self) -> list["OcrLine"]:
        """OCR lines below the title bar (the title may equal a row label)."""
        rect = self.dialog.window.rect
        return [line for line in self.dialog.lines()
                if line.y > rect.y + 25]

    def rows(self) -> list[str]:
        labels = {_label_key(line.text) for line in self._body_lines()}
        return [row for row in SLOT_REFERENCE_TYPES if _label_key(row) in labels]

    def choose(self, row: str) -> dict:
        """Click a reference row; returns the stage / prompt afterwards."""
        wanted = _label_key(row)
        canonical = next((name for name in SLOT_REFERENCE_TYPES
                          if _label_key(name) == wanted), None)
        if canonical is None:
            raise ValueError("unknown reference row: %r" % row)
        matches = [line for line in self._body_lines()
                   if _label_key(line.text) == _label_key(canonical)]
        if not matches:
            raise LookupError("Slot reference row %r not found" % row)
        line = sorted(matches, key=lambda item: (item.y, item.x))[0]
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        return {"stage": self.dialog.stage(), "prompt": self.dialog.prompt(),
                "title": self.dialog.title()}

    def end_point_at(self, x: int, y: int) -> dict:
        """Choose ``End Point`` and pick it in the viewport."""
        self.choose("End Point")
        return self.dialog.select_object().pick(x, y)


class SlotSelectObject:
    """The ``Select Object`` window opened by a reference / datum row."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def prompt(self) -> str | None:
        return self.dialog.prompt()

    def pick(self, x: int, y: int, *, settle: float = 1.4) -> dict:
        """Click the requested object; returns the new stage and prompt."""
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        deadline = _now() + 8.0
        while _now() < deadline:
            try:
                title = self.dialog.title()
            except LookupError:
                break
            if title != "Select Object":
                break
            self.op.wait(0.25)
        try:
            return {"stage": self.dialog.stage(), "prompt": self.dialog.prompt()}
        except LookupError:
            return {"stage": "", "prompt": None}

    def ok(self) -> str:
        self.dialog.footer().ok()
        return self.dialog.stage()

    def back(self) -> str:
        self.dialog.footer().back()
        return self.dialog.stage()

    def cancel(self) -> None:
        self.dialog.footer().cancel()


class SlotPositioning:
    """The Positioning stage: nine method icons, Reverse Normal, footer."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.reverse_normal = TrimRowButton(dialog, "Reverse Normal")

    def choose(self, method: str) -> str:
        """Click a positioning method icon; returns the window title opened."""
        wanted = _label_key(method)
        canonical = next((name for name in SLOT_POSITIONING_METHODS
                          if _label_key(name) == wanted), None)
        if canonical is None:
            raise ValueError("unknown positioning method: %r" % method)
        self.dialog.refresh()
        rect = self.dialog.window.rect
        dx, dy = SLOT_POSITIONING_ICONS[canonical]
        self.dialog.window.focus()
        self.op.click(rect.x + dx, rect.y + dy)
        deadline = _now() + 10.0
        while _now() < deadline:
            self.op.wait(0.25)
            try:
                title = self.dialog.title()
            except LookupError:
                continue
            if title != "Positioning" and title not in SLOT_WINDOW_TITLES.values():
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


class SlotMethod:
    """A positioning method window and its target pick."""

    def __init__(self, dialog: SlotDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def name(self) -> str | None:
        return self.dialog.method_name()

    def title(self) -> str:
        return self.dialog.title()

    def prompt(self) -> str | None:
        return self.dialog.prompt()

    def name_field(self) -> SlotName:
        return SlotName(self.dialog)

    def has_identify_solid_face(self) -> bool:
        return any(_label_key(line.text) == _label_key("Identify Solid Face")
                   for line in self.dialog.lines())

    def identify_solid_face(self) -> str:
        """Open the separate Identify Solid Face window."""
        line = self.dialog.find("Identify Solid Face")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        return self.dialog.stage()

    def ok(self) -> str:
        self.dialog.footer().ok()
        return self.dialog.stage()

    def back(self) -> str:
        self.dialog.footer().back()
        return self.dialog.stage()

    def cancel(self) -> str:
        self.dialog.footer().cancel()
        return self.dialog.stage()

    def pick(self, x: int, y: int, *, settle: float = 1.2) -> dict:
        """Click the target object / edge / datum after ``ok()`` armed the pick."""
        self.dialog.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        try:
            return {"stage": self.dialog.stage(), "prompt": self.dialog.prompt(),
                    "title": self.dialog.title()}
        except LookupError:
            return {"stage": "", "prompt": None, "title": ""}


def open_slot(op: "NXOperator", type: str = "Rectangular", *,
              through: bool = False, timeout: float = 20.0) -> SlotDialog:
    """Convenience wrapper for :meth:`SlotDialog.open`."""
    return SlotDialog.open(op, type, through=through, timeout=timeout)
