# NX 2606 Bridge Curve dialog

`op.open_bridge_curve()` returns `BridgeCurveDialog`, the NX 2606 **Curve >
Derived > Bridge** command (also reachable through the Ctrl+Space command
search) exposed as objects.  The dialog is a 322 px docked window at the right
edge of the 1832x1026 screen; the viewport selection HUD is a separate
floating bar.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
bridge = op.open_bridge_curve()          # opens the command when needed
bridge.dialog_options.reset()           # clean defaults
bridge.start_object.select_curve(650, 870)
bridge.end_object.select_curve(1080, 366)
bridge.connectivity.expand()
bridge.connectivity.tab("End")
bridge.connectivity.continuity.set_mode("G2 (Curvature)")
bridge.shape_control.method.set_mode("Tangent Magnitude")
bridge.shape_control.start.set(1.4)
bridge.settings.expand()
bridge.settings.distance_tolerance.set(0.02)
bridge.footer.ok()
```

Everything is real UI input: OCR of the dialog window, real mouse clicks in the
dialog, the HUD and the viewport, and real keyboard entry.

## Objects

| Object | Holds |
| --- | --- |
| `start_object` / `end_object` | radio mode (`Section` / `Object`, End also `Datum` / `Vector`) via `set_mode()` / `mode()`, `selection` (`Select Curve (n)` / `Select Object (n)` / `Specify Vector`), `select_at()`, `select_curve()`, `count()`, `clear()` |
| `connectivity` | expandable; `tab("Start" / "End")`, `continuity` (`G0 (Position)`, `G1 (Tangent)`, `G2 (Curvature)`, `G3 (Flow)`), `location` (`Arc Length`, `% Arc Length`, `% Parameter`, `Through Point`), `percent`, `set_direction("Tangent" / "Perpendicular")`, `reverse_direction()` |
| `constraint_faces` | expandable; `Select Face (n)` row, `expand()` / `collapse()` |
| `radius_constraint` | expandable; `Method` dropdown.  Grey / disabled (value `None`) while the sections are curves; the min/max radius methods need face or edge sections |
| `shape_control` | `method` (`Tangent Magnitude`, `Depth and Skew`, `Template Curve`), `start` / `end` magnitudes, `depth` / `skew`, `template_curve` selection |
| `settings` | `associative`, `use_nearest_point_on_section`, `distance_tolerance` |
| `microposition` | `rate` check box and `percent()` |
| `hud` | viewport selection HUD: `rule()` / `set_rule()` (Single Curve, Connected Curves, Tangent Curves, Feature Curves, Face Edges, Sheet Edges, Body Edges), `open_options()` (Selection Scene Bar, Selection Group, Reset Scene Bar, Customize...) |
| `footer` | `ok()`, `apply()`, `cancel()` |
| `dialog_options` | gear menu `open_menu()`, `open_dialog_options_submenu()` (Less / More), `set_dialog_options()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()` |

## Observed behaviour (NX 2606, Designcenter)

* A fresh Bridge Curve starts in `Section` mode for both ends with the
  `Tangent Magnitude` shape control (Start = End = 1.0).
* The selected radio, the group expansion, the Shape Control method and
  Continuity are **remembered between invocations**; `dialog_options.reset()`
  restores the defaults and usually clears the selections.  Selections can also
  survive Cancel/OK until Reset, so call `start_object.clear()` and
  `end_object.clear()` before picking.
* Start and End rows share the OCR label `Select Curve (n)`; the End picker is
  the last row on screen (`BridgeCurveSelection(row_index=-1)`).
* Switching End to `Datum` or `Vector` hides Connectivity, Constraint Faces and
  Radius Constraint and shows Depth and Skew under Shape Control.
* End `Vector` shows a `Specify Vector` row.
* `% Value` in Connectivity and the Start/End magnitudes are slider fields:
  typing a value and pressing Enter closes the command (it acts as OK);
  `BridgeNumber` / `BridgeShapeField` commit with Tab and leave the dialog
  open.
* The Radius Constraint `Method` dropdown does not open while it is greyed
  out; `open_method_menu()` raises until the command has valid face/edge
  sections.
* Apply creates the bridge and leaves the dialog open with an empty selection;
  OK creates it and closes the dialog; Cancel closes the dialog and keeps the
  feature already created by Apply.
* The Start/End section rows show the selection HUD with the tangent
  shortcuts, the `...` options menu and the `% Value` handle HUD.

## Mapping to AI-CAD

`web/app/src/commandWindows/CurveWindow.tsx` handles `curve-helix`,
`curve-intersection`, `curve-shadow`, `curve-trim`, ... but has no
`curve-bridge` branch; `web/app/src/nxRibbon.ts` still lists `Bridge Curve`
in `CURVE_TITLES` and the Curve ribbon.  Opened from the ribbon, the command
falls through to the generic curve-list panel (no start/end picker, no
Continuity / Shape Control) and there is no `bridgeCurve` feature kind in
`kernel/api/document_base.xl.md`.  See `../ai-cad` issue for Bridge Curve.
