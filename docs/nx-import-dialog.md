# NX 2606 File > Import menu and dialogs as objects

`op.open_import()` returns the NX 2606 **File > Import** flyout as objects.
`op.open_import("step214")` (or `menu.open("step214")`) clicks one of its 28
commands and returns the matching dialog object. Every action is a real
pointer/keyboard action located through OCR labels or the calibrated
1832x1026 Designcenter layout; no NX SDK, journal or batch path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
menu = op.open_import()              # the File tab -> Import flyout
print([item.label for item in menu.items])

step = menu.open("step214")          # Import STEP214 File
step.output.set(r"C:\tmp\block.step")   # the "STEP214 File" row
step.import_to.select("Work Part")      # Work Part / New Part radio
step.simplify.disable()
step.layer_default.set(1)
step.ok()

stl = menu.open("stl")               # STL Import
stl.output.set(r"C:\tmp\block.stl")
stl.automatic_clean_up.set_checked(True)
stl.minimum_facet_number.set(100)
stl.file_units.set_mode("Millimeters")
stl.ok()

part = menu.open("part")             # Import Part (options first)
part.scale.set(1.0)
part.layer.select("Work")
part.destination_csys.select("WCS")
part.ok()                            # OK -> file selection for NX/Solid Edge/UDF
```

## The flyout

`menu.items` is a tuple of 28 `ImportFormat` objects with `.key`, `.label`
(flyout label), `.description` (the flyout's help line) and `.title` (the
dialog window title). `menu.open(key)` accepts the key, label or dialog
title. The flyout needs a work part: with a part open it lists 28 commands,
15 visible without scrolling and 13 more after scrolling to the end (top:
`Part ... Rhino`, bottom: `G3D ... Simulation`). `menu.show()` opens the File
tab and hovers Import; `menu.close()` closes the menu.

| key | flyout label | dialog title |
| --- | --- | --- |
| `part` | Part... | Import Part |
| `parasolid` | Parasolid... | Import Parasolid |
| `cgm` | CGM... | Import CGM File |
| `vrml` | VRML... | Import VRML |
| `dxfdwg` | AutoCAD DXF/DWG... | Import AutoCAD DXF/DWG File |
| `acu_block` | AutoCAD Block... | Import AutoCAD Block |
| `ideas` | I-deas Symbol... | Import I-deas Symbol |
| `points` | Points from File... | Import Points from File |
| `stl` | STL... | STL Import |
| `3mf` | 3MF... | 3MF Import |
| `obj` | OBJ... | Import OBJ File |
| `ifc` | IFC... | Import IFC File |
| `revit` | REVIT... | Import Revit File |
| `g3d` | G3D... | Import G3D File |
| `rhino` | Rhino... | Import Rhino File |
| `3dxml` | 3DXML... | Import 3DXML File |
| `inventor` | Inventor... | Import Inventor File |
| `geospatial` | Geospatial Data... | Import Geospatial Data |
| `iges` | IGES... | Import IGES File |
| `step203` | STEP203... | Import STEP203 File |
| `step214` | STEP214... | Import STEP214 File |
| `step242` | STEP242... | Import STEP242 File |
| `steinbichler` | Steinbichler... | Import Steinbichler File |
| `catiav4` | CATIA V4... | Import CATIA V4 File |
| `catiav5` | CATIA V5... | Import CATIA V5 File |
| `creo` | Creo... | Import Creo File |
| `acis` | ACIS... | Import from ACIS Options |
| `simulation` | Simulation... | Import |

## Common dialog objects

Every dialog object exposes:

| member | purpose |
| --- | --- |
| `tabs` | `ImportTabs` for multi-page dialogs (`Files` / `Data to Import` / `Advanced` for IGES) with `.select(name)` |
| `output` | `ImportPathRow`: `.value()`, `.set(path)` for the dialog's input file row |
| `settings_file` | `TrimCheck` for the `Settings File` check box (where the dialog has it) |
| `footer` | `ImportWizardFooter`: `ok()`, `apply()`, `cancel()`, `back()`, `next()`, `finish()`, `close()` |
| `dialog_options` | title-bar gear menu (Less/More, favorites, collapse, reset, help, close) |
| `lines()` / `labels()` / `text()` | OCR text of the dialog (live UI read) |
| `find(label)` | one OCR line object |
| `checkbox(label)` / `value(label)` / `choice(label, values)` | lazily-resolved option objects (`TrimCheck` / `TrimValue` / `TrimChoice`) |
| `radio_group(labels)` | one of a row of radio buttons (`.select(name)`) |
| `capture(path)` | screenshot the dialog window |

`ok` / `apply` / `cancel` click the footer button of the same name; `close()`
clicks the title-bar `X` (needed by the AutoCAD Block and I-deas Symbol
dialogs, which use `Close` instead of `Cancel`).

## Dialogs by group

- **Simple options dialogs** (`part`, `parasolid`, `vrml`, `obj`, `g3d`,
  `rhino`, `3dxml`, `inventor`, `geospatial`, `stl`, `3mf`, `catiav4`,
  `catiav5`, `creo`, `acis`, `simulation`): input path row, `Import to` /
  `Import from` radio groups, `Model Data` check boxes, clean-up / units /
  message-handling options, and `OK` / `Apply` / `Cancel` (VRML adds `Back`).
- **STEP dialogs** (`step203`, `step214`, `step242`): `Import to`
  (Work Part / New Part), `Model Data` (Curves, Surfaces, Solids, Coordinate
  Systems, Product Data, PMI; STEP242 adds Kinematics, User Defined
  Attributes, Material), `Options` (Sew Surfaces Automatically, Simplify,
  Optimize, Smooth B-Surfaces, Flatten Assembly) and `Layer Default for Level
  0`. They are instantiated as `Step214ImportDialog(Step203ImportDialog)`.
- **Wizards** (`dxfdwg`, `ifc`, `revit`): left step list (`Load Settings`,
  `Input and Output`, ...), input path row, `Import to` (`New Part` for
  DXF/DWG, a `TrimChoice`), `Back` / `Next >` / `Finish` / `Cancel`; DXF/DWG
  adds `Output Part File` and the `Preview` / `Zoom` / `Fit` / `Monochrome
  Display` / `Model` / `Layout` panel.
- **Native Windows file pickers with NX options** (`cgm`, `points`,
  `steinbichler`, and the file dialog after `part.ok()`): `file_name` is an
  `ImportFileNameRow` (`.set(path)`), and the NX-added options are exposed
  (`create_area_fill`, `use_cgm_export_session`; `destination_csys` for
  points).
- **AutoCAD Block / I-deas Symbol**: list/status/summary panels and the
  `Import` / `Close` buttons (`import_button`, `import_summary`, `settings`,
  `properties`).
- **IGES**: `Files` / `Data to Import` / `Advanced` tabs through `tabs`.

## Notes

- The zoom/long input paths may be truncated in the dialog's edit field; the
  typed value is still what NX uses.
- `part.ok()` opens a native file selection dialog for NX parts, Solid Edge
  parts or UDFs; the Import Part dialog itself only carries the options.
- Some dialogs take 10-20 s to build their window (DXF/DWG, IFC, Revit, the
  native file pickers); `ImportMenu.open` defaults to a 40 s timeout.
- Verified live: all 28 dialogs open and render; STEP214 imported a 14813-byte
  STEP file into the work part; the wrapper was used for every manual
  screenshot of the `nx` release's `nx-import-manual.zip`.
