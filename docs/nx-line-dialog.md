# NX 2606 Line / Line From Midpoint dialog objects

`op.open_line()` returns a `LineDialog` for the NX 2606 sketch **Line** command
(Sketch → Home → Curve → **Line**, shortcut `Z`).  `op.open_line("Line From
Midpoint")` returns the **Line From Midpoint** method (shortcut `O`).  All
calls are real UI input: OCR, pointer and keyboard; no NX SDK or journal is
used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
op.new_part("line_manual", r"C:\tmp")
op.create_sketch(plane="Top")

line = op.open_line()
line.click(600, 400)          # first point
line.click(800, 400)          # second point: one line created, chain active
line.click(900, 500)          # next line in the chain

line.settings.expand()
line.settings.chain_curves.set(False)          # single segments
line.settings.output_type.set("Add Infinite Line")
line.settings.create_reference_geometry.set(True)

line.length.lock()            # Lock Length
line.angle.lock()             # Lock Angle
line.break_chain.click()      # start a new chain
line.footer.close()           # end the command
```

## Dialog layout (322 px wide, docked at the right edge)

| Object | NX 2606 control | Notes |
| --- | --- | --- |
| `location` | `Specify Point or Draw Curve` | `click(x, y)`, `drag(...)`, `ctrl_drag(...)`; two row icons: point dialog (`...`) and infer (lightning) |
| `break_chain` | `Break Chain` | chain method only; tooltip: "Break the current curve chain. Press MB2 to break chaining." |
| `length` | `Length` | editable value + `mm`/`in` unit menu + lock check box |
| `angle` | `Angle` | editable value + degree unit menu + lock check box |
| `settings` | `Chain Curves`, `Create Reference Geometry`, `Line Output Type` | midpoint method has no `Chain Curves` |
| `footer` | `Close` | there is no OK/Apply; a segment is committed by its points or size |
| `dialog_options` | gear menu + title-bar icons | Reset, Help and Close icons at the right |

The settings rows open the **Line Output Type** list:

1. `Segment Only`
2. `Add Infinite Line`
3. `Infinite Line Only`

`LineDialog.open()` finds the split button in the Sketch Home > Curve group and
uses its method menu (`Line` / `Line From Midpoint`).  `Line.From Midpoint` is
the dialog title for the method (capital `F`).

## Right-click shortcut menu

`line.shortcut_menu()` right-clicks the graphics window and returns a
`LineShortcutMenu` whose `items` and `choose(name)` wrap the rows.

Chain method:

- `Arc` – switch the chain to the Arc command (also Ctrl+drag)
- `Break Chain`
- `Lock Length`
- `Lock Angle`
- `Chain Curves`
- `Create Reference Geometry`
- `Line Output Type`

Line From Midpoint:

- `Lock Length`
- `Lock Angle`
- `Create Reference Geometry`
- `Line Output Type`

With both locks on, the chain method hides the Location row and the chain
settings, and its shortcut menu keeps only `Arc`, `Lock Length`, `Lock Angle`,
`Create Reference Geometry` and `Line Output Type`.

## Chain and arc behaviour

- Holding **Ctrl** and dragging from the chain end (or choosing `Arc` in the
  shortcut menu) switches to the Arc command with the chain end as the start
  point.  The dialog title changes from `Line` to `Arc`.
- Press **Esc** to end the current chain; the second Esc closes the command.
- Press **MB2** or shake the mouse to unlock a dragged direction.
- Clicking the first point of the chain closes the profile.
- The first point can be dragged to a new location before the second point is
  specified.
- Dragging in the graphics window creates a line; Ctrl+drag switches to an
  arc.

## Title-bar menu

The gear menu contains `Line (Less)` / `Line (More)` (or `Line From Midpoint
(Less)` / `(More)`), Hide/Show Collapsed Groups, Save Favorite, Save Favorite
As..., Collapse Dialog, Reset and Help.

## Offline tests

`python -m unittest tests.test_line` checks the exposed command, the observed
option lists, the dialog parts and the helper functions.
