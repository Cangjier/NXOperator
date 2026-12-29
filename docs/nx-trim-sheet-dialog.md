# NX 2606 Trim Sheet dialog as objects

`nxoperator.trim_sheet` wraps the complete **Trim Sheet** command interface of
Siemens Designcenter / NX 2606 as objects.  The module was validated on a
1832x1026 screen (English UI) against a curved sheet body (the Studio Surface
manual fixture) and its six construction curves.

The module is pure UI automation: OCR finds the labels in the docked dialog,
real pointer and keyboard events drive the controls, and no modeling SDK is
imported.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
ts = op.open_trim_sheet()          # returns the open dialog, or opens it
```

Entry points: **Surface** tab -> **Combine** group -> **Trim Sheet**, or
Ctrl+Space search `Trim Sheet`.  The dialog is a 322 px wide docked window at
the right edge of the screen, titled `Trim Sheet`.

## Dialog objects

| Object | Main methods |
|---|---|
| `ts.target` | `count()`, `activate()`, `select_at(x, y)`, `clear()` - `Select Sheet Body (n)`, the sheet bodies to trim |
| `ts.boundary` | `count()`, `activate()`, `select_at(x, y)`, `clear()` - `Select Object (n)`, the trimming objects |
| `ts.allow_target_edges` | `checked()`, `set_checked(bool)`, `toggle()` - Allow Target Edges as Tool Objects |
| `ts.projection` | `mode()`, `set_mode(name)`, `open_menu()` - Normal to Face / Normal to Curve Plane / Along Vector |
| `ts.vector` | `exists()`, `count()`, `activate()`, `clear()`, `open_dialog()`, `set_axis(name)` - the `Specify Vector (n)` row (Along Vector only) |
| `ts.project_both_sides` | `checked()`, `set_checked(bool)` - Along Vector only |
| `ts.region` | `count()`, `activate()`, `select_at(x, y)`, `clear()` - `Select Region (n)` |
| `ts.region_mode` | `mode()`, `set_mode(name)` - `Keep` / `Discard` radios |
| `ts.settings` | `values()`, `expand()`, `collapse()`; `.keep_target`, `.output_exact_geometry`, `.extend_boundary` (`set_checked`), `.tolerance` (`value()`, `set(value)`) |
| `ts.show_result` | `click()` - the footer **Show Result** button |
| `ts.footer` | `ok()`, `apply()`, `cancel()` |
| `ts.dialog_options` | `open_menu()`, `set_style("Less" / "More")`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |
| `ts.hud` | `visible()`, `face_rule()`, `curve_rule()`, `open_face_rule_menu()`, `open_curve_rule_menu()`, `set_face_rule(name)`, `set_curve_rule(name)`, `open_options()` |
| `ts.target_group` / `boundary_group` / `projection_group` / `region_group` | collapsible group headers: `expanded()`, `expand()`, `collapse()` |
| `ts` itself | `alert()`, `dismiss_alert()`, `show_result()`, `values()`, `capture(path)` |

`ts.values()` returns a dict with the target / boundary / region counts, the
projection, vector count, `project_both_sides`, `allow_target_edges`,
`region_mode` and the settings values.

## Target

`Select Sheet Body (n)` accepts sheet bodies.  The active row turns orange and
the main-window status bar shows `Select sheet bodies to trim`.  Click the
sheet in the viewport, or use `select_at(x, y)`; `count()` reads the number in
the row.  `clear()` removes the selection.

## Boundary

`Select Object (n)` accepts curves, edges and faces (`Allow Target Edges as
Tool Objects` switches the target's own edges on).  While the row is active the
viewport HUD shows two rule dropdowns plus the `...` Options button:

* **face rule**: `Single Face`, `Tangent Faces`, `Adjacent Faces`,
  `Feature Faces`, `Body Faces`, `Region Faces`, `Tangent Region Faces`;
* **curve rule**: `Single Curve`, `Connected Curves`, `Tangent Curves`,
  `Feature Curves`, `Face Edges`, `Sheet Edges`, `Curves in Group`,
  `Infer Curves`;
* **Options** window (`ts.hud.open_options()`): `Chain Between` checkbox,
  `Tangent Angle (Degrees)` (default 0.5), `Close`.

The status bar shows `Select boundary objects`.  A boundary object that does
not trim the target raises the modal alert `One or more boundary objects do not
trim the selected target sheet body.` (visible in `ts.alert()` while it is
open; use `dismiss_alert()` to close it).

## Projection Direction

| Value | Rows that appear |
|---|---|
| `Normal to Face` | (default) none |
| `Normal to Curve Plane` | none |
| `Along Vector` | `Specify Vector (n)` row and `Project Both Sides` checkbox |

`Specify Vector (n)` opens the secondary **Vector** dialog (`ts.vector.open_dialog()`):
its type dropdown offers `Inferred Vector`, `Two Points`, `At Angle to XC`,
`Curve/Axis Vector`, `On Curve Vector`, `Face/Plane Normal`, `XC-axis`,
`YC-axis`, `ZC-axis`, `-XC-axis`, `-YC-axis`, `-ZC-axis`, `View Direction`,
`By Coefficients`, `By Expression`; the dialog also has `Select Object (n)`,
`Reverse Direction`, `OK` / `Cancel`.  `ts.vector.set_axis("XC-axis")` runs the
whole sequence (open dialog -> choose type -> OK).  `ts.vector.count()` is 1
once a vector is defined (the row turns to a green check) and `direction()`
reads the status-bar text such as `XC-axis`.

## Region

`Select Region (n)` picks the region to keep or remove; the `Keep` / `Discard`
radios choose what happens to the picked region.  The status bar shows `Select
regions to keep or discard`; a picked region is shaded.

## Settings

| Row | Default | Notes |
|---|---|---|
| `Keep Target` | off | keep the original target body |
| `Output Exact Geometry` | off | along-face projection of curves/edges then keeps the exact result; enabling it with curves/edges raises the informational alert about tolerance-imprinted edges |
| `Extend Boundary Object to Target Edges` | **on** | extend the boundary object to the target edges |
| `Tolerance` | `0.010 mm` | numeric field |

The group is collapsed by default; `ts.settings.expand()` opens it.

## Footer and title bar

`Show Result` previews the trim; `OK` commits and closes; `Apply` commits and
keeps the dialog open; `Cancel` closes without applying.

The title-bar gear menu (in order): `Trim Sheet (Less)`, `Trim Sheet (More)`,
`Hide Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
`Collapse Dialog`, `Reset`, `Help (F1)`.  `Save Favorite As...` opens the
`Save Favorite As` dialog (`Save to` / `Level` / `Favorite` Name /
Description, `OK` / `Cancel`) returned as a
:class:`nxoperator.trim.TrimFavoriteDialog`.  A collapsed dialog is a
title-bar-only window; double-click the title bar (or `expand()`) to restore
it.  The title bar also carries Help `?` and Close `X`.

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
ts = op.open_trim_sheet()

ts.target.select_at(700, 700)          # the sheet body
ts.boundary.select_at(917, 300)        # the guide curve at x = 50
ts.region.select_at(700, 700)          # the left region
ts.region_mode.set_mode("Keep")
ts.settings.expand()
ts.settings.tolerance.set(0.02)
ts.projection.set_mode("Normal to Face")
ts.show_result.click()
ts.footer.apply()                      # creates the Trim Sheet feature, dialog stays
ts.footer.ok()                         # closes the dialog
```
