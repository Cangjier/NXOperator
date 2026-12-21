# NX 2606 PMI Center Mark walkthrough

Reusable UI automation for the NX 2606 **PMI Center Mark** command, validated on
`bearing_cap_ui.prt` (1832×1026 desktop, PMI application) while building the
ai-cad PMI Center Mark parity evidence. All helpers live in
`nxoperator/centermark.py` and only send real mouse/keyboard input.

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Application | Title-bar chevron → `PMI` (the tick box is toggled by clicking the label) |
| Ribbon | PMI tab → Supplemental Geometry group → Center Mark icon (isometric cylinder + orange cross) |
| Dialog | `Center Mark`, docked at the left edge (368..683 px), 22 px dark title bar with gear / reset / `?` / close |
| Groups | `Location` (Select Object (N), Create Multiple Center Marks), `Orientation` (Lock Plane, Project onto Plane — both checked, disabled), `Associated Objects`, `Settings` |
| Settings | `Legend`, `Dimensions` ((A) Gap 1.5000, (B) Center Cross 3.0000, (C) Extension 5.0000; Set Extension Individually; Display as Center Point), `Angle` (Value, Associative), `Style` (Color black, Width 0.35 mm) |
| Footer | `OK` / `Apply` / `Cancel`; OK is disabled until an object is selected; text becomes `< OK >` |
| Workflow | select a circular edge / arc → `Select Object (1)` green check → status `Define position for center mark` → click the center position → `< OK >` |
| Result | Center mark in the target circle's plane: center cross total = Center Cross, gap = Gap, extension legs from `Center Cross/2 + Gap` to `circle radius + Extension`; base orientation observed as 45° in the part plane (appears as a horizontal/vertical `+` in the default isometric view and as an `X` in Top view) |

## Python usage

```python
from nxoperator import NXOperator
from nxoperator.centermark import add_center_mark, expand_group, open_center_mark

op = NXOperator("Designcenter Modeling")
op.focus()

# single center mark: click the circular edge, then the center position
add_center_mark(op, [(734, 568)], position_point=(752, 568))

# several circular edges with Create Multiple Center Marks
open_center_mark(op)
expand_group(op, "Settings")
add_center_mark(op, [(734, 568), (862, 568)], position_point=(800, 568), multiple=True)
```

`add_center_mark` verifies through OCR that `Select Object (N)` reaches the
expected count and clicks `< OK >`; `confirm_center_mark` also dismisses the
dialog with an empty viewport click when NX keeps it open for another pick.
`activate_application` locates the title-bar chevron from OCR instead of a
fixed offset.

## Offline tests

`tests/test_centermark.py` drives the helpers against a state machine that
mimics the title menu, ribbon icon, dialog and OK button — no NX instance is
needed.
