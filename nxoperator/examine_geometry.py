"""Objects for the NX 2606 **Examine Geometry** dialog.

Examine Geometry (Analysis ribbon -> Measure group -> More -> Examine
Geometry, or Ctrl+Space command search ``Examine Geometry``) opens a 322 px
wide docked window at the right edge of a 1832x1026 screen.  It checks the
selected objects for tiny / misaligned geometry, invalid body topology,
face smoothness and edge tolerances and reports ``Passed`` / ``No Results``
or a ``Highlight Results`` control for every performed check.

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    eg = op.open_examine_geometry()
    eg.objects.select_at(800, 300)            # viewport face pick -> (1)
    eg.objects.select_part_navigator_row(140, 340)   # or a body row -> (2)
    eg.checks.set_all()                       # all 11 checks
    eg.checks.tiny.set_checked(True)          # or one at a time
    eg.criteria.distance.set(50)              # Check Criteria
    eg.criteria.angle.set(0.5)
    eg.actions.examine()                      # run the checks
    eg.status("Tiny")                         # "Passed" | "No Results" | "Highlight Results"
    eg.highlight_results("Tiny")              # highlight failing topology in red
    eg.checks.clear_all()
    eg.objects.deselect_at(800, 300)          # Shift+click drops a picked object
    eg.dialog_options.reset()                 # clears selection/checks/criteria
    eg.actions.close()

Every action is real UI input (OCR + pointer/keyboard); no NX SDK is used.

Dialog structure (NX 2606):

* **Objects to Examine** - ``Select Object (n)`` row.  Faces/edges pick in
  the viewport (status bar ``Face selected``), solid bodies pick from the
  Part Navigator (status bar ``Solid Body selected``).  Shift+click a picked
  object to drop it from the set; the gear menu ``Reset`` clears the whole
  dialog (selection, checks, criteria, results).  The row turns orange with a
  red ``*`` while armed and green when it holds valid picks.
* **Checks to Perform / Results to Highlight** - ``Set All`` / ``Clear All``
  and, after a run, ``Highlight All`` / ``Unhighlight All``.
* **Object Checks** - Tiny, Misaligned.
* **Body Checks** - Data Structures, Consistency, Face Intersections,
  Sheet Boundaries.
* **Face Checks** - Smoothness, Self-Intersection, Spikes/Cuts.
* **Edge Checks** - Smoothness, Tolerances.
* **Check Criteria** - ``Distance`` (default 0.0100) and ``Angle``
  (default 0.5000).  A non-numeric entry raises the modal **Input
  Validation** window; an empty / out-of-range entry raises the **Alerts**
  popup (``Distance must be greater than or equal to zero.``).
* **Actions** - ``Examine Geometry`` (disabled until an object is selected
  and a check is on) and ``Close``.  There is no OK / Apply; the command
  does not modify the part.
* **Title bar** - gear menu (``Examine Geometry (Less)`` /
  ``Examine Geometry (More)``, ``Dialog Options``, ``Save Favorite``,
  ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``, ``Help F1``),
  Help ``?`` and Close ``X``.  ``Collapse Dialog`` shrinks the window to a
  24 px title strip; double-click the strip to expand it again.
"""
from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimMenu,
    TrimSelection,
    TrimValue,
    _CHECK_MARKS,
    _TrimPart,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "EXAMINE_GEOMETRY_TITLE",
    "EXAMINE_GEOMETRY_GROUPS",
    "EXAMINE_GEOMETRY_CHECKS",
    "EXAMINE_GEOMETRY_CHECK_NAMES",
    "EXAMINE_GEOMETRY_STATUSES",
    "EXAMINE_GEOMETRY_GEAR_ITEMS",
    "EXAMINE_GEOMETRY_HEADERS",
    "EXAMINE_GEOMETRY_DEFAULT_DISTANCE",
    "EXAMINE_GEOMETRY_DEFAULT_ANGLE",
    "EXAMINE_GEOMETRY_SELECT_ROW",
    "ExamineGeometryCheck",
    "ExamineGeometryChecks",
    "ExamineGeometrySelection",
    "ExamineGeometryGroup",
    "ExamineGeometryValue",
    "ExamineGeometryCriteria",
    "ExamineGeometryActions",
    "ExamineGeometryDialogOptions",
    "ExamineGeometryDialog",
]

