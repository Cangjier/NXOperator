"""Objects for the NX 2606 **Fit Curve** dialog.

Fit Curve lives on the Curve ribbon: ``Home`` -> ``Curve`` -> ``Advanced`` ->
``More`` -> ``Fit Curve``.  The command fits a spline, line, circle or ellipse
to points, chains of points or whole curves.  The docked dialog groups and
options change with **Type**:

* **Fit Spline** - Target (Source: Infer / Specified Points / Chained Points /
  Curve / Face / Facet Body, Select Object ``(n)``, Edit Fit Points), Point
  Constraints (Specify Constraints, End Constraints with Start/End, Specify
  Tangent, Reverse Direction), Projection (XC / YC / ZC / Normal / View /
  Vector), Parameterization (Method: Degree and Segments / Degree and
  Tolerance / Template Curve, Degree, Segments or Tolerance, Closed, Uniform
  Segments, Select Template Curve, Keep Template Curve Selected), Results
  (Number of Poles, Number of Segments, Maximum Error, Average Error, Reverse
  Direction), Extension (Symmetric, Start, End), Settings (Associative,
  Automatic Point Rejection, Rejection Threshold) and OK / Apply / Cancel.
* **Fit Line / Fit Circle / Fit Ellipse** - Target, optional Fit Conditions
  (Radius, Closed), Results (Radius or Major / Minor Radius, Maximum Error,
  Average Error, Reverse Direction), Extension (only for an open circle or
  ellipse) and Settings.

Every action is a real click or keystroke, located through OCR or calibrated
dialog-relative coordinates; no NX SDK is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    fc = op.open_fit_curve()
    fc.type.set_mode("Fit Spline")
    fc.target.source.set_mode("Infer")
    fc.target.select.select_at(1283, 644)   # pick a spline in the viewport
    fc.parameterization.method.set_mode("Degree and Tolerance")
    fc.parameterization.degree.set(5)
    fc.parameterization.tolerance.set(0.01)
    fc.results.poles()                       # 6
    fc.footer.apply()
    fc.footer.cancel()
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _CHECK_MARKS,
    _canonical,
    _count_of,
    _first_number,
    _label_key,
    _now,
)
from .window import Window, windows

FIT_CURVE_TITLE = "Fit Curve"

#: Type dropdown (NX 2606 order).  ``Show Shortcuts`` is a checkbox row in
#: the same popup, not a type.
FIT_CURVE_TYPES = ("Fit Spline", "Fit Line", "Fit Circle", "Fit Ellipse")

#: Target > Source dropdown values.
FIT_CURVE_SOURCES = (
    "Infer",
    "Specified Points",
    "Chained Points",
    "Curve",
    "Face",
    "Facet Body",
)

#: Parameterization > Method values (Fit Spline only).
FIT_CURVE_METHODS = ("Degree and Segments", "Degree and Tolerance", "Template Curve")

#: Extension > Start / End values (open circle / ellipse, and a spline).
FIT_CURVE_EXTENSION_MODES = ("None", "By Value", "By Point")

FIT_CURVE_SHOW_SHORTCUTS = "Show Shortcuts"

#: Title-bar gear menu entries observed on this build.
FIT_CURVE_GEAR_ITEMS = (
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_NUMBER = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")

#: OCR glyphs that mean a checkbox is ticked on NX 2606.  ``]`` is excluded:
#: OCR reads an *empty* checkbox as ``]`` at the left of the label.
_FIT_CHECK_MARKS = "☑✔✓√"


def _norm(text: str) -> str:
    return "".join(str(text).split()).lower()


def _dialog_window() -> "Window | None":
    candidates = [w for w in windows()
                  if w.process == "ugraf.exe" and w.title.strip() == FIT_CURVE_TITLE]
    if not candidates:
        return None
    # An NX validation alert is also titled "Fit Curve" but is a wide, short
    # message box; the docked dialog is the narrow, tall window.
    main = [w for w in candidates if w.rect.width <= 420]
    pool = main or candidates
    return max(pool, key=lambda w: w.rect.width * w.rect.height)


def _safe(call, default=None):
    try:
        return call()
    except Exception:
        return default


class _FitMixin:
    """Fuzzy label lookup for the Fit Curve dialog.

    NX 2606 occasionally OCRs a header with a clipped glyph (``Fit Conditions``
    -> ``Fi``, ``Segments`` -> ``Sat``).  The exact lookup from the Trim Body
    objects still runs first; this fallback only accepts a compact substring
    relation when both keys are long enough to be unambiguous.
    """

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        try:
            return super().find(needle, exact=exact, index=index,
                                contains=contains, lines=lines)
        except LookupError:
            wanted = _label_key(needle)
            source = self.lines() if lines is None else list(lines)
            matches = []
            for line in source:
                key = _label_key(line.text)
                if not key or not wanted:
                    continue
                if contains:
                    if wanted not in key:
                        continue
                elif not (wanted in key or key in wanted):
                    continue
                if min(len(wanted), len(key)) < 4:
                    continue
                matches.append(line)
            matches.sort(key=lambda item: (item.y, item.x))
            if len(matches) <= index:
                raise LookupError("Fit Curve label %r not found" % needle)
            return matches[index]


class FitCurveCheck(_FitMixin, TrimCheck):
    """A checkbox identified by its OCR label."""

    def checked(self) -> bool:
        # The Trim Body pixel probe starts 26 px left of the label, which on
        # Fit Curve also covers the label itself; Fit Curve paints labels
        # blue, so an empty checkbox read as ticked.  Keep the probe inside
        # the checkbox square only (about 15 px left of the label).
        line = self.line()
        if any(ch in line.text for ch in _FIT_CHECK_MARKS):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        x0 = line.x - 21
        x1 = line.x - 5
        y0 = line.y + 1
        y1 = line.y + max(4, line.height - 1)
        hits = 0
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
                    hits += 1
        return hits >= 2


class FitCurveValue(_FitMixin, TrimValue):
    """A numeric field identified by its OCR label."""


class FitCurveSelection(_FitMixin, TrimSelection):
    """A ``Select ... (n)`` row."""


class FitCurveTargetSelection(FitCurveSelection):
    """The Target row; its label changes with Source.

    NX 2606 shows ``Select Object (n)`` for Infer, ``Specify Points (n)`` for
    Specified Points and a start/end point row for Chained Points.  Locate the
    first ``Select/Specify ... (n)`` row (excluding Specify Constraints).
    """

    def row(self, *, lines=None):
        source = self.lines() if lines is None else list(lines)
        matches = []
        for item in source:
            text = item.text.strip()
            if not re.search(r"(?:Select|Specify)\s+[^()]*\(\d+\)", text):
                continue
            key = _label_key(text)
            if key.startswith("specifyconstraints") or key.startswith(
                    "selecttemplatecurve"):
                continue
            matches.append(item)
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Fit Curve target selection row not found")
        return matches[0]

    def count(self) -> int:
        match = re.search(r"\((\d+)\)", self.row().text)
        return int(match.group(1)) if match else 0


class FitCurveRowButton(_FitMixin, TrimRowButton):
    """A clickable row such as ``Edit Fit Points``."""


class FitCurveFooter(_FitMixin, TrimFooter):
    """Footer: OK / Apply / Cancel."""

    def _button(self, label: str, *, settle: float = 1.5):
        lines = self.lines()
        hit = next((item for item in lines
                    if _label_key(item.text) == _label_key(label)), None)
        if hit is None:
            # A group expanded near the bottom can push the footer out of the
            # 784-px dialog; scroll the dialog to the end and look again.
            for _attempt in range(4):
                self.op.scroll(-8, at=(self.window.rect.x + 150,
                                       self.window.rect.y + 600))
                self.op.wait(0.35)
                lines = self.lines()
                hit = next((item for item in lines
                            if _label_key(item.text) == _label_key(label)), None)
                if hit is not None:
                    break
        if hit is None:
            raise LookupError("Fit Curve footer %r not found" % label)
        self.window.focus()
        self.op.click(*hit.center)
        self.op.wait(settle)
        return hit


class FitCurveDialogOptions(TrimDialogOptions):
    """Title-bar gear menu of Fit Curve."""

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
        known = {_label_key(name) for name in FIT_CURVE_GEAR_ITEMS}
        known.update({_label_key("Hide Collapsed Groups"),
                      _label_key("Show Collapsed Groups"),
                      _label_key("Help (F1)"), _label_key("F1")})
        popup = [item for item in full
                 if window.rect.x - 80 <= item.x <= window.rect.x + 260
                 and window.rect.y + 18 <= item.y <= window.rect.y + 380
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Fit Curve Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)


class _FitDropdown(_FitMixin, _TrimPart):
    """A dropdown that opens from the right end of its label row."""

    def __init__(self, dialog, label: str, values: Sequence[str],
                 *, y_span: int = 280) -> None:
        super().__init__(dialog)
        self.label = label
        self.values = tuple(values)
        self.y_span = y_span

    def label_line(self, *, lines=None):
        return self.find(self.label, lines=lines)

    def value_line(self, *, lines=None):
        source = self.lines() if lines is None else list(lines)
        line = self.label_line(lines=source)
        return self._value_line(line, lines=source)

    def current(self) -> str | None:
        line = self.value_line()
        if line is None:
            return None
        text = line.text.strip()
        canonical = _canonical(text, self.values)
        return canonical if canonical is not None else text

    def _popup_items(self, y0: int, y1: int):
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        items = [item for item in full
                 if rect.x - 40 <= item.x <= rect.x + rect.width + 40
                 and y0 <= item.y <= y1 and item.text.strip()]
        items.sort(key=lambda item: (item.y, item.x))
        return items

    def _popup_window(self, anchor_y: int) -> "Window | None":
        """The dropdown popup is its own top-level ugraf window."""
        rect = self.window.rect
        candidates = [win for win in windows()
                      if win.process == "ugraf.exe"
                      and win.handle != self.window.handle
                      and win.rect.width >= 60 and win.rect.height >= 20
                      and rect.x - 350 <= win.rect.x <= rect.x + rect.width + 40
                      and anchor_y - 25 <= win.rect.y <= anchor_y + 240]
        if not candidates:
            return None
        return max(candidates, key=lambda win: win.rect.width * win.rect.height)

    def _open(self, *, y_span: int | None = None):
        span = self.y_span if y_span is None else y_span
        for _attempt in range(3):
            self.window.focus()
            line = self.label_line()
            self.op.click(self.window.rect.x + self.window.rect.width - 20,
                          self._row_y(line))
            self.op.wait(0.9)
            self.op.move(900, 950)
            self.op.wait(0.3)
            popup = self._popup_window(line.y)
            if popup is not None:
                items = [item for item in self.op.ocr(window=popup)
                         if item.text.strip()]
                items.sort(key=lambda item: (item.y, item.x))
                if items:
                    return items, line
                continue
            items = self._popup_items(line.y + 5, line.y + span)
            if items:
                return items, line
        raise LookupError("Fit Curve %s menu did not open" % self.label)

    def _choose(self, mode: str):
        wanted = _canonical(str(mode), self.values)
        if wanted is None:
            raise ValueError("unknown %s value: %r" % (self.label, mode))
        items, _line = self._open()
        target = self._item(items, wanted)
        if target is None:
            # The popup rows are in dropdown order; fall back to that order.
            rows = [item for item in items
                    if _norm(item.text) != _norm(FIT_CURVE_SHOW_SHORTCUTS)]
            index = self.values.index(wanted)
            target = rows[index] if index < len(rows) else None
        if target is None:
            raise LookupError("Fit Curve menu item %r not found in %s"
                              % (mode, [item.text for item in items]))
        self.op.click(target.x + target.width // 2,
                      target.y + target.height // 2)
        self.op.wait(1.2)

    def _item(self, items, wanted: str):
        key = _norm(wanted)
        exact = [item for item in items if _norm(item.text) == key]
        if exact:
            return exact[0]
        wanted_key = _label_key(wanted)
        return next((item for item in items
                     if _label_key(item.text) == wanted_key), None)

    def set_mode(self, mode: str) -> None:
        wanted = _canonical(str(mode), self.values)
        if wanted is None:
            raise ValueError("unknown %s value: %r" % (self.label, mode))
        for _attempt in range(2):
            self._choose(wanted)
            try:
                if self.current() == wanted:
                    return
            except Exception:
                return

    set = set_mode


class FitCurveType(_FitDropdown):
    """The top Type dropdown: Fit Spline / Fit Line / Fit Circle / Fit Ellipse."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog, "", FIT_CURVE_TYPES, y_span=190)
        # Fit Spline is the out-of-the-box Type on NX 2606; remember the
        # last successfully chosen value for when OCR garbles the value row.
        self._last_type = "Fit Spline"

    def label_line(self, *, lines=None):
        source = self.lines() if lines is None else list(lines)
        # The Type dropdown has no text label; its current value is the first
        # row under the title bar.  Do not require the OCR text to be one of
        # the four names - NX 2606 sometimes reads "Fit Circle" as "Firrde".
        rect = self.window.rect
        rows = [item for item in source
                if rect.y + 26 <= item.y <= rect.y + 76 and item.text.strip()
                and _norm(item.text) not in ("fitcurve",)]
        if not rows:
            raise LookupError("Fit Curve Type line not found")
        rows.sort(key=lambda line: (line.y, line.x))
        return rows[0]

    def label_line_unused(self, *, lines=None):  # pragma: no cover
        return self.label_line(lines=lines)

    # The Type dropdown has no label; its value row is itself the label row.
    def _open(self, *, y_span: int | None = None):
        span = 190 if y_span is None else y_span
        for _attempt in range(3):
            self.window.focus()
            line = self.label_line()
            self.op.click(self.window.rect.x + self.window.rect.width - 20,
                          self._row_y(line))
            self.op.wait(0.9)
            self.op.move(900, 950)
            self.op.wait(0.3)
            popup = self._popup_window(line.y)
            if popup is not None:
                items = [item for item in self.op.ocr(window=popup)
                         if item.text.strip()]
                items.sort(key=lambda item: (item.y, item.x))
                if items:
                    return items, line
                continue
            items = self._popup_items(line.y + 15, line.y + 15 + span)
            rows = [item for item in items
                    if _canonical(item.text, self.values) is not None
                    or _norm(item.text) == _norm(FIT_CURVE_SHOW_SHORTCUTS)]
            if rows or len(items) >= 2:
                return items, line
        raise LookupError("Fit Curve Type menu did not open")

    def current(self) -> str | None:
        try:
            canonical = _canonical(self.label_line().text, FIT_CURVE_TYPES)
        except LookupError:
            canonical = None
        return canonical or self._last_type

    def _choose(self, mode: str):
        wanted = _canonical(str(mode), FIT_CURVE_TYPES)
        if wanted is None:
            raise ValueError("unknown Fit Curve type: %r" % mode)
        items, line = self._open()
        target = self._item(items, wanted)
        if target is None:
            # Rows are in dropdown order; OCR may garble one of them.
            rows = [item for item in items
                    if _norm(item.text) != _norm(FIT_CURVE_SHOW_SHORTCUTS)]
            index = FIT_CURVE_TYPES.index(wanted)
            target = rows[index] if index < len(rows) else None
        if target is None:
            raise LookupError("Fit Curve type %r not found in %s"
                              % (mode, [item.text for item in items]))
        self.op.click(target.x + target.width // 2,
                      target.y + target.height // 2)
        self.op.wait(1.2)
        self._last_type = wanted

    def shortcuts_visible(self) -> bool:
        """Whether the ``Show Shortcuts`` row is ticked in the Type popup."""
        line = self.label_line()
        return self._menu_check(line)

    def _menu_check(self, line) -> bool:
        # The popup was closed; reopen to read the tick.
        items, _ = self._open()
        row = next((item for item in items
                    if _norm(item.text) == _norm(FIT_CURVE_SHOW_SHORTCUTS)), None)
        self.window.focus()
        self.op.key("escape")
        self.op.wait(0.3)
        if row is None:
            return False
        return any(ch in row.text for ch in "✓√✔☑") or self._checkbox_checked(row)

    def toggle_shortcuts(self) -> None:
        items, _ = self._open()
        row = next((item for item in items
                    if _norm(item.text) == _norm(FIT_CURVE_SHOW_SHORTCUTS)), None)
        if row is None:
            raise LookupError("Show Shortcuts not found in the Type menu")
        x = row.x + 7 if any(ch in row.text for ch in "✓√✔☑") else row.x - 14
        self.op.click(x, self._row_y(row))
        self.op.wait(0.8)


class FitCurveSource(_FitDropdown):
    """Target > Source: Infer / Specified Points / Chained Points / Curve ..."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog, "Source", FIT_CURVE_SOURCES, y_span=260)


class FitCurveMethod(_FitDropdown):
    """Parameterization > Method."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog, "Method", FIT_CURVE_METHODS, y_span=160)

    def current(self) -> str | None:
        # The NX 2606 value row carries a decorative icon ("x³") that OCR may
        # report as its own line.  Read the alphabetic part of the row and
        # map its readable prefix.
        try:
            lines = self.lines()
            label = self.label_line(lines=lines)
            texts = [item.text for item in self._same_row(label, lines=lines)
                     if item.x > label.x + 40
                     and any(ch.isalpha() for ch in item.text)]
            key = _label_key(" ".join(texts))
        except Exception:
            key = ""
        if "tol" in key:
            return "Degree and Tolerance"
        if "seg" in key:
            return "Degree and Segments"
        if "template" in key:
            return "Template Curve"
        return super().current()


class FitCurveRegionCheck(FitCurveCheck):
    """A checkbox read only below another group header (``Closed``)."""

    def __init__(self, dialog, label: str, *, below: str) -> None:
        super().__init__(dialog, label)
        self.below = below

    def line(self, *, lines=None):
        source = self.lines() if lines is None else list(lines)
        header = self.find(self.below, contains=True, lines=source)
        wanted = _label_key(self.label)
        def same(text: str) -> bool:
            key = _label_key(text)
            return key == wanted or (len(key) >= 4 and len(wanted) >= 4
                                     and (wanted in key or key in wanted))

        matches = [item for item in source
                   if item.y > header.y and same(item.text)]
        for attempt in range(4):
            if matches:
                break
            self.op.wait(0.5)
            source = self.lines()
            header = self.find(self.below, contains=True, lines=source)
            matches = [item for item in source
                       if item.y > header.y and same(item.text)]
        if not matches:
            for notches in (2, -4, 2):
                try:
                    self.dialog.scroll(notches)
                    source = self.lines()
                    header = self.find(self.below, contains=True, lines=source)
                    matches = [item for item in source
                               if item.y > header.y and same(item.text)]
                    if matches:
                        break
                except Exception:
                    continue
        if not matches:
            raise LookupError("Fit Curve label %r not found below %r"
                              % (self.label, self.below))
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]


