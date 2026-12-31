# NX 2606 Isocline Curve dialog objects

`op.open_isocline_curve()` returns an `IsoclineCurveDialog` wrapping the NX
2606 **Isocline Curve** command (`Ctrl+Space` command search, query
`Isocline Curve`).  Every operation is real UI input through `NXOperator`;
no NXOpen or kernel API is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
curve = op.open_isocline_curve()               # opens the command if present
curve.face.select_at(1088, 600)                # Select Face (1) on a sphere
curve.vector.choose_quick_method("ZC-axis")    # Reference Direction
curve.angle_mode.set_mode("Single")            # mode is remembered by NX
curve.angle.set(45)
curve.settings.set_associative(True)
curve.footer.ok()                              # create and close
```

The dialog is a 322 px wide docked window titled `Isocline Curve` (523 px
tall in the default Single state; it grows with Advanced settings).

## Face

`curve.face` is an `IsoclineFace` (`PickComponent` subclass) with the common
picker API:

- `activate()`, `count()`, `select_at(x, y)`, `deselect_at(x, y)` (Shift+MB1),
  `toggle_at(x, y)`, and `clear()` (click empty viewport space).
- `hud()` returns `IsoclineFaceHud`; `rule()` / `set_rule(name)` use the
  picker's combo.  `hud().open_menu()` exposes the menu rows and
  `hud().rules()` returns their canonical names.  The ten observed rules are:
  `Single Face`, `Tangent Faces`, `Adjacent Faces`, `Feature Faces`,
  `Body Faces`, `Region Faces`, `Tangent Region Faces`,
  `Boss or Pocket Faces`, `Rib Faces`, `Slot Faces`
  (`ISOCLINE_FACE_RULES`).

After a pick the row shows a green tick and `Select Face (1)`; a picker HUD
appears over the viewport and NX shows a locked-view prompt.  Deselecting the
only face returns the row to `Select Face (0)` and disables OK / Apply.

## Reference Direction

`curve.direction` owns `curve.vector` (alias `curve.direction.vector`), an
`IsoclineVector` (`CylinderVector` subclass):

- `open_quick_menu()` / `choose_quick_method(name)` for the icon-only quick
  palette (`ZC-axis`, `XC-axis`, `YC-axis`, signed axes, `inferred`,
  `two_points`, `curve_axis`, `on_curve`, `face_normal`, `view_direction`,
  `shortcuts`).
- `open_dialog()` returns an `IsoclineVectorDialog` (`CylinderVectorDialog`
  subclass).  `open_type_menu()` exposes the Vector Type list:
  `Inferred Vector`, `Two Points`, `At Angle to XC`, `Curve/Axis Vector`,
  `On Curve Vector`, `Face/Plane Normal`, `XC-axis`, `YC-axis`, `ZC-axis`,
  `-XC-axis`, `-YC-axis`, `-ZC-axis`, `View Direction`, `By Coefficients`,
  `By Expression` and `Show Shortcuts`.

Choosing `ZC-axis` through the Vector dialog and confirming makes
`Specify Vector` show a green tick and `ZC`; with a face selected the preview
curve appears immediately.

## Isocline Angle

`curve.angle_mode` is `IsoclineAngleMode`:

- `mode()` returns `Single` or `Multiple` by the presence of the `Interval`
  row.
- `set_mode(name)` / `set(name)` switch the radio choice.  NX remembers the
  chosen mode across command invocations; set it explicitly when needed.

`curve.angle` is `IsoclineAngle`:

- Single: `angle.value()` / `set(value)` for `Angle` (degrees).  The preview
  is one isocline (for example 45 degrees on a sphere gives one latitude
  circle).
- Multiple: `interval`, `start`, `end` are `TrimValue`s; use
  `set_interval`, `set_start`, `set_end` or their `.value()`.  NX defaults
  are `Interval 10`, `Start -90`, `End 90`; setting `30 / -45 / 45` produces
  four preview curves.  `values()` returns all four possible fields
  (`angle`, `interval`, `start`, `end`), with `None` for rows not shown.

## Settings

`curve.settings` is `IsoclineCurveSettings`.  `expand()` / `collapse()`
toggle its group; `values()` reads all currently visible fields.

| Field | Object / method | Observed behaviour |
| --- | --- | --- |
| `Associative` | `associative_checked()`, `set_associative(bool)` | checked by default |
| `Optimize Curve` | `optimize_curve_checked()`, `set_optimize_curve(bool)` | off by default; checking it reveals `Distance Threshold` (default `0.25`) |
| `Distance Threshold` | `distance_threshold_value()`, `set_distance_threshold(value)` | helper automatically enables Optimize Curve so the field exists |
| `Advanced Curve Fit` | `advanced_curve_fit_checked()`, `set_advanced_curve_fit(bool)` | off by default; reveals `Method` and its fields |
| `Method` | `method_mode()`, `set_method(name)` | `Degree and Segments`, `Degree and Tolerance`, `Auto Fit` |
| `Degree` / `Segments` | `degree_value()` / `set_degree()`; `segments_value()` / `set_segments()` | defaults 7 / 1 in Degree and Segments; `Degree and Tolerance` keeps Degree only |
| `Minimum Degree` / `Maximum Degree` / `Maximum Segments` | `minimum_degree_value()` / `set_minimum_degree()`; `maximum_degree_value()` / `set_maximum_degree()`; `maximum_segments_value()` / `set_maximum_segments()` | Auto Fit defaults 5 / 7 / 1; setting 4 / 8 / 2 was accepted |
| `Join Curves` | `join_curves_mode()`, `set_join_curves(mode)` | choices `No` / `General` |
| `Distance Tolerance` | `distance_tolerance_value()`, `set_distance_tolerance(value)` | default `0.010 mm`; decimal `0.05` displays `0.05 mm` |

Validation: entering non-numeric text (for example `abc`) into Distance
Tolerance leaves the text visible, shows the inline status
`Distance Tolerance: Incorrect entry ('abc')`, and disables OK / Apply until
a valid number is entered.  NX does not open a separate modal for this field.

## Footer and title bar

`curve.footer` is an `IsoclineFooter` (`TrimFooter`):

- `preview_enabled()` / `toggle_preview()` — Preview check box (on by
  default); turning it off hides the viewport curve.
- `show_result()` — display the result preview.
- `apply()` — creates the `Isocline Curve (n)` feature and keeps the dialog
  open.
- `ok()` — creates the feature and closes the dialog.
- `cancel()` — closes without creating; an already applied feature remains.
- Ctrl+Z on the main window undoes the created feature in one step.

`curve.dialog_options` is `IsoclineDialogOptions` (`TrimDialogOptions`):

- `open_menu()` returns the gear rows `Isocline Curve (Less)`,
  `Isocline Curve (More)`, `Save Favorite` (disabled without a favorite),
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help` (F1).
- `set_style("Less" | "More")` toggles the compact dialog layout (`Less`
  hides the Face group's contents).
- `save_favorite_as()` returns an `IsoclineFavoriteDialog` with `cancel()`.
- `collapse()` / `expand()` collapse the command to its title bar and
  restore it (double-click the title bar to expand).
- `reset()` restores defaults; `help()` requests NX Help.

## Complete fixture and observed screenshots

The study part (`isocline_curve_manual.prt`) contains `Sphere (1)` and one
`Isocline Curve (2)` feature.  The manual package includes 48 NX screenshots:
entry, default dialog, Face active/rule menu/selected/deselected, vector
quick palette and Vector dialog/menu/ZC result, Single 45 degrees, Multiple
default and 30 / -45 / 45, all Settings states and Advanced methods, input
validation, Preview, Show Result, Apply/OK/Cancel/Undo, gear menu,
Save Favorite As, collapse/expand, Less style, Reset and Help.
