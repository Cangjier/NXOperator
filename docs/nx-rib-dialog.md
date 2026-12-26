# NX 2606 Rib dialog objects

`op.open_rib()` returns a `RibDialog` for the NX 2606 **Rib** command
(`Ctrl+Space` → `Rib`, or Insert → Design Feature → Rib).  The command adds a
thin-walled rib / rib network to a solid body by extruding an intersecting
planar section.  Every action is real pointer / keyboard input located through
OCR; there is no NXOpen / journal path.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
rib = op.open_rib()

rib.target.select_at(600, 500)          # one solid body
rib.section_select_curves()              # right Section intent: existing curves
rib.section.select_at(900, 340)          # one or more coplanar curves
rib.walls.set_mode("Parallel to Section Plane")
rib.walls.reverse_side()
rib.thickness.set(3)
rib.combine.set_checked(False)
rib.cap.expand()
rib.cap.geometry.set_mode("From Section")
rib.cap.offset.set(5)
rib.draft.expand()
rib.draft.angle.set(2)
rib.footer.preview()
rib.footer.ok()
```

## Dialog layout (observed on NX 2606, 1832×1026)

| Group | Control | Object |
| --- | --- | --- |
| Target | `Select Body (n)` | `rib.target` (`count`, `select_at`, `clear`) |
| Section | `Select Curve (n)` and its two intent buttons | `rib.section`; `rib.section_select_curves()` (curve icon), `rib.section_sketch()` (sketch-pencil icon) |
| Walls | `Perpendicular to Section Plane` / `Parallel to Section Plane` | `rib.walls.set_mode(...)`, `.perpendicular()`, `.parallel()`, `.mode()` |
| Walls | `Reverse Rib Side` | `rib.walls.reverse_side()` (only enabled for Parallel) |
| Walls | `Dimension` dropdown: `Symmetric` / `Asymmetric` | `rib.dimension` (`mode`, `set_mode`; Asymmetric only for a single curve) |
| Walls | `Thickness` | `rib.thickness.set(value)`, `.value()` |
| Walls | `Combine Rib with Target` checkbox (checked by default) | `rib.combine` (`checked`, `set_checked`) |
| Cap | `Geometry` dropdown: `From Section` / `From Selected`; `Offset` | `rib.cap` (fold; `expand`, `collapse`, `expanded`), `rib.cap.geometry`, `rib.cap.offset` |
| Cap | From Selected exposes the face / datum plane selection row | `rib.cap.face` |
| Draft | `Draft` dropdown: `None` (default) / `From Cap`; `Angle` (0..89) appears only after `From Cap` | `rib.draft` (fold), `rib.draft.draft_type`, `rib.draft.angle` |
| Footer | `Preview`, `Show Result`, `OK`, `Apply`, `Cancel` | `rib.footer` (`preview_enabled`, `toggle_preview`, `show_result`, `ok`, `apply`, `cancel`) |
| Title bar | Rib (Less)/(More), Dialog Options, Save Favorite, Save Favorite As…, Collapse Dialog, Reset, Help, Help(F1), Close | `rib.dialog_options` (`open_menu`, `collapse`, `expand`, `reset`, `help`, `close`, `close_titlebar`, `reset_titlebar`) |
| Viewport HUD | body rule `Single Body`, Feature Curves rule | `rib.hud` (`body_rule`, `set_body_rule`, `feature_curves`, `open_feature_curves`) |

## Observed behaviour

- The Rib dialog is docked on the right (322 px wide).  Opening the command from
  command search leaves `Target` empty; selecting a body fills
  `Select Body (1)` and makes the Section row active with the prompt
  `Select planar face to sketch, or select curves for section` and the
  **Feature Curves** HUD.
- The Section row has two intent buttons: the sketch-pencil icon starts the
  **Sketch Section** workflow (a new sketch is created; `Finish` returns to
  Rib), while the curve icon selects existing coplanar curves.  The active
  intent is highlighted orange; clicking the active icon again toggles it off
  (a curve pick then opens a fresh Sketch Section).  `section_select_curves()`
  and `section_sketch()` sample the icon background and only click when the
  wanted intent is not active; `section_intent()` reports `curve` / `sketch`.
- `Cap` and `Draft` are collapsible groups and apply only with
  **Perpendicular to Section Plane** walls.  `Reverse Rib Side` and
  **Parallel to Section Plane** are available for a single curve chain.
- `Draft` defaults to `None`; selecting `From Cap` reveals the `Angle` field.
- `Combine Rib with Target` is a 24 px-indented checkbox in this dialog;
  `RibCheck` clicks that glyph (the generic `TrimCheck` calibration missed it).
- `Preview` is checked by default; `Show Result` is a footer button.
- With a section plane that does not meet / cap the target body NX shows a
  modal `Rib` message box:
  `The target cannot properly cap the open profile smart volume.`
  (`rib.message()` returns it, `rib.dismiss_message()` clicks OK).  For an open
  section the profile ends must intersect or be capped by the target; a section
  plane that cuts the target walls (for example the inside of a U-channel) is
  the reproducible configuration.

## Method summary

- `RibDialog.open(op)` / `op.open_rib()` — open or attach to the dialog.
- `exists()`, `refresh()`, `focus()`, `read_lines()`, `lines()`, `text()`,
  `status()`, `close()`.
- `select_target(x, y)`, `select_section(x, y)`,
  `section_select_curves()`, `section_sketch()`.
- `message()`, `dismiss_message()`.
- `walls`, `dimension`, `thickness`, `combine`, `cap`, `draft`, `footer`,
  `hud`, `dialog_options`.

All labels are read through OCR; coordinates are screen pixels on the
1832×1026 layout used by the tests.
