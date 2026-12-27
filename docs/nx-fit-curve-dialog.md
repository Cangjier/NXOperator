# NX 2606 Fit Curve dialog objects

`op.open_fit_curve()` returns a `FitCurveDialog` wrapping the NX 2606
**Fit Curve** command (Curve tab -> Advanced -> **More** -> **Fit Curve**;
Ctrl+Space command search also lists `Fit Curve`).  The command fits a
spline, line, circle or ellipse to points, a chain of points or a curve.
Every action is real pointer / keyboard input located through OCR or
dialog-relative coordinates; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
fc = op.open_fit_curve()
fc.type.set_mode("Fit Spline")
fc.target.source.set_mode("Infer")
fc.target.select.select_at(1283, 644)   # pick the S spline in the viewport
fc.results.values()                     # poles / segments / maximum_error ...
fc.parameterization.method.set_mode("Degree and Tolerance")
fc.parameterization.degree.set(5)
fc.parameterization.tolerance.set(0.01)
fc.point_constraints.end_constraints.expand()
fc.point_constraints.end_constraints.end()
fc.settings.expand()
fc.settings.automatic_point_rejection.set_checked(True)
fc.settings.values()                    # associative / APR / threshold
fc.footer.apply()                       # creates the feature, keeps dialog
fc.footer.cancel()                      # closes, keeps the applied feature
```

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Ribbon | Home tab -> **Curve** tab -> **Advanced** group -> **More** -> **Fit Curve** (the Curve tab has three `More` buttons; Fit Curve is in the left-most Advanced group) |
| Command search | Ctrl+Space `Fit Curve` lists `Fit Curve` under Commands (the search popup click can be unreliable; the ribbon route is primary) |
| Dialog | docked 322 px panel titled `Fit Curve`, title bar gear / undo / `?` / close |
| Initial state | Type `Fit Spline`; Source `Infer`; `Select Object (0)`; `Edit Fit Points` greyed; `Specify Constraints (0)`; groups `End Constraints`, `Projection`, `Extension`, `Settings` collapsed; Parameterization `Degree and Segments`, Degree 3, Segments 1, Closed / Uniform Segments off; `OK` / `Apply` disabled, `Cancel` enabled |
| Prompts | `Specify point locations to build a spline or double click a spline to edit.` (Fit Spline default) / `Specify constraints to build a spline, use MB3 shortcut menu for more options.` (after a target is selected) |
| Alerts | Closed on an open target: inline **Alerts** box at the lower right, `Unable to fit a closed curve to an open target curve. Create an open curve or remove end constraints.` (the same message can appear as a modal `Fit Curve` message box) |

## Groups and controls

| Object | Contents / methods |
| --- | --- |
| `fc.type` | Top Type dropdown: `Fit Spline` (default), `Fit Line`, `Fit Circle`, `Fit Ellipse`; `current()`, `set_mode()`, `_open()` (leaves the menu open for a screenshot), `_choose()`, `toggle_shortcuts()` / `shortcuts_visible()`. `Show Shortcuts` is the last popup row. |
| `fc.target` | Target group. `source` (`FitCurveSource`: `Infer` default / `Specified Points` / `Chained Points` / `Curve` / `Face` / `Facet Body`, plus `Show Shortcuts`), `select` (`Select Object (n)`: `count()`, `activate()`, `select_at(x, y)`, `clear()`), `edit_fit_points` (row, greyed for Curve / Face / Facet Body). `count()` and `select_at()` are shortcuts. |
| `fc.point_constraints` | `specify` (`Specify Constraints (n)` row, `count()`, `select_at()`, `clear()`); `end_constraints` (`FitCurveEndConstraints`): `expand()` / `collapse()` / `expanded()`, `start()`, `end()`, `specify_tangent()`, `reverse_direction()`. `which()` returns `None` (selected radio state was not read reliably on this build). |
| `fc.projection` | `expand()` / `collapse()` / `expanded()` and `click(mode)` for `XC`, `YC`, `ZC`, `Normal`, `View`, `Vector` (six icon buttons; enabled only for Fit Spline with Source `Infer` / `Face` / `Facet Body`). |
| `fc.parameterization` | `method` (`Degree and Segments` default / `Degree and Tolerance` / `Template Curve`), `degree` / `segments` / `tolerance` (`set()`, `value()`), `closed` and `uniform_segments` (`set_checked()`, `checked()`), `template_curve` (`Select Template Curve (n)` row), `keep_template_curve` (checkbox), `values()`. |
| `fc.results` | `poles()`, `segments()`, `maximum_error()`, `average_error()`, `radius()`, `major_radius()`, `minor_radius()`, `values()`, `reverse_direction()` (`Reverse Direction` row). |
| `fc.fit_conditions` | Fit Circle / Fit Ellipse group: `radius` (Fit Circle fixed-radius checkbox), `closed`, `expand()` / `collapse()` / `expanded()`, `values()`. |
| `fc.extension` | `expand()` / `collapse()`, `symmetric` (checkbox), `start` / `end` (`FitCurveExtensionChoice`: `current()`, `set_mode("None" / "By Value" / "By Point")`), `values()`. Visible for Fit Spline and for an open circle / ellipse. |
| `fc.settings` | `expand()` (also scrolls the dialog to the end) / `collapse()`, `associative`, `automatic_point_rejection`, `rejection_threshold` (`set()`, `value()`), `values()`. |
| `fc.footer` | `ok()`, `apply()`, `cancel()` (scrolls to the footer when an expanded group pushed it out of view). |
| `fc.dialog_options` | Title-bar gear menu: `open_menu()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()`. |

## Observed option lists

* **Type**: `Fit Spline`, `Fit Line`, `Fit Circle`, `Fit Ellipse`, `Show Shortcuts`.
* **Source**: `Infer`, `Specified Points`, `Chained Points`, `Curve`, `Face`, `Facet Body`, `Show Shortcuts`.
* **Parameterization Method**: `Degree and Segments`, `Degree and Tolerance`, `Template Curve`, `Show Shortcuts`.
* **Extension Start / End**: `None` (default), `By Value`, `By Point`.
* **Title-bar gear menu**: `Dialog Options`, `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help` (+ `F1`).

## Behaviours observed on NX 2606

* `Fit Spline` default: `Select Object (0)`, `Number of Poles` / `Number of Segments` / `Maximum Error` / `Average Error` empty; Type dropdown changes the dialog groups (`Fit Conditions`, `Number of Poles` vs `Radius` / `Major Radius` / `Minor Radius`).
* Picking one curve with Source `Infer` sets `Select Object (1)`, creates two automatic end constraints (`Specify Constraints (2)`), disables `Edit Fit Points`, and fills `Number of Poles` (4 for the fixture S spline), `Number of Segments` (1) and `Maximum Error` (0.7823390302) for Degree 3 / Segments 1.
* `Degree and Tolerance` replaces `Segments` with `Tolerance` (default 0.0100); `Uniform Segments` is automatically ticked and greyed in this method. `Template Curve` replaces Degree / Segments / Tolerance with the `Select Template Curve` row and `Keep Template Curve Selected` checkbox; selecting a template sets `Select Template Curve (1)`.
* `Closed` on an open target raises the Alerts notification above; it does not create a feature.
* Source `Specified Points` switches the pick filter to points; each click increments the row (`Select Object (n)`). `Chained Points` takes a start point then an end point (or MB2 for all points). `Edit Fit Points` is enabled for these point sources.
* `Extension` is available for Fit Spline and for an open Fit Circle / Fit Ellipse; `By Value` shows a value field, `By Point` shows a point row. `Symmetric` ticks both ends together.
* `Settings`: `Associative` is ticked by default; ticking `Automatic Point Rejection` reveals `Rejection Threshold`.
* `Apply` creates a `Fit Curve` feature and keeps the dialog open (selection cleared), `Cancel` closes the dialog and keeps applied features, `Reset` restores defaults and clears the selection, `Collapse Dialog` folds the panel to its title bar.
* On this build the dialog's validation message can be an inline **Alerts** box or a modal `Fit Curve` message box titled like the dialog; `FitCurveDialog.alert_windows()`, `alert_text()` and `dismiss_alert()` handle both.

## Fixture used for validation

`fit_spline_explore.prt`: eight point features on a circle of R = 30 mm at
(60, 0, 0) in the XY plane, five collinear points at Y = 60, an open
S-shaped Studio Spline and a four-point Studio Spline for the Template
Curve.  See `docs/nx-fit-curve-dialog.md` and the NX manual release
`nx-fit-curve-manual.zip` (tag `nx`) for the captured operations.
