# NX 2606 CAM Tool Path Report dialog objects

`nxoperator.tool_path_report` wraps the NX 2606 **Manufacturing → Home →
Display → Tool Path Report** command (dialog title `Tool Path Report`) as plain
Python objects. It drives only the visible UI (Win32 window discovery, screen
capture, Windows OCR, real pointer / keyboard), never an NX SDK.

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
report = op.open_tool_path_report(row=(160, 335))   # optional operation-row click

report.records.expand("PROGRAM")        # + button (or double-click when no '+')
report.records.expand("Level-1")        # +Level-1 -> GOTO / CIRCLE rows
print(report.records.texts())           # visible names / CL texts
print(report.records.rows())            # [ToolPathReportRecord(index='7', cl='GOTO/...'), ...]

report.records.select_record("12")      # click the row whose Index is 12
print(report.status())                  # {'Feed Rate': 250.0, 'XM': 29.78, ...}

# Select Path Segment: arm the viewport pick, click a point, read the status bar
report.selection.arm()                  # click the row's icon button
report.selection.pick(660, 397)         # viewport screen coordinates (caller supplied)
print(report.selection.pick_and_status(660, 397))   # arm + pick + wait for readout
report.selection.disarm()               # click the button again to leave the mode

print(report.selection_shift.up())      # ▲ previous point -> new status dict
print(report.selection_shift.down())    # ▼ next point -> new status dict

report.settings.display.value()         # 'Operation' | 'Folder' | 'Selected Only'
report.settings.display.set("Selected Only")
report.settings.non_motion_events.set(True)   # adds Start / NON-CUT MOVES rows

ok = report.report_view.show_findings() # waits (up to 10 s) for the Tool Sweep group -> True
print(report.tool_sweep.items())        # [] until expanded
report.tool_sweep.expand()              # polls until Create Tool Sweep / ... appear
print(report.tool_sweep.items())        # ['Create Tool Sweep', 'Intersect with Part', ...]
report.report_view.reset()              # re-group by Levels/Pages, waits for PROGRAM to reappear;
                                        # Tool Sweep group is briefly still shown during the rebuild,
                                        # then disappears once the rebuild completes (findings cleared)

