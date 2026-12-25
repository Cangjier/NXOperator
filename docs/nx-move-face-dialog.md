# NX 2606 Move Face dialog objects

`op.open_move_face()` returns a `MoveFaceDialog` for the NX 2606 **Move Face**
command (Home > Synchronous Modeling > Move, or Ctrl+Space command search
`Move Face`). The command is selection-driven: opening it without a selected
face shows `Select Face (0)`; call `move.select_face_at(x, y)` or use the
`face.select_face` row (`activate()`, `select_at(x, y)`, `count()`) to pick
faces in the viewport. Every control is a real UI action (OCR + pointer +
keyboard); no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
move = op.open_move_face()
if move.face_count() == 0:
    move.select_face_at(725, 690)
move.transform.motion.set_mode("Distance")
move.transform.distance.set(10)
move.settings.expand()
move.settings.move_behavior.set_mode("Move and Adapt")
move.settings.overflow_behavior.set_mode("Automatic")
move.settings.step_face.set_mode("None")
move.footer.apply()          # keeps the dialog open; footer.ok() closes it
```

## Objects

| Object | Methods |
| --- | --- |
| `move.face` | `select_face` (`TrimSelection`), `find_clone` / `find_related_face` (`TrimCheck`), `show_tab(name)` / `show_found()` / `show_settings()` / `show_reference()`, `related(name)`, `related_settings()`, `found_items()`, `reference` (`MoveFaceReference`: `mode()`, `open_menu()`, `set_mode(name)`) |
| `move.transform` | `motion` (`MoveFaceChoice`: `mode()`, `open_menu()`, `set_mode(name)`), `set_mode(name)`, `distance` / `angle` (`MoveFaceValue`: `value()`, `set(v)`), `value(label)`, `row(label)`, `rows()`, `row_labels()`, `reference`, `value("X")`/`"Y"`/`"Z"` in Delta XYZ |
| `move.settings` | `move_behavior`, `overflow_behavior`, `step_face` (`MoveFaceChoice`), `preview` (`TrimCheck`), `expand()` / `collapse()` / `expanded()` |
| `move.footer` | `ok()`, `apply()`, `cancel()`, `show_result()`, `preview_enabled()`, `toggle_preview()` |
| `move.dialog_options` | `open_menu()`, `set_style("Less" / "More")`, `toggle_collapsed_groups()`, `collapse()` / `expand()` / `collapsed()`, `reset()`, `help()`, `close()` |

`move.transform.rows()` returns `MoveFaceVectorRow` / `MoveFacePointRow` objects
for the dynamic `Specify ...` rows of the current Motion mode:

| Row | Methods |
| --- | --- |
| `MoveFaceVectorRow` | `line()`, `activate()`, `reverse()`, `vector_dialog()` → `MoveFaceVectorDialog`, `open_menu()`, `choose_method(name)` (icon palette: `inferred`, `two_points`, `curve_axis`, `on_curve`, `face_normal`, `xc`, `yc`, `zc`, `-xc`, `-yc`, `-zc`, `view_direction`, `shortcuts`) |
| `MoveFacePointRow` | `line()`, `activate()`, `point_dialog()` → `MoveFacePointDialog` |
| `MoveFaceRow` | `line()`, `activate()` (for CSYS / generic rows) |

`MoveFaceVectorDialog` exposes `type_name()`, `open_type_menu()`,
`choose_type(name)`, `reverse()`, `set_coefficients(x, y, z)`,
`set_expression(text)`, `ok()`, `cancel()`.
`MoveFacePointDialog` exposes `type_name()`, `open_type_menu()`,
`choose_type(name)`, `set(x, y, z)` (absolute WCS, via the Point dialog),
`ok()`, `cancel()`.

## Observed NX 2606 option lists

* Motion: `Distance-Angle`, `Distance`, `Angle`, `Distance between Points`,
  `Radial Distance`, `Point to Point`, `Rotate by Three Points`,
  `Align Axis to Vector`, `CSYS to CSYS`, `Delta XYZ` (plus `Show Shortcuts`).
* Face group: `Find Clone`, `Find Related Face`; tabs `Found`, `Settings`,
  `Reference`.
* Finder Settings: `Select Coaxial`, `Select Tangent`, `Select Coplanar`,
  `Select Coplanar Axes`, `Select Equal Radius`, `Select Symmetric`,
  `Select Offset`.
* Finder Reference: `Absolute - Work Part`, `Absolute - Displayed Part`,
  `WCS - Displayed Part`, `New CSYS`.
* Move Behavior: `Move and Adapt`, `Cut and Paste`.
* Overflow Behavior: `Automatic`, `Extend Change Face`,
  `Extend Incident Face`, `Extend Cap Face`.
* Step Face: `None`, `Extend Neighbors at Smooth Edge`.
* Vector dialog types (15): `Inferred Vector`, `Two Points`, `At Angle to XC`,
  `Curve/Axis Vector`, `On Curve Vector`, `Face/Plane Normal`, `XC-axis`,
  `YC-axis`, `ZC-axis`, `-XC-axis`, `-YC-axis`, `-ZC-axis`, `View Direction`,
  `By Coefficients`, `By Expression`.
* Point dialog types (15): `Inferred Point`, `Cursor Location`, `Existing Point`,
  `End Point`, `Control Point`, `Intersection Point`,
  `Arc/Ellipse/Sphere Center`, `Angle on Arc/Ellipse`, `Quadrant Point`,
  `Point on Curve/Edge`, `Point on Face`, `Between Two Points`, `Pole`,
  `Spline Defining Point`, `By Expression`.
* Gear menu: `Move Face (Less)`, `Move Face (More)`,
  `Hide Collapsed Groups`, `Show Collapsed Groups`, `Save Favorite`,
  `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`, `Close`.

## Notes

* The dialog is 322 px wide and docks at the right edge; it grows from 641 px
  (Settings collapsed) to about 736 px when Settings is expanded.
* Setting `Distance` / `Angle` must target the numeric row below the Motion
  row: the Motion dropdown itself may read `Distance` / `Angle`. The wrapper's
  `MoveFaceValue` filters rows below `min_y = 380` for this reason.
* `Apply` keeps the dialog open; `Cancel` closes it without cancelling the
  already-applied feature; `OK` applies and closes.
* The fixture used for the manual was a 100 × 60 × 20 block; `Distance = 10`
  moves the top face to z = 30.
