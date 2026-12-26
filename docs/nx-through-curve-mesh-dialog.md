# NX 2606 Through Curve Mesh dialog

`op.open_through_curve_mesh()` returns a `ThroughCurveMeshDialog` that wraps
the NX 2606 **Through Curve Mesh** command (Surface > Base, also found by
Command Search). Everything is real UI automation: OCR locates the labels,
mouse/keyboard performs the actions. No NX SDK is imported.

The command is docked at the right edge of the viewport (322 px wide on the
1832×1026 test desktop). It remembers its settings between invocations: a
G1 continuity stays selected after Cancel and re-open.

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
tcm = op.open_through_curve_mesh()
tcm.primary.select_at(1200, 945)      # primary string 1
tcm.primary.add_new()                 # finalize that string
tcm.primary.select_at(1200, 401)      # primary string 2
tcm.primary.add_new()
tcm.primary.select_at(1200, 219)      # primary string 3
tcm.cross.pick.activate()             # switch the picker to Cross Curves
tcm.cross.select_at(554, 700)
tcm.cross.add_new()
tcm.cross.select_at(917, 700)
tcm.cross.add_new()
tcm.cross.select_at(1280, 700)
tcm.settings.expand()
tcm.settings.set_body_type("Sheet")
tcm.footer.ok()                       # commit and wait for NX
```

## Object map

| Object | What it wraps |
| --- | --- |
| `tcm.primary` | **Primary Curves**: `pick` (`Select Curve or Point (n)`), `origin_curve`, `add_new()`, `toggle_list()`, `list_names()` |
| `tcm.cross` | **Cross Curves**: `pick` (`Select Curve (n)`), `origin_curve`, `add_new()`, `toggle_list()`, `list_names()` |
| `tcm.continuity` | **Continuity**: Apply to All, First/Last Primary, First/Last Cross, and their `Select Face (n)` rows |
| `tcm.spine` | **Spine** (appears once two or more primary strings exist): `pick` (`Select Spine (n)`) |
| `tcm.output` | **Output Surface Options**: Emphasis, Construction |
| `tcm.settings` | **Settings**: Body Type, Split Output along Boundary Curves, split direction, Rebuild, Tolerance |
| `tcm.preview` | Preview checkbox |
| `tcm.footer` | Show Result, OK, Apply, Cancel |
| `tcm.hud` | viewport curve-rule dropdown and its `...` options |
| `tcm.dialog_options` | gear menu, style, favorites, collapse, Reset, Help, Close |

## Primary / Cross curves

`tcm.primary.pick` and `tcm.cross.pick` are `ThroughCurveMeshSelection`
objects. NX changes the label from `Select Curve or Point (n)` to
`Select Curve (n)` after the first pick; the dialog contains the primary row
first and the cross row second.

```python
tcm.primary.pick.count()             # number in the current primary string
tcm.primary.select_at(x, y)          # click a curve in the viewport
tcm.primary.add_new()                # + Add New Primary Curve (resets to 0)
tcm.primary.clear()                  # click the row's clear X
tcm.primary.specify_origin_curve()   # then pick a curve from an existing string
tcm.primary.toggle_list()
tcm.primary.list_names()             # ["Primary Curve 1", ...] while expanded
```

`add_new()` finalizes the current string and starts an empty one. The list
order is significant for a non-crossing mesh: primary strings must be picked
monotonically along the cross direction. With a 3×3 straight-line fixture,
selecting primary strings in the order 0, 100, 75 makes NX show
`Strings cross or bad selection; no surface created.` (`tcm.alert()` returns
the visible notification text when NX exposes an `Alerts` window).

The Primary and Cross rows also offer `Specify Origin Curve`. After clicking
that row, NX expects a curve that is already part of the string list; the row
shows the chosen curve.

Selecting the first cross curve requires making the Cross picker active;
`tcm.cross.pick.activate()` clicks the cross row.

## Continuity

```python
tcm.continuity.apply_to_all.checked()
tcm.continuity.first_primary.set_mode("G1 (Tangent)")
tcm.continuity.first_primary.face_exists()       # Select Face row present?
tcm.continuity.first_primary.face_count()        # number of picked faces
tcm.continuity.first_primary.select_face_at(x, y)
tcm.continuity.set_all("G0 (Position)")          # Apply to All + all four rows
tcm.continuity.values()
```

Options: `G0 (Position)`, `G1 (Tangent)`, `G2 (Curvature)`. A row set to
G1/G2 shows a required `Select Face (n)` row below it. `set_all()` can be slow
on the first pass because NX reflows the dialog after every Select Face row;
allow about a second between calls when driving the menu by hand.

## Spine

With at least two primary strings NX adds a **Spine** group with
`Select Spine (0)`. `tcm.spine.exists()` reports whether it is visible and
`tcm.spine.select_at(x, y)` picks a spine curve. The group is absent from a
single primary string.

## Output Surface Options

```python
tcm.output.expand()
tcm.output.set_emphasis("Both")        # Both / Primary / Cross
tcm.output.set_construction("Normal")  # Normal / Spline Points / Simple
```

## Settings

```python
tcm.settings.expand()
tcm.settings.set_body_type("Sheet")    # Solid / Sheet
tcm.settings.set_rebuild("None")       # None / Degree and Tolerance / Auto Fit
tcm.settings.split_output.checked()
tcm.settings.split_output.enable()
tcm.settings.split_direction()         # "Primary" or "Cross" (highlighted tab)
tcm.settings.set_split_direction("Cross")
tcm.settings.tolerance.set("Intersection", 0.01)
tcm.settings.tolerance.values()        # Intersection / G0 / G1 / G2
```

The default Body Type shown by this build is `Solid`; for open primary/cross
strings choose `Sheet` explicitly. Four tolerance rows are exposed:
Intersection, G0 (Position), G1 (Tangent) and G2 (Curvature). OCR sometimes
reads `G2 (Curvature)` as `G2 (Curvatye`; the reader matches the leading G0/G1/G2
token.

## Footer and title bar

```python
tcm.preview.checked()
tcm.preview.set_checked(False)
tcm.footer.show_result()
tcm.footer.apply()                     # keeps the dialog open
tcm.footer.ok()                        # waits for the dialog to close
tcm.footer.cancel()
```

The gear menu observes: `Through Curve Mesh (Less)`, `Through Curve Mesh
(More)`, `Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite`,
`Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.

```python
tcm.dialog_options.open_menu().items
tcm.dialog_options.set_style("Less")
tcm.collapse_dialog()
tcm.expand_dialog()
tcm.reset()
tcm.help()
tcm.close()
```

`Reset` restores the dialog defaults; the picks and the group expansion state
should not be relied on without re-reading them.

## HUD

The viewport HUD carries the curve-rule dropdown (`Infer Curves`) and a `...`
options button.

```python
tcm.hud.rule()                  # current rule text
tcm.hud.open_rule_menu()        # returns the visible menu labels
tcm.hud.set_rule("Infer Curves")
tcm.hud.open_options()          # returns the options window labels
tcm.hud.close_options()
```

## Notes

* `ThroughCurveMeshDialog.read_lines()` normalizes the frequent OCR misread
  `GO (Position)` to `G0 (Position)`.
* `tcm.alert()` returns an `Alerts` notification text when present. The invalid
  string-order message is `Strings cross or bad selection; no surface created.`
* The validator fixture used for the manual is three straight primary strings
  at y = 0, 75, 100 and three straight cross strings at x = 0, 50, 100, giving
  the bilinear saddle z = xy/100. The NX part is bundled with the manual.
