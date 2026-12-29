"""Objects for the NX 2606 **Reflection Analysis** command.

The command lives on the **Analysis** ribbon page (``Reflection``) and can
also be reached through Ctrl+Space command search.  The NX 2606 dialog is a
separate 322 px wide window titled ``Reflection Analysis``:

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    ra = op.open_reflection_analysis()
    ra.target.select_at(918, 555)
    ra.image.set_pattern("Black and White Lines")
    ra.image.set_number_of_lines(16)
    ra.image.set_line_orientation("Vertical")
    ra.image_orientation.move_horizontal()
    ra.image_orientation.slide_to(0.75)
    ra.settings.expand()
    ra.settings.set_reflectivity(80)
    ra.settings.set_display_resolution("Fine")
    ra.footer.apply()      # creates the analysis object, dialog stays
    ra.footer.cancel()     # dismisses the command

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

* **Type** - Line Images / Scene Images / Image From File, plus
  ``Show Shortcuts`` (replaces the Type list with three shortcut icons).
* **Target** - ``Select Face or Facet Body (n)``, picked in the viewport.
* **Image** - the three line patterns (Black Lines / Black and White Lines /
  Colored Lines); ``Number of Lines`` (1, 2, 4, 8, 16, 32, 64, 128, 256);
  ``Line Orientation`` (Horizontal / Vertical / Both); ``Line Thickness``
  (Thin / Normal / Thick, only for Black Lines); the 12 ``Scene Image``
  thumbnails; and ``Select Image File`` for Image From File.
* **Image Orientation** - Move Horizontal / Move Vertical / Rotate and the
  slider that moves or rotates the reflected image.
* **Face Normals** - ``Reverse Face Normal``, ``Specify Interior Position``
  and ``Restore All Face Normals``.
* **Settings** - ``Face Reflectivity`` (0-100 %), ``Image Size``
  (Keep Current / Reduce Scale), ``Display Resolution`` (Coarse ... User
  Defined) and ``Show Facet Edges``.
* **Footer** - OK, Apply, Cancel.
* **Title bar** - gear menu (Reflection Analysis (Less)/(More), Hide/Show
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset, Help), Help and Close.
"""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimMenu,
    TrimRowButton,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _canonical,
    _label_key,
)
from .window import Window, windows

if TYPE_CHECKING:  # pragma: no cover - imported only for type checkers
    from .operator import NXOperator, OcrLine

__all__ = [
    "REFLECTION_ANALYSIS_DIALOG_TITLE",
    "REFLECTION_ANALYSIS_TYPES",
    "REFLECTION_DISPLAY_RESOLUTIONS",
    "REFLECTION_GEAR_ITEMS",
    "REFLECTION_IMAGE_SIZES",
    "REFLECTION_LINE_COUNTS",
    "REFLECTION_LINE_ORIENTATIONS",
    "REFLECTION_LINE_PATTERNS",
    "REFLECTION_LINE_THICKNESSES",
    "REFLECTION_SECTIONS",
    "ReflectionAnalysisDialog",
    "ReflectionAnalysisFooter",
    "ReflectionAnalysisGroup",
    "ReflectionCheck",
    "ReflectionDialogOptions",
    "ReflectionFaceNormals",
    "ReflectionImage",
    "ReflectionImageOrientation",
    "ReflectionSettings",
    "ReflectionTarget",
    "ReflectionType",
]

REFLECTION_ANALYSIS_DIALOG_TITLE = "Reflection Analysis"

#: The ``Type`` list of the Reflection Analysis dialog, in NX 2606 order.
REFLECTION_ANALYSIS_TYPES = ("Line Images", "Scene Images", "Image From File")

#: The three line patterns available for ``Line Images``.
REFLECTION_LINE_PATTERNS = ("Black Lines", "Black and White Lines",
                            "Colored Lines")

#: The ``Number of Lines`` list (the value is also an editable field).
REFLECTION_LINE_COUNTS = (1, 2, 4, 8, 16, 32, 64, 128, 256)

#: ``Line Orientation`` list.
REFLECTION_LINE_ORIENTATIONS = ("Horizontal", "Vertical", "Both")

#: ``Line Thickness`` list (Black Lines only).
REFLECTION_LINE_THICKNESSES = ("Thin", "Normal", "Thick")

#: ``Image Size`` list.
REFLECTION_IMAGE_SIZES = ("Keep Current", "Reduce Scale")

