"""Objects for the NX 2606 **File > Export** menu and every export dialog.

The File tab exposes an ``Export`` entry whose flyout lists 24 export
commands.  Each command opens its own floating / docked dialog (or, for
"Polygon File...", the native Windows file dialog).  This module wraps both
layers:

* :class:`ExportMenu` - the File tab, the ``Export`` flyout and its 24
  :class:`ExportFormat` objects (``.open()`` opens one dialog).
* :class:`ExportDialog` and its format subclasses - the dialog as objects:
  tabs, ``export_from`` (Displayed Part / Existing Part), the output file
  row, option check boxes / value fields / choice rows, the ``Settings
  File`` row, the wizard / OK / Apply / Cancel footer and the title-bar gear
  menu.

Everything goes through the real UI: the File tab and flyout are clicked at
the calibrated 1832x1026 Designcenter layout, dialogs are located by title,
and fields are located through OCR labels.  No NX SDK, journal or batch path
is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    menu = op.open_export()             # the File > Export flyout
    print([item.label for item in menu.items])
    step = menu.open("step")            # Export STEP File dialog
    step.application_protocol.set_mode("AP242")
    step.output.set(r"C:\\tmp\\block.step")
    step.ok()
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import TYPE_CHECKING, Sequence

from .trim import (
    TrimCheck,
    TrimChoice,
    TrimDialogOptions,
    TrimFooter,
    TrimSelection,
    TrimValue,
    _TrimPart,
    _label_key,
)

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator
    from .window import Window

__all__ = [
    "EXPORT_ENTRIES",
    "EXPORT_MENU_LABELS",
    "EXPORT_DIALOG_TITLES",
    "EXPORT_PATH_LABELS",
    "ExportFormat",
    "ExportMenu",
    "ExportDialog",
    "ExportPathRow",
    "ExportRadioGroup",
    "ExportWizardFooter",
    "ExportTabs",
    "PartExportDialog",
    "ParasolidExportDialog",
    "UserDefinedFeatureExportDialog",
    "TechnicalDataPackageDialog",
    "PdfExportDialog",
    "CgmExportDialog",
    "StlExportDialog",
    "ThreeMfExportDialog",
    "ObjExportDialog",
    "IfcExportDialog",
    "PolygonFileDialog",
    "ExtendedRealityExportDialog",
    "AuthorHtmlDialog",
    "JtExportDialog",
    "VrmlExportDialog",
    "ImageExportDialog",
    "IgesExportDialog",
    "StepExportDialog",
    "DxfDwgExportDialog",
    "Exchange2dDialog",
    "HealGeometryDialog",
    "CatiaV4ExportDialog",
    "CatiaV5ExportDialog",
    "AcisExportDialog",
    "EXPORT_DIALOG_CLASSES",
]

#: (key, flyout label, dialog title, flyout description) observed on NX 2606.
EXPORT_ENTRIES = (
    ("part", "Part...", "Export Part",
     "Exports selected objects to a new or existing part file."),
    ("parasolid", "Parasolid...", "Export Parasolid",
     "Exports a part file or selected geometry to a Parasolid file."),
    ("udf", "User Defined Feature...", "User Defined Feature Wizard",
     "Exports a user defined feature definition part using geometry in the work part."),
    ("tdp", "Publish Technical Data Package...", "Publish Technical Data Package",
     "Creates a technical data package from part data as either 3D PDF or JT plus PDF."),
    ("pdf", "PDF...", "Export PDF",
     "Exports the currently displayed layout or drawing to a PDF file."),
    ("cgm", "CGM...", "Export CGM",
     "Exports the currently displayed layout or drawing to a CGM file."),
    ("stl", "STL...", "STL Export",
     "Exports selected solid and sheet bodies to an STL (Stereo Lithography) file."),
    ("3mf", "3MF...", "Export 3MF File",
     "Exports selected bodies to a 3MF (3D Manufacturing Format) file."),
    ("obj", "OBJ...", "Export OBJ File",
     "Exports a part file, selected geometry, or the control cages of selected subdivision bodies into an OBJ (Wavefront) file."),
    ("ifc", "IFC...", "Export IFC File",
     "Exports a part file into an IFC file."),
    ("ply", "Polygon File...", "Geometry Interface",
     "Exports selected geometry to a PLY (Vericut polygon) file."),
    ("xr", "Extended Reality...", "Export Extended Reality File",
     "Exports the entire part or selected bodies into a GLTF, GLB, or USDZ file for use with extended reality viewers."),
    ("html", "Author HTML...", "Author HTML",
     "Exports part file data to HTML files."),
    ("jt", "JT...", "Export JT",
     "Exports the contents of the displayed part to a JT file."),
    ("vrml", "VRML...", "VRML",
     "Exports solid and sheet bodies to a VRML file."),
    ("image", "Image...", "Export Image",
     "Captures an image of the graphics window and exports it to various file formats."),
    ("iges", "IGES...", "Export IGES File",
     "Exports a part file or selected geometry to an IGES file."),
    ("step", "STEP...", "Export STEP File",
     "Exports a part file or selected geometry into a STEP203, STEP214, or STEP242 file."),
    ("dxfdwg", "AutoCAD DXF/DWG...", "Export AutoCAD DXF/DWG File",
     "Exports a part or selected geometry to an AutoCAD DXF or DWG file as either 2D or 3D."),
    ("dx2d", "2D Exchange...", "2D Exchange Options",
     "Exports the projected 2D representation of a part or selected geometry to a Designcenter or IGES file."),
    ("heal", "Heal Geometry...", "Heal Geometry",
     "Corrects geometry and topology problems often associated with imported or exported data."),
    ("catiav4", "CATIA V4...", "Export CATIA V4 File",
     "Exports selected solid and sheet bodies to a CATIA V4 model file."),
    ("catiav5", "CATIA V5...", "Export CATIA V5 File",
     "Exports a part file or selected geometry to CATIA V5."),
    ("acis", "ACIS...", "Export to ACIS Options",
     "Exports a part file or selected geometry to an ACIS file."),
)

EXPORT_MENU_LABELS = {key: label for key, label, _title, _desc in EXPORT_ENTRIES}
EXPORT_DIALOG_TITLES = {key: title for key, _label, title, _desc in EXPORT_ENTRIES}

#: Output file row label inside each dialog ("Export to" / "Destination" row).
EXPORT_PATH_LABELS = {
    "parasolid": "Parasolid File",
    "tdp": "Save TDP File",
    "pdf": "Save PDF File",
    "cgm": "Save CGM File",
    "stl": "STL File",
    "3mf": "3MF File",
    "obj": "OBJ File",
    "ifc": "IFC File",
    "xr": "File Location",
    "image": "Location",
    "iges": "IGES File",
    "step": "STEP File",
    "dxfdwg": "Output File",
    "dx2d": "Output File",
    "heal": "Output File",
    "catiav4": "CATIA V4 File",
    "catiav5": "CATIA V5 File",
    "acis": "ACIS File",
    "jt": "Output File",
    "vrml": "VRML File",
    "html": "Select Output File",
    "ply": "File name",
    "udf": "Part Name",
    "part": "Specify Part",
}

#: Calibrated menu coordinates on the 1832x1026 Designcenter layout.
_FILE_TAB = (30, 47)
_EXPORT_ENTRY = (56, 394)
_TOP_ITEMS = {
    "part": (256, 76), "parasolid": (266, 134), "udf": (286, 192),
    "tdp": (320, 260), "pdf": (255, 318), "cgm": (257, 376),
    "stl": (254, 434), "3mf": (256, 492), "obj": (255, 550),
    "ifc": (252, 608), "ply": (277, 665), "xr": (290, 724),
    "html": (281, 791), "jt": (250, 850), "vrml": (260, 917),
}
_BOTTOM_ITEMS = {
    "image": (262, 446), "iges": (257, 512), "step": (257, 570),
    "dxfdwg": (300, 628), "dx2d": (279, 695), "heal": (285, 753),
    "catiav4": (270, 810), "catiav5": (270, 869), "acis": (257, 927),
}


# --------------------------------------------------------------------- menu
class ExportFormat:
    """One entry of the File > Export flyout."""

    def __init__(self, menu: "ExportMenu", key: str, label: str,
                 title: str, description: str) -> None:
        self.menu = menu
        self.op = menu.op
        self.key = key
        self.label = label
        self.title = title
        self.description = description

    def __repr__(self) -> str:
        return "ExportFormat(%r, %r)" % (self.key, self.label)

    def open(self, *, timeout: float | None = None) -> "ExportDialog":
        return self.menu.open(self.key, timeout=timeout)


class ExportMenu:
    """The NX 2606 File tab -> Export flyout with its 24 commands."""

    FILE_TAB = _FILE_TAB
    EXPORT_ENTRY = _EXPORT_ENTRY
    TOP_ITEMS = _TOP_ITEMS
    BOTTOM_ITEMS = _BOTTOM_ITEMS
    WHEEL_STEPS = 25
    WHEEL_AT = (320, 620)

    def __init__(self, op: "NXOperator") -> None:
        self.op = op
        self.items = tuple(
            ExportFormat(self, key, label, title, desc)
            for key, label, title, desc in EXPORT_ENTRIES
        )

    # ------------------------------------------------------------ lookup
    def keys(self) -> tuple[str, ...]:
        return tuple(item.key for item in self.items)

    def labels(self) -> tuple[str, ...]:
        return tuple(item.label for item in self.items)

    def format(self, name: str) -> ExportFormat:
        wanted = str(name).strip().lower()
        for item in self.items:
            if wanted in (item.key, item.label.rstrip(".").lower(),
                          item.title.lower(), item.label.lower()):
                return item
        raise KeyError("unknown NX export entry: %r" % name)

    # ------------------------------------------------------------ menu UI
    def sidebar_shown(self) -> bool:
        """The File tab menu is a separate window titled ``&File``."""
        from .window import windows
        return any(w.process == "ugraf.exe" and w.title.strip() == "&File"
                   for w in windows())

    def flyout_shown(self) -> bool:
        from .window import windows
        return any(w.process == "ugraf.exe" and w.title.strip() == "&Export"
                   for w in windows())

    def _close_displayed_dialogs(self) -> None:
        for _ in range(6):
            window = _visible_dialog_window()
            if window is None:
                break
            self.op.chord("esc")
            self.op.wait(0.4)

    def show(self) -> "ExportMenu":
        """Open the File tab and hover ``Export`` to display the flyout."""
        self._close_displayed_dialogs()
        self.op.focus()
        self.op.wait(0.3)
        self.op.click(*self.FILE_TAB)
        self.op.wait(1.0)
        self.op.mouse.hover(*self.EXPORT_ENTRY)
        self.op.wait(1.3)
        return self

    def scroll_to_bottom(self) -> "ExportMenu":
        for _ in range(self.WHEEL_STEPS):
            self.op.mouse.wheel(-3, at=self.WHEEL_AT)
            self.op.wait(0.2)
        self.op.wait(0.8)
        return self

    def close(self) -> None:
        for _ in range(4):
            self.op.chord("esc")
            self.op.wait(0.35)
            if not self.flyout_shown() and not self.sidebar_shown():
                break

    def open(self, name: str, *, timeout: float | None = None) -> "ExportDialog":
        """Open one export command and return its dialog object."""
        item = self.format(name)
        dialog_class = EXPORT_DIALOG_CLASSES[item.key]
        existing = _visible_dialog_window(item.title)
        if existing is not None:
            existing.focus()
            self.op.wait(0.3)
            return dialog_class(self.op, existing, menu=self)
        self.show()
        if item.key in self.BOTTOM_ITEMS:
            self.scroll_to_bottom()
            point = self.BOTTOM_ITEMS[item.key]
        else:
            point = self.TOP_ITEMS[item.key]
        self.op.click(*point)
        deadline = time.time() + (timeout if timeout is not None else 14.0)
        while time.time() < deadline:
            self.op.wait(0.35)
            window = _visible_dialog_window(item.title)
            if window is not None:
                window.focus()
                self.op.wait(0.3)
                return dialog_class(self.op, window, menu=self)
        raise RuntimeError("NX export dialog did not open: %s" % item.title)


def _visible_dialog_window(title: str | None = None) -> "Window | None":
    from .window import windows
    for w in windows():
        if w.process != "ugraf.exe":
            continue
        name = w.title.strip()
        if name in ("Designcenter Modeling", "Designcenter") or name.startswith("&"):
            continue
        if w.rect.width < 150 or w.rect.height < 100:
            continue
        if title is None:
            return w
        if name == title:
            return w
    return None


# ------------------------------------------------------------------ dialog
class ExportPathRow(_TrimPart):
    """An editable file path row (``STL File``, ``STEP File``, ...)."""

    def __init__(self, dialog: "ExportDialog", label: str, *,
                 occurrence: int = 0) -> None:
        super().__init__(dialog)
        self.label = label
        self.occurrence = occurrence

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        try:
            return self.find(self.label, index=self.occurrence, lines=lines)
        except LookupError:
            source = self.lines() if lines is None else list(lines)
            wanted = _label_key(self.label)
            for item in sorted(source, key=lambda i: (i.y, i.x)):
                if item.y > self.window.rect.y + 32 and wanted in _label_key(item.text):
                    return item
            raise

    def value_line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine | None":
        """The indented path text sits on the row below its label."""
        source = self.lines() if lines is None else list(lines)
        def looks_like_path(item: "OcrLine") -> bool:
            text = item.text.strip()
            return ":" in text and ("\\" in text or "/" in text)

        try:
            label = self.line(lines=source)
        except LookupError:
            paths = [item for item in source if looks_like_path(item)
                     and item.y > self.window.rect.y + 32]
            return max(paths, key=lambda item: len(item.text.strip())) if paths else None
        below = [item for item in source
                 if label.y + 8 <= item.y <= label.y + 52
                 and item.text.strip() not in ("", "X", "x", "...", "..")]
        if not below:
            return None
        paths = [item for item in below if looks_like_path(item)]
        if paths:
            return max(paths, key=lambda item: len(item.text.strip()))
        return max(below, key=lambda item: len(item.text.strip()))

    def value(self) -> str | None:
        value = self.value_line()
        return value.text.strip() if value is not None else None

    def set(self, path: str | Path, *, settle: float = 0.5) -> None:
        line = self.line()
        target = self.value_line()
        if target is None:
            raise LookupError("export path row %r not found" % self.label)
        x, y = int(target.center[0]), self._row_y(target)
        rect = self.window.rect
        x = max(rect.x + 10, min(x, rect.x + rect.width - 20))
        self.window.focus()
        self.op.double_click(x, y)
        self.op.wait(0.2)
        for key in ("home", "shift+end"):
            self.op.chord(key)
            self.op.wait(0.05)
        self.op.type_text(str(path))
        self.op.wait(0.2)
        self.op.chord("enter")
        self.op.wait(settle)


class ExportWizardFooter(_TrimPart):
    """Wizard footer: Back / Next / Finish / OK / Apply / Cancel."""

    def _click(self, label: str, *, settle: float = 1.4) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    def ok(self) -> None:
        self._click("OK", settle=2.0)

    def apply(self) -> None:
        self._click("Apply", settle=2.0)

    def cancel(self) -> None:
        self._click("Cancel", settle=1.0)

    def back(self) -> None:
        self._click("Back")

    def next(self) -> None:
        self._click("Next >")

    def finish(self) -> None:
        self._click("Finish", settle=2.0)


class ExportTabs(_TrimPart):
    """The tab strip of a multi-page export dialog."""

    def __init__(self, dialog: "ExportDialog", names: Sequence[str]) -> None:
        super().__init__(dialog)
        self.names = tuple(names)

    def visible(self) -> tuple[str, ...]:
        keys = {_label_key(name) for name in self.names}
        found = []
        for line in self.lines():
            text = line.text.strip()
            if _label_key(text) in keys or any(
                    _label_key(name) in _label_key(text) for name in self.names):
                found.append(text)
        return tuple(found)

    def select(self, name: str) -> None:
        for line in self.lines():
            if _label_key(line.text).startswith(_label_key(name)):
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(0.9)
                return
        raise LookupError("export tab not found: %r" % name)


class ExportRadioGroup(_TrimPart):
    """A row of radio buttons (Application Protocol, Export As, Export to)."""

    def __init__(self, dialog: "ExportDialog", labels: Sequence[str],
                 current: str | None = None) -> None:
        super().__init__(dialog)
        self.labels = tuple(labels)
        self.current = current

    def select(self, name: str) -> None:
        wanted = _label_key(name)
        for label in self.labels:
            if wanted == _label_key(label) or wanted in _label_key(label):
                line = self.find(label, contains=True)
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(0.8)
                self.current = label
                return
        raise ValueError("unknown radio option: %r" % name)

    set_mode = select
    set = select


class ExportDialog:
    """Base object for an NX export dialog window."""

    KEY = ""
    TITLE = ""
    TABS: tuple[str, ...] = ()
    EXPORT_FROM = ("Displayed Part", "Existing Part")

    def __init__(self, op: "NXOperator", window: "Window | None" = None,
                 *, menu: "ExportMenu | None" = None) -> None:
        self.op = op
        self.menu = menu
        self.key = self.KEY
        self.title = self.TITLE
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.footer = ExportWizardFooter(self)
        self.dialog_options = TrimDialogOptions(self)
        self.tabs = ExportTabs(self, self.TABS) if self.TABS else None
        self.export_from = TrimChoice(self, "Export from", self.EXPORT_FROM)
        path_label = EXPORT_PATH_LABELS.get(self.KEY)
        self.output = ExportPathRow(self, path_label) if path_label else None

    # ------------------------------------------------------------- basics
    def exists(self) -> bool:
        from .window import windows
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
        return lines

    def lines(self) -> list["OcrLine"]:
        return self.read_lines()

    def text(self) -> str:
        return " ".join(line.text for line in self.lines())

    def labels(self) -> tuple[str, ...]:
        return tuple(line.text.strip() for line in self.lines()
                     if line.text.strip())

    def find(self, needle: str, *, exact: bool = True, index: int = 0,
             contains: bool = False,
             lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        wanted = _label_key(needle)
        source = self.lines() if lines is None else list(lines)
        matches: list["OcrLine"] = []
        for _attempt in range(3 if lines is None else 1):
            matches = [line for line in source
                       if (_label_key(line.text) == wanted
                           if exact and not contains
                           else wanted in _label_key(line.text))]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches or lines is not None or _attempt == 2:
                break
            self.op.wait(0.3)
            source = self.lines()
        if len(matches) <= index:
            raise LookupError("export label %r not found" % needle)
        return matches[index]

    @staticmethod
    def _row_y(line: "OcrLine") -> int:
        return line.y + max(4, line.height // 2)

    # ---------------------------------------------------------- controls
    def checkbox(self, label: str, *, occurrence: int = 0,
                 contains: bool = False) -> TrimCheck:
        return TrimCheck(self, label, occurrence=occurrence, contains=contains)

    def value(self, label: str, *, occurrence: int = 0,
              contains: bool = False) -> TrimValue:
        return TrimValue(self, label, occurrence=occurrence, contains=contains)

    def choice(self, label: str, values: Sequence[str] | None = None, *,
               occurrence: int = 0, contains: bool = False) -> TrimChoice:
        return TrimChoice(self, label, values, occurrence=occurrence)

    def selection(self, label: str, prefix: str | None = None) -> TrimSelection:
        return TrimSelection(self, label, prefix)

    def radio(self, label: str) -> TrimCheck:
        return TrimCheck(self, label)

    def radio_group(self, labels: Sequence[str], current: str | None = None) -> ExportRadioGroup:
        return ExportRadioGroup(self, labels, current)

    def button(self, label: str, *, settle: float = 1.2) -> None:
        line = self.find(label)
        self.window.focus()
        self.op.click(*line.center)
        self.op.wait(settle)

    # ------------------------------------------------------------ footer
    def ok(self) -> None:
        self.footer.ok()

    def apply(self) -> None:
        self.footer.apply()

    def cancel(self) -> None:
        self.footer.cancel()

    def set_output(self, path: str | Path) -> None:
        if self.output is None:
            raise RuntimeError("%s dialog has no output file row" % self.TITLE)
        self.output.set(path)

    def close(self) -> None:
        self.dialog_options.close_titlebar()

    def capture(self, path: str, *, full_screen: bool = False) -> None:
        self.refresh()
        self.window.focus()
        self.op.wait(0.2)
        if full_screen:
            self.op.screenshot_full(path)
        else:
            self.op.screenshot(path, window=self.window)


class PartExportDialog(ExportDialog):
    """**Export Part**: New / Existing part specification and transfer options."""

    KEY = "part"
    TITLE = "Export Part"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.new = self.radio("New")
        self.existing = self.radio("Existing")
        self.specify_part = self.selection("Specify Part", "SpecifyPart")
        self.exported_position = self.selection("Specify Exported Position",
                                                "SpecifyExportedPosition")
        self.object_scope = self.choice(
            "Object Selection Scope", ("Work Part Only", "All Objects"))
        self.class_selection = self.checkbox("Class Selection")
        self.drawing_selection = self.checkbox("Drawing Selection")
        self.fully_load_parts = self.checkbox("Fully Load Parts")
        self.highlight_choice = self.checkbox("Highlight Choice")
        self.selected_objects = self.checkbox("Selected Objects")
        self.objects_to_be_copied = self.checkbox("Objects to be Copied")
        self.information = self.checkbox("Information")
        self.restart_selection = self.checkbox("Restart Selection")
        self.remove_parameters = self.radio("Remove Parameters")
        self.retain_internal = self.radio("Retain Internal Parameters")
        self.retain_all = self.radio("Retain All Parameters")
        self.copy_if_referenced = self.radio("Copy if Referenced")
        self.link_to_originals = self.radio("Link to Originals")


class ParasolidExportDialog(ExportDialog):
    KEY = "parasolid"
    TITLE = "Export Parasolid"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.export_data = self.choice("Export", ("Entire Part", "Curves",
                                                   "Sheets", "Solids"))
        self.parasolid_version = self.choice("Parasolid Version", ("Current",))
        self.flatten_assembly = self.checkbox("Flatten Assembly")
        self.settings_file = self.checkbox("Settings File")


class UserDefinedFeatureExportDialog(ExportDialog):
    KEY = "udf"
    TITLE = "User Defined Feature Wizard"
    TABS = ("Definition", "Features", "Expressions", "References")

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.name = self.value("Name", contains=True)
        self.part_name = self.value("Part Name", contains=True)
        self.browse = self.button


class TechnicalDataPackageDialog(ExportDialog):
    KEY = "tdp"
    TITLE = "Publish Technical Data Package"
    TABS = ("Technical Data Package", "Attachments")

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.method = self.choice("Method", ("3D PDF",))
        self.name = self.value("Name", contains=True)
        self.description = self.value("Description", contains=True)
        self.model_views = self.choice("Include", ("All Views",))
        self.include = self.choice("Include", ("All Views",))
        self.open_published_pdf = self.checkbox("Open Published PDF")
        self.settings = self.checkbox("Settings")


class PdfExportDialog(ExportDialog):
    KEY = "pdf"
    TITLE = "Export PDF"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.source = self.choice("Source", ("Current Display",))
        self.append_to_pdf = self.checkbox("Append to PDF File")
        self.print_properties = self.checkbox("Print Properties")
        self.settings = self.checkbox("Settings")


class CgmExportDialog(ExportDialog):
    KEY = "cgm"
    TITLE = "Export CGM"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.source = self.choice("Source", ("Current Display",))
        self.properties = self.checkbox("Properties")
        self.settings = self.checkbox("Settings")


class StlExportDialog(ExportDialog):
    KEY = "stl"
    TITLE = "STL Export"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.objects = self.selection("Select Object", "SelectObject")
        # NX labels the ASCII STL option "Text".
        self.file_type = self.choice("Output File Type", ("Binary", "Text"))
        self.chordal_tolerance = self.value("Chordal Tolerance")
        self.angular_tolerance = self.value("Angular Tolerance")
        self.file_header = self.value("Optional STL File Header")
        self.triangle_display = self.checkbox("Triangle Display")
        self.review_errors = self.checkbox("Review Errors")


class ThreeMfExportDialog(ExportDialog):
    KEY = "3mf"
    TITLE = "Export 3MF File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.objects = self.selection("Select Body", "SelectBody")
        self.file_label = "3MF File"
        self.retain_assembly_structure = self.checkbox("Retain Assembly Structure")
        self.chordal_tolerance = self.value("Chordal Tolerance")
        self.angular_tolerance = self.value("Angular tolerance")
        self.show_information_window = self.checkbox("Show Information Window")


class ObjExportDialog(ExportDialog):
    KEY = "obj"
    TITLE = "Export OBJ File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.geometry_type = self.choice("Geometry Type", ("Facet",))
        self.export_data = self.choice("Export", ("Entire Part",))
        self.units = self.choice("OBJ File Units",
                                 ("Millimeters", "Centimeters", "Meters", "Inches"))
        self.chordal_tolerance = self.value("Chordal Tolerance")
        self.angular_tolerance = self.value("Angular Tolerance")
        self.flatten_assembly_structure = self.checkbox("Flatten Assembly Structure")
        self.define_exported_position = self.checkbox("Define Exported Position")
        self.settings_file = self.checkbox("Settings File")


class IfcExportDialog(ExportDialog):
    KEY = "ifc"
    TITLE = "Export IFC File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.export_data = self.choice("Export", ("Entire Part",))
        self.export_attributes = self.checkbox("Export User Defined Attributes")
        self.filter_by_categories = self.checkbox("Filter by Categories")
        self.filter_by_attributes = self.checkbox("Filter by Attributes")
        self.use_lightweight = self.checkbox("Use Lightweight Representation")
        self.specify_tolerance = self.checkbox("Specify Tolerance")


class PolygonFileDialog(ExportDialog):
    """**Polygon File...** opens the native Windows *Geometry Interface* dialog."""

    KEY = "ply"
    TITLE = "Geometry Interface"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)

        class _NativeFooter(ExportWizardFooter):
            def _click(self, label, *, settle=1.4):
                name = {"OK": ("OK", "确定", "保存")}.get(label, (label,))
                for candidate in name:
                    try:
                        line = self.find(candidate)
                        break
                    except LookupError:
                        continue
                else:
                    raise LookupError(label)
                self.window.focus()
                self.op.click(*line.center)
                self.op.wait(settle)

        self.footer = _NativeFooter(self)


class ExtendedRealityExportDialog(ExportDialog):
    KEY = "xr"
    TITLE = "Export Extended Reality File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.object_to_export = self.choice("Export", ("Entire Part",))
        self.exported_position = self.checkbox("Exported Position")
        self.coordinate_system = self.choice("Coordinate System",
                                             ("Absolute CSYS",))
        self.format = self.choice("Format", ("GLTF", "GLB", "USDZ"))
        self.settings = self.checkbox("Settings")


class AuthorHtmlDialog(ExportDialog):
    KEY = "html"
    TITLE = "Author HTML"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.apply_to = self.choice("Apply to", ("Assembly",))
        self.select_output_file = self.checkbox("Select Output File")
        self.select_template = self.checkbox("Select Template")


class JtExportDialog(ExportDialog):
    KEY = "jt"
    TITLE = "Export JT"
    TABS = ("Files", "Tessellation Data to Export")

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.export_data = self.choice("Export", ("Entire Part",))
        self.configuration_file = self.checkbox("Load Configuration File from")
        self.save_as = self.checkbox("Save As")
        self.organize_jt_files = self.checkbox("Organize JT Files")


class VrmlExportDialog(ExportDialog):
    KEY = "vrml"
    TITLE = "VRML"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.output_type = self.choice("Output Type",
                                       ("VRML 2.0 (Animated)", "VRML 1.0"))
        self.tolerance = self.value("Tolerance")
        self.more_options = self.button


class ImageExportDialog(ExportDialog):
    KEY = "image"
    TITLE = "Export Image"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.input = self.choice("Input", ("Graphics Area",))
        self.format = self.choice("Format", ("PNG", "JPEG", "TIFF", "BMP"))
        self.settings = self.checkbox("Settings")


class IgesExportDialog(ExportDialog):
    KEY = "iges"
    TITLE = "Export IGES File"
    TABS = ("Files", "Data to Export", "Advanced")

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.settings_file = self.checkbox("Settings File")


class StepExportDialog(ExportDialog):
    KEY = "step"
    TITLE = "Export STEP File"
    TABS = ("Files", "Data to Export", "Advanced")

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        # NX 2606 shows Application Protocol as three radio buttons.
        self.ap203 = self.radio("AP203")
        self.ap214 = self.radio("AP214")
        self.ap242 = self.radio("AP242")
        self.application_protocol = self.radio_group(
            ("AP203", "AP214", "AP242"), "AP214")
        self.settings_file = self.checkbox("Settings File")


class DxfDwgExportDialog(ExportDialog):
    KEY = "dxfdwg"
    TITLE = "Export AutoCAD DXF/DWG File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.steps = ("Data to Export", "Options", "Fonts", "Line Styles",
                      "Crosshatch", "Input and Output", "Save Settings",
                      "Load Settings")
        self.output_format = self.radio_group(("DXF Format", "DWG Format"))
        self.export_as = self.radio_group(("2D", "3D", "CGM"))

    def set_format(self, name: str) -> None:
        self.output_format.select(name)


class Exchange2dDialog(ExportDialog):
    KEY = "dx2d"
    TITLE = "2D Exchange Options"
    TABS = ("Files", "Data to Export", "Advanced")

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.output_as = self.choice("Output As", ("Part File", "IGES File"))
        self.settings_file = self.checkbox("Settings File")


class HealGeometryDialog(ExportDialog):
    KEY = "heal"
    TITLE = "Heal Geometry"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.tiny_tolerance = self.value("Tiny Tolerance")
        self.specify_output_file = self.checkbox("Specify Output File")


class CatiaV4ExportDialog(ExportDialog):
    KEY = "catiav4"
    TITLE = "Export CATIA V4 File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.objects = self.selection("Select Object", "SelectObject")
        self.settings_file = self.checkbox("Settings File")
        self.output_solid_body_as = self.choice("Output Solid Body As",
                                                ("SOLIDE", "SHELL"))


class CatiaV5ExportDialog(ExportDialog):
    KEY = "catiav5"
    TITLE = "Export CATIA V5 File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.export_data = self.choice("Export", ("Entire Part",))
        self.include_wireframe = self.checkbox("Include Independent Wireframe")
        self.include_hidden = self.checkbox("Include Hidden Objects")
        self.include_coordinate_systems = self.checkbox("Include Coordinate Systems")
        self.include_reference_geometry = self.checkbox("Include Reference Geometry")
        self.enable_hybrid_design = self.checkbox("Enable Hybrid Design")
        self.settings_file = self.checkbox("Settings File")


class AcisExportDialog(ExportDialog):
    KEY = "acis"
    TITLE = "Export to ACIS Options"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.export_data = self.choice("Export", ("Entire Part",))
        self.version = self.choice("ACIS Version", ("R22",))
        self.settings_file = self.checkbox("Settings File")


EXPORT_DIALOG_CLASSES = {
    "part": PartExportDialog,
    "parasolid": ParasolidExportDialog,
    "udf": UserDefinedFeatureExportDialog,
    "tdp": TechnicalDataPackageDialog,
    "pdf": PdfExportDialog,
    "cgm": CgmExportDialog,
    "stl": StlExportDialog,
    "3mf": ThreeMfExportDialog,
    "obj": ObjExportDialog,
    "ifc": IfcExportDialog,
    "ply": PolygonFileDialog,
    "xr": ExtendedRealityExportDialog,
    "html": AuthorHtmlDialog,
    "jt": JtExportDialog,
    "vrml": VrmlExportDialog,
    "image": ImageExportDialog,
    "iges": IgesExportDialog,
    "step": StepExportDialog,
    "dxfdwg": DxfDwgExportDialog,
    "dx2d": Exchange2dDialog,
    "heal": HealGeometryDialog,
    "catiav4": CatiaV4ExportDialog,
    "catiav5": CatiaV5ExportDialog,
    "acis": AcisExportDialog,
}
