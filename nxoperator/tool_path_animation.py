"""Objects for the NX 2606 CAM **Tool Path Animation** ribbon group.

In NX 2606 (Designcenter Manufacturing, English UI, 1832x1026 screen) Tool
Path Animation is not a dialog.  It is a group on **Manufacturing -> Home**
at the right of the ribbon::

    [Play Backward] [Play]          [Speed slider]   [More]
    [Play to Start]▾ [Play to End]▾

Selecting a generated operation (for example ``FACE_MILL_MIDPASS``) switches
the viewport into the animation preview: the tool path is drawn over the
part, the blank is shown translucent pink and the status bar shows
``total <n>``.  The group then drives the tool (a translucent yellow cutter)
along that path::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    anim = op.open_tool_path_animation(row=(190, 335))   # select the operation
    anim.rewind()                    # status bar: tool at the path start
    anim.play()                      # Play turns into Pause while running
    anim.pause()                     # frozen at the current point
    anim.play()                      # resumes from that point
    anim.wait_until_idle()
    anim.step_forward()              # one step along the path
    anim.step_backward()
    anim.fast_forward()              # tool at the path end
    anim.play_backward()             # animates back to the start
    anim.speed.set(0.45)             # knob centre 1422.5 .. 1510.5 px
    anim.more.use_single_blank.click()
    anim.more.pause_at_each_level.click()
    anim.more.pause_at_each_operation.click()
    print(anim.state())

Observed NX 2606 behaviour (fixture: 100x60x30 block, one generated
``FACE_MILL_MIDPASS`` operation, 16 path motions):

* **Buttons** - ``Play Backward`` ("Animates the tool along the path
  backward."), ``Play`` ("Animates the tool along the path."),
  ``Play to Start of Motion`` ("Animates the tool to the start of the current
  motion.") and ``Play to End of Motion`` ("Animates the tool to the end of
  the current motion.").  Each of the two lower buttons has a small drop-down
  arrow with three icon-only rows (checked by hover tooltip).
* **Play / Pause** - pressing Play changes its glyph to two bars (Pause) and
  the status bar updates continuously (feed rate, XM/YM/ZM, i/j/k).  Pressing
  it again pauses: the tool stays visible at the current point and the screen
  is completely frozen (two captures 1.5 s apart were byte-identical).
  Pressing Play again resumes from the paused point.  At the end of the path
  the cutter disappears and the glyph returns to Play.  Play Backward uses
  the same pause glyph on its own button.
* **Transport drop-downs** - the start arrow
  (``Play to Start of Motion``) lists ``Play to Start of Motion``,
  ``Step Backward`` ("Moves the tool one step backward.") and ``Rewind``
  ("Rewinds the tool to the start of the path.").  The end arrow lists
  ``Play to End of Motion``, ``Step Forward`` ("Moves the tool one step
  forward.") and ``Fast Forward`` ("Moves the tool forward to the end of the
  path.").  The actions update the status-bar tool position; on the fixture
  Rewind showed ``XM=-31.820 YM=0.000 ZM=40.030``, two Step Forward clicks
  reached ``ZM=35.030``, Fast Forward reached ``XM=131.820 ZM=40.030`` and
  Play Backward returned to ``XM=-31.820 ZM=40.030``.
* **Speed** - a horizontal slider (track x=1420..1514, y=80, 9x16 px teal
  knob).  The knob centre ranges 1422.5..1510.5 px; the default is 1461.5
  (~44 %).  No numeric readout is shown.  On the fixture the forward run took
  about 9.2 s at the default, about 2.5 s at the maximum, and the minimum was
  still running after 120 s (it was interrupted with the Work in Progress
  Stop button; the cutter stayed at the interrupted point).
* **More** (gear, title-bar style ``More`` tooltip) opens a popover titled
  ``Animation`` with three icon rows: ``Use Single Blank`` ("Uses a single
  blank during tool path animation."), ``Pause at Each Level`` ("Pauses the
  tool path animation after each level.") and ``Pause at Each Operation``
  ("Pauses the tool path animation after each operation.").  Clicking a row
  invokes it immediately and closes the popover.  The single-operation,
  single-level fixture cannot demonstrate a pause; the option rows and the
  returned preview are covered.
* **Ready / cancel** - the animation group is present in the Manufacturing
  ribbon even without a selected operation, but its transport buttons do
  nothing until an operation with a generated tool path is selected.  With
  the operation selected the preview appears after NX's Work in Progress
  window closes.  Pressing Esc while paused leaves the preview and removes the
  selection; select the operation again to re-enter it.
"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Iterable

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "TOOL_PATH_ANIMATION_TITLE",
    "TOOL_PATH_ANIMATION_BUTTONS",
    "TOOL_PATH_ANIMATION_START_ITEMS",
    "TOOL_PATH_ANIMATION_END_ITEMS",
    "TOOL_PATH_ANIMATION_MORE_ITEMS",
    "TOOL_PATH_ANIMATION_SPEED_RANGE",
    "TOOL_PATH_ANIMATION_SPEED_DEFAULT",
    "ToolPathAnimationButton",
    "ToolPathAnimationMenuItem",
    "ToolPathAnimationMenu",
    "ToolPathAnimationMoreMenu",
    "SpeedSlider",
    "ToolPathAnimation",
    "open_tool_path_animation",
]

TOOL_PATH_ANIMATION_TITLE = "Tool Path Animation"

#: name -> (caption, tooltip/description) for the five ribbon buttons.
TOOL_PATH_ANIMATION_BUTTONS = {
    "backward": ("Play Backward", "Animates the tool along the path backward."),
    "play": ("Play", "Animates the tool along the path."),
    "start": ("Play to Start of Motion", "Animates the tool to the start of the current motion."),
    "end": ("Play to End of Motion", "Animates the tool to the end of the current motion."),
    "more": ("More", ""),
}
TOOL_PATH_ANIMATION_START_ITEMS = (
    ("Play to Start of Motion", "Animates the tool to the start of the current motion."),
    ("Step Backward", "Moves the tool one step backward."),
    ("Rewind", "Rewinds the tool to the start of the path."),
)
TOOL_PATH_ANIMATION_END_ITEMS = (
    ("Play to End of Motion", "Animates the tool to the end of the current motion."),
    ("Step Forward", "Moves the tool one step forward."),
    ("Fast Forward", "Moves the tool forward to the end of the path."),
)
TOOL_PATH_ANIMATION_MORE_ITEMS = (
    ("Use Single Blank", "Uses a single blank during tool path animation."),
    ("Pause at Each Level", "Pauses the tool path animation after each level."),
    ("Pause at Each Operation", "Pauses the tool path animation after each operation."),
)
#: (knob centre min, knob centre max) in screen pixels.
TOOL_PATH_ANIMATION_SPEED_RANGE = (1422.5, 1510.5)
TOOL_PATH_ANIMATION_SPEED_DEFAULT = 1461.5

# Geometry observed on the maximised 1832x1026 NX 2606 window.  The ribbon
# group sits at a fixed position regardless of the loaded part.
_BUTTON_POINTS = {
    "backward": (1337, 82),
    "play": (1383, 82),
    "start": (1337, 122),
    "end": (1383, 122),
    "more": (1537, 112),
}
_DROPDOWN_POINTS = {"start": (1360, 117), "end": (1407, 117)}
_ICON_PROBES = {
    "play": (1368, 66),
    "backward": (1322, 66),
}
_ICON_SIZE = (30, 32)
#: Running glyph (two pause bars) has >= 95 dark pixels; Play triangle has 82.
_RUNNING_DARK = 95
_SPEED_REGION = (1410, 66, 115, 28)
_SPEED_Y = 80
_SPEED_DRAG_OFFSET = 9
_MENU_SIZE = (30, 50, 90, 105)       # width min/max, height min/max
_MORE_SIZE = (165, 195, 95, 115)


def _key(text: str) -> str:
    return "".join(ch for ch in (text or "").lower() if ch.isalnum())


def _screen_ocr(op: "NXOperator", *, all_lines: bool = True) -> list["OcrLine"]:
    try:
        return list(op.ocr(full_screen=all_lines))
    except Exception:  # pragma: no cover - OCR diagnostics must not break actions
        return []


def _is_ugraf(window: Window) -> bool:
    return window.process == "ugraf.exe"


def _find_rect(process_window: Window | None, width_range: tuple[float, float],
               height_range: tuple[float, float]) -> Window | None:
    for window in windows():
        if not _is_ugraf(window):
            continue
        if process_window is not None and window.handle == process_window.handle:
            continue
        if width_range[0] <= window.rect.width <= width_range[1] and \
                height_range[0] <= window.rect.height <= height_range[1]:
            return window
    return None


def _tooltip_after_hover(op: "NXOperator", point: tuple[int, int],
                         *, settle: float = 1.8) -> str:
    """Move onto ``point`` and read the text of the tooltip window NX pops up."""
    before = {window.handle for window in windows()}
    op.move(int(point[0]), int(point[1]))
    op.wait(settle)
    fresh = [window for window in windows()
             if _is_ugraf(window) and window.handle not in before
             and 60 <= window.rect.width <= 900 and 30 <= window.rect.height <= 400
             and window.rect.y < 700]
    texts: list[str] = []
    if fresh:
        lines = _screen_ocr(op)
        for window in fresh:
            rect = window.rect
            for line in lines:
                if rect.x - 4 <= line.x <= rect.x + rect.width + 4 and \
                        rect.y - 4 <= line.y <= rect.y + rect.height + 4:
                    text = line.text.strip()
                    if text and _key(text) not in {_key(item) for item in texts}:
                        texts.append(text)
    op.move(800, 700)
    op.wait(0.25)
    return " ".join(texts)


class ToolPathAnimationButton:
    """One ribbon button: ``name``, ``caption``, ``description``, ``tooltip()``."""

    def __init__(self, animation: "ToolPathAnimation", key: str) -> None:
        self.animation = animation
        self.key = key
        self.caption, self.description = TOOL_PATH_ANIMATION_BUTTONS[key]
        self.point = _BUTTON_POINTS[key]
        self.screen = self.point

    @property
    def op(self) -> "NXOperator":
        return self.animation.op

    def tooltip(self, *, settle: float = 1.8) -> str:
        return _tooltip_after_hover(self.op, self.point, settle=settle)

    def click(self, *, settle: float = 0.2) -> None:
        self.op.click(*self.point)
        self.op.wait(settle)

    def is_running(self) -> bool:
        """True while this button shows the pause glyph (play is active)."""
        if self.key not in ("play", "backward"):
            return False
        return self.animation.direction() == {
            "play": "forward", "backward": "backward"}[self.key]

    def is_active(self) -> bool:
        return self.is_running()


class ToolPathAnimationMenuItem:
    """One row of a Tool Path Animation drop-down / More popover."""

    def __init__(self, menu: "ToolPathAnimationMenu", index: int, name: str,
                 description: str) -> None:
        self.menu = menu
        self.index = index
        self.name = name
        self.description = description
        self.caption = name

    @property
    def op(self) -> "NXOperator":
        return self.menu.op

    @property
    def animation(self) -> "ToolPathAnimation":
        return self.menu.animation

    def point(self) -> tuple[int, int]:
        popup = self.menu.open()
        return self.menu.item_point(popup, self.index)

    @property
    def screen(self) -> tuple[int, int]:
        return self.point()

    def hover(self) -> None:
        self.op.move(*self.point())
        self.op.wait(1.8)

    def tooltip(self, *, settle: float = 1.9) -> str:
        popup = self.menu.open()
        x, y = self.menu.item_point(popup, self.index)
        before = {window.handle for window in windows()}
        self.op.move(x, y)
        self.op.wait(settle)
        fresh = [window for window in windows()
                 if _is_ugraf(window) and window.handle not in before
                 and window.handle != popup.handle
                 and 60 <= window.rect.width <= 900 and 30 <= window.rect.height <= 300]
        texts: list[str] = []
        lines = _screen_ocr(self.op)
        for window in fresh:
            rect = window.rect
            for line in lines:
                if rect.x - 4 <= line.x <= rect.x + rect.width + 4 and \
                        rect.y - 4 <= line.y <= rect.y + rect.height + 4:
                    text = line.text.strip()
                    if text and _key(text) not in {_key(item) for item in texts}:
                        texts.append(text)
        self.op.move(800, 700)
        self.op.wait(0.2)
        return " ".join(texts)

    def click(self, *, settle: float = 0.5) -> None:
        popup = self.menu.open()
        self.op.click(*self.menu.item_point(popup, self.index))
        self.op.wait(settle)


class ToolPathAnimationMenu:
    """One of the two icon-only transport drop-downs."""

    def __init__(self, animation: "ToolPathAnimation", key: str, caption: str,
                 arrow: tuple[int, int], items: Iterable[tuple[str, str]]) -> None:
        self.animation = animation
        self.key = key
        self.caption = caption
        self.arrow = arrow
        self.popup_window: Window | None = None
        self.items = [ToolPathAnimationMenuItem(self, index, name, description)
                      for index, (name, description) in enumerate(items)]
        self.by_name = {_key(item.name): item for item in self.items}

    @property
    def op(self) -> "NXOperator":
        return self.animation.op

    @property
    def names(self) -> list[str]:
        return [item.name for item in self.items]

    def find_popup(self) -> Window | None:
        return _find_rect(self.animation.main_window,
                          (_MENU_SIZE[0], _MENU_SIZE[1]),
                          (_MENU_SIZE[2], _MENU_SIZE[3]))

    def is_open(self) -> bool:
        return self.find_popup() is not None

    def open(self, *, attempts: int = 4) -> Window:
        popup = self.find_popup()
        if popup is not None:
            self.popup_window = popup
            return popup
        for _ in range(max(1, attempts)):
            self.op.click(*self.arrow)
            self.op.wait(0.8)
            popup = self.find_popup()
            if popup is not None:
                self.popup_window = popup
                return popup
            self.op.wait(0.3)
        raise LookupError("%s drop-down did not open (arrow %r)" %
                          (self.caption, self.arrow))

    def close(self) -> None:
        if self.is_open():
            self.op.chord("esc")
            self.op.wait(0.35)

    def item_point(self, popup: Window, index: int) -> tuple[int, int]:
        """The three icon rows are 32 px apart starting 16 px below the popup."""
        return popup.rect.x + popup.rect.width // 2, popup.rect.y + 16 + index * 32

    def click(self, name: str, *, settle: float = 0.5) -> None:
        key = _key(name)
        if key not in self.by_name:
            raise KeyError(name)
        self.by_name[key].click(settle=settle)

    # Convenience actions -------------------------------------------------
    def play_to_start_of_motion(self, *, settle: float = 0.5) -> None:
        self.click("Play to Start of Motion", settle=settle)

    def step_backward(self, *, settle: float = 0.5) -> None:
        self.click("Step Backward", settle=settle)

    def rewind(self, *, settle: float = 0.5) -> None:
        self.click("Rewind", settle=settle)

    def play_to_end_of_motion(self, *, settle: float = 0.5) -> None:
        self.click("Play to End of Motion", settle=settle)

    def step_forward(self, *, settle: float = 0.5) -> None:
        self.click("Step Forward", settle=settle)

    def fast_forward(self, *, settle: float = 0.5) -> None:
        self.click("Fast Forward", settle=settle)


class ToolPathAnimationMoreMenu(ToolPathAnimationMenu):
    """``More`` popover, header ``Animation`` with three option rows."""

    def __init__(self, animation: "ToolPathAnimation") -> None:
        super().__init__(animation, "more", "More", _BUTTON_POINTS["more"],
                         TOOL_PATH_ANIMATION_MORE_ITEMS)
        self.use_single_blank = self.by_name["usesingleblank"]
        self.pause_at_each_level = self.by_name["pauseateachlevel"]
        self.pause_at_each_operation = self.by_name["pauseateachoperation"]

    def find_popup(self) -> Window | None:
        return _find_rect(self.animation.main_window,
                          (_MORE_SIZE[0], _MORE_SIZE[1]),
                          (_MORE_SIZE[2], _MORE_SIZE[3]))

    def item_point(self, popup: Window, index: int) -> tuple[int, int]:
        # text rows observed at popup y+34, y+57 and y+80, clickable at x+56
        return popup.rect.x + 56, popup.rect.y + 34 + index * 23

    def open(self, *, attempts: int = 5) -> Window:
        # The popover can need a second click after the preview was hidden.
        return super().open(attempts=attempts)

    def open_more(self, *, attempts: int = 5) -> Window:
        return self.open(attempts=attempts)


class SpeedSlider:
    """The horizontal **Speed** slider (no numeric readout)."""

    def __init__(self, animation: "ToolPathAnimation") -> None:
        self.animation = animation
        self.caption = "Speed"
        self.region = _SPEED_REGION
        self.y = _SPEED_Y
        self.range = TOOL_PATH_ANIMATION_SPEED_RANGE
        self.default_center = TOOL_PATH_ANIMATION_SPEED_DEFAULT
        self.default = self.default_center

    @property
    def op(self) -> "NXOperator":
        return self.animation.op

    # -- knob measurement -------------------------------------------------
    def _knob_from_shot(self, shot) -> tuple[int, int] | None:
        xs: list[int] = []
        ys: list[int] = []
        width, height = shot.width, shot.height
        rgb = shot.rgb
        for yy in range(height):
            for xx in range(width):
                offset = (yy * width + xx) * 3
                r, g, b = rgb[offset], rgb[offset + 1], rgb[offset + 2]
                if r < 70 and g > 90 and b > 110 and b > g:
                    xs.append(xx)
                    ys.append(yy)
        if not xs:
            return None
        return ((min(xs) + max(xs)) / 2 + self.region[0],
                (min(ys) + max(ys)) / 2 + self.region[1])

    def knob(self) -> tuple[float, float] | None:
        """Centre (screen x, y) of the teal knob, or ``None`` if not found."""
        shot = self.op.screenshot(region=self.region)
        found = self._knob_from_shot(shot)
        if found is not None:
            return found
        # A different DPI could move the knob; probe the wider ribbon strip.
        shot = self.op.screenshot(region=(1380, 62, 190, 36))
        xs: list[int] = []
        ys: list[int] = []
        for yy in range(shot.height):
            for xx in range(shot.width):
                r, g, b = shot.pixel(xx, yy)
                if r < 70 and g > 90 and b > 110 and b > g:
                    xs.append(xx)
                    ys.append(yy)
        if not xs:
            return None
        return ((min(xs) + max(xs)) / 2 + 1380,
                (min(ys) + max(ys)) / 2 + 62)

    def center_x(self) -> float | None:
        center = self.knob()
        return None if center is None else float(center[0])

    def position(self) -> float | None:
        """Knob position as a fraction 0..1 (minimum .. maximum speed)."""
        x = self.center_x()
        if x is None:
            return None
        low, high = self.range
        return max(0.0, min(1.0, (x - low) / (high - low)))

    def fraction(self) -> float | None:
        return self.position()

    def set(self, fraction: float, *, settle: float = 0.6) -> float:
        """Drag the knob to ``fraction`` (0 = slowest, 1 = fastest)."""
        value = max(0.0, min(1.0, float(fraction)))
        knob = self.knob()
        if knob is None:
            raise LookupError("Speed slider knob was not found in the ribbon")
        low, high = self.range
        target_center = low + value * (high - low)
        # Pressing the knob at its centre and dragging to X moves the knob
        # centre to X - 9 px on NX 2606; compensate for that offset.
        mouse_x = int(round(target_center + _SPEED_DRAG_OFFSET))
        self.op.drag(knob[0], self.y, mouse_x, self.y, steps=24, duration=0.7)
        self.op.wait(settle)
        return self.position() or 0.0

    def set_center(self, center_x: float, *, settle: float = 0.6) -> float:
        low, high = self.range
        return self.set((center_x - low) / (high - low), settle=settle)

    def minimum(self) -> float:
        return self.set(0.0)

    def maximum(self) -> float:
        return self.set(1.0)

    def reset(self) -> float:
        return self.set_center(self.default_center)

    def state(self) -> dict:
        center = self.center_x()
        return {
            "knob_x": center,
            "fraction": self.position(),
            "min_center": self.range[0],
            "max_center": self.range[1],
            "default_center": self.default_center,
        }


class ToolPathAnimation:
    """The NX 2606 CAM **Tool Path Animation** ribbon group."""

    TITLE = TOOL_PATH_ANIMATION_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.main_window = window
        self.backward_button = ToolPathAnimationButton(self, "backward")
        self.play_button = ToolPathAnimationButton(self, "play")
        self.start_button = ToolPathAnimationButton(self, "start")
        self.end_button = ToolPathAnimationButton(self, "end")
        self.more_button = ToolPathAnimationButton(self, "more")
        self.play_backward_button = self.backward_button
        self.play_to_start_of_motion_button = self.start_button
        self.play_to_end_of_motion_button = self.end_button
        self.start_menu = ToolPathAnimationMenu(
            self, "start", "Play to Start of Motion", _DROPDOWN_POINTS["start"],
            TOOL_PATH_ANIMATION_START_ITEMS)
        self.end_menu = ToolPathAnimationMenu(
            self, "end", "Play to End of Motion", _DROPDOWN_POINTS["end"],
            TOOL_PATH_ANIMATION_END_ITEMS)
        self.more = ToolPathAnimationMoreMenu(self)
        self.speed = SpeedSlider(self)
        self.speed_slider = self.speed

    # -- presence / icon probes ------------------------------------------
    def lines(self) -> list["OcrLine"]:
        return [line for line in _screen_ocr(self.op)
                if line.y < 175]

    def is_present(self) -> bool:
        lines = self.lines()
        return any(_key(line.text) == "speed" for line in lines) or \
            any(_key(line.text) == "toolpathanimation" for line in lines)

    @classmethod
    def open(cls, op: "NXOperator", *, row: tuple[int, int] | None = None,
             timeout: float = 45.0) -> "ToolPathAnimation":
        """Return the group handle, optionally selecting an operation first.

        The group has no dialog to wait for.  ``row`` clicks an operation row in
        the Operation Navigator (for example the generated ``FACE_MILL_MIDPASS``
        at (190, 335)); NX then builds the animation preview.
        """
        window = next((w for w in windows()
                       if _is_ugraf(w) and "Designcenter" in w.title
                       and w.rect.width >= 1000), None)
        animation = cls(op, window)
        if row is not None:
            op.focus()
            op.click(int(row[0]), int(row[1]))
            op.wait(1.2)
            deadline = time.time() + timeout
            while time.time() < deadline:
                titles = [w.title for w in windows() if _is_ugraf(w)]
                if any("Work in Progress" in title for title in titles):
                    op.wait(0.5)
                    continue
                # Give NX a moment to draw the preview after the progress box.
                op.wait(1.5)
                break
        return animation

    def _dark(self, key: str) -> int:
        x, y = _ICON_PROBES[key]
        shot = self.op.screenshot(region=(x, y, _ICON_SIZE[0], _ICON_SIZE[1]))
        rgb = getattr(shot, "rgb", b"")
        dark = 0
        for index in range(0, len(rgb) - 2, 3):
            if rgb[index] < 120 and rgb[index + 1] < 120 and rgb[index + 2] < 120:
                dark += 1
        return dark

    def play_dark(self) -> int:
        return self._dark("play")

    def backward_dark(self) -> int:
        return self._dark("backward")

    def direction(self) -> str | None:
        """``"forward"``, ``"backward"`` or ``None`` (not animating)."""
        if self.backward_dark() >= _RUNNING_DARK:
            return "backward"
        if self.play_dark() >= _RUNNING_DARK:
            return "forward"
        return None

    def is_running(self) -> bool:
        return self.direction() is not None

    running = property(is_running)

    # -- readback ---------------------------------------------------------
    def status_text(self) -> str:
        items = [line for line in _screen_ocr(self.op)
                 if line.y >= 955 and 700 <= line.x <= 1650]
        items.sort(key=lambda line: (line.y, line.x))
        return " ".join(line.text.strip() for line in items if line.text.strip())

    def status(self) -> str:
        return self.status_text()

    def state(self) -> dict:
        return {
            "present": self.is_present(),
            "running": self.is_running(),
            "direction": self.direction(),
            "play_dark": self.play_dark(),
            "backward_dark": self.backward_dark(),
            "speed": self.speed.state(),
            "status": self.status_text(),
            "start_menu_open": self.start_menu.is_open(),
            "end_menu_open": self.end_menu.is_open(),
            "more_menu_open": self.more.is_open(),
            "buttons": {key: self.button(key).caption for key in TOOL_PATH_ANIMATION_BUTTONS},
            "start_items": self.start_menu.names,
            "end_items": self.end_menu.names,
            "more_items": self.more.names,
        }

    def button(self, name: str) -> ToolPathAnimationButton:
        key = _key(name)
        mapping = {
            "playbackward": self.backward_button,
            "backward": self.backward_button,
            "play": self.play_button,
            "playtostartofmotion": self.start_button,
            "start": self.start_button,
            "playtoendofmotion": self.end_button,
            "end": self.end_button,
            "more": self.more_button,
        }
        if key not in mapping:
            raise KeyError(name)
        return mapping[key]

    # -- playback ---------------------------------------------------------
    def play_forward(self, *, settle: float = 0.2) -> None:
        self.play_button.click(settle=settle)

    def play(self, *, settle: float = 0.2) -> None:
        self.play_forward(settle=settle)

    def play_backward(self, *, settle: float = 0.2) -> None:
        self.backward_button.click(settle=settle)

    def pause(self, *, settle: float = 0.4) -> bool:
        direction = self.direction()
        if direction == "forward":
            self.play_button.click(settle=settle)
            return True
        if direction == "backward":
            self.backward_button.click(settle=settle)
            return True
        return False

    def toggle(self, *, settle: float = 0.2) -> None:
        """Pause if running, otherwise start forward playback from here."""
        if not self.pause(settle=settle):
            self.play(settle=settle)

    toggle_play = toggle

    def play_to_start_of_motion(self, *, settle: float = 0.2) -> None:
        self.start_button.click(settle=settle)

    def play_to_end_of_motion(self, *, settle: float = 0.2) -> None:
        self.end_button.click(settle=settle)

    def step_forward(self, *, settle: float = 0.5) -> None:
        self.end_menu.step_forward(settle=settle)

    def step_backward(self, *, settle: float = 0.5) -> None:
        self.start_menu.step_backward(settle=settle)

    def rewind(self, *, settle: float = 0.5) -> None:
        self.start_menu.rewind(settle=settle)

    def fast_forward(self, *, settle: float = 0.5) -> None:
        self.end_menu.fast_forward(settle=settle)

    def wait_until_idle(self, *, timeout: float = 120.0,
                        poll: float = 0.25) -> float:
        """Wait until neither Play nor Play Backward shows the pause glyph."""
        started = time.time()
        while time.time() - started < timeout:
            if not self.is_running():
                return time.time() - started
            self.op.wait(poll)
        raise TimeoutError("Tool Path Animation still running after %.1f s" % timeout)

    def cancel(self, *, settle: float = 0.5) -> None:
        """Esc: leave the animation preview (NX drops the operation selection)."""
        self.op.chord("esc")
        self.op.wait(settle)


def open_tool_path_animation(op: "NXOperator", *, row: tuple[int, int] | None = None,
                             timeout: float = 45.0) -> ToolPathAnimation:
    return ToolPathAnimation.open(op, row=row, timeout=timeout)
