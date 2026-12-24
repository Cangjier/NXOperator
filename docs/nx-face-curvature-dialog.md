# NX 2606 Face Curvature Analysis dialog

`op.open_face_curvature()` returns a `FaceCurvatureDialog` (window title
**Face Curvature Analysis**) for the Analysis tab command. The command is also
found by Ctrl+Space search as **Face Curvature Analysis**.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
fc = op.open_face_curvature()
fc.target.select_at(950, 500)          # pick the target face in the viewport
fc.type.set("Gaussian")
fc.display.set_mode("Both")
fc.display.show_zero_contour.set_checked(True)
fc.display.range.set(100)
fc.display.center.set(50)
fc.settings.expand()
fc.settings.resolution.set("Fine")
fc.footer.apply()
```

Every call uses real UI input (OCR, pointer, keyboard); no NX SDK is used.
The dialog is a 322 px docked window at the right edge of the 1832x1026
screen.

## Dialog objects

| Object | Control |
| --- | --- |
| `type` | Top dropdown: `Gaussian`, `Absolute`, `Minimum`, `Maximum`, `Mean`, `Normal`, `Sectional`, `U`, `V`. |
| `target` | `Select Face (n)` row: `activate()`, `select_at(x, y)`, `count()`, `exists()`. |
| `hud` | Viewport selection HUD: `current()`, `open_filter_menu()`, `set_filter(name)`, `open_options()`. Face rules: `Single Face`, `Tangent Faces`, `Adjacent Faces`, `Face and Adjacent Faces`, `Feature Faces`, `Body Faces`. |
| `hud.open_options()` | `Options` window: `texts()`, `chain_between()`, `toggle_chain_between()`, `tangent_angle()`, `set_tangent_angle(value)`, `close()`. |
| `normals` | `Normals` group: `expand()`, `collapse()`, `reverse_all()`, `select_to_reverse(x, y)`. |
| `normal` | `Normal Curvature` group (type `Normal`): `available()`, `mode()` (`Vector` / `Orientation`), `set_mode(name)`, `vector_row`, `orientation_row`. |
| `normal.vector_row` | Required `Specify Vector` row: `specified()`, `open_vector_menu()`, `choose_axis(axis)`, `choose_method(method)`, `infer()`, `clear()`, `open_vector_dialog()`. Axes: `XC`, `YC`, `ZC`, `-XC`, `-YC`, `-ZC`. Methods: `inferred`, `two_points`, `at_angle_to_xc`, `curve_axis`, `on_curve`, `face_normal`. |
| `normal.orientation_row` | `Specify Orientation` row: `activate()`, `open_palette()`. |
| `sectional` | `Sectional Curvature Plane` group (type `Sectional`): `available()`, `mode()` (`Plane` / `Orientation`), `set_mode(name)`, `open_plane_palette()`, `orientation_row`. |
| `display` | `Display` group: `mode()`, `set_mode(name)`, `show_zero_contour` (`TrimCheck`), `number_of_contour` / `contour_shift` (`TrimValue`), `scaling` (`Linear` / `Log` / `Area`), `range`, `center`. |
| `settings` | `Settings` group: `available()`, `expanded()`, `expand()`, `collapse()`, `contour_refinement` (`TrimValue`), `resolution` (`Coarse`, `Standard`, `Fine`, `Extra Fine`, `Super Fine`, `Ultra Fine`, `User Defined`). |
| `footer` | `OK`, `Apply`, `Cancel`. |
| `dialog_options` | Gear menu: `Analysis (Less)`, `Analysis (More)`, `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`, plus title-bar Help and Close. |

## Type-specific groups

`Normal` adds **Normal Curvature** (Vector / Orientation). In `Vector` mode the
`Specify Vector` row is required: OK / Apply stay disabled until a vector is
specified, and clicking the row without a vector raises the NX alerts window
**"Normal vector must be specified."** The row carries four icon buttons:
clear, `...` (full **Vector** dialog), infer (lightning) and the vector method
palette. `Orientation` mode shows `Specify Orientation` with a green check and
a coordinate-system picker icon.

`Sectional` adds **Sectional Curvature Plane** with `Plane` and `Orientation`
radios. `Plane` shows a required `Specify Plane` row (with the plane picker);
`Orientation` shows `Specify Orientation`.

`Absolute` hides **Show Zero Contour** (the value is never negative). The
contour fields (`Number of Contour`, `Contour Shift %`) appear while
`Contours` or `Both` is the display mode.

## Notes

* `Apply` updates the curvature display and keeps the dialog open; `OK` commits
  and closes the dialog; `Cancel` closes without keeping the analysis.
* The curvature color plot and contour lines are drawn by NX in the viewport;
  the color legend appears to the right of the viewport.
* `FaceCurvatureDialog` is exported from `nxoperator` together with its group
  classes and the type/rule/scaling/resolution/gear constants.
