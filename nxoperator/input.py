"""Mouse and keyboard injection through SendInput / Win32."""

from __future__ import annotations

import ctypes
import time

from ._win32 import (
    CF_UNICODETEXT,
    GMEM_MOVEABLE,
    INPUT,
    INPUT_KEYBOARD,
    KEYBDINPUT,
    KEYEVENTF_EXTENDEDKEY,
    KEYEVENTF_KEYUP,
    KEYEVENTF_UNICODE,
    MOUSEEVENTF_LEFTDOWN,
    MOUSEEVENTF_LEFTUP,
    MOUSEEVENTF_MIDDLEDOWN,
    MOUSEEVENTF_MIDDLEUP,
    MOUSEEVENTF_RIGHTDOWN,
    MOUSEEVENTF_RIGHTUP,
    MOUSEEVENTF_WHEEL,
    POINT,
    ULONG_PTR,
    kernel32,
    user32,
)

KEY_ALIASES: dict[str, int] = {
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12,
    "win": 0x5B, "lwin": 0x5B, "rwin": 0x5C,
    "enter": 0x0D, "return": 0x0D, "esc": 0x1B, "escape": 0x1B,
    "tab": 0x09, "space": 0x20, "backspace": 0x08, "bksp": 0x08,
    "del": 0x2E, "delete": 0x2E, "insert": 0x2D, "ins": 0x2D,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "pgup": 0x21, "pgdn": 0x22, "up": 0x26, "down": 0x28,
    "left": 0x25, "right": 0x27, "capslock": 0x14, "numlock": 0x90,
    "printscreen": 0x2C, "pause": 0x13, "apps": 0x5D, "menu": 0x5D,
    "volumeup": 0xAF, "volumedown": 0xAE, "volumemute": 0xAD,
}
for _index in range(1, 25):
    KEY_ALIASES[f"f{_index}"] = 0x6F + _index

# Keys whose virtual-key code carries the extended-key flag.
_EXTENDED = {
    0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E,
    0x5B, 0x5C, 0x5D, 0x90, 0x2C, 0x13,
}

_MOUSE_BUTTONS = {
    "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
    "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
    "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
}


def _key_input(vk: int, up: bool, unicode_scan: int | None = None) -> INPUT:
    event = KEYBDINPUT()
    event.wVk = 0 if unicode_scan is not None else vk
    # Some applications (NX among them) route accelerator keys through the
    # scan code. Supply both; a VK-only synthetic event can be ignored.
    event.wScan = (unicode_scan if unicode_scan is not None
                   else int(user32.MapVirtualKeyW(vk, 0)) & 0xFF)
    flags = 0
    if unicode_scan is not None:
        flags |= KEYEVENTF_UNICODE
    elif vk in _EXTENDED:
        flags |= KEYEVENTF_EXTENDEDKEY
    if up:
        flags |= KEYEVENTF_KEYUP
    event.dwFlags = flags
    event.time = 0
    event.dwExtraInfo = 0
    item = INPUT()
    item.type = INPUT_KEYBOARD
    item.ki = event
    return item


def _send(item: INPUT) -> None:
    sent = user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT))
    if sent != 1:
        raise OSError("SendInput failed: " + ctypes.FormatError())


def _resolve_key(name: str) -> tuple[int, bool]:
    """Resolve a chord token to (virtual-key, needs_shift)."""
    key = name.strip().lower()
    if key in KEY_ALIASES:
        return KEY_ALIASES[key], False
    if len(name.strip()) == 1:
        char = name.strip()
        scan = user32.VkKeyScanW(char)
        if scan != -1:
            vk = scan & 0xFF
            shift = bool((scan >> 8) & 0x01)
            return vk, shift
        raise ValueError(f"no virtual key for character {char!r}")
    if key.startswith("vk(") and key.endswith(")"):
        return int(key[3:-1], 0), False
    raise ValueError(f"unknown key {name!r}")


def position() -> tuple[int, int]:
    point = POINT()
    if not user32.GetCursorPos(ctypes.byref(point)):
        raise OSError("GetCursorPos failed")
    return int(point.x), int(point.y)


def move_pointer(x: int, y: int, settle: float = 0.02) -> tuple[int, int]:
    user32.SetCursorPos(int(x), int(y))
    if settle:
        time.sleep(settle)
    return position()


