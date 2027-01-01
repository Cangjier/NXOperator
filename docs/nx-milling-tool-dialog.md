# NX 2606 CAM — Milling Tool (5 Parameters) dialog objects

`op.open_milling_tool()` returns a `MillingToolDialog` for the first
five-parameter milling cutter created through **Manufacturing → Home → Create
Tool**. It wraps the chooser, the parameter dialog, its nested Tracking Points
dialog and the Object Color dialog used by Tool Color. Everything is visible
UI automation (OCR + pointer/keyboard); no NX SDK / NXOpen is used.

## Prerequisites

The CAM application must be active. In a Modeling part:

1. `Ctrl+Space`, type `Manufacturing`, press Enter. NX opens **Machining
   Environment** (`cam_express`, `cam_general`, `cam_library`,
   `cam_native_rm_library`, `cam_part_planner_mrl`, `cam_prismatic`,
   `cam_prismatic_no_library`; setups `mill_planar`, `hole_making`,
   `mill_contour`, `mill_rotary`, `mill_multi-axis`, `mill_multi_blade`,
   `generic_motion`, `turning`).
2. Select `cam_general`, select `mill_planar`, click **OK**. The title becomes
   `Designcenter Manufacturing` with the Operation Navigator
   (`NC_PROGRAM / Unused Items / PROGRAM`).
3. Create or open a solid body in the part. For the verified example a
   100×60×30 mm Block at the origin was used.

`Cancel` in Machining Environment returns to the Gateway start page.

## Usage

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
tool = op.open_milling_tool()
tool.tabs.click("Tool")

# Dimensions
tool.dimensions.diameter.set(20)
tool.dimensions.length.set(80)
tool.dimensions.flute_length.set(45)
tool.dimensions.flutes.set(4)

# Description / numbers / offsets / information / library
tool.description.set("FINISH_EM")
tool.numbers.tool_number.set(1)
tool.offsets.expand()           # if collapsed
tool.offsets.z_offset.set(0)
tool.information.expand()
tool.information.catalog_number.set("EM-20")
tool.library.expand()
tool.library.reference.set("LOCAL_STD")

# Holder steps
tool.tabs.click("Holder")
tool.holder.source.set("Specify")
tool.holder.set_geometry(
    lower_diameter=40, length=20, upper_diameter=50, corner_radius=2)
tool.holder.add_step()

# More tab: the three upper groups start collapsed
tool.tabs.click("More")
tool.more.open_group("Machine Control")
tool.more.direction.set("CLW")
tool.more.manual_tool_change.toggle()
tool.more.coolant_through.toggle()
tool.more.holder_number.set(3)
tool.more.text.set("FINISH_EM")

tool.more.open_group("Simulation")
tool.more.z_mount.set(0)
color = tool.more.open_tool_color()
color.click_swatch(2, 2)        # 1-based palette row/column
color.ok()

tool.more.open_group("Tracking")
tracking = tool.more.tracking_points()
print(tracking.name.value(), tracking.definition.value())
tracking.ok()

