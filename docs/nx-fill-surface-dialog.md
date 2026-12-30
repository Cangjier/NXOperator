# NX 2606 Fill Surface dialog objects

`op.open_fill_surface()` returns a `FillSurfaceDialog` for the NX 2606
**Surface > Base > Fill Surface** command (command search: `Ctrl+Space`,
`Fill Surface`). The docked dialog is 322 px wide at the right edge of the
1832x1026 desktop and is titled `Fill Surface`. Everything in the wrapper is
real pointer/keyboard input plus OCR; no NXOpen / journal / SDK path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
fs = op.open_fill_surface()
fs.boundary.select_at(642, 640)           # pick a boundary curve / edge
fs.boundary.rows()                        # [{'curve': 'Curve1', 'continuity': 'G0'}, ...]
fs.boundary.hud.choose_rule("Single Curve")
fs.boundary.continuity_menu(0)            # ['G0', 'G1', 'G2', 'Delete']
fs.boundary.set_continuity(0, "G1")       # right-click the cell -> menu item
fs.boundary.delete_row(3)                 # right-click the cell -> Delete
fs.shape_control.method.set_mode("Fullness")
fs.shape_control.fullness.set(5)          # Control Point Offset
fs.shape_control.method.set_mode("Fit to Curves")
fs.shape_control.fit_curves.select.select_at(790, 612)   # interior curves
fs.shape_control.method.set_mode("Fit to Facet Body")
fs.shape_control.facet.facet_body.select_at(900, 450)
fs.shape_control.facet.area_of_control.set(75)
fs.settings.expand()
fs.settings.patch_into_part.set_checked(True)
fs.settings.default_edge_continuity.set_mode("G1 (Tangent)")
fs.settings.g0_tolerance.set(0.02)
fs.footer.toggle_preview()
fs.footer.show_result()
fs.footer.apply()
fs.footer.ok()
fs.dialog_options.reset()
```

## Observed UI (NX 2606, English UI, 1832x1026)

### Entry

- Ribbon: **Surface > Base > Fill Surface**. Command search (`Ctrl+Space`)
  `Fill Surface` also opens it; the search popup lists the command description
  "Creates a surface from a set of boundary curves and/or edges."
- With no boundary curves selected the dialog shows `Boundary` >
  `Select Curve (0)`, the (empty) `Curve` / `Continuity` table,
  `Shape Control` > `Method` = `None`, `Settings` (collapsed), the `Preview`
  checkbox, `Show Result`, `OK` (disabled) / `Apply` (disabled) / `Cancel`.
- The viewport status bar asks for `Select chain of curves for boundary`.

### Boundary

- `Select Curve (n)` row plus the viewport HUD. The curve-rule list has nine
  entries (in order): `Single Curve`, `Connected Curves`, `Tangent Curves`,
  `Feature Curves`, `Face Edges`, `Sheet Edges`, `Region Boundary Curves`,
  `Curves in Group`, `Infer Curves`.
- The HUD `...` button opens a separate `Options` window with
  `Chain Between` (checkbox), `Tangent Angle (Degrees)` (0.5000 default) and
  `Close`.
- The table has the columns `Curve` and `Continuity`. Each selected curve gets
  a row; the continuity defaults to the `Default Edge Continuity` setting
  (`G0` for free sketch curves, `G1` for edges of a solid body).
- Right-clicking a `Continuity` cell opens the context menu
  `G0` / `G1` / `G2` / `Delete`. Choosing a value re-evaluates the surface;
  NX raises an alert such as `Some edge cannot have G1 continuity.` when the
  boundary cannot honour the requested continuity. `Delete` removes that
  curve row (and the curve from the boundary selection).
- Clicking a cell selects the row cell only; the continuity value is changed
  through the right-click menu, not by typing.

### Shape Control

`Method` dropdown (in order): `None`, `Fullness`, `Fit to Curves`,
`Fit to Facet Body`.

- **Fullness** shows `Control Point Offset` as a numeric field (`0` default,
  unit `mm` combo and a slider below it). The unit combo lists `mm`.
- **Fit to Curves** adds a second `Select Curve (0)` row (the interior fit
  curves); its HUD prompt is `Select curves as target`. Picking an interior
  curve adds it to that row. An interactive `Section` label with an orange
  handle is shown in the viewport.
- **Fit to Facet Body** adds `Select Facet Body (0)` plus the
  `Area of Control` slider (1..100, default 50), the `Attraction` slider
  (1..100, default 50) and the `Maximum Error:` / `Average Error:` readouts.
  A facet body can be produced in the same session with the
  `Facet Body from Body` command (command search).

### Settings

- `Patch into Part` — enabled and checked when the boundary is a closed loop
  of edges on a solid body (a hole); disabled for free curves / sheets.
- `Default Edge Continuity` — `G0 (Position)`, `G1 (Tangent)`,
  `G2 (Curvature)` (default `G1 (Tangent)`). It is the continuity assigned to
  newly selected boundary edges.
- `G0 Tolerance` — numeric field in `mm` (default `0.010`). The `mm` suffix is
  plain text (no unit dropdown).
- `Preview` checkbox and `Show Result` button; `Show Result` re-displays the
  preview surface.

### Footer and title bar

- Footer: `OK`, `Apply`, `Cancel`. `Apply` creates / updates the feature and
  keeps the dialog open; `Cancel` closes the dialog after an Apply and leaves
  the created features in the part. `OK` closes the dialog.
- Title bar: gear menu, undo/reset icon, help `?`, close `X`.
- Gear menu: `Dialog Options` (submenu with `Fill Surface (Less)` /
  `Fill Surface (More)`), `Hide Collapsed Groups` / `Show Collapsed Groups`,
  `Save Favorite` (disabled until a favorite exists), `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help (F1)`.
- `Save Favorite As...` opens a window with `Save to` / `Level` (`User`),
  `Favorite` / `Name`, `Description`, `OK`, `Cancel`.
- `Collapse Dialog` leaves only the title bar; double-clicking the title bar
  expands it again.
- `Reset` returns the command options to their defaults and clears the
  boundary selection in this build (`Select Curve (0)` afterwards).
- `Help` opens the docked `Web Browser` panel.
- Title-bar `?` also opens the `Web Browser` panel; the close `X` closes the
  command without applying.

### Alerts

A validation message from the command is a separate small window titled
`Fill Surface` (about 302x115 px) with an `OK` button, for example
`Some edge cannot have G1 continuity.` or `Some edge cannot have G2
continuity.`. `dialog.alerts_text()` reads it and `dialog.dismiss_alert()`
clicks OK.
