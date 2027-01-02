# NX 2606 CAM — Create Operation dialog object

`nxoperator.create_operation` wraps the NX 2606 **Manufacturing → Home → Insert →
Create Operation** command. Everything is driven through the visible UI
(OCR + real pointer/keyboard input); no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")             # Manufacturing app, CAM part open
dlg = op.open_create_operation()            # opens the dialog if needed

print(dlg.type.value())                     # "mill_planar"
print(dlg.type.options())                   # 16 types + "Browse ..."
print(dlg.subtype.available()[:3])          # ["Face Mill Midpass", ...]
dlg.type.select("hole_making", settle=3.0)  # waits for Work in Progress
dlg.subtype.select("Drilling")              # or "DRILLING" (System Name)
dlg.program.select("PROGRAM")
dlg.tool.select("MILL (Milling Tool-5 Parameters)")
dlg.geometry.select("WORKPIECE_1")
dlg.method.select("MILL_ROUGH")
dlg.name.system.set("QA_OP_10")
dlg.name.user_defined.set("QA Operation 10")
follow = dlg.ok(timeout=90.0)               # operation dialog, about 14 s
print(follow.title)                         # "Drilling - [DRILLING_1]"
follow.ok()                                 # commit, or follow.cancel()
```

## Observed layout (1832x1026 desktop, English UI)

| Item | Value |
|---|---|
| Window title | `Create Operation` at x=1230, y=0 |
| Size | 386x644 for `mill_planar`; 386x702 for `mill_contour` (4 icon rows); 386x586 for `centerline`/`fixed_axis_deposition`; 386x528 for `generic_motion`/`robot`/`probing`/`mill_rotary` width 322 for `generic_motion`, `robot`, `cam_test_new` |
| Subtype grid | up to 4 rows x 6 columns; icon centres ≈ (1286 + 55·col, 154 + 56·row) at 386 width; narrow-dialog types are centred (`robot` at col 2, `cam_test_new` at cols 1-3) |
| Type dropdown | 16 types (`mill_planar`, `hole_making`, `mill_contour`, `mill_rotary`, `mill_multi-axis`, `mill_multi_blade`, `generic_motion`, `turning`, `centerline`, `multi_axis_deposition`, `fixed_axis_deposition`, `probing`, `inspection`, `robot`, `cam_test_new`, `cam_legacy`) plus `Browse ...` |
| Location dropdowns | Program: `NC_PROGRAM`, `NONE`, `PROGRAM`; Tool: `NONE`, existing tools (`MILL (Milling Tool-5 Parameters)`), `Browse...`; Geometry: `MCS_LOCAL`, `MCS_LOCAL_1`, `MCS_MAIN`, `NONE`, `WORKPIECE`, `WORKPIECE_1` (fixture); Method: `METHOD`, `MILL_FINISH`, `MILL_METHOD`, `MILL_ROUGH`, `MILL_SEMI_FINISH`, `NONE` |
| Buttons | `OK`, `Apply`, `Cancel` (max y at the bottom) |

The subtype tooltip (hover ~1.4 s) is a large panel with the subtype name and a
description. `CreateOperationSubtype.available()` returns the 183 names
observed by hovering every icon in NX 2606; `CREATE_OPERATION_SUBTYPE_IDS` maps
them to the System Name NX writes.

### Subtype counts per Type (NX 2606, 183 total)

| Type | Count | Type | Count |
|---|---:|---|---:|
| `mill_planar` | 17 | `centerline` | 8 |
| `hole_making` | 18 | `multi_axis_deposition` | 18 |
| `mill_contour` | 21 | `fixed_axis_deposition` | 9 |
| `mill_rotary` | 6 | `probing` | 6 |
| `mill_multi-axis` | 13 | `inspection` | 22 |
| `mill_multi_blade` | 15 | `robot` | 1 |
| `generic_motion` | 4 | `cam_test_new` | 3 |
| `turning` | 15 | `cam_legacy` | 7 |

## CreateOperationDialog

| Member | Description |
|---|---|
| `type.value()` | current Type text |
| `type.options()` | the fixed 16 types + `Browse ...` list |
| `type.select(name, settle=2.5)` | picks a Type; polls through the *Work in Progress* box and refreshes the window rect (height changes). Falls back to the fixed row positions for `cam_test_new`/`cam_legacy` if OCR misses them |
| `type.browse()` | clicks `Browse ...`; the Create Operation dialog closes and the *Template part* file picker (`*.prt`, Work Part Location, OK / Cancel) appears after a few seconds; returns the picker window or None |
| `subtype.available()` / `icon_names()` | subtype display names for the current Type |
| `subtype.select(name)` | clicks the icon by tooltip display name or System Name; `type_name=` overrides the current Type; `select_index(i)` uses the index |
| `program` / `tool` / `geometry` / `method` (`location.*`) | `CreateOperationChoice`: `value()`, `options_()` (opens, reads and closes), `select(name)`; `tool.browse()` chooses `Browse...` and returns the *Tool Selection* window |
| `name.system` (`system_name`), `name.user_defined` (`user_defined_name`) | editable `CreateOperationField`: `value()`, `set(text)` using Home → Shift+End → Delete then typing (Ctrl+A does not select the NX field text), commits with Tab |
| `footer.ok()` / `footer.apply()` / `footer.cancel()` | press the footer buttons |
| `dlg.ok(timeout=60)` / `dlg.apply(timeout=60)` | press OK / Apply; both create the operation (≈14 s) and return a `CreateOperationFollowUp` for the follow-up operation dialog `<Subtype> - [<System Name>]` |
| `dlg.cancel()` / `dlg.close()` | press Cancel (closes without creating) |
| `values()` | dict: type, program, tool, geometry, method, system_name, user_defined_name |
| `CreateOperationFollowUp` | `title`, `ok(settle)`, `cancel(settle)`, `button(label)` |

### Observed behaviours (NX 2606)

- Changing Type replaces the subtype grid, resets Job Name to the new type's
  first subtype and can change the dialog height.
- Choosing a subtype writes its default System Name and User-defined Name; e.g.
  `mill_planar` first subtype gives `FACE_MILL_MIDPASS_1` / `Face Mill Midpass`,
  `hole_making` first subtype gives `SPOT_DRILLING` / `Spot Drilling`.
- Duplicate System Names are accepted: pressing OK with the default
  `FACE_MILL_MIDPASS_1` created a second operation with the same name. The
  User-defined default auto-numbers (`Face Mill Midpass 2`, ...).
- Both OK and Apply create the operation and open its own operation dialog
  about 14 s later. Pressing Cancel in that follow-up dialog rolls the new
  operation back (observed in the QA fixture); pressing its OK commits it.
- Clearing the System Name is not retained: NX restores it when the dialog
  closes.
- Type `Browse ...` and Tool `Browse...` both close the Create Operation dialog
  and open their picker; pressing Cancel in the picker returns to the main CAM
  window without reopening Create Operation.
