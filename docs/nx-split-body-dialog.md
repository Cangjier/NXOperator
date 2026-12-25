# Split Body dialog objects (NX 2606)

`op.open_split_body()` returns a `SplitBodyDialog` for the NX 2606
**Home → Base → More → Trim → Split Body** command (also found by `Ctrl+Space`
`Split Body`; `Split Subdivision Body` is a different command).  Every method
is real UI input (OCR + pointer + keyboard); no NX SDK is used.  Validated on
Designcenter / NX 2606 at 1832×1026 with a 100×60×30 mm Block centered at the
origin and a 10×80×70 mm plate crossing it (the `Face or Plane` tool).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
sb = op.open_split_body()
sb.show_more()                            # gear menu: Split Body (More)
sb.target.select_at(1050, 850)            # Target Select Body (n)
sb.tool_option.set("Face or Plane")       # Face or Plane / New Plane / Extrude / Revolve
sb.tool.activate()                        # shows the face rule HUD
sb.hud.set_face_rule("Single Face")       # Single Face ... Tangent Region Faces
sb.tool.select_at(750, 500)               # Select Face or Plane (n)
sb.settings.set_tolerance(0.01)
sb.settings.keep_imprinted_edges.set_checked(False)
sb.settings.show_result()                 # Show Result (magnifier button)
sb.footer.apply()                         # creates the feature, clears the picks, keeps the dialog
sb.footer.ok()                            # creates the feature and closes
sb.footer.cancel()
```

| Object | Methods |
| --- | --- |
| `sb` | `open()`, `open_from_ribbon()`, `refresh()`, `exists()`, `lines()`, `read_lines()`, `text()`, `find()`, `mode()`, `set_tool_option(mode)`, `show_less()`, `show_more()`, `any_groups()`, `expand_all()`, `collapse_all()`, `select_target(x, y)`, `select_tool(x, y)`, `open_plane_dialog()`, `message()`, `ok()`, `apply()`, `cancel()`, `save_favorite()`, `save_favorite_as()`, `collapse_dialog()`, `expand_dialog()`, `reset()`, `help()`, `close()`, `capture(path)` |
| `sb.target_group` / `sb.tool_group` / `sb.section.group` / `sb.direction_group` / `sb.axis_group` / `sb.settings.group` | `header()`, `exists()`, `expanded()`, `expand()`, `collapse()`, `toggle()`, `click()` (contractible group headers: Target, Tool, Section, Direction, Axis, Settings) |
| `sb.target` | `row()`, `exists()`, `count()`, `activate()`, `select_at(x, y)`, `clear()` (the Target `Select Body (n)` row) |
| `sb.tool_option` | `value()`, `open_menu()`, `set_mode(name)`, `set(name)` (`Face or Plane`, `New Plane`, `Extrude`, `Revolve`) |
| `sb.tool` | the Face or Plane `Select Face or Plane (n)` row: `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `sb.specify_plane` | `row()`, `exists()`, `open_plane_dialog()` (secondary **Plane** dialog), `open_menu()` (quick-plane palette), `clear()` |
| `sb.section` | `group`, `expanded()`, `expand()`, `collapse()`; `sb.section.select` is the Extract/Revolve `Select Curve (n)` row (`row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()`, `sketch()`, `curve_rule()`) |
| `sb.section.select.hud` | `visible()`, `rule_line()`, `current()`, `open_rule_menu()`, `set_rule(name)` / `set(name)`, `toggle(name)`, `toggle_stop_at_intersection()`, `toggle_follow_fillet()`, `toggle_chain_within_feature()`, `open_options()`, `open_shortcut_menu()` |
| `sb.hud` | viewport selection HUD of Target / Face or Plane: `visible()`, `body_line()`, `face_line()`, `current_body_rule()`, `current_face_rule()`, `open_body_menu()`, `set_body_rule(name)`, `open_face_menu()`, `set_face_rule(name)`, `open_options()`, `open_shortcut_menu()` |
| `sb.direction` | Extrude `Specify Vector` row: `line()`, `exists()`, `activate()`, `vector_dialog()`, `open_method_menu()`, `choose_method(name)`, `pick_method(name)`, `choose_axis(axis)` |
| `sb.axis_vector` | Revolve `Specify Vector` row with the same methods as `sb.direction` |
| `sb.axis_point` | Axis `Specify Point` row: `line()`, `exists()`, `activate()`, `point_dialog()`, `set_point(x, y, z)`, `open_method_menu()`, `choose_method(name)`, `pick_method(name)` |
| `sb.settings` | `expand()`, `collapse()`, `expanded()`, `exists()`, `tolerance` (`TrimValue`: `value()`, `set(value)`), `keep_imprinted_edges` (`SplitBodyCheck`: `checked()`, `toggle()`, `set_checked(bool)`), `show_result()`, `values()` |
| `sb.footer` | `ok()`, `apply()`, `cancel()`, `show_result()` |
| `sb.dialog_options` | `open_menu()`, `save_favorite()`, `save_favorite_as()`, `toggle_collapsed_groups()`, `collapsed()`, `collapse()`, `expand()`, `reset()`, `reset_titlebar()`, `help()`, `help_titlebar()`, `close()`, `close_titlebar()` |
| `sb.message()` | returns `SplitBodySubmit` when the modal `Split Body` error box is showing; `text()`, `ok()` |

