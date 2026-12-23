# NX 2606 Chamfer dialog as objects

`nxoperator.chamfer` wraps the complete **Chamfer** command interface as
objects.  It was validated against Siemens Designcenter / NX 2606
(1832x1026) on an 80 x 50 x 30 mm block.

The module is pure UI automation: OCR finds labels in the docked `Chamfer`
window, real pointer and keyboard events drive the controls, and no modeling
SDK is imported.  The dialog changes height when groups are expanded, so each
object re-reads the window rectangle before OCR.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
chamfer = op.open_chamfer()          # returns the open dialog, or opens it
```

## Sections

| Object | Main methods |
|---|---|
| `chamfer.edge` | `count()`, `activate()`, `select_at(x, y)`, `add_new_set()`, `open_list()`, `close_list()`, `sets()`, `delete_set(index)`, `tangent_rule_menu()`, `set_tangent_rule(rule)`, `selection_options()` |
| `chamfer.cross_section` | `mode()`, `open_menu()`, `set_mode("symmetric" \| "asymmetric" \| "offset_angle")`, `toggle_shortcuts()`, `reverse_direction()` |
| `chamfer.distance` | `fields()`, `set_distance(v)`, `set_distance1(v)`, `set_distance2(v)`, `set_angle(v)`, `reverse_direction()` |
| `chamfer.length_limit` | `expand()`, `collapse()`, `limit_object()`, `specify_point()`, `pick_point(x, y)`, `reverse_direction()`, `location()`, `location_menu()`, `set_location("Arc Length" \| "Through Point")`, `set_length(v)` / `set_arc_length(v)`, `add_new_set()`, `open_list()`, `sets()` |
| `chamfer.settings` | `expand()`, `collapse()`, `set_tolerance(v)`, `offset_method()`, `offset_method_menu()`, `set_offset_method("Apex" \| "Offset Face")` |
| `chamfer.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `chamfer` itself | `mode()`, `set_dialog_mode("more" \| "less")`, `open_dialog_options()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapse_dialog()`, `reset()`, `help()`, `close()`, `ok()`, `apply()`, `cancel()`, `capture(path)` |
| `chamfer.quick_edit` | `lines()`, `values()` — the floating Cross Section / Distance popup |

## Option lists

The NX 2606 lists observed in the UI:

- **Cross Section:** `Symmetric`, `Asymmetric`, `Offset and Angle`,
  `Show Shortcuts`.
- **Edge rule (Tangent Edges toolbar):** `Single Edge`, `Connected Edges`,
  `Tangent Edges`, `Feature Edges`, `Face Edges`,
  `Feature Intersection Edges`, `Body Edges`, `Vertex Edges`,
  `Vertex Tangent Edges`.
- **Length Limit Location:** `Arc Length`, `Through Point`.
- **Settings -> Offset Method:** `Apex`, `Offset Face`.
- **Gear menu:** `Chamfer (More)`, `Chamfer (Less)`,
  `Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`.

## Helper dialogs

`chamfer.save_favorite_as()` returns a `ChamferFavoriteDialog` for the
`Save Favorite As` window (`Save to Level`, `Favorite`, `Name`,
`Description`, `OK`, `Cancel`):

```python
dlg = chamfer.save_favorite_as()
dlg.set_favorite("ChamferSymmetric5")
dlg.set_name("Symmetric 5 mm")
dlg.set_description("5 mm symmetric chamfer")
dlg.ok()
```

`chamfer.edge.selection_options()` returns a `ChamferSelectionOptions` for
the viewport `...` **Options** window (`Chain Between`, `Tangent Angle
(Degrees)`, `Close`).

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
chamfer = op.open_chamfer()

chamfer.edge.select_at(490, 710)
chamfer.cross_section.set_mode("asymmetric")
chamfer.distance.set_distance1(4)
chamfer.distance.set_distance2(2)
chamfer.settings.set_tolerance(0.01)
chamfer.settings.set_offset_method("apex")
chamfer.footer.show_result()
chamfer.footer.ok()
```

## Notes observed on NX 2606

- The dialog starts with `Preview` checked and `Distance` 5 mm.
- `Select Edge (n)` counts picked edges; `Add New Set` is disabled while the
  current set is empty.  Its `+` creates the next set and clears the picker.
- `List` rows read like `Chamfer 1 Symmetric Distance 5`; each row has a
  delete `X`.  With several sets NX also draws a `SetN Distance=...` label
  and the quick Cross Section / Distance popup near the last picked edge.
- `Chamfer (Less)` hides `List`, `Length Limit` and `Settings`;
  `Chamfer (More)` restores them.  `Hide Collapsed Groups` folds the groups
  and removes their headers.
- `Length Limit` starts with `Limit Object = Point`; after `Specify Point`
  and a picked point it adds `Reverse Direction`, `Location` and a numeric
  `Arc Length` field (default for a 30 mm length is 3.156 mm in the test).
- `Save Favorite As..` opens a separate `Save Favorite As` window with
  `Save to Level` (User), `Favorite`, `Name` and `Description`.
