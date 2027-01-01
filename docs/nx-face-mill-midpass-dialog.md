# NX 2606 CAM Face Mill - Mid Pass dialog objects

`op.open_face_mill_midpass()` returns a `FaceMillDialog` for the NX 2606
**mill_planar / FACE_MILL_MIDPASS** operation. The operation is created with
**Manufacturing > Home > Create Operation** and the dialog opens when the
`FACE_MILL_MIDPASS` row of the Operation Navigator is double-clicked. The
window title is `Face Mill Midpass - [FACE_MILL_MIDPASS]`; the dialog is
1852x744 px on the 1832x1026 desktop, docked at x=1230.

All accessors drive the visible dialog with OCR and real mouse/keyboard input
(`nxoperator.face_mill_midpass`, tests in `tests/test_face_mill_midpass.py`).

## Opening

```python
from nxoperator import NXOperator
op = NXOperator("Designcenter")
dlg = op.open_face_mill_midpass()            # finds the open dialog, else
                                             # double-clicks the operation row
dlg = op.open_face_mill_midpass(row=(150, 343))  # explicit viewport point
```

`FaceMillDialog.operation_row(op)` returns the centre of the
`FACE_MILL_MIDPASS` row in the Operation Navigator; `FaceMillDialog.open()`
accepts `row=` and `timeout=`.

## Page tree

`dlg.show_page(name)` clicks the page in the left tree and waits until its
form shows. `dlg.page(name)` returns the page object without clicking.

| page name | object |
|---|---|
| Main | `dlg.main` |
| Geometry | `dlg.geometry` |
| Axis & Avoidance | `dlg.axis_avoidance` |
| Feeds & Speeds | `dlg.feeds_speeds` |
| Strategy | `dlg.strategy` |
| Non Cutting Moves | `dlg.non_cutting_moves` |
| Tol. & Clearance | `dlg.tol_clearance` |
| Tool, Prg & Machine Control | `dlg.tool_program_machine` |
| Options | `dlg.options` |

The left tree also shows **Prediction**. Clicking it switches the dialog to a
prediction mode whose form only asks for the Cut Area (`Prediction > Main >
Specify Cut Area`); `show_page("Main")` (or any other page) leaves it.

## Controls

Every field is a `FaceMillField` with `value()`, `click()` and `set(value)`;
every combo is a `FaceMillChoice` with `value()`, `open()` and `set(value)`
(validated against the observed catalog); check boxes are `FaceMillCheck`
with `click()`/`toggle()`; buttons are `FaceMillButton` with `click()`.
`value()` returns the OCR text of the displayed value.

### Main (`dlg.main`)

| attribute | kind | default / observed | notes |
|---|---|---|---|
| `tool` | choice | `MILL (Milling Tool-5 Parameters)` | dynamic tool list |
| `specify_cut_area` | button | | opens the Cut Area selection dialog |
| `use_final_floor_stock` | check | checked | Use Final Floor Stock Same As Part |
| `blank` | choice | `Thickness` | only option `Thickness` |
| `floor_blank_thickness` | field | `0.0000` mm | |
| `floor_blank_unit` | choice | `mm` | `mm`, `%Tool Diameter` |
| `cut_levels_mode` | choice | `Constant Depth` | `Constant Depth`, `Number of Levels` |
| `depth_per_cut` | field | `30.0000` | Depth Per Cut |
| `depth_unit` | choice | `%Flute` | `mm`, `%Tool Diameter`, `%Flute Length` |
| `pattern_type` | choice | `Mid Pass` | `Mid Pass`, `Convex Hull` (with preview image) |
| `extension_distance` | field | `0.0000` mm | |
| `pattern_offset` | field | `0.0000` mm | |
| `reverse_direction` | check | unchecked | Direction |

`dlg.main.values()` reads the ten displayed values. Groups: Main, Containment,
Range Definition, Pattern, Offset, Direction, Actions.

