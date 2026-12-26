# NX 2606 Make Coplanar dialog objects

`op.open_make_coplanar()` returns a `MakeCoplanarDialog` wrapping the NX 2606
**Make Coplanar** face-relation command
(Home -> Synchronous Modeling -> More -> Relate -> Make Coplanar, also listed
by the Ctrl+Space command search). Every operation is real pointer / keyboard
input located through OCR; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
mc = op.open_make_coplanar()
mc.motion_face.select_at(530, 370)        # planar face to move
mc.stationary_face.select_at(1310, 560)   # planar face or datum plane
mc.motion_group.count()                   # 1 (the seed motion face)
mc.results.entries()                      # ["Offset"]
mc.results.toggle("Offset")               # adds the found offset faces
mc.footer.show_result()
mc.settings.expand()
mc.settings.overflow.set_mode("Extend Incident Face")
mc.show_reference()
mc.reference.set_mode("WCS - Displayed Part")
mc.footer.ok()
```

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Ribbon | Home tab -> Synchronous Modeling group -> **More** -> Related group -> **Make Coplanar** |
| Command search | Ctrl+Space `Make Coplanar` (the result list also contains Make Symmetric / Make Parallel / Make Coaxial / Make Tangent; do not pick the first row blindly) |
| Dialog | docked 322 px panel titled `Make Coplanar`, title bar gear / Reset / `?` / close |
| Initial state | `Motion Face` `Select Face (0)`, `Stationary Face` `Select Face (0)`, `Motion Group` `Select Face (0)`; footer `Preview` checked, `OK` / `Apply` disabled, `Cancel` enabled |

## Groups and controls

| Object | Contents / methods |
| --- | --- |
| `mc.motion_face` | `Select Face (n)` row. One planar face to move. `count()`, `activate()`, `select_at(x, y)`. |
| `mc.stationary_face` | `Select Face (n)` row. One planar face **or datum plane** to stay fixed. |
| `mc.motion_group` | `Select Face (n)` row for additional planar faces that move with the motion face. They must be on the same body; direct viewport picks and Face Finder groups both add to it. |
| `mc.results` | Motion Group **Results** tab. `show()`, `entries()` (e.g. `Offset`), `entry(label)`, `toggle(label)`, `checked(label)`. Found entries such as `Offset` become `Offset (2)` once checked and add those faces to the Motion Group. |
| `mc.face_finder` | Motion Group **Settings** tab. `show()`, `use_face_finder` (`TrimCheck`), `relation("Select Offset")`, `checked()`, `set_checked()`, `scroll(notches)`. |
| `mc.reference` | Motion Group **Reference** tab. `mc.show_reference()` first; `value()`, `set_mode()` / `set()`. |
| `mc.settings` | Outer collapsible **Settings** group: `expand()`, `collapse()`, `expanded()`, `overflow` (`TrimChoice`). |
| `mc.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok_enabled()`, `apply_enabled()`, `ok()`, `apply()`, `cancel()`. |
| `mc.hud` | Viewport selection HUD (visible while a selection row is active / the pointer is over the viewport): `visible()`, `current()`, `open_filter_menu()`, `set_filter(name)`, `open_options()`. |
| `mc.dialog_options` | Title-bar gear menu, `open_menu()`, `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()`. |

`mc.expand("Motion Face" / "Stationary Face" / "Motion Group")` and
`mc.collapse(...)` toggle the three main groups.

## Observed option lists

* **Viewport face rule (HUD)**: `Single Face`, `Tangent Faces`, `Adjacent Faces`,
  `Feature Faces`, `Body Faces`, `Region Faces`, `Connected Blend Faces`,
  `All Blend Faces`, `Boss or Pocket Faces`, `Rib Faces`.
* **HUD Options window** (`...` button): `Chain Between` (disabled while the
  selection is a face) and `Tangent Angle (Degrees)` (default `0.5000`), with a
  `Close` button.
* **Motion Group -> Settings -> Face Finder**: `Use Face Finder` checkbox and
  `Select Coaxial`, `Select Tangent`, `Select Coplanar`, `Select Coplanar Axes`,
  `Select Equal Radius`, `Select Symmetric`, `Select Offset`,
  `Select Same Orbit` (the last row needs scrolling).
* **Motion Group -> Reference**: `Absolute - Work Part` (default),
  `Absolute - Displayed Part`, `WCS - Displayed Part`, `New CSYS`.
* **Settings -> Overflow Behavior**: `Automatic` (default),
  `Extend Change Face`, `Extend Incident Face`, `Extend Cap Face`.
* **Title-bar gear menu**: `Make Coplanar (Less)` / `Make Coplanar (More)`,
  `Hide Collapsed Groups` (`Show Collapsed Groups` when all groups are
  collapsed), `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`,
  `Reset`, `Help`.

## Behaviours observed on NX 2606

1. Picking the motion face advances the active row to `Stationary Face`; after
   the stationary face is picked, `Show Result` (or the Preview checkbox) draws
   the moved geometry, the green stationary face and the orange original outline.
2. `Motion Group` starts with the motion face itself (`Select Face (1)`).
   The Face Finder `Found` list on the two-block fixture contains an `Offset`
   group; checking it adds the offset-related faces (`Select Face (2)`).
3. `Use Face Finder` off leaves the already-added Motion Group faces in place
   but empties the `Found` list; the relation checkboxes are only effective
   with `Use Face Finder` on.
4. `Reset` keeps the selected Motion Face / Stationary Face but clears the
   Motion Group added faces and the preview; `OK` / `Apply` become disabled
   until the result is shown again.
5. `Apply` creates the face-relation feature and keeps the dialog open (the
   captured run still showed `Select Face (1)` for Motion Face / Stationary
   Face / Motion Group afterwards). `Cancel` then closes the dialog and the
   applied feature remains. `OK` creates the feature and closes the dialog.
   Undo (`Ctrl+Z`) restores the original geometry.
6. A motion face whose edges cannot adapt to the stationary face produces a
   floating `Alert Dialog`:
   `A face does not intersect properly and its edges cannot adapt. Attempt
   multiple smaller changes.`

The dialog rectangle is found by window title, so the helpers work with the
dialog docked at the right edge (and with the title bar `Collapse Dialog`
state).
