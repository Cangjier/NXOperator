# NX 2606 Datum CSYS dialog objects

`op.open_datum_csys()` returns a `DatumCsysDialog` for the NX 2606
**Datum CSYS** command (Home > Datum > Datum CSYS, or Command Search). The
dialog is a 322 px wide docked window whose Type dropdown has fifteen types
plus a Show/Hide Shortcuts toggle. Every control is wrapped as an object and
driven through real UI input (OCR + pointer + keyboard); the wrapper never
uses the NX SDK.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
csys = op.open_datum_csys()
csys.type.set("Origin, X-point, Y-point")
csys.rows.points.origin.set(0, 0, 0)      # Point dialog
csys.rows.points.x_point.set(40, 0, 0)
csys.rows.points.y_point.set(0, 30, 0)
csys.settings.expand()
csys.settings.scale_factor.set(2)
csys.footer.apply()                       # applies and keeps the dialog open
csys.footer.ok()                          # applies and closes
```

## Objects

| Object | Methods |
| --- | --- |
| `csys.type` | `value()`, `set(name)`, `open_menu()`, `show_shortcuts()`, `hide_shortcuts()`, `toggle_shortcuts()`, `shortcuts_shown()` |
| `csys.reference` | `value()`, `set("WCS" / "Absolute - Displayed Part" / "Selected CSYS")`, `open_menu()`, `exists()` |
| `csys.settings` | `expand()`, `collapse()`, `expanded()`, `associative_available()`, `associative` (`TrimCheck`), `scale_factor` (`TrimValue`) |
| `csys.manipulator` | `row()`, `exists()`, `activate()`, `point_dialog()`, `set_origin(x, y, z)`, `toggle_manipulator()`, `viewport_xyz()`, `set_viewport_xyz(x, y, z)` |
| `csys.rows.inferred` | `Select Object (n)` row of type Inferred |
| `csys.rows.object` | `Select Object (n)` row of type CSYS of Object |
| `csys.rows.reference_csys` | `Select Reference CSYS (n)` row when Reference = Selected CSYS |
| `csys.rows.points` | `origin`, `x_point`, `y_point` (Origin, X-point, Y-point) |
| `csys.rows.x_y_origin` | `origin`, `first` (X-axis), `second` (Y-axis) |
| `csys.rows.z_x_origin` | `origin`, `first` (Z-axis), `second` (X-axis) |
| `csys.rows.z_y_origin` | `origin`, `first` (Z-axis), `second` (Y-axis) |
| `csys.rows.plane_x` | `plane`, `axis`, `origin` (Plane, X-axis, Point) |
| `csys.rows.plane_y` | `plane`, `axis`, `origin` (Plane, Y-axis, Point) |
| `csys.rows.three_planes` | `x`, `y`, `z` (Plane for X/Y/Z-direction) |
| `csys.rows.pqr` | `p`, `q`, `r` point rows, `q_axis` / `set_q_axis()`, `r_plane` / `set_r_plane()` |
| `csys.rows.euler` | `reference`, `origin`, `sequence` (`DatumCsysChoice`), `first_rotation`, `second_rotation`, `third_rotation` |
| `csys.rows.offset` | `reference`, `order` (Translate First / Rotate First), `offset` (Cartesian / At Selected Point), `x`, `y`, `z`, `angle_x`, `angle_y`, `angle_z`, `point` |
| `csys.footer` | `ok()`, `apply()`, `cancel()` |
| `csys.dialog_options` | `reset()`, `help()`, `close()` |

Every point / vector / plane row supports `row()`, `exists()`, `count()`,
`activate()`, `select_at(x, y)`, `point_dialog()` / `vector_dialog()` /
`plane_dialog()`, `reverse_direction()`, `open_quick_menu()` and
`choose_quick_method(name)`. Point rows add `set(x, y, z)`; vector and plane
rows open the standard Vector / Plane windows.

## Observed NX 2606 controls

* **Type** (15, in menu order): `Dynamic`, `Inferred`,
  `Origin, X-point, Y-point`, `X-axis, Y-axis, Origin`,
  `Z-axis, X-axis, Origin`, `Z-axis, Y-axis, Origin`, `CSYS of Object`,
  `Plane, X-axis, Point`, `Plane, Y-axis, Point`, `Three Planes`,
  `Absolute CSYS`, `CSYS of Current View`, `Offset CSYS`, `PQR`,
  `Euler/Tait-Bryan Angles`. The menu ends with `Show Shortcuts` (it becomes
  `Hide Shortcuts` while the shortcut icons are shown).
* **Reference** (Dynamic / Offset / Euler): `WCS`,
  `Absolute - Displayed Part`, `Selected CSYS`. Selecting `Selected CSYS`
  adds `Select Reference CSYS (n)`, hides the Manipulator group and enables
  **Associative**.
* **Dynamic**: `Manipulator` group with `Specify Orientation`, its Point
  Dialog (`...`) and the Manipulator button; the viewport manipulator shows
  the origin handle (direct-entry X/Y/Z popup), axis arrows and rotation
  arcs. **Settings**: `Associative` (disabled for WCS) and `Scale Factor`.
* **Point / Vector / Plane rows**: the `...` button opens the NX Point,
  Vector or Plane dialog; the lightning button is the infer toggle; the last
  arrow opens the icon-only method palette; vector and plane rows also have
  `Reverse Direction`.
* **Point rows**: `Specify Point`, `Specify Origin Point`,
  `Specify Axis Point`, `Specify Plane Point`.
* **Vector rows**: `Specify Vector`. **Plane rows**: `Specify Plane`.
* **Offset CSYS**: `Reference`, `Translate First` / `Rotate First`,
  Translation `Offset` = `Cartesian` / `At Selected Point` (the latter adds a
  `Specify Point` row and hides X/Y/Z), X/Y/Z in `mm`, Rotation Angle X/Y/Z
  in degrees.
* **PQR**: P-point (Specify Origin Point); Q-point with `X-axis` / `Y-axis` /
  `Z-axis` radios and Specify Axis Point; R-point with two plane radios and
  Specify Plane Point. The plane choices depend on the Q axis: X → `X-Y
  plane` / `X-Z plane`, Y → `X-Y plane` / `Y-Z plane`, Z → `X-Z plane` /
  `Y-Z plane` (`DATUM_CSYS_PQR_PLANES_BY_AXIS`;
  `csys.rows.pqr.r_plane_options()` returns the current pair).
* **Euler/Tait-Bryan**: Reference, Origin (Specify Origin Point), Sequence
  (`Z-X-Z (Euler)` … `Y-X-Z (Tait-Bryan)`, 12 orders), First / Second / Third
  Rotation.
* **Settings**: `Associative` and `Scale Factor` (default `1.2500`).
* **Footer**: `< OK >` / OK, `Apply`, `Cancel`. Apply keeps the dialog open
  with the selections in place; Cancel closes it.
* **Title bar**: Reset (circular arrows), Help (`?`), Close (`X`). There is
  no gear menu on this dialog.

## Notes

* `invoke_search_command("Datum CSYS")` is the most stable entry; the Datum
  ribbon group is a split button whose arrow moves with the last-used datum
  command. `open_datum_csys()` tries Command Search first.
* The Datum dropdown menu is itself a window titled `Datum CSYS`. The dialog
  lookup therefore requires the 322 px wide `NX_SURFACE_WND_DIALOG` window.
* The Point / Vector / Plane windows are modal: the Datum CSYS window is
  hidden while they are open. Do not OCR or refresh the parent until the
  child closes.
* `Specify Point` rows show a green check after a point is chosen and a red
  cross before; the `(n)` counter is only printed for Select rows.
* The direct-entry X/Y/Z popup appears after clicking the origin handle in the
  viewport. `set_viewport_xyz()` types X and uses Tab for Y and Z; it requires
  the popup to be visible.
* Reset restores the manipulator/selection state; it does not undo Datum
  CSYS features already applied.
* `Absolute CSYS` and `CSYS of Current View` show no coordinate fields;
  `Absolute CSYS` uses the absolute WCS triad, `CSYS of Current View` uses
  the current view orientation.
