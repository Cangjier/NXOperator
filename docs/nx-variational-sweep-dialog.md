# Variational Sweep dialog objects (NX 2606)

`op.open_variational_sweep()` returns a `VariationalSweepDialog` for the NX 2606
**Variational Sweep** command. In NX 2606 the command is not on the Home
ribbon; open it through the real `Ctrl+Space` command search
(`Variational Sweep` -> Commands -> Variational Sweep). Everything below was
observed on the real UI at 1832x1026 with `NXOperator` (OCR + pointer/keyboard,
no NXOpen/journal).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_variational_sweep()

# 1) Section must be a sketch created with Sketch on Path.
#    Click Sketch Section (left icon of the Section row), pick the guide path,
#    confirm, draw a circle in the Sketch task, click Finish.
sk = dlg.sketch_section()          # SketchOnPathDialog ("Create Sketch", 322x476)
sk.pick_path(1330, 659)            # Select Path (1)
sk.ok()
# ... Circle: Diameter 12 at the sketch origin, then Finish ...
# -> dialog returns with Select Curve (1) selected and a live preview.

# 2) Limits
dlg.limits.start.set_mode("Arc Length")
dlg.limits.start.set_value(15)
dlg.limits.end.set_value(80)       # % Arc Length by default
dlg.limits.end.set_mode("Through Point")
dlg.limits.pick_through_point("End", 1376, 510)   # pick the guide end point

# 3) Settings
dlg.settings.expand()
dlg.settings.set_merge_faces(True)
dlg.settings.set_show_sketch_dimensions(True)
dlg.settings.set_fitting_method("User Specified")
dlg.settings.set_body_type("Sheet")
dlg.settings.set_distance_tolerance(0.01)
dlg.settings.set_angle_tolerance(0.5)

# 4) Secondary Sections
dlg.secondary.expand()
dlg.secondary.add_new_set(1300, 770)      # Add New Set then pick a guide position
dlg.secondary.set_position_method("Arc Length")
dlg.secondary.set_position_value(45)

# 5) Review Sections (enters a read-only review mode)
dlg.review.expand()
dlg.review.set_enabled(True)
dlg.review.set_increment_method("% Arc Length")
dlg.review.set_increment_value(5)
dlg.review.step_forward()

