"""Objects for the NX 2606 **Mass using Curves and Sheets** (Mass Analysis) command.

The Analysis tab's **Mass Properties** group opens the legacy command through
its More menu: ``Mass using Curves and Sheets`` (Ctrl+Space search of the same
name).  The command is a small wizard with a docked ``Mass Analysis`` window
and, once the boundary method is chosen, a separate ``3D Analysis`` window.

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    ma = op.open_mass_analysis()
    ma.choose_type("Rotate About XC")       # or Project Along ZC, ...
    ma.density.set(7830.64)                  # Density [kg/mm³]
    ma.next()                                # Tolerance
    ma.next()                                # Start/End ZC or Tolerance
    ma.next()                                # Permanent / Temporary
    ma.choose_boundary_method("Temporary")
    boundary = ma.next_boundary()            # 3D Analysis dialog
    boundary.click_row("Face")

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Observed wizard steps (NX 2606, English UI):

* **Choose solid type** - Rotate About XC / Rotate About YC / Project Along ZC /
  Bounded by Sheets / Thin Shell.
* **Density [kg/mm³]** - default ``7830.640`` for Rotate About XC, Rotate About
  YC and Project Along ZC.
* **Start ZC / End ZC** - projection planes for Project Along ZC (defaults
  ``0.0000`` / ``1.0000``).
* **Tolerance** - ``0.0100`` for Rotate About XC, Rotate About YC and Project
  Along ZC.
* **Tolerances / Accuracy** - for Bounded by Sheets and Thin Shell.
* **Permanent / Temporary** - boundary creation method.
* **3D Analysis** - Name, Chaining, Existing Boundary, Face, New Boundary
  (Temporary); the Permanent path additionally shows Face - XC-YC, Boundary
  Type - Closed, Intol/Outtol, Tool Position and Delete rows.
* Footer on every step: OK / Back / Cancel.

The boundary is picked in the viewport while the prompt reads ``Select
object n``; the selection filter in the main toolbar is reset to
``No Selection Filter`` by the command, so the operator must set the filter
(Edge / Curve / Face) with the command open.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "MASS_ANALYSIS_TITLE",
    "MASS_ANALYSIS_BOUNDARY_TITLE",
    "MASS_ANALYSIS_TYPES",
    "MASS_ANALYSIS_BOUNDARY_METHODS",
    "MASS_ANALYSIS_DEFAULT_DENSITY",
    "MASS_ANALYSIS_DEFAULT_TOLERANCE",
    "MASS_ANALYSIS_PERMANENT_ROWS",
    "MassAnalysisDialog",
    "MassAnalysisBoundaryDialog",
]

MASS_ANALYSIS_TITLE = "Mass Analysis"
MASS_ANALYSIS_BOUNDARY_TITLE = "3D Analysis"
MASS_ANALYSIS_TYPES = (
    "Rotate About XC",
    "Rotate About YC",
    "Project Along ZC",
    "Bounded by Sheets",
    "Thin Shell",
)
MASS_ANALYSIS_BOUNDARY_METHODS = ("Permanent", "Temporary")
MASS_ANALYSIS_DEFAULT_DENSITY = 7830.640
MASS_ANALYSIS_DEFAULT_TOLERANCE = 0.0100
MASS_ANALYSIS_DEFAULT_ZC = (0.0, 1.0)
MASS_ANALYSIS_PERMANENT_ROWS = (
    "Chaining",
    "Face",
    "Existing Boundary",
    "New Boundary",
    "Face - XC-YC",
    "Boundary Type - Closed",
    "Intol/Outtol",
    "Tool Position",
    "Delete",
)

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def _window(title: str) -> Window | None:
    return next(
        (
            w
            for w in windows()
            if w.process == "ugraf.exe" and w.title.strip() == title
        ),
        None,
    )


class _Dialog:
    """Shared OCR / click helpers for the two docked wizard windows."""

    title = ""

    def __init__(self, op: "NXOperator") -> None:
        self.op = op

    # ------------------------------------------------------------- presence
    @property
    def window(self) -> Window:
        win = _window(self.title)
        if win is None:
            raise LookupError(f"NX window {self.title!r} is not open")
        return win

    def exists(self) -> bool:
        return _window(self.title) is not None

    def focus(self) -> None:
        self.window.focus()

    # ---------------------------------------------------------------- text
    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines()]

    def text(self) -> str:
        return "\n".join(self.texts())

    def find(self, needle: str, *, exact: bool = True, index: int = 0) -> "OcrLine":
        hits = [
            line
            for line in self.lines()
            if (line.text.strip() == needle if exact else needle.lower() in line.text.strip().lower())
        ]
        if len(hits) <= index:
            raise LookupError(f"OCR line not found in {self.title}: {needle!r} ({self.texts()})")
        return hits[index]

    # ------------------------------------------------------------- actions
    def click_line(self, needle: str, *, exact: bool = True, settle: float = 0.6) -> None:
        line = self.find(needle, exact=exact)
        self.op.click(*line.center)
        self.op.wait(settle)

    def button(self, label: str, *, settle: float = 0.6) -> None:
        self.click_line(label, settle=settle)

    def next(self, *, settle: float = 1.2) -> None:
        """Press the footer's OK button (advance the wizard step)."""
        self.button("OK", settle=settle)

    def back(self, *, settle: float = 1.2) -> None:
        self.button("Back", settle=settle)

    def cancel(self, *, settle: float = 0.8) -> None:
        self.button("Cancel", settle=settle)

    def status(self) -> str:
        lines = self.op.ocr(region=(0, 950, 1832, 50))
        return " ".join(line.text.strip() for line in lines)

    # ------------------------------------------------------------ numbers
    def value(self, label: str) -> float | None:
        """Read the numeric value on the same row as ``label``."""
        lines = self.lines()
        head = next((line for line in lines if line.text.strip().startswith(label)), None)
        if head is None:
            return None
        row = [
            line
            for line in lines
            if abs(line.y - head.y) <= 12 and line.x > head.x and _NUMBER.fullmatch(line.text.strip())
        ]
        if not row:
            return None
        return float(row[0].text.strip())

    def set_value(self, label: str, number: float | int, *, settle: float = 0.5) -> None:
        """Double-click the field on ``label``'s row and type ``number``."""
        lines = self.lines()
        head = next((line for line in lines if line.text.strip().startswith(label)), None)
        if head is None:
            raise LookupError(f"field {label!r} not found in {self.title}: {self.texts()}")
        row = [
            line
            for line in lines
            if abs(line.y - head.y) <= 12 and line.x > head.x and _NUMBER.fullmatch(line.text.strip())
        ]
        target = row[0] if row else head
        # NX text fields: double-click selects the current value.
        self.op.double_click(*target.center)
        self.op.wait(0.15)
        self.op.chord("home")
        self.op.chord("shift+end")
        self.op.chord("delete")
        self.op.type_text(str(number))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(settle)


