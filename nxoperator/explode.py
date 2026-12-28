"""Objects for the NX 2606 **Explosions** panel, **Edit Explosion** dialog and
**Tracelines** dialog.

The exploded-view commands live in the **Assemblies** ribbon tab, **Explosions**
group: the big ``Explosions`` button opens the docked ``Explosions`` panel with
the explosion list (``Name`` / ``Used in Views`` / ``Work``) and eight toolbar
actions: New Explosion, Copy to New Explosion, Edit Explosion, Create Traceline,
Show Explosion in Work View, Hide Explosion in Visible View, Delete Explosion
and Information.  A row's context menu offers Copy Explosion, Rename Explosion,
Edit Explosion, Create Traceline, Hide Explosion, Delete Explosion and
Information.

New Explosion / Copy to New Explosion / Edit Explosion open the
``Edit Explosion`` dialog:

* **Components to Explode** - ``Select Component (n)`` (viewport picking) and
  ``Move Components`` (section header).
* **Move Components** - ``Explosion Type`` = Manual (``Specify Orientation``
  shows the positioning tool, ``Move Handles Only`` checkbox) or Automatic
  (``Auto-explode All`` / ``Auto-explode Selected``).
* **Edit Explosion State** - ``Unexplode Selected``, ``Unexplode All``,
  ``Original Position``.
* **Settings** - ``Explosion Name`` and the ``Auto-explode`` sub-group with
  ``Use Additional Directions``.
* **Footer** - OK / Apply / Cancel.

``Create Traceline`` opens the ``Tracelines`` dialog (Start / End / Path,
Start Direction, End Object, End Direction, Alternate Solution, OK / Apply /
Cancel).

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    panel = op.open_explosions()
    dlg = panel.new_explosion()
    dlg.set_explosion_type("Manual")
    dlg.select_component_row()
    dlg.pick_component(950, 550)          # viewport pick
    dlg.show_orientation()                # positioning tool
    dlg.footer.apply()
    dlg.footer.ok()
    panel.copy_to_new_explosion("Explosion 1")
    panel.information("Explosion 2")
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import _CHECK_MARKS, _label_key
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

EXPLOSIONS_TITLE = "Explosions"
EDIT_EXPLOSION_TITLE = "Edit Explosion"
TRACELINES_TITLE = "Tracelines"
INFORMATION_TITLE = "Information"

#: Panel toolbar actions, in icon order (left to right).
PANEL_ACTIONS = (
    "New Explosion",
    "Copy to New Explosion",
    "Edit Explosion",
    "Create Traceline",
    "Show Explosion in Work View",
    "Hide Explosion in Visible View",
    "Delete Explosion",
    "Information",
)

#: Explosion row context menu, in display order.
ROW_MENU_ITEMS = (
    "Copy Explosion",
    "Rename Explosion",
    "Edit Explosion",
    "Create Traceline",
    "Hide Explosion",
    "Delete Explosion",
    "Information",
)

#: Values of the ``Explosion Type`` dropdown.
EXPLOSION_TYPES = ("Manual", "Automatic")


def _key(text: str) -> str:
    return _label_key(text or "")


def _find_window(title: str) -> Window | None:
    return next((w for w in windows()
                 if w.process == "ugraf.exe" and w.title.strip() == title), None)


def _wait_window(op: "NXOperator", title: str, *, timeout: float) -> Window | None:
    deadline = time.time() + timeout
    while True:
        found = _find_window(title)
        if found is not None:
            return found
        if time.time() >= deadline:
            return None
        op.wait(0.25)


def _count(text: str) -> int:
    match = re.search(r"\((\d+)\)", text or "")
    return int(match.group(1)) if match else -1


class _Part:
    """Shared OCR / pointer helpers for one NX docked window."""

    TITLE = ""

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        if window is None:
            window = _find_window(self.TITLE)
            if window is None:
                raise LookupError("NX window %r is not open" % self.TITLE)
        self.window = window

    # ------------------------------------------------------------- windows

    def refresh(self, *, timeout: float = 0.0) -> Window:
        found = _find_window(self.TITLE)
        if found is None and timeout > 0:
            deadline = time.time() + timeout
            while found is None and time.time() < deadline:
                self.op.wait(0.2)
                found = _find_window(self.TITLE)
        if found is None:
            raise LookupError("NX window %r is not open" % self.TITLE)
        self.window = found
        return found

    def exists(self) -> bool:
        return _find_window(self.TITLE) is not None

    # ------------------------------------------------------------------ OCR
    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return list(self.op.ocr(window=self.window))

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, contains: bool = False, index: int = 0,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_key(line.text) == wanted if not contains
                       else wanted in _key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        if len(matches) <= index:
            raise LookupError("%s: label %r not found; visible: %s"
                              % (self.TITLE, needle,
                                 ", ".join(l.text for l in source)[:300]))
        return matches[index]

    def find_all(self, needle: str, *, contains: bool = False,
                 lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        wanted = _key(needle)
        source = self.lines() if lines is None else list(lines)
        matches = [line for line in source
                   if (_key(line.text) == wanted if not contains
                       else wanted in _key(line.text))]
        matches.sort(key=lambda item: (item.y, item.x))
        return matches

    def find_startswith(self, prefix: str, *, lines: Sequence["OcrLine"] | None = None
                        ) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        wanted = _key(prefix)
        matches = [line for line in source if _key(line.text).startswith(wanted)]
        matches.sort(key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("%s: label starting with %r not found"
                              % (self.TITLE, prefix))
        return matches[0]

    # ----------------------------------------------------------- coordinates
    def _same_row(self, line: "OcrLine", *,
                  lines: Sequence["OcrLine"] | None = None) -> list["OcrLine"]:
        source = self.lines() if lines is None else list(lines)
        return sorted([other for other in source
                       if other is not line and abs(other.y - line.y) <= 10
                       and self.window.rect.x - 5 <= other.x <=
                       self.window.rect.x + self.window.rect.width + 4],
                      key=lambda item: item.x)

    def _value_line(self, label: "OcrLine", *,
                    lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        for other in self._same_row(label, lines=lines):
            if other.x > label.x + 40 and other.text.strip():
                return other
        return None

    def _click(self, line: "OcrLine", *, settle: float = 0.8) -> None:
        self.window.focus()
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(settle)

    def _click_icon(self, line: "OcrLine", *, settle: float = 1.2) -> None:
        """Click the icon at the right edge of a dialog row."""
        x = int(self.window.rect.x + self.window.rect.width - 23)
        y = int(line.y + max(4, line.height // 2))
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def _button(self, label: str, *, settle: float = 1.4) -> "OcrLine":
        line = self.find(label)
        self._click(line, settle=settle)
        return line

    # -------------------------------------------------------------- checkbox
    def _checkbox_checked(self, line: "OcrLine") -> bool:
        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 26)
        x1 = min(rect.x + rect.width - 1, line.x + 2)
        y0 = max(rect.y, line.y + 1)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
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
                if ((b > 100 and b > r + 35)
                        or (g > 80 and b > 90 and r < 120)
                        or (g > 150 and g > r + 40 and g > b + 60)):
                    hits += 1
        return hits >= 2

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        x = line.x - 14
        rect = self.window.rect
        x = max(rect.x + 5, min(x, rect.x + rect.width - 5))
        return x, line.y + max(4, line.height // 2)


class _DialogPart(_Part):
    """Base for the docked command dialogs (_Edit Explosion, _Tracelines)."""

    @classmethod
    def wait_open(cls, op: "NXOperator", *, timeout: float = 16.0):
        window = _wait_window(op, cls.TITLE, timeout=timeout)
        if window is None:
            return None
        return cls(op, window)


class _FooterMixin:
    def _button(self, label: str, *, settle: float = 1.4) -> "OcrLine":
        line = self.find(label)
        self._click(line, settle=settle)
        return line

    def ok(self) -> None:
        self._button("OK", settle=2.0)

    def apply(self) -> None:
        self._button("Apply", settle=1.6)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.6)


class _TracelinesDialog(_DialogPart, _FooterMixin):
    """A recorded ``Tracelines`` command (Start / End / Path)."""

    TITLE = TRACELINES_TITLE

    def section(self, label: str) -> list[str]:
        lines = self.lines()
        header = self.find(label, lines=lines)
        out = []
        for other in sorted(lines, key=lambda item: item.y):
            if (other.y > header.y and other.y < header.y + 120
                    and other.x > header.x - 30):
                if _key(other.text).startswith(("specify", "startdirection",
                                               "enddirection", "alternate",
                                               "endobject", "point")):
                    out.append(other.text.strip())
        return out

    def start_section(self) -> list[str]:
        return self.section("Start")

    def end_section(self) -> list[str]:
        return self.section("End")

    def path_section(self) -> list[str]:
        return self.section("Path")

    def end_object(self) -> str | None:
        label = self.find("End Object")
        value = self._value_line(label)
        return value.text.strip() if value is not None else None

    def specify_start_point(self) -> None:
        lines = self.lines()
        header = self.find("Start", lines=lines)
        hits = [line for line in lines
                if _key(line.text) == "specifypoint" and line.x < header.x + 80
                and 0 <= line.y - header.y <= 70]
        if not hits:
            raise LookupError("Tracelines Start > Specify Point not found")
        self._click(hits[0], settle=0.8)

    def specify_end_point(self) -> None:
        lines = self.lines()
        header = self.find("End", lines=lines)
        hits = [line for line in lines
                if _key(line.text) == "specifypoint" and line.y > header.y
                and line.y < header.y + 110 and line.x < header.x + 160]
        if not hits:
            raise LookupError("Tracelines End > Specify Point not found")
        self._click(hits[-1], settle=0.8)

    def alternate_solution(self) -> None:
        self._click(self.find("Alternate Solution"))


class TracelinesDialog(_TracelinesDialog):
    """The NX 2606 ``Tracelines`` dialog opened by Create Traceline."""

    TITLE = TRACELINES_TITLE


class EditExplosionDialog(_DialogPart):
    """The NX 2606 ``Edit Explosion`` dialog."""

    TITLE = EDIT_EXPLOSION_TITLE

    # -------------------------------------------------------- Components
    def select_component_row(self) -> "OcrLine":
        line = self.find_startswith("Select Component")
        self._click(line, settle=0.5)
        return line

    def component_count(self) -> int:
        try:
            line = self.find_startswith("Select Component")
        except LookupError:
            return 0
        return _count(line.text)

    def pick_component(self, x: int, y: int) -> int:
        """Activate ``Select Component`` and pick a component in the viewport."""
        self.select_component_row()
        self.window.focus()
        self.op.click(int(x), int(y))
        self.op.wait(1.0)
        return self.component_count()

    # ------------------------------------------------------ Move Components
    def move_components_expanded(self) -> bool:
        return any(_key(line.text) == "explosiontype" for line in self.lines())

    def expand_move_components(self) -> None:
        if not self.move_components_expanded():
            self._click(self.find("Move Components"), settle=0.8)

    def collapse_move_components(self) -> None:
        if self.move_components_expanded():
            self._click(self.find("Move Components"), settle=0.8)

    def explosion_type(self) -> str | None:
        lines = self.lines()
        label = self.find("Explosion Type", lines=lines)
        value = self._value_line(label, lines=lines)
        if value is None:
            return None
        for name in EXPLOSION_TYPES:
            if _key(name) in _key(value.text):
                return name
        return value.text.strip()

    def _open_explosion_type_menu(self) -> list["OcrLine"]:
        lines = self.lines()
        label = self.find("Explosion Type", lines=lines)
        value = self._value_line(label, lines=lines)
        target = value if value is not None else label
        # The combo only opens from its arrow at the right edge of the field.
        self.window.focus()
        self.op.click(int(self.window.rect.x + self.window.rect.width - 37),
                      int(target.y + max(4, target.height // 2)))
        self.op.wait(1.0)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        menu = [line for line in full
                if _key(line.text) in ("manual", "automatic")
                and rect.x + 120 <= line.x <= rect.x + rect.width + 40
                and target.y < line.y < target.y + 80]
        menu.sort(key=lambda item: item.y)
        return menu

    def set_explosion_type(self, value: str) -> str:
        wanted = next((name for name in EXPLOSION_TYPES
                       if _key(name) == _key(value)), None)
        if wanted is None:
            raise ValueError("unknown Explosion Type: %r" % value)
        current = self.explosion_type()
        if current == wanted:
            return wanted
        menu = self._open_explosion_type_menu()
        hit = next((line for line in menu if _key(line.text) == _key(wanted)), None)
        if hit is None:
            raise LookupError("Explosion Type menu has no %r: %s"
                              % (wanted, ", ".join(l.text for l in menu)))
        self.op.click(int(hit.center[0]), int(hit.center[1]))
        self.op.wait(1.0)
        return wanted

    def show_orientation(self) -> None:
        self.expand_move_components()
        self._click(self.find("Specify Orientation"), settle=1.2)

    def positioning_tool_visible(self) -> bool:
        blob = _key(" ".join(line.text for line in self.op.ocr(full_screen=True)))
        return "translateorigin" in blob or "dragahandle" in blob

    def move_handles_only(self) -> bool:
        return self._checkbox_checked(self.find("Move Handles Only"))

    def set_move_handles_only(self, state: bool) -> None:
        state = bool(state)
        line = self.find("Move Handles Only")
        if self._checkbox_checked(line) != state:
            self.window.focus()
            self.op.click(*self._checkbox_point(line))
            self.op.wait(0.6)

    def auto_explode_button(self, *, selected: bool) -> "OcrLine":
        label = "Auto-explode Selected" if selected else "Auto-explode All"
        return self.find(label)

    def auto_explode_all(self) -> None:
        self._click_icon(self.auto_explode_button(selected=False), settle=2.0)

    def auto_explode_selected(self) -> None:
        self._click_icon(self.auto_explode_button(selected=True), settle=2.0)

    def auto_explode(self) -> None:
        self._click_icon(self.auto_explode_button(
            selected=self.component_count() > 0), settle=2.0)

    # -------------------------------------------------- Edit Explosion State
    def unexpload_selected(self) -> None:
        self._click_icon(self.find("Unexplode Selected"), settle=1.6)

    def unexpload_all(self) -> None:
        self._click_icon(self.find("Unexplode All"), settle=1.6)

    def original_position(self) -> None:
        self._click_icon(self.find("Original Position"), settle=1.6)

    # -------------------------------------------------------------- Settings
    def settings_expanded(self) -> bool:
        return any(_key(line.text) == "explosionname" for line in self.lines())

    def open_settings(self) -> None:
        if not self.settings_expanded():
            self._click(self.find("Settings"), settle=0.8)

    def close_settings(self) -> None:
        if self.settings_expanded():
            self._click(self.find("Settings"), settle=0.8)

    def explosion_name(self) -> str | None:
        lines = self.lines()
        label = self.find("Explosion Name", lines=lines)
        value = self._value_line(label, lines=lines)
        return value.text.strip() if value is not None else None

    def set_explosion_name(self, name: str) -> None:
        self.open_settings()
        lines = self.lines()
        label = self.find("Explosion Name", lines=lines)
        value = self._value_line(label, lines=lines)
        if value is None:
            raise LookupError("Explosion Name value not found")
        self.window.focus()
        self.op.click(int(value.center[0]), int(value.center[1]))
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        paste = getattr(self.op, "paste_text", None)
        if callable(paste):
            paste(str(name))
        else:
            self.op.type_text(str(name))
        self.op.wait(0.25)
        self.op.chord("enter")
        self.op.wait(0.8)

    def use_additional_directions(self) -> bool:
        self.open_settings()
        return self._checkbox_checked(self.find("Use Additional Directions"))

    def set_use_additional_directions(self, state: bool) -> None:
        self.open_settings()
        line = self.find("Use Additional Directions")
        if self._checkbox_checked(line) != bool(state):
            self.window.focus()
            self.op.click(*self._checkbox_point(line))
            self.op.wait(0.6)

    # ---------------------------------------------------------------- Footer
    def ok(self) -> None:
        self._button("OK", settle=2.0)

    def apply(self) -> None:
        self._button("Apply", settle=1.6)

    def cancel(self) -> None:
        self._button("Cancel", settle=1.6)


class ExplosionDialog(EditExplosionDialog):
    """Alias for :class:`EditExplosionDialog` (``ExplosionDialog`` name)."""


class ExplosionInformation:
    """The information listing window opened from the Information icon."""

    TITLE = INFORMATION_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else _find_window(self.TITLE)
        if self.window is None:
            raise LookupError("NX Information window is not open")

    def lines(self) -> list["OcrLine"]:
        self.window = _find_window(self.TITLE) or self.window
        return list(self.op.ocr(window=self.window))

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def close(self) -> None:
        self.window.focus()
        self.op.wait(0.2)
        self.op.chord("alt+f4")
        self.op.wait(1.0)


class ExplosionsPanel(_Part):
    """The NX 2606 ``Explosions`` docked panel and its toolbar/row actions."""

    TITLE = EXPLOSIONS_TITLE

    #: Icon centres relative to the panel window (calibrated on 1832x1026).
    ICON_OFFSETS = (30, 64, 98, 132, 166, 200, 234, 268)
    ICON_Y = 275

    # ------------------------------------------------------------------ open
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 8.0) -> "ExplosionsPanel":
        window = _find_window(cls.TITLE)
        if window is not None:
            return cls(op, window)
        main = op.focus()
        op.wait(0.3)
        try:
            op.click(main.rect.x + main.rect.width - 330, main.rect.y + 16)
            op.wait(0.2)
            for key in ("home", "shift+end", "delete"):
                op.chord(key)
            op.chord("esc")
            op.wait(0.3)
        except Exception:
            pass

        def ribbon_button() -> "OcrLine | None":
            full = op.ocr(full_screen=True)
            hits = [line for line in full
                    if _key(line.text) == "explosions"
                    and main.rect.y + 40 <= line.y < main.rect.y + 135
                    and line.x > main.rect.x + main.rect.width * 0.7]
            hits.sort(key=lambda item: (item.y, item.x))
            return hits[0] if hits else None

        button = ribbon_button()
        if button is None:
            tabs = [line for line in op.ocr(full_screen=True)
                    if _key(line.text) == "assemblies"
                    and main.rect.y + 25 <= line.y < main.rect.y + 90]
            if tabs:
                op.click(int(tabs[0].center[0]), int(tabs[0].center[1]))
                op.wait(1.0)
                button = ribbon_button()
        if button is None:
            raise LookupError("Assemblies > Explosions button not found")
        op.click(int(button.center[0]), int(button.center[1]))
        window = _wait_window(op, cls.TITLE, timeout=timeout)
        if window is None:
            raise LookupError("Explosions panel did not open")
        op.wait(0.6)
        return cls(op, window)

    # --------------------------------------------------------------- listing
    def rows(self) -> list[str]:
        lines = self.lines()
        headers = [line for line in lines if _key(line.text) == "name"]
        if not headers:
            return []
        header = headers[0]
        rect = self.window.rect
        found: list[str] = []
        for line in sorted(lines, key=lambda item: (item.y, item.x)):
            if line.y <= header.y + 10:
                continue
            if line.y > rect.y + rect.height - 90:
                continue
            if line.x > rect.x + 110:
                continue
            if _key(line.text) in ("name", "close"):
                continue
            if line.text.strip():
                found.append(line.text.strip())
        return found

    def row_lines(self) -> list["OcrLine"]:
        lines = self.lines()
        headers = [line for line in lines if _key(line.text) == "name"]
        if not headers:
            return []
        header = headers[0]
        rect = self.window.rect
        return [line for line in sorted(lines, key=lambda item: (item.y, item.x))
                if line.y > header.y + 10
                and line.y <= rect.y + rect.height - 90
                and line.x <= rect.x + 110
                and _key(line.text) not in ("name", "close")
                and line.text.strip()]

    def row_line(self, name: str) -> "OcrLine":
        wanted = _key(name)
        hits = []
        for line in self.row_lines():
            text = _key(line.text)
            if "..." in line.text:
                prefix = _key(line.text.replace("...", ""))
                if prefix and (wanted.startswith(prefix)
                               or prefix.startswith(wanted)):
                    hits.append(line)
            elif text == wanted:
                hits.append(line)
        if not hits:
            raise LookupError("explosion row %r not found; rows: %s"
                              % (name, ", ".join(self.rows())))
        return hits[0]

    def work_explosion(self) -> str | None:
        """Name of the row whose ``Work`` column shows the green check."""
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        rect = self.window.rect
        for line in self.row_lines():
            if shot is None:
                continue
            x = rect.x + 265
            y = line.y + max(4, line.height // 2)
            hits = 0
            for dy in range(-6, 7, 2):
                for dx in range(-6, 7, 2):
                    try:
                        r, g, b = shot.pixel(x + dx - shot.rect.x,
                                             y + dy - shot.rect.y)
                    except Exception:
                        continue
                    if g > 150 and g > r + 40 and g > b + 60:
                        hits += 1
            if hits >= 2:
                return line.text.strip()
        return None

    # -------------------------------------------------------------- clicking
    def select(self, name: str) -> "OcrLine":
        line = self.row_line(name)
        self._click(line, settle=0.6)
        return line

    def _icon(self, action: str) -> tuple[int, int]:
        index = PANEL_ACTIONS.index(action)
        rect = self.window.rect
        return (rect.x + self.ICON_OFFSETS[index], rect.y + self.ICON_Y)

    def click_action(self, action: str, *, settle: float = 1.2) -> None:
        if action not in PANEL_ACTIONS:
            raise ValueError("unknown Explosions panel action: %r" % action)
        self.window.focus()
        self.op.click(*self._icon(action))
        self.op.wait(settle)

    def new_explosion(self, *, timeout: float = 16.0) -> EditExplosionDialog:
        self.click_action("New Explosion", settle=0.6)
        dlg = EditExplosionDialog.wait_open(self.op, timeout=timeout)
        if dlg is None:
            raise LookupError("Edit Explosion dialog did not open")
        return dlg

    def copy_to_new_explosion(self, name: str | None = None, *,
                              timeout: float = 16.0) -> EditExplosionDialog:
        if name is not None:
            self.select(name)
        self.click_action("Copy to New Explosion", settle=0.6)
        dlg = EditExplosionDialog.wait_open(self.op, timeout=timeout)
        if dlg is None:
            raise LookupError("Edit Explosion dialog did not open")
        return dlg

    def edit_explosion(self, name: str | None = None, *,
                       timeout: float = 16.0) -> EditExplosionDialog:
        if name is not None:
            self.select(name)
        self.click_action("Edit Explosion", settle=0.6)
        dlg = EditExplosionDialog.wait_open(self.op, timeout=timeout)
        if dlg is None:
            raise LookupError("Edit Explosion dialog did not open")
        return dlg

    def create_traceline(self, name: str | None = None, *,
                         timeout: float = 16.0) -> TracelinesDialog:
        if name is not None:
            self.select(name)
        self.click_action("Create Traceline", settle=0.6)
        dlg = TracelinesDialog.wait_open(self.op, timeout=timeout)
        if dlg is None:
            raise LookupError("Tracelines dialog did not open")
        return dlg

    def show_in_work_view(self, name: str | None = None) -> None:
        if name is not None:
            self.select(name)
        self.click_action("Show Explosion in Work View", settle=1.2)

    def hide_in_visible_view(self, name: str | None = None) -> None:
        if name is not None:
            self.select(name)
        self.click_action("Hide Explosion in Visible View", settle=1.2)

    def delete_explosion(self, name: str | None = None) -> None:
        if name is not None:
            self.select(name)
        self.click_action("Delete Explosion", settle=1.0)
        # NX may ask for a confirmation.
        try:
            full = self.op.ocr(full_screen=True)
        except Exception:
            full = []
        for label in ("Yes", "OK"):
            hit = next((line for line in full
                        if _key(line.text) == _key(label)), None)
            if hit is not None:
                self.op.click(int(hit.center[0]), int(hit.center[1]))
                self.op.wait(1.2)
                break

    def information(self, name: str | None = None) -> ExplosionInformation:
        if name is not None:
            self.select(name)
        self.click_action("Information", settle=0.8)
        window = _wait_window(self.op, INFORMATION_TITLE, timeout=6.0)
        if window is None:
            raise LookupError("Explosion Information window did not open")
        return ExplosionInformation(self.op, window)

    # ------------------------------------------------------------- row menu
    def context_menu(self, name: str) -> list[str]:
        line = self.select(name)
        self.window.focus()
        self.op.right_click(int(line.center[0]), int(line.center[1]))
        self.op.wait(1.0)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        allowed = {_key(item): item for item in ROW_MENU_ITEMS}
        found: list[str] = []
        for other in sorted(full, key=lambda item: (item.y, item.x)):
            if not (rect.x + 40 <= other.x <= rect.x + 320):
                continue
            if not (line.y - 15 <= other.y <= line.y + 260):
                continue
            canonical = allowed.get(_key(other.text))
            if canonical is not None and canonical not in found:
                found.append(canonical)
        return found

    def context_action(self, name: str, action: str) -> None:
        canonical = next((item for item in ROW_MENU_ITEMS
                          if _key(item) == _key(action)), None)
        if canonical is None:
            raise ValueError("unknown Explosions row action: %r" % action)
        # Resolve the row before the menu covers the list (its items sit on the
        # same x range as the Name column).
        line = self.row_line(name)
        self.context_menu(name)
        full = self.op.ocr(full_screen=True)
        rect = self.window.rect
        hit = None
        for other in sorted(full, key=lambda item: (item.y, item.x)):
            if not (rect.x + 40 <= other.x <= rect.x + 320):
                continue
            if not (line.y - 15 <= other.y <= line.y + 260):
                continue
            if _key(other.text) == _key(canonical):
                hit = other
                break
        if hit is None:
            raise LookupError("row menu item %r not found" % canonical)
        self.op.click(int(hit.center[0]), int(hit.center[1]))
        self.op.wait(1.0)

    def rename(self, name: str, new_name: str) -> None:
        self.context_action(name, "Rename Explosion")
        # The Name cell is now an inline editor with its text selected.  Do not
        # focus the panel window here: that would leave the editor and let the
        # following Delete key press act on the selected explosion row.
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        paste = getattr(self.op, "paste_text", None)
        if callable(paste):
            paste(str(new_name))
        else:
            self.op.type_text(str(new_name))
        self.op.wait(0.25)
        self.op.chord("enter")
        self.op.wait(0.9)

    def close(self) -> None:
        try:
            line = self.find("Close")
        except LookupError:
            return
        self._click(line, settle=0.6)


__all__ = [
    "EDIT_EXPLOSION_TITLE",
    "EXPLOSION_TYPES",
    "EXPLOSIONS_TITLE",
    "INFORMATION_TITLE",
    "PANEL_ACTIONS",
    "ROW_MENU_ITEMS",
    "TRACELINES_TITLE",
    "EditExplosionDialog",
    "ExplosionDialog",
    "ExplosionInformation",
    "ExplosionsPanel",
    "TracelinesDialog",
]
