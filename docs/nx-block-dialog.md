# NX 2606 Block dialog objects

`op.open_block()` returns a `BlockDialog` for the NX 2606 **Block** command
(Home > Base > Block, or Ctrl+Space command search `Block`). Every control is a
real UI action: OCR finds the label, the pointer clicks it and the keyboard
types values. No NX SDK is used.

```python
from nxoperator import NXOperator, windows

op = NXOperator("Designcenter")
blk = op.open_block()
blk.mode.set("Origin and Edge Lengths")
blk.origin.set(0, 0, 0)          # opens the Point dialog, WCS coordinates
blk.dimensions.length.set(100)
blk.dimensions.width.set(60)
blk.dimensions.height.set(20)
blk.settings.expand()
blk.settings.associative.set_checked(True)
blk.boolean.set_mode("Unite")
blk.boolean.select_body_at(950, 570)
blk.footer.apply()
```

## Objects

| Object | Methods |
| --- | --- |
| `blk.mode` | `mode()`, `set_mode(name)`, `open_menu()`, `show_shortcuts()` |
| `blk.origin` | `line()`, `activate()`, `point_dialog()`, `set(x, y, z)` |
| `blk.second_point` | same as `origin`, for the second `Specify Point` row |
| `blk.dimensions` | `length` / `width` / `height` (`TrimValue`: `set(v)`, `value()`), `values()` |
| `blk.boolean` | `mode()`, `set_mode(name)`, `body` (`Select Body (n)` row), `select_body_at(x, y)`, `body_count()`, `clear_body()` |
| `blk.settings` | `expand()`, `collapse()`, `associative` (`TrimCheck`), `show_result`, `associative_checked()`, `set_associative(bool)`, `check_result()` |
| `blk.footer` | `ok()`, `apply()`, `cancel()` |
| `blk.dialog_options` | `open_menu()`, `set_style("Less" / "More")`, `style()`, `save_favorite()`, `save_favorite_as()`, `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |

The Point dialog returned by `blk.origin.point_dialog()` (also from
`blk.second_point`) is a `BlockPointDialog`:

* `.type` - a `BlockPointType` with `value()`, `open_menu()`, `set_type(name)`;
* `.set(x, y, z)` - switches to **Cursor Location**, types XC/YC/ZC and presses
  OK (through `NXOperator.set_wcs_point`);
* `.value()` - reads the XC/YC/ZC rows;
* `.ok()` / `.cancel()`.

## Observed NX 2606 option lists

* Modes: `Origin and Edge Lengths`, `Two Points and Height`,
  `Two Diagonal Points`.
* Boolean: `None`, `Unite`, `Subtract`, `Intersect` (a `Select Body (n)` row
  appears for the last three).
* Point methods (15): `Inferred Point`, `Cursor Location`, `Existing Point`,
  `End Point`, `Control Point`, `Intersection Point`,
  `Arc/Ellipse/Sphere Center`, `Angle on Arc/Ellipse`, `Quadrant Point`,
  `Point on Curve/Edge`, `Point on Face`, `Between Two Points`, `Pole`,
  `Spline Defining Point`, `By Expression`.
* Settings: `Associative Origin` (`Associative Origin and Offset` in the
  two-point modes) and `Show Result`.
* Gear menu: `Block (Less)`, `Block (More)`, `Dialog Options`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.

## Notes

* `Block` only creates rectangular blocks; `Cylinder`, `Cone` and `Sphere` are
  separate NX Design Feature commands. NX 2606 has no Torus command in the
  Modeling Home ribbon; Torus is only offered by the separate Implicit
  Modeling application's Primitives group.
* The Point dialog keeps the last-used method between invocations. `set()`
  therefore always switches to `Cursor Location` before typing coordinates.
* `Apply` keeps the dialog open and clears the selections so another block can
  be created immediately; `OK` closes the dialog.
