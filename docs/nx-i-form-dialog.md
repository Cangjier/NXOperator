# NX 2606 I-Form dialog objects

`op.open_iform()` returns an `IFormDialog` for the NX 2606 **Surface → Edit →
I-Form** command (also reachable with Ctrl+Space `I-Form`).  Everything is real
UI automation: OCR finds labels, the pointer/keyboard performs the actions.  No
NX SDK / NXOpen is imported.

The I-Form dialog is a separate 322 px wide window docked at the right edge of
the 1832×1026 screen, titled `I-Form`.  Its groups, top to bottom:

| Group | Object | Controls |
|---|---|---|
| Face | `dialog.face` | `select` (`Select Face (n)`), `hud` (`Single Face` rule dropdown + `...` options), `results` / `settings` / `reference` tabs (`show_results()` / `show_settings()` / `show_reference()`, `tab()`, `found()`), `use_face_finder` / `select_symmetric` / `select_offset` checkboxes, `reference_choice` (Absolute - Work Part / Absolute - Displayed Part / WCS - Displayed Part / New CSYS) |
| Iso Curve | `dialog.iso_curve` | `direction` (U / V), `location` (Uniform / Through Points / Between Points), `number` (number of iso curves), `fold` (`expand()` / `collapse()` / `expanded()`) |
| Iso Curve Shape Control | `dialog.shape` | `insert_handle` (Uniform / Through Points / Between Points), `number` (handle count), `select_iso_curves` (`Select Iso Curves (n)`, `select_at(x, y)` / `clear()`), `edit_iso_curves` (toggle row, icon at the right end), `linear_transition`, `move_handle_along_curve`, `direction_fold` + `direction` radio group (WCS / View / Vector / Plane / Normal) |
| Surface Shape Control | `dialog.surface_shape` | radio group Local / Global (`select(name)`, `selected()`) |
| Boundary Constraint | `dialog.boundary` | `apply_to_all`, `u_min` / `u_max` / `v_min` / `v_max` = G0 (Position) / G1 (Tangent) / G2 (Curvature) / Free (No Constraint), `expand()` / `collapse()`, `constraints()` |
| Settings | `dialog.settings` | `keep_parameterization`, `extraction_method` (Original / Minimum Bounded / Fit to Boundary), `extract_tolerance`, `expand()` / `collapse()`, `values()` |
| Microposition | `dialog.microposition` | `rate` (checkbox + slider, `Rate: nn%`), `step_value` (numeric + `-` / `+`), `expand()` / `collapse()`, `values()` |
| Footer | `dialog.footer` | `ok()`, `apply()`, `cancel()` |
| Title bar | `dialog.dialog_options` | gear menu (`open_menu()`), `undo()`, `help_icon()`, `close()`; gear items: Dialog Options, Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help (F1) |

The dialog content is scrollable.  Expanding several groups pushes rows below
the visible area; `dialog.scroll_to_top()` / `dialog.scroll_to_bottom()` scroll
the docked panel and the group helpers scroll automatically when their header
is not drawn.  `dialog.values()` reads every group's state (without scrolling
first; call the group `expand()` methods for rows that are off-screen).

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dialog = op.open_iform()

dialog.face.select_at(620, 380)          # pick a B-surface face
dialog.face.show_results()               # Results tab
dialog.face.found()                      # e.g. ['Offset']
dialog.face.show_settings()              # Use Face Finder / Select Symmetric / Select Offset
dialog.face.show_reference()
dialog.face.reference_choice.set_mode("Absolute - Work Part")

dialog.iso_curve.direction.set_mode("V")
dialog.iso_curve.location.set_mode("Through Points")   # Number row disappears
dialog.iso_curve.location.set_mode("Between Points")   # Specify Point (n) row appears
dialog.iso_curve.location.set_mode("Uniform")
dialog.iso_curve.number.set(5)

dialog.shape.insert_handle.set_mode("Between Points")  # Specify Point (n) row appears
dialog.shape.insert_handle.set_mode("Uniform")
dialog.shape.select_iso_curves.select_at(850, 445)      # Select Iso Curves (1)
dialog.shape.edit_iso_curves.click()                   # toggle iso curve edit mode
dialog.shape.linear_transition.enable()
dialog.shape.move_handle_along_curve.enable()
dialog.shape.direction_fold.expand()
dialog.shape.direction.select("Normal")

dialog.surface_shape.select("Local")
dialog.boundary.expand()
dialog.boundary.u_min.set_mode("G1 (Tangent)")
dialog.settings.expand()
dialog.settings.extraction_method.set_mode("Minimum Bounded")
dialog.settings.extract_tolerance.set(0.02)
dialog.microposition.expand()
dialog.microposition.rate.enable()
dialog.microposition.step_value.set(0.5)

dialog.footer.apply()                    # stays open
dialog.footer.ok()                       # closes the command
```

## Behaviour notes

* The viewport face HUD (`dialog.face.hud`) shows only one rule, `Single Face`;
  `filter()` reads it, `rules()` returns `("Single Face",)`, `options()` opens
  the HUD `...` window when NX offers one.
* The `Results` tab lists faces found by the face finder (with the fixture used
  for the manual: `Offset`).  `face.tab()` reports which tab is showing by its
  content, because OCR sometimes merges the three tab labels into one line.
* `Number` rows exist twice (Iso Curve and Iso Curve Shape Control).  The
  objects resolve them by group boundaries, so hiding one Number row does not
  shift the other.
* `Edit Iso Curves` is a toggle row; the clickable icon is at the right end of
  the row.  With it active, curve/iso-curve edits are accepted in the viewport.
* `Iso Curve`/`Insert Handle` modes `Through Points` / `Between Points` add a
  `Specify Point (n)` row and remove the `Number` row; `Between Points` keeps
  `Number`.
* `Rate` is a checkbox with a `Rate: nn%` label and a slider; `slider_center()`
  and `drag_slider(dx)` operate the slider, `value()` reads the percentage.
* The `Direction` fold (handle direction) is collapsed by default; the radio
  group is found between its header and `Surface Shape Control`.
* **Enter in a numeric field commits and closes the dialog** (NX treats Enter
  as the default OK).  `IFormGroupValue.set()` / `IFormValue.set()` commit with
  Enter because that is how the other NX dialogs commit fields; when you want
  to keep the dialog open after an edit, set the field and then click another
  control (the manual capture clicks the title bar) instead of pressing Enter.
* `Apply` creates/updates an **IForm** feature in the Part Navigator
  (`I-FORM` type) and clears the face selection; `OK` applies and closes,
  `Cancel` discards the pending change.
* `dialog.exists()` / `dialog.refresh()` tolerate NX hiding and re-creating the
  docked window while the command initialises.
