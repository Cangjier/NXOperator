"""Objects for the NX 2606 **Delete Face** (Synchronous Modeling) dialog.

The module wraps the Delete command (Home > Synchronous Modeling > Delete) as
objects::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_delete_face()
    dlg.type_list.set_type("Face")
    dlg.select_at(1200, 545)             # pick the face in the viewport
    dlg.settings.expand()
    dlg.settings.heal.set_checked(True)
    dlg.footer.ok()

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.
The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled ``Delete Face``.

* **Type list** - ``Face``, ``Blend``, ``Hole``, ``Blend Size`` and
  ``Show Shortcuts``.  The list changes the selection row and the extra
  size groups that appear.
* **Face** - ``Select Face (n)`` / ``Select Blend Face (n)`` / ``Select Hole
  (n)``, ``Find Clone`` and the ``Found`` list.  ``Hole`` adds ``Hole to
  Delete`` (``Select Holes by Size`` and ``Hole Size <=``); ``Blend Size``
  adds ``Blend to Delete`` (``Blend size <=``).
* **Cap Face** - ``Cap Option`` (``Face or Plane`` / ``New Plane``) and a
  cap ``Select Face (n)`` row.
* **Settings** - ``Heal``, ``Delete Partial Blend``, ``Setback``
  (``Selected Blend`` / ``Neighbor Blend``), ``Allow Partial Delete`` and,
  for ``Blend``, ``Face-Edge Blend Preference`` (``Delete as Notch`` /
  ``Delete as Cliff``).
* **Footer** - ``Preview``, ``Show Result``, ``OK``, ``Apply``, ``Cancel``.
* **Title bar** - gear menu (Delete Face (Less) / Delete Face (More),
  Hide/Show Collapsed Groups, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help (F1)), Reset, Help and Close.
* **Selection HUD** - the viewport ``Single Face`` filter and ``...``
  Options (``Chain Between``, ``Tangent Angle (Degrees)``, ``Close``).
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimFavoriteDialog,
    TrimFold,
    TrimFooter,
    TrimMenu,
    TrimValue,
    _TrimPart,
    _canonical,
    _count_of,
    _menu_key,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "DELETE_FACE_TYPES",
    "DELETE_FACE_GEAR_ITEMS",
    "DELETE_FACE_STYLES",
    "DELETE_FACE_CAP_OPTIONS",
    "DELETE_FACE_SETBACKS",
    "DELETE_FACE_BLEND_PREFERENCES",
    "DELETE_FACE_HUD_FILTERS",
    "DeleteFaceDialog",
    "DeleteFaceMenu",
    "DeleteFaceTypeList",
    "DeleteFaceSelection",
    "DeleteFaceFold",
    "DeleteFaceCheck",
    "DeleteFaceCapFace",
    "DeleteFaceSettings",
    "DeleteFaceBlendPreference",
    "DeleteFaceHoleGroup",
    "DeleteFaceBlendSizeGroup",
    "DeleteFaceFooter",
    "DeleteFaceDialogOptions",
    "DeleteFaceHud",
    "DeleteFaceOptionsDialog",
    "DeleteFaceFavoriteDialog",
]

#: The items of the Type list at the top of the dialog, in NX 2606 order.
DELETE_FACE_TYPES = ("Face", "Blend", "Hole", "Blend Size")

#: The items of the title-bar gear menu, in NX 2606 order.
DELETE_FACE_GEAR_ITEMS = (
    "Delete Face (Less)",
    "Delete Face (More)",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help (F1)",
)

DELETE_FACE_STYLES = ("Less", "More")

#: The Cap Face option dropdown values.
DELETE_FACE_CAP_OPTIONS = ("Face or Plane", "New Plane")

#: The Setback dropdown values (Delete Partial Blend).
DELETE_FACE_SETBACKS = ("Selected Blend", "Neighbor Blend")

#: The Face-Edge Blend Preference radio values (Type = Blend).
DELETE_FACE_BLEND_PREFERENCES = ("Delete as Notch", "Delete as Cliff")

#: The items of the viewport face filter dropdown, in NX 2606 order.
DELETE_FACE_HUD_FILTERS = (
    "Single Face",
    "Tangent Faces",
    "Adjacent Faces",
    "Feature Faces",
    "Region Faces",
    "Connected Blend Faces",
    "All Blend Faces",
    "Boss or Pocket Faces",
    "Rib Faces",
    "Slot Faces",
)


def _merged_label(source: Sequence["OcrLine"], label: str) -> "OcrLine | None":
    """Return a line for a label that OCR split into adjacent fragments."""
    wanted = _label_key(label)
    ordered = sorted(source, key=lambda item: (item.y, item.x))
    for first, second in zip(ordered, ordered[1:]):
        if abs(first.y - second.y) > max(first.height, second.height, 8):
            continue
        if _label_key(first.text + second.text) != wanted:
            continue
        from .operator import OcrLine

        x0 = min(first.x, second.x)
        x1 = max(first.x + first.width, second.x + second.width)
        return OcrLine(text=label, x=x0, y=min(first.y, second.y),
                       width=x1 - x0,
                       height=max(first.height, second.height))
    return None


class DeleteFaceMenu(TrimMenu):
    """Popup menu whose close clicks the opening control, not the title bar.

    The generic :class:`TrimMenu` dismisses a popup by clicking the dialog's
    title bar.  In NX 2606 clicking the Delete Face title bar can dismiss the
    command itself, so this subclass closes on the anchor instead.
    """

    def close(self) -> None:
        if not self._open:
            return
        self.dialog.op.click(*self._close_point)
        self.dialog.op.move(900, 950)
        self.dialog.op.wait(0.45)
        self._open = False


class DeleteFaceCheck(TrimCheck):
    """A Delete Face checkbox whose tick is teal (unchecked fill is pale cyan)."""

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if lines is not None:
            return super().line(lines=lines)
        for attempt in range(8):
            try:
                return super().line()
            except LookupError:
                if attempt == 7:
                    raise
                self.dialog.refresh()
                self.window = self.dialog.window
                self.op.wait(0.5)
        raise LookupError("checkbox label not found")

    def _point(self) -> tuple[int, int]:
        line = self.line()
        # The checkbox column is fixed in the docked dialog; OCR can fold the
        # checkbox glyph into the label line, which shifts line.x.
        return self.window.rect.x + 16, self.dialog._row_y(line)

    def checked(self) -> bool:
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return super().checked()
        cx, cy = self._point()
        hits = 0
        for y in range(cy - 6, cy + 7):
            for x in range(cx - 6, cx + 7):
                try:
                    r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                except Exception:
                    continue
                if r < 100 and g > 80 and b > 90 and b > r + 30:
                    hits += 1
        return hits >= 3

    def toggle(self) -> None:
        x, y = self._point()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.5)
        # Leaving the pointer on the checkbox opens a rich tooltip that covers
        # the Settings group.
        self.op.move(900, 950)
        self.op.wait(0.15)


class DeleteFaceFold(TrimFold):
    """A collapsible group in the Delete Face dialog."""

    #: Labels that may appear under a group header (the Settings group).
    _CHILD_LABELS = (
        "Cap Option",
        "Select Face",
        "Select Holes by Size",
        "Hole Size",
        "Blend size",
        "Heal",
        "Delete Partial Blend",
        "Setback",
        "Allow Partial Delete",
        "Face-Edge Blend Preference",
    )

    #: Children per group.  ``expanded`` must not mistake the open Settings
    #: group for an expanded Cap Face group.
    _CHILDREN = {
        "Cap Face": ("Cap Option", "Select Face"),
        "Settings": ("Heal", "Delete Partial Blend", "Setback",
                     "Allow Partial Delete",
                     "Face-Edge Blend Preference"),
        "Hole to Delete": ("Select Holes by Size", "Hole Size"),
        "Blend to Delete": ("Blend size",),
    }

    def __init__(self, dialog: "DeleteFaceDialog", label: str,
                 occurrence: int = 0) -> None:
        super().__init__(dialog, label, occurrence)
        self._CHILD_LABELS = self._CHILDREN.get(label, self._CHILD_LABELS)

    def exists(self) -> bool:
        try:
            self.header()
            return True
        except LookupError:
            return False

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        # The Face Finder area also has a "Settings" tab, so the collapsible
        # group header is the lowest matching label in the dialog.
        source = self.lines() if lines is None else list(lines)
        matches = self.find_all(self.label, exact=True, lines=source)
        # The Face Finder area also has a "Settings" tab, indented to the right
        # of the group headers; the group header starts near the left edge.
        matches = [item for item in matches
                   if item.x <= self.window.rect.x + 70]
        if not matches:
            merged = _merged_label(source, self.label)
            if merged is not None and merged.x <= self.window.rect.x + 70:
                return merged
            raise LookupError("Delete Face label %r not found" % self.label)
        return matches[-1]


class DeleteFaceSelection(_TrimPart):
    """A ``Select Face (n)`` / ``Select Blend Face (n)`` / ``Select Hole (n)`` row."""

    def __init__(self, dialog: "DeleteFaceDialog", label: str,
                 prefix: str | None = None, *, occurrence: int = 0,
                 after: str | None = None) -> None:
        super().__init__(dialog)
        self.label = label
        self.prefix = prefix or "".join(label.split())
        self.occurrence = occurrence
        self.after = after
        self._last: tuple[int, int] | None = None

    def row(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        if self.after is None:
            return self.find(self.label, contains=True, index=self.occurrence,
                             lines=lines)
        source = self.lines() if lines is None else list(lines)
        header = self.find(self.after, lines=source)
        wanted = _label_key(self.label)
        matches = sorted(
            [item for item in source
             if wanted in _label_key(item.text) and item.y > header.y],
            key=lambda item: (item.y, item.x))
        if not matches:
            raise LookupError("Delete Face label %r below %r not found"
                              % (self.label, self.after))
        return matches[0]

    def exists(self) -> bool:
        try:
            self.row()
            return True
        except LookupError:
            return False

    def count(self) -> int:
        return max(0, _count_of(self.row().text, self.prefix))

    def activate(self) -> None:
        line = self.row()
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Activate this picker, click a face in the viewport and read the count."""
        before = self.count()
        self.activate()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        self._last = (x, y)
        value = self.count()
        for _attempt in range(10):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def deselect_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        """Shift-click a selected face to remove it from the selection."""
        self.activate()
        self.op.modified_click(x, y, modifiers=("shift",))
        self.op.wait(max(settle, 1.0))
        return self.count()

    def clear(self) -> int:
        """Shift-click the last picked point; no-op when nothing was picked."""
        if self._last is None:
            if self.count() == 0:
                return 0
            raise RuntimeError(
                "Delete Face selection has no clear icon; pass the face point "
                "to deselect_at() or use Reset")
        return self.deselect_at(*self._last)


