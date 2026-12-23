# NX 2606 Subtract (Boolean) dialog

`op.open_subtract()` returns a `SubtractDialog` that wraps the NX 2606
**Subtract** command (Home > Base > Subtract).  Like the other dialog modules
it drives the real UI only: OCR locates labels, pointer and keyboard input
perform the actions.  No NXOpen / journal path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
sub = op.open_subtract()
sub.target.select_at(600, 700)      # target body in the viewport
sub.tool.select_at(950, 400)        # tool body in the viewport
sub.set_keep_tool(True)             # keep the original tool body
sub.set_tolerance(0.02)             # mm
sub.footer.ok()                     # commit and wait for NX
```

## Object map

| Object | What it wraps |
| --- | --- |
| `sub.target` | **Target** `Select Body (n)` row and viewport picking |
| `sub.tool` | **Tool** `Select Body (n)` row and viewport picking |
| `sub.hud` | Selection HUD: body filter dropdown and `...` Options |
| `sub.settings` | **Settings** group: `Keep Target`, `Keep Tool`, `Tolerance` |
| `sub.preview` | **Preview** checkbox |
| `sub.footer` | `Show Result`, `OK`, `Apply`, `Cancel` |
| `sub.dialog_options` | Gear menu, title-bar Help and Close |

### Selection rows

`sub.target` and `sub.tool` are `SubtractSelection` objects.  Both rows are
labelled `Select Body (n)`; Target is occurrence 0, Tool occurrence 1.

```python
sub.target.activate()               # make the row the active picker
sub.target.count()                  # number in "Select Body (n)"
sub.target.select_at(x, y)          # activate + click viewport + return count
sub.target.clear()                  # click the row's X
```

The viewport HUD (`sub.hud`) appears while a row is active:

```python
sub.hud.visible()
sub.hud.current()                   # current body filter
sub.hud.open_filter_menu().items    # filter popup
sub.hud.set_filter("Feature Bodies")
options = sub.hud.open_options()    # the "..." Options window
options.texts()                     # Chain Between / Tangent Angle / Close
options.set_tangent_angle(0.75)
options.close()
```

The body filter dropdown offers `Single Body`, `Feature Bodies` and
`Bodies in Group`.  The `...` Options window contains a greyed `Chain Between`
row, `Tangent Angle (Degrees)` (default `0.5000`) and `Close`; pressing Enter
in the angle field closes the Options window and returns to Subtract.

### Settings

The Settings group is collapsible; the helpers expand it automatically.

```python
sub.settings.expanded()
sub.settings.expand() / .collapse()
sub.keep_target() / sub.set_keep_target(True)
sub.keep_tool()   / sub.set_keep_tool(True)
sub.tolerance()   / sub.set_tolerance(0.02)
```

Defaults observed in NX 2606: `Keep Target` off, `Keep Tool` off,
`Tolerance` = `0.010 mm`.  NX remembers the checkbox values between command
invocations on the same session.

### Preview / Show Result / buttons

```python
sub.preview_enabled()
sub.toggle_preview()
sub.show_result()
sub.ok()                            # click OK, wait for Work in Progress to finish
sub.apply()                         # click Apply; the dialog stays open
sub.cancel()                        # close; already-applied features remain
```

`ok()` waits until the Subtract dialog and NX's `Work in Progress` window are
gone.  A Boolean on this fixture takes a few seconds.

### Gear menu and title bar

```python
menu = sub.open_dialog_options()
menu.items                          # visible items
sub.style()                         # "Less" or "More"
sub.set_style("Less")               # Subtract (Less): hides Settings
sub.toggle_collapsed_groups()       # Hide / Show Collapsed Groups
sub.save_favorite_as()              # opens "Save Favorite As" and ends command
sub.collapse_dialog() / .expand_dialog()
sub.reset()
sub.help()                          # opens the embedded NX Web Browser help
sub.close()                         # title-bar X
```

The gear menu contains `Subtract (Less)` / `Subtract (More)`, `Hide Collapsed
Groups` / `Show Collapsed Groups`, `Save Favorite` (disabled when no favorite
exists), `Save Favorite As...`, `Collapse Dialog`, `Reset` and `Help (F1)`.
`Subtract (Less)` removes the Settings group; `Subtract (More)` restores it.
`Save Favorite As...` ends the command and opens the `Save Favorite As` window
(`Save to` / `Level`, `Favorite` / `Name` / `Description`, OK / Cancel).
`Collapse Dialog` shrinks the docked dialog to its title bar; double-clicking
the title bar expands it again.

## Observed NX 2606 behaviour

* **Target** accepts one body; **Tool** can collect several tool bodies.
  Selecting both enables OK/Apply once NX finishes the selection.
* **Keep Target** / **Keep Tool**: with both off, the target becomes the
  Boolean result and the tool body is consumed.  `Keep Tool` leaves the
  original tool body in place (so it can hide the new pocket); `Keep Target`
  keeps the original target body and produces a new result body.
* **Tolerance 0** is rejected with an Alert Dialog:
  `Tolerance must be greater than or equal to 1e-05.`  The OK/Apply buttons
  stay disabled until a valid value is entered.
* **Preview** off shows the unmodified bodies; on shows the Boolean preview.
  **Show Result** toggles the result display.
* **Apply** creates the Subtract feature and leaves the dialog open; **Cancel**
  then closes the dialog while keeping the feature.  Ctrl+Z in the viewport
  undoes the applied feature.
* A tool body completely outside the target raises the NX alert
  `Tool body completely outside target body.` and no feature is created.
* **Less** / **More** dialog options persist across invocations.  The
  selection HUD `...` Options window only exists while a selection row is
  active; closing it returns to the Subtract dialog.

The captured manual with screenshots is published as
`nx-subtract-manual.zip` on the `nx` release tag of the ai-cad repository.
