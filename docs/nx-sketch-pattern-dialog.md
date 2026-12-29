# Sketch Pattern Curve dialog objects (NX 2606)

`op.open_sketch_pattern()` returns a `SketchPatternDialog` for the NX 2606
**Sketch → Home → Curve → Pattern** command (Ctrl+Space search
`Pattern Curve`).  The command opens a 322 px wide docked dialog at the
top-right of the graphics window and stays active after **Apply**, so several
pattern sets can be created in one invocation.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_sketch_pattern()
dlg.curves.select(570, 405)          # 4 connected curves of a rectangle
dlg.direction1.select(570, 470)      # horizontal reference edge
dlg.set_count(3)
dlg.set_pitch_distance(100)
dlg.footer.apply()                   # create the pattern; selection clears
dlg.footer.cancel()                  # end the command
```

The dialog is reached in the Sketch application; `op.open_sketch_pattern()`
uses the Ctrl+Space command search and waits for the `Pattern Curve` window.
All rows are located through OCR, so the objects follow the dialog if it moves.

## Dialog groups

### Curve to Pattern

- `dlg.curves` - `SketchPatternSelection` for the `Select Curve (n)` row.
  - `count()` returns the number of selected curves.
  - `activate()` activates the row; `select(x, y)` activates then clicks a
    viewport point; `pick(x, y)` clicks without re-activating.
  - `rule()` reads the viewport curve-rule HUD; `set_rule("Connected Curves")`
    opens the HUD rule menu and selects a rule.  The four NX 2606 rules are
    `Single Curve`, `Connected Curves`, `Tangent Curves` and `Curves in Group`.
  - `rule_menu()` returns a `SketchPatternMenu` for the HUD dropdown.

### Pattern Definition

- `dlg.layout` - `SketchPatternLayout` for the `Layout` dropdown.
  - `value()` returns `Linear`, `Circular` or `General`.
  - `set(name)` opens the dropdown, chooses the layout, then expands the
    dialog again (NX 2606 leaves the layout sub-groups hidden after a layout
    change until the dialog is expanded - the bottom `^` chevron or the
    title-bar gear menu *Pattern Curve (More)*).
  - `open_menu()` returns the menu including *Show Shortcuts*;
    `show_shortcuts()` / `hide_shortcuts()` toggle the icon-only layout row.
  - `fields_visible()` reports whether the layout group is shown;
    `expand()` forces it open.

#### Linear

- `dlg.direction1` / `dlg.direction2` - `SketchPatternDirection`
  - `select(x, y)` activates `Select Linear Object (n)` and picks a line,
    sketch axis or edge in the viewport.
  - `reverse()` presses the `Reverse Direction` icon button at the right end
    of the row.
  - `count()` returns the number of selected direction objects.
- `dlg.spacing1` / `dlg.spacing2` - `SketchPatternSpacing` with modes
  `Count and Pitch` (Count + Pitch Distance), `Count and Span`
  (Count + Span Distance), `Pitch and Span` (Pitch Distance + Span Distance).
  Use `value()`, `set("Count and Span")`, `open_menu()`.
- `dlg.use_direction2` - `SketchPatternCheck`; `selected()`, `set(True)`.
  Checking it reveals Direction 2 and remembers the second direction/spacing.
- `dlg.set_count(v, index=0)`, `set_pitch_distance(v, index=0)`,
  `set_span_distance(v, index=0)` - fill the number fields.  The fields are
  committed with **Tab**: on NX 2606 Enter in these fields activates the
  default OK and closes the command, so `set_number` deliberately uses Tab.
  `index=1` targets the Direction 2 copies of the fields.

#### Circular

- `dlg.rotation_point` - `SketchPatternSelection` for the required
  `Specify Point` row of the `Rotation Point` group; `select(x, y)` picks the
  rotation centre.
- `dlg.reverse_circular` - the `Reverse Direction` button of the rotation
  point group (same class as the linear reverse button).
- `dlg.spacing1` - `Angular Direction` spacing modes; the numeric fields are
  `dlg.set_count(v)` and `dlg.set_pitch_angle(v)` /
  `dlg.set_span_angle(v)` depending on the spacing mode.
- `dlg.create_pitch_expressions` - check box.

#### General

- `dlg.from_point` - required `Specify Point` (`From` group).
- `dlg.to_point` - required `Specify Point (n)` (`To` group).
- `dlg.to_csys` - required `Select CSYS (n)` (`To` group).
- `dlg.lock_orientation` - check box in `Orientation`.
- `dlg.create_persistent_relation` - check box in `Settings`.

### Common options

- `dlg.create_pitch_expressions` - `Create Pitch Expressions` check box.
- `dlg.scope` - `Relation Finding Scope` dropdown with `Input Curves`,
  `No Finding to Pattern`, `Selected Instances` and `All of Pattern`.
- `dlg.create_persistent_relation` - `Create Persistent Relation` in
  `Settings`.
- `dlg.layout.show_shortcuts()` - the `Show Shortcuts` menu item.

## Footer and lifecycle

- `dlg.footer.apply()` / `dlg.footer.click("Apply")` - run the pattern; NX
  clears the selection and keeps the command open for the next pattern.
- `dlg.footer.ok()` - OK (enabled only with a complete selection).
- `dlg.footer.cancel()` / `dlg.cancel()` - leave the command.  Use Cancel or
  the title-bar close button: **Esc also ends the whole command**, so the
  menu objects click the dialog title to dismiss a menu instead.
- `dlg.exists()`, `dlg.refresh()`, `dlg.focus()`, `dlg.prompt()`
  (status-bar prompt; `Select curves to pattern`, ...).

## Title-bar gear menu

`dlg.options` - `SketchPatternOptions`:

- `items()` returns the menu entries: `Pattern Curve (Less)`,
  `Pattern Curve (More)`, `Hide Collapsed Groups` / `Show Collapsed Groups`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`.
  NX shows only one of Hide/Show at a time.
