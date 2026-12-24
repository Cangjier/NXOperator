# NX 2606 Face Blend dialog objects

`op.open_face_blend()` returns a `FaceBlendDialog` that wraps every control of
the NX 2606 **Face Blend** command.  All actions are real UI input located by
OCR; no NXOpen/SDK call is made.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
blend = op.open_face_blend()
blend.hud.set_face_filter("Single Face")
blend.faces.face1.select_at(935, 340)     # Select Face 1 (1)
blend.faces.face2.select_at(930, 520)     # Select Face 2 (1)
blend.type.set_mode("Two-face")           # Two-face / Three-face / Feature Intersection Edge
blend.cross_section.set_orientation("Rolling Ball")
blend.cross_section.set_width_method("Automatic")
blend.cross_section.set_shape("Circular")
blend.cross_section.set_radius_method("Constant")
blend.cross_section.set_radius(6)
blend.width_limits.set_location(1, "Face 1")
blend.trim.set_trim_blend("To All")
blend.settings.set_tolerance(0.01)
blend.footer.ok()
```

## Dialog objects

| Object | Purpose |
|---|---|
| `blend.type` | `Two-face` / `Three-face` / `Feature Intersection Edge` |
| `blend.faces` | `face1`, `face2`, `middle`, `edge` selection rows; `reverse_direction(n)`, `reverse_face(n)` |
| `blend.hud` | viewport face/edge filters and the `...` Options window |
| `blend.cross_section` | Orientation, Width Method, Shape, Radius Method, Radius and the mode-dependent fields |
| `blend.width_limits` | Select Sharp / Tangent Limit Curve and their Location |
| `blend.trim` | Trim Blend, Trim Body to Blend, Sew All Faces, Length Limit |
| `blend.settings` | four check boxes and Tolerance |
| `blend.footer` | Preview, Show Result, OK, Apply, Cancel |
| `blend.quick_edit` | the floating `Radius` edit box near a picked face |
| `blend.open_dialog_options()` | gear menu (`Face Blend (Less)/(More)`, `Hide/Show Collapsed Groups`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`) |

## Methods

### Type and selection

- `type.mode()`, `type.menu()`, `type.set_mode(name)`
- `faces.face1.count()`, `.activate()`, `.select_at(x, y)`; same for
  `faces.face2`, `faces.middle`, `faces.edge`
- `faces.reverse_direction(1|2|3)`, `faces.reverse_face(1|2)`
- `hud.face_filter()`, `hud.set_face_filter(name)`,
  `hud.edge_filter()`, `hud.set_edge_filter(name)`,
  `hud.options()` -> `FaceBlendHudOptions` with `chain_between()`,
  `toggle_chain_between()`, `tangent_angle()`, `set_tangent_angle(value)`,
  `close()`

### Cross Section

- `cross_section.orientation()`, `set_orientation("Rolling Ball"|"Swept Disc")`
- `cross_section.width_method()`, `set_width_method(...)`
- `cross_section.shape()`, `set_shape(...)` with
  `Circular`, `Tangent Symmetric`, `Tangent Asymmetric`,
  `Curvature Symmetric`, `Curvature Asymmetric`
- `cross_section.radius_method()`, `set_radius_method("Constant"|"Variable"|"Limit Curve")`
- `cross_section.radius_value()`, `set_radius(v)`
- Mode-dependent: `spine_count()`, `select_spine_at(x, y)`,
  `contact_curve_count(n)`, `select_contact_curve_at(n, x, y)`,
  `conic_method()`, `set_conic_method`, `boundary_method`, `set_boundary_method`,
  `boundary_radius_value`, `set_boundary_radius`, `center_method`,
  `set_center_method`, `center_radius_value`, `set_center_radius`,
  `offset1_method`, `set_offset1_method`, `offset1_distance`,
  `set_offset1_distance`, `offset2_method`, `set_offset2_method`,
  `offset2_distance`, `set_offset2_distance`, `rho_method`, `set_rho_method`,
  `rho`, `set_rho`, `law_type`, `set_law_type`, `depth_law_type`,
  `set_depth_law_type`, `specify_new_location`

### Width Limits, Trim, Settings

- `width_limits.expand()`, `.collapse()`, `.sharp_limit_curve_count()`,
  `.tangent_limit_curve_count()`, `.select_at("sharp"|"tangent", x, y)`,
  `.location(n)`, `.set_location(n, name)`
