# NX 2606 Through Curves (Loft) dialog

`op.open_loft()` returns a `LoftDialog` that wraps the NX 2606 **Through
Curves** command — this build's loft command.  Like the other dialog modules
it drives the real UI only: OCR locates every label, pointer and keyboard
input perform the actions.  No NXOpen / journal path is used.

On the captured NX 2606 build the command is **not** on the Surface ribbon as
"Loft": the Surface > Base group shows `Through Curves`, `Through Curve Mesh`
and `Studio Surface`.  The reliable entry is **Command Search** (`Ctrl+Space`)
with `Through Curves`; searching for `Loft` returns no command on this build.

![Through Curves dialog](images/nx-loft-dialog.png)

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
loft = op.open_loft()
loft.sections.pick.select_at(800, 317)   # Section 1: top circle
loft.sections.pick.complete()            # MB2 ends Section 1
loft.sections.pick.select_at(688, 750)   # Section 2: bottom circle
loft.sections.pick.complete()            # MB2 ends Section 2
loft.continuity.set_first("G2 (Curvature)")
loft.alignment.set_alignment("Arc Length")
loft.footer.ok()                         # commit and wait for NX
```

## Object map

| Object | What it wraps |
| --- | --- |
| `loft.sections` | **Sections**: picker row, Specify Origin Curve, Add New Section, Section List |
| `loft.continuity` | **Continuity**: Apply to All, First/Last Section, Flow Direction |
| `loft.alignment` | **Alignment**: Preserve Shape, Alignment |
| `loft.output` | **Output Surface Options**: Patch Type, Closed in V, Normal to End Sections, Construction |
| `loft.settings` | **Settings**: Body Type, Split Output, Section Lofting, Rebuild, Tolerance |
| `loft.preview` | **Preview** checkbox |
| `loft.footer` | `Show Result`, `OK`, `Apply`, `Cancel` |
| `loft.dialog_options` | Gear menu, Reset, Help and Close |

The dialog is a 322 px wide docked window at the right edge of the 1832x1026
screen.

## Sections

`loft.sections.pick` is a `LoftSelection` for the `Select Curve or Point (n)`
row.  A section can contain one or more curves or a point.  NX prompts
*"Select curves to add, or use MB2 to complete the section"*; the middle mouse
button (MB2) in the viewport ends the current section.

```python
loft.sections.pick.count()               # number in "Select Curve or Point (n)"
loft.sections.pick.activate()            # make the row the active picker
loft.sections.pick.select_at(x, y)       # activate + click viewport + return count
loft.sections.pick.complete()            # MB2 at (1200, 850), then wait
loft.sections.pick.clear()               # click the row's X
loft.sections.add_new_section()          # click (+) at the right of the row
loft.sections.specify_origin_curve()     # placeholder alias (origin_curve.click)
loft.sections.toggle_section_list()
loft.sections.section_names()            # ["Section 1", "Section 2"]
```

`loft.sections.origin_curve` / `add_section_label` are `LoftRowButton` /
label helpers: `origin_curve.click()` clicks `Specify Origin Curve`.

The pick order observed on the manual fixture is significant: a closed top
circle selected first (Section 1) followed by the bottom circle (Section 2)
enables OK.  Selecting bottom first left OK disabled, so the wrapper and the
manual both document top → bottom order for that fixture.

Section List rows can also be removed with the small `X` at the right of a
row; `Add New Section` adds a third (or later) section after two exist.

## Continuity

```python
loft.continuity.apply_to_all.set_checked(True)
loft.continuity.first.set_mode("G1 (Tangent)")   # G0 / G1 / G2
loft.continuity.last.set_mode("G2 (Curvature)")
loft.continuity.flow_direction.value()           # "Not Specified"
loft.continuity.values()
```

Observed continuity values: `G0 (Position)`, `G1 (Tangent)`,
`G2 (Curvature)`.  Flow Direction starts as `Not Specified` and is disabled
while both ends stay at G0.

## Alignment

```python
loft.alignment.preserve_shape.set_checked(True)
loft.alignment.set_alignment("Arc Length")
```

Observed alignment values: `Parameter`, `Arc Length`, `By Points`,
`Distance`, `Angle`, `Spine Curve`, `By Segments`.

## Output Surface Options

```python
loft.output.expand()
loft.output.set_patch_type("Single")             # Single / Multiple / Match / String
loft.output.closed_in_v.set_checked(True)
loft.output.normal_to_end.set_checked(True)
loft.output.set_construction("Spline Points")    # Normal / Spline Points / Simple
```

## Settings

```python
loft.settings.expand()
loft.settings.set_body_type("Sheet")             # Solid / Sheet
loft.settings.split_output.set_checked(True)
loft.settings.set_rebuild("Degree and Tolerance")# None / Degree and Tolerance / Auto Fit
loft.settings.tolerance.set("G0 (Position)", 0.02)
loft.settings.tolerance.set("G1 (Tangent)", 0.5)
loft.settings.tolerance.set("G2 (Curvature)", 0.5)
loft.settings.tolerance.values()
```

The **Section Lofting** link is rendered by NX as two OCR words on one row;
`loft.settings.section_lofting()` clicks the row containing `Lofting`.

## Footer and title bar

```python
loft.preview.checked()
loft.preview.set_checked(False)
loft.footer.show_result()
loft.footer.apply()
loft.footer.ok()                                 # waits for the dialog to close
loft.footer.cancel()

loft.open_dialog_options().items
loft.dialog_options.set_style("Less")            # Through Curves (Less)/(More)
loft.collapsed()
loft.collapse_dialog()
loft.expand_dialog()
loft.reset()
loft.help()
```

The gear menu observes: `Through Curves (Less)`, `Through Curves (More)`,
`Hide Collapsed Groups` (toggles to `Show Collapsed Groups`), `Save Favorite`,
`Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`.

Title-bar icons: gear (Dialog Options) at the left of the title, the circular
arrow (Reset), `?` (Help) and `X` (Close) at the right.  `Collapse Dialog`
turns the window into its title bar; double-click the title bar to restore,
which is also what `expand_dialog()` does.

## Notes

* `LoftFooter.ok()` waits up to 120 s for the dialog to close; a long loft
  computation shows NX's `Work in Progress` window in between.
* `LoftDialog.read_lines()` normalizes the frequent OCR misread
  `GO (Position)` to `G0 (Position)` before the label finders see it.
* `Preview` in this dialog is drawn in the footer (same checkbox as Trim /
  Subtract); `Show Result` is the icon button next to it.
