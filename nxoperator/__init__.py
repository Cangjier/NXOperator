"""NXOperator — drive Siemens NX / Designcenter through its user interface.

The package is deliberately API-free: windows, screenshots, OCR, pointer and
keyboard only. It never imports an NX SDK.
"""

from .capture import Shot
from .operator import NXOperator, OcrLine, Timeline, render_markdown
from .window import (
    Window,
    client_rect,
    find_window,
    focus_window,
    foreground_window,
    wait_for_window,
    window_rect,
    windows,
)

__all__ = [
    "NXOperator",
    "OcrLine",
    "Shot",
    "Timeline",
    "Window",
    "client_rect",
    "find_window",
    "focus_window",
    "foreground_window",
    "render_markdown",
    "wait_for_window",
    "window_rect",
    "windows",
]

__version__ = "0.3.0"
