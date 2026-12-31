# NX Motion application and Motion Joint Wizard objects

NX 2606's **Motion** application (`Designcenter Motion`) builds a motion simulation (`.sim`) from the active assembly. When the assembly already has assembly constraints and the environment option **Start Joint Wizard upon New Simulation** is on, NX maps the master constraints onto motion joints in the **Motion Joint Wizard** and asks whether an ungrounded motion body should be attached to ground with a fixed joint.

This module wraps the real UI (OCR + pointer/keyboard, no NXOpen / journal / SDK). It was validated against NX 2606 on a 1832×1026 screen with the fixture `nx_ac_manual_result.prt` (components `nx_ac_base` ×2, `nx_ac_post`, `nx_ac_cap`; one Distance 40.000 mm constraint).

## Quick start

```python
from nxoperator import NXOperator
from nxoperator.motion import (
    MotionEnvironmentDialog, MotionGroundingPrompt, MotionJointWizardDialog,
)

op = NXOperator("Designcenter")
op.open_motion()                                # Ctrl+Space -> Motion -> Commands/Motion
dlg = op.open_motion_new_simulation()           # Home > Solution > New Simulation
dlg.set_name("constrained_motion.sim")
dlg.ok()
env = MotionEnvironmentDialog.wait(op)          # Environment dialog
env.set_solver_option("Designcenter Motion")    # Simcenter 3D Motion (default) / Designcenter Motion
env.set_component_based(True)                   # Component-based Simulation checkbox
env.set_start_joint_wizard(True)                # Start Joint Wizard upon New Simulation checkbox
env.ok()
wiz = MotionJointWizardDialog.wait(op)          # moves the wizard from the screen edge into view
print(wiz.rows())                               # ['NX_AC_POST->NX_AC_BASE |MAPP001 (Planar)']
wiz.select_row(0)
wiz.toggle_active_status()                      # row becomes ... <inactive>
wiz.set_row_active(0, True)                     # select again, toggle back to active
wiz.ok()
prompt = MotionGroundingPrompt.wait(op)
print(prompt.motion_body())                     # 'NX_AC_POST'
prompt.yes()                                    # adds a fixed joint; prompt.no() leaves it ungrounded
```

## Observed NX 2606 surface

### Motion application

* Entry: Ctrl+Space command search `Motion` → **Commands** → `Motion`. Searching `Motion Simulation`, `运动`, `运动仿真`, `Joint Wizard` or `Joints from Assembly Constraints` returns nothing in NX 2606. `Animation Designer` is a different command.
* Window title `Designcenter Motion`; the switch takes several seconds and the Ribbon renders slightly after the title changes.
* Home tab groups: Solution (New Simulation, Solve, to Initial Conditions, Solution), Mechanism (Motion Body, Joint, Compound Joint, Driver, Marker, Profile, MDF Only Elements), Coupler, Connector, Contact, Load, Submechanism, Control, Vehicle.
* Other tabs: Analysis (Interference, Animation, Trace, Solve, Animation List, Solver Performance, External Model Load, …), Results (Real Time, Export to Movie, Identify Results, Results Manipulation, Return to Model, Animation Player, …), Geometry, View, Display, Tools, General.
* Once a simulation exists/activated, the Solution group may collapse to three small dropdown icons (Solution / Solve / to Initial Conditions) and the big New Simulation button is no longer visible. Start another simulation from the Motion Navigator **assembly** node context menu: `Open in Window`, `New Simulation...`, `Remove...`.
* Simulation node context menu: `Open SIM Folder...`, `MDF Only Elements...`, `Load Parts`, `Export Mechanism...`, `Import Mechanism...`, `Add Submechanism...`, `Sort By Default Order`, `List Connections`, `List External Files`, `Sync Afu Functions`.

### New Simulation dialog (913×775)

| Control | Observed |
|---|---|
| Templates list | one row `Simcenter 3D Motion` — Type `Motion Sim`, Units `Millimeters`, Relationship `Reference Existing`, Owner `none` |
| Preview / Properties | `Name: Simcenter 3D Motion`, `Type: Motion Sim`, `Units: Millimeters`, `Last Modified: none`, `Description: Creates a blank part` |
| New File Name / Name | `<assembly>_motion<n>.sim`, editable (e.g. `nx_ac_manual_result_motion1.sim` → `constrained_motion.sim`) |
| New File Name / Folder | defaults to the assembly directory, folder browse button |
| Part to Reference / Name | the assembly name (read-only greyed), browse button |
| Footer | OK creates the simulation; Cancel closes without creating |

### Environment dialog (322×279)

| Control | Observed |
|---|---|
| Solver Option | default `Simcenter 3D Motion`; dropdown items `Simcenter 3D Motion`, `Designcenter Motion` |
| Component Options > Component-based Simulation | checkbox, default unchecked |
| Joint Wizard > Start Joint Wizard upon New Simulation | checkbox, default checked |
| Footer | OK continues; Cancel closes |

`MotionEnvironmentDialog` caches the observed defaults (`component_based=False`, `start_joint_wizard=True`) on first use, so `set_*` only clicks when the requested state differs. Use the `toggle_*` methods to flip blindly.

### Motion Joint Wizard (805×295)

* Opens partly off-screen at the right edge (x=1230 on a 1832 px screen); `wait()`/`ensure_on_screen()` moves it to (500,120) with `SetWindowPos`.
* Header `Mating Conditions/Constraints mapped to Motion Joints`; rows `COMP_A->COMP_B |MAPP001 (<JointType>)`. The Distance 40 mm fixture maps to one row `NX_AC_POST->NX_AC_BASE |MAPP001 (Planar)`.
* Clicking a row selects it; `Toggle Active Status` then flips it: the row gets `<inactive>` appended, and toggling again (after re-selecting the row — NX deselects it) restores active. `group_wizard_rows(lines)` groups split OCR lines into `(y_center, text)` rows.
* `OK` runs `Master to Simulation Mating Conditions/Constraints Conversion`; `Cancel` creates the simulation but no Motion Bodies / Joints. Deactivating the only constraint and pressing OK behaves the same (no prompt).

