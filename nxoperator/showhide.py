"""Objects for the NX 2606 **Show and Hide** dialog.

The command lives on the **View** ribbon, in the **Content** group, and opens
a docked dialog (362 px wide on the 1832x1026 layout) titled ``Show and
Hide``.  The dialog is a tree of *object types* with two buttons on every row:

* **Show** - show every object of that type.
* **Hide** - hide every object of that type.

The tree observed on NX 2606 with a part that has a solid, a sketch, a datum
coordinate system and PMI dimensions::

    All
    Geometry
      Bodies
        Solid Bodies
      Sketches
      Datums
        Coordinate Systems
    PMI Objects
      PMI Dimensions

``All`` shows/hides every supported type.  The dialog has no OK / Apply /
Cancel: every click applies immediately and the main window status bar reports
``N objects hidden`` / ``N objects shown``.  The title-bar gear menu has
``Collapse Dialog`` and ``Help (F1)``; the collapsed title bar is expanded by
double-clicking it.  The command itself does not create a feature.

Object API::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    view = op.open_show_and_hide()
    view.hide("Solid Bodies")          # hides every solid body
    view.show("All")                   # shows everything again
    view.expand("PMI Objects")
    view.hide("PMI Dimensions")
    print(view.status())               # e.g. "1 objects hidden"

``show`` / ``hide`` address the row by name; the class re-reads the dialog
with OCR on every call and clicks the real Show/Hide icon, so the dialog may
be docked on either side or moved between calls.  Only real mouse / keyboard
input is sent; no NX SDK is imported.
"""
from __future__ import annotations

import re
import time
from typing import Iterable, Sequence

from .pmi import _key

__all__ = [
    "SHOW_HIDE_TITLE",
    "SHOW_HIDE_GEAR_ITEMS",
    "SHOW_HIDE_TYPES",
    "dialog_lines",
    "dialog_text",
    "open_show_and_hide",
    "ShowHideMenu",
    "ShowHideDialogOptions",
    "ShowHideDialog",
]

#: Window title of the docked NX 2606 dialog.
SHOW_HIDE_TITLE = "Show and Hide"

#: Title-bar gear menu items observed for this dialog, in order.
SHOW_HIDE_GEAR_ITEMS = ("Collapse Dialog", "Help")

#: Tree rows observed on the documentation fixture.  A document only lists the
#: types it actually contains, so :meth:`ShowHideDialog.rows` is authoritative.
SHOW_HIDE_TYPES = (
    "All",
    "Geometry",
    "Bodies",
    "Solid Bodies",
    "Sketches",
    "Datums",
    "Coordinate Systems",
    "PMI Objects",
    "PMI Dimensions",
)

_MARKER_TEXT = {"+", "-", "−", "–", "∅", "□", "■", "☐"}
_IGNORED_ROWS = {"type", "show", "hide", "close", "showandhide", "help", "f1"}


def _row_key(text: str) -> str:
    """Comparison key that drops OCR decoration (``[]All`` -> ``all``)."""
    return re.sub(r"[^0-9a-z]+", "", text.lower())


def _row_name(text: str) -> str:
    """Display name without OCR row decoration (``[] All`` -> ``All``)."""
    return re.sub(r"^[^0-9A-Za-z]+", "", text).strip()


def _win(op):
    return op.target


def _dialog_window(op, timeout: float = 0.0):
    finder = getattr(op, "find_window", None)
    if finder is None:
        return None
    try:
        return finder(SHOW_HIDE_TITLE, timeout=timeout)
    except Exception:
        return None


def dialog_lines(op, top: int = 700, ocr_engine: str | None = None):
    """OCR lines inside the Show and Hide dialog (or the old right-dock box)."""
    win = _dialog_window(op, 0.0)
    target = _win(op)
    if win is not None:
        x0 = win.rect.x - 5
        x1 = win.rect.x + win.rect.width + 20
        y0 = win.rect.y
        y1 = win.rect.y + max(top, win.rect.height)
    else:
        x0 = target.rect.x + 1490
        x1 = target.rect.x + 1870
        y0 = target.rect.y
        y1 = target.rect.y + top
    if ocr_engine is None:
        source = op.ocr(full_screen=True)
    else:
        try:
            source = op.ocr(full_screen=True, ocr_engine=ocr_engine)
        except TypeError:  # offline fakes / older operators
            source = op.ocr(full_screen=True)
    return [
        line for line in source
        if x0 < line.center[0] < x1 and y0 <= line.center[1] < y1
    ]


