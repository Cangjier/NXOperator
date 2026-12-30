# NX 2606 Offset Face dialog objects

`nxoperator.offset_face` wraps the Siemens Designcenter / NX 2606 **Offset Face**
(synchronous modeling) dialog as objects. Everything is real UI input (OCR +
pointer + keyboard); no NXOpen / journal path is used.

Observed on NX 2606, English UI, 1832x1026 screen, 2026-12-31 (work-3).

## Entry

- Ctrl+Space command search `Offset Face` → the Commands list holds
  `Offset Face`, `Offset Curve in Face`, `Variable Offset Face`; choose
  `Offset Face`.
- Home > Synchronous Modeling > `More` command list (the ribbon `Offset`
  button itself opens **Offset Region**).
- The dialog is a 322 x 257 px docked window titled `Offset Face` at the top
  right. It opens with `Select Face (0)` and `Offset 10 mm` in a fresh
  session (NX remembers the last used value otherwise).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dlg = op.open_offset_face()            # OffsetFaceDialog
dlg.face.select_at(900, 380)           # viewport pick -> Select Face (1)
dlg.hud.confirm()                      # rule-menu interaction confirms the pick
dlg.hud.set_rule("Single Face")        # one of OFFSET_FACE_RULES
dlg.offset.set(15)                     # signed distance in mm
dlg.offset.distance()                  # 15.0
dlg.preview.checked()                  # True (Preview checkbox)
dlg.footer.toggle_preview()
dlg.footer.show_result()
dlg.footer.apply()                     # commit Offset Face feature, wait idle
dlg.wait_idle()                        # wait for the Work in Progress window
dlg.footer.ok()                        # completes preview, resets selection
dlg.footer.cancel()                    # closes the dialog
```

## Controls

| Object | Controls |
|---|---|
| `dlg.window` | title bar: gear (`dialog_options`), `?` help, `X` close; 322 x 257, collapsed 322 x 24 |
| `dlg.face` | `Select Face (n)` row (`count()`, `select_at(x, y)`, `activate()`, `clear()`) |
| `dlg.hud` | viewport face-rule dropdown; `rule()`, `set_rule(name)`, `open_rule_menu()`, `confirm()`, `options()` |
| `dlg.offset` | `Offset` numeric field (`value`, `distance()`, `set(v)`, `clear()`, `open_value_menu()`) |
| `dlg.preview` | `Preview` checkbox (`checked()`, `toggle()`, `set_checked(bool)`, `exists()`) |
| `dlg.footer` | `show_result()`, `toggle_preview()`, `preview_enabled()`, `ok()`, `apply()`, `cancel()` |
| `dlg.dialog_options` (`dlg.options`) | gear menu: `items()`, `set_style("Less"/"More")`, `collapse()`, `expand()`, `reset()`, `help()` |

### Face rules (`OFFSET_FACE_RULES`, 8)

`Single Face`, `Tangent Faces` (default on a fresh block pick), `Adjacent Faces`,
`Face and Adjacent Faces`, `Feature Faces`, `Body Faces`, `Region Faces`,
`Tangent Region Faces`.

The rule popup is a layered owner-drawn window; NXOperator's GDI capture now
uses `SRCCOPY | CAPTUREBLT` so the popup and the predicted-objects HUD appear
in screenshots and OCR.

The HUD `...` button opens a window titled `Options` with `Chain Between`
(disabled) and `Tangent Angle (Degrees)` (0.5000) and a `Close` button:
`dlg.hud.options()` returns `OffsetFaceHudOptions` (`tangent_angle()`,
`close()`).

### Offset value (`OffsetFaceOffset`)

`Offset` in mm, 10 by default. Values are signed: `15` moves the picked face
along its normal, `-20` moves it the other way, an empty field (the clear `X`)
shows no preview. `open_value_menu()` returns the field drop-down:
`Measure...`, `Formula...`, `f(x) Function...`, `Extended Text...`,
`Reference`, recent values like `10.0000[mm]` / `25.0000[mm]`, and
`Make Constant`.

On the predicted-objects overlay the same value appears in a floating
`Offset` box; the overlay also has the blue normal arrow and two drag/rotate
handles.

### Preview / Show Result

`Preview` (on by default) shows the transformed solid live while editing.
`Show Result` toggles the result display. Toggling Preview off hides the
preview geometry.

### Footer semantics (observed)

- `Apply` commits the current preview as a new `Offset Face` feature in Model
  History (e.g. `Block (1)` → `Offset Face (2)`); the dialog stays open and
  shows `Work in Progress` while NX computes. `wait_idle()` waits it out.
- `OK` after the preview commits and resets the dialog to `Select Face (0)`
  (the dialog stays open).
- `Cancel` closes the dialog; a committed feature stays until undone.
- `Ctrl+Z` after closing removes the committed `Offset Face` feature.

### Gear menu (`OFFSET_FACE_GEAR_ITEMS`)

`Offset Face (Less)`, `Offset Face (More)`, `Dialog Options` (submenu: the
same Less/More choices, tooltip "Click to see all dialog options."),
`Save Favorite` (disabled until a favorite exists), `Save Favorite As...`,
`Collapse Dialog`, `Reset`, `Help (F1)`.

- `Collapse Dialog` shrinks the dialog to the 24 px title bar; double-clicking
  the title bar expands it again (`dialog_options.expand()`).
- `Reset` restores the field values (`Offset` back to 10).
- `set_style("Less"/"More")` switches the dialog style.

## Constants

`OFFSET_FACE_TITLE`, `OFFSET_FACE_ENTRY`, `OFFSET_FACE_RULES`,
`OFFSET_FACE_GEAR_ITEMS`, `OFFSET_FACE_DIALOG_OPTIONS`,
`OFFSET_FACE_VALUE_MENU`, `OFFSET_FACE_FOOTER`, `OFFSET_FACE_HUD_OPTIONS`,
`OFFSET_FACE_DEFAULT`.

## Tests

`tests/test_offset_face.py` — 11 offline tests (constants, dialog text/rule/
value reading, offset typing, clear X, rule popup selection, value menu, gear
menu/reset). Real-machine smoke on the 100 x 60 x 40 block fixture: open,
pick (1), rule Single Face, offset 12, preview toggle, Apply → `Offset Face
(2)`, OK, Cancel, Ctrl+Z → back to `Block (1)`.
