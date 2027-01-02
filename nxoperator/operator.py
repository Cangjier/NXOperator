"""The public operator: one object that sees and drives the foreground UI."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

from . import capture as _capture
from . import input as _input
from ._win32 import ScreenRect, enable_dpi_awareness
from .actions import (
    APP_MENU_ANCHOR,
    APP_MENU_EXPECTED_ORIGIN,
    APP_MENU_EXPECTED_SIZE,
    APP_MENU_ITEMS,
    ShortcutBook,
    UiAction,
    filter_actions,
    find_action,
    find_app,
    find_shortcut,
)
from .capture import Shot
from .png import encode_png
from .window import Window, find_window, foreground_window, wait_for_window, windows

enable_dpi_awareness()


@dataclass
class OcrLine:
    text: str
    x: int
    y: int
    width: int
    height: int
    score: float | None = None

    @property
    def center(self) -> tuple[int, int]:
        return self.x + self.width // 2, self.y + self.height // 2

    def to_dict(self) -> dict:
        data: dict = {
            "text": self.text,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }
        if self.score is not None:
            data["score"] = self.score
        return data


@dataclass
class SearchResult:
    """One selectable row in the NX Ctrl+Space search results popup."""

    index: int
    name: str
    category: str
    x: int
    y: int
    width: int
    height: int
    score: float | None = None
    source: str = "ocr"

    @property
    def center(self) -> tuple[int, int]:
        return self.x + self.width // 2, self.y + self.height // 2

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "name": self.name,
            "category": self.category,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "score": self.score,
            "source": self.source,
        }


@dataclass
class Timeline:
    title: str
    started: str
    steps: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"title": self.title, "started": self.started, "steps": self.steps}


def _slug(text: str, fallback: str = "step") -> str:
    quiet = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff]+", "-", text, flags=re.UNICODE).strip("-").lower()
    return quiet[:60] or fallback


def _clear_text_field(op: "NXOperator") -> None:
    """Empty an NX edit field without Ctrl+A (which NX ignores)."""
    for key in ("home", "shift+end", "delete"):
        op.chord(key)


class NXOperator:
    """Screenshot / window / pointer / keyboard operator for Windows desktop apps.

    Typical use::

        from nxoperator import NXOperator
        op = NXOperator("Designcenter", record_dir="docs/steps", title="NX 建模步骤")
        op.focus()
        op.chord("ctrl+n")
        op.record("新建零件", "主页 → 新建，模板选择 Model")
        op.type_text("bearing_housing")
        op.chord("enter")

    The operator only uses desktop UI input and screen capture. It never calls an
    application's CAD API.
    """

    def __init__(
        self,
        target: str | int | Window | None = None,
        *,
        record_dir: str | Path | None = None,
        timeline: str | Path | None = None,
        title: str = "UI operation record",
        ocr_language: str = "zh-Hans-CN",
        ocr_scale: int = 2,
        ocr_engine: str = "auto",
        powershell: str | None = None,
        search_result_offset: tuple[int, int] = (70, 62),
    ) -> None:
        self.target_spec = target
        self.record_dir = Path(record_dir) if record_dir is not None else None
        if self.record_dir is not None:
            self.record_dir.mkdir(parents=True, exist_ok=True)
        self.timeline_path = Path(timeline) if timeline is not None else (
            self.record_dir / "timeline.json" if self.record_dir is not None else None
        )
        self.timeline = Timeline(title=title, started=time.strftime("%Y-%m-%d %H:%M:%S"))
        self.ocr_language = ocr_language
        self.ocr_scale = ocr_scale
        requested_engine = str(ocr_engine or "auto").strip().lower()
        if requested_engine in ("windows", "winrt", "powershell"):
            self.ocr_engine = "windows"
        elif requested_engine in ("rapid", "rapidocr"):
            self.ocr_engine = "rapid"
        elif requested_engine == "auto":
            self.ocr_engine = "auto"
        else:
            raise ValueError(
                "ocr_engine must be 'auto', 'rapid' or 'windows'"
            )
        self.last_ocr_backend = ""
        self.powershell = powershell or self._find_powershell()
        self.search_result_offset = search_result_offset
        self.shortcuts = ShortcutBook(self)
        self._last_search_results: list[SearchResult] = []
        self._last_search_popup: Window | None = None
        self._step = 0
        self._action_log: list[str] = []

    # ------------------------------------------------------------------ windows
    @property
    def target(self) -> Window:
        spec = self.target_spec
        if isinstance(spec, Window):
            return spec
        if isinstance(spec, int):
            return find_window(handle=spec, visible=False)
        if isinstance(spec, str) and spec:
            return find_window(spec)
        found = foreground_window()
        if found is None:
            raise RuntimeError("no target window; pass a title, handle or Window")
        return found

    @target.setter
    def target(self, value: str | int | Window | None) -> None:
        self.target_spec = value

    def window(self) -> Window:
        return self.target

    @property
    def mouse(self):
        """The viewport mouse object.

        ``op.mouse`` wraps the pointer operations discovered in the NX 2606
        viewports (selection, rubber-band select, feature edit, context menus,
        orbit / pan / zoom and their button chords) as callable methods.  The
        object is created lazily and cached on the operator.
        """
        mouse = getattr(self, "_mouse", None)
        if mouse is None:
            from .mouse import ViewportMouse

            mouse = ViewportMouse(self)
            self._mouse = mouse
        return mouse

    @property
    def assembly_viewport(self):
        """The assembly viewport click object (NX 2606, nx-must #1108).

        ``op.assembly_viewport`` wraps the assembly-mode viewport operations
        (hover, single click component, click empty, Shift/Ctrl click, double
        click = make work part, work-part feature edit) and the part-tab
        context parser as objects.  Created lazily and cached on the operator.
        """
        viewport = getattr(self, "_assembly_viewport", None)
        if viewport is None:
            from .assembly_viewport import AssemblyViewport

            viewport = AssemblyViewport(self)
            self._assembly_viewport = viewport
        return viewport

    @property
    def assembly_context_menu(self):
        """The assembly viewport component context-menu kit (NX 2606, nx-must #1145).

        ``op.assembly_context_menu.open(x, y)`` right-clicks an assembly
        component in the viewport and returns
        :class:`nxoperator.assembly_context_menu.AssemblyContextMenu` exposing
        ``item_texts()`` / ``has(item)`` / ``has_paste()`` / ``is_leaf_menu()``
        / ``show_state()``, the submenus ``submenu("Replace Reference Set")``
        and ``submenu("View")`` (``ContextSubmenu`` with ``choose(item)`` and
        the View convenience methods), every direct item
        (``replace_component`` / ``make_unique`` / ``suppression`` /
        ``override_position`` / ``replace_reference_set(choice)`` /
        ``make_work_part`` / ``open_by_proximity`` / ``show_exact`` /
        ``show_lightweight`` / ``show_only`` / ``isolate_in_new_window`` /
        ``show_constraints`` / ``find_in_navigator`` / ``cut`` / ``copy`` /
        ``paste`` / ``show_degrees_of_freedom`` / ``properties`` / ``select_from_list``),
        the seven-icon ``toolbar`` (``button(name)`` / ``click(name)``:
        Add Component, Make Work Part, Open in Window, Move, Hide, Edit Display,
        Delete) and the dialogs :class:`MakeUniqueDialog`,
        :class:`SuppressionDialog`, :class:`OpenByProximityDialog`.
        See ``docs/nx-assembly-context-menu.md``.
        """
        kit = getattr(self, "_assembly_context_menu", None)
        if kit is None:
            from .assembly_context_menu import AssemblyContextMenuKit

            kit = AssemblyContextMenuKit(self)
            self._assembly_context_menu = kit
        return kit

    def windows(self, include_hidden: bool = False) -> list[Window]:
        return windows(include_hidden=include_hidden)

    def find_window(self, title: str, *, timeout: float = 0.0, exact: bool = False) -> Window:
        return find_window(title, timeout=timeout, exact=exact)

    def focus(self, settle: float = 0.25) -> Window:
        win = self.target
        if not win.focus(settle=settle):
            raise RuntimeError(f"could not bring window to the foreground: {win!r}")
        return win

    def foreground(self) -> Window | None:
        return foreground_window()

    @staticmethod
    def launch(
        executable: str,
        args: Iterable[str] = (),
        *,
        cwd: str | Path | None = None,
        window_title: str | None = None,
        timeout: float = 30.0,
        focus: bool = True,
    ) -> Window | None:
        """Start an executable and optionally wait for its first window."""
        subprocess.Popen([executable, *list(args)], cwd=str(cwd) if cwd else None)
        if window_title is None:
            return None
        win = wait_for_window(window_title, timeout=timeout)
        if focus:
            win.focus()
        return win

    # ---------------------------------------------------------------- screenshots
    def screenshot(
        self,
        path: str | Path | None = None,
        *,
        window: Window | str | None = None,
        region: ScreenRect | tuple[int, int, int, int] | None = None,
        full_screen: bool = False,
    ) -> Shot:
        if region is None and not full_screen:
            if isinstance(window, Window):
                win = window
            elif isinstance(window, str):
                win = find_window(window)
            elif window is None:
                try:
                    win = self.target
                except Exception:
                    win = None
            else:
                win = None
            if win is not None:
                rect = win.rect
            else:
                rect = None
        elif region is not None:
            rect = region if isinstance(region, ScreenRect) else ScreenRect(*region)
        else:
            rect = None
        shot = _capture.capture(rect, path)
        self._action_log.append(f"screenshot {shot.path or ''} {shot.width}x{shot.height}")
        return shot

    def screenshot_full(self, path: str | Path | None = None) -> Shot:
        return _capture.capture(None, path)

    def capture_interface(
        self,
        path: str | Path | None = None,
        *,
        title: str | None = None,
        window: Window | str | None = None,
        region: ScreenRect | tuple[int, int, int, int] | None = None,
        exact: bool = False,
    ) -> Shot:
        """Capture a named NX interface/window to PNG.

        ``title`` finds a top-level window by title; ``window`` accepts an
        already resolved :class:`Window` or a title.  If neither is given the
        operator's current target is used.  ``region`` is an optional crop in
        *window-relative* pixels, useful for an embedded panel or a ribbon
        area.  The pixels come from the same Win32 GDI screen capture as
        :meth:`screenshot`.
        """
        if window is not None:
            win = self.find_window(window, exact=exact) if isinstance(window, str) else window
        elif title is not None:
            win = self.find_window(title, exact=exact)
        else:
            win = self.target
        if region is None:
            return self.screenshot(path=path, window=win)
        if isinstance(region, ScreenRect):
            x, y, width, height = region.x, region.y, region.width, region.height
        else:
            x, y, width, height = region
        crop = ScreenRect(
            win.rect.x + int(x),
            win.rect.y + int(y),
            int(width),
            int(height),
        )
        return self.screenshot(path=path, region=crop)

    # --------------------------------------------------------- quick actions
    def list_actions(
        self,
        tab: str | None = None,
        *,
        app: str | None = None,
        query: str | None = None,
    ) -> list[UiAction]:
        """Return the ribbon actions recorded from NX screenshots."""
        return filter_actions(tab=tab, app=app, query=query)

    def _click_ribbon_tab(self, tab: str, *, settle: float = 0.5) -> None:
        win = self.target
        lines = self.ocr(window=win)
        tab_key = self._ocr_key(tab)
        top = win.rect.y + 30
        bottom = win.rect.y + 90
        candidates = [
            line for line in lines
            if top <= line.center[1] <= bottom and self._ocr_key(line.text) == tab_key
        ]
        if not candidates:
            candidates = [
                line for line in lines
                if top <= line.center[1] <= bottom and tab_key in self._ocr_key(line.text)
            ]
        if not candidates:
            raise LookupError(f"NX ribbon tab not found: {tab!r}")
        self.click(*candidates[0].center)
        self.wait(settle)

    def _ribbon_action_point(self, name: str, win: Window) -> tuple[int, int]:
        lines = self.ocr(window=win)
        name_key = self._ocr_key(name)
        top = win.rect.y + 70
        bottom = win.rect.y + 205
        candidates = [line for line in lines if top <= line.center[1] <= bottom]
        exact = [line for line in candidates if self._ocr_key(line.text) == name_key]
        if exact:
            return exact[0].center
        loose = [line for line in candidates if name_key in self._ocr_key(line.text)]
        if not loose:
            raise LookupError(
                f"ribbon action not found: {name!r}; use list_actions() to inspect "
                "the recorded actions"
            )
        # A merged OCR line such as "Rapid Linear Radial" still lets us click
        # the requested word by interpolating inside the recognised text box.
        line = loose[0]
        text_key = self._ocr_key(line.text)
        start = text_key.find(name_key)
        ratio = (start + len(name_key) / 2) / max(1, len(text_key)) if start >= 0 else 0.5
        return line.x + int(round(line.width * ratio)), line.y + line.height // 2

    def click_action(
        self,
        tab: str,
        name: str,
        *,
        app: str | None = None,
        prefer_shortcut: bool = False,
        settle: float = 0.8,
    ) -> UiAction | None:
        """Open a ribbon tab and click a recorded (or OCR-found) action.

        ``app`` optionally switches the NX application first (for example
        ``app="PMI"``).  Recorded coordinate entries are preferred; when the
        action is not recorded it is located with OCR.  The function returns
        the matched record, or a synthetic one for an OCR-only click.
        """
        if app is not None:
            self.switch_app(app)
        record = find_action(tab, name)
        if prefer_shortcut and record is not None and record.shortcut:
            self.shortcuts.press(record.shortcut)
            self.wait(settle)
            return record
        win = self.focus()
        self._click_ribbon_tab(tab)
        if record is not None:
            self.click(win.rect.x + record.x, win.rect.y + record.y)
            self.wait(settle)
            return record
        point = self._ribbon_action_point(name, win)
        self.click(*point)
        self.wait(settle)
        return UiAction(
            app or "",
            tab,
            name,
            point[0] - win.rect.x,
            point[1] - win.rect.y,
            source="OCR fallback",
        )

    def _find_app_menu_popup(self, win: Window) -> Window | None:
        expected_x = win.rect.x + APP_MENU_EXPECTED_ORIGIN[0]
        expected_y = win.rect.y + APP_MENU_EXPECTED_ORIGIN[1]
        candidates = []
        for candidate in self.windows():
            if candidate.process != "ugraf.exe" or candidate.title != "":
                continue
            if not (180 <= candidate.rect.width <= 280 and 180 <= candidate.rect.height <= 300):
                continue
            if abs(candidate.rect.x - expected_x) > 30 or abs(candidate.rect.y - expected_y) > 30:
                continue
            candidates.append(candidate)
        if not candidates:
            return None
        return min(
            candidates,
            key=lambda item: (
                abs(item.rect.width - APP_MENU_EXPECTED_SIZE[0])
                + abs(item.rect.height - APP_MENU_EXPECTED_SIZE[1])
                + abs(item.rect.x - expected_x)
                + abs(item.rect.y - expected_y)
            ),
        )

    def _open_app_menu(self) -> Window:
        win = self.focus()
        popup = self._find_app_menu_popup(win)
        if popup is not None:
            return popup
        self.click(
            win.rect.x + APP_MENU_ANCHOR[0],
            win.rect.y + APP_MENU_ANCHOR[1],
        )
        # The title-bar dropdown can take a moment to repaint after an
        # application switch.  A short timeout here used to report failure
        # while the menu was still queued behind the switch.
        deadline = time.time() + 6.0
        while time.time() < deadline:
            self.wait(0.15)
            popup = self._find_app_menu_popup(win)
            if popup is not None:
                self.wait(0.15)
                return popup
        raise RuntimeError("NX application dropdown did not open")

    @staticmethod
    def _dark_pixels(shot: Shot, x: int, y: int, *, radius: int = 4, threshold: int = 420) -> int:
        count = 0
        for py in range(y - radius, y + radius + 1):
            for px in range(x - radius, x + radius + 1):
                if not (0 <= px < shot.width and 0 <= py < shot.height):
                    continue
                red, green, blue = shot.pixel(px, py)
                if red + green + blue < threshold:
                    count += 1
        return count

    def _app_menu_addon_states(self, popup: Window) -> dict[str, bool]:
        shot = self.screenshot_full()
        states: dict[str, bool] = {}
        for item in APP_MENU_ITEMS:
            if item.kind != "addon":
                continue
            sx = popup.rect.x + item.x - shot.rect.x
            sy = popup.rect.y + item.y - shot.rect.y
            states[item.name] = self._dark_pixels(shot, sx, sy) >= 4
        return states

    def _click_app_menu_item(self, popup: Window, item_name: str, *, settle: float = 0.2) -> None:
        item = next((entry for entry in APP_MENU_ITEMS if entry.name == item_name), None)
        if item is None:
            raise LookupError(f"application menu item not recorded: {item_name!r}")
        self.click(popup.rect.x + item.x, popup.rect.y + item.y)
        self.wait(settle)

    def _close_app_menu(self) -> None:
        self.chord("escape")
        self.wait(0.2)

    def switch_app(
        self,
        app: str,
        *,
        keep_addons: bool = False,
        settle: float = 3.0,
    ) -> str:
        """Switch the NX application mode.

        Supported names include ``Modeling``, ``Sheet Metal``, ``Drafting``,
        ``Assemblies`` and ``PMI``.  Base applications use their recorded
        keyboard shortcut.  Assemblies/PMI are title-bar add-on checkboxes;
        their state is read from a screenshot before clicking.

        By default this is a clean switch: other add-ons are unchecked.
        Pass ``keep_addons=True`` to leave them as they are.
        """
        item = find_app(app)
        if item is None:
            raise ValueError(f"unknown NX application: {app!r}")
        self.focus()
        if item.kind == "base":
            if not keep_addons:
                popup = self._open_app_menu()
                states = self._app_menu_addon_states(popup)
                for addon in APP_MENU_ITEMS:
                    if addon.kind == "addon" and states.get(addon.name):
                        self._click_app_menu_item(popup, addon.name)
                self._close_app_menu()
            if find_shortcut(item.name) is None:
                raise RuntimeError(f"no recorded shortcut for application {item.name!r}")
            self.shortcuts.press(item.name)
        else:
            # Add-ons are available on the Modeling base.
            self.shortcuts.press("Modeling")
            self.wait(2.0)
            popup = self._open_app_menu()
            states = self._app_menu_addon_states(popup)
            if not keep_addons:
                for addon in APP_MENU_ITEMS:
                    if addon.kind == "addon" and addon.name != item.name and states.get(addon.name):
                        self._click_app_menu_item(popup, addon.name)
            if not states.get(item.name):
                self._click_app_menu_item(popup, item.name)
            self._close_app_menu()
        self.wait(settle)
        return item.name

    def pixel(self, x: int, y: int, *, full_screen: bool = True) -> tuple[int, int, int]:
        shot = _capture.capture(None) if full_screen else self.screenshot()
        return shot.pixel(x - shot.rect.x, y - shot.rect.y) if full_screen else shot.pixel(x, y)

    # -------------------------------------------------------------------- actions
    def move(self, x: int, y: int) -> tuple[int, int]:
        self._action_log.append(f"move {x},{y}")
        return _input.move_pointer(x, y)

    def click(self, x: int, y: int, *, button: str = "left", count: int = 1,
              gap: float = 0.055, interval: float = 0.09) -> None:
        self._action_log.append(f"click {x},{y} {button} x{count}")
        _input.click(x, y, button=button, count=count, gap=gap, interval=interval)

    def modified_click(self, x: int, y: int, modifiers: Iterable[str] = ("shift",),
                       *, button: str = "left") -> None:
        """Click with modifier keys held down for the whole press/release.

        NX needs this for additive selection: a plain click replaces the
        selection, a click with Shift or Ctrl held adds/removes the object.
        The modifiers are sent as real key-down events, not as a chord, so
        they remain pressed around the mouse event.
        """
        keys = list(modifiers)
        for key in keys:
            _input.key_down(key)
        # Give the target UI a moment to observe the held modifier before the
        # mouse down; NX's viewport selection samples the modifier state at
        # mouse-down and otherwise treats the click as an unmodified select.
        self.wait(0.15)
        try:
            self.click(x, y, button=button)
            self.wait(0.15)
        finally:
            for key in reversed(keys):
                _input.key_up(key)

    def press(self, x: int, y: int, *, button: str = "left") -> None:
        """Move to (x, y) and hold the mouse button down without releasing."""
        self._action_log.append(f"press {x},{y} {button}")
        _input.press(x, y, button=button)

    def release(self, *, button: str = "left") -> None:
        """Release a mouse button held by :meth:`press`."""
        self._action_log.append(f"release {button}")
        _input.release(button=button)

    def click_client(self, x: int, y: int, *, window: Window | None = None, **kwargs) -> None:
        win = window or self.target
        if not win.focus():
            raise RuntimeError("target window is not in the foreground")
        _input.click_client(win, x, y, **kwargs)

    def double_click(self, x: int, y: int) -> None:
        self._action_log.append(f"double-click {x},{y}")
        _input.double_click(x, y)

    def right_click(self, x: int, y: int) -> None:
        self._action_log.append(f"right-click {x},{y}")
        _input.right_click(x, y)

    def drag(self, x1: int, y1: int, x2: int, y2: int, *, button: str = "left",
             steps: int = 20, duration: float = 0.35,
             modifiers: Iterable[str] = ()) -> None:
        mods = tuple(modifiers)
        suffix = (" +" + "+".join(mods)) if mods else ""
        self._action_log.append(f"drag {x1},{y1} -> {x2},{y2} {button}{suffix}")
        _input.drag(x1, y1, x2, y2, button=button, steps=steps,
                    duration=duration, modifiers=mods)

    def chord_drag(self, x1: int, y1: int, x2: int, y2: int, *,
                   buttons: Iterable[str] = ("middle", "right"),
                   steps: int = 20, duration: float = 0.35,
                   modifiers: Iterable[str] = ()) -> None:
        """Drag while holding several mouse buttons at once.

        NX has button chords that are not expressible as a single-button
        drag: MB2+MB3 pans the view and MB1+MB2 zooms it.  The buttons are
        pressed in the given order and released in reverse order.
        """
        names = tuple(buttons)
        mods = tuple(modifiers)
        self._action_log.append(
            f"chord-drag {x1},{y1} -> {x2},{y2} {'+'.join(names)}"
        )
        _input.chord_drag(x1, y1, x2, y2, buttons=names, steps=steps,
                          duration=duration, modifiers=mods)

    def scroll(self, notches: int, *, at: tuple[int, int] | None = None,
               modifiers: Iterable[str] = ()) -> None:
        mods = tuple(modifiers)
        suffix = (" +" + "+".join(mods)) if mods else ""
        self._action_log.append(f"scroll {notches} at {at}{suffix}")
        _input.scroll(notches, at=at, modifiers=mods)

    def chord(self, keys: str | list[str], *, settle: float = 0.05) -> None:
        self._action_log.append("keys " + ("+".join(keys) if not isinstance(keys, str) else keys))
        _input.chord(keys, settle=settle)

    def key(self, name: str, *, repeat: int = 1, settle: float = 0.05) -> None:
        for _ in range(max(1, repeat)):
            self.chord(name, settle=settle)

    def type_text(self, text: str, *, per_char: float = 0.008) -> None:
        self._action_log.append("type " + (text[:60] + ("…" if len(text) > 60 else "")))
        _input.type_text(text, per_char=per_char)

    def paste_text(self, text: str, *, restore: bool = False) -> None:
        self._action_log.append("paste " + (text[:60] + ("…" if len(text) > 60 else "")))
        _input.paste_text(text, restore=restore)

    def set_clipboard(self, text: str) -> None:
        _input.set_clipboard(text)

    def get_clipboard(self) -> str:
        return _input.get_clipboard()

    def wait(self, seconds: float) -> None:
        time.sleep(max(0.0, seconds))

    def wait_for(self, predicate: Callable[[], bool], *, timeout: float = 10.0,
                 interval: float = 0.12, what: str = "condition") -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if predicate():
                    return True
            except Exception:
                pass
            time.sleep(interval)
        raise TimeoutError(f"timed out waiting for {what}")

    def wait_for_window(self, title: str, *, timeout: float = 10.0, exact: bool = False) -> Window:
        return wait_for_window(title, timeout=timeout, exact=exact)

    # ------------------------------------------------------------------ OCR / locate
    @staticmethod
    def _find_powershell() -> str:
        candidates = [
            r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
            "powershell.exe",
        ]
        for candidate in candidates:
            try:
                result = subprocess.run([candidate, "-NoProfile", "-Command", "exit 0"],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        timeout=10)
                if result.returncode == 0:
                    return candidate
            except Exception:
                continue
        return "powershell.exe"

    def _resolve_ocr_engine(self) -> str:
        if self.ocr_engine == "windows":
            return "windows"
        from . import ocr_rapid

        if ocr_rapid.available():
            return "rapid"
        if self.ocr_engine == "rapid":
            raise RuntimeError(
                "RapidOCR was requested (ocr_engine='rapid') but the Python "
                "RapidOCR backend is not available. Install it with "
                "`pip install rapidocr onnxruntime` or `pip install -e .[rapid]`."
            )
        return "windows"

    def ocr(
        self,
        *,
        region: ScreenRect | tuple[int, int, int, int] | None = None,
        window: Window | str | None = None,
        language: str | None = None,
        scale: int | None = None,
        full_screen: bool = False,
        ocr_engine: str | None = None,
    ) -> list[OcrLine]:
        """Recognise text in a screenshot and return screen-pixel line boxes.

        With ``ocr_engine='auto'`` (the default), RapidOCR is used when the
        Python package and ONNX Runtime are installed, and NXOperator otherwise
        falls back to Windows OCR.  RapidOCR handles its own preprocessing and
        uses its bundled Chinese/English model; ``language`` and ``scale`` are
        therefore only applied to the Windows fallback.
        """
        engine = self._resolve_ocr_engine() if ocr_engine in (None, "auto") else ocr_engine
        if engine not in {"rapid", "windows"}:
            raise ValueError("ocr_engine must be 'auto', 'rapid' or 'windows'")
        shot = self.screenshot(window=window, region=region, full_screen=full_screen)
        if engine == "rapid":
            from .ocr_rapid import recognize

            with tempfile.TemporaryDirectory(prefix="nxoperator-ocr-") as temp:
                image = Path(temp) / "shot.png"
                image.write_bytes(
                    shot.path.read_bytes() if shot.path is not None
                    else encode_png(shot.width, shot.height, shot.rgb)
                )
                detected = recognize(image)
            self.last_ocr_backend = "rapid"
            return [
                OcrLine(
                    text=str(item.get("text", "")),
                    x=int(item.get("x", 0)) + shot.rect.x,
                    y=int(item.get("y", 0)) + shot.rect.y,
                    width=int(item.get("width", 0)),
                    height=int(item.get("height", 0)),
                    score=float(item["score"]) if item.get("score") is not None else None,
                )
                for item in detected
            ]
        self.last_ocr_backend = "windows"
        script = Path(__file__).with_name("powershell") / "ocr.ps1"
        with tempfile.TemporaryDirectory(prefix="nxoperator-ocr-") as temp:
            image = Path(temp) / "shot.png"
            image.write_bytes((shot.path.read_bytes() if shot.path is not None else
                               encode_png(shot.width, shot.height, shot.rgb)))
            command = [
                self.powershell, "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(script), "-Path", str(image),
                "-Language", language or self.ocr_language,
                "-Scale", str(scale if scale is not None else self.ocr_scale),
            ]
            result = subprocess.run(command, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=90)
            if result.returncode != 0:
                raise RuntimeError("OCR failed: " + (result.stderr or result.stdout).strip())
            text = result.stdout.strip()
            if not text:
                return []
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                start, end = text.find("{"), text.rfind("}")
                if start < 0 or end < 0:
                    raise RuntimeError("OCR returned no JSON: " + text[:300])
                payload = json.loads(text[start:end + 1])
        lines = []
        for item in payload.get("lines", []):
            lines.append(OcrLine(
                text=str(item.get("text", "")),
                x=int(item.get("x", 0)) + shot.rect.x,
                y=int(item.get("y", 0)) + shot.rect.y,
                width=int(item.get("width", 0)),
                height=int(item.get("height", 0)),
            ))
        return lines

    def click_text(self, needle: str, *, exact: bool = False, index: int = 0,
                   region: ScreenRect | tuple[int, int, int, int] | None = None,
                   timeout: float = 0.0, full_screen: bool = False) -> OcrLine:
        """Find a visible label through OCR and click its box.

        Matching ignores whitespace because CJK lines are often returned with
        spaces between characters.
        """
        wanted = needle if exact else re.sub(r"\s+", "", needle).lower()
        deadline = time.time() + max(0.0, timeout)
        while True:
            lines = self.ocr(region=region, full_screen=full_screen)
            matches = []
            for line in lines:
                text = line.text if exact else re.sub(r"\s+", "", line.text).lower()
                if (text == wanted) if exact else (wanted in text):
                    matches.append(line)
            if len(matches) > index:
                found = matches[index]
                self.click(*found.center)
                return found
            if time.time() >= deadline:
                raise LookupError(f"text not found on screen: {needle!r}")
            time.sleep(0.25)

    @staticmethod
    def _ocr_key(text: str) -> str:
        """Normalise OCR output for label comparison.

        Windows OCR often breaks one word into several fragments
        (``Boolea n``, ``Earameters``).  Removing all whitespace and folding
        case makes a dialog label usable as a stable handle without retyping
        pixel coordinates for every window position.
        """
        return re.sub(r"\s+", "", text).strip().lower()

    def find_ocr_line(self, needle: str, *, exact: bool = False, index: int = 0,
                      window: Window | str | None = None,
                      region: ScreenRect | tuple[int, int, int, int] | None = None,
                      full_screen: bool = False, timeout: float = 0.0) -> OcrLine:
        """Return the OCR line matching a label, with absolute screen coordinates.

        Unlike :meth:`click_text` this is a lookup only, and it compares the
        whitespace-insensitive form of *both* sides, so an OCR label such as
        ``Diameter`` still matches when Windows inserts a space inside it.
        ``timeout`` is in seconds; zero means a single pass.
        """
        wanted = self._ocr_key(needle)
        deadline = time.time() + max(0.0, timeout)
        while True:
            lines = self.ocr(window=window, region=region, full_screen=full_screen)
            matches: list[tuple[OcrLine, bool, int]] = []
            for line in lines:
                seen = self._ocr_key(line.text)
                if (seen == wanted) if exact else (wanted in seen):
                    matches.append((line, seen == wanted, len(seen)))
            # A substring such as "Diameter" can also occur in a header like
            # "Axis, Diameter, and Height".  Prefer an exact label, then the
            # shortest candidate, before falling back to OCR reading order.
            matches.sort(key=lambda item: (0 if item[1] else 1, item[2], item[0].y, item[0].x))
            if len(matches) > index:
                return matches[index][0]
            if time.time() >= deadline:
                raise LookupError(f"OCR line not found: {needle!r}")
            time.sleep(0.25)

    def set_number_field(self, label: str, value: float | int | str, *, index: int = 0,
                         window: Window | str | None = None,
                         region: ScreenRect | tuple[int, int, int, int] | None = None,
                         full_screen: bool = False, timeout: float = 0.0,
                         x_offset: int = 197, exact: bool = False) -> OcrLine:
        """Fill a numeric field identified by its OCR label.

        The field is assumed to start about 197 px to the right of the label
        (the NX 2606 dialog layout), hence ``x_offset``.  Double-clicking the
        value selects it; NX edit fields are unreliable with Ctrl+A.  The
        return value is the label line, whose coordinates can be used to
        locate sibling controls in the same dialog without hard-coding the
        dialog's position.
        """
        line = self.find_ocr_line(label, exact=exact, index=index, window=window,
                                  region=region, full_screen=full_screen, timeout=timeout)
        self.double_click(line.x + x_offset, line.y + max(4, line.height // 2))
        self.wait(0.12)
        self.type_text(str(value))
        self.wait(0.08)
        self.chord("enter")
        self.wait(0.2)
        return line

    # --------------------------------------------------------------- NX helpers
    def set_wcs_point(self, x: float, y: float, z: float, *,
                      window: Window | str | None = None, timeout: float = 2.0) -> Window:
        """Set an NX Point dialog to an explicit WCS coordinate and confirm it.

        The dialogs that host points (Cylinder → ``...`` beside Specify Point,
        Extrude → point options, and so on) open a separate ``Point`` window.
        Its default is *Inferred Point*, which follows the cursor and ignores
        typed coordinates.  This helper switches the method to *Cursor
        Location* (the first coordinate-entry method in Designcenter 2606),
        types XC/YC/ZC in the WCS fields and presses OK.

        Coordinates are **WCS absolute millimetres**, matching the Reference
        dropdown in the dialog.  The caller changes Reference first when a
        different coordinate system is required.
        """
        if window is None:
            win = find_window("Point", exact=True, timeout=timeout)
        elif isinstance(window, Window):
            win = window
        else:
            win = find_window(str(window), exact=True, timeout=timeout)
        if not win.focus():
            raise RuntimeError("Point dialog did not come to the foreground")
        # The method dropdown sits at the top-right of the Point window.  The
        # popup can be scrolled to the current method, so its row positions are
        # not stable: OCR the popup and click the row that actually says
        # "Cursor Location".  (Clicking a fixed second row used to hit
        # "Inferred Point"; NX then silently ignored the typed coordinates.)
        def compact(text: str) -> str:
            return "".join(text.split()).lower()

        def is_cursor_location(text: str) -> bool:
            c = compact(text)
            return "ursor" in c and "locat" in c

        texts = [compact(line.text) for line in self.ocr(region=(
            win.rect.x, win.rect.y, win.rect.width, win.rect.height))]
        if not any(is_cursor_location(t) for t in texts):
            self.click(win.rect.x + win.rect.width - 18, win.rect.y + 43)
            self.wait(0.7)
            popup = self.ocr(region=(win.rect.x, win.rect.y + 45, 320, 420))
            hit = next((line for line in popup if is_cursor_location(line.text)), None)
            if hit is None:
                raise LookupError(
                    "Cursor Location not found in Point method popup: "
                    + str([line.text for line in popup]))
            self.click(*hit.center)
            self.wait(0.8)
            texts = [compact(line.text) for line in self.ocr(region=(
                win.rect.x, win.rect.y, win.rect.width, win.rect.height))]
            if not any(is_cursor_location(t) for t in texts):
                raise RuntimeError("Point dialog did not switch to Cursor Location")
        # XC / YC / ZC rows after switching to Cursor Location.
        for offset_y, value in ((217, x), (245, y), (271, z)):
            self.double_click(win.rect.x + 238, win.rect.y + offset_y)
            self.wait(0.1)
            self.type_text(str(value))
            self.wait(0.08)
            self.chord("enter")
            self.wait(0.12)
        self.wait(0.2)
        # OK is the left button at the bottom of the Point dialog.
        self.click(win.rect.x + 199, win.rect.y + 398)
        self.wait(0.35)
        return win

    def _search_popups(self, main: Window) -> list[Window]:
        candidates = []
        for win in windows():
            if win.pid != main.pid or win.handle == main.handle:
                continue
            if win.rect.width < 120 or win.rect.width > 900:
                continue
            if win.rect.height < 40 or win.rect.height > 900:
                continue
            if win.rect.y > main.rect.y + main.rect.height // 2:
                continue
            candidates.append(win)
        candidates.sort(key=lambda w: -w.rect.y)
        return candidates

    def _open_command_search(self, main: Window) -> list[Window]:
        _input.chord("ctrl+space")
        time.sleep(0.25)
        popups = self._search_popups(main)
        if popups:
            return popups
        # Some NX states keep keyboard focus on the graphics window and swallow the
        # shortcut. The search field itself is a reliable UI target, so click it.
        try:
            strip = ScreenRect(main.rect.x, main.rect.y, main.rect.width, 76)
            lines = self.ocr(region=strip)
            for line in lines:
                if "search" in line.text.lower():
                    self.click(*line.center)
                    time.sleep(0.35)
                    popups = self._search_popups(main)
                    if popups:
                        return popups
        except Exception:
            pass
        self.click(main.rect.x + int(main.rect.width * 0.85), main.rect.y + 25)
        time.sleep(0.35)
        return self._search_popups(main)

    def _parse_search_results(self, lines: Iterable[OcrLine]) -> list[SearchResult]:
        results: list[SearchResult] = []
        category = ""
        for line in sorted(lines, key=lambda item: (item.center[1], item.center[0])):
            text = line.text.strip()
            if text == "":
                continue
            key = self._ocr_key(text)
            if key.startswith("viewallresults") or key.startswith("noresults"):
                continue
            # NX 2606 groups command results under "Suggested Commands" and
            # "Other Commands".  The category row is not selectable.
            if key.endswith("commands"):
                category = text
                continue
            results.append(SearchResult(
                index=len(results),
                name=text,
                category=category,
                x=line.x,
                y=line.y,
                width=line.width,
                height=line.height,
                score=line.score,
            ))
        return results

    def search(
        self,
        query: str,
        *,
        settle: float = 0.9,
        timeout: float = 4.0,
        select: SearchResult | int | str | None = None,
    ) -> list[SearchResult]:
        """Search NX commands through the real Ctrl+Space popup.

        The NX 2606 search-results popup is owner-drawn: Win32
        ``EnumChildWindows`` returns no child HWNDs and UI Automation exposes
        no descendants.  The popup window is found through Win32 window
        enumeration, and its visible rows are read with OCR.  The popup is
        left open so :meth:`click_search_result` (or ``select=``) can choose a
        row; use Escape to dismiss it.
        """
        main = self.focus()
        self._open_command_search(main)
        self.chord("home")
        self.chord("shift+end")
        self.chord("delete")
        self.type_text(query)
        self.wait(settle)
        deadline = time.time() + max(0.0, timeout)
        popup: Window | None = None
        results: list[SearchResult] = []
        while True:
            popups = self._search_popups(main)
            if popups:
                candidate = max(popups, key=lambda item: item.rect.width * item.rect.height)
                lines = self.ocr(region=candidate.rect)
                results = self._parse_search_results(lines)
                popup = candidate
                # A "View all results" row means the popup has rendered even
                # when no direct command row exists.
                if results or any(
                    self._ocr_key(line.text).startswith("viewallresults")
                    for line in lines
                ):
                    break
            if time.time() >= deadline:
                break
            self.wait(0.25)
        self._last_search_popup = popup
        self._last_search_results = results
        if select is not None:
            if not results:
                raise LookupError(f"NX command search returned no results for {query!r}")
            self.click_search_result(select)
        return results

    def click_search_result(
        self,
        result: SearchResult | int | str,
        *,
        settle: float = 0.8,
    ) -> SearchResult:
        """Click one row from the most recent :meth:`search` popup."""
        if isinstance(result, SearchResult):
            target = result
        elif isinstance(result, int):
            try:
                target = self._last_search_results[result]
            except IndexError as exc:
                raise IndexError(
                    f"search result index {result} out of range "
                    f"({len(self._last_search_results)} rows)"
                ) from exc
        else:
            key = self._ocr_key(result)
            target = next(
                (item for item in self._last_search_results
                 if self._ocr_key(item.name) == key),
                None,
            )
            if target is None:
                target = next(
                    (item for item in self._last_search_results
                     if key in self._ocr_key(item.name)),
                    None,
                )
            if target is None:
                names = ", ".join(item.name for item in self._last_search_results)
                raise LookupError(
                    f"search result not found: {result!r}; available: {names}"
                )
        self.click(*target.center)
        self.wait(settle)
        return target

    def invoke_search_command(self, name: str, *, result_index: int = 0,
                              settle: float = 0.55, popup_pid: int | None = None) -> Window | None:
        """Use NX's Ctrl+Space command search and choose a result.

        The result list is a separate top-level popup. The first command row is
        located from the popup's own rectangle, not from hard-coded screen
        coordinates.
        """
        main = self.focus()
        self._open_command_search(main)
        # The search field is an NX edit control; Ctrl+A is not a reliable
        # select-all there. Clear it with line selection keys instead.
        _input.chord("home")
        _input.chord("shift+end")
        _input.chord("delete")
        _input.type_text(name)
        time.sleep(settle)
        candidates = self._search_popups(main)
        if not candidates:
            raise RuntimeError("NX command-search popup did not appear")
        popup = candidates[0]
        offset_x, offset_y = self.search_result_offset
        self._action_log.append(f"search command {name!r}")
        self.click(popup.rect.x + offset_x, popup.rect.y + offset_y + result_index * 32)
        return popup

    # ------------------------------------------------------------ sketch helpers
    #
    # Calibrated on Designcenter 2606 at 1832x986 (DPI 1).  The viewport
    # coordinates are relative to the main window rectangle, so the helpers keep
    # working when the window sits at a different screen position.  Dialog fields
    # are located through OCR labels (Width / Height / Diameter / Distance), not
    # hard-coded field pixels.

    #: Viewport points relative to the main window's top-left corner.
    SKETCH_CALIBRATION: dict[str, tuple[int, int] | tuple[tuple[int, int], tuple[int, int]]] = {
        "plane_top": (1258, 618),  # Top (XY) candidate plane in the Create Sketch preview
        "plane_ok": (569, 401),  # OK of the Create Sketch panel
        "origin": (1084, 589),  # sketch origin used as the first Rectangle corner
        "circle_center": (1184, 571),  # default Circle center for the walkthrough
        "offset_select_box": ((1028, 508), (1328, 688)),  # rubber band around sketch curves
    }

    def new_part(self, name: str, folder: str | None = None, *, template: str = "Model",
                 timeout: float = 120.0, settle: float = 8.0) -> Window:
        """Create a new Model part through the New dialog.

        ``Ctrl+N`` is the one shortcut that works both from the NX start page
        and from a Designcenter Modeling window (the older File-menu path was
        wrong on the start page).  The New dialog is 913x775 on this machine:
        the Model template tab row sits at +34,+98, the Model tile at +80,+243,
        the Name field at +200,+583, the Folder field at +300,+612 and OK at
        +790,+749.  The OK click first tries OCR so a small layout change does
        not silently miss the button.
        """
        main = self.focus()
        if template != "Model":
            raise ValueError("new_part currently supports the Model template only")
        self.wait(0.3)
        self.chord("ctrl+n")
        # NX 2606 can take >15 s on a cold start to bring up the New dialog
        # after Ctrl+N; the window is still coming up while the start page is
        # being initialised.  Give it enough time instead of retrying Ctrl+N
        # (a retry can race the dialog and open a second one).
        win = self.wait_for_window("New", exact=True, timeout=45)
        win.focus()
        self.wait(0.4)
        self.click(win.rect.x + 34, win.rect.y + 98)  # Model tab
        self.wait(0.5)
        self.click(win.rect.x + 80, win.rect.y + 243)  # Model template tile
        self.wait(0.4)
        self.click(win.rect.x + 200, win.rect.y + 583)  # Name
        _clear_text_field(self)
        self.type_text(name)
        self.wait(0.2)
        if folder is not None:
            self.click(win.rect.x + 300, win.rect.y + 612)  # Folder
            _clear_text_field(self)
            self.type_text(folder)
            self.wait(0.2)
        try:
            ok = self.find_ocr_line("OK", exact=True, window=win, timeout=2.0)
            self.click(*ok.center)
        except LookupError:
            self.click(win.rect.x + 790, win.rect.y + 749)
        modeling = None
        deadline = time.time() + timeout
        while time.time() < deadline:
            modeling = next((w for w in windows() if "Designcenter Modeling" in w.title), None)
            if modeling is not None:
                break
            time.sleep(0.5)
        if modeling is None:
            raise RuntimeError("new_part: Designcenter Modeling window did not appear")
        modeling.focus()
        self.wait(settle)
        return modeling

    def launch_designcenter(self, *, timeout: float = 180.0,
                            shortcut: str | Path | None = None) -> Window:
        """Launch Designcenter/NX when it is not already running and wait for readiness.

        The start page is the window titled ``Designcenter``; once a part is
        open the same window is titled ``Designcenter Modeling``.  If any
        ``ugraf.exe`` already exists this method only waits (NX start-up is
        slow and a second launch competes for the single NX session).
        """
        if not any(w.process == "ugraf.exe" for w in windows()):
            candidates: list[Path] = []
            if shortcut is not None:
                candidates.append(Path(shortcut))
            program_data = Path(os.environ.get("ProgramData", r"C:\ProgramData"))
            candidates.append(program_data / "Microsoft" / "Windows" / "Start Menu" /
                              "Programs" / "Siemens Designcenter" / "Designcenter.lnk")
            picked = next((item for item in candidates if item.exists()), None)
            if picked is None:
                raise FileNotFoundError(
                    "Designcenter shortcut not found; pass shortcut=<Designcenter.lnk or ugraf.exe>"
                )
            os.startfile(str(picked))
        deadline = time.time() + max(0.0, timeout)
        while time.time() < deadline:
            ready = next(
                (w for w in windows()
                 if w.process == "ugraf.exe"
                 and (w.title == "Designcenter" or "Designcenter Modeling" in w.title)),
                None,
            )
            if ready is not None:
                ready.focus()
                self.wait(0.5)
                return ready
            time.sleep(0.5)
        raise RuntimeError(
            "launch_designcenter: Designcenter did not show its start page or Modeling window "
            f"within {timeout:.0f}s"
        )

    def quick_start(self, name: str, folder: str | None = None, *,
                    launch_timeout: float = 180.0, timeout: float = 120.0,
                    settle: float = 8.0, shortcut: str | Path | None = None) -> Window:
        """Quick start: launch NX, wait for it, create a new Model part named ``name``.

        The call ends with NX left open on the new empty Model part; it does
        not save or close NX.  This is intended as the first line of a UI
        walkthrough script.
        """
        self.launch_designcenter(timeout=launch_timeout, shortcut=shortcut)
        return self.new_part(name, folder, timeout=timeout, settle=settle)

    def create_sketch(self, *, plane: str = "Top", settle: float = 3.5,
                      timeout: float = 20.0) -> Window:
        """Start a Sketch on a principal plane of the active part.

        Uses Ctrl+Space search for ``Sketch``.  The Create Sketch dialog opens at
        the right edge of the main window and lists the principal planes in the
        viewport as ``Top`` / ``Front`` / ``Right`` labels.  The plane is picked
        by clicking its **label** through OCR (the old calibrated plane cell
        moved with the NX 2606 dialog layout), then the dialog's own ``OK``
        button is pressed.  If the first OK leaves the dialog open (the label
        click did not select the plane), the plane area is clicked once more
        before retrying OK.

        The call fails loudly if no window titled ``Designcenter Sketch``
        appears, so a missed plane click is never mistaken for success.
        """
        if plane not in ("Top", "Front", "Right"):
            raise ValueError("create_sketch supports the Top / Front / Right planes")
        existing = next((w for w in windows() if "Designcenter Sketch" in w.title), None)
        if existing is not None and not any(
                w.process == "ugraf.exe" and w.title.strip() in
                ("Create Sketch", "Create Sketch ", "Sketch") for w in windows()):
            existing.focus()
            self.wait(0.4)
            return existing
        main = self.focus()
        self.invoke_search_command("Sketch")
        dialog = self.wait_for_window("Create Sketch", exact=True, timeout=timeout)
        dialog.focus()
        self.wait(0.6)
        # Click the plane label in the graphics window.  The dialog covers the
        # right edge, so search the free viewport area left of it.
        region = (
            main.rect.x + 250,
            main.rect.y + 160,
            max(420, main.rect.width - 700),
            max(300, main.rect.height - 280),
        )
        clicks = {"Top": (950, 540), "Front": (700, 470), "Right": (1150, 470)}
        try:
            label = self.find_ocr_line(plane, exact=True, region=region, timeout=4.0)
            self.click(*label.center)
            self.wait(0.8)
        except LookupError:
            # Fall back to the calibrated plane cell from the 1832x1026 layout.
            dx, dy = clicks[plane]
            self.click(main.rect.x + dx, main.rect.y + dy)
            self.wait(0.7)
        for _attempt in range(3):
            dialog = next((w for w in windows()
                           if w.process == "ugraf.exe"
                           and w.title.strip() == "Create Sketch"), None)
            if dialog is None:
                break
            try:
                ok = self.find_ocr_line("OK", window=dialog, timeout=2.0)
                self.click(*ok.center)
            except LookupError:
                rect = dialog.rect
                self.click(rect.x + rect.width - 110, rect.y + rect.height - 24)
            self.wait(1.2)
            dialog = next((w for w in windows()
                           if w.process == "ugraf.exe"
                           and w.title.strip() == "Create Sketch"), None)
            if dialog is None:
                break
            # The dialog is still open: the plane was not selected.  Click the
            # plane area itself (a second click on a selected plane would only
            # re-confirm it) and try OK again.
            dx, dy = clicks[plane]
            self.click(main.rect.x + dx, main.rect.y + dy)
            self.wait(0.8)
        deadline = time.time() + 12.0
        while time.time() < deadline:
            sketch_window = next((w for w in windows() if "Designcenter Sketch" in w.title), None)
            dialog = next((w for w in windows()
                           if w.process == "ugraf.exe" and w.title.strip() == "Create Sketch"), None)
            if sketch_window is not None and dialog is None:
                sketch_window.focus()
                self.wait(settle)
                return sketch_window
            time.sleep(0.4)
        raise RuntimeError("create_sketch: Designcenter Sketch window did not appear "
                           "(plane selection missed?)")

    def close_panel(self, *, title: str = "Close", timeout: float = 2.0) -> None:
        """Click the Close button of the docked command panel (Rectangle/Circle)."""
        main = self.focus()
        region = (main.rect.x + 360, main.rect.y + 40, 520, 520)
        line = self.find_ocr_line(title, exact=True, region=region, timeout=timeout)
        self.click(*line.center)
        self.wait(0.4)

    def sketch_rectangle(self, width: float | int, height: float | int, *,
                         at_origin: bool = True) -> None:
        """Draw a sketch Rectangle from the origin with typed Width/Height.

        NX 2606's Rectangle panel defaults to 32x32; after the first corner is
        placed the Size fields drive the preview.  Enter accepts the second
        corner with the typed sizes.
        """
        if not at_origin:
            raise ValueError("sketch_rectangle currently places the first corner at the sketch origin")
        main = self.focus()
        self.invoke_search_command("Rectangle")
        self.wait(1.5)
        dx, dy = self.SKETCH_CALIBRATION["origin"]  # type: ignore[misc]
        self.click(main.rect.x + dx, main.rect.y + dy)
        self.wait(0.7)
        self.set_number_field("Width", width)
        self.wait(0.4)
        self.set_number_field("Height", height)
        self.wait(0.4)
        self.chord("enter")
        self.wait(0.5)
        self.close_panel()

    def sketch_circle(self, diameter: float | int, *,
                      center: tuple[int, int] | None = None) -> None:
        """Draw a sketch Circle: click the center, type Diameter, Enter, close."""
        main = self.focus()
        self.invoke_search_command("Circle")
        self.wait(1.5)
        if center is None:
            dx, dy = self.SKETCH_CALIBRATION["circle_center"]  # type: ignore[misc]
            center = (main.rect.x + dx, main.rect.y + dy)
        self.click(*center)
        self.wait(0.7)
        self.set_number_field("Diameter", diameter)
        self.wait(0.4)
        self.chord("enter")
        self.wait(0.6)
        self.close_panel()

    def sketch_offset_curves(self, distance: float | int, *,
                             select_box: tuple[int, int, int, int] | None = None,
                             settle: float = 2.0) -> None:
        """Offset Curve: rubber-band select the sketch curves, set Distance, OK.

        Reproduces the NX 2606 flow captured for the AI-CAD parity report:
        Ctrl+Space ``Offset Curve`` → drag-select the connected rectangle and
        circle (Connected Curves gives 5 objects) → ``Distance`` → OK.  The
        defaults (Create Dimension checked, Symmetric Offset off, Number of
        Copies 1, Cap Options Extension Cap) are left untouched.
        """
        main = self.focus()
        self.invoke_search_command("Offset Curve")
        self.wait(settle)
        if select_box is None:
            (x0, y0), (x1, y1) = self.SKETCH_CALIBRATION["offset_select_box"]  # type: ignore[misc]
            x0 += main.rect.x
            x1 += main.rect.x
            y0 += main.rect.y
            y1 += main.rect.y
        else:
            x0, y0, x1, y1 = select_box
        self.drag(x0, y0, x1, y1, duration=0.5)
        self.wait(1.2)
        self.set_number_field("Distance", distance)
        self.wait(0.8)
        # NX renders the default button as "< OK >"; match the substring, not the whole line.
        ok = self.find_ocr_line("OK", timeout=3.0)
        self.click(*ok.center)
        self.wait(1.2)

    def sketch_circles_by_clicks(self, pairs: Iterable[tuple[tuple[int, int], tuple[int, int]]],
                                 *, settle: float = 0.8) -> None:
        """Draw sketch circles with two mouse clicks each: centre, then rim.

        ``pairs`` is an iterable of ``((cx, cy), (rx, ry))`` in absolute screen
        pixels.  The size is only what the clicks produce; drive it afterwards
        with Rapid Dimension when an exact diameter is required.  The Circle
        panel stays open between the pairs and is closed at the end.
        """
        self.focus()
        self.invoke_search_command("Circle")
        self.wait(1.5)
        for center, rim in pairs:
            self.click(*center)
            self.wait(settle)
            self.click(*rim)
            self.wait(settle)
        self.close_panel()

    def sketch_finish(self, *, timeout: float = 20.0) -> Window:
        """Finish the active sketch and wait for the Modeling window.

        Uses Ctrl+Space command search for ``Finish Sketch``; fails loudly when
        the Modeling window does not appear.
        """
        self.focus()
        self.invoke_search_command("Finish Sketch")
        deadline = time.time() + timeout
        while time.time() < deadline:
            win = next((w for w in windows() if "Designcenter Modeling" in w.title), None)
            if win is not None:
                win.focus()
                self.wait(1.2)
                return win
            time.sleep(0.4)
        raise RuntimeError("sketch_finish: Designcenter Modeling window did not appear")

    def extrude_distance(self, distance: float | int, *, end_index: int = 1,
                         settle: float = 2.0) -> None:
        """Extrude with an End Distance and click ``OK``.

        The Extrude dialog lists ``Distance`` twice (Start, End); the End field
        is the second one on this machine (``end_index=1``).  The section is
        left to NX's automatic selection of the sketch curves.
        """
        self.focus()
        self.invoke_search_command("Extrude")
        self.wait(settle)
        self.set_number_field("Distance", distance, index=end_index)
        self.wait(0.8)
        ok = self.find_ocr_line("OK", timeout=3.0)
        self.click(*ok.center)
        self.wait(settle)

    def save(self, *, settle: float = 2.0) -> None:
        """Save the active part (Ctrl+S)."""
        self.focus()
        self.chord("ctrl+s")
        self.wait(settle)

    def open_extrude(self, *, timeout: float = 3.0):
        """Return the open NX Extrude dialog, opening the command if needed.

        The returned :class:`nxoperator.extrude.ExtrudeDialog` exposes every
        Extrude control as an object: ``section``, ``direction``, ``limits``
        (``start`` / ``end``), ``boolean``, ``draft``, ``offset``,
        ``settings`` and ``footer``.  See ``docs/nx-extrude-dialog.md``.
        """
        from .extrude import ExtrudeDialog

        return ExtrudeDialog.open(self, timeout=timeout)

    def open_revolve(self, *, timeout: float = 3.0):
        """Return the open NX Revolve dialog, opening the command if needed.

        The returned :class:`nxoperator.revolve.RevolveDialog` exposes every
        Revolve control as an object: ``section``, ``axis`` (``vector`` /
        ``point``), ``limits`` (``start`` / ``end``), ``boolean``, ``offset``,
        ``settings`` and ``footer``.  See ``docs/nx-revolve-dialog.md``.
        """
        from .revolve import RevolveDialog

        return RevolveDialog.open(self, timeout=timeout)

    def open_edge_blend(self, *, timeout: float = 3.0):
        """Open the NX 2606 Edge Blend dialog and return its objects.

        The returned :class:`nxoperator.edge_blend.EdgeBlendDialog` exposes
        every control of the command: edge selection and rules, Continuity,
        Shape (Circular / Conic), radius fields, Variable Radius, Corner
        Setback, Stop Short of Corner, Length Limit, Overflow, Settings, the
        footer and the title-bar options.
        """
        from .edge_blend import EdgeBlendDialog
        return EdgeBlendDialog.open(self, timeout=timeout)

    def open_face_blend(self, *, timeout: float = 12.0):
        """Open the NX 2606 Face Blend dialog and return its objects.

        The returned :class:`nxoperator.face_blend.FaceBlendDialog` exposes
        every control of the command: the type (Two-face / Three-face /
        Feature Intersection Edge), face/edge selection with reverse
        directions, the viewport face and edge filters plus their Options
        window, Cross Section (Orientation, Width Method, Shape, Radius
        Method, Radius and the mode-dependent fields), Width Limits, Trim
        (including Length Limit), Settings, the footer and the title-bar
        options.  See ``docs/nx-face-blend-dialog.md``.
        """
        from .face_blend import FaceBlendDialog
        return FaceBlendDialog.open(self, timeout=timeout)

    def open_chamfer(self, *, timeout: float = 3.0):
        """Return the open NX Chamfer dialog, opening the command if needed.

        The returned :class:`nxoperator.chamfer.ChamferDialog` exposes every
        Chamfer control as an object: ``edge``, ``cross_section``,
        ``distance``, ``length_limit``, ``settings``, ``footer`` and the
        viewport overlays ``quick_edit`` / ``edge`` rules.  See
        ``docs/nx-chamfer-dialog.md``.
        """
        from .chamfer import ChamferDialog

        return ChamferDialog.open(self, timeout=timeout)

    def open_shell(self, *, timeout: float = 3.0):
        """Return the open NX Shell dialog, opening the command if needed.

        The returned :class:`nxoperator.shell.ShellDialog` exposes every
        Shell control as an object: ``type``, ``face``, ``body``,
        ``thickness``, ``alternate``, ``settings``, ``footer`` and the
        viewport face-rule overlay.  See ``docs/nx-shell-dialog.md``.
        """
        from .shell import ShellDialog

        return ShellDialog.open(self, timeout=timeout)

    def open_hole(self, *, timeout: float = 3.0):
        """Return the open NX Hole dialog, opening the command if needed.

        The returned :class:`nxoperator.hole.HoleDialog` exposes every Hole
        control as an object: ``type``, ``form`` / ``hole_size``, ``standard``,
        ``size``, ``fit``, ``screw_type``, ``screw_size``, ``diameter``,
        ``clearance``, ``cbore``, ``csink``, ``taper``, ``thread``,
        ``chamfer``, ``relief``, ``position``, ``direction``, ``limit``,
        ``boolean``, ``settings``, ``hole_series``, ``footer`` and
        ``dialog_options``.  See ``docs/nx-hole-dialog.md``.
        """
        from .hole import HoleDialog

        return HoleDialog.open(self, timeout=timeout)

    def open_draft(self, *, timeout: float = 3.0):
        """Return the open NX Draft dialog, opening the command if needed.

        The returned :class:`nxoperator.draft.DraftDialog` exposes every
        Draft control as an object: ``type``, ``direction``, ``method``
        (Stationary Face / Parting Face / Stationary and Parting Face),
        ``stationary_face``, ``parting_face``, ``faces``, ``angle``,
        ``draft_both_sides``, ``symmetric_angle``, ``stationary_edge``,
        ``reverse_side``, ``variable_draft_points``, ``face_list``,
        ``settings``, ``footer`` and ``dialog_options``.  See
        ``docs/nx-draft-dialog.md``.
        """
        from .draft import DraftDialog

        return DraftDialog.open(self, timeout=timeout)

    def open_trim_body(self, *, timeout: float = 3.0):
        """Return the open NX Trim Body dialog, opening the command if needed.

        The returned :class:`nxoperator.trim.TrimDialog` exposes every
        Trim Body control as an object: ``target``, ``tool_option``, ``tool``
        (Face or Plane), ``specify_plane`` (New Plane, with the secondary
        ``TrimPlaneDialog``), ``reverse_direction``, ``settings``, ``footer``,
        ``dialog_options`` and the viewport ``hud``.  See
        ``docs/nx-trim-dialog.md``.
        """
        from .trim import TrimDialog

        return TrimDialog.open(self, timeout=timeout)

    def open_explosions(self, *, timeout: float = 8.0):
        """Return the NX 2606 **Explosions** docked panel.

        The returned :class:`nxoperator.explode.ExplosionsPanel` exposes the
        explosion list (``Name`` / ``Used in Views`` / ``Work``), the eight
        toolbar actions (New Explosion, Copy to New Explosion, Edit Explosion,
        Create Traceline, Show Explosion in Work View, Hide Explosion in
        Visible View, Delete Explosion and Information), the row context menu
        and the inline rename.  The panel is opened from
        **Assemblies > Explosions** when it is not already open.  See
        ``docs/nx-explode-dialog.md``.
        """
        from .explode import ExplosionsPanel

        return ExplosionsPanel.open(self, timeout=timeout)

    def open_edit_explosion(self, name: str | None = None, *,
                            timeout: float = 10.0):
        """Return the NX 2606 **Edit Explosion** dialog.

        An already open dialog is reused.  Otherwise the Explosions panel is
        opened and ``name`` selects the explosion row to edit; with no
        ``name`` a new explosion is created through **New Explosion**.  The
        returned :class:`nxoperator.explode.EditExplosionDialog` exposes
        ``select_component_row`` / ``pick_component``, ``explosion_type`` and
        ``set_explosion_type``, ``show_orientation``, ``move_handles_only``,
        ``auto_explode_all`` / ``auto_explode_selected``, ``unexpload_selected``
        / ``unexpload_all`` / ``original_position``, ``explosion_name`` and
        ``use_additional_directions`` under ``Settings``, and the ``ok`` /
        ``apply`` / ``cancel`` footer.
        """
        from .explode import EditExplosionDialog, ExplosionsPanel

        found = EditExplosionDialog.wait_open(self, timeout=0.8)
        if found is not None:
            return found
        panel = ExplosionsPanel.open(self, timeout=timeout)
        if name is None:
            return panel.new_explosion(timeout=timeout)
        return panel.edit_explosion(name, timeout=timeout)

    def open_split_body(self, *, timeout: float = 3.0):
        """Return the open NX Split Body dialog, opening it if needed.

        The returned :class:`nxoperator.split_body.SplitBodyDialog` exposes
        every Split Body control as an object: ``target`` (Select Body row and
        its viewport ``hud``: body rules, ``...`` Options and shortcut menu),
        ``tool_option`` (Face or Plane / New Plane / Extrude / Revolve),
        ``tool`` (Select Face or Plane row and face-rule HUD),
        ``specify_plane`` (New Plane row, quick-plane palette and the secondary
        :class:`~nxoperator.trim.TrimPlaneDialog` with all fifteen plane
        types), ``section`` (Extrude/Revolve Select Curve row, sketch-section
        and curve-rule icons, curve-rule HUD with the Stop at Intersection /
        Follow Fillet / Chain within Feature toggles and Options),
        ``direction`` / ``axis_vector`` / ``axis_point`` (the Specify Vector /
        Specify Point rows with their method palettes and the Vector / Point
        dialogs), ``settings`` (Tolerance, Keep Imprinted Edges, Show Result),
        ``footer`` (OK / Apply / Cancel) and ``dialog_options`` (Split Body
        (Less)/(More), favorites, collapse, Reset, Help).  The command is
        reached through the Ctrl+Space search result ``Split Body`` or
        :meth:`SplitBodyDialog.open_from_ribbon`.  See
        ``docs/nx-split-body-dialog.md``.
        """
        from .split_body import SplitBodyDialog

        return SplitBodyDialog.open(self, timeout=timeout)

    def open_ruled(self, *, timeout: float = 8.0):
        """Return the open NX **Ruled** (Ruled Surface) dialog, opening it if needed.

        The returned :class:`nxoperator.ruled.RuledDialog` exposes every
        Ruled control as an object: ``section1`` / ``section2`` (the Select
        Curve row, its viewport ``hud`` with curve rules, Stop at
        Intersection / More / Snap Point, and the Specify Origin Curve row),
        ``alignment`` (Preserve Shape, Alignment method and the extra rows
        for By Points / Distance / Angle / Spine Curve / Developable),
        ``settings`` (Body Type, Split Output along Boundary Curves,
        G0 (Position), Preview, Show Result), ``footer`` (OK / Apply /
        Cancel) and ``dialog_options`` (Ruled (Less)/(More), collapsed
        groups, favorites, collapse, Reset, Help).  The command is reached
        through the Ctrl+Space search result ``Ruled``.  See
        ``docs/nx-ruled-dialog.md``.
        """
        from .ruled import RuledDialog

        return RuledDialog.open(self, timeout=timeout)

    def open_subtract(self, *, timeout: float = 3.0):
        """Return the open NX Subtract (Boolean) dialog, opening it if needed.

        The returned :class:`nxoperator.subtract.SubtractDialog` exposes every
        Subtract control as an object: ``target`` and ``tool`` selection rows
        with the viewport ``hud`` (body filter dropdown and ``...`` options),
        ``settings`` (Keep Target / Keep Tool / Tolerance), the ``preview``
        checkbox, ``footer`` (Show Result / OK / Apply / Cancel) and
        ``dialog_options`` (Subtract (Less) / Subtract (More), favorites,
        collapse, reset, Help).  See ``docs/nx-subtract-dialog.md``.
        """
        from .subtract import SubtractDialog

        return SubtractDialog.open(self, timeout=timeout)

    def open_intersect(self, *, timeout: float = 3.0):
        """Return the open NX Intersect (Boolean) dialog, opening it if needed.

        The returned :class:`nxoperator.intersect.IntersectDialog` exposes every
        Intersect control as an object: ``target`` and ``tool`` selection rows
        with the viewport ``hud`` (body filter dropdown and ``...`` options),
        ``settings`` (Keep Target / Keep Tool / Tolerance), the ``preview``
        checkbox, ``footer`` (Show Result / OK / Apply / Cancel) and
        ``dialog_options`` (Intersect (Less) / Intersect (More), favorites,
        collapse, reset, Help).  See ``docs/nx-intersect-dialog.md``.
        """
        from .intersect import IntersectDialog

        return IntersectDialog.open(self, timeout=timeout)

    def open_face_curvature(self, *, timeout: float = 3.0):
        """Return the open NX Face Curvature Analysis dialog, opening it if needed.

        The returned :class:`nxoperator.face_curvature.FaceCurvatureDialog`
        exposes every Face Curvature Analysis control as an object: ``type``
        (Gaussian / Absolute / Minimum / Maximum / Mean / Normal / Sectional /
        U / V), ``target`` (Select Face row) with the viewport ``hud`` (six
        face rules and the ``...`` Options window), ``normals`` (Reverse All /
        Select Target to Reverse), ``normal`` (Vector / Orientation and the
        Specify Vector row with its palette and Vector dialog),
        ``sectional`` (Plane / Orientation), ``display`` (Color Plot /
        Contours / Both, Show Zero Contour, Number of Contour, Contour Shift,
        Scaling, Range %, Center %), ``settings`` (Contour Refinement,
        Display Resolution), ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (Analysis (Less) / (More), favorites, collapse,
        reset, Help).  See ``docs/nx-face-curvature-dialog.md``.
        """
        from .face_curvature import FaceCurvatureDialog

        return FaceCurvatureDialog.open(self, timeout=timeout)

    def open_milling_tool(self, *, timeout: float = 40.0):
        """Return the open NX 2606 CAM Milling Tool-5 Parameters dialog.

        Start in the Manufacturing application with a CAM setup, then use
        Home -> Create Tool (or Ctrl+Space -> Manufacturing first).  The
        returned :class:`nxoperator.milling_tool.MillingToolDialog` exposes
        ``tabs`` (Tool / Shank / Holder / More), ``dimensions`` (D, R1, B, A,
        L, FL, Flutes, RD, RL), ``description``, ``numbers``, ``offsets``,
        ``information``, ``library``, ``preview``, ``shank``, ``holder``,
        ``more`` (Direction, Manual Tool Change, Coolant Through, Holder
        Number, Text, Tracking Points, Z Mount, Tool Color, Ramp Angle,
        Helical Diameter, Min Ramp Length, Max Cut Width and their units) and
        ``footer`` (OK / Cancel).  See ``docs/nx-milling-tool-dialog.md``.
        """
        from .milling_tool import MillingToolDialog

        return MillingToolDialog.open(self, timeout=timeout)

    def open_face_mill_midpass(self, *, row: tuple[int, int] | None = None,
                               timeout: float = 45.0):
        """Return the open NX 2606 CAM Face Mill - Mid Pass operation dialog.

        Open the CAM part in the Manufacturing application; the operation is
        ``mill_planar`` / ``FACE_MILL_MIDPASS``.  The method double-clicks the
        ``FACE_MILL_MIDPASS`` row in the Operation Navigator (or accepts its
        ``row`` point).  The returned
        :class:`nxoperator.face_mill_midpass.FaceMillDialog` exposes every
        page as an object: ``main`` (Tool, Specify Cut Area, Use Final Floor
        Stock Same As Part, Blank, Floor Blank Thickness + unit, Cut Levels
        Mode, Depth Per Cut + unit, Pattern Type, Extension Distance, Pattern
        Offset, Reverse Direction), ``geometry`` (Geometry group, Specify
        Part, Part Stock, Select Check Wall, Wall Stock, Specify Check, Check
        Stock, Ignore Holes, Hole Size <= + unit, Holes, Exclude Edges),
        ``axis_avoidance`` (Avoidance Type), ``feeds_speeds`` (Set Machining
        Data, Surface Speed, Feed per Tooth, Reset from Table, Spindle Speed,
        Output Mode, Direction, Range Status, Text Status, Cut, Output,
        Approach, Engage, First Cut, Set Non Cut Units, Set Cut Units,
        Automatic Feed Rate Optimization and the More group toggles),
        ``strategy`` (Cut Order Between Levels, Region Sequencing),
        ``non_cutting_moves`` (``engage_retract``, ``traverse``,
        ``region_start_point``, ``avoidance_points`` and ``show(name)``),
        ``tol_clearance`` (Method, Intol, Outol, Tool Holder / Shank / Neck
        clearances), ``tool_program_machine`` (Program, Start/End of Path
        Events, Motion Output Type, Output, Tool Change Settings, Description,
        Notes), ``options`` (Edit Display, Customize Dialog, Preview),
        ``actions`` (Generate, Replay, Display Resulting IPW, Check Tool
        Path, List, Select Tool Path) and ``footer`` (OK / Cancel).
        See ``docs/nx-face-mill-midpass-dialog.md``.
        """
        from .face_mill_midpass import FaceMillDialog

        return FaceMillDialog.open(self, row=row, timeout=timeout)

    def open_create_geometry(self, *, timeout: float = 45.0):
        """Return the NX 2606 CAM **Create Geometry** dialog, opening it if needed.

        Start in the Manufacturing application with a CAM setup, then use
        Home -> Insert -> Create Geometry (Ctrl+Space search of the same name
        is the fallback).  The returned
        :class:`nxoperator.create_geometry.CreateGeometryDialog` exposes
        ``type`` (16 CAM types + Browse ..., default template prompt),
        ``subtype`` (MCS / WORKPIECE / MILL_TURN_WORKPIECE / MILL_AREA /
        MILL_BND / MILL_TEXT icon buttons, names read by hovering),
        ``location`` (Geometry: GEOMETRY / MCS_LOCAL / MCS_MAIN / NONE /
        WORKPIECE), ``name`` (editable System Name and User-defined Name),
        ``footer`` (OK / Apply / Cancel) and ``ok()`` which returns the
        follow-up MCS or Workpiece dialog.  See
        ``docs/nx-create-geometry-dialog.md``.
        """
        from .create_geometry import CreateGeometryDialog

        return CreateGeometryDialog.open(self, timeout=timeout)

    def open_create_operation(self, *, timeout: float = 45.0):
        """Return the NX 2606 CAM **Create Operation** dialog, opening it if needed.

        Start in the Manufacturing application with a CAM setup, then use
        Home -> Insert -> Create Operation (Ctrl+Space search of the same name
        is the fallback).  The returned
        :class:`nxoperator.create_operation.CreateOperationDialog` exposes
        ``type`` (16 CAM template types plus Browse ...), ``subtype`` (the
        183 subtype icons by tooltip name or System Name), ``location`` and
        direct ``program`` / ``tool`` / ``geometry`` / ``method`` dropdowns,
        ``name`` (editable System Name and User-defined Name), ``footer``
        (OK / Apply / Cancel) and ``ok()`` / ``apply()`` returning the
        follow-up operation dialog wrapper.  See
        ``docs/nx-create-operation-dialog.md``.
        """
        from .create_operation import CreateOperationDialog

        return CreateOperationDialog.open(self, timeout=timeout)

    def open_postprocess(self, *, row: tuple[int, int] | None = None,
                         timeout: float = 45.0):
        """Return the NX 2606 CAM **Postprocess** dialog, opening it if needed.

        Open a CAM part in Manufacturing and optionally pass the screen ``row``
        of a generated operation; the helper clicks that row, waits for any
        Work in Progress regeneration, then clicks the enabled Post Process
        ribbon icon.  The returned
        :class:`nxoperator.postprocessor.PostProcessDialog` exposes the
        postprocessor list and browse picker (``postprocessors``, including
        ``browse_postprocessor()`` and ``select(name)``), Post Hub actions
        (``post_hub``), Output Settings (``output_settings``: Units, Output
        Warnings, Review Tools, Output Ball Center), Output Files
        (``output_files``: read-only File Name and Output Directory, editable
        File Extension, Browse for an Output File or Directory, List Output),
        ``footer`` (OK / Apply / Cancel), ``dialog_options`` (Less / More,
        Save Favorite As, Collapse Dialog, Reset, Help) and process helpers
        (``apply_and_wait`` / ``ok_and_wait`` returning PostProcessResult with
        warnings and the NC listing).  See ``docs/nx-postprocess-dialog.md``.
        """
        from .postprocessor import PostProcessDialog

        return PostProcessDialog.open(self, row=row, timeout=timeout)

    def open_tool_path_report(self, *, row: tuple[int, int] | None = None,
                              timeout: float = 45.0):
        """Return the NX 2606 CAM **Tool Path Report** dialog, opening it if needed.

        Open a CAM part in Manufacturing and optionally pass the screen ``row``
        of a generated operation.  The helper clicks the Home ribbon tab and the
        Tool Path Report icon (Home -> Display -> Tool Path Report) and returns
        the :class:`nxoperator.tool_path_report.ToolPathReportDialog` exposing
        ``report_view`` (Show Findings / Reset Report), ``records`` (tree of
        PROGRAM -> operation -> Start / Level-1 -> CL records, expand / collapse
        / select / rows), ``selection`` (Select Path Segment: arm / pick(x, y) /
        pick_and_status(x, y) / disarm), ``selection_shift`` (previous / next
        ▲▼ returning the new status readout),
        ``settings`` (Non-motion Events checkbox, Display: Operation / Folder /
        Selected Only), ``tool_sweep`` (findings-only Tool Sweep group),
        ``gear`` (Dialog Options / Save Favorite / Save Favorite As... /
        Collapse Dialog / Help, title Help and Close), ``ok``, ``cancel`` and
        the status-bar readout (``status_text`` / ``status`` / ``wait_status``).
        See
        ``docs/nx-tool-path-report-dialog.md``.
        """
        from .tool_path_report import ToolPathReportDialog

        return ToolPathReportDialog.open(self, row=row, timeout=timeout)

    def open_tool_path_graph(self, *, row: tuple[int, int] | None = None,
                             timeout: float = 45.0, via_search: bool = False):
        """Return the NX 2606 CAM **Tool Path Graph** window, opening it if needed.

        Open a CAM part in Manufacturing (Home tab) and optionally pass the
        screen ``row`` of a generated operation.  The helper clicks the
        Home -> Operations -> Tool Path Graph icon (or, with
        ``via_search=True``, picks the Ctrl+Space command-search result) and
        returns the :class:`nxoperator.tool_path_graph.ToolPathGraphDialog`:
        ``data_source`` (Feed / Removed Volume / Material Removal Rate:
        ``value()`` / ``open()`` / ``items()`` / ``set()``), ``toolbar``
        (Shift Left / Shift Right / Zoom In / Zoom Out buttons with
        ``tooltip()`` / ``click()``), ``plot`` (``axis_title()`` /
        ``axis_unit()`` / ``x_label()`` / ``x_ticks()`` / ``y_ticks()`` /
        ``has_plot()`` / ``series()`` and the pointer probes ``hover`` /
        ``click`` / ``right_click`` / ``drag`` / ``wheel``),
        ``group`` (Graph collapse / expand / toggle / is_expanded), ``gear``
        (Show Menu -> Help / Close, Close), ``help()``, ``close_button()``,
        ``dismiss()``, ``close()``, ``move_to()``, ``resize_width()`` /
        ``resize_height()`` and ``state()``.
        See ``docs/nx-tool-path-graph.md``.
        """
        from .tool_path_graph import ToolPathGraphDialog

        if via_search:
            return ToolPathGraphDialog.open_via_search(self, timeout=timeout)
        return ToolPathGraphDialog.open(self, row=row, timeout=timeout)

    def open_display_tool_path(self, *, row: tuple[int, int] | None = None,
                               name: str | None = None, timeout: float = 45.0):
        """Return the NX 2606 CAM **Display Tool Path** ribbon toggle handle.

        Be in Manufacturing on the Home tab.  Optionally pass the screen
        ``row`` of an operation in the Operation Navigator or its ``name``
        (for example ``FACE_MILL_MIDPASS``; the truncated OCR row
        ``FACE_MILL_MID...`` matches).  Selecting a generated operation turns
        its tool path display on (with a Work in Progress box while it is
        built) and sets the selection filter to ``Tool Path``.

        The returned
        :class:`nxoperator.display_tool_path.DisplayToolPathCommand` has no
        dialog: ``button_center()`` / ``tooltip()`` read the ribbon button
        (caption ``Display Tool Path``, description ``Displays tool paths.``),
        ``select_operation(name_or_row)`` clicks a row, ``toggle()`` /
        ``show()`` / ``hide()`` / ``set_visible(bool)`` click the toggle,
        ``activate_via_search()`` runs it from the Ctrl+Space result,
        ``toolpath_visible()`` / ``tool_model_visible()`` probe the rendered
        viewport (cyan tool path / yellow tool cylinder), ``find_point()``
        returns a cyan pixel, ``pick_point(x, y)`` clicks a point of the
        displayed path and returns the :class:`ToolPathPoint` readout
        (Feed Rate, XM/YM/ZM, i/j/k), ``readout()``, ``filter()``,
        ``selection_count()``, ``cancel()`` and ``state()`` cover the rest.
        See ``docs/nx-display-tool-path.md``.
        """
        from .display_tool_path import DisplayToolPathCommand

        return DisplayToolPathCommand.open(self, row=row, name=name, timeout=timeout)

    def open_check_tool_path(self, *, row: tuple[int, int] | None = None,
                             timeout: float = 45.0):
        """Return the NX 2606 CAM **Check Tool Path** dialog, opening it if needed.

        Open a CAM part in Manufacturing and optionally pass the screen ``row``
        of a generated operation (the command is disabled until an operation is
        selected).  The helper clicks the Home ribbon tab and the
        Home -> Actions -> **Check Tool Path** icon and returns the
        :class:`nxoperator.check_tool_path.CheckToolPathDialog` exposing
        ``checks`` (``gouge_check`` / ``collision_part`` / ``collision_ipw``:
        ``is_checked`` / ``set`` / ``toggle`` / ``tooltip``),
        ``gouge_settings`` (``stock``: ``mode`` / ``set_mode`` / ``value`` /
        ``set_value``; ``stop_when_limit_reached`` check box;
        ``maximum_limit`` numeric field), ``alerts`` (``is_visible`` / ``text``
        / ``dismiss``), ``validation`` (the Input Validation message box of an
        invalid number), ``reset_button`` / ``help`` (title-bar icons with
        ``tooltip``), ``footer`` (``ok_enabled`` / ``ok`` / ``cancel``),
        ``state`` (snapshot of every option), ``reset`` and ``ok`` / ``cancel``.
        ``ok()`` waits for Work in Progress and the Tool Path Report window
        that opens afterwards and returns a ``CheckToolPathResult``.
        See ``docs/nx-check-tool-path-dialog.md``.
        """
        from .check_tool_path import CheckToolPathDialog

        return CheckToolPathDialog.open(self, row=row, timeout=timeout)

    def open_tool_path_animation(self, *, row: tuple[int, int] | None = None,
                                 timeout: float = 45.0):
        """Return the NX 2606 CAM **Tool Path Animation** ribbon group.

        Open a CAM part in Manufacturing (Home tab) and optionally pass the
        screen ``row`` of a generated operation to select it and build the
        animation preview.  The returned
        :class:`nxoperator.tool_path_animation.ToolPathAnimation` exposes the
        ribbon buttons ``backward`` / ``play_backward`` (Play Backward),
        ``play``, ``start_button`` (Play to Start of Motion), ``end_button``
        (Play to End of Motion) and ``more_button``; each has ``caption``,
        ``description``, ``tooltip()``, ``click()`` and the playback buttons
        have ``is_running()``.  ``play()``, ``play_backward()``, ``pause()``,
        ``toggle()``, ``play_to_start_of_motion()``,
        ``play_to_end_of_motion()``, ``step_forward()``, ``step_backward()``,
        ``rewind()``, ``fast_forward()``, ``is_running()``, ``direction()``,
        ``wait_until_idle()``, ``status_text()``, ``cancel()`` and ``state()``
        drive or read the animation itself.  ``start_menu`` / ``end_menu`` are
        the two icon-only drop-downs (items with ``tooltip()`` and ``click()``:
        Play to Start of Motion / Step Backward / Rewind and Play to End of
        Motion / Step Forward / Fast Forward).  ``more`` is the More popover
        (``use_single_blank``, ``pause_at_each_level``,
        ``pause_at_each_operation``).  ``speed`` / ``speed_slider`` is the
        Speed slider (``knob()``, ``center_x()``, ``position()``, ``set()``,
        ``minimum()``, ``maximum()``, ``reset()``, ``state()``).
        See ``docs/nx-tool-path-animation.md``.
        """
        from .tool_path_animation import ToolPathAnimation

        return ToolPathAnimation.open(self, row=row, timeout=timeout)

    def open_mcs(self, *, timeout: float = 60.0):
        """Return the MCS dialog that follows Create Geometry OK (MCS subtype).

        The :class:`nxoperator.create_geometry.McsDialog` exposes the pages
        ``main`` (Purpose, Special Output, Fixture Offset, Save MCS,
        Clearance Option, Safe Clearance Distance, Tool Axis, Specify MCS
        row), ``settings`` (Lower Limit Option, From / Start / Return /
        Go Home point groups, Reference Coordinate System), ``description``
        via ``description_page`` and ``options_page`` (Save Layer Settings,
        Layout Name, Save Layout/Layer) plus ``footer`` (OK / Cancel).
        """
        from .create_geometry import McsDialog

        return McsDialog.open(self, timeout=timeout)

    def open_workpiece(self, *, timeout: float = 60.0):
        """Return the Workpiece dialog opened by Create Geometry OK (WORKPIECE)."""
        from .create_geometry import WorkpieceDialog

        return WorkpieceDialog.open(self, timeout=timeout)

    def open_curve_analysis(self, *, curve: tuple[int, int] | None = None,
                            timeout: float = 30.0):
        """Return the open NX Curve Analysis dialog (opening it if needed).

        Analysis tab -> Curve Shape group -> Curve Analysis (Ctrl+Space
        search of the same name).  The command asks for a curve or edge
        before the docked dialog appears, so pass ``curve`` as a viewport
        point on the curve when the command is not running yet::

            ca = op.open_curve_analysis(curve=(660, 520))

        The returned :class:`nxoperator.curve_analysis.CurveAnalysisDialog`
        object exposes every control: ``selection`` (Select Curve or Edge
        row), ``curve_rule`` (viewport Curve Rule HUD: Single Curve /
        Connected Curves / Tangent Curves / Face Edges / Body Edges /
        Vertex Edges / Vertex Tangent Edges), ``projection`` (None / Curve
        Plane / Vector / View / WCS plus the Specify Vector row and its
        lightning quick list XC / YC / ZC / -XC / -YC / -ZC), ``display``
        (Show Comb, Suggest Scale Factor, Needle Scale, Number of Needles,
        Interior Samples, Max Length + value, Label Value Curvature / Radius
        of Curvature, Show Label Minimum / Maximum, Show Needle Value,
        Comb Range Apply to All / %Start / %End, Peaks / Inflections),
        ``points`` (Create Peak Points / Create Inflection Points),
        ``settings`` (Needle Direction Inside / Outside, Calculation Method
        Curvature / Radius of Curvature, Scaling Method Linear /
        Logarithmic), ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (gear menu: Curve Analysis (Less) / (More),
        Dialog Options, collapsed groups, favorites, Collapse / Expand
        Dialog, Reset, Help).  See ``docs/nx-curve-analysis-dialog.md``.
        """
        from .curve_analysis import CurveAnalysisDialog

        return CurveAnalysisDialog.open(self, curve=curve, timeout=timeout)

    def open_mass_analysis(self, *, timeout: float = 20.0):
        """Return the open NX Mass Analysis dialog, opening it if needed.

        The command is Analysis tab -> Mass Properties group -> More ->
        ``Mass using Curves and Sheets`` (Ctrl+Space search of the same name).
        The returned :class:`nxoperator.mass_analysis.MassAnalysisDialog`
        exposes ``solid_types()`` / ``choose_type()`` (Rotate About XC,
        Rotate About YC, Project Along ZC, Bounded by Sheets, Thin Shell),
        ``density``, ``start_zc``, ``end_zc``, ``tolerance``, ``accuracy``,
        ``choose_boundary_method()`` (Permanent / Temporary), the footer
        ``next()`` / ``back()`` / ``cancel()`` and ``boundary()`` for the
        following ``3D Analysis`` window.  See
        ``docs/nx-mass-analysis-dialog.md``.
        """
        from .mass_analysis import MassAnalysisDialog

        return MassAnalysisDialog.open(self, timeout=timeout)

    def open_measure(self, *, timeout: float = 15.0):
        """Return the open NX Measure dialog, opening it if needed.

        The command is Analysis tab > Measure group > Measure.  The returned
        :class:`nxoperator.measure_dialog.MeasureDialog` exposes the dialog as
        objects: ``object_type`` (Object / Point / Vector / Object Set /
        Point Set / CSYS), ``method`` (Free / Pairs of Objects / Chain of
        Objects / From Reference Object), ``selection`` (the pick row and its
        prompt), ``list`` (picked objects with Remove / Move Up / Move Down),
        ``results`` (the Displaying counter and the floating result rows),
        ``filter`` (the seven Result Filter buttons), ``settings`` (Hints /
        Settings rows), ``footer`` (OK / Apply / Cancel) and ``options``
        (the title-bar gear menu, Reset and Help).  See
        ``docs/nx-measure-dialog.md``.
        """
        from .measure_dialog import open_measure

        return open_measure(self, timeout=timeout)

    def open_loft(self, *, timeout: float = 3.0):
        """Return the open NX Through Curves (Loft) dialog, opening it if needed.

        The returned :class:`nxoperator.loft.LoftDialog` exposes every Through
        Curves control as an object: ``sections`` (Select Curve or Point row,
        Specify Origin Curve, Add New Section, Section List), ``continuity``
        (Apply to All, First/Last Section G0/G1/G2, Flow Direction),
        ``alignment`` (Preserve Shape, Alignment), ``output`` (Patch Type,
        Closed in V, Normal to End Sections, Construction), ``settings``
        (Body Type, Split Output, Section Lofting, Rebuild, G0/G1/G2
        Tolerance), ``preview``, ``footer`` (Show Result / OK / Apply /
        Cancel) and ``dialog_options`` (Through Curves (Less)/(More),
        favorites, collapse, Reset, Help).  See ``docs/nx-loft-dialog.md``.
        """
        from .loft import LoftDialog

        return LoftDialog.open(self, timeout=timeout)

    def open_through_curve_mesh(self, *, timeout: float = 3.0):
        """Return the open NX Through Curve Mesh dialog, opening it if needed.

        The returned :class:`nxoperator.through_curve_mesh.ThroughCurveMeshDialog`
        exposes every control as an object: ``primary`` / ``cross`` (Select
        Curve or Point row, Specify Origin Curve, Add New curve, curve list),
        ``continuity`` (Apply to All, First/Last Primary/Cross G0/G1/G2 and
        their Select Face rows), ``spine`` (Select Spine), ``output``
        (Emphasis, Construction), ``settings`` (Body Type, Split Output along
        Boundary Curves, Rebuild, Intersection / G0 / G1 / G2 Tolerance),
        ``preview``, ``footer`` (Show Result / OK / Apply / Cancel), ``hud``
        (curve rule dropdown and options) and ``dialog_options`` (Through
        Curve Mesh (Less)/(More), favorites, collapse, Reset, Help).
        See ``docs/nx-through-curve-mesh-dialog.md``.
        """
        from .through_curve_mesh import ThroughCurveMeshDialog

        return ThroughCurveMeshDialog.open(self, timeout=timeout)

    def open_delete_face(self, *, timeout: float = 3.0):
        """Return the open NX Delete Face dialog, opening it if needed.

        The returned :class:`nxoperator.delete_face.DeleteFaceDialog` exposes
        every Delete Face control as an object: the ``type_list`` (Face /
        Blend / Hole / Blend Size), the ``face`` / ``blend_face`` /
        ``hole_face`` selection rows with the viewport ``hud``, ``find_clone``
        and ``found``, the ``hole_group`` and ``blend_size_group`` size
        fields, ``cap_face`` (Cap Option, cap face, New Plane), ``settings``
        (Heal / Delete Partial Blend / Setback / Allow Partial Delete /
        Face-Edge Blend Preference), ``preview``, ``footer`` and
        ``dialog_options``.  See ``docs/nx-delete-face-dialog.md``.
        """
        from .delete_face import DeleteFaceDialog

        return DeleteFaceDialog.open(self, timeout=timeout)

    def open_studio_spline(self, *, timeout: float = 6.0):
        """Return the open NX Studio Spline dialog, opening the command if needed.

        The returned :class:`nxoperator.spline.StudioSplineDialog` exposes every
        control of the command as an object: ``type`` (Through Points / By
        Poles and Show Shortcuts), ``point`` (Specify Points / Specify Poles
        with viewport picking), ``constraints`` (Continuity Type, tangent,
        curvature, Inferred Type and the List table), ``parameterization``
        (Degree, Matched Knot Position, Closed), ``drawing`` (Constrained to
        Plane and the plane icons), ``movement`` (WCS / View / Vector / Plane
        / Normal, Project to Geometry), ``extension`` (Symmetric, Start / End
        None / By Value / By Point), ``settings`` (Proportional Update, Use
        Orientation Tool, Associative, Infer Preferences), ``microposition``
        (Rate and Step Value) and ``footer`` (OK / Apply / Cancel).  See
        ``docs/nx-studio-spline-dialog.md``.
        """
        from .spline import StudioSplineDialog

        return StudioSplineDialog.open(self, timeout=timeout)

    def open_rectangle(self, method: str = "Rectangle", *, timeout: float = 12.0):
        """Return the open NX sketch Rectangle dialog for one of its methods.

        ``method`` is ``Rectangle`` (two diagonal corners), ``Rectangle from
        Center`` or ``Rectangle by Three Points``.  The returned
        :class:`nxoperator.rectangle.RectangleDialog` exposes the dialog as
        objects: ``location`` (Specify Point or Draw Curve, with real viewport
        picks and the press-and-drag gesture), ``width`` / ``height`` /
        ``angle`` (value, unit, lock check box, value menu), ``settings``
        (Create Reference Geometry), ``footer`` (Close) and
        ``dialog_options`` (the gear menu - Less/More, Save Favorite (As...),
        Collapse Dialog, Reset, Help - plus the title-bar undo/help/close
        icons).  See ``docs/nx-rectangle-dialog.md``.
        """
        from .rectangle import RectangleDialog

        return RectangleDialog.open(self, method, timeout=timeout)

    def open_line(self, method: str = "Line", *, timeout: float = 12.0):
        """Return the open NX sketch Line dialog for one of its methods.

        ``method`` is ``Line`` (end-to-end, chain-capable) or ``Line From
        Midpoint`` (single lines from a midpoint, no chaining).  The returned
        :class:`nxoperator.line.LineDialog` exposes the dialog as objects:
        ``location`` (Specify Point or Draw Curve, real viewport picks, drag
        and Ctrl+drag), ``break_chain``, ``length`` / ``angle`` (value, unit,
        lock check box), ``settings`` (Chain Curves, Create Reference
        Geometry, Line Output Type), ``shortcut_menu`` (right-click rows such
        as Arc, Break Chain, Lock Length, Lock Angle), ``footer`` (Close) and
        ``dialog_options`` (gear menu - Less/More, Save Favorite (As...),
        Collapse Dialog, Reset, Help - plus the title-bar reset/help/close
        icons).  See ``docs/nx-line-dialog.md``.
        """
        from .line import LineDialog

        return LineDialog.open(self, method, timeout=timeout)

    def open_mirror_curve(self, *, timeout: float = 12.0):
        """Return the NX 2606 sketch **Mirror Curve** dialog as objects.

        The returned :class:`nxoperator.mirror_curve.MirrorCurveDialog` exposes
        ``curve`` (Select Curve, picked as a connected chain by default),
        ``centerline`` (Select Centerline: a line, edge, reference line or
        datum axis), ``settings`` (Create Persistent Relation, Show Ends and
        the Reference Geometry rows: Convert Input Curves to Reference,
        Convert Centerline to Reference, Create Reference Geometry), ``hud``
        (the viewport selection-rule HUD: Single Curve / Connected Curves /
        Tangent Curves / Curves in Group, plus the ``...`` Options panel with
        Chain Between and Tangent Angle (Degrees)), ``footer`` (OK / Apply /
        Cancel) and ``dialog_options`` (gear menu, Reset, Help, Close).  See
        ``docs/nx-mirror-curve-dialog.md``.
        """
        from .mirror_curve import MirrorCurveDialog

        return MirrorCurveDialog.open(self, timeout=timeout)

    def open_sketch_fillet(self, *, timeout: float = 12.0):
        """Return the open NX Sketch **Fillet** dialog (opening it if needed).

        The returned :class:`nxoperator.sketch_fillet.SketchFilletDialog`
        exposes the mini dialog as objects: ``method`` (``Trim`` / ``Untrim``
        toggle buttons), ``delete_third_curve`` and
        ``create_alternate_fillet`` option buttons, the viewport ``Radius``
        HUD, viewport picks (``pick`` / ``hover`` / ``drag``), complement
        cycling (``complement``), the title-bar gear menu
        (``Collapse Dialog`` / ``Close``) and whole-fillet helpers
        (``two_curve_fillet`` / ``three_curve_fillet``).  See
        ``docs/nx-sketch-fillet-dialog.md``.
        """
        from .sketch_fillet import SketchFilletDialog

        return SketchFilletDialog.open(self, timeout=timeout)

    def open_sketch_chamfer(self, *, timeout: float = 15.0):
        """Return the open NX Sketch **Chamfer** dialog (opening it if needed).

        The returned :class:`nxoperator.sketch_chamfer.SketchChamferDialog`
        exposes the 322-px-wide docked dialog as objects: ``trim``
        (``Trim Input Curves`` check box), ``method()`` / ``set_method()`` /
        ``method_menu()`` (``Symmetric`` / ``Asymmetric`` / ``Offset and
        Angle``), ``field(name)`` (``Distance`` / ``Distance 1`` /
        ``Distance 2`` / ``Angle`` value, unit and point), ``units()``,
        ``locked()``, ``location`` (``mode`` / ``menu`` / ``specify_point`` /
        ``clear_point``), ``groups`` (the three collapsible group headers),
        ``gear_menu()`` / ``gear_items()`` / ``reset()``, ``close_button`` /
        ``close()`` / ``close_x()`` / ``cancel()`` and the workflows
        ``configure()`` / ``create()`` / ``pick_first()`` / ``pick_second()``
        / ``pick_location()``.  The command asks for three viewport picks: two
        lines and a location point (``Select object to infer point``); the
        preview commits on Enter.  See ``docs/nx-sketch-chamfer-dialog.md``.
        """
        from .sketch_chamfer import SketchChamferDialog

        return SketchChamferDialog.open(self, timeout=timeout)

    def open_sketch_pattern(self, *, timeout: float = 15.0):
        """Return the open NX Sketch **Pattern Curve** dialog.

        The returned :class:`nxoperator.sketch_pattern.SketchPatternDialog`
        exposes the command as objects: ``curves`` (Select Curve row with the
        curve-rule HUD), ``layout`` (Linear / Circular / General plus Show
        Shortcuts), ``direction1`` / ``direction2`` (Select Linear Object and
        Reverse Direction), ``spacing1`` / ``spacing2`` (Count and Pitch /
        Count and Span / Pitch and Span), ``use_direction2``,
        ``create_pitch_expressions``, ``create_persistent_relation``,
        ``scope`` (Relation Finding Scope), ``rotation_point`` (Circular),
        ``from_point`` / ``to_point`` / ``to_csys`` (General), the numeric
        helpers ``set_count`` / ``set_pitch_distance`` / ``set_span_distance`` /
        ``set_pitch_angle`` / ``set_span_angle``, ``footer`` (OK / Apply /
        Cancel) and ``options`` (title-bar gear menu: Less / More, Hide/Show
        Collapsed Groups, Save Favorite, Collapse Dialog, Reset, Help).  See
        ``docs/nx-sketch-pattern-dialog.md``.
        """
        from .sketch_pattern import SketchPatternDialog

        return SketchPatternDialog.open(self, timeout=timeout)

    def open_polygon(self, *, timeout: float = 15.0, via_ribbon: bool = True):
        """Return the open NX Sketch **Polygon** dialog, opening it if needed.

        The returned :class:`nxoperator.polygon.PolygonDialog` exposes the
        dialog as objects: ``center`` / ``size_point`` (``Specify Point``
        rows with the Point dialog ``...`` button, the icon-only point-method
        quick palette and real viewport picks), ``sides`` (Number of Sides),
        ``size_mode`` (Inscribed Radius / Circumscribed Radius / Side Length,
        which renames the Radius row to Length), ``radius`` / ``rotation``
        (value, unit, lock check box + padlock, value menu), ``settings``
        (Create Persistent Relation), ``footer`` (Close), ``dialog_options``
        (Polygon (Less) / (More), Save Favorite (As...), Collapse Dialog,
        Reset, Help, title-bar undo / help / close) and ``hud`` (the Snap
        Options HUD).  The command has no OK / Apply: picking the second point
        or pressing Enter after typing Radius / Rotation commits the polygon.
        See ``docs/nx-polygon-dialog.md``.
        """
        from .polygon import PolygonDialog

        return PolygonDialog.open(self, timeout=timeout,
                                  via_ribbon=via_ribbon)

    def open_ellipse(self, *, timeout: float = 15.0, via_ribbon: bool = False):
        """Return the open NX Sketch **Ellipse** dialog, opening it if needed.

        The returned :class:`nxoperator.ellipse.EllipseDialog` exposes every
        control as objects: ``center`` / ``major_point`` / ``minor_point``
        (``Specify Point`` rows with the Point dialog ``...`` button, the
        12-icon point-method quick palette and real viewport picks),
        ``major_radius`` / ``minor_radius`` / ``rotation`` (value, unit and the
        NX value menu - Measure / Formula / Function / Extended Text /
        Reference / recent values / Make Constant), ``limits`` (Closed,
        Start Angle, End Angle, Complement), ``preview``, ``footer`` (Preview
        / Show Result / OK / Apply / Cancel), ``dialog_options`` (Ellipse
        (Less) / (More), Hide Collapsed Groups, Save Favorite (As...),
        Collapse Dialog, Reset, Help, title-bar undo / help / close) and
        ``groups`` (Center / Major Radius / Minor Radius / Limits / Rotation
        expand and collapse).  See ``docs/nx-ellipse-dialog.md``.
        """
        from .ellipse import EllipseDialog

        return EllipseDialog.open(self, timeout=timeout,
                                  via_ribbon=via_ribbon)

    def open_groove(self, type: str = "Rectangular", *, timeout: float = 15.0):
        """Return the NX 2606 **Groove** wizard at its placement stage.

        The command is ``Home > Base > More > Detail Feature > Groove`` (also
        Ctrl+Space ``Groove``).  The returned
        :class:`nxoperator.groove.GrooveDialog` exposes the four stages as
        objects: ``chooser()`` (Rectangular / Ball End / U Groove), the
        ``Name`` field, ``parameters()`` (``diameter`` / ``width`` /
        ``ball_diameter`` / ``corner_radius``), ``position()`` (``Name``,
        ``Identify Solid Face`` check box, target edge / OK to accept the
        initial position), ``footer()`` (OK / Back / Cancel), the status
        helpers ``stage`` / ``prompt`` / ``status`` / ``underspecified`` and
        ``message()`` for the modal face / position errors.  See
        ``docs/nx-groove-dialog.md``.
        """
        from .groove import GrooveDialog

        return GrooveDialog.open(self, type=type, timeout=timeout)

    def open_emboss(self, *, timeout: float = 20.0, via_ribbon: bool = False):
        """Return the NX 2606 **Emboss** command window, opening it if needed.

        The command is ``Home > Base > More > Detail Feature > Emboss`` (also
        the Suggested Command ``Emboss`` in Ctrl+Space).  The returned
        :class:`nxoperator.emboss.EmbossDialog` exposes the complete dialog as
        objects: ``section`` / ``face`` (``Select Curve (n)`` /
        ``Select Face (n)`` rows with viewport picks, the HUD curve-rule and
        face-rule menus and the per-row clear icons), ``direction`` (the
        ``Specify Direction`` vector row with its vector dialog, the lightning
        infer button and its menu), ``end_cap`` (Geometry
        ``Plane of Section`` / ``Embossed Faces`` / ``Datum Plane`` /
        ``Selected Faces``; Location ``Offset`` / ``Translate``; Distance;
        datum / face rows), ``draft`` (Draft location, draw-direction vector
        row, Angle 1, angle list, Set All to Same Value, Draft Method),
        ``free_edge`` (Draw Direction / Normal to Surface / User Defined and
        its vector row), ``settings`` (Convexity, Approximate Offset Surface,
        Tolerance), ``preview``, ``footer`` (Show Result / OK / Apply /
        Cancel), ``dialog_options`` (gear menu, favorites, collapse, Reset,
        title-bar undo / help / close), the group expand / collapse helpers
        and ``alerts_text`` / ``status_text`` for NX's in-window validation
        messages.  See ``docs/nx-emboss-dialog.md``.
        """
        from .emboss import EmbossDialog

        return EmbossDialog.open(self, via_ribbon=via_ribbon, timeout=timeout)

    def open_sweep_along_guide(self, *, timeout: float = 8.0):
        """Return the open NX Sweep Along Guide dialog, opening it if needed.

        The returned :class:`nxoperator.sweep.SweepDialog` exposes the dialog
        as objects: ``section`` and ``guide`` (``Select Curve (n)`` chain
        rows with ``select_at`` / ``clear`` / ``accept_pick``), ``offsets``
        (First Offset / Second Offset), ``boolean`` (None / Unite / Subtract /
        Intersect plus the conditional ``Select Body (n)`` target), ``settings``
        (Body Type Solid/Sheet, Chaining Tolerance, Distance Tolerance),
        ``preview``, ``footer`` (Show Result / OK / Apply / Cancel),
        ``dialog_options`` (gear menu, Reset, Help, Close) and ``hud`` (the
        viewport ``Infer Curves`` selection rule).  See
        ``docs/nx-sweep-dialog.md``.
        """
        from .sweep import SweepDialog

        return SweepDialog.open(self, timeout=timeout)

    def open_offset_surface(self, *, timeout: float = 8.0):
        """Return the open NX Offset Surface dialog, opening it if needed.

        The returned :class:`nxoperator.offset_surface.OffsetSurfaceDialog`
        exposes the dialog as objects: ``face`` (Select Face row with rule
        HUD), ``offset`` (current set distance + Reverse Direction),
        ``add_new_set`` / ``list`` / ``remove_set`` (multiple offset sets),
        ``feature`` (Output and Face Normals), ``partial`` (Partial Result
        options), ``settings`` (Tangent Edges, Tolerance), ``footer``
        (Preview / Show Result / OK / Apply / Cancel) and ``dialog_options``
        (gear menu, Reset, Help, Close).  See
        ``docs/nx-offset-surface-dialog.md``.
        """
        from .offset_surface import OffsetSurfaceDialog

        return OffsetSurfaceDialog.open(self, timeout=timeout)

    def open_extend_sheet(self, *, timeout: float = 12.0):
        """Return the open NX Extend Sheet dialog, opening it if needed.

        The returned :class:`nxoperator.extend_sheet.ExtendSheetDialog`
        exposes the dialog as objects: ``edge`` (``Select Edge (n)`` with the
        rule HUD), ``hud`` (the seven edge rules and the ``...`` Options
        window), ``limit`` (``Offset`` / ``Until Selected``), ``offset``
        (Offset distance in mm), ``face`` (``Select Face (n)`` when Limit is
        ``Until Selected``), ``settings`` (Surface Extension Shape, Edge
        Extension Shape, Body Output, Copy Original Body, Tolerance),
        ``footer`` (Preview / Show Result / OK / Apply / Cancel) and
        ``dialog_options`` (gear menu, Reset, Undo, Help, Close).  See
        ``docs/nx-extend-sheet-dialog.md``.
        """
        from .extend_sheet import ExtendSheetDialog

        return ExtendSheetDialog.open(self, timeout=timeout)

    def open_fill_surface(self, *, timeout: float = 3.0):
        """Return the open NX Fill Surface dialog, opening it if needed.

        The returned :class:`nxoperator.fill_surface.FillSurfaceDialog`
        exposes the dialog as objects: ``boundary`` (the ``Select Curve (n)``
        row, the curve-rule HUD with its ``...`` Options window, and the
        Curve / Continuity table with the right-click G0 / G1 / G2 / Delete
        menu), ``shape_control`` (Method None / Fullness / Fit to Curves /
        Fit to Facet Body, with ``fullness``, ``fit_curves`` and ``facet``
        sub-objects), ``settings`` (Patch into Part, Default Edge Continuity,
        G0 Tolerance), ``footer`` (Preview / Show Result / OK / Apply /
        Cancel) and ``dialog_options`` (gear menu, style, favorites, Reset,
        Undo, Help, Close).  See ``docs/nx-fill-surface-dialog.md``.
        """
        from .fill_surface import FillSurfaceDialog

        return FillSurfaceDialog.open(self, timeout=timeout)

    def open_bounded_plane(self, *, timeout: float = 45.0):
        """Return the open NX Bounded Plane dialog, opening it if needed.

        The returned :class:`nxoperator.bounded_plane.BoundedPlaneDialog`
        exposes the dialog as objects: ``boundary`` (the ``Select Curve (n)``
        row and the curve-rule HUD with its nine rules), ``footer``
        (Preview / Show Result / OK / Apply / Cancel), plus alert helpers
        (``alerts`` / ``has_alert`` / ``close_alert``) and ``cancel``.
        See ``docs/nx-bounded-plane-dialog.md``.
        """
        from .bounded_plane import BoundedPlaneDialog

        return BoundedPlaneDialog.open(self, timeout=timeout)

    def open_wrap_unwrap_curve(self, *, timeout: float = 45.0):
        """Return the open NX Wrap/Unwrap Curve dialog, opening it if needed.

        The returned :class:`nxoperator.wrap_unwrap.WrapUnwrapDialog` exposes
        the dialog as objects: ``type`` (Wrap / Unwrap), ``curve`` (the
        ``Select Curve or Point (n)`` row and its Curve Rule HUD with nine
        rules and the ``...`` Options window), ``face`` (``Select Face (n)``),
        ``plane`` (``Select Object (n)`` / ``Specify Plane``), ``settings``
        (Associative, Cut Line Angle, Distance/Angle Tolerance), ``footer``
        (Preview / Show Result / OK / Apply / Cancel), ``options`` (gear menu)
        and alert helpers (``alerts`` / ``has_alert`` / ``close_alert``).
        See ``docs/nx-wrap-unwrap-curve-dialog.md``.
        """
        from .wrap_unwrap import WrapUnwrapDialog

        return WrapUnwrapDialog.open(self, timeout=timeout)

    def open_examine_geometry(self, *, timeout: float = 45.0):
        """Return the open NX Examine Geometry dialog, opening it if needed.

        The returned :class:`nxoperator.examine_geometry.ExamineGeometryDialog`
        exposes the dialog as objects: ``objects`` (the ``Select Object (n)``
        row: ``count()`` / ``activate()`` / ``select_at(x, y)`` /
        ``select_part_navigator_row(x, y)`` / ``deselect_at(x, y)``),
        ``checks`` (the 11
        check rows ``tiny`` .. ``tolerances`` with ``checked()`` /
        ``set_checked(bool)`` / ``toggle()``, plus ``set_all()`` /
        ``clear_all()`` / ``checked()``), the four collapsible check groups
        ``object_checks`` / ``body_checks`` / ``face_checks`` /
        ``edge_checks`` (``collapsed()`` / ``collapse()`` / ``expand()`` /
        ``toggle()``), ``criteria`` (``distance`` / ``angle`` value fields with
        ``value()`` / ``set(v)`` and ``values()``), ``actions``
        (``examine()`` / ``close()``), ``dialog_options`` (gear menu:
        ``open_menu()`` / ``less()`` / ``more()`` / ``reset()`` /
        ``collapse()`` / ``expand()`` / ``save_favorite_as()``), result
        helpers (``check_rows()`` / ``status(name, group=None)`` /
        ``statuses()`` / ``highlight_results(name)`` / ``highlight_all()`` /
        ``unhighlight_all()``) and alert helpers (``has_alert()`` /
        ``alerts()`` / ``dismiss_alert()``).
        See ``docs/nx-examine-geometry-dialog.md``.
        """
        from .examine_geometry import ExamineGeometryDialog

        return ExamineGeometryDialog.open(self, timeout=timeout)

    def open_enlarge(self, *, timeout: float = 3.0):
        """Return the open NX Enlarge dialog, opening it if needed.

        The returned :class:`nxoperator.enlarge.EnlargeDialog` exposes the
        dialog as objects: ``select_face`` (the ``Select Face (n)`` row),
        ``all`` (the Resize Parameters check box), the four percentage fields
        ``u_start`` / ``u_end`` / ``v_start`` / ``v_end`` (each with a
        ``slider`` and an expression ``menu``), ``reset_parameters``,
        ``settings`` (Mode Linear / Natural and Edit a Copy), ``footer``
        (Preview / Show Result / OK / Apply / Cancel), ``hud`` (the
        in-viewport value box) and ``dialog_options`` (gear menu, style,
        Reset, Help, Close).  See ``docs/nx-enlarge-dialog.md``.
        """
        from .enlarge import EnlargeDialog

        return EnlargeDialog.open(self, timeout=timeout)

    def open_law_extension(self, *, timeout: float = 30.0):
        """Return the open NX Law Extension dialog, opening it if needed.

        The returned :class:`nxoperator.law_extension.LawExtensionDialog`
        exposes the dialog as objects: ``object_type`` (Face / Vector),
        ``curve`` / ``face`` selection rows, ``reverse_direction``,
        ``length`` / ``angle`` (each with ``type`` / ``value`` / ``start`` /
        ``end`` / ``parameter`` / ``function`` / ``law_curve`` / ``base_line``
        / ``reverse_direction`` / ``new_location`` / ``values_along_spine`` /
        ``toggles``), ``angular_correction``, ``angle_reset``, ``side``,
        ``spine`` (``method`` / ``curve`` / ``vector``), ``miter``,
        ``settings`` (four check boxes + ``g0`` / ``g1`` tolerance),
        ``vector`` (Reference Vector ``Specify Vector`` row), ``footer``
        (Preview / Show Result / OK / Apply / Cancel), ``hud`` (curve rule
        combo + Options window) and ``dialog_options`` (gear menu, style,
        favorites, Reset, Help, Close).  See ``docs/nx-law-extension-dialog.md``.
        """
        from .law_extension import LawExtensionDialog

        return LawExtensionDialog.open(self, timeout=timeout)

    def open_surface_finish(self, *, timeout: float = 3.0):
        """Return the open NX Surface Finish (PMI) dialog, opening it if needed.

        The returned
        :class:`nxoperator.surface_finish.SurfaceFinishDialog` exposes the
        dialog as objects: ``origin`` / ``specify_location``, ``orientation``
        (``lock_plane`` / ``alternate_plane`` / ``specify_plane``), ``leader``
        (``select_terminating_object`` / ``specify_jog_position`` /
        ``leader_type`` / ``apply_style_to_all``), ``associated_objects``
        (``select_object``), ``attributes`` (``material_removal``,
        ``upper_text``, ``lower_text``, ``production_process``, ``waviness``,
        ``lay_symbol``, ``machining``, ``cutoff``, ``secondary_roughness``,
        ``machining_tolerance`` / ``machining_tolerance_style``),
        ``inherit`` (``select_inherited``), ``settings``
        (``settings_button`` / ``angle`` / ``parentheses``) and
        ``close_button``.  See ``docs/nx-surface-finish-dialog.md``.
        """
        from .surface_finish import SurfaceFinishDialog

        return SurfaceFinishDialog.open(self, timeout=timeout)

    def open_studio_surface(self, *, timeout: float = 8.0):
        """Return the open NX Studio Surface dialog, opening it if needed.

        The returned :class:`nxoperator.studio_surface.StudioSurfaceDialog`
        exposes the dialog as objects: ``sections`` / ``guides`` (``Select
        Curve (n)`` rows, ``Specify Origin Curve`` rows, ``Add New Section`` /
        ``Add New Guide`` (+) buttons and the ``Section List`` / ``Guide
        List``), ``continuity`` (Apply to All, First/Last Section and
        First/Last Guide G0/G1/G2 with their ``Select Face`` rows, Flow
        Direction), ``output`` (Alignment, Transition Control, Switch
        Strings), ``settings`` (Body Type, Split Output along Boundary
        Curves, Single Selection, Rebuild, Tolerance), ``preview`` (Preview),
        ``footer`` (Show Result / OK / Apply / Cancel), ``dialog_options``
        (gear menu, Less/More, Hide Collapsed Groups, Save Favorite, Reset,
        Help) and ``hud`` (curve rule dropdown and ``...`` options).  The
        command is opened from Surface > Base > Studio Surface, or with the
        Ctrl+Space search ``Studio Surface``.  See
        ``docs/nx-studio-surface-dialog.md``.
        """
        from .studio_surface import StudioSurfaceDialog

        return StudioSurfaceDialog.open(self, timeout=timeout)

    def open_iform(self, *, timeout: float = 15.0):
        """Return the open NX 2606 **I-Form** dialog, opening it if needed.

        The returned :class:`nxoperator.iform.IFormDialog` exposes every
        control of **Surface > Edit > I-Form** as objects: ``face`` (the
        ``Select Face (n)`` row with its ``Single Face`` viewport HUD,
        Results / Settings / Reference tabs, the face finder options Use
        Face Finder / Select Symmetric / Select Offset and the Reference
        choice), ``iso_curve`` (Direction U/V, Location Uniform / Through
        Points / Between Points and Number), ``shape`` (Insert Handle
        Uniform / Through Points / Between Points, Number, Select Iso
        Curves, Edit Iso Curves, Linear Transition, Move Handle along Curve
        and the handle Direction fold WCS / View / Vector / Plane / Normal),
        ``surface_shape`` (Local / Global), ``boundary`` (Apply to All and
        U-min / U-max / V-min / V-max = G0 / G1 / G2 / Free),
        ``settings`` (Keep Parameterization, Extraction Method Original /
        Minimum Bounded / Fit to Boundary and Extract Tolerance),
        ``microposition`` (Rate checkbox + slider, Step Value), ``footer``
        (OK / Apply / Cancel), ``dialog_options`` (gear menu, Undo, Help,
        Close) and ``hud`` (face rule dropdown and its ``...`` options).
        The command is opened from Surface > Edit > I-Form or the Ctrl+Space
        search ``I-Form``.  See ``docs/nx-i-form-dialog.md``.
        """
        from .iform import IFormDialog

        return IFormDialog.open(self, timeout=timeout)

    def open_trim_sheet(self, *, timeout: float = 8.0):
        """Return the open NX 2606 Trim Sheet dialog, opening it if needed.

        The returned :class:`nxoperator.trim_sheet.TrimSheetDialog` exposes
        the dialog as objects: ``target`` (``Select Sheet Body (n)``),
        ``boundary`` (``Select Object (n)``), ``allow_target_edges``,
        ``projection`` (Normal to Face / Normal to Curve Plane / Along Vector),
        ``vector`` (the ``Specify Vector (n)`` row and its Vector dialog),
        ``project_both_sides``, ``region`` (``Select Region (n)``),
        ``region_mode`` (Keep / Discard), ``settings`` (Keep Target, Output
        Exact Geometry, Extend Boundary Object to Target Edges, Tolerance),
        ``show_result``, ``footer`` (OK / Apply / Cancel), ``dialog_options``
        (gear menu: Trim Sheet (Less)/(More), Save Favorite, Save Favorite
        As..., Collapse Dialog, Reset, Help) and ``hud`` (face rule, curve
        rule and the ``...`` Options window).  The command is opened from
        Surface > Combine > Trim Sheet or with the Ctrl+Space search
        ``Trim Sheet``.  See ``docs/nx-trim-sheet-dialog.md``.
        """
        from .trim_sheet import TrimSheetDialog

        return TrimSheetDialog.open(self, timeout=timeout)

    def open_offset_region(self, *, timeout: float = 15.0):
        """Return the open NX Offset Region dialog, opening it if needed.

        The returned :class:`nxoperator.offset_region.OffsetRegionDialog`
        exposes the dialog as objects: ``face`` (``Select Face (n)`` row with
        the nine-rule HUD, its rule menu, the ``...`` Options window and
        ``select_at`` / ``clear``), ``face_finder`` (Results / Settings /
        Reference tabs, the Found list, ``Use Face Finder`` and the seven
        criteria, the ``Reference`` dropdown), ``offset`` (``Distance``, its
        clear ``X`` and the viewport HUD ``Distance``), ``settings``
        (``Overflow Behavior``), ``preview`` (``Preview`` / ``Show Result``),
        ``footer`` (OK / Apply / Cancel) and ``dialog_options`` (gear menu,
        Less / More, Save Favorite As, Collapse Dialog, Reset, Help, Close).
        The command is opened from Home > Synchronous Modeling > Offset, with
        the Ctrl+Space search ``Offset Region`` as fallback.  See
        ``docs/nx-offset-region-dialog.md``.

        Reverse Direction is not exposed: the NX 2606 dialog group does not
        show that control and the HUD direction icons are not verified.
        """
        from .offset_region import OffsetRegionDialog

        return OffsetRegionDialog.open(self, timeout=timeout)

    def open_offset_curve(self, *, timeout: float = 8.0):
        """Return the open NX Offset 3D Curve dialog, opening it if needed.

        The returned :class:`nxoperator.offset_curve.OffsetCurveDialog`
        exposes the dialog as objects: ``curve`` (``Select Curve`` row with
        the Curve Rule HUD, its rule menu, the chain toggles and the ``...``
        Options window), ``direction`` (the required ``Specify Vector`` row,
        the vector palette, the axes and the full Vector dialog),
        ``offset`` (``Distance`` and ``Reverse Side``), ``settings``
        (``Associative``, ``Advanced Curve Fit`` with Method / Degree /
        Segments, ``Join Curves``, ``Distance Tolerance``), ``footer``
        (Preview / Show Result / OK / Apply / Cancel) and ``dialog_options``
        (gear menu, Save Favorite As, Collapse Dialog, Reset, Help, Close).
        See ``docs/nx-offset-curve-dialog.md``.
        """
        from .offset_curve import OffsetCurveDialog

        return OffsetCurveDialog.open(self, timeout=timeout)

    def open_helix(self, *, timeout: float = 25.0):
        """Return the open NX Helix dialog, opening it if needed.

        The returned :class:`nxoperator.helix.HelixDialog` exposes the
        NX 2606 Helix command as objects: ``type`` (Along Vector / Along
        Spine), ``spine`` (the required ``Select Curve`` row with its
        viewport HUD), ``orientation`` (Inferred / Specified, the
        ``Specify CSYS`` row with the nested CSYS window and quick palette,
        and ``angle``), ``size`` (Diameter / Radius, Law Type and the
        conditional Value / Start / End / equation / law-curve fields),
        ``pitch`` (the same law model), ``length`` (Limits / Turns and the
        Along Spine Location combos), ``settings`` (Turn Direction,
        Distance / Angle Tolerance), ``footer`` (OK / Apply / Cancel),
        ``dialog_options`` (gear menu, Save Favorite As, Collapse Dialog,
        Reset, Help, title-bar undo and Close) and the numeric value menu.
        See ``docs/nx-helix-dialog.md``.
        """
        from .helix import HelixDialog

        return HelixDialog.open(self, timeout=timeout)

    def open_replace_face(self, *, timeout: float = 8.0):
        """Return the open NX Replace Face dialog, opening it if needed.

        The returned :class:`nxoperator.replace_face.ReplaceFaceDialog`
        exposes the synchronous-modelling dialog as objects: ``original`` and
        ``replacement`` (the two ``Select Face (n)`` rows with the viewport
        face-rule HUD, its Options window and shortcut menu), ``reverse``
        (Reverse Direction), ``offset`` (mm), ``settings`` (Overflow Behavior
        and Free Edge Projection, with the ``Specify Vector`` row and its
        palette / Vector dialog), ``preview``, ``footer`` (Show Result, OK,
        Apply, Cancel) and ``dialog_options`` (Replace Face (Less)/(More),
        Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help).
        See ``docs/nx-replace-face-dialog.md``.
        """
        from .replace_face import ReplaceFaceDialog

        return ReplaceFaceDialog.open(self, timeout=timeout)

    def open_make_coplanar(self, *, timeout: float = 8.0):
        """Return the open NX 2606 Make Coplanar dialog, opening it if needed.

        The returned :class:`nxoperator.make_coplanar.MakeCoplanarDialog`
        exposes the synchronous-modelling face-relation command as objects:
        ``motion_face`` and ``stationary_face`` (``Select Face (n)`` rows; the
        stationary row accepts a planar face or a datum plane),
        ``motion_group`` (additional faces on the same body that move with the
        motion face), ``results`` (the Face Finder ``Found`` list),
        ``face_finder`` (Use Face Finder and the eight relation checkboxes),
        ``reference`` (the Reference dropdown: Absolute - Work Part /
        Absolute - Displayed Part / WCS - Displayed Part / New CSYS),
        ``settings`` (Overflow Behavior), ``footer`` (Preview / Show Result /
        OK / Apply / Cancel), ``hud`` (viewport face-rule HUD and its Options
        window) and ``dialog_options`` (title-bar gear menu, Reset, Help,
        Close).  The command is reached from Home > Synchronous Modeling >
        More > Relate > Make Coplanar.  See
        ``docs/nx-make-coplanar-dialog.md``.
        """
        from .make_coplanar import MakeCoplanarDialog

        return MakeCoplanarDialog.open(self, timeout=timeout)

    def open_make_coaxial(self, *, timeout: float = 8.0):
        """Return the open NX 2606 Make Coaxial dialog, opening it if needed.

        The returned :class:`nxoperator.make_coaxial.MakeCoaxialDialog`
        exposes the synchronous-modelling face-relation command as objects:
        ``motion_face`` (a cylindrical, conical or toroidal face),
        ``stationary_face`` (a cylindrical/conical/toroidal face or a datum
        axis), ``motion_group`` (the motion face plus faces that move with
        it), ``results`` (the Face Finder ``Found`` list), ``face_finder``
        (Use Face Finder and the eight relation checkboxes), ``reference``
        (Absolute - Work Part / Absolute - Displayed Part / WCS - Displayed
        Part / New CSYS), ``settings`` (Overflow Behavior), ``footer``
        (Preview / Show Result / OK / Apply / Cancel), ``hud`` (viewport
        face-rule HUD and its Options window) and ``dialog_options`` (title
        bar gear menu, Reset, Help, Close).  The command is reached from
        Home > Synchronous Modeling > More > Relate > Make Coaxial.  See
        ``docs/nx-make-coaxial-dialog.md``.
        """
        from .make_coaxial import MakeCoaxialDialog

        return MakeCoaxialDialog.open(self, timeout=timeout)

    def open_make_tangent(self, *, timeout: float = 30.0):
        """Return the open NX 2606 Make Tangent dialog, opening it if needed.

        The returned :class:`nxoperator.make_tangent.MakeTangentDialog`
        exposes the synchronous-modelling face-relation command as objects:
        ``motion_face`` (the face to move), ``stationary_face`` (a face or
        datum plane that stays fixed), ``through_point`` (the optional
        ``Specify Point`` row; ``activate()`` / ``specify(x, y)`` /
        ``active()`` / ``is_set()``), ``motion_group`` (the motion face seed
        plus faces that move with it), ``results`` (the Face Finder ``Found``
        list), ``face_finder`` (Use Face Finder and the eight relation
        checkboxes), ``reference`` (Absolute - Work Part / Absolute -
        Displayed Part / WCS - Displayed Part / New CSYS), ``settings``
        (Overflow Behavior), ``footer`` (Preview / Show Result / OK / Apply /
        Cancel), ``hud`` (viewport face-rule HUD and its Options window) and
        ``dialog_options`` (title-bar gear menu, Reset, Help, Close).  The
        command is reached from Home > Synchronous Modeling > More > Relate
        > Make Tangent, and from the Ctrl+Space command search.  The dialog
        can take several seconds to appear after the menu click; this helper
        waits up to 30 s and falls back to the command search.  See
        ``docs/nx-make-tangent-dialog.md``.
        """
        from .make_tangent import MakeTangentDialog

        return MakeTangentDialog.open(self, timeout=timeout)

    def open_make_parallel(self, *, timeout: float = 30.0):
        """Return the open NX 2606 Make Parallel dialog, opening it if needed.

        The returned :class:`nxoperator.make_parallel.MakeParallelDialog`
        exposes the synchronous-modelling face-relation command as objects:
        ``motion_face`` (the planar face to move), ``stationary_face`` (a planar
        face or datum plane that stays fixed), ``through_point`` (the optional
        ``Specify Point`` row; ``activate()`` / ``specify(x, y)`` /
        ``active()`` / ``is_set()``), ``motion_group`` (the motion face seed
        plus faces that move with it), ``results`` (the Face Finder ``Found``
        list), ``face_finder`` (Use Face Finder and the eight relation
        checkboxes), ``reference`` (Absolute - Work Part / Absolute -
        Displayed Part / WCS - Displayed Part / New CSYS), ``settings``
        (Overflow Behavior), ``footer`` (Preview / Show Result / OK / Apply /
        Cancel), ``hud`` (viewport face-rule HUD and its Options window with
        ``Chain Between`` / ``Tangent Angle``) and ``dialog_options``
        (title-bar gear menu, Reset, Help, Close).  The command is reached
        from Home > Synchronous Modeling > More > Relate > Make Parallel, and
        from the Ctrl+Space command search.  The dialog can take several
        seconds to appear after the menu click; this helper waits up to 30 s
        and falls back to the command search.  See
        ``docs/nx-make-parallel-dialog.md``.
        """
        from .make_parallel import MakeParallelDialog

        return MakeParallelDialog.open(self, timeout=timeout)

    def open_expressions(self, *, timeout: float = 30.0):
        """Return the open NX 2606 **Tools > Expressions** window.

        The returned :class:`nxoperator.expressions.ExpressionsDialog` wraps
        the floating ``Expressions`` window as objects:
        ``visibility`` (Show / Expression Groups dropdowns, Show Locked Formula
        Expressions, Enable Advanced Filtering, the funnel **Filter** panel and
        the ``Displaying N of M expressions`` status), ``actions`` (New
        Expression, Create/Edit Interpart Expression, Create Multiple
        Interpart Expressions, Edit Multiple Interpart Expressions, Replace
        Expressions, Open Referenced Parts, Update for External Change),
        ``table`` (Name / Formula / Value / Units / Dimensionality / Type /
        Source columns; ``names()`` / ``count()`` / ``select()`` /
        ``add()`` / ``edit_formula()`` / ``edit_name()`` / ``delete()``),
        ``import_export`` (Import Expressions / Export Expressions),
        ``settings`` (Delay Expression Update, Display Only Pending Changes,
        Limit External Change to Work Part), ``footer`` (OK / Apply / Cancel
        plus the ``Cancel Expression Changes`` Yes/No prompt) and
        ``close_window()``.

        The window is created wider than the free screen area and parked at
        the right edge, so ``ensure_visible()`` drags it left to expose the
        table.  See ``docs/nx-expressions-dialog.md``.
        """
        from .expressions import ExpressionsDialog

        return ExpressionsDialog.open(self, timeout=timeout)

    def open_feature_expressions(self, *, timeout: float = 30.0):
        """Return the Expressions window switched to **Show > Feature Expressions**.

        The NX 2606 *Feature Expressions* view is a Show category of the
        Expressions dialog, not a separate command: it lists the software
        expression parameters (Name / Formula / Value / Units / Dimensionality
        / Type / Source) of the feature selected in the graphics window or the
        Part Navigator.  The returned
        :class:`nxoperator.expressions.ExpressionsDialog` is the normal dialog
        with ``feature_expressions`` exposing the view-specific operations:

        * ``activate()`` / ``show_all()`` / ``active()`` / ``show_value()``;
        * ``select_feature(name)`` (Part Navigator; opens the navigator and
          reads its rail tooltip), ``select_feature(name, ctrl=True)``
          (multi-select), ``features()``;
        * ``select_in_graphics(x, y)`` and ``clear_selection(x, y)``;
        * ``displaying()`` / ``count()`` / ``names()``, plus
          ``edit_formula()`` / ``edit_name()`` / ``select_row()`` /
          ``new_expression()`` and ``apply()`` / ``ok()`` / ``cancel()``;
        * ``part_navigator_visible()`` / ``open_part_navigator()`` /
          ``close_part_navigator()``.

        Observed NX 2606 behaviour: with no feature selected the table is
        empty (``Displaying 0 of N expressions``) and the status line says
        ``Select a feature to load expressions``; a datum with no parameters
        also shows 0; the feature selected last wins in a multi-selection;
        editing a formula updates Value immediately and the feature rebuilds
        on Apply/OK, after which Show returns to ``All Expressions``.  See
        ``docs/nx-feature-expressions-dialog.md``.
        """
        from .expressions import ExpressionsDialog

        dialog = ExpressionsDialog.open(self, timeout=timeout)
        dialog.feature_expressions.activate()
        return dialog

    def open_export(self, format: str | None = None, *, timeout: float = 14.0):
        """Return the NX 2606 **File > Export** flyout, or one export dialog.

        Without ``format`` this returns
        :class:`nxoperator.export.ExportMenu`: the File tab, the ``Export``
        entry and its 24 :class:`nxoperator.export.ExportFormat` commands
        (Part, Parasolid, User Defined Feature, Publish Technical Data
        Package, PDF, CGM, STL, 3MF, OBJ, IFC, Polygon File, Extended
        Reality, Author HTML, JT, VRML, Image, IGES, STEP, AutoCAD
        DXF/DWG, 2D Exchange, Heal Geometry, CATIA V4, CATIA V5, ACIS).
        ``menu.open("step")`` clicks the command and returns the matching
        dialog object.

        With ``format`` (a key such as ``"step"``, ``"stl"``, ``"jt"`` or a
        flyout label) the command is opened and its
        :class:`nxoperator.export.ExportDialog` subclass is returned:
        ``tabs``, ``export_from`` (Displayed Part / Existing Part),
        ``output`` (the file path row), option check boxes / numeric fields
        / choice rows and the wizard footer (``ok()`` / ``apply()`` /
        ``cancel()`` / ``back()`` / ``next()`` / ``finish()``).  See
        ``docs/nx-export-dialog.md``.
        """
        from .export import ExportMenu

        menu = ExportMenu(self)
        if format is None:
            return menu
        return menu.open(format, timeout=timeout)

    def open_import(self, format: str | None = None, *, timeout: float = 40.0):
        """Return the NX 2606 **File > Import** flyout, or one import dialog.

        Without ``format`` this returns
        :class:`nxoperator.nx_import.ImportMenu`: the File tab, the ``Import``
        entry and its 28 :class:`nxoperator.nx_import.ImportFormat` commands
        (Part, Parasolid, CGM, VRML, AutoCAD DXF/DWG, AutoCAD Block, I-deas
        Symbol, Points from File, STL, 3MF, OBJ, IFC, REVIT, G3D, Rhino,
        3DXML, Inventor, Geospatial Data, IGES, STEP203, STEP214, STEP242,
        Steinbichler, CATIA V4, CATIA V5, Creo, ACIS, Simulation).
        ``menu.open("step214")`` clicks the command and returns the matching
        dialog object.

        With ``format`` (a key such as ``"step214"``, ``"stl"``, ``"iges"`` or
        a flyout label) the command is opened and its
        :class:`nxoperator.nx_import.ImportDialog` subclass is returned:
        ``tabs``, ``output`` (the input file path row), ``settings_file``,
        ``import_to`` where the dialog offers it, option check boxes / numeric
        fields / choice rows and the wizard footer (``ok()`` / ``apply()`` /
        ``cancel()`` / ``back()`` / ``next()`` / ``finish()``).  See
        ``docs/nx-import-dialog.md``.
        """
        from .nx_import import ImportMenu

        menu = ImportMenu(self)
        if format is None:
            return menu
        return menu.open(format, timeout=timeout)

    def open_fit_curve(self, *, timeout: float = 30.0):
        """Return the open NX 2606 Fit Curve dialog, opening it if needed.

        The command lives on the Curve ribbon: ``Home`` -> ``Curve`` ->
        ``Advanced`` -> ``More`` -> ``Fit Curve``.  The returned
        :class:`nxoperator.fit_curve.FitCurveDialog` exposes the command as
        objects: ``type`` (Fit Spline / Fit Line / Fit Circle / Fit Ellipse
        plus Show Shortcuts), ``target`` (Source: Infer / Specified Points /
        Chained Points / Curve / Face / Facet Body, the ``Select Object (n)``
        row and Edit Fit Points), ``point_constraints`` (Specify Constraints,
        End Constraints with Start / End, Specify Tangent, Reverse
        Direction), ``projection`` (XC / YC / ZC / Normal / View / Vector),
        ``parameterization`` (Method: Degree and Segments / Degree and
        Tolerance / Template Curve, Degree, Segments, Tolerance, Closed,
        Uniform Segments, Select Template Curve, Keep Template Curve
        Selected), ``results`` (Number of Poles, Number of Segments, Maximum
        Error, Average Error, Radius / Major Radius / Minor Radius and
        Reverse Direction), ``extension`` (Symmetric, Start, End), ``settings``
        (Associative, Automatic Point Rejection, Rejection Threshold),
        ``fit_conditions`` (Radius, Closed for Fit Circle / Fit Ellipse),
        ``footer`` (OK / Apply / Cancel) and ``dialog_options`` (gear menu,
        Reset, Help, Close).  See ``docs/nx-fit-curve-dialog.md``.
        """
        from .fit_curve import FitCurveDialog

        return FitCurveDialog.open(self, timeout=timeout)

    def open_bridge_curve(self, *, timeout: float = 30.0):
        """Return the open NX 2606 Bridge Curve dialog, opening it if needed.

        The command lives on the Curve ribbon: ``Curve`` -> ``Derived`` ->
        ``Bridge`` (also reachable through the Ctrl+Space command search).
        The returned :class:`nxoperator.bridge_curve.BridgeCurveDialog`
        exposes the command as objects: ``start_object`` / ``end_object``
        (Section / Object / Datum / Vector radio mode and the
        ``Select Curve (n)`` / ``Select Object (n)`` / ``Specify Vector``
        row), ``connectivity`` (Start / End tabs, Continuity G0-G3, Position
        Location and % Value, Direction Tangent / Perpendicular, Reverse
        Direction), ``constraint_faces`` (Select Face), ``radius_constraint``
        (Method; disabled for curve sections), ``shape_control`` (Method:
        Tangent Magnitude / Depth and Skew / Template Curve with Start, End,
        Depth, Skew and Select Curve), ``settings`` (Associative, Use
        Nearest Point on Section, Distance Tolerance), ``microposition``
        (Rate), ``hud`` (rule dropdown and Selection options), ``footer``
        (OK / Apply / Cancel) and ``dialog_options`` (gear menu, Dialog
        Options Less/More, Reset, Help, Close).  See
        ``docs/nx-bridge-curve-dialog.md``.
        """
        from .bridge_curve import BridgeCurveDialog

        return BridgeCurveDialog.open(self, timeout=timeout)

    def open_combined_projection(self, *, timeout: float = 45.0):
        """Return the NX 2606 Combined Projection dialog as objects.

        The command lives in the Curve tab -> Derived group -> More gallery
        (also Ctrl+Space ``Combined Projection``).  The returned
        :class:`nxoperator.combined_projection.CombinedProjectionDialog`
        exposes the dialog as objects:

        * ``curve1`` / ``curve2`` - ``select_at(x, y)``, ``count()``,
          ``activate()`` (row icon; opens the HUD) and ``clear()`` (X);
        * ``direction1`` / ``direction2`` - ``mode()``, ``set_mode("Normal to
          Curve Plane" | "Along Vector")``, ``reverse_direction()`` and
          ``vector`` (``open_dialog()`` -> Vector dialog, ``quick_vector()``,
          ``clear()``);
        * ``settings`` - ``expand()`` / ``collapse()``, ``associative``,
          ``input_curves`` (Keep / Hide / Delete / Replace), ``advanced_fit``,
          ``method`` (Degree and Segments / Degree and Tolerance / Keep
          Parameterization / Auto Fit), ``degree``, ``segments``,
          ``minimum_degree``, ``maximum_degree``, ``maximum_segments``,
          ``distance_tolerance`` and ``show_result()``;
        * ``hud`` - ``rule()`` / ``set_rule(name)`` for the in-viewport curve
          rule dropdown (Single Curve ... Infer Curves);
        * ``footer`` - ``ok()`` / ``apply()`` / ``cancel()`` and
          ``dialog_options`` (gear menu: Less/More, Hide Collapsed Groups,
          Save Favorite, Collapse Dialog, Reset, Help).

        The secondary Vector dialog returned by ``direction.vector.open_dialog()``
        wraps the 15 Type values (``type.set_mode``), ``object`` / ``curve``
        selection rows, ``angle`` / ``arc_length`` / ``location`` fields,
        ``set_cartesian(i, j, k)`` / ``set_spherical(...)`` /
        ``coefficients()``, ``open_point_dialog("From" | "To")``,
        ``create_expression()``, ``reverse`` and ``ok()`` / ``cancel()``.
        """
        from .combined_projection import CombinedProjectionDialog

        return CombinedProjectionDialog.open(self, timeout=timeout)

    def open_bridge_surface(self, first_edge: tuple[int, int] | None = None,
                            *, timeout: float = 30.0):
        """Return the NX 2606 Bridge Surface dialog as objects.

        Bridge Surface is selection-first: Ctrl+Space ``Bridge Surface``
        starts an edge-picking mode and the first picked edge (or a face near
        an edge, given as ``first_edge=(x, y)`` in screen coordinates) raises
        the docked dialog with ``Select Edge 1 (1)``.  When the dialog is
        already open ``first_edge`` is ignored.

        The returned :class:`nxoperator.bridge_surface.BridgeSurfaceDialog`
        exposes the command as objects:

        * ``edges`` - ``edge1`` / ``edge2``: Edge / Curve radio
          (``mode()``, ``set_mode("Edge" | "Curve")``, switching clears the
          row), selection row (``select_at(x, y)``, ``count()``),
          ``clear()`` (radio round-trip) and ``reverse_direction()``;
        * ``shape`` - ``edge1_continuity`` / ``edge2_continuity``
          (G0 Position / G1 Tangent / G2 Curvature / G3 Flow),
          reverse direction for both edges, ``flow_direction`` (Not
          Specified / Isoparametric / Perpendicular / Adjacent Edges),
          ``tangent_control`` (Constant / Linear) with the Constant fields
          ``edge1_constant`` / ``edge2_constant`` and the Linear fields
          ``edge1_start`` / ``edge1_end`` / ``edge2_start`` / ``edge2_end``;
        * ``limits`` - ``link_start_handles``, ``link_end_handles``,
          ``end_to_end`` check boxes, ``tab("Edge 1" | "Edge 2")``,
          ``percent_start`` / ``percent_end`` / ``percent_offset``
          (``value()``, ``set(v)``, ``drag_slider(dx)``,
          ``move_slider_to(fraction)``, ``slider_fraction()``) and
          ``set_edge(which, start=..., end=..., offset=...)``;
        * ``settings`` - ``preview`` (check box, default on),
          ``show_result`` button;
        * ``footer`` - OK / Apply / Cancel (``ok_enabled()`` reads the
          enabled ``OK >`` paint);
        * ``dialog_options`` - gear menu (Dialog Options Less/More, Hide /
          Show Collapsed Groups, Save Favorite, Save Favorite As...,
          Collapse Dialog, Reset, Help), title-bar Help and Close;
        * ``hud`` - the viewport selection rule (``Infer Curves``).

        See ``docs/nx-bridge-surface-dialog.md``.
        """
        from .bridge_surface import BridgeSurfaceDialog

        return BridgeSurfaceDialog.open(self, first_edge=first_edge,
                                        timeout=timeout)

    def open_divide_face(self, *, timeout: float = 8.0):
        """Return the open NX 2606 Divide Face dialog, opening it if needed.

        The returned :class:`nxoperator.divide_face.DivideFaceDialog` exposes
        the command as objects: ``faces`` (``Select Face (n)`` row),
        ``tool_option`` (Object / Line by Two Points / Offset Curve in Face /
        Iso-parametric Curve), ``object`` (``Select Object (n)``),
        ``start`` / ``end`` (Specify Start Point / Specify End Point with the
        icon-only Point method palette), ``offset_curve`` / ``offset``,
        ``location`` / ``reverse_direction``, ``projection`` (Normal to Face /
        Normal to Curve Plane / Along Vector), ``settings`` (Hide Dividing
        Objects, Do Not Project Curves That Lie in Faces, Extend Dividing
        Object to Meet Face Edge, Tolerance, Preview), ``footer`` (Show
        Result / OK / Apply / Cancel), ``hud`` (face rule, curve rule and the
        Options window) and ``dialog_options`` (gear menu, Reset, Help,
        Close).  The command is reached through the Ctrl+Space search result
        ``Divide Face``.  See ``docs/nx-divide-face-dialog.md``.
        """
        from .divide_face import DivideFaceDialog

        return DivideFaceDialog.open(self, timeout=timeout)

    def open_delete_body(self, *, timeout: float = 8.0):
        """Return the open NX 2606 Delete Body dialog, opening it if needed.

        The returned :class:`nxoperator.delete_body.DeleteBodyDialog` exposes
        the command as objects: ``group`` (the collapsible Body to Delete
        group), ``body_to_delete`` / ``body_to_keep`` (the two
        ``Select Body (n)`` rows; Keep is disabled until Delete has a body
        and lists the exceptions that must survive), ``footer`` (Show Result,
        OK, Apply, Cancel), ``hud`` (body rule Single Body / Feature Bodies /
        Bodies in Group plus the ``...`` Options window with Chain Between and
        Tangent Angle), ``dialog_options`` (hamburger menu with Delete Body
        (Less)/(More), Save Favorite, Save Favorite As..., Collapse Dialog,
        Reset, Help; Help (F1) and Close) and ``status()``.  The command is
        reached from Home > Base > More > Delete Body or through the
        Ctrl+Space search result ``Delete Body``.  See
        ``docs/nx-delete-body-dialog.md``.
        """
        from .delete_body import DeleteBodyDialog

        return DeleteBodyDialog.open(self, timeout=timeout)

    def open_rib(self, *, timeout: float = 8.0):
        """Return the open NX 2606 Rib dialog, opening it if needed.

        The returned :class:`nxoperator.rib.RibDialog` wraps the dialog as
        objects: ``target`` / ``section`` (two ``Select Body (n)`` /
        ``Select Curve (n)`` rows, with ``section_select_curves()`` and
        ``section_sketch()`` for the Section intent buttons), ``walls``
        (perpendicular / parallel, Reverse Rib Side), ``dimension``
        (Symmetric / Asymmetric), ``thickness``, ``combine`` (Combine Rib
        with Target), ``cap`` (Geometry From Section / From Selected and
        Offset), ``draft`` (Draft From Cap and Angle), ``footer`` (Preview,
        Show Result, OK, Apply, Cancel), ``hud`` (body rule and Feature
        Curves), ``dialog_options`` (Rib (Less)/(More), Save Favorite,
        Collapse Dialog, Reset, Help) and ``message()`` / ``dismiss_message``
        for the modal "The target cannot properly cap the open profile smart
        volume." validation.  The command is reached through the Ctrl+Space
        search result ``Rib``.  See ``docs/nx-rib-dialog.md``.
        """
        from .rib import RibDialog

        return RibDialog.open(self, timeout=timeout)

    def open_boss(self, *, timeout: float = 20.0):
        """Return the NX 2606 **Boss (Legacy)** command panel.

        Boss is a legacy command removed from the ribbon by default; open it
        through the Ctrl+Space search query ``Boss (Legacy)`` (the plain
        query ``Boss`` lists it under *Suggested Commands*).  The returned
        :class:`nxoperator.boss.BossDialog` exposes the whole command:
        ``placement`` (``select_at`` picks the placement face and then the
        placement point, ``select_face`` / ``select_point`` aliases),
        ``target_solid`` (datum-plane placement with several solids),
        ``filter`` (Any / Face / Datum Plane), ``diameter`` / ``height`` /
        ``taper_angle`` (``TrimValue``), ``reverse_side`` (``TrimCheck``,
        enabled only for a datum plane), ``footer`` (OK / Apply / Cancel),
        ``positioning`` (the Positioning stage: six method icons
        ``horizontal`` / ``vertical`` / ``parallel`` / ``perpendicular`` /
        ``point_onto_point`` / ``point_onto_line``, ``reference(name)`` for
        the End Point / Solid Face / Datum Axis / Datum Plane / opposite
        reference rows, ``select_reference_at`` / ``select_target_at`` and
        ``expression`` for the Current Expression value), ``prompt`` /
        ``warning`` for the status bar, ``dialog_options`` (gear menu,
        favorites, collapse, Reset, Help, Close) and ``stage`` / ``exists``.
        See ``docs/nx-boss-dialog.md``.
        """
        from .boss import BossDialog

        return BossDialog.open(self, timeout=timeout)

    def open_pocket(self, type: str = "Cylindrical", *, timeout: float = 20.0):
        """Return the NX 2606 **Pocket (Legacy)** command panel.

        Pocket is a legacy command removed from the ribbon by default; open it
        through the Ctrl+Space search query ``Pocket (Legacy)``.  The returned
        :class:`nxoperator.pocket.PocketDialog` exposes the whole command:
        ``chooser()`` (``Cylindrical`` / ``Rectangular`` / ``General``),
        ``select_type(name)``, ``name()``, ``placement()`` (``Solid Face`` /
        ``Datum Plane`` rows and ``select_at``), ``parameters()`` (Cylindrical
        ``Pocket Diameter`` / ``Depth`` / ``Floor Radius`` / ``Taper Angle``;
        Rectangular ``Length`` / ``Width`` / ``Depth`` / ``Corner Radius`` /
        ``Floor Radius`` / ``Taper Angle``), ``positioning()`` (nine method
        icons ``Horizontal`` / ``Vertical`` / ``Parallel`` / ``Perpendicular``
        / ``Parallel at Distance`` / ``Angular`` / ``Point onto Point`` /
        ``Point onto Line`` / ``Line onto Line``, ``reverse_normal``, footer),
        ``method()`` (method windows, reference rows, ``Set Arc Position``,
        target picks, footer) and ``general()`` (the separate ``General
        Pocket`` panel).  ``footer()`` gives OK / Apply / Back / Cancel for
        the current stage.  See ``docs/nx-pocket-dialog.md``.
        """
        from .pocket import PocketDialog

        return PocketDialog.open(self, type, timeout=timeout)

    def open_slot(self, type: str = "Rectangular", *, through: bool = False,
                  timeout: float = 20.0):
        """Return the NX 2606 **Slot (Legacy)** command panel.

        Slot is a legacy command removed from the ribbon by default; open it
        through the Ctrl+Space search query ``Slot`` and pick the
        ``Slot (Legacy)`` row.  The returned
        :class:`nxoperator.slot.SlotDialog` exposes the whole command:
        ``chooser()`` (``Rectangular`` / ``Ball-End`` / ``U-Slot`` / ``T-Slot``
        / ``Dove-Tail`` and the ``Through Slot`` check box),
        ``select_type(name)``, ``name()``, ``placement()`` (``Solid Face`` /
        ``Datum Plane`` rows and ``select_at`` / ``select_face``),
        ``parameters()`` (Length / Width / Depth, Ball Diameter, Corner
        Radius, Top Width / Top Depth / Bottom Width / Bottom Depth, Angle;
        Length is omitted for a Through Slot), ``reference()`` (Horizontal /
        Vertical Reference rows ``End Point`` / ``Solid Face`` /
        ``Datum Axis`` / ``Datum Plane`` / opposite reference),
        ``select_object()`` (the ``Select Object`` pick window),
        ``positioning()`` (nine method icons ``Horizontal`` / ``Vertical`` /
        ``Parallel`` / ``Perpendicular`` / ``Parallel at Distance`` /
        ``Angular`` / ``Point onto Point`` / ``Point onto Line`` /
        ``Line onto Line``, ``reverse_normal``, footer), ``method()`` (the
        method windows with ``Identify Solid Face``, ``ok()`` and ``pick``)
        and ``footer()`` (OK / Back / Cancel).  ``prompt`` / ``warning`` /
        ``underspecified`` / ``message`` read the status bar and the modal
        messages, with ``through=True`` ticking Through Slot before the type
        row.  See ``docs/nx-slot-dialog.md``.
        """
        from .slot import SlotDialog

        return SlotDialog.open(self, type, through=through, timeout=timeout)

    def open_replace_component(self, *, timeout: float = 30.0):
        """Return the NX 2606 **Replace Component** panel (Assemblies).

        The returned :class:`nxoperator.replace_component.ReplaceComponentDialog`
        wraps every control of the right-docked ``Replace Component`` panel:

        * ``component_to_replace`` (``Select Component (n)`` viewport picker:
          ``select_at`` / ``clear`` / ``count``; ``select_component`` /
          ``add_component`` on the dialog),
        * ``replacement_part`` (``Select Part (n)`` picker, **Loaded Parts**
          rows / Search / View Style / **Unloaded Parts** rows, ``browse()``
          and ``browse_to(path)`` opening the ``Part Name`` file dialog),
        * ``settings`` (``maintain_relationships``,
          ``replace_all_occurrences`` and the collapsible
          ``component_properties`` group: ``name_option`` /
          ``component_name`` / ``reference_set`` / ``layer_option``),
        * ``footer`` (OK / Apply / Cancel), ``status`` / ``prompt`` /
          ``selection_total`` and ``alert_text`` / ``close_alerts`` for the
          floating Alert Dialog.

        The command is reached from **Assemblies > Base > More > Replace
        Component** or the ``Ctrl+Space`` search query ``Replace Component``.
        See ``docs/nx-replace-component-dialog.md``.
        """
        from .replace_component import ReplaceComponentDialog

        return ReplaceComponentDialog.open(self, timeout=timeout)

    def open_thicken(self, *, timeout: float = 15.0):
        """Return the open NX Thicken dialog, opening it if needed.

        The returned :class:`nxoperator.thicken.ThickenDialog` exposes the
        dialog as objects: ``face`` (Select Face row with the rule HUD and
        its ``...`` Options window), ``thickness`` (Offset 1 / Offset 2 /
        Reverse Direction), ``region`` (Region Behavior), ``boolean``
        (None / Unite / Subtract / Intersect and Select Body),
        ``check_mate`` (Execute Check-Mate), ``settings`` (Improve Gash
        Topology, Tolerance), ``footer`` (Preview / Show Result / OK /
        Apply / Cancel) and ``dialog_options`` (gear menu, Reset, Help,
        Close).  See ``docs/nx-thicken-dialog.md``.
        """
        from .thicken import ThickenDialog

        return ThickenDialog.open(self, timeout=timeout)

    def open_sew(self, *, timeout: float = 12.0):
        """Return the open NX Sew dialog, opening it if needed.

        The returned :class:`nxoperator.sew.SewDialog` exposes the dialog as
        objects: ``type`` (Sheet / Solid plus Show Shortcuts), ``target`` /
        ``tool`` (``Select Sheet Body (n)`` or ``Select Face (n)`` rows with
        the ``Single Body`` rule HUD and its ``...`` Options window),
        ``sheet_boundaries`` (Boundary Display None / Temporary / Persistent),
        ``settings`` (Keep Target / Keep Tool / Optimize Faces / Check
        Tangency / Body Type / Tolerance), ``common_faces`` (Search Common
        Faces, Solid type), ``footer`` (Preview / Show Result / OK / Apply /
        Cancel) and ``dialog_options`` (gear menu, style, favorites,
        collapse / expand, Reset, Help, Close).  See
        ``docs/nx-sew-dialog.md``.
        """
        from .sew import SewDialog

        return SewDialog.open(self, timeout=timeout)

    def open_simple_interference(self, *, timeout: float = 12.0):
        """Return the open NX Simple Interference dialog, opening it if needed.

        The returned
        :class:`nxoperator.interference.SimpleInterferenceDialog` exposes the
        dialog as objects: ``first_body`` / ``second_body`` (the two
        ``Select Body (n)`` rows; picking the first body advances to the
        second), ``resulting`` (Resulting Object: Highlighted Face Pairs /
        Interference Body), ``faces`` (Faces to Highlight: First Pair Only /
        Cycle Through All Pairs, only offered for Highlighted Face Pairs),
        ``footer`` (OK / Apply / Cancel), ``message()`` (the modal
        ``There are no interfering faces.`` box) and ``dialog_options``
        (Simple Interference (Less) / (More), favorites, Collapse Dialog,
        Reset, Help, Close).  See ``docs/nx-simple-interference-dialog.md``.
        """
        from .interference import SimpleInterferenceDialog

        return SimpleInterferenceDialog.open(self, timeout=timeout)

    def open_interference(self, *, timeout: float = 12.0):
        """Alias of :meth:`open_simple_interference`."""
        return self.open_simple_interference(timeout=timeout)

    def open_center_mark(self, *, timeout: float = 12.0):
        """Return the open NX PMI Center Mark dialog, opening it if needed.

        The returned :class:`nxoperator.centermark.CenterMarkDialog` exposes
        the dialog as objects: ``location`` (Select Object row, center
        position, Create Multiple Center Marks), ``orientation`` (Lock Plane /
        Alternate Plane / Specify Plane), ``associated`` (Associated Objects
        second Select Object row), ``settings`` (Legend, Dimensions — Gap /
        Center Cross / Extension, Set Extension Individually, Display as
        Center Point — Angle Value / Associative, Style Color / Width),
        ``footer`` (OK / Apply / Cancel) and ``dialog_options`` (gear menu,
        Help, Close).  See ``docs/nx-center-mark.md``.
        """
        from .centermark import CenterMarkDialog

        return CenterMarkDialog.open(self, timeout=timeout)

    def open_centerline(self, *, timeout: float = 12.0):
        """Return the open NX PMI Centerline dialog as objects.

        The returned :class:`nxoperator.centerline.CenterlineDialog` exposes
        every group of the NX 2606 Centerline command: ``face`` (one or more
        cylindrical / conical faces with a real viewport pick), ``associated``
        (the Associated Objects row), ``settings`` (``legend``, ``dimensions``
        - Gap / Short Line Length / Extension / Set Extension Individually -
        and ``style`` - Color palette / Width list), ``footer`` (OK / Apply /
        Cancel) and ``dialog_options`` (the title-bar gear menu: Centerline
        Less / More, Hide Collapsed Groups, Save Favorite As..., Collapse
        Dialog, Reset, Help).  See ``docs/nx-centerline.md``.
        """
        from .centerline import CenterlineDialog

        return CenterlineDialog.open(self, timeout=timeout)

    def open_bolt_circle(self, *, timeout: float = 12.0):
        """Return the open NX PMI Bolt Circle Centerline dialog as objects.

        The returned
        :class:`nxoperator.boltcircle.BoltCircleDialog` exposes the dialog as
        objects: ``placement`` (Type — Through 3 or More Points / Center
        Point, Select Object (N), Full Circle), ``orientation`` (Lock Plane /
        Alternate Plane / Specify Plane), ``associated`` (Associated Objects
        second Select Object row), ``inherit`` (Select Centerline (N)),
        ``settings`` (``legend``, ``dimensions`` — Gap / Center Cross /
        Extension / Set Extension Individually — and ``style`` — Color /
        Width), ``footer`` (OK / Apply / Cancel) and ``dialog_options`` (gear
        menu, Reset, Help, Close).  See ``docs/nx-bolt-circle.md``.
        """
        from .boltcircle import BoltCircleDialog

        return BoltCircleDialog.open(self, timeout=timeout)

    def open_show_and_hide(self, *, timeout: float = 8.0):
        """Return the open NX Show and Hide dialog, opening it if needed.

        The returned
        :class:`nxoperator.showhide.ShowHideDialog` exposes the dialog as
        objects: ``rows`` / ``names`` (the type tree), ``show(name)`` /
        ``hide(name)`` (per-type Show / Hide buttons), the ``All`` row
        (``show_all`` / ``hide_all``), ``expand(name)`` / ``collapse(name)``
        for the tree nodes, ``status()`` for the main-window message and
        ``dialog_options`` for the title-bar Collapse Dialog / Help menu.
        The dialog is opened from the View ribbon's Content group.  See
        ``docs/nx-showhide-dialog.md``.
        """
        from .showhide import ShowHideDialog

        return ShowHideDialog.open(self, timeout=timeout)

    def open_assign_material(self, *, timeout: float = 90.0):
        """Return the open NX Assign Material dialog, opening it if needed.

        The returned
        :class:`nxoperator.assign_material.AssignMaterialDialog` exposes the
        dialog as objects: ``bodies`` (the ``Select Body (n)`` row),
        ``select_body_at`` / ``select_all_bodies`` /
        ``select_bodies_without_material``, ``material_mode`` /
        ``set_material_mode``, ``show_shortcuts``, the **Libraries** tree
        (``libraries`` / ``set_library``), the **Materials** table
        (``material_rows`` / ``select_material`` / ``material_names``), the
        material-row context menu (``material_context_menu`` /
        ``material_action``), ``open_find`` and ``new_material`` ->
        :class:`nxoperator.assign_material.MaterialDialog`, plus ``footer``
        (OK / Apply / Cancel) and ``dialog_options``.  See
        ``docs/nx-assign-material-dialog.md``.
        """
        from .assign_material import AssignMaterialDialog

        return AssignMaterialDialog.open(self, timeout=timeout)

    def open_rapid_dimension(self, *, timeout: float = 15.0):
        """Return the open NX PMI Rapid Dimension dialog, opening it if needed.

        The returned :class:`nxoperator.rapid_dimension.RapidDimensionDialog`
        exposes the dialog as objects: ``references`` (``Select First Object``
        / ``Select Second Object`` rows with ``pick_first`` / ``pick_second``),
        ``origin`` (``Specify Location`` + ``Place Automatically``),
        ``orientation`` (``Lock Plane`` / ``Alternate Plane`` /
        ``Specify Plane``), ``associated`` (``Select Object (n)``),
        ``measurement`` (the nine Method entries and its menu),
        ``settings`` (the settings window and Select Dimension to Inherit),
        ``footer`` (Close) and ``dialog_options`` (gear / Reset / Help).
        See ``docs/nx-rapid-dimension-dialog.md``.
        """
        from .rapid_dimension import RapidDimensionDialog, open_rapid_dimension

        return open_rapid_dimension(self, timeout=timeout)

    def open_block(self, *, timeout: float = 8.0):
        """Return the open NX Block dialog, opening it if needed.

        The returned :class:`nxoperator.block.BlockDialog` exposes the
        dialog as objects: ``mode`` (Origin and Edge Lengths / Two Points and
        Height / Two Diagonal Points), ``origin`` and ``second_point``
        (``Specify Point`` rows with the Point dialog), ``dimensions``
        (Length / Width / Height), ``boolean`` (None / Unite / Subtract /
        Intersect and the Select Body row), ``settings`` (Associative Origin
        and Show Result), ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (gear menu, Reset, Help, Close).  See
        ``docs/nx-block-dialog.md``.
        """
        from .block import BlockDialog

        return BlockDialog.open(self, timeout=timeout)

    def open_cylinder(self, *, timeout: float = 8.0):
        """Return the open NX Cylinder dialog, opening it if needed.

        The returned :class:`nxoperator.cylinder.CylinderDialog` exposes the
        dialog as objects: ``type`` (Axis, Diameter, and Height / Arc and
        Height), ``axis`` (``Specify Vector`` with its quick palette and
        Vector dialog, ``Specify Point`` with its quick palette and Point
        dialog), ``arc`` (``Select Arc`` and Reverse Direction),
        ``dimensions`` (Diameter / Height), ``boolean`` (None / Unite /
        Subtract / Intersect and the Select Body row), ``settings``
        (Associative Axis and Show Result), ``footer`` (Show Result, OK,
        Apply, Cancel) and ``dialog_options`` (gear menu, Reset, Help,
        Close).  See ``docs/nx-cylinder-dialog.md``.
        """
        from .cylinder import CylinderDialog

        return CylinderDialog.open(self, timeout=timeout)

    def open_cone(self, *, timeout: float = 8.0):
        """Return the open NX Cone dialog, opening it if needed.

        The returned :class:`nxoperator.cone.ConeDialog` exposes the dialog as
        objects: ``type`` (Diameters and Height / Diameters and Half Angle /
        Base Diameter, Height and Half Angle / Top Diameter, Height and Half
        Angle / Two Coaxial Arcs), ``axis`` (``Specify Vector`` with its quick
        palette and Vector dialog, ``Specify Point`` with its quick palette and
        Point dialog), ``dimensions`` (Base Diameter / Top Diameter / Height /
        Half Angle, depending on Type), ``arcs`` (Base Arc / Top Arc),
        ``boolean`` (None / Unite / Subtract / Intersect and the Select Body
        row), ``settings`` (Associative Axis and Show Result), ``footer``
        (Show Result, OK, Apply, Cancel) and ``dialog_options`` (gear menu,
        Reset, Help, Close).  See ``docs/nx-cone-dialog.md``.
        """
        from .cone import ConeDialog

        return ConeDialog.open(self, timeout=timeout)

    def open_sphere(self, *, timeout: float = 8.0):
        """Return the open NX Sphere dialog, opening it if needed.

        The returned :class:`nxoperator.sphere.SphereDialog` exposes the dialog
        as objects: ``type`` (Center Point and Diameter / Arc), ``center``
        (``Specify Point`` with its quick palette and Point dialog),
        ``dimensions`` (Diameter), ``arc`` (Select Arc), ``boolean`` (None /
        Unite / Subtract / Intersect and the Select Body row), ``settings``
        (Associative Center Point and Show Result), ``footer`` (Show Result, OK,
        Apply, Cancel) and ``dialog_options`` (gear menu, Reset, Help, Close).
        See ``docs/nx-sphere-dialog.md``.
        """
        from .sphere import SphereDialog

        return SphereDialog.open(self, timeout=timeout)

    def open_isocline_curve(self, *, timeout: float = 20.0):
        """Return the open NX Isocline Curve dialog, opening it if needed.

        The returned :class:`nxoperator.isocline.IsoclineCurveDialog` exposes
        ``face`` (Select Face), ``direction`` (Specify Vector and its quick
        palette / Vector dialog), ``angle_mode`` (Single / Multiple),
        ``angle`` (Angle), ``settings`` (Associative, Optimize Curve,
        Advanced Curve Fit, Join Curves and Distance Tolerance), ``footer``
        (Preview, Show Result, OK, Apply, Cancel) and ``dialog_options``
        (gear menu, Reset, Help, Close).  See
        ``docs/nx-isocline-curve-dialog.md``.
        """
        from .isocline import IsoclineCurveDialog

        return IsoclineCurveDialog.open(self, timeout=timeout)

    def open_curve_on_surface(self, *, timeout: float = 20.0):
        """Return the open NX **Curve on Surface** dialog (Curve tab > Base).

        The returned :class:`nxoperator.curve_on_surface.CurveOnSurfaceDialog`
        wraps the NX 2606 *Curve on Surface* command as objects: ``face``
        (``Select Face (n)`` with the ten-rule HUD, HUD Options ``Chain
        Between`` / ``Tangent Angle (Degrees)``, ``Keep Selected``),
        ``points`` (``Specify Points (n)`` and the viewport picks), ``closed``,
        ``inferred`` (``Surface Constraint Direction`` Isoparametric /
        Sectional, ``Fix Tangent Direction``), ``direction`` (``Reverse U`` /
        ``Reverse V`` / ``Switch U/V``), ``settings`` (``Advanced Curve Fit``
        with ``Method`` Degree and Segments / Degree and Tolerance / Auto Fit,
        Degree, Segments, Minimum/Maximum Degree, Maximum Segments, Distance
        and Angle Tolerance), ``microposition`` (``Rate: n%`` check box and
        slider), ``footer`` (OK / Apply / Cancel), ``dialog_options`` (gear
        menu Less/More, Hide/Show Collapsed Groups, Save Favorite (As...),
        Collapse/Expand Dialog, Reset, Help; Undo, Help, Close) and ``header``
        (Spline / Line / Arc/Circle / Show Shortcuts).  ``point_menu`` opens
        the right-click menu of a placed point: Select from List..., Infer
        G1/G2, Specify Tangent Magnitude, Switch to Isoparametric/Sectional
        Constraint, Delete G1/G2 and Delete Point.

        The command is opened from the **Curve** ribbon tab -> **Base** group
        (Ctrl+Space search of "Curve on Surface" also lists it under Commands);
        the dialog title is retitled to the favorite name after
        ``Save Favorite As``.  See ``docs/nx-curve-on-surface-dialog.md``.
        """
        from .curve_on_surface import CurveOnSurfaceDialog

        return CurveOnSurfaceDialog.open(self, timeout=timeout)

    def open_intersection_curve(self, *, timeout: float = 20.0):
        """Return the open NX Intersection Curve dialog, opening it if needed.

        The returned :class:`nxoperator.intersection_curve.IntersectionCurveDialog`
        exposes ``set1`` / ``set2`` (each: ``face`` Select Face picker with
        the seven face rules, ``plane`` Specify Plane row, ``keep_selected``
        check box), ``settings`` (Associative, Advanced Curve Fit, Method
        Degree and Segments / Degree and Tolerance / Auto Fit, Degree,
        Segments, Minimum/Maximum Degree, Maximum Segments, Distance
        Tolerance), ``preview`` check box, ``footer`` (OK / Apply / Cancel)
        and ``dialog_options`` (gear menu, Less/More, Save Favorite As,
        Collapse Dialog, Reset, Help).  Open it from the Curve ribbon tab
        (Derived group).  See ``docs/nx-intersection-curve-dialog.md``.
        """
        from .intersection_curve import IntersectionCurveDialog

        return IntersectionCurveDialog.open(self, timeout=timeout)

    def open_motion(self, *, timeout: float = 40.0) -> bool:
        """Switch NX to the **Motion** application (``Designcenter Motion``).

        Uses the real Ctrl+Space command ``Motion`` and waits for the Motion
        ribbon (Mechanism / Solution).  Returns True on success.
        """
        from .motion import open_motion

        return open_motion(self, timeout=timeout)

    def open_motion_new_simulation(self, *, timeout: float = 40.0):
        """Return the NX **New Simulation** dialog (Motion > Home > New Simulation).

        The returned :class:`nxoperator.motion.MotionNewSimulationDialog`
        exposes ``template()``, ``name()`` / ``set_name()``, ``folder()`` /
        ``set_folder()``, ``part_to_reference()``, ``ok()`` and ``cancel()``.
        See ``docs/nx-motion-simulation.md``.
        """
        from .motion import MotionNewSimulationDialog

        return MotionNewSimulationDialog.open(self, timeout=timeout)

    def open_motion_environment(self, *, timeout: float = 300.0):
        """Return the **Environment** dialog of a new motion simulation.

        The returned :class:`nxoperator.motion.MotionEnvironmentDialog`
        exposes ``solver_option()`` / ``set_solver_option()`` (Simcenter 3D
        Motion / Designcenter Motion), ``component_based()`` /
        ``set_component_based()`` / ``toggle_component_based()``,
        ``start_joint_wizard()`` / ``set_start_joint_wizard()`` /
        ``toggle_start_joint_wizard()``, ``ok()`` and ``cancel()``.
        """
        from .motion import MotionEnvironmentDialog

        return MotionEnvironmentDialog.wait(self, timeout=timeout)

    def open_motion_joint_wizard(self, *, timeout: float = 300.0):
        """Return the **Motion Joint Wizard** dialog.

        The returned :class:`nxoperator.motion.MotionJointWizardDialog` moves
        the window on-screen, lists the constraint rows (``rows()``), selects
        a row (``select_row(index)``), reads its state (``row_state(index)`` ->
        active / inactive), toggles it (``toggle_active_status()``) and presses
        ``ok()`` / ``cancel()``.
        """
        from .motion import MotionJointWizardDialog

        return MotionJointWizardDialog.wait(self, timeout=timeout)

    def open_motion_grounding_prompt(self, *, timeout: float = 300.0):
        """Return the grounding prompt shown during constraint conversion.

        The returned :class:`nxoperator.motion.MotionGroundingPrompt` exposes
        ``text()``, ``motion_body()``, ``yes()`` and ``no()``.
        """
        from .motion import MotionGroundingPrompt

        return MotionGroundingPrompt.wait(self, timeout=timeout)

    def open_motion_body_dialog(self, *, timeout: float = 10.0):
        """Return the open floating **Motion Body** dialog.

        The returned :class:`nxoperator.motion.MotionBodyDialog` exposes
        ``selection_count()``, ``mass_properties_option()``, ``name()``,
        ``fix_without_joint()`` / ``set_fix_without_joint()``, ``ok()`` and
        ``cancel()``.
        """
        from .motion import MotionBodyDialog

        return MotionBodyDialog.open(self, timeout=timeout)

    def open_draft_body(self, *, timeout: float = 15.0):
        """Return the open NX Draft Body dialog, opening it if needed.

        The returned :class:`nxoperator.draft_body.DraftBodyDialog` exposes
        the whole Base > Draft Body command as objects: ``type`` (Edge /
        Face), ``parting`` (Use Drafted Body as Parting Object checkbox and
        Select Parting Object row), ``draw_direction`` (Specify Vector row
        with the inline Vector dialog and quick palette), ``face`` (Select
        Face row), ``hud`` (seven face rules, Selection Scene Bar and the
        ellipsis Options window), ``stationary`` (Edge type Location and
        Select Edges above/below Parting rows), ``angle`` (Angle value with
        its value menu), ``match`` (Match Type / Match Scope / Repair Parting
        Edges / Fillet Radius / Extreme Face Point), ``move_faces`` and
        ``move_edges`` accordions, ``settings`` (Draft Method and Tolerance),
        ``preview``, ``footer`` (OK / Apply / Cancel) and ``dialog_options``
        (Less/More, Hide Collapsed Groups, favorites, Collapse Dialog, Reset,
        Help).  See ``docs/nx-draft-body-dialog.md``.
        """
        from .draft_body import DraftBodyDialog

        return DraftBodyDialog.open(self, timeout=timeout)

    def open_thread(self, *, timeout: float = 12.0):
        """Return the open NX Thread dialog, opening it if needed.

        The returned :class:`nxoperator.thread.ThreadDialog` exposes the dialog
        as objects: ``type`` (Symbolic / Detailed), ``face`` (Select Cylinder),
        ``start`` (Select Start Object and Reverse Direction), ``input``
        (Thread Table / Manual), ``standard`` (31 thread standards),
        ``size`` (Thread Size), ``match``, ``cylinder_diameter``,
        ``shaft_diameter``, ``tap_drill_diameter``, ``major_diameter``,
        ``minor_diameter``, ``pitch``, ``angle``, ``details`` (Handedness,
        Number of Starts, Method, Taper), ``limit`` (Thread Limit and Thread
        Length), ``settings`` (Hole/Shaft Size Preference, Extend Start,
        Preview, Show Result), ``footer`` (OK / Apply / Cancel),
        ``dialog_options`` (gear menu, favorites, Reset, Help, Close) and
        ``hud`` (the viewport Thread Length value HUD).  See
        ``docs/nx-thread-dialog.md``.
        """
        from .thread import ThreadDialog

        return ThreadDialog.open(self, timeout=timeout)

    def open_text(self, *, timeout: float = 12.0):
        """Return the open NX Text dialog, opening the command if needed.

        The returned :class:`nxoperator.text.TextDialog` exposes the dialog
        as objects: ``type`` (Planar / On Curve / On Face), ``properties``
        (Text entry, Reference Text, Font, Script, Font Style, Use Kerning
        Spaces and the Character Spacing group), ``frame`` (Anchor Location,
        ``Specify Point`` with the Point dialog, ``Specify CSYS`` with the
        CSYS dialog and its quick palette, % Parameter, Reverse Character
        Direction), ``dimensions`` (Length / Height / W Scale / Lock Aspect
        Ratio / Shear), ``print_mark`` (Create Print Mark), ``settings``
        (Associative / Join Curves / Create Bounding Box Curves),
        ``on_curve`` / ``on_face`` placement rows, ``footer`` (OK / Apply /
        Cancel) and ``dialog_options`` (the Text (Less) / (More) gear menu,
        favorites, collapse, Reset, Help).  See ``docs/nx-text-dialog.md``.
        """
        from .text import TextDialog

        return TextDialog.open(self, timeout=timeout)

    def open_resize_blend(self, *, timeout: float = 12.0):
        """Open the NX 2606 Resize Blend dialog and return its objects.

        The returned :class:`nxoperator.resize_blend.ResizeBlendDialog`
        exposes the Face group (Select Blend Face, the viewport face-rule
        HUD and its Options window, Find Clone and Found), the Radius field
        with its quick-edit popup, the footer and the title-bar gear menu.
        See ``docs/nx-resize-blend-dialog.md``.
        """
        from .resize_blend import ResizeBlendDialog
        return ResizeBlendDialog.open(self, timeout=timeout)

    def open_datum_axis(self, *, timeout: float = 12.0):
        """Return the open NX 2606 Datum Axis dialog, opening it if needed.

        The returned :class:`nxoperator.datum_axis.DatumAxisDialog` exposes
        the dialog as objects: ``type`` (Inferred, Intersection, Curve/Face
        Axis, On Curve Vector, XC/YC/ZC-axis, Point and Direction, Two Points
        plus the Show/Hide Shortcuts toggle), ``object`` / ``object2`` (the
        two ``Select Object (n)`` rows of Intersection), ``curve``
        (``Select Curve (n)`` of On Curve Vector), ``point`` / ``from_point``
        / ``to_point`` (the Point dialog rows with their quick palettes),
        ``vector`` (the Specify Vector row with the NX Vector dialog and
        quick palette), ``direction`` (Parallel / Perpendicular to Vector),
        ``on_curve`` (Location, Arc Length value and Orientation),
        ``axis_orientation`` (Reverse Direction), ``settings`` (Associative),
        ``footer`` (OK / Apply / Cancel) and ``dialog_options`` (Reset / Help
        / Close).  The command is reached from Home > Datum > Datum Axis or
        the Command Search.  See ``docs/nx-datum-axis-dialog.md``.
        """
        from .datum_axis import DatumAxisDialog

        return DatumAxisDialog.open(self, timeout=timeout)

    def open_datum_csys(self, *, timeout: float = 12.0):
        """Return the open NX 2606 Datum CSYS dialog, opening it if needed.

        The returned :class:`nxoperator.datum_csys.DatumCsysDialog` exposes
        the dialog as objects: ``type`` (all fifteen types plus the
        Show/Hide Shortcuts toggle), ``reference`` (WCS / Absolute - Displayed
        Part / Selected CSYS), ``rows`` (every Type-specific Specify Point /
        Vector / Plane / Select Object / Select Reference CSYS row, with its
        Point, Vector and Plane dialogs and icon palettes), ``settings``
        (Associative and Scale Factor), ``manipulator`` (Specify Orientation,
        its Point Dialog, the Manipulator button and the viewport origin
        direct-entry X/Y/Z), ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (Reset / Help / Close).  The command is reached
        from Home > Datum > Datum CSYS.  See
        ``docs/nx-datum-csys-dialog.md``.
        """
        from .datum_csys import DatumCsysDialog

        return DatumCsysDialog.open(self, timeout=timeout)

    def open_datum_plane(self, *, timeout: float = 12.0):
        """Return the open NX 2606 Datum Plane dialog, opening it if needed.

        The returned :class:`nxoperator.datum_plane.DatumPlaneDialog` exposes
        the dialog as objects: ``type`` (all fifteen types plus the
        Show/Hide Shortcuts toggle), ``rows`` (the Type-specific
        ``Select Object`` / ``Select Planar Object`` / ``Select Linear
        Object`` / ``Select Curve`` pickers), ``subtype`` (Curves and Points
        and Tangent subtypes), ``angle_option`` (Value / Perpendicular /
        Parallel), ``distance``, ``number_of_planes``, ``angle``,
        ``reference`` (WCS / Absolute), ``coefficients`` (a/b/c/d),
        ``on_curve`` (Location, Arc Length, Direction, Reverse Direction),
        ``offset`` (Offset checkbox, Distance, Number of Planes),
        ``plane_orientation`` (Reverse Direction), ``settings``
        (Associative), ``point`` / ``vector`` rows with their NX Point and
        Vector dialogs, ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (gear menu, Help, Close).  The command is reached
        from Home > Construction > Datum Plane or the Ctrl+Space search.
        See ``docs/nx-datum-plane-dialog.md``.
        """
        from .datum_plane import DatumPlaneDialog

        return DatumPlaneDialog.open(self, timeout=timeout)

    def open_scale_body(self, *, timeout: float = 25.0):
        """Return the open NX 2606 Scale Body dialog, opening it if needed.

        The returned :class:`nxoperator.scale_body.ScaleBodyDialog` exposes
        the dialog as objects: ``type`` (Uniform / Axisymmetric / Non-uniform
        plus the Show Shortcuts icon row), ``body`` (``Select Body (n)`` and
        the viewport ``Single Body`` HUD, its Options window and scene-bar
        menu), ``point`` / ``vector`` / ``csys`` (the Specify Point / Vector /
        CSYS rows with their Point, Vector and CSYS dialogs and quick
        palettes), ``factor`` (Uniform, Along Axis / Other Directions or
        X/Y/Z Direction fields and their slider), ``preview``, ``footer``
        (Show Result / OK / Apply / Cancel) and ``options`` (the title-bar
        gear menu, Reset, Help and Close).  The command is reached from
        Home > Base > More > Offset > Scale Body or the Ctrl+Space search
        result ``Scale Body``.  See ``docs/nx-scale-body-dialog.md``.
        """
        from .scale_body import ScaleBodyDialog

        return ScaleBodyDialog.open(self, timeout=timeout)

    def open_move_face(self, *, timeout: float = 12.0):
        """Return the open NX Move Face dialog, opening the command if needed.

        The returned :class:`nxoperator.move_face.MoveFaceDialog` exposes the
        synchronous-modelling dialog as objects: ``face`` (``Select Face (n)``
        row, Find Clone / Find Related Face, the Found / Settings / Reference
        tabs with the related-face filters and the Reference dropdown),
        ``transform`` (Motion dropdown with all ten modes, the dynamic
        ``Specify ... Vector / Point / CSYS`` rows, Distance, Angle, Reference
        and Delta XYZ values), ``settings`` (Move Behavior, Overflow Behavior,
        Step Face, Preview), ``footer`` (Show Result, OK, Apply, Cancel) and
        ``dialog_options`` (title-bar gear menu, style, collapsed groups,
        favorites, Collapse Dialog, Reset, Help).  Vector and point rows open
        the standard Vector / Point dialogs.  See
        ``docs/nx-move-face-dialog.md``.
        """
        from .move_face import MoveFaceDialog

        return MoveFaceDialog.open(self, timeout=timeout)

    def open_offset_face(self, *, timeout: float = 12.0):
        """Return the open NX Offset Face dialog, opening the command if needed.

        The returned :class:`nxoperator.offset_face.OffsetFaceDialog` wraps
        the synchronous-modelling dialog as objects: ``face`` (the
        ``Select Face (n)`` row), ``hud`` (the viewport face-rule HUD with
        its eight rules, ``set_rule``, ``confirm`` and the ``...`` Options
        window with ``Tangent Angle (Degrees)``), ``offset`` (the ``Offset``
        numeric field with its clear X and value menu), ``preview``
        (``Preview`` checkbox), ``footer`` (Show Result, OK, Apply, Cancel)
        and ``dialog_options`` (title-bar gear menu: Offset Face
        (Less)/(More), Dialog Options, Save Favorite, Save Favorite As...,
        Collapse Dialog, Reset, Help).  The command is reached through the
        Ctrl+Space search result ``Offset Face``.  See
        ``docs/nx-offset-face-dialog.md``.
        """
        from .offset_face import OffsetFaceDialog

        return OffsetFaceDialog.open(self, timeout=timeout)

    def open_point(self, *, timeout: float = 30.0):
        """Return the open NX Point dialog, opening the command if needed.

        The returned :class:`nxoperator.point.PointDialog` wraps the NX 2606
        ``Point`` command (Home > Datum/Point > Point, or Ctrl+Space search
        ``Point`` -> Suggested Commands ``+ Point``).  The command first opens
        as a 24 px title-bar HUD; :meth:`PointDialog.open` expands it.

        Objects: ``type`` (15 point methods: Inferred Point, Cursor Location,
        Existing Point, End Point, Control Point, Intersection Point,
        Arc/Ellipse/Sphere Center, Angle on Arc/Ellipse, Quadrant Point,
        Point on Curve/Edge, Point on Face, Between Two Points, Pole, Spline
        Defining Point, By Expression), ``cursor`` (``Specify Cursor
        Location``), ``inferred``/``object`` (``Select Object (n)``),
        ``intersection``, ``angle_on_arc``, ``point_on_curve``,
        ``point_on_face``, ``between``, ``by_expression``, ``output``
        (Reference + X/Y/Z), ``offset`` (None / Rectangular / Cylindrical /
        Spherical / Along Vector with their fields and the Vector dialog),
        ``settings`` (Associative), ``footer`` (OK / Apply / Cancel) and
        ``header`` (collapsed HUD toggle, reset, help, close).  See
        ``docs/nx-point-dialog.md``.
        """
        from .point import PointDialog

        return PointDialog.open(self, timeout=timeout)

    def open_resize_face(self, *, timeout: float = 12.0):
        """Return the open NX Resize Face dialog, opening it if needed.

        The returned :class:`nxoperator.resize_face.ResizeFaceDialog` wraps
        the synchronous-modelling dialog as objects: ``face`` (the
        ``Select Face (n)`` row, ``select_at``/``count``/``clear``),
        ``hud`` (the viewport rule dropdown whose only entry is
        ``Single Face``, plus the ``...`` Options window with ``Chain
        Between``, ``Tangent Angle (Degrees)`` 0.5000 and ``Close``),
        ``face_finder`` (``Results``/``Settings``/``Reference`` tabs,
        ``found`` list, ``Use Face Finder``, ``Select Equal Radius``,
        ``Select Symmetric``, the Reference dropdown), ``diameter`` (the
        ``Diameter`` mm field with its value menu), ``footer`` (Show
        Result, OK, Apply, Cancel) and ``dialog_options`` (gear menu:
        Resize Face (Less)/(More), Save Favorite, Save Favorite As...,
        Collapse Dialog, Reset, Help).  The command is reached through the
        Ctrl+Space search result ``Resize Face``.  See
        ``docs/nx-resize-face-dialog.md``.
        """
        from .resize_face import ResizeFaceDialog

        return ResizeFaceDialog.open(self, timeout=timeout)

    def open_move_object(self, *, timeout: float = 12.0):
        """Return the open NX Move Object dialog, opening the command if needed.

        The returned :class:`nxoperator.move_object.MoveObjectDialog` exposes
        the whole NX 2606 Move Object dialog as objects: ``objects``
        (``Select Object (n)`` row), ``transform`` (Motion dropdown with all
        ten modes, the dynamic ``Specify Vector`` / Point / CSYS rows with
        their Vector / Point / CSYS dialogs, ``Reverse Direction``, Distance /
        Angle / Delta XYZ values, Reference, Specify Orientation and Move
        Handles Only), ``result`` (Move Original / Copy Original, Layer Option
        and Distance/Angle Divisions), ``settings`` (Move Parents, Associative,
        Update Dependent Features, Create Trace Lines), ``preview``, ``footer``
        (Show Result, OK, Apply, Cancel) and ``dialog_options`` (gear menu,
        favorites, Collapse Dialog, Reset, Help, Close).  The command is
        reached from Home > Move or the Ctrl+Space search result
        ``Move Object``.  See ``docs/nx-move-object-dialog.md``.
        """
        from .move_object import MoveObjectDialog

        return MoveObjectDialog.open(self, timeout=timeout)

    def open_move_edge(self, *, timeout: float = 30.0):
        """Return the open NX Move Edge dialog, opening the command if needed.

        The returned :class:`nxoperator.move_edge.MoveEdgeDialog` wraps the
        NX 2606 Synchronous Modeling ``Move Edge`` command.  Objects:
        ``edge`` (``Select Edge (n)`` with ``select_at``/``count``/``clear``
        and the viewport rule helpers), ``hud`` (five edge rules,
        ``toggle_dialog`` and the ``Options`` window with ``Chain Between``
        and ``Tangent Angle (Degrees)``), ``transform`` (nine Motion modes,
        dynamic ``Specify ...`` rows with vector constructor chooser /
        Reverse Direction, and Distance / Angle / Delta XYZ values with
        their value menu), ``settings`` (End Face Behavior Extend/Morph,
        Preview, Show Result), ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (gear menu: styles, favorites, Collapse Dialog,
        Reset, Help, Close).  The command is reached through the Ctrl+Space
        search result ``Move Edge``.  See ``docs/nx-move-edge-dialog.md``.
        """
        from .move_edge import MoveEdgeDialog

        return MoveEdgeDialog.open(self, timeout=timeout)

    def open_unsew(self, *, timeout: float = 30.0):
        """Return the open NX Unsew dialog, opening the command if needed.

        The returned :class:`nxoperator.unsew.UnsewDialog` wraps the NX 2606
        Surface **Unsew** command.  Objects: ``tool`` (Tool Option Face /
        Edge, its menu incl. Show Shortcuts and the ``Select Face (n)`` /
        ``Select Edge (n)`` row), ``hud`` (six Face rules, five Edge rules,
        ``rule`` / ``set_rule`` / ``rules``), ``settings`` (Keep Original
        check box and Output: One Body for Connected Faces / One Body for
        Each Face), ``footer`` (OK / Apply / Cancel) plus dialog-level
        ``option`` / ``set_option`` / ``count`` / ``select_at`` / ``rule`` /
        ``set_rule`` / ``keep_original`` / ``set_keep_original`` /
        ``output`` / ``set_output`` / ``ok`` / ``apply`` / ``cancel`` /
        ``alert_text`` / ``dismiss_alert``.  The command is reached through
        the Ctrl+Space search result ``Unsew``.  See
        ``docs/nx-unsew-dialog.md``.
        """
        from .unsew import UnsewDialog

        return UnsewDialog.open(self, timeout=timeout)


    def open_optimize_face(self, *, timeout: float = 30.0):
        """Return the NX 2606 **Optimize Face** dialog, opening it if needed.

        The returned :class:`nxoperator.optimize_face.OptimizeFaceDialog`
        wraps the Home / Synchronous Modeling command as objects: ``face``
        (``Select Face (n)`` picker, ``select_at`` / ``count`` /
        ``find_interesting_faces``), ``hud`` (eight face rules, ``rule`` /
        ``set_rule`` / ``rules`` and the ``...`` Options window with
        ``Chain Between`` / ``Tangent Angle (Degrees)``), ``settings``
        (``Emphasize Faces and Edges``, ``Check Faces``, ``Clean Body before
        Optimize``, ``Report`` check boxes, ``Tolerance`` value, High/Medium
        Interest colour swatches -> ``Object Color`` dialog,
        ``body_last_cleaned``) and ``footer`` (``OK`` / ``Apply`` /
        ``Cancel``), plus ``alert_text`` / ``dismiss_alert``.  The command
        is reached through the Ctrl+Space search result ``Optimize Face``.
        See ``docs/nx-optimize-face-dialog.md``.
        """
        from .optimize_face import OptimizeFaceDialog

        return OptimizeFaceDialog.open(self, timeout=timeout)

    def open_patch(self, *, timeout: float = 30.0):
        """Return the NX 2606 **Patch** dialog, opening it if needed.

        The returned :class:`nxoperator.patch.PatchDialog` wraps the Surface
        > Combine > More > Patch command as objects: ``target`` (``Select
        Body (n)`` row), ``tool`` (``Select Sheet Body (n)`` row), ``region``
        (``Reverse Direction`` + clear ``X``), ``direction_face``
        (``Tool Direction Face`` fold with its ``Select Face (n)`` row),
        ``settings`` (``Make Hole in Solid Target`` check box, ``Tolerance``
        numeric field, ``Show Result`` button), ``footer`` (OK / Apply /
        Cancel) and ``dialog_options`` (gear menu: Patch (Less)/(More),
        Hide Collapsed Groups, Save Favorite (As...), Collapse Dialog,
        Reset, Help F1).  ``alert_text`` / ``dismiss_alert`` cover the
        modal validation / loop alerts.  The command is also reachable via
        the Ctrl+Space search result ``Patch``.  See
        ``docs/nx-patch-dialog.md``.
        """
        from .patch import PatchDialog

        return PatchDialog.open(self, timeout=timeout)

    def open_offset_edge(self, *, timeout: float = 20.0):
        """Return the NX 2606 **Offset Edge** dialog, opening it if needed.

        The returned :class:`nxoperator.offset_edge.OffsetEdgeDialog` wraps
        the synchronous-modeling Offset Edge command as objects: ``edge``
        (``Select Edge (n)``), ``method`` / ``offset_method`` (Along Face /
        Along Plane of Edge), ``change_face``, ``reverse_direction``,
        ``distance``, ``settings`` (End Face Behavior Extend / Morph),
        ``preview``, ``show_result_button``, ``footer`` (OK / Apply / Cancel),
        ``dialog_options`` (Offset Edge Less / More, Save Favorite, Collapse
        Dialog, Reset, Help) and ``hud`` (five selection rules plus the
        ``...`` Options window with Chain Between and Tangent Angle).
        Convenience methods include ``select_type``, ``set_method``,
        ``set_distance``, ``change_offset_face``, ``reverse``, ``show_result``,
        ``toggle_preview``, ``read_state``, ``alert_text``.  See
        ``docs/nx-offset-edge-dialog.md``.
        """
        from .offset_edge import OffsetEdgeDialog

        return OffsetEdgeDialog.open(self, timeout=timeout)

    def open_section_curve(self, *, timeout: float = 30.0):
        """Return the NX 2606 **Section Curve** dialog, opening it if needed.

        The command is on the Curve ribbon tab (Derived group, ``More`` ->
        ``Section Curve``); command-search rows do not activate reliably.
        The returned :class:`nxoperator.section_curve.SectionCurveDialog`
        wraps the dialog as objects: ``mode`` (Selected Planes / Parallel
        Planes / Radial Planes / Planes Perpendicular to Curve plus
        Show/Hide Shortcuts), ``object_to_section`` (``Select Object (n)``,
        viewport faces or a Part Navigator solid body), ``select_plane``
        (``Select Plane (n)``), ``specify_plane`` (Specify Plane row: in-place
        planar face pick, live Distance HUD, secondary Plane dialog),
        ``location`` (Start / End / Step), ``radial`` (Radial Axis Specify
        Vector, Point on Reference Plane Specify Point, location),
        ``perpendicular`` (Select Curve or Edge, Spacing, Start / End,
        Number of Copies), ``settings`` (Associative, Advanced Curve Fit,
        Join Curves No/Cubic/General/Quintic, Distance Tolerance, Method
        Degree and Segments / Degree and Tolerance / Auto Fit),
        ``footer`` (Show Result / Undo Result, OK / Apply / Cancel) and
        ``dialog_options`` (Section Curve Less / More, Save Favorite As...,
        Collapse Dialog, Reset, Help).  See
        ``docs/nx-section-curve-dialog.md``.
        """
        from .section_curve import SectionCurveDialog

        return SectionCurveDialog.open(self, timeout=timeout)

    def open_variational_sweep(self, *, timeout: float = 40.0):
        """Return the NX 2606 **Variational Sweep** dialog, opening it if needed.

        The command is opened through the real Ctrl+Space command search
        (``Variational Sweep``); the Home ribbon has no button for it.  The
        returned :class:`nxoperator.variational_sweep.VariationalSweepDialog`
        wraps the whole dialog as objects: ``section`` (Select Curve picker,
        the HUD selection rule of seven values, Sketch Section), ``limits``
        (Start / End: % Arc Length, Arc Length, Through Point with Specify
        Point), ``secondary`` (Add New Set, Position Method, expression list),
        ``boolean`` (None / Unite / Subtract / Intersect / Sew), ``review``
        (Review Sections at Path Increments, Path Increment Method / value,
        playback step), ``settings`` (Merge Faces if Possible, Show Sketch
        Dimensions, Re-Project Curves to Each Fitting Section, Fitting Section
        Method Automatic / User Specified + number, Body Type Solid / Sheet,
        Distance / Angle Tolerance), ``footer`` (Preview, Show Result / Undo
        Result, OK / Apply / Cancel) and ``dialog_options`` (Variational Sweep
        Less / More, Save Favorite As..., Collapse Dialog, Reset, Help).
        ``section.sketch_section()`` opens the Create Sketch on-path dialog
        (:class:`SketchOnPathDialog`).  See
        ``docs/nx-variational-sweep-dialog.md``.
        """
        from .variational_sweep import VariationalSweepDialog

        return VariationalSweepDialog.open(self, timeout=timeout)

    def open_nside_surface(self, *, timeout: float = 40.0):
        """Return the NX 2606 **N-Sided Surface** dialog, opening it if needed.

        The command is opened through the real Ctrl+Space command search
        (``N-Sided Surface``; the ribbon has no button for it).  The returned
        :class:`nxoperator.nside_surface.NsideDialog` wraps the dialog as
        objects: ``top`` (Trimmed / Triangular + Show Shortcuts), ``outer``
        (Outer Loop ``Select Curve (n)``), ``constraint_faces`` (folded
        ``Select Face (n)``), ``uv`` (UV Orientation Area / Spine / Vector,
        plus ``uv.interior`` Interior Curves with Specify Origin Curve,
        Add New Set, List and ``uv.rectangle`` Define Rectangle with
        Specify Point 1/2 / Reset Rectangle), ``shape`` (Center Control
        Center Flat value, Reset Center Control, Constraint Continuity
        G0 / G1 / G2), ``settings`` (Trim to Boundary, Tolerance G0 / G1),
        ``footer`` (Preview, Show Result, OK / Apply / Cancel) and
        ``dialog_options`` (N-Sided Surface Less / More, Hide/Show Collapsed
        Groups, Save Favorite As..., Collapse Dialog, Reset, Help).
        """
        from .nside_surface import NsideDialog
        return NsideDialog.open(self, timeout=timeout)

    def open_divide_curve(self, *, timeout: float = 90.0):
        """Return the NX 2606 **Divide Curve** dialog, opening it if needed.

        The command is opened through the real Ctrl+Space command search
        (``Divide Curve``).  The returned
        :class:`nxoperator.divide_curve.DivideCurveDialog` wraps the dialog as
        objects: ``curve`` (Select Curve picker, picking a Studio Spline
        answers its two creation-parameter prompts), ``segments`` (Equal
        Segments: Segment Length Equal Parameter / Equal Arc Length and Number
        of Segments), ``arc`` (Arc Length Segments: Arc Length, derived Number
        of Segments and Partial Length), ``knots`` (At Knot Point: Method By
        Knot Number / Select Knot Point / All Knot Points, Knot Number,
        Select Point picker), ``corners`` (At Corners: Method By Corner Number
        / Select Corner / All Corners, Corner Number, Select Point picker),
        ``bounding`` (By Bounding Objects: Object combo with Existing Curve /
        Project Point / Line by 2 Points / Point and Vector / By Plane, Select
        Object, Specify Intersection, List), ``footer`` (OK / Apply / Cancel)
        and ``title_bar`` (Undo / Help / Close).  ``set_mode`` chooses one of
        the five top modes and ``toggle_show_shortcuts`` switches the selector
        between the text combo and the five icon shortcut buttons.  See
        ``docs/nx-divide-curve-dialog.md``.
        """
        from .divide_curve import DivideCurveDialog

        return DivideCurveDialog.open(self, timeout=timeout)

    def open_clearance_set(self, *, timeout: float = 20.0):
        """Return the NX 2606 **Clearance Set** dialog (interference check).

        The command is ``Perform Analysis`` (Analysis > Assembly Clearance >
        Perform Analysis, also through Ctrl+Space search).  It opens the
        docked Clearance Set dialog together with the floating Clearance
        Browser window.  The returned
        :class:`nxoperator.clearance.ClearanceSetDialog` exposes the dialog
        as objects: ``clearance_between`` (Components / Bodies),
        ``collections`` (One / Two), ``collection_one`` / ``collection_two``
        (All Objects / All Visible Objects / Selected Objects / All But
        Selected Objects), ``exceptions`` (Exclude Pairs Within Selected
        Subassemblies, ``unit_subassemblies``, Exclude Pairs Within Same
        Subassembly, ``pair_to`` Exclude / Include, ``pair_objects``,
        ``pair_text``, Add New Pairs, List), ``zones`` (Default Clearance
        Zone, Specify Zone Between Pairs / Around Objects, Name, Distance,
        Select Objects, Add New Clearance Zone, List, Report Effective Zones
        Between Pairs, Report Zones Around Objects), ``settings``
        (Interference Geometry: Save Interference Geometry / Layer /
        Interference Color; Calculate Using Lightweight / Exact if Loaded /
        Exact; Calculate Penetration Depth; Perform Analysis on OK) and
        ``footer`` (OK / Apply / Cancel).  ``set_name`` / ``name`` edit the
        Clearance Set Name.  See ``docs/nx-clearance-analysis-dialog.md``.
        """
        from .clearance import ClearanceSetDialog

        return ClearanceSetDialog.open(self, timeout=timeout)

    def open_clearance_browser(self, *, timeout: float = 15.0):
        """Return the NX 2606 **Clearance Browser** window and its actions.

        The returned :class:`nxoperator.clearance.ClearanceBrowser` exposes
        the results tree (``rows()`` / ``exclusions()`` with Selected
        Component / Interfering Component / Type), row selection, the row
        context menu (``study``, ``redraw``, ``reanalyze``,
        ``do_solid_check``, ``create_interference_geometry``,
        ``calculate_penetration_depth``, ``ignore``, ``set_status`` /
        ``set_resolved`` / ``set_irrelevant`` / ``set_pending`` /
        ``set_undetermined``, ``hide_left``, ``wireframe_left``,
        ``flip_shading``) and the Clearance Set root context menu
        (``perform_analysis``, ``edit_clearance_set``, New... / Copy... /
        Delete..., ``summary``, ``report``, ``save_report_to``,
        ``save_bookmark_to``, ``study_clearance_violations``,
        ``redraw_studied_nodes``, ``reset_all_nodes``,
        ``store_component_visibility``, ``restore_component_visibility``,
        ``batch``, ``export_to_browser``, ``export_to_spreadsheet``,
        ``clear_results``).  See ``docs/nx-clearance-analysis-dialog.md``.
        """
        from .clearance import ClearanceBrowser

        return ClearanceBrowser.open(self, timeout=timeout)

    def open_clearance_analysis(self, *, timeout: float = 20.0):
        """Perform Analysis through the Clearance Browser root menu.

        Returns the open :class:`nxoperator.clearance.ClearanceBrowser`.
        """
        from .clearance import ClearanceBrowser

        browser = ClearanceBrowser.open(self, timeout=timeout)
        browser.perform_analysis()
        return browser

    def open_move_component(self, *, timeout: float = 30.0):
        """Return the NX 2606 **Move Component** dialog (Assemblies).

        The returned :class:`nxoperator.move_component.MoveComponentDialog`
        wraps the whole command as objects: ``component`` (``Select
        Component (n)`` picker: ``select_at`` / ``count`` / ``clear``),
        ``transform`` (Motion dropdown with the ten modes Distance, Angle,
        Point to Point, Rotate by Three Points, Align Axis to Vector, CSYS
        to CSYS, Dynamic, By Constraints, Delta XYZ and Projected Distance,
        the ``Specify Orientation`` icon, ``Move Handles Only``, ``Reference``,
        ``Reverse Direction``, the dynamic vector / point / CSYS rows with
        their standard dialogs, numeric ``Distance`` / ``Angle`` / ``XC`` /
        ``YC`` / ``ZC`` values and the 12-icon ``constraints`` gallery),
        ``copy`` (Mode No Copy / Copy / Manual Copy, Components to Copy,
        Selection After Copy, Intermediate Copies / Total Number of Copies,
        Create Copy and Repeat Transformation), ``settings`` (Move Selected
        Components Only, Animation Steps), ``manipulator`` (Dynamic X/Y/Z
        HUD, ``enter``, ``drag``, Snap Options), ``footer`` (OK / Apply /
        Cancel), ``cancel_and_confirm(keep=...)`` for the unapplied-changes
        confirmation and ``dialog_options`` (title-bar gear menu).
        See ``docs/nx-move-component-dialog.md``.
        """
        from .move_component import MoveComponentDialog

        return MoveComponentDialog.open(self, timeout=timeout)

    def open_pull_face(self, *, timeout: float = 25.0):
        """Return the open NX Pull Face dialog, opening the command if needed.

        The returned :class:`nxoperator.pull_face.PullFaceDialog` exposes the
        synchronous-modelling dialog as objects: ``face`` (the ``Select Face
        (n)`` row plus its viewport ``Region Boundary Faces`` rule HUD, rule
        menu, ``...`` Options window with Chain Between / Tangent Angle and
        scene-bar menu), ``transform`` (the four Motion modes Distance /
        Distance between Points / Radial Distance / Point to Point plus the
        ``Show Shortcuts`` icon row, the dynamic ``Specify Vector`` / point
        rows with their Vector / Point dialogs and vector palette, the
        ``Distance`` value, the vector reverse icon and ``Reverse Direction``),
        ``preview``, ``footer`` (Show Result / OK / Apply / Cancel) and
        ``dialog_options`` (the title-bar gear menu, favorites, Collapse
        Dialog, Reset, Help).  The command is reached through the Ctrl+Space
        search result ``Pull Face``.  See ``docs/nx-pull-face-dialog.md``.
        """
        from .pull_face import PullFaceDialog

        return PullFaceDialog.open(self, timeout=timeout)

    def open_draft_analysis(self, *, timeout: float = 25.0):
        """Return the open NX Draft Analysis dialog, opening it if needed.

        The returned :class:`nxoperator.draft_analysis.DraftAnalysisDialog`
        exposes the dialog as objects: ``target`` (Select Face or Facet Body),
        ``normals`` (Reverse All / Select Target to Reverse),
        ``draw_direction`` (Vector / Orientation, the Specify Vector row and
        its Vector dialog, Specify Orientation, Show Parting Line),
        ``positive`` and ``negative`` (Limit Angle, Couple Limits, Show
        Isocline, Translucency, color swatches), ``output`` (Analysis Object /
        Isoclines / Both, Create Datum CSYS, value label location),
        ``settings`` (Display Resolution), ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (gear menu, Reset, Help, Close).  See
        ``docs/nx-draft-analysis-dialog.md``.
        """
        from .draft_analysis import DraftAnalysisDialog

        return DraftAnalysisDialog.open(self, timeout=timeout)

    def open_reflection_analysis(self, *, timeout: float = 25.0):
        """Return the open NX Reflection Analysis dialog, opening it if needed.

        The returned
        :class:`nxoperator.reflection_analysis.ReflectionAnalysisDialog`
        exposes the Analysis ribbon command as objects: ``type`` (Line Images
        / Scene Images / Image From File and the Show Shortcuts toggle),
        ``target`` (Select Face or Facet Body), ``image`` (the Black Lines /
        Black and White Lines / Colored Lines patterns, Number of Lines,
        Line Orientation, Line Thickness, the 12 Scene Image thumbnails and
        Select Image File), ``image_orientation`` (Move Horizontal / Move
        Vertical / Rotate and the slider), ``face_normals`` (Reverse Face
        Normal, Specify Interior Position, Restore All Face Normals),
        ``settings`` (Face Reflectivity, Image Size, Display Resolution,
        Show Facet Edges), ``footer`` (OK / Apply / Cancel) and
        ``dialog_options`` (the title-bar gear menu: Reflection Analysis
        (Less)/(More), Hide/Show Collapsed Groups, Save Favorite, Save
        Favorite As..., Collapse Dialog, Reset, Help).  See
        ``docs/nx-reflection-analysis-dialog.md``.
        """
        from .reflection_analysis import ReflectionAnalysisDialog

        return ReflectionAnalysisDialog.open(self, timeout=timeout)

    def open_project_curve(self, *, timeout: float = 30.0):
        """Return the open NX Project Curve dialog, opening it if needed.

        The returned :class:`nxoperator.project_curve.ProjectCurveDialog`
        exposes the Curve ribbon command as objects: ``curve`` (Select Curve
        or Point), ``target`` (Select Object / face or plane), ``specify_plane``
        (the plane-picking row), ``direction`` (Along Face Normal / Toward
        Point / Toward Line / Along Vector / Angle to Vector), ``vector``
        (Specify Vector and its Vector dialog), ``projection_option`` (None /
        Project Both Sides / Equal Arc Length), ``project_nearest``,
        ``select_line``, ``angle``, ``create_bridge``, ``max_gap_size``,
        ``associative``, ``input_curves`` (Keep / Hide / Delete / Replace),
        ``advanced_curve_fit`` with ``acf_method`` / ``degree`` / ``segments``,
        ``join_curves`` (No / Cubic / General / Quintic), ``tolerance``,
        ``align_curve_shape``, ``footer`` (Preview / Show Result / OK / Apply /
        Cancel), ``dialog_options`` (the title-bar gear menu), ``hud`` (the
        curve and face rule dropdowns and the ``...`` Snap Options popup) and
        the ``groups`` dictionary of collapsible sections.  See
        ``docs/nx-project-curve-dialog.md``.
        """
        from .project_curve import ProjectCurveDialog

        return ProjectCurveDialog.open(self, timeout=timeout)

    def open_trim_curve(self, *, timeout: float = 30.0):
        """Return the open NX Trim Curve dialog, opening it if needed.

        The returned :class:`nxoperator.trim_curve.TrimCurveDialog` wraps
        the Curve ribbon command as objects: ``curve`` (Select Curve and its
        HUD rules), ``object_type`` (Selected Object / Plane), ``bounding``
        (Select Object), ``specify_plane``, ``add_new_set``, ``list``
        (bounding-set rows with ``remove``), ``operation`` (Trim / Divide),
        ``direction`` (Shortest 3D Distance / Along Direction), ``vector``
        (Specify Vector with its quick menu and Vector dialog),
        ``reverse_direction``, ``regions`` / ``divide_locations``, ``keep``
        / ``discard``, ``settings`` (Associative, Input Curves, Make Input
        Curves Dashed, Curve Extension, Trim Bounding Curves, Extended
        Intersection Calculation, Single Selection), ``footer`` (OK / Apply
        / Cancel), ``dialog_options`` (gear menu) and ``hud``.  The
        collapsible groups are in ``groups``.  See
        ``docs/nx-trim-curve-dialog.md``.
        """
        from .trim_curve import TrimCurveDialog

        return TrimCurveDialog.open(self, timeout=timeout)

    def open_extract_geometry(self, *, timeout: float = 25.0):
        """Return the open NX Extract Geometry dialog, opening it if needed.

        The returned :class:`nxoperator.extract_geometry.ExtractGeometryDialog`
        exposes the dialog as objects: ``type`` (Composite Curve / Point /
        Datum / Sketch / Face / Region of Faces / Body / Mirror Body, the
        Show Shortcuts toggle and its quick-pick icons), ``face`` (Face Option
        and Select Face), ``region`` (Seed Face, Boundary Faces, Region
        Options), ``curve`` (Select Curve, Specify Origin Curve and the curve
        rule HUD), ``point`` / ``datum`` / ``sketch`` / ``body`` / ``mirror``
        (their Select rows, Mirror Plane and Show Result), ``settings`` (all
        shared check boxes and dropdowns such as Surface Type, Input Curves,
        Join Curves, Distance Tolerance and CSYS Display Scale), ``footer``
        (OK / Apply / Cancel) and ``dialog_options`` (gear menu, Save
        Favorite (As), Collapse Dialog, Reset, Help and Close).  The command
        is reached through the Ctrl+Space search result ``Extract Geometry``.
        See ``docs/nx-extract-geometry-dialog.md``.
        """
        from .extract_geometry import ExtractGeometryDialog

        return ExtractGeometryDialog.open(self, timeout=timeout)

    def open_new_parent_assembly(self, *, settle: float = 1.5, timeout: float = 25.0):
        """Click Assemblies > Base > New Parent Assembly and wrap the result.

        Unlike the dialog commands this NX 2606 command has no dialog: one
        click creates a new parent assembly part (``assembly1.prt``), adds the
        displayed part to it as a component on its original layer, and makes
        the parent the displayed part.  The returned
        :class:`nxoperator.assembly.NewParentAssembly` object records the part
        tabs before and after the command and the NX status-bar sentence:

        * ``previous`` / ``tabs`` - open ``*.prt`` tabs before and after;
        * ``created`` - the new ``assembly<N>.prt`` tab;
        * ``status`` - ``Displayed part successfully added on original layer``;
        * ``result`` - the same fields as a :class:`NewParentAssemblyResult`;
        * ``run()`` / ``invoke()`` - perform the command again;
        * ``tabs()`` / ``status()`` - read the current window.

        The helper first ticks **Assemblies** in the title-bar application
        dropdown when the ribbon tab is not enabled, then activates the
        Assemblies tab and falls back to the Ctrl+Space command search.  The
        new parent is unsaved until the ordinary Save command is used.  Invoke
        it again to stack another parent (``assembly2.prt`` wrapping
        ``assembly1.prt``).  See ``docs/nx-new-parent-assembly.md``.
        """
        from .assembly import NewParentAssembly

        return NewParentAssembly.open(self, settle=settle, timeout=timeout)

    def open_add_component_dialog(self, *, timeout: float = 30.0,
                                  use_search: bool = True):
        """Open Assemblies > Base > Add Component and return its panel object.

        The returned :class:`nxoperator.add_component.AddComponentPanel`
        exposes every control as an object:

        * ``select_part_row`` (``Select Part (n)``), ``loaded_parts``
          (``rows()`` / ``row()`` / ``expand()``), ``search``,
          ``view_style`` (List / Tile / Medium / Small / Extra Small /
          Show Shortcuts), ``open``, ``keep_selected``, ``count``;
        * ``component_anchor`` (Absolute only), ``assembly_location``
          (Snap / Absolute - Work Part / Absolute - Displayed Part / WCS),
          ``select_object``, ``cycle`` (four Cycle Orientation buttons);
        * ``specify_orientation``, ``move_handles_only``;
        * ``settings``, ``interaction_options``, ``scatter_components``,
          ``preview``, ``preview_window``, ``component_name``,
          ``reference_set`` (Model / Entire Part / Empty), ``layer_option``
          (Original / Work / As Specified);
        * ``footer.ok()`` / ``apply()`` / ``cancel()`` - OK and Apply answer
          the first-component ``Create Fix Constraint`` prompt (``Yes`` by
          default, pass ``answer_fix=False`` for ``No``);
        * ``dialog_options`` (the title-bar gear menu).

        The Assemblies application is enabled automatically when needed; the
        ribbon button is clicked first and the Ctrl+Space command search is the
        fallback.  See ``docs/nx-add-component-dialog.md``.
        """
        from .add_component import AddComponentPanel

        return AddComponentPanel.open(self, timeout=timeout,
                                      use_search=use_search)

    def open_assembly_distance(self, *, timeout: float = 30.0):
        """Open Assemblies > Position > Distance and return its dialog object.

        The returned
        :class:`nxoperator.assembly_constraint.AssemblyDistanceDialog`
        exposes every control as an object:

        * ``motion`` (``Select Motion Object (n)``), ``stationary``
          (``Select Stationary Object (n)``), ``prefer_center_axis``
          (``Prefer Center/Axis Over Object``, checked by default);
        * ``reverse_direction`` (single-direction references) and
          ``cycle_solution`` (two parallel planar references);
        * ``distance``, ``upper_limit_check`` / ``upper_limit`` and
          ``lower_limit_check`` / ``lower_limit``;
        * ``footer.ok()`` / ``apply()`` / ``cancel()`` and
          ``dialog_options`` (title-bar gear menu).

        The Assemblies application is enabled automatically when needed; the
        Position-group icon is clicked first and the Ctrl+Space command search
        is the fallback.  See ``docs/nx-assembly-distance-dialog.md``.
        """
        from .assembly_constraint import AssemblyDistanceDialog

        return AssemblyDistanceDialog.open(self, timeout=timeout)

    def open_new_component(self, *, timeout: float = 30.0,
                           use_search: bool = True):
        """Open Assemblies > Base > New Component and return its panel object.

        The returned :class:`nxoperator.new_component.NewComponentDialog`
        exposes every control as an object:

        * ``select_object`` (``Select Object (n)`` viewport picker),
          ``add_defining_objects`` (checked by default), the
          ``object_group`` fold;
        * ``component_name`` (``MODEL1``), ``reference_set`` (Model / Entire
          Part / Other plus the conditional ``reference_set_name``),
          ``layer_option`` (Original / Work / As Specified plus the
          conditional ``layer``), ``component_origin`` (WCS / Absolute / New
          CSYS plus the conditional ``specify_csys`` row) and
          ``delete_original_objects`` (checked by default), the
          ``component_properties`` fold;
        * ``footer.ok()`` / ``footer.cancel()`` - OK creates the component
          but keeps the panel open; there is no Apply button;
        * ``dialog_options`` (the title-bar gear menu).

        After a new component exists, saving the assembly opens the
        :class:`nxoperator.new_component.NamePartsDialog`
        (``NamePartsDialog.current(op)``) where the new part file name and
        folder can be edited.  The Assemblies application is enabled
        automatically when needed; the ribbon button is clicked first and the
        Ctrl+Space command search is the fallback.  See
        ``docs/nx-new-component.md``.
        """
        from .new_component import NewComponentDialog

        return NewComponentDialog.open(self, timeout=timeout,
                                       use_search=use_search)

    # ------------------------------------------------------------- drafting UI
    #
    # NX 2606 engineering drawing (Drafting) objects.  See
    # ``docs/nx-drafting.md``: "Sheet" is the Create Drawing dialog, the Part
    # Navigator holds the Drawing tree and the Home tab is exposed as groups of
    # command names plus the command dialogs.

    def open_new_sheet(self, *, timeout: float = 20.0):
        """Open the Drafting **New Sheet** command and return its dialog.

        Switching to Drafting on a part without a drawing already opens the
        ``Sheet`` dialog; ``open_new_sheet`` uses the Home > Sheet > New Sheet
        command instead (the same dialog).  The returned
        :class:`nxoperator.drafting.SheetDialog` wraps Size mode, Size, Scale,
        Use Template, Name (Sheets in Drawing, Drawing Sheet Name, Sheet
        Number, Revision), Settings (Units, Projection, Always Start View
        Creation, View Creation Wizard / Base View Command) and OK / Apply /
        Cancel.
        """
        from .drafting import open_new_sheet

        return open_new_sheet(self, timeout=timeout)

    def open_edit_sheet(self, *, timeout: float = 20.0):
        """Open the Drafting **Edit Sheet** command for the current sheet."""
        from .drafting import open_edit_sheet

        return open_edit_sheet(self, timeout=timeout)

    def open_sheet_dialog(self, *, timeout: float = 20.0):
        """Return the already-open ``Sheet`` dialog (opened by Drafting entry)."""
        from .drafting import open_sheet_dialog

        return open_sheet_dialog(self, timeout=timeout)

    def drawing_navigator(self):
        """Open and return the Drafting Part Navigator / Drawing tree object.

        The :class:`nxoperator.drafting.DrawingNavigator` exposes ``rows()``,
        ``sheets()``, ``views()``, ``select(name)``, ``context_menu(name)``
        and ``context_action(row, action)``.  The recorded tree is
        ``Drawing`` -> ``Sheet "Sheet 1" (Work)`` -> ``Imported "Top@1"`` /
        ``Out of Date`` and ``Model History``.
        """
        from .drafting import drawing_navigator

        return drawing_navigator(self)

    def open_assembly_navigator(self):
        """Open and return the **Assembly Navigator** tree object.

        The :class:`nxoperator.assembly_navigator.AssemblyNavigator` exposes
        ``rows()``, the parsed row groups (``sections_row()``, ``root_row()``,
        ``constraints_folder_row()``, ``components()``, ``constraints()``),
        ``select(name)``, ``expand(name)`` / ``collapse(name)``,
        ``context_menu(name)`` / ``context_action(name, action)``, the
        blank-area ``options_menu()`` and ``columns()`` catalogs, the row
        visibility checkbox (``toggle_visibility(name)``), ``rename()``,
        ``preview()`` / ``dependencies()`` and the ``Component Properties``
        window (``properties(name)``).
        """
        from .assembly_navigator import AssemblyNavigator

        return AssemblyNavigator(self).open()

    def assemblies_tab(self):
        """Return the **Assemblies** ribbon tab object.

        The :class:`nxoperator.assembly_navigator.AssembliesTab` records the
        group and command inventory (``GROUPS`` / ``commands()``), the five
        ``More`` dropdowns (``more_menu(group)``), the Joints and Couplers
        gallery (``gallery()``) and helpers to activate the application/tab
        and to open or close a command dialog.
        """
        from .assembly_navigator import AssembliesTab

        return AssembliesTab(self)

    def part_navigator(self):
        """Open and return the **Part Navigator** object.

        :class:`nxoperator.part_navigator.PartNavigator` wraps the NX 2606
        left-docked Part Navigator tree: its top nodes (``History Modeling
        Mode`` / ``Model Views`` / ``Cameras`` / ``Model History``) and feature
        rows, ``select()`` / ``add_select()``, ``expand()`` / ``collapse()``,
        the row visibility check box (``toggle_visibility()``), the feature
        context menu and its ``Filter`` / ``Reorder Before`` / ``Reorder After``
        submenus, the navigator (blank-area) menu (``menu_items()``,
        ``menu_action()``, ``menu_submenu()``), the ``Columns`` column manager
        (``columns()``, ``toggle_column()``), ``Use Filter`` / ``Remove Top
        Nodes`` / ``Filter Settings...``, and the row actions (``edit()`` by
        double-click, ``suppress()`` / ``unsuppress()``, ``make_current()``,
        ``make_last_current()``, ``rename()``, ``information()``,
        ``show_dimensions()``, ``select_whole_branch()``, ``edit_with_rollback()``,
        ``extract_body_here()``, ``assign_feature_color()``, ``add_to_group()``,
        ``copy()`` / ``delete()`` / ``browse()`` / ``replace()``).

        The footer panels are exposed too: ``search_panel()`` (input,
        autocomplete list, previous / next match, clear), ``open_dependencies()``
        / ``dependency_rows()``, ``open_details()`` / ``details_rows()`` and
        ``open_preview()`` / ``preview_text()``.  ``properties()`` opens the
        ``Part Navigator Properties`` window (returned as
        :class:`nxoperator.part_navigator.PartNavigatorPropertiesDialog`) and
        ``filter_settings()`` opens the ``Filters`` window
        (:class:`nxoperator.part_navigator.FiltersDialog`).  ``maximize()`` /
        ``restore()`` / ``close()`` control the docked panel itself.  The
        menu catalogs are the module constants ``PART_NAVIGATOR_MENU``,
        ``PART_NAVIGATOR_FEATURE_MENU``, ``PART_NAVIGATOR_COLUMNS``,
        ``PART_NAVIGATOR_USE_FILTER``, ``PART_NAVIGATOR_FEATURE_FILTER_MENU``
        and ``PART_NAVIGATOR_REMOVE_TOP_NODES``.
        """
        from .part_navigator import PartNavigator

        return PartNavigator(self).open()

    def open_file_menu(self):
        """Return the **File** tab menu object (``nxoperator.files_pmi.FileMenu``).

        The menu wraps the NX 2606 File tab: ``items()`` (New... / Open... /
        Close / Save / Preferences / Print... / Plot... / Share / Import /
        Export / Utilities / Execute / Properties / Help / Exit), the
        ``Save``, ``Close`` and ``Preferences`` submenus, and the New / Open /
        Properties dialogs (``open_new()``, ``open_open()``,
        ``open_properties()``).
        """
        from .files_pmi import FileMenu

        return FileMenu(self)

    def open_new_dialog(self):
        """``File > New...``: the New dialog (Model / Assembly / Drawing templates)."""
        return self.open_file_menu().open_new()

    def open_file_dialog(self):
        """``File > Open...``: the Open dialog (``Part Files (*.prt)`` + Options...)."""
        return self.open_file_menu().open_open()

    def open_part_properties(self):
        """``File > Properties``: the Displayed Part Properties window."""
        return self.open_file_menu().open_properties()

    def open_mbd_navigator(self):
        """Open and return the left-docked **MBD Navigator** object.

        :class:`nxoperator.files_pmi.MbdNavigator` exposes the tree rows
        (``Model Views`` / ``Standard`` / the standard views / ``PMI`` /
        ``Section Views``), ``expand()`` / ``collapse()``, ``context_menu()``,
        ``add_view()``, ``activate_view()``, ``hide_pmi()`` and
        ``pmi_visible()``.
        """
        from .files_pmi import MbdNavigator

        return MbdNavigator(self).open()

    def drafting_home(self):
        """Return the Drafting Home tab description/command object."""
        from .drafting import drafting_home

        return drafting_home(self)

    def open_base_view(self, *, timeout: float = 25.0):
        """Open the Drafting **Base View** dialog.

        The returned :class:`nxoperator.drafting.BaseViewDialog` wraps Model
        View to Use, Scale, Infer View Scale, Part, Settings (Non-Sectioned),
        the Orient View Tool and the ``place_at(x, y)`` placement click.
        """
        from .drafting import open_base_view

        return open_base_view(self, timeout=timeout)

    def open_projected_view(self, *, timeout: float = 25.0):
        """Open the Drafting **Projected View** dialog (chained after Base View)."""
        from .drafting import open_projected_view

        return open_projected_view(self, timeout=timeout)

    def open_update_views(self, *, timeout: float = 25.0):
        """Open the Drafting **Update Views** dialog."""
        from .drafting import open_update_views

        return open_update_views(self, timeout=timeout)

    def open_view_boundary(self, *, timeout: float = 25.0):
        """Open the Drafting **View Boundary** dialog (Update Views menu)."""
        from .drafting import open_view_boundary

        return open_view_boundary(self, timeout=timeout)

    def open_secondary_geometry(self, *, timeout: float = 25.0):
        """Open the Drafting **Secondary Geometry in View** dialog."""
        from .drafting import open_secondary_geometry

        return open_secondary_geometry(self, timeout=timeout)

    def open_drafting_command(self, name: str, *, timeout: float = 25.0):
        """Invoke any Drafting Home command by its menu name and wrap its dialog.

        Returns a :class:`nxoperator.drafting.DraftingCommandDialog` when the
        command opens a docked dialog, otherwise ``None``.  Dimensions and
        annotations can also be opened through ``find_window`` workers.
        """
        from .drafting import open_drafting_command

        return open_drafting_command(self, name, timeout=timeout)

    def exit_without_saving(self, *, timeout: float = 12.0) -> None:
        """Alt+F4 and answer the modified-file prompt with ``No - Exit``.

        In the sketch environment NX first shows an ``Exit`` dialog with
        ``Yes`` / ``No - Exit`` / ``Cancel``; the No - Exit button sits at
        +212,+155 of that dialog on this machine.
        """
        self.focus()
        self.chord("alt+f4")
        deadline = time.time() + 6.0
        exit_window = None
        while time.time() < deadline:
            exit_window = next((w for w in windows() if w.title == "Exit" and w.process == "ugraf.exe"), None)
            if exit_window is not None:
                break
            time.sleep(0.3)
        if exit_window is not None:
            exit_window.focus()
            self.wait(0.2)
            try:
                no_exit = self.find_ocr_line("No - Exit", window=exit_window, timeout=1.5)
                self.click(*no_exit.center)
            except LookupError:
                # The No button is the middle button on the bottom row of the
                # 469x150 NX 2606 Exit dialog; this fallback keeps the helper
                # usable when OCR is unavailable.
                self.click(
                    exit_window.rect.x + int(exit_window.rect.width * 0.5),
                    exit_window.rect.y + int(exit_window.rect.height * 0.8),
                )
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe" for w in windows()):
                return
            time.sleep(0.4)
        if exit_window is not None and any(w.process == "ugraf.exe" for w in windows()):
            raise RuntimeError("exit_without_saving: NX is still running after No - Exit")

    # ------------------------------------------------------------------- recorder
    def pick_component(self, label: str, *,
                       window: Window | str | None = None):
        """Return the NX 2606 pick component of a ``Select ... (n)`` row.

        The pick component is the shared selection widget of every NX command
        dialog: the row that shows the picked count, the orange active state,
        the viewport selection HUD and its rule combo.  ``label`` is the row
        prompt without the count, e.g. ``"Select Curve"`` or ``"Select Body"``.
        ``window`` is the command dialog to read the row from; when omitted the
        whole screen is searched.  See :mod:`nxoperator.pick`.
        """
        from .pick import PickComponent

        target = window
        if isinstance(target, str):
            target = self.find_window(target, exact=True, timeout=2.0)
        return PickComponent(self, label, window=target)

    def pick_rows(self, *, window: Window | str | None = None) -> list[dict]:
        """List the visible ``Select ... (n)`` rows of a dialog or the screen."""
        from .pick import PICK_ROW_PATTERN, pick_count

        target = window
        if isinstance(target, str):
            target = self.find_window(target, exact=True, timeout=2.0)
        lines = self.ocr(window=target) if target is not None else self.ocr(full_screen=True)
        rows: list[dict] = []
        for line in lines:
            if PICK_ROW_PATTERN.search(line.text):
                rows.append({
                    "text": line.text.strip(),
                    "count": max(0, pick_count(line.text)),
                    "x": line.x,
                    "y": line.y,
                    "width": line.width,
                    "height": line.height,
                })
        rows.sort(key=lambda item: (item["y"], item["x"]))
        return rows

    def record(self, label: str, note: str = "", *, slug: str | None = None,
               full_screen: bool = True, region: ScreenRect | tuple[int, int, int, int] | None = None,
               wait: float = 0.0) -> Shot:
        """Capture the current screen and append a step to the timeline."""
        if wait:
            time.sleep(wait)
        self._step += 1
        if self.record_dir is not None:
            name = slug or _slug(label)
            image_path = self.record_dir / f"{self._step:02d}-{name}.png"
        else:
            image_path = None
        shot = self.screenshot(image_path, region=region, full_screen=full_screen)
        if self.timeline_path is not None:
            try:
                title = self.target.title
            except Exception:
                title = ""
            self.timeline.steps.append({
                "n": self._step,
                "label": label,
                "note": note,
                "image": image_path.name if image_path is not None else None,
                "window": title,
                "taken_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            })
            self.save_timeline()
        self._action_log.clear()
        return shot

    def save_timeline(self) -> None:
        if self.timeline_path is None:
            return
        self.timeline_path.parent.mkdir(parents=True, exist_ok=True)
        self.timeline_path.write_text(json.dumps(self.timeline.to_dict(), ensure_ascii=False, indent=2),
                                      encoding="utf-8")


def render_markdown(timeline_path: str | Path, output_path: str | Path,
                    *, title: str | None = None) -> Path:
    """Turn a recorded timeline into a Markdown document with its screenshots."""
    timeline_path = Path(timeline_path)
    data = json.loads(timeline_path.read_text(encoding="utf-8"))
    base = timeline_path.parent
    document = [f"# {title or data.get('title') or 'UI operation record'}", ""]
    if data.get("started"):
        document += [f"Recorded: {data['started']}", ""]
    for step in data.get("steps", []):
        document.append(f"## {step['n']}. {step['label']}")
        document.append("")
        if step.get("note"):
            document += [step["note"], ""]
        image = step.get("image")
        if image:
            relative = Path(image)
            document += [f"![{step['label']}]({relative.as_posix()})", ""]
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(document).rstrip() + "\n", encoding="utf-8")
    return output
