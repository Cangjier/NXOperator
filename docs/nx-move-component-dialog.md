# NX 2606 Move Component dialog — NXOperator objects

`nxoperator.move_component` wraps the NX 2606 **Assemblies > Position > Move Component**
command (also reachable from the `Ctrl+Space` command search, row `Commands > Move Component`).
It is a top-level dialog titled **Move Component** (322 px wide; 339 px tall by default,
growing to 668 px when Copy and Settings are expanded). This is *not* the synchronous
modeling **Move Object** command (`nxoperator.move_object`); the two share the Motion
dropdown and the vector / point / CSYS row widgets.

```python
from nxoperator import NXOperator

op = NXOperator()
dlg = op.open_move_component()          # or MoveComponentDialog.open(op)
dlg.component.select_at(1280, 760)      # Select Component (n) — picks accumulate
dlg.transform.set_motion("Distance")
dlg.transform.vector_row("Specify Vector")   # .vector_dialog() -> standard Vector window
dlg.transform.distance().set(40)        # applies at once, then the field resets to 0
dlg.footer.ok()                         # closes with the move committed
```

## Objects

| Object | What it wraps |
| --- | --- |
| `dlg.component` (`MoveComponentSelection`) | `Select Component (n)` picker of **Component to Move**: `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()`; the dialog also exposes `select_component(x, y)` / `clear_components()`. |
| `dlg.transform` (`MoveComponentTransform`) | The **Transform** group. |
| `dlg.transform.motion` (`MoveObjectChoice`) | `Motion` dropdown. `mode()` / `set_mode(name)` / `open_menu()`; the ten values are `MOVE_COMPONENT_MOTIONS` and the menu ends with `Show Shortcuts` / `Hide Shortcuts`. |
| `dlg.transform.orientation` (`MoveComponentOrientation`) | The Dynamic `Specify Orientation` row. `required()` (red asterisk), `point()`, `place()` (clicks the orientation icon and waits for the manipulator). |
| `dlg.transform.handles_only` (`MoveObjectCheck`) | `Move Handles Only` check box. |
| `dlg.transform.reference` (`MoveObjectChoice`) | Delta XYZ `Reference` dropdown: `WCS - Displayed Part` (default) / `Absolute - Displayed Part`. |
| `dlg.transform.reverse_direction` | `Reverse Direction` row button (shown once a vector is set in Distance). |
| `dlg.transform.row(label)` / `vector_row()` / `point_row()` / `csys_row()` | Dynamic row objects (`MoveObjectRow`): `line()`, `exists()`, `activate()`, `vector_dialog()`, `point_dialog()`, `csys_dialog()`, `reverse()`. The `...` button of the row opens the standard Vector / Point / CSYS window. |
| `dlg.transform.value(label)` / `.distance()` / `.angle()` / `.delta(axis)` (`MoveComponentValue`) | Numeric fields: `value()`, `set(number)`. `Distance`, `Angle`, `XC`, `YC`, `ZC` are step values (mm / deg): committing with Tab/Enter moves immediately and the field resets to 0 for the next step. |
| `dlg.transform.constraints` (`MoveComponentConstraints`) | The **By Constraints** 12-icon gallery: `names()`, `point(name)`, `choose(name)`. Grid: 2 rows × 6 columns at relative x 29/74/109/145/182/220, y = Constraint Type row + 31 / + 68. Order: Fix, Touch, Parallel, Concentric, Distance, Bond / Auto Align, Align, Perpendicular, Align/Lock, Angle, Center. Tooltips are in `MOVE_COMPONENT_CONSTRAINT_DESCRIPTIONS`. |
| `dlg.copy` (`MoveComponentCopy`) | The **Copy** group: `expand()`, `collapse()`, `expanded()`; `mode()` / `set_mode("No Copy" | "Copy" | "Manual Copy")`; `create_copy` (Manual Copy button); `components_to_copy()`, `components_mode()` / `set_components_mode("Infer" | "Select")` (Select adds a second `Select Component (n)` row); `selection_after_copy()`, `maintain_selection()` / `change_selection_to_copied()`; `intermediate_copies()`, `total_copies().set(n)`; `repeat_transformation()`. |
| `dlg.settings` (`MoveComponentSettings`) | **Settings** group: `expand()`, `collapse()`, `expanded()`, `move_selected_components_only` (`MoveObjectCheck`), `animation_steps().set(n)`. |
| `dlg.manipulator` (`MoveComponentManipulator`) | Dynamic manipulator + numeric HUD: `hud_lines()`, `hud_values()` → `{"X", "Y", "Z"}`, `active()`, `enter(value, axis="X")` (after `place()` the X cell is preselected: typing replaces it directly), `drag(x1, y1, x2, y2)` for a handle drag, `open_snap_options()` for the floating manipulator toolbar (Snap Options gallery: `MOVE_COMPONENT_SNAP_OPTIONS`). |
| `dlg.footer` (`MoveObjectFooter`) | `ok()`, `apply()`, `cancel()`. |
| `dlg.cancel_and_confirm(keep=...)` | Clicks Cancel and answers the `You have unapplied changes.` confirmation: `keep=True` → Keep Changes; `keep=False` → Discard Changes. Returns True when a confirmation was shown. `MoveComponentConfirm` wraps the confirmation window itself. |
| `dlg.dialog_options` (`MoveObjectDialogOptions`) | Title-bar gear menu: Move Component (Less)/(More), Dialog Options, Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help (F1). |

## Behaviour notes (NX 2606, 1832×1026 English UI)

