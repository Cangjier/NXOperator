# NX 2606 New Component panel

`op.open_new_component()` opens **Assemblies > Base > New Component** in NX
2606 / Designcenter and returns a `NewComponentDialog`.  The command is a
322 px wide floating panel titled `New Component` at the top of the 1832x1026
window (it can be dragged).  Everything is real pointer / keyboard input
located through OCR; no NX SDK is used.

```python
from nxoperator import NXOperator, NamePartsDialog

op = NXOperator("Designcenter")
panel = op.open_new_component()
panel.select_object_at(900, 500)      # viewport pick -> Select Object (1)
panel.set_defining_objects(True)
panel.set_delete_originals(False)     # copy, keep the original object
panel.set_name("NC_NEW")
panel.reference_set.set_mode('Model ("MODEL")')
panel.layer_option.set_mode("Original")
panel.component_origin.set_mode("WCS")
panel.footer.ok()                     # creates the component; panel closes

# Saving the assembly afterwards raises the Name Parts dialog.
name_parts = NamePartsDialog.current(op)
name_parts.set_name("nc_new_component_part.prt")
name_parts.ok()
```

## Panel model

| Group | Object | NX 2606 values / behaviour |
| --- | --- | --- |
| **Object** | `object_group` | fold; `expanded()` / `click()` |
|  | `select_object` | `Select Object (n)`; `activate()`, `select_at(x, y)` picks in the viewport, `count()`, `clear()` |
|  | `add_defining_objects` | `NewComponentCheck`, checked by default: `checked()`, `toggle()`, `enable()`, `disable()`, `set_checked(True)`.  Checked copies the selected object's defining / reference objects (sketches, datums) too; unchecked copies only the selected object itself. |
| **Component Properties** | `component_properties` | fold |
|  | `component_name` | `NewComponentField`: `value()` / `set()`; default `MODEL1` |
|  | `reference_set` | `NewComponentChoice`, values `Model ("MODEL")` / `Entire Part` / `Other`: `open_menu()`, `set_mode()`, `value()` |
|  | `reference_set_name` | conditional field shown for `Other`; `exists()`, `value()`, `set()` (default `MODEL`) |
|  | `layer_option` | values `Original` / `Work` / `As Specified` |
|  | `layer` | conditional `NewComponentValue` (Layer) shown for `As Specified`; numeric, default `1` |
|  | `component_origin` | values `WCS` / `Absolute` / `New CSYS` |
|  | `specify_csys` | conditional `NewComponentCsys` row shown (and required) for `New CSYS`: `activate()` to pick a CSYS / object in the viewport, `infer()` for the Infer pick button, `palette()` opens and returns the CSYS type quick palette window, `close_palette()`.  OK stays disabled until a CSYS is specified. |
|  | `delete_original_objects` | `NewComponentCheck`, checked by default and remembered per session: checked moves the objects out of their original component, unchecked copies them and keeps the originals |
| **Footer** | `footer` | `ok()` / `cancel()`; there is **no Apply** button.  OK creates the component and then closes the panel (the source part load can take a few seconds); Cancel closes without touching the document. |
| **Title bar** | `dialog_options` | gear menu `open_menu()` (Dialog Options, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help), `reset()`, `collapse()` / `expand()`, `help()` |

`panel.exists()`, `panel.selected_count()`, `panel.set_name()`,
`panel.set_defining_objects()`, `panel.set_delete_originals()`,
`panel.set_reference_set()`, `panel.set_reference_set_name()`,
`panel.set_layer_option()`, `panel.set_layer()`, `panel.set_origin()` and
`panel.ok()` / `panel.cancel()` are shortcuts over the objects above.

## Save flow: Name Parts

When the assembly is saved while it owns a new, unnamed component, NX raises
the `Name Parts` dialog (window title `Name Parts`).  Its `Parts to Name`
table lists one row per unnamed part; `Name` and `Folder` are editable for the
selected row.

```python
name_parts = NamePartsDialog.current(op)   # None when the dialog is absent
name_parts.rows()                          # ['model1.prt', ...]
name_parts.name(); name_parts.folder()
name_parts.set_name("nc_new_component_part.prt")
name_parts.set_folder(r"C:\...\parts")
name_parts.ok(); name_parts.cancel()
```

## Observed behaviour (NX 2606, 1832x1026)

* **Entry**: Assemblies ribbon tab > Base > New Component, or the `Ctrl+Space`
  command search result `New Component`.  The Assemblies add-on application is
  enabled by the helper when its ribbon tab is missing.
* **Default panel**: `Select Object (0)`, `Add Defining Objects` checked,
  `Component Name = MODEL1`, `Reference Set = Model ("MODEL")`,
  `Layer Option = Original`, `Component Origin = WCS`,
  `Delete Original Objects` checked, OK / Cancel.
* **OK without a selection** creates an empty component (its part keeps only
  NX's default Datum Coordinate System); `Delete Original Objects` and
  `Add Defining Objects` then only matter for a selected object.
* **Select Object**: click the row (or the crosshair button) and pick in the
  viewport; the row reads `Select Object (n)`.  The selection scope needs the
  object to be pickable (`Entire Assembly` for a component's body).
* **Reference Set = Other** adds `Reference Set Name`; **Layer Option =
  As Specified** adds `Layer`; **Component Origin = New CSYS** adds the
  required `Specify CSYS` row with the Infer pick and the CSYS quick palette.
  **Component Origin = Absolute** has no extra field.
* **Check boxes**: the checked glyph is drawn at a fixed offset from the
  panel's left edge (13..28 px) and OCR sometimes merges the glyph into the
  label text; `NewComponentCheck` anchors both the click point and the
  checked-state pixel scan to the panel window.
* **Groups**: clicking the `Object` / `Component Properties` header collapses
  and expands the group.
* **Gear menu**: in the panel the observed items are `Dialog Options`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`.
  `Reset` restores the defaults (`Component Name` back to `MODEL1`).
* **After OK**: the new component appears in the Assembly Navigator; the new
  part is already loaded.  Opening its saved file from File > Open shows the
  `Open Part` notice `This part is already loaded` with `Change Displayed
  Part` / `Reopen` / `Cancel`.
* **Undo / Redo**: `Ctrl+Z` removes the just-created component; `Ctrl+Y`
  restores it.

See `docs/nx-new-parent-assembly.md` and `docs/nx-add-component-dialog.md`
for the sibling assembly commands.
