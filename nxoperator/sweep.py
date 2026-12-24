"""Objects for the NX 2606 **Sweep Along Guide** dialog.

The command is opened from Surface > Construct > Swept, or from the command
search (Ctrl+Space, ``Sweep along Guide``).  The module wraps the dialog as
objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    sweep = op.open_sweep_along_guide()
    sweep.select_section(932, 545)         # pick the section curve, MB2 advances
    sweep.select_guide(1056, 460)          # pick the guide curve, preview appears
    sweep.offsets.set_first(0)
    sweep.offsets.set_second(0)
    sweep.boolean.set_mode("None")         # None / Unite / Subtract / Intersect
    sweep.settings.expand()
    sweep.settings.set_body_type("Solid")  # Solid / Sheet
    sweep.settings.set_chaining_tolerance(0.009)
    sweep.settings.set_distance_tolerance(0.010)
    sweep.preview.set_checked(True)
    sweep.footer.show_result()
    sweep.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Sweep Along Guide``.

* **Section** - ``Select Curve (n)`` chain selection; the viewport HUD offers
  the ``Infer Curves`` rule and its ``...`` options.
* **Guide** - ``Select Curve (n)`` guide chain selection.
* **Offsets** - ``First Offset`` and ``Second Offset`` (mm).
* **Boolean** - ``None`` / ``Unite`` / ``Subtract`` / ``Intersect`` plus, for
  the three boolean modes, a ``Select Body (n)`` target row.
* **Settings** - ``Body Type`` (``Solid`` / ``Sheet``), ``Chaining
  Tolerance``, ``Distance Tolerance``.
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu (Sweep Along Guide (Less) / (More), Hide/Show
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset, Help (F1)), Reset, Help and Close.

The Section pick needs the middle mouse button (MB2) to advance to the Guide
row, but MB2 is also NX's OK gesture: pressing it after a valid Section and
Guide completes the feature and closes the dialog.  ``select_section()`` sends
MB2; ``select_guide()`` does not, so the preview stays open for inspection.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
    _menu_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "SWEEP_BOOLEANS",
    "SWEEP_BODY_TYPES",
    "SWEEP_GEAR_ITEMS",
    "SWEEP_STYLES",
    "SweepDialog",
    "SweepSelection",
    "SweepOffsets",
    "SweepBoolean",
    "SweepSettings",
    "SweepFooter",
    "SweepMenu",
    "SweepDialogOptions",
    "SweepFavoriteDialog",
    "SweepCheck",
    "SweepHud",
]

#: The items of the Boolean dropdown (and its icon-less text values).
SWEEP_BOOLEANS = ("None", "Unite", "Subtract", "Intersect")

#: The items of the Settings > Body Type dropdown.
SWEEP_BODY_TYPES = ("Solid", "Sheet")

#: The items of the title-bar gear menu, in NX 2606 order.
SWEEP_GEAR_ITEMS = (
    "Sweep Along Guide (Less)",
    "Sweep Along Guide (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

SWEEP_STYLES = ("Less", "More")


class SweepMenu(TrimMenu):
    """A popup menu opened from the Sweep Along Guide dialog."""


class SweepSelection(_TrimPart):
    """A ``Select Curve (n)`` row under the Section or Guide group header."""

    def __init__(self, dialog: "SweepDialog", group: str, *,
                 kind: str = "Curve") -> None:
        super().__init__(dialog)
        self.group = group
        self.kind = kind

    def _header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        return self.find(self.group, lines=source)

    def _band(self, *, lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        header = self.find(self.group, lines=source)
        headers = {"offsets", "boolean", "settings", "guide", "section"}
        headers.discard(_label_key(self.group))
        later = [item.y for item in source
                 if item.y > header.y and _label_key(item.text) in headers
                 and item.y <= header.y + 150]
        bottom = min(later) if later else header.y + 150
        return sorted([item for item in source
                       if header.y < item.y < bottom
                       and self.window.rect.x - 5 <= item.x
                       <= self.window.rect.x + self.window.rect.width],
                      key=lambda item: (item.y, item.x))

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        for item in self._band(lines=lines):
            if "Select" in item.text and self.kind in item.text:
                return item
        raise LookupError("Sweep Along Guide %s selection row not found"
                          % self.group)

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        import re

        band = self._band()
        compact = "".join(item.text for item in band if item.text.strip())
        match = re.search(r"\((\d+)\)", compact)
        return int(match.group(1)) if match else 0

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def accept_pick(self) -> None:
        """Middle-click the viewport to accept the current chain pick.

        In NX 2606 the middle mouse button is also the command's OK gesture:
        pressing it while the command is incomplete (no guide yet) only
        advances to the Guide row, but pressing it after a valid Section and
        Guide completes the feature and closes the dialog.  Call this only
        to advance from the Section row; see :meth:`SweepDialog.select_guide`
        for the guide pick, which needs no accept.
        """
        self.window.focus()
        self.op.click(800, 720, button="middle")
        self.op.wait(0.9)

    def select_at(self, x: int, y: int, *, settle: float = 1.0,
                  accept: bool = False) -> int:
        """Pick a curve chain at screen ``(x, y)``.

        ``accept`` presses the middle mouse button afterwards; use it for the
        Section row so NX advances to the Guide row.  Leave it off for the
        Guide row: the click itself produces the preview and pressing the
        middle button there would complete the command.
        """
        before = self.count()
        self.activate()
        self.op.click(int(x), int(y))
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        if accept:
            self.accept_pick()
            value = self.count()
        return value

    def clear(self) -> None:
        lines = self.lines()
        line = self.row(lines=lines)
        clears = [item for item in self._same_row(line, lines=lines)
                  if item.text.strip() in ("X", "x", "×", "✕", "✖")]
        self.window.focus()
        if clears:
            self.op.click(*clears[0].center)
        elif line.text.strip().startswith(("X ", "× ", "✕ ")):
            self.op.click(line.x + 3, self._row_y(line))
        else:
            self.op.click(self.window.rect.x + 18, self._row_y(line))
        self.op.wait(0.6)

    def hud_filter(self) -> str | None:
        """Return the viewport selection-rule label (for example ``Infer Curves``)."""
        full = self.op.ocr(full_screen=True)
        known = ("Infer Curves", "Tangent Curves", "Single Curve", "Curve Chain",
                 "Connected Curves", "Infer Curve", "Tangent")
        for item in full:
            if item.y < 300 and item.x < self.window.rect.x - 100:
                for name in known:
                    if _label_key(item.text) == _label_key(name):
                        return name
        return None


class SweepOffsets(_TrimPart):
    """First Offset and Second Offset (mm)."""

    def __init__(self, dialog: "SweepDialog") -> None:
        super().__init__(dialog)
        self.first = TrimValue(dialog, "First Offset")
        self.second = TrimValue(dialog, "Second Offset")

    def first_offset(self) -> float | None:
        return self.first.value()

    def second_offset(self) -> float | None:
        return self.second.value()

    def _commit(self) -> None:
        # The value-entry popup of the offset fields keeps focus after Enter;
        # Tab commits it and moves on (observed on NX 2606).
        self.op.chord("tab")
        self.op.wait(0.5)

    def set_first(self, value: float | int | str) -> None:
        self.first.set(value)
        self._commit()

    def set_second(self, value: float | int | str) -> None:
        self.second.set(value)
        self._commit()

    def values(self) -> dict[str, float | None]:
        return {"first": self.first_offset(), "second": self.second_offset()}


class SweepBoolean(_TrimPart):
    """Boolean dropdown plus the conditional ``Select Body (n)`` target row."""

    def __init__(self, dialog: "SweepDialog") -> None:
        super().__init__(dialog)
        self.choice = TrimChoice(dialog, "Boolean", SWEEP_BOOLEANS,
                                 occurrence=1)
        self.target = SweepSelection(dialog, "Boolean", kind="Body")

    def mode(self) -> str | None:
        return self.choice.mode()

    def open_menu(self) -> TrimMenu:
        """Open the Boolean dropdown by clicking its current value.

        The generic TrimChoice arrow x is beyond this combo's arrow on the
        322 px Sweep dialog, so the value cell is clicked instead.
        """
        self.window.focus()
        self.op.wait(0.2)
        lines = self.lines()
        row = self.find("Boolean", index=1, lines=lines)
        value = self._value_line(row, lines=lines)
        point = value.center if value is not None else (
            self.window.rect.x + 190, self._row_y(row))
        self.op.click(*point)
        self.op.wait(0.9)
        # Do not move the mouse away: this NX drop-down closes when the
        # pointer leaves it, before the item can be clicked.
        known = {_label_key(name) for name in SWEEP_BOOLEANS}
        known.update({"showshortcuts", "hideshortcuts"})
        popup = [item for item in self.op.ocr(full_screen=True)
                 if self.window.rect.x - 40 <= item.x
                 <= self.window.rect.x + self.window.rect.width + 4
                 and row.y + 12 <= item.y <= row.y + 220
                 and _label_key(item.text) in known]
        popup.sort(key=lambda item: (item.y, item.x))
        if not popup:
            raise LookupError("Sweep Boolean menu did not open")
        return SweepMenu(self.dialog, row.y, popup, point)

    def set_mode(self, mode: str) -> None:
        canonical = _canonical(str(mode), SWEEP_BOOLEANS)
        if canonical is None:
            raise ValueError("unknown Sweep boolean: %r" % mode)
        if self.mode() == canonical:
            return
        self.open_menu().choose(canonical)
        self.op.wait(0.6)
        self.dialog.refresh()

    set = set_mode

    def has_target(self) -> bool:
        return self.target.exists()

    def target_count(self) -> int:
        try:
            return self.target.count()
        except LookupError:
            return 0

    def select_target(self, x: int, y: int, *, accept: bool = True) -> int:
        if not self.has_target():
            raise LookupError("Sweep Along Guide has no target body row; "
                              "Boolean must be Unite, Subtract or Intersect")
        return self.target.select_at(x, y, accept=accept)

    def clear_target(self) -> None:
        if self.has_target():
            self.target.clear()


class SweepSettings(_TrimPart):
    """Body Type, Chaining Tolerance and Distance Tolerance."""

    def __init__(self, dialog: "SweepDialog") -> None:
        super().__init__(dialog)
        self.fold = TrimFold(dialog, "Settings")
        self.body_type = TrimChoice(dialog, "Body Type", SWEEP_BODY_TYPES)
        self.chaining_tolerance = TrimValue(dialog, "Chaining Tolerance")
        self.distance_tolerance = TrimValue(dialog, "Distance Tolerance")

    def header(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.fold.header(lines=lines)

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()
        self.dialog.refresh()

    def collapse(self) -> None:
        self.fold.collapse()
        self.dialog.refresh()

    def body(self) -> str | None:
        if not self.expanded():
            self.expand()
        return self.body_type.mode()

    def set_body_type(self, mode: str) -> None:
        if not self.expanded():
            self.expand()
        self.body_type.set_mode(mode)

    def chaining(self) -> float | None:
        if not self.expanded():
            self.expand()
        return self.chaining_tolerance.value()

    def set_chaining_tolerance(self, value: float | int | str) -> None:
        if not self.expanded():
            self.expand()
        self.chaining_tolerance.set(value)

    def distance(self) -> float | None:
        if not self.expanded():
            self.expand()
        return self.distance_tolerance.value()

    def set_distance_tolerance(self, value: float | int | str) -> None:
        if not self.expanded():
            self.expand()
        self.distance_tolerance.set(value)

    def values(self) -> dict[str, object]:
        if not self.expanded():
            self.expand()
        return {
            "body_type": self.body_type.mode(),
            "chaining_tolerance": self.chaining_tolerance.value(),
            "distance_tolerance": self.distance_tolerance.value(),
        }


class SweepFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"


class SweepCheck(TrimCheck):
    """A Sweep checkbox read from the OCR check mark, not from pixels.

    NX 2606 draws the Preview box with a blue outline even when it is empty,
    so the pixel heuristic used by the other dialogs reports every state as
    checked.  The OCR label carries ``☑Preview`` while checked and ``Preview``
    while unchecked, which is the reliable signal here.
    """

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        from .trim import _CHECK_MARKS

        source = self.lines() if lines is None else list(lines)
        wanted = _label_key(self.label)
        for _attempt in range(4):
            for item in source:
                if wanted in _label_key(item.text):
                    return item
            if lines is not None:
                break
            self.op.wait(0.35)
            source = self.lines()
        raise LookupError("Sweep label %r not found" % self.label)

    def checked(self) -> bool:
        from .trim import _CHECK_MARKS

        line = self.line()
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        y = line.y + max(4, line.height // 2)
        hits = 0
        # The box is left of the label; the tick is teal (0,121,147) while
        # the label's blue anti-aliasing has b far above g.  Requiring
        # b < g + 60 keeps the tick and rejects the text.
        for yy in range(y - 9, y + 10):
            for xx in range(line.x - 26, line.x + 2):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(xx - shot.rect.x, yy - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(xx, yy)
                except Exception:
                    continue
                if r < 80 and g > 100 and b > 110 and b < g + 60:
                    hits += 1
        return hits >= 3


class SweepFooter(TrimFooter):
    """Preview, Show Result, OK, Apply, Cancel."""


class SweepDialogOptions(TrimDialogOptions):
    """Title-bar gear menu, Reset / Help / Close icons."""

    def __init__(self, dialog: "SweepDialog") -> None:
        super().__init__(dialog)  # type: ignore[arg-type]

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
        known = {_label_key(name) for name in SWEEP_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 280
                 and window.rect.y + 20 <= item.y <= window.rect.y + 380
                 and (_label_key(item.text) in known
                      or "(less)" in _label_key(item.text)
                      or "(more)" in _label_key(item.text))]
        if not popup:
            raise LookupError("Sweep Along Guide Dialog Options menu did not open")
        return SweepMenu(self.dialog, window.rect.y, popup, point)

    def style(self) -> str:
        """Return ``Less`` when the Settings group is hidden, else ``More``."""
        self._rebind()
        lines = self.dialog.read_lines()
        keys = {_label_key(item.text) for item in lines}
        return "More" if "settings" in keys else "Less"

    def set_style(self, style: str) -> None:
        match = _canonical(str(style), SWEEP_STYLES)
        if match is None:
            raise ValueError("unknown Sweep dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Sweep Along Guide (%s)" % match)
        except LookupError:
            menu.close()
            self._rebind()
            rect = self.dialog.window.rect
            # The two style rows are the first two items of the gear menu.
            self.op.click(rect.x + 80, rect.y + (34 if match == "Less" else 58))
        self.op.wait(0.8)
        self.dialog.refresh()

    def save_favorite_as(self) -> "SweepFavoriteDialog":
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(SweepFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return SweepFavoriteDialog(self.dialog, win)  # type: ignore[arg-type]


class SweepHud:
    """The selection HUD (``Infer Curves`` rule and ``...`` options)."""

    def __init__(self, dialog: "SweepDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def filter(self) -> str | None:
        return self.dialog.section.hud_filter()

    def options(self):
        """Click the HUD ``...`` button and return any opened window."""
        window = self.dialog.window
        window.focus()
        # The HUD sits at the top centre of the viewport, below the ribbon.
        self.op.click(1000, 219)
        self.op.wait(0.8)
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() in
                     ("Options", "Curve Options", "Point Options")), None)


class SweepDialog:
    """The whole NX Sweep Along Guide dialog and its group objects."""

    TITLE = "Sweep Along Guide"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.section = SweepSelection(self, "Section")
        self.guide = SweepSelection(self, "Guide")
        self.offsets = SweepOffsets(self)
        self.boolean = SweepBoolean(self)
        self.settings = SweepSettings(self)
        self.preview = SweepCheck(self, "Preview")
        self.footer = SweepFooter(self)
        self.dialog_options = SweepDialogOptions(self)
        self.hud = SweepHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *,
             timeout: float = 8.0) -> "SweepDialog":
        """Return the open Sweep Along Guide dialog, opening the command if needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            opened = False
            for query in ("Sweep along Guide", "Sweep Along Guide"):
                try:
                    op.invoke_search_command(query)
                    opened = True
                    break
                except Exception:
                    opened = False
            deadline = time.time() + max(timeout, 4.0)
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                # The Surface ribbon button is called "Swept".
                main = op.focus()
                try:
                    op.click_action("Swept")
                except Exception:
                    try:
                        op.click(main.rect.x + 152, main.rect.y + 100)
                    except Exception:
                        pass
                deadline = time.time() + max(timeout, 8.0)
                while time.time() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.3)
            if existing is None:
                raise RuntimeError("Sweep Along Guide dialog did not appear")
        existing.focus()
        op.wait(0.5)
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
        for attempt in range(4 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == 3:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Sweep Along Guide label %r not found" % needle)
        return matches[index]

    # -------------------------------------------------------------- helpers
    def select_section(self, x: int, y: int, *, accept: bool = True) -> int:
        return self.section.select_at(x, y, accept=accept)

    def select_guide(self, x: int, y: int, *, accept: bool = False) -> int:
        return self.guide.select_at(x, y, accept=accept)

    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def set_boolean(self, mode: str) -> None:
        self.boolean.set_mode(mode)

    def set_body_type(self, mode: str) -> None:
        self.settings.set_body_type(mode)
