# NX 2606 Assemblies > Add Component dialog

`op.open_add_component_dialog()` returns an `AddComponentPanel` object for the
docked **Add Component** panel (Assemblies > Base > Add Component, or the
Ctrl+Space command search).  Every control is a real UI operation located by
OCR; no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
panel = op.open_add_component_dialog()
panel.loaded_parts.expand()
panel.select_part("post.prt")          # or select_parts([...]) for Ctrl multi-select
panel.assembly_location.set_mode("WCS")
panel.count.set(2)
panel.scatter_components.enable()
panel.component_name.set("POST-01")
panel.footer.ok()                       # answers the first-component Fix prompt
```

## Panel structure (NX 2606, 1832x1026)

* **Part to Place**
  * `select_part_row` - `Select Part (n)` row (`count()`).
  * `loaded_parts` - `Loaded Parts` fold: `expand()` / `collapse()` /
    `rows()` (file names in the list) / `row(name)`.
  * `search` - Search field (`value()`, `set("text")`).
  * `view_style` - View Style dropdown: `List`, `Tile`, `Medium`, `Small`,
    `Extra Small`, `Show Shortcuts`.
  * `open` - the Open folder button (opens the File Selection Dialog).
  * `keep_selected` - Keep Selected checkbox.
  * `count` - Count spinner (numeric).
* **Location**
  * `component_anchor` - only `Absolute` on NX 2606.
  * `assembly_location` - `Snap`, `Absolute - Work Part`,
    `Absolute - Displayed Part`, `WCS`.
  * `select_object` - `Select Object (n)` row; it is visible in `Snap` mode and
    `panel.snap_at(x, y)` picks the snap point in the viewport.
  * `cycle` - the four Cycle Orientation buttons (`click(0..3)`,
    `rotate_ccw()`, `rotate_cw()`).
* **Placement**
  * `specify_orientation` - the Specify Orientation button; the row turns
    orange and an X/Y/Z manipulator readout appears in the viewport.
  * `move_handles_only` - Move Handles Only checkbox.
* **Settings**
  * `settings` / `interaction_options` - the two folds.
  * `scatter_components`, `preview`, `preview_window` - checkboxes inside
    Interaction Options.  On a clean session **Scatter Components** and
    **Preview** are checked and **Preview Window** is dashed/unchecked.
  * `component_name` - shows the part name in upper case after one part is
    selected; hidden for multiple parts.
  * `reference_set` - `Model`, `Entire Part`, `Empty`.
  * `layer_option` - `Original`, `Work`, `As Specified`.  NX 2606 does not show
    an extra layer number field for `As Specified`.
* **Footer** - `footer.ok()`, `footer.apply()`, `footer.cancel()`; OK and
  Apply answer the first-component **Create Fix Constraint** prompt (`Yes` by
  default; pass `answer_fix=False` for `No`).  Keep Selected keeps the part
  selection after Apply; OK closes the panel; Cancel leaves the document
  unchanged.
* **Title bar** - `dialog_options.open_menu()` (gear), `Reset`, `Help`,
  `Collapse Dialog`, favorites, and the X close button.

## Observed behaviour

* The frame is 322 px wide; it grows to 339 px once Settings is expanded, so
  the panel object always locates values/labels through OCR instead of fixed
  arrow offsets.
* The first component added to an empty assembly raises **Create Fix
  Constraint** ("You just added the first component to the assembly. / Do you
  want to create a Fix constraint?") with Yes / No.
* With `Count` > 1 and Scatter Components checked, NX places the instances at
  separate positions and the Assembly Navigator shows e.g. `nx_ac_base x 2`.
* The ribbon "Add Component" button opens the panel after a few seconds.  The
  helper clicks the calibrated button (window +48,+143) and falls back to the
  Ctrl+Space `Add Component` command search.
* `set_application(op, "Assemblies")` now clicks the checkbox at the OCR
  line's left edge (`line.x - 4`); the old `center - 40` landed beside the
  checkbox on the 1832-wide layout.