### Grounding prompt

Window title `Master to Simulation Mating Conditions/Constraints Conversion`; message:

> Currently no motion body is grounded in the mechanism. Do you want to ground the Motion Body **NX_AC_POST** by attaching a fixed joint to it?  `Yes` / `No`

* **Yes** → after the conversion finishes (a few seconds), Motion Navigator shows `Custom Groups`, `Motion Bodies` (`NX_AC_BASE`, `NX_AC_POST`) and `Joints` (`J001`, `J002`); the extra J001 is the fixed joint added for grounding, J002 is the mapped Planar joint.
* **No** → no fixed joint is added; `Joints` has only `J001` (the mapped Planar joint); no further prompt.
* The Navigator may lag a few seconds behind the prompt closing; poll until `Motion Bodies` appears.

### Motion Body dialog (322×465, floating)

Opened by double-clicking a Motion Body row in the Motion Navigator (or Insert > Motion Body...).

* `Motion Body Objects` → `Select Object (1)`
* collapsible groups `Primitive Geometry`, `Mass and Inertia`, `Initial Translation Velocity`, `Initial Rotation Velocity`, `Settings`
* `Mass Properties Option` (default `Automatic`), `Name` (e.g. `NX_AC_POST`)
* checkbox `Fix the Motion Body without Joint` (default unchecked)
* footer OK / Cancel

### Saving

Ctrl+S on a simulation tab writes `<name>.sim` into the Folder chosen in New Simulation (same directory as the assembly). `.sim` files can be reopened by double-clicking them in the folder or via File > Open.

## API

| Object / function | Purpose |
|---|---|
| `MOTION_APP_TITLE`, `MOTION_NEW_SIMULATION_TITLE`, `MOTION_ENVIRONMENT_TITLE`, `MOTION_JOINT_WIZARD_TITLE`, `MOTION_GROUNDING_TITLE`, `MOTION_BODY_TITLE` | window titles |
| `MOTION_SOLVER_OPTIONS` | `("Simcenter 3D Motion", "Designcenter Motion")` |
| `MOTION_TEMPLATE`, `MOTION_CONSTRAINT_COLUMNS` | New Simulation template name / wizard header |
| `group_wizard_rows(lines)` | group OCR lines of the wizard list into `(y, text)` rows |
| `parse_grounding_body(text)` | extract the motion-body name from the grounding prompt text |
| `is_motion()` | active NX window is `Designcenter Motion` |
| `open_motion(op, timeout=40)` | switch via Ctrl+Space `Motion` and wait for the Ribbon; returns bool |
| `MotionNewSimulationDialog.open(op)` | returns the dialog, clicking Home > New Simulation if needed; fields `template()`, `name()`, `set_name()`, `folder()`, `set_folder()`, `part_to_reference()`, `text()`, `ok()`, `cancel()`, `capture()` |
| `MotionEnvironmentDialog.wait(op)` | `solver_option()`, `set_solver_option()`, `component_based()`, `set_component_based()`, `toggle_component_based()`, `start_joint_wizard()`, `set_start_joint_wizard()`, `toggle_start_joint_wizard()`, `ok()`, `cancel()`, `capture()` |
| `MotionJointWizardDialog.wait(op)` | `ensure_on_screen()`, `rows()`, `select_row(index)`, `row_state(index)` (`active`/`inactive`), `toggle_active_status(index=None)`, `set_row_active(index, active)`, `ok()`, `cancel()`, `capture()` |
| `MotionGroundingPrompt.wait(op)` | `text()`, `motion_body()`, `yes()`, `no()`, `capture()` |
| `MotionBodyDialog.open(op)` | `selection_count()`, `mass_properties_option()`, `name()`, `fix_without_joint()`, `set_fix_without_joint()`, `ok()`, `cancel()`, `capture()` |

`NXOperator` convenience methods mirror them: `op.open_motion()`, `op.open_motion_new_simulation()`, `op.open_motion_environment()`, `op.open_motion_joint_wizard()`, `op.open_motion_grounding_prompt()`, `op.open_motion_body_dialog()`.

## Limits

* `MotionNewSimulationDialog.open()` clicks the big Home > New Simulation button. When an active simulation has collapsed the Solution group, start the dialog from the Motion Navigator assembly context menu yourself and construct `MotionNewSimulationDialog(op)` directly.
* Only the constraint→joint conversion flow is wrapped. Manual creation of Motion Body / Joint / Driver and running a solution are outside this module (not part of the captured requirement).
* The fixture exercises one Distance constraint (→ Planar joint); other assembly-constraint → joint-type mappings were not sampled.
* The environment checkbox state is tracked from the observed defaults; if NX is configured with different defaults, use `toggle_*` or adjust the initial attributes.

## Tests

`python -m unittest tests.test_motion` — 12 offline tests cover constants, exports, wizard row grouping (split rows, `<inactive>`), grounding-body parsing and button clicks, and the dialog wrappers with fake OCR lines/ops.

Live smoke (`wrapper_smoke.py` in the work-3 manual evidence) ran the wrapper against NX 2606: 19/21 assertions passed; the two Navigator assertions failed only because the automatic "expand Joints" click was disturbed by a tooltip, and were confirmed afterwards by reopening the Motion Navigator (`wrapper_smoke2` simulation: Motion Bodies NX_AC_BASE/NX_AC_POST, Joints J001/J002). See the `evidence-motion-simulation-work3-20261231` release.