class FitCurveFold(_FitMixin, TrimFold):
    """A collapsible group with explicit child labels."""

    def __init__(self, dialog, label: str, children: Sequence[str] = (), *,
                 slack: int = 130) -> None:
        super().__init__(dialog, label)
        self.children = tuple(children)
        self.slack = slack

    def expanded(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self.children}
        for item in lines:
            if not (header.y < item.y <= header.y + self.slack
                    and abs(item.x - header.x) < 220):
                continue
            key = _label_key(item.text)
            if key in keys:
                return True
            if any(len(wanted) >= 4 and len(key) >= 4
                   and (wanted in key or key in wanted) for wanted in keys):
                return True
        return False

    def expand(self) -> None:
        for _attempt in range(2):
            if self.expanded():
                return
            self.click()
            for _wait in range(4):
                self.op.wait(0.4)
                if self.expanded():
                    return
        self.op.wait(0.4)

    def collapse(self) -> None:
        for _attempt in range(2):
            if not self.expanded():
                return
            self.click()
            for _wait in range(4):
                self.op.wait(0.4)
                if not self.expanded():
                    return


class FitCurveTarget(_FitMixin, _TrimPart):
    """Target group: Source, the selection row and Edit Fit Points."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.source = FitCurveSource(dialog)
        self.select = FitCurveTargetSelection(dialog, "Select Object", "SelectObject")
        self.edit_fit_points = FitCurveRowButton(dialog, "Edit Fit Points")
        self.source_mode = self.source

    def count(self) -> int:
        try:
            return self.select.count()
        except LookupError:
            return 0

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.select.select_at(x, y, settle=settle)

    def clear(self) -> None:
        self.select.clear()

    def select_row(self) -> "OcrLine":
        return self.select.row()


class FitCurveEndConstraints(_FitMixin, _TrimPart):
    """Point Constraints > End Constraints: Start / End, tangent, reverse."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.fold = FitCurveFold(dialog, "End Constraints",
                                 ("Specify Tangent",), slack=120)

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def _radio(self, which: str):
        header = self.fold.header()
        lines = self.lines()
        wanted = _norm(which)
        matches = []
        for item in lines:
            if not (header.y < item.y <= header.y + 80):
                continue
            text = _norm(item.text)
            if text == wanted or (len(text) <= len(wanted) + 2
                                  and text.endswith(wanted)):
                matches.append(item)
        if not matches:
            # OCR clips the short End label ("nd") or merges it with the radio
            # ("OEnd").  The two radios are on one row: Start on the left and
            # End to its right, so take the right-hand label on Start's row.
            start = next((item for item in lines
                          if header.y < item.y <= header.y + 80
                          and _norm(item.text).endswith("start")), None)
            if start is not None:
                row = [item for item in lines
                       if abs(item.y - start.y) <= 14
                       and item.x > start.x + 15
                       and header.y < item.y <= header.y + 80]
                if row:
                    row.sort(key=lambda item: item.x)
                    if wanted == "end":
                        return row[0]
                    matches = row
        if not matches:
            raise LookupError("End Constraints %s radio not found" % which)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def start(self) -> None:
        self.expand()
        self.window.focus()
        line = self._radio("Start")
        self.op.click(*line.center)
        self.op.wait(0.6)

    def end(self) -> None:
        self.expand()
        self.window.focus()
        line = self._radio("End")
        self.op.click(*line.center)
        self.op.wait(0.6)

    def which(self) -> str | None:
        """End-constraint radio state.

        NX 2606 paints both radio labels the same and OCR merges the radio
        glyph into the label ("OEnd"); the selected state was not read
        reliably on this build, so this returns ``None`` instead of guessing.
        Use :meth:`start` / :meth:`end` to select one.
        """
        try:
            self.expand()
        except Exception:
            pass
        return None

    def specify_tangent(self) -> None:
        self.expand()
        line = self.find("Specify Tangent", contains=True)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def reverse_direction(self) -> None:
        self.expand()
        header = self.fold.header()
        lines = self.lines()
        row = next((item for item in lines
                    if header.y < item.y <= header.y + 140
                    and "reversedirection" in _norm(item.text)), None)
        if row is None:
            raise LookupError("End Constraints Reverse Direction not found")
        self.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.6)


