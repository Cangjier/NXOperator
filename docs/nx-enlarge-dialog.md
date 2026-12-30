# NX 2606 Enlarge dialog

The **Enlarge** command grows (or shrinks) a sheet body by percentage in its
U and V directions.  On Designcenter / NX 2606 it is reached from
**Surface > Edit > More > Boundary > Enlarge**, or from the command search
(Ctrl+Space, `Enlarge`).  Its dialog is a 322 px wide docked panel at the
right edge of a 1832x1026 screen, titled `Enlarge`.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
en = op.open_enlarge()                     # opens Enlarge when it is not up
en.select(900, 535)                        # Select Face row -> pick a sheet face
en.u_start.set(10)                         # % U Start
en.u_end.set(20)                           # % U End
en.v_start.set(30)                         # % V Start
en.v_end.set(40)                           # % V End
en.u_start.slider.drag(40)                 # drag the slider below the field
en.all.set_checked(True)                   # All
en.reset_parameters.click()                # Reset Resize Parameters
en.settings.expand()
en.settings.set_mode("Linear")             # Linear / Natural
en.settings.edit_a_copy.set_checked(True)  # Edit a Copy
en.footer.toggle_preview()                 # Preview
en.footer.show_result()                    # Show Result
en.footer.apply()                          # apply, dialog stays open
en.footer.ok()                             # OK / close
en.dialog_options.reset()                  # gear menu -> Reset
en.dialog_options.set_style("Less")        # Enlarge (Less) / (More)
```

Everything is real UI input (OCR + pointer/keyboard); no NX SDK is imported.

## Objects

### Select Face

`Select Face (n)` is the only selection row.  The section header is also
spelled `Select Face`, so `EnlargeSelection.row()` matches the row that
carries the `(n)` count.  `select_at(x, y)` activates the row and clicks the
face in the viewport; the count is returned.

After a face is picked the viewport shows the HUD value box of the active
parameter (`% U Start 0` by default) with a slider handle on the face edge.
`dialog.hud.value()` reads that box, `dialog.hud.set("% U Start", 15)` types a
value into it, and `dialog.hud.open_expression_menu()` opens its arrow menu.

### Resize Parameters

| Control | Object | Notes |
| --- | --- | --- |
| `All` | `dialog.all` | `TrimCheck`; `set_checked(True/False)`. |
| `% U Start` | `dialog.u_start` | value field, `slider`, `menu`. |
| `% U End` | `dialog.u_end` | value field, `slider`, `menu`. |
| `% V Start` | `dialog.v_start` | value field, `slider`, `menu`. |
| `% V End` | `dialog.v_end` | value field, `slider`, `menu`. |
| `Reset Resize Parameters` | `dialog.reset_parameters` | `click()`. |

`dialog.values()` returns the four current percentages.  Each parameter has
`value()`, `set(value)`, `slider.drag(dx)` and `open_expression_menu()`.

The field arrow opens the NX expression menu:

- `Measure...`
- `Formula...`
- `f(x) Function...`
- `Extended Text...`
- `Reference`
- `Make Constant`

`menu.values()` returns the subset of those items that the OCR found, in
dialog order.

### Settings

`dialog.settings.expand()` / `collapse()` drives the `Settings` group:

- **Mode**: `Linear` / `Natural` radio buttons.  `mode()` reads the selected
  one, `set_mode("Linear"|"Natural")` clicks it and then re-reads the radio;
  it raises `RuntimeError` when the click did not switch the selection.
- **Edit a Copy**: `settings.edit_a_copy` check box (`EnlargeCheck`).
  `set_checked` re-reads the box and raises `RuntimeError` when the state did
  not change, so a disabled control is never reported as applied.
- `settings.values()` returns `{"mode": ..., "edit_a_copy": ...}`.

Caution from the captured NX 2606 session: with a face selected, `Edit a
Copy` was **greyed out and unchecked**, and clicking the `Linear` / `Natural`
radios did not change the screenshot (the three captured frames are
identical).  Those two settings were therefore not shown to switch in this
session; the wrapper now fails loudly instead of pretending they did.

### Footer

`dialog.footer` is the shared Trim footer:

- `preview_enabled()` / `toggle_preview()` - the `Preview` check box.
- `show_result()` - the `Show Result` button.
- `ok()`, `apply()`, `cancel()`.

`OK` closes the dialog after creating the enlarged sheet; `Apply` creates the
sheet and keeps the dialog open for the next operation; `Cancel` closes the
dialog and discards previewed changes.

### Title bar

`dialog.dialog_options` opens the gear menu at the left of the title bar:

- `Enlarge (Less)` / `Enlarge (More)` (dialog style)
- `Dialog Options`
- `Hide Collapsed Groups` / `Show Collapsed Groups`
- `Save Favorite` / `Save Favorite As...`
- `Collapse Dialog`
- `Reset`
- `Help`

Methods: `open_menu()`, `items()`, `style()`, `set_style("Less"|"More")`,
`toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`,
`collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`,
`help_titlebar()`, `reset_titlebar()`, `close_titlebar()`.

## Entry path

| Path | Screenshot in the NX manual |
| --- | --- |
| Surface > Edit > More > Boundary > Enlarge | `nx-enlarge-02-surface-edit-more.png` |
| Command search `Enlarge` | `nx-enlarge-03-command-search.png` |

## Observed behaviour (NX 2606)

- `OK`/`Apply` are disabled until a face is selected.
- Selecting a face adds the in-viewport HUD value box and enables
  `OK`/`Apply`; `Apply` leaves the dialog open and `Cancel` closes it.
- `All` is a check box above the four percentage fields.  In the captured
  frames it was checked and the values read 30/30/30/40, then 40/40/40/40; a
  controlled semantic test of `All` was not performed.
- `Reset Resize Parameters` was clicked but the four fields still read
  37.5/37.5/37.5/37.5 in the next capture, so its effect was not verified.
- `Mode` showed `Natural` selected.  Clicking `Linear` / `Natural` did not
  change the screenshot; `Edit a Copy` was greyed out with a face selected.
  Neither setting was shown to switch, and the wrapper now raises when they
  do not.
- The `Preview` check box is on by default.  The effect of `Show Result` was
  not separately verified.
- The `Settings` group starts collapsed; its first child is `Mode`.

## Tests

`tests/test_enlarge.py` contains the offline tests:

```text
python -m unittest tests.test_enlarge -v
```

Observed log: `docs/steps-enlarge/live.log` (live NX walkthrough on the
`enlarge_planar4.prt` fixture).
