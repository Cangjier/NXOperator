# NX 2606 Intersection Curve dialog objects

`op.open_intersection_curve()` returns an `IntersectionCurveDialog` wrapping
the NX 2606 **Intersection Curve** command (Curve ribbon tab, Derived group,
`Intersection Curve` button: *Menu: Insert -> Derived Curve -> Intersection
Curve*).  Every operation is real UI input through `NXOperator`; no NXOpen or
kernel API is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
curve = op.open_intersection_curve()         # opens the command if needed
curve.set1.face.pick(1080, 700)              # Set 1: one sphere face
curve.set2.face.pick(1080, 380)              # Set 2: the block (Body Faces -> 6 faces)
curve.settings.set_advanced_curve_fit(True)
curve.settings.set_method("Auto Fit")
curve.footer.ok()                            # create and close
```

The dialog is a 322 px wide docked window titled `Intersection Curve` (402 px
tall in the default state on the 1832x1026 screen; 368 px when a set is
collapsed; it grows as Settings / Advanced Curve Fit rows appear, up to
538 px for Auto Fit).

## Set 1 / Set 2

`curve.set1` and `curve.set2` are `IntersectionSet` objects (the dialog shows
two identical groups, `Set 1` above `Set 2`):

- `face` is an `IntersectionFace` (`PickComponent` subclass) for that set's
  `Select Face (n)` row.  The picker API is shared with the other pickers:
  `activate()`, `count()`, `is_set()`, `select_at(x, y)`,
  `deselect_at(x, y)` (Shift+MB1), `toggle_at(x, y)`, `clear()` (click empty
  viewport space), `pick(x, y)` (alias of `select_at`), `rule()`,
  `set_rule(name)`, `hud()`.
- The viewport HUD of either picker offers the seven standard face rules
  (`INTERSECTION_FACE_RULES`): `Single Face`, `Tangent Faces`,
  `Adjacent Faces`, `Feature Faces`, `Body Faces`, `Region Faces`,
  `Tangent Region Faces`.  `hud().open_menu()` exposes the menu rows and
  `hud().rules()` returns their canonical names.
- Picking the first set does **not** advance to the second: the same picker
  stays active and more clicks keep adding to Set 1.  Activate
  `curve.set2.face.activate()` before picking the second set.  The rule is
  remembered by NX between invocations (the fixture used `Body Faces` to
  take all six block faces with one click; `Single Face` was also verified).
- `keep_selected` (`IntersectionCurveCheck`) is the group's `Keep Selected`
  check box: `checked()`, `set_checked(state)`,
  `curve.set1.set_keep_selected(True)`.
- `plane` is an `IntersectionPlane` for the `Specify Plane` row.  Its
  `activate()` clicks the plane icon at the right end of the row (status bar:
  `Select objects to define plane`, viewport HUD for the defining object) and
  `pick_at(x, y)` activates then picks a planar face, which defines the plane
  in place (the row then shows a green tick and the dialog's object type drop
  down reads `Inferred`).  The set is either faces or a plane.
- `count()`, `is_set()`, `pick(x, y)`, `clear()`, `rule()`, `set_rule(name)`
  forward to the face picker; `set_plane_at(x, y)` forwards to the plane.

A non-empty intersection reports `N Intersection Curves found` in the status
bar and enables OK / Apply; an empty one reports `No Intersection Curve
found` and keeps OK / Apply disabled.  On the fixture (sphere D80 at the
origin plus a 100x60x40 block from (-50,-30,10) with its 6 faces in Set 2)
NX found 4 intersection curves.

## Settings

`curve.settings` is an `IntersectionCurveSettings` object backed by the
folded `Settings` group:

- `expand()` / `collapse()` on the group; `associative` and
  `advanced_curve_fit` are `IntersectionCurveCheck` objects with the
  `checked()` / `set_checked()` API, plus convenience accessors
  `associative_checked()`, `set_associative(bool)`,
  `advanced_curve_fit_checked()`, `set_advanced_curve_fit(bool)`.
- `distance_tolerance` (`TrimValue`, `tolerance_value()` /
  `set_distance_tolerance(value)`): NX default `0.010 mm`.  The row is shown
  directly in Settings while Advanced Curve Fit is off, and is replaced by
  the Method fields when it is on (the Method `Degree and Tolerance` and
  `Auto Fit` show their own `Distance Tolerance` row).  A non-numeric entry
  (for example `abc`) is rejected inline: status bar
  `Distance Tolerance: Incorrect entry ('abc')`.
- `method` (`TrimChoice`, `method_mode()` / `set_method(name)`) is shown when
  Advanced Curve Fit is checked.  The three observed choices
  (`INTERSECTION_FIT_METHODS`) each reveal their own fields:
  - `Degree and Segments`: `degree` (default 7), `segments` (default 1)
  - `Degree and Tolerance`: `degree`, `distance_tolerance`
  - `Auto Fit`: `minimum_degree` (5), `maximum_degree` (7),
    `maximum_segments` (1), `distance_tolerance`
  Each numeric field is a `TrimValue` with `value()` / `set(value)` and a
  convenience accessor (`degree_value()` / `set_degree(value)`, and likewise
  `segments`, `minimum_degree`, `maximum_degree`, `maximum_segments`).
- `values()` returns a dict of the current state (missing rows are None).

## Preview, Footer

- `curve.preview` is the `Preview` check box (`checked()`, `set_checked()`).
- `curve.footer` (`IntersectionFooter`, a `TrimFooter`) provides `ok()`,
  `apply()` and `cancel()` (also `curve.ok()`, `curve.apply()`,
  `curve.cancel()`).  `OK` creates the feature and closes; `Apply` creates
  the feature and keeps the dialog open with the selections still in place;
  `Cancel` closes without creating.  `Ctrl+Z` removes a created feature in
  one step.

## Dialog options

`curve.dialog_options` (`IntersectionDialogOptions`) exposes the title-bar
gear menu and Help / Close:

- `open_menu()` returns an `IntersectionCurveMenu` whose rows are
  `Intersection Curve (Less)`, `Intersection Curve (More)`,
  `Hide Collapsed Groups`, `Save Favorite` (disabled until a favourite
  exists), `Save Favorite As...`, `Collapse Dialog`, `Reset` and `Help`
  (F1) — `INTERSECTION_GEAR_ITEMS`.
- `style()` / `set_style("Less" | "More")`: Less hides the `Settings` group
  and the `Specify Plane` rows; More restores them.
- `save_favorite_as()`: the dialog collapses and the status bar asks
  `Enter new favorite name`; the helper returns the dialog after the prompt
  appears.
- `reset()`, `help()`, `collapse()`, plus the inherited `TrimDialogOptions`
  helpers.

## Opening the command

`IntersectionCurveDialog.open(op)` uses the Curve ribbon tab (`Curve` tab
then the `Intersection Curve` button at the Derived group).  The command
search (`Ctrl+Space`, `Intersection Curve`) lists the command, but its
result row did not activate the command reliably in NX 2606, so the ribbon
is used.  The dialog's message box (`No intersection found.`) shares the
`Intersection Curve` title but is 244 px wide; the open helper ignores it
and only matches the 322 px dialog.
