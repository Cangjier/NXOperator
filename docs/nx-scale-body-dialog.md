# NX 2606 Scale Body dialog

`op.open_scale_body()` returns a `ScaleBodyDialog` for the NX 2606
**Home > Base > More > Offset > Scale Body** command (also reachable from the
`Ctrl+Space` search result `Scale Body`).  Every action is real UI input
(OCR + pointer + keyboard); the package still has no NX SDK path.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
sb = op.open_scale_body()           # opens the command if it is not open
sb.type.set("Uniform")              # Uniform / Axisymmetric / Non-uniform
sb.body.select_at(950, 500)         # Select Body (n) viewport pick
sb.factor.uniform.set(2)            # Uniform Scale Factor
sb.footer.apply()                   # keeps the dialog open
sb.footer.ok()                      # applies and closes
```

The dialog is 322 px wide and sits at the top-right of the viewport.  Its
height changes with the Type (401 px Uniform, 487 px Axisymmetric, 503 px
Non-uniform), so always go through the objects instead of hard-coded
coordinates.  A modal **Point**, **Vector**, **CSYS** or **Save Favorite As**
window hides the Scale Body window while it is open; close the child before
reading the parent again.  `ScaleBodyDialog.refresh()` re-acquires the parent.

## Objects

| Object | Controls |
|---|---|
| `sb.type` | Top Type dropdown: `Uniform`, `Axisymmetric`, `Non-uniform`, and `Show Shortcuts`. `value()`, `set(name)`, `show_shortcuts()`, `hide_shortcuts()`, `shortcuts_visible()`, `choose_shortcut(name)`. |
| `sb.body` | `Select Body (n)` row. `count()`, `state()` (`ok` / `required`), `selected()`, `activate()`, `select_at(x, y)`, `hud()`. |
| `sb.body.hud()` | Viewport `Single Body` rule bar. `current()`, `set_rule(name)`, `open_options()`, `scene_bar_menu()`. |
| `sb.point` | `Scale Point` group's `Specify Point` row. `state()`, `set(x, y, z)`, `set_point(x, y, z)`, `point_dialog()`, `choose_quick_method(name)`. |
| `sb.vector` / `sb.axis_point` | `Axisymmetric` `Scale Axis` group rows. `vector.vector_dialog()` returns the Vector dialog, `vector.set_axis("xc")` picks an axis from the icon quick palette, `axis_point.set(...)`. |
| `sb.csys` | `Non-uniform` `Scale CSYS` row. `state()`, `csys_dialog()`, `quick_palette()`. |
| `sb.factor` | `uniform`, `along`, `other`, `x`, `y`, `z` (`ScaleBodyValue`: `value()`, `set(value)`) and `slider` (`position()`, `drag_to(fraction)`). |
| `sb.preview` | `Preview` checkbox: `checked()`, `toggle()`, `set_checked(state)`. |
| `sb.footer` | `Show Result`, `OK`, `Apply`, `Cancel`; `show_result()`, `ok()`, `apply()`, `cancel()`. |
| `sb.options` | Title-bar gear menu: `open_menu()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `collapsed()`, `reset()`, `help()`, `close_titlebar()`, `reset_titlebar()`, `help_titlebar()`. |
| `sb.message()` | An open `Scale Body` validation message box (if any): `text()`, `ok()`. |

`sb.values()` returns a small snapshot (type, body count, row states, visible
factors).  Constants are exported too:
`SCALE_BODY_TYPES`, `SCALE_BODY_MENU`, `SCALE_BODY_GEAR_ITEMS`,
`SCALE_BODY_GROUPS`, `SCALE_BODY_GROUP_CHILDREN`, `SCALE_BODY_HUD_RULES`,
`SCALE_BODY_SCENE_ITEMS`, `SCALE_BODY_TITLE`.

## Type

The Type dropdown offers, in NX 2606 order:

- **Uniform** - one `Uniform` Scale Factor; the body scales in all directions
  about `Scale Point` (default WCS origin).
- **Axisymmetric** - `Scale Axis` (`Specify Vector` + `Specify Point`) and
  two factors: `Along Axis` / `Other Directions`.
- **Non-uniform** - `Scale CSYS` (`Specify CSYS`) and three factors:
  `X Direction` / `Y Direction` / `Z Direction`.

