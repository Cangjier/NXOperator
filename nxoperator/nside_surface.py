"""Objects for the NX 2606 **N-Sided Surface** dialog.

``op.open_nside_surface()`` returns an :class:`NsideDialog` wrapping the
NX 2606 **N-Sided Surface** command (Ctrl+Space command search ``N-Sided
Surface``; the Modelling ribbon has no N-Sided Surface button in this
version).  Everything is real UI automation: OCR finds labels, the pointer
and keyboard perform the actions.  No NX SDK is imported.

Observed dialog in NX 2606 (1832x1026 screen; a 322 px wide docked dialog at
the right edge titled ``N-Sided Surface``)::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter Modeling")
    ns = op.open_nside_surface()                 # Trimmed mode, Area orientation
    ns.top.set_mode("Triangular")                # Trimmed / Triangular
    ns.outer.select_at(1082, 431)                # closed loop edge / chain
    ns.settings.expand()
    ns.settings.set_trim_to_boundary(True)       # disk trimmed to the loop
    ns.shape.expand()
    ns.shape.continuity.set("G1 (Tangent)")      # G0 / G1 / G2
    ns.footer.ok()                               # commit and close
    ns.footer.apply()                            # commit, keep the dialog
    ns.footer.cancel()

* **Top mode** - ``Trimmed`` (default; full UV-orientation controls) and
  ``Triangular`` (two triangular patches; only Outer Loop, Constraint Faces,
  Shape Control and Settings remain).  ``Show Shortcuts`` in the same popup
  switches the combo to icon buttons.
* **Outer Loop** - ``Select Curve (n)``.  The loop must be closed: a single
  closed edge (a circular hole edge) is accepted; an open chain raises the
  alert notification ``Invalid section string definition.``  The selection
  HUD (viewport top) carries the curve rule combo (``Tangent Curves`` by
  default, also ``Connected Curves`` ...) and its icon buttons.
* **Constraint Faces** (folded) - ``Select Face (n)``.  Picking the cylindrical
  wall of a hole makes the Shape Control ``Continuity`` combo editable and
  defaults it to ``G1 (Tangent)``.
* **UV Orientation** (expanded) - combo ``Area`` (default) / ``Spine`` /
  ``Vector``.  ``Area`` shows the folded ``Interior Curves`` and ``Define
  Rectangle`` groups; ``Spine`` replaces them with a ``Spine`` group holding a
  ``Select Curve (n)`` row; ``Vector`` replaces them with a ``Vector`` group
  holding a ``Specify Vector`` viewport picker (a vector triad appears in the
  viewport while active; the row's icons open the vector quick palette /
  dialog).
* **Interior Curves** (inside Area) - ``Select Curve (n)`` (second curve row;
  clears with the X icon), ``Specify Origin Curve`` (activates a picker, status
  line ``Select curve as origin curve``), ``Add New Set`` (+ icon) and the
  folded ``List`` table (``Interior Curve 1`` ... with up/down arrows).
* **Define Rectangle** (inside Area) - ``Specify Point 1`` / ``Specify Point 2``
  (pick the two diagonal points of the UV rectangle in the viewport; the row
  toggles between Point 1 and Point 2) and ``Reset Rectangle``.
* **Shape Control** (folded) - nested ``Center Control`` (``Center Flat``
  numeric, by default 0, + ``Reset Center Control``) and nested ``Constraint``
  with the ``Continuity`` combo (``G0 (Position)`` / ``G1 (Tangent)`` /
  ``G2 (Curvature)``).
* **Settings** (folded) - in Trimmed mode checkbox ``Trim to Boundary`` (off
  by default; on, the preview is trimmed to the loop, e.g. the square patch
  becomes a disk); in Triangular mode instead the checkbox ``Merge Faces if
  Possible`` (off by default); plus the ``Tolerance`` group with ``G0
  (Position)`` (mm; 0.025 with a picked constraint face, 0.010 before) and
  ``G1 (Tangent)`` (0.500 deg).  Continuity offers only ``G0 (Position)``
  until a constraint face is picked; then G1/G2 appear and G1 is the default.
* **Preview** checkbox (on) + ``Show Result`` magnifier; ``OK`` (with a valid
  loop shows ``OK >``), ``Apply`` and ``Cancel``.
* **Title bar** - gear menu: Dialog Options ``N-Sided Surface (Less)`` /
  ``N-Sided Surface (More)``, ``Hide Collapsed Groups``, ``Save Favorite``,
  ``Save Favorite As...``, ``Collapse Dialog``, ``Reset``, ``Help (F1)``; plus
  ``?`` and ``X``.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .cylinder import CylinderCheck, CylinderMenu
from .trim import (
    TrimCheck,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _canonical,
    _first_number,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "NSIDE_TITLE",
    "NSIDE_TOP_MODES",
    "NSIDE_UV_ORIENTATIONS",
    "NSIDE_CONTINUITIES",
    "NSIDE_GEAR_ITEMS",
    "NSIDE_FAVORITE_TITLE",
    "NsideMenu",
    "NsideCheck",
    "NsideFooter",
    "NsideDialogOptions",
    "NsideTopMode",
    "NsideOuterLoop",
    "NsidePickRow",
    "NsideConstraintFaces",
    "NsideUvOrientation",
    "NsideInteriorCurves",
    "NsideDefineRectangle",
    "NsideShapeControl",
    "NsideSettings",
    "NsideDialog",
    "open_nside_surface",
]

NSIDE_TITLE = "N-Sided Surface"
NSIDE_FAVORITE_TITLE = "Save Favorite As"
NSIDE_TOP_MODES = ("Trimmed", "Triangular")
NSIDE_UV_ORIENTATIONS = ("Area", "Spine", "Vector")
NSIDE_CONTINUITIES = ("G0 (Position)", "G1 (Tangent)", "G2 (Curvature)")
NSIDE_GEAR_ITEMS = (
    "N-Sided Surface (Less)",
    "N-Sided Surface (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)


def _dialog_windows() -> list[Window]:
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == NSIDE_TITLE
            and w.rect.width >= 300]


def _find_dialog_window() -> Window | None:
    found = _dialog_windows()
    return found[0] if found else None


def _alert_windows() -> list[Window]:
    """NX notification popups ("Alert Dialog") active above the viewport."""
    return [w for w in windows()
            if w.process == "ugraf.exe"
            and w.title.strip() == "Alert Dialog"]


def _norm_g(value: str) -> str:
    """Normalise OCR confusions of the continuity labels (GO -> G0)."""
    text = " ".join(str(value).split())
    return re.sub(r"\bGO\b", "G0", text)


def _canonical_g(value: str) -> str | None:
    wanted = _label_key(_norm_g(value))
    for name in NSIDE_CONTINUITIES:
        if _label_key(name) == wanted:
            return name
    # tolerate a bare "G0" / "G1" / "G2" prefix
    for name in NSIDE_CONTINUITIES:
        if _label_key(name).startswith(wanted) and len(wanted) >= 2:
            return name
    return None


def _is_work_in_progress() -> bool:
    return any(w.process == "ugraf.exe" and w.title.strip() == "Work in Progress"
               for w in windows())


def _expanded_until(dialog, predicate, *, tries: int = 3) -> bool:
    """Evaluate a section-expanded predicate with OCR retries."""
    for _attempt in range(max(1, tries)):
        try:
            if predicate(dialog.read_lines()):
                return True
        except LookupError:
            pass
        dialog.op.wait(0.3)
    return False


class NsideMenu(TrimMenu):
    """A popup menu opened from the N-Sided Surface dialog or its HUD."""


class NsideCheck(CylinderCheck):
    """A check box in the N-Sided Surface dialog (teal box + label)."""


class NsideFooter(TrimFooter):
    """Preview / Show Result / OK / Apply / Cancel."""

    def preview_checked(self) -> bool:
        try:
            return NsideCheck(self.dialog, "Preview").checked()
        except LookupError:
            return False

    def set_preview(self, state: bool) -> None:
        NsideCheck(self.dialog, "Preview").set_checked(bool(state))
        self.op.wait(0.9)

    def toggle_preview(self) -> None:
        NsideCheck(self.dialog, "Preview").toggle()
        self.op.wait(0.9)

    def show_result(self, *, settle: float = 2.0) -> None:
        try:
            line = self.find("Show Result")
        except LookupError:
            return
        self.window.focus()
        self.op.click(int(line.center[0] + 25), int(line.center[1]))
        self.op.wait(settle)

    def undo_result(self, *, settle: float = 2.0) -> None:
        line = self.find("Undo Result")
        self.window.focus()
        self.op.click(int(line.center[0] + 25), int(line.center[1]))
        self.op.wait(settle)

    def result_shown(self) -> bool:
        try:
            self.find("Undo Result")
            return True
        except LookupError:
            return False

    def button_text(self, name: str) -> str:
        try:
            return self.find(name, exact=False).text.strip()
        except LookupError:
            return ""

    def ok_enabled(self) -> bool:
        text = self.button_text("OK")
        return text.startswith("OK") and (">" in text or "\u00bb" in text
                                          or "\u203a" in text)

    def ok(self, *, timeout: float = 120.0) -> None:
        line = self.find("OK")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.dialog.exists() is False:
                break
            if _alert_windows():
                break
            self.op.wait(0.25)
        else:
            raise TimeoutError("N-Sided Surface dialog did not close after OK")
        # The command may show a work-in-progress cursor/window while the
        # body is built; wait until it disappears so a following Ctrl+Z or
        # Part Navigator read sees the committed feature.
        deadline = time.time() + timeout
        while time.time() < deadline and _is_work_in_progress():
            self.op.wait(0.3)
        self.op.wait(1.0)

    def apply(self, *, settle: float = 2.5, timeout: float = 120.0) -> None:
        line = self.find("Apply")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        deadline = time.time() + timeout
        while time.time() < deadline and _is_work_in_progress():
            self.op.wait(0.3)
        self.op.wait(0.5)

    def cancel(self, *, settle: float = 1.0, timeout: float = 20.0) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not self.dialog.exists():
                break
            self.op.wait(0.25)
        self.op.wait(settle)


class NsideDialogOptions(TrimDialogOptions):
    """Gear menu: N-Sided Surface (Less / More), favorites, collapse, reset."""

    ITEMS = NSIDE_GEAR_ITEMS

    def open_menu(self) -> TrimMenu:
        known = {_label_key(name) for name in self.ITEMS}
        known.update({"dialogoptions", "savefavorite", "savefavoriteas",
                      "collapsedialog", "reset", "help", "help(f1)",
                      "hidecollapsedgroups", "showcollapsedgroups"})
        for _attempt in range(4):
            self._rebind()
            window = self.dialog.window
            window.focus()
            point = (window.rect.x + 22, window.rect.y + 12)
            self.op.click(*point)
            self.op.wait(0.9)
            self.op.move(900, 950)
            self.op.wait(0.35)
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if window.rect.x - 70 <= item.x <= window.rect.x + 230
                     and window.rect.y + 20 <= item.y <= window.rect.y + 340
                     and (_label_key(item.text) in known
                          or "(less)" in _label_key(item.text)
                          or "(more)" in _label_key(item.text))]
            if popup:
                return NsideMenu(self.dialog, window.rect.y, popup, point)
            try:
                self.op.chord("esc")
            except Exception:
                pass
            self.op.wait(0.6)
        raise LookupError("N-Sided Surface gear menu did not open")

    def style(self) -> str:
        menu = self.open_menu()
        try:
            keys = [_label_key(item) for item in menu.items]
            if any(key.endswith("(more)") for key in keys):
                return "More"
            if any(key.endswith("(less)") for key in keys):
                return "Less"
        finally:
            menu.close()
        return "Less"

    def set_style(self, style: str) -> str:
        name = str(style).strip().lower()
        if name not in ("less", "more"):
            raise ValueError("style must be 'Less' or 'More'")
        menu = self.open_menu()
        label = "N-Sided Surface (%s)" % ("Less" if name == "less" else "More")
        keys = [_label_key(item) for item in menu.items]
        wanted = _label_key(label)
        if wanted in keys:
            menu.choose(label)
            self.op.wait(0.8)
            self.dialog.refresh()
            return "Less" if name == "less" else "More"
        menu.close()
        # Already in the requested style: the menu then shows the other one.
        self.dialog.refresh()
        return "Less" if name == "less" else "More"

    def save_favorite_as(self) -> TrimFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(NSIDE_FAVORITE_TITLE, exact=True, timeout=3.0)
        return TrimFavoriteDialog(self.dialog, win)


class NsideDialog:
    """The whole NX 2606 N-Sided Surface dialog and its group objects."""

    TITLE = NSIDE_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.top = NsideTopMode(self)
        self.outer = NsideOuterLoop(self)
        self.constraint_faces = NsideConstraintFaces(self)
        self.uv = NsideUvOrientation(self)
        self.shape = NsideShapeControl(self)
        self.settings = NsideSettings(self)
        self.footer = NsideFooter(self)  # type: ignore[assignment]
        self.dialog_options = NsideDialogOptions(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 40.0
             ) -> "NsideDialog":
        existing = _find_dialog_window()
        if existing is None:
            op.focus()
            op.wait(0.3)
            op.search(NSIDE_TITLE, settle=1.5, timeout=5.0)
            op.click_search_result("N-sided Surface")
            deadline = time.time() + max(timeout, 10.0)
            stable = 0
            while time.time() < deadline:
                op.wait(0.5)
                if _find_dialog_window() is not None:
                    stable += 1
                    if stable >= 2:
                        break
                else:
                    stable = 0
            existing = _find_dialog_window()
            if existing is None:
                raise RuntimeError("N-Sided Surface dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return _find_dialog_window() is not None

    def refresh(self) -> None:
        found = _find_dialog_window()
        if found is not None:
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
        return " ".join(line.text for line in self.read_lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.read_lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("N-Sided Surface label %r not found" % needle)
        return matches[index]

    def refresh_window(self) -> Window:
        self.refresh()
        return self.window

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _row(line) -> int:
        return int(line.y + max(4, line.height // 2))

    def _choose_item(self, x: int, y: int, names: Sequence[str], *,
                     settle: float = 1.0) -> str:
        """Click a control at (x, y), then pick one of ``names`` from the popup."""
        self.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(0.9)
        rect = self.window.rect
        full = self.op.ocr(full_screen=True)
        for name in names:
            wanted = _label_key(name)
            for item in sorted(full, key=lambda l: (l.y, l.x)):
                if not (rect.x - 80 <= item.x <= rect.x + rect.width + 40):
                    continue
                if not (rect.y - 20 <= item.y <= rect.y + rect.height + 160):
                    continue
                if _label_key(item.text) == wanted:
                    self.op.click(*item.center)
                    self.op.wait(settle)
                    self.refresh()
                    return name
        raise LookupError("popup item not found among %s (dialog=%r)"
                          % (list(names), self.text()[:200]))

    def alerts(self) -> list[str]:
        out: list[str] = []
        for window in _alert_windows():
            try:
                out.append(" ".join(item.text for item in self.op.ocr(window=window)))
            except Exception:
                pass
        return out

    def close_alert(self) -> bool:
        for window in _alert_windows():
            try:
                lines = self.op.ocr(window=window)
                x = next((item for item in lines
                          if item.text.strip().lower() == "x"), None)
                if x is not None:
                    self.op.click(*x.center)
                else:
                    self.op.click(window.rect.x + window.rect.width - 12,
                                  window.rect.y + 12)
                self.op.wait(0.6)
                return True
            except Exception:
                return False
        return False

    # ---------------------------------------------------------- direct ops
    def set_mode(self, mode: str) -> str:
        return self.top.set_mode(mode)

    def select_outer_loop(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.outer.select_at(x, y, settle=settle)

    def expand_all(self) -> None:
        for part in (self.constraint_faces, self.settings):
            try:
                part.expand()
            except Exception:
                pass

    def collapse_all(self) -> None:
        for part in (self.constraint_faces, self.uv.interior,
                     self.uv.rectangle, self.shape, self.settings):
            try:
                part.collapse()
            except Exception:
                pass


class NsideTopMode:
    """The top dropdown: Trimmed / Triangular (+ Show Shortcuts)."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self, *, lines: Sequence["OcrLine"] | None = None):
        source = self.dialog.read_lines() if lines is None else list(lines)
        rect = self.dialog.window.rect
        keys = {_label_key(name) for name in NSIDE_TOP_MODES}
        found = [item for item in source
                 if item.y <= rect.y + 70
                 and (_label_key(item.text) in keys
                      or any(_label_key(item.text).startswith(key[:7])
                             for key in keys if len(key) >= 7))]
        if found:
            return sorted(found, key=lambda item: (item.y, item.x))[0]
        below = sorted([item for item in source if item.y > rect.y + 24],
                       key=lambda item: (item.y, item.x))
        if below:
            return below[0]
        raise LookupError("N-Sided Surface top mode row not found")

    def value(self) -> str | None:
        text = self.line().text
        canonical = _canonical(text, NSIDE_TOP_MODES)
        if canonical is not None:
            return canonical
        for name in NSIDE_TOP_MODES:
            if _label_key(text).startswith(_label_key(name)[:6]):
                return name
        # Icon shortcut layout: read the row region text; Trimmed is the
        # first icon (a square with filleted edges), Triangular the second.
        try:
            rect = self.dialog.window.rect
            region = " ".join(item.text for item in
                              self.op.ocr(region=(rect.x, rect.y + 30, rect.width, 34)))
            for name in NSIDE_TOP_MODES:
                if _label_key(name) in _label_key(region):
                    return name
        except Exception:
            pass
        return None

    mode = value

    def open_menu(self) -> TrimMenu:
        line = self.line()
        self.dialog.window.focus()
        self.op.click(int(line.center[0] + 120), int(line.center[1]))
        self.op.wait(0.8)
        rect = self.dialog.window.rect
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in NSIDE_TOP_MODES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if rect.x - 30 <= item.x <= rect.x + rect.width + 4
                 and line.y - 6 <= item.y <= line.y + 180
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("N-Sided Surface top mode menu did not open")
        return NsideMenu(self.dialog, line.y, popup,
                         (rect.x + 36, rect.y + 12))

    def set_mode(self, name: str) -> str:
        canonical = _canonical(str(name), NSIDE_TOP_MODES)
        if canonical is None:
            raise ValueError("unknown N-Sided Surface mode: %r" % name)
        wanted_key = _label_key(canonical)
        last: Exception | None = None
        for _attempt in range(4):
            try:
                if self.value() == canonical and self.line().text.strip() == canonical:
                    return canonical
                menu = self.open_menu()
                keys = [_label_key(item) for item in menu.items]
                if wanted_key not in keys:
                    menu.close()
                    self.op.chord("esc")
                    self.op.wait(0.6)
                    continue
                menu.choose(canonical)
                self.op.wait(1.0)
                self.dialog.refresh()
                if self.value() == canonical:
                    return canonical
            except Exception as exc:  # OCR may miss the popup rows once; retry
                last = exc
                try:
                    self.op.chord("esc")
                except Exception:
                    pass
                self.op.wait(0.6)
                self.dialog.refresh()
        if last is not None:
            raise last
        raise LookupError("N-Sided Surface mode %r was not selected" % canonical)

    set = set_mode

    def show_shortcuts(self) -> None:
        self.open_menu().choose("Show Shortcuts")
        self.op.wait(0.8)
        self.dialog.refresh()


