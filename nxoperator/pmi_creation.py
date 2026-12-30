"""Objects for the NX 2606 **PMI creation and model-view binding** UI.

NX creates PMI in two records:

* the semantic PMI object (the dimension / annotation / datum ...), and
* a **display instance** that is added to the **work view** only (unless the
  ``Display in all Views`` PMI preference is set).

The MBD Navigator's ``PMI`` folder then lists the display instances of the
active work view, so switching the work view changes which PMI is listed and
drawn.  The objects below wrap that UI on NX 2606 (1832x1026 desktop):

* :class:`PmiRibbon` - the PMI tab and its command groups;
* :class:`PmiSession` - MBD Navigator model views + the active view's PMI;
* :class:`PmiItem` - one PMI display instance and its context menu
  (``Display > in Views...`` / ``Display > in all Views`` /
  ``Navigate to Model View`` / ``Hide`` / ``Suppress...`` / ``Properties``);
* :class:`PmiContextDialog` - the ``PMI Context`` command (Identification /
  Reference / Configuration, including ``Select Model View``).

Everything is pure UI automation (OCR + real clicks), no NX SDK is imported::

    from nxoperator import NXOperator, PmiItem, PmiSession

    op = NXOperator("Designcenter Modeling")
    session = PmiSession(op).activate()
    session.work_view()                 # 'Trimetric'
    items = session.items()             # PMI of the active view
    angular = session.item("Angular")   # works even when labels are truncated
    angular.context_menu()              # ['Hide', ..., 'Display', ...]
    angular.navigate_to_model_view()    # ['Trimetric (Work)']
    angular.display_in_all_views()
"""

from __future__ import annotations

import re
from typing import Iterable, Sequence

from .files_pmi import MBD_STANDARD_VIEWS, MbdNavigator, MbdView, _key, _match_prefix

__all__ = [
    "PMI_TAB",
    "PMI_RIBBON_GROUPS",
    "PMI_CREATION_COMMANDS",
    "PMI_ITEM_CONTEXT_MENU",
    "PMI_DISPLAY_ACTIONS",
    "PMI_NAVIGATE_ITEM",
    "PMI_CONTEXT_TITLE",
    "PMI_CONTEXT_GROUPS",
    "PMI_CONTEXT_FIELDS",
    "PMI_VIEW_CONTEXT_MENU",
    "PmiRibbon",
    "PmiSession",
    "PmiItem",
    "PmiContextDialog",
    "parse_pmi_item_menu",
    "parse_display_actions",
    "parse_pmi_context",
    "parse_navigate_views",
    "parse_pmi_rows",
    "open_pmi_context",
]

PMI_TAB = "PMI"

#: PMI tab command groups, in ribbon order (left to right).
PMI_RIBBON_GROUPS = (
    "Dimension",
    "Annotation",
    "Table",
    "Supplemental Geom.",
    "Tools",
    "Display",
    "Technical Data P...",
    "Rule",
    "Query",
    "Advis..",
)

#: Buttons drawn on the PMI tab (the active-view creation sources).
PMI_CREATION_COMMANDS = (
    "Rapid",
    "Linear",
    "Radial",
    "Note",
    "Feature Control Frame",
    "Datum Feature Symbol",
    "Surface Finish",
    "Edge Condition",
    "Datum Target",
    "Weld Symbol",
    "Balloon",
    "Insert",
    "Region",
    "Product Grid",
    "Section View",
    "Compare",
    "Context",
    "Resize",
    "Position",
    "Edit Settings",
    "Publish",
    "New Template",
    "Insert Instance",
    "Define",
    "Query",
    "Advise",
)

#: Context menu of a PMI **display instance** row in the MBD Navigator.
PMI_ITEM_CONTEXT_MENU = (
    "Hide",
    "Settings...",
    "Edit Appended Text...",
    "Edit...",
    "Display",
    "Navigate to Model View",
    "Suppress...",
    "Edit Annotation Pane...",
    "Copy",
    "Delete",
    "Rename",
    "Properties",
    "Move To",
)

#: ``Display`` submenu - the two view-display actions NX 2606 offers.
PMI_DISPLAY_ACTIONS = ("in Views...", "in all Views")

PMI_NAVIGATE_ITEM = "Navigate to Model View"

PMI_CONTEXT_TITLE = "PMI Context"