class FitCurvePointConstraints(_FitMixin, _TrimPart):
    """Point Constraints group."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.specify = FitCurveSelection(dialog, "Specify Constraints",
                                         "SpecifyConstraints")
        self.end_constraints = FitCurveEndConstraints(dialog)
        self.end = self.end_constraints

    def count(self) -> int:
        try:
            return self.specify.count()
        except LookupError:
            return 0

    def clear(self) -> None:
        self.specify.clear()


class FitCurveProjection(_FitMixin, _TrimPart):
    """Projection group: XC / YC / ZC / Normal / View / Vector icon buttons."""

    MODES = ("XC", "YC", "ZC", "Normal", "View", "Vector")
    #: Dialog-relative x of the six icon buttons (left to right).
    OFFSETS = (37, 74, 111, 149, 189, 229)

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.fold = FitCurveFold(dialog, "Projection", (), slack=80)

    def _header(self):
        return self.fold.header()

    def expanded(self) -> bool:
        lines = self.lines()
        header = self._header()
        nxt = next((item for item in lines
                    if item.y > header.y + 20
                    and _label_key(item.text).startswith("parameterization")), None)
        return nxt is not None and nxt.y - header.y > 80

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self._header().center)
            self.op.wait(0.9)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self._header().center)
            self.op.wait(0.9)

    def click(self, mode: str) -> None:
        canonical = _canonical(str(mode), self.MODES)
        if canonical is None:
            raise ValueError("unknown Projection mode: %r" % mode)
        self.expand()
        index = self.MODES.index(canonical)
        header = self._header()
        self.window.focus()
        self.op.click(self.window.rect.x + self.OFFSETS[index],
                      header.y + 46)
        self.op.wait(0.7)

    xc = lambda self: self.click("XC")          # noqa: E731
    yc = lambda self: self.click("YC")          # noqa: E731
    zc = lambda self: self.click("ZC")          # noqa: E731
    normal = lambda self: self.click("Normal")  # noqa: E731
    view = lambda self: self.click("View")      # noqa: E731
    vector = lambda self: self.click("Vector")  # noqa: E731


class FitCurveParameterization(_FitMixin, _TrimPart):
    """Parameterization group (Fit Spline)."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.method = FitCurveMethod(dialog)
        self.degree = FitCurveValue(dialog, "Degree")
        self.segments = FitCurveValue(dialog, "Segments")
        self.tolerance = FitCurveValue(dialog, "Tolerance")
        self.closed = FitCurveRegionCheck(dialog, "Closed",
                                         below="Parameterization")
        self.uniform_segments = FitCurveCheck(dialog, "Uniform Segments")
        self.template_curve = FitCurveSelection(
            dialog, "Select Template Curve", "SelectTemplateCurve")
        self.keep_template_curve = FitCurveCheck(
            dialog, "Keep Template Curve Selected")
        self._settings = None

    def set_degree(self, value) -> None:
        self.degree.set(value)

    def set_segments(self, value) -> None:
        self.segments.set(value)

    def set_tolerance(self, value) -> None:
        self.tolerance.set(value)

    def values(self) -> dict:
        method = _safe(self.method.current)
        values = {
            "method": method,
            "degree": None,
            "segments": None,
            "tolerance": None,
            "closed": None,
            "uniform_segments": None,
        }
        if method == "Degree and Segments":
            values["degree"] = _safe(self.degree.value)
            values["segments"] = _safe(self.segments.value)
            values["closed"] = _safe(self.closed.checked)
            values["uniform_segments"] = _safe(self.uniform_segments.checked)
        elif method == "Degree and Tolerance":
            values["degree"] = _safe(self.degree.value)
            values["tolerance"] = _safe(self.tolerance.value)
            values["closed"] = _safe(self.closed.checked)
            values["uniform_segments"] = _safe(self.uniform_segments.checked)
        return values


