# NX 2606 Curve on Surface dialog objects

`nxoperator.curve_on_surface` wraps the NX 2606 **Curve on Surface** command
(`Curve` ribbon tab → `Base` group). All methods drive the real UI with
OCR/pixel reading and mouse/keyboard input; no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
cos = op.open_curve_on_surface()          # Curve tab -> Base -> Curve on Surface
cos.face.select_at(1000, 650)             # Select Face (0) -> (1)
cos.points.select_at(900, 620)            # Specify Points (0) -> (1)
cos.points.add(960, 540); cos.points.add(1040, 480)
cos.settings.expand()
cos.settings.set_advanced_curve_fit(True)
cos.settings.method.set_mode("Auto Fit")
cos.settings.set_minimum_degree(5); cos.settings.set_maximum_degree(7)
cos.settings.set_maximum_segments(3)
cos.footer.ok()                            # creates the curve on surface feature
```

## Command entry

* Ribbon: `Curve` tab → `Base` group → **Curve on Surface** button (icon at
  window-relative `(330, 92)` on the 1832×1026 desktop).
* Ctrl+Space command search with **Curve on Surface** lists it under
  Commands (together with *Blend Curve on Surface*); the first search of a
  freshly started session may show an empty popup before results load.
  `CurveOnSurfaceDialog.open()` clicks the ribbon button.
* The dialog is a 322 px wide right-docked window titled *Curve on Surface*.
  After `Save Favorite As...` the dialog title becomes the favorite name;
  `find_curve_on_surface_window()` still locates it by OCR content.
* `exists()`, `refresh()`, `focus()`, `read_lines()`, `find()`, `text()`,
  `capture()` and the `footer` helpers `ok()` / `apply()` / `cancel()` are on
  `CurveOnSurfaceDialog`.

## Objects

| Object | Controls |
| --- | --- |
| `header` | Command family dropdown: **Spline** (current) / **Line** / **Arc/Circle** / **Show Shortcuts** (`value()`, `items()`, `choose(name)`, `open_menu()`, `close_menu()`). Tooltip: *Creates a spline on face through specified points.* |
| `face` | `Select Face (n)` row (`count()`, `is_set()`, `activate()`, `select_at(x,y)`, `deselect_at(x,y)`, `clear()`), `hud()` |
| `face.hud()` | Rule combo with 10 rules (`current()`, `rules()`, `set_rule(name)`) and `options()` |
| `face.hud().options()` | HUD **Options** window: `chain_between()` / `set_chain_between(bool)`, `set_tangent_angle(value)` (default 0.5000), `close()` |
| `keep_selected` | **Keep Selected** check box (`checked()`, `toggle()`, `enable()`, `disable()`, `set_checked(bool)`) |
| `points` | `Specify Points (n)` row: `count()`, `activate()`, `add(x,y)`, `select_at(x,y)` (activates then picks) |
| `closed` | **Closed** check box (same check API) |
| `inferred` | `Inferred Constraint Settings` fold: `expand()`, `collapse()`, `expanded()`, `direction()`, `set_direction("Isoparametric" / "Sectional")`, `fix_tangent_checked()`, `set_fix_tangent(bool)` |
| `direction` | `Surface Parameter Direction` fold: `expand()`, `collapse()`, `reverse_u()`, `reverse_v()`, `switch_uv()` |
| `settings` | `Settings` fold: `expand()`, `collapse()`, `advanced_curve_fit_checked()`, `set_advanced_curve_fit(bool)`, `method`, `degree`, `segments`, `minimum_degree`, `maximum_degree`, `maximum_segments`, `distance_tolerance`, `angle_tolerance`, `values()`, `set_degree(v)`, `set_segments(v)`, `set_minimum_degree(v)`, `set_maximum_degree(v)`, `set_maximum_segments(v)`, `set_distance_tolerance(v)`, `set_angle_tolerance(v)` |
| `settings.method` | `Method` dropdown: `value()`, `items()`, `set_mode(name)` (`Degree and Segments` / `Degree and Tolerance` / `Auto Fit`) |
| `microposition` | `Microposition` fold: `expand()`, `collapse()`, `rate()`, `rate_checked()`, `toggle_rate()`, `handle_x()`, `drag(dx)`, `drag_to(x)`, `set_rate_by_drag(percent)` |
| `footer` | `ok()` (creates the feature, closes the dialog), `apply()` (creates the feature, keeps the dialog open), `cancel()` (closes without creating) |
| `dialog_options` | Gear menu and title-bar actions (below) |
| `point_menu` | Context menu of a placed point (below) |

### `settings.method` modes

| Method | Fields shown |
| --- | --- |
| `Degree and Segments` (default) | Degree `7`, Segments `1`, Distance Tolerance `0.010 mm`, Angle Tolerance `0.500°` |
| `Degree and Tolerance` | Degree, Distance Tolerance, Angle Tolerance |
| `Auto Fit` | Minimum Degree `5`, Maximum Degree `7`, Maximum Segments `1`, Distance Tolerance, Angle Tolerance |

Validation alerts observed in NX 2606 (`dialog.alerts()` reads the Alerts panel):

* `Distance Tolerance must be greater than or equal to 1e-05.`
* `Degree must be between 1 and 24.`
* `Curve on surface is out of tolerance` (after an invalid change)
* `Closed curve does not support tangent and curvature constraints.`
* `Cannot delete any point otherwise curve cannot survive` (only 2 points left)

`dismiss_alerts()` clicks the close `X` of a separate *Alert Dialog* window.

### Microposition

`Rate: 25%` is a check box label with a slider. Dragging the teal handle
changes the percentage; observed values: handle near the left end → `2%`,
a little right → `10%`, default position → `25%`, right end → `100%`.
`handle_x()` finds the handle from a screenshot; `drag(dx)` / `drag_to(x)`
drag it and return the new rate.

### `dialog_options` (gear menu + title bar)

`open_menu()` returns a `CurveOnSurfaceMenu`; `style()` returns `Less` or
`More`; `set_style("Less" | "More")` clicks `Curve on Surface (Less)` /
`(More)`:

* **More** shows Face, Spline Constraints, Inferred Constraint Settings,
  Surface Parameter Direction, Settings, Microposition.
* **Less** hides the last four groups (dialog height 434 → 326 px).

Other menu items / helpers:

* `Curve on Surface (Less)` / `(More)` — dialog density.
* `Hide Collapsed Groups` ↔ `Show Collapsed Groups` — `toggle_collapsed_groups()`.
* `Save Favorite` — `save_favorite()`.
* `Save Favorite As...` — `save_favorite_as()` → `CurveOnSurfaceFavoriteDialog`
  (`set_name`, `set_description`, `level`, `set_level`, `ok`, `cancel`).
  Saving under an existing name opens a second confirmation window
  (`Yes` / `No`); `ok()` accepts the overwrite. After saving, the dialog is
  retitled to the favorite name and the favorite appears in the gear menu.
* `Collapse Dialog` ↔ `Expand Dialog` — `collapse()`, `expand()`, `collapsed()`.
* `Reset` — `reset()` restores the default dialog layout/options; observed on
  NX 2606 it reduces the dialog to the Face + Spline Constraints groups while
  keeping the current face/point picks.
* `Help` / `Help (F1)` — `help()`.
* Title bar: `undo_titlebar()` clicks the Undo arrow (first click ends the
  point-picking step and hides the preview; a second click clears the points
  and returns to face selection), `help_titlebar()` (`?`) and
  `close_titlebar()` (`X`).

### Face picker HUD

`face.hud().current()` shows the active rule. `rules()` opens the combo and
returns the 10 rules (menu closed afterwards):

`Single Face`, `Tangent Faces`, `Adjacent Faces`, `Feature Faces`,
`Body Faces`, `Region Faces`, `Tangent Region Faces`,
`Boss or Pocket Faces`, `Rib Faces`, `Slot Faces`.

`set_rule(name)` selects one through the combo. `options()` opens the HUD
`...` **Options** window with `Chain Between` and
`Tangent Angle (Degrees)` 0.5000 + `Close`. While this Options window is open
NX hides the Curve on Surface window; it returns after `close()`, and
`CurveOnSurfaceDialog.open()` closes a stray Options window first.

### Point context menu (`point_menu`)

Right-click a placed point in the viewport:

```python
menu = cos.point_menu.open(900, 620)   # CurveOnSurfaceContextMenu
menu.items                              # canonical items
menu.choose("Infer G1")
# or shortcuts:
cos.point_menu.infer_g1(900, 620)
cos.point_menu.infer_g2(1130, 470)
cos.point_menu.specify_tangent_magnitude(1130, 470)
op.click(1190, 430)                     # pick the tangent handle point on the face
cos.point_menu.switch_constraint(1130, 470, to="Isoparametric")
cos.point_menu.delete_point(960, 540)
```

Observed items:

* First / last endpoint: `Select from List...`, `Infer G1`, `Infer G2`,
  `Specify Tangent Magnitude`, `Switch to Isoparametric Constraint` (or
  `Switch to Sectional Constraint` after switching), `Delete Point`, plus
  `Delete G1` / `Delete G2` when those constraints exist.
* Interior point: `Select from List...`, `Delete Point` only.
* With only two points the `Delete Point` entry is no longer offered and
  forcing a deletion raises the alert *Cannot delete any point otherwise
  curve cannot survive*.
* `Infer G1`/`Infer G2` show a *Constrained Point* tooltip on hover.
* `Specify Tangent Magnitude` enters a point-on-surface pick (tangent arrow
  shown); click the face to set the magnitude.
* `Select from List...` enters NX's object-list picking mode (status: *Scroll
  to browse objects and MB1 to select object*).

## Notes on NX 2606 behaviour

* Checked check boxes often make OCR merge/misread the glyph (`Closed` →
  `cloed`/`cosoed`). `CurveOnSurfaceCheck` tolerates this and reads the state
  from the pixels inside the check box borders (the border itself is teal and
  must not be counted).
* Rows that appear after a toggle (Advanced Curve Fit → `Method`, switching
  Method → new numeric rows) need a short settle time; the wrapper waits and
  re-reads OCR until the expected rows are visible.
* `Chain Between` in the HUD Options window was greyed in the observed
  session and could not be toggled; `set_chain_between()` attempts the click
  and `chain_between()` reports the actual state.
* `Apply` creates the feature and keeps the dialog open with the current
  picks; `OK` creates the feature and closes; `Cancel` creates nothing.