class DeleteFaceFound(_TrimPart):
    """The ``Found`` list under ``Find Clone``."""

    def items(self) -> list[str]:
        lines = self.lines()
        found = self.find("Found", lines=lines)
        stops = [item.y for item in lines
                 if _label_key(item.text) in {"capface", "settings",
                                              "selectface"}
                 and item.y > found.y]
        limit = min(stops) if stops else found.y + 200
        return [item.text.strip() for item in lines
                if found.y + 5 < item.y < limit and item.x >= found.x - 8
                and item.text.strip()]


class DeleteFaceHoleGroup(_TrimPart):
    """``Hole to Delete`` group shown when Type = Hole."""

    def __init__(self, dialog: "DeleteFaceDialog") -> None:
        super().__init__(dialog)
        self.fold = DeleteFaceFold(dialog, "Hole to Delete")
        self.by_size = DeleteFaceCheck(dialog, "Select Holes by Size")
        self.size = TrimValue(dialog, "Hole Size")

    def available(self) -> bool:
        return self.fold.exists()

    def size_value(self, *, attempts: int = 4) -> float | None:
        for _attempt in range(attempts):
            value = self.size.value()
            if value is not None:
                return value
            self.op.wait(0.35)
        return None

    def set_size(self, value: float | int | str) -> None:
        self.size.set(value)


