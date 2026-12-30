"""Objects for the NX 2606 **Replace Component** command (Assemblies).

``Replace Component`` is an Assemblies command.  On NX 2606 it opens a
right-docked panel titled ``Replace Component`` (322 px wide, 824 px tall by
default; 912 px with Settings expanded and 978 px with Component Properties
expanded).  It is reached from **Assemblies > Base > More > Replace Component**
or the ``Ctrl+Space`` command search (query ``Replace Component``).

The panel is wrapped as objects::

    from nxoperator import NXOperator

    op = NXOperator()
    dlg = op.open_replace_component()
    dlg.component_to_replace.select_at(850, 550)   # Component To Replace
    dlg.replacementPart.select_loaded("nx_ac_cap.prt")  # Loaded Parts row
    dlg.settings.expand()
    dlg.settings.replace_all_occurrences.enable()
    dlg.settings.component_properties.expand()
    dlg.settings.component_properties.name_option.set_mode("Original")
    dlg.settings.component_properties.reference_set.set_mode("MODEL")
    dlg.footer.ok()

Stages and controls observed on NX 2606 (1832x1026, English UI):

* **Component To Replace** - ``Select Component (n)`` viewport picker (multi
  select); ``Component To Replace`` group.  An empty viewport click clears the
  selection, and an empty pick while the picker is armed can dismiss the
  command.
* **Replacement Part** - ``Select Part (n)`` picker.  The selected part is
  taken from **Loaded Parts** (columns ``File Name`` / ``Description``) or
  from **Unloaded Parts**.  ``Search`` filters the loaded rows (case
  insensitive substring; the current replacement selection is cleared when
  the selected row disappears).  ``View Style`` offers ``Medium`` / ``Tile`` /
  ``Small`` / ``Extra Small`` / ``List`` / ``Show Shortcuts``.  Changing the
  view style clears the current replacement selection.  ``Browse`` (folder
  icon) opens the NX ``Part Name`` file dialog; a chosen part is added to
  **Unloaded Parts** (not loaded yet).  Clicking an unloaded row and pressing
  Enter (the default OK action) replaces with it.
* **Settings** - ``Maintain Relationships`` (checked by default),
  ``Replace All Occurrences in Assembly`` (unchecked by default; with a
  component used twice NX shows the information alert ``Component to replace
  is used at 2 places in current assembly``), and the collapsible
  ``Component Properties`` group.
* **Component Properties** - ``Name Option`` (``Maintain`` / ``Original`` /
  ``As Specified``), ``Component Name`` (editable when the name option is not
  ``Original``; default is the replacement part name in upper case, e.g.
  ``NX_AC_CAP``), ``Reference Set`` (``Maintain`` / ``MODEL`` /
  ``Entire Part`` / ``Empty``) and ``Layer Option`` (``Maintain`` /
  ``Original`` / ``Work`` / ``As Specified``).  Choosing
  ``Name Option = Original`` removes the editable Component Name row.
* **Footer** - ``OK`` / ``Apply`` / ``Cancel``.  The title bar only carries
  ``?`` (Help) and ``X``; there is no gear menu, favourite or Reset.
* **Alerts** - a floating ``Alert Dialog`` at the bottom right.  Observed
  texts: ``Replacement part is not a version of component to replace.``
  (an unrelated replacement part is allowed) and ``Component to replace is
  used at 2 places in current assembly``.  The status bar prompts
  ``Select components to replace``, ``Select replacement part`` and shows
  ``selected - total N`` / ``total N``.

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialog,
    TrimFooter,
    TrimFold,
    TrimMenu,
    TrimSelection,
    _TrimPart,
    _count_of,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "REPLACE_COMPONENT_TITLE",
    "REPLACE_COMPONENT_ENTRY",
    "REPLACE_NAME_OPTIONS",
    "REPLACE_REFERENCE_SET_OPTIONS",
    "REPLACE_LAYER_OPTIONS",
    "REPLACE_VIEW_STYLES",
    "REPLACE_PROMPTS",
    "REPLACE_ALERTS",
    "REPLACE_FOOTER_BUTTONS",
    "REPLACE_PART_NAME_TITLE",
    "ReplaceComponentDialog",
    "ComponentSelection",
    "ReplacementPart",
    "LoadedPartsList",
    "UnloadedPartsList",
    "PartNameDialog",
    "ReplaceSettings",
    "ReplaceCheck",
    "ComponentProperties",
    "ComponentNameField",
    "ReplaceFooter",
]

REPLACE_COMPONENT_TITLE = "Replace Component"
REPLACE_COMPONENT_ENTRY = "Assemblies > Base > More > Replace Component / Ctrl+Space search"
REPLACE_PART_NAME_TITLE = "Part Name"

REPLACE_NAME_OPTIONS = ("Maintain", "Original", "As Specified")
REPLACE_REFERENCE_SET_OPTIONS = ("Maintain", "MODEL", "Entire Part", "Empty")
REPLACE_LAYER_OPTIONS = ("Maintain", "Original", "Work", "As Specified")
REPLACE_VIEW_STYLES = ("Medium", "Tile", "Small", "Extra Small", "List", "Show Shortcuts")
REPLACE_FOOTER_BUTTONS = ("OK", "Apply", "Cancel")

REPLACE_PROMPTS = {
    "component": "Select components to replace",
    "replacement": "Select replacement part",
}

REPLACE_ALERTS = {
    "version": "Replacement part is not a version of component to replace.",
    "occurrences": "Component to replace is used at %d places in current assembly",
}


def _current_replace_window() -> Window | None:
    return next((w for w in windows()
                 if w.process == "ugraf.exe"
                 and w.title.strip() == REPLACE_COMPONENT_TITLE), None)


class ComponentSelection(TrimSelection):
    """The ``Select Component (n)`` row of Component To Replace."""

    def attach(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Add one more component to the selection (does not clear others)."""
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > 0:
                break
            self.op.wait(0.4)
            value = self.count()
        return value

    def deselect_at(self, x: int, y: int, *, settle: float = 0.8) -> int:
        """Remove one selected component with a real Shift+click."""
        self.op.modified_click(x, y, modifiers=("shift",))
        self.op.wait(max(settle, 0.8))
        return self.count()

    def clear(self) -> None:
        """Reset the selection.

        The docked panel has no working "clear all" icon (the X at the row
        edge only toggles the picker; Escape closes the whole command), so
        the reliable reset is Cancel + reopen the command.
        """
        self.dialog.reset_selection()