class MassAnalysisDialog(_Dialog):
    """The ``Mass Analysis`` wizard window."""

    title = MASS_ANALYSIS_TITLE

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 20.0) -> "MassAnalysisDialog":
        dialog = cls(op)
        if not dialog.exists():
            op.focus()
            op.invoke_search_command("Mass using Curves and Sheets")
            deadline = time.time() + timeout
            while time.time() < deadline and not dialog.exists():
                time.sleep(0.4)
        if not dialog.exists():
            raise LookupError("Mass Analysis dialog did not open")
        return dialog

    # ------------------------------------------------------------- step data
    def solid_types(self) -> list[str]:
        texts = self.texts()
        return [name for name in MASS_ANALYSIS_TYPES if name in texts]

    def step(self) -> str:
        """Return the current wizard step key."""
        texts = self.texts()
        if any(name in texts for name in MASS_ANALYSIS_TYPES):
            return "solid-type"
        if "Start ZC" in texts or any(t.startswith("Start ZC") for t in texts):
            return "project-planes"
        if "Density [kg/mm³]" in texts or "Density [kg/mm3]" in texts:
            return "density"
        if "Accuracy" in texts or "Tolerances" in texts:
            return "accuracy"
        if "Tolerance" in texts:
            return "tolerance"
        if "Permanent" in texts and "Temporary" in texts:
            return "boundary-method"
        return "unknown"

    def choose_type(self, name: str, *, settle: float = 1.2) -> None:
        if name not in MASS_ANALYSIS_TYPES:
            raise ValueError(f"unknown solid type: {name!r}")
        self.click_line(name, settle=settle)

    # ------------------------------------------------------------- fields
    @property
    def density(self) -> "_Value":
        return _Value(self, "Density")

    @property
    def start_zc(self) -> "_Value":
        return _Value(self, "Start ZC")

    @property
    def end_zc(self) -> "_Value":
        return _Value(self, "End ZC")

    @property
    def tolerance(self) -> "_Value":
        return _Value(self, "Tolerance")

    @property
    def accuracy(self) -> "_Value":
        return _Value(self, "Accuracy")

    # -------------------------------------------------------- boundary method
    def choose_boundary_method(self, name: str, *, settle: float = 1.5) -> None:
        if name not in MASS_ANALYSIS_BOUNDARY_METHODS:
            raise ValueError(f"unknown boundary method: {name!r}")
        self.click_line(name, settle=settle)

    def boundary(self) -> "MassAnalysisBoundaryDialog":
        """Return the ``3D Analysis`` window that follows the boundary method."""
        return MassAnalysisBoundaryDialog(self.op)


