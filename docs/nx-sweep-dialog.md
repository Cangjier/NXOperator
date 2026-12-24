# NX 2606 Sweep Along Guide dialog objects

`op.open_sweep_along_guide()` returns a `SweepDialog` for the NX 2606
**Sweep Along Guide** command (Surface ribbon > Construct > Swept, or
Ctrl+Space command search `Sweep along Guide`).  Every control is an object
and every action is real mouse/keyboard input located through OCR.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
sweep = op.open_sweep_along_guide()

sweep.select_section(932, 545)         # pick the Section curve; MB2 advances
sweep.select_guide(1056, 460)          # pick the Guide curve; preview appears
sweep.offsets.set_first(0)             # First Offset  (mm)
sweep.offsets.set_second(0)            # Second Offset (mm)

sweep.boolean.set_mode("Unite")        # None / Unite / Subtract / Intersect
sweep.boolean.target_count()           # target row appears for the booleans
sweep.boolean.clear_target()
sweep.boolean.set_mode("None")

sweep.settings.expand()
sweep.settings.set_body_type("Solid")  # Solid / Sheet
sweep.settings.set_chaining_tolerance(0.009)
sweep.settings.set_distance_tolerance(0.010)
sweep.settings.collapse()

sweep.preview.checked()
sweep.preview.set_checked(True)
sweep.footer.show_result()
sweep.footer.apply()
sweep.footer.ok()                       # or .cancel()
```

## Groups and methods

### `section` / `guide` — `SweepSelection`

Both groups expose the same object.  `section` is under the `Section` header,
`guide` under the `Guide` header; each wraps its `Select Curve (n)` row.

| Method | Meaning |
|---|---|
| `row()` | OCR line of the selection row |
| `count()` | selected curve count from `(n)` |
| `activate()` | click the row to make it the active picker |
| `select_at(x, y, *, accept=False)` | click a curve at screen `(x, y)` and return the new count |
| `accept_pick()` | middle-click the viewport to accept the chain pick |
| `clear()` | click the row's clear control |
| `hud_filter()` | current viewport selection rule, e.g. `Infer Curves` |

`select_at` does not activate the row automatically when the dialog has
already advanced to it.  `SweepDialog.select_section(x, y)` activates the
Section row, picks and sends MB2; `SweepDialog.select_guide(x, y)` activates
the Guide row and picks **without** MB2.

> **MB2 is also OK.**  On NX 2606 the middle mouse button accepts the current
> chain *and* acts as the command's OK once Section and Guide produce a valid
> preview: pressing it after the Guide pick commits the feature and closes the
> dialog.  Use MB2 only to leave the Section row; clicking the Guide curve is
> enough to build the preview and keep the dialog open.

### `offsets` — `SweepOffsets`

`first` / `second` are `TrimValue` objects.

| Method | Meaning |
|---|---|
| `first_offset()` / `second_offset()` | current values in mm |
| `set_first(value)` / `set_second(value)` | type a value; Tab commits the value-entry popup |
| `values()` | `{"first": ..., "second": ...}` |

NX keeps the value-entry popup focused after Enter for the offset fields; the
object sends Tab to commit them.

### `boolean` — `SweepBoolean`

| Method | Meaning |
|---|---|
| `mode()` / `open_menu()` | current Boolean and its dropdown (`None`, `Unite`, `Subtract`, `Intersect`, `Show Shortcuts`) |
| `set_mode(name)` | choose a Boolean mode |
| `has_target()` / `target_count()` | the conditional `Select Body (n)` row |
| `select_target(x, y)` / `clear_target()` | pick / clear the target body |

The three boolean modes are disabled while the part has no solid body; they
become selectable once a target body exists.  Selecting Unite, Subtract or
Intersect adds the `Select Body (n)` row under the `Boolean` row.

### `settings` — `SweepSettings`

| Method | Meaning |
|---|---|
| `expanded()` / `expand()` / `collapse()` | the Settings group |
| `body()` / `set_body_type("Solid"\|"Sheet")` | Body Type |
| `chaining()` / `set_chaining_tolerance(value)` | Chaining Tolerance (mm) |
| `distance()` / `set_distance_tolerance(value)` | Distance Tolerance (mm) |
| `values()` | all three at once |

### `preview` — `SweepCheck`

`checked()` / `set_checked(bool)` / `toggle()`.  The Preview box keeps a blue
outline when empty, so the state is read from the teal tick pixels (the OCR
label alone loses the check glyph).

### `footer` — `SweepFooter` (from `TrimFooter`)

`preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`,
`cancel()`.

### `dialog_options` — `SweepDialogOptions`

| Method | Meaning |
|---|---|
| `open_menu()` | gear menu: `Sweep Along Guide (Less)`, `Sweep Along Guide (More)`, `Hide/Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)` |
| `style()` / `set_style("Less"\|"More")` | dialog style |
| `toggle_collapsed_groups()` | hide/show collapsed groups |
| `save_favorite()` / `save_favorite_as()` | favorites (`SweepFavoriteDialog`, title `Save Favorite As`) |
| `collapsed()` / `collapse()` / `expand()` | collapsed title bar |
| `reset()`, `help()`, `close()`, `close_titlebar()` | title-bar actions |
| `help_titlebar()`, `reset_titlebar()` | title-bar `?` / circular-arrow icons |

### `hud` — `SweepHud`

`filter()` returns the viewport selection rule (`Infer Curves` by default);
`options()` clicks the HUD `...` button.

### Dialog lifecycle

`open(op)`, `exists()`, `refresh()`, `focus()`, `lines()`, `text()`,
`find(needle)`, `ok()`, `apply()`, `cancel()`, `set_boolean(mode)`,
`set_body_type(mode)`.

## Observed behaviour

- The Section pick is a curve **chain**; the `Infer Curves` rule follows the
  whole closed loop from one click.
- A coplanar Section and Guide string is rejected with
  `Coplanar section and guide strings.` — the guide must leave the section
  plane (a 3D spline is used in the fixture).
- The guide chain must intersect the Section; otherwise the sweep has no
  anchor for the section position.
- The command is not on the Home ribbon of this build; it is the `Swept`
  button on the Surface ribbon or the Ctrl+Space search item.
