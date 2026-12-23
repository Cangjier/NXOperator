# NX 2606 Hole dialog as objects

`nxoperator.hole` wraps the complete **Hole** command interface as objects.
It was built from the Designcenter / NX 2606 probe records
(`hole-manual/nx-evidence/FINDINGS.md` and `probe*.txt` / `probe*.png`) on
an 1832x1026 desktop.

The module is pure UI automation: OCR finds labels, real pointer and
keyboard events drive the controls, and no modeling SDK is imported.  The
**Hole dialog is a separate top-level window** titled `Hole` (about
`x=1493, y=0, width=322`, height 730..943 on this machine), not a docked
panel.  Its height changes as groups are expanded, so every object
re-reads the window rectangle and locates its row by OCR label before
acting.  No screen y coordinate is hard-coded; the few icon-only controls
(Sketch Section, the title-bar icons, the viewport `Infer Points` arrow)
use offsets relative to the window or to the OCR label.

OCR occasionally returns only the Windows activation watermark right after
the window opens or redraws.  `HoleDialog.read_lines()` therefore retries
the window OCR up to three times and every object goes through it.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
hole = op.open_hole()          # returns the open dialog, or opens it
```

`open_hole(timeout=3.0)` returns an existing `Hole` window when the dialog
is already open; otherwise it runs the `Hole` command search and waits for
the window.  `hole.refresh()` / `hole.focus()` re-resolve the top-level
window by its title.

## Sections

| Object | Main methods / attributes |
|---|---|
| `hole.type` | `mode()`, `shortcuts_shown()`, `open_menu()`, `set_mode("Simple" \| "Counterbored" \| "Countersunk" \| "Tapered" \| "Threaded" \| "Hole Series")`, `toggle_shortcuts()` |
| `hole.form` / `hole.hole_size` | `mode()`, `value()`, `open_menu()`, `set_mode("Custom" \| "Drill Size" \| "Screw Clearance")`, `toggle_shortcuts()` |
| `hole.standard`, `hole.size`, `hole.fit`, `hole.screw_type`, `hole.screw_size` | `HoleChoice`: `mode()`, `value()`, `open_menu()`, `set_mode(text)` / `set(text)`, `toggle_shortcuts()` |
| `hole.diameter` / `hole.clearance` | `HoleValue`: `value()`, `set(v)` — the `Hole Diameter` field (in Screw Clearance mode it holds the computed clearance diameter and is read-only) |
| `hole.cbore` | `.diameter` (`C-Bore Diameter`), `.limit` (`C-Bore Limit` dropdown), `.depth` (`C-Bore Depth`); `set_diameter(v)`, `set_limit(text)`, `set_depth(v)` |
| `hole.csink` | `.diameter` (`C-Sink Diameter`), `.angle` (`C-Sink Angle`); `set_diameter(v)`, `set_angle(v)` |
| `hole.taper` | `.diameter` (`Hole Diameter`), `.angle` (`Taper Angle`); `set_diameter(v)`, `set_angle(v)` |
| `hole.thread` | `.standard`, `.size`, `.radial_engage`, `.tap_drill_diameter`, `.depth_type`, `.depth`, `.both_ends`, `.left`, `.right`, `.relief`, `.chamfer`; `handed()`, `set_handed("Left" \| "Right")`, `set_standard()`, `set_size()`, `set_radial_engage()`, `set_tap_drill_diameter()`, `set_depth_type()`, `set_depth()`, `toggle_both_ends()` |
| `hole.chamfer` | `expand()`, `collapse()`, `expanded()`, `.start`, `.end`, `.neck` (`HoleOptionalValue`: `checked()`, `toggle()`, `enable()`, `value()`, `set(v)`) |
| `hole.relief` | `expand()`, `collapse()`, `expanded()`, `checked()`, `toggle()`, `value()`, `set(v)` |
| `hole.position` | `count()`, `points()`, `activate()`, `select_point(x, y)` / `pick_point(x, y)`, `clear()`, `sketch_section()`, `project_point()`, `toggle_project_point()`, `infer_points()`, `infer_points_line()`, `infer_points_menu()`, `set_infer_points(text)` |
| `hole.direction` | `mode()`, `open_menu()`, `set_mode("Normal to Face" \| "Along Vector")`, `toggle_shortcuts()`, `specify_vector()`, `reverse_direction()`, `vector_dialog()` |
| `hole.limit` | `.depth_limit` (`Depth Limit`), `.hole_depth` (`Hole Depth`), `.depth_to` (`Depth To`), `.tip_angle` (`Tip Angle`), `.relate_thread_depth` (checkbox); `depth_limit_mode()`, `set_depth_limit()`, `value()`, `set_depth()`, `depth_to_mode()`, `set_depth_to()`, `set_tip_angle()`, `relate_to_thread_depth()`, `toggle_relate_to_thread_depth()` |
| `hole.boolean` | `mode()`, `open_menu()`, `set_mode("None" \| "Subtract")`, `.body` (`HoleBody`), `body_count()`, `activate_body()`, `select_body_at(x, y)`, `toggle_shortcuts()` |
| `hole.settings` | `expand()`, `collapse()`, `expanded()`, `.extend_start`, `.tolerance`; `extend_start_checked()`, `toggle_extend_start()`, `set_tolerance(v)`, `get_tolerance()` |
| `hole.hole_series` | `.form`, `.screw_type`, `.screw_size`, `.fit`, `.dimensions`, `.start_chamfer`, `.end_chamfer`; `tabs()`, `tab_line(name)`, `select_tab(name)` / `tab(name)`, `current_tab()`, `set_form()`, `set_screw_type()`, `set_screw_size()`, `set_fit()` |
| `hole.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `hole.dialog_options` | `open_menu()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()`, `help_titlebar()`, `reset_titlebar()` |
| `hole` itself | `mode()`, `exists()`, `refresh()`, `focus()`, `lines()`, `text()`, `open_dialog_options()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapsed()`, `collapse_dialog()`, `expand_dialog()`, `reset()`, `help()`, `close()`, `select_point_at(x, y)`, `ok()`, `apply()`, `cancel()`, `capture(path)` |

