# NX 2606 Wrap/Unwrap Curve dialog objects (nxoperator.wrap_unwrap)

`nxoperator.wrap_unwrap` wraps the NX 2606 **Wrap/Unwrap Curve** dialog
(Curve ribbon → Derived Curve group, or Ctrl+Space search `Wrap/Unwrap Curve`)
as Python objects. Every action is real UI input (OCR + pointer + keyboard);
no NX SDK/NXOpen is used.

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
wc = op.open_wrap_unwrap_curve()          # opens the dialog if needed

wc.type.mode()                            # "Wrap" or "Unwrap"
wc.type.set_type("Wrap")
wc.type.set_type("Unwrap")

wc.curve.count()                          # Select Curve or Point (n)
wc.curve.activate()                       # arm the picker + show rule HUD
wc.curve.hud.filter()                     # current Curve Rule, e.g. "Single Curve"
wc.curve.hud.choose_rule("Connected Curves")
wc.curve.select_at(875, 758)              # click a curve in the viewport
wc.curve.clear()                          # row red X

wc.face.count()                           # Select Face (n)
wc.face.select_at(1100, 520)              # cylindrical / conical / ruled face

wc.plane.count()                          # Select Object (n)
wc.plane.select_at(880, 745)              # tangent datum plane / planar face
wc.plane.specify_plane()                  # Specify Plane row → constructor HUD

wc.settings.expand()
wc.settings.associative.checked()
wc.settings.associative.toggle()
wc.settings.cut_line_angle.value()        # e.g. 180.0 (visible when no datum plane object is picked)
wc.settings.distance_tolerance.set(0.01)  # default 0.010 mm
wc.settings.angle_tolerance.set(0.5)      # default 0.500 deg

wc.footer.preview_enabled()               # Preview default on
wc.footer.toggle_preview()
wc.footer.show_result()
wc.footer.apply()                         # commits, keeps the dialog, clears the picks
wc.footer.ok()                            # commits and closes
wc.footer.cancel()

wc.alerts()                               # ["Wrap/Unwrap: No output curves produced."]
wc.has_alert()
wc.close_alert()

wc.options.open_menu().items              # gear menu: Curve (Less/More), Dialog Options,
                                          # Save Favorite [As...], Show/Hide Collapsed
                                          # Groups, Collapse Dialog, Reset, Help (F1)
wc.options.reset()
wc.options.collapse()
```

## Dialog structure (NX 2606, 322 px docked panel)

| Group | Object | Behaviour (measured on NX 2606) |
| --- | --- | --- |
| Type | `type` | `Wrap` (default) / `Unwrap`. Unwrap uses the same fields: curves from a developable face → tangent plane. |
| Curve or Point | `curve` | `Select Curve or Point (n)` + viewport Curve Rule HUD with 9 rules: Single Curve, Connected Curves, Tangent Curves, Feature Curves, Face Edges, Sheet Edges, Region Boundary Curves, Curves in Group, Infer Curves. Two icon toggles sit beside the rule box; `...` (`curve.hud.open_options()`) opens the **Options** window with `Chain Between`, `Tangent Angle (Degrees)` (default 0.5000) and `Close`. `hud.open_options()` returns that window, `hud.close_options()` dismisses it. |
| Face | `face` | `Select Face (n)`: a conical, cylindrical or ruled developable face (multiple faces allowed on the same cone/cylinder). |
| Plane | `plane` | `Select Object (n)`: datum plane or planar face tangent to the wrap face. `Specify Plane` (`plane.specify_plane()`) opens the plane constructor HUD (`Tangent Faces` / `Single Curve` + Plane Dialog icons). |
| Settings | `settings` | `Associative` (default on), `Cut Line Angle` (0.500 default shown as 180 when the plane is constructed; row is hidden while a datum-plane object is the `Select Object`), `Distance Tolerance` (0.010 mm), `Angle Tolerance` (0.500 °). Defaults: associative on. |
| Footer | `footer` | `Preview` (default on), `Show Result` (magnifier), `OK`, `Apply`, `Cancel`. OK/Apply stay disabled until curve + face + plane are valid. Apply commits `Wrap Curve (n)` (or `Unwrap Curve (n)`), keeps the dialog open and clears the selections; OK commits and closes; Cancel closes without committing. |
| Title bar | `options` | Gear menu (`Curve (Less)` / `Curve (More)`, `Dialog Options`, `Save Favorite`, `Save Favorite As...`, `Show Collapsed Groups`, `Collapse Dialog`, `Reset`, `Help F1`), Help `?`, close `X`. |

## Measured flow used for the manual

Fixture: `Capsule` — a cylinder Ø60 × 80 with axis along ZC at (30, 0, 0), so the
datum plane YC-ZC (x = 0) is tangent to the cylindrical face; a sketch on that
plane holds a small circle Ø9.6 and a line. The wrap selects the two sketch
curves, the cylindrical face and the Fixed Datum Plane (YC-ZC Plane).

1. Ctrl+Space `Wrap/Unwrap Curve` → dialog opens with Type `Wrap`, all pickers
   empty, OK/Apply disabled, Preview checked.
2. Curve row: pick curves (the HUD rule `Single Curve` default, or choose
   another rule; selecting the sketch feature selects all of its curves).
3. Face row: pick the cylindrical face (orange highlight).
4. Plane row → Select Object: pick the tangent datum plane. OK/Apply become
   available.
5. Settings: Associative checked; Distance Tolerance 0.010 mm; Angle Tolerance
   0.500°. With a datum plane object selected, `Cut Line Angle` is replaced by
   the plane's own tangent line; with no datum plane object it shows 180.
6. Preview off hides the wrapped preview while the picks stay; Show Result
   highlights the wrapped curve for the current settings.
7. Apply: creates `Wrap Curve (n)`, dialog stays open, picks cleared; Cancel
   afterwards keeps the feature. OK: creates the feature and closes.
8. Unwrap: Type `Unwrap`, select the wrapped curves (e.g. the `Wrap Curve`
   feature in Part Navigator), the same face and plane → OK creates
   `Unwrap Curve (n)`.

### Validation

* With fewer than the three required picks, OK/Apply are disabled.
* A wrap that cannot be developed (e.g. a closed curve straddling the cut
  line of the tangent plane) raises the alert
  `Wrap/Unwrap: No output curves produced.` and leaves the dialog open. Click
  OK on the alert (`close_alert()`) and change the curve / plane.
* The picks, highlights and the wrapped preview update asynchronously; the
  wrapper waits on counters / dialog state after Apply and OK
  (`WrapUnwrapFooter._wait_cleared`).

## Tests

* `python -m unittest tests.test_wrap_unwrap` — 12 offline tests with a fake
  OCR operator covering the constants, Type dropdown, counts, selection
  counters, Settings values, expand/collapse, footer buttons, alert detection,
  HUD rule filter and dialog open via search.
* Real NX 2606 smoke (`quilt-manual/tools/60_wrapper_smoke.py`): 20/20 checks
  (open, Type Wrap↔Unwrap, HUD rule Single↔Connected, Settings expand and
  tolerance read/write, Preview toggle, curve/face/plane selection, Cancel).

## Notes and limits

* The rule dropdown and the HUD are owner-drawn; OCR sometimes misses the last
  row (`Infer Curves`). `WrapUnwrapHud.choose_rule` falls back to the measured
  dropdown grid (first row 25 px below the rule box, 22 px row pitch).
* `WrapUnwrapSelection` reads counts from the dialog OCR; `TrimSelection`
  helpers are reused where possible.
* The dialog is modal to the NX modeling window; opening it from the start
  window requires an active part.
