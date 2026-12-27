# NX 2606 Feature Expressions view objects

On NX 2606 **Feature Expressions** is not a separate command: it is the
**Show** category of the **Tools > Expressions** window
(`Show > Feature Expressions`, fourth entry of the Show dropdown). With it the
table lists the *software* (feature-owned) expression parameters of the feature
selected in the graphics window or the Part Navigator. `op.open_expressions()`
returns the normal `ExpressionsDialog`; its `feature_expressions` object wraps
the view.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
exp = op.open_feature_expressions()          # Expressions + Show=Feature Expressions
fe = exp.feature_expressions

fe.select_feature("Block")                   # Part Navigator row "Block (1)"
fe.displaying()                              # 'Displaying 3 of 5 expressions'
fe.names()                                   # ['p1', 'p2', 'p3']

fe.select_feature("Cylinder")                # 2 of 5: p4, p5
fe.select_feature("Block", ctrl=True)        # additive; last picked wins -> 3 of 5
fe.select_in_graphics(480, 450)              # click a face -> its feature
fe.select_feature("Datum Coordinate")        # feature without parameters -> 0 of 5

fe.edit_formula("p5", "80")                  # Value updates immediately
fe.edit_name("p5", "p5x")                    # feature expression can be renamed
exp.footer.apply()                           # rebuilds the feature; Show resets to All
```

`op.open_expressions()` plus `exp.feature_expressions.activate()` does the
same as `op.open_feature_expressions()`; `show_all()` switches back to All
Expressions.

## Interface

| Object / method | Meaning |
| --- | --- |
| `active()` / `show_value()` | Whether Show is Feature Expressions / its current value. |
| `activate()` / `show_all()` | Choose Show = Feature Expressions / All Expressions. |
| `displaying()` | The `Displaying N of M expressions` status (N = feature rows, M = all part expressions). |
| `count()` / `names()` | Row count and names parsed from the table. |
| `select_feature(name, ctrl=False)` | Open the Part Navigator (rail tooltip is read before clicking) and click the row containing `name`. `ctrl=True` is additive. Returns the clicked row text. |
| `features()` | Visible Part Navigator feature rows. |
| `part_navigator_visible()`, `open_part_navigator()`, `close_part_navigator()` | The navigator dock; the rail icon is a toggle, so closing clicks it again (never the neighbouring part-tab X). |
| `select_in_graphics(x, y)` | Click model geometry; NX selects the owning feature (`Block(1) selected`) and the table follows. The point must not be covered by the dialog. |
| `clear_selection(x, y)` | Click an empty viewport point to clear the selection. |
| `edit_formula(name, formula)`, `edit_name(name, new_name)`, `select_row(name)` | Table edits (same table object as All Expressions). |
| `new_expression()` | Clicks **New Expression**; in this view the draft row is not shown, so no new row appears. |
| `apply()` / `ok()` / `cancel()` | Footer; `cancel(**kwargs)` forwards to `ExpressionsFooter.cancel`. |
| `selected()` | Status-line selection text (`Block(1) selected`). |
| `status_prompt()` | The status-line prompt (`Select a feature to load expressions`). |
| `exp.visibility.show_type(value)` | Now picks the item out of the Show popup window itself; works with the Part Navigator docked and at any window x position. |

The table columns are **Name / Formula / Value / Units / Dimensionality / Type /
Source**. `Source` names the owning feature and parameter, for example
`Block(1) Length`, `Block(1) Width`, `Block(1) Height`,
`Cylinder(2) Diameter`, `Cylinder(2) Height`.

## Observed behaviour (NX 2606, 1832x1026)

* Opening the dialog with no feature selected shows `Displaying 0 of N
  expressions` and an empty table; the status line says
  `Select a feature to load expressions`.
* Selecting a feature in the Part Navigator or in the graphics window fills the
  table live. Selecting another feature replaces it. When several features are
  selected (Ctrl+click), the feature picked last wins. A datum coordinate
  system (no parameters) gives 0 rows.
* A feature selection made before the dialog opens is kept: opening
  Expressions and choosing Show > Feature Expressions then shows that feature.
* The feature's expressions are software expressions (`p1`...`p5` in the
  fixture). The Formula and Name cells are editable; the Value updates
  immediately. Apply/OK rebuilds the feature (a *Work in Progress* indicator
  appears) and **Show returns to All Expressions**; the dialog closes on OK.
* Deleting is not available for feature expressions: pressing Delete in this
  view does not remove the row (the expressions belong to the feature and
  disappear when the feature is deleted). This differs from user expressions
  in All Expressions, which can be deleted.
* Renaming a feature expression (`p5` → `p5x`) is accepted and the Source column
  still points at the feature.
* The **Filter** funnel prompts `Enter string to match for filtering`; the
  Filter window is the same shared panel as in All Expressions (Filter by Name
  / Formula / Value / Expression Type / Source / Comment / Feature Type).
* Closing and reopening the dialog resets Show to All Expressions. The Show
  menu order on NX 2606 is User Defined, Named, Unused, Feature, Measurement,
  Attribute, Interpart, All Expressions (all eight are accepted by
  `show_type`).
* The Expressions window can be wider than the free screen; `ensure_visible()`
  drags it left. `select_in_graphics` needs a viewport point that is not
  covered by the dialog.