`HoleMenu` is the popup object returned by every `open_menu()`:
`items` lists the visible OCR rows, `choose(text, exact=True, index=0)`
clicks a row, `close()` dismisses the popup, and it is a context manager.
`HoleFavoriteDialog` wraps the `Save Favorite As` window
(`set_name`, `set_description`, `level`, `set_level`, `ok`, `cancel`).
`HoleVectorDialog` wraps the `Vector` window opened by
`hole.direction.vector_dialog()`.

## Option lists

Constants exported from `nxoperator.hole` (and re-exported from
`nxoperator`):

- `HOLE_TYPES = ("Simple", "Counterbored", "Countersunk", "Tapered", "Threaded", "Hole Series")`
- `HOLE_SIZES = ("Custom", "Drill Size", "Screw Clearance")`
- `HOLE_DEPTH_LIMITS = ("Value", "Until Selected", "Until Next", "Through Body")`
- `HOLE_DEPTH_TO = ("Shoulder", "Tip")`
- `HOLE_DIRECTIONS = ("Normal to Face", "Along Vector")`
- `HOLE_BOOLEANS = ("None", "Subtract")`
- `HOLE_CBORE_LIMITS = ("Value", "Until Selected", "Distance from Selected")`
  (default `Value`; the third entry still needs confirmation on the real UI)
- `HOLE_SERIES_TABS = ("Start", "Middle", "End")`
- `HOLE_GEAR_ITEMS = ("Hide Collapsed Groups", "Show Collapsed Groups", "Save Favorite", "Save Favorite As...", "Collapse Dialog", "Reset", "Help")`

