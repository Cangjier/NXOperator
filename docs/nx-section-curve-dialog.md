# NX 2606 Section Curve dialog objects

`op.open_section_curve()` returns a `SectionCurveDialog` for the NX 2606
**Section Curve** command (Curve tab > Derived group > `More` > `Section
Curve`). Every control is a real UI action: OCR finds labels and menu windows,
the pointer clicks them, and the keyboard enters values. No NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_section_curve()
dlg.mode.set_mode("Selected Planes")             # top combo
dlg.object_to_section.pick_body("Block (1)")     # Part Navigator solid body -> 1
dlg.specify_plane.activate()                     # Specify Plane row
dlg.set_plane_distance(-15)                      # live Distance HUD, mid plane
dlg.settings.expand()
dlg.settings.set_join_curves("Cubic")
dlg.show_result()                                # preview "Section Curves (n)"
dlg.ok()                                         # commits and closes
```

`open_section_curve(op, timeout=30.0)` is also available at module level.
The command dialog is a 322 px wide floating window at the right edge of the
1832x1026 screen, titled `Section Curve`. It takes about 7 s to appear after
the ribbon click; `open()` waits for a stable window (the transient first
window is ignored). Command-search rows for this command are ignored by NX
2606 (the same behaviour as Intersection Curve), so the ribbon is used.

## Objects

| Object | Type | Methods / observed values |
| --- | --- | --- |
| `dlg.mode` | `SectionCurveMode` | top combo: `Selected Planes` (default), `Parallel Planes`, `Radial Planes`, `Planes Perpendicular to Curve`; `mode()`, `open_menu()`, `set_mode(name)`, `shortcuts_shown()` (combo replaced by the four shortcut icons after `Show Shortcuts`), `toggle_shortcuts()`; popup also has `Show Shortcuts` / `Hide Shortcuts` |
| `dlg.object_to_section` | `SectionCurveObject` (`PickComponent`) | `Select Object (n)`: `count()`, `activate()`, `pick(x, y)` (viewport face -> status `Face selected - total n`), `pick_body(name="Block (1)")` (Part Navigator row -> `Solid Body selected`), `clear()`; no selection HUD/rules |
| `dlg.select_plane` | `PickComponent` | `Select Plane (n)` of Selected Planes mode: `count()`, `activate()`, `select_at(x, y)`; accepts existing datum planes / plane objects in the viewport (picking the block top face does not add) |
| `dlg.specify_plane` | `SectionCurvePlaneRow` (`TrimPlaneRow`) | `Specify Plane`: `activate()` arms in-place plane definition (status `Select objects to define plane`, `Select a planar object (i.e. planar face, plane, or datum plane)`); `pick_at(x, y)` picks a planar face and defines the plane; `open_plane_dialog()` opens the secondary **Plane** dialog (~10 s); `open_menu()` shows the icon-only plane shortcut popup |
| `dlg.parallel_base_plane` | `SectionCurvePlaneRow` | the `Base Plane: Specify Plane` row of Parallel Planes mode (same object model) |
| `dlg.location` | `SectionCurvePlaneLocation` | `Plane Location` fields `start` / `end` / `step` (`TrimValue`; `values()`, `set(start=, end=, step=)`) |
| `dlg.radial` | `SectionCurveRadial` | `axis` (`CylinderVector`: `Specify Vector` row, `open_dialog()` -> Vector window), `point` (`BlockPointRow`: `Specify Point`, `point_dialog()` -> Point window), `location` (Start 0, End 20, Step 10) |
| `dlg.perpendicular` | `SectionCurvePerpendicular` | `curve` (`Select Curve or Edge (n)` picker; `pick(x, y)`, `count()`), `spacing` (`TrimChoice`, `Equal Arc Length`), `location` (Start 0, End 100), `number_of_copies` (`Number of Copies`, default 2) |
| `dlg.settings` | `SectionCurveSettings` | `Settings` fold (`BlockFold`): `expanded()`, `expand()`, `collapse()`; `associative` (`Associative`, on), `advanced_curve_fit` (`Advanced Curve Fit`, off), `join_curves` (`TrimChoice`: `No` / `Cubic` / `General` / `Quintic`; `join_mode()`, `set_join_curves(name)`), `distance_tolerance` (`Distance Tolerance`, default `0.010 mm`; `tolerance_value()`, `set_distance_tolerance(v)`), `method` (`Method`: `Degree and Segments` / `Degree and Tolerance` / `Auto Fit`; `method_mode()`, `set_method`), `degree`, `segments`, `minimum_degree`, `maximum_degree`, `maximum_segments`, `values()` |
| `dlg.footer` | `SectionCurveFooter` (`TrimFooter`) | `show_result()`, `undo_result()`, `result_shown()` (button reads `Undo Result`), `ok(timeout=90)` waits until the dialog closes, `apply(settle=2.5)`, `cancel()`; shortcuts `dlg.show_result()`, `dlg.undo_result()`, `dlg.ok()`, `dlg.apply()`, `dlg.cancel()` |
| `dlg.dialog_options` | `SectionCurveDialogOptions` (`TrimDialogOptions`) | gear menu: `Section Curve (Less)` / `Section Curve (More)` (Less hides the Settings group: 322x344 instead of 322x482), `Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite` (disabled until a favorite exists), `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help` (F1); `open_menu()`, `style()`, `set_style("Less" / "More")`, `save_favorite_as()` (waits for the 322x260 `Save Favorite As` window: Save to, Level, Favorite Name, Description, OK / Cancel), `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()`, `reset_titlebar()`, `help_titlebar()` |
| `dlg.read_state()` | method | dict: `mode`, `shortcuts`, `object_count`, `select_plane_count` (Selected Planes), `result_shown`, `settings_expanded`, `style`, plus Settings values when expanded and `plane_location` / `number_of_copies` when present |
| `dlg.alert_text()` / `dlg.dismiss_alert()` | methods | the 291 px wide `Section Curve` alert window (`No section curves or points created.`) |
| `dlg.set_plane_distance(value)` | method | types into the live viewport `Distance` HUD (label + ~97 px value box; fallback calibration 908,482); positive moves the plane along the face normal (above the top face), `-15` from the top face of a 30 mm block gives the mid plane |
| `dlg.commit_distance_hud()` | method | clicks the dialog title bar to defocus/dismiss the HUD so the next button click lands |
| `dlg.capture(path, full_screen=True)` | method | screenshot of the whole screen (default) or the dialog only |

## Secondary Plane dialog (Specify Plane constructor icon)

`dlg.specify_plane.open_plane_dialog()` returns the regular
`nxoperator.trim.TrimPlaneDialog` (title `Plane`, 322x335) with the same
surface as in Trim Body: `type` (`Inferred` + 15 plane types, Show Shortcuts;
observed menu: Inferred, At Distance, At Angle, Bisector, Curves and Points,
Two Lines, Tangent, Through Object, Point and Direction, On Curve, YC-ZC
Plane, XC-ZC Plane, XC-YC Plane, View Plane, By Coefficients, Show
Shortcuts), `selection` (`Select Object (0)`), `offset` checkbox,
`distance`, `reverse_direction`, OK / Cancel and gear menu. Choosing a planar
face (Select Object -> viewport click -> OK) returns to the Section Curve
dialog with the `Specify Plane` row ticked and the live Distance HUD active.

## Observed behaviour notes

* **Object to Section** picks faces one click at a time in the viewport; the
  Part Navigator body row adds the whole solid body (count 1) and all faces
  highlight. Shift+click deselects; empty viewport space clears the active
  row.
* **Specify Plane** in place: clicking the row label shows the status prompt;
  the next planar face pick defines the plane, the row gets a green tick and
  the HUD shows `Distance 0 mm`. Typing `-15` + Enter moved the plane to the
  block mid-height; `Show Result` then previewed `Section Curves (2)` (with
  Join Curves = No). With the plane outside the body (Distance 15 above the
  top face) `OK` raises the alert `No section curves or points created.`
* **Join Curves** is not a Yes/No toggle: its popup is `No`, `Cubic`,
  `General`, `Quintic`.
* **Advanced Curve Fit**: checking it replaces the Distance Tolerance row
  with `Method` (Degree and Segments: Degree 7 + Segments 1; Degree and
  Tolerance: Degree 7 + Distance Tolerance; Auto Fit: Minimum Degree 5,
  Maximum Degree 7, Maximum Segments 1, Distance Tolerance) and shows
  `Minimum Degree` etc. per method.
* **Distance Tolerance** invalid text: status bar `Distance Tolerance:
  Incorrect entry ('abc')` and an `Input Validation` window (title, message
  `Incorrect value in Distance Tolerance: abc`, `Replacing with the value:
  0.0100000000000000`, OK).
* **Show Result**: the Part Navigator gains `Section Curves (n)`, the button
  becomes `Undo Result`, other controls grey out; `OK` / `Apply` stay enabled
  and commit. `OK` closes the dialog and creates the `Section Curves (n)`
  feature; Ctrl+Z removes it.
* **Radial Planes**: `Radial Axis: Specify Vector` opens the Vector window;
  `Point on Reference Plane: Specify Point` opens the Point window; Plane
  Location defaults Start 0, End 20, Step 10.
* **Parallel Planes**: `Base Plane: Specify Plane`; Plane Location defaults
  Start 0, End 10, Step 5.
* **Planes Perpendicular to Curve**: `Select Curve or Edge (0)`, `Spacing`
  (`Equal Arc Length`), Plane Location Start 0, End 100, `Number of Copies 2`.
* **Less style**: hides the whole Settings group and its rows.
* **Collapse Dialog**: leaves only the title bar (24 px high); double-click the
  title bar to expand again.

## Constants

`SECTION_CURVE_TITLE`, `SECTION_CURVE_FAVORITE_TITLE`,
`SECTION_PLANE_MODES`, `SECTION_CURVE_SELECTION_SHORTCUTS`,
`SECTION_CURVE_SETTINGS`, `SECTION_CURVE_FIT_METHODS`,
`SECTION_CURVE_JOIN_OPTIONS`, `SECTION_CURVE_NO_RESULT_MESSAGE`,
`SECTION_CURVE_BLANK_POINT`, `SECTION_CURVE_GEAR_ITEMS`.
