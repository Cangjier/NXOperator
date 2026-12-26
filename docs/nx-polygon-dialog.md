# NX 2606 sketch Polygon dialog objects

`op.open_polygon()` returns a `PolygonDialog` for the NX 2606 **Sketch**
Polygon command (Sketch **Home > Curve > More > Polygon**, also reachable
through the `Ctrl+Space` command search).  The command opens a 322 px wide
docked **Polygon** window on the right edge of a 1832x1026 screen.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Sketch")

polygon = op.open_polygon()             # via the ribbon; search is the fallback
polygon.center.set(0, 0, 0)             # Point dialog: Cursor Location XC/YC/ZC
polygon.sides.set(4)                    # Number of Sides (3..513)
polygon.size_mode.set_mode("Circumscribed Radius")
polygon.radius.set(80)                  # type Radius; NX auto-locks it
polygon.rotation.set(30)
polygon.commit()                        # Enter commits the pending polygon
polygon.close()                         # footer Close ends the command

# Two-point creation and viewport preview.
polygon = op.open_polygon()
polygon.click_center(600, 400)
polygon.click_size(720, 400)
```

All automation is real UI input (OCR, pointer, keyboard); no NX SDK or
journal is used.  The coordinates/offsets below were calibrated against
Designcenter / NX 2606.

## Parts of the dialog

- `center` and `size_point` - the two `Specify Point` rows
  (`PolygonPointRow`): `line()`, `activate()`, `pick(x, y)`, `point_dialog()`
  (the `...` button, returns a `PolygonPointDialog`), `set(x, y, z)` (open the
  Point dialog, switch to Cursor Location, type X/Y/Z and OK),
  `open_quick_menu()`, `close_quick_menu()`, `quick_menu_open()` and
  `choose_quick_method("inferred" | "cursor_location" | "existing" | "end" |
  "control" | "intersection" | "arc_center" | "quadrant" | "on_curve" |
  "on_face" | "pole" | "spline_defining" | "shortcuts")` for the icon-only
  point-method quick palette.
- `PolygonPointDialog` - the separate **Point** window opened by `...`:
  `type` (`PolygonPointType`: `value()`, `open_menu()`, `set_type(name)` over
  the 15 methods Inferred Point / Cursor Location / Existing Point / End Point
  / Control Point / Intersection Point / Arc/Ellipse/Sphere Center / Angle on
  Arc/Ellipse / Quadrant Point / Point on Curve/Edge / Between Two Points /
  Pole / Spline Defining Point / By Expression / Show Shortcuts),
  `fill_coordinates(x, y, z)` (type the WCS X / Y / Z shown under Cursor
  Location), `value()`, `set(x, y, z)`, `ok()`, `cancel()`.  The window
  remembers its last method between invocations.
- `sides` - `Number of Sides` (`PolygonSides`): `value()`, `set(n)`,
  `spin_up()`, `spin_down()`.  Valid range is **3..513**; a value outside it
  pops the window's Alerts balloon (`Number of Sides must be between 3 and
  513.`), readable with `alert_text()` and closed with `dismiss_alerts()`.
- `size_mode` - the `Size` dropdown (`PolygonSizeChoice`): `value()` returns
  `Inscribed Radius` / `Circumscribed Radius` / `Side Length`; `open_menu()`,
  `set_mode(name)`.  `Side Length` renames the `Radius` row to `Length`.
- `radius`, `rotation` - `PolygonField` rows: `value()`, `unit()` (`mm` or
  `deg`), `set(value)`, `locked()`, `lock()`, `set_locked(True/False)`,
  `toggle_lock()` and `value_menu()` (Measure..., Formula..., Function...,
  Extended Text..., Reference, recent values and Make Constant).  The square
  check box + padlock left of the label is the lock; typing a value checks it
  automatically.  The radius row's label is `Radius` or `Length` depending on
  `size_mode`.
- `settings` - the **Settings** group: `expanded()`, `expand()`, `collapse()`,
  `persistent_relation()` and `set_persistent_relation(bool)` for
  `Create Persistent Relation` (on by default).
- `footer` - the only footer button: `Close`.
- `dialog_options` (alias `options`) - the title-bar gear menu
  (`open_menu()` -> `PolygonMenu` with `Polygon (Less)` / `Polygon (More)`,
  sometimes `Hide Collapsed Groups`, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help), `save_favorite()`, `save_favorite_as()`
  (returns a `PolygonFavoriteDialog` with `set_name`, `set_description`,
  `ok`, `cancel`), `collapse()`, `expand()`, `collapsed()`, `reset()`,
  `help()`, `reset_titlebar()` (the circular undo arrow), `help_titlebar()`
  and `close_titlebar()`.
- `hud` - `hud_snap_options(x, y)` / `hud.open_snap_options(x, y)` clicks the
  in-graphics **Snap Options** HUD dropdown above the viewport origin (the HUD
  follows the view, so the button position is passed in; it was 924,235 on
  this 1832x1026 layout).
- Convenience methods: `click_center(x, y)`, `click_size(x, y)`,
  `create(center, size_point)`, `commit()`, `close()`, `cancel()`,
  `set_sides`, `set_radius`, `set_rotation`, `set_size_mode`.

## Observed NX 2606 behaviour

- The footer has **only Close** (no OK / Apply / Cancel).  A polygon is
  committed by picking the second (size) point, or by pressing Enter after
  typing Radius / Rotation for a picked center.  The dialog stays open for
  the next polygon; `Close` ends the command.  `Escape` closes the dialog
  while the command's point HUD can remain (a second Escape ends it).
- The Sides default is 6; Size defaults to Inscribed Radius 100 mm; Rotation
  defaults to 0 deg.  `Reset` restores those defaults (Settings collapses)
  without deleting already-created polygons.
- The Size dropdown offers Inscribed Radius / Circumscribed Radius / Side
  Length.  In Side Length mode the numeric row is labelled `Length` (still
  mm); Rotation stays in degrees.
- After typing a value, its lock box is checked automatically.  The padlock
  toggles that locked state; it keeps the value for following polygons.
- Radius / Rotation value menus contain Measure..., Formula...,
  f(x) Function..., Extended Text..., Reference, recent values and Make
  Constant.  `Number of Sides` has spin arrows instead.
- The Center Point and Size rows both show `Specify Point` with a `...` Point
  dialog button, an icon-only quick palette (15 point methods) and a viewport
  pick.  The Point dialog's own dropdown lists the 15 methods by name; with
  `Cursor Location` the Coordinates group shows Reference (`Absolute - Work
  Part`), X / Y / Z and Offset Option.  Coordinates are absolute WCS
  millimetres of the sketch plane.
- While the command waits for the center point, a **Snap Options** HUD
  dropdown appears above the viewport origin; it opens an icon-only snap
  options palette with a Settings row.
- `Settings > Create Persistent Relation` (on by default) makes each polygon
  create a `Polygon relation (persistent)`.  Deleting the polygons then
  reports, for example, `The operation deleted 5 persistent relations of
  these types: Polygon relation (persistent)`.
- Polygons are created with driving dimensions (e.g. Radius 120 and a Rotation
  angle dimension, or Length 75) plus constraints, so they remain editable
  and parametric in the sketch.
- The gear menu has `Polygon (Less)` / `Polygon (More)`, Hide Collapsed
  Groups (when applicable), Save Favorite, Save Favorite As..., Collapse
  Dialog, Reset and Help.  `Collapse Dialog` leaves a title-bar strip;
  double-clicking it expands the dialog.  The title bar also has undo,
  help and close icons.
- The `Save Favorite As` window has Level (`User`), Favorite name and
  Description fields with OK / Cancel.
- A `Number of Sides` outside 3..513 shows the Alerts balloon; the field keeps
  the invalid value until a valid one is typed or Reset is used.
