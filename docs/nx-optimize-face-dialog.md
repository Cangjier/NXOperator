# NX 2606 Optimize Face dialog objects

`op.open_optimize_face()` returns an `OptimizeFaceDialog` for the NX 2606
**Optimize Face** command (Home → Synchronous Modeling → More → Optimize Face,
or Ctrl+Space command search `Optimize Face`).  Every control is a real UI
action located with OCR / pixel sampling; no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dlg = op.open_optimize_face()          # opens the command when needed
dlg.hud.rule()                         # "Single Face"
dlg.hud.rules()                        # all eight face rules
dlg.hud.set_rule("Feature Faces")
dlg.face.select_at(900, 430)           # Select Face (6) on the fixture Block
dlg.settings.tolerance.set(0.03)       # 322 px docked window, right edge
dlg.settings.report.checked()          # True
dlg.settings.report.toggle()
color = dlg.settings.open_color("High Interest")   # Object Color window
color.select_rgb((0, 255, 0)); color.ok()
options = dlg.hud.open_options()       # Options window (Chain Between ...)
options.tangent_angle(); options.close()
dlg.footer.apply()                     # commits, dialog stays open
dlg.confirmation_text()                # "This operation removes parameters ... Yes No"
dlg.confirm_yes()                      # parametric Block -> non-parametric Body
rep = dlg.report_lines()               # "Optimize Face Report for Body (1)" window
dlg.close_report()
dlg.footer.cancel()                    # closes without further commit
```

## Window

Title `Optimize Face`, 322 × 417 px, docked at the top-right of the main
window.  The title bar has Help (`?`) and Close (`X`) only — there is no gear /
Dialog Options menu.  NX titles the confirmation modal `Optimize Face` too
(390 × 116, `This operation removes parameters from the feature. Yes / No`);
the dialog window is recognised by its height.

## Objects

| Object | Methods |
| --- | --- |
| `dlg.face` (`OptimizeFaceFace`) | `line()`, `count()`, `select_at(x, y)` (click a face in the viewport, returns `Select Face (n)`), `activate()` (re-arm the HUD picker), `find_interesting_faces()`, `button_line()`, `button_tooltip()` |
| `dlg.hud` (`OptimizeFaceHud`) | `rule()`, `rules()`, `open_rule_menu()`, `set_rule(name)`, `open_options()`, `options()` |
| `dlg.settings` (`OptimizeFaceSettings`) | `checks()`, `body_last_cleaned()`, `.emphasize_faces_and_edges` / `.check_faces` / `.clean_body_before_optimize` / `.report` (each `OptimizeFaceCheck`: `line()`, `checked()`, `toggle()`, `set_checked(bool)`), `.tolerance` (`OptimizeFaceValue`: `text()`, `value()`, `set(v)`), `swatch_center(which)`, `color_rgb(which)`, `open_color(which)` |
| `dlg.footer` (`OptimizeFaceFooter`) | `button(label)`, `enabled(label)` (pixel: teal fill = enabled), `ok()`, `apply()`, `cancel()` |
| `dlg` | `open(op)`, `exists()`, `refresh()`, `focus()`, `lines()`, `text()`, `rule()`, `rules()`, `set_rule()`, `count()`, `select_at()`, `find_interesting_faces()`, `tolerance()`, `set_tolerance()`, `checks()`, `body_last_cleaned()`, `open_color()`, `ok()`, `apply()`, `cancel()`, `alert_text()`, `dismiss_alert()`, `confirmation_text()`, `confirm_yes()`, `confirm_no()`, `report_window()`, `report_lines()`, `close_report()` |
| `OptimizeFaceColorDialog` | `lines()`, `row()`, `find_text()`, `set_find()`, `subsets()`, `set_subset()`, `palette_region()`, `find_color(pred)`, `select_rgb(rgb)`, `select_color_name(name)`, `select_at(x, y)`, `inherit_select_object()`, `ok()`, `cancel()` |
| `OptimizeFaceOptions` | `lines()`, `row()`, `tangent_angle()`, `set_tangent_angle(v)`, `chain_between_checked()`, `set_chain_between(bool)`, `close()` |

## Face rules (viewport HUD)

Eight entries in observed order:
`Single Face` (default), `Tangent Faces`, `Feature Faces`, `Body Faces`,
`Region Faces`, `Boss or Pocket Faces`, `Rib Faces`, `Slot Faces`.
The rule popup is a separate owner-drawn NX window; the wrapper OCRs the
popup window itself (full-screen GDI capture misses layered popups, so use
the composite screenshot helper for manual pictures).

Observed selections on the 100 × 60 × 30 fixture Block (click on the top face):

| Rule | Select Face (n) | Remark |
| --- | --- | --- |
| Single Face | 1 | additional face click → 2 |
| Tangent Faces | 1 | |
| Feature Faces | 6 | all faces of the Block feature |
| Body Faces | 6 | |
| Region Faces | 0 | region rules wait for boundary faces / MB2, a plain click selects nothing |
| Boss or Pocket Faces | 6 | on a primitive Block the whole body is selected |
| Rib Faces | 6 | same |
| Slot Faces | 1 | same fallback |

The HUD ``...`` button swaps the dialog in place for the 322 × 126
**Options** window (title `Options`): `Chain Between` check box,
`Tangent Angle (Degrees)` numeric field (default `0.5000`), `Close`.
The window can take ~2 s to appear; `open_options()` polls for it.

## Settings

- `Emphasize Faces and Edges` — default off.
- `High Interest` (red swatch) and `Medium Interest` (yellow swatch) — click
  opens the **Object Color** window (title `Object Color`, 322 × 683):
  Palette group with `Find` edit field and `Subsets` dropdown
  (`All (By Color)` / `Favorites` / `All (By Index)`), a colour grid,
  `Inherit` group with `Select Object`, and `OK` / `Cancel`.  Picking green
  turns the High Interest swatch green `(0,255,0)`; restoring red returns
  `(255,0,0)`.  The wrapper picks a flat palette swatch by pixel colour
  (`select_rgb`), so no hard-coded swatch coordinates are needed.
- `Check Faces` — default off; when on the body is displayed in the light
  "check" shading (the whole Block turns pale).
- `Clean Body before Optimize` — default on.
- `Body last cleaned: Unknown` → after the first selection the line reads
  `Block (1) last cleaned: Unknown`; it stays `Unknown` until an Optimize is
  applied.
- `Report` — default on.  After Apply/OK and confirming the parameter warning
  an **Information** window appears:
  `Optimize Face Report for Body (1)` with Face Count Before/After
  (`Plane 6 → 6`, `Total 6 → 6`) and Edge Count (`Line 12 → 12`, `Total 12 → 12`).
- `Tolerance` — numeric field, default `0.010 mm`.  `0` is shown as `0.000 mm`
  and raises the bottom-right `Alerts Windows` toast
  `Tolerance must be greater than or equal to 1e-05.`; a non-numeric entry is
  rejected (field falls back to `0.000`, same alert).  Earlier probes with a
  partially selected field also showed the modal `Input Validation`
  (`The input '...' could not be evaluated.`) and the follow-up notice
  `Replacing with the value: 0.001`.  The wrapper sets the field with
  double-click → Ctrl+A → type → Enter.

## Footer and commit semantics

- `OK` / `Apply` are disabled (white) until a face is selected; `Cancel` is
  always enabled (teal).
- `Apply` commits and keeps the dialog open; `OK` commits and closes it;
  `Cancel` closes without committing further changes.
- Applying to a parametric `Block (1)` raises the modal
  `Optimize Face — This operation removes parameters from the feature. Do you
  want to continue? Yes / No`.  With **Yes** the feature becomes the
  non-parametric `Body (1)` (`UNPARA` in the Feature column of Model History);
  after confirmation the report window opens when `Report` is on.
- `Ctrl+Z` undoes the commit and restores `Block (1)` (`BLOCK`, parametric)
  in one step.
- The status bar shows `Select faces to optimize`, then
  `Face selected` / `Face selected - total 6`; the HUD is not redrawn after
  closing the Options window until the picker is re-armed (`face.activate()`).

## Notes

- The docked window is a layered popup window: full-screen GDI screenshots
  need the composite-with-popup-windows helper for rule menus and tooltips.
- NX may persist `Check Faces` across dialog openings in a session; the
  wrapper samples the actual tick colour, so always read `checked()` rather
  than assuming defaults.