class DeleteFaceBlendSizeGroup(_TrimPart):
    """``Blend to Delete`` group shown when Type = Blend Size."""

    def __init__(self, dialog: "DeleteFaceDialog") -> None:
        super().__init__(dialog)
        self.fold = DeleteFaceFold(dialog, "Blend to Delete")
        # The Type field itself reads "Blend Size" while this type is active;
        # the size row is the second match.
        self.size = TrimValue(dialog, "Blend size", occurrence=1)

    def available(self) -> bool:
        return self.fold.exists()

    def size_value(self, *, attempts: int = 4) -> float | None:
        for _attempt in range(attempts):
            value = self.size.value()
            if value is not None:
                return value
            self.op.wait(0.35)
        return None

    def set_size(self, value: float | int | str) -> None:
        self.size.set(value)


class DeleteFaceCapFace(_TrimPart):
    """``Cap Face`` group: Cap Option and a cap-face selection row."""

    def __init__(self, dialog: "DeleteFaceDialog") -> None:
        super().__init__(dialog)
        self.fold = DeleteFaceFold(dialog, "Cap Face")
        self.option = TrimChoice(dialog, "Cap Option", DELETE_FACE_CAP_OPTIONS)
        self.face = DeleteFaceSelection(dialog, "Select Face", after="Cap Option")

    def available(self) -> bool:
        return self.fold.exists()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def option_value(self) -> str | None:
        self.expand()
        return self.option.mode()

    def set_option(self, name: str) -> None:
        self.expand()
        self.option.set_mode(name)
        self.op.wait(0.6)

    def select_face_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        self.expand()
        return self.face.select_at(x, y, settle=settle)

    def activate_specify_plane(self) -> "DeleteFaceCapFace":
        """Choose ``New Plane`` and activate the ``Specify Plane`` picker.

        NX 2606 defines the cap plane inline: the row opens a viewport HUD
        (``Single Face`` / ``Connected Blend Faces``) instead of a separate
        Plane dialog.
        """
        self.expand()
        if self.option_value() != "New Plane":
            self.set_option("New Plane")
        line = self.find("Specify Plane")
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(0.8)
        return self

    def specify_plane_at(self, x: int, y: int, *, settle: float = 1.0) -> None:
        """Activate ``Specify Plane`` and pick the defining object in the viewport."""
        self.activate_specify_plane()
        self.op.click(x, y)
        self.op.wait(settle)

    def new_plane(self) -> "DeleteFaceCapFace":
        """Alias of :meth:`activate_specify_plane`."""
        return self.activate_specify_plane()


