# NX 2606 PMI Bolt Circle Centerline walkthrough

Reusable UI automation for the NX 2606 **Bolt Circle Centerline** command,
validated on `bearing_cap_ui.prt` (1832x1026 desktop, PMI application) while
building the ai-cad PMI Bolt Circle Centerline parity evidence. All helpers
live in `nxoperator/boltcircle.py` and only send real mouse/keyboard input.

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Application | Title-bar chevron -> `PMI` (the tick box is toggled by clicking the label) |
| Ribbon | PMI tab -> Supplemental Geometry group -> bottom of the icon stack: isometric cylinder + orange X (`Bolt Circle Centerline`) |
| Dialog | `Bolt Circle Centerline`, floating at the left edge (362..684 px, 322 wide), 22 px dark title bar with gear / reset / `?` / close |
| Type | `Through 3 or More Points` (default) / `Center Point` |
| Groups | `Placement` (Select Object (N), Full Circle), `Orientation` (Lock Plane, Alternate Plane, Specify Plane), `Associated Objects` (Select Object (N)), `Inherit` (Select Centerline (N)), `Settings` (Legend, Dimensions, Style) |
| Settings -> Dimensions | (A) Gap 1.5000, (B) Center Cross 3.0000, (C) Extension 5.0000; Set Extension Individually |
| Footer | `OK` / `Apply` / `Cancel`; OK is disabled until enough objects are selected, then becomes `< OK >` |
| Workflow | select circular edges -> `Select Object (N)` green check -> `< OK >`; the dialog closes after OK |
| Result | dash-dot bolt circle through all selected hole centres (long dash 16 / gap 1.5 / short dash 3 / gap 1.5 mm) + at every selected centre a radial / tangential centre cross (total = Center Cross) with legs from Center Cross/2 + Gap to hole radius + Extension; Full Circle off creates a partial arc CCW from the first selected centre |

## Python usage

```python
from nxoperator import NXOperator
from nxoperator.boltcircle import add_bolt_circle

op = NXOperator("Designcenter Modeling")
op.focus()

# Through 3 or More Points: three circular-edge points (e.g. left / top-left / bottom-left holes)
add_bolt_circle(op, [(744, 598), (834, 367), (832, 830)])

# Center Point: first object defines the centre, second object the radius
add_bolt_circle(op, [(1082, 300), (1082, 900)], kind="Center Point")

# Partial centerline (Full Circle cleared)
add_bolt_circle(op, [(744, 598), (834, 367), (832, 830)], full_circle=False)
```

`open_bolt_circle` activates PMI, makes sure the PMI ribbon tab shows the
Supplemental Geometry group and clicks the Bolt Circle Centerline icon.
`set_bolt_circle_type`, `toggle_full_circle`, `select_bolt_circle_objects` and
`confirm_bolt_circle` expose the individual steps; `add_bolt_circle` chains
them and verifies the `Select Object (N)` count through OCR.

## Offline tests

`tests/test_boltcircle.py` drives the helpers against a state machine that
mimics the title menu, ribbon icon, Type list, checkbox and OK button - no NX
instance is needed.

## Live notes (NX 2606, 2026-12-22)

- `add_bolt_circle(op, [(744,598), (834,367), (832,830)])` was run live on
  `bearing_cap_ui.prt` and returned 3, creating the R90 full bolt circle and
  the three radial/tangential centre crosses.
- The Type and Full Circle values persist across NX command invocations, so
  `add_bolt_circle` normalises both before picking.
- The small `Select Object (N)` OCR misreads 1 as 0 and lags, so readiness is
  verified from the green check-mark pixel (`_ready_by_mark`) and the enabled
  `< OK >` text rather than trusting the count digits.
