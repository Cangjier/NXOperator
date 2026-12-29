"""Objects for the NX 2606 **Studio Surface** dialog.

``op.open_studio_surface()`` returns a :class:`StudioSurfaceDialog` that wraps
the NX 2606 ``Studio Surface`` command (Surface tab -> Base -> Studio Surface,
or the Ctrl+Space command search).  Everything is real UI automation: OCR
finds the labels, pointer/keyboard performs the actions.  No NX SDK is
imported.

Observed dialog layout (docked at the right edge of a 1832x1026 screen)::

    Section (Primary) Curves
      Select Curve (n)            picker row (clear X, picker ...)
      Specify Origin Curve
      Add New Section             (+) at the right of the row
      Section List                expandable list: Section 1..n
    Guide (Cross) Curves
      Select Curve (n)
      Specify Origin Curve
      Add New Guide               (+)
      Guide List                  expandable list: Guide 1..n, New
    Continuity
      Apply to All                checkbox
      First Section / Last Section / First Guide / Last Guide
                                  G0 (Position) / G1 (Tangent) / G2 (Curvature)
      Select Face (n)             appears below a row set to G1 / G2
      Flow Direction              Not Specified / ...
    Output Surface Options
      Alignment                   Parameter / Arc Length / By Points
      Transition Control          Normal to End Sections / ...
      Switch Strings              button
    Settings
      Body Type                   Solid / Sheet
      Split Output along Boundary Curves  checkbox + Sections / Guides tabs
      Single Selection            group: Sections / Guides checkboxes
      Rebuild                     None / Degree and Tolerance / Auto Fit
      Tolerance                   group: G0 (Position) / G1 (Tangent) /
                                  G2 (Curvature) / Intersection
    Preview (checkbox)  Show Result  OK  Apply  Cancel
    Title bar: gear (Studio Surface (Less)/(More), Hide Collapsed Groups,
    Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help (F1))

The viewport HUD shows the curve rule dropdown (``Infer Curves``) and a
``...`` options button.  The panel is scrollable: expanding several groups can
push rows below the visible area and OCR only sees the rows currently drawn.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimFold,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "STUDIO_SURFACE_GEAR_ITEMS",
    "STUDIO_SURFACE_STYLES",
    "STUDIO_SURFACE_CONTINUITY",
    "STUDIO_SURFACE_FLOW_DIRECTIONS",
    "STUDIO_SURFACE_ALIGNMENTS",
    "STUDIO_SURFACE_TRANSITIONS",
    "STUDIO_SURFACE_TRANSITIONS_GUIDED",
    "STUDIO_SURFACE_BODY_TYPES",
    "STUDIO_SURFACE_REBUILD",
    "STUDIO_SURFACE_TOLERANCES",
    "STUDIO_SURFACE_RULES",
    "StudioSurfaceDialog",
    "StudioSurfaceSection",
    "StudioSurfaceGuide",
    "StudioSurfaceSelection",
    "StudioSurfaceOriginCurve",
    "StudioSurfaceList",
    "StudioSurfaceContinuity",
    "StudioSurfaceContinuityRow",
    "StudioSurfaceOutput",
    "StudioSurfaceSettings",
    "StudioSurfaceTolerance",
    "StudioSurfaceSingleSelection",
    "StudioSurfaceCheck",
    "StudioSurfaceChoice",
    "StudioSurfaceFold",
    "StudioSurfaceFooter",
    "StudioSurfaceDialogOptions",
    "StudioSurfaceHud",
    "StudioSurfaceFavoriteDialog",
]

#: Items of the title-bar gear menu, in the order NX 2606 shows them.
STUDIO_SURFACE_GEAR_ITEMS = (
    "Studio Surface (Less)",
    "Studio Surface (More)",
    "Hide Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

STUDIO_SURFACE_STYLES = ("Less", "More")

#: Continuity options of First/Last Section and First/Last Guide.
STUDIO_SURFACE_CONTINUITY = ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)")

#: Flow Direction options.
STUDIO_SURFACE_FLOW_DIRECTIONS = (
    "Not Specified",
    "Isoparametric",
    "Perpendicular",
    "Adjacent Edges",
)

#: Alignment options of Output Surface Options.
STUDIO_SURFACE_ALIGNMENTS = ("Parameter", "Arc Length", "By Points")

#: Transition Control options without guide curves.
STUDIO_SURFACE_TRANSITIONS = (
    "None",
    "Normal to End Sections",
    "Normal to All Sections",
)

#: Transition Control options with guide curves.
STUDIO_SURFACE_TRANSITIONS_GUIDED = ("None", "Cubic", "Linear and Blend")

#: Body Type options of Settings.
STUDIO_SURFACE_BODY_TYPES = ("Solid", "Sheet")

#: Rebuild options of Settings.
STUDIO_SURFACE_REBUILD = ("None", "Degree and Tolerance", "Auto Fit")

#: Tolerance rows of the Settings > Tolerance group.
STUDIO_SURFACE_TOLERANCES = (
    "G0 (Position)",
    "G1 (Tangent)",
    "G2 (Curvature)",
    "Intersection",
)

#: Selection rules of the viewport HUD curve-rule dropdown (NX 2606 order).
STUDIO_SURFACE_RULES = (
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


def _compact(text: str) -> str:
    return "".join(text.split()).lower()


class StudioSurfaceSelection(TrimSelection):
    """A ``Select Curve (n)`` row (section or guide picker).

    The section row is the first ``Select Curve`` row of the dialog, the guide
    row the second.  Picking a curve must first make the row active: click its
    left part, then click the curve in the viewport.
    """

    def __init__(self, dialog: "StudioSurfaceDialog", kind: str) -> None:
        super().__init__(dialog, "Select Curve", "SelectCurve")
        self.kind = kind

    def candidates(self, *, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        rows = [item for item in source
                if "selectcurve" in _label_key(item.text)
                and re.search(r"\(\d+\)", item.text)]
        rows.sort(key=lambda item: (item.y, item.x))
        return rows

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        rows = self.candidates(lines=lines)
        index = 0 if self.kind == "section" else 1
        if len(rows) <= index:
            raise LookupError("Studio Surface %s Select Curve row not found" % self.kind)
        return rows[index]

    def count(self) -> int:
        match = re.search(r"\((\d+)\)", self.row().text)
        return int(match.group(1)) if match else 0

    def activate(self) -> None:
        row = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 60, row.y + max(4, row.height // 2))
        self.op.wait(0.7)

    def clear(self) -> None:
        """Click the X at the right of the row (clears the active string)."""
        row = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 248, row.y + max(4, row.height // 2))
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value != before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value


class StudioSurfaceOriginCurve(TrimRowButton):
    """The ``Specify Origin Curve`` row (first = section, second = guide)."""

    def __init__(self, dialog: "StudioSurfaceDialog", kind: str) -> None:
        super().__init__(dialog, "Specify Origin Curve")
        self.kind = kind

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        rows = [item for item in source
                if _label_key(item.text) == _label_key(self.label)]
        rows.sort(key=lambda item: (item.y, item.x))
        index = 0 if self.kind == "section" else 1
        if len(rows) <= index:
            raise LookupError("Studio Surface %s Specify Origin Curve row not found" % self.kind)
        return rows[index]

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        row = self.row()
        self.window.focus()
        self.op.click(self.window.rect.x + 70, row.y + max(4, row.height // 2))
        self.op.wait(0.5)
        self.op.click(x, y)
        self.op.wait(max(settle, 0.8))


class StudioSurfaceList:
    """The expandable ``Section List`` / ``Guide List``."""

    def __init__(self, dialog: "StudioSurfaceDialog", kind: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.kind = kind

    @property
    def title(self) -> str:
        return "Section List" if self.kind == "section" else "Guide List"

    def header(self) -> "OcrLine":
        return self.dialog.find(self.title)

    def expanded(self) -> bool:
        header = self.header()
        lines = self.dialog.read_lines()
        rows = [item for item in lines
                if item.y > header.y + 6
                and re.match(r"^\s*(Section|Guide|New)\s*\d*\s*$", item.text, re.I)
                and abs(item.x - header.x) < 80]
        return bool(rows)

    def toggle(self) -> None:
        header = self.header()
        self.op.click(header.x + 8, header.y + max(4, header.height // 2))
        self.op.wait(0.8)

    def expand(self) -> None:
        if not self.expanded():
            self.toggle()

    def collapse(self) -> None:
        if self.expanded():
            self.toggle()

    def names(self) -> list[str]:
        """Visible rows: ``Section 1`` .. or ``Guide 1`` .. / ``New``."""
        if not self.expanded():
            return []
        header = self.header()
        lines = self.dialog.read_lines()
        names: list[str] = []
        for item in sorted(lines, key=lambda row: row.y):
            if item.y <= header.y + 6 or item.y > header.y + 160:
                continue
            match = re.match(r"^\s*(Section|Guide|New)\s*(\d*)\s*$", item.text, re.I)
            if match and abs(item.x - header.x) < 90:
                word = match.group(1).capitalize()
                names.append(word + (" " + match.group(2) if match.group(2) else ""))
        return names


class StudioSurfaceCheck(TrimCheck):
    """A checkbox drawn at the left edge of a dialog row."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        rows = [item for item in source if wanted in _label_key(item.text)]
        rows.sort(key=lambda item: (item.y, item.x))
        if self.occurrence >= len(rows):
            raise LookupError("Studio Surface label %r not found" % self.label)
        return rows[self.occurrence]

    def toggle(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(self.window.rect.x + 20, line.y + max(4, line.height // 2))
        self.op.move(900, 950)
        self.op.wait(0.6)


class StudioSurfaceFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""


class StudioSurfaceFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class StudioSurfaceDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Reset, Help and Close."""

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
        known = {_label_key(name) for name in STUDIO_SURFACE_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 40 <= item.x <= window.rect.x + 260
                 and window.rect.y + 20 <= item.y <= window.rect.y + 420
                 and (_label_key(item.text) in known
                      or "less" in _label_key(item.text)
                      or "more" in _label_key(item.text))]
        if not popup:
            raise LookupError("Studio Surface Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        self._rebind()
        keys = {_label_key(item.text) for item in self.dialog.read_lines()}
        return "More" if _label_key("Continuity") in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(style, STUDIO_SURFACE_STYLES)
        if match is None:
            raise ValueError("unknown Studio Surface dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Studio Surface (%s)" % match)
        except LookupError:
            menu.close()
            window = self.dialog.window
            y = window.rect.y + (32 if match == "Less" else 58)
            self.op.click(window.rect.x + 80, y)
        self.op.wait(0.9)
        self.dialog.refresh()


class StudioSurfaceFold(TrimFold):
    """A collapsible group of the Studio Surface dialog.

    ``children`` names the distinctive rows that only appear when the group
    is expanded (for example ``Alignment`` for Output Surface Options).
    """

    def __init__(self, dialog: "StudioSurfaceDialog", label: str,
                 children: Sequence[str] = ()) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children) or (label,)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self.children}
        return any(
            header.y < item.y <= header.y + 360
            and _label_key(item.text) in keys
            and item.x <= header.x + 30
            for item in lines
        )

    def click(self) -> None:
        self.window.focus()
        header = self.header()
        self.op.click(header.x + 8, header.y + max(4, header.height // 2))
        self.op.wait(0.9)


class StudioSurfaceContinuityRow:
    """A continuity row with its optional ``Select Face`` row."""

    def __init__(self, dialog: "StudioSurfaceDialog", label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label
        self.choice = StudioSurfaceChoice(dialog, label, STUDIO_SURFACE_CONTINUITY)
        self.window = dialog.window

    def value(self) -> str | None:
        raw = self.choice.value()
        if raw is None:
            return None
        raw = raw.replace("GO (", "G0 (").replace("Go (", "G0 (")
        canonical = _canonical(raw, STUDIO_SURFACE_CONTINUITY)
        return canonical if canonical is not None else raw

    def set_mode(self, mode: str) -> None:
        self.choice.set_mode(mode)

    set = set_mode

    def face_row(self) -> "OcrLine | None":
        lines = self.dialog.read_lines()
        label = self.choice.label_line(lines=lines)
        later = [item.y for item in lines
                 if item.y > label.y
                 and _label_key(item.text) in {
                     _label_key(name) for name in
                     ("First Section", "Last Section", "First Guide",
                      "Last Guide", "Flow Direction")}]
        limit = min(later) if later else label.y + 44
        candidates = [item for item in lines
                      if "selectface" in _label_key(item.text)
                      and label.y < item.y < limit]
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0] if candidates else None

    def face_exists(self) -> bool:
        return self.face_row() is not None

    def face_count(self) -> int:
        row = self.face_row()
        if row is None:
            return 0
        match = re.search(r"\((\d+)\)", row.text)
        return int(match.group(1)) if match else 0

    def select_face_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        row = self.face_row()
        if row is None:
            raise LookupError("%s has no Select Face row (continuity is G0?)" % self.label)
        self.window.focus()
        self.op.click(self.window.rect.x + 70, row.y + max(4, row.height // 2))
        self.op.wait(0.5)
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))


class StudioSurfaceChoice(TrimChoice):
    """A dropdown identified by its row label."""

    def __init__(self, dialog: "StudioSurfaceDialog", label: str,
                 values: Sequence[str] | None = None) -> None:
        super().__init__(dialog, label, values)

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.dialog.find(self.label, lines=lines)

    def open_menu(self) -> TrimMenu:
        self.window.focus()
        lines = self.lines()
        label = self.label_line(lines=lines)
        # the value box starts about 160 px right of the row label
        self.op.click(self.window.rect.x + 260, label.y + max(4, label.height // 2))
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.3)
        popup = self._popup_lines(label.y, y_span=300, x_frac=0.25)
        if not popup:
            self.op.wait(0.4)
            popup = self._popup_lines(label.y, y_span=300, x_frac=0.25)
        if not popup:
            raise LookupError("Studio Surface %s menu did not open" % self.label)
        return TrimMenu(self.dialog, label.y, popup,
                        (self.window.rect.x + 260, label.y))

    def set_mode(self, mode: str) -> None:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        wanted = _label_key(name).replace("o", "0").lower()
        for _attempt in range(2):
            menu = self.open_menu()
            for line in menu._lines:
                text = _label_key(line.text).replace("o", "0").lower()
                if text == wanted:
                    self.op.click(*line.center)
                    self.op.move(900, 950)
                    self.op.wait(0.6)
                    menu._open = False
                    return
            menu.close()
            self.op.wait(0.4)
        raise LookupError("Studio Surface menu item %r not found" % mode)

    set = set_mode


class StudioSurfaceContinuity:
    """The **Continuity** group."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = StudioSurfaceFold(dialog, "Continuity", ("Apply to All",))
        self.apply_to_all = StudioSurfaceCheck(dialog, "Apply to All")
        self.first_section = StudioSurfaceContinuityRow(dialog, "First Section")
        self.last_section = StudioSurfaceContinuityRow(dialog, "Last Section")
        self.first_guide = StudioSurfaceContinuityRow(dialog, "First Guide")
        self.last_guide = StudioSurfaceContinuityRow(dialog, "Last Guide")
        self.flow_direction = StudioSurfaceChoice(
            dialog, "Flow Direction", STUDIO_SURFACE_FLOW_DIRECTIONS)
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def rows(self) -> tuple[StudioSurfaceContinuityRow, ...]:
        return (self.first_section, self.last_section,
                self.first_guide, self.last_guide)

    def set_first_section(self, mode: str) -> None:
        self.first_section.set_mode(mode)

    def set_last_section(self, mode: str) -> None:
        self.last_section.set_mode(mode)

    def set_first_guide(self, mode: str) -> None:
        self.first_guide.set_mode(mode)

    def set_last_guide(self, mode: str) -> None:
        self.last_guide.set_mode(mode)

    def set_all(self, mode: str) -> None:
        """Tick ``Apply to All`` and set every continuity row to ``mode``."""
        self.apply_to_all.enable()
        target = _canonical(str(mode).strip(), STUDIO_SURFACE_CONTINUITY)
        if target is None:
            raise ValueError("unknown continuity: %r" % mode)
        for row in self.rows():
            if row.value() != target:
                row.set_mode(target)

    def values(self) -> dict[str, object]:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {"apply_to_all": safe(self.apply_to_all.checked),
                "first_section": safe(self.first_section.value),
                "last_section": safe(self.last_section.value),
                "first_guide": safe(self.first_guide.value),
                "last_guide": safe(self.last_guide.value),
                "flow_direction": safe(self.flow_direction.value)}


class StudioSurfaceOutput:
    """The **Output Surface Options** group."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = StudioSurfaceFold(dialog, "Output Surface Options",
                                      ("Alignment",))
        self.alignment = StudioSurfaceChoice(dialog, "Alignment",
                                             STUDIO_SURFACE_ALIGNMENTS)
        self.transition_control = StudioSurfaceChoice(
            dialog, "Transition Control", STUDIO_SURFACE_TRANSITIONS)
        self.switch_strings = TrimRowButton(dialog, "Switch Strings")
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def set_alignment(self, mode: str) -> None:
        self.alignment.set_mode(mode)

    def set_transition_control(self, mode: str) -> None:
        self.transition_control.set_mode(mode)

    def values(self) -> dict[str, object]:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        return {"alignment": safe(self.alignment.value),
                "transition_control": safe(self.transition_control.value)}


class StudioSurfaceTolerance:
    """The **Settings > Tolerance** group: G0 / G1 / G2 / Intersection."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def line(self, kind: str) -> "OcrLine":
        lines = self.dialog.read_lines()
        wanted = _label_key(kind)
        rows = [item for item in lines if _label_key(item.text).startswith(wanted)]
        rows.sort(key=lambda item: (item.y, item.x))
        if not rows:
            raise LookupError("Studio Surface tolerance row %r not found" % kind)
        return rows[0]

    def value(self, kind: str) -> float | None:
        from .trim import _first_number
        lines = self.dialog.read_lines()
        row = self.line(kind)
        same_row = [item for item in lines
                    if abs(item.y - row.y) <= 10 and item.x > row.x + 80]
        for item in sorted(same_row, key=lambda item: item.x):
            number = _first_number(item.text)
            if number is not None:
                return number
        return None

    def set(self, kind: str, value: float | int | str, *,
            settle: float = 0.3) -> None:
        lines = self.dialog.read_lines()
        row = self.line(kind)
        same_row = [item for item in lines
                    if abs(item.y - row.y) <= 10 and item.x > row.x + 80]
        numeric = [item for item in same_row if re.search(r"\d", item.text)]
        if numeric:
            x, y = numeric[0].center
        else:
            x, y = row.x + 190, row.y + max(4, row.height // 2)
        self.window.focus()
        TrimValue._set_text_row(self.op, int(x), int(y), value, settle=settle)

    def values(self) -> dict[str, float | None]:
        return {kind: self.value(kind) for kind in STUDIO_SURFACE_TOLERANCES}


class StudioSurfaceSingleSelection:
    """The **Settings > Single Selection** group: Sections / Guides."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.fold = StudioSurfaceFold(dialog, "Single Selection", ("Sections",))
        self.sections = StudioSurfaceCheck(dialog, "Sections", occurrence=0)
        self.guides = StudioSurfaceCheck(dialog, "Guides", occurrence=1)
        self.window = dialog.window

    def expanded(self) -> bool:
        # Two "Sections" rows appear below the header when expanded: the
        # group's own checkbox and the Split Output direction tab.
        lines = self.dialog.read_lines()
        header = self.fold.header(lines=lines)
        rows = [item for item in lines
                if header.y < item.y <= header.y + 120
                and _label_key(item.text) == _label_key("Sections")]
        return len(rows) >= 2

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()


class StudioSurfaceSettings:
    """The **Settings** group: Body Type, Split Output, Rebuild, Tolerance."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = StudioSurfaceFold(dialog, "Settings", ("Body Type",))
        self.body_type = StudioSurfaceChoice(dialog, "Body Type",
                                             STUDIO_SURFACE_BODY_TYPES)
        self.split_output = StudioSurfaceCheck(
            dialog, "Split Output along Boundary Curves", contains=True)
        self.single_selection = StudioSurfaceSingleSelection(dialog)
        self.rebuild = StudioSurfaceChoice(dialog, "Rebuild",
                                           STUDIO_SURFACE_REBUILD)
        self.tolerance_group = StudioSurfaceFold(
            dialog, "Tolerance", ("G0 (Position)", "Intersection"))
        self.tolerance = StudioSurfaceTolerance(dialog)
        self.window = dialog.window

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def tolerance_expanded(self) -> bool:
        return self.tolerance_group.expanded()

    def expand_tolerance(self) -> None:
        self.tolerance_group.expand()

    def collapse_tolerance(self) -> None:
        self.tolerance_group.collapse()

    def set_body_type(self, mode: str) -> None:
        self.body_type.set_mode(mode)

    def set_rebuild(self, mode: str) -> None:
        self.rebuild.set_mode(mode)

    def values(self) -> dict[str, object]:
        def safe(fn):
            try:
                return fn()
            except LookupError:
                return None

        values: dict[str, object] = {
            "body_type": safe(self.body_type.value),
            "split_output": safe(self.split_output.checked),
            "rebuild": safe(self.rebuild.value),
        }
        try:
            if self.tolerance_expanded():
                values.update(self.tolerance.values())
        except LookupError:
            pass
        return values


class StudioSurfaceHud:
    """The viewport HUD: curve rule dropdown and its ``...`` options."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def rule_line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        keys = {_label_key(name) for name in STUDIO_SURFACE_RULES}
        hits = [item for item in full
                if _label_key(item.text) in keys
                and 600 <= item.x <= 1300 and 150 <= item.y <= 420]
        if not hits:
            raise LookupError("Studio Surface curve rule HUD not found")
        return sorted(hits, key=lambda item: (item.y, item.x))[0]

    def rule(self) -> str:
        line = self.rule_line()
        canonical = _canonical(line.text, STUDIO_SURFACE_RULES)
        return canonical if canonical is not None else line.text.strip()

    def open_rule_menu(self) -> list[str]:
        line = self.rule_line()
        self.op.click(*line.center)
        self.op.wait(0.8)
        full = self.op.ocr(full_screen=True)
        region = [item for item in full
                  if line.x - 60 <= item.x <= line.x + 360
                  and line.y - 20 <= item.y <= line.y + 360]
        self._rule_menu = region
        return [item.text for item in region]

    def close_rule_menu(self) -> None:
        self.op.click(700, 950)
        self.op.wait(0.5)

    def open_options(self) -> list[str]:
        """Click the ``...`` beside the curve rule and read the options window."""
        line = self.rule_line()
        self.op.click(line.x + 185, line.y + max(4, line.height // 2))
        self.op.wait(1.0)
        texts: list[str] = []
        for win in windows():
            if win.process != "ugraf.exe":
                continue
            if win.title.strip() in (self.dialog.TITLE, "Designcenter Modeling", ""):
                continue
            try:
                texts = [item.text for item in self.op.ocr(window=win)]
            except Exception:
                continue
            self._options_window = win
            break
        return texts

    def close_options(self) -> None:
        win = getattr(self, "_options_window", None)
        if win is not None:
            win.focus()
            self.op.chord("escape")
            self.op.wait(0.6)
            self._options_window = None


class StudioSurfaceSection:
    """The **Section (Primary) Curves** group."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.pick = StudioSurfaceSelection(dialog, "section")
        self.origin_curve = StudioSurfaceOriginCurve(dialog, "section")
        self.list = StudioSurfaceList(dialog, "section")
        self.window = dialog.window

    def count(self) -> int:
        return self.pick.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.pick.select_at(x, y, settle=settle)

    def clear(self) -> None:
        self.pick.clear()

    def add_new(self) -> None:
        """Click the (+) at the right of ``Add New Section``."""
        window = self.dialog.window
        window.focus()
        line = self.dialog.find("Add New Section")
        self.op.click(window.rect.x + 297, line.y + max(4, line.height // 2) + 2)
        self.op.wait(1.2)
        self.dialog.refresh()

    def toggle_list(self) -> None:
        self.list.toggle()

    def list_names(self) -> list[str]:
        return self.list.names()


class StudioSurfaceGuide(StudioSurfaceSection):
    """The **Guide (Cross) Curves** group."""

    def __init__(self, dialog: "StudioSurfaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.pick = StudioSurfaceSelection(dialog, "guide")
        self.origin_curve = StudioSurfaceOriginCurve(dialog, "guide")
        self.list = StudioSurfaceList(dialog, "guide")
        self.window = dialog.window

    def add_new(self) -> None:
        window = self.dialog.window
        window.focus()
        line = self.dialog.find("Add New Guide")
        self.op.click(window.rect.x + 297, line.y + max(4, line.height // 2) + 2)
        self.op.wait(1.2)
        self.dialog.refresh()


class StudioSurfaceDialog(TrimDialog):
    """The whole NX Studio Surface dialog and its group objects."""

    TITLE = "Studio Surface"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.sections = StudioSurfaceSection(self)
        self.guides = StudioSurfaceGuide(self)
        self.continuity = StudioSurfaceContinuity(self)
        self.output = StudioSurfaceOutput(self)
        self.settings = StudioSurfaceSettings(self)
        self.preview = StudioSurfaceCheck(self, "Preview")
        self.footer = StudioSurfaceFooter(self)
        self.dialog_options = StudioSurfaceDialogOptions(self)
        self.hud = StudioSurfaceHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "StudioSurfaceDialog":
        """Return the open Studio Surface dialog, opening the command if needed."""
        def find_dialog():
            return next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE
                         and w.rect.width > 300), None)

        existing = find_dialog()
        if existing is None:
            op.focus()
            for attempt in range(2):
                try:
                    op.invoke_search_command("Studio Surface")
                    break
                except Exception:
                    if attempt == 1:
                        raise
                    op.wait(0.8)
                    op.focus()
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = find_dialog()
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Studio Surface dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   and w.rect.width > 300 for w in windows())

    def refresh(self) -> None:
        found = next((w for w in windows()
                      if w.process == "ugraf.exe"
                      and w.title.strip() == self.TITLE
                      and w.rect.width > 300), None)
        if found is not None:
            self.window = found

    def read_lines(self) -> list["OcrLine"]:
        # OCR the full screen and keep the docked panel's rows: the panel is
        # partially transparent and a window-only OCR drops rows.
        lines: list["OcrLine"] = []
        for _attempt in range(5):
            self.refresh()
            rect = self.window.rect
            full = self.op.ocr(full_screen=True)
            lines = [item for item in full
                     if rect.x - 5 <= item.x <= rect.x + rect.width + 5
                     and rect.y - 5 <= item.y <= rect.y + rect.height + 5]
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        attempts = 6 if lines is None else 1
        for attempt in range(attempts):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == attempts - 1:
                break
            self.op.wait(0.4)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Studio Surface label %r not found" % needle)
        return matches[index]

    def alert(self) -> str:
        """Return the text of NX's Studio Surface message box, or ``""``."""
        for win in windows():
            if (win.process == "ugraf.exe" and win.title.strip() == self.TITLE
                    and win.rect.width < 320):
                return " ".join(item.text for item in self.op.ocr(window=win))
        return ""

    def dismiss_alerts(self) -> None:
        for _attempt in range(4):
            win = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == self.TITLE
                        and w.rect.width < 320), None)
            if win is None:
                return
            win.focus()
            self.op.wait(0.2)
            ok = next((item for item in self.op.ocr(window=win)
                       if item.text.strip() == "OK"), None)
            if ok is None:
                self.op.chord("enter")
            else:
                self.op.click(*ok.center)
            self.op.wait(0.6)

    def window_titles(self) -> list[str]:
        return sorted(w.title for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip())


def _open_studio_surface_dialog(op: "NXOperator", *,
                               timeout: float = 3.0) -> StudioSurfaceDialog:
    """Module-level helper used by :meth:`NXOperator.open_studio_surface`."""
    return StudioSurfaceDialog.open(op, timeout=timeout)
