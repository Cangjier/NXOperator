# Datum Axis dialog objects (NX 2606)

`op.open_datum_axis()` returns a `DatumAxisDialog` for the NX 2606
**Home > Construction > Datum > Datum Axis** command (also found by
`Ctrl+Space` `Datum Axis`).  Every method is real UI input (OCR + pointer +
keyboard); no NX SDK is used.  Validated on Designcenter / NX 2606 at
1832x1026 with a 100x60x30 block and a Ø40x50 cylinder.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
axis = op.open_datum_axis()
axis.type.set("Point and Direction")
axis.point.set(50, 30, 30)                # Point dialog, WCS XC/YC/ZC
vector = axis.vector.open_dialog()
vector.set_type("ZC-axis")
vector.ok()
axis.footer.apply()                       # Datum Axis (n) + rows cleared
axis.footer.ok()                          # one more, then closes
axis.footer.cancel()
```

| Object | Methods |
| --- | --- |
| `axis` | `open()`, `refresh()`, `exists()`, `lines()`, `read_lines()`, `text()`, `find()`, `capture(path)`, `ok()`, `apply()`, `cancel()` |
| `axis.type` | `value()`, `mode()`, `open_menu()`, `set(name)`, `set_type(name)`, `shortcuts_shown()`, `show_shortcuts()`, `hide_shortcuts()`; menu has `choose_type(name, op=op)` |
| `axis.object` / `axis.object2` | the first / second `Select Object (n)` row: `row()`, `exists()`, `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `axis.curve` | the On Curve Vector `Select Curve (n)` row (same selection methods) |
| `axis.point` / `axis.from_point` / `axis.to_point` | `Specify Point` / `Specify From Point` / `Specify To Point`: `line()`, `activate()`, `point_dialog()`, `set(x, y, z)`, `open_quick_menu()` |
| `axis.vector` | `Specify Vector`: `row()`, `exists()`, `open_dialog()` (NX Vector dialog), `open_quick_menu()`, `choose_quick_method(name)` |
| `axis.direction` | Direction Orientation (`Parallel to Vector` / `Perpendicular to Vector`): `value()`, `open_menu()`, `set_mode(name)` / `set(name)` |
| `axis.on_curve` | `location` (`Arc Length`, `% Arc Length`, `Through Point`; `value()`, `open_menu()`, `set_mode(name)`), `arc_length` (`value()`, `set(mm)`), `orientation` (`Tangent`, `Normal`, `Bi-normal`, `Perpendicular to Object`, `Parallel to Object`) |
| `axis.axis_orientation` | `expanded()`, `expand()`, `collapse()`, `reverse` (`TrimCheck`: `checked()`, `toggle()`, `set_checked(bool)`) |
| `axis.settings` | `expanded()`, `expand()`, `collapse()`, `associative` (`TrimCheck`), `associative_checked()`, `set_associative(bool)` |
| `axis.footer` | `ok()`, `apply()`, `cancel()` |
| `axis.dialog_options` | `reset()`, `help()`, `close()` |

Observed controls:

* **Type** - Inferred, Intersection, Curve/Face Axis, On Curve Vector,
  XC-axis, YC-axis, ZC-axis, Point and Direction, Two Points and
  `Show Shortcuts`.  With shortcuts shown the Type row is replaced by
  XC / YC / ZC shortcut buttons and a dropdown arrow; `Hide Shortcuts`
  restores the Type row.
* **Inferred** - `Objects to Define Axis` / `Select Object (n)`; a planar
  face, cylindrical face or a curve/edge can be picked.  When a curve is
  picked the dialog also exposes `Location on Curve` (Location, Arc Length
  value, Orientation on Curve).
* **Intersection** - `Objects to Intersect` with two `Select Object (n)`
  rows (two planar faces or datum planes).
* **Curve/Face Axis** - `Curve or Face` / `Select Object (n)` (a curve, edge,
  cylindrical face etc.).
* **On Curve Vector** - `Curve` / `Select Curve (n)`; `Location` (Arc
  Length, % Arc Length, Through Point, Show Shortcuts) with its value in mm;
  `Orientation` (Tangent, Normal, Bi-normal, Perpendicular to Object,
  Parallel to Object).  A viewport HUD with the curve rule (`Single Curve`
  ...) appears while the picker is active.
* **Point and Direction** - `Through Point` / `Specify Point`; `Direction`
  / `Orientation` (Parallel to Vector, Perpendicular to Vector) / `Specify
  Vector`.  The Point row has its `...` Point dialog and icon quick palette;
  the Vector row has a Reverse button, the `...` NX Vector dialog and the
  icon quick palette.  The Vector dialog has sixteen types + Show Shortcuts.
* **Two Points** - `Through Points` / `Specify From Point` / `Specify To
  Point`.
* **XC-axis / YC-axis / ZC-axis** - no geometry row; only the common groups.
* **Axis Orientation** - `Reverse Direction` (greyed for
  automatic/inferred orientations).
* **Settings** - `Associative`.
* **Title bar / footer** - command glyph, Reset, Help, Close; OK, Apply,
  Cancel.  Apply creates a `Datum Axis (n)` feature, clears the picks and
  keeps the dialog open; OK creates and closes; Cancel creates nothing.
