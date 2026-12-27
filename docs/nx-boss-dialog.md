# NX 2606 Boss (Legacy) dialog objects

`op.open_boss()` returns a `BossDialog` for the NX 2606 **Boss (Legacy)**
command.  Boss adds a tapered cylindrical boss on a planar face or datum
plane.  On NX 2606 it is a *legacy* command: it is not on the ribbon and not
in Home > Base > More; the Ctrl+Space command search query `Boss (Legacy)`
returns it as the single Commands row.  (`Boss` alone lists it under
*Suggested Commands* together with unrelated body commands.)  The command's
own search description says "Emboss supersedes this command."

Every action is real pointer / keyboard input located through OCR; no NX
SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
boss = op.open_boss()
boss.placement.select_at(750, 350)     # placement face (preview appears)
boss.placement.select_at(900, 360)     # placement point
boss.diameter.set(12)
boss.height.set(25)
boss.taper_angle.set(0)
boss.filter.open_menu().choose("Face")
boss.reverse_side.checked()            # enabled only for a datum plane
boss.ok()                              # -> Positioning
p = boss.positioning
p.horizontal()                         # Horizontal Reference window
p.reference("Vertical Reference")      # switch to vertical reference
p.select_reference_at(1518, 620)       # vertical reference edge
p.reference("Vertical Reference")
p.select_target_at(291, 620)           # target point on the target solid
p.expression.set(20)                   # Current Expression
p.ok()
boss.ok()                              # complete the feature
```

## Dialog stages

| Stage window | Contents |
| --- | --- |
| `Boss` | Selection Steps (Placement Face; Target Solid when an absolute datum plane is chosen and several solids exist), **Filter** (`Any` / `Face` / `Datum Plane`), **Diameter** 20 mm, **Height** 30 mm, **Taper Angle** 0, **Reverse Side** (enabled only for a datum-plane placement face), `OK` / `Apply` / `Cancel` |
| `Positioning` | Six method icons, `Current Expression`, `OK` / `Apply` / `Back` / `Cancel` |
| `Horizontal Reference` / `Vertical Reference` | `Name` field, rows `End Point`, `Solid Face`, `Datum Axis`, `Datum Plane`, and the opposite `Vertical Reference` / `Horizontal Reference`; `OK` / `Back` / `Cancel` |
| `Point onto Point` | `Name` field; prompt `Select target object` |
| `Point onto Line` | `Name` field; prompt `Select target edge/datum` |

The status bar shows the current prompt:

* `Select planar placement face` / `Select target solid` (Boss stage)
* `Choose positioning method or select target edge/datum for Perpendicular`
  (Positioning stage, Perpendicular is the default method)
* `Select horizontal reference` / `Select vertical reference`
* `Select target object` / `Select target edge/datum`

`Feature position is underspecified` is shown until the boss is fully
positioned.  Clicking **OK** with no placement face does nothing (no modal
alert): the dialog stays at the placement prompt.  Changing a parameter and
pressing Enter refreshes the preview.

## Objects

| Object | Methods |
| --- | --- |
| `boss.placement` | `select_at(x, y)`; aliases `select_face(x, y)` and `select_point(x, y)`.  The first click selects the planar placement face (preview), the second click sets the placement point (boss centre). |
| `boss.target_solid` | `select_at(x, y)` for the Target Solid step (absolute datum-plane placement with several solids). |
| `boss.filter` | `TrimChoice`: `mode()`, `open_menu()` (rows `Any`, `Face`, `Datum Plane`), `choose(name)`. |
| `boss.diameter` | `TrimValue`: `set(v)`, `value()`. |
| `boss.height` | `TrimValue`: `set(v)`, `value()`. |
| `boss.taper_angle` | `TrimValue`: `set(v)` (positive or negative, 0 = vertical wall), `value()` (a bare `0` may OCR as `None`). |
| `boss.reverse_side` | `BossReverseSide` (a push button, not a check box): `enabled()` reads the label colour (black for a datum-plane placement, grey for a solid face), `press()` / `toggle()` flip the direction vector and rebuild the preview. |
| `boss.positioning` | `choose("Horizontal" / "Vertical" / "Parallel" / "Perpendicular" / "Point onto Point" / "Point onto Line")` and aliases `horizontal()`, `vertical()`, `parallel()`, `perpendicular()`, `point_onto_point()`, `point_onto_line()`; `reference(name)`; `select_reference_at(x, y)`; `select_target_at(x, y)`; `expression` (`BossExpression`: `set(v)`, `value()`, `field_point()`); `ok()` / `apply()` / `back()` / `cancel()`; `method()` (read from the status prompt). |
| `boss.footer` | `TrimFooter`: `ok()`, `apply()`, `cancel()` for the current stage. |
| `boss.dialog_options` | `open_menu()` (gear menu rows: `Collapse Dialog`, `Help`), `collapse()`, `expand()`, `close()`, `help()`. |
| `boss.prompt()` / `boss.warning()` | Status-bar prompt (bottom left) and the warning line (bottom centre). |
| `boss.stage()` | Current panel title or `""` when the command has ended. |
| `boss.exists()` | Whether a Boss panel is open. |
| `boss.ok()` / `apply()` / `cancel()` / `select_at()` | Stage-aware shortcuts. |

## Observed option lists

* Filter: `Any`, `Face`, `Datum Plane`
* Positioning methods (icon order): `Horizontal`, `Vertical`, `Parallel`,
  `Perpendicular`, `Point onto Point`, `Point onto Line`
* Horizontal / Vertical Reference rows: `End Point`, `Solid Face`,
  `Datum Axis`, `Datum Plane`, `Vertical Reference` / `Horizontal Reference`
* Gear menu: `Collapse Dialog`, `Help`
* Defaults: Diameter `20` mm, Height `30` mm, Taper Angle `0`

## Positioning behaviour observed on NX 2606

* **Absolute datum plane / Target Solid**: NX 2606 shows a second Selection
  Steps icon (Target Solid) only when the placement face is an *absolute*
  datum plane and more than one solid exists.  With an associative datum
  plane created **At Distance** from a face, `Boss` accepts the plane
  (Filter `Datum Plane`), enables **Reverse Side** and shows the prompt
  `Use Reverse Side to change feature side`; no Target Solid step appears.
  On this NX 2606 build an absolute `XC-YC Plane` (reference `Absolute`,
  distance 60) could be selected in the viewport outside Boss and showed
  the Datum Plane context toolbar, but the Boss Placement Face step did
  not accept clicks on it with Filter `Datum Plane` or `Any`; the
  Target Solid step could therefore not be reached in the work-3 capture.
* **Perpendicular** (default): the status prompt asks for a target edge or
  datum.  After the pick, the panel keeps the method armed, shows the new
  dimension's default `Current Expression` (`1`), and lets you type the
  value (Enter commits it).  Pressing **OK** completes the positioning.
* **Horizontal / Vertical**: the method opens a reference chooser.  Choosing
  the opposite reference row switches the window to the matching
  reference-selection step; after selecting linear reference geometry the
  prompt becomes `Select target object`, and after the target pick the
  dimension's expression becomes available.
* **Point onto Point**: the boss arc centre is selected automatically; pick
  a target point (for example a block vertex).  The constraint distance is
  fixed to zero, so accepting it completes the positioning (the
  underspecified warning disappears and the panel closes).
* **Point onto Line**: pick a target edge, curve or datum; the distance is
  fixed to zero.
* **Parallel**: a positioning dimension between two points measured parallel
  to the work plane.

The `Current Expression` field is edited with a double click, Home
/Shift+End/Delete, the value, and Enter.  A single click is not enough and a
stray Delete key in the viewport opens the NX Delete command (`Class
Selection`), so the helper always double-clicks the field.