def dialog_text(op, top: int = 700) -> str:
    """All OCR text of the dialog joined into one string (for assertions)."""
    return " ".join(line.text for line in dialog_lines(op, top))


def _find_ribbon_line(lines, wanted: str):
    wanted = _row_key(wanted)
    for line in lines:
        if _row_key(line.text) == wanted:
            return line
    return None


def open_show_and_hide(op, settle: float = 1.2):
    """Open the Show and Hide dialog (reusing it if already open)."""
    if _dialog_window(op, 0.0) is not None:
        return dialog_lines(op)

    target = _win(op)
    lines = op.ocr(full_screen=True)
    tab = None
    for line in lines:
        if (_row_key(line.text) == "view"
                and target.rect.y + 20 <= line.center[1] <= target.rect.y + 75):
            tab = line
            break
    if tab is not None:
        op.click(int(tab.center[0]), int(tab.center[1]))
        op.wait(0.8)
    else:
        op.click_text("View", exact=True)
        op.wait(0.8)

    lines = op.ocr(full_screen=True)
    button = _find_ribbon_line(lines, "Show and Hide")
    if button is not None:
        op.click(int(button.center[0]), int(button.center[1]))
    else:
        split = next((line for line in lines
                      if _row_key(line.text).endswith("andhide")), None)
        if split is None:
            raise LookupError("Show and Hide ribbon command not found")
        # OCR often splits the two-line label into "Show" and "and Hide";
        # the icon sits above the second line.
        op.click(int(split.center[0]), int(split.y) - 8)
    op.wait(settle)

    deadline = time.time() + max(4.0, settle + 3.0)
    while time.time() < deadline:
        if _dialog_window(op, 0.0) is not None:
            return dialog_lines(op)
        op.wait(0.3)
    raise LookupError("Show and Hide dialog did not open")


class ShowHideMenu:
    """A popup menu opened from the Show and Hide dialog."""

    def __init__(self, op, items: Iterable, origin) -> None:
        self.op = op
        self.items = list(items)
        self.origin = origin
        self._open = True

    def labels(self) -> list[str]:
        return [item.text for item in self.items]

    def _find(self, label: str):
        wanted = _row_key(label)
        exact = [item for item in self.items if _row_key(item.text) == wanted]
        if exact:
            return exact[0]
        return next((item for item in self.items
                     if wanted in _row_key(item.text)), None)

    def choose(self, label: str, settle: float = 0.8):
        item = self._find(label)
        if item is None:
            self.close()
            raise LookupError("menu item %r not found in %r"
                              % (label, self.labels()))
        self.op.click(int(item.center[0]), int(item.center[1]))
        self._open = False
        self.op.wait(settle)
        return item

    def close(self) -> None:
        if self._open:
            self.op.key("ESC")
            self.op.wait(0.3)
            self._open = False

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


