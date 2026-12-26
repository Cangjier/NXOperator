"""Objects for the NX 2606 **Groove** command (Home > Base > More > Detail Feature > Groove).

The command is a four-stage legacy-style wizard.  Every stage is its own
docked window at the right edge of the screen and the wrapper finds the
current one by title (titles carry a trailing space on this build, so they are
compared after ``strip``)::

    from nxoperator import NXOperator

    op = NXOperator()
    groove = op.open_groove()          # opens the command, chooses Rectangular
    groove.select_face(900, 520)       # -> Rectangular Groove parameter stage
    groove.parameters.diameter.set(40)
    groove.parameters.width.set(14)
    groove.footer.ok()                 # -> Position Groove
    groove.position.ok()               # accept the initial position -> created
    groove.footer.cancel()             # command remains active; Cancel exits

Stages and the controls observed on NX 2606 (1832x1026, English UI):

* **Type chooser** - window ``Groove``: three rows ``Rectangular`` / ``Ball
  End`` / ``U Groove``; footer ``OK`` / ``Back`` / ``Cancel``; status
  ``Choose Groove type``.  Clicking a row advances immediately on this build
  (the OK button can still be used during the short transition).
* **Placement** - window ``Rectangular Groove`` / ``Ball End Groove`` /
  ``U Groove``: ``Name`` text field; footer ``OK`` (disabled until a face is
  picked) / ``Back`` / ``Cancel``; status ``Select placement face``.  Only a
  cylinder or conical face of a non-Groove feature is accepted; any other face
  raises the modal ``Error`` window ``Face must be cylinder or conical``.
* **Parameters** - same window, now with the type's numeric fields:
  ``Groove Diameter`` + ``Width`` (Rectangular), ``Groove Diameter`` +
  ``Ball Diameter`` (Ball End), ``Groove Diameter`` + ``Width`` +
  ``Corner Radius`` (U Groove); status ``Enter Groove parameters``.  The
  status line also names the picked face (``Face of Cylinder(1)``).
* **Position** - window ``Position Groove``: ``Name``; the ``Identify Solid
  Face`` command row (a separate ``Identify Solid Face`` window asks for a
  cylindrical face and returns to this stage); footer ``OK`` / ``Back`` /
  ``Cancel``; status ``Select
  target edge or OK to accept initial position``.  Until a position is chosen
  the bottom bar also shows ``Feature position is underspecified``.  ``OK``
  accepts the initial position (the groove is created where the placement
  face was clicked) and the wizard returns to the placement stage for the
  next groove.  Selecting a target edge and accepting a position that would
  replace the original face raises the modal ``Message`` window ``Original
  face cannot be replaced.``.  ``Back`` and ``Cancel`` at this stage close the
  command without creating the pending groove.

There is no gear menu / Reset / favourite in these dialogs: the title bar
only carries the ``?`` help and ``X`` close buttons.

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimValue,
    _label_key,
    _first_number,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "GROOVE_TITLE",
    "GROOVE_TYPES",
    "GROOVE_TITLES",
    "GROOVE_FIELDS",
    "GROOVE_FOOTER_BUTTONS",
    "GROOVE_STATUS",
    "GROOVE_ERRORS",
    "GROOVE_ENTRY",
    "GrooveDialog",
    "GrooveFooter",
    "GrooveIdentify",
    "GrooveName",
    "GrooveParameters",
    "GroovePosition",
    "GrooveTypeChooser",
]

GROOVE_TITLE = "Groove"

#: The three types offered by the first stage, in screen order.
GROOVE_TYPES = ("Rectangular", "Ball End", "U Groove")

#: Window titles of every stage (``strip`` before comparing).
GROOVE_TITLES = (
    "Groove",
    "Rectangular Groove",
    "Ball End Groove",
    "U Groove",
    "Position Groove",
    "Identify Solid Face",
)

#: Numeric parameter labels per type (in screen order).
GROOVE_FIELDS = {
    "Rectangular": ("Groove Diameter", "Width"),
    "Ball End": ("Groove Diameter", "Ball Diameter"),
    "U Groove": ("Groove Diameter", "Width", "Corner Radius"),
}

#: Footer buttons of every stage.
GROOVE_FOOTER_BUTTONS = ("OK", "Back", "Cancel")

#: Status-bar prompt of each stage.
GROOVE_STATUS = {
    "type": "Choose Groove type",
    "placement": "Select placement face",
    "parameters": "Enter Groove parameters",
    "position": "Select target edge or OK to accept initial position",
    "identify": "Select cylindrical or conical face",
}

#: Status-bar note that accompanies the Position stage before an edge/method
#: pins the groove.
GROOVE_UNDERSPECIFIED = "Feature position is underspecified"

#: Modal messages seen while exploring the command.
GROOVE_ERRORS = (
    "Face must be cylinder or conical",
    "Original face cannot be replaced.",
)

#: Ribbon entry point.
GROOVE_ENTRY = "Home > Base > More > Detail Feature > Groove"


def _now() -> float:
    return time.time()


def _groove_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe" and w.title.strip() in GROOVE_TITLES]


def _current_groove_window() -> Window | None:
    return next(iter(_groove_windows()), None)


def _modal_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() in ("Message", "Error", "Alert Dialog")]


class GrooveDialog:
    """The whole four-stage Groove wizard with its sub-objects."""

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else _current_groove_window()
        if self.window is None:
            raise LookupError("Groove dialog is not open")
        self._type: str | None = self.type()

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", type: str = "Rectangular", *,
             timeout: float = 15.0) -> "GrooveDialog":
        """Return the Groove wizard at its placement stage for ``type``.

        Any Groove command that is already open is exited first (Cancel on
        each stage, Escape as a fallback), then the command is opened with the
        real command search (Ctrl+Space, ``Groove``).
        """
        if type not in GROOVE_TYPES:
            raise ValueError("Groove type must be one of " + ", ".join(GROOVE_TYPES))
        for _attempt in range(8):
            window = _current_groove_window()
            if window is None:
                break
            dialog = cls(op, window)
            if dialog.stage() == "type":
                dialog.select_type(type)
                return dialog
            dialog.cancel()
            op.wait(0.6)
        if _current_groove_window() is not None:
            raise RuntimeError("Groove command is open and could not be cancelled")
        op.focus()
        op.wait(0.3)
        op.invoke_search_command("Groove")
        deadline = _now() + max(timeout, 8.0)
        window = None
        while _now() < deadline:
            window = _current_groove_window()
            if window is not None:
                break
            op.wait(0.3)
        if window is None:
            raise RuntimeError("Groove type chooser did not appear")
        dialog = cls(op, window)
        dialog.select_type(type)
        return dialog

    def exists(self) -> bool:
        return _current_groove_window() is not None

    def refresh(self) -> Window:
        # NX recreates the docked window between stages; wait briefly for the
        # replacement instead of failing on a transient empty window list.
        for _attempt in range(12):
            window = _current_groove_window()
            if window is not None:
                self.window = window
                return window
            self.op.wait(0.2)
        raise LookupError("Groove dialog is not open")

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
            raise LookupError("Groove label %r not found" % needle)
        return matches[index]

    # ---------------------------------------------------------------- stages
    def title(self) -> str:
        return self.refresh().title.strip()

    def stage(self) -> str:
        """``type`` / ``placement`` / ``parameters`` / ``position`` / ``identify``."""
        title = self.title()
        if title == GROOVE_TITLE:
            return "type"
        if title == "Position Groove":
            return "position"
        if title == "Identify Solid Face":
            return "identify"
        keys = {_label_key(line.text) for line in self.read_lines()}
        parameter_keys = {_label_key(name) for fields in GROOVE_FIELDS.values()
                          for name in fields}
        if keys & parameter_keys:
            return "parameters"
        return "placement"

    def type(self) -> str | None:
        title = self.title()
        for value in GROOVE_TYPES:
            if title == value + " Groove":
                return value
        return getattr(self, "_type", None)

    def status(self) -> str | None:
        """Status-bar text of the NX main window (prompts and notes)."""
        main = next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and w.title.strip() in ("Designcenter Modeling", "Designcenter")),
                    None)
        if main is None:
            return None
        lines = self.op.ocr(full_screen=True)
        parts = [line.text.strip() for line in lines
                 if line.y >= main.rect.y + main.rect.height - 80
                 and line.text.strip()]
        return " | ".join(parts) if parts else None

    def prompt(self) -> str | None:
        """The stage prompt from :data:`GROOVE_STATUS`, if shown."""
        status = self.status() or ""
        for prompt in GROOVE_STATUS.values():
            if prompt in status:
                return prompt
        return None

    def underspecified(self) -> bool:
        return GROOVE_UNDERSPECIFIED in (self.status() or "")

    # ------------------------------------------------------------- messages
    def message(self, *, dismiss: bool = True) -> str | None:
        """Return and dismiss a modal Message / Error / Alert window."""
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

    # ------------------------------------------------------------- subviews
    def name(self) -> "GrooveName":
        return GrooveName(self)

    def footer(self) -> "GrooveFooter":
        return GrooveFooter(self)

    def parameters(self) -> "GrooveParameters":
        if self.stage() != "parameters":
            raise LookupError("Groove is not at its parameters stage")
        return GrooveParameters(self)

    def position(self) -> "GroovePosition":
        if self.stage() != "position":
            raise LookupError("Groove is not at its Position stage")
        return GroovePosition(self)

    def chooser(self) -> "GrooveTypeChooser":
        if self.stage() != "type":
            raise LookupError("Groove is not at its type chooser")
        return GrooveTypeChooser(self)

    def help(self) -> None:
        """Click the title-bar ``?``."""
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 85, window.rect.y + 15)
        self.op.wait(0.5)

    def close_titlebar(self) -> None:
        """Click the title-bar ``X`` (same as Cancel for the current stage)."""
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 18, window.rect.y + 15)
        self.op.wait(0.6)

    # ------------------------------------------------------------- actions
    def select_type(self, type: str) -> "GrooveDialog":
        """Choose one of :data:`GROOVE_TYPES` at the type chooser."""
        if type not in GROOVE_TYPES:
            raise ValueError("Groove type must be one of " + ", ".join(GROOVE_TYPES))
        if self.stage() != "type":
            raise LookupError("Groove type chooser is not showing")
        line = self.find(type)
        self.window.focus()
        self.op.click(*line.center)
        self._type = type
        deadline = _now() + 6.0
        while _now() < deadline:
            self.op.wait(0.2)
            if self.stage() != "type":
                break
            # Some builds keep the chooser until OK is pressed.
            try:
                ok = self.find("OK")
            except LookupError:
                continue
            self.op.click(*ok.center)
            self.op.wait(0.5)
            break
        self.refresh()
        if self.stage() == "type":
            ok = self.find("OK")
            self.op.click(*ok.center)
        deadline = _now() + 8.0
        while _now() < deadline:
            self.op.wait(0.3)
            if self.stage() != "type":
                self.refresh()
                return self
        raise RuntimeError("Groove type chooser did not advance")

    def select_face(self, x: int, y: int, *, settle: float = 1.5) -> dict:
        """Click the placement face in the viewport and return the outcome.

        Returns ``{"error": text}`` when NX raised the modal face error,
        ``{"stage": "parameters", "values": {...}}`` on success, or
        ``{"stage": "placement"}`` when the click did not select a face.
        """
        if self.stage() != "placement":
            raise LookupError("Groove is not waiting for its placement face")
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        error = self.message()
        if error:
            return {"error": error}
        if self.stage() == "parameters":
            return {"stage": "parameters", "values": self.parameters().values()}
        return {"stage": self.stage()}

    def select_identify_face(self, x: int, y: int, *, settle: float = 1.5) -> dict:
        """Pick the solid face at the Position stage's Identify Solid Face step.

        ``Position Groove`` -> ``Identify Solid Face`` is a separate window
        (the row is a command, not a check box).  Selecting a cylindrical or
        conical face returns to ``Position Groove``; a non-cylindrical face
        leaves the window and reports ``Face selected was not cylindrical or
        conical`` in the main status bar.
        """
        if self.stage() != "identify":
            raise LookupError("Groove is not at its Identify Solid Face stage")
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        error = self.message()
        status = self.status() or ""
        return {"stage": self.stage(), "status": status,
                "rejected": "Face selected was not cylindrical or conical" in status,
                "error": error}

    def accept_initial_position(self, *, settle: float = 3.0) -> dict:
        """Press OK on the Position stage to accept the initial position."""
        if self.stage() != "position":
            raise LookupError("Groove is not at its Position stage")
        self.position().footer.ok()
        self.op.wait(settle)
        error = self.message()
        if error:
            return {"error": error, "stage": self.stage() if self.exists() else None}
        return {"stage": self.stage() if self.exists() else None}

    def cancel(self) -> None:
        """Cancel the current stage (which may only step back a stage)."""
        try:
            self.footer().cancel()
        except LookupError:
            self.op.chord("escape")
            self.op.wait(0.5)


class GrooveTypeChooser:
    """Stage 1: Rectangular / Ball End / U Groove."""

    def __init__(self, dialog: GrooveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    @property
    def items(self) -> list[str]:
        labels = {_label_key(line.text) for line in self.dialog.lines()}
        return [value for value in GROOVE_TYPES if _label_key(value) in labels]

    def choose(self, type: str) -> "GrooveDialog":
        return self.dialog.select_type(type)

    def ok(self) -> None:
        self.dialog.footer().ok()

    def back(self) -> None:
        self.dialog.footer().back()

    def cancel(self) -> None:
        self.dialog.footer().cancel()


class GrooveFooter:
    """The OK / Back / Cancel row shared by every stage."""

    def __init__(self, dialog: GrooveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def buttons(self) -> list[str]:
        labels = {_label_key(line.text) for line in self.dialog.lines()}
        return [label for label in GROOVE_FOOTER_BUTTONS
                if _label_key(label) in labels]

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


class GrooveName:
    """The ``Name`` text field (placement and Position stages)."""

    def __init__(self, dialog: GrooveDialog) -> None:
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
        # The Name field is a plain edit box that starts empty.  A single
        # click focuses it; typing fills it.  Do not send Home / End /
        # Delete while it may be empty: in this legacy wizard those keys can
        # reach the graphics window and start the NX Delete command.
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


class GrooveParameters:
    """Stage 3: the numeric fields of the chosen groove type."""

    def __init__(self, dialog: GrooveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.type = dialog.type() or ""
        names = GROOVE_FIELDS.get(self.type, ("Groove Diameter", "Width"))
        self.diameter = TrimValue(dialog, "Groove Diameter")
        self.width = TrimValue(dialog, "Width") if "Width" in names else None
        self.ball_diameter = (TrimValue(dialog, "Ball Diameter")
                              if "Ball Diameter" in names else None)
        self.corner_radius = (TrimValue(dialog, "Corner Radius")
                              if "Corner Radius" in names else None)

    def field(self, label: str) -> TrimValue:
        value = {
            "Groove Diameter": self.diameter,
            "Width": self.width,
            "Ball Diameter": self.ball_diameter,
            "Corner Radius": self.corner_radius,
        }.get(label)
        if value is None:
            raise LookupError("Groove %s has no %r field"
                              % (self.type or "stage", label))
        return value

    def labels(self) -> list[str]:
        present = {_label_key(line.text) for line in self.dialog.lines()}
        return [label for label in GROOVE_FIELDS.get(self.type, ())
                if _label_key(label) in present]

    def values(self) -> dict[str, float | None]:
        out: dict[str, float | None] = {}
        for label in GROOVE_FIELDS.get(self.type, ()):
            try:
                out[label] = self.field(label).value()
            except LookupError:
                out[label] = None
        return out

    def set(self, label: str, value: float | int | str) -> None:
        self.field(label).set(value)

    @property
    def footer(self) -> GrooveFooter:
        return self.dialog.footer()


class GroovePosition:
    """Stage 4: target edge / OK to accept the initial position."""

    def __init__(self, dialog: GrooveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.name = GrooveName(dialog)
        self.identify_solid_face = GrooveIdentify(dialog)
        self.footer = GrooveFooter(dialog)

    def underspecified(self) -> bool:
        return self.dialog.underspecified()

    def select_target_edge(self, x: int, y: int, *,
                           settle: float = 1.0) -> dict:
        """Click a target edge; returns the new prompt and any message."""
        self.dialog.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)
        error = self.dialog.message()
        return {"prompt": self.dialog.prompt(),
                "underspecified": self.dialog.underspecified(),
                "error": error}

    def click_point(self, x: int, y: int, *, settle: float = 1.0) -> dict:
        """Click any viewport point (for example a tool edge / centreline)."""
        return self.select_target_edge(x, y, settle=settle)


class GrooveIdentify:
    """The ``Identify Solid Face`` row of the Position stage.

    On this build it is a command row, not a check box: clicking it switches
    to a separate ``Identify Solid Face`` window that asks for a cylindrical
    or conical face and then returns to the Position stage.
    """

    def __init__(self, dialog: GrooveDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def open(self) -> str:
        line = self.dialog.find("Identify Solid Face")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)
        return self.dialog.stage()
