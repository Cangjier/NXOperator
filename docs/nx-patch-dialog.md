# NX 2606 Patch dialog objects

`op.open_patch()` returns a `PatchDialog` for the NX 2606 **Surface > Combine >
More > Patch** command (also reached through `Ctrl+Space` command search,
`Patch`). All methods are real UI input (OCR + pointer + keyboard + pixel
sampling); no NX SDK is used. Validated on Designcenter / NX 2606 at
1832x1026 with a 100x60x30 block and a 40x30 sheet lying on its top face
(inside the face boundary, not touching its edges).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dlg = op.open_patch()                     # opens the command when needed
dlg.settings.expand()                     # Make Hole / Tolerance / Show Result
dlg.target.select_at(900, 800)            # Target: Select Body -> block
dlg.tool.select_at(1050, 450)             # Tool: Select Sheet Body -> sheet
dlg.target.count(), dlg.tool.count()      # (1, 1)
dlg.region.reverse_enabled()              # True once a tool is selected
dlg.region.reverse()                      # flip the region to remove
dlg.direction_face.expand()               # Tool Direction Face group
dlg.direction_face.select_at(1050, 450)   # Select Face (1)
dlg.settings.make_hole.checked()          # False
dlg.settings.make_hole.set_checked(True)
dlg.settings.tolerance.value()            # 0.010
dlg.settings.tolerance.set(0.02)          # displayed as 0.020 mm
dlg.settings.show_result()                # Show Result preview
dlg.footer.apply()                        # creates Patch (n); dialog stays open,
                                          # selections are cleared
dlg.footer.ok()                           # creates Patch (n) and closes
dlg.footer.cancel()                       # closes without creating
dlg.dialog_options.reset()                # gear menu > Reset
dlg.dialog_options.set_style("Less")      # gear > Dialog Options > Patch (Less)
dlg.dialog_options.collapse()             # Collapse Dialog (24 px title bar)
dlg.dialog_options.expand()               # restore the dialog
dlg.alert_text(); dlg.dismiss_alert()     # modal alert text / OK
```

## Objects

| Object | Methods |
| --- | --- |
| `dlg.target` | `line()`, `count()`, `activate()`, `select_at(x, y)`, `deselect_at(x, y)` (`Select Body (n)`) |
| `dlg.tool` | same (`Select Sheet Body (n)`) |
| `dlg.region` | `reverse_line()`, `reverse_enabled()`, `reverse()`, `clear_line()`, `clear()` (`Target Region to Remove`; `Reverse Direction` + the group `X`) |
| `dlg.direction_face` | `header_line()`, `expanded()`, `expand()`, `collapse()`, `count()`, `select_at(x, y)`; `row` is the `Select Face (n)` selection |
| `dlg.settings` | `expanded()`, `expand()`, `collapse()`, `make_hole` (`PatchCheck`), `tolerance` (`PatchValue`), `show_result_line()`, `show_result()` |
| `dlg.settings.make_hole` | `line()`, `checked()`, `toggle()`, `set_checked(bool)` |
| `dlg.settings.tolerance` | `label_line()`, `value_line()`, `text()`, `value()`, `set(number/str)`, `focus()` |
| `dlg.footer` | `button(label)`, `enabled(label)`, `click(label)`, `ok()`, `apply()`, `cancel()` |
| `dlg.dialog_options` | `open_menu() -> PatchMenu`, `items()`, `style()`, `set_style("Less"/"More")`, `reset()`, `collapse()`, `expand()`, `help()`, `close_window()` |
| `dlg` | `exists()`, `refresh()`, `focus()`, `lines()`, `text()`, `collapsed()`, `uncollapse()`, `ok()`, `apply()`, `cancel()`, `reverse()`, `tolerance()`, `set_tolerance(v)`, `make_hole()`, `set_make_hole(bool)`, `show_result()`, `alert_windows()`, `alert_text()`, `dismiss_alert()`, `status_text()` |

## Observed UI (NX 2606, English UI, 1832x1026)

### Entry

- Ribbon: **Surface** tab > **Combine** group > **More** > **Patch** (the
  menu also lists *Unsew* and *Snip Surface*).
- Command search (`Ctrl+Space`) `Patch`: the result `Patch` (category
  `Commands` / occasionally `Suggested Commands`) opens the dialog.
- Dialog window title `Patch`, 322 x 384 px with `Settings` collapsed and the
  `Tool Direction Face` fold collapsed; 322 x 445 px with only `Settings`
  expanded; 322 x 492 px with both folds expanded. It docks at the top-right
  of the main window (1230, 0). The title bar has the gear (Dialog Options),
  `?` (Help, F1) and `X` (Close).

### Target / Tool

- `Target` > `Select Body (n)` (solid or sheet body); red `*` before the first
  pick, green tick after. Status bar prompt `Select body to patch`.
- `Tool` > `Select Sheet Body (n)`; status bar `Select body to patch with`.
  The tool sheet edges must lie on or be close to the target faces and form a
  closed loop. No viewport rule HUD is shown for either body picker.
- Selecting both target and tool shows the preview automatically: the target
  is highlighted green, the region to remove orange, and a `Target` flag with
  the conehead vector appears in the viewport.
- `OK` / `Apply` stay greyed until both a target and a tool are selected.

### Target Region to Remove

- `Reverse Direction` is disabled (grey) until a tool sheet is picked, then
  enabled (teal). Clicking it flips the removal direction: the orange preview
  moves from the sheet interior to the complementary face region.
- The group `X` button clears the group (the same row also carries the
  preview direction arrow).

### Tool Direction Face

- Collapsible group with `Select Face (n)`. The row stays red `*` until a face
  of the tool sheet is picked. With a single-face tool sheet, picking its face
  gives `Select Face (1)`; for a multi-face tool sheet the face normal becomes
  the new removal direction. The fold expansion state is remembered between
  invocations.

### Settings

- `Make Hole in Solid Target` — check box, default off. For a closed sheet on
  a solid target this creates a hole. With an open planar sheet, Apply with
  the box checked does not create a feature and the box is cleared.
- `Tolerance` — numeric text field, default `0.010 mm`. `0.02` is accepted
  and displayed as `0.020 mm`; non-numeric text raises the modal
  `Input Validation` window and the status bar shows
  `Tolerance: Incorrect entry ('abc')`.
- `Show Result` — button (magnifier icon) that displays the result preview.

### Footer and lifecycle

- `OK` creates `Patch (n)` in Model History and closes the dialog.
- `Apply` creates `Patch (n)` and keeps the dialog open, clearing the target
  and tool selections.
- `Cancel` closes the dialog without creating a feature.
- `Ctrl+Z` (main window) undoes the committed `Patch (n)` feature.
- Error: tool sheet edges not closed / not on the target raises the modal
  `Patch` alert (`Tool sheet edges are not close to target body or do not form
  a closed loop.`, 528 x 115, `OK`).

### Gear (Dialog Options) menu

- `Patch (Less)` / `Patch (More)` under `Dialog Options` (the style toggle),
  `Hide Collapsed Groups`, `Save Favorite` (disabled until a selection is
  made), `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.
- `Collapse Dialog` shrinks the window to its 24 px title bar; double-clicking
  the title bar or clicking its icon restores it. `Escape` closes the dialog
  without creating a feature.
- `Reset` restores the dialog defaults (`Tolerance` 0.010, folds, etc.).