class DeleteFaceBlendPreference(_TrimPart):
    """``Face-Edge Blend Preference`` radios (Type = Blend)."""

    OPTIONS = DELETE_FACE_BLEND_PREFERENCES

    def __init__(self, dialog: "DeleteFaceDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label

    def _point_for(self, option: str) -> tuple[int, int, "OcrLine"]:
        line = self.find(option)
        # The radio circles sit in a column at about x + 27, while the labels
        # start at x + 33.
        return (self.window.rect.x + 27, self.dialog._row_y(line), line)

    def _selected(self, option: str) -> bool:
        x, y, _line = self._point_for(option)
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            return False
        hits = 0
        for yy in range(y - 6, y + 7):
            for xx in range(x - 6, x + 7):
                try:
                    r, g, b = shot.pixel(xx - shot.rect.x, yy - shot.rect.y)
                except Exception:
                    continue
                if r < 100 and g > 80 and b > 90 and b > r + 30:
                    hits += 1
        return hits >= 3

    def value(self, *, attempts: int = 3) -> str | None:
        for _attempt in range(attempts):
            try:
                self.find(self.label)
            except LookupError:
                self.op.wait(0.35)
                continue
            for option in self.OPTIONS:
                try:
                    if self._selected(option):
                        return option
                except LookupError:
                    continue
            self.op.wait(0.35)
        return None

    def set_mode(self, name: str) -> None:
        match = _canonical(name, self.OPTIONS)
        if match is None:
            raise ValueError("unknown Delete Face blend preference: %r" % name)
        if self.value() == match:
            return
        x, y, _line = self._point_for(match)
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(0.5)
        self.op.move(900, 950)
        self.op.wait(0.1)


class DeleteFaceSettings(_TrimPart):
    """Settings group: Heal, Delete Partial Blend, Setback, Allow Partial
    Delete and Face-Edge Blend Preference."""

    def __init__(self, dialog: "DeleteFaceDialog") -> None:
        super().__init__(dialog)
        self.fold = DeleteFaceFold(dialog, "Settings")
        self.heal = DeleteFaceCheck(dialog, "Heal")
        self.delete_partial_blend = DeleteFaceCheck(
            dialog, "Delete Partial Blend")
        self.setback = TrimChoice(dialog, "Setback", DELETE_FACE_SETBACKS)
        self.allow_partial_delete = DeleteFaceCheck(
            dialog, "Allow Partial Delete")
        self.face_edge_blend_preference = DeleteFaceBlendPreference(
            dialog, "Face-Edge Blend Preference")

    def available(self) -> bool:
        return self.fold.exists()

    def expanded(self) -> bool:
        return self.fold.expanded()

    def expand(self) -> None:
        self.fold.expand()

    def collapse(self) -> None:
        self.fold.collapse()

    def toggle(self) -> None:
        self.fold.toggle()

    def setback_value(self) -> str | None:
        self.expand()
        return self.setback.mode()

    def set_setback(self, name: str) -> None:
        self.expand()
        self.setback.set_mode(name)

    def blend_preference(self) -> str | None:
        self.expand()
        return self.face_edge_blend_preference.value()

    def set_blend_preference(self, name: str) -> None:
        self.expand()
        self.face_edge_blend_preference.set_mode(name)


class DeleteFaceTypeList(_TrimPart):
    """The Type list at the top of the dialog."""

    def current(self) -> str | None:
        lines = self.lines()
        rect = self.window.rect
        matches = [item for item in lines
                   if rect.y + 28 <= item.y <= rect.y + 60
                   and item.x > rect.x + 15]
        matches.sort(key=lambda item: item.y)
        for item in matches:
            value = _canonical(item.text, DELETE_FACE_TYPES)
            if value is not None:
                return value
        return None

    def open_menu(self) -> TrimMenu:
        self.window.focus()
        self.op.click(self.window.rect.x + 232, self.window.rect.y + 48)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        rect = self.window.rect
        known = {_label_key(name) for name in DELETE_FACE_TYPES}
        known.update({"showshortcuts", "hideshortcuts"})
        popup: list["OcrLine"] = []
        for _attempt in range(2):
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if rect.x - 70 <= item.x <= rect.x + 260
                     and rect.y + 52 <= item.y <= rect.y + 220
                     and _label_key(item.text) in known]
            popup.sort(key=lambda item: (item.y, item.x))
            if popup:
                break
            self.op.wait(0.4)
        if not popup:
            raise LookupError("Delete Face Type menu did not open")
        return DeleteFaceMenu(self.dialog, rect.y + 52, popup,
                        (rect.x + 232, rect.y + 48))

    def set_type(self, name: str) -> None:
        match = _canonical(name, DELETE_FACE_TYPES)
        if match is None:
            raise ValueError("unknown Delete Face type: %r" % name)
        if self.current() == match:
            return
        self.open_menu().choose(match)
        self.op.wait(1.0)
        self.dialog.refresh()

    set = set_type

    def shortcuts_shown(self) -> bool:
        """True when the Type menu currently offers ``Hide Shortcuts``."""
        menu = self.open_menu()
        try:
            keys = {_menu_key(item) for item in menu.items}
            return _menu_key("Hide Shortcuts") in keys
        finally:
            menu.close()

    def toggle_shortcuts(self) -> None:
        menu = self.open_menu()
        keys = {_menu_key(item): item for item in menu.items}
        for name in ("Show Shortcuts", "Hide Shortcuts"):
            if _menu_key(name) in keys:
                menu.choose(name)
                self.op.wait(0.6)
                return
        menu.close()
        raise LookupError("Delete Face shortcuts item not found")