- **Entry**: `Assemblies > Position > Move Component`; in the `Ctrl+Space` search popup the
  `Commands > Move Component` row opens the dialog.
- **Selection**: picks accumulate; `Select Component (n)` turns from the red required X to a
  green tick after the first pick; the status bar shows `selected - total N`
  (`total 4` in the 4-occurrence fixture). OK/Apply are disabled until a component and a
  motion are given.
- **Default state**: Motion `Dynamic`, `Specify Orientation` shows a red asterisk (required),
  `Move Handles Only` unchecked, Copy collapsed, Settings collapsed, footer
  OK/Apply disabled, Cancel enabled; status `Select components to move`.
- **Motion dropdown** order: Distance, Angle, Point to Point, Rotate by Three Points,
  Align Axis to Vector, CSYS to CSYS, Dynamic, By Constraints, Delta XYZ,
  Projected Distance, Show Shortcuts (toggles to Hide Shortcuts and shows small icons).
- **Distance**: `Specify Vector` (required, red asterisk) with the clear `X`, `...` (Vector
  dialog) and an Inferred Vector drop-down listing the vector methods: inferred vector,
  point/arrow, curve, circle, edge/face, plane icons, then XC/YC/ZC/−XC/−YC/−ZC, a plane
  icon and a view icon. Picking by clicking the viewport star handle reports
  `Inferred Vector - vector direction of X-axis`; picking XC from the drop-down reports
  `Use XC-axis as vector`. `Distance` (mm) and (after a vector is set) `Reverse Direction`.
  Typing a distance and committing (Tab/Enter) moves the component immediately and the
  field resets to 0. OK with a pending field move closes the dialog.
- **Angle**: `Specify Vector`, `Specify Axis Point`, `Angle` (0.0, deg).
- **Point to Point**: `Specify From Point`, `Specify To Point`.
- **Rotate by Three Points**: `Specify Vector`, `Specify Pivot Point`,
  `Specify Start Point`, `Specify End Point`.
- **Align Axis to Vector**: `Specify From Vector`, `Specify To Vector`, `Specify Pivot Point`.
- **CSYS to CSYS**: `Specify From CSYS`, `Specify To CSYS`.
- **Dynamic**: `Specify Orientation` (required until its icon is clicked; then the row gets
  a green tick and the manipulator appears: translate origin sphere, X/Y/Z axis arrows,
  rotation arcs, and a numeric HUD with X/Y/Z origin in mm, X preselected). The floating
  manipulator toolbar at the top of the viewport has a Snap Options drop-down (gallery:
  End Point, Midpoint, Control Point, Defining Point, Intersection, Arc Center,
  Existing Point, Point on Curve, Point on Face, Point on Bounded Grid; Settings gear
  tooltip `Enable Snap Point`) and the standard Selection Scene Bar drop-down
  (Reset Scene Bar, Customize... Ctrl+1). Hovering handles reports in the status bar, e.g.
  `Translate origin`, `Rotate about YC-axis`, `Align YC-axis or double-click to flip axis`;
  the generic prompt is `Drag a handle or select a handle for direct entry; use Alt key to
  turn off snapping`. `Move Handles Only` checked → dragging the origin moves the handles
  only, the component stays. Typing into the preselected X cell replaces the value and
  Enter moves the manipulator origin there (absolute, e.g. 185.6171 → 225.6171 moves +40 mm).
- **By Constraints**: `Constraint Type` gallery of 12 icons, two rows of six (tooltips in
  `MOVE_COMPONENT_CONSTRAINT_DESCRIPTIONS`).
- **Delta XYZ**: `Reference` (WCS - Displayed Part default / Absolute - Displayed Part),
  `XC`, `YC`, `ZC` (mm, default 0.0). Committing a value moves immediately; afterwards OK
  reports `Choose a move type` and the dialog stays open (use Cancel to close).
- **Projected Distance**: `Specify Vector`, `Select Start Point or Object (0)`,
  `Select End Point or Object (0)`.
- **Copy**: `Mode` No Copy (default) / Copy / Manual Copy. Copy adds `Components to Copy`
  (`Components`: Infer / Select; Select adds `Select Component (0)`), `Selection After Copy`
  (radio Maintain Component Selection / Change Selection to Copied Components, default
  Change Selection to Copied Components) and `Intermediate Copies` (`Total Number of
  Copies`, default 1). With Mode=Copy, Motion=Distance 40 and Total Number of Copies=3 the
  navigator went from `nx_ac_base x 2` to `nx_ac_base x 5` (3 copies added). Manual Copy
  shows an enabled `Create Copy` button and the `Repeat Transformation` group.
- **Settings**: `Move Selected Components Only` (unchecked), `Animation Steps` (default 1;
  editable, e.g. 5).
- **Footer**: `Apply` commits the current motion and keeps the dialog open (manipulator
  hides, selection stays, Apply stays pressed, OK enabled). Clicking OK right after Apply
  reports `Choose a move type` and the dialog stays in the reset state. OK with a pending
  motion (type distance / drag a handle / rotate) commits and closes. Cancel with an
  unapplied motion opens the confirmation window `You have unapplied changes.` with
  `Keep Changes` (keeps the motion, closes the command) and `Discard Changes` (reverts and
  closes).
- **Title bar**: gear drop-down (Move Component (Less)/(More), Dialog Options, Hide
  Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help (F1)),
  `?` and `X`.

## Tests

`tests/test_move_component.py` — 14 offline tests (constants, motion rows, gallery grid,
HUD parsing, selection count, motion value, copy/settings rows). Run with
`python -m unittest tests.test_move_component`.
