# NX 2606 Surface Finish dialog objects

`nxoperator.surface_finish` wraps the **PMI > Annotation > Surface Finish**
command of Designcenter / NX 2606 (1832x1026, 322 px dialog docked at the right
edge).  Everything is OCR + real pointer/keyboard input; no NX SDK is used.

## Opening the dialog

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
sf = op.open_surface_finish()          # SurfaceFinishDialog
```

`open()` uses the Ctrl+Space command search (`Surface Finish`) and falls back
to the PMI ribbon button when the search does not produce the window.  When
the dialog is already open its existing window is returned.  The dialog has
no OK / Apply button: each placed symbol is committed immediately and the
command stays open for the next symbol until `Close` is clicked.

## Dialog objects

| attribute | NX control | notes |
|---|---|---|
| `origin`, `specify_location` | **Origin** group, `Specify Location` row | the row stays active and resets after every placement |
| `orientation` | **Orientation** group | `expand()` / `collapse()` |
| `lock_plane` | `Lock Plane` check box | |
| `alternate_plane`, `specify_plane` | `Alternate Plane`, `Specify Plane` buttons | start the plane pickers |
| `leader` | **Leader** group | |
| `select_terminating_object`, `specify_jog_position` | Leader pickers | |
| `leader_type` | `Type` dropdown | `Plain` observed on this install |
| `apply_style_to_all` | `Apply Style Settings to All` check box | checked by default |
| `associated_objects`, `select_object` | **Associated Objects**, `Select Object (n)` | `select_associated_object(x, y)` picks a face/edge |
| `attributes` | **Attributes** group | |
| `material_removal` | `Material Removal` dropdown (9 ISO 1302 symbols) | `set()` / `mode()` / `open_menu()` |
| `upper_text` | `Upper Text (a1)` free text | e.g. `Ra`, `Rz` |
| `lower_text` | `Lower Text (a2)` free text | e.g. `1.6` |
| `production_process` | `Production Process (b)` | greyed out on ISO 1992 |
| `waviness` | `Waviness (c)` | greyed out on ISO 1992 |
| `lay_symbol` | `Lay Symbol (d)` dropdown (None + 7 ISO glyphs) | names are mapped to the OCR glyphs |
| `machining` | `Machining(e)` dropdown (1.5 ... 8.5) | |
| `cutoff` | `Cutoff (f1)` | greyed out on ISO 1992 |
| `secondary_roughness` | `Secondary Roughness (f2)` | greyed out on ISO 1992 |
| `machining_tolerance` | `Machining Tolerance` value | numeric, example display 1.00 |
| `machining_tolerance_style` | its `None` dropdown | None, Equal Bilateral, Bilateral, Unilateral + / -, + Limit 2 Line, - Limit 2 Lines, + Limit 1 Line, - Limit 1 Line |
| `inherit`, `select_inherited` | **Inherit** group, `Select Surface Finish (n)` | |
| `settings` | **Settings** group | |
| `settings_button` | the `Settings` row (opens text settings) | second "Settings" line in the dialog |
| `angle` | `Angle` value | |
| `parentheses` | `Parentheses` dropdown | `None` observed |
| `close_button` | `Close` | closes the command |

Constants (also exported from `nxoperator`):

* `SURFACE_FINISH_MATERIAL_REMOVAL` - 9 symbol names in dialog order.
* `SURFACE_FINISH_LAY_SYMBOLS` - `None`, `Parallel`, `Perpendicular`,
  `Cross`, `Multidirectional`, `Circular`, `Radial`, `Particulate`.
* `SURFACE_FINISH_MACHINING_VALUES` - `1.5` ... `8.5` in 0.5 steps.
* `SURFACE_FINISH_TOLERANCE_STYLES` - the 9 tolerance display styles.

## Placement

```python
sf.attributes.expand()
sf.material_removal.set("Material Removal Required")
sf.upper_text.set("Ra")
sf.lower_text.set("1.6")
sf.lay_symbol.set("Perpendicular")
sf.place_at(1110, 575)     # viewport point on the target face
sf.close()
```

`place_at(x, y)` expands Origin, clicks the viewport point and waits.  After a
successful placement the `Specify Location` row shows its required marker
again and can be used for the next symbol.  `values()` reads the Attributes
fields back for evidence (`None` when a field is empty).

## Behaviour notes from the NX 2606 capture

* The dialog opens with **Origin**, **Associated Objects** and **Attributes**
  expanded; **Orientation**, **Leader**, **Inherit** and **Settings** are
  collapsed.
* `Material Removal` lists the 9 ISO symbols:
  Open / Open, Modifier / Modifier, All Around / Material Removal Required /
  Modifier, Material Removal Required / Modifier, Material Removal Required,
  All Around / Material Removal Prohibited / Modifier, Material Removal
  Prohibited / Modifier, Material Removal Prohibited, All Around.
* Under the ISO 1992 standard version of this install the four fields
  `Production Process (b)`, `Waviness (c)`, `Cutoff (f1)` and
  `Secondary Roughness (f2)` are shown but disabled.  The version comes from
  **PMI Preferences > Common > Standard > Surface Finish Standard Version**
  (ISO 1992 was the value in this environment).
* `Upper Text (a1)` and `Lower Text (a2)` are free-text fields: NX does not
  restrict them to Ra/Rz/Rq/Rt.  Tab commits a field; Enter acts as the
  dialog default button and closes the command on this dialog, so
  `SurfaceFinishText.set()` commits with Tab.
* The Lay Symbol dropdown draws the ISO glyphs; OCR reads them as `=`, `X`,
  `M`, `C`, `R`, `P` (and the word `Perpendicular`).  `set()` accepts the
  English names and maps them to the glyph rows.
* The Machining Tolerance dropdown items carry example values
  (`1.00±.05 Equal Bilateral`, `1.00 +.05 -.02 Bilateral`, ...); the style
  matcher compares on the name inside the row.
* Placed symbols appear in **MBD Navigator > PMI > Annotation > Surface
  Finish (n)**; the item context menu has Hide, Settings..., Edit..., Display,
  Navigate to Model View, Suppress..., Edit Annotation Pane..., Copy, Delete,
  Rename, Properties, Move To.  Edit... reopens the same dialog.
* `_TrimPart._open_dropdown` moves the pointer to (900, 950) before OCR, which
  closes the Surface Finish popups on this dialog.  `SurfaceFinishChoice`
  overrides it to read the list in place.

## Tests

`tests/test_surface_finish.py` (18 tests) covers the constants, OCR label
reading, text entry calls, lay-symbol glyph mapping, tolerance style reading,
group expansion detection, placement click and dialog opening.

Captured UI manual: release tag `nx`, `nx-surface-finish-manual.zip`;
side-by-side evidence: release tag `evidence-surface-finish-work3-20261230`.
