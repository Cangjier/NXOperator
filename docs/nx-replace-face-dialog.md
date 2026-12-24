# NX 2606 Replace Face dialog objects

`op.open_replace_face()` returns a `ReplaceFaceDialog` for **Home > Synchronous
Modeling > Replace** (NX 2606).  All helpers use the real UI (OCR + pointer +
keyboard); no NXOpen / journal path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
rf = op.open_replace_face()

rf.original.select_at(900, 600)        # Original Face (plain click adds faces)
rf.replacement.select_at(1100, 440)    # Replacement Face (face or datum plane)
rf.reverse_direction()                 # Reverse Direction
rf.offset.set(10)                      # Offset in mm
rf.settings.expand()
rf.settings.overflow.set_mode("Extend Change Face")
rf.settings.free_edge.set_mode("Along Vector")
rf.settings.vector.choose_axis("ZC")   # Specify Vector — palette axis
rf.preview.set_checked(False)
rf.show_result()
rf.apply()                             # creates the feature (dialog stays open)
rf.ok()                                # creates the feature and closes
```

## Observed NX 2606 UI

* **Original Face** — `Select Face (n)` with the face-rule HUD:
  `Single Face`, `Tangent Faces`, `Adjacent Faces`, `Feature Faces`,
  `Region Faces`, `Boss or Pocket Faces`, `Rib Faces`, `Slot Faces`.
  Plain clicks add faces; `Shift` + click on a selected face removes it.
  `Escape` cancels the whole Replace Face command.
* **Replacement Face** — `Select Face (n)` accepts one or more faces or a
  single datum plane, from the same body or another body.
* **Reverse Direction** and **Offset (mm)** are enabled once a replacement
  is selected.
* **Settings** (`More` style) — **Overflow Behavior** (`Automatic` /
  `Extend Change Face` / `Extend Incident Face` / `Extend Cap Face`) and
  **Free Edge Projection** (`Normal to Face` / `Along Vector`).
  `Along Vector` adds a required **Specify Vector** row.
  In NX 2606 `Chain Between` in the selection-HUD Options window is greyed
  (disabled) for Replace Face; `Tangent Angle (Degrees)` is editable and the
  value commits with Enter (the Options window closes).
* **Specify Vector** — the lightning button infers a vector from a picked
  object.  The dropdown arrow opens the palette: four vector-method icons
  (`Two Points`, `At Angle to XC`, `Curve/Axis Vector`, `Face/Plane Normal`)
  followed by `XC`, `YC`, `ZC`, `-XC`, `-YC`, `-ZC`, `Show Shortcuts` and the
  preview eye.  The `...` button opens the full **Vector** dialog: type combo
  (`Inferred Vector`, `Two Points`, `At Angle to XC`, `Curve/Axis Vector`,
  `On Curve Vector`, `Face/Plane Normal`, the six axes, `View Direction`,
  `By Coefficients`, `By Expression`, `Show Shortcuts`), `Objects to Define
  Vector`, `Vector Orientation > Reverse Direction`, `OK`, `Cancel`.
* **Footer** — `Preview` (default on), `Show Result`, `OK`, `Apply`, `Cancel`.
  `Apply` keeps the dialog open.  `OK` creates and closes.
* **Title bar** — gear menu (`Replace Face (Less)`, `Replace Face (More)`,
  `Save Favorite` (disabled until a favorite exists), `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help`), Help and Close.
* **HUD** — the `...` button opens `Options` (`Chain Between`,
  `Tangent Angle (Degrees)` default 0.5000, `Close`); the vertical-dots menu
  has `Selection Scene Bar`, `Selection Group`, `Reset Scene Bar`,
  `Customize...` (`Ctrl+1`).

## Objects

| Object | Controls |
| --- | --- |
| `ReplaceFaceDialog` | dialog lifecycle, `original`, `replacement`, `reverse`, `offset`, `settings`, `preview`, `footer`, `dialog_options`, `hud`, `original_group`, `replacement_group` |
| `ReplaceFaceSelection` | `row()`, `count()`, `activate()`, `select_at()`, `deselect_at()` |
| `ReplaceFaceHud` | `line()`, `visible()`, `current()`, `open_filter_menu()`, `set_filter()`, `open_options()`, `open_shortcut_menu()` |
| `ReplaceFaceHudOptions` | `chain_between_checked()`, `toggle_chain_between()`, `tangent_angle()`, `set_tangent_angle()`, `close()` |
| `ReplaceFaceVector` | `line()`, `specified()`, `open_vector_menu()`, `choose_axis()`, `choose_method()`, `open_vector_dialog()`, `infer()`, `clear()` |
| `ReplaceFaceVectorDialog` | `type()`, `open_type_menu()`, `set_type()`, `reverse_direction()`, `ok()`, `cancel()` |
| `ReplaceFaceSettings` | `expand()`, `collapse()`, `expanded()`, `overflow`, `free_edge`, `vector` |
| `ReplaceFaceCheck` | `checked()`, `toggle()`, `set_checked()` — reads the teal check stroke inside the box |
| `ReplaceFaceFooter` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `ReplaceFaceDialogOptions` | `open_menu()`, `style()`, `set_style()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |
| `ReplaceFaceGroup` | `expand()`, `collapse()`, `expanded()` for the Original/Replacement Face groups |
| `ReplaceFaceFavoriteDialog` | `level()`, `set_level()`, `set_name()`, `set_description()`, `ok()`, `cancel()` |

`ReplaceFaceMenu` subclasses `TrimMenu`; `ReplaceFaceCheck` subclasses
`TrimCheck`; the settings fold, footer, selection and dialog options reuse the
Trim helpers.

## Tests

```powershell
python -m unittest tests.test_replace_face -v
```

The manual capture script is kept outside the repository
(`replace-face-manual/tools/capture_nx.py`); the operation manual is published
as `nx-replace-face-manual.zip` in the `nx` release.
