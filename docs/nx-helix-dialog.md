# NX 2606 Helix dialog objects

`op.open_helix()` returns a `HelixDialog` that wraps every control of the NX
2606 **Helix** command (Curve ribbon or command search `Helix`).  Everything
is real UI input: OCR locates labels, and clicks/typing go through the same
pointer and keyboard path as the rest of NXOperator.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
helix = op.open_helix()
helix.type.set_mode("Along Vector")
helix.orientation.angle.set(30)
helix.size.set_mode("Radius")
helix.size.value.set(10)
helix.size.law.set_mode("Linear")
helix.size.start_value.set(18)
helix.size.end_value.set(30)
helix.pitch.law.set_mode("Linear")
helix.pitch.start_value.set(4)
helix.pitch.end_value.set(8)
helix.length.method.set_mode("Turns")
helix.length.turns.set(6)
helix.settings.expand()
helix.settings.turn_direction.set_mode("Left Hand")
helix.footer.ok()                       # or .apply() / .cancel()

# Along Spine
helix.type.set_mode("Along Spine")
helix.spine.select_at(1142, 887)        # Select Curve row + viewport pick
helix.orientation.set_mode("Inferred")  # or "Specified"
helix.length.start_location.set_mode("% Arc Length")

# Nested CSYS window
csys = helix.orientation.csys.open_dialog()
csys.type.set_mode("Inferred")
csys.reference.set_mode("WCS")
csys.cancel()
```

## Dialog groups

| Object | Controls |
| --- | --- |
| `helix.type` | top combo: `current()` / `set_mode("Along Vector" \| "Along Spine")`, `open_menu()`, `toggle_shortcuts()` |
| `helix.spine` | the required Along Spine `Select Curve (n)` row: `count()`, `activate()`, `select_at(x, y)`, `clear()`, `hud()` (curve rules + `...` Options) |
| `helix.orientation` | `mode()` / `set_mode("Inferred" \| "Specified")` (Along Spine), `csys` row (`activate()`, `open_dialog()`, `open_palette()`), `angle` |
| `helix.size` | `mode()` / `set_mode("Diameter" \| "Radius")`, `law` (`current()`, `set_mode(...)`), `value`, `start_value`, `end_value`, `parameter`, `function`, `spine`, `new_location`, `values_along_spine`, `law_curve`, `base_line`, `reverse_direction`, `fields()` |
| `helix.pitch` | the same law model: `law`, `value`, `start_value` / `end_value` (shown as Start Pitch / End Pitch), the along-spine / equation / law-curve rows, `fields()` |
| `helix.length` | `method` (`Limits` / `Turns`), `turns`, `start_limit`, `end_limit`, `start_location` / `end_location` (`Arc Length` / `% Arc Length`), `mode()`, `values()` |
| `helix.settings` | `expand()` / `collapse()`, `turn_direction` (`Right Hand` / `Left Hand`), `distance_tolerance`, `angle_tolerance`, `expanded()` |
| `helix.footer` | `ok()`, `apply()`, `cancel()` |
| `helix.dialog_options` | `open_menu()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `undo_titlebar()`, `close()` |

## Observed NX 2606 behaviour

* **Type** - `Along Vector`, `Along Spine`, `Show Shortcuts`.  NX remembers the
  last-used type; when the dialog opens it may already be `Along Spine`.
  `Along Spine` adds the `Spine Curve` group with a required
  `Select Curve (n)` row (single curve rule; the row's X clears it).
* **Orientation** - `Specify CSYS` is required and defaults to the displayed
  WCS.  The white button at the row's right opens the nested **CSYS** window;
  the combo arrow opens the CSYS quick palette (icon shortcuts with tooltips,
  e.g. `Dynamic`).  Along Spine adds `Inferred` / `Specified` radios; with
  `Specified` the CSYS row and `Angle` are used, with `Inferred` the spine
  supplies the orientation.
* **Size** - `Diameter` / `Radius` radios.  `Law Type` list, in order:
  `Constant`, `Linear`, `Cubic`, `Linear along Spine`, `Cubic along Spine`,
  `By Equation`, `By Law Curve`, (separator), `Show Shortcuts`.
  * Constant: `Value`.
  * Linear / Cubic: `Start Value`, `End Value`.
  * Linear / Cubic along Spine: `Select Spine (n)`,
    `Specify New Location`, `Values along Spine`; `Value` is hidden and the
    Start / End values are still shown.
  * By Equation: `Parameter` (`t`), `Function` (`f(t)`).
  * By Law Curve: `Select Law Curve (n)`, `Select Base Line (n)`,
    `Reverse Direction`.
* **Pitch** - the same 7 law types + `Show Shortcuts`.  Constant uses `Value`;
  Linear / Cubic use `Start Pitch` / `End Pitch`; By Equation and By Law Curve
  show the same Parameter / Function and curve / base-line rows.
* **Length** - `Method`: `Limits` or `Turns`.  `Limits` shows `Start Limit`,
  `End Limit` and a disabled `Turns` readout computed from the pitch;
  `Turns` enables `Turns` and hides the limits.  Along Spine adds a
  `Location` combo for each limit (`Arc Length` / `% Arc Length` /
  `Show Shortcuts`).
* **Settings** - `Turn Direction` (`Right Hand` / `Left Hand`),
  `Distance Tolerance` (default 0.010 mm) and, once a non-Constant law is
  active, `Angle Tolerance` (default 0.500°).  The fold is collapsed on a
  fresh dialog and expands automatically when a law type is changed.
* **Footer** - `OK` creates the helix and closes the dialog; `Apply` creates
  it and leaves the dialog open; `Cancel` closes it.  The dialog validates
  the field values itself (an enabled OK renders as `OK >`).
* **Title bar** - undo icon, Help, Close and the gear menu: `Dialog Options`,
  `Hide/Show Collapsed Groups`, `Save Favorite` (disabled until a favorite
  exists), `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`.
* **Value menu** - every numeric field's arrow opens `Measure...`,
  `Formula...`,`f(x) Function...`, `Extended Text...`, `Reference`, recent
  values in `value[unit]` form and `Make Constant`
  (`helix.size.value.open_menu()` returns the menu object).
* **Nested CSYS window** - `Dynamic` is the default type.  The 19 types are
  `Dynamic`, `Inferred`, `Origin, X-point, Y-point`, `X-axis, Y-axis`,
  `X-axis, Y-axis, Origin`, `Z-axis, X-axis, Origin`,
  `Z-axis, Y-axis, Origin`, `Z-axis, X-point`, `CSYS of Object`,
  `Point, Perpendicular Curve`, `Plane and Vector`, `Plane, X-axis, Point`,
  `Plane, Y-axis, Point`, `Three Planes`, `Absolute CSYS`,
  `CSYS of Current View`, `Offset CSYS`, `PQR`,
  `Euler/Tait-Bryan Angles`.  `Reference` offers `WCS`,
  `Absolute - Displayed Part` and `Selected CSYS`; the `Manipulator` group
  holds the `Specify Orientation` row; OK commits the CSYS, Cancel discards
  it.  The Helix window is hidden while the CSYS window is open.

## Notes

* NX remembers the last-used mode and values; the dialog may open with
  `Along Spine` and non-default law types.  Set the mode explicitly before
  relying on defaults.
* `HelixDialog.open()` waits up to ~10 s for the command window to appear
  after the command-search click.
* `apply()` was observed to create the helix while keeping the dialog open;
  `cancel()` then closes it without creating a second feature.
