# Pull Face dialog objects (NX 2606)

`op.open_pull_face()` returns a `PullFaceDialog` for the NX 2606
**Home → Synchronous Modeling → More → Move → Pull Face** command (also found
by `Ctrl+Space` `Pull Face`).  Every method is real UI input (OCR + pointer +
keyboard); no NX SDK is used.  Validated on Designcenter / NX 2606 at
1832×1026 with a 100×60×30 mm Block and a 10 mm pull.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
pf = op.open_pull_face()
pf.face.select_at(820, 585)        # Select Face (n) viewport pick
pf.face.hud.rule_name()            # "Region Boundary Faces"
pf.face.hud.set_rule("Single Face")
pf.transform.ensure_expanded()
pf.transform.motion.set("Distance")          # Distance / Distance between Points / Radial Distance / Point to Point
pf.transform.vector.vector_dialog()          # Specify Vector > ... (standard Vector dialog)
pf.transform.distance.set(10)
pf.transform.reverse()                       # vector row's double-arrow reverse icon
pf.preview.set_checked(True)
pf.footer.apply()                   # creates the feature and keeps the dialog
pf.footer.ok()
```

| Object | Methods |
| --- | --- |
| `pf.face` | `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()`, `hud` |
| `pf.face.hud` | `label_line()`, `rule_name()`, `open_rule_menu()`, `set_rule(name)`, `options()`, `open_scene_bar_menu()` |
| `pf.face.hud.options()` | Returns `PullFaceHudOptions` over the separate `Options` window: `tangent_angle_value()`, `set_tangent_angle(value)`, `close()` |
| `pf.transform` | `motion` (`PullFaceChoice`: `value()`, `mode()`, `open_menu()`, `set_mode(name)`), `vector` (`PullFaceVectorRow`: `activate()`, `vector_dialog()`, `open_menu()`, `choose_method(name)`, `reverse()`), `distance` (`PullFaceValue`: `value()`, `set(value)`), `reverse_direction` (`TrimRowButton` for the visible text action), `reverse()`, `rows()`, `row(label)`, `row_labels()`, `mode()`, `set_mode(name)`, `ensure_expanded()`, `expand()`, `collapse()`, `show_shortcuts()`, `hide_shortcuts()`, `shortcuts_shown()`, `choose_shortcut(name)` |
| `pf.preview` | `checked()`, `toggle()`, `set_checked(bool)` |
| `pf.footer` | `preview_enabled()`, `toggle_preview()`, `show_result()`, `ok()`, `apply()`, `cancel()` |
| `pf.dialog_options` | `open_menu()`, `set_style("less" \| "more")`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |
| `pf` | `open()`, `refresh()`, `exists()`, `lines()`, `read_lines()`, `values()`, `close_if_open()`, `message()` |

Observed controls:

* **Face** — `Select Face (n)`; selection HUD rule list `Single Face` /
  `Region Boundary Faces`, HUD `...` Options (`Chain Between` disabled /
  `Tangent Angle (Degrees)` default 0.5000) and the scene-bar menu.
* **Transform / Motion** — `Distance`, `Distance between Points`,
  `Radial Distance`, `Point to Point`, plus `Show Shortcuts` (four icon
  buttons).  Changing Motion collapses the dynamic rows; `ensure_expanded()`
  clicks the header again.
* **Rows** — `Specify Vector` (Vector dialog, inferred lightning, reverse
  double-arrow, method palette); `Specify Origin Point` / `Specify
  Measurement Point` / `Specify Axis Point` / `Specify From Point` /
  `Specify To Point` (standard Point dialog); `Distance` value;
  `Reverse Direction`.
* **Sub-dialogs** — the standard **Vector** dialog (`Face/Plane Normal`,
  Objects to Define Vector, Vector Orientation → Reverse Direction,
  OK/Cancel) and **Point** dialog (`Inferred Point`, Point Location, Output
  Coordinates, Offset Option, OK/Cancel).  The first Vector dialog can take
  about three seconds to appear; close the child before reading the parent.
* **Footer** — `Preview`, `Show Result`, `OK`, `Apply`, `Cancel`.  `Apply`
  creates a `Pull Face (n)` feature and clears the face selection while
  keeping the dialog open.
* **Title bar** — gear menu `Pull Face (Less)` / `Pull Face (More)`
  (the current style is checked), `Save Favorite` (disabled until a favorite
  exists), `Save Favorite As...` (Save to Level / Favorite Name / Description
  / OK / Cancel), `Collapse Dialog`, `Reset`, `Help F1`; plus the help and
  close title buttons.

The dialog remembers the last Motion and its fields between invocations, and
switching to `Radial Distance` from a two-point motion may require returning
to `Distance` first; the wrapper retries that path.
