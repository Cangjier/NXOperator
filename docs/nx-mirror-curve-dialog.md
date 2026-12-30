# NX 2606 Mirror Curve dialog objects

`op.open_mirror_curve()` returns a `MirrorCurveDialog` for the NX 2606 sketch
**Mirror Curve** command (Sketch → **Home** → Curve → **Mirror**).  Every call
is real UI input: OCR, pointer and keyboard; no NX SDK or journal is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
op.new_part("mirror_curve_manual", r"C:\tmp")
op.create_sketch(plane="Top")

mirror = op.open_mirror_curve()
mirror.pick_curve(660, 430)          # connected chain is selected by default
mirror.pick_centerline(900, 500)     # arms Centerline, then picks the line
mirror.settings.expand()
mirror.settings.convert_centerline_to_reference.set(True)
mirror.footer.apply()                # Apply keeps the dialog open
mirror.footer.ok()                   # OK closes the command
```

## Dialog layout (322 px wide, docked at the right edge)

| Object | NX 2606 control | Notes |
| --- | --- | --- |
| `curve` | `Curve to Mirror` → `Select Curve` | `click(x, y)`, `arm()`, `count()`; a viewport pick selects the connected chain by default; row icons: `...` and the `Curve` pick button |
| `centerline` | `Centerline` → `Select Centerline` | must be armed before the pick; accepts a line, edge, reference line or datum axis (X / Y axis); row icon: selection cursor |
| `settings` | `Create Persistent Relation`, `Show Ends`, `Reference Geometry` | `Reference Geometry` subgroup: `Convert Input Curves to Reference`, `Convert Centerline to Reference` (on by default), `Create Reference Geometry` |
| `hud` | viewport selection-rule HUD | `Connected Curves` (default), `Single Curve`, `Tangent Curves`, `Curves in Group`; `...` opens the **Options** panel (`Chain Between`, `Tangent Angle (Degrees)`, `Close`) |
| `footer` | `OK`, `Apply`, `Cancel` | OK / Apply are enabled only after a curve and a centerline are picked |
| `dialog_options` | gear menu + title-bar icons | `Mirror Curve (Less)` / `Mirror Curve (More)`, Save Favorite / Save Favorite As..., Collapse Dialog, Reset, Help; Reset / Help / Close icons |

## Behaviour observed on NX 2606

* Selecting one segment picks its connected chain (HUD rule `Connected Curves`);
  the selected chain is mirrored and the mirror relation / constraint is added.
* The centerline row must be clicked (armed) first; clicking a line with the
  curve row active adds it to **Curve to Mirror** instead.
* After both rows are filled the mirrored geometry is previewed in the
  graphics window and `OK` / `Apply` become active.
* `Apply` mirrors the selection and keeps the dialog open; `OK` mirrors and
  closes the command.
* `Convert Centerline to Reference` turns a solid centerline into reference
  geometry; for a datum axis NX creates a reference line along the axis.
* `Convert Input Curves to Reference` turns the source curves into reference
  geometry; `Create Reference Geometry` creates the mirrored curve as reference
  geometry.
* `Create Persistent Relation` controls whether the mirror relation is
  persistent (editable later); `Show Ends` displays the end constraints so they
  can be removed or added.
* Escape clears the current selection; pressing it again (or `Cancel`) leaves
  the command.
