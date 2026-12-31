# NX 2606 Clearance Analysis / Clearance Browser (Interference Check) dialog objects

`op.open_clearance_set()` / `op.open_clearance_browser()` wrap the NX 2606
**assembly clearance analysis** user interface: the docked **Clearance Set**
dialog and the floating **Clearance Browser** window. The entry point is the
`Perform Analysis` command (Analysis > Assembly Clearance > Perform Analysis,
also through the Ctrl+Space command search).

Every control is a real UI action: OCR finds the label, the pointer clicks it
and the keyboard types the value. No NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_clearance_set()             # Perform Analysis -> Clearance Set
dlg.set_name("SET1")
dlg.set_clearance_between = dlg.clearance_between.set_mode("Components")  # or "Bodies"
dlg.collections.set_mode("One")            # or "Two"
dlg.collection_one.set_mode("All Objects")
dlg.expand_main()                          # Exceptions / Clearance Zones / Settings visible
print(dlg.read_state())
dlg.footer.ok()                            # Perform Analysis on OK -> runs the analysis
browser = op.open_clearance_browser()      # Clearance Browser window
rows = browser.rows()                      # [{'selected': 'nx_ac_base (25)', ...}]
browser.select_row(0)
info = browser.summary(); print(info.text()); info.close()
```

## Objects

### ClearanceSetDialog (`dlg`)

| Object | Type | Methods |
| --- | --- | --- |
| `dlg.name()` / `dlg.set_name(text)` | text | Clearance Set Name |
| `dlg.clearance_between` | `TrimChoice` | values `Bodies` / `Components`; `value()`, `mode()`, `set_mode(name)` |
| `dlg.collections` | `TrimChoice` | values `One` / `Two` |
| `dlg.collection_one`, `dlg.collection_two` | `TrimChoice` | `All Objects` / `All Visible Objects` / `Selected Objects` / `All But Selected Objects`; `dlg.collection_two_available()` |
| `dlg.exceptions` | `ClearanceFold` | `expanded()`, `expand()`, `collapse()`, `click()` |
| `dlg.exclude_within_subassemblies` | `ClearanceCheck` | `checked()`, `toggle()`, `set_checked(bool)` |
| `dlg.unit_subassemblies` | `ClearanceSelection` | `Select Unit Subassemblies (n)`: `count()`, `activate()`, `select_at(x,y)`, `clear()` |
| `dlg.exclude_within_same_subassembly` | `ClearanceCheck` | tooltip: excludes pairs inside the same first-level subassembly |
| `dlg.pair_to` | `TrimChoice` | `Exclude` / `Include` |
| `dlg.pair_objects` | `ClearanceSelection` | Exceptions `Select Objects (n)` row |
| `dlg.pair_text` | `ClearanceText` | `Text` field used to name a pair exception |
| `dlg.add_new_pairs` | `TrimRowButton` | `Add New Pairs` |
| `dlg.exceptions_list` | `ClearanceFold` | `List` sub-group of Exceptions |
| `dlg.zones` | `ClearanceFold` | `Clearance Zones` group |
| `dlg.default_clearance_zone` | `TrimValue` | numeric (mm) |
| `dlg.zone_type` | `TrimChoice` | `Between Pairs` / `Around Objects` |
| `dlg.zone_name`, `dlg.zone_distance`, `dlg.zone_objects`, `dlg.add_zone` | | custom clearance zone (Name / Distance / Select Objects / Add New Clearance Zone) |
| `dlg.zones_list` | `ClearanceFold` | `List` sub-group of Clearance Zones |
| `dlg.report_effective_zones`, `dlg.report_zone_objects` | `TrimRowButton` | `Report Effective Zones Between Pairs` / `Report Zones Around Objects` (info rows) |
| `dlg.settings` | `ClearanceFold` | `Settings` group |
| `dlg.interference_geometry` | `ClearanceFold` | `Settings > Interference Geometry` group |
| `dlg.save_interference_geometry` | `ClearanceCheck` | `Save Interference Geometry` (enables Layer / Interference Color) |
| `dlg.layer` | `TrimValue` | Layer number |
| `dlg.calculate_using` | `TrimChoice` | `Lightweight` / `Exact if Loaded` / `Exact` |
| `dlg.penetration_depth` | `ClearanceCheck` | `Calculate Penetration Depth (using lightweight geometry)` |
| `dlg.analysis_on_ok` | `ClearanceCheck` | `Perform Analysis on OK` |
| `dlg.footer` | `ClearanceFooter` | `ok()` (runs & waits), `apply()`, `cancel()` |

Helpers: `dg.expand_main()` (Exceptions + Clearance Zones + Settings visible,
Interference Geometry collapsed), `dlg.expand_interference_geometry()`
(Settings + Interference Geometry with the other groups collapsed so the whole
block fits on screen), `dlg.collapse_all()`, `dlg.read_state()` (dict of the
current values; optional fields read while their group is visible), and
`ClearanceSetDialog.open_new(op)` (the `New Clearance Set` command).

The dialog panel scrolls when its content is taller than the screen; `find()`
wheel-scrolls to reveal a label that is out of view when needed.

### ClearanceBrowser (`browser`)

| Object | Methods |
| --- | --- |
| `browser.rows()` / `interferences()` | list of `{"selected", "interfering", "type", "x", "y"}` |
| `browser.exclusions()` | list of `{"selected", "interfering", "x", "y"}` |
| `browser.select_row(i)` | click a row (highlights the left component) |
| `browser.toggle_row_check(i)` | click the row check box |
| `browser.expand_group(name)` | expand `Interferences` / `Exclusions` / ... |
| `browser.root_menu()`, `row_menu(i)`, `exclusion_menu(i)` | `ClearanceMenu`: `items`, `line(text)`, `choose(text)`, `close()` |
| `browser.perform_analysis()` | root > Perform Analysis (waits for Work in Progress) |
| `browser.edit_clearance_set()` | root > Edit Clearance Set -> `ClearanceSetDialog` |
| `browser.new_clearance_set()` / `copy_clearance_set()` / `delete_clearance_set()` | root > Clearance Set > New... / Copy... / Delete... |
| `browser.summary()` / `browser.report()` | root > Summary / Report -> `ClearanceInformation` (`text()`, `lines()`, `close()`) |
| `browser.save_report_to(path)` / `save_bookmark_to(path)` | root > Save Report... (Report File dialog, `*.txt`) / Save Clearance Bookmark... (Save Bookmark dialog) |
| `browser.study_clearance_violations()` | root > Study Clearance Violations... -> `StudyClearanceViolationsDialog` |
| `browser.redraw_studied_nodes()`, `reset_all_nodes()`, `store_component_visibility()`, `restore_component_visibility()` | root actions |
| `browser.batch()` | root > Batch... -> `BatchClearanceAnalysisDialog` |
| `browser.export_to_browser()` | root > Export to Browser (HTML report in the default browser) |
| `browser.export_to_spreadsheet()` | root > Export to Spreadsheet -> alert text ("Excel is not installed on this machine") |
| `browser.clear_results()` | root > Clear Results |
| `browser.study(i)`, `redraw(i)`, `reanalyze(i)`, `do_solid_check(i)`, `create_interference_geometry(i)`, `calculate_penetration_depth(i)`, `ignore(i)` | row context menu actions |
| `browser.set_status(i, "Resolved"/"Irrelevant"/"Pending"/"Undetermined")` (+ `set_resolved` ... shorthands) | row > Set ... |
| `browser.hide_left(i)`, `wireframe_left(i)`, `flip_shading(i)` | row display actions (enabled on the studied node) |
| `browser.exclusion_study(i)`, `exclusion_redraw(i)`, `exclusion_reanalyze(i)`, `exclusion_mark_up_to_date(i)`, `exclusion_delete(i)` | excluded-pair context menu |

### StudyClearanceViolationsDialog

`display_type` (`TrimChoice`; `display_types()` enumerates the popup),
`lower_limit` / `upper_limit` (`TrimValue`, mm), `lock_range` (`TrimCheck`),
`limits()` -> `(low, high)` parsed from `Clearance Zone Limits (low - high mm)`,
`alerts()` -> text of the transient `Alert Dialog` toast (e.g. `There are no
Clearance Zones set to study.`), `footer.ok()/cancel()`.

### BatchClearanceAnalysisDialog

`assembly_file`, `report_file`, `script_file` (`ClearanceText`; value lines sit
below their labels), `export_script_button` / `run_now_button`
(`TrimRowButton`), `settings` (`ClearanceFold`: `Send Mail When Complete`,
`Divide Assembly into Zones`), `values()`, `footer.ok()/cancel()`.

## Observed NX 2606 behaviour

* **Entry** — `Perform Analysis` (Ctrl+Space command search; also Analysis >
  Assembly Clearance > Perform Analysis). When the Clearance Browser is
  already open, running it only raises the browser; the Clearance Set dialog
  is reopened with root > **Edit Clearance Set** (or **New Clearance Set**),
  which `open_clearance_set()` does automatically.
* **Clearance Set** — docked at the right edge; 322 px wide growing to 386–420
  px depending on the visible groups (Collections = Two adds Collection Two;
  Interference Geometry adds its rows). Groups: Clearance Set Properties,
  Objects to Analyze, Exceptions, Clearance Zones, Settings; footer OK / Apply
  / Cancel. The dialog remembers its group expand states and its values
  between invocations.
* **Clearance Between** — `Bodies` / `Components`.
* **Collections** — `One` / `Two`; `Collection One` / `Collection Two` offer
  `All Objects`, `All Visible Objects`, `Selected Objects`, `All But Selected
  Objects`. Choosing `Two` adds the `Collection Two` row.
* **Exceptions** — default `Exclude Pairs Within Selected Subassemblies`
  checked; `Exclude Pairs Within Same Subassembly` unchecked (tooltip:
  "Pairs of objects belonging to the same first level subassembly under the
  displayed part are excluded from the analysis."); `Specify Pair To` =
  `Exclude` / `Include`; `Select Objects (n)`, `Text`, `Add New Pairs` (+
  disabled until Text is filled), `List`.
  Filling `Text` and pressing Enter opens NX **Class Selection** (Objects:
  Select Objects (0) / Select All / Invert Selection; Other Selection
  Methods: Select by Name = the typed text / Select Chain / Up One Level;
  Filters; OK / Cancel); cancelling Class Selection closes the whole
  Perform Analysis command.
* **Clearance Zones** — `Default Clearance Zone` numeric (mm); `Specify Zone`
  = `Between Pairs` / `Around Objects`; `Name`, `Distance` (mm), `Select
  Objects (n)`, `Add New Clearance Zone` (+ disabled until the zone is
  valid), `List`; info rows `Report Effective Zones Between Pairs` and
  `Report Zones Around Objects`.
* **Settings** — `Interference Geometry`: `Save Interference Geometry`
  (checkbox; enables `Layer` and `Interference Color`), `Calculate Using` =
  `Lightweight` / `Exact if Loaded` / `Exact`, `Calculate Penetration Depth
  (using lightweight geometry)`, `Perform Analysis on OK` (checked by
  default).
* **Clearance Browser** — floating 608x539 window with columns Selected
  Component / Interfering Component / Type. Root `Clearance Set: <name>`
  (`Version: n`), `Interferences` rows (`New (Hard)` / `Existing (Hard)` ...),
  `Exclusions`, `Collection One` [Collection Two], `Unit Subassemblies`,
  `Additional Pairs to Check`. Selecting a row highlights the left component
  orange; `Study Interference` isolates/zooms the pair and outlines the
  interference region in red.
* **Row context menu** — Study Interference, Redraw Selected Node, Reanalyze,
  Do Solid Check, Create Interference Geometry, Calculate Penetration Depth,
  Ignore, Hide Left, Wireframe Left, Flip Shading, Set Undetermined, Set
  Resolved, Set Irrelevant, Set Pending. `Ignore` moves the pair to
  `Exclusions` (expanded Exclusions lists the ignored pair without Type).
  Create Interference Geometry / Calculate Penetration Depth run
  `Performing clearance analysis.` (Work in Progress) and add a result body /
  penetration depth graphics (a `~<value>` callout) to the part.
  `Set Resolved` / `Set Irrelevant` / `Set Pending` / `Set Undetermined` only
  change the row icon (the Type column keeps `New/Existing (Hard/Soft)`);
  `Set Undetermined` is greyed until a status was set.  `Study Interference`
  isolates the pair (red interference outline) and enables Hide Left /
  Wireframe Left / Flip Shading.
* **Root context menu** — Perform Analysis, Edit Clearance Set, Clearance Set
  > New... / Copy... / Delete..., Summary, Report, Save Report..., Save
  Clearance Bookmark..., Study Clearance Violations..., Redraw Studied Nodes,
  Reset All Nodes, Store Component Visibility, Restore Component Visibility,
  Batch..., Export to Browser, Export to Spreadsheet, Clear Results. Summary
  and Report open an `Information` window (`Clearance Analysis Run` summary:
  Total Objects / Pairs / Checked / Excluded, Total Interferences, Hard /
  Soft / Touching / Containment, New ..., Run Time; Report adds the
  Object1/Object2/Type/Point1/Point2 table).
* **Excluded pair context menu** — Study, Redraw, Reanalyze, Mark Up-To-Date,
  Hide Left, Wireframe Left, Flip Shading, Delete.
* **Study Clearance Violations** — docked dialog (Display Type, Clearance
  Zone Limits, Lower Limit / Upper Limit mm sliders, Lock upper and Lower
  Limit Range, OK / Cancel). With no clearance zones defined it raises the
  Alert toast `There are no Clearance Zones set to study.`
* **Batch Clearance Analysis** — docked dialog: Specify Assembly Part File,
  Specify Output Report File (`report.log`), Specify Script File
  (`clranal.cmd`), Export Script File, Run Batch Analysis Now, Settings
  (`Send Mail When Complete`, `Divide Assembly into Zones`), OK / Cancel.
* **Export to Spreadsheet** — alert `Spreadsheet: Excel is not installed on
  this machine`.
* **Touching / Soft** — the default fixture (2x nx_ac_base, nx_ac_post,
  nx_ac_cap) gives 3 `New (Hard)` rows with clearance zone 0 mm; setting
  `Default Clearance Zone` = 60 mm and answering `Analyze Ignored Pair`
  (`Yes - Reanalyze`) adds a `New (Soft)` row for the two same-part base
  instances (distance < 60 mm).  Cancel/close of Clearance Set discards the
  results; when the root row is gone, re-run `Perform Analysis` (or `New
  Clearance Set`) instead of `Edit Clearance Set`.
* **Dropdowns** — clicking the value field opens the list (the combo right
  edge is not a fixed distance from the window edge because the dialog width
  changes with visible groups / scroll bar); `ClearanceChoice.set_mode`
  falls back to keyboard navigation (Home / Down / Enter) when OCR misses an
  owner-drawn list row.
