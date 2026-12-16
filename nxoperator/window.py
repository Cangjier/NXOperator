"""Window discovery and focus, using only Win32."""

from __future__ import annotations

import ctypes
import os
import time
from ctypes import wintypes
from dataclasses import dataclass

from ._win32 import (
    GA_ROOT,
    GW_OWNER,
    LRESULT,
    PROCESS_QUERY_LIMITED_INFORMATION,
    RECT,
    POINT,
    SW_RESTORE,
    WNDENUMPROC,
    ScreenRect,
    enable_dpi_awareness,
    kernel32,
    user32,
)

enable_dpi_awareness()

kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                                wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL


def _text(hwnd: int, getter) -> str:
    buffer = ctypes.create_unicode_buffer(1024)
    getter(hwnd, buffer, len(buffer))
    return buffer.value


def _process_name(pid: int) -> str:
    if pid <= 0:
        return ""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return os.path.basename(buffer.value)
        return ""
    finally:
        kernel32.CloseHandle(handle)


def _window_pid(hwnd: int) -> int:
    pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return int(pid.value)


def window_rect(hwnd: int) -> ScreenRect:
    rect = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return ScreenRect(int(rect.left), int(rect.top),
                      int(rect.right - rect.left), int(rect.bottom - rect.top))


def client_rect(hwnd: int) -> ScreenRect:
    rect = RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    origin = POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    return ScreenRect(int(origin.x), int(origin.y),
                      int(rect.right - rect.left), int(rect.bottom - rect.top))


@dataclass
class Window:
    handle: int
    title: str
    class_name: str
    pid: int
    process: str
    rect: ScreenRect
    client: ScreenRect
    visible: bool
    minimized: bool
    owner: int | None = None

    @property
    def center(self) -> tuple[int, int]:
        return (self.rect.x + self.rect.width // 2, self.rect.y + self.rect.height // 2)

    @property
    def foreground(self) -> bool:
        return int(user32.GetForegroundWindow() or 0) == self.handle

    def focus(self, settle: float = 0.25) -> bool:
        return focus_window(self.handle, settle=settle)

    def __repr__(self) -> str:
        return (f"Window(0x{self.handle:X}, {self.title!r}, {self.process}, "
                f"{self.rect.x},{self.rect.y},{self.rect.width}x{self.rect.height})")


def focus_window(hwnd: int, settle: float = 0.25) -> bool:
    """Bring a window to the foreground and verify it really is there."""
    if not user32.IsWindow(hwnd):
        raise LookupError(f"window 0x{hwnd:X} no longer exists")
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    current_thread = kernel32.GetCurrentThreadId()
    foreground = int(user32.GetForegroundWindow() or 0)
    foreground_thread = user32.GetWindowThreadProcessId(foreground, None) if foreground else 0
    attached = False
    if foreground_thread and foreground_thread != current_thread:
        attached = bool(user32.AttachThreadInput(current_thread, foreground_thread, True))
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetFocus(hwnd)
    finally:
        if attached:
            user32.AttachThreadInput(current_thread, foreground_thread, False)
    deadline = time.time() + max(settle, 0.05)
    while time.time() < deadline:
        if int(user32.GetForegroundWindow() or 0) == hwnd:
            return True
        time.sleep(0.03)
    return int(user32.GetForegroundWindow() or 0) == hwnd


def windows(include_hidden: bool = False) -> list[Window]:
    handles: list[int] = []

    @WNDENUMPROC
    def enum_proc(hwnd, _lparam):
        handles.append(int(hwnd))
        return True

    user32.EnumWindows(enum_proc, 0)
    result: list[Window] = []
    for hwnd in handles:
        visible = bool(user32.IsWindowVisible(hwnd))
        if not visible and not include_hidden:
            continue
        rect = window_rect(hwnd)
        if rect.width <= 0 or rect.height <= 0:
            continue
        pid = _window_pid(hwnd)
        owner = int(user32.GetWindow(hwnd, GW_OWNER) or 0) or None
        result.append(Window(
            handle=hwnd,
            title=_text(hwnd, user32.GetWindowTextW),
            class_name=_text(hwnd, user32.GetClassNameW),
            pid=pid,
            process=_process_name(pid),
            rect=rect,
            client=client_rect(hwnd),
            visible=visible,
            minimized=bool(user32.IsIconic(hwnd)),
            owner=owner,
        ))
    return result


def find_window(
    title: str | None = None,
    *,
    exact: bool = False,
    class_name: str | None = None,
    process: str | None = None,
    handle: int | None = None,
    visible: bool = True,
    min_width: int = 0,
    timeout: float = 0.0,
) -> Window:
    """Find one window. With ``timeout`` it polls until the window appears."""
    deadline = time.time() + timeout
    while True:
        for window in windows(include_hidden=not visible):
            if not visible and not window.visible:
                pass
            if handle is not None and window.handle != handle:
                continue
            if title is not None:
                if exact and window.title != title:
                    continue
                if not exact and title.lower() not in window.title.lower():
                    continue
            if class_name is not None and window.class_name != class_name:
                continue
            if process is not None and window.process.lower() != process.lower():
                continue
            if window.rect.width < min_width:
                continue
            return window
        if time.time() >= deadline:
            break
        time.sleep(0.12)
    raise LookupError("no window matched: " + ", ".join(
        part for part in [
            f"title={title!r}" if title is not None else "",
            f"class={class_name!r}" if class_name is not None else "",
            f"process={process!r}" if process is not None else "",
            f"handle=0x{handle:X}" if handle is not None else "",
        ] if part
    ))


def wait_for_window(title: str, *, timeout: float = 10.0, exact: bool = False,
                    process: str | None = None) -> Window:
    return find_window(title, exact=exact, process=process, timeout=timeout)


def foreground_window() -> Window | None:
    hwnd = int(user32.GetForegroundWindow() or 0)
    if not hwnd:
        return None
    try:
        return find_window(handle=hwnd, visible=False)
    except LookupError:
        return None


def root_window_at(x: int, y: int) -> Window | None:
    hwnd = int(user32.WindowFromPoint(POINT(x, y)) or 0)
    if not hwnd:
        return None
    root = int(user32.GetAncestor(hwnd, GA_ROOT) or hwnd)
    try:
        return find_window(handle=root, visible=False)
    except LookupError:
        return root_window_at_fallback(root)


def root_window_at_fallback(root: int) -> Window | None:
    pid = _window_pid(root)
    rect = window_rect(root)
    return Window(root, _text(root, user32.GetWindowTextW), _text(root, user32.GetClassNameW),
                  pid, _process_name(pid), rect, client_rect(root),
                  bool(user32.IsWindowVisible(root)), bool(user32.IsIconic(root)))


def child_popups(parent: Window) -> list[Window]:
    """Visible top-level windows owned by the same process (dialogs, search popups)."""
    return [w for w in windows() if w.pid == parent.pid and w.handle != parent.handle]