- `more()` / `less()` - show or hide the full dialog option set.
- `toggle_collapsed_groups()` - pick whichever of `Hide Collapsed Groups` /
  `Show Collapsed Groups` the gear menu currently shows (the same toggle as
  the Rectangle / Trim / Chamfer dialog options).
- `collapse()` / `expand()` - collapse the dialog to its title bar and
  double-click the title to restore it.
- `reset()` - NX Reset (returns the dialog to its defaults).
- `choose(item)` - pick any entry; `gear_menu()` returns the open menu.

## Notes from the NX 2606 walkthrough

- The Layout dropdown offers **Linear**, **Circular**, **General** and
  *Show Shortcuts*.  (Polyline is not a sketch Pattern Curve layout on this
  build; it exists in the modeling feature Pattern.)
- After changing the layout, the Linear Direction group is replaced by
  `Rotation Point` + `Angular Direction` (Circular) or `From` + `To`
  (General).  NX leaves these sub-groups hidden until the dialog is expanded
  again, which is why `layout.set()` expands it.
- The curve-rule HUD floats above the viewport while `Select Curve` is active
  and carries its own `...` selection-options button at the right.
- Changing the `Spacing` mode swaps the visible rows: Count and Pitch shows
  Count + Pitch Distance, Count and Span shows Count + Span Distance, and
  Pitch and Span shows Pitch Distance + Span Distance.
- Apply on a 4-curve rectangle with Count 3 at Pitch 10 produced 8 new sketch
  curves (13 curves in the sketch including the original rectangle, circle and
  two copies), which confirms Count includes the original (Count 3 = original
  + 2 copies).

## Limit

The wrapper covers the dialog UI (rows, dropdowns, check boxes, numeric
fields, menu, footer).  Picking the viewport geometry is done by the caller
with `select(x, y)`; the shipped capture script records one full run with a
rectangle, a circle and a horizontal direction edge.
