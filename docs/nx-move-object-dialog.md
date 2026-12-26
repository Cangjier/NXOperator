# NX 2606 Move Object dialog objects

Move Object transforms selected objects of the work part (Home > Move, or the
`Ctrl+Space` command search result `Move Object`). On NX 2606 the command is a
322 px wide top-level window titled **Move Object** docked at the right edge
of the 1832x1026 layout. `NXOperator.open_move_object()` returns a
`MoveObjectDialog` that addresses every control through OCR and real mouse /
keyboard input; no NX SDK is used.

![Move Object dialog](images/nx-move-object-dialog.png)

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
move = op.open_move_object()
move.reset()                                  # gear > Reset
move.objects.select_at(700, 450)              # pick block A
move.transform.set_motion("Distance")
vec = move.transform.row("Specify Vector").vector_dialog()
vec.choose_type("XC-axis")
vec.ok()                                      # the parent dialog returns
move.transform.distance.set(25)
move.result.set_mode("Move Original")
move.footer.ok()                              # commit
```

## Dialog groups

* **Objects** - `Select Object (n)`; multiple objects are inserted one after
  another. `objects.select_at(x, y)` clicks a row then the viewport.
  `objects.deselect_at(x, y)` Shift-clicks a selected object to remove it.
  `reset()` clears the selection; the green check / red X itself is an
  indicator, not a clear button. OK / Apply stay disabled while nothing is
  selected.
* **Transform**
  * `motion` / `set_motion(name)` - `Dynamic` (default), `Distance`, `Angle`,
    `Distance between Points`, `Radial Distance`, `Point to Point`,
    `Rotate by Three Points`, `Align Axis to Vector`, `CSYS to CSYS`,
    `Delta XYZ`.
  * `orientation` (`Specify Orientation`) and `handles_only`
    (`Move Handles Only`) exist only for `Dynamic`; both are check boxes.
  * `row(label)` - a dynamic `Specify ...` row. `vector_row(label)`,
    `point_row(label)` and `csys_row(label)` are typed aliases.
    `vector_dialog()` opens the standard **Vector** window, `point_dialog()`
    the **Point** window and `csys_dialog()` the **CSYS** window.
  * `distance`, `angle`, `x`, `y`, `z` - numeric fields of the current mode.
    `delta-xyz` also has `reference` (Absolute - Work Part /
    Absolute - Displayed Part / WCS - Displayed Part).
  * `row_labels()` lists the `Specify ...` rows the current mode shows.
* **Result**
  * `set_mode("Move Original" | "Copy Original")`, `mode()`.
  * `layer` - `Original` / `Work` / `As Specified`.
  * `divisions` - `Distance/Angle Divisions`.
  * `copy_count` - `Number of Non-associative Copies` (Copy Original only).
* **Settings** - `move_parents` (default checked), `associative`,
  `update_dependent` (`Update Dependent Features`) and `trace_lines`
  (`Create Trace Lines`); `expand()` / `collapse()` / `states()`.
* **Footer** - `preview` check box, `footer.show_result()`, `footer.ok()`,
  `footer.apply()`, `footer.cancel()`.
* **Title bar** - `dialog_options.open_menu()` returns the gear menu:
  `Move Object (Less)`, `Move Object (More)`, `Hide Collapsed Groups`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`,
  `Help (F1)`. `reset()`, `help()`, `collapse_dialog()`,
  `expand_dialog()` and `close()` are shortcuts. The circular-arrow icon at
  the right of the title bar is NX's Reset, not the gear.

## Motion rows observed on NX 2606

| Motion | Transform rows |
| --- | --- |
| Dynamic | Specify Orientation, Move Handles Only (handles in the viewport) |
| Distance | Specify Vector, Distance, Reverse Direction |
| Angle | Specify Vector, Specify Axis Point, Angle |
| Distance between Points | Specify Origin Point, Specify Measurement Point, Specify Vector, Distance |
| Radial Distance | Specify Vector, Specify Axis Point, Specify Measurement Point, Distance |
| Point to Point | Specify From Point, Specify To Point |
| Rotate by Three Points | Specify Vector, Specify Pivot Point, Specify Start Point, Specify End Point |
| Align Axis to Vector | Specify From Vector, Specify Pivot Point, Specify To Vector |
| CSYS to CSYS | Specify From CSYS, Specify To CSYS |
| Delta XYZ | Reference, X, Y, Z |

`MOVE_OBJECT_MOTION_ROWS` stores this table. `Reverse Direction` is the vector
row's reverse button that appears once a vector is specified; the Vector
window itself also has a `Reverse Direction` check box.

## Secondary dialogs

* **Vector** (`MoveObjectVectorDialog`) - Type (`Inferred Vector`, `Two
  Points`, `At Angle to XC`, `Curve/Axis Vector`, `On Curve Vector`,
  `Face/Plane Normal`, `XC-axis` ... `-ZC-axis`, `View Direction`,
  `By Coefficients`, `By Expression`), `Reverse Direction`, an X/Y/Z readout,
  OK / Cancel. `choose_type("XC-axis")` followed by `ok()` is the reliable
  path; the quick axis types are accepted without hand-picking in the
  viewport. Note that **Cancel on this window closes the whole Move Object
  command**; use OK to return.
* **Point** (`MoveObjectPointDialog`) - the 15 NX point methods; `set(x, y, z)`
  switches to *Cursor Location*, types WCS coordinates and confirms.
* **CSYS** (`nxoperator.text.TextCsysDialog`) - the 19 CSYS types,
  `Reference Object` / `Select Object (n)`, Origin / X / Y / Z vector rows,
  OK / Cancel.

## What was verified on NX 2606

* `Select Object (0)` -> (1) -> (2) with viewport picks; Shift+click deselects
  one (2 -> 1). OK / Apply are disabled with no selection and with Distance 0
  / no required vector.
* Every one of the ten motions was selected and its rows read; the filled
  modes (Distance 25, Angle 30, Distance between Points, Radial Distance,
  Point to Point, Rotate by Three Points, Align Axis to Vector, CSYS to CSYS,
  Delta XYZ 10/15/5) were driven through the wrapper.
* Settings: Move Parents checked by default; Associative / Update Dependent
  Features / Create Trace Lines unchecked. Checking Update Dependent Features
  enables Create Trace Lines. Checking Copy Original shows
  `Number of Non-associative Copies`.
* Apply keeps the dialog open and applies the transformation; Cancel closes
  the dialog while keeping the applied result; Ctrl+Z undoes it; OK commits
  and closes. `Reset` restores Dynamic / Select Object (0). Collapse Dialog
  shrinks the dialog to the title bar (double-click expands it).
* Title-bar gear menu: `Move Object (Less)`, `Move Object (More)`,
  `Hide Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help (F1)`.

The wrapper was exercised with two 60x40x20 and 30x30x30 blocks (see the
work-3 evidence release `evidence-move-object-work3-20261226`).