The Type, Hole Size, Depth Limit, Depth To, Hole Direction, Boolean and
C-Bore Limit menus also contain `Show Shortcuts` / `Hide Shortcuts`.  The
data-driven lists (`Standard`, `Size`, `Fit`, `Screw Type`, `Screw Size`,
`Thread Depth Type`, the Hole Series `Form`) are not enumerated as
constants: `mode()` returns the OCR text (matched to the constant when one
is supplied) and `set_mode(text)` reads the open popup and clicks the row
whose OCR text matches, with a prefix fallback for truncated OCR.

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
hole = op.open_hole()

hole.type.set_mode("Simple")
hole.form.set_mode("Custom")
hole.diameter.set(10)
hole.limit.depth_limit.set("Through Body")
hole.position.select_point(900, 300)
hole.footer.ok()
```

More examples:

```python
# Counterbore
hole.type.set_mode("Counterbored")
hole.cbore.set_diameter(20)
hole.cbore.set_limit("Value")
hole.cbore.set_depth(8)

# Countersink
hole.type.set_mode("Countersunk")
hole.csink.set_diameter(18)
hole.csink.set_angle(90)

# Threaded, with the chamfer sub-group
hole.type.set_mode("Threaded")
hole.thread.set_standard("Metric Coarse")
hole.thread.set_size("M10 x 1.5")
hole.thread.set_depth(15)
hole.thread.set_handed("Right")
hole.chamfer.expand()
hole.chamfer.start.set(0.5)

