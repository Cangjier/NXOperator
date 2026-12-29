# NX 2606 Studio Surface dialog objects

`op.open_studio_surface()` returns a `StudioSurfaceDialog` for the NX 2606
**Studio Surface** command (Surface ribbon > Base > Studio Surface, or the
Ctrl+Space command search `Studio Surface`).  Every control is an object and
every action is real mouse/keyboard input located through OCR.  No NX SDK is
used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
ss = op.open_studio_surface()

ss.sections.select_at(700, 870)      # Select Curve (n)
ss.sections.add_new()                # Add New Section (+)
ss.sections.select_at(700, 585)
ss.sections.toggle_list()            # Section List
ss.sections.list_names()             # ['Section 1', 'Section 2']

ss.guides.select_at(610, 760)        # Select Curve (n)
ss.guides.add_new()                  # Add New Guide (+)
ss.guides.select_at(895, 760)
ss.guides.add_new()
ss.guides.select_at(1180, 760)
ss.guides.toggle_list()
ss.guides.list_names()               # ['Guide 1', 'Guide 2', 'Guide 3']

ss.continuity.first_section.set_mode("G1 (Tangent)")
ss.continuity.first_section.face_exists()    # True: Select Face (0) row
ss.continuity.apply_to_all.enable()
ss.continuity.values()

ss.output.expand()
ss.output.alignment.set_mode("Arc Length")   # Parameter / Arc Length / By Points
ss.output.switch_strings.click()

ss.settings.expand()
ss.settings.body_type.set_mode("Sheet")      # Solid / Sheet
ss.settings.rebuild.set_mode("None")         # None / Degree and Tolerance / Auto Fit
ss.settings.expand_tolerance()
ss.settings.tolerance.values()               # G0 / G1 / G2 / Intersection

ss.preview.set_checked(True)
ss.footer.show_result()
ss.footer.apply()                    # create the feature, keep the dialog open
ss.footer.ok()                       # create and close
ss.footer.cancel()

ss.dialog_options.open_menu()        # title-bar gear menu
ss.dialog_options.reset()
ss.hud.rule()                        # Infer Curves
ss.hud.open_rule_menu()              # the ten curve rules
```

## Groups and methods

### `sections` / `guides`

| Object | Values / methods |
|---|---|
| `.pick` | the `Select Curve (n)` row: `count()`, `activate()`, `clear()` (the X), `select_at(x, y)` |
| `.origin_curve` | `Specify Origin Curve` row (`select_at(x, y)`); the first row is the Section origin, the second the Guide origin |
| `.list` / `toggle_list()` / `list_names()` | the `Section List` / `Guide List`: `Section 1..n`, `Guide 1..n` (a pending string shows as `New`) |
| `.add_new()` | click the (+) of `Add New Section` / `Add New Guide` |

Picking a curve must first make the row active: `select_at` clicks the left
part of the row and then the curve in the viewport and waits for the count to
change.  `Add New Section` / `Add New Guide` creates a new empty string and
makes it active (and the count returns to 0).  `clear()` clicks the X at the
right of the row and clears the active string.

### `continuity`

`apply_to_all` (checkbox) plus four rows: `first_section`, `last_section`,
`first_guide`, `last_guide`.  Each row has `value()` / `set_mode()` with
`G0 (Position)` (default), `G1 (Tangent)`, `G2 (Curvature)`.  After a row is
set to G1 or G2 a `Select Face (n)` row appears directly below it:
`face_exists()`, `face_count()`, `select_face_at(x, y)`.
`set_all(mode)` ticks Apply to All and sets the four rows.
`flow_direction` is the `Flow Direction` dropdown.

### `output` - Output Surface Options

| Object | Values |
|---|---|
| `alignment` | `Parameter` (default), `Arc Length`, `By Points` |
| `transition_control` | `None`, `Normal to End Sections`, `Normal to All Sections` (no guides); `None`, `Cubic`, `Linear and Blend` (guides) |
| `switch_strings` | button; swaps the Section and Guide strings (enabled when guides exist) |

`expand()` / `collapse()` / `expanded()` operate the group.

### `settings`

| Object | Values |
|---|---|
| `body_type` | `Solid` (default), `Sheet` |
| `split_output` | checkbox `Split Output along Boundary Curves`; the `Sections` / `Guides` tabs choose the split direction |
| `single_selection` | group with `Sections` / `Guides` checkboxes |
| `rebuild` | `None` (default), `Degree and Tolerance`, `Auto Fit` |
| `tolerance` | group: `G0 (Position)` 0.010 mm, `G1 (Tangent)` 0.500, `G2 (Curvature)` 0.5000, `Intersection` 0.010 mm |

`settings.expand()` / `.collapse()` / `.expanded()` operate the group;
`expand_tolerance()` / `collapse_tolerance()` / `tolerance_expanded()` the
Tolerance sub-group; `values()` returns a dict (tolerance rows included when
the sub-group is open).

### `footer` - StudioSurfaceFooter

`preview.set_checked()` / `preview.checked()` and the footer methods
`show_result()`, `apply()` (creates the feature and keeps the dialog open),
`ok()` (creates and closes), `cancel()` (closes without creating).

### `dialog_options` - StudioSurfaceDialogOptions

The title-bar gear menu holds: `Studio Surface (Less)`,
`Studio Surface (More)`, `Hide Collapsed Groups`, `Save Favorite`,
`Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.
`reset()` restores the defaults and clears the selections.
`save_favorite_as()` opens the standard `Save Favorite As` window
(`StudioSurfaceFavoriteDialog`).

### `hud` - StudioSurfaceHud

The viewport HUD shows the curve rule dropdown (`Infer Curves`) and a `...`
options button.  `hud.rule()` returns the current rule and
`hud.open_rule_menu()` the popup rows.  The ten rules, in NX 2606 order:
`Single Curve`, `Connected Curves`, `Tangent Curves`, `Feature Curves`,
`Face Edges`, `Feature Intersection Edges`, `Sheet Edges`,
`Region Boundary Curves`, `Curves in Group`, `Infer Curves`.

## Observed behaviour (NX 2606, 1832x1026)

- Fixture: two 3D lines as Section strings (along X at y = 0 and y = 50) and
  three 3D lines as Guide strings (at x = 0, 50, 100), sharing their end
  points.
- The panel is docked at the right edge and is **scrollable**: expanding
  several groups pushes rows below the visible area, so OCR only sees the rows
  currently drawn (`read_lines` filters the full-screen OCR to the panel
  rectangle).
- `Add New Section` after an empty string and an invalid string raise NX's
  `Some section is not G0 or bad.` / `Some guide is not G0 or bad.` message
  box; `StudioSurfaceDialog.alert()` returns its text and
  `dismiss_alerts()` presses OK.
- With the default all-G0 continuity the continuity rows are enabled, and a
  G1 row inserts its `Select Face (0)` row.
- `Transition Control` and `Flow Direction` were shown greyed (disabled) for
  the tested two-section/three-guide network; the displayed values were
  `Normal to End Sections` and `Not Specified`.  `Switch Strings` was enabled.
- `Preview` is checked by default; `Show Result` forces a preview.  `Apply`
  creates the Studio Surface feature and keeps the dialog open; `OK` closes
  the dialog after creating the feature.
- `Add New Section` / `Add New Guide` (+) is the small round button at the
  right end of the row; clicking its centre (`window.rect.x + 297`) works,
  clicking slightly right of it does not.
