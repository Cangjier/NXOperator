# NX 2606 Draft Body dialog objects

`op.open_draft_body()` returns a `DraftBodyDialog` for the NX 2606 **Draft
Body** command (Ctrl+Space search `Draft Body`; Base group). Every operation
is real UI input through NXOperator — OCR, pointer and keyboard only. No NXOpen
or other NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter", ocr_engine="rapid")
dlg = op.open_draft_body()
dlg.dialog_options.reset()
dlg.type.set("Face")                           # Edge / Face
dlg.parting.use_drafted_body.set_checked(False)
dlg.parting.object.select_at(620, 250)         # datum plane / sheet / planar face
dlg.draw_direction.set_axis("ZC-axis")         # opens the inline Vector dialog
dlg.face.set_rule("Body Faces")
dlg.face.select_at(850, 650)                   # a face pick with the current rule
dlg.angle.set(10)
dlg.match.expand()
dlg.match.set_match_type("To Isocline")        # Face: None / To Isocline / Tangent to Face
dlg.match.set_scope("All")                     # All / All but Selected
dlg.match.set_repair("With Fillet")            # None / With Fillet / With Lines and Fillet
dlg.match.fillet_radius.set(2.5)
dlg.match.set_extreme_point(False)
dlg.move_faces.expand()
dlg.move_faces.selection.select_at(900, 700)   # Select Face row inside the accordion
dlg.settings.expand()
dlg.settings.set_method("True Draft")          # Isocline Draft / True Draft
dlg.settings.set_tolerance(0.01)
dlg.preview.set_checked(True)
dlg.footer.show_result()
dlg.footer.apply()
dlg.footer.ok()

