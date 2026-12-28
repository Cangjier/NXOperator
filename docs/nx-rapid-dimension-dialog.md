# NX 2606 PMI Rapid Dimension dialog objects

`op.open_rapid_dimension()` returns a `RapidDimensionDialog` for the NX 2606
**PMI > Dimension > Rapid** command.  Every control is a real UI action: OCR
finds the labels, the pointer clicks the controls, pixels are probed on a real
screen capture, and no NX SDK or journal is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dlg = op.open_rapid_dimension()
dlg.measurement.set_method("Horizontal")
dlg.references.pick_first(445, 470)      # first edge of the box
dlg.references.pick_second(986, 700)     # second edge
dlg.origin.pick(300, 500)                # Specify Location
dlg.footer.close()
```

The command is the left-most icon of the three-icon **Rapid / Linear / Radial**
cluster in the PMI ribbon's **Dimension** group.  `open_rapid_dimension()`
clicks the PMI tab first (or activates the PMI application through the
title-bar dropdown), then clicks the Rapid icon above its OCR label.  The docked
dialog is 322 px wide on the 1832x1026 documentation desktop; NX can move it
left when its settings window opens, so every method reads `window.rect` live.

## Dialog layout (NX 2606)

| Group | Controls |
| --- | --- |
| `References` | `Select First Object`, and `Select Second Object` for the two-reference Methods.  A green tick marks a satisfied slot, the red asterisk marks the next required slot, and the orange row background marks the active picker. |
| `Origin` | `Specify Location` (pick the dimension origin), `Place Automatically` (checkbox).  The location row is grey until the references are satisfied. |
| `Orientation` | `Lock Plane` (checkbox); `Alternate Plane` when unlocked, `Project onto Plane` once `Lock Plane` is on; `Specify Plane` (plane picker). |
| `Associated Objects` | `Select Object (n)`: the n picked reference objects; the count follows the reference picks. |
| `Measurement` | `Method` combo: `Inferred`, `Horizontal`, `Vertical`, `Point-to-Point`, `Perpendicular`, `Cylindrical`, `Angular`, `Radial`, `Diametral`, then the `Show Shortcuts` menu item. |
| `Settings` | `Settings` (opens the `Rapid Dimension Settings` window) and `Select Dimension to Inherit` (arm the row, then click an existing dimension). |
| Footer | `Close` only - the command has no OK / Apply. |

Title-bar gear: `Rapid Dimension (More)`, `Rapid Dimension (Less)`,
`Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`,
`Help (F1)`.  The circular-arrow button next to the gear is Reset.

The `Rapid Dimension Settings` window (597 px wide, titled
`Rapid Dimension Settings`) has a tree with `Lettering`, `Line/Arrow`,
`Prefix/Suffix`, `Stacking`, `Tolerance`, `Dual`, `Jog`, `Narrow`,
`Dimension Line`, `Text`, `Reference`, `Inherit`, a property pane on the right
and a `Close` button.  Its gear menu holds `Hide Collapsed Groups`,
`Dialog Options` and `Help`.

## Method behaviour (observed)

* `Inferred` / `Diametral` / `Radial` accept one reference; the dialog then
  prompts `Specify origin`.
* `Horizontal` / `Vertical` / `Point-to-Point` / `Perpendicular` / `Angular` /
  `Cylindrical` add a second `Select Second Object` row.  After a reference the
  next slot is armed automatically; after both, the status bar changes to
  `Specify origin` once the pointer moves.
* Clicking the origin on the dimension plane creates the dimension and the
  dialog returns to `Select first object`.
* With `Place Automatically` cleared the origin click is required.  With it
  selected the second reference click creates the dimension at an automatically
  chosen origin.  Ticking / unticking it works while the dialog is idle; while
  a pick is pending the checkboxes do not react until the pick is cancelled.
* `Radial` creates `R<radius>`, `Diametral` creates `ON<diameter>` (`Ø`),
  `Angular` creates `<angle>°`.
* `Lock Plane` switches the second orientation row to `Project onto Plane`;
  `Alternate Plane` cycles the dimension plane, `Specify Plane` opens the plane
  picker.

## Objects

| Object | Methods |
| --- | --- |
| `dlg.references` | `rows()`, `row_count()`, `first`, `second`, `second_exists()`, `selected_count()`, `pick_first(x, y)`, `pick_second(x, y)` |
| `RapidReferenceRow` | `line()`, `exists()`, `state()` (`selected` / `required` / `active`), `selected()`, `required()`, `active()`, `pick(x, y)` |
| `dlg.origin` | `line()`, `place_line()`, `specify_location()` (armed?), `pick(x, y)`, `place_automatically()`, `set_place_automatically(bool)` |
| `dlg.orientation` | `lock_plane()`, `set_lock_plane(bool)`, `alternate_plane()`, `specify_plane()` |
| `dlg.associated` | `line()`, `count()`, `select(x, y)` |
| `dlg.measurement` | `label_line()`, `method()`, `methods()`, `open_menu()`, `set_method(name)`, `show_shortcuts()` |
| `dlg.settings` | `line()`, `inherit_active()`, `inherit_dimension(x, y)`, `open()` -> `RapidDimensionSettings` |
| `dlg.dialog_options` | `open_gear()`, `items()`, `click_item(label)`, `hide_collapsed_groups()`, `show_collapsed_groups()`, `reset()`, `help()`, `collapse()`, `close()` |
| `dlg.footer` | `close()`, `exists()` |
| `dlg` | `exists()`, `refresh()`, `lines()`, `text()`, `has(label)`, `status()`, `groups()`, `group_children(name)`, `group_open(name)`, `expand_group(name)`, `collapse_group(name)`, `row_state(line)`, `checkbox(label)`, `set_checkbox(label, bool)`, `open_settings()`, `close()` |
| `RapidDimensionSettings` | `exists()`, `lines()`, `text()`, `tree_items()`, `select(name)`, `properties()`, `open_gear()`, `close()` |

`status()` reads the bottom status bar: `Select first object for rapid
dimension...`, `Select second object for rapid dimension`,
`Specify origin`, `Select dimension to inherit settings from`.

## Notes

* Reference picks are real viewport clicks; use coordinates on the shown
  geometry (a 1-2 px edge needs the exact edge coordinate).  After a pick,
  allow ~1.5 s and, for the second reference, let the pointer move once so NX
  refreshes the status bar.
* The tick / required / active state and the checkboxes are read from colour
  pixels of the dialog capture (green tick, red asterisk, orange active row,
  teal checkbox tick), so they do not depend on the OCR glyphs.
* The command creates a dimension on the click in the graphics window; there
  is no OK button.  `Close` ends the command.