### Geometry (`dlg.geometry`)

`geometry_group` (choice, `MCS_LOCAL`), `specify_part` (button), `part_stock`
(field `0.0000`), `select_check_wall` (button), `wall_stock` (`0.0000`),
`specify_check` (button), `check_stock` (`0.00001`), `ignore_holes` (check,
checked), `hole_size` (`150.0000`), `hole_size_unit` (choice `%Tool`;
catalog `mm`, `%Tool Diameter`), `holes` (button), `exclude_edges` (check).
`values()` returns geometry_group / part_stock / wall_stock / check_stock /
hole_size / hole_size_unit.

### Axis & Avoidance (`dlg.axis_avoidance`)

`avoidance_type`: default `Degouge`; options `None`, `Trim`, `Degouge`,
`Report Collisions`. `values()` returns `{"avoidance_type": ...}`.

### Feeds & Speeds (`dlg.feeds_speeds`)

| attribute | kind | observed value | notes |
|---|---|---|---|
| `set_machining_data` | button | | icon beside Set Machining Data |
| `surface_speed` | field | `100.0000` | Surface Speed (smm) |
| `feed_per_tooth` | field | `0.1178` | |
| `reset_from_table` | button | | visible after Automatic Settings More is expanded |
| `spindle_speed` | field | `1061.000` | Spindle Speed (rpm), checkbox unchecked by default |
| `output_mode` | choice | `RPM` | `RPM`, `SMM`, `None` (after Spindle More) |
| `direction` | choice | `CLW` | `None`, `CLW`, `CCLW` |
| `range_status` | button | | |
| `text_status` | button | | |
| `cut` | field | `250.0000` mmpm | Feed Rates Cut |
| `output` | button | `G0 - Rapid Mode` | inside expanded Rapid |
| `approach` | choice | `Rapid` | inside expanded Feed Rates More |
| `engage` | field | `100.0000` | |
| `first_cut` | field | `100.0000` %Cut | anchored on `Engage` + 28 px |
| `set_non_cut_units` | choice | `mmpm` | inside expanded Units |
| `set_cut_units` | choice | `mmpm` | |
| `automatic_feed_rate_optimization` | check | unchecked | |

The page has four collapsed `More` headers. Use
`more_headers()` (top-to-bottom OCR rows), `click_more(index)`, or the
semantic toggles `show_automatic_details()`, `show_spindle_details()`,
`show_rapid_details()`, `show_feed_rates_details()` and
`show_units_details()`. Each waits until the revealed field appears;
`show_units_details()` scrolls the page down when the group is below the fold.

### Strategy (`dlg.strategy`)

`cut_order_between_levels` (default `Maintain`) and `region_sequencing`
(default `Standard`); `values()` returns both.

### Non Cutting Moves (`dlg.non_cutting_moves`)

`show(name)` expands the tree node when needed and switches to one of
`Engage/Retract`, `Traverse`, `Region Start Point`, `Avoidance Points`.

* `engage_retract`: `engage_type` (choice `Arc - Normal to Tool Axis`;
  options `Linear`, `Arc - Normal to Tool Axis`), `height` (`3.0000` mm),
  `radius` (`75.0000` %Tool), `arc_angle` (`90.0000`), `ramp_angle`
  (`0.0000`), `extend_before_arc` (`0.0000` mm), `extend_after_arc`
  (`0.0000` mm), `retract_type` (choice `Same as Engage`; options
  `Same as Engage`, `Linear`, `Arc - Normal to Tool Axis`).
* `traverse`: `part_safe_clearance` (`3.0000` mm), `common_clearance`
  (button), `smooth_engage_retract_corners` (check),
  `smooth_transfer_move_corners` (check).
* `region_start_point`: `select_points`, `specify_point`, `add_new_set`,
  `list` (buttons).
