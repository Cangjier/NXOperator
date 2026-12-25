# NX 2606 Datum Plane dialog objects

`op.open_datum_plane()` returns a `DatumPlaneDialog` wrapping the NX 2606
**Datum Plane** command (Home > Construction > Datum Plane, or the Ctrl+Space
command search). Every operation is real UI input through `NXOperator`; no
NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
plane = op.open_datum_plane()
plane.type.set("At Distance")                 # one of the 15 types
plane.rows.planar.select_at(746, 380)         # Select Planar Object
plane.offset.set_distance(25)                 # Distance row
plane.offset.number_of_planes.set(2)          # Number of Planes
plane.plane_orientation.reverse_direction.click()
plane.settings.set_associative(True)
plane.footer.apply()

plane.type.set("By Coefficients")
plane.coefficients.set(0, 0, 1, 60)           # aX + bY + cZ = d
plane.footer.ok()
```

The dialog is a 322 px wide docked window titled `Datum Plane` at the right
edge of an 1832x1026 screen. `refresh()`, `exists()`, `lines()`, `text()`,
`find()`, `capture()` and `focus()` work like the other dialog objects.
`open()` first tries Home > Construction > Datum Plane; it then falls back to
Ctrl+Space search.

## Type

`plane.type` is the top dropdown (`value()`, `set(name)` / `set_type`,
`set_mode`, `choose`, `open_menu()`). The 15 types, in menu order:

`Inferred`, `At Distance`, `At Angle`, `Bisector`, `Curves and Points`,
`Two Lines`, `Tangent`, `Through Object`, `Point and Direction`, `On Curve`,
`YC-ZC Plane`, `XC-ZC Plane`, `XC-YC Plane`, `View Plane`, `By Coefficients`

The menu also has `Show Shortcuts` / `Hide Shortcuts`. `show_shortcuts()`,
`hide_shortcuts()`, `toggle_shortcuts()` and `shortcuts_shown()` switch
between the Type dropdown and the shortcut icon row.

Every Type has its own rows under **Objects to Define Plane**.  The rows are
exposed on `plane.rows`:

| Attribute | Row label | Used by |
| --- | --- | --- |
| `rows.object` | `Select Object` | Inferred, Through Object, Tangent (Tangent subtype), Curves and Points (Curves and Points subtype) |
| `rows.planar` / `rows.planar2` | `Select Planar Object` | At Distance, At Angle, Bisector (2 rows), Point and Plane/Face, Angle to Plane |
| `rows.linear` / `rows.linear2` | `Select Linear Object` | At Angle (Through Axis), Two Lines (2 rows), Through Line |
| `rows.curve` | `Select Curve` | On Curve |
| `rows.face` / `rows.face2` | `Select Face` | Tangent subtypes One Face / Two Faces / Through Point / Angle to Plane |
| `rows.tangent_face` | `Select Tangent Face` | Tangent / Through Line |
| `rows.curve_object` | `Select Curve Object` | Curves and Points / Point and Curve/Axis |

All row objects are `DatumPlaneSelection` (from `TrimSelection`):
`activate()`, `select_at(x, y)`, `count()`, `clear()`. They retry after
expanding their collapsed section (`Reference Geometry`, `Planar Reference`,
`First Plane` ...). A section keeps its expanded state across Type changes,
which is why this retry matters.

## Subtype

`plane.subtype` is the `Subtype` dropdown; its values depend on the Type:

- `Curves and Points`: `Curves and Points`, `One Point`, `Two Points`,
  `Three Points`, `Point and Curve/Axis`, `Point and Plane/Face`
- `Tangent`: `Tangent`, `One Face`, `Through Point`, `Through Line`,
  `Two Faces`, `Angle to Plane`

The rows change with the subtype. `Three Points` shows three `Specify Point`
rows (`plane.point`, `plane.point2`, `plane.point3`, also `plane.points`), each
with a Point dialog and a viewport picker (`select_at(x, y)`). `Two Points`
shows two. `One Point` shows one. `Point and Curve/Axis` shows `Specify Point`
plus `Select Curve Object`; `Point and Plane/Face` shows `Specify Point` plus
`Select Planar Object`. `Tangent` subtype keeps `Select Object`. `One Face` /
`Through Point` / `Angle to Plane` use `Select Face`; `Through Line` uses
`Select Tangent Face` plus `Select Linear Object`; `Two Faces` uses two
`Select Face` rows.

## Per-type fields

- **At Distance** - `offset.distance` (`Distance`) and
  `offset.number_of_planes` (`Number of Planes`).
- **At Angle** - `rows.linear` is the Through Axis;
  `angle_option` = `Value` / `Perpendicular` / `Parallel`; `angle` is the
  Angle value (default 90 deg).
- **Point and Direction** - `point` is the `Specify Point` row (`point_dialog()`
  returns the NX Point dialog; `set(x, y, z)`); `vector` is the
  `Specify Vector` row (`open_dialog()` returns the NX Vector dialog with all
  its types, e.g. `set_type("ZC-axis")`).
- **On Curve** - `on_curve.location` = `Arc Length` / `% Arc Length` /
  `Through Point`; `on_curve.arc_length` is the Arc Length value;
  `on_curve.direction` = `Normal to Path`, `Tangent to Path`,
  `Binormal to Path`, `Relative to Object`, `Normal to Vector`,
  `Parallel to Vector`, `Through Axis`; `on_curve.reverse_direction`.
- **YC-ZC / XC-ZC / XC-YC and By Coefficients** - `reference` has the
  `WCS` / `Absolute` radios with `set(name)` and `selected()`; the latter reads
  the teal radio dot. `exists()` tells whether the radios are shown.
- **By Coefficients** - `coefficients.a`, `.b`, `.c`, `.d` (aX+bY+cZ=d) and
  `coefficients.set(a, b, c, d)`.

## Groups

- **Plane Orientation** - `plane_orientation.expand()` / `.collapse()` /
  `.expanded()`; `plane_orientation.reverse_direction` is the Reverse
  Direction button (`click()`).
- **Offset** - `offset.expand()` / `.collapse()` / `.expanded()`. For the
  types with an optional offset (`Inferred`, `At Angle`, `Bisector`,
  `Curves and Points`, `Two Lines`, `Tangent`, `Point and Direction`,
  `On Curve`) the section has an `Offset` checkbox
  (`offset.has_checkbox()`, `offset.checkbox`, `offset.enabled()`,
  `offset.set_enabled(bool)`). At Distance / the CSYS-plane types have a
  Distance directly. `offset.set_distance(value)` and
  `offset.set_planes(count)` turn the checkbox on when needed.
- **Settings** - `settings.expand()` / `.collapse()` / `.expanded()`;
  `settings.associative` is the Associative checkbox
  (`checked()`, `set_checked(bool)`, `set_associative(bool)`,
  `associative_checked()`). NX shows the alert `A fixed plane will be
  created.` when Associative is off.

`plane.distance` and `plane.number_of_planes` are aliases of
`plane.offset.distance` / `.number_of_planes`.

## Footer and title bar

- `footer.ok()`, `footer.apply()`, `footer.cancel()`; the dialog's own
  `ok()` / `apply()` / `cancel()` forward to the footer.
- `dialog_options` (alias `options`) is the title-bar gear menu:
  `open_menu()`, `toggle_collapsed_groups()`, `save_favorite()`,
  `save_favorite_as()`, `collapse()`, `expand()`, `collapsed()`, `reset()`,
  `help()`, plus `close_titlebar()`.

## Notes from the NX 2606 UI

- The check / radio marker is drawn in dark teal (`rgb(0,121,147)`); the
  checked box has a light teal fill whose empty interior is also teal. The
  checkbox reader scans only the upper interior so the bottom border and the
  fill never count as a check mark.
- The dialog's checkbox sits ~11 px left of the label (not the 14 px of some
  other dialogs); clicking the box border is a miss.
- Numeric fields are cleared with Home + Shift+End, not with the Delete key:
  if the click misses the field, Delete invokes NX's Delete command.
- `Point and Direction` hides the Datum Plane dialog while its modal Point /
  Vector dialogs are open; the caller should close those dialogs before
  reading the parent again.
