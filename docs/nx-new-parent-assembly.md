# NX 2606 New Parent Assembly（新建父装配）

`nxoperator.assembly.NewParentAssembly` wraps the NX 2606 **Assemblies > Base >
New Parent Assembly** command as an object.

Unlike the other command wrappers this command has **no dialog**. One click
performs the whole operation:

1. creates a new parent assembly part (`assembly1.prt` in a clean session),
2. adds the **displayed part** to it as a single component on its original
   layers,
3. makes the new parent the displayed part and leaves all part tabs open.

The status bar reports `Displayed part successfully added on original layer`.
Invoking the command again on the new parent wraps it in `assembly2.prt`, and
so on; the Assembly Navigator shows the nested chain.

## API

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
cmd = op.open_new_parent_assembly()        # clicks the ribbon command once
print(cmd.created)                         # assembly1.prt
print(cmd.result.status)                   # Displayed part successfully added on original layer
print(cmd.result.to_dict())
```

`op.open_new_parent_assembly()` returns a `NewParentAssembly` object after the
command has run. The class can also be used step by step:

```python
from nxoperator.assembly import NewParentAssembly

cmd = NewParentAssembly(op)                # only wraps the command
before = cmd.tabs()                        # ('nx_new_parent_manual.prt',)
result = cmd.run()                         # clicks Entry, waits for the new tab
result.created                             # 'assembly1.prt'
cmd.run()                                  # stack another parent -> assembly2.prt
```

### Objects and methods

| Object / method | Meaning |
| --- | --- |
| `cmd.tabs()` | The open `*.prt` tabs under the ribbon, left to right. OCR drops a leading prefix on a narrow tab (`anual.prt`); the comparison tolerates that. |
| `cmd.status()` | The status-bar sentence after the operation. |
| `cmd.run()` / `cmd.invoke()` | Activate Assemblies, click the command, wait for the new part tab, read the status. Returns `NewParentAssemblyResult`. |
| `cmd.result` | `NewParentAssemblyResult(previous, tabs, created, status)` of the last run. |
| `cmd.previous` / `cmd.created` | Tabs before the run and the newly created `assembly<N>.prt`. |
| `NewParentAssembly.open(op)` | Construct, run and return the finished object (what `op.open_new_parent_assembly()` calls). |
| `op.open_new_parent_assembly(settle=..., timeout=...)` | NXOperator convenience hook. |

The helper first finds the **Assemblies** tab. When the add-on application is
not enabled yet, it opens the title-bar application dropdown, ticks the
Assemblies check box (about 40 px left of the label), dismisses the dropdown
and activates the Assemblies ribbon tab. When the command is not found on the
ribbon it falls back to the Ctrl+Space command search (which lists
`New Parent Assembly` under *Commands*).

## Entry points observed in NX 2606

* **Ribbon**: `Assemblies` tab > `Base` group > `New Parent Assembly`. Clicking
  it runs the command immediately; there is no OK/Apply/Cancel dialog.
* **Command search**: `Ctrl+Space` -> `New Parent Assembly` -> result row under
  *Commands*.
* **Assembly Navigator**: `Assembly Navigator` rail icon. After one command the
  tree shows the parent as the root and the old part as its only child; after a
  second command the chain is `assembly2` -> `assembly1` -> the original part.
* **Saving**: new parents are unsaved. `Ctrl+S` opens the `Name Parts` dialog
  listing every new parent file (`assembly1.prt`, `assembly2.prt`, ...) with
  its folder; confirming OK saves them.
* **Undo / Redo**: `Ctrl+Z` removes the just-added component from the new parent
  (the parent part remains); `Ctrl+Y` restores it. NX shows a `Work in Progress`
  indicator while it rebuilds.

## Notes

* The command operates on the **displayed part**, not a selected navigator
  row. The wrapper reads the tab strip to know what was created.
* After the first command the old part is still open in its own tab and the new
  parent is the active tab. Nothing is saved automatically.
* Windows OCR sometimes returns the first tab without its leading characters
  right after a focus change; `_snapshot_tabs` retries and the new-tab detection
  compares OCR readings without punctuation so a truncated old tab is not
  mistaken for the new parent.
* See the repository README and `docs/nx-assembly-parity.md` for the other
  assembly helpers (`set_application`, Add Component).
