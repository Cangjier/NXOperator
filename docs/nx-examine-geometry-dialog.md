# NX 2606 Examine Geometry dialog objects

`op.open_examine_geometry()` returns an `ExamineGeometryDialog` for the NX 2606
**Examine Geometry** command (Analysis ribbon → Measure group → `More` →
`Examine Geometry`, or Ctrl+Space command search `Examine Geometry`). Every
control is a real UI action: OCR finds the label, the pointer clicks it and
the keyboard types values. No NX SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
eg = op.open_examine_geometry()
eg.objects.select_at(800, 300)                 # viewport face pick -> (1)
eg.objects.select_part_navigator_row(140, 340) # Part Navigator body row -> (2)
eg.checks.set_all()                            # 11 checks
eg.checks.tiny.set_checked(True)               # or one at a time
eg.checks.edge_smoothness.set_checked(True)
eg.criteria.distance.set(50)                   # Check Criteria
eg.criteria.angle.set(0.5)
eg.actions.examine()                           # run
eg.status("Tiny")                              # Passed | No Results | Highlight Results
eg.status("Smoothness", group="Edge Checks")
eg.highlight_results("Tiny")                   # highlight failing topology (red X / red edges)
eg.highlight_all(); eg.unhighlight_all()
eg.checks.clear_all()
eg.objects.deselect_at(800, 300)               # Shift+click drops one pick
eg.dialog_options.reset()                      # reset selection / checks / criteria / results
eg.actions.close()
```

## Objects

| Object | Methods |
| --- | --- |
| `eg.objects` | `row()`, `exists()`, `count()`, `activate()`, `select_at(x, y)`, `select_part_navigator_row(x, y)`, `deselect_at(x, y)` |
| `eg.checks` | `tiny`, `misaligned`, `data_structures`, `consistency`, `face_intersections`, `sheet_boundaries`, `face_smoothness`, `self_intersection`, `spikes_cuts`, `edge_smoothness`, `tolerances` — each `TrimCheck`: `checked()`, `toggle()`, `set_checked(bool)`, `enable()`, `disable()`, `exists()`, `group()`; plus `items()`, `by_name(name, group=None)`, `checked()` (dict), `any_checked()`, `set_all()`, `clear_all()` |
| `eg.object_checks` / `eg.body_checks` / `eg.face_checks` / `eg.edge_checks` | `header()`, `collapsed()`, `collapse()`, `expand()`, `toggle()` |
| `eg.criteria` | `distance` / `angle` (`ExamineGeometryValue`: `value()`, `set(v)`, `set_number(...)`), `values()`, `reset()` |
| `eg.actions` | `button()`, `examine()`, `close()` |
| `eg.dialog_options` (alias `eg.options`) | `open_menu()` → `TrimMenu` (`.items`, `.choose(text)`, `.close()`), `less()`, `more()`, `reset()`, `collapse()`, `expand()`, `collapsed()`, `save_favorite_as()`, `help()` |
| dialog | `exists()`, `refresh()`, `focus()`, `lines()`, `text()`, `find(needle)`, `window`, `collapsed()`, `close()` / `cancel()` |
| results | `check_rows()` (list of `{group, header, name, occurrence, checked, status}`), `status(name, group=None)`, `statuses()`, `highlight_results(name, group=None)`, `highlight_all()`, `unhighlight_all()` |
| alerts | `has_alert()`, `alerts()`, `alert_windows()`, `dismiss_alert()` |

## Observed NX 2606 behaviour

* **Dialog** — 322 px wide right-docked window at `(1230, 0)` on a 1832x1026
  screen; default height 844 px, 847 px once Post Check Status texts are shown,
  785 px with Object Checks collapsed, 24 px when collapsed to the title strip.
  `Close` is the only footer button (no OK / Apply); the command never modifies
  the part.
* **Selection** — `Select Object (n)`; viewport picks report `Face selected`
  in the status bar, Part Navigator body rows report `Solid Body selected`.
  The row is orange with a red `*` when armed and green when it holds picks.
  Shift+click a picked face removes it; gear `Reset` clears everything.
* **Checks** (11) — Object Checks: Tiny, Misaligned · Body Checks: Data
  Structures, Consistency, Face Intersections, Sheet Boundaries · Face Checks:
  Smoothness, Self-Intersection, Spikes/Cuts · Edge Checks: Smoothness,
  Tolerances. `Set All` / `Clear All` toggle them; the left column is
  "Checks to Perform" before a run and "Results to Highlight" afterwards.
* **Check Criteria** — `Distance` default 0.0100, `Angle` default 0.5000.
  Numeric fields accept double-click + Home/Shift+End/Delete + typing + Enter.
  A non-numeric entry (`abc`) opens the modal **Input Validation** window
  (`Incorrect value in Distance: abc  Replacing with the value: <old>`); an
  empty / invalid value raises the **Alerts** popup
  (`Distance must be greater than or equal to zero.`).
* **Run** — `Examine Geometry` stays disabled until an object is selected and
  a check is on. After the run the dialog grows to 847 px, the checked
  topology is shown green, and the right column shows `Passed` / `No Results`
  for every performed check or a `Highlight Results` control when the check
  found topology to highlight (e.g. Tiny with Distance 100). `Highlight
  Results` turns the failing edges/vertices red with red X markers;
  `Highlight All` / `Unhighlight All` appear next to `Set All` / `Clear All`.
* **What is checked** — selecting solid bodies runs Object + Body checks and
  reports `No Results` for Face / Edge checks; selecting faces runs all
  groups (body checks report `No Results`); selecting edges runs the Edge
  group.
* **Gear menu** — `Examine Geometry (Less)`, `Examine Geometry (More)`,
  `Dialog Options`, `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`,
  `Reset`, `Help  F1`. `Less` merges `Objects to Examine` into the selection
  row; `More` restores the grouped layout. `Collapse Dialog` shrinks the
  window to a 24 px strip; double-click the strip to expand.
* **Reset** — restores `Distance` / `Angle` defaults, clears the selection,
  unchecks every check and removes Post Check Status texts and highlights
  (the reset is applied asynchronously, a few seconds after choosing it).
* **Group headers** — clicking `Object Checks / Post Check Status`, `Face
  Checks / Post Check Status` … collapses / expands that group; collapsing
  never clears results.
