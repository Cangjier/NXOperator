# NX 2606 Cone dialog objects

`op.open_cone()` returns a `ConeDialog` wrapping the NX 2606 **Cone** command
(Home → Base → More → Cone, or `Ctrl+Space` search `Cone`).  Every operation
is real UI input through `NXOperator`; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
cone = op.open_cone()                       # opens the command if needed
cone.type.set("Diameters and Height")
cone.axis.vector.choose_quick_method("zc")  # quick palette
cone.axis.point.set(0, 0, 0)                # Point dialog, WCS coordinates
cone.dimensions.base_diameter.set(60)
cone.dimensions.top_diameter.set(20)
cone.dimensions.height.set(50)
cone.boolean.set_mode("None")
cone.settings.set_associative(True)
cone.footer.apply()                         # keeps the dialog open
cone.footer.cancel()                        # or footer.ok()
```

## Type

`cone.type` is a `ConeType` (dropdown).  The five observed types are:

- `Diameters and Height`
- `Diameters and Half Angle`
- `Base Diameter, Height and Half Angle`
- `Top Diameter, Height and Half Angle`
- `Two Coaxial Arcs`

The dropdown is also the `Show Shortcuts` toggle.  `cone.type.open_menu()`
returns the popup rows; `cone.type.set_type(name)` (alias `set`, `set_mode`)
selects one; `cone.type.show_shortcuts()` replaces the dropdown with the five
shortcut icons.  After `Two Coaxial Arcs`, the `axis`, `dimensions` and
`settings` rows are not present.

## Axis

`cone.axis.vector` is a `ConeVector` row:

- `open_quick_menu()` — open the icon-only quick palette.
- `choose_quick_method(method)` — pick `inferred`, `two_points`,
  `curve_axis`, `on_curve`, `face_normal`, `xc` / `yc` / `zc`, the `-XC` /
  `-YC` / `-ZC` variants, `view_direction` or `shortcuts`.
- `open_dialog()` — click `...` and return a `CylinderVectorDialog` with the
  standard Vector dialog; its `set_type(name)` covers the 16 observed Vector
  types (`Fixed`, `Inferred Vector`, `Two Points`, `At Angle to XC`,
  `Curve/Axis Vector`, `On Curve Vector`, `Face/Plane Normal`, `XC-axis`,
  `YC-axis`, `ZC-axis`, `-XC-axis`, `-YC-axis`, `-ZC-axis`, `View Direction`,
  `By Coefficients`, `By Expression`).

`cone.axis.point` is a `ConePointRow`:

- `open_quick_menu()` / `choose_quick_method(method)` — point quick palette.
- `point_dialog()` — open the standard **Point** dialog.
- `set(x, y, z)` — WCS coordinates through the Point dialog.

`ConePointRow` and `ConeVector` use the same dialogs as Cylinder and the
underlying 15 Point methods / 16 Vector types are exposed through the returned
dialog objects.

## Dimensions

`cone.dimensions` exposes four rows, depending on Type:

- `base_diameter` — `Base Diameter`
- `top_diameter` — `Top Diameter`
- `height` — `Height`
- `half_angle` — `Half Angle`

Each has `.value()` / `.set(value)`.  `cone.dimensions.values()` returns a
dictionary with `None` for rows that are hidden in the current Type.

## Two Coaxial Arcs

`cone.arcs` (alias `cone.arc`) is a `ConeArcs` group with:

- `base` (alias `base_arc`) — first `Select Arc (n)` row (`Base Arc`)
- `top` (alias `top_arc`) — second `Select Arc (n)` row (`Top Arc`)

Each is a `ConeArc` (`TrimSelection`) exposing `count()`, `select_at(x, y)`
and `clear()`.  Both rows share the OCR label `Select Arc (n)`, so the
occurrence distinguishes them.

The type has no Axis / Dimensions / Settings; it offers `Boolean`,
`Show Result` and the footer buttons.

## Boolean

`cone.boolean` is a `ConeBoolean`:

- `mode()` / `set_mode(mode)` — `None`, `Unite`, `Subtract`, `Intersect`.
- `select_body_at(x, y)` — pick a target body in the viewport.
- `body_count()` / `clear_body()`.

The `Select Body` picker must be activated through the body icon at the far
right of its row on the Cone dialog; clicking the label in the middle leaves
the Vector picker active.  `ConeSelection.activate()` does that icon click for
you.  Selecting the target **before** filling the origin/dimension fields is
the reliable order on this build; the target stays selected while the fields
are filled.

## Settings

`cone.settings` exposes `Associative Axis` and `Show Result`:

- `expand()` / `collapse()`
- `associative_checked()` / `set_associative(True|False)`

## Footer and title bar

`cone.footer` (inherited from the Block footer) exposes `show_result()`, `ok()`,
`apply()`, `cancel()`.

`cone.dialog_options` opens the gear menu and exposes `style()` /
`set_style("Less" | "More")`, `collapse()` / `expand()`, `reset()`,
`save_favorite_as()` and the Help/Close icons.  Observed gear rows:

- `Cone (Less)`
- `Cone (More)`
- `Save Favorite`
- `Save Favorite As...`
- `Collapse Dialog`
- `Reset`
- `Help (F1)`

`cone.window` is the docked dialog `Window`; `exists()`, `refresh()` and
`capture(path)` are available.

## Tests

`tests/test_cone.py` locks the observed names and the two-arc/target-icon
behavior.  The manual screenshots and the result part are in the NX Cone
manual package (tag `nx`, `nx-cone-manual.zip`).
