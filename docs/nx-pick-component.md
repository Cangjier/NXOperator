# NX 2606 pick component (selection row + selection HUD) as objects

`nxoperator.pick` wraps the reusable **pick component** that NX uses in every
command dialog that selects objects: Extrude / Revolve (`Select Curve`),
Unite / Subtract / Intersect (`Select Body`), face collectors, vector rows and
so on. It was validated on Siemens Designcenter / NX 2606 (1832x1026) against
Extrude, Revolve, Unite and Subtract.

The module is pure UI automation: OCR finds the row and the HUD labels, real
pointer and keyboard events drive them, and no modeling SDK is imported.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
extrude = op.open_extrude()
section = op.pick_component("Select Curve", window=extrude.window)
section.count()                  # picked curves shown as Select Curve (n)
section.activate()               # orange row + floating viewport HUD
section.select_at(933, 509)      # plain viewport click -> count + 1
section.hud().current()          # "Infer Curves"
section.set_rule("Single Curve")
section.deselect_at(933, 509)    # Shift+click -> count - 1
section.clear()                  # empty viewport click -> 0

body = op.pick_component("Select Body", window=op.open_unite().window)
body.hud().rules()               # ["Single Body", "Feature Bodies", "Bodies in Group"]
opts = body.hud().options()      # HUD "..." window
opts.texts()                     # ["Chain Between", "Tangent Angle (Degrees)", "0.5000"]
```

![Extrude Select Curve row and HUD](images/nx-pick-component-row.png)

## Objects

| Object | Methods |
| --- | --- |
| `op.pick_component(label, window=...)` -> `PickComponent` | row object for any `Select ... (n)` row; `label` is the prompt without the count |
| `op.pick_rows(window=...)` | every visible `Select ... (n)` row with `text`, `count`, `x`, `y`, `width`, `height` |
| `PickComponent` | `exists()`, `row()`, `rows()`, `prompt()`, `count()`, `is_set()`, `status()`, `is_active()`, `background()`, `activate()`, `select_at(x, y)`, `deselect_at(x, y)`, `toggle_at(x, y)`, `clear(point=...)`, `hud()`, `rule()`, `set_rule(name)` |
| `PickComponent.hud()` -> `PickHud` | `visible()`, `current()`, `open_menu()`, `rules()`, `close_menu()`, `set_rule(name)`, `options()`, `collapsed()`, `expand()` |
| `PickHud.options()` -> `PickOptionsDialog` | `lines()`, `texts()`, `set_tangent_angle(value)`, `close()` |

`clear()` clicks empty viewport space (default `(330, 760)` on the recorded
1832x1026 layout; pass `point=(x, y)` to change it). It clears the row that is
active - exactly what NX does - and leaves the other rows alone.

## Behaviour recorded on NX 2606

### The row

* The row shows a leading state mark: a red `*` / `✗` while the required
  prompt is empty, a green `✓` once an object is selected.
* The prompt carries the picked count in parentheses: `Select Curve (0)`,
  `Select Curve (3)`, `Select Body (1)`.
* The row's tail buttons belong to the command, not to the widget:
  Extrude/Revolve sections have **Edit Section** (pencil) and **Curve Rule**
  (curve + arrow); body rows have only the curve/body rule button.
* Clicking the row makes the whole row orange (`#f0c3a5`) and arms the
  viewport for that row. The status bar restates the row prompt
  (`Select curves for section`, `Select target body`, ...).
* Clicking any other dialog control (a value field, a checkbox) turns the row
  white again and disarms the viewport. Only one row of a dialog is active at a
  time.
* When a required row becomes satisfied, NX automatically activates the next
  required pick row (Extrude Section -> Direction `Specify Vector`; Unite
  Target -> Tool).

### Picking

* A plain viewport click adds the hit object to the active row and increments
  the count (`0 -> 1`). With the `Infer Curves` rule one click can add a whole
  connected/feature curve chain (the count jumped `1 -> 5 -> 7` in the
  recorded Extrude session).
* `Shift+MB1` on an already selected object removes it (Unite tool row
  `1 -> 0`). The deselect happens on the active row.
* Clicking empty viewport space clears the **active row's** selection. In
  Unite, clicking empty space cleared Tool (`1 -> 0`) while Target stayed `1`;
  in Extrude it cleared the section (`3 -> 0`).
* Selecting from the Part Navigator (a sketch row / a feature row) is another
  entry into the same active row; the row count and the orange highlight
  follow it.

### The HUD

![HUD rule menu on the Extrude section](images/nx-pick-component-hud.png)

* While a row is active, NX shows a floating HUD near the selection: rule
  combo, a quick toggle icon, `...` (options) and a caret.
* The caret collapses the HUD to a small curve badge (the
  `UG_DM_MINIBAR` window) at the same spot; clicking the badge expands it
  again. Moving the cursor away also collapses it.
* The rule combo opens the rule list of the row's kind:
  * curve: `Single Curve`, `Connected Curves`, `Tangent Curves`,
    `Feature Curves`, `Face Edges`, `Sheet Edges`,
    `Region Boundary Curves`, `Curves in Group`, `Infer Curves`;
  * body: `Single Body`, `Feature Bodies`, `Bodies in Group`;
  * face: `Single Face`, `Tangent Faces`, `Adjacent Faces`, `Feature Faces`,
    `Body Faces`, `Region Faces`, `Tangent Region Faces`.
* The `...` button opens the `Options` window with `Chain Between` and
  `Tangent Angle (Degrees)` (NX default `0.5000`) and a `Close` button.

![Auto advance after the Extrude section is satisfied](images/nx-pick-component-autoadvance.png)

## Notes and limits

* The row is found by OCR; the dialog can be docked anywhere, the HUD can sit
  anywhere in the viewport. Pass the command dialog's `window` so the row
  lookup is scoped to the dialog.
* `is_active()` samples the row band of the saved screenshot for the orange
  active colour; the HUD rule is detected among the known rule labels.
* `deselect_at()` uses the NX Shift+click gesture; `select_at()` also accepts
  multi-pick rules, so compare the count rather than assuming a single object.
* `set_rule()` drives the combo with `Home` / `Down` / `Enter`, which works for
  the rule list regardless of the popup position.

## Evidence

The NX 2606 pick-component manual (screenshots and report) is published as
`nx-pick-component-manual.zip` on the `nx` release of
[Cangjier/ai-cad](https://github.com/Cangjier/ai-cad/releases/tag/nx), the
AI-CAD comparison as `ai-cad-pick-component-manual.zip` on the `ai-cad`
release, and the raw comparison evidence under
`evidence-pick-component-work3-20261228`.
