# NX 2606 Simple Interference dialog objects

`op.open_simple_interference()` returns a `SimpleInterferenceDialog` for the
NX 2606 **Simple Interference** command. On this build the command is reached
through the command search (`Ctrl+Space`, `Simple Interference`); the search
lists it as `In Commands > Modeling`. Every control is a real UI action: OCR
finds the label, the pointer clicks it and the keyboard types values. No NX
SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
check = op.open_simple_interference()
check.resulting.set_mode("Interference Body")   # or Highlighted Face Pairs
check.first_body.select_at(760, 560)            # Select Body (n)
check.second_body.select_at(1130, 600)          # auto-advance happens anyway
check.footer.ok()                               # create the body and close
```

```python
# Visual-only check: face pairs are highlighted, OK/Apply stay disabled
check.resulting.set_mode("Highlighted Face Pairs")
check.faces.set_mode("First Pair Only")         # or Cycle Through All Pairs
check.first_body.select_at(760, 560)
check.second_body.select_at(1130, 600)
# a non-interfering pair raises the modal message
box = check.wait_message()
if box is not None:
    print(box.text())        # There are no interfering faces.
    box.ok()
check.footer.cancel()
```

## Objects

| Object | Methods |
| --- | --- |
| `check.first_body` | First Body `Select Body (n)` row: `row()`, `count()`, `label_text()`, `activate()`, `select_at(x, y)`, `clear()`, `row_count()` |
| `check.second_body` | Second Body `Select Body (n)` row, same methods |
| `check.resulting` | `TrimChoice`: `value()`, `mode()`, `open_menu()`, `set_mode("Highlighted Face Pairs" / "Interference Body")` |
| `check.faces` | `TrimChoice`: `value()`, `mode()`, `open_menu()`, `set_mode("First Pair Only" / "Cycle Through All Pairs")`; only present for Highlighted Face Pairs |
| `check.faces_available()` | whether the `Faces to Highlight` row is currently offered |
| `check.resulting_mode()` / `check.set_resulting(name)` | shorthand for the Resulting Object dropdown |
| `check.footer` | `ok()`, `apply()`, `cancel()` |
| `check.message()` / `check.wait_message(timeout)` | the modal `There are no interfering faces.` box (`text()`, `ok()`, `close()`) or `None` |
| `check.dialog_options` | `open_menu()`, `set_style("Less"/"More")`, `save_favorite()`, `save_favorite_as()`, `collapse()`, `expand()`, `reset()`, `help()`, `close()` |

## Observed NX 2606 behaviour

* **Entry** - command search `Simple Interference`; no ribbon button is shown
  in the Modeling or Analysis tab of this build.
* **Layout** - 322 px wide docked dialog at the right edge (1832x1026
  screen): First Body, Second Body, Interference Check Results (Resulting
  Object, Faces to Highlight), then OK / Apply / Cancel. Dialog height is
  328 px with the Faces row and 301 px for Interference Body.
* **Selection** - each row is `Select Body (n)` with a single-body pick.
  Picking the first body advances the command to Second Body; the status bar
  shows `Select first body` / `Select second body`. The rows keep a green
  check when satisfied; Escape cancels the current selection step.
* **Resulting Object** - `Highlighted Face Pairs` (default) or
  `Interference Body`. The dialog remembers the last choice between
  invocations.
* **Faces to Highlight** - `First Pair Only` / `Cycle Through All Pairs`.
  The row exists only while Resulting Object is `Highlighted Face Pairs`;
  with `Interference Body` it disappears and the dialog shrinks by 27 px.
* **OK / Apply** - disabled for `Highlighted Face Pairs` (the highlight is
  the result); enabled for `Interference Body` after both bodies are picked.
  OK closes the dialog and creates the interference body; Apply creates the
  body and keeps the dialog open with the picks cleared.
* **No interference** - a modal window titled `Simple Interference` with
  `There are no interfering faces.` and an OK button.
* **Title-bar gear menu** - `Simple Interference (Less)`,
  `Simple Interference (More)`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help` (F1). Less/More switch the row
  presentation; Reset restores Resulting Object = `Highlighted Face Pairs`
  and Faces to Highlight = `First Pair Only`. The command remembers the last
  Resulting Object and the body picks between invocations. Help opens the NX
  help; the title bar also has `?` and `X`.