PMI_CONTEXT_GROUPS = ("Identification", "Reference", "Configuration")

#: Labels inside the PMI Context dialog.
PMI_CONTEXT_FIELDS = ("Name", "Select PMI", "Select Model View")

#: Context menu of a **model view row** in the MBD Navigator.
PMI_VIEW_CONTEXT_MENU = (
    "Save",
    "Create Section View",
    "Resize PMI In View",
    "Reset Orientation",
    "Properties",
)

#: Rows that are tree chrome, never PMI / view rows.
_CHROME = {
    "name", "source", "status", "dependencies", "details", "parameter",
    "value", "preview", "input",
}


def _node_is(text: str, name: str) -> bool:
    """Compare a tree-row label with ``name`` tolerating leading OCR glyphs."""
    key = _key(text)
    wanted = _key(name)
    return key == wanted or (len(key) <= len(wanted) + 3 and key.endswith(wanted))


# ---------------------------------------------------------------------------
# parsing helpers
# ---------------------------------------------------------------------------
def parse_pmi_item_menu(lines: Iterable) -> list[str]:
    """The PMI item context-menu entries present in ``lines`` (in NX order)."""
    seen = [_key(line.text) for line in lines]
    return [item for item in PMI_ITEM_CONTEXT_MENU if _key(item) in seen]


def parse_display_actions(lines: Iterable) -> list[str]:
    """The ``Display`` submenu entries present in ``lines`` (in NX order)."""
    seen = [_key(line.text) for line in lines]
    return [item for item in PMI_DISPLAY_ACTIONS if _key(item) in seen]


def parse_pmi_context(lines: Iterable) -> dict:
    """Read the PMI Context dialog: name, reference counts and groups."""
    text = [(line.text.strip(), line) for line in lines]
    groups = []
    for wanted in PMI_CONTEXT_GROUPS:
        if any(_key(t) == _key(wanted) for t, _ in text):
            groups.append(wanted)
    name = ""
    for i, (t, line) in enumerate(text):
        if _key(t) == "name":
            for t2, line2 in text:
                if abs(line2.center[1] - line.center[1]) <= 4 and line2.center[0] > line.center[0] + 8:
                    name = t2
                    break
            break
    counts = {}
    for label in ("Select PMI", "Select Model View"):
        for t, _ in text:
            m = re.match(re.escape(label) + r"\s*\((\d+)\)", t)
            if m:
                counts[label] = int(m.group(1))
                break
    return {"groups": groups, "name": name, "counts": counts}


def parse_navigate_views(lines: Iterable, views: Sequence[str] = MBD_STANDARD_VIEWS) -> list[str]:
    """View names listed under ``Navigate to Model View`` / ``Display``."""
    found: list[str] = []
    for line in lines:
        text = line.text.strip()
        if not text or _key(text) == _key(PMI_NAVIGATE_ITEM):
            continue
        if _key(text) in {_key(a) for a in PMI_DISPLAY_ACTIONS} or _key(text) == "display":
            continue
        # keep a user-defined view suffix such as "#1" before the "(Work)" marker
        name = re.split(r"\s*\(", text, maxsplit=1)[0].strip()
        if not name or not re.match(r"^[A-Za-z][\w #]*$", name):
            continue
        if name not in found:
            found.append(name)
    return found


def parse_pmi_rows(rows: Iterable[str]) -> list[str]:
    """PMI display-instance labels from a list of tree rows (chrome/groups removed).

    Tooltip rows such as ``Linear Dimension (5)`` are dropped; the group rows
    (``Dimension`` / ``Annotation`` / ``Supplemental Geometry`` / ``Table``) and
    the panel chrome are not PMI items.
    """
    out: list[str] = []
    groups = {_key(g) for g in ("Supplemental Geometry", "Annotation", "Dimension", "Table")}
    for row in rows:
        text = row.strip()
        key = _key(text)
        if not text or key in _CHROME or key in groups or key in ("dependencies", "details"):
            continue
        if re.search(r"\(\d+\)$", text):
            continue
        if text not in out:
            out.append(text)
    return out


