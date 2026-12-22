"""Recorded NX 2606 quick actions and keyboard shortcuts.

Coordinates are relative to the NX window unless a comment says otherwise.
They were calibrated against the 1832x1026 Designcenter 2606 desktop used by
the rest of NXOperator and are intentionally kept in one small data module so
that newly observed ribbon commands can be added without touching the
operator.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Any, Iterable


def _key(value: Any) -> str:
    """Case/whitespace/punctuation-insensitive lookup key."""
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", str(value).casefold())


@dataclass(frozen=True)
class UiAction:
    app: str
    tab: str
    name: str
    x: int
    y: int
    shortcut: str = ""
    source: str = ""
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class UiShortcut:
    name: str
    chord: str
    scope: str = ""
    source: str = ""
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AppMenuItem:
    """An entry in the title-bar application dropdown.

    ``x``/``y`` are popup-relative, not window-relative.
    """

    name: str
    kind: str  # "base" or "addon"
    x: int
    y: int
    shortcut: str = ""
    source: str = ""


# --- application dropdown --------------------------------------------------
# Title-bar dropdown anchor (window-relative), and the two popup windows it
# creates.  The menu is 217x222 on the calibrated desktop; its item rows are
# at the offsets below.  The add-on rows are checked via the checkbox pixels.
APP_MENU_ANCHOR = (1136, 22)
APP_MENU_EXPECTED_ORIGIN = (1017, 33)
APP_MENU_EXPECTED_SIZE = (217, 222)
APP_MENU_ITEMS: tuple[AppMenuItem, ...] = (
    AppMenuItem("Modeling", "base", 18, 47, "ctrl+m",
                "NX 2606 application dropdown (screenshot 2026-12-22)"),
    AppMenuItem("Sheet Metal", "base", 18, 76, "ctrl+shift+m",
                "NX 2606 application dropdown (screenshot 2026-12-22)"),
    AppMenuItem("Drafting", "base", 18, 105, "ctrl+shift+d",
                "NX 2606 application dropdown (screenshot 2026-12-22)"),
    AppMenuItem("Assemblies", "addon", 18, 139, "",
                "NX 2606 application dropdown (screenshot 2026-12-22)"),
    AppMenuItem("PMI", "addon", 18, 168, "",
                "NX 2606 application dropdown (screenshot 2026-12-22)"),
)

APP_ALIASES = {
    "modeling": "Modeling",
    "model": "Modeling",
    "建模": "Modeling",
    "sheetmetal": "Sheet Metal",
    "sheet metal": "Sheet Metal",
    "钣金": "Sheet Metal",
    "drafting": "Drafting",
    "制图": "Drafting",
    "assemblies": "Assemblies",
    "assembly": "Assemblies",
    "装配": "Assemblies",
    "pmi": "PMI",
}


# --- recorded ribbon actions ------------------------------------------------
# The PMI dimension commands were opened from the PMI ribbon.  Rapid and
# Linear were clicked directly in the NX 2606 sessions of 2026-12-22.  The
# Radial slot was probed and did not produce the Radial command, so it is not
# recorded here until its exact button position is verified.
UI_ACTIONS: tuple[UiAction, ...] = (
    UiAction("PMI", "PMI", "Rapid", 38, 88,
             source="NX 2606 PMI ribbon, session 2026-12-22",
             note="Rapid Dimension command"),
    UiAction("PMI", "PMI", "Linear", 90, 88,
             source="NX 2606 PMI ribbon, session 2026-12-22",
             note="Linear Dimension command; click verified"),
)


# --- recorded keyboard shortcuts -------------------------------------------
# Only shortcuts visible in the NX 2606 application dropdown or title bar are
# recorded here.  Ctrl+D was an example in conversation and was not observed
# on this UI, so it is deliberately absent.
SHORTCUTS: tuple[UiShortcut, ...] = (
    UiShortcut("Modeling", "ctrl+m", "Application",
               "NX 2606 application dropdown", "switch to the Modeling base application"),
    UiShortcut("Sheet Metal", "ctrl+shift+m", "Application",
               "NX 2606 application dropdown", "switch to the Sheet Metal base application"),
    UiShortcut("Drafting", "ctrl+shift+d", "Application",
               "NX 2606 application dropdown", "switch to the Drafting base application"),
    UiShortcut("Search", "ctrl+space", "Global",
               "NX 2606 title bar", "command search"),
)


def normalize_app(name: Any) -> str | None:
    """Return the canonical application name for an alias, or None."""
    raw = str(name or "").strip()
    if raw == "":
        return None
    # The NX menu's labels are case-sensitive; match aliases loosely.
    return APP_ALIASES.get(_key(raw), None) or \
        next((item.name for item in APP_MENU_ITEMS if _key(item.name) == _key(raw)), None)


def find_app(name: Any) -> AppMenuItem | None:
    canonical = normalize_app(name)
    if canonical is None:
        return None
    return next((item for item in APP_MENU_ITEMS if item.name == canonical), None)


def find_shortcut(value: Any) -> UiShortcut | None:
    key = _key(value)
    return next(
        (item for item in SHORTCUTS if _key(item.name) == key or _key(item.chord) == key),
        None,
    )


def find_action(tab: Any, name: Any, app: Any = None) -> UiAction | None:
    tab_key = _key(tab)
    name_key = _key(name)
    app_key = _key(app) if app is not None else ""
    return next(
        (
            item for item in UI_ACTIONS
            if _key(item.tab) == tab_key
            and _key(item.name) == name_key
            and (app_key == "" or _key(item.app) == app_key)
        ),
        None,
    )


def filter_actions(*, tab: Any = None, app: Any = None, query: Any = None) -> list[UiAction]:
    tab_key = _key(tab) if tab is not None else ""
    app_key = _key(app) if app is not None else ""
    query_key = _key(query) if query is not None else ""
    found: list[UiAction] = []
    for item in UI_ACTIONS:
        if tab_key and _key(item.tab) != tab_key:
            continue
        if app_key and _key(item.app) != app_key:
            continue
        if query_key and query_key not in _key(item.name) and query_key not in _key(item.tab):
            continue
        found.append(item)
    return found


class ShortcutBook:
    """Callable catalogue of recorded NX shortcuts.

    The object is exposed as ``NXOperator.shortcuts``.  ``book.list()`` returns
    the records; ``book("Modeling")`` (or ``book.press("Ctrl+M")``) sends the
    corresponding chord through the owning operator.
    """

    def __init__(self, operator: Any, entries: Iterable[UiShortcut] = SHORTCUTS) -> None:
        self._operator = operator
        self._entries = tuple(entries)

    def list(self, query: str | None = None, scope: str | None = None) -> list[UiShortcut]:
        query_key = _key(query) if query else ""
        scope_key = _key(scope) if scope else ""
        return [
            item for item in self._entries
            if (scope_key == "" or _key(item.scope) == scope_key)
            and (query_key == "" or query_key in _key(item.name)
                 or query_key in _key(item.chord) or query_key in _key(item.note))
        ]

    def get(self, name_or_chord: str) -> UiShortcut | None:
        key = _key(name_or_chord)
        return next(
            (item for item in self._entries
             if _key(item.name) == key or _key(item.chord) == key),
            None,
        )

    def press(self, name_or_chord: str, *, settle: float = 0.05) -> UiShortcut | None:
        entry = self.get(name_or_chord)
        if entry is not None:
            chord = entry.chord
        else:
            chord = str(name_or_chord).strip()
            # Allow an explicitly supplied chord even if it is not in the
            # recorded table; refuse a friendly-looking name so a typo cannot
            # type a word into the NX viewport.
            if "+" not in chord:
                raise LookupError(
                    f"shortcut not recorded: {name_or_chord!r}; pass a chord "
                    "(for example ctrl+m) or use list() to inspect the catalogue"
                )
        focus = getattr(self._operator, "focus", None)
        if callable(focus):
            focus()
        self._operator.chord(chord, settle=settle)
        return entry

    __call__ = press

    def __getitem__(self, name_or_chord: str) -> UiShortcut:
        entry = self.get(name_or_chord)
        if entry is None:
            raise KeyError(name_or_chord)
        return entry

    def __iter__(self):
        return iter(self._entries)

    def __len__(self) -> int:
        return len(self._entries)
