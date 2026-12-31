# NX 2606 Divide Curve dialog objects

`nxoperator.divide_curve` wraps the NX 2606 **Divide Curve** command
(`Ctrl+Space` -> `Divide Curve`) as objects.  Everything is real UI input
(OCR label lookup + pointer/keyboard); no NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_divide_curve()              # DivideCurveDialog

dlg.set_mode("Equal Segments")
dlg.segments.set_segment_length("Equal Arc Length")
dlg.segments.set_number_of_segments(4)
dlg.curve.pick(799, 300)                  # answers the two spline prompts (Yes)
dlg.footer.ok()                           # commit; the spline becomes 4 curves
```

The dialog is 322 px wide, floats at the right edge (x=1230 on the
1832x1026 recorded screen) and is 298-349 px high in the text-combo style
(`Show Shortcuts` off).  With the icon shortcut buttons shown it is taller
(311-383 px).  The dialog is **not modal**: the viewport pick points are
screen coordinates of the main window.

## Dialog surface

| Area | Object / method | Observed values and behaviour |
| --- | --- | --- |
| Top selector | `dlg.mode()`, `dlg.set_mode(name)` | `Equal Segments` (default), `By Bounding Objects`, `Arc Length Segments`, `At Knot Point`, `At Corners`.  `mode()` reads the text combo and returns `None` while the icon shortcuts are shown. |
| Show Shortcuts | `dlg.shortcuts_shown()`, `dlg.toggle_show_shortcuts()`, `dlg.open_top_menu()` | Toggling the popup's last row turns the selector into five icon buttons (and the row label becomes *Hide Shortcuts*). |
| Curve | `dlg.curve` (`DivideCurveCurve`) | `row()`, `count()`, `activate()`, `pick(x, y, answer="Yes")`, `deselect_at(x, y)`, `clear()`, `picker()`.  **Single** curve only: picking another replaces the first. |
| Equal Segments | `dlg.segments` (`DivideCurveSegments`) | `segment_length()` / `set_segment_length("Equal Parameter" \| "Equal Arc Length")`, `number_of_segments()` / `set_number_of_segments(n)`.  Default 2; values 0 and 1 disable OK/Apply. |
| Arc Length Segments | `dlg.arc` (`DivideCurveArcSegments`) | `arc_length()` / `set_arc_length(mm)`; read-only derived `number_of_segments()` and `partial_length()`.  Values are computed from `Total Arc Length` when the field is committed; re-commit the Arc Length after picking when the dialog remembers a sticky value. |
| At Knot Point | `dlg.knots` (`DivideCurveKnots`) | `method()` / `set_method("By Knot Number" \| "Select Knot Point" \| "All Knot Points")`, `number()` / `set_number(n)`, `points()`, `select_point(x, y)`, `picker()`. |
| At Corners | `dlg.corners` (`DivideCurveCorners`) | `method()` / `set_method("By Corner Number" \| "Select Corner" \| "All Corners")`, `number()` / `set_number(n)`, `points()`, `select_point(x, y)`, `picker()`. |
| By Bounding Objects | `dlg.bounding` (`DivideCurveBounding`) | `object_type()` / `set_object_type("Existing Curve" \| "Project Point" \| "Line by 2 Points" \| "Point and Vector" \| "By Plane")`, `has_row(name)`, `picker(name)`, `select_object(x, y)`, `intersection_required()`, `specify_intersection(x, y)`, `list_lines()`, `toggle_list()`, `clear_list()`. |
| Footer | `dlg.footer` (`DivideCurveFooter`) | `ok(timeout=60)` -> True when the dialog closed; `apply()` -> answered prompts; `cancel()` -> True when closed.  OK commits and closes; Apply commits and keeps the dialog; Cancel closes without change. |
| Title bar | `dlg.title_bar` (`DivideCurveTitleBar`, alias `dialog_options`) | `undo()` (circular arrow at x+267), `help()` (`?` at x+284), `close()` (`X` at x+305).  No gear menu, no Reset/favorites exists on this command. |
| Snapshot | `dlg.state()`, `dlg.texts()`, `dlg.last_messages` | `state()` returns mode, selector style, counts, field values, method/number, bounding list and raw OCR texts; missing rows read as `None`. |

## Prompts when picking a Studio Spline

Picking a spline that still owns its creation parameters raises two modal
prompts (title `Divide Curve`):

1. `Defining points and associated dimensions will be deleted.` - only `OK`.
2. `Creation parameters will be removed from curve. Do you want to continue?`
   - `Yes` / `No`.

`curve.pick(..., answer="Yes")` confirms `OK` and the `Yes` / `No` prompt.
`answer="No"` cancels the pick (the count stays 0).  The second prompt can
appear a moment after the first is confirmed; `handle_messages()` keeps
watching for 2.5 s of quiet after the last prompt.  Both prompts were answered
in the recorded 29/29 smoke run of all five modes.

## Mode notes from the NX 2606 recording

* **Equal Segments** - `Segment Length` chooses `Equal Parameter` or
  `Equal Arc Length`; `Number of Segments` is an editable integer (default 2).
  `OK` consumes the spline and puts the split curves in the Part Navigator's
  `Non-timestamp Geometry` group.  `Apply` keeps the dialog open with the
  selection visible.  Ctrl+Z restores the original spline (and its
  `Spline (1)` row) in one step.
* **Arc Length Segments** - `Arc Length` is editable after a curve is picked.
  Observed on a 836.167425 mm spline: Arc Length 1.0 -> `Number of Segments`
  836, `Partial Length` 0.167425; Arc Length 50 -> 16 segments, partial
  36.167425.  `Number of Segments` and `Partial Length` are read-only; the
  status bar shows `Total Arc Length = 836.167425`.  Values are sticky between
  invocations (Arc Length 50.0000 was retained), so re-commit the field after
  picking to recompute.
* **At Knot Point** - `Method`: `By Knot Number` (Knot Number default 1),
  `Select Knot Point` (`Select Point (0)` picker; clicking near a knot bumps
  it to `(1)`) and `All Knot Points` (no extra fields).
* **At Corners** - `Method`: `By Corner Number` (Corner Number default 1),
  `Select Corner` (`Select Point (0)` picker; clicking a corner bumps it to
  `(1)`) and `All Corners` (no extra fields).  A degree-1 Studio Spline through
  four points has corners at its inner through points.
* **By Bounding Objects** - `Object` types: `Existing Curve` (Select Object
  picker), `Project Point` (`Specify Point`), `Line by 2 Points`
  (`Specify Point 1`, `Specify Point 2`), `Point and Vector`
  (`Specify Point`, `Specify Vector`) and `By Plane` (`Specify Plane`).  With
  `Existing Curve` and a crossing curve the row becomes `Specify Intersection`
  (approximate point); after the intersection is resolved the row shows
  `Select Object (0)` again and the `List` fold (when present) holds entries
  such as `Object Existing Curve` and `New`; its `X` clears the list.  The
  `Project Point` / line / plane rows open the usual NX point, vector and
  plane pickers; the wrapper exposes them as `PickComponent` rows but does not
  re-implement those dialogs.
* **Title bar** - undo icon, `?` Help (tooltip `Help`) and `X` Close.  Help
  was clicked once and the dialog stayed open; the undo icon left an empty
  dialog unchanged.

## Validation and state

`Number of Segments` = 1 (or 0) greys out OK and Apply; `footer.ok()` returns
`False` and the dialog stays open.  Clicking another curve replaces the
selection instead of adding (the count stays 1).  Picking a curve of the
sketch used for the first probe did not select it; the recorded fixture uses
three Studio Splines.

## Tests

`tests/test_divide_curve.py` contains 27 offline tests (constants, selector
styles, label/field parsing, combos, popups, OCR-noise tolerance, prompt
handling, footer behaviour, title-bar offsets, search opening).  The real
machine smoke (`divide-curve-manual/tools/smoke_wrapper.py`, kept with the
manual evidence) passed 29/29 checks over all five modes, Apply/OK/Cancel,
undo and the Show Shortcuts toggle.
