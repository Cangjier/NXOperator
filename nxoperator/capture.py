"""Screen capture and small image helpers."""

from __future__ import annotations

import ctypes
import os
import time
from dataclasses import dataclass
from pathlib import Path

from ._win32 import (
    BITMAPINFO,
    BITMAPINFOHEADER,
    DIB_RGB_COLORS,
    SM_CXVIRTUALSCREEN,
    SM_CYVIRTUALSCREEN,
    SM_XVIRTUALSCREEN,
    SM_YVIRTUALSCREEN,
    SRCCOPY,
    ScreenRect,
    gdi32,
    user32,
)
from .png import encode_png


@dataclass
class Shot:
    path: Path | None
    width: int
    height: int
    rect: ScreenRect
    rgb: bytes
    taken_at: float

    def pixel(self, x: int, y: int) -> tuple[int, int, int]:
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError("pixel outside screenshot")
        offset = (y * self.width + x) * 3
        return self.rgb[offset], self.rgb[offset + 1], self.rgb[offset + 2]


def virtual_screen() -> ScreenRect:
    return ScreenRect(
        user32.GetSystemMetrics(SM_XVIRTUALSCREEN),
        user32.GetSystemMetrics(SM_YVIRTUALSCREEN),
        user32.GetSystemMetrics(SM_CXVIRTUALSCREEN),
        user32.GetSystemMetrics(SM_CYVIRTUALSCREEN),
    )


def _grab(rect: ScreenRect) -> bytes:
    width, height = int(rect.width), int(rect.height)
    if width <= 0 or height <= 0:
        raise ValueError("capture rectangle is empty")
    screen_dc = user32.GetDC(0)
    if not screen_dc:
        raise OSError("GetDC failed")
    memory_dc = gdi32.CreateCompatibleDC(screen_dc)
    bitmap = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
    old = gdi32.SelectObject(memory_dc, bitmap)
    try:
        # CAPTUREBLT includes layered (owner-drawn) popups such as the NX face
        # rule drop-down and predicted-object HUDs in the capture.  Plain
        # SRCCOPY skips them, which makes them invisible in screenshots and OCR.
        if not gdi32.BitBlt(memory_dc, 0, 0, width, height, screen_dc,
                            int(rect.x), int(rect.y), SRCCOPY | 0x40000000):
            raise OSError("BitBlt failed")
        info = BITMAPINFO()
        info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = -height  # top-down rows
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = 0
        buffer = ctypes.create_string_buffer(width * height * 4)
        rows = gdi32.GetDIBits(memory_dc, bitmap, 0, height, buffer,
                               ctypes.byref(info), DIB_RGB_COLORS)
        if rows != height:
            raise OSError(f"GetDIBits returned {rows} of {height} rows")
        bgra = buffer.raw
        rgb = bytearray(width * height * 3)
        # BGRA -> RGB; drop alpha.
        rgb[0::3] = bgra[2::4]
        rgb[1::3] = bgra[1::4]
        rgb[2::3] = bgra[0::4]
        return bytes(rgb)
    finally:
        gdi32.SelectObject(memory_dc, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(0, screen_dc)


def capture(rect: ScreenRect | None = None, path: str | os.PathLike | None = None) -> Shot:
    if rect is None:
        rect = virtual_screen()
    # Keep the request inside the virtual desktop so GDI never reads past it.
    desktop = virtual_screen()
    left = max(desktop.x, rect.x)
    top = max(desktop.y, rect.y)
    right = min(desktop.right, rect.right)
    bottom = min(desktop.bottom, rect.bottom)
    if right <= left or bottom <= top:
        raise ValueError("capture rectangle does not intersect the desktop")
    clipped = ScreenRect(left, top, right - left, bottom - top)
    rgb = _grab(clipped)
    output = Path(path) if path is not None else None
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(encode_png(clipped.width, clipped.height, rgb))
    return Shot(output, clipped.width, clipped.height, clipped, rgb, time.time())