class LoadedPartsList(_TrimPart):
    """The Loaded Parts table (File Name / Description)."""

    def _header_y(self, needle: str = "File Name") -> int:
        line = self.find(needle, contains=True)
        return line.y

    def rows(self, *, lines: Sequence["OcrLine"] | None = None) -> list[str]:
        source = self.lines() if lines is None else list(lines)
        top = next((l.y for l in source if _label_key(l.text) == _label_key("File Name")), None)
        bottom = next((l.y for l in source if _label_key(l.text) == _label_key("Unloaded Parts")), None)
        if top is None:
            return []
        bottom = bottom if bottom is not None else self.window.rect.y + self.window.rect.height
        names: list[str] = []
        for line in sorted(source, key=lambda l: (l.y, l.x)):
            text = line.text.strip()
            if (top < line.y < bottom and line.x < self.window.rect.x + 140
                    and re.search(r"\.prt$", text, re.IGNORECASE)):
                names.append(text)
        return names

    def row(self, name: str, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = name.strip().lower()
        source = self.lines() if lines is None else list(lines)
        top = next((l.y for l in source if _label_key(l.text) == _label_key("File Name")), None) or 0
        bottom = next((l.y for l in source if _label_key(l.text) == _label_key("Unloaded Parts")), None) \
            or self.window.rect.y + self.window.rect.height
        for line in sorted(source, key=lambda l: (l.y, l.x)):
            text = line.text.strip().lower()
            if (top < line.y < bottom and line.x < self.window.rect.x + 140
                    and (text == wanted or wanted in text
                         or (text.endswith(".prt") and text in wanted))):
                return line
        raise LookupError("Loaded Parts row %r not found; rows: %s"
                          % (name, ", ".join(self.rows(source))))

    def exists(self, name: str) -> bool:
        try:
            self.row(name)
            return True
        except LookupError:
            return False

    def select(self, name: str, *, settle: float = 1.0) -> "OcrLine":
        line = self.row(name)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return line


class UnloadedPartsList(_TrimPart):
    """The Unloaded Parts list below Loaded Parts."""

    def rows(self, *, lines: Sequence["OcrLine"] | None = None) -> list[str]:
        source = self.lines() if lines is None else list(lines)
        top = next((l.y for l in source if _label_key(l.text) == _label_key("Unloaded Parts")), None)
        bottom = next((l.y for l in source if _label_key(l.text) == _label_key("Browse")), None)
        if top is None:
            return []
        bottom = bottom if bottom is not None else self.window.rect.y + self.window.rect.height
        names: list[str] = []
        for line in sorted(source, key=lambda l: (l.y, l.x)):
            text = line.text.strip()
            if (top < line.y < bottom and line.x < self.window.rect.x + 140
                    and re.search(r"\.prt$", text, re.IGNORECASE)):
                names.append(text)
        return names

    def row(self, name: str, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = name.strip().lower()
        source = self.lines() if lines is None else list(lines)
        top = next((l.y for l in source if _label_key(l.text) == _label_key("Unloaded Parts")), None) or 0
        bottom = next((l.y for l in source if _label_key(l.text) == _label_key("Browse")), None) \
            or self.window.rect.y + self.window.rect.height
        for line in sorted(source, key=lambda l: (l.y, l.x)):
            text = line.text.strip().lower()
            if (top < line.y < bottom and line.x < self.window.rect.x + 140
                    and (text == wanted or wanted in text)):
                return line
        raise LookupError("Unloaded Parts row %r not found; rows: %s"
                          % (name, ", ".join(self.rows(source))))

    def exists(self, name: str) -> bool:
        try:
            self.row(name)
            return True
        except LookupError:
            return False

    def select(self, name: str, *, settle: float = 0.8) -> "OcrLine":
        """Highlight an unloaded row.  Follow with ``footer.ok()`` (Enter also
        activates the highlighted part for the default OK action)."""
        line = self.row(name)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)
        return line


class PartNameDialog(_TrimPart):
    """The NX ``Part Name`` file dialog opened by Browse (folder icon)."""

    TITLE = REPLACE_PART_NAME_TITLE

    def __init__(self, dialog: "ReplaceComponentDialog", window: Window) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = window

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return self.op.ocr(window=self.window)

    @classmethod
    def wait(cls, op: "NXOperator", dialog: "ReplaceComponentDialog",
             timeout: float = 30.0) -> "PartNameDialog":
        deadline = time.time() + max(timeout, 5.0)
        window = None
        while time.time() < deadline:
            window = next((w for w in windows()
                           if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE), None)
            if window is not None:
                # The dialog paints its controls asynchronously ("Building
                # File Selection Dialog"); wait until the file name row is
                # readable before handing it out.
                for _attempt in range(40):
                    lines = op.ocr(window=window)
                    if any("文件名" in l.text or "file name" in l.text.lower() for l in lines):
                        return cls(dialog, window)
                    op.wait(0.4)
                return cls(dialog, window)
            op.wait(0.3)
        raise RuntimeError("Part Name dialog did not appear")

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def _filename_line(self) -> "OcrLine | None":
        for line in self.lines():
            text = line.text.lower()
            if "文件名" in text or "file name" in text:
                return line
        return None

    def filename(self) -> str | None:
        line = self._filename_line()
        if line is None:
            return None
        value = self._value_line(line)
        return value.text.strip() if value is not None else None

    def set_filename(self, path: str, *, settle: float = 0.4) -> None:
        line = self._filename_line()
        self.refresh()
        rect = self.window.rect
        if line is not None:
            x = min(rect.x + 360, rect.x + rect.width - 20)
            y = line.center[1]
        else:
            x = rect.x + 360
            y = rect.y + 452
        self.op.click(x, y)
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(path)
        self.op.wait(settle)

    def ok(self, *, settle: float = 4.0) -> None:
        line = self.find("OK")
        self.op.click(*line.center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 0.8) -> None:
        line = self.find("Cancel")
        self.op.click(*line.center)
        self.op.wait(settle)


class ReplacementPart(_TrimPart):
    """The Replacement Part group: Select Part, Loaded/Unloaded lists, Search,
    View Style and Browse."""

    def __init__(self, dialog: "ReplaceComponentDialog") -> None:
        super().__init__(dialog)
        self.selection = TrimSelection(dialog, "Select Part", "SelectPart")
        self.loaded_parts = LoadedPartsList(dialog)
        self.unloaded_parts = UnloadedPartsList(dialog)
        self.search = SearchField(dialog)
        self.view_style = TrimChoice(dialog, "View Style", REPLACE_VIEW_STYLES,
                                     y_span=190, x_frac=0.40)

    def count(self) -> int:
        return self.selection.count()

    def select_loaded(self, name: str, *, settle: float = 1.0) -> "OcrLine":
        line = self.loaded_parts.select(name, settle=settle)
        return line

    def select_unloaded(self, name: str, *, settle: float = 0.8) -> "OcrLine":
        return self.unloaded_parts.select(name, settle=settle)

    def browse(self) -> PartNameDialog:
        self.window.focus()
        rect = self.window.rect
        # The Browse row moves down/up as Settings and Component Properties
        # expand (824 / 912 / 978 px panel heights); locate its OCR row.
        line = self.find("Browse")
        self.op.click(rect.x + rect.width - 27, line.center[1])
        self.op.wait(2.0)
        return PartNameDialog.wait(self.op, self.dialog)

    def browse_to(self, path: str, *, settle: float = 3.0) -> str:
        """Browse to ``path``; the chosen part lands in Unloaded Parts."""
        file_dialog = self.browse()
        file_dialog.set_filename(path)
        file_dialog.ok(settle=settle)
        self.refresh()
        return path


class SearchField(_TrimPart):
    """The Loaded Parts search filter."""

    def line(self) -> "OcrLine":
        return self.find("Search", contains=True)

    def text(self) -> str | None:
        line = self.line()
        raw = line.text.strip()
        if raw.lower().startswith("search") and len(raw) > len("Search"):
            return raw[len("Search"):].strip().rstrip("X").strip()
        value = self._value_line(line)
        if value is None:
            return ""
        text = value.text.strip()
        if text.lower().startswith("search"):
            text = text[len("search"):].strip()
        if text in ("X", "x"):
            return ""
        return text

    def _clear_field(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(min(self.window.rect.x + 150, int(line.x + 100)), line.center[1])
        self.op.wait(0.2)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)

    def set(self, text: str, *, settle: float = 0.8) -> None:
        self._clear_field()
        if text:
            self.op.type_text(text)
        self.op.wait(settle)

    def clear(self, *, settle: float = 0.8) -> None:
        self.set("", settle=settle)

    set_search = set


class ReplaceCheck(TrimCheck):
    """Checkbox of the Replace Component panel.

    The panel checkboxes sit at the far left edge of the docked window and
    the editable label text starts only a few pixels to their right.  The
    generic Trim Check samples ``line.x + 2`` which catches the first
    antialiased letter and falsely reports "checked"; this subclass samples
    only the box glyph left of the text and toggles by clicking the label.
    """

    _CHECK_CHARS = ("☑", "√", "✓", "✔")

    def checked(self) -> bool:
        line = self.line()
        if any(ch in line.text for ch in self._CHECK_CHARS):
            return True
        shot = None
        screenshot = getattr(self.op, "screenshot", None)
        if callable(screenshot):
            try:
                shot = screenshot(window=self.window)
            except Exception:
                shot = None
        rect = self.window.rect
        x0 = max(rect.x + 4, line.x - 32)
        x1 = min(rect.x + rect.width - 1, line.x - 3)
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
                # The tick is dark teal: (0,121,147) / (77,161,179) /
                # (124,186,199).  After a click the checkbox also gets a
                # pale focus fill (209,255,242); its blue-red difference is
                # only ~33, while the tick's is 60+, so require b-r >= 55.
                if g >= 120 and b >= 120 and (b - r) >= 55:
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        line = self.line()
        self.window.focus()
        self.op.click(line.center[0], line.center[1])
        self.op.wait(0.55)


class ComponentNameField(_TrimPart):
    """The editable Component Name row inside Component Properties."""

    LABEL = "Component Name"

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.LABEL, lines=lines)

    def exists(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        return self._value_line(self.line(lines=source), lines=source)

    def value(self) -> str | None:
        line = self.value_line()
        if line is None:
            return None
        # A visible text caret is sometimes read as a trailing "|".
        return line.text.strip().rstrip("|").strip()

    def set(self, text: str, *, settle: float = 0.6) -> None:
        line = self.value_line()
        if line is None:
            raise LookupError("Component Name value row is not visible")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.25)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(text))
        self.op.wait(settle)


