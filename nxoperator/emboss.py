"""Objects for the NX 2606 **Emboss** command.

The command lives at ``Home > Base > More > Detail Feature > Emboss`` (the
command search also offers the Suggested Command ``Emboss``; ``Emboss Body``
and ``Offset Emboss`` are different commands).  It opens a 322 px wide docked
**Emboss** window at the right edge of the 1832x1026 screen::

    from nxoperator import NXOperator

    op = NXOperator()
    emboss = op.open_emboss()
    emboss.section.select_at(1082, 690)
    emboss.face.select_at(700, 450)
    emboss.end_cap.geometry.set("Embossed Faces")
    emboss.end_cap.location.set("Offset")
    emboss.end_cap.distance.set(5)
    emboss.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Dialog layout observed on NX 2606 (English UI):

* **Section** - the ``Select Curve (n)`` row, with a green tick once at least
  one curve is selected.  Two selection-intent icons sit right of the row and
  the graphics HUD exposes ``Tangent Faces`` / ``Tangent Curves`` rules.
  Selecting curves activates a HUD curve-rule menu (Single Curve, Connected
  Curves, Tangent Curves, Feature Curves, Face Edges, Sheet Edges, Region
  Boundary Curves, Curves in Group, Infer Curves).
* **Face to Emboss** - the ``Select Face (n)`` row and its flat-face icon.  A
  HUD face rule such as ``Tangent Faces`` is offered while picking.
* **Emboss Direction** - the ``Specify Direction`` row with the ``...`` vector
  dialog button, the lightning infer-vector button and its dropdown.  The
  default vector is normal to the section.
* **End Cap** - ``Geometry`` (``Plane of Section`` / ``Embossed Faces`` /
  ``Datum Plane`` / ``Selected Faces``).  ``Embossed Faces`` reveals
  ``Location`` (``Offset`` / ``Translate``) and ``Distance`` (default 5 mm).
  The other geometry choices reveal their corresponding selection rows.
* **Draft** - ``Draft`` (``From End Cap`` / ``From Embossed Faces`` /
  ``From Selected Face`` / ``From Selected Datum`` / ``From Section`` /
  ``None``), the ``Specify Draw Direction`` vector row, an angle field
  (``Angle 1``, default 5.000000 deg), the angle ``List`` (one row per draft
  angle set, with ``Set All to Same Value``) and ``Draft Method``
  (``Isocline Draft`` / ``True Draft`` / ``Surface Draft``).
* **Free Edge Trimming** - ``Free Edge Vector`` (``Draw Direction`` /
  ``Normal to Surface`` / ``User Defined``).
* **Settings** - ``Convexity`` (``Mixed`` / ``Convex Pad`` / ``Concave
  Pocket``), the ``Approximate Offset Surface`` check box (only with the
  Offset end-cap location) and ``Tolerance`` (0.010 mm).
* **Footer** - ``Preview`` (checked by default), ``Show Result`` and the
  ``OK`` / ``Apply`` / ``Cancel`` buttons.
* **Title bar** - gear menu, undo, help and close icons.

The dialog validates the combination of section, end cap, target and
convexity; the bottom-right **Alerts** area shows for example
``The relative position of section, end cap and target are incorrect for the
specified emboss convexity and sidewall direction.``  With the default
``Plane of Section`` end cap and a section drawn on the target face the emboss
has zero height; choose ``Embossed Faces`` + ``Offset`` to raise a pad.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _first_number,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "EMBOSS_ALERT_TEXT",
    "EMBOSS_CONVEXITIES",
    "EMBOSS_CURVE_RULES",
    "EMBOSS_DEFAULT_ANGLE",
    "EMBOSS_DEFAULT_DISTANCE",
    "EMBOSS_DRAFT_FROM",
    "EMBOSS_DRAFT_METHODS",
    "EMBOSS_ENDCAP_GEOMETRY",
    "EMBOSS_ENDCAP_LOCATIONS",
    "EMBOSS_ENTRY",
    "EMBOSS_FACE_RULES",
    "EMBOSS_FREE_EDGE_VECTORS",
    "EMBOSS_GEAR_ITEMS",
    "EMBOSS_GROUPS",
    "EMBOSS_TITLE",
    "EMBOSS_VALUE_MENU_ITEMS",
    "EMBOSS_VECTOR_TYPES",
    "EmbossCheck",
    "EmbossChoice",
    "EmbossDialog",
    "EmbossDialogOptions",
    "EmbossDraft",
    "EmbossEndCap",
    "EmbossFavoriteDialog",
    "EmbossFooter",
    "EmbossFreeEdge",
    "EmbossGroup",
    "EmbossHud",
    "EmbossMenu",
    "EmbossSelection",
    "EmbossSettings",
    "EmbossValue",
    "EmbossVectorDialog",
    "EmbossVectorObject",
    "EmbossVectorRow",
    "EmbossVectorType",
]

EMBOSS_TITLE = "Emboss"
EMBOSS_ENTRY = "Home > Base > More > Detail Feature > Emboss"

#: The collapsible groups, top to bottom.
EMBOSS_GROUPS = ("Section", "Face to Emboss", "Emboss Direction", "End Cap",
                 "Draft", "Free Edge Trimming", "Settings")

#: Labels that prove a group is expanded (NX 2606 OCR text).
EMBOSS_GROUP_CHILDREN = {
    "Section": ("Select Curve",),
    "Face to Emboss": ("Select Face",),
    "Emboss Direction": ("Specify Direction",),
    "End Cap": ("Geometry",),
    "Draft": ("Draft Method",),
    "Free Edge Trimming": ("Free Edge Vector",),
    "Settings": ("Convexity",),
}

#: OCR on NX 2606 sometimes drops the ``f`` of the ``Draft`` header.
EMBOSS_GROUP_ALIASES = {
    "Draft": ("Draft", "Drat", "Dra", "Draf"),
}

EMBOSS_ENDCAP_GEOMETRY = ("Plane of Section", "Embossed Faces", "Datum Plane",
                          "Selected Faces")
EMBOSS_ENDCAP_LOCATIONS = ("Offset", "Translate", "In Place")
EMBOSS_DRAFT_FROM = ("From End Cap", "From Embossed Faces", "From Selected Face",
                     "From Selected Datum", "From Section", "None")
EMBOSS_DRAFT_METHODS = ("Isocline Draft", "True Draft", "Surface Draft")
EMBOSS_FREE_EDGE_VECTORS = ("Draw Direction", "Normal to Surface",
                            "User Defined")
EMBOSS_CONVEXITIES = ("Mixed", "Convex Pad", "Concave Pocket")

#: HUD curve rule dropdown (Section), in the order observed on NX 2606.
EMBOSS_CURVE_RULES = ("Single Curve", "Connected Curves", "Tangent Curves",
                      "Feature Curves", "Face Edges", "Sheet Edges",
                      "Region Boundary Curves", "Curves in Group",
                      "Infer Curves")

#: HUD face rule dropdown (Face to Emboss), observed on NX 2606.
EMBOSS_FACE_RULES = ("Single Face", "Tangent Faces", "Feature Faces",
                     "Body Faces", "Region Faces")

#: The Vector dialog type dropdown observed on NX 2606.
EMBOSS_VECTOR_TYPES = ("Inferred Vector", "Two Points", "At Angle to XC",
                       "Curve/Axis Vector", "On Curve Vector",
                       "Face/Plane Normal", "XC-axis", "YC-axis", "ZC-axis",
                       "-XC-axis", "-YC-axis", "-ZC-axis")

EMBOSS_VALUE_MENU_ITEMS = ("Measure...", "Formula...", "f(x) Function...",
                           "Extended Text...", "Reference", "Make Constant")

EMBOSS_GEAR_ITEMS = ("Emboss (Less)", "Emboss (More)", "Dialog Options",
                     "Hide Collapsed Groups", "Show Collapsed Groups",
                     "Save Favorite", "Save Favorite As...",
                     "Collapse Dialog", "Reset", "Help")

EMBOSS_DEFAULT_ENDCAP = "Plane of Section"
EMBOSS_DEFAULT_DRAFT = "From End Cap"
EMBOSS_DEFAULT_ANGLE = 5.0
EMBOSS_DEFAULT_DISTANCE = 5.0
EMBOSS_DEFAULT_TOLERANCE = 0.01
EMBOSS_DEFAULT_CONVEXITY = "Mixed"
EMBOSS_DEFAULT_FREE_EDGE = "Draw Direction"
EMBOSS_DEFAULT_DRAFT_METHOD = "Isocline Draft"

EMBOSS_ALERT_TEXT = (
    "The relative position of section, end cap and target are incorrect for "
    "the specified emboss convexity and sidewall direction."
)


def _now() -> float:
    return time.time()


def _norm(text: str) -> str:
    """Normalize an OCR label for fuzzy header matching."""

    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def _window() -> Window | None:
    return next((w for w in windows()
                 if w.process == "ugraf.exe" and w.title.strip() == EMBOSS_TITLE),
                None)


class EmbossMenu(TrimMenu):
    """A popup menu of the Emboss dialog or its viewport rules."""


class EmbossGroup(_TrimPart):
    """A collapsible group header (Section ... Settings)."""

    def __init__(self, dialog: "EmbossDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label
        self.children = EMBOSS_GROUP_CHILDREN[label]

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        aliases = EMBOSS_GROUP_ALIASES.get(self.label, (self.label,))
        keys = {_norm(name) for name in aliases}
        wanted = _norm(self.label)
        for attempt in range(4):
            source = self.lines() if lines is None else list(lines)
            # First pass: an exact (or alias) header.  The dialog title
            # "Emboss" is a prefix of "Emboss Direction", so a fuzzy match
            # must never win over the real header.
            exact = [item for item in source if _norm(item.text) in keys]
            exact.sort(key=lambda item: (item.y, item.x))
            if exact:
                return exact[0]
            top = self.window.rect.y + 25
            fuzzy = []
            for item in source:
                if item.y <= top:
                    continue
                seen = _norm(item.text)
                if not seen:
                    continue
                if len(seen) >= 3 and (wanted.startswith(seen)
                                       or seen.startswith(wanted)):
                    fuzzy.append(item)
            fuzzy.sort(key=lambda item: (item.y, item.x))
            if fuzzy:
                return fuzzy[0]
            if lines is not None or attempt == 3:
                break
            self.op.wait(0.4)
        raise LookupError("Emboss label %r not found" % self.label)

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self.children}
        # The group ends at the next group header; children of a lower group
        # (for example the Free Edge Trimming "Specify Direction" row) must
        # not be mistaken for this group's row.
        next_y = self.window.rect.y + self.window.rect.height
        for item in lines:
            if item.y <= header.y + 2:
                continue
            for other in EMBOSS_GROUPS:
                if other == self.label:
                    continue
                if self._is_header_of(item.text, other):
                    next_y = min(next_y, item.y)
                    break
        return any(
            item.y > header.y + 2 and item.y < next_y
            and any(key in _label_key(item.text) for key in keys)
            and abs(item.x - header.x) < 200
            for item in lines
        )

    @staticmethod
    def _is_header_of(text: str, label: str) -> bool:
        seen = _norm(text)
        if not seen:
            return False
        for alias in EMBOSS_GROUP_ALIASES.get(label, (label,)):
            wanted = _norm(alias)
            if seen == wanted:
                return True
            if len(seen) >= 3 and (wanted.startswith(seen)
                                   or seen.startswith(wanted)):
                return True
        return False

    def _click(self) -> None:
        header = self.header()
        self.window.focus()
        # The collapse/expand triangle sits at the left edge of the header.
        self.op.click(self.window.rect.x + 12,
                      header.y + max(4, header.height // 2))
        self.op.move(900, 950)
        self.op.wait(0.8)
        self.dialog.invalidate()

    def expand(self) -> None:
        if self.expanded():
            return
        self._click()
        # One click on the label always toggles the group.  Wait for the
        # layout and OCR instead of clicking again, which would collapse it.
        for _attempt in range(5):
            self.op.wait(0.3)
            if self.expanded():
                self.op.wait(0.4)
                self.dialog.invalidate()
                return
        raise RuntimeError("Emboss %s group did not expand" % self.label)

    def collapse(self) -> None:
        if not self.expanded():
            return
        self._click()
        for _attempt in range(5):
            self.op.wait(0.3)
            if not self.expanded():
                self.op.wait(0.4)
                self.dialog.invalidate()
                return
        raise RuntimeError("Emboss %s group did not collapse" % self.label)

    def toggle(self) -> None:
        self._click()


class EmbossSelection(TrimSelection):
    """A ``Select Curve (n)`` / ``Select Face (n)`` row."""

    def __init__(self, dialog: "EmbossDialog", label: str,
                 *, group: str | None = None) -> None:
        super().__init__(dialog, label, prefix="".join(label.split()))
        self.group = group

    def _expand(self) -> None:
        if self.group:
            self.dialog.group(self.group).expand()

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        self._expand()
        source = self.lines() if lines is None else list(lines)
        header_y = -1
        if self.group:
            try:
                header_y = self.dialog.group(self.group).header(lines=source).y
            except LookupError:
                header_y = -1
        wanted = _label_key(self.label)
        candidates = [item for item in source
                      if item.y > header_y
                      and wanted in _label_key(item.text)]
        candidates.sort(key=lambda item: (item.y, item.x))
        if not candidates:
            raise LookupError("Emboss %r row not found" % self.label)
        return candidates[0]

    def activate(self) -> None:
        self._expand()
        super().activate()
        self.dialog.invalidate()

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self._expand()
        value = super().select_at(x, y, settle=settle)
        self.dialog.invalidate()
        return value

    def clear(self) -> None:
        self._expand()
        super().clear()
        self.dialog.invalidate()


class EmbossChoice(_TrimPart):
    """A dropdown value of the Emboss dialog.

    The row is located from its right-hand value text (for example
    ``Embossed Faces``, ``Offset``, ``From End Cap`` or ``Isocline Draft``),
    which is unique inside the dialog and unaffected by the left-hand label
    repeating the group name (``Draft``).
    """

    def __init__(self, dialog: "EmbossDialog", group: str,
                 values: Sequence[str], *, label: str | None = None) -> None:
        super().__init__(dialog)
        self.group_name = group
        self.values = tuple(values)
        self.label = label

    def _ensure(self) -> None:
        self.dialog.group(self.group_name).expand()

    def value_line(self, *,
                   lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        self._ensure()
        source = self.lines() if lines is None else list(lines)
        rect = self.window.rect
        hits = [item for item in source
                if item.x >= rect.x + 120
                and item.text.strip() in self.values]
        hits.sort(key=lambda item: (item.y, item.x))
        if not hits:
            raise LookupError("Emboss %s value not found" % self.group_name)
        return hits[0]

    def value(self) -> str | None:
        try:
            return self.value_line().text.strip()
        except LookupError:
            return None

    def mode(self) -> str | None:
        raw = self.value()
        if raw is None:
            return None
        canonical = _canonical(raw, self.values)
        return canonical if canonical is not None else raw

    def open_menu(self) -> EmbossMenu:
        self._ensure()
        line = self.value_line()
        rect = self.window.rect
        self.window.focus()
        point = (rect.x + rect.width - 18, line.y + max(4, line.height // 2))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.25)
        popup = self.op.ocr(region=(rect.x + 60, line.y + 6,
                                    rect.width - 56, 420))
        if not popup:
            self.op.wait(0.4)
            popup = self.op.ocr(region=(rect.x + 60, line.y + 6,
                                        rect.width - 56, 420))
        if not popup:
            raise LookupError("Emboss %s menu did not open" % self.group_name)
        return EmbossMenu(self.dialog, line.y, popup, point)

    def options(self) -> list[str]:
        return list(self.open_menu().items)

    def set(self, value: str, *, settle: float = 0.6) -> str:
        canonical = _canonical(str(value), self.values)
        if canonical is None:
            raise ValueError("unknown Emboss %s value: %r"
                             % (self.group_name, value))
        if self.value() == canonical:
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(settle)
        self.dialog.invalidate()
        for _attempt in range(8):
            current = self.value()
            if current == canonical:
                self.op.wait(0.5)
                self.dialog.invalidate()
                return canonical
            self.op.wait(0.3)
        raise RuntimeError("Emboss %s did not reach %r (now %r)"
                           % (self.group_name, canonical, self.value()))


class EmbossValue(TrimValue):
    """A numeric field (Distance, Angle 1, Tolerance)."""

    def __init__(self, dialog: "EmbossDialog", label: str, *,
                 group: str | None = None, contains: bool = False) -> None:
        super().__init__(dialog, label, contains=contains)
        self.group_name = group

    def _ensure(self) -> None:
        if self.group_name:
            self.dialog.group(self.group_name).expand()

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        self._ensure()
        return super().line(lines=lines)

    def value(self) -> float | None:
        self._ensure()
        return super().value()

    def set(self, value: float | int | str, *, settle: float = 0.3) -> None:
        self._ensure()
        super().set(value, settle=settle)
        self.op.wait(0.5)
        self.dialog.invalidate()

    def value_menu(self) -> EmbossMenu:
        """Open the field's arrow menu (Measure / Formula / Function ...)."""
        self._ensure()
        lines = self.lines()
        label = self.line(lines=lines)
        value_line = self._value_line(label, lines=lines, numeric=True)
        row_y = (value_line.y if value_line is not None else label.y)
        rect = self.window.rect
        self.window.focus()
        point = (rect.x + rect.width - 34, row_y + 8)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.25)
        known = {_label_key(item) for item in EMBOSS_VALUE_MENU_ITEMS}
        full = self.op.ocr(region=(max(0, rect.x - 80),
                                   max(0, row_y - 40), rect.width + 84, 370))
        popup = [item for item in full
                 if item.text.strip()
                 and (_label_key(item.text) in known
                      or "function" in _label_key(item.text)
                      or "measure" in _label_key(item.text)
                      or "formula" in _label_key(item.text)
                      or "reference" in _label_key(item.text))]
        if not popup:
            raise LookupError("Emboss %s value menu did not open" % self.label)
        return EmbossMenu(self.dialog, row_y, popup, point)


