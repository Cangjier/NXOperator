"""Objects for the NX 2606 CAM **Create Geometry** command and its MCS dialog.

NX 2606 Manufacturing -> Home -> Insert -> **Create Geometry** opens a small
docked window at the top right (title ``Create Geometry``, 322x505 on a
1832x1026 desktop) with

* **Type** - a dropdown of 16 CAM geometry types (``mill_planar``,
  ``hole_making``, ``mill_contour``, ``mill_rotary``, ``mill_multi-axis``,
  ``mill_multi_blade``, ``generic_motion``, ``turning``, ``centerline``,
  ``multi_axis_deposition``, ``fixed_axis_deposition``, ``probing``,
  ``inspection``, ``robot``, ``cam_test_new``, ``cam_legacy``) plus
  ``Browse ...`` (a *Template part* file picker).
* **Geometry Subtype** - icon-only buttons whose names are shown on hover.
  For ``mill_planar`` with the default template part they are ``MCS``,
  ``WORKPIECE``, ``MILL_TURN_WORKPIECE``, ``MILL_AREA``, ``MILL_BND`` and
  ``MILL_TEXT``.  Selecting a subtype rewrites the default *System Name*,
  *User-defined Name* and *Location*.
* **Location** - ``Geometry`` dropdown (``GEOMETRY``, ``MCS_LOCAL``,
  ``MCS_MAIN``, ``NONE``, ``WORKPIECE``).
* **Name** - editable ``System Name`` and ``User-defined Name`` fields.
* **OK / Apply / Cancel**.

Switching to a type whose template has no geometry-group templates raises the
message box ``Template file does not contain any geometry group templates. Do
you want to use the default template part instead?`` (OK loads the default
template part; Cancel keeps the selected type with the subtypes available in
the current template).

``OK`` with the ``MCS`` subtype creates the geometry and, after several
seconds, opens the separate **MCS** dialog (title ``MCS``, 587x573) with the
pages *Main*, *Settings*, *Description* and *Options*; ``OK`` with
``WORKPIECE`` opens the **Workpiece** dialog.  ``CreateGeometryDialog.ok()``
returns the follow-up dialog when one appears.

Example::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    dlg = op.open_create_geometry()
    print(dlg.type.value())                     # "mill_planar"
    print(dlg.subtype.available())              # ["MCS", "WORKPIECE", ...]
    dlg.subtype.select("WORKPIECE")
    print(dlg.location.value())                 # "GEOMETRY"
    dlg.name.system_name.set("WP_OP10")
    mcs = dlg.ok()                              # opens the MCS dialog
    mcs.show_page("Settings")
    mcs.settings.from_point.point_option.select("Specify")
    mcs.footer.cancel()

Every method drives the visible NX dialog with OCR and real pointer/keyboard
input; no NX SDK is used.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator, OcrLine

__all__ = [
    "CREATE_GEOMETRY_TITLE",
    "CREATE_GEOMETRY_TYPES",
    "CREATE_GEOMETRY_SUBTYPES",
    "CREATE_GEOMETRY_SUBTYPE_DEFAULTS",
    "CREATE_GEOMETRY_LOCATIONS",
    "CREATE_GEOMETRY_TEMPLATE_ERROR",
    "MCS_TITLE",
    "MCS_PAGES",
    "MCS_PURPOSES",
    "MCS_SPECIAL_OUTPUTS",
    "MCS_CLEARANCE_OPTIONS",
    "MCS_TOOL_AXES",
    "MCS_LOWER_LIMIT_OPTIONS",
    "MCS_POINT_OPTIONS",
    "CreateGeometryField",
    "CreateGeometryChoice",
    "CreateGeometryType",
    "CreateGeometryLocation",
    "CreateGeometrySubtype",
    "CreateGeometryName",
    "CreateGeometryFooter",
    "CreateGeometryDialog",
    "McsChoice",
    "McsField",
    "McsPointGroup",
    "McsSettingsPage",
    "McsMainPage",
    "McsDescriptionPage",
    "McsOptionsPage",
    "McsFooter",
    "McsDialog",
    "WorkpieceDialog",
    "CreateGeometryPrompt",
    "open_create_geometry",
    "open_mcs",
    "open_workpiece",
]

CREATE_GEOMETRY_TITLE = "Create Geometry"
CREATE_GEOMETRY_TYPES = (
    "mill_planar",
    "hole_making",
    "mill_contour",
    "mill_rotary",
    "mill_multi-axis",
    "mill_multi_blade",
    "generic_motion",
    "turning",
    "centerline",
    "multi_axis_deposition",
    "fixed_axis_deposition",
    "probing",
    "inspection",
    "robot",
    "cam_test_new",
    "cam_legacy",
)
CREATE_GEOMETRY_BROWSE = "Browse ..."
CREATE_GEOMETRY_SUBTYPES = (
    "MCS",
    "WORKPIECE",
    "MILL_TURN_WORKPIECE",
    "MILL_AREA",
    "MILL_BND",
    "MILL_TEXT",
)
#: Defaults observed when the **default template part** is loaded after a
#: Template error prompt (Location Geometry, System Name, User-defined Name).
CREATE_GEOMETRY_SUBTYPE_DEFAULTS = {
    "MCS": ("GEOMETRY", "MCS", "MCS"),
    "WORKPIECE": ("GEOMETRY", "WORKPIECE_1", "Workpiece 1"),
    "MILL_TURN_WORKPIECE": ("GEOMETRY", "MILL_TURN_WORKPIECE", "Mill Turn Workpiece"),
    "MILL_AREA": ("GEOMETRY", "MILL_AREA", "Mill Area"),
    "MILL_BND": ("MCS_LOCAL", "MILL_BND", "Mill Bnd"),
    "MILL_TEXT": ("MCS_LOCAL", "MILL_TEXT", "Mill Text"),
}
CREATE_GEOMETRY_LOCATIONS = (
    "GEOMETRY",
    "MCS_LOCAL",
    "MCS_MAIN",
    "NONE",
    "WORKPIECE",
)
CREATE_GEOMETRY_TEMPLATE_ERROR = (
    "Template file does not contain any geometry group templates"
)
#: Icon-only subtype button offsets (dx, dy) inside the Create Geometry window
#: for the ``mill_planar`` subtype order (hovered tooltips gave the names).
CREATE_GEOMETRY_SUBTYPE_POINTS = {
    "MCS": (68, 152),
    "WORKPIECE": (130, 152),
    "MILL_TURN_WORKPIECE": (195, 152),
    "MILL_AREA": (257, 152),
    "MILL_BND": (95, 212),
    "MILL_TEXT": (138, 215),
}
CREATE_GEOMETRY_SUBTYPE_INDEX_POINTS = (
    (68, 152),
    (130, 152),
    (195, 152),
    (257, 152),
    (95, 212),
    (138, 215),
)

MCS_TITLE = "MCS"
MCS_PAGES = ("Main", "Settings", "Description", "Options")
MCS_PAGE_MARKERS = {
    "Main": "Machine Coordinate System",
    "Settings": "Lower Limit Plane",
    "Description": "Description",
    "Options": "Layout Name",
}
MCS_PURPOSES = ("Local", "Main")
MCS_SPECIAL_OUTPUTS = (
    "None",
    "Use Main MCS",
    "CSYS Rotation",
    "Use Inherited MCS",
)
MCS_CLEARANCE_OPTIONS = (
    "Use Inherited",
    "None",
    "Automatic Plane",
    "Plane",
    "Point",
    "Bounding Cylinder",
    "Cylinder",
    "Sphere",
    "Bounding Box",
    "Body",
)
MCS_TOOL_AXES = ("+Z of MCS", "Fixed Axis", "All Axes")
MCS_LOWER_LIMIT_OPTIONS = ("None", "Plane")
MCS_POINT_OPTIONS = ("None", "Specify")


class CreateGeometryPrompt(RuntimeError):
    """The Template error message box is showing."""


def _key(text: str) -> str:
    """Normalise OCR text for tolerant comparison (keeps ``+`` and ``%``)."""
    return re.sub(r"[^a-z0-9+%]+", "", (text or "").lower())


class _Part:
    def __init__(self, dialog) -> None:
        self.dialog = dialog
        self.op = dialog.op
        self.window = dialog.window

    def lines(self) -> list["OcrLine"]:
        return self.dialog.lines()


# ---------------------------------------------------------------------------
# Create Geometry dialog
# ---------------------------------------------------------------------------


class CreateGeometryField(_Part):
    """An editable text field anchored by the OCR label above it."""

    def __init__(self, dialog: "CreateGeometryDialog", label: str, *,
                 x_offset: int = 150) -> None:
        super().__init__(dialog)
        self.label = label
        self.x_offset = x_offset

    def _lab(self) -> "OcrLine | None":
        wanted = _key(self.label)
        return next((line for line in self.lines()
                     if _key(line.text) == wanted
                     and line.x < self.window.rect.x + 160), None)

    def _value_line(self) -> "OcrLine | None":
        lab = self._lab()
        if lab is None:
            return None
        rect = self.window.rect
        cand = [line for line in self.lines()
                if rect.x + 5 <= line.x < rect.x + 180
                and lab.y + 8 <= line.y <= lab.y + 46]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def value(self) -> str:
        line = self._value_line()
        if line is None:
            raise LookupError("Create Geometry field not found: %r" % self.label)
        return line.text.strip()

    def click(self, *, settle: float = 0.5) -> None:
        line = self._value_line()
        if line is None:
            raise LookupError("Create Geometry field not found: %r" % self.label)
        self.op.click(int(self.window.rect.x + self.x_offset), int(line.center[1]))
        self.op.wait(settle)

    def set(self, text: str, *, settle: float = 0.8) -> None:
        self.click(settle=0.4)
        self.op.chord("home")
        self.op.wait(0.05)
        self.op.chord("shift+end")
        self.op.wait(0.05)
        self.op.chord("delete")
        self.op.wait(0.1)
        self.op.type_text(str(text))
        self.op.wait(0.25)
        self.op.chord("tab")
        self.op.wait(settle)


class CreateGeometryChoice(_Part):
    """A dropdown in the Create Geometry window anchored by ``label``."""

    def __init__(self, dialog: "CreateGeometryDialog", label: str,
                 options: Sequence[str] = ()) -> None:
        super().__init__(dialog)
        self.label = label
        self.options = tuple(options)
        self._option_keys = {_key(item): item for item in self.options}

    def _lab(self) -> "OcrLine | None":
        wanted = _key(self.label)
        return next((line for line in self.lines()
                     if _key(line.text) == wanted
                     and line.x < self.window.rect.x + 160), None)

    def _value_line(self) -> "OcrLine | None":
        lab = self._lab()
        if lab is None:
            return None
        rect = self.window.rect
        cand = [line for line in self.lines()
                if line.x > rect.x + 140 and line.x < rect.x + 300
                and lab.y - 14 <= line.y <= lab.y + 22]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def value(self) -> str:
        line = self._value_line()
        if line is None:
            raise LookupError("Create Geometry choice not found: %r" % self.label)
        return self._option_keys.get(_key(line.text), line.text.strip())

    def _open(self) -> "OcrLine":
        line = self._value_line()
        if line is None:
            raise LookupError("Create Geometry choice not found: %r" % self.label)
        self.op.click(int(self.window.rect.x + 294), int(line.center[1]))
        self.op.wait(0.9)
        return line

    @staticmethod
    def _is_button(text: str) -> bool:
        return _key(text) in ("ok", "apply", "cancel", "browse")

    def _items(self, *, below: int) -> list["OcrLine"]:
        rect = self.window.rect
        rows = [line for line in self.op.ocr(full_screen=True)
                if rect.x + 140 < line.x < rect.x + 300
                and below + 4 < line.y < below + 300
                and line.text.strip() and not self._is_button(line.text)]
        return sorted(rows, key=lambda item: item.y)

    def options_(self) -> list[str]:
        """Open the dropdown, read its items and close it again."""
        line = self._open()
        try:
            return [self._option_keys.get(_key(item.text), item.text.strip())
                    for item in self._items(below=line.y)]
        finally:
            self.op.click(*line.center)
            self.op.wait(0.6)

    def select(self, name: str, *, settle: float = 1.0) -> None:
        wanted = _key(name)
        line = self._open()
        hit = [item for item in self._items(below=line.y)
               if _key(item.text) == wanted]
        if not hit:
            self.op.click(*line.center)
            self.op.wait(0.4)
            raise LookupError("option %r not found in %s dropdown" % (name, self.label))
        self.op.click(*hit[0].center)
        self.op.wait(settle)


class CreateGeometryType(_Part):
    """The ``Type`` combo of the Create Geometry dialog."""

    def __init__(self, dialog: "CreateGeometryDialog") -> None:
        super().__init__(dialog)

    def _combo_line(self) -> "OcrLine | None":
        rect = self.window.rect
        cand = [line for line in self.lines()
                if rect.x + 10 <= line.x < rect.x + 150
                and rect.y + 50 <= line.y < rect.y + 90]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def value(self) -> str:
        line = self._combo_line()
        if line is None:
            raise LookupError("Create Geometry Type combo not found")
        return line.text.strip()

    def _open(self) -> "OcrLine":
        line = self._combo_line()
        if line is None:
            raise LookupError("Create Geometry Type combo not found")
        self.op.click(int(self.window.rect.x + 294), int(line.center[1]))
        self.op.wait(0.9)
        return line

    def _item_lines(self, below: int) -> list["OcrLine"]:
        rect = self.window.rect
        want = {_key(item) for item in CREATE_GEOMETRY_TYPES}
        rows = [line for line in self.op.ocr(full_screen=True)
                if rect.x + 5 <= line.x < rect.x + 220
                and line.y > below + 4 and line.y < below + 420
                and _key(line.text) in want]
        return sorted(rows, key=lambda item: item.y)

    def _items(self, below: int) -> list[str]:
        want = {_key(item): item for item in CREATE_GEOMETRY_TYPES}
        return [want[_key(item.text)] for item in self._item_lines(below)]

    def options(self) -> list[str]:
        line = self._open()
        try:
            return self._items(below=line.y)
        finally:
            self.op.click(*line.center)
            self.op.wait(0.6)

    def template_error_showing(self) -> bool:
        return any(CREATE_GEOMETRY_TEMPLATE_ERROR in line.text
                   for line in self.op.ocr(full_screen=True))

    def _answer_prompt(self, accept: bool) -> None:
        lines = self.op.ocr(full_screen=True)
        label = "OK" if accept else "Cancel"
        hits = [line for line in lines if _key(line.text) == _key(label)]
        if not hits:
            raise LookupError("Template error %s button not found" % label)
        hit = max(hits, key=lambda item: item.y)
        self.op.click(*hit.center)
        self.op.wait(4.0 if accept else 2.0)

    def select(self, name: str, *, default_template: bool | None = None,
               settle: float = 2.5) -> None:
        """Pick a Type.

        When the *Template error* prompt appears, ``default_template=True``
        answers OK (load the default template part), ``False`` answers Cancel
        (keep the type with the current template) and ``None`` raises
        :class:`CreateGeometryPrompt`.
        """
        if name not in CREATE_GEOMETRY_TYPES:
            raise ValueError("unknown Create Geometry type: %r" % name)
        line = self._open()
        hit = [item for item in self._item_lines(below=line.y)
               if _key(item.text) == _key(name)]
        if not hit:
            self.op.click(*line.center)
            self.op.wait(0.4)
            raise LookupError("Create Geometry type not found: %r" % name)
        self.op.move(*hit[0].center)
        self.op.wait(0.3)
        self.op.click(*hit[0].center)
        self.op.wait(3.0)
        if self.template_error_showing():
            if default_template is None:
                raise CreateGeometryPrompt(
                    "Template error prompt is showing; answer it with "
                    "dlg.type.answer_prompt(True/False) or pass "
                    "default_template=True/False")
            self._answer_prompt(bool(default_template))
        self.op.wait(settle)

    def answer_prompt(self, accept: bool, *, settle: float = 2.5) -> None:
        self._answer_prompt(bool(accept))
        self.op.wait(settle)

    def browse(self, *, settle: float = 4.0) -> None:
        """Click ``Browse ...`` (opens the *Template part* file picker)."""
        line = self._open()
        rect = self.window.rect
        rows = [row for row in self.op.ocr(full_screen=True)
                if row.x >= rect.x + 5 and row.x < rect.x + 220
                and row.y > line.y + 4 and row.y < line.y + 440
                and _key(row.text).startswith("browse")]
        if not rows:
            self.op.click(*line.center)
            self.op.wait(0.4)
            raise LookupError("Create Geometry Browse ... row not found")
        self.op.move(*rows[0].center)
        self.op.wait(0.3)
        self.op.click(*rows[0].center)
        self.op.wait(settle)


class CreateGeometryLocation(CreateGeometryChoice):
    def __init__(self, dialog: "CreateGeometryDialog") -> None:
        super().__init__(dialog, "Geometry", CREATE_GEOMETRY_LOCATIONS)


class CreateGeometrySubtype(_Part):
    """The icon-only *Geometry Subtype* buttons."""

    def __init__(self, dialog: "CreateGeometryDialog") -> None:
        super().__init__(dialog)

    # -- icon discovery ----------------------------------------------------
    def icon_names(self) -> list[str]:
        """Read the names of the visible subtype icons by hovering them."""
        base = {line.text for line in self.lines()}
        names: list[str] = []
        rect = self.window.rect
        for index, (dx, dy) in enumerate(CREATE_GEOMETRY_SUBTYPE_INDEX_POINTS):
            if rect.y + dy > rect.y + rect.height - 40:
                continue
            self.op.move(int(rect.x + dx), int(rect.y + dy))
            self.op.wait(1.4)
            after = self.op.ocr(full_screen=True)
            new = [line.text.strip() for line in after if line.text not in base]
            if index == 0 and any(name == "MCS" for name in new):
                names.append("MCS")
                continue
            found = next((name for name in CREATE_GEOMETRY_SUBTYPES + ("HOLE_BOSS_GEOM",)
                          if any(_key(name) == _key(text) for text in new)), None)
            if found is None:
                # Some icons show their caption under the icon.
                found = next((name for name in CREATE_GEOMETRY_SUBTYPES + ("HOLE_BOSS_GEOM",)
                              if any(_key(name) == _key(text) for text in base)), None)
            if found is not None and found not in names:
                names.append(found)
        return names

    available = icon_names

    def select_index(self, index: int, *, settle: float = 2.0) -> None:
        if not 0 <= index < len(CREATE_GEOMETRY_SUBTYPE_INDEX_POINTS):
            raise ValueError("Create Geometry subtype index out of range: %r" % index)
        dx, dy = CREATE_GEOMETRY_SUBTYPE_INDEX_POINTS[index]
        rect = self.window.rect
        self.op.move(int(rect.x + dx), int(rect.y + dy))
        self.op.wait(0.3)
        self.op.click(int(rect.x + dx), int(rect.y + dy))
        self.op.wait(settle)

    def select(self, name: str, *, settle: float = 2.5) -> None:
        if name in CREATE_GEOMETRY_SUBTYPE_POINTS:
            dx, dy = CREATE_GEOMETRY_SUBTYPE_POINTS[name]
            rect = self.window.rect
            self.op.move(int(rect.x + dx), int(rect.y + dy))
            self.op.wait(0.3)
            self.op.click(int(rect.x + dx), int(rect.y + dy))
            self.op.wait(settle)
            return
        names = self.icon_names()
        if name not in names:
            raise ValueError("subtype %r is not available (icons: %r)" % (name, names))
        self.select_index(names.index(name), settle=settle)


class CreateGeometryName(_Part):
    def __init__(self, dialog: "CreateGeometryDialog") -> None:
        super().__init__(dialog)
        self.system = CreateGeometryField(dialog, "System Name", x_offset=150)
        self.user_defined = CreateGeometryField(dialog, "User-defined Name", x_offset=150)
        self.system_name = self.system
        self.user_defined_name = self.user_defined

    def values(self) -> dict[str, str]:
        return {"system_name": self.system.value(),
                "user_defined_name": self.user_defined.value()}


class CreateGeometryFooter(_Part):
    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        hits = [line for line in self.lines() if _key(line.text) == wanted
                and line.y > self.window.rect.y + 360]
        if not hits:
            raise LookupError("Create Geometry %s button not found" % label)
        return max(hits, key=lambda item: item.y)

    def ok(self, *, settle: float = 1.0) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def apply(self, *, settle: float = 3.0) -> None:
        self.op.click(*self._button("Apply").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 2.0) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel


class CreateGeometryDialog:
    """The NX 2606 CAM ``Create Geometry`` docked window."""

    TITLE = CREATE_GEOMETRY_TITLE

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.type = CreateGeometryType(self)
        self.subtype = CreateGeometrySubtype(self)
        self.location = CreateGeometryLocation(self)
        self.name = CreateGeometryName(self)
        self.footer = CreateGeometryFooter(self)

    # -- OCR ---------------------------------------------------------------
    def lines(self) -> list["OcrLine"]:
        # The Create Geometry window is a ribbon-hosted panel: its own window
        # bitmap does not contain the controls, so OCR the full screen and keep
        # the lines inside the window rectangle.
        rect = self.window.rect
        return [line for line in self.op.ocr(full_screen=True)
                if rect.x - 4 <= line.x <= rect.x + rect.width + 4
                and rect.y - 4 <= line.y <= rect.y + rect.height + 4]

    def text(self) -> str:
        return "\n".join(line.text for line in self.lines())

    def values(self) -> dict[str, str]:
        result = {
            "type": self.type.value(),
            "location": self.location.value(),
        }
        result.update(self.name.values())
        return result

    # -- template prompt ---------------------------------------------------
    def template_error_showing(self) -> bool:
        return self.type.template_error_showing()

    def answer_template_prompt(self, accept: bool) -> None:
        self.type.answer_prompt(accept)

    # -- dialog chrome -----------------------------------------------------
    def dialog_options(self) -> None:
        """Open the gear menu (``Dialog Options`` -> ``Help``)."""
        self.op.click(int(self.window.rect.x + 14), int(self.window.rect.y + 12))
        self.op.wait(0.8)

    def help(self) -> None:
        self.dialog_options()
        lines = self.op.ocr(full_screen=True)
        hit = next((line for line in lines if _key(line.text) == "help"
                    and line.x < 1400 and line.y < 200), None)
        if hit is None:
            raise LookupError("Create Geometry Help menu item not found")
        self.op.click(*hit.center)
        self.op.wait(0.6)

    def close(self) -> None:
        self.op.click(int(self.window.rect.x + 296), int(self.window.rect.y + 12))
        self.op.wait(1.0)

    # -- follow-up dialogs -------------------------------------------------
    def wait_follow_up(self, *, timeout: float = 60.0):
        """Wait for the MCS or Workpiece dialog opened by OK/Apply."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            mcs = next((w for w in windows() if w.title.strip() == MCS_TITLE
                        and w.process == "ugraf.exe"), None)
            if mcs is not None:
                return McsDialog(self.op, mcs)
            wp = next((w for w in windows() if w.title.strip() == "Workpiece"
                       and w.process == "ugraf.exe"), None)
            if wp is not None:
                return WorkpieceDialog(self.op, wp)
            self.op.wait(0.6)
        return None

    def ok(self, *, timeout: float = 60.0, settle: float = 1.0):
        """Press OK and return the follow-up dialog (MCS / Workpiece) or None."""
        self.footer.ok(settle=settle)
        return self.wait_follow_up(timeout=timeout)

    def apply(self, *, timeout: float = 60.0):
        self.footer.apply()
        return self.wait_follow_up(timeout=timeout)

    # -- opening -----------------------------------------------------------
    @classmethod
    def find(cls, op: "NXOperator") -> Window | None:
        return next((window for window in windows()
                     if window.title.strip() == cls.TITLE), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 45.0) -> "CreateGeometryDialog":
        window = cls.find(op)
        if window is None:
            op.focus()
            op.wait(0.4)
            # Home > Insert > Create Geometry ribbon button
            lines = op.ocr(full_screen=True)
            create = next((line for line in lines if line.text.strip() == "Create"
                           and line.x < 120 and 85 < line.y < 135), None)
            geom = next((line for line in lines if line.text.strip() == "Geometry"
                         and line.x < 120 and 85 < line.y < 145), None)
            if create is not None and geom is not None:
                op.click(*geom.center)
                op.wait(1.0)
            if cls.find(op) is None and hasattr(op, "invoke_search_command"):
                try:
                    op.invoke_search_command("Create Geometry")
                except Exception:  # pragma: no cover - search is best effort
                    pass
            deadline = time.time() + timeout
            while time.time() < deadline:
                op.wait(0.8)
                window = cls.find(op)
                if window is not None:
                    break
        if window is None:
            raise LookupError(
                "Create Geometry dialog did not open; open a CAM part in the "
                "Manufacturing application and use Home > Create Geometry")
        dialog = cls(op, window)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if dialog.type._combo_line() is not None:
                    break
            except Exception:  # pragma: no cover - transient OCR
                pass
            op.wait(0.5)
        return dialog


