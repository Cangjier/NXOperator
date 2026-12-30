# NX 2606 Trim Curve dialog objects

`op.open_trim_curve()` returns a `TrimCurveDialog` wrapping the NX 2606
**Trim Curve** command (Curve ribbon > Edit > Trim Curve, or `Ctrl+Space`
search `Trim Curve`). Every operation is real UI input through
`NXOperator`; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
tc = op.open_trim_curve()                 # opens the dialog when needed
tc.curve.select_at(760, 544)              # Select Curve (n)
tc.bounding.select_at(1000, 502)          # Select Object (n)
tc.settings.expand()
tc.associative.checked()                  # True by default
tc.input_curves.set_mode("Hide")          # Keep / Hide / Delete / Replace
tc.operation.set_mode("Divide")           # Trim / Divide
tc.footer.apply()                         # applies, dialog stays open
tc.footer.cancel()                        # dismisses the command
```

## Dialog layout

The dialog is a docked 322 px wide window titled `Trim Curve`. Its
collapsible groups, in NX 2606 order (`tc.groups` maps each name to a
`TrimCurveGroup` with `expand()` / `collapse()` / `expanded()`):

1. **Curve to Trim** - `tc.curve` (`Select Curve (n)`)
2. **Bounding Object** - `tc.object_type`, `tc.bounding` (`Select Object
   (n)`), `tc.specify_plane` (`Specify Plane`), `tc.add_new_set` (`Add New
   Set`) and `tc.list` (the `List` group)
3. **Trim or Divide** - `tc.operation`, `tc.direction`, `tc.vector`,
   `tc.reverse_direction`, `tc.regions` (`Select Region (n)`),
   `tc.divide_locations` (`Select Locations to Divide (n)`), `tc.keep`,
   `tc.discard`
4. **Settings** - `tc.settings` with `associative`, `input_curves`,
   `make_dashed`, `curve_extension`, `trim_bounding`,
   `extended_intersection` and `single_selection`

## Selection rows

`tc.curve`, `tc.bounding`, `tc.regions` and `tc.divide_locations` are
`TrimSelection` objects:

- `count()` - the number shown in parentheses
- `activate()` - arm the picker
- `select_at(x, y)` - arm the picker and click an object in the viewport
- `clear()` - click the clear `X` when it is drawn

The `Select Object` row is a picker: its `(n)` is the number currently
selected, and each committed pick moves to the `List` as a bounding set.
Read the committed sets with `tc.bounding_sets()` (or `tc.list.rows()`).

The `Select Curve` HUD exposes the curve rules `Single Curve`, `Connected
Curves`, `Tangent Curves`, `Feature Curves`, `Face Edges`, `Sheet Edges`,
`Curves in Group` and `Infer Curves`. The `Bounding Object` HUD exposes the
face rules `Single Face`, `Tangent Faces`, `Adjacent Faces`, `Face and
Adjacent Faces`, `Feature Faces`, `Body Faces`, `Region Faces` and
`Tangent Region Faces`.

```python
tc.curve.activate()
tc.hud.open_curve_rules()            # list of curve rule names
tc.hud.set_curve_rule("Infer Curves")
tc.bounding.activate()
tc.hud.open_face_rules()             # list of face rule names
tc.hud.set_face_rule("Single Face")
```

## Bounding Object

`tc.object_type` is a dropdown with the two observed values `Selected
Object` and `Plane`. With `Plane`, the `Select Object` row is replaced by
`Specify Plane`; clicking it arms plane picking ("Select objects to define
plane").

The `List` group lists the bounding sets as rows named after their objects
(for example `Curve 1`) and keeps a `New Bounding Object` placeholder row.
Right-click a row for its `Remove` menu entry, or click the row's `X`.

```python
tc.list.expand()
tc.list.rows()                       # ["Curve 1"]
tc.list.remove(0)
tc.add_new_set.click()
```

## Trim or Divide

`tc.operation` is `Trim` or `Divide`; `tc.direction` is `Shortest 3D
Distance` or `Along Direction`.

| Direction | Additional rows |
| --- | --- |
| `Shortest 3D Distance` | none |
| `Along Direction` | `Specify Vector`, `Reverse Direction` |

`Specify Vector` has a quick axis dropdown (ZC-axis, ...) and an ellipsis
button that opens the secondary **Vector** dialog; `tc.vector.open_dialog()`
returns it, `tc.vector.open_menu()` lists the quick vectors. The Vector
dialog is a 322 px wide window titled `Vector`: its `type` dropdown has the
16 observed kinds `Inferred Vector`, `Two Points`, `At Angle to XC`,
`Curve/Axis Vector`, `On Curve Vector`, `Face/Plane Normal`, `XC-axis`,
`YC-axis`, `ZC-axis`, `-XC-axis`, `-YC-axis`, `-ZC-axis`, `View Direction`,
`By Coefficients`, `By Expression` and `Fixed`; it also has a `Show
Shortcuts` entry. `Inferred Vector` adds the `Objects to Define Vector` /
`Select Object` row (`vd.object`). The `Vector Orientation` group contains
`Reverse Direction` (`vd.reverse`); the footer has `vd.ok()` and
`vd.cancel()`.

```python
vd = tc.vector.open_dialog()
vd.type.set_mode("Inferred Vector")
vd.reverse.click()
vd.ok()                       # or vd.cancel()
```

In `Trim` mode the region row is `Select Region (n)` and the radio pair
`Keep` / `Discard` is visible. In `Divide` mode the region row becomes
`Select Locations to Divide (n)` and the radio pair is hidden.

```python
tc.operation.set_mode("Trim")
tc.keep.set_checked(True)
tc.regions.count()
tc.operation.set_mode("Divide")
tc.divide_locations.count()
```

Selecting a curve to trim also picks the region under the pick point, so
`regions` can already report `(1)` after the bounding object is chosen.

## Settings

| Control | Object | Observed values |
| --- | --- | --- |
| `Associative` | `tc.associative` | checked by default |
| `Input Curves` | `tc.input_curves` | `Keep` / `Hide` / `Delete` / `Replace` |
| `Make Input Curves Dashed` | `tc.make_dashed` | unchecked |
| `Curve Extension` | `tc.curve_extension` | `Natural` / `Linear` / `Circular` / `None` |
| `Trim Bounding Curves` | `tc.trim_bounding` | unchecked |
| `Extended Intersection Calculation` | `tc.extended_intersection` | unchecked |
| `Single Selection` | `tc.single_selection` | checked |

Observed NX 2606 interactions between these controls: when `Input Curves` is
`Delete` or `Replace`, the `Make Input Curves Dashed` row is hidden; and
clearing `Associative` switches `Input Curves` to `Replace` (and hides the
dashed row again).

`TrimCurveList.rows()` returns only the committed bounding sets (for
example `["Curve 1"]`), not the `New Bounding Object` placeholder.

## Footer and title bar

`tc.footer.ok()`, `tc.footer.apply()` and `tc.footer.cancel()` press the
buttons. OK creates the trim and closes the dialog; Apply creates it and
keeps the dialog open; Cancel closes without creating anything.

The title-bar gear button (`tc.dialog_options.open_menu()`) lists `Trim
Curve (Less)`, `Trim Curve (More)`, `Dialog Options`, `Hide Collapsed
Groups`, `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`,
`Reset` and `Help (F1)`. The dialog also has separate Reset, Help and Close
title-bar buttons (`tc.dialog_options.close_titlebar()`,
`help_titlebar()`, `reset_titlebar()`).