# Through hole in an existing body
hole.limit.depth_limit.set("Through Body")
hole.boolean.set_mode("Subtract")
hole.boolean.select_body_at(1100, 520)
hole.footer.show_result()
hole.footer.ok()
```

## Notes observed on NX 2606

- The dialog opens with `Type = Simple`, `Hole Size = Custom`,
  `Hole Diameter = 25 mm`, `Hole Direction = Normal to Face`,
  `Depth Limit = Value`, `Hole Depth = 50 mm`, `Depth To = Shoulder`,
  `Tip Angle = 118`, `Boolean = Subtract`, `Preview` checked.  `OK` /
  `Apply` stay disabled until a point is placed in the viewport.
- `Type` is the wide dropdown at the top of the dialog.  Choosing
  `Show Shortcuts` replaces its text by six icon buttons (a small arrow
  remains at the far right); the menu then reads `Hide Shortcuts`.  NX
  needs about 3-5 s to re-render the Form group after a type switch;
  `set_mode` waits for the new type's anchor label (`Hole Size`,
  `C-Bore Diameter`, `C-Sink Angle`, `Taper Angle`, `Radial Engage`,
  `Specification`) and for the previous type's unique labels to disappear.
- The Form group's `Hole Size` dropdown has three modes: `Custom` shows
  only `Hole Diameter`; `Drill Size` adds `Standard`, `Size` and `Fit`
  (Hole Diameter is then computed and disabled); `Screw Clearance` adds
  `Standard`, `Screw Type`, `Screw Size` and `Fit`.
- The `Chamfer` and `Settings` sub-groups start collapsed.  `Chamfer`
  expands to `Start Chamfer` / `End Chamfer` checkboxes; checking one
  reveals its numeric field.  The probe did not capture that field's
  label, so `HoleOptionalValue.value()` / `set()` use the first numeric
  row below the checkbox (or a same-row numeric cell when there is one).
- The `Relief` sub-group also starts collapsed; its child labels were not
  probed.  `HoleRelief` uses a best-effort detection of a second `Relief`
  row or common relief labels and sets the first numeric field below the
  header.  Treat this object as needing a real-machine check.
- `Position`: the `Infer Points` dropdown is **not** inside the dialog
  window; it is the selection-filter combo in the viewport toolbar above
  the graphics area (about `x=794..950, y=220..241` on the probe
  machine).  `HolePosition.infer_points_line()` finds it with full-screen
  OCR outside the dialog; its menu arrow is clicked at
  `label.x + 142`.  The point picker is active by default, so
  `select_point(x, y)` only clicks the viewport.  The Sketch Section
  button is the sketch/pencil icon at the right of the `Specify Point`
  row (about `window.right - 62`); the plus beside it is Add New Set.
  The clear `X` appears at the right of the row after a point is placed
  (`clear()` searches the row first and falls back to
  `window.right - 92`).
- `Specify Point (n)` counts picked points; selecting a planar face in
  the viewport highlights it and places a point; clicking again adds
  more points (a preview cylinder is shown with Preview on).
  `Project Point onto Target` is unchecked by default.
- `Direction`: `Hole Direction` is `Normal to Face` by default.  Choosing
  `Along Vector` exposes the vector row / `Vector` dialog; the object
  mirrors the Extrude front-end (Specify Vector row, Reverse Direction,
  Vector Dialog button at `window.right - 73`) but this transition was
  not part of the captured probe.
- `Limit`: `Depth Limit` has `Value`, `Until Selected`, `Until Next`,
  `Through Body`; `Hole Depth` is editable when Depth Limit is `Value`;
  `Depth To` has `Shoulder` / `Tip`; `Tip Angle` is editable when
  `Depth To = Tip`; Threaded adds `Relate Hole Depth To Thread Depth`.
  Tapered has no Depth To / Tip Angle rows.
- `Boolean`: `None` / `Subtract`; `Select Body (n)` counts the picked
  bodies and the body row changes from `(0)` to `(1)`.
- `Settings`: `Extend Start` (checkbox) and `Tolerance` (default
  `0.010 mm`); expanding Settings grows the dialog height and moves the
  footer down, which is why every action re-reads the window.
- Numeric fields are edited by double-clicking the value cell, clearing
  it with `Home`, `Shift+End`, `Delete` (NX ignores `Ctrl+A` here), typing
  the number and pressing `Enter`.
- Checkbox/radio state is read from the OCR check glyph when present and
  otherwise from the blue/teal glyph pixels left of the label.
- The title-bar gear opens `Dialog Options`: `Hide Collapsed Groups` /
  `Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help (F1)`.  The title bar also has a
  circular Reset icon, `?` (Help) and `X` (Close); `close_titlebar()` and
  `help_titlebar()` prefer their OCR labels and fall back to
  `window.right - 18` / `window.right - 42`; `reset_titlebar()` uses
  `window.right - 72` because the icon has no text.
- `OK` commits and closes the dialog; `Apply` commits and keeps it open;
  `Cancel` / the title-bar `X` discards the command.

## Real-machine smoke test checklist

The object layer was written from the probe records, without a live NX
session.  The places most likely to need a coordinate/OCR adjustment are:

1. `hole.type.set_mode` / `toggle_shortcuts` — Type popup and the
   `Hide Shortcuts` flow, including the 3-5 s Form redraw.
2. `HolePosition.infer_points_menu` — the `label.x + 142` arrow offset and
   the popup region of the viewport selection-filter combo.
3. `HolePosition.sketch_section` / `clear` — the icon-only buttons on the
   `Specify Point` row and the location of the clear `X`.
4. `hole.chamfer.start/end` — the numeric-field label displayed after a
   chamfer checkbox is enabled.
5. `hole.relief` — the expanded Relief layout (child labels).
6. `hole.direction` with `Along Vector` — the vector row / Vector dialog
   offsets.
7. `hole.dialog_options.reset_titlebar/help_titlebar/close_titlebar` — the
   title-bar icon offsets.
8. `hole.dialog_options.save_favorite_as` — the Favorite form window
   (Level / Name / Description) was not probed for Hole.
9. Long dropdown lists (`Standard`, `Size`, `Screw Size`, `Screw Type`) —
   whether the popup scrolls and whether the needed row is on the first
   screen.
