# NX 2606 Studio Spline dialog objects

`op.open_studio_spline()` returns a `StudioSplineDialog` that wraps the NX 2606
**Studio Spline** command (Curve ribbon → Base → Studio Spline).  Every control
is an object; all actions are real mouse/keyboard input located through OCR.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
spline = op.open_studio_spline()
spline.type.set_mode("Through Points")        # or "By Poles"
spline.type.toggle_shortcuts()                 # Show Shortcuts / Hide Shortcuts

spline.parameterization.set_degree(3)
spline.parameterization.set_matched_knot_position(False)
spline.parameterization.set_closed(False)

spline.point.add_point(430, 640)               # viewport pick at screen x, y
spline.point.add_point(640, 420)
spline.constraints.expand()
spline.constraints.select_point_row(0)         # enables the constraint fields
spline.constraints.set_continuity_type("G1 (Tangent)")
spline.constraints.set_g1_magnitude(1.0)

spline.movement.set_mode("View")               # WCS / View / Vector / Plane / Normal
spline.movement.set_project_to_geometry(False)

spline.extension.expand()
spline.extension.set_start_mode("By Value")   # None / By Value / By Point
spline.extension.set_value(5)
spline.extension.set_end_mode("None")

spline.settings.expand()
spline.settings.set_associative(True)
spline.settings.open_infer_preferences()       # Inferred Type + Fix Tangent Orientation
spline.settings.close_infer_preferences()

spline.microposition.expand()
spline.microposition.set_rate(25)
spline.microposition.increase()                # Step Value +/- buttons
spline.microposition.decrease()

spline.footer.ok()                             # or apply() / cancel()
```

## Groups and methods

### `type` — `StudioSplineType`

The full-width Type dropdown plus the Show Shortcuts switch.

| Method | Meaning |
|---|---|
| `mode()` | `Through Points` or `By Poles` (detected from the Type row, or from Point/Pole Location while shortcuts are shown) |
| `set_mode(name)` | Choose `Through Points` / `By Poles` |
| `open_menu()` | Open and return the `StudioSplineMenu` |
| `toggle_shortcuts()` | Show or hide shortcuts (menu item is `Show Shortcuts` / `Hide Shortcuts`) |
| `shortcuts_visible()` | True while the Type row is replaced by shortcut icons |

### `point` / `point_location` — `StudioSplinePointLocation`

| Method | Meaning |
|---|---|
| `label()` | `Specify Points (n)` or `Specify Poles (n)` |
| `count()` | number of placed points/poles |
| `add_point(x, y)` | click a viewport position to place the next point/pole |
| `select_existing(x, y)` | click an already placed point/pole |
| `activate()` | click the selection row |
| `options()` | click the row's `...` button and return the Point Options window when one appears |

### `constraints` — `StudioSplineConstraints`

| Method | Meaning |
|---|---|
| `expand()` / `collapse()` / `expanded()` | the Constraints group |
| `continuity_type()` / `set_continuity_type(name)` | `None`, `G1 (Tangent)`, `G2 (Curvature)`, `G3 (Flow)`, `Symmetric Modeling` |
| `inferred_type()` / `set_inferred_type(value)` | Inferred Type |
| `select_point_row(index)` | select a row of the List table (enables the group) |
| `run(label, x=None, y=None)` | click a row (Specify Tangent / Reverse Tangent Direction) and optionally pick in the viewport |
| `reverse_tangent_direction()` | reverse the tangent |
| `g1_magnitude()` / `set_g1_magnitude(value)` | G1 Magnitude |
| `g2_radius()` / `set_g2_radius(value)` | G2 (Radius) |
| `constrain_to_attachment_parent()` / `set_constrain_to_attachment_parent(bool)` | checkbox |
| `fix_tangent_orientation()` / `set_fix_tangent_orientation(bool)` | checkbox |
| `list_rows()` | rows of the Point / G0 / G1 / G2 / G3 table |

### `parameterization` — `StudioSplineParameterization`

`degree()`, `set_degree(value)`, `matched_knot_position()`,
`set_matched_knot_position(bool)`, `closed()`, `set_closed(bool)`.

### `drawing` / `drawing_plane` — `StudioSplineDrawing`

`constrained()`, `set_constrained(bool)`, `plane_buttons()`,
`click_plane_button(index)` — 1..5 for Plane, XY, YZ, XZ, Inferred.

### `movement` — `StudioSplineMovement`

`set_mode(name)` (`WCS` / `View` / `Vector` / `Plane` / `Normal`),
`mode_rows()`, `specify_vector(x, y)`, `specify_plane(x, y)`,
`project_to_geometry()`, `set_project_to_geometry(bool)`.

### `extension` — `StudioSplineExtension`

`expand()`, `collapse()`, `expanded()`, `symmetric()` / `set_symmetric(bool)`,
`start_mode()` / `set_start_mode(name)`, `end_mode()` / `set_end_mode(name)`
with `None` / `By Value` / `By Point`, `value()` / `set_value(v)` and
`specify_point(x, y)`.

### `settings` — `StudioSplineSettings`

`expand()`, `collapse()`, `expanded()`, `proportional_update()`,
`set_proportional_update(bool)`, `use_orientation_tool()`,
`set_use_orientation_tool(bool)`, `associative()` / `set_associative(bool)`,
`open_infer_preferences()`, `close_infer_preferences()`,
`infer_preferences_open()`, `inferred_type()`, `set_inferred_type(value)`,
`fix_tangent_orientation()`, `set_fix_tangent_orientation(bool)`.

### `microposition` — `StudioSplineMicroposition`

`expand()`, `collapse()`, `expanded()`, `rate()` / `set_rate(percent)`,
`step_value()` / `set_step_value(v)`, `increase()`, `decrease()`.

### `footer` — `StudioSplineFooter`

`ok()`, `apply()`, `cancel()`; the footer is scrolled into view automatically
because the dialog can grow taller than the screen.

### Dialog helpers

`exists()`, `focus()`, `lines()`, `text()`, `find(label)`, `help()` (title-bar
`?`), `close_titlebar()` (title-bar `X`), `ok()`, `apply()`, `cancel()`,
`add_point(x, y)`, `set_degree(v)`, `set_closed(bool)`,
`set_movement(mode)`, `set_type(mode)`.

## Calibrated behaviour (NX 2606, 1832×1026)

- The dialog is 322 px wide at the right edge; its height changes as groups are
  expanded and can exceed the screen, so the footer helpers scroll first.
- `Show Shortcuts` replaces the Type row with shortcut icons and changes the
  dropdown label for the switch to `Hide Shortcuts`.
- The checkbox is a blue-filled square when checked and an empty blue outline
  when unchecked; `_checkbox_checked` samples the blue interior.
- Selecting a point in the List table is what enables Continuity Type / tangent
  fields; with no point selected the dropdown does not open.
- `Constrained to Plane` adds a `Specify CSYS` row and disables `Closed` until
  a plane is supplied.
- The OCR sometimes reads `Vector` as `OVector` and `WCS` as `wCS`; the
  movement lookup accepts case-insensitive and trailing-label matches.

## Evidence

The manual with screenshots and the full capture scripts live in the ai-cad
release tag `nx`: `nx-studio-spline-manual.zip` and
`nx-studio-spline-evidence.zip` (this session, 2026-12-24).
