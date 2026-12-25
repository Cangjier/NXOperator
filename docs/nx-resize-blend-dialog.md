# NX 2606 Resize Blend dialog objects

`op.open_resize_blend()` returns a `ResizeBlendDialog` for the NX 2606
**Resize Blend** command (Home > Synchronous Modeling > Resize Blend). The
command is selection-driven: opening it shows `Select Blend Face (0)`. Real UI
actions (OCR + pointer + keyboard) select a blend face and drive the dialog;
the wrapper never uses the NX SDK.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
rb = op.open_resize_blend()
rb.set_rule("Single Face")           # Single Face / Connected Blend Faces / All Blend Faces
rb.select_face_at(380, 740)         # Select Blend Face (n)
rb.face.find_clone.set_checked(True) # Find Clone
rb.face.show_found()                 # Found / Settings / Reference
print(rb.face.found_items())         # ["Exact Match"]
rb.radius.set(8)                     # Radius (mm)
print(rb.quick_edit.value())         # floating Radius popup near the picked face
rb.footer.apply()                    # applies and keeps the dialog open
rb.footer.ok()                       # applies and closes
```

## Objects

| Object | Methods |
| --- | --- |
| `rb.face` | `row()`, `count()`, `activate()`, `select_at(x, y)`, `select_all()`, `hud()`, `rule()`, `set_rule(name)`, `selection_options()`, `find_clone` (`TrimCheck`: `checked()`, `toggle()`, `set_checked()`), `show_found()` / `show_settings()` / `show_reference()`, `found_items()`, `focus_found(index)` |
| `rb.face.hud()` | `line()`, `visible()`, `current()`, `open_filter_menu()`, `set_filter(name)`, `open_options()` |
| `rb.face.selection_options()` | `chain_between_checked()`, `toggle_chain_between()`, `tangent_angle()`, `set_tangent_angle(value)`, `close()` |
| `rb.radius` | `value()`, `set(value)`, `unit()` |
| `rb.quick_edit` | `visible()`, `value()`, `set(value)` for the floating Radius popup |
| `rb.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `rb.dialog_options` | `open_menu()`, `set_style("Less" / "More")`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |

## Observed NX 2606 controls

* Face rule: `Single Face`, `Connected Blend Faces`, `All Blend Faces`.
* The rule HUD's `...` Options window: `Chain Between` and
  `Tangent Angle (Degrees)` (default `0.5000`).
* Face group: `Select Blend Face (n)`, `Find Clone`, and the
  `Found` / `Settings` / `Reference` tabs. The `Settings` tab is empty for
  Resize Blend; `Reference` shows the Face Finder reference.
* `Find Clone` finds a geometrically identical blend face and reports it as
  `Exact Match` in `Found`. Clicking a Found row highlights that clone; it is
  a search result, not an additional Pick-row selection.
* Radius: one numeric field in `mm` plus the floating `Radius` quick-edit
  popup shown next to the picked face.
* Footer: `Preview` (checked by default), `Show Result`, `OK`, `Apply`,
  `Cancel`. `Apply` keeps the dialog open; `Cancel` keeps already-applied
  results.
* Title-bar gear menu: `Resize Blend (Less)` / `Resize Blend (More)`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`.

## Notes

* The dialog is 322 px wide and docks at the right edge. With a face selected
  it grows slightly (the Found list plus the clone highlight appears).
* Selecting a face triggers a kernel preview. Wait for the preview to settle
  before reading the Found list or clicking another control.
* `Select All` (Ctrl+A) on the active Pick row selects every blend face.
* Applying a radius on a selected face can create a `Resize Blend` feature in
  the Part Navigator.
* Reset clears the selection and restores the default Radius; it does not
  undo already-applied Resize Blend features.