Observed controls:

* **Target** — `Select Body (n)` row; the viewport HUD has one dropdown with
  `Single Body`, `Feature Bodies`, `Bodies in Group`, `Tangent Sheet Bodies`,
  `Adjacent Sheet Bodies`, `Connected Sheet Bodies`,
  `Sheet and Adjacent Sheet Bodies`, a `...` Options window (Chain Between /
  Tangent Angle) and a shortcut menu.
* **Tool Option** — `Face or Plane` (the `Select Face or Plane (n)` row),
  `New Plane` (the `Specify Plane` row + quick-plane palette + the secondary
  **Plane** dialog with all fifteen types: Inferred ... By Coefficients),
  `Extrude` (Section / Direction) and `Revolve` (Section / Axis).
* **Face or Plane** — the face rule HUD lists `Single Face`, `Tangent Faces`,
  `Adjacent Faces`, `Feature Faces`, `Body Faces`, `Region Faces`,
  `Tangent Region Faces`; the body rule dropdown is greyed while a face is
  selected.  The default face rule is `Body Faces`, so one face pick selects
  every face of that body.
* **Section** — `Select Curve (n)` with the sketch-section icon and the
  curve-rule icon; the curve HUD has the curve rule (`Single Curve`,
  `Connected Curves`, `Tangent Curves`, `Feature Curves`, `Face Edges`,
  `Sheet Edges`, `Region Boundary Curves`, `Curves in Group`, `Infer Curves`),
  the three quick toggles `Stop at Intersection` / `Follow Fillet` /
  `Chain within Feature`, and the `...` Options window (Chain Between /
  Tangent Angle).  Clicking a planar face in this row starts a Sketch.
* **Direction / Axis** — the `Specify Vector` row has a Vector Dialog icon
  (full Vector dialog: Inferred Vector, Two Points, Curve Axis, On Curve,
  Face Normal, XC/YC/ZC/-XC/-YC/-ZC, View Direction, By Coefficients, ...)
  and a method palette; the Revolve `Specify Point` row opens the Point
  dialog (Inferred Point, Cursor Location, Existing Point, ...).
* **Settings** — `Tolerance` (0.010 mm), `Keep Imprinted Edges` and the
  right-aligned `Show Result` button (a magnifier, not a check box).
  `Split Body (Less)` hides the whole Settings group; `Split Body (More)`
  restores it.
* **Title bar / footer** — gear menu (Split Body (Less) / (More), Hide/Show
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog,
  Reset, Help), Reset / Help / Close icons, and OK / Apply / Cancel.
  `Apply` creates the feature, clears the selections and keeps the dialog;
  `OK` creates the feature and closes; `Cancel` creates nothing.  When the
  tool does not cut the target NX shows a modal `Split Body` message
  (`Tool body completely outside target body.`).

The dialog is 322 px wide at the top-right of the viewport.  It remembers the
collapsed groups, the last Tool Option and the Settings check boxes between
invocations.  The command creates a `Split Body (n)` feature in Model History
and `Split Body (n)` is the feature name observed in the Part Navigator.
