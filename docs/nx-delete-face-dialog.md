# NX 2606 Delete Face dialog objects

`op.open_delete_face()` returns a `DeleteFaceDialog` for **Home > Synchronous
Modeling > Delete** (NX 2606).  All helpers use the real UI (OCR + pointer +
keyboard); no NXOpen / journal path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_delete_face()

dlg.type_list.set_type("Face")         # Face / Blend / Hole / Blend Size
dlg.select_at(1200, 545)               # pick the face in the viewport
dlg.find_clone.set_checked(True)       # Find Clone
dlg.cap_face.expand()
dlg.cap_face.set_option("Face or Plane")
dlg.cap_face.select_face_at(1200, 545)
dlg.cap_face.activate_specify_plane()  # New Plane -> Specify Plane HUD
dlg.settings.expand()
dlg.settings.heal.set_checked(True)
dlg.settings.delete_partial_blend.set_checked(True)
dlg.settings.set_setback("Neighbor Blend")
dlg.settings.allow_partial_delete.set_checked(False)
dlg.settings.set_blend_preference("Delete as Cliff")
dlg.hud.set_filter("Tangent Faces")
dlg.hud.open_options().set_tangent_angle(0.5)
dlg.toggle_preview(); dlg.show_result()
dlg.set_style("Less"); dlg.set_style("More")
dlg.save_favorite_as(); dlg.reset(); dlg.help()
dlg.collapse_dialog(); dlg.expand_dialog()
dlg.apply(); dlg.cancel(); dlg.ok()
```

## Observed NX 2606 UI

* **Type list**: `Face`, `Blend`, `Hole`, `Blend Size`, `Show Shortcuts`.
  * `Face`: `Select Face (n)`.
  * `Blend`: `Select Blend Face (n)`; Settings adds
    `Face-Edge Blend Preference` (`Delete as Notch` / `Delete as Cliff`,
    default Cliff); **Cap Face is absent**.
  * `Hole`: `Hole to Delete` with `Select Hole (n)`,
    `Select Holes by Size` (default checked) and `Hole Size <=` (default 5 mm).
  * `Blend Size`: `Blend to Delete` with `Select Blend Face (n)` and
    `Blend size <=` (default 5 mm).
* **Face group**: selection row, `Find Clone` (default checked), `Found`
  list.  Selecting a face shows the `Found / Settings / Reference` tabs.
* **Cap Face**: `Cap Option` = `Face or Plane` / `New Plane`.
  `Face or Plane` shows a cap `Select Face (n)` row; `New Plane` changes it to
  a `Specify Plane` row that activates a viewport `Single Face` HUD (no
  separate Plane dialog).
* **Settings**: `Heal` (default on), `Delete Partial Blend` (default off),
  `Setback` (`Selected Blend` / `Neighbor Blend`), `Allow Partial Delete`
  (default off) and, for `Blend`, `Face-Edge Blend Preference`.
* **Footer**: `Preview` (default on), `Show Result`, `OK`, `Apply`, `Cancel`.
  After `Apply` the dialog stays open, the selection is cleared and the
  result is written; `Cancel` keeps the applied feature.
* **Title bar**: gear at the **left** of the title bar.  Menu:
  `Delete Face (Less)`, `Delete Face (More)`, `Hide Collapsed Groups`,
  `Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help (F1)`.  `Reset` keeps the current face
  selection and collapses the groups.
* **HUD**: face filter dropdown with
  `Single Face`, `Tangent Faces`, `Adjacent Faces`, `Feature Faces`,
  `Region Faces`, `Connected Blend Faces`, `All Blend Faces`,
  `Boss or Pocket Faces`, `Rib Faces`, `Slot Faces`; `...` opens
  `Options` (`Chain Between`, `Tangent Angle (Degrees)` default 0.5000,
  `Close`).

## Objects

| Object | Controls |
| --- | --- |
| `DeleteFaceDialog` | dialog lifecycle, `type_list`, `face`, `blend_face`, `hole_face`, `find_clone`, `found`, `hole_group`, `blend_size_group`, `cap_face`, `settings`, `preview`, `footer`, `dialog_options`, `hud` |
| `DeleteFaceTypeList` | `current()`, `set_type()`, `open_menu()`, `toggle_shortcuts()` |
| `DeleteFaceSelection` | `row()`, `count()`, `activate()`, `select_at()`, `deselect_at()`, `clear()` |
| `DeleteFaceCheck` | `checked()`, `set_checked()`, `toggle()` |
| `DeleteFaceFold` | `expand()`, `collapse()`, `expanded()`, `exists()` |
| `DeleteFaceCapFace` | `option_value()`, `set_option()`, `face`, `activate_specify_plane()`, `specify_plane_at()` |
| `DeleteFaceHoleGroup` / `DeleteFaceBlendSizeGroup` | `by_size`, `size_value()`, `set_size()` |
| `DeleteFaceSettings` | `heal`, `delete_partial_blend`, `setback`, `allow_partial_delete`, `set_blend_preference()` |
| `DeleteFaceBlendPreference` | `value()`, `set_mode()` |
| `DeleteFaceFooter` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `DeleteFaceDialogOptions` | `open_menu()`, `set_style()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()` |
| `DeleteFaceHud` | `line()`, `visible()`, `current()`, `open_filter_menu()`, `set_filter()`, `open_options()` |
| `DeleteFaceOptionsDialog` | `texts()`, `set_tangent_angle()`, `close()` |

`DeleteFaceMenu` subclasses `TrimMenu` and closes a popup by clicking its
anchor; clicking the Delete Face title text can dismiss the whole command.

## Tests

```powershell
python -m unittest tests.test_delete_face tests.test_subtract -v
```

The manual capture script is kept outside the repository
(`delete-face-manual/tools/capture_nx.py`); the operation manual is published
as `nx-delete-face-manual.zip` in the `nx` release.
