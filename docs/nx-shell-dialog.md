# NX 2606 Shell dialog as objects

`nxoperator.shell` wraps the complete **Shell** command interface as objects.
It was validated against Siemens Designcenter / NX 2606 (1832x1026) on an
80 x 50 x 30 mm block.

The module is pure UI automation: OCR finds labels in the docked `Shell`
window, real pointer and keyboard events drive the controls, and no modeling
SDK is imported.  The dialog changes height when groups are expanded, so each
object re-reads the window rectangle before OCR.  The face-rule toolbar lives
in the viewport, outside the dialog window.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
shell = op.open_shell()          # returns the open dialog, or opens it
```

## Sections

| Object | Main methods |
|---|---|
| `shell.type` | `mode()`, `shortcuts_shown()`, `open_menu()`, `set_mode("open" \| "closed")`, `toggle_shortcuts()` |
| `shell.face` | `count()`, `activate()`, `select_at(x, y)`, `rule_menu()`, `set_rule(rule)`, `options()` |
| `shell.body` | `count()`, `activate()`, `select_at(x, y)` — the closed-region `Select Body` |
| `shell.thickness` | `value()`, `set(v)`, `reset()` — value in mm and its X reset button |
| `shell.alternate` | `expand()`, `collapse()`, `expanded()`, `count()`, `activate()`, `select_at(x, y)`, `value()`, `set_thickness(v)`, `add_new_set()`, `open_list()`, `close_list()`, `sets()`, `delete_set(index)` |
| `shell.settings` | `expand()`, `collapse()`, `expanded()`, `tangent_edges()`, `tangent_edges_menu()`, `set_tangent_edges(name)`, `resolve_self_intersections()`, `toggle_resolve_self_intersections()`, `tolerance()`, `set_tolerance(v)` |
| `shell.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `shell` itself | `mode()`, `set_dialog_mode("more" \| "less")`, `open_dialog_options()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapse_dialog()`, `expand_dialog()`, `collapsed()`, `reset()`, `help()`, `close()`, `ok()`, `apply()`, `cancel()`, `capture(path)` |
| `shell.quick_edit` | `lines()`, `text()`, `value()` — the floating `Thickness` popup |
| `shell.face.options()` | returns a `ShellSelectionOptions`: `chain_between()`, `toggle_chain_between()`, `tangent_angle()`, `set_tangent_angle(v)`, `close()` |
| `shell.save_favorite_as()` | returns a `ShellFavoriteDialog`: `level()`, `level_menu()`, `set_level(name)`, `set_name(text)`, `set_description(text)`, `ok()`, `cancel()` |

## Option lists

The NX 2606 lists observed in the UI:

- **Type:** `Open`, `Closed`, `Show Shortcuts`.
  `Show Shortcuts` replaces the text dropdown by the open/closed icon
  buttons and the menu item then reads `Hide Shortcuts`.
- **Face rule (viewport `Tangent Faces` dropdown):** `Single Face`,
  `Tangent Faces`, `Adjacent Faces`, `Face and Adjacent Faces`,
  `Feature Faces`, `Region Faces`.
- **Face selection Options (`...`):** `Chain Between`,
  `Tangent Angle (Degrees)` (default `0.5000`), `Close`.
- **Settings -> Tangent Edges:** `Extend Tangent Face`,
  `Add Shelf Face at Tangent Edge`.
- **Gear menu:** `Shell (More)`, `Shell (Less)`,
  `Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help` (`F1`).
- **Save Favorite As:** `Save to Level` (`User`), `Favorite` group with
  `Name` and `Description`, `OK`, `Cancel`.

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
shell = op.open_shell()

shell.type.set_mode("open")
shell.face.set_rule("Single Face")
shell.face.select_at(900, 450)
shell.thickness.set(6)

shell.alternate.expand()
shell.alternate.select_at(1200, 720)
shell.alternate.set_thickness(3)
shell.alternate.add_new_set()
print(shell.alternate.sets())          # e.g. ['Thickness 1 3 p5=3', 'New 5 p6=5']

shell.settings.expand()
shell.settings.set_tangent_edges("Extend Tangent Face")
shell.settings.toggle_resolve_self_intersections()
shell.settings.set_tolerance(0.02)

shell.footer.show_result()
shell.footer.ok()
```

## Notes observed on NX 2606

- The dialog opens with `Type = Open`, `Thickness = 5 mm`,
  `Preview` checked; `OK` / `Apply` stay disabled until a face is selected.
- `Open` requires `Select Face (n)` in the `Face` group; `Closed` replaces
  the `Face` group with `Body` and `Select Body (n)`, and the viewport shows
  a floating quick-edit `Thickness` popup.
- Selecting a face twice toggles it off.  Selecting a body shows a quick
  `Thickness` popup in the viewport; the dialog still owns the value.
- `Alternate Thickness` starts collapsed.  Expanding it reveals
  `Select Face (n)`, `Thickness 1` (mm), `Add New Set` (`+`) and `List`.
  `Add New Set` adds a new set named `New`; rows in `List` read like
  `Thickness 1 5 p5=5` and each has a delete `X`.
- `Settings` starts collapsed.  Expanding it reveals `Tangent Edges`,
  `Resolve Self-intersections Using Patches` (checked by default) and
  `Tolerance` (default `0.010 mm`).
- `Shell (Less)` hides `Alternate Thickness` and `Settings`;
  `Shell (More)` restores them.  `Hide Collapsed Groups` removes the
  headers of collapsed groups.
- `Collapse Dialog` shrinks the dialog to its title bar; double-clicking the
  title bar restores it.
- `Save Favorite As...` opens a separate `Save Favorite As` window; the
  `Name` and `Description` fields are inside a collapsible `Favorite` group.
  Clicking the `Favorite` header folds the group and hides both fields.
- `Apply` commits the shell and leaves the dialog open with the selection
  and thickness cleared; `OK` commits and closes the dialog; `Cancel`
  discards the command.  The applied feature is a normal Shell feature.
