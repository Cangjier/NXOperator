# NX 2606 Make Parallel dialog objects

`op.open_make_parallel()` returns a `MakeParallelDialog` wrapping the NX 2606
**Make Parallel** synchronous-modelling face-relation command
(Home -> Synchronous Modeling -> More -> Relate -> Make Parallel; Ctrl+Space
command search lists `Make Parallel`). Every operation is real pointer /
keyboard input located through OCR; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
mp = op.open_make_parallel()
mp.motion_face.select_at(770, 420)        # tapered prism side face
mp.stationary_face.select_at(1320, 850)   # planar block end face
mp.motion_group.count()                   # 1 (the seed motion face)
mp.select_motion_group(700, 300)          # add a second face -> 2
mp.results.entries()                      # ['Offset'] after the second pick
mp.through_point.activate()               # Select object to infer point
mp.through_point.specify(700, 300)        # optional Through Point
mp.settings.expand()
mp.settings.overflow.set_mode("Extend Incident Face")
mp.show_reference()
mp.reference.set_mode("WCS - Displayed Part")
mp.footer.show_result()
mp.footer.ok()
```

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Ribbon | Home tab -> Synchronous Modeling group -> **More** -> Relate group -> **Make Parallel** |
| Command search | Ctrl+Space `Make Parallel`; the `Make Parallel` Commands result opens the same dialog |
| Dialog | 322 px panel titled `Make Parallel` at the right edge, title bar gear / undo / `?` / close. The panel is found by its window title; it is a top-level `NX_SURFACE_WND_DIALOG` window (title `Make Parallel`) even though it is visually docked. |
| Initial state | `Motion Face` `Select Face (0)`, `Stationary Face` `Select Face (0)`, `Through Point` `Specify Point`, `Motion Group` `Select Face (0)`; footer `Preview` checked, `OK` / `Apply` disabled, `Cancel` enabled; the outer `Settings` group is collapsed |
| Prompts | Motion: `Select planar face to make parallel`; Stationary: `Select planar face or datum plane to remain stationary`; after both: `Select faces to move with the motion face`; Through Point: `Select object to infer point` |

The dialog may take several seconds to appear after the More-menu click;
`open()` waits up to 30 s for the dialog window and falls back to the command
search if the ribbon click did not produce it. While the dialog is not yet a
separate window, wait a few seconds before enumerating windows (an early
enumeration can briefly see only the main window).

## Groups and controls

| Object | Contents / methods |
| --- | --- |
| `mp.motion_face` | `Select Face (n)` row, the planar face to move. `count()`, `activate()`, `select_at(x, y)`. |
| `mp.stationary_face` | `Select Face (n)` row, a planar face **or datum plane** to stay fixed. |
| `mp.through_point` | The optional **Through Point** group. `row()`, `exists()`, `activate()`, `active()`, `is_set()`, `specify(x, y)`; aliases on the dialog: `mp.specify_point(x, y)`, `mp.through_point_active()`, `mp.through_point_set()`. |
| `mp.motion_group` | `Select Face (n)` row for the seed motion face plus additional faces that move with it; direct picks and Face Finder groups both add to it. |
| `mp.results` | Motion Group **Results** tab. `show()`, `entries()`, `entry(label)`, `toggle(label)`, `checked(label)`. |
| `mp.face_finder` | Motion Group **Settings** tab. `show()`, `use_face_finder` (`TrimCheck`), `relation("Select Tangent")`, `checked()`, `set_checked()`, `scroll(notches)`. |
| `mp.reference` | Motion Group **Reference** tab. `mp.show_reference()` first; `value()`, `open_menu()`, `set_mode()` / `set()`. |
| `mp.settings` | Outer collapsible **Settings** group: `expand()`, `collapse()`, `expanded()`, `overflow` (`TrimChoice`). |
| `mp.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok_enabled()`, `apply_enabled()`, `ok()`, `apply()`, `cancel()`. |
| `mp.hud` | Viewport selection HUD shown for the Motion Group / Through Point picks: `visible()`, `current()`, `open_filter_menu()`, `set_filter(name)`, `open_options()`. |
| `mp.dialog_options` | Title-bar gear menu, `open_menu()`, `collapse()`, `expand()`, `reset()`, `save_favorite()`, `save_favorite_as()`, `close()`. |

`mp.expand("Motion Face" / "Stationary Face" / "Through Point" / "Motion Group")`
and `mp.collapse(...)` toggle the four groups.

## Observed option lists

* **Viewport face rule (HUD)**: `Single Face`, `Tangent Faces`,
  `Adjacent Faces`, `Feature Faces`, `Region Faces`, `Boss or Pocket Faces`,
  `Rib Faces`, `Slot Faces` (8 rows). The Motion Face / Stationary Face picks
  are single-face picks and show no face-rule dropdown; the HUD appears for the
  Motion Group and Through Point picks.
* **HUD Options window** (`...` button): `Chain Between` (greyed on the tested
  build) and `Tangent Angle (Degrees)` (default `0.5000`), with a `Close`
  button. `mp.hud.open_options().chain_between()` / `.tangent_angle()` read
  them.
* **Motion Group -> Settings -> Face Finder**: `Use Face Finder` and
  `Select Coaxial`, `Select Tangent`, `Select Coplanar`,
  `Select Coplanar Axes`, `Select Equal Radius`, `Select Symmetric`,
  `Select Offset`, `Select Same Orbit` (the last row needs scrolling). On the
  tested fixture `Select Coplanar`, `Select Coplanar Axes`, `Select Symmetric`
  and `Select Offset` were ticked, the rest unticked.
* **Motion Group -> Reference**: `Absolute - Work Part` (default),
  `Absolute - Displayed Part`, `WCS - Displayed Part`, `New CSYS`.
* **Settings -> Overflow Behavior**: `Automatic` (default),
  `Extend Change Face`, `Extend Incident Face`, `Extend Cap Face`.
* **Title-bar gear menu**: `Make Parallel (Less)` (`Make Parallel (More)` in
  the other dialog style), `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help`. `Save Favorite As...` opens a `Save
  Favorite As` window with `Save to` (`Level`: `User`), `Favorite`, `Name`,
  `Description`, `OK`, `Cancel`.

## Behaviours observed on NX 2606

1. Picking the motion face advances the active row to `Stationary Face`; the
   Motion Group row shows `Select Face (1)` with the motion face as its seed.
   After the stationary face is picked, the preview rotates the motion body so
   its planar face is parallel to the stationary face; the stationary face is
   drawn green and the original outline orange. `OK` / `Apply` become enabled.
2. Fixture used for the capture (part `nx_make_parallel_manual.prt`):
   `Block (1)` 60x40x20 at the origin, `Sketch (2)` (60x40 rectangle on the XY
   plane), `Extrude (3)` 30 mm with 10 degrees From-Section taper (boolean
   None, coincident with Block (1) at its base), and `Block (4)` 80x50x20 at
   (120, 0, 0). Motion Face = a tapered side face of `Extrude (3)`; Stationary
   Face = the +X end face of `Block (4)`. `OK` creates `Parallel (5)`.
3. Adding the prism top face to the Motion Group (`Select Face (2)`) switches
   the **Results** tab from an empty `Found` list to `Offset (1)`. The Face
   Finder groups are the same relation names as the Settings checkboxes.
4. `Through Point` -> `Specify Point`: activating the row prompts *Select
   object to infer point*; the next pick infers a point (a pick on the prism
   top face was accepted; the row gains a green check and an orange point
   marker appears). On the fixture the resulting preview reported `Alerts: A
   face does not intersect properly and its edges cannot adapt. Attempt
   multiple smaller changes.` — the Through Point conflicts with the parallel
   relation on this geometry. `Escape` closes the whole dialog, not only the
   point pick.
5. `Preview` is checked by default; unchecking it stops the live preview and
   `Show Result` re-evaluates it.
6. `Apply` creates the face-relation feature and keeps the dialog open, clears
   the Motion Face / Stationary Face / Motion Group picks (0 / 0 / 0) and
   disables `OK` / `Apply`. `Cancel` then closes the dialog and the applied
   feature remains. `OK` creates the feature and closes the dialog. Undo
   (`Ctrl+Z`) removes the applied feature and restores the original geometry.
7. `Reset` (gear) restores the dialog display (outer Settings group collapsed,
   Results tab, Preview checked). In a focused run with Motion 1 / Stationary
   1 / Motion Group 1 the rows read 1 / 0 / 0 immediately after Reset, i.e.
   the Motion Face pick remained while Stationary Face and Motion Group were
   cleared. A through-point check mark can remain visible until the row is
   picked again or the dialog is cancelled.
8. `Collapse Dialog` folds the panel to its title bar; the title bar
   double-click / `dialog_options.expand()` re-opens it.
9. The Face Finder relation checkboxes only affect the Found list while
   `Use Face Finder` is on.

The dialog rectangle is found by window title, so the helpers work with the
dialog docked at the right edge and in the collapsed title-bar state.