class NsideOuterLoop:
    """The Outer Loop ``Select Curve (n)`` row (fixed at y = rect.y + 120)."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _row_y(self) -> int:
        return self.dialog.window.rect.y + 120

    def count(self) -> int:
        for _attempt in range(3):
            lines = self.dialog.read_lines()
            compact = [(item, re.sub(r"\s+", " ", item.text.strip()))
                       for item in sorted(lines, key=lambda l: (l.y, l.x))]
            for item, text in compact:
                match = re.search(r"Select\s*Curve\s*\((\d+)\)", text, re.I)
                if match and item.y <= self.dialog.window.rect.y + 145:
                    return int(match.group(1))
            rect = self.dialog.window.rect
            try:
                region = self.op.ocr(region=(rect.x, rect.y + 104, rect.width, 36))
                joined = " ".join(item.text for item in region)
                match = re.search(r"\((\d+)\)", joined)
                if match:
                    return int(match.group(1))
            except Exception:
                pass
            self.op.wait(0.3)
        return 0

    def row(self):
        try:
            lines = self.dialog.read_lines()
            for item in sorted(lines, key=lambda l: (l.y, l.x)):
                if re.search(r"Select\s*Curve\s*\(\d+\)", item.text, re.I) \
                        and item.y <= self.dialog.window.rect.y + 145:
                    return item
        except Exception:
            pass
        rect = self.dialog.window.rect
        return _PseudoLine("Select Curve (%d)" % self.count(),
                           rect.x + 20, rect.y + 112, rect.width - 120, 20)

    def activate(self) -> None:
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + 95, self._row_y())
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        before = self.count()
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(10):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + rect.width - 42, self._row_y())
        self.op.wait(0.6)


class NsidePickRow:
    """A generic ``Select <Object> (n)`` picker row (e.g. Select Face)."""

    def __init__(self, dialog: NsideDialog, label: str) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.label = label

    def _regex(self) -> re.Pattern:
        parts = [re.escape(part) for part in self.label.split()]
        return re.compile(r"\s*".join(parts) + r"\s*\((\d+)\)", re.I)

    def row(self):
        regex = self._regex()
        for item in sorted(self.dialog.read_lines(), key=lambda l: (l.y, l.x)):
            match = regex.search(item.text)
            if match:
                return item
        return None

    def exists(self) -> bool:
        return self.row() is not None

    def count(self) -> int:
        regex = self._regex()
        rows = sorted(self.dialog.read_lines(), key=lambda l: (l.y, l.x))
        for item in rows:
            match = regex.search(item.text)
            if match:
                return int(match.group(1))
        # OCR may split the label and the count across lines
        try:
            text = " ".join(item.text for item in rows)
            match = regex.search(text)
            if match:
                return int(match.group(1))
        except Exception:
            pass
        return 0

    def activate(self) -> None:
        line = self.row()
        if line is None:
            raise LookupError("row not found: " + self.label)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        before = self.count()
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(10):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        line = self.row()
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        if line is not None:
            self.op.click(rect.x + rect.width - 58, int(line.center[1]))
        self.op.wait(0.6)


class NsideConstraintFaces:
    """The folded Constraint Faces group holding ``Select Face (n)``."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.faces = NsidePickRow(dialog, "Select Face")

    def header(self, *, lines=None):
        return self.dialog.find("Constraint Faces", lines=lines)

    def expanded(self) -> bool:
        def check(lines):
            header = self.header(lines=lines)
            return any(item.y > header.y and item.y <= header.y + 70
                       and re.search(r"Select\s*Face\s*\(\d+\)", item.text, re.I)
                       for item in lines)
        return _expanded_until(self.dialog, check)

    def expand(self) -> None:
        if not self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def count(self) -> int:
        return self.faces.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        self.expand()
        return self.faces.select_at(x, y, settle=settle)

    def clear(self) -> None:
        self.faces.clear()

    def values(self) -> dict[str, int]:
        return {"faces": self.count()}


