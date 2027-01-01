# NX 2606 CAM — Create Geometry dialog and MCS dialog objects

`nxoperator.create_geometry` wraps the NX 2606 **Manufacturing → Home → Insert →
Create Geometry** command and the follow-up **MCS** (machining coordinate
system) dialog it opens for the `MCS` subtype.  Everything is driven through the
visible UI (OCR + real pointer/keyboard input); no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")            # Manufacturing app, CAM part open
dlg = op.open_create_geometry()            # opens the dialog if needed

print(dlg.type.value())                    # "mill_planar"
print(dlg.type.options())                  # 16 CAM types
print(dlg.subtype.icon_names())            # hovered: MCS, WORKPIECE, ...
print(dlg.location.options_())             # GEOMETRY, MCS_LOCAL, MCS_MAIN, ...
dlg.subtype.select("WORKPIECE")
print(dlg.name.values())                   # WORKPIECE_1 / Workpiece 1
dlg.location.select("MCS_LOCAL")
dlg.name.system_name.set("MCS_OP10")
dlg.name.user_defined_name.set("MCS Op10")

mcs = dlg.ok(timeout=90.0)                 # Create Geometry OK -> MCS dialog
print(mcs.main.values())
mcs.show_page("Settings")
mcs.settings.from_point.point_option.select("Specify")
mcs.footer.ok()
```

## Observed layout (1832x1026 desktop, English UI)

| Window | Title | Rect |
|---|---|---|
| Create Geometry | `Create Geometry` | x=1230, y=0, 322x505 (mill_planar, default template part; 322x447 for hole_making) |
| MCS | `MCS` | x=1230, y=0, 587x573 |
| Workpiece | `Workpiece` | x=1230, y=0, 322x460 |

The Create Geometry window is a ribbon-hosted panel: `op.ocr(window=...)` of that
window does not contain its controls, so `CreateGeometryDialog.lines()` OCRs
the full screen and filters to the window rectangle.  NX repaints the dialogs
asynchronously (the MCS page tree and the follow-up MCS window can lag several
seconds), so helpers poll and verify.

## CreateGeometryDialog

| Member | Description |
|---|---|
| `type.value()` | current Type text (`mill_planar`) |
| `type.options()` | opens the dropdown, reads the 16 types, closes it |
| `type.select(name, default_template=...)` | picks a type. When NX shows the **Template error** message box (`Template file does not contain any geometry group templates. Do you want to use the default template part instead?`): `default_template=True` answers OK (load the default template part), `False` answers Cancel (keeps the type with the current template, e.g. `hole_making` showed 4 subtypes including `HOLE_BOSS_GEOM`), `None` raises `CreateGeometryPrompt` |
| `type.template_error_showing()` / `type.answer_prompt(accept)` | inspect / answer the message box |
| `type.browse()` | opens the **Template part** file picker (`Part Files (*.prt)`, Work Part Location) |
| `subtype.select(name)` / `subtype.select_index(i)` | clicks an icon-only Geometry Subtype button. Positions: MCS (68,152), WORKPIECE (130,152), MILL_TURN_WORKPIECE (195,152), MILL_AREA (257,152), MILL_BND (95,212), MILL_TEXT (138,215) relative to the window origin (default-template `mill_planar` layout) |
| `subtype.icon_names()` / `subtype.available()` | hovers the visible icons and reads the tooltips; note the subtype set depends on the loaded template part |
| `location.value()` / `location.options_()` / `location.select(name)` | the dynamic **Location → Geometry** dropdown. Built-in values `GEOMETRY`, `MCS_LOCAL`, `MCS_MAIN`, `NONE`, `WORKPIECE` plus any geometry group already in the part (`MCS`, `MCS_1`, ...) |
| `name.system_name` (`name.system`), `name.user_defined_name` (`name.user_defined`) | `value()` and `set(text)`. Both fields are editable; `set` clears with Home → Shift+End → Delete and types the new text |
| `location`, `name`, `type`, `subtype`, `footer` | objects |
| `values()` | dict of type / location / system_name / user_defined_name |
| `footer.ok()` / `footer.apply()` / `footer.cancel()` | OK / Apply / Cancel buttons |
| `dlg.ok(timeout=60)` / `dlg.apply()` | press and return the follow-up dialog (`McsDialog` or `WorkpieceDialog`) or `None`; `dlg.wait_follow_up(timeout)` waits without pressing |
| `dialog_options()` / `help()` / `close()` | title-bar gear menu (`Dialog Options` → `Help`), the `?` help button and the `×` close button |

### Observed subtype defaults (default template part, `mill_planar`)

| Subtype | Location | System Name | User-defined Name |
|---|---|---|---|
| MCS | GEOMETRY | MCS | MCS |
| WORKPIECE | GEOMETRY | WORKPIECE_1 | Workpiece 1 |
| MILL_TURN_WORKPIECE | GEOMETRY | MILL_TURN_WORKPIECE | Mill Turn Workpiece |
| MILL_AREA | GEOMETRY | MILL_AREA | Mill Area |
| MILL_BND | MCS_LOCAL | MILL_BND | Mill Bnd |
| MILL_TEXT | MCS_LOCAL | MILL_TEXT | Mill Text |

When the part's own template is used (first opening on the fixture part) only
five subtype icons are offered (no MILL_TURN_WORKPIECE).

### Type list (in dropdown order)

`mill_planar`, `hole_making`, `mill_contour`, `mill_rotary`, `mill_multi-axis`,
`mill_multi_blade`, `generic_motion`, `turning`, `centerline`,
`multi_axis_deposition`, `fixed_axis_deposition`, `probing`, `inspection`,
`robot`, `cam_test_new`, `cam_legacy`, then `Browse ...`.
(`cam_test_new` is small text and OCR sometimes drops it from `type.options()`.)

### Location options

Built-in: `GEOMETRY`, `MCS_LOCAL`, `MCS_MAIN`, `NONE`, `WORKPIECE`; existing
geometry groups in the part are appended (e.g. `MCS`, `MCS_1`, `MCS_2`).

### OK / Apply / Cancel

* `OK` creates the geometry. With the `MCS` subtype the **MCS** dialog opens a
  few seconds later (`dlg.wait_follow_up`); with `WORKPIECE` the **Workpiece**
  dialog opens.
* `Apply` creates the geometry and closes the Create Geometry window as well
  (observed with `MCS`: the MCS dialog opened afterwards).
* `Cancel` closes the Create Geometry window without creating anything.
* Selecting a different Type resets the default System/User-defined names for
  the new template.

## McsDialog

The MCS dialog has a left page tree (`Main`, `Settings`, `Description`,
`Options`), a `Find` box and the standard OK / Cancel footer.  Page switching
is asynchronous: `show_page(name)` clicks the page row (pointer hover first)
and verifies a page marker, retrying up to four times.

### main (Main page)

| Member | Observed default | Options |
|---|---|---|
| `purpose` | `Local` | `Local`, `Main` |
| `special_output` | `CSYS Rotation` | `None`, `Use Main MCS`, `CSYS Rotation`, `Use Inherited MCS` |
| `fixture_offset` | `1` (spin box, with a `Locally defined` lock icon) | — |
| `clearance_option` | `Automatic Plane` | `Use Inherited`, `None`, `Automatic Plane`, `Plane`, `Point`, `Bounding Cylinder`, `Cylinder`, `Sphere`, `Bounding Box`, `Body` |
| `safe_clearance_distance` | `10.0000` | — |
| `tool_axis` | `All Axes` | `+Z of MCS`, `Fixed Axis`, `All Axes` |

Choices expose `value()`, `options_()` (opens, reads, closes) and
`select(name)`; fields expose `value()` and `set(value)`.

Methods: `save_mcs()` (Save MCS disk icon), `csys_dialog()` (the
`CSYS Dialog` icon of the Specify MCS row), `dynamic()` (the `Dynamic` icon),
`csys_list()` (the icon-only CSYS type quick list at the right of the row),
`values()`.

### settings (Settings page)

Top: `lower_limit_option` (`None` / `Plane`) and four point groups:

| Group | Members |
|---|---|
| `from_point` | `point_option` (`None` / `Specify`), `tool_axis` (`None` / `Specify`) |
| `start_point` | `point_option` |
| `return_point` | `point_option` |
| `go_home_point` | `point_option`, `tool_axis` |

Bottom (after scrolling): **Reference Coordinate System** — `link_rcs_to_mcs()`
toggles the `Link RCS to MCS` checkbox and `specify_rcs()` clicks the
`Specify RCS` row (opens the CSYS quick list).  `scroll_top()` /
`scroll_bottom()` scroll the form; `values()` reads the top controls.

### description_page (Description page)

`value()` / `set(text)` — the `Description` text field (default `MCS`).

### options_page (Options page)

`layout_name()` (default `<SystemName>_LAY1`, e.g. `SYSNAME_LAY1`),
`save_layer_settings()` toggles the `Save Layer Settings` checkbox and
`save_layout_layer()` clicks the `Save Layout/Layer` disk button.

### footer

`ok()` / `cancel()` (`close = cancel`).

### Viewport handles

While the MCS dialog is open the viewport shows the MCS manipulator (origin
drag handle, axis spheres and arcs) plus the X / Y / Z direct-entry HUD
(0.00000000).  Dragging a handle or selecting it for direct entry moves the
MCS origin; the status bar shows
`Drag a handle or select a handle for direct entry; use Alt key to turn off
snapping` and `Translate origin`.

## WorkpieceDialog

The dialog opened by Create Geometry `OK` with the `WORKPIECE` subtype:
`part_offset` (`Part Offset`, default `0.0000`), `description` (default
`WORKPIECE`), `material` (default `CARBON STEEL`), plus `ok()` / `cancel()`.
`Specify Part`, `Specify Blank`, `Check Geometry` and `Specify Check` rows are
visible but not wrapped individually.

## Offline tests

`tests/test_create_geometry.py` covers the exports, operator methods, field
reads/sets, dropdown selects, subtype icon clicks, footer buttons, MCS page
detection and the Workpiece dialog with a fake operator (14 tests).  The full
suite (1091 tests) passes; a real NX 2606 smoke run (open, read, switch subtype,
set names, OK -> MCS dialog, page switches, dropdown select, create) passed
39/39 steps.
