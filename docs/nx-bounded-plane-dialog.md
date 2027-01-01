# NX 2606 Bounded Plane dialog objects

`nxoperator.bounded_plane` wraps the NX 2606 **Bounded Plane** command as
objects driven only through the real user interface (OCR, mouse, keyboard).
No NX SDK or journal is used.

## Opening the command

NX 2606 has no Bounded Plane button in the Surface ribbon. Open it from the
command search:

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
bp = op.open_bounded_plane()       # Ctrl+Space -> "Bounded Plane"
```

`op.open_bounded_plane(timeout=45.0)` returns the already open
`BoundedPlaneDialog` or opens the command with `invoke_search_command` and
waits for the window titled `Bounded Plane`.  In the search popup the row is
listed under `Commands` (or `Suggested Commands`), together with look-alike
results such as `Bounding Body` and `Sheet Boundary Analysis`; the first row
is the command.

## Dialog layout (NX 2606)

The dialog is a 322 px wide docked window at the top-right of the screen,
about 190 px tall:

| Region | OCR label | Object | Notes |
| --- | --- | --- | --- |
| Group | `Planar Section` | `bp.boundary` | collapsible; the only group |
| Selection | `Select Curve (n)` | `bp.boundary.select` | one pick row; the right-end icon opens the Curve Rule HUD |
| Footer | `Preview` | `bp.footer` | check box, checked by default |
| Footer | `Show Result` | `bp.footer.show_result()` | highlights the previewed sheet |
| Footer | `OK` / `Apply` / `Cancel` | `bp.footer.ok()/apply()/cancel()` | `OK` commits and closes, `Apply` commits and keeps the dialog open |

An empty selection shows `Select Curve (0)` with a red X and disables `OK`
and `Apply`.  Picking a closed loop enables both (the `OK`/`Apply` buttons
turn teal).  The dialog has no Settings group, no tolerance field and no
optional point list in NX 2606.

## Boundary selection

```python
bp.boundary.count()                 # integer in "Select Curve (n)"
bp.boundary.select_at(1156, 447)    # click one curve/edge; returns new count
bp.boundary.activate()              # click the Select Curve row
bp.boundary.clear()                 # click the row's X (clear selection)
bp.boundary.choose_rule("Connected Curves")
```

* `select_at(x, y)` clicks the viewport position and polls the counter until
  it grows.  With the default **Connected Curves** rule one click on a
  rectangle edge selects the whole closed loop: the counter becomes
  `Select Curve (4)`, the status bar shows `Line 'LineN' selected - total 4`
  and the sheet preview appears.
* `Preview` off removes the shaded sheet but keeps the selection (the curves
  are highlighted in orange); toggling it on restores the preview.
* `Show Result` highlights the result sheet (solid dark) while the dialog is
  still open.
* `Apply` commits `Bounded Plane (n)` to the Part Navigator, keeps the
  dialog open and resets the counter to 0 with `OK`/`Apply` disabled.
* `OK` commits and closes the dialog.  `Cancel` closes without committing
  (features already committed by `Apply` stay).
* Reopening the command after a sketch usually auto-selects the last closed
  sketch curves (`Select Curve (4)`); press Escape/Cancel and reopen for an
  empty `Select Curve (0)` dialog.  The wrapper does not clear that state
  automatically.

## Curve Rule HUD

Clicking the icon at the right end of the `Select Curve` row opens the
viewport HUD: a dropdown showing the current rule, three quick-toggle icons,
`...` and a dropdown arrow.  Clicking the rule name opens a dropdown popup
(an untitled separate window, about 156x202 px); it is read directly and must
not be focused (focusing it dismisses the menu).

```python
bp.boundary.hud.filter()            # current rule text, e.g. "Connected Curves"
bp.boundary.hud.rules()             # the 9 rule names below
bp.boundary.hud.activate()          # click the row icon to show the HUD
bp.boundary.hud.choose_rule("Feature Curves")
menu = bp.boundary.hud.open_menu()  # BoundedPlaneRuleMenu (context manager)
menu.items()                        # rules present in the open popup
menu.choose("Single Curve")
```

Rules, in NX 2606 popup order (9 rows), and behaviour observed on a rectangle
sketch:

| Rule | Picking one rectangle edge |
| --- | --- |
| `Single Curve` | selects that edge only -> `Select Curve (1)` |
| `Connected Curves` (default) | selects the connected chain -> `Select Curve (4)`, preview sheet |
| `Tangent Curves` | follows tangency; rectangle edges are not tangent, so `Select Curve (1)` |
| `Feature Curves` | selects all curves of the picked sketch feature -> `Select Curve (4)` |
| `Face Edges` | follows a picked face's edges (needs a face) |
| `Sheet Edges` | follows a picked sheet's edges (needs a sheet body) |
| `Region Boundary Curves` | follows a region's boundary (needs a region) |
| `Curves in Group` | follows curves grouped together (needs a group) |
| `Infer Curves` | listed last in the popup; not separately exercised on the rectangle in this capture |

The popup is owner-drawn.  The full-screen OCR pass used by earlier
`_rule_line` helpers can miss the bottom `Infer Curves` row; the menu
screenshot shows all nine rows.  `BoundedPlaneRuleMenu.choose("Infer Curves")`
therefore falls back to clicking the bottom row by position when OCR does
not return the label.

`choose_rule` is a no-op when the rule is already current.  Unknown names
raise `ValueError`.  The HUD is hidden after a pick completes and shown again
when the selection row is activated or a footer control is used.

## Validation

Confirming with a selection that does not form a closed planar section
(for example `Single Curve` with one line) raises the owner-drawn
**Alert Dialog** at the bottom-right of the screen:

```
Alerts
String not closed.
```

The dialog stays open, `OK`/`Apply` become disabled and the message can be
read from the Alert Dialog OCR (`bp.alerts()` returns lines such as
`['Alerts', 'x', '/indows', 'String not closed.']`).  `bp.has_alert()` and
`bp.close_alert()` manage it.  After closing the alert, `Cancel` closes the
command.

## Part Navigator

A committed feature is listed as `Bounded Plane (n)` with type `BOUNDED...`.
The preview sheet becomes a real planar sheet body (blue outline).  Saving
the part stores the features.

## Fixture used for the manual

`nx_bridge_curve_capture.prt` from the bridge-curve workspace (Sketch (1),
Sketch (2), Bridge Curve (3)) was copied to a private file, a new Top sketch
with a 2-point Rectangle was added (Sketch (4)) and the resulting file was
saved as `bounded_plane_manual_result.prt`.  The rectangle lies in the XY
plane viewed obliquely; its left edge was clicked at (1156, 447) on the
1832x1026 screen.  Bounded Plane (5)..(10) in that part came from the
`Apply`/`OK` and smoke runs.

## Files

* `nxoperator/bounded_plane.py` - dialog, boundary, selection, HUD, rule
  menu and footer objects.
* `nxoperator/operator.py` - `NXOperator.open_bounded_plane`.
* `tests/test_bounded_plane.py` - offline tests (14) with a recording fake
  operator.