class EmbossCheck(TrimCheck):
    """A check box (Preview, Set All to Same Value, Approximate Offset Surface)."""

    def __init__(self, dialog: "EmbossDialog", label: str, *,
                 group: str | None = None) -> None:
        super().__init__(dialog, label)
        self.group_name = group

    def _ensure(self) -> None:
        if self.group_name:
            self.dialog.group(self.group_name).expand()

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        self._ensure()
        return super().line(lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def checked(self) -> bool:
        self._ensure()
        return super().checked()

    def toggle(self) -> None:
        self._ensure()
        super().toggle()
        self.dialog.invalidate()

    def set_checked(self, state: bool) -> None:
        self._ensure()
        super().set_checked(state)
        self.dialog.invalidate()


class EmbossVectorDialog(_TrimPart):
    """The ``Vector`` window opened from the ``...`` button of a vector row."""

    TITLE = "Vector"

    def __init__(self, dialog: "EmbossDialog", window: Window) -> None:
        super().__init__(dialog)
        self.window = window
        self.vector_type = EmbossVectorType(self)
        self.select_object = EmbossVectorObject(self, "Select Object")
        self.reverse = TrimCheck(self, "Reverse Direction")

    def refresh(self) -> None:
        for _attempt in range(10):
            window = next((w for w in windows()
                           if w.process == "ugraf.exe"
                           and w.title.strip() == self.TITLE), None)
            if window is not None:
                self.window = window
                return
            self.op.wait(0.2)
        raise LookupError("Vector dialog is not open")

    def lines(self) -> list["OcrLine"]:
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def read_lines(self) -> list["OcrLine"]:
        return self.lines()

    def cancel(self) -> None:
        # Escape first closes a still-open type popup, then the dialog.
        for _attempt in range(2):
            try:
                line = self.find("Cancel")
            except LookupError:
                self.op.chord("escape")
                self.op.wait(0.5)
                continue
            self.window.focus()
            self.op.click(*line.center)
            self.op.wait(0.8)
            if not any(w.process == "ugraf.exe"
                       and w.title.strip() == self.TITLE
                       for w in windows()):
                return
        raise LookupError("Vector dialog could not be cancelled")
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def ok(self) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)


