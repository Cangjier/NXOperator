# NX 2606 Sphere dialog objects

`op.open_sphere()` returns a `SphereDialog` wrapping the NX 2606 **Sphere**
command (Home → Base → More → Sphere, or `Ctrl+Space` search `Sphere`).  Every
operation is real UI input through `NXOperator`; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
sphere = op.open_sphere()                   # opens the command if needed
sphere.type.set("Center Point and Diameter")
sphere.center.point.set(0, 0, 0)            # Point dialog, WCS coordinates
sphere.dimensions.diameter.set(60)
sphere.boolean.set_mode("None")
sphere.settings.set_associative(True)
sphere.footer.apply()                       # keeps the dialog open
sphere.footer.cancel()                      # or footer.ok()
```

## Type

`sphere.type` is a `SphereType` (dropdown).  The two observed types are:

- `Center Point and Diameter`
- `Arc`

The dropdown is also the `Show Shortcuts` toggle.  `sphere.type.open_menu()`
returns the popup rows; `sphere.type.set_type(name)` (alias `set`, `set_mode`)
selects one; `sphere.type.show_shortcuts()` replaces the dropdown with the
type shortcut icons, and a gear `Reset` restores the dropdown.

After `Arc`, the `center` (`Specify Point`), `dimensions` (`Diameter`) and
`settings` (`Associative Center Point`) rows are not present.  The Arc dialog
has `arc` (`Select Arc (n)`), `Boolean`, `Show Result` and the footer.

## Center Point

`sphere.center` is a `SphereCenter` group with one row, `sphere.center.point`
(alias `sphere.center.point` is a `SpherePointRow`):

- `open_quick_menu()` / `choose_quick_method(method)` — point quick palette
  (`inferred`, `cursor_location`, `existing`, `end`, `control`,
  `intersection`, `arc_center`, `quadrant`, `on_curve`, `on_face`, `pole`,
  `spline_defining`, `shortcuts`).
- `point_dialog()` (alias `open_dialog()`) — open the standard **Point**
  dialog.
- `set(x, y, z)` — WCS coordinates through the Point dialog.

The Point dialog exposes its 15 observed methods through
`point.type.set_type(name)` / `point.type.value()`: `Inferred Point`,
`Cursor Location`, `Existing Point`, `End Point`, `Control Point`,
`Intersection Point`, `Arc/Ellipse/Sphere Center`, `Angle on Arc/Ellipse`,
`Quadrant Point`, `Point on Curve/Edge`, `Point on Face`,
`Between Two Points`, `Pole`, `Spline Defining Point`, `By Expression`.

`sphere.center.set(x, y, z)` is a shortcut for `center.point.set`.

## Dimension

`sphere.dimensions.diameter` is a `TrimValue` with `.value()` and
`.set(value)`.  `sphere.dimensions.values()` returns `{"diameter": value}`.
The `Arc` type has no Diameter row (`values()` returns `None`).

## Arc

`sphere.arc` is a `Select Arc (n)` row (`TrimSelection`), present only in the
Arc type.  It exposes `count()`, `activate()`, `select_at(x, y)` and `clear()`.
The arc's center and radius define the sphere.

## Boolean

`sphere.boolean` is a `SphereBoolean`:

- `mode()` / `set_mode(mode)` — `None`, `Unite`, `Subtract`, `Intersect`.
- `select_body_at(x, y)` — pick a target body in the viewport.
- `body_count()` / `clear_body()`.

The `Boolean` dropdown is disabled while the part has no solid body, so the
two boolean screenshots were taken with a fixture body present.  The
`Select Body` picker is activated through the body icon at the far right of
the row (as on Cone); `ConeSelection.activate()` performs that icon click.

## Settings

`sphere.settings` exposes `Associative Center Point` and `Show Result`:

- `expand()` / `collapse()`
- `associative_checked()` / `set_associative(True|False)`

The label is the full `Associative Center Point` (not `Associative Center`).
The Arc type has only `Show Result`.

## Footer and title bar

`sphere.footer` exposes `show_result()`, `ok()`, `apply()`, `cancel()`.

`sphere.dialog_options` opens the gear menu and exposes `style()` /
`set_style("Less" | "More")`, `collapse()` / `expand()`, `reset()`,
`save_favorite_as()` and the Help/Close icons.  Observed gear rows:
`Sphere (More)` / `Sphere (Less)`, `Save Favorite`, `Save Favorite As...`,
`Collapse Dialog`, `Reset`, `Help (F1)`.

## Observed defaults

- Opening the command on this build showed `Diameter = 50`.
- A gear `Reset` restored `Diameter = 100`.
- `Associative Center Point` is checked by default.
- The footer gear state was `Less` (only `Show Result` visible above the
  buttons; the full Settings group is collapsed).
- With no solid in the part the `Unite` / `Subtract` / `Intersect` rows of the
  Boolean dropdown are disabled; the menu becomes fully enabled once a body
  exists.
- `OK` with `Diameter = 0` shows the modal
  `Sphere diameter must be greater than zero.` and creates nothing.  A
  tangent Boolean (for example a diameter-60 Sphere subtracted from a
  60 mm-tall Block at mid-height) shows
  `The tool and target do not form a complete intersection or have a touch condition which will result in a region with zero wall thickness.`

## Manual capture

The manual screenshots were captured through the object API with the scripts
under `C:\Users\moodlee_106895394698\.dsh\workspaces\work-3\sphere-manual\tools\`:

- `capture_nx_ui.py` — entry, type menu, Point dialog, quick palette, the
  fixture and the Boolean-enabled menu.
- `capture_nx_ui3.py` — clean Point dialog, the 15 methods, Dimension,
  Settings, gear menu, Save Favorite As and Collapse (a clean part, no
  overlay).
- `capture_nx_ui4.py`, `capture_nx_ui5.py` — Reset, Show Result, Diameter 0
  validation and Cancel.
- `create_spheres_result.py` — result part: None / Unite / Subtract /
  Intersect / Arc (the final Subtract and Intersect parameters were adjusted
  in `create_subtract_intersect.py` to avoid the tangency warning).

The clean result part is `nx_sphere_result.prt` (Block + Cylinder fixture,
then five Sphere results).
