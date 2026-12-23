# NX 2606 Draft dialog as objects

`nxoperator.draft` wraps the complete **Draft** command interface (Home >
Base > Draft) as objects. It was validated against Siemens Designcenter /
NX 2606 (1832x1026) on an 80 x 60 x 30 mm block.

The module is pure UI automation: OCR finds labels in the docked `Draft`
window, real pointer and keyboard events drive the controls, and no modeling
SDK is imported. The dialog is 322 px wide at the right edge of the screen;
its height and its labels change with the selected **Type** and **Draft
Method**, so every object re-reads the window before OCR.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
draft = op.open_draft()          # returns the open dialog, or opens it
```

## Sections

| Object | Main methods |
|---|---|
| `draft.type` | `mode()`, `open_menu()`, `set_mode("Face" \| "Edge" \| "Tangent to Face" \| "Parting Edge")`, `toggle_shortcuts()`, `shortcuts_shown()` |
| `draft.direction` | `reverse()`, `vector_dialog()`, `open_menu()` (quick vector menu), `set_axis("XC" / "YC" / "ZC" / ... / "Inferred Vector" / "By Coefficients" / "By Expression")` |
| `draft.method` / `draft.draft_method` | `mode()`, `open_menu()`, `set_mode("Stationary Face" \| "Parting Face" \| "Stationary and Parting Face")` |
| `draft.stationary_face` | `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `draft.parting_face` / `draft.stationary_parting_face` | same selection methods for the Parting / Stationary-and-Parting methods |
| `draft.faces` | `count()`, `activate()`, `select_at(x, y)`, `clear()` (Faces to Draft, Tangent Faces, Parting Edges) |
| `draft.angle` | `value(index)`, `set(value, index)` (label changes to `Angle n` once a set exists) |
| `draft.draft_both_sides` / `draft.symmetric_angle` | `checked()`, `toggle()`, `enable()`, `disable()`, `set_checked(state)` |
| `draft.face_list` | `header()`, `rows()`, `expand()`, `collapse()`, `toggle()` |
| `draft.add_new_set()` | click **Add New Set** (a new row is added to the List) |
| `draft.stationary_edge` | Edge type `Select Edge (n)` row: `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `draft.reverse_side` | Edge type **Reverse Side** row: `click()` |
| `draft.variable_draft_points` | `expand()`, `collapse()`, `specify_point()`, `select_point_at(x, y)`, `set_variable_angle(v)`, `set_location("% Arc Length")`, `set_location_value(v)`, `list` |
| `draft.settings` | `expand()`, `collapse()`, `draft_method`, `set_draft_method("Isocline Draft" \| "True Draft")`, `set_distance_tolerance(v)`, `set_angle_tolerance(v)`, `values()` |
| `draft.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `draft.dialog_options` | `open_menu()`, `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()`, `help_titlebar()`, `reset_titlebar()` |
| `draft` itself | `mode()`, `ok()`, `apply()`, `cancel()`, `close()`, `reset()`, `help()`, `capture(path)` |

## Option lists

Observed in the NX 2606 UI:

- **Type:** `Face`, `Edge`, `Tangent to Face`, `Parting Edge`,
  `Show Shortcuts` / `Hide Shortcuts`.
- **Draft Method (Draft References):** `Stationary Face`, `Parting Face`,
  `Stationary and Parting Face`.
- **Draft Method (Settings):** `Isocline Draft`, `True Draft`.
- **Draw Direction quick menu:** `Inferred Vector`, `XC`, `YC`, `ZC`,
  `-XC`, `-YC`, `-ZC`, `View Direction`, `By Coefficients`,
  `By Expression`.
- **Vector dialog Type:** `Fixed`, `Inferred Vector`, `Two Points`,
  `At Angle to XC`, `Curve/Axis Vector`, `On Curve Vector`,
  `Face/Plane Normal`, `XC-axis`, `YC-axis`, `ZC-axis`, `-XC-axis`,
  `-YC-axis`, `-ZC-axis`, `View Direction`, `By Coefficients`,
  `By Expression`, `Show Shortcuts`.
- **Gear menu:** `Dialog Options`, `Hide Collapsed Groups` /
  `Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help`.

## Form changes per type / method

- **Face** + `Stationary Face`: Draft References (Draft Method, Select
  Stationary Face, Faces to Draft: Select Face, Angle, Add New Set, List),
  Settings, Preview / Show Result, OK / Apply / Cancel.
- **Parting Face**: `Select Stationary Parting Face`, `Draft Both Sides`;
  enabling `Draft Both Sides` reveals the `Symmetric Angle` checkbox.
- **Stationary and Parting Face**: `Select Stationary Face` and
  `Select Parting Face` rows.
- **Edge**: Stationary Edges (Select Edge, Reverse Side, Angle, Add New Set,
  List, Variable Draft Points with Specify Point, Variable Angle, Location,
  `% Arc Length` value and its own List).
- **Tangent to Face**: Tangent Faces (Select Face, Angle, Add New Set, List)
  and Settings without a Draft Method row.
- **Parting Edge**: Parting Edges (Tangent Faces, Select Face, Angle,
  Add New Set, List) and Settings without a Draft Method row.

## Helper dialog

`draft.direction.vector_dialog()` returns a `DraftVectorDialog` for the
**Vector** window: `type()`, `open_type_menu()`, `choose_type(name)`,
`reverse()`, `set_coefficients(x, y, z)`, `set_expression(text)`,
`set_angle(value)`, `ok()`, `cancel()`. The quick menu on the Draw Direction
dropdown arrow is `draft.direction.open_menu()`.

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
draft = op.open_draft()
draft.type.set_mode("Face")
draft.method.set_mode("Stationary Face")
draft.stationary_face.select_at(900, 400)   # top face stays in place
draft.faces.select_at(600, 650)             # side face to draft
draft.angle.set(10)
draft.settings.expand()
draft.settings.draft_method.set_mode("Isocline Draft")
draft.footer.ok()
```