def click(x: int, y: int, *, button: str = "left", count: int = 1,
          gap: float = 0.055, interval: float = 0.09) -> None:
    if button not in _MOUSE_BUTTONS:
        raise ValueError("button must be left, right or middle")
    down, up = _MOUSE_BUTTONS[button]
    move_pointer(x, y)
    for index in range(max(1, int(count))):
        user32.mouse_event(down, 0, 0, 0, 0)
        time.sleep(gap)
        user32.mouse_event(up, 0, 0, 0, 0)
        if index + 1 < count:
            time.sleep(interval)


def press(x: int, y: int, *, button: str = "left") -> None:
    """Press and hold a mouse button at (x, y) without releasing it."""
    if button not in _MOUSE_BUTTONS:
        raise ValueError("button must be left, right or middle")
    down, _up = _MOUSE_BUTTONS[button]
    move_pointer(x, y)
    user32.mouse_event(down, 0, 0, 0, 0)


def release(*, button: str = "left") -> None:
    """Release a mouse button pressed by :func:`press`."""
    if button not in _MOUSE_BUTTONS:
        raise ValueError("button must be left, right or middle")
    _down, up = _MOUSE_BUTTONS[button]
    user32.mouse_event(up, 0, 0, 0, 0)


def click_client(window, x: int, y: int, **kwargs) -> None:
    rect = window.client
    click(rect.x + int(x), rect.y + int(y), **kwargs)


def right_click(x: int, y: int) -> None:
    click(x, y, button="right")


def double_click(x: int, y: int, *, button: str = "left") -> None:
    click(x, y, button=button, count=2)


def drag(x1: int, y1: int, x2: int, y2: int, *, button: str = "left",
         steps: int = 20, duration: float = 0.35, hold: float = 0.04,
         modifiers: tuple[str, ...] | list[str] = ()) -> None:
    if button not in _MOUSE_BUTTONS:
        raise ValueError("button must be left, right or middle")
    down, up = _MOUSE_BUTTONS[button]
    held: list[str] = []
    for key in modifiers:
        key_down(key)
        held.append(key)
    pressed = False
    try:
        move_pointer(x1, y1)
        user32.mouse_event(down, 0, 0, 0, 0)
        pressed = True
        time.sleep(hold)
        steps = max(1, int(steps))
        for index in range(1, steps + 1):
            t = index / steps
            user32.SetCursorPos(int(x1 + (x2 - x1) * t), int(y1 + (y2 - y1) * t))
            time.sleep(max(duration, 0.0) / steps)
        time.sleep(hold)
    finally:
        if pressed:
            user32.mouse_event(up, 0, 0, 0, 0)
        for key in reversed(held):
            key_up(key)


def chord_drag(x1: int, y1: int, x2: int, y2: int, *,
               buttons: tuple[str, ...] | list[str] = ("middle", "right"),
               steps: int = 20, duration: float = 0.35, hold: float = 0.04,
               modifiers: tuple[str, ...] | list[str] = ()) -> None:
    """Drag the pointer while holding two (or more) mouse buttons.

    NX uses button chords for view navigation (for example MB2+MB3 drag
    pans and MB1+MB2 drag zooms).  Each button is pressed and released
    separately so the application sees the chord in the intended order.
    """
    order = [name for name in buttons]
    if not order:
        raise ValueError("chord_drag needs at least one button")
    for name in order:
        if name not in _MOUSE_BUTTONS:
            raise ValueError("button must be left, right or middle")
    held_keys: list[str] = []
    for key in modifiers:
        key_down(key)
        held_keys.append(key)
    pressed: list[str] = []
    try:
        move_pointer(x1, y1)
        for name in order:
            down, _up = _MOUSE_BUTTONS[name]
            user32.mouse_event(down, 0, 0, 0, 0)
            pressed.append(name)
            time.sleep(hold)
        steps = max(1, int(steps))
        for index in range(1, steps + 1):
            t = index / steps
            user32.SetCursorPos(int(x1 + (x2 - x1) * t), int(y1 + (y2 - y1) * t))
            time.sleep(max(duration, 0.0) / steps)
        time.sleep(hold)
    finally:
        for name in reversed(pressed):
            _down, up = _MOUSE_BUTTONS[name]
            user32.mouse_event(up, 0, 0, 0, 0)
        for key in reversed(held_keys):
            key_up(key)


