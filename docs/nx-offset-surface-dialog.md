# NX 2606 Offset Surface dialog objects

`op.open_offset_surface()` returns an `OffsetSurfaceDialog` for the NX 2606
**Offset Surface** command (Surface ribbon → Base → Offset Surface, or
Ctrl+Space command search `Offset Surface`).  Every control is an object and
every action is real mouse/keyboard input located through OCR.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
off = op.open_offset_surface()

off.face.hud.choose_rule("Single Face")   # Single/Tangent/Adjacent/Body/Region
off.face.select_at(700, 400)              # click a face in the viewport
off.offset.set(12)                        # current group Offset n (mm)
off.offset.reverse_direction()
off.face.accept_pick()                    # MB2 completes the current group
off.add_new_set()                         # next group (Add New Set)
off.list.expand()
off.remove_set(0)                         # remove the first List row

off.feature.set_output("One Feature for Each Face")
off.feature.set_normals("From Interior Point")

off.partial.expand()
off.partial.enable_partial.set_checked(True)
off.partial.dynamic_update.set_checked(True)
off.partial.remove_problem_vertices.set_checked(True)
off.partial.maximum_objects.set(5)
off.partial.sphere_radius.set(3)

off.settings.expand()
off.settings.set_tangent_edges("Do Not Add Shelf Face")
off.settings.set_tolerance(0.02)

off.footer.toggle_preview()
off.footer.show_result()
off.footer.apply()                        # create feature, keep dialog open
off.footer.ok()                           # create feature and close
off.footer.cancel()

off.dialog_options.open_menu()            # gear menu
off.dialog_options.reset()
```

## Groups and methods

### `face` — `OffsetSurfaceSelection`

| Method | Meaning |
|---|---|
| `row()` / `count()` | OCR line and selected face count of `Select Face (n)` |
| `activate()` | click the selection row |
| `select_at(x, y)` | click a face in the viewport, return the new count |
| `clear()` | remove the current selection (deletes the current List row) |
| `accept_pick()` | middle-click to complete the current set; returns the new count |

### `face.hud` — `OffsetSurfaceHud`

| Method | Meaning |
|---|---|
| `filter()` | current rule: `Single Face` / `Tangent Faces` / `Adjacent Faces` / `Body Faces` / `Region Faces` |
| `choose_rule(name)` | open the HUD dropdown and choose a rule |

The dialog opens with `Body Faces`; in that rule a single click on a box
selects all six faces.  Choose `Single Face` for one-face picks.

### `offset` — `OffsetSurfaceValue`

| Method | Meaning |
|---|---|
| `value()` | current `Offset n` distance (mm) |
| `set(value)` | type a distance and commit it |
| `reverse_direction()` | toggle `Reverse Direction` |

The default distance is 5 mm.  Each additional set shows `Offset 2`,
`Offset 3`, … with its own distance.

### Sets and `list`

| Method | Meaning |
|---|---|
| `add_new_set()` | click `Add New Set` (enabled after a face is picked) |
| `list.expand()` / `list.collapse()` | the `List` group |
| `set_count()` | number of rows in the expanded List |
| `remove_set(index)` | delete a List row through its `X` |

Pressing MB2 (`face.accept_pick()`) completes the current group and starts a
new one; List then shows the finished `Offset n` row and a `New` row.

### `feature` — `OffsetSurfaceFeature`

| Method | Meaning |
|---|---|
| `output_value()` / `set_output(name)` | `One Feature for All` / `One Feature for Each Face` / `One Feature for All Faces` |
| `normals_value()` / `set_normals(name)` | `Use Existing` / `From Interior Point` (per-face output only) |

`Face Normals` appears only when Output is `One Feature for Each Face` or
`One Feature for All Faces`.  `Partial Result` is available only for
`One Feature for All`.

### `partial` — `OffsetSurfacePartial`

`enable_partial`, `dynamic_update` and `remove_problem_vertices` are
`TrimCheck` objects (`checked()` / `set_checked(bool)` / `toggle()`).
`maximum_objects` and `sphere_radius` are `TrimValue` objects
(`value()` / `set(value)`).  `values()` returns all five at once.

### `settings` — `OffsetSurfaceSettings`

| Method | Meaning |
|---|---|
| `tangent_edge_mode()` / `set_tangent_edges(name)` | `Do Not Add Shelf Face` / `Add Shelf Face at Tangent Edge` |
| `tolerance_value()` / `set_tolerance(value)` | `Tolerance` (default 0.010 mm) |

### `footer` — `OffsetSurfaceFooter` (from `TrimFooter`)

`preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`,
`cancel()`.

### `dialog_options` — `OffsetSurfaceDialogOptions`

Gear menu items: `Offset Surface (Less)`, `Offset Surface (More)`,
`Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite`,
`Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.
Methods: `open_menu()`, `style()`, `set_style("Less"|"More")`,
`toggle_collapsed_groups()`, `reset()`, `help()`, `close_titlebar()`,
`help_titlebar()`, `reset_titlebar()`.

## Observed layout

The dialog is a 322 px docked window at the right edge of a 1832×1026 desktop,
titled `Offset Surface`.  With no face selected only `Offset 1`,
`Select Face (0)`, `Preview` and `Cancel` are active.  Picking one face builds
the preview immediately and enables `Add New Set`, `Reverse Direction`, `OK`
and `Apply`.
