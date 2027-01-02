# NX 2606 CAM — Operation Validity Report

`nxoperator/validity_report.py` wraps the NX 2606 **Operation Validity Report**
window (Manufacturing -> Home -> Actions -> **Validity Report**).

```python
from nxoperator import NXOperator, open_validity_report

op = NXOperator("Designcenter")
report = open_validity_report(op, row=(190, 335))   # select the FACE_MILL_MIDPASS row first
report.bring_into_view()                            # drag the window left when it is off-screen
print(report.table.columns())                       # visible columns
print(report.table.snapshot())                      # rows + visible cell states (ok/fail/none)
print(report.table.cell("FACE_MILL_MIDPASS", "Gouge").state)
```

## Layout observed on NX 2606 (1832x1026 desktop)

* The command opens a floating window **Operation Validity Report** (initially
  x=1230, y=0, 1032x378).  It can be dragged by its title bar and it keeps its
  position for the rest of the session (`report.move_to(x)` /
  `report.bring_into_view()`).
* With **no operation selected** the table shows the single row `Report Root`.
  With a generated operation selected in the Operation Navigator the tree
  shows `PROGRAM` -> operation (e.g. `FACE_MILL_MIDPASS`).
* Columns (12): `Name`, `Summary`, `Gouge`, `Tool Part Collision`,
  `Tool IPW Collision`, `Tool Rapid IPW Collision`, `Machine Collision`,
  `Machine Axis Limit Violation`, `Has Tool Path`, `Suspect Path`,
  `Feeds and Speeds`, `Robot Rules Applied`.  The table scrolls horizontally.
* Cell glyphs: green ✓ = `ok`, red ✗ = `fail`, black ✗ = `none` (check not
  performed).  `report.table.cells(name)` / `snapshot()` read them by sampling
  the glyph colours.
* Clicking a header sorts by that column (`report.table.sort("Gouge")`,
  `report.table.sort_indicator("Gouge")` -> `▲`).
* Right-click a header: `Configure Columns...`, `Filter...`, `Find...`,
  `Clear Filters` (only while a filter is active), `Freeze`.
* Title bar gear: `Dialog Options` (Less / More), `Show Collapsed Groups`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Help`.
* Footer: the small triangle toggles Less / More dialog options; `Close`
  closes the window.

## Objects

| Member | Purpose |
|---|---|
| `report.table.columns()` / `header_texts()` | visible column captions (truncated OCR captions mapped to canonical names) |
| `report.table.rows()` / `row(name)` / `names()` | rows of the Name column (`PROGRAM`, operation rows, `Report Root`) |
| `report.table.cell(row, column)` / `cells(row)` / `snapshot()` | status cells by glyph colour (`ok` / `fail` / `none`) |
| `report.table.select_row(name)` / `hover_row(name)` | select a row (syncs the Operation Navigator / viewport) or read its full-name tooltip |
| `report.table.sort(column)` / `sort_indicator(column)` | click a header to sort; read the ▲/▼ indicator |
| `report.table.scroll_to_left()` / `scroll_to_right()` / `scroll_to_column(column)` | drag the horizontal scrollbar thumb |
| `report.table.freeze(column)` / `clear_filters()` | header context-menu actions |
| `report.table.open_configure_columns()` | -> `ValidityReportConfigureColumns` |
| `report.table.open_filter()` | -> `ValidityReportFilter` |
| `report.table.open_find()` | -> `ValidityReportFind` |
| `report.group.click()` | collapse / expand the `Validity Status` group |
| `report.gear.open_menu()` / `items()` / `click_item(label)` / `close_menu()` | title-bar gear menu |
| `report.gear.triangle_click()` / `close_button()` / `help_click()` / `close_icon()` | footer triangle, Close button, `?`, `X` |
| `report.close()` | click the footer `Close` button |

### Configure Columns dialog

```python
cc = report.table.open_configure_columns()
print(cc.checked_columns(), cc.candidate_columns(), cc.layouts())
cc.set_checked("Summary", False)       # uncheck the tick box
cc.apply()                             # column disappears; an Alerts popup reports the unsaved layout
print(cc.alerts_text())
cc.set_checked("Summary", True)
cc.ok()                                # Summary is back
```

Other helpers: `toggle(column)`, `move_up/move_down/remove(column)`,
`activate_layout(name)` (double-click a saved configuration such as
`Validity Report Summary Layout`), `dismiss_alerts()`.

### Filter dialog

```python
f = report.table.open_filter()
print(f.operator(), f.operators())     # Contains / Equals / Does Not Equal / Begins With / Ends With / Does Not Contain
f.set_value("PROG"); f.ok()            # table shows PROGRAM only; header shows ">Name"
report.table.clear_filters()           # header context menu -> Clear Filters
```

### Find dialog

```python
fd = report.table.open_find()
fd.search("FACE")                      # Enter runs the live find
print(fd.counter())                    # "1 of 1"
fd.next_match(); fd.previous_match(); fd.toggle_highlight_all(True)
fd.close()
```

## Notes

* The window, its three helper dialogs and the gear menu are all identified by
  OCR + screen geometry; coordinates assume the 1832x1026 English NX 2606
  desktop used for the manual capture.
* The offline tests are `tests/test_validity_report.py` (24 tests; full suite 1193 tests).
