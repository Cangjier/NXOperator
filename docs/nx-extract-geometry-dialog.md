# Extract Geometry dialog objects (NX 2606)

`op.open_extract_geometry()` returns an `ExtractGeometryDialog` for the NX
2606 **Home → Base → More → Copy → Extract Geometry** command (also found by
`Ctrl+Space` `Extract Geometry`).  Every method is real UI input (OCR +
pointer + keyboard); no NX SDK is used.  Validated on Designcenter / NX 2606
at 1832×1026 with a 100×60×30 mm Block, a Datum Coordinate System, a Datum
Plane, a sketch line and a datum point.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
xg = op.open_extract_geometry()
xg.type.set("Face")                     # Composite Curve / Point / Datum / Sketch /
                                        # Face / Region of Faces / Body / Mirror Body
xg.expand_all()
xg.face.option.set("Single Face")       # Face and Adjacent Faces / Body Faces / Face Chain
xg.face.select.select_at(1000, 450)     # Select Face (n)
xg.settings.surface_type.set("Same as Original")
xg.footer.apply()                       # creates the feature and keeps the dialog
xg.footer.ok()
```

| Object | Methods |
| --- | --- |
| `xg` | `open()`, `refresh()`, `exists()`, `lines()`, `read_lines()`, `text()`, `find()`, `set_type(name)`, `expand_all()`, `collapse_all()`, `values()` |
| `xg.type` | `value()`, `shortcuts_visible()`, `open_menu()`, `set(name)`, `toggle_shortcuts()`, `show_shortcuts()`, `hide_shortcuts()`, `shortcut_points()`, `click_shortcut(index)` |
| `xg.face` | `option` (`TrimChoice`: `value()`, `open_menu()`, `set_mode(name)`), `select` (`ExtractGeometrySelection`: `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()`), `body` (the `Select Body` row used when Face Option = `Body Faces`), `fold` (`expanded()`, `expand()`, `collapse()`) |
| `xg.region` | `seed` / `boundary` (two `Select Face` rows, occurrences 0 / 1), `traverse_interior_edges`, `use_tangent_edge_angle`, `seed_fold` / `boundary_fold` / `options_fold`, `options_expand()` |
| `xg.curve` | `select` (`Select Curve (n)`), `origin` (`Specify Origin Curve`), `hud` (`ExtractGeometryHud`), `fold` |
| `xg.point` / `xg.datum` / `xg.sketch` / `xg.body` | their `select` rows (`Select Point` / `Select Datum` / `Select Sketch` / `Select Body`); `xg.body.hud` is the body rule HUD; each has a `fold` |
| `xg.mirror` | `select_body`, `mirror_plane`, `show_result` (`TrimRowButton`), `body_fold`, `plane_fold` |
| `xg.settings` | `associative`, `fix_timestamp`, `hide_original`, `extract_without_holes`, `use_display_properties`, `inherit_material`, `input_curves`, `allow_self_intersection`, `advanced_curve_fit`, `join_curves`, `distance_tolerance`, `csys_display_scale`, `draw_line_between_points`, `display_reference_curves`, `copy_threads`, `delete_source_body`, `surface_type`, `feature`, `preview`, `traverse_interior_edges`, `use_tangent_edge_angle`; `fold`, `expanded()`, `expand()`, `collapse()`, `values()` |
| `xg.curve.hud` / `xg.body.hud` | `line()`, `exists()`, `value()`, `open_menu()`, `set(name)`, `menu()` |
| `xg.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `xg.dialog_options` | `open_menu()`, `menu_items()`, `set_less()`, `set_more()`, `save_favorite()`, `save_favorite_as()`, `collapsed()`, `collapse()`, `expand()`, `reset()`, `reset_titlebar()`, `help()`, `help_titlebar()`, `close()`, `close_titlebar()` |

Observed controls:

* **Type** — `Composite Curve`, `Point`, `Datum`, `Sketch`, `Face`,
  `Region of Faces`, `Body`, `Mirror Body`, plus `Show Shortcuts` /
  `Hide Shortcuts`.  In shortcuts mode the Type row shows five quick-pick
  icons (Composite Curve, Point, Datum, Sketch, Face) and keeps the dropdown
  arrow for the full list.
* **Face** — `Face Option`: `Single Face`, `Face and Adjacent Faces`,
  `Body Faces`, `Face Chain`; `Select Face (n)` (or `Select Body (n)` for
  `Body Faces`); Settings and `Surface Type` (`Same as Original`,
  `Polynomial Cubic`, `General B-surface`).
* **Region of Faces** — `Seed Face`, `Boundary Faces`, `Region Options`
  (`Traverse Interior Edges`, `Use Tangent Edge Angle`), Settings and
  `Preview`.
* **Composite Curve** — `Select Curve (n)`, `Specify Origin Curve`, the
  viewport curve rule HUD (`Single Curve`, `Connected Curves`, `Tangent
  Curves`, `Feature Curves`, `Face Edges`, `Feature Intersection Edges`,
  `Sheet Edges`), `Input Curves` (`Keep`, `Hide`, `Delete`), `Allow
  Self-intersection`, `Advanced Curve Fit`, `Join Curves` (`No`, `Cubic`,
  `General`, `Quintic`), `Distance Tolerance` and `Use Display Properties of
  Parent Object`.
* **Point / Datum / Sketch / Body / Mirror Body** — their selection rows,
  the body rule HUD (`Single Body`, `Feature Bodies`, `Bodies in Group`,
  `Tangent Sheet Bodies`, `Adjacent Sheet Bodies`, `Connected Sheet Bodies`,
  `Sheet and Adjacent Sheet Bodies`), `Mirror Plane`, `Feature` (`One Feature
  for All Bodies`, `Separate Feature for Each Body`), `Copy Threads`, `Delete
  Source Body` and `Show Result`.
* **Settings** — `Associative`, `Fix at Current Timestamp`, `Hide Original`,
  `Extract without Holes`, `Use Display Properties of Parent Object`,
  `Inherit Material`, `Surface Type`, `Input Curves`, `Allow
  Self-intersection`, `Advanced Curve Fit`, `Join Curves`, `Distance
  Tolerance`, `CSYS Display Scale`, `Draw Line Between Points`, `Display
  Reference Curves`, `Copy Threads`, `Delete Source Body`, `Traverse
  Interior Edges`, `Use Tangent Edge Angle`, `Preview` and `Feature`.
  `Associative` off hides the `Fix at Current Timestamp` row.
* **Footer** — `OK`, `Apply`, `Cancel`.  `Apply` creates an Extract Geometry
  feature, clears the current selection and keeps the dialog open; `OK`
  creates the feature and closes the dialog.
* **Title bar** — gear menu `Extract Geometry (Less)` / `(More)`, `Save
  Favorite` (disabled until a favorite exists), `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help F1`; plus the separate Reset icon, Help
  and Close buttons.

The dialog remembers the last Type and settings between invocations.  Type
changes can collapse the groups; call `expand_all()` (or the group's
`expand()`) before reading the rows.  `ExtractGeometryCheck` overrides the
generic check-box pixel heuristic because Extract Geometry leaves the
just-toggled row focused (the blue focus fill looks like a check to the
generic reader).
