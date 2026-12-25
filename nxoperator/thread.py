"""Objects for the NX 2606 **Thread** dialog.

The command is opened from Home > Base > More > Thread or from the command
search (Ctrl+Space, ``Thread``).  The module wraps the dialog as objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    thread = op.open_thread()
    thread.face.select_at(1330, 540)          # cylindrical face
    thread.type.set_type("Symbolic")
    thread.input.set_mode("Thread Table")
    thread.standard.set_mode("Metric Coarse")
    thread.size.set_mode("M48 x 5")
    thread.limit.limit.set_mode("Value")
    thread.limit.length.set(10)
    thread.details.method.set_mode("Cut")
    thread.footer.apply()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of an 1832x1026
screen, titled ``Thread``.

* **Type** - ``Symbolic`` and ``Detailed``.
* **Face** - ``Select Cylinder (n)``.
* **Start** - ``Select Start Object (n)``, ``Reverse Direction``.
* **Form** - ``Input`` (``Thread Table`` / ``Manual``), ``Thread Standard``
  (31 standards), ``Cylinder Diameter``, ``Match Thread Size to Cylinder``,
  ``Thread Size``, ``Shaft Diameter``, ``Tap Drill Diameter``; Manual input
  adds ``Major Diameter``, ``Minor Diameter``, ``Pitch`` and ``Angle``.
* **Details** - ``Handedness`` (Right Hand / Left Hand), ``Number of Starts``,
  ``Method`` (Cut / Rolled / Ground / Milled); Manual input adds ``Taper``.
* **Limit** - ``Thread Limit`` (Value / Full / Short of Full) and
  ``Thread Length`` (only for ``Value``).
* **Settings** - ``Hole Size Preference``, ``Shaft Size Preference``,
  ``Extend Start`` (Detailed type only), ``Preview`` and ``Show Result``.
* **Footer** - OK, Apply, Cancel.
* **Title bar** - gear menu (Dialog Options / Save Favorite / Save Favorite
  As... / Collapse Dialog / Reset / Help (F1)), Help and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .block import BlockFavoriteDialog, BlockFold
from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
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
    "THREAD_TITLE",
    "THREAD_TYPES",
    "THREAD_INPUTS",
    "THREAD_STANDARDS",
    "THREAD_HANDS",
    "THREAD_METHODS",
    "THREAD_LIMITS",
    "THREAD_HOLE_PREFERENCES",
    "THREAD_SHAFT_PREFERENCES",
    "THREAD_GEAR_ITEMS",
    "ThreadDialog",
    "ThreadType",
    "ThreadFace",
    "ThreadStart",
    "ThreadInput",
    "ThreadStandard",
    "ThreadSize",
    "ThreadChoice",
    "ThreadValue",
    "ThreadCheck",
    "ThreadFold",
    "ThreadDetails",
    "ThreadLimit",
    "ThreadSettings",
    "ThreadFooter",
    "ThreadDialogOptions",
    "ThreadFavoriteDialog",
    "ThreadHud",
    "ThreadMenu",
]

THREAD_TITLE = "Thread"

#: The Type dropdown values, in NX 2606 order.
THREAD_TYPES = ("Symbolic", "Detailed")

#: The Input dropdown values.
THREAD_INPUTS = ("Thread Table", "Manual")

#: The complete Thread Standard list observed by scrolling the popup.
THREAD_STANDARDS = (
    "Metric Coarse",
    "Metric Fine",
    "Metric Trapezoidal",
    "Metric Lowenherz",
    "Metric Spark Plug",
    "Inch UNC",
    "Inch UNF",
    "Inch UN",
    "Inch NSC",
    "Inch NSF",
    "Inch UNEF",
    "Inch ACME",
    "Inch Stub ACME",
    "Inch Buttress",
    "Inch NPT",
    "Inch NPS",
    "Inch UNJF",
    "Inch UNJC",
    "Inch UNJEF",
    "Inch UNJ",
    "Inch BSP",
    "Inch BSPT",
    "GB193",
    "GJB3.4",
    "GJB3.2",
    "GJB3.3",
    "GB5796",
    "HB243",
    "GB1415",
    "HB247",
    "GJB119.3",
)

#: The Details Handedness values.
THREAD_HANDS = ("Right Hand", "Left Hand")

#: The Details Method values.
THREAD_METHODS = ("Cut", "Rolled", "Ground", "Milled")

#: The Limit Thread Limit values.
THREAD_LIMITS = ("Value", "Full", "Short of Full")

#: The Settings size preferences.
THREAD_HOLE_PREFERENCES = ("Tap Drill Diameter", "Major Diameter")
THREAD_SHAFT_PREFERENCES = ("Major Diameter", "Shaft Diameter")

#: The rows of the title-bar gear menu.
THREAD_GEAR_ITEMS = (
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)


def _docked_thread_window():
    """Return the 322 px docked Thread dialog, never the small message modal.

    NX titles validation modals ``Thread`` as well (for example the
    ``Invalid thread length.`` message); they are narrower than the docked
    dialog, so the width distinguishes them.
    """
    for window in windows():
        if (window.process == "ugraf.exe"
                and window.title.strip() == THREAD_TITLE
                and window.rect.width >= 280):
            return window
    return None


class ThreadMenu(TrimMenu):
    """A popup menu opened from the Thread dialog.

    ``scroll`` moves the popup list and refreshes the visible rows, so items
    below the fold (later Thread Standard entries) can still be chosen.
    """

    def __init__(self, dialog, anchor_y: int, lines: Sequence["OcrLine"],
                 close_point: tuple[int, int], *, known: Sequence[str] = (),
                 x_frac: float = 0.40, y_span: int = 360) -> None:
        super().__init__(dialog, anchor_y, lines, close_point)
        self.known = {_menu_key(name).lower() for name in known if name}
        self.x_frac = x_frac
        self.y_span = y_span

    def refresh(self) -> list[str]:
        rect = self.dialog.window.rect
        full = self.dialog.op.ocr(full_screen=True)
        x0 = rect.x + int(rect.width * self.x_frac)
        y0 = self.anchor_y + 8
        y1 = self.anchor_y + self.y_span
        items = [item for item in full
                 if x0 <= item.x <= rect.x + rect.width + 4
                 and y0 <= item.y <= y1
                 and item.text.strip()
                 and (not self.known
                      or _menu_key(item.text).lower() in self.known)]
        items.sort(key=lambda item: (item.y, item.x))
        self._lines = items
        return self.items

    def scroll(self, notches: int = -6) -> list[str]:
        rect = self.dialog.window.rect
        self.dialog.op.scroll(notches,
                              at=(rect.x + int(rect.width * 0.7),
                                  self.anchor_y + min(self.y_span - 80, 180)))
        self.dialog.op.wait(0.8)
        return self.refresh()

    def choose_scrolling(self, text: str, *, tries: int = 8) -> "OcrLine":
        """Choose ``text`` after scrolling when it is below the fold."""
        try:
            return self.choose(text)
        except LookupError:
            pass
        for notches in (-6, 6):
            for _attempt in range(tries):
                before = [item.y for item in self._lines]
                self.scroll(notches)
                after = [item.y for item in self._lines]
                try:
                    return self.choose(text)
                except LookupError:
                    if before == after:
                        break
        raise LookupError("Thread menu item %r not found after scrolling"
                          % text)


class ThreadType:
    """The Type dropdown at the top of the dialog."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.dialog.read_lines() if lines is None else list(lines)
        known = {_label_key(name) for name in THREAD_TYPES}
        matches = [item for item in source
                   if _label_key(item.text) in known
                   and item.y <= self.dialog.window.rect.y + 70]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            ordered = sorted(source, key=lambda item: (item.y, item.x))
            after_title = [item for item in ordered
                           if item.y > self.dialog.window.rect.y + 24]
            if after_title:
                return after_title[0]
            raise LookupError("Thread type row not found")
        return matches[0]

    def value(self) -> str | None:
        line = self.line()
        canonical = _canonical(line.text, THREAD_TYPES)
        return canonical if canonical is not None else line.text.strip()

    mode = value

    def open_menu(self) -> ThreadMenu:
        line = self.line()
        window = self.dialog.window
        window.focus()
        self.op.click(int(line.x + line.width * 0.85),
                      line.y + max(4, line.height // 2))
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        known = {_menu_key(name).lower() for name in THREAD_TYPES}
        popup = [item for item in full
                 if window.rect.x - 5 <= item.x <= window.rect.x + window.rect.width + 4
                 and line.y + 12 <= item.y <= line.y + 140
                 and _menu_key(item.text).lower() in known]
        if not popup:
            raise LookupError("Thread type menu did not open")
        return ThreadMenu(self.dialog, line.y, popup, line.center,
                          known=THREAD_TYPES, y_span=140)

    def set_type(self, name: str) -> str:
        canonical = _canonical(str(name), THREAD_TYPES)
        if canonical is None:
            raise ValueError("unknown Thread type: %r" % name)
        if _label_key(self.line().text) == _label_key(canonical):
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(1.0)
        self.dialog.refresh()
        return canonical

    set = set_type
    set_mode = set_type


class ThreadFace(TrimSelection):
    """The ``Select Cylinder (n)`` row of the Face group."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        super().__init__(dialog, "Select Cylinder", "SelectCylinder")

    def select_cylinder(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.select_at(x, y, settle=settle)


class ThreadStart:
    """The Start group: Select Start Object and Reverse Direction."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.object = TrimSelection(dialog, "Select Start Object",
                                    "SelectStartObject")
        self.reverse = TrimRowButton(dialog, "Reverse Direction")

    def count(self) -> int:
        return self.object.count()

    def select_at(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.object.select_at(x, y, settle=settle)

    def clear(self) -> None:
        self.object.clear()

    def reverse_direction(self) -> None:
        self.reverse.click()


class ThreadInput(TrimChoice):
    """The Form ``Input`` dropdown (Thread Table / Manual).

    NX renders the ``Input`` label in a font OCR often reads as ``Inpdu`` or
    ``Indut``; the row is therefore located from its value cell.
    """

    def __init__(self, dialog: "ThreadDialog") -> None:
        super().__init__(dialog, "Thread Table", THREAD_INPUTS, y_span=180)

    def _value_line(self, label=None, *, lines=None, numeric=False):  # type: ignore[override]
        source = self.lines() if lines is None else list(lines)
        hits = [item for item in source
                if item.text.strip() in THREAD_INPUTS
                and item.x >= self.window.rect.x + 120]
        hits.sort(key=lambda item: (item.y, item.x))
        if not hits:
            raise LookupError("Thread Input value not found")
        return hits[0]

    def label_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        value = self._value_line(lines=lines)
        source = self.lines() if lines is None else list(lines)
        left = [item for item in source
                if abs(item.y - value.y) <= 12
                and item.x < self.window.rect.x + 90]
        if left:
            return sorted(left, key=lambda item: item.x)[0]
        return value

    def value(self) -> str | None:
        try:
            return self._value_line().text.strip()
        except LookupError:
            return None

    def mode(self) -> str | None:
        raw = self.value()
        if raw is None:
            return None
        return _canonical(raw, THREAD_INPUTS) or raw

    def open_menu(self) -> ThreadMenu:
        value = self._value_line()
        self.window.focus()
        self.op.click(int(value.x + value.width * 0.9),
                      value.y + max(4, value.height // 2))
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.25)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        known = {_menu_key(name).lower() for name in THREAD_INPUTS}
        popup = [item for item in full
                 if rect.x + 120 <= item.x <= rect.x + rect.width + 4
                 and value.y + 8 <= item.y <= value.y + 120
                 and _menu_key(item.text).lower() in known]
        if not popup:
            raise LookupError("Thread Input menu did not open")
        return ThreadMenu(self.dialog, value.y, popup, value.center,
                          known=THREAD_INPUTS, y_span=120)

    def set_mode(self, mode: str) -> str:
        canonical = _canonical(str(mode), THREAD_INPUTS)
        if canonical is None:
            raise ValueError("unknown Thread Input value: %r" % mode)
        if self.mode() == canonical:
            return canonical
        self.open_menu().choose(canonical)
        self.op.wait(1.0)
        return canonical

    set = set_mode


class _ThreadScrollingChoice(TrimChoice):
    """A Thread dropdown whose popup may need scrolling."""

    def open_menu(self) -> ThreadMenu:
        menu = super().open_menu()
        known = self.values or tuple(menu.items)
        return ThreadMenu(self.dialog, menu.anchor_y, menu._lines,
                          menu._close_point, known=known,
                          x_frac=self.x_frac, y_span=self.y_span)

    def set_mode(self, mode: str) -> str:
        name = str(mode).strip()
        if self.values:
            canonical = _canonical(name, self.values)
            if canonical is None:
                raise ValueError("unknown %s value: %r" % (self.label, mode))
            name = canonical
        menu = self.open_menu()
        menu.choose_scrolling(name)
        self.op.wait(0.8)
        return name

    set = set_mode


class ThreadStandard(_ThreadScrollingChoice):
    """The Thread Standard dropdown (31 standards)."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        super().__init__(dialog, "Thread Standard", THREAD_STANDARDS,
                         y_span=380)


class ThreadSize(_ThreadScrollingChoice):
    """The Thread Size dropdown; the valid sizes depend on the face/standard."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        super().__init__(dialog, "Thread Size", None, y_span=380)


class ThreadChoice(_ThreadScrollingChoice):
    """A generic Thread dropdown such as Handedness or Method."""


class ThreadValue(TrimValue):
    """A numeric Thread field such as Thread Length or Pitch."""


class ThreadCheck(TrimCheck):
    """A Thread checkbox; the OCR often merges ``]`` into the label."""

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        if any(ch in line.text for ch in "☑✓√\u221a●"):
            x = line.x + 7
        else:
            x = line.x - 8
        rect = self.window.rect
        x = max(rect.x + 4, min(x, rect.x + rect.width - 4))
        return x, line.y + max(4, line.height // 2)

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in "☑✓√\u221a●"):
            return True
        # Scan only the inside of the box: the box border and any mint focus
        # tint are not a check mark, the teal tick is (as on CylinderCheck).
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
        x0 = max(rect.x + 4, int(line.x) - 13)
        x1 = min(rect.x + rect.width - 1, int(line.x) - 2)
        y0 = max(rect.y, int(line.y) + 4)
        y1 = min(rect.y + rect.height - 1, int(line.y + line.height) - 3)
        hits = 0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if g > r + 40 and g < 200 and b > 100:
                    hits += 1
        return hits >= 2


class ThreadFold(BlockFold):
    """A collapsible Thread group (Details / Settings)."""


class ThreadDetails:
    """The Details group: Handedness, Number of Starts, Method, Taper."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThreadFold(
            dialog, "Details",
            ("Handedness", "Number of Starts", "Method", "Taper"))
        self.handedness = ThreadChoice(dialog, "Handedness", THREAD_HANDS)
        self.starts = ThreadValue(dialog, "Number of Starts")
        self.method = ThreadChoice(dialog, "Method", THREAD_METHODS)
        self.taper = ThreadCheck(dialog, "Taper")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        if not self.fold.expanded():
            self.fold.expand()
            self.op.wait(0.8)

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict[str, object]:
        def safe(getter):
            try:
                return getter()
            except LookupError:
                return None
        return {
            "handedness": safe(self.handedness.value),
            "starts": safe(self.starts.value),
            "method": safe(lambda: self.method.mode()),
            "taper": safe(self.taper.checked),
        }


class ThreadLimit:
    """The Limit group: Thread Limit and Thread Length."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.limit = ThreadChoice(dialog, "Thread Limit", THREAD_LIMITS)
        self.length = ThreadValue(dialog, "Thread Length")

    def mode(self) -> str | None:
        return self.limit.mode()

    def set_mode(self, mode: str) -> str:
        return self.limit.set_mode(mode)

    def values(self) -> dict[str, float | None]:
        try:
            length = self.length.value()
        except LookupError:
            length = None
        return {"length": length}


class ThreadSettings:
    """The Settings group: preferences, Extend Start, Preview, Show Result."""

    def __init__(self, dialog: "ThreadDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.fold = ThreadFold(
            dialog, "Settings",
            ("Hole Size Preference", "Shaft Size Preference", "Extend Start"))
        self.hole_preference = ThreadChoice(
            dialog, "Hole Size Preference", THREAD_HOLE_PREFERENCES)
        self.shaft_preference = ThreadChoice(
            dialog, "Shaft Size Preference", THREAD_SHAFT_PREFERENCES)
        self.extend_start = ThreadCheck(dialog, "Extend Start")
        self.preview = ThreadCheck(dialog, "Preview")
        self.show_result = TrimRowButton(dialog, "Show Result")

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        if not self.fold.expanded():
            self.fold.expand()
            self.op.wait(0.8)

    def collapse(self) -> None:
        self.fold.collapse()

    def values(self) -> dict[str, object]:
        def safe(getter):
            try:
                return getter()
            except LookupError:
                return None
        return {
            "hole_preference": safe(self.hole_preference.value),
            "shaft_preference": safe(self.shaft_preference.value),
            "extend_start": safe(self.extend_start.checked),
            "preview": safe(self.preview.checked),
        }


class ThreadFooter(TrimFooter):
    """Footer: OK, Apply, Cancel."""


class ThreadFavoriteDialog(BlockFavoriteDialog):
    """The ``Save Favorite As`` window opened from the Thread gear menu."""


class ThreadDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> ThreadMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_menu_key(name).lower() for name in THREAD_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavorite", "savefavoriteas",
                      "savefavoriteas..", "collapsedialog", "reset", "help",
                      "help(f1)", "f1"})
        popup = [item for item in full
                 if window.rect.x - 70 <= item.x <= window.rect.x + 250
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and (_menu_key(item.text).lower() in known
                      or _menu_key(item.text).rstrip(".") in
                      {name.rstrip(".") for name in known}
                      or _menu_key(item.text).lower().startswith("help")
                      or _menu_key(item.text).lower() == "f1")]
        if not popup:
            raise LookupError("Thread Dialog Options menu did not open")
        return ThreadMenu(self.dialog, window.rect.y, popup, point,
                          y_span=380)

    def save_favorite_as(self) -> ThreadFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(ThreadFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return ThreadFavoriteDialog(self.dialog, win)


class ThreadHud:
    """The viewport on-screen value HUD shown while Thread Length is active.

    It reads as a single OCR line such as ``Thread Length 10`` just left of the
    docked dialog.
    """

    def __init__(self, dialog: "ThreadDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self) -> "OcrLine":
        full = self.op.ocr(full_screen=True)
        rect = self.dialog.window.rect
        matches = [item for item in full
                   if item.x < rect.x - 20
                   and re.match(r"^Thread\s*Length\b", item.text.strip(),
                                re.IGNORECASE)]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Thread Length HUD is not visible")
        return matches[0]

    def visible(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def current(self) -> str:
        return self.line().text.strip()

    def value(self) -> float | None:
        match = re.search(r"(-?\d+(?:\.\d+)?)", self.current())
        return float(match.group(1)) if match else None

    def set(self, value: float | int | str) -> None:
        line = self.line()
        self.op.double_click(int(line.x + line.width * 0.8),
                             line.y + max(4, line.height // 2))
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(value))
        self.op.chord("enter")
        self.op.wait(0.5)

    def show(self) -> None:
        """Click the Thread Length value field to reveal the HUD."""
        line = self.dialog.find("Thread Length")
        self.op.click(line.x + 180, line.y + max(4, line.height // 2))
        self.op.wait(0.6)


class ThreadDialog:
    """The whole NX Thread dialog and its group objects."""

    TITLE = THREAD_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        if window is None:
            window = _docked_thread_window() or op.find_window(
                self.TITLE, exact=True, timeout=2.0)
        self.window = window
        self.type = ThreadType(self)
        self.face = ThreadFace(self)
        self.start = ThreadStart(self)
        self.input = ThreadInput(self)
        self.standard = ThreadStandard(self)
        self.cylinder_diameter = ThreadValue(self, "Cylinder Diameter")
        self.match = ThreadCheck(self, "Match Thread Size to Cylinder")
        self.size = ThreadSize(self)
        self.shaft_diameter = ThreadValue(self, "Shaft Diameter")
        self.tap_drill_diameter = ThreadValue(self, "Tap Drill Diameter")
        self.major_diameter = ThreadValue(self, "Major Diameter")
        self.minor_diameter = ThreadValue(self, "Minor Diameter")
        self.pitch = ThreadValue(self, "Pitch")
        self.angle = ThreadValue(self, "Angle")
        self.details = ThreadDetails(self)
        self.limit = ThreadLimit(self)
        self.settings = ThreadSettings(self)
        self.footer = ThreadFooter(self)
        self.dialog_options = ThreadDialogOptions(self)
        self.hud = ThreadHud(self)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 12.0) -> "ThreadDialog":
        """Return the open Thread dialog, opening the command if needed."""
        existing = _docked_thread_window()
        if existing is None:
            op.focus()
            try:
                op.search("Thread", select="Thread")
            except Exception:
                op.invoke_search_command("Thread")
            deadline = time.time() + max(timeout, 8.0)
            while time.time() < deadline:
                existing = _docked_thread_window()
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                raise RuntimeError("Thread dialog did not appear")
        existing.focus()
        op.wait(0.5)
        return cls(op, existing)

    def exists(self) -> bool:
        return _docked_thread_window() is not None

    def refresh(self) -> None:
        self.window = _docked_thread_window() or self.op.find_window(
            self.TITLE, exact=True, timeout=3.0)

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

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None):
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_label_key(line.text) == wanted
                       if exact and not contains
                       else wanted in _label_key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("Thread label %r not found" % needle)
        return matches[index]

    def text(self) -> str:
        return " ".join(line.text for line in self.read_lines())

    def capture(self, path: str, *, full_screen: bool = True) -> None:
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

    # -------------------------------------------------------------- helpers
    def select_cylinder(self, x: int, y: int, *, settle: float = 1.2) -> int:
        return self.face.select_at(x, y, settle=settle)

    def reverse_direction(self) -> None:
        self.start.reverse_direction()

    def set_type(self, name: str) -> str:
        return self.type.set_type(name)

    def set_input(self, name: str) -> str:
        return self.input.set_mode(name)

    def set_standard(self, name: str) -> str:
        return self.standard.set_mode(name)

    def set_size(self, name: str) -> str:
        return self.size.set_mode(name)

    def set_length(self, value: float | int | str) -> None:
        self.limit.length.set(value)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()
