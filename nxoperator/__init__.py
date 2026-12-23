"""NXOperator — drive Siemens NX / Designcenter through its user interface.

The package is deliberately API-free: windows, screenshots, OCR, pointer and
keyboard only. It never imports an NX SDK.
"""

from .capture import Shot
from .actions import ShortcutBook, UiAction, UiShortcut
from .extrude import (
    ExtrudeBoolean,
    ExtrudeDialog,
    ExtrudeDirection,
    ExtrudeDraft,
    ExtrudeFooter,
    ExtrudeLimit,
    ExtrudeLimits,
    ExtrudeMenu,
    ExtrudeOffset,
    ExtrudeSection,
    ExtrudeSettings,
)
from .measure import Image, col_runs, find_color_box, read_png, row_runs
from .operator import NXOperator, OcrLine, SearchResult, Timeline, render_markdown
from .revolve import (
    RevolveAxis,
    RevolveAxisPoint,
    RevolveAxisVector,
    RevolveBoolean,
    RevolveDialog,
    RevolveFooter,
    RevolveLimit,
    RevolveLimits,
    RevolveMenu,
    RevolveOffset,
    RevolvePointDialog,
    RevolveSection,
    RevolveSettings,
    RevolveVectorDialog,
)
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
    "SearchResult",
    "ShortcutBook",
    "ExtrudeBoolean",
    "ExtrudeDialog",
    "ExtrudeDirection",
    "ExtrudeDraft",
    "ExtrudeFooter",
    "ExtrudeLimit",
    "ExtrudeLimits",
    "ExtrudeMenu",
    "ExtrudeOffset",
    "ExtrudeSection",
    "ExtrudeSettings",
    "RevolveAxis",
    "RevolveAxisPoint",
    "RevolveAxisVector",
    "RevolveBoolean",
    "RevolveDialog",
    "RevolveFooter",
    "RevolveLimit",
    "RevolveLimits",
    "RevolveMenu",
    "RevolveOffset",
    "RevolvePointDialog",
    "RevolveSection",
    "RevolveSettings",
    "RevolveVectorDialog",
    "Shot",
    "Timeline",
    "UiAction",
    "UiShortcut",
    "Window",
    "Image",
    "client_rect",
    "col_runs",
    "find_window",
    "find_color_box",
    "focus_window",
    "foreground_window",
    "read_png",
    "render_markdown",
    "row_runs",
    "wait_for_window",
    "window_rect",
    "windows",
]

__version__ = "0.4.0"