class DeleteFaceFavoriteDialog(TrimFavoriteDialog):
    """The ``Save Favorite As`` window opened from the gear menu."""

    TITLE = "Save Favorite As"


class DeleteFaceFooter(TrimFooter):
    """Footer: Preview, Show Result, OK, Apply, Cancel."""

    def _click_and_wait(self, label: str, *, closes: bool,
                        timeout: float = 60.0) -> None:
        line = self.find(label)
        point = line.center
        self.window.focus()
        self.op.click(*point)
        deadline = time.time() + timeout
        started = False
        while time.time() < deadline:
            titles = {w.title for w in windows() if w.process == "ugraf.exe"}
            if "Work in Progress" in titles:
                started = True
            if closes and "Delete Face" not in titles:
                self.op.wait(0.6)
                return
            if not closes and not titles & {"Delete Face", "Work in Progress"}:
                self.op.wait(0.6)
                return
            if not closes and started and "Work in Progress" not in titles:
                self.op.wait(0.6)
                return
            time.sleep(0.4)
        if closes:
            raise RuntimeError(
                "Delete Face OK did not finish; windows: %s"
                % sorted(w.title for w in windows()
                         if w.process == "ugraf.exe"))

    def ok(self, *, timeout: float = 90.0) -> None:
        self._click_and_wait("OK", closes=True, timeout=timeout)

    def apply(self, *, timeout: float = 90.0) -> None:
        self._click_and_wait("Apply", closes=False, timeout=timeout)

    def cancel(self) -> None:
        line = self.find("Cancel")
        self.window.focus()
        self.op.click(*line.center)
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if not any(w.process == "ugraf.exe"
                       and w.title.strip() == "Delete Face"
                       for w in windows()):
                self.op.wait(0.5)
                return
            time.sleep(0.3)
        raise RuntimeError("Delete Face Cancel did not close the dialog")