EXAMINE_GEOMETRY_TITLE = "Examine Geometry"
EXAMINE_GEOMETRY_SELECT_ROW = "Select Object"

#: Check groups as (header, check names) in dialog order.
EXAMINE_GEOMETRY_GROUPS = (
    ("Object Checks / Post Check Status", ("Tiny", "Misaligned")),
    ("Body Checks / Post Check Status",
     ("Data Structures", "Consistency", "Face Intersections", "Sheet Boundaries")),
    ("Face Checks / Post Check Status", ("Smoothness", "Self-Intersection", "Spikes/Cuts")),
    ("Edge Checks / Post Check Status", ("Smoothness", "Tolerances")),
)

#: Every check as (group, name) in dialog order (11 rows).
EXAMINE_GEOMETRY_CHECKS = tuple(
    (header.split(" Checks")[0], name)
    for header, names in EXAMINE_GEOMETRY_GROUPS
    for name in names
)

#: Flat check names in dialog order (``Smoothness`` appears twice).
EXAMINE_GEOMETRY_CHECK_NAMES = tuple(name for _, name in EXAMINE_GEOMETRY_CHECKS)

#: Post Check Status texts (right column).
EXAMINE_GEOMETRY_STATUSES = ("Passed", "No Results", "Highlight Results")