- `trim.expand()`, `.collapse()`, `.trim_blend()`, `.set_trim_blend(name)`,
  `.trim_body_to_blend()`, `.toggle_trim_body_to_blend()`,
  `.sew_all_faces()`, `.toggle_sew_all_faces()`,
  `.length_limit_enabled()`, `.enable_length_limit()`,
  `.disable_length_limit()`, `.expand_length_limit()`,
  `.collapse_length_limit()`
- `settings.expand()`, `.collapse()`, `.checkbox(label)`, `.toggle(label)`,
  `.tolerance()`, `.set_tolerance(v)`

### Footer and lifecycle

- `footer.preview_enabled()`, `.toggle_preview()`, `.show_result()`,
  `.ok()`, `.apply()`, `.cancel()`
- `open()` (class method), `exists()`, `refresh()`, `focus()`, `lines()`,
  `text()`, `open_dialog_options()`, `mode()`, `set_dialog_mode("more"|"less")`,
  `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`,
  `collapse_dialog()`, `restore_dialog()`, `reset()`, `help()`, `close()`,
  `scroll(notches)`, `scroll_to_top()`, `scroll_to_bottom()`,
  `expand_groups()`, `collapse_groups()`, `capture(path, full_screen=False)`

`save_favorite_as()` returns a `FaceBlendFavoriteDialog` with
`level()`, `set_level(name)`, `set_name(text)`, `set_description(text)`,
`ok()`, `cancel()`.

## Observed option lists

- Type: `Two-face`, `Three-face`, `Feature Intersection Edge`
- Orientation: `Rolling Ball`, `Swept Disc`
- Width Method: `Automatic`, `Constant`, `Contact Curve`
- Shape: `Circular`, `Tangent Symmetric`, `Tangent Asymmetric`,
  `Curvature Symmetric`, `Curvature Asymmetric`
- Radius Method: `Constant`, `Variable`, `Limit Curve`
- Face filters: `Single Face`, `Tangent Faces`, `Feature Faces`,
  `Body Faces`, `Region Faces`
- Edge filters: `Single Edge`, `Connected Edges`, `Tangent Edges`,
  `Feature Intersection Edges`
- Trim Blend: `To All`, `To Short`, `To Long`, `None`
- Settings: `Blend across Tangent Edges`, `Blend across Sharp Edges`,
  `Terminate at Sharp Edge`, `Remove Self-intersections`
- Gear menu: `Face Blend (Less)`, `Face Blend (More)`,
  `Hide Collapsed Groups`, `Show Collapsed Groups`, `Dialog Options`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`

## Notes on the NX 2606 layout

- The command is reached from the Edge Blend / Face Blend split button on
  Home > Base: open the arrow menu and choose `Face Blend`, then click the
  main button.  Choosing the menu item alone only switches the split button.
  Command search is avoided because `Face Blend` also matches
  `Aesthetic Face Blend`.
- The docked dialog can move a few pixels when it is reopened; all lookups use
  the live window rectangle.  Dropdowns are opened by clicking the value text,
  because the far-right arrow can sit under the dialog's scrollbar.
- With every group expanded the dialog is taller than the screen; its footer
  scrolls out of view.  `locate()`/`scroll_to_*()` scroll the dialog column.
  The wheel point stays inside the docked window so the model is not zoomed.
- Pointer movement away from the dialog shows tooltips over labels; `lines()`
  parks the pointer in the empty viewport corner before OCR.
- OCR reads `Trim` as `Tim`/`Tm`; group expansion in this module uses the
  content rows (`Trim Blend`, `Settings`, `Enable Length Limit`) instead of
  the header text.
- In the Settings group the tick is teal (about `0,121,147`). Unchecked
  boxes still contain blue-grey border pixels, so the check test requires
  `g > 100`, `b > 110`, `r < 90`.
- `Reset` clears the current selection and collapses the groups; the model
  stays, and the face filter returns to `Body Faces`.  Selecting faces with
  that filter selects every face of the body, so set `Single Face` first.
- `Apply` keeps the dialog open and clears the current picks; `Cancel` keeps
  applied features; `OK` closes the dialog; `Collapse Dialog` shrinks the
  window to its title bar and a double-click on the title bar restores it.