class FitCurveResults(_FitMixin, _TrimPart):
    """Results group: pole / segment / radius values and Reverse Direction."""

    LABELS = {
        "poles": ("Number of Poles",),
        "segments": ("Number of Segments",),
        "maximum_error": ("Maximum Error",),
        "average_error": ("Average Error",),
        "radius": ("Radius",),
        "major_radius": ("Major Radius",),
        "minor_radius": ("Minor Radius",),
    }

    def _header(self):
        return self.find("Results")

    def _number(self, names: Sequence[str]):
        lines = self.lines()
        header = self._header()
        keys = {_label_key(name) for name in names}
        for line in sorted(lines, key=lambda item: (item.y, item.x)):
            if line.y <= header.y:
                continue
            key = _label_key(line.text)
            if not any(name and (name in key or key in name) for name in keys):
                continue
            value = self._value_line(line, lines=lines, numeric=True)
            if value is not None:
                number = _first_number(value.text)
                if number is not None:
                    return number
            # Some rows merge the value into the label (``Segments: 1``).
            tail = line.text.split(":", 1)[-1]
            match = _NUMBER.search(tail) if ":" in line.text else None
            if match:
                return float(match.group(0))
        return None

    def poles(self):
        return self._number(self.LABELS["poles"])

    def segments(self):
        return self._number(self.LABELS["segments"])

    def maximum_error(self):
        return self._number(self.LABELS["maximum_error"])

    def average_error(self):
        return self._number(self.LABELS["average_error"])

    def radius(self):
        return self._number(self.LABELS["radius"])

    def major_radius(self):
        return self._number(self.LABELS["major_radius"])

    def minor_radius(self):
        return self._number(self.LABELS["minor_radius"])

    def values(self) -> dict:
        return {
            "poles": self.poles(),
            "segments": self.segments(),
            "maximum_error": self.maximum_error(),
            "average_error": self.average_error(),
            "radius": self.radius(),
            "major_radius": self.major_radius(),
            "minor_radius": self.minor_radius(),
        }

    def reverse_direction(self) -> None:
        lines = self.lines()
        header = self._header()
        row = next((item for item in lines
                    if item.y > header.y
                    and "reversedirection" in _norm(item.text)), None)
        if row is None:
            raise LookupError("Results Reverse Direction not found")
        self.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.6)