class ComponentProperties(_TrimPart):
    """The collapsible Component Properties group inside Settings."""

    LABEL = "Component Properties"

    def __init__(self, dialog: "ReplaceComponentDialog") -> None:
        super().__init__(dialog)
        self.name_option = TrimChoice(dialog, "Name Option", REPLACE_NAME_OPTIONS,
                                      y_span=200)
        self.component_name = ComponentNameField(dialog)
        self.reference_set = TrimChoice(dialog, "Reference Set",
                                        REPLACE_REFERENCE_SET_OPTIONS, y_span=200)
        self.layer_option = TrimChoice(dialog, "Layer Option", REPLACE_LAYER_OPTIONS,
                                       y_span=200)

    def header(self) -> "OcrLine":
        return self.find(self.LABEL)

    def expanded(self) -> bool:
        try:
            self.find("Name Option")
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.9)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def values(self) -> dict[str, str | None]:
        if not self.expanded():
            return {"expanded": False}
        return {
            "expanded": True,
            "name_option": self.name_option.value(),
            "component_name": self.component_name.value(),
            "reference_set": self.reference_set.value(),
            "layer_option": self.layer_option.value(),
        }


class ReplaceSettings(_TrimPart):
    """The Settings group: Maintain Relationships, Replace All Occurrences,
    Component Properties."""

    def __init__(self, dialog: "ReplaceComponentDialog") -> None:
        super().__init__(dialog)
        self._fold = TrimFold(dialog, "Settings")
        self.maintain_relationships = ReplaceCheck(dialog, "Maintain Relationships")
        self.maintain_relationships_check = self.maintain_relationships
        self.replace_all_occurrences = ReplaceCheck(
            dialog, "Replace All Occurrences in Assembly")
        self.component_properties = ComponentProperties(dialog)

    def header(self) -> "OcrLine":
        return self.find("Settings")

    def expanded(self) -> bool:
        try:
            self.find("Maintain Relationships")
            return True
        except LookupError:
            return False

    def expand(self) -> None:
        if not self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.8)

    def collapse(self) -> None:
        if self.expanded():
            self.window.focus()
            self.op.click(*self.header().center)
            self.op.wait(0.7)

    def values(self) -> dict[str, bool | str | None]:
        if not self.expanded():
            return {"expanded": False}
        return {
            "expanded": True,
            "maintain_relationships": self.maintain_relationships.checked(),
            "replace_all_occurrences": self.replace_all_occurrences.checked(),
            "component_properties": self.component_properties.values(),
        }