tool.footer.ok()                # commit; Cancel discards the pending tool
```

`MillingToolDialog.open()` accepts `timeout` (default 40 s). The first
opening can be slow on a cold CAM session; callers may pass a larger timeout.
If NX remembers the last tool subtype, Create Tool opens the parameter dialog
directly; otherwise the chooser's `OK` is clicked using the default first
subtype. Use `start_command()` only if you want to invoke Create Tool without
waiting for the parameter dialog.

## Object map

### `tabs`

`click(name)` for `"Tool"`, `"Shank"`, `"Holder"`, `"More"`; `active()` reads
the current tab from visible labels. Clicking a tab scrolls the dialog back
to the top first (the header tabs are sticky but partially occluded in OCR
when the panel is scrolled).

### Tool tab

* `dimensions`: `diameter` (D), `lower_radius` (R1), `taper_angle` (B),
  `tip_angle` (A), `length` (L), `flute_length` (FL), `flutes`,
  `relief_diameter` (RD), `relief_length` (RL); `values()` returns the
  current OCR values. Observed defaults: 30 / 0 / 0 / 0 / 75 / 50 / 2 / 30 /
  0 mm.
* `description`: `.value()` / `.set(text)` for the description name;
  `.material_line()` returns `Material : HSM END MILL INSERTED`;
  `.edit_material()` clicks the wrench and returns any new dialog window (the
  material chooser itself is not wrapped).
* `numbers`: `tool_number`, `adjust_register`, `cutcom_register` (default 0).
* `offsets`: `expand()`; `z_offset` (default 0.0000).
* `information`: `expand()`; `catalog_number` (below the label).
* `library`: `expand()`; `reference`, `export_part_file` (check box),
  `export_to_library()`.
* `preview`: `toggle()`, `display()` (eye button).

### Shank tab

`shank.toggle_define()` clicks **Define Shank**. Checking it previews the
automatically derived shank; NX 2606 shows no extra numeric controls.

### Holder tab

`holder.source.set("Specify" | "Solid Body")`; observed fields
`lower_diameter`, `length`, `upper_diameter`, `taper_angle`, `corner_radius`
and `offset` (Tool Insertion OS). `set_geometry(...)` edits any subset.
`add_step()` clicks the green plus, `delete_step()` the red X,
`move_up()` / `move_down()` reorder rows. Observed behavior: editing LD=40,
L=20, UD=50, R1=5 updates the green preview; adding produces a row under
Step `1` with LD 40 and length ~20. NX auto-computes the taper field from the
diameter/length relation, so read values after editing. Holder Source only
changes the displayed source; fields and table remain visible.

### More tab

The top-level `Machine Control`, `Tracking`, `Simulation` groups start
collapsed. Call `more.open_group(name)` before touching their controls.
`Operation Parameters` is expanded by default.

* Machine Control: `direction.set("None" | "CLW" | "CCLW")`,
  `manual_tool_change.toggle()`, `coolant_through.toggle()`,
  `holder_number`, `text` (edit box below the label).
* Tracking: `more.open_group("Tracking")`; `tracking_points()` clicks the
  crosshair and returns a `TrackingPointsDialog`. It exposes `name`,
  `definition` (`Full` / `By Diameter`), `diameter`, `distance`, `z_offset`,
  `adjust_register`, `cutcom_register`, `rows()`, `add_button`,
  `delete_button`, `move_up_button`, `move_down_button`, `ok()`, `cancel()`.
  **Observed NX quirk:** Cancel in Tracking Points dismissed both the
  Tracking Points and parent Milling Tool dialogs, leaving the viewport.
* Simulation: `more.open_group("Simulation")`; `z_mount`;
  `open_tool_color()` returns `MillingToolColorDialog` with `click_swatch(row,
  column)` (11-column palette, origin 26,97, step 24×27), `ok()`, `cancel()`.
  Accepting Tool Color changes the tool swatch from grey to the picked blue.
* Operation Parameters: `engage.ramp_angle` (15), `engage.helical_diameter`
  (90), `engage.min_ramp_length` (70), `cutting.max_cut_width` (50). Each
  unit choice (`engage.helical_diameter_unit`, `engage.min_ramp_length_unit`,
  `cutting.max_cut_width_unit`) has options `("mm", "%Tool Diameter")`.

### Footer / title bar

`footer.ok()` commits the tool (button at the bottom; `Apply` does not exist
here), `footer.cancel()` discards it. `help()` and `close()` click the
title-bar `?` and `X`.

## Validation in NX CAM

On 2027-01-01, NX 2606 / Designcenter was driven through the whole chain:

1. Modeling part with a 100×60×30 Block.
2. Manufacturing (`cam_general`, `mill_planar`).
3. Create Tool defaults → Milling Tool-5 Parameters (D=30, L=75, FL=50) → OK.
4. Create Operation (`mill_planar`), Subtype `FACE_MILL_MIDPASS`, Program
   `PROGRAM`, Tool `MILL (Milling Tool-5 Parameters)`.
5. Open `Cut Area`, pick the top face (`Select Object (1)`), OK, Generate Tool
   Path. Work in Progress completed; the operation row turned green and a
   cyan/yellow toolpath appeared on the top face.

This confirms the wrapped command belongs to a functioning CAM module:
CAM setup, tool data, operations, cut-area geometry and toolpath generation
all responded in the same session.

## Tests

`python -m unittest tests.test_milling_tool` (11 tests) covers constants,
exports, OCR-based field reads, clear-and-type editing, tab coordinates and
scroll-to-top, check boxes, combo keyboard selection, holder buttons, footer,
Tracking Points and Object Color. A real-NX smoke run through this module
opened the dialog, read dimensions (D was 20 after a previous edit), changed D
to 20, switched to More, expanded Machine Control, read Direction=CLW and Ramp
Angle=15, and cancelled cleanly. `python -m unittest discover tests` runs the
full NXOperator suite.

## Known limitations

* Check-mark glyph state is not exposed by the OCR backend. Use
  `toggle()` / `click()`; the generic `set(False)` deliberately raises.
* The CAM ribbon and docked-dialog coordinates target the observed
  1832×1026 layout, like the other dialog wrappers.
* Material wrench and Export Tool to Library open auxiliary windows that are
  not modelled as objects here; `edit_material()` returns the window when it
  appears, while the export button is clickable.
