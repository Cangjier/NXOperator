# NX 2606 Offset Region dialog objects

`op.open_offset_region()` returns an `OffsetRegionDialog` for the NX 2606
**Offset Region** command.  Every control is a real UI action: OCR finds the
labels, the pointer clicks the controls, pixels are probed on a real screen
capture, and no NX SDK or journal is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_offset_region()

dlg.face.set_rule("Single Face")       # viewport HUD rule
dlg.face.select_at(900, 400)           # pick one or more faces
dlg.offset.set_distance(10)            # Offset > Distance (mm)
dlg.settings.expand()
dlg.settings.overflow()                # "Automatic"
dlg.settings.set_overflow("Extend Incident Face")

dlg.face_finder.select_tab("Settings")
dlg.face_finder.set_use_face_finder(True)
dlg.face_finder.criteria()
dlg.face_finder.select_tab("Reference")
dlg.face_finder.reference()            # "Absolute - Work Part"

dlg.preview()                          # "Preview"
dlg.toggle_preview()
dlg.show_result()
dlg.footer.apply()                     # apply, keep the dialog open
dlg.footer.ok()                        # apply and close
dlg.footer.cancel()
```

## Opening the command

The command is the **Offset** button of the **Home > Synchronous Modeling**
group.  The OCR label sits below the icon near the top of the ribbon, so
`open_offset_region()` looks for the text `Offset` with `y < 120` (relative to
the main window).  Before that click it clears the NX title-bar search box,
because stale command-search text there consumes the first ribbon click.
When the label is not visible it first activates the **Home** tab, and if the
ribbon entry still cannot be found it falls back to the Ctrl+Space command
search `Offset Region`.

The command dialog is a 322 px wide docked window at the right edge of the
1832x1026 documentation desktop, titled `Offset Region`.  Window lookup is by
title, so it works wherever NX docks it.  `OffsetRegionDialog.open()` is
available directly and `NXOperator.open_offset_region(timeout=...)` wraps it.

The dialog window can be found before its contents have been painted into the
GDI capture; `read_lines()` retries up to eight times until the dialog OCR is
populated.

## Dialog layout (NX 2606)

| Group | Controls |
| --- | --- |
| `Face` | `Select Face (n)` row.  The left glyph is the required (`*`/red) or satisfied (`✓`/green) marker.  The viewport HUD shows the rule dropdown (`Single Face` …), the ``...`` Options button and, after a face is picked, the `Distance` input. |
| `Face Finder` | `Results` (the `Found` list), `Settings` (`Use Face Finder` and seven criteria) and `Reference` (`Reference` dropdown) tabs. |
| `Offset` | `Distance` value in mm, its clear `X` button and the `mm` unit. |
| `Settings` | Collapsible group with `Overflow Behavior`. |
| Preview / Footer | `Preview` checkbox, `Show Result`, `OK`, `Apply`, `Cancel`. |
| Title bar | Gear menu, question-mark Help, close `X`. |

The dialog height changes when groups are expanded, so the objects locate the
fields from OCR lines and `window.rect`, never from a remembered total
height.

## Objects

### `dlg.face` — `OffsetRegionSelection`

| Method | Meaning |
| --- | --- |
| `row()` / `exists()` | OCR line of `Select Face (n)` |
| `count()` | the selected-face count; tolerates OCR `O`/`l` for `0`/`1` |
| `activate()` | click the selection row to make the picker active |
| `select_at(x, y)` | click a face in the viewport, return the new count |
| `clear()` | clear the picked faces (see the limitations below) |
| `rule()` | current HUD rule text, or `None` when the HUD is hidden |
| `open_rule_menu()` | open the HUD rule dropdown and return the nine items |
| `set_rule(name)` | choose `Single Face` / `Tangent Faces` / … / `Slot Faces` |
| `options()` | open the HUD ``...`` **Options** window |

`dlg.rule()`, `dlg.open_rule_menu()`, `dlg.set_rule(name)`,
`dlg.select_face(x, y)` and `dlg.clear_selection()` are shortcuts on the
dialog.

The nine HUD rules (`OFFSET_REGION_RULES`, alias `OFFSET_RULES`):

1. `Single Face`
2. `Tangent Faces`
3. `Adjacent Faces`
4. `Feature Faces`
5. `Region Faces`
6. `Region Boundary Faces`
7. `Boss or Pocket Faces`
8. `Rib Faces`
9. `Slot Faces`

### `dlg.face.hud` — `OffsetRegionHud`

`rule()` / `filter()` / `current()` return the current rule, `visible()` says
whether the HUD is on screen, `open_rule_menu()` returns the rule labels,
`set_rule(name)` chooses one, and `options()` opens the HUD **Options** window.
The rule menu is OCR-located below the rule box; if the owner-drawn popup is
not recognised, the nine fixed-height rows below the box are used instead.

### `OffsetRegionOptions` (the HUD **Options** window)

Returned by `dlg.face.options()` / `dlg.options()`.  It wraps the separate
`Options` window:

| Method | Meaning |
| --- | --- |
| `lines()` / `texts()` | OCR lines / text of the window |
| `chain_between()` | best-effort read of the (disabled) `Chain Between` box |
| `chain_between_enabled()` | pixel heuristic for the grey disabled label |
| `tangent_angle()` | `Tangent Angle (Degrees)` value (default 0.5000) |
| `set_tangent_angle(value)` | type a new angle |
| `close()` | click `Close` (or the window `X`) |
| `exists()` | whether the `Options` window is still open |

`toggle_chain_between()` raises `RuntimeError` when the disabled label is
detected, instead of clicking a control NX ignores.

### `dlg.face_finder` — `OffsetRegionFaceFinder`

| Method | Meaning |
| --- | --- |
| `tab()` | active tab, read from the visible page (`Results` / `Settings` / `Reference`) |
| `select_tab(name)` | click a tab |
| `found()` | items of the Results `Found` list, e.g. `["Offset"]` |
| `toggle_found(name)` | tick / untick a Found-list candidate |
| `found_checked(name)` | best-effort checkbox state of that row |
| `use_face_finder()` | best-effort read of the `Use Face Finder` checkbox |
| `set_use_face_finder(bool)` | click the checkbox, return the new state |
| `criteria()` | visible criterion labels |
| `criterion(name)` | a `TrimCheck` object for one criterion |
| `criterion_checked(name)` / `set_criterion(name, bool)` | best-effort state / click |
| `reference()` | current Reference value (`Absolute - Work Part`) |
| `open_reference_menu()` | list the Reference dropdown items |
| `set_reference(name)` | open the dropdown and choose a Reference |

Tabs are `OFFSET_REGION_FACE_FINDER_TABS = ("Results", "Settings", "Reference")`.
The seven criteria (`OFFSET_FACE_FINDER_CRITERIA`) are `Select Coaxial`,
`Select Tangent`, `Select Coplanar`, `Select Coplanar Axes`,
`Select Equal Radius`, `Select Symmetric` and `Select Offset`.

`reference()` normalises the clipped OCR value `Absolute - Work Pa` back to
`Absolute - Work Part` (`OFFSET_REGION_REFERENCES`).

### `dlg.offset` — `OffsetRegionOffset`

| Method | Meaning |
| --- | --- |
| `distance()` | read `Offset > Distance` (mm) |
| `set_distance(value)` | type a value and commit it with Enter |
| `clear_distance()` | click the square `X` immediately left of the field |
| `hud_line()` / `hud_visible()` | viewport HUD `Distance` row |
| `hud_distance()` | read the HUD `Distance 10` value |
| `set_hud_distance(value)` | type into the HUD `Distance` field |

`dlg.distance()`, `dlg.set_distance()`, `dlg.clear_distance()`,
`dlg.hud_distance()` and `dlg.set_hud_distance()` are dialog shortcuts.
The HUD input only appears after a face has been picked.

### `dlg.settings` — `OffsetRegionSettings`

| Method | Meaning |
| --- | --- |
| `header()` / `available()` | the lower `Settings` group header (not the Face Finder tab) |
| `expanded()` / `expand()` / `collapse()` / `toggle()` | collapsible group |
| `overflow()` | read `Overflow Behavior` (expands the group) |
| `set_overflow(name)` | choose an overflow value |

`OFFSET_OVERFLOW_BEHAVIORS = ("Automatic", "Extend Change Face",
"Extend Incident Face", "Extend Cap Face")`.

### `dlg.preview` — `OffsetRegionPreview`

`dlg.preview` is callable: `dlg.preview()` returns the `Preview` label text
(or `None` when the row is not visible).  It also has `text()` / `label()`,
`exists()` / `available()`, `checked()`, `set_checked(bool)`, `toggle()`
(alias `toggle_preview()`), `show_result_exists()` and `show_result()`.
Dialog shortcuts: `preview_text()`, `preview_enabled()`, `toggle_preview()`,
`set_preview(bool)`, `show_result()`.

The checkbox state is read from the teal tick pixels, so it is a best-effort
read; the label and the click are reliable.

### `dlg.footer` — `OffsetRegionFooter`

`preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`,
`cancel()`.  `ok()` waits for the dialog to close, `apply()` waits for the
`Work in Progress` window when NX shows one and otherwise returns after the
apply settles, and `cancel()` waits up to ten seconds for the dialog to close.

### `dlg.dialog_options` — `OffsetRegionDialogOptions`

Gear menu items (`OFFSET_REGION_GEAR_ITEMS`): `Dialog Options (Less)`,
`Dialog Options (More)`, `Save Favorite`, `Save Favorite As...`,
`Collapse Dialog`, `Reset`, `Help (F1)`.

| Method | Meaning |
| --- | --- |
| `open_menu()` | open the gear menu, return an `OffsetRegionMenu` |
| `gear_menu()` | open the gear menu, return the canonical item list |
| `style()` | `Less` when the Settings group is collapsed, else `More` |
| `set_style("Less" or "More")` | choose a Dialog Options variant |
| `toggle_less_more()` | switch Less / More and return the new style |
| `collapse_dialog()` / `expand_dialog()` / `toggle_dialog()` | docked dialog collapse state |
| `reset()` / `help()` | gear menu `Reset` / `Help (F1)` |
| `save_favorite()` / `save_favorite_as()` | gear menu favorites |
| `close_titlebar()` / `help_titlebar()` | the `X` / `?` at the top right |
| `close()` | close the dialog |

`gear_menu()` understands the clipped Windows OCR fragments `ess)` and `ore)`
for `Dialog Options (Less)` / `(More)`, and `Help` + `F1` as one item.
`OffsetRegionMenu.choose_canonical(label)` clicks the OCR row that carries the
canonical name, even when the row text itself was clipped.

Dialog shortcuts: `gear_menu()`, `style()`, `set_style()`, `reset()`,
`help()`, `close()`, `open_dialog_options()`, `collapse_dialog()`,
`expand_dialog()`.

### Dialog lifecycle and helpers

`exists()`, `refresh()`, `focus()`, `read_lines()`, `lines()`, `text()`,
`find(label)`, `capture(path, full_screen=False)` and the convenience methods
listed above.  `refresh()` re-reads `window.rect`; no method remembers a
fixed window height.

## Observed behaviour and limitations

* **Reverse Direction is not implemented.**  The NX help mentions it, but the
  NX 2606 `Offset` group does not show a `Reverse Direction` row, and the HUD
  direction / option icons near screen x 975-1030, y 245-260 were not
  verified.  No `reverse_direction()` method is invented.
* **Selection clear.**  The `Select Face` row has no steady clear `X`; its
  left glyph is the required/satisfied marker.  `face.clear()` first tries a
  row `X` if OCR sees one, then the row context menu (`Clear` / `Remove` /
  `Reset`), and finally falls back to the gear menu `Reset`.  That fallback
  clears the whole dialog selection and also restores Distance to its default.
* **Face Finder state.**  `Use Face Finder` and the seven criteria are
  tri-state and grey while disabled; `use_face_finder()`,
  `found_checked()` and `criterion_checked()` read tick pixels and are
  best-effort.  The labels, constants, tabs, `criteria()` list, `found()`
  list and clicks are deterministic.
* **HUD positions.**  The HUD rule box, ``...`` button and `Distance` input are
  located from OCR lines and the dialog rectangle, not from absolute screen
  coordinates, so they follow the window.  `options()` tries three small
  offsets on the ``...`` button and verifies the `Options` window appeared.
* **`Dialog Options (Less)/(More)`** rows are OCR-clipped by Windows; they are
  normalised from `ess)` / `ore)`.  `style()` infers the current variant from
  the Settings group expansion, which is the observed behaviour; if NX changes
  that relationship, use `set_style("Less"|"More")` explicitly.
* **Rule menu fallback.**  The rule popup is owner-drawn.  If OCR cannot see
  it, the nine rows are clicked at the measured 21 px pitch below the rule box.
* **OCR prefixes.**  `☑`, `☐`, `✓`, `✕`, `*` and similar glyphs around labels
  are stripped by the shared label-key normalisation; `Select Face (O)` and
  `Select Face (l)` also parse as counts.
* **Window found before GDI paint.**  `read_lines()` retries with
  `op.wait`, so the object model can be constructed as soon as the window
  title exists.