class _Value:
    """A labelled numeric field of the wizard."""

    def __init__(self, dialog: _Dialog, label: str) -> None:
        self.dialog = dialog
        self.label = label

    def value(self) -> float | None:
        return self.dialog.value(self.label)

    def set(self, number: float | int) -> None:
        self.dialog.set_value(self.label, number)


class MassAnalysisBoundaryDialog(_Dialog):
    """The ``3D Analysis`` boundary-definition window."""

    title = MASS_ANALYSIS_BOUNDARY_TITLE

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "MassAnalysisBoundaryDialog":
        dialog = cls(op)
        deadline = time.time() + timeout
        while time.time() < deadline and not dialog.exists():
            time.sleep(0.3)
        if not dialog.exists():
            raise LookupError("3D Analysis boundary dialog did not open")
        return dialog

    # -------------------------------------------------------------- rows
    def rows(self) -> list[str]:
        """The visible rows, in screen order."""
        seen: list[str] = []
        for line in sorted(self.lines(), key=lambda item: item.y):
            text = line.text.strip()
            if text and text not in seen and text not in ("? ×", "X"):
                seen.append(text)
        return seen

    def permanent_rows(self) -> list[str]:
        return [name for name in MASS_ANALYSIS_PERMANENT_ROWS if name in self.text()]

    def choose(self, row: str, *, settle: float = 1.0) -> None:
        if row not in ("Chaining", "Existing Boundary", "Face", "New Boundary",
                       "Face - XC-YC", "Boundary Type - Closed", "Intol/Outtol",
                       "Tool Position", "Delete"):
            raise ValueError(f"unknown 3D Analysis row: {row!r}")
        self.click_line(row, settle=settle)

    # -------------------------------------------------------------- name
    def name(self) -> str | None:
        lines = self.lines()
        head = next((line for line in lines if line.text.strip() == "Name"), None)
        if head is None:
            return None
        for line in lines:
            if abs(line.y - head.y) <= 12 and line.x > head.x:
                # The Name field is an edit box; its label row has no other
                # text line when empty.  Ignore the title-bar glyphs.
                text = line.text.strip()
                if text and not text.startswith("Name"):
                    return text
        return None

    def set_name(self, text: str) -> None:
        head = self.find("Name")
        lines = self.lines()
        row = [line for line in lines if abs(line.y - head.y) <= 12 and line.x > head.x]
        field = row[0] if row else head
        self.op.click(field.center[0] + 40, field.center[1])
        self.op.chord("home")
        self.op.chord("shift+end")
        self.op.chord("delete")
        self.op.type_text(text)
        self.op.wait(0.2)
        self.op.chord("enter")
        self.op.wait(0.4)

    # ------------------------------------------------------------- prompt
    def prompt(self) -> str | None:
        text = self.status()
        match = re.search(r"Select object \d+", text)
        return match.group(0) if match else None