#: Gear menu entries.
EXAMINE_GEOMETRY_GEAR_ITEMS = (
    "Examine Geometry (Less)",
    "Examine Geometry (More)",
    "Dialog Options",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

#: Collapsible section headers, top to bottom.
EXAMINE_GEOMETRY_HEADERS = (
    "Objects to Examine",
    "Checks to Perform / Results to Highlight",
    "Object Checks / Post Check Status",
    "Body Checks / Post Check Status",
    "Face Checks / Post Check Status",
    "Edge Checks / Post Check Status",
    "Check Criteria",
    "Actions",
)

EXAMINE_GEOMETRY_DEFAULT_DISTANCE = 0.01
EXAMINE_GEOMETRY_DEFAULT_ANGLE = 0.5

_STATUS_KEY = {_label_key(s): s for s in EXAMINE_GEOMETRY_STATUSES}
_STATUS_KEY["highlightresults"] = "Highlight Results"


def _plain(text: str) -> str:
    """Strip leading check marks / icons from an OCR label."""
    return "".join(ch for ch in text if ch not in _CHECK_MARKS and ch != "]").strip()


class ExamineGeometryCheck(TrimCheck):
    """One check row (checkbox in the left column + Post Check Status)."""

    def __init__(self, dialog: "ExamineGeometryDialog", label: str, *,
                 occurrence: int = 0) -> None:
        super().__init__(dialog, label, occurrence=occurrence)

    def row(self) -> "OcrLine":
        lines = self.lines()
        matches = [l for l in lines
                   if _label_key(_plain(l.text)) == _label_key(self.label)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Examine Geometry check %r not found" % self.label)
        return matches[self.occurrence]

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        # The square sits immediately left of the label text (16 px box whose
        # centre is ~6 px left of the text's left edge).
        if any(ch in line.text for ch in _CHECK_MARKS):
            x = line.x + 7
        else:
            x = line.x - 6
        rect = self.window.rect
        x = max(rect.x + 5, min(x, rect.x + rect.width - 5))
        return x, self._row_y(line)

    def checked(self) -> bool:
        """True when the square is filled blue (checked)."""
        line = self.line()
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        try:
            full = self.op.screenshot(full_screen=True)
        except Exception:
            return super().checked()
        hits = 0
        for y in range(line.y + 1, line.y + min(max(line.height, 16), 22)):
            for x in range(line.x - 20, line.x + 2):
                try:
                    r, g, b = full.pixel(x - full.rect.x, y - full.rect.y)
                except Exception:
                    continue
                if b > 110 and b > r + 30 and g > 70:
                    hits += 1
        return hits >= 6

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = list(self.lines() if lines is None else lines)
        matches = [l for l in source
                   if _label_key(_plain(l.text)) == _label_key(self.label)]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= self.occurrence:
            raise LookupError("Examine Geometry check %r not found" % self.label)
        return matches[self.occurrence]

    def group(self) -> str:
        """``Object Checks`` / ``Body Checks`` / ``Face Checks`` / ``Edge Checks``."""
        for header, names in EXAMINE_GEOMETRY_GROUPS:
            if self.label not in names:
                continue
            if self.label == "Smoothness":
                return "Face Checks" if self.occurrence == 0 else "Edge Checks"
            return header.split(" Checks")[0] + " Checks"
        return ""


class ExamineGeometryChecks(_TrimPart):
    """All 11 check-row objects plus the Set All / Clear All buttons."""

    def __init__(self, dialog: "ExamineGeometryDialog") -> None:
        super().__init__(dialog)
        self.tiny = ExamineGeometryCheck(dialog, "Tiny")
        self.misaligned = ExamineGeometryCheck(dialog, "Misaligned")
        self.data_structures = ExamineGeometryCheck(dialog, "Data Structures")
        self.consistency = ExamineGeometryCheck(dialog, "Consistency")
        self.face_intersections = ExamineGeometryCheck(dialog, "Face Intersections")
        self.sheet_boundaries = ExamineGeometryCheck(dialog, "Sheet Boundaries")
        self.face_smoothness = ExamineGeometryCheck(dialog, "Smoothness", occurrence=0)
        self.self_intersection = ExamineGeometryCheck(dialog, "Self-Intersection")
        self.spikes_cuts = ExamineGeometryCheck(dialog, "Spikes/Cuts")
        self.edge_smoothness = ExamineGeometryCheck(dialog, "Smoothness", occurrence=1)
        self.tolerances = ExamineGeometryCheck(dialog, "Tolerances")

    def items(self) -> list[ExamineGeometryCheck]:
        return [self.tiny, self.misaligned, self.data_structures, self.consistency,
                self.face_intersections, self.sheet_boundaries, self.face_smoothness,
                self.self_intersection, self.spikes_cuts, self.edge_smoothness,
                self.tolerances]

    def by_name(self, name: str, *, group: str | None = None) -> ExamineGeometryCheck:
        wanted = _label_key(name)
        for check in self.items():
            if _label_key(check.label) != wanted:
                continue
            if group is None or _label_key(group) in _label_key(check.group()):
                return check
        raise ValueError("unknown Examine Geometry check: %r" % name)

    def checked(self) -> dict[str, bool]:
        result: dict[str, bool] = {}
        for check in self.items():
            try:
                state = check.checked()
            except LookupError:
                state = False
            key = check.label
            if key in result:
                key = "%s (%s)" % (check.label, check.group())
            result[key] = state
        return result

    def any_checked(self) -> bool:
        return any(self.checked().values())

    def set_all(self, *, settle: float = 0.4) -> None:
        self._button("Set All", settle=settle)

    def clear_all(self, *, settle: float = 0.4) -> None:
        self._button("Clear All", settle=settle)

    def _button(self, label: str, *, settle: float = 0.4) -> None:
        line = self.find(label, lines=self.lines())
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)


class ExamineGeometrySelection(TrimSelection):
    """The ``Select Object (n)`` row."""

    def __init__(self, dialog: "ExamineGeometryDialog") -> None:
        super().__init__(dialog, EXAMINE_GEOMETRY_SELECT_ROW)

    def deselect_at(self, x: int, y: int, *, settle: float = 0.9) -> int:
        """Shift+click a picked object in the viewport to drop it from the set."""
        self.activate()
        self.op.modified_click(x, y, ("shift",))
        self.op.wait(settle)
        return self.count()

    def select_part_navigator_row(self, x: int, y: int, *,
                                  settle: float = 1.0) -> int:
        """Pick a body by clicking its Part Navigator row while armed."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 0.9))
        return self.count()


class ExamineGeometryGroup(_TrimPart):
    """A collapsible section header (e.g. ``Body Checks / Post Check Status``)."""

    _CHILDREN = {header: names for header, names in EXAMINE_GEOMETRY_GROUPS}
    _CHILDREN.update({
        "Objects to Examine": ("Select Object",),
        "Checks to Perform / Results to Highlight": ("Set All", "Clear All"),
        "Check Criteria": ("Distance", "Angle"),
        "Actions": ("Examine Geometry", "Close"),
    })

    def __init__(self, dialog: "ExamineGeometryDialog", header: str) -> None:
        super().__init__(dialog)
        self.header_label = header
        self._children = self._CHILDREN.get(header, ())

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.header_label, lines=lines)

    def collapsed(self) -> bool:
        lines = self.lines()
        header = self.header(lines=lines)
        keys = {_label_key(name) for name in self._children}
        for item in lines:
            if item is header:
                continue
            if (header.y < item.y <= header.y + 140
                    and any(_label_key(_plain(item.text)) == key
                            or _label_key(_plain(item.text)).startswith(key + "(")
                            for key in keys)
                    and abs(item.x - header.x) < 120):
                return False
        return True

    def toggle(self) -> None:
        line = self.header()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def collapse(self) -> None:
        if not self.collapsed():
            self.toggle()

    def expand(self) -> None:
        if self.collapsed():
            self.toggle()


class ExamineGeometryValue(TrimValue):
    """Check Criteria field (Distance / Angle) that retries after repaint."""

    def value(self):
        for attempt in range(6):
            try:
                return super().value()
            except LookupError:
                if attempt == 5:
                    raise
                self.op.wait(0.4)
                self.dialog.refresh()

    def line(self, *, lines=None):
        if lines is not None:
            return super().line(lines=lines)
        for attempt in range(5):
            try:
                return super().line()
            except LookupError:
                if attempt == 4:
                    raise
                self.op.wait(0.4)
                self.dialog.refresh()

    def set(self, value, *, settle: float = 0.3) -> None:
        self.set_number(self.label, value, contains=False, settle=settle)


class ExamineGeometryCriteria(_TrimPart):
    """The ``Check Criteria`` group: Distance and Angle."""

    def __init__(self, dialog: "ExamineGeometryDialog") -> None:
        super().__init__(dialog)
        self.distance = ExamineGeometryValue(dialog, "Distance")
        self.angle = ExamineGeometryValue(dialog, "Angle")

    def values(self) -> dict[str, float | None]:
        return {"distance": self.distance.value(), "angle": self.angle.value()}

    def reset(self) -> None:
        self.distance.set(EXAMINE_GEOMETRY_DEFAULT_DISTANCE)
        self.angle.set(EXAMINE_GEOMETRY_DEFAULT_ANGLE)


class ExamineGeometryActions(_TrimPart):
    """The ``Actions`` group: the run button and Close."""

    def button(self) -> "OcrLine":
        lines = self.lines()
        candidates = [l for l in lines
                      if _label_key(l.text) == _label_key("Examine Geometry")
                      and l.y > self.window.rect.y + 40]
        if not candidates:
            raise LookupError("Examine Geometry action button not found")
        candidates.sort(key=lambda item: item.y)
        return candidates[-1]

    def examine(self, *, settle: float = 3.0) -> None:
        line = self.button()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def close(self, *, timeout: float = 15.0) -> None:
        line = self.find("Close")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not self.dialog.exists():
                break
            self.op.wait(0.4)


class ExamineGeometryDialogOptions(TrimDialogOptions):
    """Gear menu of the title bar."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        known = {_label_key(name) for name in EXAMINE_GEOMETRY_GEAR_ITEMS}
        known.update({_label_key("Examine Geometry (Less)"),
                      _label_key("Examine Geometry (More)")})
        popup = [item for item in self.op.ocr(full_screen=True)
                 if window.rect.x - 80 <= item.x <= window.rect.x + 260
                 and window.rect.y + 20 <= item.y <= window.rect.y + 400
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Examine Geometry Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)

    def less(self) -> None:
        """Dialog style ``Examine Geometry (Less)``."""
        self._style("(Less)")

    def more(self) -> None:
        """Dialog style ``Examine Geometry (More)``."""
        self._style("(More)")

    def _style(self, suffix: str) -> None:
        menu = self.open_menu()
        try:
            menu.choose("Examine Geometry " + suffix)
        except LookupError:
            # OCR of the popup sometimes clips the leading word
            # ("PGeometry (More)"); fall back to the unique suffix
            # (TrimMenu's contains-match is case-sensitive).
            menu.choose(suffix.strip("()").lower(), exact=False)
        self.op.wait(0.6)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()


class ExamineGeometryDialog:
    """The whole Examine Geometry dialog and its group objects."""

    TITLE = EXAMINE_GEOMETRY_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else self._main_window()
        self.objects = ExamineGeometrySelection(self)
        self.checks = ExamineGeometryChecks(self)
        self.object_checks = ExamineGeometryGroup(self, EXAMINE_GEOMETRY_GROUPS[0][0])
        self.body_checks = ExamineGeometryGroup(self, EXAMINE_GEOMETRY_GROUPS[1][0])
        self.face_checks = ExamineGeometryGroup(self, EXAMINE_GEOMETRY_GROUPS[2][0])
        self.edge_checks = ExamineGeometryGroup(self, EXAMINE_GEOMETRY_GROUPS[3][0])
        self.criteria = ExamineGeometryCriteria(self)
        self.actions = ExamineGeometryActions(self)
        self.dialog_options = ExamineGeometryDialogOptions(self)
        self.options = self.dialog_options

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 45.0) -> "ExamineGeometryDialog":
        existing = cls._existing(op)
        if existing is None:
            op.focus()
            op.invoke_search_command("Examine Geometry")
            deadline = time.time() + max(timeout, 20.0)
            while time.time() < deadline:
                existing = cls._existing(op)
                if existing is not None:
                    break
                op.wait(0.4)
        if existing is None:
            raise RuntimeError("Examine Geometry dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    @classmethod
    def _existing(cls, op: "NXOperator") -> Window | None:
        for w in windows():
            if (w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                    and w.rect.width <= 340 and w.rect.height >= 20):
                return w
        return None

    def _main_window(self) -> Window:
        window = self._existing(self.op)
        if window is None:
            window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)
        return window

    def exists(self) -> bool:
        return self._existing(self.op) is not None

    def refresh(self) -> None:
        window = self._existing(self.op)
        if window is not None:
            self.window = window

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def collapsed(self) -> bool:
        self.refresh()
        return self.window.rect.height < 100

    def close(self) -> None:
        self.actions.close()

    def cancel(self) -> None:
        self.close()

    # ------------------------------------------------------------------ OCR
    def read_lines(self) -> list["OcrLine"]:
        lines = []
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
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = []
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
            raise LookupError("Examine Geometry label %r not found" % needle)
        return matches[index]

    # -------------------------------------------------------------- results
    def check_rows(self) -> list[dict[str, object]]:
        """Per check: group, name, checked flag and Post Check Status text."""
        lines = self.lines()
        status_lines = [l for l in lines
                        if _label_key(_plain(l.text)) in _STATUS_KEY]
        rows: list[dict[str, object]] = []
        seen: dict[str, int] = {}
        for header, names in EXAMINE_GEOMETRY_GROUPS:
            group_short = header.split(" Checks")[0]
            label_lines = [l for l in lines
                           if _label_key(_plain(l.text)) in {_label_key(n) for n in names}]
            label_lines.sort(key=lambda item: (item.y, item.x))
            used: set[int] = set()
            for name in names:
                match = None
                for idx, line in enumerate(label_lines):
                    if idx in used:
                        continue
                    if _label_key(_plain(line.text)) == _label_key(name):
                        match = (idx, line)
                        break
                if match is None:
                    continue
                used.add(match[0])
                idx, label = match
                status = ""
                for st in status_lines:
                    if abs(st.y - label.y) <= 9 and st.x > label.x + 30:
                        status = _STATUS_KEY[_label_key(_plain(st.text))]
                        break
                obj = next((c for c in self.checks.items()
                            if _label_key(c.label) == _label_key(name)
                            and c.group().split(" Checks")[0] == group_short), None)
                try:
                    checked = bool(obj.checked()) if obj is not None else False
                except Exception:
                    checked = any(ch in label.text for ch in _CHECK_MARKS)
                occurrence = seen.get(name, 0)
                seen[name] = occurrence + 1
                rows.append({
                    "group": group_short,
                    "header": header,
                    "name": name,
                    "occurrence": occurrence,
                    "checked": checked,
                    "status": status,
                })
        return rows

    def status(self, name: str, *, group: str | None = None) -> str:
        """Post Check Status text of a check (``""`` when not shown)."""
        wanted = _label_key(name)
        for row in self.check_rows():
            if _label_key(str(row["name"])) != wanted:
                continue
            if group is not None and _label_key(group) not in _label_key(str(row["header"])):
                continue
            return str(row["status"])
        raise ValueError("unknown Examine Geometry check: %r" % name)

    def statuses(self) -> dict[str, str]:
        """All non-empty Post Check Status texts keyed by check name."""
        result: dict[str, str] = {}
        for row in self.check_rows():
            name = str(row["name"])
            if name in result and name == "Smoothness":
                name = "%s %s" % (row["group"], name)
            if row["status"]:
                result[name] = str(row["status"])
        return result

    def highlight_results(self, name: str, *, group: str | None = None,
                          settle: float = 1.2) -> None:
        """Click the ``Highlight Results`` control of a check row."""
        wanted = _label_key(name)
        lines = self.lines()
        for line in lines:
            if _label_key(_plain(line.text)) != "highlightresults":
                continue
            if line.y < 150:
                continue
            # find the check label on the same row
            same = [l for l in lines if abs(l.y - line.y) <= 9 and l is not line
                    and _label_key(_plain(l.text)) == wanted]
            if same:
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(settle)
                return
        raise LookupError("no Highlight Results control for %r" % name)

    def highlight_all(self, *, settle: float = 1.2) -> None:
        line = self.find("Highlight All")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def unhighlight_all(self, *, settle: float = 1.2) -> None:
        line = self.find("Unhighlight All")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    # --------------------------------------------------------------- alerts
    ALERT_TITLES = ("Alert Dialog", "Alerts", "Input Validation")

    def alert_windows(self) -> list[Window]:
        return [w for w in windows()
                if w.process == "ugraf.exe" and w.title.strip() in self.ALERT_TITLES]

    def has_alert(self) -> bool:
        return bool(self.alert_windows())

    def alerts(self) -> list[str]:
        texts: list[str] = []
        for window in self.alert_windows():
            try:
                texts.extend(line.text.strip() for line in self.op.ocr(window=window)
                             if line.text.strip())
            except Exception:
                continue
        return texts

    def dismiss_alert(self) -> bool:
        windows_ = self.alert_windows()
        if not windows_:
            return False
        window = windows_[0]
        try:
            lines = self.op.ocr(window=window)
            ok = next((l for l in lines if _label_key(l.text) == "ok"), None)
            if ok is not None:
                self.op.click(*ok.center)
            else:
                rect = window.rect
                self.op.click(rect.x + rect.width - 12, rect.y + 12)
            self.op.wait(0.8)
        except Exception:
            return False
        return not self.has_alert()

    # ----------------------------------------------------------- context
    def __enter__(self) -> "ExamineGeometryDialog":
        return self

    def __exit__(self, *_exc) -> None:
        if self.exists():
            self.close()