def _scroll_into_view(op, predicate, *, name: str, up: bool = True):
    """Find a tree row in the MBD Navigator, scrolling the panel if needed."""
    main = op.target

    def current():
        for line in op.ocr(full_screen=True):
            if (line.center[0] < main.rect.x + 340
                    and main.rect.y + 215 < line.center[1] < main.rect.y + 820
                    and predicate(line)):
                return line
        return None

    line = current()
    if line is not None:
        return line
    # scroll in the requested direction, then the other one
    for direction in (1 if up else -1, -1 if up else 1):
        for _ in range(14):
            op.scroll(2 * direction, at=(main.rect.x + 170, main.rect.y + 360))
            op.wait(0.6)
            line = current()
            if line is not None:
                return line
    raise LookupError("MBD Navigator row not found: %r" % (name,))


def _view_predicate(name: str):
    return lambda line: _match_prefix(line.text.strip(), tuple(MBD_STANDARD_VIEWS)) == name or \
        _key(line.text).startswith(_key(name))


def _tree_rows(op, navigator: MbdNavigator) -> list[str]:
    return navigator.tree()


# ---------------------------------------------------------------------------
# PMI tab
# ---------------------------------------------------------------------------
class PmiRibbon:
    """The PMI ribbon tab (Modeling application, PMI tab)."""

    def __init__(self, op):
        self.op = op

    def tab_line(self):
        for line in self.op.ocr(full_screen=True):
            if line.text.strip() == PMI_TAB and line.center[1] < self.op.target.rect.y + 90:
                return line
        return None

    def active(self) -> bool:
        """True when the PMI tab is the current ribbon page."""
        main = self.op.target
        for line in self.op.ocr(full_screen=True):
            if _key(line.text) == "rapid" and line.center[1] < main.rect.y + 200:
                return True
        return False

    def activate(self) -> "PmiRibbon":
        line = self.tab_line()
        if line is None:
            raise LookupError("PMI ribbon tab not found")
        self.op.click(*line.center)
        self.op.wait(1.5)
        return self

    def groups(self) -> list[str]:
        main = self.op.target
        found = []
        for line in self.op.ocr(full_screen=True):
            if main.rect.y + 120 < line.center[1] < main.rect.y + 170:
                for group in PMI_RIBBON_GROUPS:
                    if _key(group) in _key(line.text) and group not in found:
                        found.append(group)
        return found

    def open(self, label: str) -> "PmiRibbon":
        """Click a PMI ribbon command by its label (exact match preferred)."""
        main = self.op.target
        target = None
        for line in self.op.ocr(full_screen=True):
            if line.center[1] < main.rect.y + 170 and line.text.strip() == label:
                target = line
                break
        if target is None:
            for line in self.op.ocr(full_screen=True):
                if (line.center[1] < main.rect.y + 170
                        and _key(label) in _key(line.text)
                        and line.center[0] < main.rect.x + 1600):
                    target = line
                    break
        if target is None:
            raise LookupError("PMI command not found on the ribbon: %r" % (label,))
        self.op.click(*target.center)
        self.op.wait(2.0)
        return self


