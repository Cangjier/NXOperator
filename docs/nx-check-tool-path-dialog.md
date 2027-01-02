# NX 2606 CAM — Check Tool Path dialog object

`nxoperator.check_tool_path` wraps the NX 2606 **Manufacturing → Home →
Actions → Check Tool Path** command.  Everything is driven through the
visible UI (OCR + pixel probes + real pointer/keyboard input); no NX SDK is
used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")                    # Manufacturing app, CAM part open
dlg = op.open_check_tool_path(row=(190, 335))      # select the generated operation row first
print(dlg.state())
# {'checks': {'Gouge Check': True, 'Collision Check against Part': True,
#             'Collision Check against IPW': False},
#  'stock_mode': 'Automatic', 'gouge_check_stock': 0.0,
#  'stop_when_limit_reached': True, 'maximum_limit': 10.0,
#  'ok_enabled': True, 'alerts': ''}

dlg.checks.gouge_check.set(False)                   # tick read with a pixel probe
print(dlg.checks.gouge_check.is_checked())          # False
dlg.checks.gouge_check.set(True)
print(dlg.checks.gouge_check.tooltip())
# "Check for gouges using parameters defined in Gouge Settings"

dlg.checks.collision_ipw.set(True)                  # no Blank/IPW in the fixture
print(dlg.alerts.is_visible(), dlg.alerts.text())
# True "Blank/IPW must be defined and up to date before running the IPW collision check."
print(dlg.footer.ok_enabled())                      # False
dlg.checks.collision_ipw.set(False)                 # alert clears, OK is enabled again

