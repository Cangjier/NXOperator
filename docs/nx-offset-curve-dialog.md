# NX 2606 Offset 3D Curve dialog objects

`op.open_offset_curve()` returns an `OffsetCurveDialog` that wraps every
control of the NX 2606 **Offset 3D Curve** command (Curve ribbon; the command
search also lists it when searching `Offset Curve`).  Everything is real UI
input: OCR locates labels, and clicks/typing go through the same pointer and
keyboard path as every other NXOperator object.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
oc = op.open_offset_curve()
oc.curve.activate()
oc.curve.hud.choose_rule("Single Curve")
oc.curve.select_at(920, 266)            # pick the curve in the viewport
oc.direction.choose_axis("ZC")
oc.offset.set_distance(5)
oc.offset.reverse_side()
oc.settings.expand()
oc.settings.associative.set_checked(True)
oc.settings.advanced_curve_fit.set_checked(True)
oc.settings.method.set_mode("Degree and Segments")
oc.settings.degree.set(5)
oc.settings.segments.set(2)
oc.settings.join_curves.set_mode("General")
oc.settings.distance_tolerance.set(0.02)
oc.footer.show_result()
oc.footer.ok()                          # create the offset curve
```

## Dialog groups

| Object | Controls |
| --- | --- |
| `oc.curve` | `Select Curve (n)` row, `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `oc.curve.hud` | `filter()`, `choose_rule(...)`, `open_rule_menu()`, `options()`, chain toggles |
| `oc.direction` | `Specify Vector` row: `specified()`, `open_vector_menu()`, `choose_axis(...)`, `choose_method(...)`, `open_vector_dialog()` |
| `oc.offset` | `distance` (`TrimValue`), `distance_value()`, `set_distance(v)`, `reverse_side()` |
| `oc.settings` | `fold`, `associative`, `advanced_curve_fit`, `method`, `degree`, `segments`, `join_curves`, `distance_tolerance`, `values()` |
| `oc.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `oc.dialog_options` | `open_menu()`, `style()`, `set_style()`, `save_favorite_as()`, `reset()`, `collapse()`, `expand()`, `help()`, `close()` |

The dialog is a 322 px docked window.  NX remembers its values between
sessions, so call `oc.dialog_options.reset()` when the true defaults are
needed (`Select Curve (0)`, `Specify Vector` required, `Distance 10 mm`,
`Settings` collapsed, OK / Apply disabled).

## Curve selection HUD

The viewport HUD holds the Curve Rule field (`Single Curve` / `Connected
Curves` / `Tangent Curves` / `Feature Curves` / `Face Edges` / `Sheet Edges` /
`Region Boundary Curves` / `Curves in Group` / `Infer Curves`), the
`Stop at Intersection` / `Chain within Feature` chain toggles, and a `...`
button that opens the **Options** window:

* `Chain Between` (checkbox)
* `Tangent Angle (Degrees)` (default `0.5`)
* `Close`

```python
opt = oc.curve.hud.options()
opt.chain_between_checked(), opt.tangent_angle()
opt.set_tangent_angle(0.5)
opt.close()
```

## Reference Direction

The `Specify Vector` row is required (red `*`).  The arrow opens the vector
palette: `Inferred Vector`, `Two Points`, `At Angle to XC`, `Curve/Axis
Vector`, `On Curve Vector`, `Face/Plane Normal`, `XC/Y C/ZC`, `-XC/-YC/-ZC`
and the full dialog entries.  `choose_axis()` chooses an axis from the
palette; `choose_method()` chooses an icon-only method.  The `...` button on
the row opens the separate **Vector** dialog with its own Type list
(`Inferred Vector` ... `By Expression`, `Fixed`, `Show Shortcuts`),
`Vector Orientation → Reverse Direction`, OK and Cancel.

```python
dlg = oc.direction.open_vector_dialog()
dlg.set_type("ZC-axis")
dlg.reverse_direction()
dlg.ok()
```

## Settings

`Settings` is collapsed by default.  Its base controls are `Associative`
(default on), `Advanced Curve Fit` (default off), `Join Curves`
(`No` / `Cubic` / `General` / `Quintic`, default `No`) and `Distance
Tolerance` (default `0.010 mm`).  Turning `Advanced Curve Fit` on adds
`Method` (`Degree and Segments` / `Degree and Tolerance` /
`Keep Parameterization` / `Auto Fit`), `Degree` (default 7) and `Segments`
(default 1).

## Footer and title bar

* `Preview` (default on), `Show Result`, `OK`, `Apply`, `Cancel`.
  An enabled OK renders as `< OK >`; OK / Apply stay disabled until a curve
  and a reference direction are specified.
* Title-bar gear menu: `Offset 3D Curve (Less)`, `Offset 3D Curve (More)`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`,
  `Help (F1)`.  `Collapse Dialog` reduces the dialog to its title bar;
  double-click the title bar to restore it.  `Save Favorite As...` opens a
  small window with `Save to → Level` (`User`), `Name`, `Description`, OK and
  Cancel.

See the operation manual captured for the feature (NX 2606 manual with all
dialog states) and the evidence report next to it.