class EmbossVectorType(_TrimPart):
    """The ``Inferred Vector`` type dropdown of the Vector dialog."""

    def __init__(self, dialog: EmbossVectorDialog) -> None:
        super().__init__(dialog)
        self.dialog = dialog  # type: ignore[assignment]

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        hits = [item for item in source
                if item.text.strip() in EMBOSS_VECTOR_TYPES]
        hits.sort(key=lambda item: (item.y, item.x))
        if not hits:
            raise LookupError("Vector type row not found")
        return hits[0]

    def value(self) -> str:
        line = self.value_line()
        for name in EMBOSS_VECTOR_TYPES:
            if _label_key(line.text) == _label_key(name):
                return name
        return line.text.strip()

    def open_menu(self) -> EmbossMenu:
        line = self.value_line()
        rect = self.window.rect
        self.window.focus()
        point = (rect.x + rect.width - 18, line.y + max(4, line.height // 2))
        self.op.click(*point)
        self.op.wait(1.0)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in EMBOSS_VECTOR_TYPES}
        popup = [item for item in full
                 if rect.x - 60 <= item.x <= rect.x + rect.width + 4
                 and line.y + 6 <= item.y <= line.y + 330
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Vector type menu did not open")
        # TrimMenu expects the parent dialog object with op/window.
        return EmbossMenu(self.dialog.dialog if hasattr(self.dialog, "dialog")
                          else self.dialog, line.y, popup, point)

    def items(self) -> list[str]:
        return self.open_menu().items

    def choose(self, name: str) -> str:
        canonical = _canonical(str(name), EMBOSS_VECTOR_TYPES)
        if canonical is None:
            raise ValueError("unknown Vector type: %r" % name)
        self.open_menu().choose(canonical)
        self.op.wait(0.8)
        return canonical


class EmbossVectorObject(_TrimPart):
    """The ``Select Object (n)`` row of the Vector dialog."""

    def __init__(self, dialog: EmbossVectorDialog, label: str = "Select Object") -> None:
        super().__init__(dialog)
        self.dialog = dialog  # type: ignore[assignment]
        self.label = label

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        hits = [item for item in source if wanted in _label_key(item.text)]
        hits.sort(key=lambda item: (item.y, item.x))
        if not hits:
            raise LookupError("Vector %s row not found" % self.label)
        return hits[0]

    def count(self) -> int:
        from .trim import _count_of

        return _count_of(self.row().text, "".join(self.label.split()))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self.activate()
        self.op.click(x, y)
        self.op.wait(settle)
        return self.count()


class EmbossVectorRow(_TrimPart):
    """A vector row such as ``Specify Direction`` / ``Specify Draw Direction``.

    The row carries a ``...`` vector-dialog button, a lightning infer button and
    a dropdown arrow (infer / specify shortcuts).
    """

    def __init__(self, dialog: "EmbossDialog", group: str,
                 label: str) -> None:
        super().__init__(dialog)
        self.group_name = group
        self.label = label

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        self.dialog.group(self.group_name).expand()
        source = self.lines() if lines is None else list(lines)
        try:
            header_y = self.dialog.group(self.group_name).header(
                lines=source).y
        except LookupError:
            header_y = -1
        wanted = _label_key(self.label)
        candidates = [item for item in source
                      if item.y > header_y
                      and wanted in _label_key(item.text)]
        candidates.sort(key=lambda item: (item.y, item.x))
        if not candidates:
            raise LookupError("Emboss %r row not found" % self.label)
        return candidates[0]

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.6)
        self.dialog.invalidate()

    def vector_dialog(self, *, timeout: float = 8.0) -> EmbossVectorDialog:
        line = self.row()
        rect = self.window.rect
        self.window.focus()
        self.op.click(rect.x + rect.width - 79, line.y + max(4, line.height // 2))
        self.op.wait(0.8)
        deadline = _now() + timeout
        while _now() < deadline:
            win = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == EmbossVectorDialog.TITLE), None)
            if win is not None:
                return EmbossVectorDialog(self.dialog, win)
            self.op.wait(0.25)
        raise RuntimeError("Emboss Vector window did not appear")

    def infer(self) -> None:
        line = self.row()
        rect = self.window.rect
        self.window.focus()
        self.op.click(rect.x + rect.width - 49, line.y + max(4, line.height // 2))
        self.op.wait(0.8)

    def open_menu(self) -> EmbossMenu:
        line = self.row()
        rect = self.window.rect
        self.window.focus()
        point = (rect.x + rect.width - 24, line.y + max(4, line.height // 2))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if rect.x - 60 <= item.x <= rect.x + rect.width + 4
                 and line.y - 220 <= item.y <= line.y + 260
                 and item.text.strip()]
        if not popup:
            raise LookupError("Emboss vector row menu did not open")
        return EmbossMenu(self.dialog, line.y, popup, point)

    def choose(self, item: str) -> None:
        self.open_menu().choose(item)
        self.dialog.invalidate()


class EmbossHud:
    """The in-graphics selection-intent HUD of the Section / Face pickers."""

    _X_MAX = 1400
    _Y_MIN = 195
    _Y_MAX = 285

    def __init__(self, dialog: "EmbossDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def lines(self) -> list["OcrLine"]:
        return [item for item in
                self.op.ocr(region=(600, self._Y_MIN, 800,
                                    self._Y_MAX - self._Y_MIN + 6))
                if item.x < self._X_MAX
                and self._Y_MIN <= item.y <= self._Y_MAX
                and item.text.strip()]

    def _combo(self, kind: str) -> "OcrLine":
        wanted = "Curves" if kind == "curve" else "Faces"
        candidates = [item for item in self.lines() if wanted in item.text]
        if not candidates:
            raise LookupError("Emboss %s rule HUD not visible" % kind)
        return candidates[0]

    def curve_rule(self) -> str:
        line = self._combo("curve")
        return line.text.replace("Tangent", "Tangent").strip()

    def face_rule(self) -> str:
        return self._combo("face").text.strip()

    def open_menu(self, kind: str, *, activate: bool = True) -> EmbossMenu:
        if activate:
            if kind == "curve":
                self.dialog.section.activate()
            else:
                self.dialog.face.activate()
            self.op.wait(0.5)
        line = self._combo(kind)
        point = (line.x + 142, line.y + max(4, line.height // 2))
        keys = set(EMBOSS_CURVE_RULES if kind == "curve" else EMBOSS_FACE_RULES)
        normalized = {_label_key(name) for name in keys}
        popup: list["OcrLine"] = []
        for _attempt in range(2):
            self.op.click(*point)
            self.op.wait(1.2)
            self.op.move(900, 950)
            self.op.wait(0.3)
            # The rule popup is a separate owner-drawn popup; only a
            # full-screen capture reliably includes it on this build.
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if item.x < self._X_MAX
                     and line.y + 12 <= item.y <= line.y + 420
                     and item.text.strip()
                     and (item.text.strip() in keys
                          or _label_key(item.text) in normalized)]
            if popup:
                break
            self.op.wait(0.6)
        if not popup:
            raise LookupError("Emboss %s rule menu did not open" % kind)
        return EmbossMenu(self.dialog, line.y, popup, point)

    def choose(self, kind: str, name: str) -> str:
        values = EMBOSS_CURVE_RULES if kind == "curve" else EMBOSS_FACE_RULES
        canonical = _canonical(str(name), values)
        if canonical is None:
            raise ValueError("unknown Emboss %s rule: %r" % (kind, name))
        self.open_menu(kind).choose(canonical)
        self.op.wait(0.7)
        self.dialog.invalidate()
        return canonical


class EmbossEndCap(_TrimPart):
    """The ``End Cap`` group: Geometry, Location, Distance and selection rows."""

    def __init__(self, dialog: "EmbossDialog") -> None:
        super().__init__(dialog)
        self.geometry = EmbossChoice(dialog, "End Cap", EMBOSS_ENDCAP_GEOMETRY,
                                     label="Geometry")
        self.location = EmbossChoice(dialog, "End Cap", EMBOSS_ENDCAP_LOCATIONS,
                                     label="Location")
        self.distance = EmbossValue(dialog, "Distance", group="End Cap")
        self.datum_plane = EmbossSelection(dialog, "Select Plane",
                                           group="End Cap")
        self.faces = EmbossSelection(dialog, "Select Face", group="End Cap")

    def expanded(self) -> bool:
        return self.dialog.group("End Cap").expanded()

    def expand(self) -> None:
        self.dialog.group("End Cap").expand()

    def collapse(self) -> None:
        self.dialog.group("End Cap").collapse()

    def values(self) -> dict[str, object]:
        result: dict[str, object] = {"geometry": self.geometry.value()}
        try:
            result["location"] = self.location.value()
        except LookupError:
            result["location"] = None
        try:
            result["distance"] = self.distance.value()
        except LookupError:
            result["distance"] = None
        return result


class EmbossDraft(_TrimPart):
    """The ``Draft`` group: draft location, vector, angles, list and method."""

    def __init__(self, dialog: "EmbossDialog") -> None:
        super().__init__(dialog)
        self.draft = EmbossChoice(dialog, "Draft", EMBOSS_DRAFT_FROM,
                                  label="Draft")
        self.direction = EmbossVectorRow(dialog, "Draft",
                                         "Specify Draw Direction")
        self.angle = EmbossValue(dialog, "Angle 1", group="Draft")
        self.set_all_same = EmbossCheck(dialog, "Set All to Same Value",
                                        group="Draft")
        self.method = EmbossChoice(dialog, "Draft", EMBOSS_DRAFT_METHODS,
                                   label="Draft Method")
        self.face = EmbossSelection(dialog, "Select Face", group="Draft")
        self.datum = EmbossSelection(dialog, "Select Datum", group="Draft")
        self.section = EmbossSelection(dialog, "Select Curve", group="Draft")

    def expanded(self) -> bool:
        return self.dialog.group("Draft").expanded()

    def expand(self) -> None:
        self.dialog.group("Draft").expand()

    def collapse(self) -> None:
        self.dialog.group("Draft").collapse()

    def list_items(self) -> list[str]:
        self.expand()
        return [line.text.strip() for line in self.lines()
                if "=" in line.text and "Angle" in line.text]

    def values(self) -> dict[str, object]:
        result: dict[str, object] = {}
        try:
            result["draft"] = self.draft.value()
        except LookupError:
            result["draft"] = None
        try:
            result["angle"] = self.angle.value()
        except LookupError:
            result["angle"] = None
        try:
            result["method"] = self.method.value()
        except LookupError:
            result["method"] = None
        return result


class EmbossFreeEdge(_TrimPart):
    """The ``Free Edge Trimming`` group."""

    def __init__(self, dialog: "EmbossDialog") -> None:
        super().__init__(dialog)
        self.vector = EmbossChoice(dialog, "Free Edge Trimming",
                                   EMBOSS_FREE_EDGE_VECTORS,
                                   label="Free Edge Vector")
        self.user_defined = EmbossVectorRow(dialog, "Free Edge Trimming",
                                            "Specify Direction")

    def expanded(self) -> bool:
        return self.dialog.group("Free Edge Trimming").expanded()

    def expand(self) -> None:
        self.dialog.group("Free Edge Trimming").expand()

    def collapse(self) -> None:
        self.dialog.group("Free Edge Trimming").collapse()


class EmbossSettings(_TrimPart):
    """The ``Settings`` group: Convexity, Approximate Offset Surface, Tolerance."""

    def __init__(self, dialog: "EmbossDialog") -> None:
        super().__init__(dialog)
        self.convexity = EmbossChoice(dialog, "Settings", EMBOSS_CONVEXITIES,
                                      label="Convexity")
        self.approximate = EmbossCheck(dialog, "Approximate Offset Surface",
                                       group="Settings")
        self.tolerance = EmbossValue(dialog, "Tolerance", group="Settings")

    def expanded(self) -> bool:
        return self.dialog.group("Settings").expanded()

    def expand(self) -> None:
        self.dialog.group("Settings").expand()

    def collapse(self) -> None:
        self.dialog.group("Settings").collapse()

    def values(self) -> dict[str, object]:
        result: dict[str, object] = {"convexity": self.convexity.value()}
        result["approximate_offset_surface"] = self.approximate.exists() and \
            self.approximate.checked()
        result["tolerance"] = self.tolerance.value()
        return result


class EmbossFooter(TrimFooter):
    """The Preview / Show Result / OK / Apply / Cancel footer."""

    def ok(self) -> None:
        super().ok()
        self.dialog.invalidate()

    def apply(self) -> None:
        super().apply()
        self.dialog.invalidate()

    def cancel(self) -> None:
        super().cancel()
        self.dialog.invalidate()

    def toggle_preview(self) -> None:
        super().toggle_preview()
        self.dialog.invalidate()


class EmbossDialogOptions(TrimDialogOptions):
    """The Emboss title-bar gear menu and its favorites / collapse actions."""

    def open_menu(self) -> EmbossMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        known = {_label_key(name) for name in EMBOSS_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)", "emboss(less)", "emboss(more)"})
        full = self.op.ocr(region=(max(0, window.rect.x - 60),
                                   window.rect.y + 15, 300, 385))
        popup = [item for item in full
                 if _label_key(item.text) in known]
        if not popup:
            raise LookupError("Emboss Dialog Options menu did not open")
        return EmbossMenu(self.dialog, window.rect.y, popup, point)

    def gear_items(self) -> list[str]:
        return self.open_menu().items


class EmbossFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""


class EmbossDialog:
    """The whole NX 2606 Emboss command window and its groups."""

    TITLE = EMBOSS_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else _window()
        if self.window is None:
            raise LookupError("Emboss dialog is not open")
        self._groups: dict[str, EmbossGroup] = {}
        self.section = EmbossSelection(self, "Select Curve", group="Section")
        self.face = EmbossSelection(self, "Select Face", group="Face to Emboss")
        self.direction = EmbossVectorRow(self, "Emboss Direction",
                                         "Specify Direction")
        self.end_cap = EmbossEndCap(self)
        self.draft = EmbossDraft(self)
        self.free_edge = EmbossFreeEdge(self)
        self.settings = EmbossSettings(self)
        self.preview = EmbossCheck(self, "Preview")
        self.footer = EmbossFooter(self)
        self.dialog_options = EmbossDialogOptions(self)
        self.options = self.dialog_options
        self.hud = EmbossHud(self)
        self._lines_cache: list["OcrLine"] | None = None

    # ------------------------------------------------------------- lifecycle
    @staticmethod
    def exists() -> bool:
        return _window() is not None

    @classmethod
    def open(cls, op: "NXOperator", *, via_ribbon: bool = False,
             timeout: float = 20.0) -> "EmbossDialog":
        """Open the Emboss command and return the docked dialog.

        The command search is used by default.  The ribbon entry
        Home > Base > More > Detail Feature > Emboss can be used instead with
        ``via_ribbon=True``.  An active selection is cleared first because the
        ribbon entry consumes the first click of a preselected viewport when a
        command is already active.
        """
        current = _window()
        if current is not None:
            current.focus()
            op.wait(0.4)
            return cls(op, current)
        main = op.focus()
        op.wait(0.3)
        for _attempt in range(3):
            op.chord("escape")
            op.wait(0.25)
        if _window() is not None:
            raise RuntimeError("Emboss command is already open")
        # Clear the viewport selection so the command starts clean.
        op.click(main.rect.x + 300, main.rect.y + 760)
        op.wait(0.5)
        opened = False
        if via_ribbon:
            try:
                cls._open_via_ribbon(op, main)
                opened = True
            except Exception:
                opened = False
        if not opened:
            results = op.search(EMBOSS_TITLE, timeout=8.0)
            choice = next((item for item in results
                           if item.name.strip() == EMBOSS_TITLE), None)
            if choice is None:
                raise LookupError("Emboss not found in command search")
            op.click_search_result(choice)
        deadline = _now() + timeout
        window = None
        while _now() < deadline:
            window = _window()
            if window is not None:
                break
            op.wait(0.3)
        if window is None:
            raise RuntimeError("Emboss dialog did not appear")
        window.focus()
        op.wait(0.6)
        return cls(op, window)

    @staticmethod
    def _open_via_ribbon(op: "NXOperator", main: Window) -> None:
        lines = op.ocr(full_screen=True)
        more = sorted([line for line in lines
                       if line.text.strip() == "More" and line.y < 135],
                      key=lambda item: item.x)
        if not more:
            raise LookupError("Home More buttons not found")
        op.click(*more[0].center)
        op.wait(0.9)
        hit = next((line for line in op.ocr(full_screen=True)
                    if line.text.strip() == "Emboss"), None)
        if hit is None:
            raise LookupError("Emboss entry not found in the Base More menu")
        op.click(*hit.center)
        op.wait(0.8)

    def refresh(self) -> Window:
        for _attempt in range(12):
            window = _window()
            if window is not None:
                self.window = window
                return window
            self.op.wait(0.2)
        raise LookupError("Emboss dialog is not open")

    def focus(self) -> None:
        self.refresh().focus()
        self.op.wait(0.2)

    def invalidate(self) -> None:
        """Drop the OCR cache after any input that may change the dialog."""

        self._lines_cache = None

    def read_lines(self) -> list["OcrLine"]:
        if self._lines_cache is not None:
            return self._lines_cache
        lines: list["OcrLine"] = []
        for _attempt in range(4):
            self.refresh()
            # Park the pointer away from the dialog: NX shows hover tooltips
            # (for example "Face to Emboss" over its group header) that OCR
            # would otherwise merge into the header line.
            self.op.move(900, 950)
            self.op.wait(0.45)
            full = self.op.ocr(window=self.window)
            rect = self.window.rect
            lines = [item for item in full
                     if rect.x - 5 <= item.x <= rect.x + rect.width + 6
                     and 0 <= item.y <= rect.y + rect.height + 4
                     and item.text.strip()]
            if len(lines) >= 8:
                self._lines_cache = lines
                return lines
            self.op.wait(0.3)
        self._lines_cache = lines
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
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Emboss label %r not found" % needle)
        return matches[index]

    # --------------------------------------------------------------- groups
    def group(self, name: str) -> EmbossGroup:
        canonical = _canonical(str(name), EMBOSS_GROUPS)
        if canonical is None:
            raise ValueError("unknown Emboss group: %r" % name)
        group = self._groups.get(canonical)
        if group is None:
            group = EmbossGroup(self, canonical)
            self._groups[canonical] = group
        group.window = self.window
        return group

    def expand_group(self, name: str) -> None:
        self.group(name).expand()

    def collapse_group(self, name: str) -> None:
        self.group(name).collapse()

    def groups_state(self) -> dict[str, bool]:
        return {name: self.group(name).expanded() for name in EMBOSS_GROUPS}

    def ensure_groups(self) -> None:
        for name in EMBOSS_GROUPS:
            self.group(name).expand()

    # -------------------------------------------------------------- viewport
    def select_section(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.section.select_at(x, y, settle=settle)

    def select_face(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.face.select_at(x, y, settle=settle)

    def set_curve_rule(self, rule: str) -> str:
        self.section.activate()
        self.op.wait(0.4)
        return self.hud.choose("curve", rule)

    def set_face_rule(self, rule: str) -> str:
        self.face.activate()
        self.op.wait(0.4)
        return self.hud.choose("face", rule)

    # --------------------------------------------------------------- alerts
    def alerts_text(self) -> str:
        """Read the bottom-right Alerts area of the NX main window."""
        main = next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter" in w.title), None)
        if main is None:
            return ""
        rect = self.window.rect
        top = max(rect.y + rect.height + 4, main.rect.y + 780)
        full = self.op.ocr(region=(main.rect.x + main.rect.width - 300, top,
                                  300, max(20, main.rect.y + main.rect.height - top)))
        parts = [line.text.strip() for line in full
                 if line.text.strip()
                 and "Windows" not in line.text
                 and "转到" not in line.text and "设置" not in line.text
                 and line.text.strip() not in ("激活", "英", "Alerts")]
        return " ".join(parts)

    def status_text(self) -> str:
        main = next((w for w in windows()
                     if w.process == "ugraf.exe"
                     and "Designcenter" in w.title), None)
        if main is None:
            return ""
        lines = self.op.ocr(region=(max(0, main.rect.x),
                                    max(0, main.rect.y + main.rect.height - 80),
                                    1400, 70))
        parts = [line.text.strip() for line in lines
                 if line.text.strip()]
        return " | ".join(parts)

    # -------------------------------------------------------------- controls
    def set_end_cap_geometry(self, geometry: str) -> str:
        return self.end_cap.geometry.set(geometry)

    def set_end_cap_location(self, location: str) -> str:
        return self.end_cap.location.set(location)

    def set_distance(self, value: float | int | str) -> None:
        self.end_cap.distance.set(value)

    def set_draft(self, draft: str) -> str:
        return self.draft.draft.set(draft)

    def set_draft_angle(self, value: float | int | str) -> None:
        self.draft.angle.set(value)

    def set_draft_method(self, method: str) -> str:
        return self.draft.method.set(method)

    def set_free_edge_vector(self, vector: str) -> str:
        return self.free_edge.vector.set(vector)

    def set_convexity(self, convexity: str) -> str:
        return self.settings.convexity.set(convexity)

    def set_tolerance(self, value: float | int | str) -> None:
        self.settings.tolerance.set(value)

    def set_preview(self, enabled: bool = True) -> None:
        self.preview.set_checked(bool(enabled))

    def show_result(self) -> None:
        self.footer.show_result()

    def set_name(self, name: str) -> None:
        """No Name row exists on the NX 2606 Emboss dialog."""

        raise NotImplementedError("NX 2606 Emboss has no Name field")

    def values(self) -> dict[str, object]:
        result: dict[str, object] = {
            "section": self.section.count(),
            "face": self.face.count(),
        }
        for key, reader in (
            ("end_cap", self.end_cap.values),
            ("draft", self.draft.values),
            ("free_edge", self.free_edge.vector.value),
            ("settings", self.settings.values),
            ("preview", self.preview.checked),
        ):
            try:
                result[key] = reader()
            except Exception as exc:  # keep reading the other groups
                result[key] = "error: %s" % exc
        result["ok_enabled"] = self.ok_enabled()
        return result

    def ok_enabled(self) -> bool:
        try:
            line = self.find("OK", contains=False)
            return self._button_enabled(line)
        except Exception:
            return False

    def _button_enabled(self, line: "OcrLine") -> bool:
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        rect = self.window.rect
        x0 = max(rect.x, line.x)
        x1 = min(rect.x + rect.width - 1, line.x + line.width)
        y0 = max(rect.y, line.y)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        total = 0
        for yy in range(y0, y1 + 1, 2):
            for xx in range(x0, x1 + 1, 2):
                try:
                    r, g, b = shot.pixel(xx - shot.rect.x, yy - shot.rect.y)
                except Exception:
                    continue
                total += 1
                if b > r + 25 and g > r + 10 and b > 80:
                    hits += 1
        return total > 0 and hits >= max(2, total // 6)

    def commit(self, *, settle: float = 1.2) -> None:
        self.op.chord("enter")
        self.op.wait(settle)

    # --------------------------------------------------------------- actions
    def ok(self, *, settle: float = 1.6) -> None:
        self.footer.ok()
        self.op.wait(settle)

    def apply(self, *, settle: float = 1.6) -> None:
        self.footer.apply()
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        self.footer.cancel()
        self.op.wait(settle)

    def close(self, *, settle: float = 0.8) -> None:
        self.dialog_options.close_titlebar()
        self.op.wait(settle)

    def reset(self) -> None:
        self.dialog_options.reset()
        self.op.wait(0.6)
        self.invalidate()

    def collapse(self) -> None:
        self.dialog_options.collapse()
        self.invalidate()

    def expand(self) -> None:
        self.dialog_options.expand()
        self.invalidate()
