# NX 2606 PMI Bolt Circle Centerline walkthrough

Reusable UI automation for the NX 2606 **Bolt Circle Centerline** command,
validated on `bearing_cap_ui.prt` (1832x1026 desktop, PMI application). All
helpers live in `nxoperator/boltcircle.py` and only send real mouse/keyboard
input; no NX SDK is imported.

The module now also exposes the dialog as objects (`op.open_bolt_circle()`),
while the original function helpers remain available.

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Application | Title-bar chevron -> `PMI` (the tick box is toggled by clicking the label) |
| Ribbon | PMI tab -> Supplemental Geometry group -> bottom of the icon stack: isometric cylinder + orange X (`Bolt Circle Centerline`) |
| Dialog | `Bolt Circle Centerline`, floating at the left **or right** edge (322 px wide; this round it was docked at x=1475), title bar with gear / reset / `?` / close |
| Type | `Through 3 or More Points` (default) / `Center Point`; `Show Shortcuts` is the third list item (when active NX shows `Hide Shortcuts`) |
| Groups | `Placement` (Select Object (N), Full Circle), `Orientation` (Lock Plane, Alternate Plane, Specify Plane), `Associated Objects` (Select Object (N)), `Inherit` (Select Centerline (N)), `Settings` (Legend, Dimensions, Style) |
| Settings -> Dimensions | (A) Gap 1.5000, (B) Center Cross 3.0000, (C) Extension 5.0000; Set Extension Individually |
| Settings -> Style | Color swatch opens the `Object Color` palette; Width opens the 9-width list (0.13 ... 2.00 mm, default 0.35 mm) |
| Footer | `OK` / `Apply` / `Cancel`; OK is disabled until enough objects are selected, then becomes `< OK >` |
| Workflow | select circular edges -> `Select Object (N)` green check -> `< OK >`; the dialog closes after OK |
| Result | dash-dot bolt circle through all selected hole centres (long dash 16 / gap 1.5 / short dash 3 / gap 1.5 mm) + at every selected centre a radial / tangential centre cross (total = Center Cross) with legs from Center Cross/2 + Gap to hole radius + Extension. Full Circle off creates a partial arc; for Through 3 or More Points NX 2606 still creates a full circle |

## Object API

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
op.focus()

dialog = op.open_bolt_circle()          # BoltCircleDialog, opens the command if needed
dialog.placement.type_value()           # "Through 3 or More Points" / "Center Point"
dialog.placement.choose_type("Center Point")
dialog.placement.show_shortcuts()       # True when the two type icons are shown
dialog.placement.set_show_shortcuts(False)
dialog.placement.full_circle()          # checkbox state
dialog.placement.toggle_full_circle()
dialog.placement.select([(609, 582), (704, 813), (936, 909)])
dialog.footer.ok_enabled()
dialog.footer.ok()

dialog.expand("Settings")
dialog.settings.dimensions.gap()        # 1.5
dialog.settings.dimensions.set_gap(2.5)
dialog.settings.dimensions.set_center_cross(4.0)
dialog.settings.dimensions.set_extension(7.0)
dialog.settings.dimensions.toggle_set_extension_individually()
dialog.settings.style.width()           # "0.35 mm"
dialog.settings.style.choose_width("0.70 mm")
dialog.settings.style.open_color_dialog().cancel()
dialog.dialog_options.reset()           # title-bar gear menu -> Reset
dialog.footer.apply()                   # keeps the dialog open, clears the selection
dialog.footer.cancel()                  # closes the dialog (an applied feature remains)
```

`BoltCircleDialog` exposes:

- `placement` — `type_value`, `choose_type`, `show_shortcuts`,
  `set_show_shortcuts`, `toggle_show_shortcuts`, `count`, `select`,
  `full_circle`, `toggle_full_circle`, `ok_enabled`.
- `orientation` — `items`, `choose`.
- `associated` — `select` (second Select Object row).
- `inherit` — `count`, `select` (Select Centerline row).
- `settings` — `legend` (`labels`), `dimensions` (`gap`, `center_cross`,
  `extension`, `set_gap`, `set_center_cross`, `set_extension`,
  `toggle_set_extension_individually`), `style` (`width`, `choose_width`,
  `open_width_menu`, `open_color_dialog`), `expand`, `collapse`,
  `all_expanded`.
- `footer` — `ok_enabled`, `ok`, `apply`, `cancel`.
- `dialog_options` — `open_menu`, `choose`, `reset`, `collapse`, `help`,
  `close_titlebar`, `close`.
- `expand(group)` / `collapse(group)` for `Placement`, `Orientation`,
  `Associated Objects`, `Inherit`, `Settings`, `Legend`, `Dimensions`,
  `Style` (nested groups expand their parent first).

The dialog rectangle is found by window title, so the helpers work whichever
edge NX docks the panel on.  The legacy window-relative constants remain only
as an offline fallback.

## Function helpers

```python
from nxoperator import NXOperator
from nxoperator.boltcircle import add_bolt_circle

