# NX 2606 Intersect (Boolean) dialog

`op.open_intersect()` returns an `IntersectDialog` that wraps the NX 2606
**Intersect** command.  Like the other dialog modules it drives the real UI
only: OCR locates labels, pointer and keyboard input perform the actions.  No
NXOpen / journal path is used.

On the captured NX 2606 build the command is **not** a visible button on
Home > Base (that group shows Unite and Subtract); the Base group `More`
popup does not list it either.  The reliable entry is the **Command Search**
(`Ctrl+Space`): typing `Intersect` lists it under *Suggested Commands*, above
*Intersection Curve* and *Surface Intersection Analysis*.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
inter = op.open_intersect()
inter.target.select_at(600, 700)   # target body in the viewport
inter.tool.select_at(950, 400)     # tool body in the viewport
inter.set_keep_tool(True)          # keep the original tool body
inter.set_tolerance(0.02)          # mm
inter.footer.ok()                  # commit and wait for NX
```

## Object map

| Object | What it wraps |
| --- | --- |
| `inter.target` | **Target** `Select Body (n)` row and viewport picking |
| `inter.tool` | **Tool** `Select Body (n)` row and viewport picking |
| `inter.hud` | Selection HUD: body filter dropdown and `...` Options |
| `inter.settings` | **Settings** group: `Keep Target`, `Keep Tool`, `Tolerance` |
| `inter.preview` | **Preview** checkbox |
| `inter.footer` | `Show Result`, `OK`, `Apply`, `Cancel` |
| `inter.dialog_options` | Gear menu, title-bar Help and Close |

The dialog is a 322 px wide docked window at the right edge of a 1832x1026
screen and has the same layout as Subtract.

### Selection rows

`inter.target` and `inter.tool` are `IntersectSelection` objects.  Both rows
are labelled `Select Body (n)`; Target is occurrence 0, Tool occurrence 1.

```python
inter.target.activate()            # make the row the active picker
inter.target.count()               # number in "Select Body (n)"
inter.target.select_at(x, y)       # activate + click viewport + return count
inter.target.clear()               # click the row's X
```

If a body is already selected in the viewport when the command opens, NX puts
it in Target (`Select Body (1)`) and activates the Tool row.  With nothing
selected both rows start at `Select Body (0)`.

The viewport HUD (`inter.hud`) appears while a row is active:

```python
inter.hud.visible()
inter.hud.current()                # current body filter
inter.hud.open_filter_menu().items # filter popup
inter.hud.set_filter("Feature Bodies")
options = inter.hud.open_options() # the "..." Options window
options.texts()                    # Chain Between / Tangent Angle / Close
options.set_tangent_angle(0.75)
options.close()
```

The body filter dropdown offers `Single Body`, `Feature Bodies` and
`Bodies in Group`.  The `...` Options window contains a greyed `Chain Between`
row, `Tangent Angle (Degrees)` (default `0.5000`) and `Close`; pressing Enter
in the angle field closes the Options window and returns to Intersect.

### Settings

The Settings group is collapsible; the helpers expand it automatically.

```python
inter.settings.expanded()
inter.settings.expand() / .collapse()
inter.keep_target() / inter.set_keep_target(True)
inter.keep_tool()   / inter.set_keep_tool(True)
inter.tolerance()   / inter.set_tolerance(0.02)
```

Defaults observed in NX 2606: `Keep Target` off, `Keep Tool` off,
`Tolerance` = `0.010 mm`.

### Preview / Show Result / buttons

```python
inter.preview_enabled()
inter.toggle_preview()
inter.show_result()
inter.ok()                         # click OK, wait for Work in Progress to finish
inter.apply()                      # click Apply; the dialog stays open
inter.cancel()                     # close; already-applied features remain
```

`ok()` waits until the Intersect dialog and NX's `Work in Progress` window are
gone.

### Gear menu and title bar

```python
menu = inter.open_dialog_options()
menu.items                         # visible items
inter.style()                      # "Less" or "More"
inter.set_style("Less")            # Intersect (Less): hides Settings
inter.toggle_collapsed_groups()    # Hide / Show Collapsed Groups
inter.save_favorite_as()           # opens "Save Favorite As"
inter.collapse_dialog() / .expand_dialog()
inter.reset()
inter.help()                       # opens the embedded NX Web Browser help
inter.close()                      # title-bar X
```

The gear menu contains `Intersect (Less)` / `Intersect (More)`,
`Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite` (disabled
when no favorite exists), `Save Favorite As...`, `Collapse Dialog`, `Reset`
and `Help (F1)`.  `Intersect (Less)` removes the Settings group;
`Intersect (More)` restores it.  `Hide Collapsed Groups` removes collapsed
group headers from the dialog; once hidden the menu offers
`Show Collapsed Groups` to bring them back.  `Collapse Dialog` shrinks the
docked dialog to its title bar; double-clicking the title bar expands it
again.

## Observed NX 2606 behaviour

* Selecting both Target and Tool enables OK/Apply once NX finishes the
  selection; the viewport shows the intersection preview.
* **Keep Target** / **Keep Tool**: with both off, both input bodies are
  consumed and the result is one new body (on the 100x60x30 + 40x40x40
  fixture, the 40x40x20 common volume).  `Keep Target` keeps the original
  target body and creates the result as a new body; `Keep Tool` keeps the
  original tool body.
* **Tolerance 0** is rejected with an Alert Dialog:
  `Tolerance must be greater than or equal to 1e-05.`
* **Preview** off shows the unmodified bodies; on shows the Boolean preview.
  **Show Result** toggles the result display.
* **Apply** creates the Intersect feature and leaves the dialog open;
  **Cancel** then closes the dialog while keeping the feature.  Ctrl+Z in the
  viewport undoes the applied feature.
* **Reset** clears the Target and Tool selections (`Select Body (0)` /
  `Select Body (0)` in this capture).
* **Help** opens the embedded Web Browser showing the Intersect help page
  (`Creates a body containing the shared volume or area between a target
  body and one or more tool bodies.`).

The captured manual with screenshots is published as
`nx-intersect-manual.zip` on the `nx` release tag of the ai-cad repository.