# 6) Preview / Show Result / commit
dlg.show_result()                  # button becomes Undo Result; dialog greys out
dlg.undo_result()
dlg.ok()                           # commit; dialog closes; body becomes visible
```

## Observed control surface

Dialog: title `Variational Sweep`, floating 322 px wide at the right edge,
default height 487 px. The height grows when groups expand (up to 965 px with
Review Sections expanded and checked). Because the dialog floats over the
viewport, collapse the extra groups again to see the whole preview.

| Group | Controls |
| --- | --- |
| **Section** | `Select Curve (n)` (only curves of a Sketch on Path are accepted; a plain sketch circle is ignored), row-left icon = **Sketch Section**, row-right icon = selection-rule button. Viewport HUD selection rule: `Single Curve`, `Connected Curves`, `Tangent Curves`, `Feature Curves` (default), `Region Boundary Curves`, `Curves in Group`, `Infer Curves`. |
| **Create Sketch (on path)** | `Path` -> `Select Path (n)`; `Plane Location` -> `Location` combo `% Arc Length` + numeric value (defaults to the picked point's percentage, e.g. 27.45907738); `Plane Orientation` -> `Orientation` `Normal to Path`, `Reverse Plane Normal` checkbox; `Sketch Orientation` -> `Method` `Automatic`, `Select Horizontal Reference (0)`, `Reverse Direction` checkbox; `OK` / `Cancel`. After `OK` the Sketch task opens (fully defined sketch); drawing a `Diameter 12` circle at its origin and clicking `Finish` returns to Variational Sweep with the section auto-selected. |
| **Limits** | For `Start` and `End`: mode combo `% Arc Length` (default), `Arc Length` (mm), `Through Point` (replaces the value field with a required `Specify Point` row; pick the guide curve/end point). Defaults 0 / 100. `End = 130` (%) extends the guide path smoothly beyond its end. A HUD shows `% Start Limit` / `% End Limit` while a value is edited. |
| **Secondary Sections** | `Add New Set` (+ button) then a pick on the guide path. `Position Method`: `% Arc Length`, `Arc Length`, `Through Point`; numeric position value. `List`: `Start Section p25=0`, `End Section p30=100`, `Section1 p35=<position>` (observed p35=63.72953869 for the picked point; after switching to Arc Length and typing 45 the entry showed `p35=45`). X button clears the list. With no driving dimension in the sketch an Alerts panel says `There is no driving dimension present in the sketch. Secondary section dimensions cannot be edited.` |
| **Boolean** | `None` (default), `Unite`, `Subtract`, `Intersect`, `Sew`. |
| **Review Sections** | Checkbox `Review Sections at Path Increments` (off). When checked: `Path Increment Method` (`% Arc Length` / `Arc Length` / `Show Shortcuts`), `% Path Increment` (default 5), five playback buttons, `Play Mode` (play once / loop / bounce), `Step` value + slider. Dialog fields grey out; OK/Apply disabled, Cancel enabled. Alerts panel: `Secondary Sections will not participate in Review Sections`. Pressing Escape raises the `Sketch` prompt `Canceling this command will cause the sketch to be deleted. Do you want to save the sketch?` (Yes / No). Step advanced from 0 to 1 with the forward button. |
| **Settings** | `Merge Faces if Possible` (off), `Show Sketch Dimensions` (off), `Re-Project Curves to Each Fitting Section` (off), `Fitting Section Method` (`Automatic` / `User Specified`; User Specified adds `Number of Fitting Sections` = 7), `Body Type` (`Solid` / `Sheet`), `Distance Tolerance` (0.010 mm), `Angle Tolerance` (0.500 deg). |
| **Preview / Show Result** | `Preview` checkbox (default on); `Show Result` becomes `Undo Result` after clicking, dialog fields grey out and a `Variational Sweep ...` feature appears in the Part Navigator. `Undo Result` restores the editable state. |
| **Footer** | `OK` commits and closes; `Apply` commits and keeps the dialog; `Cancel` closes without creating. Ctrl+Z removes the committed feature (the owned Sketch on Path is removed with it). |
| **Title bar** | Gear menu: `Variational Sweep (Less)`, `Variational Sweep (More)`, `Hide Collapsed Groups` / `Show Collapsed Groups` (shown once a group is collapsed), `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`; plus Help `?` and Close `X`. The Less style hides Secondary Sections / Review Sections / Settings (dialog shrinks to Section, Limits, Boolean, Preview). `Reset` returns the dialog to the default layout and restores the `% Arc Length` limit mode; with Start = 12 (entered as %) the numeric value stayed 12 after Reset. |

## Notes and limits

* `SketchOnPathDialog` exposes `path` (Select Path picker), `location_mode()`,
  `location_value()`, `set_location(value)`, `orientation()`, `method()`,
  `toggle_reverse_plane_normal()`, `toggle_reverse_direction()`,
  `horizontal_reference` (Select Horizontal Reference picker), `ok()`,
  `cancel()`. The on-path `Location` combo and Orientation menu options other
  than the default `Normal to Path` were not toggled in the recorded run.
* `VariationalSweepReview` wraps the enable checkbox, increment method/value
  and the verified forward-step button (`step_forward()`, calibrated at
  header + 113 px and dialog left + 161 px on 1832x1026). The remaining playback
  buttons are part of the same control strip.
* No separate alert window was produced by invalid Start/End values with no
  section selected (Start 80 / End 20 stayed in the fields). Validation
  behaviour with a selected section was not observed.
* `Reset` does not zero an entered limit value in the recorded run (Start 12
  stayed 12 after Reset, mode returned to `% Arc Length`).
* Show Result creates the feature (Part Navigator) while the dialog is open;
  the committed body is visible after OK. Collapsing the extra groups makes the
  preview/solid clearly visible below the 322 px dialog.
* Offline tests: `python -m unittest tests.test_variational_sweep` (15 tests).
