# NX 2606 Delete Body dialog objects

`op.open_delete_body()` returns a `DeleteBodyDialog` for the NX 2606
**Delete Body** command. The command is reached through:

- **Home → Base → More → Trim → Delete Body**, or
- **Ctrl+Space** command search: `Delete Body`.

Delete Body removes solid or sheet bodies from the work part. Everything below
was observed on Designcenter / NX 2606 (1832×1026) through the real UI; the
objects locate labels with OCR and send real pointer/keyboard input. No
NXOpen / journal / batch path is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
db = op.open_delete_body()

db.hud.set_body_rule("Single Body")        # Single Body / Feature Bodies / Bodies in Group
db.body_to_delete.select_at(800, 430)      # Select Body to Delete (1)
db.body_to_delete.select_at(1000, 620)     # Select Body to Delete (2)

db.body_to_keep.select_at(1000, 620)       # keep the slab (exception)
db.footer.show_result()                    # ghost preview of the bodies to remove
db.footer.ok()                             # commits and closes
```

## Objects

### `db.body_to_delete` / `db.body_to_keep`

`DeleteBodySelection` (a `TrimSelection`) for the two rows:

- `Select Body to Delete (n)` — required; its red asterisk marks it as
  mandatory.
- `Select Body to Keep (n)` — disabled until at least one body is selected to
  delete. It lists **exceptions from the bodies that are selected to be
  deleted**: a body listed here is not removed even when it is selected to
  delete.

Methods: `row()`, `exists()`, `count()`, `activate()`, `select_at(x, y)`
(selects the row, then picks in the viewport), `deselect_at(x, y)` (Shift+click
on a selected body), `clear()` — raises `NotImplementedError` because NX 2606
has no clear icon on these rows; use `deselect_at` or
`db.dialog_options.reset()`.

Observed selection behaviour: a plain click on an already selected body does
not deselect it (the count stays the same); **Shift+click** removes it. The
status-bar prompts are `Select bodies to delete` while the Delete row is
active and `Select exceptions from the bodies that are selected to be deleted`
while the Keep row is active; `db.status()` returns the prompt.

### `db.hud` — viewport selection HUD

- `body_rule()` / `set_body_rule(name)`: **Single Body** (default),
  **Feature Bodies**, **Bodies in Group**.
- `options()` — opens the HUD `...` **Options** window:

  - `Chain Between` (present, disabled in this state)
  - `Tangent Angle (Degrees)` — `0.5000` on this build
  - `Close`

  The Options window replaces the command dialog while it is open; closing it
  brings the Delete Body dialog back.

### `db.footer` — Footer

`show_result()`, `ok()`, `apply()`, `cancel()`.

- **Show Result** previews the deletion: the bodies that would be removed are
  drawn as a translucent orange ghost.
- **Apply** deletes the selected bodies, clears both rows and keeps the dialog
  open.
- **Cancel** after Apply closes the dialog and keeps the applied deletion.
- **Ctrl+Z** after Apply/Cancel undoes the deletion.
- **OK** commits and closes the dialog.

### `db.group` — Body to Delete

`DeleteBodyGroup` (a `TrimFold`) for the collapsible **Body to Delete** header:
`expanded()`, `expand()`, `collapse()`.

### `db.dialog_options` — Title-bar hamburger menu

Entries: **Delete Body (Less)** / **Delete Body (More)**, **Dialog Options**,
**Save Favorite** (disabled), **Save Favorite As...** (disabled),
**Collapse Dialog**, **Reset**, **Help** (F1). Inherited helpers:
`open_menu()`, `collapse()`, `expand()`, `collapsed()`, `reset()`, `help()`,
`close_titlebar()`, `help_titlebar()`.

- **Collapse Dialog** leaves only the title bar.
- **Reset** clears both rows (Delete and Keep) and returns to the defaults.

### `db.status()`

Reads the status-bar prompt at the bottom left, e.g.
`Select bodies to delete`.

## Observed operation (manual fixture)

Fixture: `Block(1)` 100×60×20 and `Block(2)` 10×80×60, both at the origin.
First the tall wall (`Block(2)`) is selected to delete and the slab (`Block(1)`)
is added to Body to Keep; Show Result ghosts the wall; Apply removes the wall,
clears both rows and keeps the dialog open; Cancel keeps the applied
deletion; Ctrl+Z restores both bodies. A fresh command then selects both
bodies to delete, adds the slab to Body to Keep, previews, and OK deletes only
the wall — the slab remains.

See the evidence release `evidence-delete-body-work3-20261226` for the full
screenshot set and the AI-CAD comparison issue.

## Notes and limits

- No NX SDK is imported. Pick coordinates depend on the fixture and view.
- The **Feature Bodies** rule picks the body (or bodies) created by the
  feature of the picked body; **Bodies in Group** targets bodies in a
  selection group. On this fixture (two single-body blocks) both rules select
  one body per pick.
- The two selection rows have no clear icon; deselection is Shift+click or
  Reset.
- The HUD **Options** window temporarily replaces the command dialog; close it
  to get the dialog back.