class FitCurveExtensionChoice(_FitMixin, _TrimPart):
    """Extension > Start / End dropdown (None / By Value / By Point)."""

    def __init__(self, dialog, label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def row(self, *, lines=None):
        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        rows = []
        for item in sorted(source, key=lambda line: (line.y, line.x)):
            if _label_key(item.text) != wanted:
                continue
            value = self._value_line(item, lines=source)
            if value is not None and _canonical(
                    value.text.strip(), FIT_CURVE_EXTENSION_MODES) is not None:
                rows.append((item, value))
        if rows:
            return rows[0]
        # OCR sometimes clips the short label ("Start" -> "Sat").  Fall back
        # to the two value rows below Symmetric, in order.
        symmetric = self.find("Symmetric", contains=True, lines=source)
        candidates = []
        for item in sorted(source, key=lambda line: (line.y, line.x)):
            if item.y <= symmetric.y:
                continue
            value = self._value_line(item, lines=source)
            if value is not None and _canonical(
                    value.text.strip(), FIT_CURVE_EXTENSION_MODES) is not None:
                candidates.append((item, value))
        if not candidates:
            raise LookupError("Extension %s dropdown not found" % self.label)
        index = 0 if _label_key(self.label) == "start" else min(1, len(candidates) - 1)
        return candidates[index]

    def current(self) -> str | None:
        try:
            _row, value = self.row()
        except LookupError:
            return None
        return _canonical(value.text.strip(), FIT_CURVE_EXTENSION_MODES)

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(str(mode), FIT_CURVE_EXTENSION_MODES)
        if canonical is None:
            raise ValueError("unknown Extension value: %r" % mode)
        row, _value = self.row()
        for _attempt in range(3):
            self.window.focus()
            self.op.click(self.window.rect.x + self.window.rect.width - 20,
                          self._row_y(row))
            self.op.wait(0.9)
            self.op.move(900, 950)
            self.op.wait(0.3)
            rect = self.window.rect
            popups = [win for win in windows()
                      if win.process == "ugraf.exe"
                      and win.handle != self.window.handle
                      and win.rect.width >= 60 and win.rect.height >= 20
                      and rect.x - 350 <= win.rect.x <= rect.x + rect.width + 40
                      and row.y - 25 <= win.rect.y <= row.y + 200]
            if popups:
                popup = max(popups, key=lambda win: win.rect.width * win.rect.height)
                items = [item for item in self.op.ocr(window=popup)
                         if item.text.strip()]
            else:
                full = self.op.ocr(full_screen=True)
                items = [item for item in full
                         if rect.x - 40 <= item.x <= rect.x + rect.width + 40
                         and row.y <= item.y <= row.y + 160 and item.text.strip()]
            items.sort(key=lambda item: (item.y, item.x))
            target = next((item for item in items
                           if _canonical(item.text.strip(),
                                         FIT_CURVE_EXTENSION_MODES) == canonical),
                          None)
            if target is None:
                rows = [item for item in items
                        if _norm(item.text) != _norm(FIT_CURVE_SHOW_SHORTCUTS)]
                index = FIT_CURVE_EXTENSION_MODES.index(canonical)
                target = rows[index] if index < len(rows) else None
            if target is not None:
                self.op.click(*target.center)
                self.op.wait(1.0)
                return
            self.op.click(self.window.rect.x + 180, self.window.rect.y + 14)
            self.op.wait(0.3)
        raise LookupError("Extension %s menu item %r not found"
                          % (self.label, mode))


class FitCurveExtension(_FitMixin, _TrimPart):
    """Extension group (open circle / ellipse, and Fit Spline)."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.fold = FitCurveFold(dialog, "Extension", ("Symmetric",), slack=120)
        self.symmetric = FitCurveCheck(dialog, "Symmetric")
        self.start = FitCurveExtensionChoice(dialog, "Start")
        self.end = FitCurveExtensionChoice(dialog, "End")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict:
        return {
            "symmetric": _safe(self.symmetric.checked)
            if _safe(self.symmetric.exists, False) else None,
            "start": _safe(self.start.current),
            "end": _safe(self.end.current),
        }


class FitCurveSettings(_FitMixin, _TrimPart):
    """Settings group: Associative, Automatic Point Rejection, threshold."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.fold = FitCurveFold(
            dialog, "Settings",
            ("Associative", "Automatic Point Rejection",
             "Rejection Threshold"), slack=240)
        self.associative = FitCurveCheck(dialog, "Associative")
        self.automatic_point_rejection = FitCurveCheck(
            dialog, "Automatic Point Rejection")
        self.rejection_threshold = FitCurveValue(dialog, "Rejection Threshold")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        was = self.expanded()
        self.fold.expand()
        if not was:
            # Settings is the last group; its children appear below the
            # 784-px dialog edge, so scroll the dialog to the end.
            self.dialog.scroll(-4)

    def collapse(self) -> None:
        self.dialog.scroll(20)
        self.fold.collapse()

    def values(self) -> dict:
        return {
            "associative": _safe(self.associative.checked),
            "automatic_point_rejection":
                _safe(self.automatic_point_rejection.checked),
            "rejection_threshold": _safe(self.rejection_threshold.value),
        }