def open_create_geometry(op: "NXOperator", *, timeout: float = 45.0) -> CreateGeometryDialog:
    return CreateGeometryDialog.open(op, timeout=timeout)


# ---------------------------------------------------------------------------
# MCS dialog
# ---------------------------------------------------------------------------


class McsChoice(_Part):
    """A dropdown in the MCS dialog, anchored by a label and optional header."""

    def __init__(self, dialog: "McsDialog", label: str, *,
                 options: Sequence[str], header: str | None = None,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.options = tuple(options)
        self.header = header
        self.occurrence = occurrence
        self._option_keys = {_key(item): item for item in self.options}

    def _header_y(self) -> int:
        if self.header is None:
            return -1
        wanted = _key(self.header)
        hits = [line for line in self.lines() if _key(line.text) == wanted
                and line.x < self.window.rect.x + 300]
        if not hits:
            return -1
        return sorted(hits, key=lambda item: item.y)[0].y

    def _label_line(self) -> "OcrLine | None":
        wanted = _key(self.label)
        rect = self.window.rect
        hy = self._header_y()
        hits = [line for line in self.lines()
                if _key(line.text) == wanted and line.x < rect.x + 300
                and line.y >= hy]
        hits = sorted(hits, key=lambda item: (item.y, item.x))
        if len(hits) <= self.occurrence:
            return None
        return hits[self.occurrence]

    def _value_line(self) -> "OcrLine | None":
        lab = self._label_line()
        if lab is None:
            return None
        rect = self.window.rect
        cand = [line for line in self.lines()
                if line.x >= rect.x + 380 and line.x < rect.x + 560
                and lab.y - 16 <= line.y <= lab.y + 20
                and _key(line.text) in self._option_keys]
        if not cand:
            return None
        return sorted(cand, key=lambda item: (item.y, item.x))[0]

    def value(self) -> str:
        line = self._value_line()
        if line is None:
            raise LookupError("MCS choice not found: %r (%s)" % (self.label, self.header))
        return self._option_keys.get(_key(line.text), line.text.strip())

    def _open(self) -> "OcrLine":
        line = self._value_line()
        if line is None:
            raise LookupError("MCS choice not found: %r (%s)" % (self.label, self.header))
        # Click near the right end of the value field (its arrow); fields start
        # at different x positions (e.g. the point options are narrower).
        x = int(min(self.window.rect.x + 548, line.x + 120))
        self.op.click(x, int(line.center[1]))
        self.op.wait(0.9)
        return line

    def _items(self, below: int) -> list["OcrLine"]:
        rect = self.window.rect
        rows = [line for line in self.op.ocr(full_screen=True)
                if line.x >= rect.x + 330 and line.x < rect.x + 560
                and line.y > below + 4 and line.y < below + 360
                and _key(line.text) in self._option_keys]
        return sorted(rows, key=lambda item: (item.y, item.x))

    def options_(self) -> list[str]:
        line = self._open()
        try:
            return [self._option_keys[_key(item.text)] for item in self._items(below=line.y)]
        finally:
            self.op.click(*line.center)
            self.op.wait(0.6)

    def select(self, name: str, *, settle: float = 1.2) -> None:
        wanted = _key(name)
        if wanted not in self._option_keys:
            raise ValueError("unknown %s option: %r" % (self.label, name))
        line = self._open()
        hit = [item for item in self._items(below=line.y) if _key(item.text) == wanted]
        if not hit:
            self.op.click(*line.center)
            self.op.wait(0.4)
            raise LookupError("option %r not found in %s dropdown" % (name, self.label))
        self.op.click(*hit[0].center)
        self.op.wait(settle)


class McsField(_Part):
    """An editable numeric/text field in the MCS dialog (label anchored)."""

    def __init__(self, dialog: "McsDialog", label: str, *,
                 x_offset: int = 488) -> None:
        super().__init__(dialog)
        self.label = label
        self.x_offset = x_offset

    def _label_line(self) -> "OcrLine | None":
        wanted = _key(self.label)
        rect = self.window.rect
        return next((line for line in self.lines()
                     if _key(line.text) == wanted and line.x < rect.x + 300), None)

    def _value_line(self) -> "OcrLine | None":
        lab = self._label_line()
        if lab is None:
            return None
        rect = self.window.rect
        cand = [line for line in self.lines()
                if line.x >= rect.x + 380 and line.x < rect.x + 560
                and lab.y - 16 <= line.y <= lab.y + 20]
        if not cand:
            return None
        return sorted(cand, key=lambda item: (item.y, item.x))[0]

    def value(self) -> str:
        line = self._value_line()
        if line is None:
            raise LookupError("MCS field not found: %r" % self.label)
        return line.text.strip()

    def set(self, value, *, settle: float = 0.8) -> None:
        line = self._value_line()
        if line is None:
            raise LookupError("MCS field not found: %r" % self.label)
        self.op.click(int(self.window.rect.x + self.x_offset), int(line.center[1]))
        self.op.wait(0.4)
        self.op.chord("home")
        self.op.wait(0.05)
        self.op.chord("shift+end")
        self.op.wait(0.05)
        self.op.chord("delete")
        self.op.wait(0.1)
        self.op.type_text(str(value))
        self.op.wait(0.25)
        self.op.chord("tab")
        self.op.wait(settle)


class McsPointGroup(_Part):
    """One of the From / Start / Return / Go Home point groups (Settings page)."""

    def __init__(self, dialog: "McsDialog", header: str, *,
                 with_tool_axis: bool) -> None:
        super().__init__(dialog)
        self.header = header
        self.point_option = McsChoice(dialog, "Point Option",
                                      options=MCS_POINT_OPTIONS, header=header)
        self.tool_axis = (McsChoice(dialog, "Tool Axis", options=MCS_POINT_OPTIONS,
                                    header=header)
                          if with_tool_axis else None)


class McsMainPage(_Part):
    def __init__(self, dialog: "McsDialog") -> None:
        super().__init__(dialog)
        self.purpose = McsChoice(dialog, "Purpose", options=MCS_PURPOSES)
        self.special_output = McsChoice(dialog, "Special Output", options=MCS_SPECIAL_OUTPUTS)
        self.fixture_offset = McsField(dialog, "Fixture Offset", x_offset=488)
        self.clearance_option = McsChoice(dialog, "Clearance Option",
                                          options=MCS_CLEARANCE_OPTIONS)
        self.safe_clearance_distance = McsField(dialog, "Safe Clearance Distance",
                                                x_offset=505)
        self.tool_axis = McsChoice(dialog, "Tool Axis", options=MCS_TOOL_AXES, occurrence=1)

    def save_mcs(self, *, settle: float = 1.0) -> None:
        """Click the Save MCS icon button (disk, right of Fixture Offset)."""
        self.op.click(int(self.window.rect.x + 540), int(self.window.rect.y + 257))
        self.op.wait(settle)

    def csys_dialog(self, *, settle: float = 1.0) -> None:
        """Click the ``CSYS Dialog`` icon of the Specify MCS row."""
        self.op.click(int(self.window.rect.x + 500), int(self.window.rect.y + 107))
        self.op.wait(settle)

    def dynamic(self, *, settle: float = 1.0) -> None:
        """Click the ``Dynamic`` icon of the Specify MCS row."""
        self.op.click(int(self.window.rect.x + 536), int(self.window.rect.y + 108))
        self.op.wait(settle)

    def csys_list(self, *, settle: float = 1.0) -> None:
        """Open the icon-only CSYS type quick list at the right of the row."""
        self.op.click(int(self.window.rect.x + 558), int(self.window.rect.y + 108))
        self.op.wait(settle)

    def values(self) -> dict[str, str]:
        return {
            "purpose": self.purpose.value(),
            "special_output": self.special_output.value(),
            "fixture_offset": self.fixture_offset.value(),
            "clearance_option": self.clearance_option.value(),
            "safe_clearance_distance": self.safe_clearance_distance.value(),
            "tool_axis": self.tool_axis.value(),
        }


class McsSettingsPage(_Part):
    def __init__(self, dialog: "McsDialog") -> None:
        super().__init__(dialog)
        self.lower_limit_option = McsChoice(dialog, "Lower Limit Option",
                                            options=MCS_LOWER_LIMIT_OPTIONS)
        self.from_point = McsPointGroup(dialog, "From Point", with_tool_axis=True)
        self.start_point = McsPointGroup(dialog, "Start Point", with_tool_axis=False)
        self.return_point = McsPointGroup(dialog, "Return Point", with_tool_axis=False)
        self.go_home_point = McsPointGroup(dialog, "Go Home Point", with_tool_axis=True)

    def scroll_top(self, *, settle: float = 1.0) -> None:
        self.op.scroll(12, at=(int(self.window.rect.x + 470),
                               int(self.window.rect.y + 400)))
        self.op.wait(settle)

    def scroll_bottom(self, *, settle: float = 1.0) -> None:
        self.op.scroll(-12, at=(int(self.window.rect.x + 470),
                                int(self.window.rect.y + 400)))
        self.op.wait(settle)

    def link_rcs_to_mcs(self, *, settle: float = 1.0) -> None:
        """Toggle the ``Link RCS to MCS`` checkbox (scroll to bottom first)."""
        hits = [line for line in self.lines() if _key(line.text) == "linkrcstomcs"]
        if not hits:
            raise LookupError("Link RCS to MCS is not visible; scroll the Settings page down")
        self.op.click(*hits[0].center)
        self.op.wait(settle)

    def specify_rcs(self, *, settle: float = 1.0) -> None:
        """Click the ``Specify RCS`` row (opens the CSYS quick list)."""
        hits = [line for line in self.lines() if _key(line.text) == "specifyrcs"]
        if not hits:
            raise LookupError("Specify RCS is not visible; scroll the Settings page down")
        row = hits[0]
        self.op.click(int(self.window.rect.x + 500), int(row.center[1]))
        self.op.wait(settle)

    def values(self) -> dict[str, str]:
        result = {
            "lower_limit_option": self.lower_limit_option.value(),
            "from_point_option": self.from_point.point_option.value(),
            "from_point_tool_axis": self.from_point.tool_axis.value(),
            "start_point_option": self.start_point.point_option.value(),
            "return_point_option": self.return_point.point_option.value(),
            "go_home_point_option": self.go_home_point.point_option.value(),
            "go_home_point_tool_axis": self.go_home_point.tool_axis.value(),
        }
        return result


class McsDescriptionPage(_Part):
    def _value_line(self) -> "OcrLine | None":
        rect = self.window.rect
        cand = [line for line in self.lines()
                if line.x > rect.x + 180 and line.x < rect.x + 420
                and rect.y + 80 <= line.y <= rect.y + 130]
        if not cand:
            return None
        return sorted(cand, key=lambda item: (item.y, item.x))[0]

    def value(self) -> str:
        line = self._value_line()
        if line is None:
            raise LookupError("MCS Description field not found")
        return line.text.strip()

    def set(self, text: str, *, settle: float = 0.8) -> None:
        line = self._value_line()
        if line is None:
            raise LookupError("MCS Description field not found")
        self.op.click(int(line.center[0]), int(line.center[1]))
        self.op.wait(0.4)
        self.op.chord("home")
        self.op.wait(0.05)
        self.op.chord("shift+end")
        self.op.wait(0.05)
        self.op.chord("delete")
        self.op.wait(0.1)
        self.op.type_text(str(text))
        self.op.wait(0.3)
        self.op.chord("tab")
        self.op.wait(settle)


class McsOptionsPage(_Part):
    def layout_name(self) -> str:
        label = next((line for line in self.lines()
                      if _key(line.text) == "layoutname"), None)
        if label is None:
            raise LookupError("MCS layout name not found")
        rect = self.window.rect
        cand = [line for line in self.lines()
                if line.x > rect.x + 180 and label.y + 6 <= line.y <= label.y + 45]
        if not cand:
            raise LookupError("MCS layout name value not found")
        return sorted(cand, key=lambda item: (item.y, item.x))[0].text.strip()

    def save_layer_settings(self, *, settle: float = 1.0) -> None:
        """Toggle the ``Save Layer Settings`` check box."""
        hits = [line for line in self.lines() if _key(line.text) == "savelayersettings"]
        if not hits:
            raise LookupError("Save Layer Settings not found")
        self.op.click(*hits[0].center)
        self.op.wait(settle)

    def save_layout_layer(self, *, settle: float = 2.0) -> None:
        """Click the ``Save Layout/Layer`` disk button."""
        hits = [line for line in self.lines() if _key(line.text) == "savelayoutlayer"]
        if not hits:
            raise LookupError("Save Layout/Layer not found")
        row = hits[0]
        self.op.click(int(self.window.rect.x + 540), int(row.center[1]))
        self.op.wait(settle)


class McsFooter(_Part):
    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        rect = self.window.rect
        hits = [line for line in self.lines() if _key(line.text) == wanted
                and line.x > rect.x + 400 and line.y > rect.y + 520]
        if not hits:
            raise LookupError("MCS %s button not found" % label)
        return max(hits, key=lambda item: item.y)

    def ok(self, *, settle: float = 3.0) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 2.0) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel


class McsDialog:
    """The NX 2606 MCS (machining coordinate system) dialog."""

    TITLE = MCS_TITLE
    PAGES = MCS_PAGES
    PAGE_MARKERS = MCS_PAGE_MARKERS

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window
        self.main = McsMainPage(self)
        self.settings = McsSettingsPage(self)
        self.description_page = McsDescriptionPage(self)
        self.options_page = McsOptionsPage(self)
        self.footer = McsFooter(self)

    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def right_lines(self) -> list["OcrLine"]:
        rect = self.window.rect
        return [line for line in self.lines()
                if line.x > rect.x + 190 and line.y < rect.y + 520]

    def right_text(self) -> str:
        return "\n".join(line.text for line in self.right_lines())

    def page(self, name: str):
        mapping = {"Main": self.main, "Settings": self.settings,
                   "Description": self.description_page, "Options": self.options_page}
        if name not in mapping:
            raise ValueError("unknown MCS page: %r" % name)
        return mapping[name]

    def _current_page(self) -> str | None:
        text = self.right_text()
        if ("Machine Coordinate System" in text or "Clearance Option" in text
                or "Special Output" in text):
            return "Main"
        if ("Lower Limit Plane" in text or "Avoidance" in text
                or "From Point" in text or "Reference Coordinate System" in text):
            return "Settings"
        if "Layout Name" in text or "Save Layer Settings" in text:
            return "Options"
        # Description page: header 'Description' at x > rect.x+180, top
        rect = self.window.rect
        if any(line.text.strip() == "Description" and line.x > rect.x + 180
               and line.y < rect.y + 100 for line in self.right_lines()):
            return "Description"
        return None

    def _nav_line(self, page: str) -> "OcrLine | None":
        rect = self.window.rect
        cand = [line for line in self.lines()
                if line.text.strip() == page
                and rect.x + 5 <= line.x <= rect.x + 150
                and rect.y + 45 <= line.y <= rect.y + 200]
        if not cand:
            return None
        return sorted(cand, key=lambda item: item.y)[0]

    def show_page(self, name: str, *, timeout: float = 30.0, tries: int = 4) -> "McsDialog":
        """Click the page in the left tree and verify its form actually loaded.

        NX repaints the MCS page tree asynchronously and resolves the click on
        the hovered row, so the helper moves the pointer, pauses, clicks and
        retries until the page marker is visible.
        """
        if name not in self.PAGES:
            raise ValueError("unknown MCS page: %r" % name)
        offsets = (0, 8, -8, 12)
        for attempt in range(max(tries, 1)):
            if self._current_page() == name:
                return self
            row = self._nav_line(name)
            if row is not None:
                x = int(self.window.rect.x + 60)
                y = int(row.center[1] + offsets[attempt % len(offsets)])
                self.op.move(x, y)
                self.op.wait(0.5)
                self.op.click(x, y)
            deadline = time.time() + timeout / max(tries, 1)
            while time.time() < deadline:
                self.op.wait(0.8)
                if self._current_page() == name:
                    self.op.wait(0.4)
                    return self
        raise LookupError("MCS page did not become %r" % name)

    # -- opening -----------------------------------------------------------
    @classmethod
    def find(cls, op: "NXOperator") -> Window | None:
        return next((window for window in windows()
                     if window.title.strip() == cls.TITLE and window.process == "ugraf.exe"), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 60.0) -> "McsDialog":
        window = cls.find(op)
        deadline = time.time() + timeout
        while window is None and time.time() < deadline:
            op.wait(0.6)
            window = cls.find(op)
        if window is None:
            raise LookupError("MCS dialog did not open (Create Geometry OK -> MCS)")
        dialog = cls(op, window)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if dialog._current_page() is not None:
                    break
            except Exception:  # pragma: no cover - transient OCR
                pass
            op.wait(0.5)
        return dialog