def scroll(notches: int, *, at: tuple[int, int] | None = None,
           settle: float = 0.04,
           modifiers: tuple[str, ...] | list[str] = ()) -> None:
    held: list[str] = []
    for key in modifiers:
        key_down(key)
        held.append(key)
    try:
        if at is not None:
            move_pointer(at[0], at[1])
        user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, int(notches) * 120, 0)
        if settle:
            time.sleep(settle)
    finally:
        for key in reversed(held):
            key_up(key)


def chord(keys: str | list[str] | tuple[str, ...], *, settle: float = 0.05) -> None:
    """Press a chord such as ``"ctrl+shift+s"`` or ``["ctrl", "c"]``."""
    tokens = [part for part in keys.split("+")] if isinstance(keys, str) else list(keys)
    if not tokens:
        return
    resolved: list[tuple[int, bool]] = []
    for token in tokens:
        vk, shift = _resolve_key(token)
        resolved.append((vk, shift))
    pressed: list[int] = []
    explicit_shift = any(vk == 0x10 for vk, _ in resolved)
    try:
        for vk, needs_shift in resolved[:-1]:
            if needs_shift and not explicit_shift:
                _send(_key_input(0x10, False))
                pressed.append(0x10)
            _send(_key_input(vk, False))
            pressed.append(vk)
        last_vk, last_shift = resolved[-1]
        if last_shift and not explicit_shift:
            _send(_key_input(0x10, False))
            pressed.append(0x10)
        _send(_key_input(last_vk, False))
        time.sleep(0.02)
        _send(_key_input(last_vk, True))
        if last_shift and not explicit_shift:
            _send(_key_input(0x10, True))
            pressed.remove(0x10)
    finally:
        for vk in reversed(pressed):
            _send(_key_input(vk, True))
    if settle:
        time.sleep(settle)


def chord_tokens(keys: str) -> list[str]:
    return [part.strip() for part in keys.split("+")]


def key_down(name: str) -> None:
    """Press and hold one key (used to wrap a click with a modifier)."""
    vk, needs_shift = _resolve_key(name)
    if needs_shift:
        _send(_key_input(0x10, False))
    _send(_key_input(vk, False))


def key_up(name: str) -> None:
    """Release a key previously held with :func:`key_down`."""
    vk, needs_shift = _resolve_key(name)
    _send(_key_input(vk, True))
    if needs_shift:
        _send(_key_input(0x10, True))


def type_text(text: str, *, per_char: float = 0.008) -> None:
    """Type arbitrary Unicode text as keyboard events.

    Newlines become Enter and tabs become Tab. Other control characters are
    skipped rather than injected as bogus keys.
    """
    for char in text:
        if char == "\n":
            chord("enter")
            continue
        if char == "\r":
            continue
        if char == "\t":
            chord("tab")
            continue
        if ord(char) < 0x20:
            continue
        encoded = char.encode("utf-16-le")
        for offset in range(0, len(encoded), 2):
            unit = int.from_bytes(encoded[offset:offset + 2], "little")
            _send(_key_input(0, False, unit))
            _send(_key_input(0, True, unit))
            time.sleep(per_char)


def _open_clipboard() -> None:
    for _ in range(20):
        if user32.OpenClipboard(0):
            return
        time.sleep(0.03)
    raise OSError("could not open the clipboard")


def set_clipboard(text: str) -> None:
    _open_clipboard()
    try:
        user32.EmptyClipboard()
        data = ctypes.create_unicode_buffer(text)
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, ctypes.sizeof(data))
        if not handle:
            raise OSError("GlobalAlloc failed")
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            raise OSError("GlobalLock failed")
        ctypes.memmove(pointer, data, ctypes.sizeof(data))
        kernel32.GlobalUnlock(handle)
        user32.SetClipboardData(CF_UNICODETEXT, handle)
    finally:
        user32.CloseClipboard()


def get_clipboard() -> str:
    if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return ""
    _open_clipboard()
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            return ""
        try:
            return ctypes.wstring_at(pointer)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def paste_text(text: str, *, restore: bool = False) -> None:
    """Paste text through the clipboard (useful for long or unusual strings)."""
    previous = get_clipboard() if restore else None
    set_clipboard(text)
    chord("ctrl+v")
    if restore and previous is not None:
        time.sleep(0.1)
        set_clipboard(previous)