class FitCurveFitConditions(_FitMixin, _TrimPart):
    """Fit Conditions group (Fit Circle / Fit Ellipse): Radius, Closed."""

    def __init__(self, dialog) -> None:
        super().__init__(dialog)
        self.fold = FitCurveFold(dialog, "Fit Conditions", ("Radius", "Closed"),
                                 slack=110)
        self.radius = FitCurveRegionCheck(dialog, "Radius",
                                         below="Fit Conditions")
        self.closed = FitCurveRegionCheck(dialog, "Closed",
                                         below="Fit Conditions")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict:
        return {
            "radius": _safe(self.radius.checked),
            "closed": _safe(self.closed.checked),
        }


class FitCurveDialog(_FitMixin, _TrimPart):
    """The whole NX 2606 Fit Curve dialog and its group objects."""

    TITLE = FIT_CURVE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = FitCurveType(self)
        self.target = FitCurveTarget(self)
        self.point_constraints = FitCurvePointConstraints(self)
        self.projection = FitCurveProjection(self)
        self.parameterization = FitCurveParameterization(self)
        self.results = FitCurveResults(self)
        self.extension = FitCurveExtension(self)
        self.settings = FitCurveSettings(self)
        self.fit_conditions = FitCurveFitConditions(self)
        self.footer = FitCurveFooter(self)
        self.dialog_options = FitCurveDialogOptions(self)
        # convenient aliases
        self.source = self.target.source
        self.select = self.target.select

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "FitCurveDialog":
        """Return the open Fit Curve dialog, opening the command when needed."""
        existing = _dialog_window()
        if existing is None:
            existing = cls._wait_window(1.0)
        if existing is None:
            op.focus()
            try:
                op.key("escape")
                op.wait(0.3)
            except Exception:
                pass
            try:
                op.click_text("Curve", exact=True)
                op.wait(0.9)
            except LookupError:
                pass
            # Advanced group's More is the left-most More on the Curve tab.
            source = op.ocr(window=op.target)
            more = [item for item in source
                    if _label_key(item.text) == "more"
                    and item.y < op.target.rect.y + 160
                    and item.x < op.target.rect.x + 700]
            if not more:
                raise RuntimeError("Fit Curve: Curve Advanced More not found")
            button = min(more, key=lambda item: (item.x, item.y))
            op.click(*button.center)
            op.wait(1.0)
            op.move(900, 950)
            op.wait(0.3)
            full = op.ocr(full_screen=True)
            items = [item for item in full
                     if _label_key(item.text) == "fitcurve"
                     and op.target.rect.x + 380 <= item.x <=
                     op.target.rect.x + 700]
            if not items:
                raise LookupError("Fit Curve not found in the Curve Advanced "
                                  "More menu")
            items.sort(key=lambda item: (item.y, item.x))
            op.click(*items[0].center)
            existing = cls._wait_window(max(timeout, 8.0))
        if existing is None:
            raise RuntimeError("Fit Curve dialog did not appear")
        existing.focus()
        op.wait(0.8)
        return cls(op, existing)

    @staticmethod
    def _wait_window(timeout: float) -> "Window | None":
        deadline = _now() + timeout
        while _now() < deadline:
            found = _dialog_window()
            if found is not None:
                return found
            time.sleep(0.3)
        return None

    def exists(self) -> bool:
        return _dialog_window() is not None

    def alert_windows(self) -> list["Window"]:
        """Validation alerts are also titled Fit Curve but are wide boxes."""
        return [win for win in windows()
                if win.process == "ugraf.exe"
                and win.title.strip() == self.TITLE
                and win.rect.width > 420]

    def alert_text(self) -> str | None:
        """Text of the current Fit Curve validation alert, if one is open."""
        alerts = self.alert_windows()
        if alerts:
            return " ".join(line.text for line in self.op.ocr(window=alerts[0]))
        # NX 2606 also shows validation as an inline Alerts notification at
        # the bottom-right of the dialog.
        rect = self.window.rect
        full = self.op.ocr(full_screen=True)
        region = [line for line in full
                  if line.x >= rect.x - 150
                  and line.y >= rect.y + rect.height - 140]
        if any("alert" in _norm(line.text) for line in region):
            region.sort(key=lambda line: (line.y, line.x))
            keys = ("alert", "unable", "closedcurve", "targetcurve",
                    "opencurve", "endconstraints", "createanopen",
                    "removeend")
            texts = [line.text.strip() for line in region
                     if any(key in _norm(line.text).replace("/", "")
                            for key in keys)]
            return " ".join(texts) if texts else " ".join(
                line.text.strip() for line in region)
        return None

    def dismiss_alert(self) -> bool:
        """Click OK on the Fit Curve validation alert, if one is open."""
        alerts = self.alert_windows()
        if not alerts:
            return False
        alerts[0].focus()
        lines = self.op.ocr(window=alerts[0])
        ok = next((line for line in lines
                   if _label_key(line.text) == "ok"), None)
        if ok is not None:
            self.op.click(*ok.center)
        else:
            rect = alerts[0].rect
            self.op.click(rect.x + rect.width // 2,
                          rect.y + rect.height - 30)
        self.op.wait(0.6)
        return True

    def refresh(self) -> None:
        found = _dialog_window()
        if found is None:
            raise LookupError("Fit Curve dialog not found")
        self.window = found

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

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        return _FitMixin.find(self, needle, exact=exact, index=index,
                              contains=contains, lines=lines)

    @staticmethod
    def _row_y(line) -> int:
        return line.y + max(4, line.height // 2)

    def scroll(self, notches: int) -> None:
        """Wheel-scroll the body of the Fit Curve dialog."""
        self.refresh()
        self.window.focus()
        self.op.scroll(notches, at=(self.window.rect.x + 150,
                                    self.window.rect.y + 600))
        self.op.wait(0.4)

    def scroll_to_top(self) -> None:
        self.scroll(20)

    def scroll_to_bottom(self) -> None:
        self.scroll(-20)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self):
        return self.dialog_options.save_favorite()

    def save_favorite_as(self):
        return self.dialog_options.save_favorite_as()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def expand_dialog(self) -> None:
        self.dialog_options.expand()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    # -------------------------------------------------------------- helpers
    def select_object(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.target.select_at(x, y, settle=settle)

    def clear_selection(self) -> None:
        self.target.clear()

    def set_type(self, mode: str) -> None:
        self.type.set_mode(mode)

    def set_source(self, mode: str) -> None:
        self.target.source.set_mode(mode)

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


__all__ = [
    "FIT_CURVE_TITLE",
    "FIT_CURVE_TYPES",
    "FIT_CURVE_SOURCES",
    "FIT_CURVE_METHODS",
    "FIT_CURVE_EXTENSION_MODES",
    "FIT_CURVE_SHOW_SHORTCUTS",
    "FIT_CURVE_GEAR_ITEMS",
    "FitCurveType",
    "FitCurveSource",
    "FitCurveMethod",
    "FitCurveTarget",
    "FitCurveEndConstraints",
    "FitCurvePointConstraints",
    "FitCurveProjection",
    "FitCurveParameterization",
    "FitCurveResults",
    "FitCurveExtensionChoice",
    "FitCurveExtension",
    "FitCurveSettings",
    "FitCurveFitConditions",
    "FitCurveFooter",
    "FitCurveDialogOptions",
    "FitCurveDialog",
]