class NsideInteriorCurves:
    """The Interior Curves group inside UV Orientation = Area."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def header(self, *, lines=None):
        return self.dialog.find("Interior Curves", lines=lines)

    def expanded(self) -> bool:
        def check(lines):
            header = self.header(lines=lines)
            return any(item.y > header.y and item.y <= header.y + 70
                       and ("Origin Curve" in item.text or "New Set" in item.text
                            or re.search(r"Select\s*Curve\s*\(\d+\)", item.text, re.I))
                       for item in lines)
        return _expanded_until(self.dialog, check)

    def expand(self) -> None:
        if not self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def _row_y(self) -> int:
        return int(self.header().y) + 34

    def row(self):
        try:
            header = self.header()
            rows = [item for item in sorted(self.dialog.read_lines(),
                                            key=lambda l: (l.y, l.x))
                    if item.y > header.y and item.y <= header.y + 70
                    and re.search(r"Select\s*Curve\s*\(\d+\)", item.text, re.I)]
            if rows:
                return rows[0]
        except Exception:
            pass
        rect = self.dialog.window.rect
        self.dialog.refresh()
        header = self.header()
        return _PseudoLine("Select Curve (%d)" % self.count(header),
                           rect.x + 30, int(header.y) + 24, rect.width - 130, 20)

    def count(self, header=None) -> int:
        try:
            header = header or self.header()
            for item in sorted(self.dialog.read_lines(), key=lambda l: (l.y, l.x)):
                if item.y > header.y and item.y <= header.y + 70:
                    match = re.search(r"Select\s*Curve\s*\((\d+)\)", item.text, re.I)
                    if match:
                        return int(match.group(1))
            rect = self.dialog.window.rect
            region = self.op.ocr(region=(rect.x, int(header.y) + 18, rect.width, 34))
            joined = " ".join(item.text for item in region)
            match = re.search(r"\((\d+)\)", joined)
            if match:
                return int(match.group(1))
        except Exception:
            pass
        return 0

    def activate(self) -> None:
        line = self.row()
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.7)

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        self.expand()
        before = self.count()
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(10):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        line = self.row()
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + rect.width - 58, int(line.center[1]))
        self.op.wait(0.6)

    def specify_origin_curve(self, x: int | None = None, y: int | None = None,
                             *, settle: float = 1.0) -> None:
        self.expand()
        line = self.dialog.find("Origin Curve", contains=True)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)
        if x is not None and y is not None:
            self.op.click(int(x), int(y))
            self.op.wait(settle)

    def add_new_set(self) -> None:
        self.expand()
        for item in self.dialog.read_lines():
            key = _label_key(item.text)
            if "newset" in key or key.startswith("addnew"):
                self.dialog.window.focus()
                self.op.click(*item.center)
                self.op.wait(1.2)
                return
        # OCR of the row is often garbled ("Ad w e"); it sits one row (30 px)
        # below "Specify Origin Curve".
        origin = self.dialog.find("Origin Curve", contains=True)
        self.dialog.window.focus()
        self.op.click(self.dialog.window.rect.x + 100, int(origin.y) + 30)
        self.op.wait(1.2)

    def toggle_list(self) -> None:
        line = self.dialog.find("List")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(1.0)

    list = toggle_list

    def list_visible(self) -> bool:
        try:
            self.dialog.refresh()
            lines = self.dialog.read_lines()
            header = self.header(lines=lines)
            return any(item.y > header.y and "Interior Curve" in item.text
                       for item in lines)
        except Exception:
            return False

    def list_rows(self) -> list[str]:
        if not self.list_visible():
            return []
        out: list[str] = []
        try:
            header = self.header()
            lines = self.dialog.read_lines()
            head_row = next((item.y for item in lines
                             if item.y > header.y and "Interior Curve" in item.text),
                            None)
            if head_row is not None:
                for item in sorted(lines, key=lambda l: (l.y, l.x)):
                    if item.y > head_row and item.y <= head_row + 120 \
                            and item.text.strip().startswith("Interior Curve"):
                        out.append(item.text.strip())
        except Exception:
            pass
        return out

    def values(self) -> dict[str, object]:
        return {"curves": self.count(), "list": self.list_rows()}


class NsideDefineRectangle:
    """Define Rectangle (Area): Specify Point 1/2 + Reset Rectangle."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op

    def header(self, *, lines=None):
        """``Define Rectangle`` is often OCR-split as ``Define Rectangl`` + ``le``."""
        last: Exception | None = None
        for _attempt in range(4):
            try:
                source = self.dialog.read_lines() if lines is None else list(lines)
            except Exception as exc:
                last = exc
                self.op.wait(0.3)
                continue
            for item in sorted(source, key=lambda l: (l.y, l.x)):
                key = _label_key(item.text)
                if key.startswith("definerectangl") or "definerectangle" in key:
                    return item
            self.op.wait(0.3)
        if last is not None:
            raise last
        raise LookupError("Define Rectangle")

    def expanded(self) -> bool:
        def check(lines):
            header = self.header(lines=lines)
            return any(item.y > header.y and item.y <= header.y + 80
                       and "Specify Point" in item.text for item in lines)
        return _expanded_until(self.dialog, check)

    def expand(self) -> None:
        if not self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def collapse(self) -> None:
        if self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def point_row(self):
        header = self.header()
        for item in sorted(self.dialog.read_lines(), key=lambda l: (l.y, l.x)):
            if item.y > header.y and item.y <= header.y + 80 \
                    and "Specify Point" in item.text:
                return item
        return None

    def point_state(self) -> str | None:
        for _attempt in range(8):
            try:
                self.dialog.refresh()
                line = self.point_row()
            except LookupError:
                self.op.wait(0.4)
                continue
            if line is not None:
                return line.text.strip()
            try:
                self.expand()
            except LookupError:
                pass
            self.op.wait(0.4)
        return None

    def specify_point(self, x: int, y: int, *, settle: float = 1.2) -> str | None:
        self.expand()
        line = self.point_row()
        if line is None:
            raise LookupError("Define Rectangle: Specify Point row not found")
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        self.op.wait(0.8)
        return self.point_state()

    def reset(self) -> None:
        self.expand()
        line = self.dialog.find("Reset Rectangle", contains=True)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    def values(self) -> dict[str, object]:
        return {"point": self.point_state()}