* `avoidance_points`: `from_point`, `start_point`, `return_point`,
  `go_home_point`, each a `FaceMillAvoidancePointRow` with `point_option`
  (choice `None` / `Specify`) and, for From Point and Go Home Point,
  `tool_axis`. `values()` returns keys such as
  `From Point_point_option`, `Go Home Point_tool_axis`.

### Tol. & Clearance (`dlg.tol_clearance`)

`method` (choice `METHOD`), `intol` (`0.0300`), `outol` (`0.0300`, anchored
on the Intol row because NX's OCR text for the label is unstable),
`tool_holder` (`2.0000` mm), `tool_shank` (`0.5000` mm), `tool_neck`
(`0.0000` mm). Groups: Method Group, Tolerances, Clearance.

### Tool, Prg & Machine Control (`dlg.tool_program_machine`)

`program` (choice `PROGRAM`; options `PROGRAM`, `NC_PROGRAM`, `NONE`),
`start_of_path_events` / `end_of_path_events` (buttons),
`motion_output_type` (choice `Arc - Perp to Tool Axis`; options `Line`,
`Arc - Perp to Tool Axis`, `Arc - Perp/par to Tool Axis`, `Nurbs`,
`Sinumerik Spline`), `output` (button), `tool_change_settings` (button),
`description` (field), `notes` (field). `values()` returns program,
motion_output_type and description.

### Options (`dlg.options`)

`edit_display` (button), `customize_dialog` (button), `preview` (check,
checked).

## Actions, footer and title bar

`dlg.actions` wraps the icon-only Actions row (tooltips read by hovering):
`generate()`, `replay()`, `display_resulting_ipw()`, `check_tool_path()`,
`list()`, `select_tool_path()`, or `click(name)` with those names.
`generate()` waits 20 s by default for the tool path computation.

`dlg.footer.ok()` / `dlg.footer.cancel()` click the bottom buttons. The title
bar has `dlg.help()` and `dlg.close()` (Close discards the pending dialog).

> NX 2606 closes the whole operation dialog on a second Esc (the first Esc
> only closes the combo popup), so scripts should use `footer.ok()` /
> `footer.cancel()` instead of sending Esc.

## Verified behaviour (real NX 2606, work-3)

`tools/45_wrapper_smoke.py` (in the work-3 manual workspace) drove the dialog
through this wrapper: Main Depth Per Cut 30 -> 20 -> 30 and Pattern Type
Mid Pass -> Convex Hull -> Mid Pass; Geometry values read; Axis Avoidance
Type Degouge -> Trim -> Degouge; Feeds & Speeds More groups expanded and
RPM / CLW / Rapid / 100.0000 read; Strategy, Engage/Retract, Traverse, Region
Start Point, Avoidance Points, Tol. & Clearance, Tool, Prg & Machine Control
and Options read; `actions.generate()` recomputed the tool path and
`footer.ok()` closed the dialog. Defaults observed in NX 2606: Blank
Thickness, Floor Blank Thickness 0.0000 mm, Cut Levels Mode Constant Depth,
Depth Per Cut 30.0000 %Flute, Pattern Type Mid Pass, Extension Distance
0.0000 mm, Pattern Offset 0.0000 mm, Use Final Floor Stock Same As Part
checked, Avoidance Type Degouge, Surface Speed 100.0000 smm, Feed per Tooth
0.1178, Spindle Speed 1061.000 rpm (check box unchecked), Cut 250.0000 mmpm,
Engage Type Arc - Normal to Tool Axis, Height 3.0000 mm, Radius 75.0000
%Tool, Arc Angle 90.0000, Extend before/after Arc 0.0000 mm, Retract Type
Same as Engage, Part Safe Clearance 3.0000 mm, Intol/Outol 0.0300, Tool
Holder 2.0000 mm, Tool Shank 0.5000 mm, Tool Neck 0.0000 mm, Program PROGRAM,
Motion Output Type Arc - Perp to Tool Axis, Preview checked.
