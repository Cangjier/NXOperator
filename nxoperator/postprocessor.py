"""Objects for the NX 2606 CAM **Post Process** dialog.

The command is enabled in Manufacturing after an operation with a generated
tool path is selected.  It converts the operation's tool path into an NC
program through one of five built-in postprocessors (or a browsed ``.pui``
postprocessor) and writes the result to disk.  This module drives the visible
dialog through OCR, pointer and keyboard input only::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    post = op.open_postprocess()
    post.postprocessors.select("MILL_3_AXIS")
    post.output_settings.expand()
    post.output_settings.units.set("Inch")
    post.output_files.extension.set("nc")
    output_file = post.output_files.browse_output()
    output_file.choose(r"C:\\temp\\post_fixture.nc")
    result = post.apply_and_wait()
    print(result.listing)

Observed NX 2606 layout (1832x1026 desktop, dialog at x=1230, width 322):

* **Postprocessors** - a five-row list: ``MILL_3_AXIS``, ``MILL_4_AXIS``,
  ``MILL_5_AXIS``, ``LATHE_2_AXIS`` and ``MILLTURN``; a ``Browse for a
  Postprocessor`` button opens the ``Open Postprocessor`` picker (``*.pui``);
  ``Post Hub`` expands to ``Browse Online for a Postprocessor`` (an embedded
  Siemens login page) and ``Install Postprocessor`` (an ``Install
  Postprocessor`` file picker with ``Navigate to: Work Part Location`` and
  ``Install Local``).
* **Output Settings** - collapsible group with four choices: ``Units``
  (Post Defined / Inch / Metric/PART), ``Output Warnings`` (Post Defined / On
  / Off), ``Review Tools`` (Post Defined / On / Off / Inspect Tool) and
  ``Output Ball Center`` (Off / On).
* **Output Files** - read-only ``File Name`` (derived from the part) and
  ``Output Directory``, editable ``File Extension`` (default ``ptp``), the
  ``Browse for an Output File or Directory`` button opening ``NC Output
  Specification``, and ``List Output`` which prints the NC listing in an
  ``Information`` window.
* **Footer** - OK, Apply and Cancel.  Apply/OK run the postprocessor and leave
  an ``Information`` window; OK also closes the Postprocess dialog.  Cancel
  closes the dialog without writing a file.
* **Title bar / gear** - Reset and Help buttons; the gear menu offers
  ``Postprocess (Less)`` / ``Postprocess (More)``, Save Favorite (disabled),
  Save Favorite As..., Collapse Dialog, Reset and Help (F1).

The NX 2606 ``MILL_3_AXIS`` postprocessor rejects a tool whose Tool Number is
zero with a ``Postprocessor error message`` popup ("Tool number is missing at
the MILL definition. Please verify.").  The popup can be dismissed and NX
still writes the file, but the resulting program contains ``T00``/``H0``.
Set the tool's Tool Number and Adjust Register before posting for a clean
program.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Iterable, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "POSTPROCESS_TITLE",
    "POSTPROCESS_BUILTIN_NAMES",
    "POSTPROCESS_UNITS",
    "POSTPROCESS_WARNINGS",
    "POSTPROCESS_REVIEW_TOOLS",
    "POSTPROCESS_BALL_CENTER",
    "POSTPROCESS_GEAR_ITEMS",
    "POSTPROCESS_LESS_ITEMS",
    "POSTPROCESS_MORE_ITEMS",
    "POSTPROCESS_ACTIONS",
    "PostProcessList",
    "PostProcessChoice",
    "PostProcessCheck",
    "PostProcessOutputSettings",
    "PostProcessOutputFiles",
    "PostProcessPostHub",
    "PostProcessFooter",
    "PostProcessDialogOptions",
    "OpenPostprocessorDialog",
    "InstallPostprocessorDialog",
    "NcOutputSpecificationDialog",
    "PostProcessResult",
    "PostProcessDialog",
    "open_postprocess",
]

POSTPROCESS_TITLE = "Postprocess"
POSTPROCESS_BUILTIN_NAMES = (
    "MILL_3_AXIS", "MILL_4_AXIS", "MILL_5_AXIS", "LATHE_2_AXIS", "MILLTURN",
)
POSTPROCESS_UNITS = ("Post Defined", "Inch", "Metric/PART")
POSTPROCESS_WARNINGS = ("Post Defined", "On", "Off")
POSTPROCESS_REVIEW_TOOLS = ("Post Defined", "On", "Off", "Inspect Tool")
POSTPROCESS_BALL_CENTER = ("Off", "On")
POSTPROCESS_GEAR_ITEMS = (
    "Postprocess (Less)", "Postprocess (More)", "Save Favorite",
    "Save Favorite As...", "Collapse Dialog", "Reset", "Help",
)
POSTPROCESS_LESS_ITEMS = (
    "Postprocessors", "Browse for a Postprocessor", "Output Files",
    "File Name", "File Extension", "Output Directory",
    "Browse for an Output File or Directory", "List Output", "OK", "Apply",
    "Cancel",
)
POSTPROCESS_MORE_ITEMS = (
    "Post Hub", "Browse Online for a Postprocessor", "Install Postprocessor",
    "Output Settings", "Units", "Output Warnings", "Review Tools",
    "Output Ball Center",
)
POSTPROCESS_ACTIONS = ("ok", "apply", "cancel")


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9%/.]+", "", (text or "").lower())


def _norm(text: str) -> str:
    return " ".join((text or "").replace("×", "x").split())


def _canonical_option(text: str | None, options: Sequence[str]) -> str | None:
    """Return the matching option spelling; tolerate the common OCR ``HO`` for Off."""
    if text is None:
        return None
    key = _key(text)
    for option in options:
        if _key(option) == key:
            return option
    aliases = {"ho": "off", "of": "off", "0ff": "off", "ons": "on"}
    key = aliases.get(key, key)
    for option in options:
        if _key(option) == key:
            return option
    return text.strip()


class _DialogPart:
    def __init__(self, dialog: "PostProcessDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    @property
    def window(self) -> Window:
        return self.dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()

    def _label(self, text: str, *, exact: bool = True) -> "OcrLine":
        wanted = _key(text)
        matches = [line for line in self.lines()
                   if (_key(line.text) == wanted if exact else wanted in _key(line.text))]
        if not matches:
            raise LookupError("Postprocess control label not found: %r" % text)
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]


class PostProcessChoice(_DialogPart):
    """A labelled drop-down; options are chosen through the real keyboard menu."""

    def __init__(self, dialog: "PostProcessDialog", label: str,
                 options: Sequence[str]) -> None:
        super().__init__(dialog)
        self.label = label
        self.options = tuple(options)

    def value(self) -> str | None:
        anchor = self._label(self.label)
        candidates = []
        for line in self.lines():
            if line.x < anchor.x + 35:
                continue
            if abs(line.y - anchor.y) <= 12 or 0 < line.y - anchor.y <= 35:
                candidates.append(line)
        if not candidates:
            return None
        candidates.sort(key=lambda item: (abs(item.y - anchor.y), item.x))
        return _canonical_option(candidates[0].text.strip(), self.options)

    def open(self, *, settle: float = 0.45) -> None:
        anchor = self._label(self.label)
        self.op.click(int(self.window.rect.x + 288), int(anchor.y + 6))
        self.op.wait(settle)

    def set(self, value: str, *, settle: float = 0.6) -> None:
        if value not in self.options:
            raise ValueError("%s must be one of %s" % (self.label, self.options))
        self.open()
        self.op.chord("home")
        for _ in range(self.options.index(value)):
            self.op.chord("down")
        self.op.chord("enter")
        self.op.wait(settle)


class PostProcessCheck(_DialogPart):
    """The ``List Output`` checkbox (OCR cannot read its tick; pixel probe used)."""

    def __init__(self, dialog: "PostProcessDialog", label: str,
                 *, bottom_offset: int | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.bottom_offset = bottom_offset

    def _row_y(self) -> int:
        """Top of the checkbox row.

        ``List Output`` is anchored 90 px above the bottom edge of the dialog
        and OCR frequently reads its caption as ``Litt p``/``Litt pu``.
        Anchoring by geometry makes the check independent of the OCR result
        and of whether Post Hub / Output Settings are expanded.
        """
        if self.bottom_offset is not None:
            return int(self.window.rect.y + self.window.rect.height - self.bottom_offset)
        return int(self._label(self.label).y)

    def click(self, *, settle: float = 0.7) -> None:
        self.op.click(int(self.window.rect.x + 22), int(self._row_y() + 10))
        self.op.wait(settle)

    toggle = click

    def is_checked(self) -> bool:
        """Read the tick with one small screen capture (true for a dark tick)."""
        top = self._row_y()
        rect = self.window.rect
        shot = self.op.screenshot(region=(rect.x + 19, top + 7, 10, 9))
        rgb = getattr(shot, "rgb", b"")
        for index in range(0, len(rgb) - 2, 3):
            r, g, b = rgb[index], rgb[index + 1], rgb[index + 2]
            if r < 175 and g < 175 and b < 185:
                return True
        return False

    def set(self, enabled: bool) -> bool:
        """Set the checkbox idempotently; return its previous state."""
        before = self.is_checked()
        if before != bool(enabled):
            self.click()
        return before


class PostProcessOutputSettings(_DialogPart):
    """The collapsible **Output Settings** group (four drop-downs)."""

    def __init__(self, dialog: "PostProcessDialog") -> None:
        super().__init__(dialog)
        self.units = PostProcessChoice(dialog, "Units", POSTPROCESS_UNITS)
        self.warnings = PostProcessChoice(dialog, "Output Warnings", POSTPROCESS_WARNINGS)
        self.review_tools = PostProcessChoice(dialog, "Review Tools", POSTPROCESS_REVIEW_TOOLS)
        self.output_ball_center = PostProcessChoice(
            dialog, "Output Ball Center", POSTPROCESS_BALL_CENTER)

    def is_expanded(self) -> bool:
        return any(_key(line.text) == "units" for line in self.lines())

    def expand(self, *, settle: float = 3.0) -> None:
        if not self.is_expanded():
            anchor = self._label("Output Settings")
            self.op.click(*anchor.center)
            self.op.wait(settle)

    def collapse(self, *, settle: float = 1.2) -> None:
        if self.is_expanded():
            anchor = self._label("Output Settings")
            self.op.click(*anchor.center)
            self.op.wait(settle)

    toggle = expand

    def values(self) -> dict[str, str | None]:
        return {
            "units": self.units.value(),
            "warnings": self.warnings.value(),
            "review_tools": self.review_tools.value(),
            "output_ball_center": self.output_ball_center.value(),
        }

    def reset(self) -> None:
        self.units.set("Post Defined")
        self.warnings.set("Post Defined")
        self.review_tools.set("Post Defined")
        self.output_ball_center.set("Off")

    def show_all(self) -> None:
        """Apply the non-default On/Inspect/Inch state used in documentation."""
        self.units.set("Inch")
        self.warnings.set("On")
        self.review_tools.set("Inspect Tool")
        self.output_ball_center.set("On")


class PostProcessOutputFiles(_DialogPart):
    """The **Output Files** group: file name, extension, directory, listing."""

    def __init__(self, dialog: "PostProcessDialog") -> None:
        super().__init__(dialog)
        self._extension_label = "File Extension"
        self.list_output = PostProcessCheck(dialog, "List Output", bottom_offset=90)

    def file_name(self) -> str | None:
        return self._value_below("File Name", low=15, high=42)

    @property
    def name(self) -> str | None:
        return self.file_name()

    def extension(self) -> str | None:
        anchor = self._label("File Extension")
        candidates = [line for line in self.lines()
                      if line.x > anchor.x + 70 and abs(line.y - anchor.y) <= 12]
        if not candidates:
            return None
        candidates.sort(key=lambda item: item.x)
        raw = candidates[0].text.strip()
        # NX's small anti-aliased edit caption is read as "ou" for "nc" by
        # Windows OCR; strip a trailing caret-like glyph from values such as
        # "ptp|" as well.
        cleaned = raw.strip("|").strip()
        return {"ou": "nc", "nu": "nc"}.get(cleaned.lower(), cleaned)

    def set_extension(self, value: str, *, settle: float = 0.6) -> None:
        anchor = self._label(self._extension_label)
        self.op.double_click(int(self.window.rect.x + 255), int(anchor.y + 6))
        self.op.wait(0.35)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(value))
        self.op.wait(0.25)
        self.op.chord("tab")
        self.op.wait(settle)

    def output_directory(self) -> str | None:
        return self._value_below("Output Directory", low=15, high=42)

    def _value_below(self, label: str, *, low: int, high: int) -> str | None:
        anchor = self._label(label)
        candidates = [line for line in self.lines()
                      if low <= line.y - anchor.y <= high
                      and self.window.rect.x + 8 <= line.x
                      <= self.window.rect.x + self.window.rect.width - 8]
        if not candidates:
            return None
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0].text.strip()

    def browse_output(self, *, timeout: float = 25.0) -> "NcOutputSpecificationDialog":
        anchor = self._label("Browse for an Output File or Directory")
        self.op.click(int(self.window.rect.x + 290), int(anchor.y + 12))
        window = _wait_window("NC Output Specification", timeout=timeout)
        return NcOutputSpecificationDialog(self.op, window)


class PostProcessPostHub(_DialogPart):
    """The collapsible **Post Hub** group and its two actions."""

    def is_expanded(self) -> bool:
        return any(_key(line.text) == "browseonlineforapostprocessor"
                   for line in self.lines())

    def expand(self, *, settle: float = 2.0) -> None:
        if not self.is_expanded():
            anchor = self._label("Post Hub")
            self.op.click(*anchor.center)
            self.op.wait(settle)

    def collapse(self, *, settle: float = 1.0) -> None:
        if self.is_expanded():
            anchor = self._label("Post Hub")
            self.op.click(*anchor.center)
            self.op.wait(settle)

    toggle = expand

    def browse_online(self, *, settle: float = 3.0) -> None:
        """Click Browse Online; NX opens an embedded Siemens Post Hub login tab."""
        self.expand()
        anchor = self._label("Browse Online for a Postprocessor")
        self.op.click(int(self.window.rect.x + 290), int(anchor.y + 11))
        self.op.wait(settle)

    def install_postprocessor(self, *, timeout: float = 25.0) -> "InstallPostprocessorDialog":
        self.expand()
        anchor = self._label("Install Postprocessor")
        self.op.click(int(self.window.rect.x + 290), int(anchor.y + 11))
        window = _wait_window("Install Postprocessor", timeout=timeout)
        return InstallPostprocessorDialog(self.op, window)


class PostProcessFooter(_DialogPart):
    """The OK / Apply / Cancel buttons of the Postprocess dialog."""

    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        matches = [line for line in self.lines() if _key(line.text) == wanted]
        if not matches:
            raise LookupError("Postprocess %s button not found" % label)
        return max(matches, key=lambda item: item.y)

    def click_ok(self, *, settle: float = 1.2) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def click_apply(self, *, settle: float = 1.2) -> None:
        self.op.click(*self._button("Apply").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.5) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel


class PostProcessDialogOptions(_DialogPart):
    """The title-bar gear menu, its radio modes and dialog commands."""

    def open_menu(self, *, settle: float = 0.6) -> None:
        self.op.click(int(self.window.rect.x + 12), int(self.window.rect.y + 11))
        self.op.wait(settle)

    def items(self) -> list[str]:
        present = []
        lines = list(self.op.ocr(full_screen=True))
        for item in POSTPROCESS_GEAR_ITEMS:
            wanted = _key(item)
            if any(_key(line.text) == wanted for line in lines):
                present.append(item)
        return present

    def choose(self, item: str, *, settle: float = 1.2) -> None:
        if item not in POSTPROCESS_GEAR_ITEMS:
            raise ValueError("unknown Postprocess gear item: %r" % item)
        self.open_menu()
        wanted = _key(item)
        lines = list(self.op.ocr(full_screen=True))
        match = next((line for line in lines if _key(line.text) == wanted), None)
        if match is None:
            raise LookupError("Postprocess gear item not found: %r" % item)
        self.op.click(*match.center)
        self.op.wait(settle)
        self.dialog.refresh()

    def mode(self) -> str:
        return "Less" if self.window.rect.height <= 480 else "More"

    def less(self) -> None:
        self.choose("Postprocess (Less)")

    def more(self) -> None:
        self.choose("Postprocess (More)")

    def collapse(self) -> None:
        self.choose("Collapse Dialog", settle=1.5)

    def reset(self) -> None:
        self.choose("Reset", settle=4.0)
        self.dialog.refresh()

    def save_favorite_as(self) -> None:
        self.choose("Save Favorite As...", settle=1.0)

    def help(self) -> None:
        self.choose("Help", settle=1.0)


class PostProcessList(_DialogPart):
    """The built-in postprocessor list, its browse button and browsing helpers."""

    def __init__(self, dialog: "PostProcessDialog") -> None:
        super().__init__(dialog)
        self._selected: str | None = None

    def visible_names(self) -> list[str]:
        lines = self.lines()
        out = []
        for name in POSTPROCESS_BUILTIN_NAMES:
            wanted = _key(name)
            hits = [line for line in lines if _key(line.text) == wanted
                    and self.window.rect.y + 45 <= line.y <= self.window.rect.y + 165]
            if hits:
                out.append((sorted(hits, key=lambda item: item.y)[0], name))
        out.sort(key=lambda pair: pair[0].y)
        return [name for _line, name in out]

    def names(self) -> list[str]:
        return self.visible_names()

    def select(self, name: str, *, settle: float = 0.7) -> None:
        if name not in POSTPROCESS_BUILTIN_NAMES:
            raise ValueError("unknown built-in postprocessor: %r" % name)
        wanted = _key(name)
        match = next((line for line in self.lines()
                      if _key(line.text) == wanted), None)
        if match is None:
            raise LookupError("postprocessor row not visible: %r" % name)
        self.op.click(*match.center)
        self.op.wait(settle)
        self._selected = name

    choose = select

    @property
    def selected(self) -> str | None:
        return self._selected

    def scroll(self, notches: int, *, settle: float = 0.6) -> None:
        self.op.scroll(notches, at=(int(self.window.rect.x + 100),
                                    int(self.window.rect.y + 100)))
        self.op.wait(settle)

    def browse_postprocessor(self, *, timeout: float = 25.0) -> "OpenPostprocessorDialog":
        anchor = self._label("Browse for a Postprocessor")
        self.op.click(int(self.window.rect.x + 290), int(anchor.y + 12))
        window = _wait_window("Open Postprocessor", timeout=timeout)
        return OpenPostprocessorDialog(self.op, window)


class _FileDialog:
    """Shared keyboard operations for an NX file picker (filename is focused)."""

    TITLE = ""

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return _window_lines(self.op, self.window)

    def set_path(self, path: str, *, settle: float = 0.5) -> None:
        self.op.chord("ctrl+a")
        self.op.wait(0.15)
        self.op.type_text(str(path))
        self.op.wait(settle)

    def ok(self, *, settle: float = 1.5) -> None:
        self.op.chord("enter")
        self.op.wait(settle)

    def cancel(self, *, settle: float = 1.0) -> None:
        self.op.chord("esc")
        self.op.wait(settle)

    close = cancel

    def choose(self, path: str, *, settle: float = 1.5) -> None:
        self.set_path(path)
        self.ok(settle=settle)


class OpenPostprocessorDialog(_FileDialog):
    """The ``Open Postprocessor`` picker opened by Browse for a Postprocessor."""

    TITLE = "Open Postprocessor"


class InstallPostprocessorDialog(_FileDialog):
    """The ``Install Postprocessor`` picker opened from Post Hub."""

    TITLE = "Install Postprocessor"


class NcOutputSpecificationDialog(_FileDialog):
    """The ``NC Output Specification`` picker opened by the Output Directory icon."""

    TITLE = "NC Output Specification"


@dataclass
class PostProcessResult:
    """What happened after Apply/OK, including warnings and the NC listing."""

    action: str
    dialog_open: bool
    information_open: bool = False
    listing: str = ""
    messages: list[str] = field(default_factory=list)
    overwritten: bool = False
    timed_out: bool = False


def _rect_contains(window: Window, line: "OcrLine", pad: int = 6) -> bool:
    rect = window.rect
    return (rect.x - pad <= line.x <= rect.x + rect.width + pad
            and rect.y - pad <= line.y <= rect.y + rect.height + pad)


def _window_lines(op: "NXOperator", window: Window, *, pad: int = 6) -> list["OcrLine"]:
    return [line for line in op.ocr(full_screen=True)
            if _rect_contains(window, line, pad)]


def _window_text(op: "NXOperator", window: Window) -> str:
    lines = _window_lines(op, window)
    lines.sort(key=lambda item: (item.y, item.x))
    return "\n".join(line.text.strip() for line in lines if line.text.strip())


def _wait_window(title: str, *, timeout: float = 20.0) -> Window:
    deadline = time.time() + timeout
    while time.time() < deadline:
        match = next((w for w in windows()
                      if w.process == "ugraf.exe" and w.title.strip() == title), None)
        if match is not None:
            return match
        time.sleep(0.4)
    raise LookupError("%s window did not open" % title)


class PostProcessDialog:
    """The NX 2606 CAM **Postprocess** dialog, exposed as control objects."""

    TITLE = POSTPROCESS_TITLE
    ERROR_TITLE = "Postprocessor error message"
    OVERWRITE_TITLE = "Output File"
    INFORMATION_TITLE = "Information"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.postprocessors = PostProcessList(self)
        self.post_hub = PostProcessPostHub(self)
        self.output_settings = PostProcessOutputSettings(self)
        self.output_files = PostProcessOutputFiles(self)
        self.footer = PostProcessFooter(self)
        self.dialog_options = PostProcessDialogOptions(self)

    # --------------------------------------------------------------- discovery
    @classmethod
    def _find(cls, op: "NXOperator" = None) -> Window | None:
        return next((w for w in windows()
                     if w.process == "ugraf.exe" and w.title.strip() == cls.TITLE
                     and w.rect.width >= 300), None)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "PostProcessDialog":
        """Return the dialog, clicking Post Process after an operation is selected.

        ``row`` optionally clicks the operation row first (e.g. the green-check
        FACE_MILL_MIDPASS row in the Machine Tool / Geometry view).  If a tool
        path is being regenerated the helper waits for ``Work in Progress`` and
        retries the ribbon icon until the dialog appears.
        """
        window = cls._find(op)
        if window is not None:
            return cls(op, window)
        op.focus()
        if row is not None:
            op.click(int(row[0]), int(row[1]))
            op.wait(1.5)
        deadline = time.time() + timeout
        while time.time() < deadline:
            window = cls._find(op)
            if window is not None:
                return cls(op, window)
            active = [w for w in windows() if w.process == "ugraf.exe"]
            if any(w.title.strip() == "Work in Progress" for w in active):
                op.wait(0.8)
                continue
            label = next((line for line in op.ocr(full_screen=True)
                          if _key(line.text) == "postprocess" and line.y < 145
                          and 500 <= line.x <= 950), None)
            if label is not None:
                op.click(int(label.x - 9), int(label.y + 7))
            else:
                op.click(760, 121)
            op.wait(1.4)
        raise LookupError(
            "Postprocess dialog did not open; select an operation with a generated "
            "tool path in the Manufacturing application first")

    def refresh(self) -> None:
        found = next((w for w in windows() if w.handle == self.window.handle), None)
        if found is None:
            found = self._find(self.op)
        if found is not None:
            self.window = found

    def is_open(self) -> bool:
        return self._find(self.op) is not None

    def lines(self) -> list["OcrLine"]:
        self.refresh()
        return _window_lines(self.op, self.window)

    # ------------------------------------------------------------- title bar
    def reset(self, *, settle: float = 4.0) -> None:
        self.op.click(int(self.window.rect.x + 256), int(self.window.rect.y + 11))
        self.op.wait(settle)
        self.refresh()

    def help(self, *, settle: float = 1.0) -> None:
        self.op.click(int(self.window.rect.x + 287), int(self.window.rect.y + 11))
        self.op.wait(settle)

    def close(self, *, settle: float = 1.0) -> None:
        self.op.click(int(self.window.rect.x + 306), int(self.window.rect.y + 11))
        self.op.wait(settle)

    def collapse(self) -> None:
        if self.window.rect.height > 40:
            self.dialog_options.collapse()
        self.refresh()

    def expand(self, *, settle: float = 1.0) -> None:
        self.refresh()
        if self.window.rect.height <= 40:
            self.op.double_click(int(self.window.rect.x + 110),
                                 int(self.window.rect.y + 12))
            self.op.wait(settle)
            self.refresh()

    # ----------------------------------------------------------- file pickers
    def browse_postprocessor(self, *, timeout: float = 25.0) -> OpenPostprocessorDialog:
        return self.postprocessors.browse_postprocessor(timeout=timeout)

    def browse_output(self, *, timeout: float = 25.0) -> NcOutputSpecificationDialog:
        return self.output_files.browse_output(timeout=timeout)

    def reset_output_settings(self) -> None:
        self.output_settings.expand()
        self.output_settings.reset()

    # ------------------------------------------------------------- execution
    def apply(self, *, settle: float = 1.0) -> None:
        self.footer.click_apply(settle=settle)

    def ok(self, *, settle: float = 1.0) -> None:
        self.footer.click_ok(settle=settle)

    def cancel(self, *, settle: float = 1.5) -> None:
        self.footer.cancel(settle=settle)

    def _answer_prompt(self, window: Window, *, accept: bool) -> None:
        window.focus()
        self.op.wait(0.25)
        rect = window.rect
        if window.title.strip() == self.OVERWRITE_TITLE:
            # The overwrite prompt's default OK is left of centre (Cancel is
            # the right button); NX's own OCR here reads "QK".
            x = rect.x + (48 if accept else 256)
            y = rect.y + 162
        else:
            x = rect.x + rect.width // 2
            y = rect.y + rect.height - 20
        self.op.click(int(x), int(y))
        self.op.wait(0.7)

    def wait_for_result(self, *, timeout: float = 150.0,
                        confirm_overwrite: bool = True,
                        accept_warnings: bool = True,
                        listing_timeout: float = 30.0) -> PostProcessResult:
        """Wait for Apply/OK to finish, recording prompts and the NC listing.

        Overwrite confirmation and postprocessor warnings are answered when
        their flags are true; otherwise their text is captured and the prompt
        is cancelled.  The ``Information`` window is left open for inspection.
        """
        started = time.time()
        messages: list[str] = []
        overwritten = False
        while time.time() - started < timeout:
            active = [w for w in windows()
                      if w.process == "ugraf.exe" and w.rect.width > 100]
            by_title = {w.title.strip(): w for w in active}
            if self.ERROR_TITLE in by_title:
                prompt = by_title[self.ERROR_TITLE]
                messages.append(_window_text(self.op, prompt))
                if not accept_warnings:
                    return PostProcessResult("ok", self.is_open(), False, "",
                                             messages, overwritten, False)
                self._answer_prompt(prompt, accept=False)
                continue
            if self.OVERWRITE_TITLE in by_title:
                prompt = by_title[self.OVERWRITE_TITLE]
                messages.append(_window_text(self.op, prompt))
                if not confirm_overwrite:
                    self._answer_prompt(prompt, accept=False)
                    self.op.wait(0.8)
                    return PostProcessResult("ok", self.is_open(), False, "",
                                             messages, False, False)
                self._answer_prompt(prompt, accept=True)
                overwritten = True
                continue
            if self.INFORMATION_TITLE in by_title:
                info = by_title[self.INFORMATION_TITLE]
                text = ""
                until = time.time() + listing_timeout
                while time.time() < until:
                    current = _window_text(self.op, info)
                    # Until the Information window has painted, OCR of its
                    # rectangle still sees the underlying Postprocess panel.
                    is_listing = any(marker in current for marker in (
                        "Tool Path Listing has", "G17", "G20", "G21"))
                    if is_listing:
                        text = current
                        break
                    if ("Postprocessors" not in current
                            and "Output Settings" not in current
                            and len(current) > len(text)):
                        text = current
                    self.op.wait(0.35)
                return PostProcessResult("ok", self.is_open(), True, text,
                                         messages, overwritten, False)
            if "Work in Progress" in by_title:
                self.op.wait(0.6)
                continue
            # After OK, NX closes the Postprocess dialog and opens Information.
            if self.TITLE not in by_title and self.TITLE and "Work in Progress" not in by_title:
                # Allow a short grace period for the Information window.
                self.op.wait(0.5)
                active2 = [w for w in windows()
                           if w.process == "ugraf.exe" and w.rect.width > 100]
                if any(w.title.strip() == self.INFORMATION_TITLE for w in active2):
                    continue
                if any(w.title.strip() in (self.ERROR_TITLE, self.OVERWRITE_TITLE)
                       for w in active2):
                    continue
                if time.time() - started > 2.0:
                    return PostProcessResult("ok", False, False, "", messages,
                                             overwritten, False)
            self.op.wait(0.5)
        return PostProcessResult("ok", self.is_open(), False, "", messages,
                                 overwritten, True)

    def apply_and_wait(self, *, timeout: float = 150.0,
                       confirm_overwrite: bool = True,
                       accept_warnings: bool = True,
                       listing_timeout: float = 30.0) -> PostProcessResult:
        self.footer.click_apply()
        result = self.wait_for_result(timeout=timeout,
                                      confirm_overwrite=confirm_overwrite,
                                      accept_warnings=accept_warnings,
                                      listing_timeout=listing_timeout)
        result.action = "apply"
        return result

    def ok_and_wait(self, *, timeout: float = 150.0,
                    confirm_overwrite: bool = True,
                    accept_warnings: bool = True,
                    listing_timeout: float = 30.0) -> PostProcessResult:
        self.footer.click_ok()
        result = self.wait_for_result(timeout=timeout,
                                      confirm_overwrite=confirm_overwrite,
                                      accept_warnings=accept_warnings,
                                      listing_timeout=listing_timeout)
        result.action = "ok"
        return result

    def close_information(self, *, settle: float = 1.0) -> bool:
        """Close the Information listing window if it is open."""
        window = next((w for w in windows() if w.process == "ugraf.exe"
                       and w.title.strip() == self.INFORMATION_TITLE), None)
        if window is None:
            return False
        self.op.click(int(window.rect.x + window.rect.width - 13),
                      int(window.rect.y + 11))
        self.op.wait(settle)
        return True


def open_postprocess(op: "NXOperator", *, row: tuple[int, int] | None = None,
                     timeout: float = 45.0) -> PostProcessDialog:
    return PostProcessDialog.open(op, row=row, timeout=timeout)
