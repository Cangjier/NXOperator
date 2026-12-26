# NX 2606 Make Coaxial dialog objects

`op.open_make_coaxial()` returns a `MakeCoaxialDialog` wrapping the NX 2606
**Make Coaxial** synchronous-modelling face-relation command
(Home -> Synchronous Modeling -> More -> Relate -> Make Coaxial; Ctrl+Space
command search lists `Make Coaxial` among the Commands). Every operation is
real pointer / keyboard input located through OCR; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
mc = op.open_make_coaxial()
mc.motion_face.select_at(760, 600)        # cylindrical / conical / toroidal face
mc.stationary_face.select_at(1150, 800)   # face, or a datum axis
mc.motion_group.count()                   # 1 (the seed motion face)
mc.results.entries()                      # ["Coaxial"] on the tube fixture
mc.results.toggle("Coaxial")              # adds the found coaxial faces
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
| Ribbon | Home tab -> Synchronous Modeling group -> **More** -> Relate group -> **Make Coaxial** |
| Command search | Ctrl+Space `Make Coaxial` (Commands; the same popup also lists Make Symmetric / Make Parallel / Make Coplanar / Make Tangent, so do not pick the first row blindly) |
| Dialog | docked 322 px panel titled `Make Coaxial`, title bar gear / undo / `?` / close |
| Initial state | `Motion Face` `Select Face (0)`, `Stationary Face` `Select Face (0)`, `Motion Group` `Select Face (0)`; footer `Preview` checked, `OK` / `Apply` disabled, `Cancel` enabled; the outer `Settings` group is collapsed |
| Prompts | Motion: `Select cylinder, cone, or torus to make coaxial`; Stationary: `Select cylinder, cone, torus, or datum axis to remain stationary`; after both: `Select faces to move with the motion face` |

## Groups and controls

| Object | Contents / methods |
| --- | --- |
| `mc.motion_face` | `Select Face (n)` row, one cylindrical / conical / toroidal face to move. `count()`, `activate()`, `select_at(x, y)`. |
| `mc.stationary_face` | `Select Face (n)` row, one cylindrical / conical / toroidal face **or datum axis** to stay fixed. |
| `mc.motion_group` | `Select Face (n)` row for the seed motion face plus additional faces that move with it; direct viewport picks and Face Finder groups both add to it. |
| `mc.results` | Motion Group **Results** tab. `show()`, `entries()`, `entry(label)`, `toggle(label)`, `checked(label)`. On the tube fixture the Found list shows `Coaxial`; checking it adds the inner coaxial face. |
| `mc.face_finder` | Motion Group **Settings** tab. `show()`, `use_face_finder` (`TrimCheck`), `relation("Select Tangent")`, `checked()`, `set_checked()`, `scroll(notches)`. |
| `mc.reference` | Motion Group **Reference** tab. `mc.show_reference()` first; `value()`, `set_mode()` / `set()`. |
| `mc.settings` | Outer collapsible **Settings** group: `expand()`, `collapse()`, `expanded()`, `overflow` (`TrimChoice`). |
| `mc.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok_enabled()`, `apply_enabled()`, `ok()`, `apply()`, `cancel()`. |
| `mc.hud` | Viewport selection HUD: `visible()`, `current()`, `open_filter_menu()`, `set_filter(name)`, `open_options()`. |
| `mc.dialog_options` | Title-bar gear menu, `open_menu()`, `collapse()`, `expand()`, `reset()`, `save_favorite()`, `save_favorite_as()`, `close()`. |

`mc.expand("Motion Face" / "Stationary Face" / "Motion Group")` and
`mc.collapse(...)` toggle the three main groups.

## Observed option lists

* **Viewport face rule (HUD), Motion Group**: `Single Face`, `Tangent Faces`,
  `Adjacent Faces`, `Feature Faces`, `Region Faces`, `Boss or Pocket Faces`,
  `Rib Faces`, `Slot Faces`. The Motion Face and Stationary Face HUDs show
  only `Single Face`.
* **HUD Options window** (`...` button): `Chain Between` (disabled while the
  selection is a face) and `Tangent Angle (Degrees)` (default `0.5000`), with a
  `Close` button.
* **Motion Group -> Settings -> Face Finder**: `Use Face Finder` (checked by
  default) and `Select Coaxial`, `Select Tangent`, `Select Coplanar`,
  `Select Coplanar Axes`, `Select Equal Radius`, `Select Symmetric`,
  `Select Offset`, `Select Same Orbit` (the last row needs scrolling).
  Observed defaults: Coaxial/Tangent/Equal Radius/Offset off,
  Coplanar/Coplanar Axes/Symmetric on.
* **Motion Group -> Reference**: `Absolute - Work Part` (default),
  `Absolute - Displayed Part`, `WCS - Displayed Part`, `New CSYS`.
* **Settings -> Overflow Behavior**: `Automatic` (default),
  `Extend Change Face`, `Extend Incident Face`, `Extend Cap Face`.
* **Title-bar gear menu**: `Make Coaxial (Less)` (`Make Coaxial (More)` in the
  other dialog style), `Hide Collapsed Groups` (`Show Collapsed Groups` when
  all groups are collapsed), `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help`.

## Behaviours observed on NX 2606

1. Picking the motion face advances the active row to `Stationary Face`; the
   Motion Group row shows `Select Face (1)` with the motion face as its seed.
   After the stationary face is picked, the preview draws the moved geometry,
   the green stationary face and the orange original outline.
2. The motion face must be cylindrical, conical or toroidal; the stationary
   row additionally accepts a datum axis (the prompt lists it). A planar face
   is not a valid Motion/Stationary face for this command.
3. On the tube fixture (outer Ø30 / inner Ø16 tube plus a separate Ø20
   cylinder) the Found list offers `Coaxial`; checking it changes the Motion
   Group count from 1 to 2 and shows the Found entry as `Coaxial (2)`.
4. `Preview` is checked by default; unchecking it stops the live preview and
   `Show Result` re-evaluates it.
5. `Apply` creates the face-relation feature and keeps the dialog open with
   the selections still listed. `Cancel` then closes the dialog and the
   applied feature remains. `OK` creates the feature and closes the dialog.
   Undo (`Ctrl+Z`) restores the original geometry.
6. `Reset` restores the dialog defaults (for example Overflow Behavior back
   to `Automatic`) and clears the current selections.
7. `Collapse Dialog` folds the panel to its title bar; the title bar
   double-click / `dialog_options.expand()` re-opens it.
8. The Face Finder relation checkboxes only affect the Found list while
   `Use Face Finder` is on.

The dialog rectangle is found by window title, so the helpers work with the
dialog docked at the right edge and in the collapsed title-bar state.
