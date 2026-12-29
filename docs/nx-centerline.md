# NX 2606 PMI Centerline walkthrough

Reusable UI automation for the NX 2606 **PMI Centerline** command, validated on
`bearing_cap_ui.prt` (1832×1026 desktop, PMI application) while building the
ai-cad PMI Centerline parity evidence. All helpers live in
`nxoperator/centerline.py` and only send real mouse/keyboard input.

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Application | Title-bar chevron → enable `PMI`; the PMI ribbon tab then shows the Supplemental Geometry group |
| Ribbon | PMI tab → Supplemental Geometry group → third icon column (stacked Center Mark / **Centerline** / Bolt Circle Centerline): Centerline is the middle icon at window-relative (811, 101) |
| Dialog | `Centerline`, docked at (362, 0), 322 px wide, 22 px dark title bar with gear / Reset / `?` / close |
| Groups | `Face` (Select Object (N), expanded by default), `Associated Objects` (collapsed), `Settings` (collapsed: `Legend`, `Dimensions`, `Style`) |
| Defaults | `(A) Gap` 1.5000, `(B) Short Line Length` 3.0000, `(C) Extension` 5.0000; `Set Extension Individually` unchecked; Style Color black, Width `0.35 mm` |
| Footer | `OK` / `Apply` / `Cancel`; OK / Apply disabled until a face is selected; OK text becomes `< OK >` |
| Workflow | Select a cylindrical (or conical) face → preview centerline along its axis → `< OK >` creates one centerline per selected face |
| Result | A dash-dot centerline on the face's axis: face axial extent extended by `Extension` at both ends; a centered dash of length `Short Line Length`; `Gap` on both sides of that dash; the remainder are the two long dashes |
| State | Gap / Short Line Length / Extension / Set Extension Individually are remembered by NX across command invocations and even NX restarts; the title-bar Reset restores 1.5 / 3.0 / 5.0 |

## Python usage

```python
from nxoperator import NXOperator
from nxoperator.centerline import add_centerline, reset_centerline, open_centerline

op = NXOperator("Designcenter Modeling")
op.focus()

# one centerline per selected cylindrical face (viewport points)
add_centerline(op, [(1000, 500), (1036, 788)])

# open, reset the remembered values, then pick faces
open_centerline(op)
reset_centerline(op)
```

`select_centerline_faces` clicks each face point and verifies the `Select Object (N)`
count (falling back to the enabled `< OK >` button when OCR misreads the small blue text).
`confirm_centerline` clicks the OK line found by OCR and dismisses the dialog with an
empty viewport click when NX keeps it open for another pick.

## Object API

`op.open_centerline()` returns a `CenterlineDialog`; the same command is available
through the module functions above.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dialog = op.open_centerline()
dialog.face.select([(916, 493)])                 # real viewport pick, immediate preview
dialog.associated.select((563, 620))             # Associated Objects row
dialog.settings.dimensions.set_gap(2.5)
dialog.settings.dimensions.set_short_line_length(4)
dialog.settings.dimensions.set_extension(7)
dialog.settings.dimensions.toggle_set_extension_individually()
dialog.settings.style.choose_width("0.70 mm")
color = dialog.settings.style.open_color_dialog()
color.cancel()
dialog.dialog_options.reset()
dialog.footer.apply()
```

| Object | Main methods |
|---|---|
| `face` | `count()`, `row()`, `activate()`, `select(points)`, `clear()` |
| `associated` | `count()`, `row()`, `select(point)` (the second Select Object row) |
| `settings.legend` | `labels()` (A/B/C) |
| `settings.dimensions` | `gap()`, `short_line_length()`, `extension()`, `set_gap()`, `set_short_line_length()`, `set_extension()`, `toggle_set_extension_individually()` |
| `settings.style` | `width()`, `open_width_menu()`, `choose_width()`, `open_color_dialog()` |
| `footer` | `ok_enabled()`, `apply_enabled()`, `ok()`, `apply()`, `cancel()` |
| `dialog_options` | `open_menu()`, `choose()`, `hide_collapsed_groups()`, `show_collapsed_groups()`, `save_favorite_as()`, `reset()`, `collapse()`, `help()`, `close()` |
| dialog itself | `expand(group)`, `collapse(group)`, `selected_count()`, `close()` |

The NX 2606 command refuses to create multiple 3D centerlines while Associated
Objects is non-empty and shows the alert `Remove all Associated Objects to
create multiple 3D centerlines`.  Clear the Associated Objects row first.

## Notes from the NX 2606 live validation

- The docked `Centerline` panel is its own top-level window. NX may open it at a different screen
  position than the left edge (observed at x=39 after a restart) or remember a moved position, so
  `dialog_lines` reads the panel's real window rectangle instead of a fixed screen offset.
- Switching to a saved model view (Part Navigator → Model Views → Front / Top / Isometric) shows
  `Restore data was reset by this operation` in the status bar and the newly created centerlines are
  hidden by the saved view's PMI display state; the default work view (no view switch) shows them.
  Capture result evidence in the default view before switching views, or re-create the centerline in
  the target view.

## Offline tests

`tests/test_centerline.py` drives the helpers against a state machine that mimics the
PMI ribbon tab, the stacked Supplemental Geometry icon and the docked dialog — no NX
instance is needed.