class _ContinuityCombo:
    """The Continuity dropdown label/value pair."""

    def __init__(self, owner) -> None:
        self.owner = owner
        self.dialog = owner.dialog
        self.op = owner.op

    def label(self):
        return self.dialog.find("Continuity")

    def value_line(self):
        lines = self.dialog.read_lines()
        label = self.dialog.find("Continuity", lines=lines)
        candidates = [item for item in lines
                      if abs(item.center[1] - label.center[1]) < 14
                      and item.x > label.x + 40
                      and re.match(r"\s*G[O0-2]", item.text.strip())]
        if not candidates:
            raise LookupError("Continuity value not found")
        return sorted(candidates, key=lambda l: l.x)[0]

    def value(self) -> str | None:
        try:
            line = self.value_line()
        except LookupError:
            return None
        canonical = _canonical_g(line.text)
        return canonical if canonical is not None else _norm_g(line.text)

    mode = value

    def set(self, name: str) -> str:
        canonical = _canonical_g(str(name))
        if canonical is None:
            raise ValueError("unknown Continuity value: %r" % name)
        if self.value() != canonical:
            line = self.value_line()
            rect = self.dialog.window.rect
            self.dialog.window.focus()
            self.op.click(rect.x + 292, int(line.center[1]))
            self.op.wait(0.9)
            full = self.op.ocr(full_screen=True)
            wanted = _label_key(canonical)
            item = next((it for it in sorted(full, key=lambda l: (l.y, l.x))
                         if rect.x - 10 <= it.x <= rect.x + rect.width + 10
                         and line.y - 20 <= it.y <= line.y + 160
                         and _label_key(_norm_g(it.text)) == wanted), None)
            if item is None:
                raise LookupError("Continuity item %r not found" % canonical)
            self.op.click(*item.center)
            self.op.wait(0.9)
            self.dialog.refresh()
        return canonical

    set_mode = set


