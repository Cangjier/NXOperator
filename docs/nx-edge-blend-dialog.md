# NX 2606 Edge Blend dialog objects

`op.open_edge_blend()` returns an `EdgeBlendDialog` that wraps every control of
the NX 2606 **Edge Blend** command.  All actions are real UI input located by
OCR; no NXOpen/SDK call is made.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
blend = op.open_edge_blend()
blend.edge.select_at(700, 500)      # Select Edge (1)
blend.continuity.set_mode("G2")     # adds Rho 1, hides Shape / Corner Setback
blend.continuity.set_mode("G1")
blend.shape.set_mode("Conic")
blend.shape.set_conic_method("Boundary and Rho")
blend.shape.set_mode("Circular")
blend.radius.set_value(6)
blend.settings.set_tolerance(0.02)
blend.footer.ok()
```

## Dialog objects

| Object | Purpose |
|---|---|
| `blend.edge` | `Select Edge (n)`, `Add New Set`, `List`, viewport edge rules, `...` Options |
| `blend.continuity` | `G1 (Tangent)` / `G2 (Curvature)` |
| `blend.shape` | `Circular` / `Conic`, `Conic Method` |
| `blend.radius` | `Radius 1`, `Rho 1`, `Boundary Radius 1`, `Center Radius 1` |
| `blend.variable_radius` | `Specify Radius Point`, point-method palette, `List`, `Soft Radius Change at End` |
| `blend.corner_setback` | `Select End Point`, `List`, `Corner Setback`, `Include with Corner` |
| `blend.stop_short` | `Select End Point`, `Limit` (`Distance` / `Blend Intersection`), `List` |
| `blend.length_limit` | `Enable Length Limit`, `Limit Object` (`Plane` / `Face` / `Edge`), `Specify Plane`, `Trim to Limit Object`, `Specify Trim Location Point`, `List` |
| `blend.overflow` | `Preferred` check boxes, `Explicit` forced/prohibited roll edges, `Overlap` (`Preference` / `Blend Order`) |
| `blend.settings` | five check boxes and `Tolerance` |
| `blend.footer` | `Preview`, `Show Result`, `OK`, `Apply`, `Cancel` |
| `blend.quick_edit` | the floating `Radius` edit box shown near the picked edge |

## Methods

### Edge group and selection

- `edge.count()`, `edge.select_at(x, y)`, `edge.activate()`
- `edge.add_new_set()`, `edge.open_list()`, `edge.close_list()`, `edge.sets()`,
  `edge.delete_set(index)`
- `edge.rule_menu()`, `edge.set_rule(name)` with :data:`EDGE_BLEND_EDGE_RULES`
- `edge.selection_options()` -> `EdgeBlendSelectionOptions` with
  `chain_between()`, `toggle_chain_between()`, `set_tangent_angle(value)`,
  `close()`

### Top-level fields

- `continuity.mode()`, `continuity.menu()`, `continuity.set_mode("g1"|"g2")`,
  `continuity.toggle_shortcuts()`
- `shape.mode()`, `shape.menu()`, `shape.set_mode("circular"|"conic")`,
  `shape.conic_method()`, `shape.conic_method_menu()`,
  `shape.set_conic_method(name)`, `shape.toggle_shortcuts()`
- `radius.fields()`, `radius.value(label="Radius 1")`, `radius.set_value(v)`,
  `radius.set_boundary(v)`, `radius.set_center(v)`, `radius.set_rho(v)`

### Groups

Each group has `expand()` / `collapse()` and:

- `variable_radius`: `specify_point()`, `pick_point(x, y)`,
  `soft_radius_change()`, `toggle_soft_radius_change()`, `open_list()`,
  `close_list()`
- `corner_setback`: `select_end_point()`, `pick_point(x, y)`, `set_value(v)`,
  `include_with_corner()`, `toggle_include_with_corner()`
- `stop_short`: `select_end_point()`, `pick_point(x, y)`, `limit()`,
  `limit_menu()`, `set_limit(name)`
- `length_limit`: `enabled()`, `enable()`, `disable()`, `limit_object()`,
  `limit_object_menu()`, `set_limit_object(name)`, `specify_plane()`,
  `trim_to_limit_object()`, `toggle_trim_to_limit_object()`,
  `specify_trim_location_point()`, `pick_point(x, y)`, `add_new_set()`,
  `open_list()`, `close_list()`
- `overflow`: `expand_preferred()`, `collapse_preferred()`, `preferred()`,
  `set_preferred(name)`, `force_roll_count()`, `prohibit_roll_count()`,
  `select_force_roll_at(x, y)`, `select_prohibit_roll_at(x, y)`,
  `expand_overlap()`, `collapse_overlap()`, `overlap_preference()`,
  `overlap_preference_menu()`, `set_overlap_preference(name)`,
  `blend_order()`, `blend_order_menu()`, `set_blend_order(name)`
- `settings`: `checkbox(label)`, `toggle(label)`, `set_tolerance(v)` and
  `toggle_patch_mixed_convexity()`, `toggle_remove_self_intersections()`,
  `toggle_patch_complex_geometry()`, `toggle_limit_blend_failure_areas()`,
  `toggle_segment_blend()`
- `footer`: `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`,
  `apply()`, `cancel()`

### Title bar and lifecycle

`open()` (class method), `exists()`, `refresh()`, `focus()`, `lines()`,
`text()`, `open_dialog_options()`, `mode()`, `set_dialog_mode("more"|"less")`,
`toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`,
`collapse_dialog()`, `reset()`, `help()`, `close()`, `select_edge_at(x, y)`,
`capture(path, full_screen=False)`.

`save_favorite_as()` returns an `EdgeBlendFavoriteDialog` with
`set_favorite`, `set_name`, `set_description`, `ok`, `cancel`.

## Observed option lists

- Continuity: `G1 (Tangent)`, `G2 (Curvature)`
- Shape: `Circular`, `Conic`
- Conic Method: `Boundary and Center`, `Boundary and Rho`, `Center and Rho`
- Stop Short Limit: `Distance`, `Blend Intersection`
- Length Limit object: `Plane`, `Face`, `Edge`
- Overflow Preferred: `Roll across Smooth Edge`, `Roll along Edge`, `Trim Blend`
- Edge rules: `Single Edge`, `Connected Edges`, `Tangent Edges`, `Feature Edges`,
  `Face Edges`, `Outer Edges of Faces`, `Rib Top Face Edges`,
  `Feature Intersection Edges`, `Body Edges`, `Vertex Edges`
- Settings: `Patch Mixed-convexity Corner`, `Remove Self-intersections`,
  `Patch Areas of Complex Geometry`, `Limit Blend to Avoid Failure Areas`,
  `Segment Blend to Match Face Segments`

## Notes on the NX 2606 layout

- The dialog is docked on the right.  Its reported window rectangle only covers
  the short header even while groups are expanded, so `lines()` reads the whole
  dialog column down to y=880.
- With `G2 (Curvature)` selected the `Shape` row is replaced by `Rho 1` and the
  `Corner Setback` group is not offered.
- The `Overflow > Preferred` entries are independent check boxes, not a radio
  group.
- The edge-rule HUD is a fixed-width combo; its arrow and `...` button are at
  fixed x positions (960 / 1002) regardless of the selected rule.
