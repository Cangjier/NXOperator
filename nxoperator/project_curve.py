"""Objects for the NX 2606 **Project Curve** dialog.

The command lives on the **Curve** ribbon page (``Curve`` -> ``Derived`` ->
``Project Curve``) and can also be reached through Ctrl+Space command search.
The NX 2606 dialog is a docked 322 px wide window titled ``Project Curve``::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    pc = op.open_project_curve()
    pc.curve.select_at(1180, 368)             # Select Curve or Point
    pc.target.select_at(918, 430)             # Select Object (face/plane)
    pc.direction.set_mode("Along Face Normal")
    pc.footer.apply()                         # creates the projection, stays open
    pc.footer.cancel()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

* **Curves or Points to Project** - ``Select Curve or Point (n)`` with the
  viewport HUD; its curve rules are ``Single Curve``, ``Connected Curves``,
  ``Tangent Curves``, ``Feature Curves``, ``Face Edges``, ``Feature
  Intersection Edges``, ``Sheet Edges``, ``Region Boundary Curves``,
  ``Curves in Group`` and ``Infer Curves``.
* **Objects to Project To** - ``Select Object (n)`` (a face or a datum
  plane), or ``Specify Plane`` which arms plane picking.  The HUD face rules
  are ``Single Face``, ``Tangent Faces``, ``Adjacent Faces``,
  ``Feature Faces``, ``Body Faces``, ``Region Faces`` and
  ``Tangent Region Faces``.
* **Projection Direction** - ``Direction`` with five values:
  ``Along Face Normal`` / ``Toward Point`` / ``Toward Line`` / ``Along Vector``
  / ``Angle to Vector``.  ``Toward Line`` adds ``Select Line (n)``,
  ``Along Vector`` adds ``Specify Vector (n)``, ``Projection Option``
  (``None`` / ``Project Both Sides`` / ``Equal Arc Length``) and
  ``Project to Nearest Point along Vector``, and ``Angle to Vector`` adds
  ``Specify Vector (n)`` and the ``Angle to Vector`` value (degrees).
* **Gaps** - ``Create Curves to Bridge Gaps``, ``Maximum Bridged Gap Size``,
  the ``Gap List`` (``Gap`` / ``Gap Length`` / ``Start``) and
  ``Bridged...`` / ``Non-bridged...``.
* **Settings** - ``Associative``, ``Input Curves`` (``Keep`` / ``Hide`` /
  ``Delete`` / ``Replace``), ``Advanced Curve Fit`` with ``Method``
  (``Degree and Segments`` / ``Degree and Tolerance`` /
  ``Keep Parameterization`` / ``Auto Fit``), ``Degree``, ``Segments``,
  ``Join Curves`` (``No`` / ``Cubic`` / ``General`` / ``Quintic``),
  ``Tolerance`` and ``Align Curve Shape``.
* **Footer** - Preview, Show Result, OK, Apply, Cancel.
* **Title bar** - gear menu (Project Curve (Less)/(More), Dialog Options,
  Hide/Show Collapsed Groups, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help), Help and Close.
* **Vector dialog** - secondary window titled ``Vector`` with the 15 vector
  types (``Inferred Vector``, ``Two Points``, ``At Angle to XC``,
  ``Curve/Axis Vector``, ``On Curve Vector``, ``Face/Plane Normal``,
  ``XC-axis`` ... ``By Expression``) and ``Show Shortcuts``.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "PROJECT_CURVE_DIALOG_TITLE",
    "PROJECT_CURVE_DIRECTIONS",
    "PROJECT_CURVE_PROJECTION_OPTIONS",
    "PROJECT_CURVE_CURVE_RULES",
    "PROJECT_CURVE_FACE_RULES",
    "PROJECT_CURVE_INPUT_CURVES",
    "PROJECT_CURVE_JOIN_CURVES",
    "PROJECT_CURVE_ADVANCED_FIT_METHODS",
    "PROJECT_CURVE_SECTIONS",
    "PROJECT_CURVE_GEAR_ITEMS",
    "PROJECT_CURVE_VECTOR_TYPES",
    "ProjectCurveDialog",
    "ProjectCurveGroup",
    "ProjectCurveChoice",
    "ProjectCurveVectorRow",
    "ProjectCurveVectorDialog",
    "ProjectCurveVectorType",
    "ProjectCurveHud",
    "ProjectCurveDialogOptions",
    "ProjectCurveFooter",
]

PROJECT_CURVE_DIALOG_TITLE = "Project Curve"

#: ``Direction`` dropdown values, in NX 2606 order.
PROJECT_CURVE_DIRECTIONS = (
    "Along Face Normal",
    "Toward Point",
    "Toward Line",
    "Along Vector",
    "Angle to Vector",
)

#: ``Projection Option`` dropdown values (only with ``Along Vector``).
PROJECT_CURVE_PROJECTION_OPTIONS = (
    "None",
    "Project Both Sides",
    "Equal Arc Length",
)

#: Curve rules of the viewport selection HUD (observed on NX 2606).
PROJECT_CURVE_CURVE_RULES = (
    "Single Curve",
    "Connected Curves",
    "Tangent Curves",
    "Feature Curves",
    "Face Edges",
    "Feature Intersection Edges",
    "Sheet Edges",
    "Region Boundary Curves",
    "Curves in Group",
    "Infer Curves",
)

#: Face rules of the viewport selection HUD.
PROJECT_CURVE_FACE_RULES = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Body Faces",
    "Region Faces",
    "Tangent Region Faces",
)

#: ``Input Curves`` dropdown values.
PROJECT_CURVE_INPUT_CURVES = ("Keep", "Hide", "Delete", "Replace")

#: ``Join Curves`` dropdown values.
PROJECT_CURVE_JOIN_CURVES = ("No", "Cubic", "General", "Quintic")

#: ``Advanced Curve Fit`` -> ``Method`` dropdown values.
PROJECT_CURVE_ADVANCED_FIT_METHODS = (
    "Degree and Segments",
    "Degree and Tolerance",
    "Keep Parameterization",
    "Auto Fit",
)

#: Collapsible groups of the dialog, in NX 2606 order.
PROJECT_CURVE_SECTIONS = (
    "Curves or Points to Project",
    "Objects to Project To",
    "Projection Direction",
    "Gaps",
    "Settings",
)

#: Title-bar gear menu entries.  Less/More, Hide/Show Collapsed Groups and
#: Help (F1) are the variants NX shows at a given moment.
PROJECT_CURVE_GEAR_ITEMS = (
    "Project Curve (Less)",
    "Project Curve (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

#: The Vector dialog Type list, in NX 2606 order.
PROJECT_CURVE_VECTOR_TYPES = (
    "Inferred Vector",
    "Two Points",
    "At Angle to XC",
    "Curve/Axis Vector",
    "On Curve Vector",
    "Face/Plane Normal",
    "XC-axis",
    "YC-axis",
    "ZC-axis",
    "-XC-axis",
    "-YC-axis",
    "-ZC-axis",
    "View Direction",
    "By Coefficients",
    "By Expression",
)

#: Child labels that prove a collapsible group is expanded.
_GROUP_CHILDREN = {
    "Curves or Points to Project": ("Select Curve or Point",),
    "Objects to Project To": ("Select Object", "Specify Plane"),
    "Projection Direction": (
        "Direction",
        "Specify Vector",
        "Projection Option",
        "Project to Nearest Point along Vector",
        "Select Line",
        "Angle to Vector",
    ),
    "Gaps": (
        "Create Curves to Bridge Gaps",
        "Maximum Bridged Gap Size",
        "Gap List",
    ),
    "Settings": (
        "Associative",
        "Input Curves",
        "Advanced Curve Fit",
        "Join Curves",
        "Tolerance",
        "Align Curve Shape",
        "Method",
        "Degree",
        "Segments",
    ),
}


def _now() -> float:
    return time.time()


class ProjectCurveFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""


class ProjectCurveGroup(_TrimPart):
    """A collapsible group of the Project Curve dialog (header row)."""

    def __init__(self, dialog: "ProjectCurveDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.child_labels = tuple(_GROUP_CHILDREN.get(label, ()))

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, lines=lines)

    def click(self) -> None:
        self.window.focus()
        self.op.click(*self.header().center)
        self.op.wait(0.6)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self.child_labels}
        return any(
            header.y < item.y <= header.y + 220
            and _label_key(item.text) in keys
            and abs(item.x - header.x) < 170
            for item in lines
        )

    def expand(self) -> None:
        if not self.expanded():
            self.click()

    def collapse(self) -> None:
        if self.expanded():
            self.click()


class ProjectCurveChoice(TrimChoice):
    """A dropdown whose arrow sits at the right edge of the value field."""

    @property
    def _arrow_x(self) -> int:
        return self.window.rect.x + 268

    def open_menu(self) -> TrimMenu:
        """Open the dropdown; the first item sits close below the row label."""
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        line = self.find(self.label, index=self.occurrence, lines=lines)
        point = (self._arrow_x, self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        # NX 2606 renders a dropdown as its own small top-level popup window.
        # OCR that rectangle alone: the row text underneath can otherwise merge
        # with the first menu item (for example "None" + "Project to Nearest
        # Point along Vector").
        menu_window = next(
            (w for w in windows()
             if w.process == "ugraf.exe" and w.title.strip() == ""
             and 45 < w.rect.height < 500 and 60 < w.rect.width < 400),
            None)
        popup: list["OcrLine"] = []
        if menu_window is not None:
            popup = list(self.op.ocr(region=menu_window.rect))
        if not popup:
            popup = self._popup_lines(line.y, y_offset=6, y_span=self.y_span,
                                      x_frac=self.x_frac)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(line.y, y_offset=6,
                                      y_span=self.y_span, x_frac=self.x_frac)
        if not popup:
            raise LookupError("Project Curve menu for %r did not open" % self.label)
        return TrimMenu(self.dialog, line.y, popup, point)

    def set_mode(self, mode: str) -> None:
        """Select a dropdown value and verify it took effect."""
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        last_error: Exception | None = None
        for _attempt in range(3):
            try:
                self.open_menu().choose(name)
            except LookupError as exc:
                last_error = exc
                self.op.wait(0.5)
                continue
            self.op.wait(0.7)
            if self.mode() == name:
                return
            self.op.wait(0.5)
        if last_error is not None:
            raise last_error
        raise RuntimeError("Project Curve %s did not change to %r"
                           % (self.label, name))

    set = set_mode


class ProjectCurveVectorRow(_TrimPart):
    """The ``Specify Vector (n)`` row with its Vector-dialog button."""

    def __init__(self, dialog: "ProjectCurveDialog") -> None:
        super().__init__(dialog)
        self.label = "Specify Vector"

    def row(self, *,
            lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, contains=True, lines=lines)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return max(0, _count_of(self.row().text, "SpecifyVector"))

    def open_dialog(self, *, timeout: float = 10.0) -> "ProjectCurveVectorDialog":
        """Click the ``...`` button of the row and return the Vector dialog."""
        line = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 252,
                      self.line_y(line))
        deadline = _now() + max(timeout, 5.0)
        while _now() < deadline:
            found = next((w for w in windows()
                          if w.process == "ugraf.exe" and w.title.strip() == "Vector"),
                         None)
            if found is not None:
                found.focus()
                self.op.wait(0.3)
                return ProjectCurveVectorDialog(self.dialog, found)
            self.op.wait(0.25)
        raise RuntimeError("Project Curve Vector dialog did not appear")

    def line_y(self, line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)


class ProjectCurveAngleValue(TrimValue):
    """The ``Angle to Vector`` value row.

    The same text also appears as the current value of the ``Direction``
    dropdown, so the second occurrence is the row label.  The row is added
    asynchronously when the direction changes, hence the retry.
    """

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(self.label)
        for attempt in range(6):
            source = self.lines() if lines is None else list(lines)
            matches = sorted(
                (item for item in source if _label_key(item.text) == wanted),
                key=lambda item: (item.y, item.x))
            if len(matches) > self.occurrence:
                return matches[self.occurrence]
            if lines is not None:
                break
            self.op.wait(0.4)
        raise LookupError("Project Curve label %r not found" % self.label)


class ProjectCurveVectorType(_TrimPart):
    """The ``Type`` dropdown at the top of the Vector dialog."""

    def line(self, *,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        keys = {_label_key(name) for name in PROJECT_CURVE_VECTOR_TYPES}
        keys.add("showshortcuts")
        matches = [item for item in source
                   if item.y <= self.window.rect.y + 80
                   and _label_key(item.text) in keys]
        if not matches:
            raise LookupError("Vector type row not found")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def value(self) -> str | None:
        raw = self.line().text
        canonical = _canonical(raw, PROJECT_CURVE_VECTOR_TYPES)
        return canonical if canonical is not None else raw.strip()

    mode = value

    def open_menu(self) -> TrimMenu:
        line = self.line()
        point = (line.x + 40, line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.35)
        keys = {_label_key(name) for name in PROJECT_CURVE_VECTOR_TYPES}
        keys.add("showshortcuts")
        menu_window = next(
            (w for w in windows()
             if w.process == "ugraf.exe" and w.title.strip() == ""
             and 45 < w.rect.height < 600 and 60 < w.rect.width < 400),
            None)
        full = (list(self.op.ocr(region=menu_window.rect))
                if menu_window is not None else self.op.ocr(full_screen=True))
        rows = [item for item in full
                if self.window.rect.x - 40 <= item.x <= self.window.rect.x + 340
                and self.window.rect.y + 20 <= item.y <= self.window.rect.y + 450
                and _label_key(item.text) in keys]
        if not rows:
            raise LookupError("Vector type menu did not open")
        return TrimMenu(self.dialog, self.window.rect.y, rows, point)

    def set_mode(self, name: str) -> None:
        canonical = _canonical(name, PROJECT_CURVE_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown Vector type: %r" % name)
        self.open_menu().choose(canonical)
        self.op.wait(0.5)

    set = set_mode


class ProjectCurveVectorDialog(_TrimPart):
    """The secondary **Vector** dialog opened from ``Specify Vector``."""

    TITLE = "Vector"

    def __init__(self, dialog: "ProjectCurveDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window
        self.type = ProjectCurveVectorType(self)
        self.object = TrimSelection(self, "Select Object", "SelectObject")
        self.reverse = TrimRowButton(self, "Reverse Direction")

    def refresh(self) -> None:
        found = next((w for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip() == self.TITLE),
                     None)
        if found is not None:
            self.window = found

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    def read_lines(self) -> list["OcrLine"]:
        return self.lines()

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)


class ProjectCurveDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in PROJECT_CURVE_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 250
                 and window.rect.y + 20 <= item.y <= window.rect.y + 420
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Project Curve Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(1.0)


class ProjectCurveHud(_TrimPart):
    """The viewport selection HUD above the graphics area."""

    REGION = (600, 195, 760, 70)

    def hud_lines(self) -> list["OcrLine"]:
        return self.op.ocr(region=self.REGION)

    def _rule_line(self, rules: Sequence[str]) -> "OcrLine":
        keys = {_label_key(name) for name in rules}
        matches = [item for item in self.hud_lines()
                   if _label_key(item.text) in keys]
        if not matches:
            raise LookupError("HUD rule dropdown not found")
        matches.sort(key=lambda item: item.x)
        return matches[0]

    def _open_menu(self, rules: Sequence[str]) -> list["OcrLine"]:
        line = self._rule_line(rules)
        self.op.click(line.center[0] + 30, line.center[1])
        self.op.wait(0.9)
        full = self.op.ocr(region=(600, 195, 560, 420))
        keys = {_label_key(name) for name in rules}
        rows = [item for item in full if _label_key(item.text) in keys]
        rows.sort(key=lambda item: item.y)
        if not rows:
            raise LookupError("HUD rule menu did not open")
        return rows

    def curve_rule(self) -> str | None:
        try:
            raw = self._rule_line(PROJECT_CURVE_CURVE_RULES).text
        except LookupError:
            return None
        return _canonical(raw, PROJECT_CURVE_CURVE_RULES) or raw.strip()

    def face_rule(self) -> str | None:
        try:
            raw = self._rule_line(PROJECT_CURVE_FACE_RULES).text
        except LookupError:
            return None
        return _canonical(raw, PROJECT_CURVE_FACE_RULES) or raw.strip()

    def open_curve_rules(self) -> list[str]:
        return [item.text.strip() for item in
                self._open_menu(PROJECT_CURVE_CURVE_RULES)]

    def open_face_rules(self) -> list[str]:
        return [item.text.strip() for item in
                self._open_menu(PROJECT_CURVE_FACE_RULES)]

    def set_curve_rule(self, name: str) -> None:
        canonical = _canonical(name, PROJECT_CURVE_CURVE_RULES)
        if canonical is None:
            raise ValueError("unknown curve rule: %r" % name)
        line = self._rule_line(PROJECT_CURVE_CURVE_RULES)
        self.op.click(line.center[0] + 30, line.center[1])
        self.op.wait(0.9)
        full = self.op.ocr(region=(600, 195, 560, 420))
        wanted = _label_key(canonical)
        hit = next((item for item in full
                    if _label_key(item.text) == wanted), None)
        if hit is None:
            raise LookupError("curve rule %r not found" % canonical)
        self.op.click(*hit.center)
        self.op.wait(0.5)

    def set_face_rule(self, name: str) -> None:
        canonical = _canonical(name, PROJECT_CURVE_FACE_RULES)
        if canonical is None:
            raise ValueError("unknown face rule: %r" % name)
        line = self._rule_line(PROJECT_CURVE_FACE_RULES)
        self.op.click(line.center[0] + 30, line.center[1])
        self.op.wait(0.9)
        full = self.op.ocr(region=(600, 195, 560, 420))
        wanted = _label_key(canonical)
        hit = next((item for item in full
                    if _label_key(item.text) == wanted), None)
        if hit is None:
            raise LookupError("face rule %r not found" % canonical)
        self.op.click(*hit.center)
        self.op.wait(0.5)

    def open_snap_options(self) -> list[str]:
        """Open the HUD ``...`` popup (Snap Options / Settings icons)."""
        self.op.click(1120, 233)
        self.op.wait(1.0)
        return [item.text.strip() for item in
                self.op.ocr(region=(1050, 240, 260, 280))]


class ProjectCurveDialog:
    """The whole NX Project Curve dialog and its group objects."""

    TITLE = PROJECT_CURVE_DIALOG_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.curve = TrimSelection(self, "Select Curve or Point", "SelectCurveorPoint")
        self.target = TrimSelection(self, "Select Object", "SelectObject")
        self.specify_plane = TrimRowButton(self, "Specify Plane")
        self.direction = ProjectCurveChoice(self, "Direction",
                                            PROJECT_CURVE_DIRECTIONS)
        self.vector = ProjectCurveVectorRow(self)
        self.projection_option = ProjectCurveChoice(
            self, "Projection Option", PROJECT_CURVE_PROJECTION_OPTIONS)
        self.project_nearest = TrimCheck(
            self, "Project to Nearest Point along Vector")
        self.select_line = TrimSelection(self, "Select Line", "SelectLine")
        self.angle = ProjectCurveAngleValue(self, "Angle to Vector", occurrence=1)
        self.create_bridge = TrimCheck(self, "Create Curves to Bridge Gaps")
        self.max_gap_size = TrimValue(self, "Maximum Bridged Gap Size")
        self.associative = TrimCheck(self, "Associative")
        self.input_curves = ProjectCurveChoice(
            self, "Input Curves", PROJECT_CURVE_INPUT_CURVES)
        self.advanced_curve_fit = TrimCheck(self, "Advanced Curve Fit")
        self.acf_method = ProjectCurveChoice(
            self, "Method", PROJECT_CURVE_ADVANCED_FIT_METHODS)
        self.degree = TrimValue(self, "Degree")
        self.segments = TrimValue(self, "Segments")
        self.join_curves = ProjectCurveChoice(
            self, "Join Curves", PROJECT_CURVE_JOIN_CURVES)
        self.tolerance = TrimValue(self, "Tolerance")
        self.align_curve_shape = TrimCheck(self, "Align Curve Shape")
        self.footer = ProjectCurveFooter(self)
        self.dialog_options = ProjectCurveDialogOptions(self)
        self.hud = ProjectCurveHud(self)

        #: Every collapsible group, in NX 2606 order.
        self.groups = {label: ProjectCurveGroup(self, label)
                       for label in PROJECT_CURVE_SECTIONS}

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "ProjectCurveDialog":
        """Open the Project Curve dialog from the Curve ribbon page."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE),
                        None)
        if existing is None:
            op.focus()
            op.wait(0.4)
            results = op.search("Project Curve")
            try:
                op.click_search_result("Project Curve")
            except LookupError:
                # fall back to the first row of the popup
                if results:
                    op.click_search_result(results[0])
            deadline = _now() + max(timeout, 15.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Project Curve dialog did not appear")
        existing.focus()
        op.wait(0.8)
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

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    # ---------------------------------------------------------- convenience
    def direction_name(self) -> str | None:
        return self.direction.mode()

    def set_direction(self, name: str) -> None:
        self.direction.set_mode(name)

    def set_projection_option(self, name: str) -> None:
        self.projection_option.set_mode(name)

    def preview_on(self) -> bool:
        return self.footer.preview_enabled()

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()