class ShowHideDialogOptions:
    """Title-bar gear menu (Collapse Dialog / Help)."""

    def __init__(self, dialog: "ShowHideDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    @property
    def window(self):
        return self.dialog.window

    def open_menu(self) -> ShowHideMenu:
        self.dialog._rebind()
        window = self.window
        self.op.click(int(window.rect.x + 12), int(window.rect.y + 9))
        self.op.wait(0.8)
        self.dialog._clear_hover()
        self.op.wait(0.2)
        known = {_row_key(item) for item in SHOW_HIDE_GEAR_ITEMS}
        known.update({"help(f1)", "help"})
        items = [
            item for item in self.op.ocr(full_screen=True)
            if window.rect.x - 80 <= item.center[0] <= window.rect.x + 300
            and window.rect.y + 12 <= item.center[1] <= window.rect.y + 160
            and (_row_key(item.text) in known
                 or _row_key(item.text).startswith("collapsedialog"))
        ]
        if not items:
            raise LookupError("Show and Hide Dialog Options menu did not open")
        return ShowHideMenu(self.op, items, (window.rect.x + 12, window.rect.y + 9))

    def choose(self, label: str, settle: float = 0.8) -> None:
        with self.open_menu() as menu:
            menu.choose(label, settle=settle)

    def collapse(self) -> None:
        self.choose("Collapse Dialog", settle=0.7)
        self.op.wait(0.4)
        self.dialog._rebind()

    def help(self) -> None:
        self.choose("Help", settle=0.8)


class ShowHideDialog:
    """The NX 2606 Show and Hide dialog and its Type tree as objects."""

    TITLE = SHOW_HIDE_TITLE

    def __init__(self, op, window=None) -> None:
        self.op = op
        self.window = window if window is not None else _dialog_window(op, 0.8)
        if self.window is None:
            raise LookupError("Show and Hide dialog is not open")
        self.dialog_options = ShowHideDialogOptions(self)

    # ------------------------------------------------------------------ open
    @classmethod
    def open(cls, op, *, timeout: float = 8.0) -> "ShowHideDialog":
        window = _dialog_window(op, 0.0)
        if window is None:
            open_show_and_hide(op, settle=min(2.0, timeout))
            deadline = time.time() + max(timeout, 1.0)
            while window is None and time.time() < deadline:
                window = _dialog_window(op, 0.0)
                if window is None:
                    op.wait(0.2)
        if window is None:
            raise LookupError("Show and Hide dialog did not open")
        return cls(op, window)

    def _rebind(self) -> "ShowHideDialog":
        window = _dialog_window(self.op, 0.0)
        if window is not None:
            self.window = window
        return self

    # -------------------------------------------------------------- geometry
    def _clear_hover(self) -> None:
        target = _win(self.op)
        self.op.move(int(target.rect.x + target.rect.width // 2),
                     int(target.rect.y + target.rect.height - 80))

    def _expand_if_collapsed(self) -> None:
        self._rebind()
        if self.window.rect.height <= 40:
            # NX collapses the docked dialog to its title bar; a double-click
            # on the title bar expands it again.
            self.op.double_click(int(self.window.rect.x + 120),
                                 int(self.window.rect.y + 10))
            self.op.wait(0.8)
            self._rebind()

    def collapsed(self) -> bool:
        self._rebind()
        return self.window.rect.height <= 40

    def expand_dialog(self) -> None:
        self._expand_if_collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def lines(self, engine: str | None = None):
        self._rebind()
        return dialog_lines(self.op, top=max(700, self.window.rect.height + 320),
                            ocr_engine=engine)

    def _headers(self, lines=None):
        lines = self.lines() if lines is None else lines
        top = self.window.rect.y + 80
        show = next((line for line in lines
                     if _row_key(line.text) == "show"
                     and line.center[1] <= top), None)
        hide = next((line for line in lines
                     if _row_key(line.text) == "hide"
                     and line.center[1] <= top), None)
        return show, hide

    def _show_x(self) -> int:
        show, _hide = self._headers()
        if show is not None:
            return int(show.center[0]) - 10
        return int(self.window.rect.x + 233)

    def _hide_x(self) -> int:
        _show, hide = self._headers()
        if hide is not None:
            return int(hide.center[0]) - 10
        return int(self.window.rect.x + 293)

    def rows(self, *, engine: str | None = None):
        """Tree rows visible in the dialog, top to bottom."""
        self._expand_if_collapsed()
        self._clear_hover()
        self.op.wait(0.15)
        lines = self.lines(engine)
        if not lines:
            return []
        show, hide = self._headers(lines)
        header_y = max((line.y for line in (show, hide) if line is not None),
                       default=self.window.rect.y + 30)
        close = next((line for line in lines
                      if _row_key(line.text) == "close"
                      and line.center[1] > header_y), None)
        bottom = close.y if close is not None else self.window.rect.y + self.window.rect.height
        rows = []
        for line in sorted(lines, key=lambda item: (item.y, item.x)):
            key = _row_key(line.text)
            if line.center[1] <= header_y + 8 or line.center[1] >= bottom:
                continue
            if not key or key in _IGNORED_ROWS:
                continue
            if line.text.strip() in _MARKER_TEXT:
                continue
            if "object" in key and ("hidden" in key or "shown" in key):
                continue
            if key.startswith("choose") or key.startswith("select"):
                continue
            rows.append(line)
        # Remove tooltip-like duplicates ("Hide Solid Bodies" while the
        # "Solid Bodies" row is present at the same y).
        keys = {_row_key(row.text) for row in rows}
        clean = []
        for row in rows:
            key = _row_key(row.text)
            if key.startswith("hidesolid") and "solidbodies" in keys:
                continue
            if key.startswith("hidesheet") and "sheetbodies" in keys:
                continue
            if key.startswith("showall") or key.startswith("hideall"):
                continue
            clean.append(row)
        return clean

    def names(self) -> list[str]:
        return [_row_name(row.text) for row in self.rows()]

    def row(self, name: str):
        wanted = _row_key(name)
        for engine in (None, "windows"):
            for row in self.rows(engine=engine):
                if _row_key(row.text) == wanted:
                    return row
            self.op.wait(0.25)
        raise LookupError("Show and Hide row %r not found; visible rows: %s"
                          % (name, ", ".join(self.names())[:300]))

    # --------------------------------------------------------------- actions
    def _click_column(self, name: str, column: str, settle: float = 0.9):
        row = self.row(name)
        self.window.focus()
        x = self._show_x() if column == "show" else self._hide_x()
        self.op.click(int(x), int(row.center[1]))
        self.op.wait(settle)
        self._clear_hover()
        self.op.wait(0.2)
        return row

    def show(self, name: str = "All"):
        """Click the Show button on the row called *name*."""
        return self._click_column(name, "show")

    def hide(self, name: str = "All"):
        """Click the Hide button on the row called *name*."""
        return self._click_column(name, "hide")

    def show_all(self):
        return self.show("All")

    def hide_all(self):
        return self.hide("All")

    def _node_state(self, name: str) -> str:
        """Return ``collapsed`` or ``expanded`` for a tree row.

        NX draws the ``+`` / ``−`` marker in a fixed column at the left of the
        tree and the OCR engine may (a) merge it into the row text
        (``+PMI Objects``), (b) return it as a separate OCR line, or (c) not
        report the marker at all.  A node is therefore expanded when a
        following row is indented deeper than it, or when the marker itself
        reads as ``−``.
        """
        rows = self.rows()
        wanted = _row_key(name)
        row = next((item for item in rows if _row_key(item.text) == wanted), None)
        if row is None:
            raise LookupError("Show and Hide row %r not found; visible rows: %s"
                              % (name, ", ".join(self.names())[:300]))
        text = row.text.strip()
        if text[:1] in {"+", "□"}:
            return "collapsed"
        if text[:1] in {"-", "−", "–"}:
            return "expanded"
        for line in self.lines():
            if line.text.strip() in {"+", "-", "−", "–"} and line.x < row.x:
                if abs(line.center[1] - row.center[1]) <= 14:
                    return "expanded" if line.text.strip() in {"-", "−", "–"} else "collapsed"
        index = rows.index(row)
        if index + 1 < len(rows) and rows[index + 1].x > row.x + 4:
            return "expanded"
        return "collapsed"

    def expanded(self, name: str) -> bool:
        return self._node_state(name) == "expanded"

    def _set_expanded(self, name: str, want_expanded: bool) -> bool:
        state = self._node_state(name)
        if want_expanded and state == "expanded":
            return False
        if not want_expanded and state != "expanded":
            return False
        # The tree glyph column is 20 px from the dialog's left edge; OCR
        # often drops the marker entirely, so use the fixed column instead of
        # the (possibly missing) marker line.
        self._rebind()
        row = self.row(name)
        self.window.focus()
        self.op.click(int(self.window.rect.x + 20), int(row.center[1]))
        self.op.wait(0.7)
        self._clear_hover()
        now = self._node_state(name)
        return now == "expanded" if want_expanded else now != "expanded"

    def expand(self, name: str) -> bool:
        """Expand a tree row; returns False when the row is a leaf."""
        return self._set_expanded(name, True)

    def collapse(self, name: str) -> bool:
        return self._set_expanded(name, False)

    def status(self) -> str | None:
        """The main-window status message after Show/Hide (or ``None``)."""
        target = _win(self.op)
        bottom = target.rect.y + target.rect.height
        for line in self.op.ocr(full_screen=True):
            text = line.text.strip()
            key = text.lower()
            if (line.center[1] > bottom - 80
                    and "object" in key
                    and ("hidden" in key or "shown" in key)):
                return text
        return None

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def close(self, settle: float = 0.8) -> None:
        self._rebind()
        close = None
        for line in self.lines():
            if _row_key(line.text) == "close" and line.center[1] > self.window.rect.y + 40:
                close = line
        if close is None:
            # collapsed title bar: the × sits at the top-right corner
            self.op.click(int(self.window.rect.x + self.window.rect.width - 16),
                          int(self.window.rect.y + 12))
        else:
            self.op.click(int(close.center[0]), int(close.center[1]))
        self.op.wait(settle)
        self._rebind()
