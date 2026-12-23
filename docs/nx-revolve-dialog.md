# NX 2606 Revolve dialog as objects

`nxoperator.revolve` wraps the complete **Revolve** command interface as
objects.  It was validated against Siemens Designcenter / NX 2606 (1832x1026)
with a 50x40 mm rectangle sketch that was revolved about XC (360 degrees),
about YC, and with partial limits, offsets, boolean previews and settings.

The module is still pure UI automation: OCR finds labels in the docked
`Revolve` window, real pointer and keyboard events drive the controls, and no
modeling SDK is imported.

## Open the command

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
revolve = op.open_revolve()          # returns the open dialog, or opens it
```

The dialog can be docked on the left or right of the desktop; every lookup is
relative to the dialog window returned by NX, not a fixed screen origin.

## Sections

| Object | Main methods |
|---|---|
| `revolve.section` | `count()`, `activate()`, `reverse_direction()`, `edit_section()`, `curve_rule()`, `activate_origin_curve()`, `select_connected_curves()`, `select_curves_at(x, y)`, `select_sketch()` |
| `revolve.axis.vector` | `choose_vector_method(key)`, `choose_axis("xc" | "yc" | "zc" | "-xc" | "-yc" | "-zc")`, `reverse()`, `open_vector_menu()`, `vector_dialog()`, `current_method()` |
| `revolve.axis.point` | `choose_method(key)`, `point_dialog()`, `set_point(x, y, z)` |
| `revolve.limits.start` / `.end` | `set_mode("value" | "symmetric" | "until_selected")`, `set_angle(value)`, `toggle_shortcuts()`, `open_menu()`, `mode()` |
| `revolve.limits` | `start`, `end`, `set_symmetric()`, `set_sweep(value)`, `toggle_open_profile()` |
| `revolve.boolean` | `set_mode("none" | "unite" | "subtract" | "intersect")`, `body_count()`, `activate_body()`, `toggle_shortcuts()` |
| `revolve.offset` | `set_mode("none" | "two_sided")`, `set_start(value)`, `set_end(value)` |
| `revolve.settings` | `expand()`, `set_body_type("solid" | "sheet")`, `set_tolerance(value)` |
| `revolve.footer` | `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `revolve` itself | `reset()`, `help()`, `close()`, `ok()`, `apply()`, `cancel()`, `capture(path)` |

## Helper dialogs

`revolve.axis.vector.vector_dialog()` returns a `RevolveVectorDialog` for the
separate **Vector** window:

```python
vd = revolve.axis.vector.vector_dialog()
vd.choose_type("By Coefficients")
vd.set_coefficients(1, 0, 0)
vd.ok()                 # or vd.cancel()
```

Supported helpers: `choose_type(name)`, `reverse()`, `set_coefficients(x, y, z)`,
`set_expression(text)`, `set_angle(value)`, `ok()`, `cancel()`.  The type list
is the NX 2606 list: `Inferred Vector`, `Two Points`, `At Angle to XC`,
`Curve/Axis Vector`, `On Curve Vector`, `Face/Plane Normal`, the six axes,
`View Direction`, `By Coefficients`, `By Expression`, `Fixed`,
`Show Shortcuts`.

`revolve.axis.point.point_dialog()` returns a `RevolvePointDialog`; `set(x, y, z)`
uses the existing `NXOperator.set_wcs_point` helper to switch the method to
Cursor Location, fill Coordinates, and confirm.  `choose_type(name)` opens the
full Point type dropdown.

The **icon-only** vector and point palettes are floating NX windows.  Their
entries are selected from the observed row offsets (NX 2606):

- Vector: `inferred`, `two_points`, `curve_axis`, `on_curve`, `face_normal`,
  `xc`, `yc`, `zc`, `-xc`, `-yc`, `-zc`, `view_direction`, `shortcuts`
- Point: `inferred`, `cursor_location`, `existing`, `end`, `control`,
  `intersection`, `arc_center`, `quadrant`, `on_curve`, `on_face`, `pole`,
  `spline_defining`, `shortcuts`

## Example

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
rv = op.open_revolve()

if rv.section.count() == 0:
    rv.section.select_connected_curves()

rv.axis.vector.choose_axis("xc")
rv.axis.point.set_point(0, 0, 0)

rv.limits.start.set_mode("value")
rv.limits.end.set_mode("value")
rv.limits.start.set_angle(0)
rv.limits.end.set_angle(360)

rv.boolean.set_mode("none")
rv.offset.set_mode("none")
rv.settings.set_body_type("solid")
rv.settings.set_tolerance(0.01)

rv.ok()
```

## Notes observed on NX 2606

- `Specify Vector` accepts axes directly as well as inferred/point/curve/face
  constructors; the full constructor list lives in the separate Vector dialog.
- `Specify Point` needs a real point: enter it through the Point dialog with
  Cursor Location, or pick a vertex/point in the viewport.  The revolved solid
  is not usable until both Specify Vector and Specify Point are green.
- `Symmetric Value` merges Start/End into one `Sweep` + `Angle` row.
- `Until Selected` turns the limit row into `Select Object (0)` and is only
  valid with a selectable target object.
- `Open Profile Smart Volume` is available; closed profiles simply ignore it.
- `Two-Sided` offset produces `Start` and `End` fields; a full 360-degree
  revolve requires Start == End, otherwise NX reports
  `a full 360-degree offset revolve needs equal start and end offsets`.
- `Show Shortcuts` adds the quick mode icons to both Limit rows; the menu item
  then switches to `Hide Shortcuts`.
- Boolean `Unite` / `Subtract` / `Intersect` auto-fill `Select Body (1)` once a
  solid target exists.
- `Body Type` offers Solid and Sheet; on this sketch a full closed revolve with
  Sheet produced an NX warning, while Solid built normally.
- `Apply` creates the feature and keeps the dialog; `OK` creates and closes;
  `Cancel` closes without creating.
- The title bar has `Reset`, `Help` and `Close`; closing the window is not the
  same as Cancel (it discards the dialog state).