print(report.gear.open_menu())          # Dialog Options, Save Favorite, ...
report.gear.close_menu()
report.ok()                             # accepts and closes; report.cancel() also closes
```

Without `row`, select an operation with a generated tool path first. The opener
switches the ribbon to the **Home** tab when the Tool Path Report caption is not
visible, waits through any `Work in Progress` regeneration and then clicks the
Tool Path Report icon (the caption itself is not reliably clickable). Repeated
calls return the already-open dialog.

`Select Path Segment` is a viewport picking mode wrapped as
`report.selection` (`ToolPathReportPathSelection`): `arm()` clicks the icon
button at the right end of the highlighted row, `pick(x, y)` clicks the caller
supplied viewport screen point (for example a cyan cutting segment or a yellow
rapid segment; the point need not be a CL endpoint), `pick_and_status(x, y)`
does both and waits for the status readout, and `disarm()` clicks the button
again to leave the mode.  The status bar readout
(`Feed Rate= ..., XM= ..., YM= ..., ZM= ..., i= ..., j= ..., k= ...`) is
available as `report.status_text()` / `report.status()` / `report.wait_status()`.

`selection_shift.up()/down()` return the **new** status readout: NX briefly
blanks the readout and updates it asynchronously, so the methods poll until the
dict changes from the pre-click value (default 8 s).  The ▲/▼ move the current
path selection (viewport marker/tool and readout change) while the record row
highlight may stay on the row that was clicked.

## Observed dialog layout (NX 2606, 1832×1026)

The dialog docks at the right (x=1230, width 322; default height 694). From top
to bottom:

| Group | Controls |
|---|---|
| **Report View** | `Show Findings` (icon at right; groups and colors the tree by findings and reveals *Tool Sweep*), `Reset Report` (tooltip: "Group by Levels/Pages and remove all filters.") |
| **Tool Path Records** | two-column tree table `Name / Index` / `CL` with scroll bars. Collapsed rows show a `+`; clicking it expands the node. CL cells are truncated with an ellipsis unless the row is selected (the selected row shows the full CL text). |
| **Select Path Segment** | highlighted toggle row: arm it, then pick a segment in the viewport (white point / tool marker follows; status bar readout). |
| **Selection Shift** | `Selection Shift` caption plus `▲` / `▼` buttons that shift the selection to the previous / next CL record along the path (enabled once a record or viewport segment is selected). |
| **Tool Sweep** | only in the findings view: `Create Tool Sweep`, `Intersect with Part`, `Sweep Tool and Holder`. With a clean tool path (no findings) the controls are greyed out. |
| **Settings** | `Non-motion Events` checkbox (adds the `Start` node and non-motion records), `Display` drop-down: `Operation` (whole operation tool path), `Folder` (folder tool path), `Selected Only` (only the selected record / segment). |
| footer | `OK` (accepts and closes), `Cancel` (closes). |

### Tree structure observed on the FACE_MILL_MIDPASS fixture

- `PROGRAM` → `FACE_MILL_MIDPASS` (shown truncated as `FACE_MI...`) →
  - `Start` (only when *Non-motion Events* is checked): `0 OPERATION_NAME_M...`,
    `1 MSYS_MARKER`, `2 START_OF_PATH`
  - `Level-1`: `3 LEVEL NUMBER: 1, OP...`, `4 REGION START`,
    `5 Cutting Pass Start`, `6 NON-CUT MOVES START`, `7/8/9 GOTO/...`,
    `10 CIRCLE/CX-15.910,CY...`, `11 NON-CUT MOVES END`, `12 GOTO/X29.780,...`,
    `13 CIRCLE/CX30.311,CY...`, `14 GOTO/X69.689,...`, `15 CIRCLE/...`,
    `16 GOTO/X100.000,...`, `17 ...`

### Title bar, gear menu, Help

- Gear icon: `Dialog Options`, `Save Favorite` (greyed when nothing to save),
  `Save Favorite As...`, `Collapse Dialog`, `Help`.
- `?` (Help): opens the official NX documentation page in the default browser
  (observed URL: `docs.sw.siemens.com/en-US/doc/295646557/PL202510242323638784.mfggeneral/xid1662011`).
- `X`: closes the dialog like Cancel.

### Behaviours verified on the fixture

- **Show Findings** filters / colours the tree by findings. On the clean
  fixture (`Part Stock = 0`, `Avoidance Type = Degouge`, Check Tool Path found no
  gouge / collision) the findings view lists only `PROGRAM` → operation, no
  finding rows, and the Tool Sweep controls stay disabled. The Tool Sweep group
  appears about 2–4 s after the click. `show_findings()` polls for it and
  returns True when present.
- **Reset Report** clears the filters, re-groups the tree by Levels/Pages and
  repopulates it asynchronously (the tree is briefly empty, then
  `PROGRAM → operation → Start / Level-1` reappear). The Tool Sweep group is
  briefly still shown during the rebuild (its controls greyed out), then
  disappears once the rebuild completes and the findings filter is cleared
  (asserted in the smoke: "Tool Sweep group is gone after the rebuild").
  `reset()` waits until `PROGRAM` is back and returns True.
- **Check Tool Path** (Home → Operations → Check Tool Path) opens the *Tool Path
  Report* in the findings view automatically after OK; its own dialog is
  `Gouge and Collision Checking` (Gouge Check, Collision Check against Part,
  Collision Check against IPW; Gouge Settings: Gouge Check Stock
  Automatic/User Defined + value, Stop when Limit Reached, Maximum Limit). It
  needs the operation's `WORKPIECE` to have `Part` / `Blank` defined (Workpiece
  dialog: click the *Specify Part* / *Specify Blank* icon, pick the solid in the
  viewport, then OK the *Part Geometry* / *Blank Geometry* dialogs).
- **Selection Shift** ▲/▼ work after a record row is selected or after a
  viewport segment is picked with *Select Path Segment*; the status bar readout
  (`Feed Rate`, `XM`, `YM`, `ZM`, `i`, `j`, `k`) follows the selection.
- Right-clicking a tree node / record row selects the row but shows no context
  menu.
- A fresh Tool Path Report session keeps dialog memory for Non-motion Events and
  Display between opens; read the current state with `is_checked()` /
  `display.value()` instead of assuming defaults.

## API overview

```text
ToolPathReportDialog
├── report_view.show_findings(timeout=10) -> bool / reset(timeout=10) -> bool
├── records.texts() / rows() / record(index) / expand(text) / collapse(text)
│             select(text) / select_record(index) / scroll(notches)
├── selection.arm() / pick(x, y) / pick_and_status(x, y) / disarm()
├── selection_shift.up() / down() -> new status dict (polled)
├── settings.non_motion_events.is_checked() / click() / set(bool)
│             display.value() / open() / set("Operation"|"Folder"|"Selected Only")
├── tool_sweep.is_present() / is_expanded() / items() / expand(timeout=6) / collapse()
├── gear.open_menu(retries=2) / items() / click_item(label) / close_menu() / help() / close()
├── status_text() / status() / wait_status(timeout, changed_from=None)
└── ok() / cancel() / close() / is_open()
```

`ToolPathReportRecord` is a dataclass with `index` (Name/Index column), `cl`
(CL text) and the OCR row position `x`, `y`.

## Offline tests

`tests/test_tool_path_report.py` (21 tests) covers exports / operator method,
dialog line filtering, tree expansion (plus button and double-click), record
parsing, record selection, Selection Shift coordinates and the polled status
return, Select Path Segment arm / pick / pick_and_status / disarm, Display
drop-down value / option click, the Non-motion Events pixel probe and verified
retry toggling, Show Findings / Reset clicks and waiting for the rebuilt tree,
Tool Sweep detection / expansion, gear menu items, OK / Cancel coordinates and
the status bar parser.
