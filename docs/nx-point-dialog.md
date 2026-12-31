# NX 2606 Point dialog (`nxoperator.point`)

`op.open_point()` opens the NX 2606 **Point** command (`Ctrl+Space` command search
`Point` → Suggested Commands `+ Point`) and returns a `PointDialog` object that wraps
every control of the dialog. All automation is real UI input (OCR + pointer/keyboard);
no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
point = op.open_point()              # opens and expands the Point dialog
point.type.set("Cursor Location")    # 15 point methods
point.output.reference.set("WCS")    # Absolute - Work Part / Displayed / WCS
point.output.set(10, 20, 30)         # XC / YC / ZC
point.settings.expand()
point.settings.associative.set_checked(True)
point.footer.apply()                 # commits a Point feature; dialog stays open
point.footer.cancel()
```

## Dialog layout (NX 2606 English UI, 1832×1026 screen)

The command first opens as a **322×24 px title-bar HUD** at the top-right; double-click
the title bar (or call `point.header.expand()`) to show the full 322 px dialog. The
title bar has reset, help (`?`) and close (`X`) — there is no gear menu.

| Group | Controls |
| --- | --- |
| Type | Top dropdown with 15 methods (see below) + `Show Shortcuts` |
| Point Location | Per-type picker rows (see below) |
| Output Coordinates | `Reference` dropdown: `Absolute - Work Part`, `Absolute - Displayed Part`, `WCS`; X/Y/Z fields (`XC/YC/ZC` with WCS); value menu: `Measure...`, `Formula...`, `f(x) Function...`, `Extended Text...`, `Reference`, recent values, `Make Constant` |
| Offset | `Offset Option`: `None` (default), `Rectangular` (Delta X/Y/Z), `Cylindrical` (Radius/Angle/Delta Z), `Spherical` (Radius/Angle 1/Angle 2), `Along Vector` (Specify Vector row + Distance) |
| Settings | expandable, `Associative` checkbox (default on) |
| Footer | `OK`, `Apply`, `Cancel` — OK/Apply disabled until the required picker input exists |

### Point methods and their picker rows

| Type | Point Location |
| --- | --- |
| Inferred Point, Existing Point, End Point, Control Point, Arc/Ellipse/Sphere Center, Quadrant Point, Pole, Spline Defining Point | `Select Object (n)` |
| Cursor Location | `Specify Cursor Location` |
| Intersection Point | `Select Object (n)` + `Select Curve (n)` |
| Angle on Arc/Ellipse | `Select Object (n)` + `Angle` (+ value menu `Measure...`, `Formula...`, `f(x) Function...`, `Extended Text...`, `Reference`, `0.0000[degrees]`, `Make Constant`) |
| Point on Curve/Edge | `Select Curve (n)` + `Location Reference` (`Start of Curve`, `Start Point`, `Show Shortcuts`) + `Location` (`Arc Length`, `% Arc Length`, `% Parameter`, `Show Shortcuts`) + `Curve Length` |
| Point on Face | `Select Object (n)` + `U Parameter` + `V Parameter` |
| Between Two Points | `Specify Point 1` + `Specify Point 2` + `% Location` (value menu with `Measure...`, `Formula...`, `f(x) Function...`, `Extended Text...`, `Reference`, recent values) |
| By Expression | `Choose Expression` table with `Create Expression` row (single-click edits name/formula inline; right-click (MB3) creates a new expression per NX status prompt; OK/Apply disabled until a valid expression is chosen) |

### Observed behaviours (live NX 2606, 2026-12-31)

* `Cursor Location` + viewport click fills X/Y/Z with the picked WCS coordinates.
* `Output Coordinates` numeric cells are edited with single-click → Home / Shift+End /
  Delete → type → **Tab** (a double-click leaves the cell editor open).
* `Existing Point` picked the previously applied point at the same viewport position
  (`Select Object (1)`).
* `End Point` on the sketch line, `Control Point` and `Pole` on the studio spline,
  `Arc/Ellipse/Sphere Center` and `Quadrant Point` on the ellipse all returned a
  `Select Object (1)` pick with the expected coordinates.
* `Angle on Arc/Ellipse`: typing `Angle = 45` moved the point on the ellipse.
* `Point on Curve/Edge`: picking the line gives `Start of Curve` / `Arc Length` /
  `Curve Length 29.82382744 mm` and a point at the curve start. Choosing
  `% Parameter` adds a `Reverse Direction` row and a numeric `% Parameter` field
  (49.70637907 after the pick); NX shows the Location value as `u= % Parameter` and
  the menu OCR reads `%% Arc Length` / `U= % Parameter`.
* `Point on Face`: picking the block top face gives U/V parameters; setting U=0.5, V=0.5
  moves the point to the face centre (50, 30, 100 on the 100×60×40 block at z=60..100).
* `Between Two Points`: picking the line's two endpoints gives 50 % → the midpoint
  (−19, 55, 0).
* `Spline Defining Point`: the `Select Object (0)` picker accepted viewport clicks on the
  spline curve (coordinates followed the cursor) but did not register a defining point
  at the curve's ends or top in this session — the count stayed 0.
* `By Expression`: clicking `Create Expression` starts an inline expression entry
  (`P1=`); typing into the table changed the dialog state and further table editing
  was not verified.
* Offset fields: `Rectangular` Delta X/Y/Z = 5/6/7, `Cylindrical` Radius/Angle/Delta Z =
  10/30/5, `Spherical` Radius/Angle 1/Angle 2 = 10/30/45, `Along Vector` Distance = 5
  after picking the sketch line as the vector. The `Specify Vector` row is a viewport
  picker (status bar `Select objects to infer vector`); its vector-dialog icon did not
  open a separate `Vector` window in this session, and clicking the `...` icon dismissed
  the Point dialog.
* `Apply` commits a `Point (n)` feature and keeps the dialog open with the current
  values; `Cancel` closes the dialog.
* Dialog height depends on type and offset option (448 for Cursor Location; 545 for
  Along Vector; 562 for By Expression; 574 for Point on Face; 607 for Point on Curve/Edge).

## Objects

| Attribute | Object | Main API |
| --- | --- | --- |
| `type` | `PointType` | `value()`, `open_menu()`, `set(name)` |
| `cursor` | `CursorLocation` | `row()`, `activate()`, `pick_at(x, y)` |
| `inferred` / `object` | `PointPicker` | `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `intersection` | `IntersectionPoint` | `object`, `curve` (`PointPicker`) |
| `angle_on_arc` | `AngleOnArc` | `arc`, `angle` (`TrimValue`), `angle_menu()` |
| `point_on_curve` | `PointOnCurve` | `curve`, `location_reference`, `location`, `curve_length`, `parameter` (% field), `reverse` (Reverse Direction row) |
| `point_on_face` | `PointOnFace` | `face`, `u_parameter`, `v_parameter` |
| `between` | `BetweenTwoPoints` | `point1`, `point2`, `percent` |
| `by_expression` | `ByExpression` | `expressions()`, `create_expression()`, `choose_expression(text)` |
| `output` | `PointOutput` | `reference`, `values()`, `labels()`, `set(x, y, z)`, `open_value_menu(axis)` |
| `offset` | `PointOffset` | `option`, `values()`, `set_option(name)`, `rectangular`, `cylindrical`, `spherical`, `along_vector` |
| `settings` | `PointSettings` | `associative`, `expanded()`, `expand()`, `collapse()` |
| `footer` | `TrimFooter` | `ok()`, `apply()`, `cancel()` |
| `header` | `PointTitleBar` | `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |

Constants: `POINT_TYPES`, `POINT_REFERENCES`, `POINT_OFFSET_OPTIONS`,
`POINT_LOCATION_REFERENCES`, `POINT_LOCATIONS`, `POINT_VALUE_MENU`, `POINT_FOOTER`,
`POINT_DEFAULT`, `POINT_TYPE_PICKERS`.

Offline tests: `tests/test_point.py` (13 tests).
