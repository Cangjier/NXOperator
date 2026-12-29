# NX 2606 Extend Sheet dialog objects

`op.open_extend_sheet()` returns an `ExtendSheetDialog` for the NX 2606
**Extend Sheet** command (Surface ribbon > Combine > Extend Sheet, or
Ctrl+Space command search `Extend Sheet`).  Every control is an object and
every action is real mouse/keyboard input located through OCR.  No NX SDK is
used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
ex = op.open_extend_sheet()

ex.hud.choose_rule("Single Edge")    # 7 edge rules on the viewport HUD
ex.edge.select_at(900, 363)          # pick a free sheet edge
ex.edge.count()                      # Select Edge (n) row

opts = ex.hud.options()              # HUD "..." Options window
print(opts.chain_between_checked(), opts.tangent_angle())
opts.close()

ex.limit.mode()                      # Offset | Until Selected
ex.offset.set(5)                     # Limit = Offset distance (mm)
ex.limit.set_mode("Until Selected")  # shows a Select Face (n) row
ex.face.select_at(700, 520)
ex.limit.set_mode("Offset")          # back to the Offset field

ex.settings.expand()
ex.settings.surface_shape.set_mode("Natural Curvature")  # Natural Tangent / Mirrored
ex.settings.edge_shape.set_mode("Automatic")             # Tangent / Orthogonal
ex.settings.body_output.set_mode("Extend Original Sheet")  # Extend as New Face / New Sheet
ex.settings.copy_original_body.set_checked(True)
ex.settings.tolerance.set(0.02)

ex.footer.preview_enabled()
ex.footer.toggle_preview()
ex.footer.show_result()
ex.footer.apply()                    # create the feature, keep the dialog open
ex.footer.ok()                       # create and close
ex.footer.cancel()

ex.dialog_options.open_menu()        # title-bar gear menu
ex.dialog_options.reset()
ex.dialog_options.undo()
```

## Groups and methods

### `edge` - `ExtendSheetSelection`

| Method | Meaning |
|---|---|
| `row()` / `count()` | OCR line and selected edge count of `Select Edge (n)` |
| `activate()` | click the selection row |
| `select_at(x, y)` | click an edge in the viewport, return the new count |
| `hud.filter()` | current selection rule |
| `hud.choose_rule(name)` | choose one of the seven rules |
| `hud.options()` | open the HUD `...` **Options** window |

The Edge HUD rules, in NX 2606 order: `Single Edge` (default),
`Connected Edges`, `Tangent Edges`, `Feature Edges`,
`Outer Edges of Faces`, `Sheet Edges`, `Feature Intersection Edges`.
The rule box widens when the disabled `Body Faces` filter is shown beside it;
`hud.choose_rule` locates the popup rows through OCR.

The HUD `...` **Options** window has `Chain Between`, `Tangent Angle
(Degrees)` (default `0.5`), plus `Close`.  `opts.chain_between_checked()`,
`opts.toggle_chain_between()`, `opts.tangent_angle()` and
`opts.set_tangent_angle(value)` drive it; the object is a context manager
that closes itself on exit.

### `limit` / `offset` / `face`

| Object | Values / methods |
|---|---|
| `limit` (`ExtendSheetChoice`) | `mode()` / `set_mode("Offset")` / `set_mode("Until Selected")` |
| `offset` (`TrimValue`) | `value()` / `set(mm)` — the Offset row only exists for Limit = Offset |
| `face` (`ExtendSheetSelection`) | `count()` / `select_at(x, y)` — `Select Face (n)` appears when Limit = Until Selected |

`Limit` has exactly two values on this build: `Offset` (a distance in mm,
default `5`) and `Until Selected` (the Offset field is replaced by
`Select Face (n)` for the boundary face that limits the extension).

### `settings`

| Object | Values |
|---|---|
| `surface_shape` | `Natural Curvature` (default), `Natural Tangent`, `Mirrored` |
| `edge_shape` | `Automatic` (default), `Tangent`, `Orthogonal` |
| `body_output` | `Extend Original Sheet` (default), `Extend as New Face`, `Extend as New Sheet` |
| `copy_original_body` | checkbox; enabled only for `Extend Original Sheet` (disabled for the two new-body outputs) |
| `tolerance` | numeric, default `0.010 mm` |

The narrow docked panel clips the `Body Output` label in OCR (`Botpy Ouput`,
`Bopdy Oput`, ...); `ExtendSheetChoice` knows those aliases.
`settings.expand()` / `.collapse()` / `.expanded()` operate the group and
`settings.values()` returns a dict of all five settings (expanding first).

### `footer` - `ExtendSheetFooter`

`preview_enabled()`, `toggle_preview()`, `show_result()`, `apply()` and
`ok()`.  `Apply` creates the Extend Sheet feature and keeps the dialog open
(the selection is cleared and the dialog returns to its defaults); `OK`
creates the feature and closes the dialog; `Cancel` closes without creating.

### `dialog_options` - `ExtendSheetDialogOptions`

The title-bar gear menu holds: `Extend Sheet (Less)`,
`Extend Sheet (More)`, `Hide Collapsed Groups`, `Save Favorite`,
`Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.
`reset()` restores the defaults (Offset 5, Natural Curvature, Automatic,
Extend Original Sheet, unchecked Copy Original Body, Tolerance 0.010).
`undo()` clicks the title-bar Undo (circular arrow) button;
`help_icon()` clicks `?`; `close()` clicks the `X`.

## Observed behaviour (NX 2606, 1832x1026)

- Fixture: a 100 x 60 sketch rectangle extruded as a **Sheet** body for
  40 mm — four planar faces and eight boundary edges.
- With the default `Single Edge` rule one click on the top edge gives
  `Select Edge (1)`.  Ctrl+A in the viewport selects all eight edges.
- `Limit = Offset`, Offset = 5 and Apply create an Extend Sheet feature that
  extends the picked face by 5 mm along the edge; the dialog stays open.
- With `Body Output = Extend as New Face` / `Extend as New Sheet` the
  `Copy Original Body` check box is disabled and a disabled `Body Faces`
  filter appears in the HUD.
- `Surface Extension Shape` and `Edge Extension Shape` are dropdowns even on
  an analytic planar sheet; the shape values steer the extension of
  non-analytic B-surfaces.
