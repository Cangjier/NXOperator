# NX 2606 Divide Face dialog objects

`op.open_divide_face()` returns a `DivideFaceDialog` for the NX 2606
**Divide Face** command. The command is reached through:

- **Home → Base → More → Trim → Divide Face**, or
- **Ctrl+Space** command search: `Divide Face` (also lists `Divide Facet Face`).

Divide Face splits a face of a solid or sheet body with curves, edges, faces,
or bodies. Everything below was observed on Designcenter / NX 2606
(1832×1026) through the real UI; the objects locate labels with OCR and send
real pointer/keyboard input. No NXOpen / journal / batch path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
df = op.open_divide_face()

df.hud.set_face_rule("Single Face")      # HUD face rule (7 choices)
df.faces.select_at(850, 660)             # Select Face (1)

df.set_tool_option("Line by Two Points")  # Object / Line / Offset / Iso-parametric
df.start.set_on_face(900, 600)            # Point on Face + viewport pick
df.end.set_on_face(1150, 670)

df.settings.expand()
df.settings.extend(True)                  # Extend Dividing Object to Meet Face Edge
df.settings.tolerance.set("0.01")

df.footer.show_result()
df.footer.apply()                         # keeps the dialog open
df.footer.cancel()                        # applied feature remains
df.footer.ok()                            # commits and closes
```

## Objects

### `df.faces` — Faces To Divide

- `Select Face (n)` row (`TrimSelection`): `count()`, `activate()`,
  `select_at(x, y)`, `clear()`.
- `df.hud` — viewport selection HUD:
  - `face_rule()` / `set_face_rule(name)` — **Single Face**, **Tangent Faces**,
    **Adjacent Faces**, **Feature Faces**, **Body Faces**, **Region Faces**,
    **Tangent Region Faces**.
  - `curve_rule()` / `set_curve_rule(name)` — only when the Object picker is
    active: **Single Curve**, **Connected Curves**, **Tangent Curves**,
    **Feature Curves**, **Face Edges**, **Curves in Group**, **Infer Curves**.
  - `options()` — opens the HUD `...` window: **Chain Between** (disabled),
    **Tangent Angle (Degrees)** (0.5000 on this build), **Close**. On NX 2606
    this window replaces the command dialog; reopen the command afterwards.

### `df.tool_option` — Dividing Objects Tool Option

`df.set_tool_option(name)` / `df.tool_option.mode()` for:

| Tool Option | Rows below it |
| --- | --- |
| Object | `Select Object (n)`; HUD has a face rule **and** a curve rule |
| Line by Two Points | `Specify Start Point`, `Specify End Point` |
| Offset Curve in Face | `Select Curve (n)`, `Offset` (default 5 mm) |
| Iso-parametric Curve | `Specify Location (n)`, `Reverse Direction` |

- `df.object` — `TrimSelection` for the Object tool.
- `df.start` / `df.end` — `DivideFacePointRow`:
  - `activate()`, `open_method_menu()`, `choose_method(name)`.
  - `set_on_face(x, y)` / `set_existing_point(x, y)` choose the method and
    click the viewport.
  - The quick Point palette is icon-only. Names read from the hover tooltips:
    **Inferred Point**, **Existing Point**, **End Point**, **Intersection
    Point**, **Arc/Ellipse/Sphere Center**, **Quadrant Point**, **Point on
    Curve/Edge**, **Point on Face**, **Show Shortcuts**. The palette also
    carries icon-only entries whose names were not read; `choose_method`
    knows the pixel offset of each named entry.
- `df.offset_curve` — `TrimSelection`; `df.offset` — `TrimValue` (mm).
- `df.location` — `TrimSelection`; `df.reverse_direction` — `TrimCheck`.

### `df.projection` — Projection Direction

- `mode()` / `set_mode(name)`: **Normal to Face**, **Normal to Curve Plane**,
  **Along Vector** (the dropdown also lists **Show Shortcuts**).
- `expanded()`, `expand()`.

### `df.settings` — Settings group

- `expand()` / `collapse()` / `expanded()`.
- `hide_dividing_objects` — checked by default.
- `do_not_project_curves` — unchecked by default.
- `extend_to_face_edge` — unchecked by default; `extend(True)` ticks it.
- `tolerance` — `TrimValue`, default 0.010 mm.
- `values()`.

### `df.footer` — Footer

`preview(True/False)`, `preview_enabled()`, `show_result()`, `ok()`,
`apply()`, `cancel()`. Preview is checked by default. Apply creates the
feature and keeps the dialog open; Cancel after Apply keeps the applied
feature; NX Ctrl+Z restores the unsplit face.

### `df.dialog_options` — Title-bar gear menu

**Divide Face (Less)**, **Save Favorite**, **Save Favorite As...**,
**Collapse Dialog**, **Reset**, **Help** (the style item flips to
**Divide Face (More)** when the dialog is in Less state). Inherited helpers:
`open_menu()`, `collapse()`, `expand()`, `reset()`, `help()`.

### `df.alert_text()` / `df.dismiss_alert()`

The modal **Alert Dialog** (`A dividing object does not divide a face.`) was
observed when a chosen dividing object did not split the target face.

## Observed operation (manual fixture)

Fixture: `Block(1)` 100×60×20 and `Block(2)` 10×80×60, both at the origin.
The manual splits the top face of Block(1) with **Line by Two Points**:
Point on Face start/end picks, **Extend Dividing Object to Meet Face Edge**
ticked, **Normal to Face**, Show Result, Apply → Cancel → Undo, then a fresh
command committed with OK. After OK the top face is two faces: reopening
Divide Face with **Single Face** highlights one half only.

See the evidence release `evidence-divide-face-work3-20261226` for the full
screenshot set and the AI-CAD comparison issue.

## Notes and limits

- No NX SDK is imported. Pick coordinates depend on the fixture and view.
- A face selection under the **Body Faces** rule picks all faces of the body;
  switch the HUD to **Single Face** before picking one face.
- The HUD `...` Options window closes the command dialog on NX 2606; reopen the
  command after inspecting it.
- The Start/End point rows have a quick icon-only palette but no full Point
  dialog button on this dialog.
