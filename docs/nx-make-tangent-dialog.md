# NX 2606 Make Tangent dialog objects

`op.open_make_tangent()` returns a `MakeTangentDialog` wrapping the NX 2606
**Make Tangent** synchronous-modelling face-relation command
(Home -> Synchronous Modeling -> More -> Relate -> Make Tangent; Ctrl+Space
command search lists `Make Tangent`). Every operation is real pointer /
keyboard input located through OCR; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
mt = op.open_make_tangent()
mt.motion_face.select_at(1064, 800)       # face to move (cylinder side)
mt.stationary_face.select_at(1320, 650)   # face or datum plane to stay fixed
mt.motion_group.count()                   # 1 (the seed motion face)
mt.through_point.activate()               # Select object to infer point
mt.through_point.specify(422, 333)        # optional Through Point
mt.results.entries()                      # [] on the block+cylinder fixture
mt.settings.expand()
mt.settings.overflow.set_mode("Extend Incident Face")
mt.show_reference()
mt.reference.set_mode("WCS - Displayed Part")
mt.footer.show_result()
mt.footer.ok()
```

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Ribbon | Home tab -> Synchronous Modeling group -> **More** -> Relate group -> **Make Tangent** |
| Command search | Ctrl+Space `Make Tangent`; the Commands result opens the same docked dialog |
| Dialog | docked 322 px panel titled `Make Tangent`, title bar gear / undo / `?` / close |
| Initial state | `Motion Face` `Select Face (0)`, `Stationary Face` `Select Face (0)`, `Through Point` `Specify Point`, `Motion Group` `Select Face (0)`; footer `Preview` checked, `OK` / `Apply` disabled, `Cancel` enabled; the outer `Settings` group is collapsed |
| Prompts | Motion: `Select face to make tangent`; Stationary: `Select face or datum plane to remain stationary`; after both: `Select faces to move with the motion face`; Through Point: `Select object to infer point` |

The dialog may take several seconds to appear after the More-menu click (a
first invocation was observed to take 5-20 s). `open()` waits up to 30 s for the
dialog window and falls back to the command search if the ribbon click did not
produce it.

## Groups and controls

| Object | Contents / methods |
| --- | --- |
| `mt.motion_face` | `Select Face (n)` row, the face to move. `count()`, `activate()`, `select_at(x, y)`. |
| `mt.stationary_face` | `Select Face (n)` row, a face **or datum plane** to stay fixed. |
| `mt.through_point` | The optional **Through Point** group. `row()`, `exists()`, `activate()`, `active()`, `is_set()`, `specify(x, y)`; aliases on the dialog: `mt.specify_point(x, y)`, `mt.through_point_active()`, `mt.through_point_set()`. |
| `mt.motion_group` | `Select Face (n)` row for the seed motion face plus additional faces that move with it; direct picks and Face Finder groups both add to it. |
| `mt.results` | Motion Group **Results** tab. `show()`, `entries()`, `entry(label)`, `toggle(label)`, `checked(label)`. The Found list is empty on the block+cylinder fixture. |
| `mt.face_finder` | Motion Group **Settings** tab. `show()`, `use_face_finder` (`TrimCheck`), `relation("Select Tangent")`, `checked()`, `set_checked()`, `scroll(notches)`. |
| `mt.reference` | Motion Group **Reference** tab. `mt.show_reference()` first; `value()`, `set_mode()` / `set()`. |
| `mt.settings` | Outer collapsible **Settings** group: `expand()`, `collapse()`, `expanded()`, `overflow` (`TrimChoice`). |
| `mt.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok_enabled()`, `apply_enabled()`, `ok()`, `apply()`, `cancel()`. |
| `mt.hud` | Viewport selection HUD shown for the Motion Group / Through Point picks: `visible()`, `current()`, `open_filter_menu()`, `set_filter(name)`, `open_options()`. |
| `mt.dialog_options` | Title-bar gear menu, `open_menu()`, `collapse()`, `expand()`, `reset()`, `save_favorite()`, `save_favorite_as()`, `close()`. |

`mt.expand("Motion Face" / "Stationary Face" / "Through Point" / "Motion Group")`
and `mt.collapse(...)` toggle the four groups.

## Observed option lists

* **Viewport face rule (HUD)**: `Single Face`, `Tangent Faces`,
  `Adjacent Faces`, `Feature Faces`, `Region Faces`, `Boss or Pocket Faces`,
  `Rib Faces`, `Slot Faces` (8 rows). The Motion Face / Stationary Face picks
  are single-face picks and show no face-rule dropdown; the HUD appears for the
  Motion Group and Through Point picks.
* **HUD Options window** (`...` button): `Chain Between` and
  `Tangent Angle (Degrees)` (default `0.5000`), with a `Close` button.
* **Motion Group -> Settings -> Face Finder**: `Use Face Finder` and
  `Select Coaxial`, `Select Tangent`, `Select Coplanar`,
  `Select Coplanar Axes`, `Select Equal Radius`, `Select Symmetric`,
  `Select Offset`, `Select Same Orbit` (the last row needs scrolling).
* **Motion Group -> Reference**: `Absolute - Work Part` (default),
  `Absolute - Displayed Part`, `WCS - Displayed Part`, `New CSYS`.
* **Settings -> Overflow Behavior**: `Automatic` (default),
  `Extend Change Face`, `Extend Incident Face`, `Extend Cap Face`.
* **Title-bar gear menu**: `Make Tangent (Less)` (`Make Tangent (More)` in the
  other dialog style), `Hide Collapsed Groups` (`Show Collapsed Groups` when
  all groups are collapsed), `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help`.

## Behaviours observed on NX 2606

1. Picking the motion face advances the active row to `Stationary Face`; the
   Motion Group row shows `Select Face (1)` with the motion face as its seed.
   After the stationary face is picked, the preview moves the motion body so
   its face is tangent to the stationary face; the stationary face is drawn
   green and the original outline orange.
2. On the block (80x50x20) + cylinder (Ø20x30 at x=100) fixture, the cylinder
   side as Motion Face and the block right planar face as Stationary Face is a
   valid configuration. The preview shifts the cylinder to touch the plane.
3. `Through Point` -> `Specify Point`: activating the row prompts *Select
   object to infer point*; the next pick infers a point (a vertex pick on the
   block was accepted) and the row gains a green check. On the fixture the
   resulting preview reported `The change failed.` because the chosen
   through-point conflicts with the planar tangency; `Escape` closes the whole
   dialog. This is the NX behaviour for an unsatisfiable Through Point.
4. `Preview` is checked by default; unchecking it stops the live preview and
   `Show Result` re-evaluates it.
5. `Apply` creates the face-relation feature and keeps the dialog open, but
   clears the Motion Face / Stationary Face / Motion Group picks (0 / 0 / 0)
   and disables `OK` / `Apply`. `Cancel` then closes the dialog and the
   applied feature remains. `OK` creates the feature and closes the dialog.
   Undo (`Ctrl+Z`) restores the original geometry.
6. `Reset` restores the dialog defaults (outer Settings group collapsed,
   Preview checked, Overflow Behavior `Automatic`, Reference `Absolute - Work
   Part`) and clears the current selections (0 / 0 / 0).
7. `Collapse Dialog` folds the panel to its title bar; the title bar
   double-click / `dialog_options.expand()` re-opens it.
8. The Face Finder relation checkboxes only affect the Found list while
   `Use Face Finder` is on.

The dialog rectangle is found by window title, so the helpers work with the
dialog docked at the right edge and in the collapsed title-bar state.
