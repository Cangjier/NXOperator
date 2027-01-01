# NX 2606 CAM Post Process dialog objects

`nxoperator.postprocessor` wraps the NX 2606 **Manufacturing → Home →
Operations → Post Process** command (window title `Postprocess`) as plain
Python objects. It drives only the visible UI (Win32 window discovery,
screenshots, Windows OCR, real pointer/keyboard), never an NX SDK.

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
post = op.open_postprocess(row=(160, 344))  # optional operation-row click
post.postprocessors.select("MILL_3_AXIS")
post.output_settings.expand()
post.output_settings.units.set("Inch")
post.output_files.set_extension("nc")
post.output_files.list_output.set(True)

picker = post.output_files.browse_output()
picker.choose(r"C:\temp\post_fixture.nc")
result = post.apply_and_wait(confirm_overwrite=True, accept_warnings=True)

print(result.dialog_open)       # True after Apply
print(result.overwritten)       # True when the Output File prompt was accepted
print(result.listing)           # Information / NC listing text
post.close_information()
post.footer.cancel()            # close without another post run
```

`row` is the screen coordinate of a generated operation in the Operation
Navigator. The helper clicks it, waits while NX shows
`Work in Progress`, then clicks the enabled Post Process ribbon icon (its
text label is not reliably clickable). Without `row`, select the operation
yourself first. Repeated calls return the already-open dialog.

## Observed dialog layout (NX 2606, 1832×1026)

The dialog docks at the right (x=1230, width 322). `Postprocess` is the
window title, with the following groups from top to bottom.

### Postprocessors

Five built-in rows:

1. `MILL_3_AXIS`
2. `MILL_4_AXIS`
3. `MILL_5_AXIS`
4. `LATHE_2_AXIS`
5. `MILLTURN`

`PostProcessList` supplies `names()` / `visible_names()`, `select(name)`,
`selected`, `scroll(notches)` and `browse_postprocessor()`.
`browse_postprocessor()` clicks the folder icon on the right of
`Browse for a Postprocessor` and returns an `OpenPostprocessorDialog`.

### File pickers

- **OpenPostprocessorDialog** — title `Open Postprocessor`, default folder
  `...\Designcenter2606\MACH\resource\postprocessor`, file type
  `CAM Postprocessor Files (*.pui)`. Expanding `mill_3_axis` shows `Bin`,
  `Controller`, `Libraries`, `parts` and `mill_3_axis.pui`.
- **InstallPostprocessorDialog** — title `Install Postprocessor`, opened from
  Post Hub. Shows a filename field, `Install Local` checkbox,
  `Navigate to: Work Part Location`, file type filter, OK/Cancel.
- **NcOutputSpecificationDialog** — title `NC Output Specification`, opened by
  the Output Directory icon. Filename starts focused/selected; entering a
  full path and pressing Enter makes the directory sticky for this dialog
  invocation.

All three expose `set_path(path)`, `ok()`, `cancel()` and
`choose(path)`.

### Post Hub

Expanding the group reveals two text labels with separate icon buttons:

- `Browse Online for a Postprocessor` — opens an **embedded NX tab** named
  `Post Hub` showing the Siemens sign-in page (`Email address*`, `Log in`).
  `post_hub.browse_online()` records the click and settle time.
- `Install Postprocessor` — `post_hub.install_postprocessor()` waits for and
  returns `InstallPostprocessorDialog`.

`post_hub` provides `expand()`, `collapse()`, `is_expanded()`.

### Output Settings

Defaults for the fixture and `MILL_3_AXIS`:

| Object | Label | Default | Options (top to bottom) |
|---|---|---|---|
| `output_settings.units` | `Units` | `Post Defined` | `Post Defined`, `Inch`, `Metric/PART` |
| `output_settings.warnings` | `Output Warnings` | `Post Defined` | `Post Defined`, `On`, `Off` |
| `output_settings.review_tools` | `Review Tools` | `Post Defined` | `Post Defined`, `On`, `Off`, `Inspect Tool` |
| `output_settings.output_ball_center` | `Output Ball Center` | `Off` | `Off`, `On` |

Each is a `PostProcessChoice`: `.options`, `.value()`, `.open()`,
`.set(value)`. `set` clicks the real dropdown then uses Home + Down×index +
Enter, so it works regardless of popup layout. `OutputSettings` also offers
`expand()`, `collapse()`, `is_expanded()`, `values()`, `reset()` and
`show_all()`.

Windows OCR reads `Off` as `HO` in this small anti-aliased combo; `value()`
maps that back to the canonical `Off`.

### Output Files

| Object / method | Behaviour |
|---|---|
| `file_name()` / `.name` | Read-only, derived from part name (`post_fixture`) |
| `extension()` | OCR of the small field, with `ou`→`nc` normalisation |
| `set_extension(value)` | Double-click, Home/Shift+End/Delete, type value, Tab |
| `output_directory()` | OCR of the read-only path; NX shows only a width-truncated prefix |
| `browse_output()` | Click icon, wait for `NC Output Specification` |
| `list_output` | `PostProcessCheck`: `click()`, `toggle()`, `is_checked()`, `set(bool)` |

`File Name` and `Output Directory` did not accept text focus in repeated
single/double-click tests; the extension is the editable field. The output
directory is chosen through `NC Output Specification`.

`List Output`'s caption is frequently OCR'd as `Litt p` / `Litt pu`, so its
row is anchored 90 px above the dialog's bottom edge. `is_checked()` captures
one 10×9 pixel region inside the box and looks for the dark tick. `set(bool)`
is idempotent and returns the previous state.

Default output goes to the work part location. With the fixture in
`nx-manual/parts`, an unmodified Apply wrote `post_fixture.ptp` beside the
part; choosing `<evidence>/nc/post_fixture.nc` wrote there. The extension
defaults to `ptp` and the file stem follows the part name.

### Footer, title bar and gear menu

- `footer.click_ok()` — run postprocess, write NC, open `Information`, and
  close the Postprocess dialog.
- `footer.click_apply()` — same run, but leave Postprocess open.
- `footer.cancel()` — close without writing; verified by unchanged file
  size/timestamp.
- `dialog.reset()` clicks the title-bar reset icon (wait ~4–5 s); it restores
  the Output Settings defaults and `ptp`, and collapses the groups.
- `dialog.collapse()` → 24 px title bar; `dialog.expand()` restores by
  double-clicking the bar. Sub-objects call `dialog.refresh()` so their
  coordinates stay current after a collapse/expand.
- `dialog_options` wraps the gear:
  `Postprocess (Less)` / `Postprocess (More)` radio modes, `Save Favorite`
  (disabled), `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help`.
  `mode()` reports `Less` at height ≤480, otherwise `More`.
  `less()` hides Post Hub and Output Settings; `more()` restores them.

## Validation and prompts

### Tool number zero warning

With the original fixture's tool `MILL` at Tool Number 0, `MILL_3_AXIS`
shows a modal titled `Postprocessor error message`:

```text
Tool number is missing at the MILL definition
Please verify
```

It can be dismissed with OK; NX then continues and writes a program
containing `T00 M6` / `H0` (useful as a validation fixture, not as clean
output). Set the tool's Tool Number and Adjust Register to non-zero before
posting. With both at 10 the clean output is 24 lines / 562 bytes and
contains:

```text
N12 T10 M6
N18 G43 Z40.03 H10
```

`apply_and_wait(accept_warnings=False)` returns as soon as it captures this
message instead of dismissing it. With the default `True`, it records the
text in `PostProcessResult.messages`, clicks OK, and keeps waiting.

### Overwrite confirmation

When the target file exists NX opens a modal titled `Output File`:

```text
A file of the same name already exists.
post_fixture.nc
Do you want to overwrite the file?
[ ] Don't display this message again
OK   Cancel
```

Windows OCR reads the OK caption as `QK`, so the object uses the modal's
geometry (OK at x+48/y+162, Cancel at x+256/y+162 for the observed 303×188
prompt). `confirm_overwrite=True` clicks OK and sets
`result.overwritten=True`; `False` clicks Cancel and returns.

### Information NC listing

With `List Output` unchecked, Information still opens but its body is blank.
With it checked, the body appears after a short paint delay and ends with
`Tool Path Listing has 24 lines.`. `wait_for_result()` ignores frames that
still OCR the underlying Postprocess panel and waits (default 30 s) for a
frame containing `G17`/`G20`/`G21` or the listing footer. `result.listing`
holds the captured text, and `close_information()` clicks the window X.

## Result object

```python
@dataclass
class PostProcessResult:
    action: str                 # "apply" or "ok"
    dialog_open: bool
    information_open: bool
    listing: str
    messages: list[str]         # warning/overwrite prompt OCR text
    overwritten: bool
    timed_out: bool
