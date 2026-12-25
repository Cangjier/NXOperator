# Ruled (Ruled Surface) dialog objects (NX 2606)

`op.open_ruled()` returns a `RuledDialog` for the NX 2606
**Surface > Base > More > Mesh > Ruled** command (also found by
`Ctrl+Space` `Ruled`; `Make Ruled` is a different command).  Every method is
real UI input (OCR + pointer + keyboard); no NX SDK is used.  Validated on
Designcenter / NX 2606 at 1832x1026 with two parallel cylinders whose end
circles are the two sections.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
ruled = op.open_ruled()
ruled.alignment.set_mode("Parameter")
ruled.section1.activate()
ruled.section1.hud.set_rule("Single Curve")     # Single Curve ... Infer Curves
ruled.section1.select_at(920, 255)               # Select Curve or Point (1)
ruled.section2.select_at(1166, 840)              # Select Curve (1)
ruled.alignment.preserve_shape.set_checked(False)
ruled.settings.expand()
ruled.settings.body_type.set_mode("Sheet")       # Solid / Sheet
ruled.settings.g0.set(0.02)
ruled.footer.apply()                             # feature + clears picks + keeps dialog
ruled.footer.ok()                                # feature + closes
ruled.footer.cancel()
```

| Object | Methods |
| --- | --- |
| `ruled` | `open()`, `refresh()`, `exists()`, `lines()`, `read_lines()`, `text()`, `find()`, `hud()`, `set_curve_rule(name)`, `mode()`, `set_style("Less"/"More")`, `show_less()`, `show_more()`, `save_favorite()`, `save_favorite_as()`, `collapse_dialog()`, `reset()`, `help()`, `ok()`, `apply()`, `cancel()`, `close()`, `capture(path)` |
| `ruled.section1` / `ruled.section2` | the first / second section row: `row()`, `exists()`, `count()`, `activate()`, `select_at(x, y)`, `clear()`, `hud` (section HUD), `origin` (the `Specify Origin Curve` row) |
| `ruled.section1.hud` | `visible()`, `rule_line()`, `current()`, `open_rule_menu()`, `set_rule(name)` / `set(name)`, `toggle_stop_at_intersection()`, `more()`, `toggle_snap_point()`, `open_options()` |
| `ruled.section1.origin` | `row()`, `exists()`, `activate()`, `select_at(x, y)` |
| `ruled.alignment` | `mode` (`TrimChoice`: `value()`, `open_menu()`, `set_mode(name)` / `set(name)`), `current()`, `set_mode(name)`, `parameter()`, `arc_length()`, `by_points()`, `distance()`, `angle()`, `spine()`, `developable()`, `preserve_shape` (`checked()`, `toggle()`, `set_checked(bool)`), `specify_points` (`row()`, `activate()`, `select_at(x, y)`, `reset()`), `specify_vector` / `specify_point` (`line()`, `exists()`, `activate()`, `vector_dialog()` / `point_dialog()`, `open_method_menu()`, `choose_method(name)`, `choose_axis(axis)`, `set_point(x, y, z)`), `spine_curve` (`row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()`), `start_filler` / `end_filler` (`value()`, `open_menu()`, `set_mode(name)`) |
| `ruled.settings` | `header()`, `expanded()`, `expand()`, `collapse()`, `body_type` (`Solid` / `Sheet`), `split_output` (`checked()`, `toggle()`, `set_checked(bool)`), `g0` (`value()`, `set(value)`), `preview` (`checked()`, `toggle()`, `set_checked(bool)`), `show_result()`, `values()` |
| `ruled.footer` | `ok()`, `apply()`, `cancel()`, `show_result()`, `preview_enabled()` |
| `ruled.dialog_options` | `open_menu()`, `set_style("Less"/"More")`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `reset()`, `help()` |

Observed controls:

* **Section 1** - `Select Curve or Point (n)`; the viewport HUD has the curve
  rule (`Single Curve`, `Connected Curves`, `Tangent Curves`, `Feature
  Curves`, `Face Edges`, `Sheet Edges`, `Region Boundary Curves`, `Curves in
  Group`, `Infer Curves`), a `Stop at Intersection` toggle, `...` More,
  `Snap Point` and the HUD options arrow.  Under By Points alignment the row
  becomes `Select Curve (n)`.
* **Section 2** - `Select Curve (n)` with its own HUD.  Both sections have a
  `Specify Origin Curve` row, greyed until curves are picked.
* **Alignment** - `Preserve Shape`; `Alignment` dropdown: `Parameter`,
  `Arc Length`, `By Points` (adds `Specify Points` + `Reset`), `Distance`
  (adds `Specify Vector`), `Angle` (adds `Axis` with `Specify Vector` +
  `Specify Point`), `Spine Curve` (adds `Select Spine Curve`), `Developable`
  (adds `Start/End Filler Surface Type`: `No Filler`, `Generalized Cone`,
  `Generalized Cylinder`, `Extrapolate and Trim`; Body Type becomes `Sheet`).
  Preserve Shape is greyed for Arc Length and Developable.
* **Settings** - `Body Type` (Solid / Sheet), `Split Output along Boundary
  Curves`, `G0 (Position)` (default 0.010 mm), `Preview` (default on) and
  `Show Result`.  `Ruled (Less)` hides the whole Settings group; `Ruled
  (More)` restores it.
* **Title bar / footer** - gear menu (Ruled (Less)/(More), Show/Hide
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset, Help (F1)), Help and Close; OK, Apply, Cancel.  Apply creates a
  `Ruled (n)` feature, clears the section picks and keeps the dialog; OK
  creates and closes; Cancel creates nothing.