class NsideShapeControl:
    """Shape Control: Center Control and Constraint/Continuity."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.continuity = _ContinuityCombo(self)

    def header(self, *, lines=None):
        return self.dialog.find("Shape Control", lines=lines)

    def expanded(self) -> bool:
        def check(lines):
            header = self.header(lines=lines)
            return any(item.y > header.y and item.y <= header.y + 130
                       and ("Center Control" in item.text or "Continuity" in item.text
                            or "Center Flat" in item.text)
                       for item in lines)
        return _expanded_until(self.dialog, check)

    def expand(self) -> None:
        if not self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)
            self.dialog.refresh()

    def collapse(self) -> None:
        if self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    # ------------------------------------------------------- Center Control
    def center_header(self, *, lines=None):
        return self.dialog.find("Center Control", lines=lines)

    def center_expanded(self) -> bool:
        def check(lines):
            header = self.center_header(lines=lines)
            return any(item.y > header.y and item.y <= header.y + 80
                       and "Center Flat" in item.text for item in lines)
        return _expanded_until(self.dialog, check)

    def expand_center(self) -> None:
        if not self.center_expanded():
            self.dialog.window.focus()
            self.op.click(*self.center_header().center)
            self.op.wait(0.8)
            self.dialog.refresh()

    def collapse_center(self) -> None:
        if self.center_expanded():
            self.dialog.window.focus()
            self.op.click(*self.center_header().center)
            self.op.wait(0.7)

    def _center_value_line(self):
        lines = self.dialog.read_lines()
        label = self.dialog.find("Center Flat", lines=lines)
        cand = [item for item in lines
                if abs(item.center[1] - label.center[1]) < 14
                and item.x > label.x + 60
                and _first_number(item.text) is not None]
        return sorted(cand, key=lambda l: l.x)[0] if cand else None

    def center_value(self) -> float | None:
        try:
            line = self._center_value_line()
        except LookupError:
            return None
        return _first_number(line.text) if line is not None else None

    center_flat = center_value

    def set_center_value(self, value: float | int | str) -> None:
        self.expand()
        self.expand_center()
        line = self._center_value_line()
        if line is None:
            raise LookupError("Center Flat value not found")
        self.dialog.window.focus()
        self.op.double_click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.06)
        self.op.type_text(str(value))
        self.op.wait(0.15)
        self.op.chord("enter")
        self.op.wait(0.8)

    def reset_center(self) -> None:
        line = self.dialog.find("Reset Center Control", contains=True)
        self.dialog.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.9)

    # ---------------------------------------------------------- tolerances
    def _g_value(self, prefix: str) -> float | None:
        lines = self.dialog.read_lines()
        label = None
        for item in sorted(lines, key=lambda l: (l.y, l.x)):
            if _norm_g(item.text).strip().startswith(prefix):
                label = item
                break
        if label is None:
            return None
        for item in sorted(lines, key=lambda l: (l.y, l.x)):
            if abs(item.center[1] - label.center[1]) < 12 \
                    and item.x > label.x + 60 \
                    and _first_number(item.text) is not None:
                return _first_number(item.text)
        return None

    def g0_tolerance(self) -> float | None:
        return self._g_value("G0")

    def g1_tolerance(self) -> float | None:
        return self._g_value("G1")

    def values(self) -> dict[str, object]:
        out: dict[str, object] = {}
        if self.expanded():
            out["continuity"] = self.continuity.value()
            if self.center_expanded():
                out["center"] = self.center_value()
            out["g0_tolerance"] = self.g0_tolerance()
            out["g1_tolerance"] = self.g1_tolerance()
        return out


class NsideSettings:
    """The folded Settings group: Trim to Boundary + Tolerance."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self._trim = TrimCheck(dialog, "Trim to Boundary")

    def header(self, *, lines=None):
        return self.dialog.find("Settings", lines=lines)

    def expanded(self) -> bool:
        def check(lines):
            header = self.header(lines=lines)
            return any(item.y > header.y and item.y <= header.y + 100
                       and ("Trim to Boundary" in item.text or "Tolerance" in item.text
                            or "Merge Faces" in item.text)
                       for item in lines)
        return _expanded_until(self.dialog, check)

    def expand(self) -> None:
        if not self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)
            self.dialog.refresh()

    def collapse(self) -> None:
        if self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def merge_faces_checked(self) -> bool:
        """Triangular mode's Settings group offers ``Merge Faces if Possible``."""
        try:
            return NsideCheck(self.dialog, "Merge Faces if Possible").checked()
        except LookupError:
            return False

    def set_merge_faces(self, state: bool) -> None:
        self.expand()
        NsideCheck(self.dialog, "Merge Faces if Possible").set_checked(bool(state))
        self.op.wait(1.0)

    def toggle_merge_faces(self) -> None:
        self.expand()
        NsideCheck(self.dialog, "Merge Faces if Possible").toggle()
        self.op.wait(1.0)

    def trim_to_boundary_checked(self) -> bool:
        try:
            return NsideCheck(self.dialog, "Trim to Boundary").checked()
        except LookupError:
            return False

    def set_trim_to_boundary(self, state: bool) -> None:
        self.expand()
        NsideCheck(self.dialog, "Trim to Boundary").set_checked(bool(state))
        self.op.wait(1.0)

    def toggle_trim_to_boundary(self) -> None:
        self.expand()
        NsideCheck(self.dialog, "Trim to Boundary").toggle()
        self.op.wait(1.0)

    def _value_field(self, prefix: str):
        lines = self.dialog.read_lines()
        label = None
        for item in sorted(lines, key=lambda l: (l.y, l.x)):
            if _norm_g(item.text).strip().startswith(prefix):
                label = item
                break
        if label is None:
            raise LookupError("tolerance label not found: " + prefix)
        cand = [item for item in lines
                if abs(item.center[1] - label.center[1]) < 12
                and item.x > label.x + 60
                and _first_number(item.text) is not None]
        if not cand:
            raise LookupError("tolerance value not found: " + prefix)
        return sorted(cand, key=lambda l: l.x)[0]

    def g0_tolerance(self) -> float | None:
        try:
            return _first_number(self._value_field("G0").text)
        except LookupError:
            return None

    def g1_tolerance(self) -> float | None:
        try:
            return _first_number(self._value_field("G1").text)
        except LookupError:
            return None

    def set_g0_tolerance(self, value: float | int | str) -> None:
        self.expand()
        line = self._value_field("G0")
        self.dialog.window.focus()
        self.op.double_click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.06)
        self.op.type_text(str(value))
        self.op.wait(0.15)
        self.op.chord("enter")
        self.op.wait(0.6)

    def set_g1_tolerance(self, value: float | int | str) -> None:
        self.expand()
        line = self._value_field("G1")
        self.dialog.window.focus()
        self.op.double_click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.06)
        self.op.type_text(str(value))
        self.op.wait(0.15)
        self.op.chord("enter")
        self.op.wait(0.6)

    def values(self) -> dict[str, object]:
        out: dict[str, object] = {}
        if self.expanded():
            lines = self.dialog.read_lines()
            if any("Trim to Boundary" in item.text for item in lines):
                out["trim_to_boundary"] = self.trim_to_boundary_checked()
            if any("Merge Faces" in item.text for item in lines):
                out["merge_faces"] = self.merge_faces_checked()
            out["g0_tolerance"] = self.g0_tolerance()
            out["g1_tolerance"] = self.g1_tolerance()
        return out


