# NX 2606 Extrude dialog as objects

`nxoperator.extrude` wraps the complete **Extrude** command interface as
objects.  It was validated against Siemens Designcenter / NX 2606 (1832x1026)
with a 50x40 mm rectangle sketch and a 20 mm base extrusion.

The module is still pure UI automation: OCR finds labels in the docked
`Extrude` window, real pointer and keyboard events drive the controls, and no
modeling SDK is imported.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
extrude = op.open_extrude()          # returns the open dialog, or opens it
```

The dialog can be docked on the left or right of the desktop; every lookup is
relative to the dialog window returned by NX, not a fixed screen origin.

## Sections

| Object | Main methods |
|---|---|
| `extrude.section` | `count()`, `activate()`, `edit_section()`, `curve_rule()`, `select_curves_at(x, y)`, `select_connected_curves()`, `select_sketch()` |
| `extrude.direction` | `reverse()`, `vector_dialog()`, `face_normal()`, `open_vector_menu()`, `choose_vector_method(...)`, `choose_axis(...)` |
| `extrude.limits.start` / `.end` | `set_mode(key)`, `mode()`, `set_distance(value)`, `quick_mode(...)`, `toggle_shortcuts()`, `open_menu()` |
| `extrude.boolean` | `set_mode(key)`, `body_count()`, `activate_body()`, `toggle_shortcuts()`, `open_menu()` |
| `extrude.draft` | `set_mode(key)`, `set_angle_option(...)`, `set_angle(value)`, `set_front_angle(value)`, `set_back_angle(value)` |
| `extrude.offset` | `set_mode(key)`, `set_offset(value)`, `set_start(value)`, `set_end(value)` |
| `extrude.settings` | `set_body_type("Solid" | "Sheet")`, `set_tolerance(value)` |
| `extrude.footer` | `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `extrude` itself | `open_dialog_options()`, `reset()`, `help()`, `close()`, `capture(path)` |

## Mode keys

Limits:

- Start: `value`, `symmetric`, `until_next`, `until_selected`, `until_extended`, `offset_from_selected`, `through_all`
- End: the same plus `from_start` (`Value from Start Limit`)

Boolean: `none`, `unite`, `subtract`, `intersect`, `inferred`

Draft: `none`, `from_start`, `from_section`, `from_section_asymmetric`,
`from_section_symmetric`, `from_section_matched`

Offset: `none`, `single`, `two_sided`, `symmetric`

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
ex = op.open_extrude()

# Select the visible connected sketch curves when the section is empty.
if ex.section.count() == 0:
    ex.section.select_connected_curves()

ex.limits.start.set_mode("value")
ex.limits.start.set_distance(-6)
ex.limits.end.set_mode("value")
ex.limits.end.set_distance(20)

ex.boolean.set_mode("none")
ex.draft.set_mode("from_section")
ex.draft.set_angle_option("single")
ex.draft.set_angle(5)
ex.offset.set_mode("symmetric")
ex.offset.set_offset(2)
ex.settings.set_body_type("solid")

ex.ok()
```

Every `open_menu()` call returns an `ExtrudeMenu`; its `items` lists the
visible OCR rows and `choose(text)` clicks one.  Menus are read after moving
the pointer away because NX's option tooltips otherwise cover the popup.

## Notes observed on NX 2606

- `Symmetric Value` merges the Start/End rows into a single `Width` row.
- `Until Next` / `Through All` are disabled when no target body exists.
- `Until Selected` / `Until Extended` / `Offset from Selected` switch to an
  object-selection prompt (`Select Object (n)`).
- `From Section - Asymmetric Angle` shows `Front Angle` and `Back Angle`; the
  cross-section draft modes need the section between the Start and End limits.
- `Apply` creates the feature and keeps the dialog; `OK` creates it and closes.
- The title-bar gear menu contains the dialog options (`Extrude (Less/More)`,
  `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`).
