"""Objects for the NX 2606 **File > Import** menu and every import dialog.

The File tab exposes an ``Import`` entry whose flyout lists 28 import
commands (15 visible without scrolling, 13 more after scrolling to the end).
Each command opens its own dialog: a docked options dialog, a wizard
(DXF/DWG, IFC, Revit), a native Windows file picker with NX options (CGM,
Points, Steinbichler) or the AutoCAD Block / I-deas symbol importers.  This
module wraps both layers:

* :class:`ImportMenu` - the File tab, the ``Import`` flyout and its 28
  :class:`ImportFormat` objects (``.open()`` opens one dialog).
* :class:`ImportDialog` and its format subclasses - the dialog as objects:
  tabs, ``import_from`` / ``import_to`` choices, the input file row, option
  check boxes / value fields / choice rows, the ``Settings File`` row, the
  wizard / OK / Apply / Cancel footer and the title-bar gear menu.

Everything goes through the real UI: the File tab and flyout are clicked at
the calibrated 1832x1026 Designcenter layout, dialogs are located by title,
and fields are located through OCR labels.  No NX SDK, journal or batch path
is used::

    from nxoperator import NXOperator

    op = NXOperator("Designcenter")
    menu = op.open_import()             # the File > Import flyout
    print([item.label for item in menu.items])
    step = menu.open("step214")         # Import STEP214 File dialog
    step.output.set(r"C:\\tmp\\block.step")
    step.import_to.select("Work Part")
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
    TrimSelection,
    TrimValue,
    _TrimPart,
    _label_key,
)

if TYPE_CHECKING:  # pragma: no cover
    from .operator import NXOperator
    from .window import Window

__all__ = [
    "IMPORT_ENTRIES",
    "IMPORT_MENU_LABELS",
    "IMPORT_DIALOG_TITLES",
    "IMPORT_PATH_LABELS",
    "IMPORT_SOLVERS",
    "ImportFormat",
    "ImportMenu",
    "ImportDialog",
    "ImportPathRow",
    "ImportFileNameRow",
    "ImportTabs",
    "ImportWizardFooter",
    "ImportRadioGroup",
    "PartImportDialog",
    "ParasolidImportDialog",
    "CgmImportDialog",
    "VrmlImportDialog",
    "DxfDwgImportDialog",
    "AutoCadBlockImportDialog",
    "IdeasSymbolImportDialog",
    "PointsImportDialog",
    "StlImportDialog",
    "ThreeMfImportDialog",
    "ObjImportDialog",
    "IfcImportDialog",
    "RevitImportDialog",
    "G3dImportDialog",
    "RhinoImportDialog",
    "ThreeDxmlImportDialog",
    "InventorImportDialog",
    "GeospatialImportDialog",
    "IgesImportDialog",
    "Step203ImportDialog",
    "Step214ImportDialog",
    "Step242ImportDialog",
    "SteinbichlerImportDialog",
    "CatiaV4ImportDialog",
    "CatiaV5ImportDialog",
    "CreoImportDialog",
    "AcisImportDialog",
    "SimulationImportDialog",
    "IMPORT_DIALOG_CLASSES",
]

#: (key, flyout label, dialog title, flyout description) observed on NX 2606.
IMPORT_ENTRIES = (
    ("part", "Part...", "Import Part",
     "Imports a part file or assembly into the work part."),
    ("parasolid", "Parasolid...", "Import Parasolid",
     "Imports a Parasolid file into the work part."),
    ("cgm", "CGM...", "Import CGM File",
     "Imports a CGM file into the work part."),
    ("vrml", "VRML...", "Import VRML",
     "Imports a VRML model into the work part as an unparameterized feature."),
    ("dxfdwg", "AutoCAD DXF/DWG...", "Import AutoCAD DXF/DWG File",
     "Imports a DXF or DWG file into the work part or into a new part."),
    ("acu_block", "AutoCAD Block...", "Import AutoCAD Block",
     "Imports AutoCAD blocks as Designcenter custom symbols or 2D Components."),
    ("ideas", "I-deas Symbol...", "Import I-deas Symbol",
     "Imports I-deas symbols as Designcenter custom symbols."),
    ("points", "Points from File...", "Import Points from File",
     "Imports points from ASCII files."),
    ("stl", "STL...", "STL Import",
     "Imports an STL (Stereo Lithography) file into the work part."),
    ("3mf", "3MF...", "3MF Import",
     "Imports a 3MF (3D Manufacturing Format) file into the work part."),
    ("obj", "OBJ...", "Import OBJ File",
     "Imports OBJ as subdivision geometry into the work part or as facet geometry into the work or a new part."),
    ("ifc", "IFC...", "Import IFC File",
     "Imports an IFC file into the work part."),
    ("revit", "REVIT...", "Import Revit File",
     "Imports a REVIT file into the work part or into a new part."),
    ("g3d", "G3D...", "Import G3D File",
     "Imports a G3D file into the work part."),
    ("rhino", "Rhino...", "Import Rhino File",
     "Imports a Rhino file (.3dm) into the work part."),
    ("3dxml", "3DXML...", "Import 3DXML File",
     "Imports a 3DXML file (.3dxml) into the work part."),
    ("inventor", "Inventor...", "Import Inventor File",
     "Imports an Inventor file (.ipt, .iam) into the work part."),
    ("geospatial", "Geospatial Data...", "Import Geospatial Data",
     "Imports a geospatial data file into the work part."),
    ("iges", "IGES...", "Import IGES File",
     "Imports an IGES file into the work part or into a new part."),
    ("step203", "STEP203...", "Import STEP203 File",
     "Imports a STEP203 file into the work part or into a new part."),
    ("step214", "STEP214...", "Import STEP214 File",
     "Imports a STEP214 file into the work part or into a new part."),
    ("step242", "STEP242...", "Import STEP242 File",
     "Imports a STEP242 file into the work part or into a new part."),
    ("steinbichler", "Steinbichler...", "Import Steinbichler File",
     "Imports a Steinbichler white light scanner file, which contains polygon data of freeform surfaces, into the work part."),
    ("catiav4", "CATIA V4...", "Import CATIA V4 File",
     "Imports a CATIA V4 model or export file into the work part."),
    ("catiav5", "CATIA V5...", "Import CATIA V5 File",
     "Imports a CATIA V5 CATPart, CATProduct, CATShape, or CGR file into the work part."),
    ("creo", "Creo...", "Import Creo File",
     "Imports a Creo solid model into the work part."),
    ("acis", "ACIS...", "Import from ACIS Options",
     "Imports an ACIS file into the work part."),
    ("simulation", "Simulation...", "Import",
     "Imports an input file created for an external solver and generates a new FEM and SIM."),
)

IMPORT_MENU_LABELS = {key: label for key, label, _title, _desc in IMPORT_ENTRIES}
IMPORT_DIALOG_TITLES = {key: title for key, _label, title, _desc in IMPORT_ENTRIES}

#: Input file row label inside each dialog.
IMPORT_PATH_LABELS = {
    "parasolid": "Parasolid File",
    "vrml": "VRML File",
    "dxfdwg": "DXF/DWG File",
    "stl": "STL File",
    "3mf": "3MF File",
    "obj": "OBJ File",
    "ifc": "Input IFC File",
    "revit": "Input Revit File",
    "g3d": "Input G3D File",
    "rhino": "Input Rhino File",
    "3dxml": "Input 3DXML File",
    "inventor": "Input Inventor File",
    "iges": "IGES File",
    "step203": "STEP203 File",
    "step214": "STEP214 File",
    "step242": "STEP242 File",
    "catiav4": "CATIA V4 File",
    "catiav5": "CATIA V5 File",
    "creo": "Creo File",
    "acis": "ACIS File",
}

#: Solver choices of the Simulation... entry ("Import" dialog).
IMPORT_SOLVERS = (
    "Simcenter Nastran",
    "Simcenter Samcef",
    "Simcenter 3D Thermal/Flow",
    "Simcenter 3D Space Systems Thermal",
    "Simcenter 3D Electronic Systems Cooling",
    "Simcenter 3D Multiphysics",
    "Simcenter 3D Noise and Vibration",
    "Simcenter 3D Smart Virtual Sensing",
    "Simcenter MAGNET",
    "MSC Nastran",
    "ANSYS",
)

#: Calibrated menu coordinates on the 1832x1026 Designcenter layout.
_FILE_TAB = (30, 47)
_IMPORT_ENTRY = (52, 363)
_TOP_ITEMS = {
    "part": (256, 77), "parasolid": (268, 134), "cgm": (257, 202),
    "vrml": (261, 269), "dxfdwg": (300, 336), "acu_block": (286, 394),
    "ideas": (282, 461), "points": (286, 528), "stl": (254, 586),
    "3mf": (256, 644), "obj": (255, 702), "ifc": (253, 760),
    "revit": (261, 819), "g3d": (257, 877), "rhino": (260, 934),
}
_BOTTOM_ITEMS = {
    "g3d": (256, 97), "rhino": (260, 154), "3dxml": (265, 212),
    "inventor": (268, 272), "geospatial": (287, 329), "iges": (257, 396),
    "step203": (268, 454), "step214": (268, 511), "step242": (268, 569),
    "steinbichler": (277, 628), "catiav4": (270, 686), "catiav5": (270, 744),
    "creo": (257, 803), "acis": (257, 860), "simulation": (274, 927),
}


# --------------------------------------------------------------------- menu
class ImportFormat:
    """One entry of the File > Import flyout."""

    def __init__(self, menu: "ImportMenu", key: str, label: str,
                 title: str, description: str) -> None:
        self.menu = menu
        self.op = menu.op
        self.key = key
        self.label = label
        self.title = title
        self.description = description

    def __repr__(self) -> str:
        return "ImportFormat(%r, %r)" % (self.key, self.label)

    def open(self, *, timeout: float | None = None) -> "ImportDialog":
        return self.menu.open(self.key, timeout=timeout)


class ImportMenu:
    """The NX 2606 File tab -> Import flyout with its 28 commands."""

    FILE_TAB = _FILE_TAB
    IMPORT_ENTRY = _IMPORT_ENTRY
    TOP_ITEMS = _TOP_ITEMS
    BOTTOM_ITEMS = _BOTTOM_ITEMS
    WHEEL_STEPS = 30
    WHEEL_AT = (320, 620)

    def __init__(self, op: "NXOperator") -> None:
        self.op = op
        self.items = tuple(
            ImportFormat(self, key, label, title, desc)
            for key, label, title, desc in IMPORT_ENTRIES
        )

    # ------------------------------------------------------------ lookup
    def keys(self) -> tuple[str, ...]:
        return tuple(item.key for item in self.items)

    def labels(self) -> tuple[str, ...]:
        return tuple(item.label for item in self.items)

    def format(self, name: str) -> ImportFormat:
        wanted = str(name).strip().lower()
        for item in self.items:
            if wanted in (item.key, item.label.rstrip(".").lower(),
                          item.title.lower(), item.label.lower()):
                return item
        raise KeyError("unknown NX import entry: %r" % name)

    # ------------------------------------------------------------ menu UI
    def sidebar_shown(self) -> bool:
        from .window import windows
        return any(w.process == "ugraf.exe" and w.title.strip() == "&File"
                   for w in windows())

    def flyout_shown(self) -> bool:
        from .window import windows
        return any(w.process == "ugraf.exe" and w.title.strip() == "&Import"
                   for w in windows())

    def _close_displayed_dialogs(self) -> None:
        for _ in range(8):
            window = _visible_dialog_window()
            if window is None:
                break
            self.op.chord("esc")
            self.op.wait(0.4)

    def show(self) -> "ImportMenu":
        """Open the File tab and hover ``Import`` to display the flyout."""
        self._close_displayed_dialogs()
        self.op.focus()
        self.op.wait(0.3)
        self.op.click(*self.FILE_TAB)
        self.op.wait(1.0)
        lines = self.op.ocr(full_screen=True)
        entries = [line for line in lines
                   if _label_key(line.text) == "import" and line.center[0] < 200]
        target = entries[0].center if entries else self.IMPORT_ENTRY
        self.op.mouse.hover(*target)
        self.op.wait(1.5)
        return self

    def scroll_to_top(self) -> "ImportMenu":
        for _ in range(self.WHEEL_STEPS):
            self.op.mouse.wheel(3, at=self.WHEEL_AT)
            self.op.wait(0.1)
        self.op.wait(1.2)
        return self

    def scroll_to_bottom(self) -> "ImportMenu":
        for _ in range(self.WHEEL_STEPS):
            self.op.mouse.wheel(-3, at=self.WHEEL_AT)
            self.op.wait(0.1)
        self.op.wait(1.2)
        return self

    def close(self) -> None:
        for _ in range(4):
            self.op.chord("esc")
            self.op.wait(0.35)
            if not self.flyout_shown() and not self.sidebar_shown():
                break

    def open(self, name: str, *, timeout: float | None = None) -> "ImportDialog":
        """Open one import command and return its dialog object."""
        item = self.format(name)
        dialog_class = IMPORT_DIALOG_CLASSES[item.key]
        existing = _visible_dialog_window(item.title)
        if existing is not None:
            existing.focus()
            self.op.wait(0.3)
            return dialog_class(self.op, existing, menu=self)
        attempt = 0
        while attempt < 2:
            attempt += 1
            self.show()
            if item.key in self.TOP_ITEMS:
                self.scroll_to_top()
                point = self.TOP_ITEMS[item.key]
            elif item.key in self.BOTTOM_ITEMS:
                self.scroll_to_bottom()
                point = self.BOTTOM_ITEMS[item.key]
            else:  # pragma: no cover - every key is calibrated
                raise KeyError(item.key)
            x = self.TOP_ITEMS.get(item.key, point)[0] if item.key in self.TOP_ITEMS else 260
            self.op.click(x, point[1])
            deadline = time.time() + (timeout if timeout is not None else 40.0)
            while time.time() < deadline:
                self.op.wait(0.5)
                window = _visible_dialog_window(item.title)
                if window is not None:
                    window.focus()
                    self.op.wait(0.3)
                    return dialog_class(self.op, window, menu=self)
            self.close()
            self._close_displayed_dialogs()
        raise RuntimeError("NX import dialog did not open: %s" % item.title)


def _visible_dialog_window(title: str | None = None) -> "Window | None":
    from .window import windows
    for w in windows():
        if w.process != "ugraf.exe" or not w.visible or w.minimized:
            continue
        name = w.title.strip()
        if not name:
            continue
        if name in ("Designcenter Modeling", "Designcenter") or name.startswith("&"):
            continue
        if w.rect.width < 120 or w.rect.height < 80:
            continue
        if title is None:
            return w
        if name == title:
            return w
    return None


# ------------------------------------------------------------------ dialog
class ImportPathRow(_TrimPart):
    """An editable input file path row (``STL File``, ``STEP214 File``, ...)."""

    def __init__(self, dialog: "ImportDialog", label: str, *,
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
                 if label.y + 8 <= item.y <= label.y + 56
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
        rect = self.window.rect
        if target is not None:
            x, y = int(target.center[0]), self._row_y(target)
        else:
            # Empty edit box: it sits on the row below the label.
            x = rect.x + 70
            y = min(rect.y + rect.height - 10, line.y + 24)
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


class ImportFileNameRow(_TrimPart):
    """The filename edit row of a native Windows Open dialog."""

    LABELS = ("File name:", "File name", "文件名(N):", "文件名")

    def line(self, *, lines: Sequence["OcrLine"] | None = None) -> "OcrLine":
        source = self.lines() if lines is None else list(lines)
        for label in self.LABELS:
            matches = [item for item in source
                       if _label_key(label) in _label_key(item.text)
                       and _label_key(item.text) != ""]
            matches.sort(key=lambda item: (item.y, item.x))
            if matches:
                return matches[0]
        raise LookupError("file name row not found")

    def set(self, path: str | Path, *, settle: float = 0.5) -> None:
        line = self.line()
        rect = self.window.rect
        x = min(rect.x + rect.width - 160, int(line.center[0]) + 180)
        self.window.focus()
        self.op.click(x, int(line.center[1]))
        self.op.wait(0.2)
        self.op.chord("ctrl+a")
        self.op.wait(0.05)
        self.op.type_text(str(path))
        self.op.wait(0.2)
        self.op.chord("enter")
        self.op.wait(settle)


class ImportWizardFooter(_TrimPart):
    """Footer: Back / Next / Finish / OK / Apply / Cancel."""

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

    def close(self) -> None:
        self._click("Close", settle=1.0)


class ImportTabs(_TrimPart):
    """The tab strip of a multi-page import dialog (IGES and STEP)."""

    def __init__(self, dialog: "ImportDialog", names: Sequence[str]) -> None:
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
        raise LookupError("import tab not found: %r" % name)


class ImportRadioGroup(_TrimPart):
    """A row of radio buttons (Import to, Layer, Destination Coordinate System)."""

    def __init__(self, dialog: "ImportDialog", labels: Sequence[str],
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


class ImportDialog:
    """Base object for an NX import dialog window."""

    KEY = ""
    TITLE = ""
    TABS: tuple[str, ...] = ()

    def __init__(self, op: "NXOperator", window: "Window | None" = None,
                 *, menu: "ImportMenu | None" = None) -> None:
        self.op = op
        self.menu = menu
        self.key = self.KEY
        self.title = self.TITLE
        self.window = window if window is not None else op.find_window(
            self.TITLE, exact=True, timeout=2.0)
        self.footer = ImportWizardFooter(self)
        self.dialog_options = TrimDialogOptions(self)
        self.tabs = ImportTabs(self, self.TABS) if self.TABS else None
        path_label = IMPORT_PATH_LABELS.get(self.KEY)
        self.output = ImportPathRow(self, path_label) if path_label else None
        self.settings_file = self.checkbox("Settings File")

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
            raise LookupError("import label %r not found" % needle)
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

    def radio_group(self, labels: Sequence[str], current: str | None = None) -> ImportRadioGroup:
        return ImportRadioGroup(self, labels, current)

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
            raise RuntimeError("%s dialog has no input file row" % self.TITLE)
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


class PartImportDialog(ImportDialog):
    """**Import Part**: options, then a file selection dialog for NX/Solid Edge/UDF."""

    KEY = "part"
    TITLE = "Import Part"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.scale = self.value("Scale")
        self.create_named_group = self.checkbox("Create Named Group")
        self.import_views = self.checkbox("Import Views and Cameras")
        self.import_cam = self.checkbox("Import CAM Objects")
        self.layer = self.radio_group(("Work", "Original"), "Work")
        self.destination_csys = self.radio_group(
            ("WCS", "Specify"), "WCS")


class NativeFileImportDialog(ImportDialog):
    """A native Windows Open dialog with NX options (CGM, Points, Steinbichler)."""

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.file_name = ImportFileNameRow(self)

    def set_output(self, path: str | Path) -> None:
        self.file_name.set(path)


class ParasolidImportDialog(ImportDialog):
    """**Import Parasolid**: file, Import to, model data, layer, flatten assembly."""

    KEY = "parasolid"
    TITLE = "Import Parasolid"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.model_data = self.choice("Model Data", ("Curves", "Sheets", "Solids", "Bodies"))
        self.use_active_layer = self.radio("Use Active Layer")
        self.target_layer = self.radio("Target Layer")
        self.layer_number = self.value("Target Layer", contains=True)
        self.flatten_assembly = self.checkbox("Flatten Assembly")


class CgmImportDialog(NativeFileImportDialog):
    """**Import CGM File**: native file picker with CGM options."""

    KEY = "cgm"
    TITLE = "Import CGM File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.navigate_to = self.choice("Navigate to", ("Work Part Location",))
        self.create_area_fill = self.checkbox("Create Area Fill")
        self.use_cgm_export_session = self.checkbox("Use CGM Export session")


class VrmlImportDialog(ImportDialog):
    """**Import VRML**: angular tolerance, units, LODs, summary options."""

    KEY = "vrml"
    TITLE = "Import VRML"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.hide_smooth_edges = self.checkbox("Hide Smooth Edges")
        self.angular_tolerance = self.radio_group(("Coarse", "Medium", "Fine"), "Medium")
        self.generate_one_model = self.checkbox("Generate One Model")
        self.all_levels_of_detail = self.checkbox("All Levels of Detail")
        self.file_units = self.radio_group(("Meters", "Millimeters", "Inches"), "Millimeters")
        self.more_summary_details = self.checkbox("More Summary Details")
        self.suppress_warnings = self.checkbox("Suppress Warning Messages")


class DxfDwgImportDialog(ImportDialog):
    """**Import AutoCAD DXF/DWG File**: wizard with preview and layer mapping."""

    KEY = "dxfdwg"
    TITLE = "Import AutoCAD DXF/DWG File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.steps = ("Load Settings", "Input and Output", "Options", "Layers",
                      "Fonts", "Line Styles", "Crosshatch", "Save Settings")
        self.import_to = self.choice("Import to", ("New Part", "Work Part"))
        self.output_part = ImportPathRow(self, "Output Part File")
        self.preview_button = self.button
        self.zoom = self.value("Zoom", contains=True)
        self.fit = self.button
        self.monochrome = self.checkbox("Monochrome Display")


class AutoCadBlockImportDialog(ImportDialog):
    """**Import AutoCAD Block**: blocks-to-import list and symbol library."""

    KEY = "acu_block"
    TITLE = "Import AutoCAD Block"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.selection_mode = self.choice("Selection Mode", ("Files",))
        self.include_model_space = self.checkbox("Include Model Space")
        self.search = self.button
        self.folder_view = self.checkbox("Folder View")
        self.symbol_view = self.checkbox("Symbol View")
        self.import_button = self.button
        self.import_summary = self.checkbox("Import Summary")
        self.settings = self.checkbox("Settings")


class IdeasSymbolImportDialog(ImportDialog):
    """**Import I-deas Symbol**: files-to-import list and custom symbols."""

    KEY = "ideas"
    TITLE = "Import I-deas Symbol"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.selection_mode = self.choice("Selection Mode", ("Files",))
        self.search = self.button
        self.symbol_view = self.checkbox("Symbol View")
        self.import_button = self.button
        self.properties = self.checkbox("Properties")
        self.import_summary = self.checkbox("Import Summary")


class PointsImportDialog(NativeFileImportDialog):
    """**Import Points from File**: ASCII point file and destination CSYS."""

    KEY = "points"
    TITLE = "Import Points from File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.navigate_to = self.choice("Navigate to", ("Work Part Location",))
        self.destination_csys = self.radio_group(("Absolute", "WCS"), "Absolute")


class StlImportDialog(ImportDialog):
    """**STL Import**: facet body type, clean up, units, results display."""

    KEY = "stl"
    TITLE = "STL Import"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.facet_body_output_type = self.choice("Facet Body Output Type", ("Convergent",))
        self.automatic_clean_up = self.checkbox("Automatic Clean Up")
        self.minimum_facet_number = self.value("Minimum Facet Number")
        self.show_information_window = self.checkbox("Show Information Window")
        self.settings = self.checkbox("Settings")
        self.file_units = self.choice("STL File Units",
                                      ("Millimeters", "Meters", "Inches"))


class ThreeMfImportDialog(ImportDialog):
    """**3MF Import**: facet body type, lattice import, clean up."""

    KEY = "3mf"
    TITLE = "3MF Import"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.facet_body_output_type = self.choice("Facet Body Output Type", ("Convergent",))
        self.lattice_import = self.checkbox("Lattice Import")
        self.automatic_clean_up = self.checkbox("Automatic Clean Up")
        self.minimum_facet_number = self.value("Minimum Facet Number")
        self.show_information_window = self.checkbox("Show Information Window")


class ObjImportDialog(ImportDialog):
    """**Import OBJ File**: geometry type, groups, units, clean up."""

    KEY = "obj"
    TITLE = "Import OBJ File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.geometry_type = self.choice("Geometry Type", ("Convergent", "Facet"))
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.groups_as = self.choice("Import OBJ Groups As",
                                     ("Leaf Components", "Assembly Structure"))
        self.flatten_groups = self.checkbox("Flatten Groups")
        self.file_units = self.choice("OBJ File Units",
                                      ("Millimeters", "Meters", "Centimeters", "Inches"))
        self.automatic_clean_up = self.checkbox("Automatic Clean Up")
        self.write_messages = self.checkbox("Write messages")


class IfcImportDialog(ImportDialog):
    """**Import IFC File**: wizard with element classifications."""

    KEY = "ifc"
    TITLE = "Import IFC File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.steps = ("Load Settings", "Input and Output", "Options",
                      "Element Classifications", "Save Settings")
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.next_button = self.button
        self.finish_button = self.button
        self.back_button = self.button


class RevitImportDialog(ImportDialog):
    """**Import Revit File**: wizard with element classifications."""

    KEY = "revit"
    TITLE = "Import Revit File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.steps = ("Load Settings", "Input and Output", "Options",
                      "Element Classifications", "Save Settings")
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.next_button = self.button
        self.finish_button = self.button
        self.back_button = self.button


class G3dImportDialog(ImportDialog):
    """**Import G3D File**: file, target, units, message handling."""

    KEY = "g3d"
    TITLE = "Import G3D File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.file_units = self.choice("G3D File Units", ("Millimeters", "Meters", "Inches"))
        self.write_messages = self.checkbox("Write messages")


class RhinoImportDialog(ImportDialog):
    """**Import Rhino File**: model data, hidden objects, simplify/optimize."""

    KEY = "rhino"
    TITLE = "Import Rhino File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.points = self.checkbox("Points")
        self.curves = self.checkbox("Curves")
        self.surfaces = self.checkbox("Surfaces")
        self.solids = self.checkbox("Solids")
        self.subds = self.checkbox("SubDs")
        self.meshes = self.checkbox("Meshes")
        self.include_hidden = self.checkbox("Include Hidden Objects")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")
        self.write_messages = self.checkbox("Write Messages")


class ThreeDxmlImportDialog(ImportDialog):
    """**Import 3DXML File**: model data, hidden objects, options."""

    KEY = "3dxml"
    TITLE = "Import 3DXML File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.curves = self.checkbox("Curves")
        self.surfaces = self.checkbox("Surfaces")
        self.solids = self.checkbox("Solids")
        self.points = self.checkbox("Points")
        self.facets = self.checkbox("Facets")
        self.include_hidden = self.checkbox("Include Hidden Objects")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")
        self.write_messages = self.checkbox("Write Messages")


class InventorImportDialog(ImportDialog):
    """**Import Inventor File**: surfaces/solids, hidden objects, options."""

    KEY = "inventor"
    TITLE = "Import Inventor File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.surfaces = self.checkbox("Surfaces")
        self.solids = self.checkbox("Solids")
        self.include_hidden = self.checkbox("Include Hidden Objects")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")
        self.write_messages = self.checkbox("Write Messages")


class GeospatialImportDialog(ImportDialog):
    """**Import Geospatial Data**: facet body type, units, CSYS."""

    KEY = "geospatial"
    TITLE = "Import Geospatial Data"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.facet_body_type = self.choice("Facet Body Type", ("Convergent",))
        self.source_units = self.choice("Source units",
                                        ("Millimeter", "Meter", "Inch", "Foot", "Kilometer"))
        self.move_to_wcs_origin = self.checkbox("Move Facet Body to WCS Origin")
        self.specify_from_csys = self.checkbox("Specify From CSYS")


class IgesImportDialog(ImportDialog):
    """**Import IGES File**: Files / Data to Import / Advanced tabs."""

    KEY = "iges"
    TITLE = "Import IGES File"
    TABS = ("Files", "Data to Import", "Advanced")

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")


class Step203ImportDialog(ImportDialog):
    """**Import STEP203 File**: model data, options, layer."""

    KEY = "step203"
    TITLE = "Import STEP203 File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.curves = self.checkbox("Curves")
        self.surfaces = self.checkbox("Surfaces")
        self.solids = self.checkbox("Solids")
        self.coordinate_systems = self.checkbox("Coordinate Systems")
        self.product_data = self.checkbox("Product Data")
        self.pmi = self.checkbox("PMI")
        self.sew_surfaces = self.checkbox("Sew Surfaces Automatically")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")
        self.smooth_b_surfaces = self.checkbox("Smooth B-Surfaces")
        self.flatten_assembly = self.checkbox("Flatten Assembly")
        self.layer_default = self.value("Layer Default for Level 0")


class Step214ImportDialog(Step203ImportDialog):
    """**Import STEP214 File**: same options as STEP203."""

    KEY = "step214"
    TITLE = "Import STEP214 File"


class Step242ImportDialog(ImportDialog):
    """**Import STEP242 File**: model data incl. kinematics/material, options."""

    KEY = "step242"
    TITLE = "Import STEP242 File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.curves = self.checkbox("Curves")
        self.surfaces = self.checkbox("Surfaces")
        self.solids = self.checkbox("Solids")
        self.coordinate_systems = self.checkbox("Coordinate Systems")
        self.pmi = self.checkbox("PMI")
        self.kinematics = self.checkbox("Kinematics")
        self.user_defined_attributes = self.checkbox("User Defined Attributes")
        self.material = self.checkbox("Material")
        self.sew_surfaces = self.checkbox("Sew Surfaces Automatically")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")
        self.smooth_b_surfaces = self.checkbox("Smooth B-Surfaces")
        self.flatten_assembly = self.checkbox("Flatten Assembly")
        self.write_messages = self.checkbox("Write messages")


class SteinbichlerImportDialog(NativeFileImportDialog):
    """**Import Steinbichler File**: native file picker (*.ac)."""

    KEY = "steinbichler"
    TITLE = "Import Steinbichler File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.navigate_to = self.choice("Navigate to", ("Work Part Location",))


class CatiaV4ImportDialog(ImportDialog):
    """**Import CATIA V4 File**: heal / simplify / optimize."""

    KEY = "catiav4"
    TITLE = "Import CATIA V4 File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.heal_bodies = self.checkbox("Heal Bodies")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")


class CatiaV5ImportDialog(ImportDialog):
    """**Import CATIA V5 File**: target, options, assembly search folders."""

    KEY = "catiav5"
    TITLE = "Import CATIA V5 File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")
        self.include_wireframe = self.checkbox("Include Independent Wireframe")
        self.include_no_show = self.checkbox("Include No Show Entities")
        self.include_coordinate_systems = self.checkbox("Include Coordinate Systems")
        self.include_reference_geometry = self.checkbox("Include Reference Geometry")
        self.retain_part_substructure = self.checkbox("Retain Part Substructure")
        self.add_folder_to_search = self.checkbox("Add Folder to Search")


class CreoImportDialog(ImportDialog):
    """**Import Creo File**: target, heal / simplify / optimize."""

    KEY = "creo"
    TITLE = "Import Creo File"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.import_to = self.radio_group(("Work Part", "New Part"), "Work Part")
        self.heal_bodies = self.checkbox("Heal Bodies")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")


class AcisImportDialog(ImportDialog):
    """**Import from ACIS Options**: options incl. sewing and wireframe."""

    KEY = "acis"
    TITLE = "Import from ACIS Options"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.heal_bodies = self.checkbox("Heal Bodies")
        self.simplify = self.checkbox("Simplify")
        self.optimize = self.checkbox("Optimize")
        self.sew_surfaces = self.checkbox("Sew Surfaces Automatically")
        self.include_wireframe = self.checkbox("Include Independent Wireframe")


class SimulationImportDialog(ImportDialog):
    """**Simulation...**: choose the external solver for the imported input file."""

    KEY = "simulation"
    TITLE = "Import"

    def __init__(self, op, window=None, *, menu=None):
        super().__init__(op, window, menu=menu)
        self.solver = self.radio_group(IMPORT_SOLVERS, None)


IMPORT_DIALOG_CLASSES = {
    "part": PartImportDialog,
    "parasolid": ParasolidImportDialog,
    "cgm": CgmImportDialog,
    "vrml": VrmlImportDialog,
    "dxfdwg": DxfDwgImportDialog,
    "acu_block": AutoCadBlockImportDialog,
    "ideas": IdeasSymbolImportDialog,
    "points": PointsImportDialog,
    "stl": StlImportDialog,
    "3mf": ThreeMfImportDialog,
    "obj": ObjImportDialog,
    "ifc": IfcImportDialog,
    "revit": RevitImportDialog,
    "g3d": G3dImportDialog,
    "rhino": RhinoImportDialog,
    "3dxml": ThreeDxmlImportDialog,
    "inventor": InventorImportDialog,
    "geospatial": GeospatialImportDialog,
    "iges": IgesImportDialog,
    "step203": Step203ImportDialog,
    "step214": Step214ImportDialog,
    "step242": Step242ImportDialog,
    "steinbichler": SteinbichlerImportDialog,
    "catiav4": CatiaV4ImportDialog,
    "catiav5": CatiaV5ImportDialog,
    "creo": CreoImportDialog,
    "acis": AcisImportDialog,
    "simulation": SimulationImportDialog,
}
