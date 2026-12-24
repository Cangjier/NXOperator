# NX 2606 Draft Analysis dialog objects

`op.open_draft_analysis()` returns a `DraftAnalysisDialog` for the NX 2606
**Draft Analysis** command (Analysis ribbon > Draft Analysis, or the Ctrl+Space
command search `Draft Analysis`).  The command opens the docked dialog
immediately with `Select Face or Facet Body (0)` and waits for the target to be
picked in the viewport.  Every control is a real UI action: OCR finds the
label, the pointer clicks it and the keyboard types values.  No NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
da = op.open_draft_analysis()
da.target.select_at(900, 500)              # pick a face / facet body
da.draw_direction.set_type("Vector")
vector = da.draw_direction.vector.open_dialog()
vector.set_type("ZC-axis")
vector.ok()                                # Draw Direction = ZC-axis
da.positive.limit_angle.set(5)
da.positive.couple_limits.set_checked(False)
da.negative.limit_angle.set(-5)
da.output.expand()
da.output.set_output("Both")
da.settings.expand()
da.settings.resolution.set("Fine")
da.footer.apply()                          # overlay stays, dialog stays open
da.footer.ok()                             # closes the dialog
```

## Objects

| Object | Methods |
| --- | --- |
| `da.target` | `row()`, `count()`, `select_at(x, y)`, `activate()`, `exists()` |
| `da.normals` | `expand()`, `collapse()`, `group`, `reverse_all` (`click()`), `reverse_targets` (`Select Target to Reverse (n)` row: `count()`, `activate()`, `select_at(x, y)`) |
| `da.draw_direction` | `expand()`, `collapse()`, `mode()` (`"Vector"` / `"Orientation"` / `None`), `set_type("Vector" / "Orientation")`, `vector`, `orientation`, `show_parting_line` (`TrimCheck`) |
| `da.draw_direction.vector` | `row()`, `exists()`, `open_dialog()` (returns `DraftAnalysisVectorDialog`), `reverse()` |
| `da.draw_direction.orientation` | `row()`, `exists()`, `manipulate()` |
| `da.positive` | `expand()`, `collapse()`, `limit_angle` (`TrimValue`, default 5), `couple_limits` (`TrimCheck`), `show_isocline` (`TrimCheck`), `translucency_outside`, `translucency_inside` (`TrimValue`), `color_outside`, `color_inside` (`DraftAnalysisColor`) |
| `da.negative` | `expand()`, `collapse()`, `limit_angle` (default -5, shown once Couple Limits is off), `show_isocline`, `translucency_inside`, `translucency_outside`, `color_inside`, `color_outside` |
| `da.output` | `expand()`, `collapse()`, `set_output("Analysis Object" / "Isoclines" / "Both")`, `create_datum_csys` (`TrimCheck`), `value_label` (`Select Location for Value Label (n)` row) |
| `da.settings` | `expand()`, `collapse()`, `resolution` (`set(name)`, `value()`) |
| `da.footer` | `ok()`, `apply()`, `cancel()` (retries while NX is busy updating the shaded view) |
| `da.dialog_options` | `open_menu()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()` |
| `da.groups` | `{"Normals", "Draw Direction", "Positive Draft", "Negative Draft", "Output", "Settings"}` — each a `DraftAnalysisGroup` with `expand()`, `collapse()`, `toggle()`, `expanded()`, `header()` |
| `da.show_all_groups()` | expands every group |
| `da.save_favorite_as()` | opens **Save Favorite As** (`TrimFavoriteDialog`: `set_level`, `set_name`, `set_description`, `ok`, `cancel`) |

The Vector dialog returned by `da.draw_direction.vector.open_dialog()` is a
`DraftAnalysisVectorDialog`: `type()`, `set_type(name)`, `ok()`, `cancel()`.
Its Type list has 16 entries: `Fixed`, `Inferred Vector`, `Two Points`,
`At Angle to XC`, `Curve/Axis Vector`, `On Curve Vector`, `Face/Plane Normal`,
`XC-axis`, `YC-axis`, `ZC-axis`, `-XC-axis`, `-YC-axis`, `-ZC-axis`,
`View Direction`, `By Coefficients`, `By Expression` (plus `Show Shortcuts`).
With `Inferred Vector` the dialog shows `Objects to Define Vector` >
`Select Object (n)` and `Vector Orientation` > `Reverse Direction`; with an
axis / view type it needs no object.  The Vector window appears about two
seconds after the Vector Dialog icon is clicked.

Color swatches (`positive.color_outside`, `positive.color_inside`,
`negative.color_inside`, `negative.color_outside`) open the **Colors** dialog:
`.open_dialog()` returns `DraftAnalysisColorsDialog` with `ok()` and `cancel()`.

## Observed NX 2606 option lists

* Sections: `Normals`, `Draw Direction`, `Positive Draft`, `Negative Draft`,
  `Output`, `Settings`.
* Draw Direction: `Vector` / `Orientation`; the `Specify Vector` row has the
  Reverse Direction icon, the Vector Dialog icon and the vector constructor
  drop-down; `Specify Orientation` has the Manipulator button;
  `Show Parting Line` is a checkbox.
* Positive / Negative Draft: `Limit Angle` (5 / -5 by default),
  `Couple Limits` (on by default; unchecking reveals the Negative
  `Limit Angle`), `Show Isocline`, `Translucency` Outside / Inside, and
  `Color` swatches (green/yellow for Positive, blue/red for Negative).
* Output: `Analysis Object` / `Isoclines` / `Both`,
  `Create Datum CSYS in Draw Direction`, `Specify Location for Value Label (n)`;
  choosing `Isoclines` or `Both` also shows `Join Isocline Curves`.
* Settings: `Display Resolution` — `Coarse`, `Standard`, `Fine`, `Extra Fine`,
  `Super Fine`, `Ultra Fine`, `User Defined`.
* Gear menu: `Draft Analysis (Less)`, `Draft Analysis (More)`,
  `Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.
* Footer: `OK`, `Apply`, `Cancel`.  `OK` / `Apply` stay disabled until a
  target and (in Vector mode) a vector are specified; the status line then
  reads `Draw vector must be specified.`
* The color legend (e.g. `< -5.000` with the blue/red band) is drawn at the
  bottom right of the viewport, outside the dialog window.
