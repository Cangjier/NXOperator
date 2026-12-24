# NX 2606 Cylinder dialog objects

`op.open_cylinder()` returns a `CylinderDialog` for the NX 2606 **Cylinder**
command (Home > Base > More > Cylinder, or Ctrl+Space command search
`Cylinder`). Every control is a real UI action: OCR finds the label, the
pointer clicks it and the keyboard types values. No NX SDK is used.

```python
from nxoperator import NXOperator, windows

op = NXOperator("Designcenter")
cyl = op.open_cylinder()
cyl.type.set_type("Axis, Diameter, and Height")
cyl.axis.vector.choose_quick_method("zc")   # icon-only quick palette
cyl.axis.point.set(0, 0, 0)                 # opens the Point dialog
cyl.dimensions.diameter.set(40)
cyl.dimensions.height.set(50)
cyl.settings.expand()
cyl.settings.set_associative(True)
cyl.boolean.set_mode("Unite")
cyl.boolean.select_body_at(900, 500)
cyl.footer.apply()
```

The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen, titled `Cylinder`. Its height changes with the mode and with the
expanded groups (459 px axis mode, 397 px arc mode, 495 px with Settings
expanded).

## Objects

| Object | Methods |
| --- | --- |
| `cyl.type` | `value()`, `set_type(name)`, `open_menu()`, `show_shortcuts()` |
| `cyl.axis` | `expand()`, `exists()`, `vector`, `point` |
| `cyl.axis.vector` | `row()`, `exists()`, `open_dialog()`, `open_quick_menu()`, `choose_quick_method(name)` |
| `cyl.axis.point` | `line()`, `activate()`, `point_dialog()`, `set(x, y, z)`, `open_quick_menu()`, `choose_quick_method(name)` |
| `cyl.dimensions` | `diameter` / `height` (`TrimValue`: `set(v)`, `value()`), `values()` |
| `cyl.arc` | `row()` (`Select Arc (n)`), `count()`, `select_at(x, y)`, `clear()`, `reverse()`, `reverse_direction` |
| `cyl.boolean` | `mode()`, `set_mode(name)`, `body` (`Select Body (n)` row), `select_body_at(x, y)`, `body_count()`, `clear_body()` |
| `cyl.settings` | `expand()`, `collapse()`, `associative` (`CylinderCheck`), `show_result`, `associative_checked()`, `set_associative(bool)` |
| `cyl.footer` | `ok()`, `apply()`, `cancel()`, `show_result()` |
| `cyl.dialog_options` | `open_menu()`, `set_style("Less" / "More")`, `style()`, `save_favorite()`, `save_favorite_as()`, `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |

`cyl.axis.vector.open_dialog()` returns a `CylinderVectorDialog` for the
separate **Vector** window:

* `.type()` - the current Type (`Fixed`, `Inferred Vector`, ...);
* `.set_type(name)` / `.choose_type(name)` - choose a Type from the dropdown;
* `.open_type_menu()` - returns the popup (`RevolveMenu`);
* `.set_coefficients(x, y, z)`, `.set_expression(text)`, `.reverse()`;
* `.ok()` / `.cancel()`.

`cyl.axis.point.point_dialog()` returns the shared `BlockPointDialog`:

* `.type` - a `BlockPointType` with `value()`, `open_menu()`, `set_type(name)`;
* `.set(x, y, z)` - switches to **Cursor Location**, types XC/YC/ZC and presses
  OK (through `NXOperator.set_wcs_point`);
* `.value()` - reads the XC/YC/ZC rows;
* `.ok()` / `.cancel()`.

## Observed NX 2606 option lists

* Types: `Axis, Diameter, and Height`, `Arc and Height` (plus `Show Shortcuts`
  in the same dropdown).
* Axis mode groups: **Axis** (`Specify Vector` and `Specify Point`), **Dimensions**
  (`Diameter`, `Height`), **Boolean**, **Settings** (`Associative Axis`,
  `Show Result`).
* Arc mode groups: **Arc** (`Select Arc (n)`, `Reverse Direction`), **Dimension**
  (`Height`), **Boolean**. There is no Axis, Diameter or Settings group in this
  mode.
* Boolean: `None`, `Unite`, `Subtract`, `Intersect` (a `Select Body (n)` row
  appears for the last three).
* Vector Type menu (16): `Fixed`, `Inferred Vector`, `Two Points`,
  `At Angle to XC`, `Curve/Axis Vector`, `On Curve Vector`,
  `Face/Plane Normal`, `XC-axis`, `YC-axis`, `ZC-axis`, `-XC-axis`, `-YC-axis`,
  `-ZC-axis`, `View Direction`, `By Coefficients`, `By Expression`, plus the
  `Show Shortcuts` toggle.
* Vector quick palette (icon-only, 13): Inferred Vector, Two Points,
  Curve/Axis Vector, On Curve Vector, Face/Plane Normal, XC-axis, YC-axis,
  ZC-axis, -XC-axis, -YC-axis, -ZC-axis, View Direction, Show Shortcuts.
* Point methods (15): `Inferred Point`, `Cursor Location`, `Existing Point`,
  `End Point`, `Control Point`, `Intersection Point`,
  `Arc/Ellipse/Sphere Center`, `Angle on Arc/Ellipse`, `Quadrant Point`,
  `Point on Curve/Edge`, `Point on Face`, `Between Two Points`, `Pole`,
  `Spline Defining Point`, `By Expression`.
* Point quick palette (icon-only, 13): Inferred Point, Cursor Location,
  Existing Point, End Point, Control Point, Intersection Point,
  Arc/Ellipse/Sphere Center, Quadrant Point, Point on Curve/Edge, Point on
  Face, Pole, Spline Defining Point, Show Shortcuts.
* Gear menu: `Cylinder (Less)`, `Cylinder (More)`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`. This dialog
  does not show the `Dialog Options` submenu that Block has.
* Footer: `Show Result`, `OK`, `Apply`, `Cancel`. `Apply` keeps the dialog open
  and clears the picks so another cylinder can be created.

## Notes

* `Arc and Height` takes a circular edge / arc from the model. Select the
  `Select Arc (n)` row first, then click the arc edge in the viewport; the
  Height field is the only dimension.
* The Point dialog keeps the last-used method between invocations. `set()`
  therefore always switches to `Cursor Location` before typing coordinates.
* The quick palettes are drawn as icon-only columns, so they are chosen by
  their recorded offsets (see `CYLINDER_VECTOR_QUICK_METHODS` and
  `CYLINDER_POINT_QUICK_METHODS`); OCR cannot read their rows.
* On NX 2606 the Design Feature group contains Block, Cylinder, Cone and
  Sphere; Torus is not in the Modeling Home ribbon and is only offered by the
  separate Implicit Modeling application's Primitives group.
