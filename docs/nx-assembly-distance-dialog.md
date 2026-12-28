# NX 2606 Assembly Distance constraint object

`op.open_assembly_distance()` returns an `AssemblyDistanceDialog` for the NX
2606 **Assemblies > Position > Distance** command (dialog title `Distance`).
Every control is located through OCR and driven with real pointer / keyboard
input; no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dialog = op.open_assembly_distance()
dialog.motion.select_at(935, 300)        # Motion: post top face
dialog.stationary.select_at(1300, 640)   # Stationary: cap top face
dialog.set_distance(25)
dialog.footer.apply()                    # creates and keeps the dialog open
dialog.footer.ok()                       # closes the dialog
```

## Layout

The dialog is a 322 px docked window at the right edge of a 1832x1026 screen,
titled `Distance`. It contains:

| Object | UI control |
| --- | --- |
| `motion` | `Select Motion Object (n)` (required, default active) |
| `stationary` | `Select Stationary Object (n)` (required, auto-activated after Motion) |
| `prefer_center_axis` | `Prefer Center/Axis Over Object` check box (checked by default) |
| `reverse_direction` | row button for single-direction references |
| `cycle_solution` | row button for two parallel planar references |
| `distance` | `Distance` value field (mm) |
| `upper_limit_check` / `upper_limit` | `Upper Limit` check box and value |
| `lower_limit_check` / `lower_limit` | `Lower Limit` check box and value |
| `footer` | `OK` / `Apply` / `Cancel` |
| `dialog_options` | title-bar gear menu (Save Favorite, Save Favorite As, Collapse Dialog, Reset, Help) |

## Object reference

* `dialog.motion` / `dialog.stationary` are `TrimSelection` objects:
  `count()`, `activate()`, `select_at(x, y)` and `clear()`.
* `dialog.distance` / `dialog.upper_limit` / `dialog.lower_limit` are
  `TrimValue` objects: `value()` and `set(value)`. The dialog title is also
  `Distance`, so the `Distance` field uses `occurrence=1`. `set()` commits the
  edit with `Tab`, not `Enter`: in this dialog `Enter` is the default OK action
  and closes the dialog.
* `dialog.prefer_center_axis`, `dialog.upper_limit_check` and
  `dialog.lower_limit_check` are `TrimCheck` objects: `checked()`,
  `enable()`, `disable()`, `toggle()`.
* `dialog.cycle_solution` / `dialog.reverse_direction` are `TrimRowButton`
  objects (`click()`).
* `dialog.footer.ok()` / `apply()` / `cancel()` click the footer buttons. The
  OK button renders a split-button marker (`OK >` in OCR), so the footer
  subclass matches by substring.
* `dialog.dialog_options.open_menu()` returns the gear menu; `reset()`,
  `collapse()` and `help()` are available from `TrimDialogOptions`.

## Validated behaviour (NX 2606)

* With no objects selected the `Value` group and `OK`/`Apply` are disabled;
  `Cancel` is always enabled.
* Pick Motion first, then Stationary (the dialog advances automatically).
  The row count changes to `(1)` and the objects are highlighted in the
  viewport.
* Two parallel planar faces enable `Value`, show the computed distance and
  replace `Reverse Direction` with `Cycle Solution`.
* `Apply` creates the constraint and keeps the dialog open with the current
  selections; `OK` / Enter closes it; `Cancel` closes it without creating a
  new constraint (constraints created by an earlier `Apply` remain).
* After `Apply`/`OK` the Assembly Navigator `Constraints` folder lists
  `Distance (…)` and the viewport shows a `40.000 mm` style dimension.
