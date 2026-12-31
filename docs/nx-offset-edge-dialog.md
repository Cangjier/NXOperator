# NX 2606 Offset Edge dialog objects

`op.open_offset_edge()` returns an `OffsetEdgeDialog` for the NX 2606
**Offset Edge** synchronous-modeling command (Home > Synchronous Modeling >
More > Edge > Offset Edge, also through the Ctrl+Space command search
`Offset Edge`). Every control is a real UI action: OCR finds labels and menu
windows, the pointer clicks them, and the keyboard enters values. No NX SDK is
used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_offset_edge()
dlg.select_type("Single Edge")
n = dlg.edge.select_at(812, 295)      # one real viewport pick -> 1
dlg.set_distance(6)                    # preview refreshes, command stays open
dlg.change_offset_face()               # cycle the adjacent face (Along Face only)
dlg.reverse()                          # Reverse Offset Direction icon
dlg.settings.expand()
dlg.settings.end_face_behavior.set_mode("Morph")
print(dlg.read_state())
dlg.show_result()
dlg.ok()                               # commits and closes
```

`open_offset_edge(op, timeout=20.0)` is also available at module level. The
dialog title is `Offset Edge`.

## Objects

### OffsetEdgeDialog (`dlg`)

| Object | Type | Methods / observed values |
| --- | --- | --- |
| `dlg.edge` | `TrimSelection` | `Select Edge (n)` row: `count()`, `activate()`, `select_at(x, y)`, `clear()`; `edge_count()` and `select_edge(x, y)` are shortcut methods |
| `dlg.method` / `dlg.offset_method` | `TrimChoice` | `Along Face` / `Along Plane of Edge`; `mode()`, `open_menu()`, `set_mode(name)`; `method_mode()` / `set_method(name)` on the dialog |
| `dlg.change_face` | `TrimRowButton` | `Change which Face the Edge is Offset Along`; `exists()`, `click()` (only Along Face); `change_offset_face()` reacts to its absence with a clear error |
| `dlg.reverse_direction` | `OffsetEdgeReverseDirection` | icon to the left of Distance; `click()`; `reverse()` |
| `dlg.distance` | `TrimValue` | numeric `Distance`, mm; `value()`, `set(v)`; `distance_value()` / `set_distance(v)` |
| `dlg.unit` | `OffsetEdgeUnit` | `value()` (`mm`), `open_menu()`, `choices()`; on an mm part the popup contains only `mm` |
| `dlg.settings` | `OffsetEdgeSettings` (`TrimFold`) | `expanded()`, `expand()`, `collapse()`; `end_face_behavior` (`TrimChoice`: Extend / Morph); `set_end_face_behavior(name)` |
| `dlg.preview` | `OffsetEdgePreview` (`TrimCheck`) | `checked()`, `toggle()`, `set_checked(bool)`; the box is 13 px from the dialog's left edge |
| `dlg.show_result_button` | `TrimRowButton` | `Show Result`; `show_result()` |
| `dlg.footer` | `OffsetEdgeFooter` | `ok(timeout=90)` waits until the dialog closes; `apply(settle=2.5)`; `cancel()`; convenience `dlg.ok()/apply()/cancel()` |
| `dlg.dialog_options` | `OffsetEdgeDialogOptions` | gear menu: `Offset Edge (Less)` / `(More)`, `Hide Collapsed Groups`, `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`; `open_menu()`, `save_favorite_as()`, `collapsed()`, `collapse()`, `expand()`, `reset()`, `help()`, `close_titlebar()`, `reset_titlebar()`, `help_titlebar()` |
| `dlg.hud` | `OffsetEdgeHud` (`TrimHud`) | five selection rules, popup filter menu, HUD Options |
| `dlg.read_state()` | method | dict: `edges`, `method`, `distance`, `preview`, `settings_expanded`, `hud_type`, and `end_face_behavior` when expanded |
| `dlg.alert_text()` | method | joins the current bottom-right NX Alerts text (known chain-planar messages included) |
| `dlg.capture(path)` | method | full-screen screenshot (default) or just the dialog (`full_screen=False`) |

### OffsetEdgeHud (`dlg.hud`)

`OFFSET_EDGE_SELECTION_TYPES` is the ordered five-item rule list:

1. `Single Edge`
2. `Connected Edges`
3. `Tangent Edges` (default)
4. `Feature Edges`
5. `Face Edges`

Methods: `line()`, `visible()`, `current()`, `open_filter_menu()` (reads the
owner-drawn popup **window**), `set_filter(name)` / `set_type(name)`,
`open_options(timeout=8)` / `options()`.

The HUD Options window is returned as `OffsetEdgeOptionsDialog` (a
`TrimOptionsDialog`):

| Object | Methods |
| --- | --- |
| `options.window` | the `Options` window (322 px wide) |
| `options.lines()` | OCR lines of the window |
| `options.chain_between_checked()` / `toggle_chain_between()` | `Chain Between` checkbox |
| `options.tangent_angle()` / `set_tangent_angle(value)` | `Tangent Angle (Degrees)`, default `0.5000` |
| `options.close()` | `Close` button |

### OffsetEdgeDialogOptions (`dlg.dialog_options`)

`OFFSET_EDGE_GEAR_ITEMS`:

```python
("Offset Edge (Less)", "Offset Edge (More)", "Save Favorite",
 "Save Favorite As...", "Collapse Dialog", "Reset", "Help")