# ---------------------------------------------------------------------------
# MBD Navigator: active view + PMI display instances
# ---------------------------------------------------------------------------
class PmiSession:
    """MBD Navigator view / PMI state of the active work view."""

    def __init__(self, op):
        self.op = op
        self.navigator = MbdNavigator(op)

    def open(self) -> "PmiSession":
        self.navigator.open()
        return self

    def activate(self) -> "PmiSession":
        self.open()
        PmiRibbon(self.op).activate()
        return self

    # -- expanding the tree ------------------------------------------------
    def _visible_rows(self) -> list[str]:
        main = self.op.target
        return [line.text.strip() for line in self.op.ocr(full_screen=True)
                if line.center[0] < main.rect.x + 360
                and main.rect.y + 215 < line.center[1] < main.rect.y + 820]

    def _expand(self, name: str) -> bool:
        """Click a tree node and press Right (expands it or moves to its child)."""
        try:
            line = _scroll_into_view(self.op, lambda l: _key(l.text) == _key(name),
                                     name=name, up=name in ("Model Views", "Standard"))
        except LookupError:
            return False
        self.op.click(*line.center)
        self.op.wait(0.4)
        self.op.key("right")
        self.op.wait(0.9)
        return True

    def ensure_views(self) -> "PmiSession":
        """Expand ``Model Views`` and its view sets so the view rows are listed."""
        self.navigator.open()
        main = self.op.target
        for _ in range(16):
            rows = [_key(r) for r in self._visible_rows()]
            has_view = any(r.startswith(("back", "bottom", "front", "isometric", "left",
                                         "right", "top", "trimetric")) for r in rows)
            if has_view:
                break
            if any(r.startswith("standard") for r in rows):
                self._expand("Standard")
            elif any(r.startswith("modelviews") for r in rows):
                self._expand("Model Views")
            else:
                # scroll up toward the top of the tree (positive = up)
                self.op.scroll(2, at=(main.rect.x + 170, main.rect.y + 360))
                self.op.wait(0.5)
        return self

    def ensure_pmi(self) -> bool:
        """Expand ``PMI`` and its type folders. False when the view has no PMI."""
        self.ensure_views()
        rows = self._visible_rows()
        if not any(_node_is(r, "PMI") for r in rows):
            # the PMI folder lives below the views: scroll the panel down to it
            main = self.op.target
            found = False
            for _ in range(10):
                self.op.scroll(-2, at=(main.rect.x + 170, main.rect.y + 360))
                self.op.wait(0.5)
                rows = self._visible_rows()
                if any(r.strip() == "Dependencies" for r in rows):
                    break
                if any(_node_is(r, "PMI") for r in rows):
                    found = True
                    break
            if not found:
                return False
        # put PMI near the top so its children fit the panel
        main = self.op.target
        for _ in range(8):
            pmi_line = None
            for line in self.op.ocr(full_screen=True):
                if (_node_is(line.text, "PMI")
                        and line.center[0] < main.rect.x + 360
                        and main.rect.y + 215 < line.center[1] < main.rect.y + 820):
                    pmi_line = line
                    break
            if pmi_line is None or pmi_line.center[1] < main.rect.y + 300:
                break
            self.op.scroll(-2, at=(main.rect.x + 170, main.rect.y + 360))
            self.op.wait(0.5)
        if not any(_node_is(r, "PMI") for r in self._visible_rows()):
            return False
        if not any(r.startswith(("Dimension", "Annotation", "Supplemental", "Table"))
                   for r in rows if not _node_is(r, "PMI")):
            self._expand("PMI")
        for group in ("Dimension", "Annotation", "Supplemental Geometry", "Table"):
            if any(_key(r).startswith(_key(group)) for r in self._visible_rows()):
                self._expand(group)
        return True

    # -- views -------------------------------------------------------------
    def views(self) -> list[MbdView]:
        """Standard + user-defined views currently listed, with the active flag."""
        self.ensure_views()
        main = self.op.target
        found: dict[str, MbdView] = {}
        for _ in range(10):
            for line in self.op.ocr(full_screen=True):
                if not (line.center[0] < main.rect.x + 360
                        and main.rect.y + 215 < line.center[1] < main.rect.y + 820):
                    continue
                text = line.text.strip()
                name = _match_prefix(text, MBD_STANDARD_VIEWS)
                if name is None:
                    m = re.match(r"^([A-Za-z][\w ]*#\d+)\b", text)
                    if m:
                        name = m.group(1).strip()
                if name is None:
                    continue
                active = "work" in _key(text) or "displayed" in _key(text)
                if name not in found:
                    found[name] = MbdView(name, active)
                elif active:
                    found[name].active = True
            if "dependencies" in {_key(r) for r in self._visible_rows()}:
                break
            self.op.scroll(-2, at=(main.rect.x + 170, main.rect.y + 360))
            self.op.wait(0.5)
        return list(found.values())

    def work_view(self) -> str:
        """Name of the view marked ``(Work ...)`` in the MBD Navigator."""
        self.ensure_views()
        main = self.op.target
        for _ in range(10):
            for line in self.op.ocr(full_screen=True):
                if (line.center[0] < main.rect.x + 360
                        and main.rect.y + 215 < line.center[1] < main.rect.y + 820
                        and "work" in _key(line.text)):
                    name = re.split(r"\s*\(", line.text.strip())[0].strip()
                    if name:
                        return name
            self.op.scroll(-2, at=(main.rect.x + 170, main.rect.y + 360))
            self.op.wait(0.5)
        raise LookupError("no work view row in the MBD Navigator")

    def activate_view(self, name: str) -> "PmiSession":
        line = _scroll_into_view(self.op, _view_predicate(name), name=name,
                                 up=name in MBD_STANDARD_VIEWS)
        self.op.double_click(*line.center)
        self.op.wait(2.0)
        return self

    def add_view(self) -> "PmiSession":
        self.navigator.add_view()
        return self

    def view_menu(self, name: str) -> list[str]:
        """Context menu of a model view row (Save / Create Section View / ...)."""
        line = _scroll_into_view(self.op, _view_predicate(name), name=name,
                                 up=name in MBD_STANDARD_VIEWS)
        self.op.right_click(*line.center)
        self.op.wait(1.2)
        lines = self.op.ocr(full_screen=True)
        self.op.key("escape")
        self.op.wait(0.5)
        seen = {_key(line.text) for line in lines}
        return [item for item in PMI_VIEW_CONTEXT_MENU if _key(item) in seen]

    # -- PMI display instances of the active view ---------------------------
    def rows(self) -> list[str]:
        return self.navigator.tree()

    def items(self) -> list["PmiItem"]:
        """PMI display-instance rows currently listed for the active view."""
        if not self.ensure_pmi():
            return []
        main = self.op.target
        collected: list[str] = []
        seen_pmi = False
        for _ in range(14):
            lines = sorted(
                (line for line in self.op.ocr(full_screen=True)
                 if line.center[0] < main.rect.x + 360
                 and main.rect.y + 215 < line.center[1] < main.rect.y + 820),
                key=lambda line: line.center[1])
            texts = [line.text.strip() for line in lines]
            pmi_index = next((i for i, t in enumerate(texts) if _node_is(t, "PMI")), None)
            if pmi_index is not None:
                seen_pmi = True
                section = texts[pmi_index + 1:]
            elif seen_pmi:
                section = texts
            else:
                # PMI is not visible yet: scroll down until it is
                self.op.scroll(-2, at=(main.rect.x + 170, main.rect.y + 360))
                self.op.wait(0.5)
                continue
            dep_index = next((i for i, t in enumerate(section) if _key(t) == "dependencies"), None)
            if dep_index is not None:
                section = section[:dep_index]
            rows = parse_pmi_rows(section)
            # merge overlapping windows of the sliding tree
            if not collected:
                collected = rows
            elif rows:
                overlap = min(len(collected), len(rows))
                for k in range(overlap, 0, -1):
                    if collected[-k:] == rows[:k]:
                        collected.extend(rows[k:])
                        break
                else:
                    collected.extend(rows)
            before = tuple(texts)
            self.op.scroll(-2, at=(main.rect.x + 170, main.rect.y + 360))
            self.op.wait(0.5)
            after_texts = [line.text.strip() for line in self.op.ocr(full_screen=True)
                           if line.center[0] < main.rect.x + 360
                           and main.rect.y + 215 < line.center[1] < main.rect.y + 820]
            if tuple(after_texts) == before or any(_key(t) == "dependencies" for t in before):
                break
        return [PmiItem(self.op, self, label, group="") for label in collected]

    def item(self, kind: str, index: int = 0) -> "PmiItem":
        """The ``index``-th PMI display instance whose row starts with ``kind``."""
        matches = [item for item in self.items() if _key(item.label).startswith(_key(kind))
                   or _key(kind) in _key(item.label)]
        if len(matches) <= index:
            raise LookupError("PMI display instance not found: %r" % (kind,))
        return matches[index]