```

`apply_and_wait` / `ok_and_wait` return this object; `wait_for_result` can be
called after a manual footer click.

## Tests

`tests/test_postprocessor.py` contains 12 offline object tests:
exports/operator method, built-in names/select, settings parsing and
keyboard navigation, collapsible groups/Post Hub/install dialog, output
fields and extension editing, List Output pixel read, footer and gear mode,
file-picker keyboard flow, overwrite/warning button positions, Apply result
listing, and warning+overwrite message capture. The suite is isolated from a
live NX window with a patched `windows()`.

```powershell
python -m unittest NXOperator.tests.test_postprocessor -v
```

Live smoke on NX 2606 additionally covered keyboard selection, extension
edit, List Output pixel state, Apply with overwrite prompt and a clean
24-line listing, and OK closing Postprocess while leaving Information.

## Limitations

- OCR-based locators assume the observed 322 px docked layout at 1832×1026;
  the Output Directory display truncates long paths, so compare the actual
  output file or choose the path explicitly before relying on the value.
- `Save Favorite As...` and `Help` are exposed as menu clicks only; their
  follow-up dialogs are outside this command wrapper.
- `browse_online()` leaves the embedded `Post Hub` tab open; close it in NX
  when done.
- A zero/missing tool-number warning can still permit NX to write a file; always inspect
  the produced NC or the returned warning messages.