`Show Shortcuts` replaces the dropdown with three icon buttons (Uniform /
Axisymmetric / Non-uniform) and a small arrow whose menu is `Hide Shortcuts`.
`choose_shortcut(name)` clicks the icon.  Selecting any type from the normal
dropdown hides the shortcut row again.

The dialog remembers its last Type, factor values and Scale Point between
invocations (observed: reopening showed the previous Uniform factor).

## Body to Scale

The `Select Body (n)` row is required.  With no body, `OK`/`Apply` are
disabled and the status bar shows `Select solid or sheet bodies to scale`.
Pick a solid or sheet body in the viewport; a green tick replaces the red
asterisk.  The viewport HUD is fixed to the `Single Body` rule; its `...`
Options window has a disabled `Chain Between` checkbox and an editable
`Tangent Angle (Degrees)` (default `0.5000`).  The HUD caret opens the
scene-bar menu: `Selection Scene Bar`, `Selection Group`, `Reset Scene Bar`,
`Customize...` (`Ctrl+1`).

## Point, Vector and CSYS rows

The `...` icon beside `Specify Point` / `Specify Vector` / `Specify CSYS`
opens the standard NX Point (15 methods), Vector (Fixed, Inferred Vector,
Two Points, At Angle to XC, Curve/Axis Vector, On Curve Vector, Face/Plane
Normal, the six axes, View Direction, By Coefficients, By Expression) and CSYS
(19 types) windows.  The icons to the right of `...` are the inference/flash
button and the icon-only quick palette arrow.  `Scale Point` defaults to
`(0, 0, 0)` WCS and is already green after the body pick; setting it to the
block centre makes the block grow about its centre.  The Axisymmetric
`Specify Vector` defaults to a fixed vector (the row is green immediately);
`vector.set_axis("xc")` picks `XC-axis` from the quick palette or
`vector.vector_dialog().choose_type("XC-axis")` picks it in the Vector
window.  The Non-uniform `Specify CSYS` is also green by default (the CSYS
window opens on `Dynamic` / Reference `Absolute - Displayed Part`).

## Scale Factor and validation

Every factor is a numeric field with a slider underneath.  Type the value by
double-clicking the field (NX does not reliably replace the value with
`Ctrl+A`); the object's `set()` does this.  The slider thumb is teal and the
track is below the field; `slider.drag_to(0.5)` drags the thumb to the middle
of the track.  Slider positions are not linear in the factor (observed:
middle of the track gave `31.3`).

`OK` / `Apply` with a non-positive factor opens a `Scale Body` message box
and leaves the dialog open:

```text
Scale Body
Uniform must be greater than zero.
```

The message uses the active factor name (`Uniform`; the other Types report
their own field name).  Read it with `sb.message().text()` and dismiss it with
`sb.message().ok()`.

## Preview and footer

`Preview` is checked by default; with a body picked the body is highlighted
and the scale manipulator (a small cube handle and the `Uniform=n`
quick-edit) appears in the viewport.  `Show Result` is grey until the
command has a valid result.  `Apply` keeps the dialog open and creates a
`Scale Body (n)` feature; `OK` applies and closes; `Cancel` closes without
applying.  `Reset` (gear menu) restores the Uniform type, factor `1` and
clears the selection.

## Title bar

The gear menu contains `Save Favorite` (disabled until a favorite exists),
`Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help` (`F1`).  A
collapsed dialog keeps only the title bar (24 px high); double-click the title
bar (or `options.expand()`) to restore it.  `Save Favorite As` opens a
`Save Favorite As` window with `Save to` / `Level` / `Favorite` / `Name` /
`Description`; `options.save_favorite_as()` returns it as a
`TrimFavoriteDialog`-compatible object (`set_name`, `set_description`, `ok`,
`cancel`).

## Example: three Types

```python
sb.type.set("Axisymmetric")
sb.vector.vector_dialog().choose_type("XC-axis")
sb.factor.along.set(2)
sb.factor.other.set(1.5)
sb.footer.apply()

sb.type.set("Non-uniform")
sb.factor.x.set(2)
sb.factor.y.set(1.5)
sb.factor.z.set(1)
sb.footer.ok()
```

## Tests

`tests/test_scale_body.py` covers the exported constants, the object imports
and the OCR-tolerant Type matching.  The live walkthrough against NX 2606
(object API, screenshots, result parts) is kept with the work-3 manual
evidence, not in this repository.
