# NX 2606 N-Sided Surface dialog objects

`op.open_nside_surface()` returns an `NsideDialog` for the NX 2606 **N-Sided Surface**
command. The command has no ribbon button; it is opened through the real
`Ctrl+Space` command search (`N-Sided Surface`, the search row shows
`N-sided Surface / Commands`).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
ns = op.open_nside_surface()          # reuses the dialog when it is already open
ns.top.set_mode("Trimmed")            # Trimmed / Triangular
ns.outer.select_at(1082, 431)         # closed loop edge (circle) in the viewport
ns.uv.set_orientation("Area")         # Area / Spine / Vector
ns.settings.expand()
ns.settings.set_trim_to_boundary(True) # square patch -> disk trimmed to the loop
ns.settings.g0_tolerance()             # 0.025 (mm) with a constraint face picked
ns.shape.expand()
ns.shape.continuity.set("G1 (Tangent)")  # G0 (Position) / G1 (Tangent) / G2 (Curvature)
ns.footer.ok()                          # commit and close
```

## Observed layout (NX 2606, 1832x1026 screen)

The dialog is a 322 px wide docked window at the right edge titled
`N-Sided Surface`. Its height grows with the expanded groups (317 px in
Triangular mode, 523 px in Trimmed mode, up to 978 px with every group open).

| Group | Members | Object |
| --- | --- | --- |
| Top mode | `Trimmed` (default), `Triangular`, `Show Shortcuts` | `top.value()`, `top.set_mode()`, `top.show_shortcuts()`, `top.open_menu()` |
| Outer Loop | `Select Curve (n)` | `outer.count()`, `outer.activate()`, `outer.select_at(x, y)`, `outer.clear()` |
| Constraint Faces (folded) | `Select Face (n)` | `constraint_faces.expand()/collapse()/count()/select_at(x, y)/clear()` |
| UV Orientation (expanded) | combo `Area` (default) / `Spine` / `Vector` | `uv.orientation()`, `uv.set_orientation(name)` |
| Interior Curves (Area) | `Select Curve (n)` (second curve row), `Specify Origin Curve`, `Add New Set`, `List` | `uv.interior.expand()/count()/select_at(x, y)/clear()/specify_origin_curve(x, y)/add_new_set()/toggle_list()/list_visible()/list_rows()` |
| Define Rectangle (Area) | `Specify Point 1` / `Specify Point 2`, `Reset Rectangle` | `uv.rectangle.specify_point(x, y)`, `uv.rectangle.point_state()`, `uv.rectangle.reset()` |
| Spine (Spine) | `Select Curve (n)` | `uv.spine_count()`, `uv.select_spine(x, y)` |
| Vector (Vector) | `Specify Vector` + clear icon + vector dialog / quick palette icons | `uv.vector_row()`, `uv.activate_vector()`, `uv.clear_vector()` |
| Shape Control (folded) | `Center Control` (`Center Flat` numeric, `Reset Center Control`), `Constraint` (`Continuity`) | `shape.continuity.value()/set(name)`, `shape.center_value()`, `shape.set_center_value(v)`, `shape.reset_center()` |
| Settings (folded) | Trimmed: `Trim to Boundary` checkbox; Triangular: `Merge Faces if Possible` checkbox; `Tolerance`: `G0 (Position)` mm, `G1 (Tangent)` deg | `settings.trim_to_boundary_checked()`, `set_trim_to_boundary(bool)`, `merge_faces_checked()`, `set_merge_faces(bool)`, `g0_tolerance()`, `g1_tolerance()`, `set_g0_tolerance(v)`, `set_g1_tolerance(v)` |
| Footer | `Preview` checkbox, `Show Result`, `OK` / `Apply` / `Cancel` | `footer.preview_checked()`, `set_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| Title bar | gear menu, `?`, `X` | `dialog_options.open_menu()`, `style()`, `set_style("Less"/"More")`, `toggle_collapsed_groups()`, `save_favorite_as()`, `collapse()/expand()`, `reset()`, `help()`, `close_titlebar()` |

## Behaviour notes from the real UI

* **Outer Loop** – the loop has to be closed. A single closed edge (the top
  circular edge of a Ø40 through hole in a 120x90x30 block) gives
  `Select Curve (1)` and, in Trimmed/Area mode with `Preview` on, a blue square
  patch around the loop. An open chain (one edge of the top face outer
  boundary) raises the bottom-right notification `Invalid section string
  definition.` (`dialog.alerts()` / `dialog.close_alert()`). The selection HUD
  at the top of the viewport shows the curve rule (`Tangent Curves` by default;
  `Connected Curves` was observed after switching through the HUD combo) and
  the infer/rule icons.