op = NXOperator("Designcenter Modeling")
op.focus()

# Through 3 or More Points: three circular-edge points
add_bolt_circle(op, [(609, 582), (704, 813), (936, 909)])

# Center Point: first object defines the centre, second object the radius
add_bolt_circle(op, [(609, 582), (704, 813)], kind="Center Point")

# Partial centerline (Full Circle cleared)
add_bolt_circle(op, [(609, 582), (704, 813), (936, 909)], full_circle=False)
```

`open_bolt_circle` activates PMI, makes sure the PMI ribbon tab shows the
Supplemental Geometry group and clicks the Bolt Circle Centerline icon.
`set_bolt_circle_type`, `toggle_full_circle`, `select_bolt_circle_objects` and
`confirm_bolt_circle` expose the individual steps; `add_bolt_circle` chains
them and verifies the `Select Object (N)` count through OCR.  The enabled
`< OK >` button and the green check mark at the left of the Select Object row
are the reliable readiness signals; NX's small blue count text occasionally
misreads `1` as `0`.

## Live notes (NX 2606, 2026-12-26, work-3)

- The dialog was docked on the **right** edge (x=1475, 322 px wide) in this
  round; the OLD window-relative Full Circle / OK coordinates silently missed.
  The module now locates the checkbox, the green selection check and the
  buttons from the dialog window and OCR rows.
- NX updates the dialog selection state and the preview several seconds after
  a click (this round needed up to about 3 s).  Wait for the rendered
  `Select Object (N)` / `< OK >` / preview state before taking screenshots or
  pressing Apply/OK; a fixed 0.5 s or 2 s wait is not reliable.
- In this live run, after three circular edges a fourth click on the
  right-hand bolt-hole edge did not add an object; the dialog stayed at
  `Select Object (3)` and OK/Apply stayed enabled.  Do not assume a fourth
  selection is accepted just from the Type name.
- With Full Circle cleared, Through 3 or More Points still previews and
  creates a full circle.
- Center Point accepts the centre as the first object; two objects are enough
  for OK.  With Full Circle cleared and only centre + one radius point, NX
  draws no arc (a centre cross only); three objects (centre + two circle
  points) are expected to be needed for a partial arc (NX help / earlier
  evidence; not re-exercised in this round).
- Type, Full Circle, Show Shortcuts and the Dimensions values persist across
  command invocations in the same NX session; normalize them explicitly in a
  capture.  The gear-menu Reset restored Dimensions to 1.5 / 3 / 5 in the live
  run; Type / Full Circle were normalized afterwards.
- Apply keeps the dialog open and clears the selection; Cancel after Apply
  keeps the created centreline; Undo removes it; OK closes the dialog and
  creates the centreline.

## Offline tests

`tests/test_boltcircle.py` drives the helpers against a state machine that
mimics the title menu, ribbon icon, Type list, checkbox and OK button - no NX
instance is needed.  The object API was exercised live in `work-3`; the
existing offline bolt circle / centerline / center mark tests (19) were all
run after the changes.
