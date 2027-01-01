# NX 2606 Combined Projection dialog

Observed on Designcenter / NX 2606 (1832x1026 desktop) while building the
Combined Projection operation manual (work-3, 2027-01-01).  `NXOperator` wraps
the command as objects reachable through `op.open_combined_projection()`.

## Entry

* Curve tab -> **Derived** group -> **More** -> **Combined Projection**.
* Ctrl+Space command search: type `Combined Projection`; one `Commands` row.
* The dialog is a separate 322 px wide top-level window titled `Combined
  Projection` docked at the right edge (x=1230 on the 1832 px desktop).

## Curve 1 / Curve 2

Each group has a selection row `Select Curve (n)` with:

* the X clear button (clears the row),
* the curve icon button (activates the row and shows the selection HUD),
* a `Specify Origin Curve` row (greyed for a single closed curve).

The picker is **additive**: every viewport pick adds one curve to the active
row.  A closed sketch circle counts as one curve.  The HUD at the top of the
viewport shows a greyed `Tangent Faces` selector, the curve rule dropdown and
selection icons.  Observed curve rules: Single Curve, Connected Curves, Tangent
Curves, Feature Curves, Face Edges, Sheet Edges, Curves in Group, Infer
Curves.

If a row holds several curves that do not form one chain, Apply/OK reports
`Unable to combine projections. Check that the curves selected for Curve 1 form a single chain.` (Alerts panel and
message box) and the dialog stays open.

## Projection Direction 1 / 2

`Projection Direction` dropdown, in order:

1. `Normal to Curve Plane`
2. `Along Vector`
3. (`Show Shortcuts` - menu toggle)

With **Normal to Curve Plane** the group shows `Reverse Direction`.
With **Along Vector** the group shows `Specify Vector` with X clear, a `...`
Vector-dialog button, a vector icon button and a quick-list arrow.  Quick
list text entries: Inferred Vector, XC, YC, ZC, -XC, -YC, -ZC plus icon-only
derived vector shortcuts.

Selecting a curve fills its direction with `Normal to Curve Plane` inferred
from the curve plane; both directions equal (parallel) makes OK/Apply report
`Projection directions are parallel.`  A direction lying in the chain's plane
produces a degenerate strip; NX reports `Unable to project. Check second
projection direction.`

## Settings

* `Associative` check box - default checked.
* `Input Curves` dropdown - Keep / Hide / Delete / Replace (Replace is greyed
  for sketch curve input).
* `Advanced Curve Fit` check box - default unchecked.  Off: only `Distance
  Tolerance` (0.010 mm).  On: `Method` plus fields:
  * Degree and Segments - Degree (7), Segments (1)
  * Degree and Tolerance - Degree (7), Distance Tolerance (0.010 mm)
  * Keep Parameterization - no extra fields
  * Auto Fit - Minimum Degree (5), Maximum Degree (7), Maximum Segments (1),
    Distance Tolerance (0.010 mm)
* `Show Result` button.

## Footer and title bar

* OK (enabled when both rows hold at least one curve), Apply (creates and
  keeps the dialog), Cancel.
* Gear menu: Combined Projection (Less)/(More), Dialog Options, Hide Collapsed
  Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help
  (F1); help (?) and close (X).

## Vector dialog

Opened from `...` on the `Specify Vector` row.  Fifteen Type values:

Inferred Vector, Two Points, At Angle to XC, Curve/Axis Vector, On Curve
Vector, Face/Plane Normal, XC-axis, YC-axis, ZC-axis, -XC-axis, -YC-axis,
-ZC-axis, View Direction, By Coefficients, By Expression (+ Show Shortcuts).

Observed type-specific fields:

| Type | Fields |
| --- | --- |
| Inferred Vector | Objects to Define Vector > Select Object (0); Vector Orientation > Reverse Direction |
| Two Points | Through Points > Specify From Point / Specify To Point (each with `...`, vector and dropdown buttons); Vector Orientation > Reverse Direction |
| At Angle to XC | Angle to XC in XC-YC Plane > Angle (0 deg); Vector Orientation > Reverse Direction |
| Curve/Axis Vector | Curve > Select Object (0); Vector Orientation > Reverse Direction |
| On Curve Vector | Section > Select Curve (0); Location on Curve > Location (Arc Length) + Arc Length (0 mm); Vector Orientation |
| Face/Plane Normal | Objects to Define Vector > Select Object (0); Vector Orientation > Reverse Direction |
| XC/YC/ZC and -XC/-YC/-ZC-axis | Vector Orientation > Reverse Direction only (no object rows) |
| View Direction | Vector Orientation > Reverse Direction only |
| By Coefficients | Coefficients: Cartesian / Spherical radio; I, J, K fields (defaults 0.7188 / -0.5850 / 0.3754); Vector Orientation > Reverse Direction |
| By Expression | Choose Expression, Create Expression, P1/P2 buttons; Vector Orientation > Reverse Direction |

Every type keeps OK / Cancel at the bottom.  The wrapper's
`set_cartesian(i, j, k)` / `set_coefficients(...)` type values into the three
numeric fields when the Type is By Coefficients.

## Result observed

With Curve 1 = inner Ø40 circle (direction Normal to Curve Plane -> ZC) and
Curve 2 = outer Ø60 circle (direction Along Vector, By Coefficients
0 / 1 / 0.7), OK closed the dialog and created the feature
`Combined Curve Projection` in the Part Navigator with a `CPROJ_C` curve icon;
two 3D projection curves appeared in the viewport and the input sketches
remained.  The same run also captured the three validation alerts above.