```

`open_menu()` returns a `TrimMenu` whose `items` are the visible gear entries
(including `Hide Collapsed Groups` when collapsed groups exist). The menu
decodes the Less/More style flags, Save Favorite (disabled in the captured
state), Save Favorite As..., Collapse Dialog, Reset, and Help (F1).

`save_favorite_as()` opens the modal `Save Favorite As` window and returns an
`OffsetEdgeFavoriteDialog` (`TrimFavoriteDialog`): `set_name()`,
`set_description()`, `set_level()`, `ok()`, `cancel()`. The window title is
`Save Favorite As`; the dialog waits up to 10 s for it because NX creates it
asynchronously after the menu click. On Cancel, the Offset Edge dialog returns.

## Defaults and observed NX 2606 behaviour

The dialog is 322×337 px with Settings collapsed (right-docked at 1230,0 on the
1832×1026 layout):

* **Edge** — `Select Edge (0)`.
* **Offset** — `Method` = `Along Face`; `Change which Face the Edge is Offset
  Along` (disabled until a selection); `Distance` = blank (HUD shows 0);
  unit `mm`; icon for Reverse Offset Direction to the left of the field.
* **Settings** (collapsed) — `End Face Behavior` = `Extend`; `Preview` checked;
  `Show Result`.
* **Footer** — OK / Apply disabled until a valid edge selection; Cancel.

### Selection rules on a 80×60×30 mm block

| Rule | One click on the block | Count | Preview |
| --- | --- | --- | --- |
| Single Edge | top-back-left edge | 1 | valid |
| Connected Edges | same straight edge | 1 | valid; status says `Select start edge of connected chain` |
| Tangent Edges | same straight edge | 1 | valid |
| Feature Edges | edge, body face, or the `Block (1)` Part Navigator row | 0 on this single-block fixture | none; OK/Apply stay disabled |
| Face Edges | top face interior | 4 (closed face loop) | valid |

`Face Edges` selects the four boundary edges of the face as one closed loop;
the measurement HUD sits on the face. On a sharp rectangular block the
Connected/Tangent rules do not add neighbouring non-tangent edges.

### HUD Options

`...` opens a separate **Options** window with `Chain Between` (default off),
`Tangent Angle (Degrees)` (default 0.5000) and `Close`. The button is grey /
inactive in `Single Edge` mode and active in `Connected Edges` mode. Changing
angle to 2.5 and pressing Enter is accepted; closing returns to Offset Edge.

### Offset method, face, and direction

* `Along Face` — preview offsets along an adjacent face. `Change which Face...`
  (row and icon at the right) cycles the two candidate adjacent faces. The icon
  left of `Distance` reverses the offset direction.
* `Along Plane of Edge` — the `Change which Face...` row is removed; `Distance`
  and Reverse remain. NX validates planarity and may raise the Alerts toast
  `The edges must be planar to offset along plane of edge.` (the captured
  single block edge previewed when switched after a valid face state; the
  toast is transient and does not destroy the selection).
* `Distance` — entering a value and pressing Enter updates the live preview
  and on-screen measurement without closing the command. `Apply`/`OK` is the
  commit, not Enter.
* Unit dropdown — on the mm fixture its popup has only `mm`.

### Settings / preview

`Settings` expands to `End Face Behavior` with `Extend` (default) and `Morph`;
changing it redraws the preview. `Preview` off hides the preview graphics while
keeping selection and distance; checking it restores the preview. `Show Result`
keeps the preview visible after the click.

### Gear menu / favourites / collapse / reset

* The gear menu reads `Offset Edge (Less)`, `Offset Edge (More)`,
  `Hide Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help` (F1). `Offset Edge (More)` has the green
  check in the default state.
* `Save Favorite As...` opens `Save Favorite As` (Level User, Name,
  Description, OK/Cancel); Cancel returns to the Offset Edge dialog.
* `Collapse Dialog` leaves a 24 px title bar; double-clicking the title bar
  restores the 322×337 dialog (`dialog_options.expand()` does this).
* `Reset` clears the selection, restores `Tangent Edges` and `Along Face`,
  blanks Distance, collapses Settings, and restores Preview.
* `Help`/`F1` invokes NX help through the gear menu.

### Validation, Apply/OK, Undo

* Selecting all 12 block edges (Ctrl+A) raises the Alerts toast
  `The edges must form a single end-connected chain.` and shows a red/error
  preview rather than a valid imprint. Keep one connected chain or a closed
  face loop.
* `Apply` commits an `Offset Edge (2)` history feature, clears the selection
  (`Select Edge (0)`), keeps the dialog open and the distance/preview options
  available for another edge. `OK` commits and closes the dialog.
* `Cancel` discards the current preview, makes no feature, and closes the
  dialog.
* `Ctrl+Z` removes the last Offset Edge feature; repeated Undo removes earlier
  Offset Edge features in order. Part Navigator history names increment as
  `Offset Edge (2)`, `Offset Edge (3)`, ...

## Command-search note

On this NX 2606 machine the command-search popup for `Offset Edge` renders a
single exact command row at about y=91 below the `Commands` header, whereas
`NXOperator.search()` can OCR extra latent rows from the owner-drawn search
window. `OffsetEdgeDialog.open()` therefore locates the visible exact
`Offset Edge` row in a fresh full-screen OCR pass and clicks it, then waits for
the dialog window (about 3–4 s to appear). Do not click the search box itself
or rows from `search()` results blindly when using this command.

## Files

* `nxoperator/offset_edge.py` — implementation
* `tests/test_offset_edge.py` — offline object/state tests (13 tests)
* `scripts` and screenshot evidence are outside the library repository; this
  document is the package's API/behaviour reference.
