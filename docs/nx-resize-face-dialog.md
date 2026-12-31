# NX 2606 Resize Face dialog objects

`nxoperator.resize_face` wraps the Siemens NX 2606 **Resize Face** command
(Synchronous Modeling) through real UI input only (OCR + pointer + keyboard).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_resize_face()               # Ctrl+Space search "Resize Face"
dlg.face.select_at(1075, 540)             # pick a cylindrical face (hole wall)
dlg.face.count()                          # 1
dlg.diameter.value()                      # 30.0  (mm, picked face diameter)
dlg.diameter.set(20)                      # typed into the Diameter field
dlg.face_finder.select_tab("Settings")    # Results / Settings / Reference
dlg.face_finder.use_face_finder()         # True
dlg.face_finder.criteria()                # ["Select Equal Radius"]
dlg.face_finder.select_tab("Reference")
dlg.face_finder.reference()               # "Absolute - Work Part"
dlg.hud.open_rule_menu()                  # ["Single Face"]
opts = dlg.hud.options()                  # Options window
opts.tangent_angle()                      # 0.5
opts.close()
dlg.diameter.open_value_menu().items      # Measure... / = Formula... / ...
dlg.dialog_options.items()                # the seven gear-menu items
dlg.footer.apply()                        # Resize Face (n) in Model History
dlg.footer.cancel()                       # closes the dialog
```

## Observed NX 2606 English UI (1832x1026)

| Area | Detail |
|---|---|
| Entry | Ctrl+Space command search `Resize Face` (one *Commands* row). The Home ribbon's Synchronous Modeling `More` gallery did not show it in this session. |
| Window | Docked 322 x 468 px at the right screen edge, title `Resize Face`; collapsed to a 322 x 24 px title bar. |
| Face group (collapsible) | `Select Face (n)` row (red mark until a valid face, green check after), tabs `Results` / `Settings` / `Reference`, `Found` list. |
| Valid faces | Cylindrical faces (hole wall, boss lateral face). A planar-face click is ignored, the count stays unchanged. Clicking a selected face again keeps it selected. Multiple cylindrical faces accumulate (`Select Face (2)`). |
| HUD | Viewport rule dropdown with one entry `Single Face` + `...` button. |
| HUD Options | Window titled `Options`, 322 x 126 px: `Chain Between` (greyed/off), `Tangent Angle (Degrees)` 0.5000, `Close`. |
| Results tab | `Found` list. With Use Face Finder on and an equal-radius boss + hole present, the list stayed empty; related faces were picked manually. |
| Settings tab | `Use Face Finder` (on), `Select Equal Radius` (on), `Select Symmetric` (off). Each row is `[checkbox][option icon][label]`; the tick is dark, so the checkbox interior is examined by pixels (`ResizeFaceCheck`). |
| Reference tab | `Reference` dropdown: `Absolute - Work Part` (default), `Absolute - Displayed Part`, `WCS - Displayed Part`, `New CSYS`. |
| Size group (collapsible) | `Diameter` mm field: `0` with no face picked, the picked diameter (e.g. `30`) after a valid pick. Its drop-down arrow opens the NX value menu: `Measure...`, `= Formula...`, `f(x) Function...`, `Extended Text...`, `Reference`, recent values (`0.0000[mm]`, `100.0000[mm]`, `60.0000[mm]`, `40.0000[mm]`, ...), `Make Constant`. |
| Preview | Changing Diameter (e.g. 30 -> 40) updates the preview in place. `Show Result` button + magnifier icon. |
| Footer | `OK` / `Apply` / `Cancel`; disabled until a valid face is picked. |
| Apply | Creates `Resize Face (n)` in Model History and keeps the dialog open with `Select Face (0)` while the typed Diameter stays. |
| OK | Same validation as Apply; closes on success. |
| Cancel | Closes the dialog; an already committed feature remains. `Ctrl+Z` after closing removes it. |
| Error | Invalid geometry (e.g. 3040 mm, or a boss grown into a neighbouring hole) raises a modal message box titled `Resize Face`: `A face does not intersect properly and its edges cannot adapt.` with one `OK` button. |
| Gear menu | Seven items: `Resize Face (Less)`, `Resize Face (More)`, `Save Favorite` (disabled until a favourite exists), `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help` (F1). No `Dialog Options` submenu. `Reset` restored the dialog style/settings; a picked face and a typed 35 stayed. |
| Save Favorite As | 322 x 275 px window: `Save to` `Level` = `User`, `Favorite Name`, `Description`, `OK` / `Cancel`. |

## Objects

- `ResizeFaceDialog` (`.window`, `.text()`, `.find()`, `.refresh()`, `.exists()`,
  `.face`, `.hud`, `.face_finder`, `.diameter`, `.footer`, `.dialog_options`,
  `.select_face_at`, `.face_count`, `.reset`, `.cancel`).
- `ResizeFaceSelection` (`TrimSelection`): `row()`, `count()`, `select_at(x, y)`,
  `activate()`, `clear()`, `rule()`, `open_rule_menu()`, `set_rule()`,
  `options()`.
- `ResizeFaceHud`: `rule_line()`, `rule()`, `visible()`, `open_rule_menu()`,
  `set_rule()`, `options()` -> `ResizeFaceOptions` (`TrimOptionsDialog`:
  `chain_between_checked()`, `toggle_chain_between()`, `tangent_angle()`,
  `set_tangent_angle()`, `close()`).
- `ResizeFaceFaceFinder`: `select_tab()`, `tab()`, `found()`,
  `use_face_finder()`, `set_use_face_finder()`, `criteria()`,
  `criterion_checked()`, `set_criterion()`, `reference()`,
  `open_reference_menu()`, `set_reference()`.
- `ResizeFaceDiameter` (`TrimValue`): `value()`, `set()`, `line()`,
  `open_value_menu()` -> `TrimMenu`, `value_menu()`.
- `ResizeFaceDialogOptions` (`TrimDialogOptions`): `items()`, `set_style()`,
  `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`,
  `save_favorite()`, `save_favorite_as()` -> `ResizeFaceFavoriteDialog`.
- `TrimFooter`: `show_result()`, `ok()`, `apply()`, `cancel()`.

## Constants

`RESIZE_FACE_TITLE`, `RESIZE_FACE_RULES`, `RESIZE_FACE_TABS`,
`RESIZE_FACE_FACE_FINDER_CRITERIA`, `RESIZE_FACE_REFERENCES`,
`RESIZE_FACE_GEAR_ITEMS`, `RESIZE_FACE_DIALOG_OPTIONS`,
`RESIZE_FACE_VALUE_MENU`, `RESIZE_FACE_FOOTER`, `RESIZE_FACE_HUD_OPTIONS`,
`RESIZE_FACE_ERRORS`.

## Tests

`tests/test_resize_face.py` (14 offline tests with a fake OCR/pointer op) plus
a live smoke run of `op.open_resize_face()` against NX 2606 (19/19 checks:
open, pick D30 hole, read Diameter 30, HUD rule, rule menu, Options angle 0.5,
Settings defaults, Reference default, set Diameter 20, value menu, gear menu,
Apply -> `Resize Face (4)`, collapse/expand, Cancel, Ctrl+Z undo).
