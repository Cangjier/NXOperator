# NX 2606 Law Extension dialog objects (`nxoperator.law_extension`)

`Law Extension` (规律延伸) creates a law-controlled surface extension from a
base curve / base face (Face mode) or from a base curve and a reference vector
(Vector mode).  NX 2606 opens it from the Ctrl+Space command search
(`Law Extension` -> Commands) or from Surface > Base > More.  The command is
also listed in Discovery Center with the description *"Creates a
law-controlled extension from a base sheet, dynamically or based on laws for
distance and angle."*

The dialog is a 322 px wide docked panel at the right edge of the screen
(1832x1026 layout).  Everything below is real UI input (OCR + pointer /
keyboard); no NX SDK is used.

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
le = op.open_law_extension()                 # Ctrl+Space -> Law Extension
le.state()                                   # OCR snapshot of the controls

le.select_curve(800, 384)                    # Select Curve (1)
le.select_face(800, 300)                     # activates Select Face row, picks
le.length.value.set(20)                      # Length Law Constant = 20 mm
le.angle.value.set(45)                       # Angle Law Constant = 45 deg
le.angular_correction.set_checked(True)
le.side.fold.expand()
le.side.option.set("Symmetric")
le.settings.expand()
le.settings.values()                         # check boxes + G0/G1 tolerance
le.footer.preview_off()
le.footer.preview_on()
le.footer.show_result()
le.footer.apply()                            # feature created, dialog stays
le.footer.ok()                               # feature created, dialog closes
le.footer.cancel()
```

The module is exported from `nxoperator` (`LawExtensionDialog`,
`LAW_EXTENSION_*` constants, `open_law_extension`) and through
`NXOperator.open_law_extension()`.

## Dialog layout (NX 2606, English UI)

| Area | Controls | Object |
| --- | --- | --- |
| Top combo | `Face` / `Vector` (+ `Show Shortcuts`) | `le.object_type` (`mode()`, `set()`, `open_menu()`) |
| Curve | `Select Curve (n)`, curve-rule HUD, `...` Options | `le.curve`, `le.hud` |
| Face (Face mode) | `Select Face (n)`, `Reverse Direction` | `le.face`, `le.reverse_direction` |
| Reference Vector (Vector mode) | `Specify Vector` (inline vector dial, Inferred Vector) | `le.vector` |
| Length Law | Law Type + law-specific fields | `le.length` |
| Angle Law | Law Type + law-specific fields, `Angular Correction`, `Reset` | `le.angle`, `le.angular_correction`, `le.angle_reset` |
| Side | `Extension Side`: One-sided / Symmetric / Asymmetric | `le.side.option` |
| Spine | `Method`: None / Curve / Vector (+ `Select Curve (n)` or `Specify Vector`) | `le.spine.method`, `le.spine.curve`, `le.spine.vector` |
| Miter | `Method`: None / Sharp / Blend | `le.miter.method` |
| Settings | 4 check boxes, Tolerance G0 (Position) / G1 (Tangent) | `le.settings` |
| Footer | `Preview`, `Show Result`, `OK` / `Apply` / `Cancel` | `le.footer` |
| Title bar | gear menu, `?` Help, `X` Close | `le.dialog_options` |

### Top combo - Face / Vector

* `Face` (default): the extension starts tangent to the selected base face;
  `Select Face (n)` and `Reverse Direction` belong to the `Face` group.
* `Vector`: the `Face` group is replaced by `Reference Vector` with a single
  `Specify Vector` row; the `Angular Correction` check box is not shown.
  Clicking the row (or the `...` icon) arms the in-viewport vector dial:
  the status bar prompts `Select objects to infer vector` and a vector widget
  appears at the section handle.  Clicking the widget's Z arrow records an
  inferred vector (`Inferred Vector - vector direction of Z-axis`); the row
  shows the lightning icon highlighted and `OK` / `Apply` become enabled.
  Clicking `...` or the lightning icon re-arms the same pick.  The `X` icon
  clears the vector.

### Curve / Face selection rows

A row must be active (orange highlight) before the viewport pick.  Selecting
the curve does not automatically activate `Select Face`: click the
`Select Face` row first (the wrapper's `select_face` does this).  A click in
empty viewport space clears the active selection row (`Select Curve (0)`).
`Reverse Direction` is greyed until a base face is selected and is enabled
once `Select Face (n)` is set.

`le.select_curve(x, y)` picks directly when the Curve row is already the
active picker (after open / Reset) and only clicks the row first when the
pick does not register; `le.select_face(x, y)` always activates the Face row
first.  `le.curve.select_at(x, y)` / `le.face.select_at(x, y)` return the new
count.  NX 2606 shows no clear `X` on either row (the boxed crossed-arrow
button under the Face row belongs to `Reverse Direction`; the cube/curve
buttons are type icons); `le.clear_curve()` and `le.clear_face()` therefore
use gear > `Reset`, which empties both rows and restores the law defaults
(The Reset repaint may lag: the preview disappears first, the row labels a
moment later).  `le.reverse_face()` toggles `Reverse Direction`.

The row's right-hand icons are at fixed offsets from the dialog edge:
`X` (clear) at width-100, the type icon at width-58 (Vector row: `X`,
Inferred Vector `...`, lightning).

### Curve-rule HUD

With `Select Curve` active, a toolbar floats over the viewport:
`Tangent Curves` combo (default) + three curve-intent icons + `...`.

* `le.hud.rule()` - reads the current rule.
* `le.hud.open_rule_menu()` - returns the popup (`TrimMenu`).
* `le.hud.set_rule(name)` - picks one of `Single Curve`, `Connected Curves`,
  `Tangent Curves`, `Feature Curves`, `Face Edges`, `Sheet Edges`,
  `Body Edges`.
* The `...` button opens an `Options` window:
  `opts = le.hud.open_options()`; `opts.text()` returns the OCR text
  (`Chain Between`, `Tangent Angle (Degrees)`, `0.5000`, `Close`);
  `opts.close()`.

### Length Law / Angle Law

`Law Type` choices (both groups): `Constant`, `Linear`, `Cubic`,
`By Equation`, `By Law Curve`, `Multi-transition`.  The menu also carries
`Show Shortcuts` (or `Hide Shortcuts` when active).  With shortcuts shown the
combo becomes a row of law-type icons (Constant, Linear, Cubic, fx equation,
+ dropdown arrow) and the law-specific inline fields appear:

| Law Type | Inline fields / rows | Notes |
| --- | --- | --- |
| Constant | `Value` + unit | Length 10 mm, Angle 90 deg by default |
| Linear | `Start`, `End` | both 10 by default; fields only shown with shortcuts |
| Cubic | (none) | icon row only; preview uses the default cubic shape |
| By Equation | `Parameter` (`t`), `Function` (`ft` by default -> invalid, OK disabled) | enter a valid function e.g. `10`, `10*t` |
| By Law Curve | `Select Law Curve (n)`, `Select Base Line (n)`, `Reverse Direction` | required selection; OK disabled until set |
| Multi-transition | `Specify New Location` pick row (with `...` / lightning / dropdown icons), collapsible `Values along Spine` | OK/Apply enabled immediately |

Object access:

```python
le.length.set_type("Linear")
le.length.toggles.show_shortcuts()
le.length.start.set(10)
le.length.end.set(30)
le.length.type_menu()             # raw popup when it must be left open
le.length.value.value()           # None when the field is not shown
```

The Angle Law adds `Angular Correction` (unchecked by default; changes the
preview) and the `Reset` icon button (`le.angle_reset.click()`), which
restores the law defaults (Reset exists in both law groups' title-bar gear
menu as well).  `Law Extension` is rendered in the viewport as an orange
preview when `Preview` is checked; with `Preview` off the orange preview
disappears.  `Show Result` previews the committed result colour.

Changing the top combo to `Vector` keeps the selected curve and the law
values; changing back to `Face` requires selecting the base face again.

### Side

`Extension Side` values: `One-sided` (default), `Symmetric`, `Asymmetric`.
The dialog adds no extra fields for Symmetric/Asymmetric; only the preview
changes (extension on both sides of the base curve for Symmetric, two
independent sides for Asymmetric).  Menu: `One-sided`, `Symmetric`,
`Asymmetric`, `Show Shortcuts`.

### Spine

`Method`: `None` (default), `Curve`, `Vector` (+ Show Shortcuts).

* `Curve` adds a `Select Curve (n)` row in the Spine group.
* `Vector` adds a `Specify Vector` row (same inferred-vector pick as the
  Reference Vector row).

### Miter

`Method`: `None`, `Sharp`, `Blend` (default `Blend`).  Affects corners when
several curves are selected; no extra fields.

### Settings

`Project Curve onto Face` (checked by default), `Merge Faces if Possible`
(unchecked), `Lock End Length/Angle Handles` (greyed unless a non-constant
law is shown?), `Advanced Curve Fit` (unchecked).  `Tolerance` lists
`G0 (Position)` 0.010 mm and `G1 (Tangent)` 0.500 deg.

```python
le.settings.expand()
le.settings.values()
# {'project_curve_onto_face': True, 'merge_faces_if_possible': False,
#  'lock_end_handles': False, 'advanced_curve_fit': False,
#  'g0_position': 0.01, 'g1_tangent': 0.5}
le.settings.project_curve.set_checked(False)
le.settings.merge_faces.set_checked(True)
le.settings.g0.set(0.02)
le.settings.collapse()
```

### Footer, gear menu, title bar

`Preview` is a check box (checked by default): `le.footer.preview_enabled()`,
`toggle_preview()`, `preview_on()`, `preview_off()`.  `Show Result` is the
magnifier button (`le.footer.show_result()`).  `OK` (may be OCR'd as `OK >`,
`< OK >` or `OK »`), `Apply`, `Cancel` are handled by
`le.footer.ok()` / `apply()` / `cancel()` (`buttons()` returns the OCR text
of the three).  `OK` creates the feature and closes the dialog; `Apply`
creates the feature and leaves the dialog open for the next one; `Cancel`
closes without creating.

Gear menu (`le.dialog_options.items()`):

* `Law Extension (Less)` / `Law Extension (More)` - dialog style (these live
  under the `Dialog Options` hover submenu in NX 2606);
* `Hide Collapsed Groups` (toggles to `Show Collapsed Groups`);
* `Save Favorite`, `Save Favorite As...`;
* `Collapse Dialog`, `Reset`, `Help` (F1).

`TrimDialogOptions` helpers inherited by `LawExtensionDialogOptions`:
`open_menu()`, `toggle_collapsed_groups()`, `save_favorite()`,
`save_favorite_as()`, `collapsed()`, `collapse()`, `expand()`, `reset()`,
`help()`, `close_titlebar()`, `help_titlebar()`, `reset_titlebar()`.  The
title bar also has `?` Help and `X` Close buttons; the `Reset` circle icon
at the right end of the Angle Law group is `le.angle_reset`.

## Observed behaviour notes (NX 2606, 1832x1026, English UI)

* Opening the command through the Ctrl+Space popup: click the **Commands**
  row named `Law Extension`; pressing Enter or invoking the first search
  action can land in `Discovery Center` instead.
* NX remembers the last-used top combo: the next command opens in `Vector`
  mode with the `Face` group absent and `Angular Correction` missing.  The
  wrapper's `select_curve`/`state()` tolerate it; set `le.set_mode("Face")`
  explicitly for a deterministic Face-mode capture.  `Dialog Options > Reset`
  resets the law values/selections but not the top combo.
* NX also remembers the Settings check boxes (and whether Settings was
  expanded) between sessions; when `Advanced Curve Fit` is checked it reveals
  `Method` (Degree and Segment / etc.), `Degree` and `Segments` fields inside
  the Tolerance area.  `state()`/`settings.values()` read the current values;
  force the desired state explicitly for repeatable captures.
* `Apply` updates the model immediately (the preview becomes the committed
  surface) and leaves the dialog open with the selections intact; `OK`
  confirms and closes the dialog, after which the Part Navigator lists the
  new `Law Extension (n)` feature.  Screenshots are taken after a short wait
  because the Part Navigator row can lag the model update.
* The `Values along Spine` sub-group lives inside a law group (no fixed
  child-key set); `le.length.values_along_spine.click()` toggles it directly.
* Selecting `By Equation` leaves `Function = ft`, which is not valid, so
  `OK`/`Apply` stay greyed until a function such as `10*t` is typed.
* `By Law Curve` requires `Select Law Curve` (the base line is optional and
  only enabled after the law curve is chosen).
* Face selection: clicking the `Select Face` row is mandatory (`Select Face`
  is red and inactive while only the curve is selected); an empty viewport
  click clears just the active selection row.
* `Values along Spine` (Multi-transition) and `Tolerance` are collapsible
  sub-groups inside their parent group; the fold headers are part of the
  parent range.
* OCR merges several check-box labels with a leading `]` or `☑` mark when
  they are checked; the wrapper's `checked()` handles both mark and pixel
  sampling.
* `Lock End Length/Angle Handles` was greyed out while no non-constant law
  was active; the wrapper raises if a check box does not change state.

## Verification

* Offline tests: `python -m unittest tests.test_law_extension` (16 tests:
  constants, group scoping with duplicate `Law Type`/`Value`/`Method`
  labels, default values, Settings, footer OCR decorations, menu clicks,
  field typing).
* Real NX 2606 smoke (`law-extension-manual/tools/smoke.py`): open via
  Ctrl+Space, read `state()`, select curve + face (counts 1/1), expand Side/
  Miter/Settings and read values, HUD rule `Tangent Curves`, nine gear menu
  items, Cancel.  Creation verified with Face + Constant (Law Extension (3),
  LAWEXT in Part Navigator) and Vector mode with inferred Z-axis.