class DeleteFaceDialogOptions:
    """Title-bar gear menu and the Reset / Help / Close icons."""

    def __init__(self, dialog: "DeleteFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def _rebind(self) -> None:
        self.dialog.refresh()
        self.op = self.dialog.op

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        # In this dialog the gear sits at the left of the title bar.
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        rect = window.rect
        known = {_label_key(name) for name in DELETE_FACE_GEAR_ITEMS}
        known.update({"dialogoptions", "savefavoriteas", "collapsedialog",
                      "reset", "help", "help(f1)"})
        popup: list["OcrLine"] = []
        for _attempt in range(2):
            full = self.op.ocr(full_screen=True)
            popup = [item for item in full
                     if rect.x - 60 <= item.x <= rect.x + 260
                     and rect.y + 20 <= item.y <= rect.y + 400
                     and _label_key(item.text) in known]
            popup.sort(key=lambda item: (item.y, item.x))
            if popup:
                break
            self.op.wait(0.4)
        if not popup:
            raise LookupError("Delete Face Dialog Options menu did not open")
        return DeleteFaceMenu(self.dialog, rect.y, popup, point)

    def toggle_collapsed_groups(self) -> None:
        menu = self.open_menu()
        keys = [_menu_key(item) for item in menu.items]
        for name in ("Hide Collapsed Groups", "Show Collapsed Groups"):
            if _menu_key(name) in keys:
                menu.choose(name)
                return
        menu.close()

    def save_favorite(self) -> DeleteFaceFavoriteDialog | None:
        self.open_menu().choose("Save Favorite")
        self.op.wait(1.2)
        try:
            win = self.op.find_window(DeleteFaceFavoriteDialog.TITLE,
                                      exact=True, timeout=1.5)
        except LookupError:
            return None
        return DeleteFaceFavoriteDialog(self.dialog, win)

    def save_favorite_as(self) -> DeleteFaceFavoriteDialog:
        self.open_menu().choose("Save Favorite As")
        win = self.op.find_window(DeleteFaceFavoriteDialog.TITLE,
                                  exact=True, timeout=3.0)
        return DeleteFaceFavoriteDialog(self.dialog, win)

    def style(self) -> str:
        """Return ``"Less"`` or ``"More"`` from the dialog's visible controls."""
        self._rebind()
        return "Less" if not self.dialog.settings.available() else "More"

    def set_style(self, style: str) -> None:
        match = _canonical(style, DELETE_FACE_STYLES)
        if match is None:
            raise ValueError("unknown Delete Face dialog style: %r" % style)
        menu = self.open_menu()
        try:
            menu.choose("Delete Face (%s)" % match)
        except LookupError:
            rectangle = self.dialog.window.rect
            y = rectangle.y + (51 if match == "Less" else 69)
            self.op.click(rectangle.x + 92, y)
            menu._open = False
        self.op.wait(0.8)

    def collapsed(self) -> bool:
        self._rebind()
        return self.dialog.window.rect.height < 100

    def collapse(self) -> None:
        self.open_menu().choose("Collapse Dialog")
        self.op.wait(0.6)

    def expand(self) -> None:
        if not self.collapsed():
            return
        self.dialog.window.focus()
        rect = self.dialog.window.rect
        self.op.double_click(rect.x + rect.width // 2, rect.y + 12)
        self.op.wait(0.8)
        self.dialog.refresh()

    def reset(self) -> None:
        self.open_menu().choose("Reset")
        self.op.wait(0.8)
        self.dialog.refresh()

    def help(self) -> None:
        self.open_menu().choose("Help")
        self.op.wait(1.5)

    def _title_lines(self) -> list["OcrLine"]:
        self._rebind()
        rect = self.dialog.window.rect
        lines = self.dialog.read_lines()
        return [item for item in lines if item.y <= rect.y + 28]

    def close_titlebar(self) -> None:
        line = next((item for item in sorted(self._title_lines(),
                                             key=lambda i: i.x)
                     if item.text.strip() in ("X", "x", "×", "✕", "✖")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            window.rect.x + window.rect.width - 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)

    def help_titlebar(self) -> None:
        rect = self.dialog.window.rect
        line = next((item for item in self._title_lines()
                     if item.text.strip() in ("?", "？")), None)
        window = self.dialog.window
        window.focus()
        point = line.center if line is not None else (
            rect.x + rect.width - 40, rect.y + 12)
        self.op.click(*point)
        self.op.wait(1.0)

    def close(self) -> None:
        self.close_titlebar()


class DeleteFaceOptionsDialog:
    """The HUD ``...`` selection Options window."""

    def __init__(self, hud: "DeleteFaceHud", window: Window) -> None:
        self.hud = hud
        self.op = hud.op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return self.op.ocr(window=self.window)

    def texts(self) -> list[str]:
        return [line.text.strip() for line in self.lines() if line.text.strip()]

    def close(self) -> None:
        if not any(w.process == "ugraf.exe" and w.title.strip() == "Options"
                   for w in windows()):
            return
        try:
            line = self.op.find_ocr_line("Close", window=self.window,
                                         exact=True, timeout=1.5)
            self.op.click(*line.center)
        except LookupError:
            self.op.chord("escape")
        self.op.wait(0.6)

    def set_tangent_angle(self, value: float | int | str) -> None:
        """Fill ``Tangent Angle (Degrees)`` (default 0.5000)."""
        line = next((item for item in self.lines()
                     if "Tangent Angle" in item.text), None)
        if line is None:
            raise LookupError("Tangent Angle row not found")
        self.window.focus()
        self.op.double_click(self.window.rect.x + 250,
                             line.y + max(4, line.height // 2))
        self.op.wait(0.12)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
        self.op.type_text(str(value))
        self.op.wait(0.1)
        self.op.chord("enter")
        self.op.wait(0.3)


class DeleteFaceHud:
    """The viewport selection HUD shown while the Face row is active."""

    FILTER_KEYS = {_label_key(name) for name in DELETE_FACE_HUD_FILTERS}

    def __init__(self, dialog: "DeleteFaceDialog") -> None:
        self.dialog = dialog
        self.op = dialog.op

    def line(self, *, full_screen: bool = True) -> "OcrLine":
        lines = self.op.ocr(full_screen=full_screen)
        matches = [item for item in lines
                   if _label_key(item.text) in self.FILTER_KEYS]
        if not matches:
            raise LookupError("Delete Face selection HUD not visible")
        matches.sort(key=lambda item: (item.y, item.x))
        return matches[0]

    def visible(self) -> bool:
        try:
            self.line()
            return True
        except LookupError:
            return False

    def current(self) -> str | None:
        line = self.line()
        return _canonical(line.text, DELETE_FACE_HUD_FILTERS) or line.text.strip()

    def open_filter_menu(self) -> TrimMenu:
        line = self.line()
        point = line.center
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        popup = [item for item in full
                 if line.x - 80 <= item.x <= line.x + 320
                 and line.y + 8 <= item.y <= line.y + 260
                 and _label_key(item.text) in self.FILTER_KEYS]
        popup.sort(key=lambda item: (item.y, item.x))
        if not popup:
            raise LookupError("Delete Face face filter menu did not open")
        return DeleteFaceMenu(self.dialog, line.y, popup, point)

    def set_filter(self, name: str) -> None:
        match = _canonical(name, DELETE_FACE_HUD_FILTERS)
        if match is None:
            raise ValueError("unknown Delete Face face filter: %r" % name)
        self.open_filter_menu().choose(match)
        self.op.wait(0.6)

    def open_options(self) -> DeleteFaceOptionsDialog:
        """Open the ``...`` selection options window of the HUD."""
        line = self.line()
        self.op.click(line.x + line.width + 100, line.y + line.height // 2)
        self.op.wait(1.0)
        deadline = time.time() + 30.0
        win = None
        while time.time() < deadline:
            win = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() == "Options"), None)
            if win is not None:
                break
            time.sleep(0.4)
        if win is None:
            raise RuntimeError("Delete Face HUD Options window did not appear")
        return DeleteFaceOptionsDialog(self, win)


class DeleteFaceDialog:
    """The whole NX Delete Face dialog and its group objects."""

    TITLE = "Delete Face"

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type_list = DeleteFaceTypeList(self)
        self.face = DeleteFaceSelection(self, "Select Face")
        self.blend_face = DeleteFaceSelection(self, "Select Blend Face")
        self.hole_face = DeleteFaceSelection(self, "Select Hole")
        self.find_clone = DeleteFaceCheck(self, "Find Clone")
        self.found = DeleteFaceFound(self)
        self.hole_group = DeleteFaceHoleGroup(self)
        self.blend_size_group = DeleteFaceBlendSizeGroup(self)
        self.cap_face = DeleteFaceCapFace(self)
        self.settings = DeleteFaceSettings(self)
        self.preview = DeleteFaceCheck(self, "Preview")
        self.footer = DeleteFaceFooter(self)
        self.dialog_options = DeleteFaceDialogOptions(self)
        self.hud = DeleteFaceHud(self)

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 3.0) -> "DeleteFaceDialog":
        """Return the open Delete Face dialog, opening the command when needed."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            opened = False
            try:
                op.invoke_search_command("Delete Face")
                opened = True
            except Exception:
                opened = False
            deadline = time.time() + 2.5
            while time.time() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.25)
            if existing is None:
                # The command search does not always resolve this command; the
                # Home > Synchronous Modeling > Delete ribbon tile sits at a
                # fixed offset of the Modeling window.
                main = op.focus()
                try:
                    op.click(main.rect.x + 780, main.rect.y + 101)
                except Exception:
                    pass
                deadline = time.time() + max(timeout, 10.0)
                while time.time() < deadline:
                    existing = next((w for w in windows()
                                     if w.process == "ugraf.exe"
                                     and w.title.strip() == cls.TITLE), None)
                    if existing is not None:
                        break
                    time.sleep(0.3)
            if existing is None and not opened:
                raise RuntimeError("Delete Face dialog did not appear")
        if existing is None:
            raise RuntimeError("Delete Face dialog did not appear")
        existing.focus()
        op.wait(0.4)
        return cls(op, existing)

    def exists(self) -> bool:
        return any(w.process == "ugraf.exe" and w.title.strip() == self.TITLE
                   for w in windows())

    def refresh(self) -> None:
        self.window = self.op.find_window(self.TITLE, exact=True, timeout=3.0)

    def focus(self) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)

    def read_lines(self) -> list["OcrLine"]:
        lines: list["OcrLine"] = []
        for _attempt in range(3):
            self.refresh()
            lines = self.op.ocr(window=self.window)
            if len(lines) >= 3:
                return lines
            self.op.wait(0.3)
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for attempt in range(3 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or attempt == 2:
                break
            self.op.wait(0.35)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("Delete Face label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def style(self) -> str:
        return self.dialog_options.style()

    def set_style(self, style: str) -> None:
        self.dialog_options.set_style(style)

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self) -> DeleteFaceFavoriteDialog | None:
        return self.dialog_options.save_favorite()

    def save_favorite_as(self) -> DeleteFaceFavoriteDialog:
        return self.dialog_options.save_favorite_as()

    def collapsed(self) -> bool:
        return self.dialog_options.collapsed()

    def collapse_dialog(self) -> None:
        self.dialog_options.collapse()

    def expand_dialog(self) -> None:
        self.dialog_options.expand()

    def reset(self) -> None:
        self.dialog_options.reset()

    def help(self) -> None:
        self.dialog_options.help()

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    # -------------------------------------------------------------- helpers
    def current_type(self) -> str | None:
        return self.type_list.current()

    def set_type(self, name: str) -> None:
        self.type_list.set_type(name)

    def toggle_shortcuts(self) -> None:
        self.type_list.toggle_shortcuts()

    def selection(self) -> DeleteFaceSelection:
        """The selection row of the current Type."""
        current = self.current_type()
        if current in ("Blend", "Blend Size"):
            return self.blend_face
        if current == "Hole":
            return self.hole_face
        return self.face

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.selection().select_at(x, y, settle=settle)

    def deselect_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        return self.selection().deselect_at(x, y, settle=settle)

    def expand_settings(self) -> None:
        self.settings.expand()

    def collapse_settings(self) -> None:
        self.settings.collapse()

    def expand_cap_face(self) -> None:
        self.cap_face.expand()

    def collapse_cap_face(self) -> None:
        self.cap_face.collapse()

    def heal(self) -> bool:
        self.settings.expand()
        return self.settings.heal.checked()

    def set_heal(self, state: bool) -> None:
        self.settings.expand()
        self.settings.heal.set_checked(state)

    def delete_partial_blend(self) -> bool:
        self.settings.expand()
        return self.settings.delete_partial_blend.checked()

    def set_delete_partial_blend(self, state: bool) -> None:
        self.settings.expand()
        self.settings.delete_partial_blend.set_checked(state)

    def allow_partial_delete(self) -> bool:
        self.settings.expand()
        return self.settings.allow_partial_delete.checked()

    def set_allow_partial_delete(self, state: bool) -> None:
        self.settings.expand()
        self.settings.allow_partial_delete.set_checked(state)

    def preview_enabled(self) -> bool:
        return self.preview.checked()

    def toggle_preview(self) -> None:
        self.preview.toggle()

    def show_result(self) -> None:
        self.footer.show_result()

    def ok(self, *, timeout: float = 90.0) -> None:
        self.footer.ok(timeout=timeout)

    def apply(self, *, timeout: float = 90.0) -> None:
        self.footer.apply(timeout=timeout)

    def cancel(self) -> None:
        self.footer.cancel()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        """Save a screenshot of the dialog (or of the whole desktop)."""
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)