#: ``Display Resolution`` list.
REFLECTION_DISPLAY_RESOLUTIONS = (
    "Coarse",
    "Standard",
    "Fine",
    "Extra Fine",
    "Super Fine",
    "Ultra Fine",
    "User Defined",
)

#: Collapsible groups of the dialog, in NX 2606 order.
REFLECTION_SECTIONS = ("Target", "Image", "Image Orientation", "Face Normals",
                       "Settings")

#: Gear menu items.  Less/More, Hide/Show Collapsed Groups and Help are the
#: variants NX shows at a given moment.
REFLECTION_GEAR_ITEMS = (
    "Reflection Analysis (Less)",
    "Reflection Analysis (More)",
    "Dialog Options",
    "Hide Collapsed Groups",
    "Show Collapsed Groups",
    "Save Favorite",
    "Save Favorite As...",
    "Collapse Dialog",
    "Reset",
    "Help",
)

_GROUP_CHILDREN = {
    "Target": ("Select Face or Facet Body",),
    "Image": ("Number of Lines", "Line Orientation", "Line Thickness",
              "Number of Colored Lines", "Select Image File"),
    "Face Normals": ("Reverse Face Normal", "Specify Interior Position",
                     "Restore All Face Normals"),
    "Settings": ("Face Reflectivity", "Image Size", "Display Resolution",
                 "Show Facet Edges"),
}


def _now() -> float:
    return time.time()


