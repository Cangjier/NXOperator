# NX 2606 Sew dialog objects

`op.open_sew()` returns a `SewDialog` for the NX 2606 **Sew** command
(Home > Surface > Combine > Sew, or Ctrl+Space command search `Sew`). Every
control is a real UI action: OCR finds the label, the pointer clicks it and
the keyboard types values. No NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
sew = op.open_sew()
sew.type.set_type("Sheet")          # Sheet / Solid
sew.target.select_at(980, 553)      # Select Sheet Body (n) - the whole body
sew.tool.select_at(948, 590)        # one or more tool sheet bodies
sew.sheet_boundaries.expand()
sew.sheet_boundaries.set_display("Temporary")   # None / Temporary / Persistent
sew.settings.expand()
sew.settings.keep_target.set_checked(True)
sew.settings.keep_tool.set_checked(True)
sew.settings.optimize_faces.set_checked(False)
sew.settings.set_body_type("Sheet")             # Solid / Sheet
sew.settings.set_tolerance(0.01)
sew.footer.show_result()
sew.footer.apply()                  # create the feature, keep the dialog
sew.footer.ok()                     # create the feature and close
```

```python
# Type = Solid: face rows, Search Common Faces and Tolerance only
sew.type.set_type("Solid")
sew.target.select_at(980, 553)      # Select Face (n)
sew.tool.select_at(948, 590)
sew.common_faces.click()            # Search Common Faces
sew.settings.set_tolerance(0.02)
sew.footer.ok()
```

## Objects

| Object | Methods |
| --- | --- |
| `sew.type` | `mode()`, `set_type("Sheet"/"Solid")`, `open_menu()`, `shortcuts_shown()`, `toggle_shortcuts()` |
| `sew.target` | `Select Sheet Body (n)` (Sheet) or `Select Face (n)` (Solid): `count()`, `label_text()`, `activate()`, `select_at(x, y)`, `clear()`, `row()` |
| `sew.tool` | same as `sew.target` |
| `sew.target.hud` / `sew.hud` | `filter()`, `choose_rule("Single Body")`, `options()` |
| `sew.hud.options()` | `chain_between_checked()`, `toggle_chain_between()`, `tangent_angle()`, `set_tangent_angle(v)`, `close()` |
| `sew.sheet_boundaries` | `expand()`, `collapse()`, `display()`, `set_display(name)`, `boundary_display` (`TrimChoice`: `open_menu()`, `mode()`, `set_mode()`) |
| `sew.settings` | `expand()`, `collapse()`, `keep_target`, `keep_tool`, `optimize_faces`, `check_tangency` (`SewCheck`: `checked()`, `toggle()`, `set_checked(bool)`), `body_type`, `tolerance`, `values()`, `set_body_type(name)`, `set_tolerance(v)`, `body_type_value()`, `tolerance_value()` |
| `sew.common_faces` | `Search Common Faces` (Solid): `exists()`, `click()`, `row()` |
| `sew.footer` | `preview_enabled()` (`None` when the command offers no Preview), `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `sew.dialog_options` | `open_menu()`, `style()`, `set_style("Less"/"More")`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `collapsed()`, `reset()`, `help()`, `close()` |
| `sew.hud.options().chain_between_checked()` | reads `Chain Between` from the HUD Options window |

## Observed NX 2606 option lists

* **Type** arrow menu: `Sheet`, `Solid`, `Show Shortcuts` / `Hide Shortcuts`.
  `Sheet` exposes Target / Tool as `Select Sheet Body (n)`, the
  `Sheet Boundaries` group, the full `Settings` group and the `Preview`
  checkbox. `Solid` turns Target / Tool into `Select Face (n)`, adds
  `Search Common Faces`, drops `Sheet Boundaries` and `Preview`, and keeps
  only `Tolerance` under Settings.
* **Selection HUD** (Sheet type): one rule, `Single Body`; its `...` Options
  window holds `Chain Between` and `Tangent Angle (Degrees)` (default
  `0.5000`) plus `Close`. `Solid` has no selection-rule HUD.
* **Sheet Boundaries > Boundary Display**: `None`, `Temporary`, `Persistent`.
  It only changes the boundary display of the sheet bodies, not the sew
  result.
* **Settings**: `Keep Target`, `Keep Tool`, `Optimize Faces`, `Check Tangency`,
  `Body Type` (`Solid`, `Sheet`; default `Solid`), `Tolerance` (default
  `0.010 mm`). Checking `Optimize Faces` shows a rollover description
  ("Connected faces with same math will be joined together when possible.").
* **Footer**: `Preview` (Sheet only, checked by default), `Show Result`,
  `OK`, `Apply`, `Cancel`. `OK`/`Apply` are disabled until a Target (and a
  Tool for a valid sew) is selected.
* **Title-bar gear menu**: `Sew (Less)`, `Sew (More)`, `Hide Collapsed Groups`
  / `Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog` / `Expand Dialog`, `Reset`, `Help (F1)`. `Sew (Less)`
  hides the `Sheet Boundaries` and `Settings` groups; `Sew (More)` shows
  them.
* **Save Favorite As**: a `User` favorites dropdown, `Name`, `Description`,
  `OK` and `Cancel`.

## Notes

* Selections are made by body (the `Single Body` rule). In a 1832x1026
  screen the Sew dialog is a 322 px docked window at the right edge; the
  viewport rule HUD sits near the top centre.
* `Keep Target` / `Keep Tool` are off by default, so `OK` replaces the
  selected Target and Tool bodies with the sewn result. With both checked,
  the originals stay and a new sewn body is added (`Apply` creates the same
  feature and keeps the dialog open).
* The Sew dialog remembers the last Type, flags and Tolerance between
  invocations; `dialog_options.reset()` restores the NX defaults.
* Enter in the HUD `Tangent Angle (Degrees)` field commits the value and
  closes the Options window; reopen `sew.hud.options()` for another edit.
* `SewCheck` reads the box interior (mint/teal fill) instead of the outline:
  the shared `TrimCheck` heuristic counts the blue-grey outline as a check on
  this dialog. The rollover description of `Optimize Faces` can overlap the
  rows below while the pointer is over it; `SewCheck.toggle()` moves the
  pointer off the dialog.
