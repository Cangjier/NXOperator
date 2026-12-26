# NX 2606 Sketch Ellipse dialog objects

`op.open_ellipse()` returns an `EllipseDialog` for the NX 2606
**Sketch → Home → Curve → More → Ellipse** command (also reachable through
Command Search as `Ellipse`).  It drives the 322 px wide docked dialog at the
right edge of the 1832×1026 screen through real OCR, pointer and keyboard
input — no NXOpen, journal or batch API.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Sketch")
ellipse = op.open_ellipse()
ellipse.set_major_radius(80)
ellipse.set_minor_radius(40)
ellipse.set_rotation(30)
ellipse.click_center(700, 420)
ellipse.ok()
```

## Dialog layout (NX 2606)

| Group | Controls |
| --- | --- |
| Center | `Specify Point` row: `...` opens the Point window, the lightning icon picks the current method, the arrow opens the 12-icon quick palette; viewport click picks the centre |
| Major Radius | `Specify Point` (major-axis endpoint) + `Major Radius` field (mm, default 50) with its value-menu arrow |
| Minor Radius | `Specify Point` (minor-radius point) + `Minor Radius` field (mm, default 25) |
| Limits | `Closed` check box (default on); with Closed off: `Start Angle`, `End Angle` fields and a `Complement` icon button |
| Rotation | `Angle` field (degrees, default 0, counter-clockwise from the sketch X axis) |
| Footer | `Preview` check box, `Show Result`, `OK`, `Apply`, `Cancel` |
| Title bar | gear menu, undo, help, close |

The dialog has no Settings group, no lock check box and no padlock on the
numeric rows. NX clamps a typed Minor Radius to the Major Radius (typing 60
with Major 50 leaves 50) and rejects a Major Radius of 0 with the Alerts
balloon `Major radius must be greater than zero.`

## Objects

### `EllipseDialog`

- `center`, `major_point`, `minor_point` — `EllipsePointRow`: `line()`,
  `activate()`, `pick(x, y)`, `point_dialog()` (→ `EllipsePointDialog`),
  `set(x, y, z)` (Cursor Location), `open_quick_menu()` /
  `close_quick_menu()` / `quick_menu_open()` / `choose_quick_method(name
  or index)`.
- `major_radius`, `minor_radius`, `rotation` — `EllipseField`: `value()`,
  `unit()`, `set(value)`, `value_menu()` (→ `EllipseMenu` with `items`,
  `choose(item)`, `close()`), `choose_value_menu(item)`.
- `limits` — `EllipseLimits`: `closed`, `start_angle`, `end_angle`,
  `expanded()`, `expand()`, `collapse()`, `is_closed()`, `partial()`,
  `open_limits()`, `set_closed(bool)`, `click_complement()` /
  `toggle_complement()`, `state()`.
- `groups` — `EllipseGroup` for `Center`, `Major Radius`, `Minor Radius`,
  `Limits`, `Rotation`; the dialog also offers `group(name)`,
  `group_expanded(name)`, `expand_group(name)`, `collapse_group(name)`,
  `groups_state()`, `ensure_fields()`.
- `preview` — a `TrimCheck` for the Preview check box; `footer` —
  `EllipseFooter` with `preview()`, `set_preview(bool)`, `show_result()`,
  `button_enabled(label)` (teal fill detection), `ok()`, `apply()`,
  `cancel()`.
- `dialog_options` — `EllipseDialogOptions`: `open_menu()` (Ellipse (Less) /
  (More), Hide Collapsed Groups, Save Favorite, Save Favorite As...,
  Collapse Dialog, Reset, Help), `save_favorite()`, `save_favorite_as()`,
  `collapse()`, `expand()`, `reset()`, `reset_titlebar()`, `help()`,
  `close_titlebar()`.
- `hud` — `hud_snap_options(x, y)` opens the in-graphics Snap Options HUD.
- Lifecycle / convenience: `exists()`, `refresh()`, `focus()`, `text()`,
  `find()`, `click_center(x, y)`, `click_major_point(x, y)`,
  `click_minor_point(x, y)`, `set_major_radius(value)`,
  `set_minor_radius(value)`, `set_rotation(value)`, `set_closed(bool)`,
  `set_start_angle(value)`, `set_end_angle(value)`, `set_complement(bool)`,
  `values()`, `alerts()`, `alert_text()`, `dismiss_alerts()`, `commit()`,
  `ok()`, `apply()`, `cancel()`, `close()`, `reset()`.

### `EllipsePointDialog`

The separate 322×421 **Point** window: method dropdown
(`EllipsePointType`, the 15 NX 2606 point methods), `value()` reading X / Y /
Z, `fill_coordinates(x, y, z)` in Cursor Location, `set(x, y, z)`, `ok()`,
`cancel()`.

## Creation flows

1. **Typed axes** — set Major Radius / Minor Radius / Rotation, pick the
   centre (viewport click or the centre Point dialog), then `ok()` or
   `apply()`; `commit()` (Enter) does the same.
2. **Point-defined axes** — pick the centre, then the major-axis endpoint
   (sets radius and rotation) and the minor-radius point; `ok()` / `apply()`.
3. **Partial ellipse** — `set_closed(False)`, type Start / End Angle, pick
   the centre and commit.  `Complement` flips to the other arc; NX only
   exposes it as a momentary icon button, so the wrapper cannot read its
   state and every `set_complement()` call toggles once.

A created ellipse is one sketch curve. On NX 2606 the Ellipse command does
not add driving dimensions or a persistent relation: the sketch status shows
`Sketch is partially defined with N underdefined curve(s)`.

## Notes

- `Reset` restores the fields to the values shown when the command opened;
  on a fresh part these are 50 / 25 / 0.
- Opening the command through `op.open_ellipse()` prefers Command Search; pass
  `via_ribbon=True` to use Sketch Home → Curve → More → Ellipse.
- The icon-only quick palette is 36×388 px and shows 12 icons for Ellipse.
  The `ELLIPSE_QUICK_POINT_METHODS` offsets are calibrated to that palette;
  the first eight names follow the Point-dialog order used by NX, the last
  rows are matched by icon position.
- Menu values are read with OCR: the value menu shows `Measure...`,
  `Formula...`, `f(x) Function...`, `Extended Text...`, `Reference`, the
  recent values (`50.0000[mm]` etc.) and `Make Constant`.