class ReflectionAnalysisGroup(_TrimPart):
    """A collapsible group such as ``Image``, ``Face Normals`` or ``Settings``."""

    def __init__(self, dialog: "ReflectionAnalysisDialog", label: str) -> None:
        super().__init__(dialog)
        self.label = label
        self._children = tuple(_GROUP_CHILDREN.get(label, ()))

    def header(self, *,
               lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        return self.find(self.label, index=0, lines=lines)

    def click(self) -> None:
        line = self.header()
        self.window.focus()
        # Click the group's fold triangle at the left rather than the label
        # text; the triangle is what NX toggles reliably in every state.
        self.op.click(self.window.rect.x + 17, self._row_y(line))
        self.op.wait(0.8)

    def toggle(self) -> None:
        self.click()

    def expanded(self) -> bool:
        if not self._children:
            # Image Orientation has icon-only children; the group is expanded
            # by default and its state is not OCR-readable.  Callers that
            # only need to toggle it can use click()/toggle().
            return True
        lines = self.lines()
        try:
            header = self.header(lines=lines)
        except LookupError:
            return False
        keys = {_label_key(name) for name in self._children}
        return any(item.y > header.y and item.y <= header.y + 300
                   and abs(item.x - header.x) < 180
                   and any(key in _label_key(item.text) for key in keys)
                   for item in lines)

    def expand(self) -> None:
        for _attempt in range(3):
            if self.expanded():
                return
            self.click()
            self.op.wait(0.5)

    def collapse(self) -> None:
        for _attempt in range(3):
            if not self.expanded():
                return
            self.click()
            self.op.wait(0.5)


class ReflectionCheck(TrimCheck):
    """A check box in the Reflection Analysis dialog."""

    def _checkbox_point(self, line: "OcrLine") -> tuple[int, int]:
        return (self.window.rect.x + 24, self._row_y(line))

    def _checkbox_checked(self, line: "OcrLine") -> bool:
        from .trim import _CHECK_MARKS

        if any(ch in line.text for ch in _CHECK_MARKS):
            return True
        shot = None
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        rect = self.window.rect
        x0 = max(rect.x + 10, rect.x + 12)
        x1 = min(rect.x + rect.width - 1, rect.x + 36)
        y0 = max(rect.y, line.y + 1)
        y1 = min(rect.y + rect.height - 1, line.y + line.height - 1)
        hits = 0
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(x - shot.rect.x, y - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(x, y)
                except Exception:
                    continue
                if (b > 100 and b > r + 35) or (g > 80 and b > 90 and r < 120):
                    hits += 1
        return hits >= 4


class ReflectionTarget(TrimSelection):
    """``Select Face or Facet Body (n)`` - picked in the viewport."""

    def __init__(self, dialog: "ReflectionAnalysisDialog") -> None:
        super().__init__(dialog, "Select Face or Facet Body",
                         "SelectFaceorFacetBody")

    def count(self) -> int:
        try:
            return super().count()
        except LookupError:
            # The Target group can stay collapsed while the command is still
            # listening for a viewport pick.
            return 0

    def select_at(self, x: int, y: int, *, settle: float = 1.0) -> int:
        try:
            before = self.count()
            if before >= 0:
                self.activate()
        except LookupError:
            before = 0
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(max(settle, 1.0))
        value = self.count()
        for _attempt in range(8):
            if value > before:
                break
            self.op.wait(0.5)
            value = self.count()
        return value

    def clear(self) -> None:
        super().clear()


class ReflectionType(_TrimPart):
    """The ``Type`` list at the top of the Reflection Analysis dialog."""

    def _type_line(self, *, lines: Sequence["OcrLine"] | None = None
                   ) -> "OcrLine | None":
        source = self.lines() if lines is None else list(lines)
        rect = self.window.rect
        candidates = [item for item in source
                      if rect.x <= item.x <= rect.x + 200
                      and rect.y + 35 <= item.y <= rect.y + 80
                      and _canonical(item.text, REFLECTION_ANALYSIS_TYPES)
                      is not None]
        candidates.sort(key=lambda item: (item.y, item.x))
        return candidates[0] if candidates else None

    def current(self) -> str | None:
        line = self._type_line()
        if line is None:
            return None
        return _canonical(line.text, REFLECTION_ANALYSIS_TYPES) or line.text.strip()

    def open_menu(self) -> TrimMenu:
        line = self._type_line()
        if line is None:
            raise LookupError("Reflection Analysis Type list is in shortcut mode")
        self.window.focus()
        point = (self.window.rect.x + self.window.rect.width - 18,
                 self._row_y(line))
        self.op.click(*point)
        self.op.wait(0.9)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in REFLECTION_ANALYSIS_TYPES}
        known.add(_label_key("Show Shortcuts"))
        popup = [item for item in full
                 if self.window.rect.x - 30 <= item.x <=
                 self.window.rect.x + self.window.rect.width + 20
                 and line.y <= item.y <= line.y + 180
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Reflection Analysis Type list did not open")
        return TrimMenu(self.dialog, line.y, popup, point)

    def set(self, name: str) -> None:
        canonical = _canonical(name, REFLECTION_ANALYSIS_TYPES)
        if canonical is None:
            raise ValueError(
                "Type must be Line Images, Scene Images or Image From File")
        line = self._type_line()
        if line is None:
            # Show Shortcuts replaced the list with the three type icons.
            index = REFLECTION_ANALYSIS_TYPES.index(canonical)
            self.window.focus()
            self.op.click(self.window.rect.x + 195 + index * 32,
                          self.window.rect.y + 49)
            self.op.wait(0.8)
            return
        self.open_menu().choose(canonical)
        self.op.wait(0.8)

    def show_shortcuts(self) -> None:
        menu = self.open_menu()
        menu.choose("Show Shortcuts")
        self.op.wait(0.8)

    def shortcuts_visible(self) -> bool:
        return self._type_line() is None


class ReflectionImage(_TrimPart):
    """The ``Image`` group (patterns, number/type of lines, scene, file)."""

    def __init__(self, dialog: "ReflectionAnalysisDialog") -> None:
        super().__init__(dialog)
        self.number = TrimValue(dialog, "Number of Lines")
        self.orientation = TrimChoice(
            dialog, "Line Orientation", REFLECTION_LINE_ORIENTATIONS)
        self.thickness = TrimChoice(
            dialog, "Line Thickness", REFLECTION_LINE_THICKNESSES)

    # ------------------------------------------------------------- patterns
    def pattern(self) -> str | None:
        keys = {_label_key(item.text) for item in self.lines()}
        if "linethickness" in keys:
            return "Black Lines"
        if any("blackandwhitelines" in key for key in keys):
            return "Black and White Lines"
        if any("coloredlines" in key for key in keys):
            return "Colored Lines"
        if "numberoflines" in keys:
            return "Black and White Lines"
        return None

    def select_pattern(self, name: str) -> None:
        canonical = _canonical(name, REFLECTION_LINE_PATTERNS)
        if canonical is None:
            raise ValueError(
                "Line pattern must be Black Lines, Black and White Lines or "
                "Colored Lines")
        index = REFLECTION_LINE_PATTERNS.index(canonical)
        lines = self.lines()
        label = next((item for item in lines
                      if _label_key(item.text).startswith("number")), None)
        if label is None:
            raise LookupError("Reflection pattern thumbnails not found")
        self.window.focus()
        self.op.click(self.window.rect.x + 35 + index * 34, label.y - 35)
        # NX briefly shows the pattern name in place of the Number of Lines
        # value while the image refreshes.
        self.op.wait(1.2)

    # -------------------------------------------------------- number of lines
    def _number_value(self) -> TrimValue:
        label = ("Number of Colored Lines"
                 if self.pattern() == "Colored Lines" else "Number of Lines")
        return TrimValue(self.dialog, label)

    def number_of_lines(self) -> int | None:
        for _attempt in range(8):
            try:
                value = self._number_value().value()
            except LookupError:
                self.op.wait(0.35)
                continue
            if value is not None:
                return int(value)
            self.op.wait(0.35)
        raise LookupError("Reflection Analysis Number of Lines not readable")

    def set_number_of_lines(self, value: int | str) -> None:
        numeric = int(value)
        if numeric not in REFLECTION_LINE_COUNTS:
            raise ValueError("Number of Lines must be one of %s"
                             % (REFLECTION_LINE_COUNTS,))
        # Choose from the real dropdown.  Typing into the field and pressing
        # Enter would also trigger the dialog default (OK) and close the
        # command, so the list is used instead of TrimValue.set().
        menu = self.open_number_menu()
        menu.choose(str(numeric))
        self.op.wait(0.6)

    def open_number_menu(self) -> TrimMenu:
        label = ("Number of Colored Lines"
                 if self.pattern() == "Colored Lines" else "Number of Lines")
        return self._open_dropdown(label, y_span=200)

    def set_line_orientation(self, name: str) -> None:
        self.orientation.set_mode(name)
        self.op.wait(0.6)

    def line_orientation(self) -> str | None:
        return self.orientation.mode()

    def set_line_thickness(self, name: str) -> None:
        self.thickness.set_mode(name)
        self.op.wait(0.6)

    def line_thickness(self) -> str | None:
        try:
            return self.thickness.mode()
        except LookupError:
            return None

    # ------------------------------------------------------- scene / file
    def select_scene(self, index: int) -> None:
        """Click scene thumbnail ``index`` (0-based, row-major, 4 columns)."""
        if not 0 <= int(index) < 12:
            raise ValueError("Scene image index must be 0..11")
        row, col = divmod(int(index), 4)
        self.window.focus()
        self.op.click(self.window.rect.x + 35 + col * 34,
                      self.window.rect.y + 206 + row * 25)
        self.op.wait(0.8)

    def select_image_file(self, path: str) -> None:
        """Click ``Select Image File`` and choose ``path`` in the file dialog."""
        line = self.find("Select Image File")
        self.window.focus()
        self.op.click(self.window.rect.x + self.window.rect.width - 18,
                      self._row_y(line))
        self.op.wait(1.2)
        win = next((w for w in windows()
                    if w.process == "ugraf.exe" and w.rect.width > 200
                    and w.title.strip() in ("Select Image File", "Open",
                                            "Select Image")), None)
        if win is None:
            win = next((w for w in windows()
                        if w.process == "ugraf.exe"
                        and w.title.strip() != self.dialog.window.title.strip()
                        and w.rect.width > 200), None)
        if win is None:
            raise LookupError("Select Image File dialog did not open")
        win.focus()
        self.op.wait(0.4)
        # Fill the filename field (Windows common dialog).
        self.op.click(win.rect.x + 180, win.rect.y + win.rect.height - 40)
        self.op.wait(0.3)
        for key in ("home", "shift+end", "delete"):
            self.op.chord(key)
            self.op.wait(0.04)
        self.op.type_text(path)
        self.op.wait(0.3)
        self.op.chord("enter")
        self.op.wait(1.2)


class ReflectionImageOrientation(_TrimPart):
    """The ``Image Orientation`` group: three icon buttons and one slider."""

    def _header(self) -> "OcrLine":
        return self.find("Image Orientation")

    def _button(self, index: int) -> None:
        header = self._header()
        self.window.focus()
        self.op.click(self.window.rect.x + 37 + index * 32,
                      header.y + 50)
        self.op.wait(0.6)

    def move_horizontal(self) -> None:
        self._button(0)

    def move_vertical(self) -> None:
        self._button(1)

    def rotate(self) -> None:
        self._button(2)

    def click_icon(self, index: int) -> None:
        self._button(int(index))

    # --------------------------------------------------------------- slider
    def _track(self) -> tuple[int, int, int]:
        header = self._header()
        rect = self.window.rect
        return rect.x + 52, rect.x + rect.width - 30, header.y + 68

    def thumb_x(self) -> int | None:
        """Return the screen x of the teal slider thumb, if found."""
        left, right, y = self._track()
        shot = None
        try:
            shot = self.op.screenshot(window=self.window)
        except Exception:
            shot = None
        best: list[int] = []
        for yy in range(y - 10, y + 11, 2):
            for xx in range(left - 10, right + 10, 2):
                try:
                    if shot is not None:
                        r, g, b = shot.pixel(xx - shot.rect.x, yy - shot.rect.y)
                    else:
                        r, g, b = self.op.pixel(xx, yy)
                except Exception:
                    continue
                if b > 100 and g > 80 and r < 60:
                    best.append(xx)
        return int(sum(best) / len(best)) if best else None

    def slide_to(self, fraction: float) -> None:
        """Drag the slider thumb to ``fraction`` (0 = left, 1 = right)."""
        fraction = max(0.0, min(1.0, float(fraction)))
        left, right, _y = self._track()
        target = int(left + (right - left) * fraction)
        current = self.thumb_x()
        if current is None:
            current = int((left + right) / 2)
        self.window.focus()
        self.op.drag(current, _y, target, _y, steps=25, duration=0.6)
        self.op.wait(0.8)

    def drag(self, fraction: float) -> None:
        self.slide_to(fraction)


class ReflectionFaceNormals(_TrimPart):
    """The ``Face Normals`` group."""

    def __init__(self, dialog: "ReflectionAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = ReflectionAnalysisGroup(dialog, "Face Normals")
        self.reverse = TrimRowButton(dialog, "Reverse Face Normal")
        self.interior = TrimRowButton(dialog, "Specify Interior Position")
        self.restore = TrimRowButton(dialog, "Restore All Face Normals")

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def reverse_face_normal(self) -> None:
        self.reverse.click()

    def pick_reverse_face(self, x: int, y: int, *, settle: float = 1.0) -> None:
        self.reverse.click()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def specify_interior_position(self, x: int, y: int, *,
                                 settle: float = 1.0) -> None:
        self.interior.click()
        self.window.focus()
        self.op.click(x, y)
        self.op.wait(settle)

    def restore_all_face_normals(self) -> None:
        self.restore.click()


class ReflectionSettings(_TrimPart):
    """The ``Settings`` group."""

    def __init__(self, dialog: "ReflectionAnalysisDialog") -> None:
        super().__init__(dialog)
        self.group = ReflectionAnalysisGroup(dialog, "Settings")
        self.image_size = TrimChoice(
            dialog, "Image Size", REFLECTION_IMAGE_SIZES)
        self.display_resolution = TrimChoice(
            dialog, "Display Resolution", REFLECTION_DISPLAY_RESOLUTIONS)
        self.show_facet_edges = ReflectionCheck(dialog, "Show Facet Edges")

    def expand(self) -> None:
        self.group.expand()

    def collapse(self) -> None:
        self.group.collapse()

    def set_reflectivity(self, percent: float) -> None:
        """Click the Face Reflectivity slider track at ``percent`` (0-100)."""
        value = max(0.0, min(100.0, float(percent)))
        line = self.find("Face Reflectivity")
        rect = self.window.rect
        left = rect.x + 65
        right = rect.x + rect.width - 25
        x = int(left + (right - left) * value / 100.0)
        self.window.focus()
        self.op.click(x, self._row_y(line))
        self.op.wait(0.8)

    def set_image_size(self, name: str) -> None:
        self.image_size.set_mode(name)
        self.op.wait(0.6)

    def image_size_value(self) -> str | None:
        return self.image_size.mode()

    def set_display_resolution(self, name: str) -> None:
        self.display_resolution.set_mode(name)
        self.op.wait(0.6)

    def display_resolution_value(self) -> str | None:
        return self.display_resolution.mode()

    def set_show_facet_edges(self, checked: bool) -> None:
        self.show_facet_edges.set_checked(checked)

    def show_facet_edges_checked(self) -> bool:
        return self.show_facet_edges.checked()


class ReflectionAnalysisFooter(TrimFooter):
    """Footer: OK, Apply, Cancel."""


class ReflectionDialogOptions(TrimDialogOptions):
    """Title-bar gear menu and the Help / Close icons."""

    def open_menu(self) -> TrimMenu:
        self._rebind()
        window = self.dialog.window
        window.focus()
        point = (window.rect.x + 14, window.rect.y + 12)
        self.op.click(*point)
        self.op.wait(0.8)
        self.op.move(900, 950)
        self.op.wait(0.3)
        full = self.op.ocr(full_screen=True)
        known = {_label_key(name) for name in REFLECTION_GEAR_ITEMS}
        known.update({"dialogoptions", "hidecollapsedgroups",
                      "showcollapsedgroups", "savefavorite",
                      "savefavoriteas", "collapsedialog", "reset", "help",
                      "help(f1)"})
        popup = [item for item in full
                 if window.rect.x - 60 <= item.x <= window.rect.x + 250
                 and window.rect.y + 20 <= item.y <= window.rect.y + 420
                 and _label_key(item.text) in known]
        if not popup:
            raise LookupError("Reflection Analysis Dialog Options menu did not open")
        return TrimMenu(self.dialog, window.rect.y, popup, point)


class ReflectionAnalysisDialog:
    """The whole NX Reflection Analysis dialog and its group objects."""

    TITLE = REFLECTION_ANALYSIS_DIALOG_TITLE

    def __init__(self, op: "NXOperator", window: Window | None = None) -> None:
        self.op = op
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.type = ReflectionType(self)
        self.target = ReflectionTarget(self)
        self.image = ReflectionImage(self)
        self.image_orientation = ReflectionImageOrientation(self)
        self.face_normals = ReflectionFaceNormals(self)
        self.settings = ReflectionSettings(self)
        self.footer = ReflectionAnalysisFooter(self)
        self.dialog_options = ReflectionDialogOptions(self)

        #: Every collapsible group, in NX 2606 order.
        self.groups = {
            "Target": ReflectionAnalysisGroup(self, "Target"),
            "Image": ReflectionAnalysisGroup(self, "Image"),
            "Image Orientation": ReflectionAnalysisGroup(self, "Image Orientation"),
            "Face Normals": ReflectionAnalysisGroup(self, "Face Normals"),
            "Settings": ReflectionAnalysisGroup(self, "Settings"),
        }

    # ------------------------------------------------------------- lifecycle
    @classmethod
    def open(cls, op: "NXOperator", *,
             timeout: float = 25.0) -> "ReflectionAnalysisDialog":
        """Open the Reflection Analysis dialog from the Analysis ribbon page."""
        existing = next((w for w in windows()
                         if w.process == "ugraf.exe"
                         and w.title.strip() == cls.TITLE), None)
        if existing is None:
            op.focus()
            lines = sorted(op.ocr(region=(0, 20, 1200, 60)),
                           key=lambda item: (item.y, item.x))
            tab = next((item for item in lines
                        if _label_key(item.text) == "analysis"), None)
            if tab is not None:
                op.click(*tab.center)
                op.wait(1.0)
            buttons = sorted(op.ocr(region=(600, 60, 500, 90)),
                             key=lambda item: (item.y, item.x))
            button = next((item for item in buttons
                           if "reflection" in _label_key(item.text)
                           and "section" not in _label_key(item.text)), None)
            if button is not None:
                op.click(*button.center)
            else:
                # NX 2606 calibrated Analysis ribbon position.
                op.click(789, 74)
            deadline = _now() + max(timeout, 15.0)
            while _now() < deadline:
                existing = next((w for w in windows()
                                 if w.process == "ugraf.exe"
                                 and w.title.strip() == cls.TITLE), None)
                if existing is not None:
                    break
                time.sleep(0.3)
        if existing is None:
            raise RuntimeError("Reflection Analysis dialog did not appear")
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
            raise LookupError("Reflection Analysis label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ----------------------------------------------------------- title bar
    def open_dialog_options(self) -> TrimMenu:
        return self.dialog_options.open_menu()

    def toggle_collapsed_groups(self) -> None:
        self.dialog_options.toggle_collapsed_groups()

    def save_favorite(self):
        return self.dialog_options.save_favorite()

    def save_favorite_as(self):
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

    # --------------------------------------------------------------- groups
    def show_all_groups(self) -> None:
        """Expand every group so that all controls are reachable."""
        for name in REFLECTION_SECTIONS:
            self.groups[name].expand()
