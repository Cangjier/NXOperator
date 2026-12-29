# NX 2606 Project Curve dialog objects

`op.open_project_curve()` returns a `ProjectCurveDialog` wrapping the NX 2606
**Project Curve** command (Curve ribbon > Derived > Project Curve, or
`Ctrl+Space` search `Project Curve`). Every operation is real UI input through
`NXOperator`; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
pc = op.open_project_curve()                  # opens the dialog if needed
pc.curve.select_at(1180, 368)                 # Select Curve or Point
pc.target.select_at(918, 430)                 # Select Object (face / plane)
pc.direction.set_mode("Along Face Normal")
pc.groups["Settings"].expand()                # or pc.associative.toggle()
pc.associative.checked()                      # True by default
pc.footer.apply()                             # creates the projection
pc.footer.cancel()                            # dismisses the command
```

## Dialog layout

The dialog is a docked 322 px wide window titled `Project Curve`. Its
collapsible groups, in NX 2606 order (`pc.groups` maps each name to a
`ProjectCurveGroup` with `expand()` / `collapse()` / `expanded()`):

1. **Curves or Points to Project** - `pc.curve` (`Select Curve or Point (n)`)
2. **Objects to Project To** - `pc.target` (`Select Object (n)`) and
   `pc.specify_plane` (`Specify Plane`, arms plane picking)
3. **Projection Direction** - `pc.direction`, `pc.vector`,
   `pc.projection_option`, `pc.project_nearest`, `pc.select_line`, `pc.angle`
4. **Gaps** - `pc.create_bridge`, `pc.max_gap_size`, the Gap List
5. **Settings** - `pc.associative`, `pc.input_curves`, `pc.advanced_curve_fit`,
   `pc.acf_method`, `pc.degree`, `pc.segments`, `pc.join_curves`,
   `pc.tolerance`, `pc.align_curve_shape`

## Selection rows

`pc.curve` and `pc.target` are `TrimSelection` objects:

- `count()` - number shown in parentheses
- `activate()` - arm the picker
- `select_at(x, y)` - arm the picker and click an object in the viewport
- `clear()` - click the clear `X` when it is drawn

`pc.specify_plane` is a `TrimRowButton`; clicking it arms plane picking
(`Select objects to define plane` prompt). The plane can then be picked in the
viewport or from the row's construction icons.

## Direction

`pc.direction` is a dropdown with the five observed values:

| Direction | Additional rows |
| --- | --- |
| `Along Face Normal` | none |
| `Toward Point` | point picking in the viewport |
| `Toward Line` | `Select Line (n)` (`pc.select_line`) |
| `Along Vector` | `Specify Vector` (`pc.vector`), `Projection Option` (`None` / `Project Both Sides` / `Equal Arc Length`), `Project to Nearest Point along Vector` (`pc.project_nearest`) |
| `Angle to Vector` | `Specify Vector` and the `Angle to Vector` value (`pc.angle`, degrees, default 0) |

```python
pc.direction.set_mode("Angle to Vector")
pc.vector.open_dialog().type.set_mode("XC-axis")
pc.angle.set(30)
```

## Vector dialog

`pc.vector.open_dialog()` returns a `ProjectCurveVectorDialog` (the secondary
window titled `Vector`). Its objects are `type` (the Type dropdown),
`object` (`Select Object (n)`), `reverse` (`Reverse Direction`), plus `ok()` /
`cancel()`. The 15 observed types (`PROJECT_CURVE_VECTOR_TYPES`) are
`Inferred Vector`, `Two Points`, `At Angle to XC`, `Curve/Axis Vector`,
`On Curve Vector`, `Face/Plane Normal`, `XC-axis`, `YC-axis`, `ZC-axis`,
`-XC-axis`, `-YC-axis`, `-ZC-axis`, `View Direction`, `By Coefficients` and
`By Expression`. The Type list also offers `Show Shortcuts`.

## Gaps

- `pc.create_bridge` - `Create Curves to Bridge Gaps` checkbox
- `pc.max_gap_size` - `Maximum Bridged Gap Size` value (appears when the
  checkbox is on)
- The `Gap List` table shows `Gap`, `Gap Length` and `Start` columns.

## Settings

- `pc.associative` - `Associative` checkbox
- `pc.input_curves` - `Keep` / `Hide` / `Delete` / `Replace`
- `pc.advanced_curve_fit` - `Advanced Curve Fit` checkbox; when on it reveals
  `pc.acf_method` (`Method`), `pc.degree` and `pc.segments`
- `pc.acf_method` - `Degree and Segments` / `Degree and Tolerance` /
  `Keep Parameterization` / `Auto Fit`
- `pc.join_curves` - `No` / `Cubic` / `General` / `Quintic`
- `pc.tolerance` - `Tolerance` (default `0.010 mm`)
- `pc.align_curve_shape` - `Align Curve Shape` checkbox

## Selection HUD

`pc.hud` reads and drives the viewport HUD above the graphics area:

- `pc.hud.curve_rule()` / `open_curve_rules()` / `set_curve_rule(name)` -
  `Single Curve`, `Connected Curves`, `Tangent Curves`, `Feature Curves`,
  `Face Edges`, `Feature Intersection Edges`, `Sheet Edges`,
  `Region Boundary Curves`, `Curves in Group`, `Infer Curves`
- `pc.hud.face_rule()` / `open_face_rules()` / `set_face_rule(name)` -
  `Single Face`, `Tangent Faces`, `Adjacent Faces`, `Feature Faces`,
  `Body Faces`, `Region Faces`, `Tangent Region Faces`
- `pc.hud.open_snap_options()` - the `...` popup (Snap Options icons and the
  Settings gear)

## Footer and title bar

- `pc.footer.preview_enabled()` / `toggle_preview()` - `Preview`
- `pc.footer.show_result()` - `Show Result`
- `pc.footer.ok()` / `apply()` / `cancel()`
- `pc.dialog_options.open_menu()` - title-bar gear menu:
  `Project Curve (Less)` / `(More)`, `Dialog Options`, `Hide Collapsed Groups`
  / `Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help (F1)`
- `pc.dialog_options.reset()` - gear `Reset`

## Observed defaults

- Default Direction is `Along Vector`; `Projection Option` is `None`.
- `Associative`, `Preview` and `Advanced Curve Fit` are checked when the
  dialog opens; `Join Curves` then shows `General`. With Advanced Curve Fit
  off, `Join Curves` is `No`.
- `Tolerance` is `0.010 mm`.
- `Input Curves` is `Keep`.
- Selecting the target face first and then the curve (or vice versa) is
  allowed; `OK`/`Apply` stay disabled until the required rows are satisfied.
- Picking a straight line along a sphere's radial direction with `Along Face
  Normal` produces the NX alert `No curve projected.` because the projection
  collapses to a single point.

## Manual capture

See `manual/` and the `nx-project-curve-manual` asset (release tag `nx`) for
the 2606 screenshots produced through these objects.
