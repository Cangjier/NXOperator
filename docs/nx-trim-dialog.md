# NX 2606 Trim Body dialog as objects

`nxoperator.trim` wraps the complete **Trim Body** command interface
(Home > Base > Trim Body) as objects. It was validated against Siemens
Designcenter / NX 2606 (1832x1026) on an 80 x 60 x 30 mm block with a datum
plane at Z = 15 mm.

The module is pure UI automation: OCR finds labels in the docked `Trim Body`
window, real pointer and keyboard events drive the controls, and no modeling
SDK is imported. The dialog is 322 px wide at the right edge of the screen;
its height and labels change with **Tool Option**, so every object re-reads
the window before OCR.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
trim = op.open_trim_body()       # returns the open dialog, or opens it
```

## Sections

| Object | Main methods |
|---|---|
| `trim.target` | `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()` (Target group, `Select Body (n)`) |
| `trim.tool_option` | `mode()`, `open_menu()`, `set_mode("Face or Plane" \| "New Plane")` |
| `trim.tool` | Face or Plane mode: `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `trim.specify_plane` | New Plane mode: `open_plane_dialog()`, `open_menu()` (icon-only plane shortcut menu), `clear()` |
| `trim.reverse_direction` | `click()` (keep the other side of the tool) |
| `trim.settings` | `expand()`, `collapse()`, `expanded()`, `tolerance` (`value()`, `set(v)`), `values()` |
| `trim.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `trim.dialog_options` | `open_menu()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()`, `help_titlebar()`, `reset_titlebar()` |
| `trim.hud` | `visible()`, `current()`, `open_filter_menu()`, `set_filter(name)`, `open_face_filter_menu()`, `set_face_filter(name)`, `open_options()`, `open_shortcut_menu()` |
| `trim` itself | `mode()`, `select_target()`, `select_tool()`, `open_plane_dialog()`, `reverse()`, `ok()`, `apply()`, `cancel()`, `reset()`, `help()`, `close()`, `capture(path)` |

## Plane dialog

`trim.specify_plane.open_plane_dialog()` returns a `TrimPlaneDialog` for the
secondary **Plane** window (it can take >2 s to appear after the click):

| Object | Main methods |
|---|---|
| `plane.type` | `mode()`, `open_menu()`, `set_type("Inferred" \| "At Distance" \| "At Angle" \| "Bisector" \| "Curves and Points" \| "Two Lines" \| "Tangent" \| "Through Object" \| "Point and Direction" \| "On Curve" \| "YC-ZC Plane" \| "XC-ZC Plane" \| "XC-YC Plane" \| "View Plane" \| "By Coefficients")`, `toggle_shortcuts()`, `shortcuts_shown()` |
| `plane.selection` | `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()` (label adapts: `Select Object`, `Select Planar Object`, ...) |
| `plane.offset` | `exists()`, `checked()`, `toggle()`, `enable()`, `disable()` |
| `plane.distance` | `value()`, `set(v)` |
| `plane.offset_enabled()`, `enable_offset()`, `set_offset(value, reverse=False)` | Offset group helpers |
| `plane.expand_orientation()`, `collapse_orientation()`, `orientation_expanded()` | Expand the collapsible Plane Orientation group (it is collapsed after a Type change, hiding Reverse Direction) |
| `plane.reverse_direction` | `click()` |
| `plane.footer` / `plane` itself | `ok()`, `cancel()` |
| `plane.dialog_options` | gear menu, Help / Close icons |

## Option lists

Observed in the NX 2606 UI:

- **Tool Option:** `Face or Plane`, `New Plane`.
- **Plane Type:** `Inferred`, `At Distance`, `At Angle`, `Bisector`,
  `Curves and Points`, `Two Lines`, `Tangent`, `Through Object`,
  `Point and Direction`, `On Curve`, `YC-ZC Plane`, `XC-ZC Plane`,
  `XC-YC Plane`, `View Plane`, `By Coefficients`, `Show Shortcuts`.
- **Selection HUD filter:** `Single Body`, `Feature Bodies`,
  `Bodies in Group`, `Tangent Sheet Bodies`, `Adjacent Sheet Bodies`,
  `Connected Sheet Bodies`, `Sheet and Adjacent Sheet Bodies`.
- **Tool HUD face filter:** `Single Face`, `Tangent Faces`,
  `Adjacent Faces`, `Feature Faces`, `Body Faces`, `Region Faces`,
  `Tangent Region Faces` (the second `Single Body` dropdown is disabled
  during tool selection).
- **Gear menu:** `Dialog Options`, `Hide Collapsed Groups`,
  `Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help`.

## Form changes per Tool Option

- **New Plane:** `Tool Option`, `Specify Plane` (constructor icon, quick
  plane menu, dropdown arrow), `Reverse Direction`, `Settings` (Tolerance),
  `Preview` / `Show Result`, `OK` / `Apply` / `Cancel`.
- **Face or Plane:** `Tool Option`, `Select Face or Plane (n)`
  (viewport pick or existing plane/face list), `Reverse Direction`,
  `Settings`, footer.

## Helper dialog

`trim.hud.open_options()` returns a `TrimOptionsDialog` for the `Options`
window opened by the HUD `...` button: `chain_between_checked()`,
`toggle_chain_between()`, `tangent_angle()`, `set_tangent_angle(v)`,
`close()`.

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
trim = op.open_trim_body()
trim.target.select_at(900, 500)             # pick the solid in the viewport
trim.tool_option.set_mode("New Plane")
plane = trim.specify_plane.open_plane_dialog()
plane.type.set_type("Inferred")
plane.selection.select_at(900, 300)         # top face -> planar reference
plane.offset_enabled() or plane.enable_offset()
plane.distance.set(-15)                     # 15 mm below the top face
plane.ok()
trim.reverse_direction.click()              # keep the other half
trim.settings.tolerance.set(0.02)
trim.footer.ok()
```

## Notes

- `Escape` cancels the whole command. Popup menus are dismissed by clicking
  the dialog title bar, which is what `TrimMenu.close()` does.
- `Select Body`, `Select Face or Plane` rows show a viewport HUD while active;
  use `trim.hud` to inspect or change the selection filter.
- The `Specify Plane` plane constructor icon can take several seconds to
  bring up the Plane window; `TrimPlaneDialog.open()` waits up to 30 s.