def open_mcs(op: "NXOperator", *, timeout: float = 60.0) -> McsDialog:
    return McsDialog.open(op, timeout=timeout)


# ---------------------------------------------------------------------------
# Workpiece dialog (opened by Create Geometry OK with WORKPIECE subtype)
# ---------------------------------------------------------------------------


class WorkpieceDialog:
    """The NX 2606 CAM ``Workpiece`` dialog that follows the WORKPIECE subtype."""

    TITLE = "Workpiece"

    def __init__(self, op: "NXOperator", window: Window) -> None:
        self.op = op
        self.window = window

    def lines(self) -> list["OcrLine"]:
        return list(self.op.ocr(window=self.window))

    def text(self) -> str:
        return "\n".join(line.text for line in self.lines())

    def _value_below(self, label: str) -> str:
        wanted = _key(label)
        lines = self.lines()
        lab = next((line for line in lines if _key(line.text) == wanted
                    and line.x < self.window.rect.x + 160), None)
        if lab is None:
            raise LookupError("Workpiece label not found: %r" % label)
        cand = [line for line in lines
                if line.y > lab.y + 8 and line.y < lab.y + 40
                and line.x < self.window.rect.x + 180]
        if not cand:
            raise LookupError("Workpiece value not found: %r" % label)
        return sorted(cand, key=lambda item: item.y)[0].text.strip()

    def _value_right(self, label: str) -> str:
        wanted = _key(label)
        lines = self.lines()
        lab = next((line for line in lines if _key(line.text) == wanted
                    and line.x < self.window.rect.x + 160), None)
        if lab is None:
            raise LookupError("Workpiece label not found: %r" % label)
        cand = [line for line in lines
                if abs(line.y - lab.y) <= 14 and line.x > self.window.rect.x + 120]
        if not cand:
            raise LookupError("Workpiece value not found: %r" % label)
        return sorted(cand, key=lambda item: item.x)[0].text.strip()

    @property
    def part_offset(self) -> str:
        return self._value_right("Part Offset")

    @property
    def description(self) -> str:
        return self._value_below("Description")

    @property
    def material(self) -> str:
        line = next((item for item in self.lines() if item.text.strip().startswith("Material")), None)
        if line is None:
            raise LookupError("Workpiece material line not found")
        text = line.text.strip()
        return text.split(":", 1)[1].strip() if ":" in text else text

    def _button(self, label: str) -> "OcrLine":
        wanted = _key(label)
        hits = [line for line in self.lines() if _key(line.text) == wanted
                and line.y > self.window.rect.y + 330]
        if not hits:
            raise LookupError("Workpiece %s button not found" % label)
        return max(hits, key=lambda item: item.y)

    def ok(self, *, settle: float = 3.0) -> None:
        self.op.click(*self._button("OK").center)
        self.op.wait(settle)

    def cancel(self, *, settle: float = 2.0) -> None:
        self.op.click(*self._button("Cancel").center)
        self.op.wait(settle)

    close = cancel

    @classmethod
    def find(cls, op: "NXOperator") -> Window | None:
        return next((window for window in windows()
                     if window.title.strip() == cls.TITLE and window.process == "ugraf.exe"), None)

    @classmethod
    def open(cls, op: "NXOperator", *, timeout: float = 60.0) -> "WorkpieceDialog":
        window = cls.find(op)
        deadline = time.time() + timeout
        while window is None and time.time() < deadline:
            op.wait(0.6)
            window = cls.find(op)
        if window is None:
            raise LookupError("Workpiece dialog did not open")
        return cls(op, window)


def open_workpiece(op: "NXOperator", *, timeout: float = 60.0) -> WorkpieceDialog:
    return WorkpieceDialog.open(op, timeout=timeout)
