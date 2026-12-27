# NX 2606 File > Export menu and dialogs as objects

`op.open_export()` returns the NX 2606 **File > Export** flyout as objects.
`op.open_export("step")` (or `menu.open("step")`) clicks one of its 24
commands and returns the matching dialog object. Every action is a real
pointer/keyboard action located through OCR labels or the calibrated
1832x1026 Designcenter layout; no NX SDK, journal or batch path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
menu = op.open_export()              # the File tab -> Export flyout
print([item.label for item in menu.items])

step = menu.open("step")             # Export STEP File
step.application_protocol.select("AP242")   # AP203 / AP214 / AP242 radio buttons
step.output.set(r"C:\tmp\block.step")
step.ok()

stl = menu.open("stl")               # STL Export
stl.output.set(r"C:\tmp\block.stl")
stl.file_type.set_mode("ASCII")
stl.chordal_tolerance.set(0.05)
stl.angular_tolerance.set(10)
stl.file_header.set("nx-export-manual")
stl.triangle_display.set_checked(True)
stl.ok()
```

## The flyout

`menu.items` is a tuple of 24 `ExportFormat` objects with `.key`, `.label`
(flyout label), `.description` (the flyout's help line) and `.title` (the
dialog window title). `menu.open(key)` accepts the key, label or dialog
title. The flyout is taller than the screen: entries 1-15 are clicked
directly, entries 16-24 after scrolling the flyout to its end (`Part ...
VRML` top, `Image ... ACIS` bottom). `menu.show()` opens the File tab and
hovers Export; `menu.close()` closes the menu.

| key | flyout label | dialog title |
| --- | --- | --- |
| `part` | Part... | Export Part |
| `parasolid` | Parasolid... | Export Parasolid |
| `udf` | User Defined Feature... | User Defined Feature Wizard |
| `tdp` | Publish Technical Data Package... | Publish Technical Data Package |
| `pdf` | PDF... | Export PDF |
| `cgm` | CGM... | Export CGM |
| `stl` | STL... | STL Export |
| `3mf` | 3MF... | Export 3MF File |
| `obj` | OBJ... | Export OBJ File |
| `ifc` | IFC... | Export IFC File |
| `ply` | Polygon File... | Geometry Interface |
| `xr` | Extended Reality... | Export Extended Reality File |
| `html` | Author HTML... | Author HTML |
| `jt` | JT... | Export JT |
| `vrml` | VRML... | VRML |
| `image` | Image... | Export Image |
| `iges` | IGES... | Export IGES File |
| `step` | STEP... | Export STEP File |
| `dxfdwg` | AutoCAD DXF/DWG... | Export AutoCAD DXF/DWG File |
| `dx2d` | 2D Exchange... | 2D Exchange Options |
| `heal` | Heal Geometry... | Heal Geometry |
| `catiav4` | CATIA V4... | Export CATIA V4 File |
| `catiav5` | CATIA V5... | Export CATIA V5 File |
| `acis` | ACIS... | Export to ACIS Options |

## Common dialog objects

Every dialog object exposes:

| member | purpose |
| --- | --- |
| `tabs` | `ExportTabs` for multi-page dialogs (`Files` / `Data to Export` / `Advanced` for STEP, IGES, 2D Exchange; `Files` / `Tessellation Data to Export` for JT; `Technical Data Package` / `Attachments`; the UDF wizard pages) with `.select(name)` |
| `export_from` | `TrimChoice` Displayed Part / Existing Part (where the dialog has the row) |
| `output` | `ExportPathRow`: `.value()`, `.set(path)` for the dialog's file row |
| `footer` | `ExportWizardFooter`: `ok()`, `apply()`, `cancel()`, `back()`, `next()`, `finish()` |
| `dialog_options` | title-bar gear menu (Less/More, favorites, collapse, reset, help, close) |
| `lines()` / `labels()` / `text()` | OCR text of the dialog (live UI read) |
| `find(label)` | one OCR line object |
| `checkbox(label)` / `value(label)` / `choice(label)` / `selection(label)` | construct object wrappers for any control not exposed as a named attribute |
| `capture(path)` | screenshot of the dialog (full screen with `full_screen=True`) |

The shared `TrimChoice` has `.value()`, `.mode()`, `.open_menu()`, `.set_mode(name)`/`.set(name)`;
`TrimValue` has `.value()` and `.set(number)`; `TrimCheck` has `.checked()`,
`.set_checked(bool)`, `.enable()`, `.disable()`, `.toggle()`; `TrimSelection` has
`.count()`, `.activate()`, `.select_at(x, y)`, `.clear()`.

## Format-specific objects

| key / class | objects |
| --- | --- |
| `part` / `PartExportDialog` | `new`, `existing` (radio), `specify_part`, `exported_position` (selection), `object_scope` (Work Part Only / All Objects), check boxes `class_selection`, `drawing_selection`, `fully_load_parts`, `highlight_choice`, `selected_objects`, `objects_to_be_copied`, `information`, `restart_selection`; `remove_parameters`, `retain_internal`, `retain_all`, `copy_if_referenced`, `link_to_originals`; footer OK / Back / Cancel |
| `parasolid` / `ParasolidExportDialog` | `export_data` (Entire Part / Curves / Sheets / Solids), `parasolid_version`, `flatten_assembly`, `settings_file` |
| `udf` / `UserDefinedFeatureExportDialog` | wizard tabs (Definition / Features / Expressions / References), `name`, `part_name`, footer Back / Next / Finish / Cancel |
| `tdp` / `TechnicalDataPackageDialog` | tabs (Technical Data Package / Attachments), `method` (3D PDF), `name`, `description`, `include` (All Views), `open_published_pdf`, `settings` |
| `pdf` / `PdfExportDialog` | `source` (Current Display), `output` (Save PDF File), `append_to_pdf`, `print_properties`, `settings` |
| `cgm` / `CgmExportDialog` | `source` (Current Display), `output` (Save CGM File), `properties`, `settings` |
| `stl` / `StlExportDialog` | `objects` (`Select Object`), `output` (STL File), `file_type` (Binary / ASCII), `chordal_tolerance`, `angular_tolerance`, `file_header`, `triangle_display`, `review_errors` |
| `3mf` / `ThreeMfExportDialog` | `objects` (`Select Body`), `output` (3MF File), `retain_assembly_structure`, `chordal_tolerance`, `angular_tolerance`, `show_information_window` |
| `obj` / `ObjExportDialog` | `geometry_type` (Facet), `export_data` (Entire Part), `units` (OBJ File Units), `chordal_tolerance`, `angular_tolerance`, `output` (OBJ File), `flatten_assembly_structure`, `define_exported_position`, `settings_file` |
| `ifc` / `IfcExportDialog` | `export_data` (Entire Part), `export_attributes`, `filter_by_categories`, `filter_by_attributes`, `use_lightweight`, `specify_tolerance`, `output` (IFC File) |
| `ply` / `PolygonFileDialog` | native Windows *Geometry Interface* save dialog; `output` is the file-name row, `footer.ok()` / `cancel()` |
| `xr` / `ExtendedRealityExportDialog` | `object_to_export` (Entire Part), `exported_position`, `coordinate_system` (Absolute CSYS), `format` (GLTF / GLB / USDZ), `output` (File Location), `settings` |
| `html` / `AuthorHtmlDialog` | `apply_to` (Assembly), `select_output_file`, `select_template` |
| `jt` / `JtExportDialog` | tabs (Files / Tessellation Data to Export), `export_data` (Entire Part), `configuration_file`, `save_as`, `output` (Output file), `organize_jt_files` |
| `vrml` / `VrmlExportDialog` | `output` (VRML File), `output_type` (VRML 2.0 Animated / 1.0), `tolerance`, `more_options` |
| `image` / `ImageExportDialog` | `input` (Graphics Area), `format` (PNG / JPEG / TIFF / BMP), `output` (Location), `settings` |
| `iges` / `IgesExportDialog` | tabs (Files / Data to Export / Advanced), `export_from`, `output` (IGES File), `settings_file` |
| `step` / `StepExportDialog` | tabs (Files / Data to Export / Advanced), `export_from`, `application_protocol` (AP203 / AP214 / AP242), `output` (STEP File), `settings_file` |
| `dxfdwg` / `DxfDwgExportDialog` | wizard steps list, `export_from`, `output_format` (DXF Format / DWG Format) + `set_format(name)`, `export_as` (2D / 3D / CGM), `output` (Output file), footer Back / Next / Finish / Cancel |
| `dx2d` / `Exchange2dDialog` | tabs (Files / Data to Export / Advanced), `export_from`, `output_as` (Part File / IGES File), `output` (Output file), `settings_file` |
| `heal` / `HealGeometryDialog` | `tiny_tolerance`, `specify_output_file`, `output` (Output File) |
| `catiav4` / `CatiaV4ExportDialog` | `objects` (`Select Object`), `output` (CATIA V4 File), `settings_file`, `output_solid_body_as` (SOLIDE / SHELL) |
| `catiav5` / `CatiaV5ExportDialog` | `export_from`, `export_data` (Entire Part), `output` (CATIA V5 File), check boxes `include_wireframe`, `include_hidden`, `include_coordinate_systems`, `include_reference_geometry`, `enable_hybrid_design`, `settings_file` |
| `acis` / `AcisExportDialog` | `export_data` (Entire Part), `output` (ACIS File), `version` (ACIS Version R22), `settings_file` |

## Notes

* Every dialog has exactly one output file row except `part` (a new or
  existing part file chosen with `Specify Part`) and `udf` (Part Name).
* `OK` executes the export and closes the dialog; `Apply` executes and keeps
  the dialog open; `Cancel`/Esc abandons it. The output file is written by NX.
* The three dialogs with a `Settings File` check box (Parasolid, OBJ, ACIS,
  CATIA, IGES, STEP, 2D Exchange) save all other options into a settings
  file when checked.
* Dialogs are reconciled by title; an already-open dialog is reused.