# ---------------------------------------------------------------------------
# PMI display instance
# ---------------------------------------------------------------------------
class PmiItem:
    """One PMI display instance row of the active work view."""

    def __init__(self, op, session: PmiSession, label: str, *, group: str = ""):
        self.op = op
        self.session = session
        self.label = label
        self.kind = label.split()[0] if label.split() else label
        self.group = group

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return "PmiItem(%r, group=%r)" % (self.label, self.group)

    # -- locate -------------------------------------------------------------
    def _row(self):
        def match(line):
            text = line.text.strip()
            return (_key(self.label) in _key(text) or _key(self.kind) in _key(text)) and \
                _key(text) not in {_key(g) for g in ("Supplemental Geometry", "Annotation", "Dimension", "Table")}
        return _scroll_into_view(self.op, match, name=self.label, up=False)

    def _open_menu(self) -> list:
        line = self._row()
        self.op.right_click(*line.center)
        self.op.wait(1.2)
        return self.op.ocr(full_screen=True)

    def _close_menu(self) -> None:
        self.op.key("escape")
        self.op.wait(0.4)
        self.op.key("escape")
        self.op.wait(0.5)

    def _click_menu_item(self, text: str) -> None:
        lines = self.op.ocr(full_screen=True)
        hit = None
        exact = [l for l in lines if l.text.strip() == text and 80 < l.center[1] < 900]
        if exact:
            hit = exact[0]
        else:
            loose = [l for l in lines if _key(text) in _key(l.text) and 80 < l.center[1] < 900]
            if loose:
                hit = loose[0]
        if hit is None:
            raise LookupError("menu item not found: %r" % (text,))
        self.op.click(*hit.center)
        self.op.wait(1.0)

    # -- menu ---------------------------------------------------------------
    def context_menu(self) -> list[str]:
        lines = self._open_menu()
        items = parse_pmi_item_menu(lines)
        self._close_menu()
        return items

    # -- view binding actions ----------------------------------------------
    def _open_display_submenu(self):
        line = self._row()
        self.op.right_click(*line.center)
        self.op.wait(1.2)
        display = None
        for l in self.op.ocr(full_screen=True):
            if l.text.strip() == "Display" and l.center[0] < self.op.target.rect.x + 600:
                display = l
                break
        if display is None:
            raise LookupError("Display submenu not found in the PMI item menu")
        self.op.move(*display.center)
        self.op.wait(2.0)

    def display_actions(self) -> list[str]:
        """The ``Display`` submenu entries (``in Views...`` / ``in all Views``)."""
        self._open_display_submenu()
        items = parse_display_actions(self.op.ocr(full_screen=True))
        self._close_menu()
        return items

    def display_in_all_views(self) -> "PmiItem":
        """``Display > in all Views``: show this instance in every model view."""
        self._open_display_submenu()
        self._click_menu_item("in all Views")
        self.op.wait(1.5)
        return self

    def display_in_views(self, views: Sequence[str]) -> "PmiItem":
        """``Display > in Views...`` then pick ``views`` in the MBD Navigator."""
        self._open_display_submenu()
        self._click_menu_item("in Views...")
        self.op.wait(1.2)
        for view in views:
            line = _scroll_into_view(self.op, _view_predicate(view), name=view,
                                     up=view in MBD_STANDARD_VIEWS)
            self.op.click(*line.center)
            self.op.wait(0.6)
        # the in-Views command bar is drawn at the top-right (OK / Apply / Cancel)
        ok = None
        for line in self.op.ocr(full_screen=True):
            if line.text.strip() == "OK" and line.center[0] > self.op.target.rect.x + 1200:
                ok = line
                break
        if ok is None:
            raise LookupError("in Views command OK button not found")
        self.op.click(*ok.center)
        self.op.wait(2.0)
        return self

    def navigate_to_model_view(self) -> list[str]:
        """Views listed under ``Navigate to Model View`` (the instance's views)."""
        line = self._row()
        self.op.right_click(*line.center)
        self.op.wait(1.2)
        nav = None
        for l in self.op.ocr(full_screen=True):
            if _key(l.text) == _key(PMI_NAVIGATE_ITEM) and l.center[0] < self.op.target.rect.x + 600:
                nav = l
                break
        if nav is None:
            self._close_menu()
            raise LookupError("Navigate to Model View not in the PMI item menu")
        self.op.move(*nav.center)
        self.op.wait(2.0)
        lines = self.op.ocr(full_screen=True)
        views = parse_navigate_views(lines)
        self._close_menu()
        return views

    # -- other context actions ---------------------------------------------
    def hide(self) -> "PmiItem":
        self._open_menu()
        self._click_menu_item("Hide")
        return self

    def suppress(self) -> "PmiItem":
        self._open_menu()
        self._click_menu_item("Suppress...")
        return self

    def properties(self) -> "PmiItem":
        self._open_menu()
        self._click_menu_item("Properties")
        return self

    def edit(self) -> "PmiItem":
        self._open_menu()
        self._click_menu_item("Edit...")
        return self

    def delete(self) -> "PmiItem":
        self._open_menu()
        self._click_menu_item("Delete")
        return self

    def copy(self) -> "PmiItem":
        self._open_menu()
        self._click_menu_item("Copy")
        return self