* **Trim to Boundary** – off by default: the preview is the untrimmed square
  patch defined by the UV rectangle. Switching it on trims the patch to the
  circular loop (preview becomes a disk). The Settings -> Tolerance group then
  reads `G0 (Position) 0.025 mm` and `G1 (Tangent) 0.500 deg`; before a
  constraint face is picked the G0 value reads `0.010`.
* **Constraint Faces** – picking the cylindrical wall inside the hole gives
  `Select Face (1)`; the Shape Control -> Constraint -> `Continuity` combo then
  becomes editable and defaults to `G1 (Tangent)`. Values: `G0 (Position)`,
  `G1 (Tangent)`, `G2 (Curvature)`.
* **UV Orientation** – `Area` shows Interior Curves + Define Rectangle;
  `Spine` shows a `Spine` group with its own `Select Curve (n)` row; `Vector`
  shows a `Vector` group with `Specify Vector`, whose activation shows the
  vector triad in the viewport and the status prompt `Select objects to infer
  vector`.
* **Interior Curves** – the second `Select Curve` row accepts the bottom
  circle edge of the hole as an interior curve (`Select Curve (1)`), enabling
  `Specify Origin Curve` (status `Select curve as origin curve`), `Add New Set`
  and `List`. The List table has an `Interior Curve 1` row plus up/down
  reorder buttons.
* **Define Rectangle** – `Specify Point 1` changes to `Specify Point 2` after
  the first diagonal point; the second point moves the preview patch to the
  picked rectangle (a small square above the loop in the observed run).
  `Reset Rectangle` returns the picker to `Specify Point 1`.
* **Center Control** – expanding it shows the `Center Flat` numeric (default
  `0`) and `Reset Center Control`.
* **Top mode Triangular** – the dialog shrinks to Outer Loop, Constraint
  Faces, Shape Control and Settings; selecting the same hole edge previews a
  disk split into two halves by a diagonal seam (two triangular patches). The
  mode combo replaces the text with three icons when `Show Shortcuts` is
  chosen. In Triangular mode the Settings group offers the checkbox
  **`Merge Faces if Possible`** (off by default) in place of Trim to Boundary,
  plus the same G0 / G1 Tolerance values.
* **Continuity options** – without a picked constraint face the Continuity
  list offers only `G0 (Position)`; after picking a constraint face it offers
  `G0 (Position)`, `G1 (Tangent)` and `G2 (Curvature)` and the default becomes
  `G1 (Tangent)`.
* **Footer** – with a valid loop the OK button shows `OK >`; without a valid
  loop it is grey (`OK`). `Show Result` highlights its magnifier and shows the
  preview result. `OK` closes the dialog after a `Work in Progress` wait and
  adds an `N-Sided Surface (n)` feature to the Part Navigator; `Ctrl+Z`
  removes it. `Apply` commits and keeps the dialog open; `Cancel` closes
  without creating a feature.
* **Gear menu** – `Dialog Options` shows `N-Sided Surface (Less)` /
  `N-Sided Surface (More)`, `Hide Collapsed Groups`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.

## Live checks (2027-01-01, NX 2606)

Fixture: part `nside-manual/evidence/nxparts/nside_manual.prt`, block
120x90x30 with a Ø40 through hole at (60, 45, 0); view fitted.

| Check | Result |
| --- | --- |
| Search `N-Sided Surface` -> dialog opens (`Trimmed`) | OK |
| Pick top circle edge -> `Select Curve (1)`, preview square patch | OK |
| `Trim to Boundary` on -> preview trimmed to the disk | OK |
| Constraint Faces -> cylindrical wall -> `Select Face (1)`, Continuity defaults to `G1 (Tangent)` | OK |
| Continuity options G0 / G1 / G2 | OK |
| UV Orientation Area / Spine / Vector layouts | OK |
| Interior curve bottom circle -> second `Select Curve (1)`, List shows `Interior Curve 1` | OK |
| Define Rectangle Point 1 -> Point 2 -> preview patch moves; Reset returns Point 1 | OK |
| Triangular mode + circle -> two triangular preview patches | OK |
| OK -> N-Sided Surface feature in Part Navigator; Ctrl+Z restores fixture | OK |
| Open edge chain -> alert `Invalid section string definition.` | OK |

Offline tests: `python -m unittest tests.test_nside_surface` – 17 tests.
Live wrapper smoke (NX 2606 real UI, 2027-01-01): 20/20 checks – open dialog,
switch Trimmed/Triangular, Outer Loop edge, Constraint Faces wall, Settings
Trim to Boundary on/off + tolerance read, Shape Continuity G1 -> G0 -> G2 ->
G1, UV Orientation Spine / Vector / Area, Triangular Settings Merge Faces,
gear style, Cancel.
