# NX 2606 sketch Rectangle dialog objects

`op.open_rectangle()` returns a `RectangleDialog` for the NX 2606 **Sketch**
Rectangle command.  The command exposes three methods from the Rectangle
split button menu (Sketch **Home > Curve**):

| method | dialog title | Size rows |
| --- | --- | --- |
| `Rectangle` | `Rectangle` | Width, Height |
| `Rectangle from Center` | `Rectangle from Center` | Width, Angle, Height |
| `Rectangle by Three Points` | `Rectangle by Three Points` | Width, Angle, Height |

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
op.new_part("rect_manual", r"C:\work")
op.create_sketch(plane="Top")

rect = op.open_rectangle()                       # Rectangle (two diagonal corners)
rect.location.click(600, 400)                    # first corner
w = rect.width.value()                           # current Width (0 on a fresh part)
rect.width.set(200)                              # type Width; NX locks it
rect.height.set(120)                             # type Height; rectangle is committed
# rect.exists() is False here: NX ended the command after the sized rectangle.

center = op.open_rectangle("Rectangle from Center")
center.location.click(700, 800)
center.location.click(800, 800)                  # width and angle point
center.location.click(800, 900)                  # height point
center.footer.close()

three = op.open_rectangle("Rectangle by Three Points")
three.location.click(250, 300)
three.location.click(400, 300)
three.location.click(400, 450)
three.footer.close()
```

All automation is real UI input (OCR, pointer, keyboard); no NX SDK or
journal is used.  The dialog is a 322 px wide docked window at the right edge
of a 1832x1026 screen.  The methods were calibrated against Designcenter /
NX 2606.

## Parts of the dialog

- `location` - **Location** step, prompt `Specify Point or Draw Curve`.
  `prompt()`, `row_icons()` (the `...` point-dialog and pencil draw-curve
  icons), `click(x, y)` for a real graphics-window pick and
  `drag(x1, y1, x2, y2)` for the press-and-drag gesture.  A two-point
  rectangle needs two clicks; the From Center and By Three Points methods
  need three (centre/start, width/angle point, height point).
- `width`, `height`, `angle` - `RectangleField` objects.
  `value()`, `unit()` (`mm` or `deg`), `set(value)` (double-click the field,
  select the value, type and Enter), `locked()`, `lock()`,
  `set_locked(True/False)`, `toggle_lock()` and `value_menu()`.
  The lock is the square + padlock left of each size label; when checked it
  keeps that value for additional rectangles.  NX also appears to check the
  lock automatically when a value is typed.  The small arrow at the right of
  the field opens the value menu (`Measure...`, `Formula...`, `Function...`,
  `Extended Text...`, `Reference`, recent values and `Make Constant`).
- `settings` - **Settings** group.  `expanded()`, `expand()`, `collapse()`,
  `reference_geometry()`, `set_reference_geometry(bool)`.  The
  `Create Reference Geometry` check box creates the rectangle as reference
  (unfilled) geometry.
- `footer` - the only footer button: `Close`.
- `dialog_options` (alias `options`) - title bar controls:
  - `open_menu()` returns a `RectangleMenu` with the gear menu: the current
    method's `(Less)` / `(More)` layout entries, Hide/Show Collapsed Groups,
    Save Favorite, Save Favorite As..., Collapse Dialog, Reset and Help.
  - `set_style("Less"|"More")`, `toggle_collapsed_groups()`,
    `reset()`, `help()`, `collapse()`, `expand()`, `save_favorite()`,
    `save_favorite_as()` (returns a `RectangleFavoriteDialog` with
    `set_name`, `set_description`, `ok`, `cancel`).
  - `undo_titlebar()`, `help_titlebar()`, `close_titlebar()`.
- Convenience methods: `create_by_points`, `create_by_size`,
  `create_from_center`, `create_by_three_points`, `set_width`,
  `set_height`, `set_angle`, `cancel()`.

## Observed NX 2606 behaviour

- The dialog has **only Close** in the footer.  A rectangle is committed when
  its points or typed sizes are confirmed; `Close` ends the command.
- The rectangle is created with **driving dimensions** (Width and Height, and
  an Angle for the angled methods) when it is drawn by points or by typed
  sizes.  Those dimensions are editable later in the sketch.
- A two-click rectangle on a fresh dialog (Width/Height 0) updates the fields
  from the cursor and creates the rectangle at the second point.  A typed
  Width or Height locks that field and the typed rectangle is committed when
  the remaining size is confirmed; the command then ends.
- The Width/Height fields and their lock boxes are empty/0 on a fresh part,
  but the dialog can remember the last used size in the session.
- `Settings > Create Reference Geometry` produces a reference rectangle that
  is drawn without the filled body and without solid geometry.
- `Collapse Dialog` leaves a title-bar strip; double-clicking the strip
  expands it again.  `Rectangle (Less)` / `Rectangle (More)` switch the group
  layout.
- The Location row's point-dialog and draw-curve icons are indicators on the
  active pick row.  Clicking them in this build only shows the row prompt;
  the actual input is a graphics-window click or press-and-drag.
- The save-favorite window is titled `Save Favorite As` and has Level
  (`User`), Favorite Name and Description fields with OK / Cancel.