# ---------------------------------------------------------------------------
# PMI Context dialog
# ---------------------------------------------------------------------------
class PmiContextDialog:
    """The docked ``PMI Context`` dialog (Identification / Reference / Configuration)."""

    TITLE = PMI_CONTEXT_TITLE

    def __init__(self, op, window):
        self.op = op
        self.window = window

    @classmethod
    def open(cls, op, *, timeout: float = 12.0) -> "PmiContextDialog":
        """Run PMI > Tools > Context and return the docked dialog."""
        main = op.target
        # NX 2606 draws the Tools group at these offsets on the 1832x1026 desktop.
        op.click(int(main.rect.x + 948), int(main.rect.y + 94))
        window = op.wait_for_window(cls.TITLE, exact=True, timeout=timeout)
        op.wait(0.6)
        return cls(op, window)

    def lines(self):
        return self.op.ocr(window=self.window)

    def exists(self) -> bool:
        try:
            return any(l.text.strip() == self.TITLE for l in self.lines())
        except Exception:
            return False

    def _find(self, label: str):
        for line in self.lines():
            if _key(line.text) == _key(label) or _key(line.text).startswith(_key(label) + "("):
                return line
        for line in self.lines():
            if _key(label) in _key(line.text):
                return line
        return None

    def state(self) -> dict:
        return parse_pmi_context(self.lines())

    def name(self) -> str:
        return self.state()["name"]

    def set_name(self, text: str) -> "PmiContextDialog":
        line = self._find("Name")
        if line is None:
            raise LookupError("PMI Context Name field not found")
        # value cell is to the right of the label on the same row
        value = None
        for l in self.lines():
            if abs(l.center[1] - line.center[1]) <= 5 and l.center[0] > line.center[0] + 20:
                value = l
                break
        self.window.focus()
        self.op.wait(0.3)
        if value is None:
            self.op.click(line.center[0] + 120, line.center[1])
        else:
            # the Name value is a text cell: one click arms it, a double-click edits it
            self.op.double_click(*value.center)
        self.op.wait(0.3)
        self.op.chord("ctrl+a")
        self.op.type_text(text)
        self.op.wait(0.6)
        return self

    def pick_model_views(self, views: Sequence[str]) -> "PmiContextDialog":
        """Arm ``Select Model View`` and click the views in the MBD Navigator."""
        line = self._find("Select Model View")
        if line is None:
            raise LookupError("Select Model View row not found")
        self.window.focus()
        self.op.wait(0.3)
        # the pick button sits at the right end of the row
        self.op.click(self.window.rect.x + self.window.rect.width - 22, line.center[1])
        self.op.wait(0.8)
        for view in views:
            row = _scroll_into_view(self.op, _view_predicate(view), name=view,
                                    up=view in MBD_STANDARD_VIEWS)
            self.op.click(*row.center)
            self.op.wait(0.5)
        return self

    def pick_pmi(self, items: Sequence[str]) -> "PmiContextDialog":
        """Arm ``Select PMI`` and click the named PMI rows in the MBD Navigator."""
        line = self._find("Select PMI")
        if line is None:
            raise LookupError("Select PMI row not found")
        self.window.focus()
        self.op.wait(0.3)
        self.op.click(self.window.rect.x + self.window.rect.width - 22, line.center[1])
        self.op.wait(0.8)
        for name in items:
            row = _scroll_into_view(
                self.op,
                lambda l, n=name: _key(n) in _key(l.text) and _key(l.text) not in _CHROME,
                name=name, up=False)
            self.op.click(*row.center)
            self.op.wait(0.5)
        return self

    def _button(self, label: str):
        for line in self.lines():
            if _key(line.text) == _key(label):
                return line
        return None

    def ok(self) -> "PmiContextDialog":
        line = self._button("OK")
        if line is None:
            raise LookupError("PMI Context OK not found")
        self.op.click(*line.center)
        self.op.wait(1.5)
        return self

    def apply(self) -> "PmiContextDialog":
        line = self._button("Apply")
        if line is None:
            raise LookupError("PMI Context Apply not found")
        self.op.click(*line.center)
        self.op.wait(1.2)
        return self

    def cancel(self) -> "PmiContextDialog":
        line = self._button("Cancel")
        if line is None:
            raise LookupError("PMI Context Cancel not found")
        self.op.click(*line.center)
        self.op.wait(1.0)
        return self


def open_pmi_context(op, *, timeout: float = 12.0) -> PmiContextDialog:
    """Convenience wrapper around :meth:`PmiContextDialog.open`."""
    return PmiContextDialog.open(op, timeout=timeout)