# Edge type: draft the faces inferred from stationary edges.
edge = op.open_draft_body()
edge.type.set("Edge")
edge.stationary.set_location("Above Parting Only")  # Above and Below / Above Parting Only / Below Parting Only
edge.stationary.select_above_at(x, y)
edge.match.expand()
edge.match.set_match_type("From Edges")       # Edge: None / From Edges
edge.match.set_scope("All")
edge.match.set_repair("With Lines and Fillet")
edge.match.fillet_radius.set(2.5)
edge.move_edges.expand()
edge.move_edges.selection.select_at(x, y)     # Select Edge row
edge.footer.ok()
```

## Layout observed on NX 2606

The English UI is 1832 x 1026; the docked dialog is 322 px wide at the right
edge and 555 px high in the default **More** style (474 px in **Less** style).
`Face` is the reset default. The Face layout contains:

| Group | Controls |
| --- | --- |
| Type | `Edge` / `Face` (plus `Show Shortcuts`) |
| Parting Object | `Use Drafted Body as Parting Object` checkbox; `Select Parting Object (n)` row |
| Draw Direction | `Specify Vector` row (text activates viewport inference, dialog icon opens the inline `Vector` window, lightning icon opens the quick palette, `X` clears) |
| Face | `Select Face (n)` row and the viewport HUD |
| Draft Angle | collapsible `Angle` field in degrees, default `10` |
| Match Faces at Parting Object | accordion; `Match Type` (None / To Isocline / Tangent to Face), `Match Scope`, `Repair Parting Edges`, `Fillet Radius`, `Extreme Face Point Overrides Stationary` |
| Faces to Move to Drafted Face | accordion revealing `Select Face (n)` |
| Settings | collapsible; `Draft Method` (Isocline Draft / True Draft) and `Tolerance` (default 0.010 mm here) |
| Preview / footer | `Preview`, `Show Result`, `OK`, `Apply`, `Cancel` |

`Edge` replaces Face / Faces to Move with:

* **Stationary Edges** — `Location` dropdown (`Above and Below`, `Above
  Parting Only`, `Below Parting Only`), `Select Edges above Parting (n)`,
  `Select Edges below Parting (n)`.
* **Edges to Move to Drafted Face** — accordion revealing `Select Edge (n)`.
* `Draft Method` may keep its current value when switching from Face to Edge (True Draft was observed on a fresh switch in one session, Isocline Draft in another); set it explicitly. The `Match Type`
  values are `None` and `From Edges`.

Choosing a matching type shows `Match Scope` and `Repair Parting Edges`.
Choosing `With Fillet` or `With Lines and Fillet` adds `Fillet Radius`
(2.5 mm). With `Match Type = None`, `Extreme Face Point Overrides
Stationary` is offered. Clicking an accordion header opens / closes it; the
dialog grows vertically and can exceed 1026 px when several accordions are
open, so collapse one before expanding another.

## Object reference

- `dlg.type` — `DraftBodyType`: `value()`, `open_menu()`, `set(name)` /
  `set_mode(name)`, `show_shortcuts()`, `hide_shortcuts()`. The Type cache is
  reread by OCR; if OCR drops the glyph, the Edge-only Stationary Edges group
  is used as a fallback.
- `dlg.parting` — `DraftBodyParting`: `use_drafted_body` is a
  `DraftBodyGapCheck` (`checked()`, `set_checked(bool)`, `toggle()`);
  `object` is a `DraftBodySelection` (`count()`, `activate()`, `select_at()`,
  `clear()`, `exists()`). `set_use_drafted_body(bool)`,
  `select_object_at(x, y)`, `clear_object()`, `object_count()` are
  convenience shortcuts. The picker stays active until another dialog
  control is clicked; `select_at` returns the polled count and the next
  dialogs action commits it.
- `dlg.draw_direction` — `DraftBodyVector`: `activate()`, `open_dialog()`,
  `set_axis(name)`, `set_zc_axis()`, `open_quick_menu()`,
  `choose_quick_method(name)`, `clear()`. `open_dialog()` returns a
  `DraftBodyVectorDialog` whose `type()`, `set_type(name)` / `set_axis(name)`,
  `reverse()`, `ok()`, `cancel()` work like the other Vector objects. The
  Dialog replaces the Draft Body window while open and Draft Body returns
  asynchronously after OK / Cancel (the wrapper polls for it).
- `dlg.face` — `DraftBodySelection("Select Face", occurrence=0)`:
  `select_at(x, y)`, `select_points([(x, y), ...])`, `count()`, `clear()`.
  `dlg.select_faces_at(points)` is a convenience wrapper.
- `dlg.hud` — `DraftBodyHud`: `rule()` (current face rule), `visible()`,
  `open_rule_menu()`, `set_rule(name)`, `options()`, `open_scene_bar_menu()`,
  `scene_bar_items()`, `reset_scene_bar()`. The seven rules are `Single
  Face`, `Tangent Faces`, `Adjacent Faces`, `Feature Faces`, `Body Faces`,
  `Region Faces`, `Tangent Region Faces`. `options()` opens the `Options`
  window (`DraftBodyOptions`: `tangent_angle()`, `set_tangent_angle(value)`,
  `chain_between_checked()`, `toggle_chain_between()`, `close()`;
  `Chain Between` is grayed for this command, `Tangent Angle (Degrees)` is
  `0.5000`). The separate scene-bar menu offers `Selection Group`, `Reset
  Scene Bar`, and `Customize... Ctrl+1`; hiding the Selection Group collapses
  the HUD to one small button, and `reset_scene_bar()` restores every part.
- `dlg.stationary` — `DraftBodyStationary` (Edge type): `location`
  (`DraftBodyChoice` with `DRAFT_BODY_LOCATIONS`, `mode()`, `open_menu()`,
  `set_mode(name)`), `above` / `below` (`DraftBodySelection` with counts and
  `select_at`). Convenience: `set_location(name)`, `select_above_at(x, y)`,
  `select_below_at(x, y)`, `above_count()`, `below_count()`, `exists()`.
- `dlg.angle` — `DraftBodyAngle` (a `DraftBodyValue`): `value()`, `set(n)`,
  `open_value_menu()`, `value_menu()` returning `Measure...`, `Formula...`,
  `f(x) Function...`, `Extended Text...`, `Reference`, recent values such as
  `10.0000[degrees]`, and `Make Constant`.
- `dlg.match` — `DraftBodyMatch`: `expand()`, `collapse()`, `expanded()`,
  `type()`, `set_match_type(name)`, `scope()`, `set_scope(name)`,
  `repair_mode()`, `set_repair(name)`, `fillet_radius` (`DraftBodyValue`),
  `extreme_point` (`DraftBodyGapCheck`), `set_extreme_point(bool)`.
  `match_type` / `match_scope` / `repair` are `DraftBodyChoice` objects with
  `mode()`, `open_menu()`, `choose`, and `set_mode(name)`.
- `dlg.move_faces` / `dlg.move_edges` — `DraftBodyMove`: `expand()`,
  `collapse()`, `expanded()`, `selection` (`DraftBodySelection`), `count()`,
  `select_at(x, y)`. Their pick rows are the second `Select Face` and the
  `Select Edge` rows.
- `dlg.settings` — `DraftBodySettings`: `expand()`, `collapse()`,
  `expanded()`, `method` (`DraftBodyChoice`), `tolerance` (`DraftBodyValue`),
  `draft_method()`, `set_method(name)`, `set_tolerance(value)`, `values()`.
- `dlg.preview` — `TrimCheck` (`checked()`, `set_checked(bool)`, `toggle()`).
- `dlg.footer` — `TrimFooter` with `show_result()`, `ok()`, `apply()`,
  `cancel()`, `preview_enabled()`, `toggle_preview()`. `Apply` commits a
  `Draft Body (n)` feature (verified: `Draft Body (3)` from a block and datum
  plane) and keeps the dialog open; `Cancel` closes it.
- `dlg.dialog_options` (alias `dlg.options`) — `DraftBodyDialogOptions`:
  `items()`, `style()` (`More` / `Less`), `set_style("Less"|"More")`,
  `toggle_collapsed_groups()`, `save_favorite()`, `save_favorite_as()`,
  `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`,
  `close_titlebar()`. Gear items: `Draft Body (Less)`, `Draft Body (More)`,
  `Hide Collapsed Groups` / `Show Collapsed Groups`, `Save Favorite`, `Save
  Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`. In Less style the
  gear menu shows `Dialog Options`; hover over that row to reveal the style
  submenu.
- `dlg.capture(path, full_screen=True)`, `dlg.refresh()`, `dlg.focus()`,
  `dlg.read_lines()`, `dlg.text()`, `dlg.find(...)`, `dlg.set_type(name)`,
  `dlg.set_face_rule(name)`, `dlg.reset()`, `dlg.apply()`, `dlg.ok()`,
  `dlg.cancel()`.

## Observed validation and behavior

* Selecting a planar face with `Tangent Faces` keeps a single face; the
  default rule is tangent-chain based, not tangent-region.
* `Specify Vector` text starts object inference, while the row's dialog icon
  opens the 15-type `Vector` window: Inferred Vector, Two Points, At Angle to
  XC, Curve/Axis Vector, On Curve Vector, Face/Plane Normal, XC/YC/ZC-axis,
  -XC/-YC/-ZC-axis, View Direction, By Coefficients, By Expression (and
  `Show Shortcuts`). Vector orientation offers `Reverse Direction`.
* Selecting a datum plane as Parting Object needs the plane to be picked in
  the viewport; the picker is committed by clicking another dialog control
  (for example a group header). A single selected side face with `Use
  Drafted Body as Parting Object` previews but Apply can raise `A drafted
  face does not intersect the parting object. The parting object might be
  too small.` Selecting all six body faces, a ZC draw vector and a datum plane
  at Z=60 with `True Draft` succeeded and produced `Draft Body (3)`.
* Isocline Draft on the plain block shows the alert `A reference edge is
  parallel to the draw direction so the isocline draft method is not
  possible. Try the true draft method.`; switching Settings to `True Draft`
  clears it.
* A single side face with `True Draft` and a Z=60 datum plane raised `Cannot
  draft a face from a reference edge.` Selecting the four side faces (the NX
  documented workflow) or all body faces avoids that input.
* `Apply` keeps the dialog open with the selected faces still listed; `OK`
  closes it on a valid state. `Ctrl+Z` after closing removes the committed
  feature. `Reset` restores the default values and collapses accordions but
  did not clear already selected faces in the observed session.
* Modal errors are titled `Draft Body`; dismiss them with their `OK` button
  before continuing.

## Offline tests

`tests/test_draft_body.py` covers the constants, object imports, face/edge
layouts, selection counts, HUD rule menu, Angle value menu, value editing,
Preview glyph, Vector dialog type, Options tangent angle, and validation
(15 tests).
