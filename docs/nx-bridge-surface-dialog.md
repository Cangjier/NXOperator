# NX 2606 Bridge Surface dialog objects

`op.open_bridge_surface(first_edge=(x, y))` returns a
`BridgeSurfaceDialog` for the NX 2606 **Bridge Surface** command.  The
command is *selection-first*: Ctrl+Space `Bridge Surface` (or `Insert >
Detail Feature > Bridge Surface...`, or the Surface tab `Base` group `More`
gallery → `Blend Gallery` → `Bridge Surface`; NX describes it as
"Creates a sheet body that joins two faces.") starts an edge-picking mode.
The first picked edge (or a face near an edge) raises the 322 px docked
dialog at the right edge, paints `Select Edge 1 (1)` and activates the
`Select Edge 2` row; the second pick enables OK.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
bridge = op.open_bridge_surface(first_edge=(740, 390))
bridge.edges.edge2.select_at(1210, 560)      # real viewport pick
bridge.shape.edge1_continuity.set_mode("G2 (Curvature)")
bridge.shape.edge2_continuity.set_mode("G2 (Curvature)")
bridge.shape.flow_direction.set_mode("Isoparametric")
bridge.shape.tangent_control.set_mode("Linear")
bridge.shape.edge1_start.set(2); bridge.shape.edge1_end.set(3)
bridge.shape.edge2_start.set(4); bridge.shape.edge2_end.set(5)
bridge.limits.set_edge("Edge 2", start=20, end=80, offset=10)
bridge.limits.link_start_handles.set_checked(True)
bridge.limits.percent_offset.move_slider_to(0.5)
bridge.settings.set_preview(True)
bridge.footer.ok()                            # creates "Bridge Surface (n)"
```

All methods drive the real dialog with OCR labels, pointer and keyboard;
no NX SDK is used.

## Objects

| Object | Controls |
| --- | --- |
| `edges.edge1`, `edges.edge2` | Each: `mode()` / `set_mode("Edge" \| "Curve")` (radio), selection row `select_at(x, y)`, `count()`, `clear()` (radio round-trip), `reverse_direction()`. Switching the radio empties that row. There is **no** clear (X) button — the X-shaped glyph next to `Reverse Direction` is the button icon. |
| `shape.edge1_continuity`, `shape.edge2_continuity` | Dropdown `G0 (Position)`, `G1 (Tangent)`, `G2 (Curvature)`, `G3 (Flow)` (G1 default for both). |
| `shape.flow_direction` | `Not Specified`, `Isoparametric`, `Perpendicular`, `Adjacent Edges`. |
| `shape.tangent_control` | `Constant` (default) or `Linear`; `Show Shortcuts` is a menu row. |
| `shape.edge1_constant`, `shape.edge2_constant` | Constant-mode numeric fields (default 1). |
| `shape.edge1_start`, `edge1_end`, `edge2_start`, `edge2_end` | Linear-mode numeric fields (default 1). `shape.set_linear(which, start, end)`, `shape.set_constant(which, value)`. |
| `shape.reverse_edge1_direction()`, `shape.reverse_edge2_direction()` | The two `Reverse Direction` buttons of the Shape group. |
| `limits.link_start_handles`, `limits.link_end_handles`, `limits.end_to_end` | Check boxes. |
| `limits.tab("Edge 1" \| "Edge 2")` | Per-edge tabs; `set_edge(which, start=, end=, offset=)` switches and sets. |
| `limits.percent_start`, `percent_end`, `percent_offset` | `value()`, `set(v)`, `slider_fraction()`, `drag_slider(dx)`, `move_slider_to(fraction)`. Defaults 0 / 100 / 0. Track: 265 px starting at `window.x + 28`, 28 px below the value line; handle RGB (0,121,147). |
| `settings.preview` | `Preview` check box (default on). `settings.set_preview(bool)`, `preview_enabled()`. |
| `settings.show_result_button` / `settings.show_result()` | `Show Result` button. |
| `footer` | `ok()`, `apply()`, `cancel()`, `ok_enabled()` (NX paints enabled OK as `OK >`). |
| `dialog_options` | Gear menu: Dialog Options Less/More (only in Less style), Hide/Show Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help; `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()`, `help_titlebar()`, `save_favorite_as()`. |
| `hud` | Viewport rule shown while a selection row is active: `Infer Curves`. |
| `counts()` | `(edge1_count, edge2_count)`. |

## Observed NX 2606 behaviour

* **Selection-first** — searching `Bridge Surface` and clicking the result
  leaves NX waiting for a pick; only the first pick raises the dialog. The
  dialog opened with both rows `(0)` after a plain left click on a face in
  some runs, so the wrapper always clicks the row and then the viewport
  point via `select_at`. `OK` stays `OK` (disabled) until both rows report
  `(1)`.
* **Radio Edge/Curve** — choosing `Curve` changes the row label to
  `Select Curve 1/2 (0)` and empties it.  `clear()` switches the radio to
  the other kind and back.
* **Reverse Direction** — exists once per Edge row (Edges group) and once
  after each Continuity dropdown (Shape group).  It flips the direction of
  the bridge at that end; the preview updates.
* **Shape** — `Tangent Control = Constant` shows `Edge 1 Constant` /
  `Edge 2 Constant`; `Linear` shows `Edge 1 Start`, `Edge 1 End`,
  `Edge 2 Start`, `Edge 2 End` and the dialog grows from 914 to 964 px.
  The fields appear a moment after the dropdown change.
* **Edge Limit** — values are stored per tab (setting Edge 2 to 20/80/10
  leaves Edge 1 at 0/100/0).  With `Link Start Handles` on, changing one
  edge's `%Start` moves the other edge's start to the same value (observed
  20→10 when linking, then 10→30 through the edit).  `Link End Handles`
  links `%End` the same way.  `End to End` was observed to reset `%Start` /
  `%End` to 0 / 100 for both edges and to clear the two link boxes; in one
  run the numbers only refreshed after NX settled, so re-read before
  relying on them.  Dragging the `%Offset` slider from fraction 0.117 to
  0.498 changed its value from 10.0 to 10.2 — the slider and the field are
  the same parameter.
* **Alerts** — `Output is self-intersecting.` was raised while previewing
  G2/Linear with non-default handle values; `Unable to approximate
  string.` appeared when the command was reopened on the same fixture.
  The alerts are NX notifications at the lower right and do not close the
  dialog.
* **Settings** — `Preview` unchecked hides the orange preview shading and
  the candidate surface.  The check box carries the NX focus highlight
  (mint) when clicked, so `checked()` samples the box interior for the
  tick colour instead of counting blue pixels in the row.
* **Footer** — `OK >` creates the feature and closes the dialog (Part
  Navigator shows `Bridge Surface (n)` with type `BRIDGES`); `Cancel`
  closes without creating.  `Apply` is present in the same footer.
* **Gear menu** — items seen: `Dialog Options` (with `More`/`Less`
  submenu; only listed while the dialog is in the Less style),
  `Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.
  `Collapse Dialog` shrinks the dialog to its title bar; `expand()`
  double-clicks the title bar to restore it.  `Save Favorite As...` opens a
  322x275 window with `Level` (User), `Favorite` `Name`, `Description`,
  `OK` and `Cancel`.  `Help` opens the NX help in the system browser.
* **Reset** — observed to rebuild the dialog: Tangent Control returned to
  `Constant`, Edge Limit to 0 / 100 / 0 and Edge 2 Continuity to
  `G1 (Tangent)`; Edge 1 Continuity (`G2 (Curvature)`), both selections
  (still `(1)`) and the last numeric Shape fields stayed; Flow Direction
  came back as `Isoparametric`.  Do not use Reset to clear selections.
* **Groups** — clicking a group header (`Edges`, `Shape`, `Edge Limit`,
  `Settings`) folds/unfolds it; `Hide Collapsed Groups` in the gear menu
  controls whether folded groups show a placeholder.
* **HUD** — while a selection row is active the viewport shows the
  `Infer Curves` rule with quick-pick icons.  The status bar reads `Select
  a face near an edge or an edge`.

Screenshots of every operation are in the `nx-bridge-surface-manual.zip`
asset of the `nx` release of the AI-CAD repository.