class ReplaceFooter(TrimFooter):
    """Footer OK / Apply / Cancel of the Replace Component panel."""

    def ok(self) -> None:
        super().ok()

    def apply(self) -> None:
        super().apply()

    def cancel(self) -> None:
        super().cancel()


class ReplaceComponentDialog(TrimDialog):
    """The whole NX 2606 **Replace Component** panel."""

    TITLE = REPLACE_COMPONENT_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.component_to_replace = ComponentSelection(
            self, "Select Component", "SelectComponent")
        self.component = self.component_to_replace
        self.replacement_part = ReplacementPart(self)
        self.replacementPart = self.replacement_part
        self.loaded_parts = self.replacement_part.loaded_parts
        self.unloaded_parts = self.replacement_part.unloaded_parts
        self.settings = ReplaceSettings(self)
        self.footer = ReplaceFooter(self)
        self._search = self.replacement_part.search

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 30.0) -> "ReplaceComponentDialog":
        existing = _current_replace_window()
        if existing is None:
            op.focus()
            op.wait(0.3)
            # Ctrl+Space command search; the first result is the command row.
            op.chord("ctrl+space")
            op.wait(1.0)
            op.type_text(cls.TITLE)
            op.wait(2.8)
            lines = op.ocr(full_screen=True)
            cands = [l for l in lines
                     if l.center[0] > 1200 and 55 < l.center[1] < 320
                     and _label_key(l.text) == _label_key(cls.TITLE)]
            if cands:
                op.click(*sorted(cands, key=lambda l: l.center[1])[0].center)
            else:
                op.key("escape")
                op.wait(0.3)
                op.invoke_search_command(cls.TITLE)
        deadline = time.time() + max(timeout, 10.0)
        while time.time() < deadline:
            existing = _current_replace_window()
            if existing is not None:
                existing.focus()
                op.wait(0.4)
                return cls(op, existing)
            op.wait(0.3)
        raise RuntimeError("Replace Component panel did not appear")

    def exists(self) -> bool:
        return _current_replace_window() is not None

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def title(self) -> str:
        self.refresh()
        return self.window.title.strip()

    # --------------------------------------------------------------- picking
    def select_component(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Pick one component in the viewport (replaces the selection with it)."""
        return self.component_to_replace.select_at(x, y, settle=settle)

    def add_component(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.component_to_replace.attach(x, y, settle=settle)

    def clear_components(self) -> None:
        self.component_to_replace.clear()

    def deselect_component(self, x: int, y: int) -> int:
        return self.component_to_replace.deselect_at(x, y)

    def reset_selection(self) -> "ReplaceComponentDialog":
        """Cancel and reopen the panel (clears the selection reliably)."""
        if self.exists():
            self.footer.cancel()
            self.op.wait(0.7)
        fresh = ReplaceComponentDialog.open(self.op)
        self.window = fresh.window
        return self

    def select_part(self, name: str) -> "OcrLine":
        return self.replacement_part.select_loaded(name)

    def select_unloaded_part(self, name: str) -> "OcrLine":
        return self.replacement_part.select_unloaded(name)

    def browse(self) -> PartNameDialog:
        return self.replacement_part.browse()

    def browse_to(self, path: str) -> str:
        return self.replacement_part.browse_to(path)

    # ---------------------------------------------------------------- status
    def _status_lines(self) -> list["OcrLine"]:
        lines = self.op.ocr(region=(0, 935, 1832, 55))
        return sorted([line for line in lines if 940 <= line.y < 985],
                      key=lambda item: (item.y, item.x))

    def status(self) -> str | None:
        parts = [line.text.strip() for line in self._status_lines() if line.text.strip()]
        return " | ".join(parts) if parts else None

    def prompt(self) -> str | None:
        lines = self._status_lines()
        for prompt in REPLACE_PROMPTS.values():
            if any(prompt in line.text for line in lines):
                return prompt
        left = [line.text.strip() for line in lines
                if line.x < 700 and line.text.strip()]
        return " ".join(left) if left else None

    def selection_total(self) -> int | None:
        text = self.status() or ""
        match = re.search(r"total\s+(\d+)", text, re.IGNORECASE)
        return int(match.group(1)) if match else None

    def alert_text(self) -> str | None:
        """Read the floating Alert Dialog text (does not dismiss it)."""
        alert = next((w for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip() == "Alert Dialog"), None)
        if alert is None:
            return None
        texts = [line.text.strip() for line in self.op.ocr(window=alert)
                 if line.text.strip()
                 and line.center[1] > alert.rect.y + 32
                 and line.text.strip() not in ("Alerts", "Windows", "x", "×")
                 and "转到" not in line.text]
        return " ".join(texts) if texts else None

    def close_alerts(self) -> None:
        alert = next((w for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip() == "Alert Dialog"), None)
        if alert is not None:
            self.op.click(alert.rect.x + alert.rect.width - 15,
                          alert.rect.y + 12)
            self.op.wait(0.4)

    # --------------------------------------------------------------- actions
    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def help(self) -> None:
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 85, window.rect.y + 13)
        self.op.wait(0.6)

    def close_titlebar(self) -> None:
        window = self.refresh()
        self.op.click(window.rect.x + window.rect.width - 18, window.rect.y + 13)
        self.op.wait(0.6)