class NsideUvOrientation:
    """UV Orientation (Area / Spine / Vector) plus Interior Curves / Define Rectangle."""

    def __init__(self, dialog: NsideDialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.interior = NsideInteriorCurves(dialog)
        self.rectangle = NsideDefineRectangle(dialog)

    def header(self, *, lines=None):
        source = self.dialog.read_lines() if lines is None else list(lines)
        hits = [item for item in sorted(source, key=lambda l: (l.y, l.x))
                if _label_key(item.text) == _label_key("UV Orientation")]
        if not hits:
            raise LookupError("UV Orientation header not found")
        return hits[0]

    def expanded(self) -> bool:
        def check(lines):
            header = self.header(lines=lines)
            return any(item.y > header.y and item.y <= header.y + 130
                       and (item.text.strip() in NSIDE_UV_ORIENTATIONS
                            or "Interior Curves" in item.text
                            or "Define Rectangle" in item.text)
                       for item in lines)
        return _expanded_until(self.dialog, check)

    def expand(self) -> None:
        if not self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)
            self.dialog.refresh()

    def collapse(self) -> None:
        if self.expanded():
            self.dialog.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def value_line(self):
        lines = self.dialog.read_lines()
        header = self.header(lines=lines)
        cand = [item for item in lines
                if item.y > header.y and item.y <= header.y + 80
                and item.text.strip() in NSIDE_UV_ORIENTATIONS]
        if not cand:
            raise LookupError("UV Orientation value not found")
        return sorted(cand, key=lambda l: l.x)[-1]

    def orientation(self) -> str | None:
        try:
            return self.value_line().text.strip()
        except LookupError:
            return None

    mode = orientation

    def set_orientation(self, name: str) -> str:
        canonical = _canonical(str(name), NSIDE_UV_ORIENTATIONS)
        if canonical is None:
            raise ValueError("unknown UV Orientation: %r" % name)
        if self.orientation() != canonical:
            line = self.value_line()
            rect = self.dialog.window.rect
            picked = self.dialog._choose_item(rect.x + 292, int(line.center[1]),
                                              (canonical,), settle=1.0)
            self.op.wait(0.3)
            if picked != canonical:
                raise LookupError("UV Orientation %r not selected (got %r)"
                                  % (canonical, picked))
        return canonical

    set = set_orientation

    # ------------------------------------------------------- Spine / Vector
    def spine_row(self):
        lines = self.dialog.read_lines()
        header = self.header(lines=lines)
        for item in sorted(lines, key=lambda l: (l.y, l.x)):
            if item.y > header.y and item.y <= header.y + 130 \
                    and re.search(r"Select\s*Curve\s*\(\d+\)", item.text, re.I):
                return item
        return None

    def spine_count(self) -> int:
        try:
            line = self.spine_row()
            if line is not None:
                match = re.search(r"\((\d+)\)", line.text)
                return int(match.group(1)) if match else 0
        except LookupError:
            pass
        return 0

    def select_spine(self, x: int, y: int, *, settle: float = 1.2) -> int:
        self.expand()
        before = self.spine_count()
        row = self.spine_row()
        if row is None:
            raise LookupError("Spine Select Curve row not found")
        self.dialog.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.7)
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        return self.spine_count() if self.spine_count() else before

    def vector_row(self):
        try:
            return self.dialog.find("Specify Vector", contains=True)
        except LookupError:
            return None

    def activate_vector(self) -> None:
        self.expand()
        row = self.vector_row()
        if row is None:
            raise LookupError("Specify Vector row not found")
        self.dialog.window.focus()
        self.op.click(*row.center)
        self.op.wait(0.9)

    def clear_vector(self) -> None:
        row = self.vector_row()
        if row is None:
            return
        rect = self.dialog.window.rect
        self.dialog.window.focus()
        self.op.click(rect.x + rect.width - 58, int(row.center[1]))
        self.op.wait(0.7)

    def values(self) -> dict[str, object]:
        out: dict[str, object] = {"orientation": self.orientation()}
        if out["orientation"] == "Area":
            try:
                out["interior_curves"] = self.interior.count()
                out["interior_list"] = self.interior.list_visible()
            except Exception:
                out["interior_curves"] = None
            try:
                out["rectangle"] = self.rectangle.point_state()
            except Exception:
                out["rectangle"] = None
        elif out["orientation"] == "Spine":
            try:
                out["spine_curves"] = self.spine_count()
            except Exception:
                out["spine_curves"] = None
        elif out["orientation"] == "Vector":
            try:
                out["vector_row"] = self.vector_row() is not None
            except Exception:
                out["vector_row"] = None
        return out


class _PseudoLine:
    """A minimal OcrLine-compatible placeholder from calibrated coordinates."""

    def __init__(self, text: str, x: int, y: int, width: int, height: int) -> None:
        self.text = text
        self.x = int(x)
        self.y = int(y)
        self.width = int(width)
        self.height = int(height)

    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)


def open_nside_surface(op: "NXOperator", *, timeout: float = 40.0) -> NsideDialog:
    """Open (or reuse) the NX 2606 N-Sided Surface dialog."""
    return NsideDialog.open(op, timeout=timeout)