dlg.gouge_settings.stock.set_mode("User Defined")
dlg.gouge_settings.stock.set_value(0.5)             # field shows 0.5000, returns 0.5
dlg.gouge_settings.stop_when_limit_reached.set(True)
dlg.gouge_settings.maximum_limit.set_value(25)      # returns 25.0
result = dlg.footer.ok()                            # Work in Progress -> Tool Path Report
print(result.ran, result.report_opened)             # True True
```

## Observed layout (1832x1026 desktop, English UI, CAM fixture with a generated FACE_MILL_MIDPASS)

| Item | Value |
|---|---|
| Command | Manufacturing → Home → Actions → **Check Tool Path** (enabled only with an operation selected in the Operation Navigator; greyed otherwise) |
| Window | title `Check Tool Path`, x=1230, y=0, **322x381** |
| Title bar | Reset (circular arrow, tooltip `Reset`), Help (`?`, tooltip `Help`), Close (`X`) |
| Group 1 | **Gouge and Collision Checking**: `Gouge Check` (default ✓), `Collision Check against Part` (default ✓), `Collision Check against IPW` (default ☐) |
| Group 2 | **Gouge Settings** → sub-group **Gouge Check Stock**: radio `Automatic` (default) / `User Defined`, field `Gouge Check Stock` default `0.0000`; `Stop when Limit Reached` (default ✓); `Maximum Limit` default `10`; dialog height 381 (footer at y=348) with the limit row, 356 without (footer at y=323) |
| Footer | `OK` / `Cancel` |

### Gouge and Collision Checking

* `Gouge Check` tooltip: *Check for gouges using parameters defined in Gouge
  Settings*.
* `Collision Check against Part` tooltip: *Check for Collisions between Tool
  and Part*.
* `Collision Check against IPW` tooltip: *Check for Collisions between Tool
  and IPW and Tool Rapid motions against IPW*.
* Turning `Collision Check against IPW` on in a part without a defined /
  up-to-date Blank/IPW does **not** fail: NX shows the bottom-right **Alerts**
  box `Blank/IPW must be defined and up to date before running the IPW
  collision check.` and disables **OK** (grey caption, pixel probe 0 dark
  pixels instead of ~920).  Unchecking it removes the alert and re-enables OK.
* Unchecking `Gouge Check` leaves the Gouge Settings group visible and its
  values untouched.  A right-click on a group title shows no context menu.

### Gouge Check Stock / Stop when Limit Reached / Maximum Limit

* `Gouge Check Stock` field is greyed and read-only with **Automatic**
  (`stock.editable()` False, `set_value` raises RuntimeError); selecting
  **User Defined** makes it an editable white numeric field.
* NX numeric fields: double-click selects the current value, type the new
  number, Enter / Tab commits.  A valid entry is reformatted to four decimals
  (`0.5` → `0.5000`).
* A malformed entry (e.g. `0.00.5`) shows `Gouge Check Stock: Incorrect entry
  (0.00.5)` in the status bar after Enter; leaving the field (Tab or click
  elsewhere) opens the **Input Validation** message box: `Incorrect value in
  Gouge Check Stock: 0.00.5 — Replacing with the value: 0.0000000000000000`
  with OK.  After OK the field reads `0.0000` and the status bar shows
  `Gouge Check Stock: Incorrect entry, changing to 0.0000000000000000`.
  `dlg.validation.text()` / `.ok()` / `dlg.dismiss_validation()` wrap it.
* Switching `User Defined` → `Automatic` resets the displayed stock distance
  to `0.0000` (the stored user value is not applied while Automatic).
* `Stop when Limit Reached` off **hides** the whole `Maximum Limit` row and
  shortens the dialog by 25 px (OK / Cancel move from y=348 to y=323); the
  value is kept and shows again when the option is checked again.

### Other dialog behaviours (observed)

* **Reset** (title-bar `↺`): restores `Gouge Check` ✓, `Collision Check
  against Part` ✓, `Collision Check against IPW` ☐, `Stop when Limit Reached`
  ✓ and `Maximum Limit` 10; the `Gouge Check Stock` mode / value are **kept**
  (a User Defined 0.25 stayed after Reset).
* **Cancel** (or Esc) closes the dialog without running the check.
* **OK** runs the check of the selected operation: `Check Tool Path` stays up
  ~3 s, a `Work in Progress — Click Stop to interrupt this operation.` window
  appears, the dialog closes (~7 s) and the **Tool Path Report** window opens
  after ~15–17 s (Show Findings is then available; on a clean tool path no
  finding rows appear).  The **Operation Validity Report** (Validity Report
  command) then shows per-operation marks: with the default options the
  fixture's FACE_MILL_MIDPASS has Gouge ✓ green and Tool Part Collision ✓
  green; with `Gouge Check Stock` = User Defined `0.5` the Gouge column turns
  red ✗.
* While the dialog is open the viewport shows the check stock in translucent
  red; it returns to normal when the dialog closes.
* Reopening the dialog resets the three check boxes and the stock mode/value
  to defaults; the `Maximum Limit` field kept the session dialog-memory value
  (25 after an earlier OK with 25), so read it back rather than assuming 10.
* Hovering a control leaves a tooltip that can cover the rows below; the
  wrapper parks the pointer (1000, 500) and invalidates its OCR cache after
  every click.

## Public objects

| Object | Members |
|---|---|
| `CheckToolPathDialog` | `window`, `lines()`, `texts()`, `text()`, `state()`, `is_open()`, `refresh()`, `checks`, `gouge_settings`, `alerts`, `footer`, `validation`, `reset_button`, `help`, `status_text()`, `ok()`, `cancel()`, `reset()`, `dismiss_validation()` |
| `checks` | `gouge_check`, `collision_part`, `collision_ipw` (`label`, `exists()`, `is_checked()` / `checked()`, `set(bool)`, `toggle()`, `tooltip()`), `all()`, `state()`, `set(gouge=..., collision_part=..., collision_ipw=...)` |
| `gouge_settings.stock` | `mode()`, `set_mode("Automatic" / "User Defined")`, `automatic()`, `user_defined()`, `editable()`, `value()`, `set_value(number)` |
| `gouge_settings.stop_when_limit_reached` | `is_checked()`, `set(bool)`, `toggle()` |
| `gouge_settings.maximum_limit` | `present()`, `editable()`, `value()`, `set_value(number)` |
| `alerts` | `is_visible()`, `text()`, `messages()`, `dismiss()` |
| `validation` | `is_open()`, `text()`, `ok()` |
| `reset_button` / `help` | `tooltip()`, `click()`, `new_windows()` |
| `footer` | `ok_enabled()`, `ok(timeout=90)` → `CheckToolPathResult(ran, report_opened, elapsed)`, `cancel()` |

Module constants: `CHECK_TOOL_PATH_TITLE`, `CHECK_TOOL_PATH_CHECKS`,
`CHECK_TOOL_PATH_TOOLTIPS`, `CHECK_TOOL_PATH_STOCK_MODES`,
`CHECK_TOOL_PATH_DEFAULTS`, `CHECK_TOOL_PATH_IPW_ALERT`,
`CHECK_TOOL_PATH_DIALOG_SIZE`.

Tests: `tests/test_check_tool_path.py` (16 offline tests, fake OCR / pixel
probe).  A real-NX asserted smoke (44 checks) is kept in the work-3 evidence
bundle.
