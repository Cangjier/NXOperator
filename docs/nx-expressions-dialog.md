# NX 2606 Expressions dialog objects

`op.open_expressions()` returns an `ExpressionsDialog` for the NX 2606
**Tools > Expressions** window (Tools ribbon > Utilities > Expressions). Every
control is a real UI action: OCR finds the label, the pointer clicks it and the
keyboard types values. No NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
exp = op.open_expressions()
exp.table.add("p0", "20")                          # 20 mm, Length, Number
exp.table.add("p1", "p0*2")                        # 40 mm
exp.table.add("a0", "45", dimensionality="Angle")  # 45 deg
exp.table.add("s0", '"Cangjier"', type="String")
exp.table.edit_formula("p0", "30")                 # p1 evaluates to 60
exp.table.names()                                  # ['a0', 'p0', 'p1', 's0']
exp.table.count()                                  # 4
exp.visibility.show_type("User Defined Expressions")
exp.footer.apply()
exp.footer.ok()
```

## Interface

* **Visibility** - `displaying()` (the `Displaying N of M expressions` text),
  `show_menu()` / `show_type(value)` (All Expressions, User Defined
  Expressions, Named Expressions, Unused Expressions, Feature Expressions,
  Attribute Expressions, Measurement Expressions, Interpart Expressions),
  `groups_menu()` / `select_groups(value)` (Show Active Only, Show All, Show
  None), `show_locked()` / `set_show_locked(bool)`,
  `advanced_filtering()` / `set_advanced_filtering(bool)` and `filter()`
  (opens the funnel **Filter** panel).
* **Actions** - `new_expression()`, `create_edit_interpart()`,
  `create_multiple_interpart()`, `edit_multiple_interpart()`,
  `replace_expressions()`, `open_referenced_parts()`,
  `update_for_external_change()`, `labels()`. The interpart / referenced-part
  commands are only meaningful on an assembly with interpart expressions; on a
  plain part they do not raise a window.
* **Table** - columns **Name**, **Formula**, **Value**, **Units**,
  **Dimensionality**, **Type**, **Source**. Row 1 is the `Default Group`, row 2
  is the editable draft row, committed expressions follow. `names()`,
  `count()`, `select(name)`, `add(name, formula, units=..., dimensionality=...,
  type=...)`, `edit_formula(name, formula)`, `edit_name(name, name)` and
  `delete(name)`.
  * `add` fills Name, Tab moves to Formula, Enter commits; NX leaves a fresh
    draft row.
  * Units / Dimensionality / Type are chosen from the draft row option menus.
    Observed length units: mm, m, in, ft, cm, km, mi, μm, nm, hm, dm. Observed
    dimensionalities: Unitless, Length, Area, Volume, Acceleration, Amount Of
    Substance, Angle, Angular Acceleration, Angular Jerk, Angular Momentum,
    Angular Velocity, Apparent Power, ... Types: Number, String, Boolean,
    Integer, Point, Vector, List.
  * `edit_formula` clicks the Formula cell and types the new formula (NX
    replaces the cell text); Enter evaluates and dependents update.
  * `delete` presses Delete on the selected row. An unused expression is removed
    immediately; an in-use expression opens `Delete Expression` with
    `Expression is still in use.` and is not deleted.
* **Import/Export** - `import_export.expand()`, `.import_expressions()`,
  `.export_expressions()`.
* **Settings** - `settings.expand()`, `delay_update()`,
  `display_pending_changes()`, `limit_external_change()` and their
  `set_...` variants.
* **Footer** - `footer.ok()`, `.apply()` (both commit), `.cancel(answer="No")`.
  Cancel with pending edits raises `Cancel Expression Changes`
  (`You have expressions that have been modified, created or deleted. Do you
  want to update and preserve those changes?`); **Yes** preserves the edits,
  **No** discards them.
* **Filter panel** - `exp.filter()` returns an `ExpressionsFilter` with
  `fields()`, `check(field)`, `set_value(field, text)`, `ok()`, `apply()`,
  `cancel()`. Fields: Filter by Name / Formula / Value / Expression Type /
  Source / Comment / Feature Type.
* **Window** - `ensure_visible()` moves the window left when the table is
  parked off-screen (NX opens the 1153 px wide window at the right edge, which
  leaves the table outside a 1832 px screen), `close_window()` clicks the title
  bar X, `exists()` reports whether the window is open.

## Observed behaviour (NX 2606, 1832x1026)

* The window opens at the right edge and is wider than the remaining screen
  area; drag the title bar left (or call `ensure_visible()`) to see the table.
* `New Expression` focuses the editable draft row; typing replaces the blank
  Name; Tab moves to Formula; Enter commits.
* Names must be valid identifiers (`1bad` -> `The expression name is invalid.
  New expression variable name is invalid.`).
* String expressions need quoted formulas (`s0 = "Cangjier"`); an unquoted
  string shows a red draft row and is not committed.
* Changing `p0` from 20 to 30 updates `p1 = p0*2` and `p2 = p0+p1` in place.
* Cancel with pending edits asks whether to update and preserve them (Yes) or
  discard them (No). Apply keeps the window open; OK closes it.
* Deleting an expression referenced by another expression is refused with
  `Expression is still in use.`
* Dimensionality / Type / Units cells are option menus; changing Type to
  String clears the units columns.
