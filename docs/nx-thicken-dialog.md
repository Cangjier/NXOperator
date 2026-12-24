# NX 2606 Thicken dialog objects

`op.open_thicken()` returns a `ThickenDialog` for the NX 2606 **Thicken**
command (Surface ribbon > Base > Thicken, or Ctrl+Space command search
`Thicken`).  Every control is an object and every action is real
mouse/keyboard input located through OCR.  No NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
tk = op.open_thicken()

tk.face.hud.choose_rule("Single Face")
tk.face.select_at(900, 300)          # pick a sheet face
tk.face.hud.filter()                 # current HUD rule
opts = tk.face.hud.options()         # the HUD "..." Options window
print(opts.chain_between_checked(), opts.tangent_angle())
opts.close()

tk.thickness.offset_1.set(5)         # default 2.5 mm
tk.thickness.offset_2.set(1)         # default 0 mm (one-sided)
tk.thickness.reverse_direction()

tk.region.expand()
tk.region.pierce.activate()          # Region to Pierce boundary curve
tk.region.different.activate()       # Region of Different Thickness curve
tk.region.offset_1.set(4)            # the group's own Offset 1
tk.region.add_new_set()              # enabled after boundary curves are chosen

tk.boolean.expand(); tk.boolean.set_mode("Unite")
tk.boolean.select_body_at(900, 600); tk.boolean.body_count()
tk.boolean.set_mode("None")

tk.check_mate.expand(); tk.check_mate.execute()
tk.settings.expand()
tk.settings.improve_gash.set_checked(True)
tk.settings.tolerance.set(0.02)

tk.footer.preview_enabled()
tk.footer.toggle_preview()
tk.footer.show_result()
tk.footer.apply()                    # create feature, keep the dialog open
tk.footer.ok()                       # create and close
tk.footer.cancel()

tk.dialog_options.open_menu()        # gear menu
tk.dialog_options.set_style("Less")  # Thicken (Less) / (More)
tk.dialog_options.reset()
tk.dialog_options.collapse()
```

## Groups and methods

### `face` - `ThickenSelection`

| Method | Meaning |
|---|---|
| `row()` / `count()` | OCR line and selected face count of `Select Face (n)` |
| `activate()` | click the selection row |
| `select_at(x, y)` | click a face in the viewport, return the new count |
| `hud.filter()` | current selection rule |
| `hud.choose_rule(name)` | choose one of the six rules |
| `hud.options()` | open the HUD `...` **Options** window |

The HUD rules, in NX 2606 order: `Single Face`, `Tangent Faces`,
`Feature Faces`, `Body Faces` (default), `Region Faces`,
`Tangent Region Faces`.  Open the HUD dropdown and the six rows are listed
in that order.  `Body Faces` on a plain sheet selects its face(s); after a
selection click the HUD appears above the viewport.  Middle-click (MB2)
completes the current selection set and starts the preview computation;
the preview takes several seconds.

The HUD `...` **Options** window has `Chain Between` (disabled when the
current rule has nothing to chain) and `Tangent Angle (Degrees)`
(default `0.5`), plus `Close`.

### `thickness` - `ThickenThickness`

| Method | Meaning |
|---|---|
| `offset_1.value()` / `.set(v)` | main `Offset 1` (default `2.5` mm) |
| `offset_2.value()` / `.set(v)` | main `Offset 2` (default `0` mm) |
| `reverse_direction()` | toggle `Reverse Direction` |
| `values()` | `{"offset_1": ..., "offset_2": ...}` |

Negative values are accepted by the field (for example `-5`); the dialog
does not reject them inline.  Offset 2 = 0 means a one-sided thickness.

### `region` - `ThickenRegion`

`Region Behavior` contains:

* `Region to Pierce` -> `Select Boundary Curve (0)` (`region.pierce`)
* `Region of Different Thickness` -> `Select Boundary Curve` (`region.different`),
  `Offset 1` (default `2.5`), `Offset 2` (default `0`), `Reverse Direction`,
  `Add New Set`, `List`

`region.offset_1` / `region.offset_2` address the second group's own
values (the main Thickness group owns the first `Offset 1` / `Offset 2`).
`Add New Set` is disabled until boundary curves make a second region; the
expanded `List` shows rows such as `New 2.5 p13=2.5 0 p14=0`.

### `boolean` - `ThickenBoolean`

`boolean.mode()` / `set_mode(name)` for `None` (default), `Unite`,
`Subtract`, `Intersect`.  The conditional `Select Body (n)` row is
`boolean.body` (`select_body_at`, `count`); the observed value is a
dropdown containing all four modes.

### `check_mate` - `ThickenCheckMate`

`Execute Check-Mate` runs NX Check-Mate on the thickening and opens the
HD3D Tools / Check-Mate results pane (observed check `Check Detailed Sheet
Body Thickening`, status `Checking complete`).

### `settings` - `ThickenSettings`

* `improve_gash` - `Improve Gash Topology to Enable Thickening` checkbox
  (default unchecked)
* `tolerance` - `Tolerance` value (default `0.010` mm)

### `footer` - `ThickenFooter`

`preview_enabled()`, `toggle_preview()`, `show_result()`, `apply()`, `ok()`
and `cancel()`.  `Apply` creates the feature, clears the face selection and
leaves the dialog open; `OK` creates the feature and closes the dialog.
Both wait for the NX `Work in Progress` computation to finish.

### `dialog_options` - `ThickenDialogOptions`

Title-bar gear menu: `Thicken (Less)`, `Thicken (More)`,
`Hide Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
`Collapse Dialog`, `Reset`, `Help (F1)`.  `Reset` restores the Thickness
defaults (`2.5` / `0`).  `Collapse Dialog` shrinks the window to its
title bar; double-clicking that title bar expands it again.  `Help` opens
the NX Web Browser pane on the Thicken help page.

Title bar also has `?` (Help) and `X` (Close).  The dialog is a 322 px wide
docked window at the right edge of a 1832x1026 screen (height ~418 px with
all groups collapsed).
