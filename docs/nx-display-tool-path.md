# NX 2606 CAM — Display Tool Path command

`nxoperator/display_tool_path.py` wraps the NX 2606 **Display Tool Path**
command (Manufacturing → **Home** → **Display** group, hover caption
`Display Tool Path` with the description `Displays tool paths.`; also
reachable from `Ctrl+Space` → `Display Tool Path` → the single `Commands`
result).  It has **no dialog**: it is a toggle that shows/hides the tool path
of the operations selected in the Operation Navigator, and it arms picking
points along the displayed path (machining analysis).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
cmd = op.open_display_tool_path(name="FACE_MILL_MIDPASS")  # selects the row
print(cmd.filter())            # 'Tool Path'
print(cmd.toolpath_visible())  # True (cyan cutting moves drawn)
point = cmd.pick_point()       # click the middle cyan pixel of the path
print(point.feed_rate, point.xm, point.ym, point.zm)  # 250.0 27.86 27.86 30.0
cmd.hide(); print(cmd.filter())  # 'No Selection Filter'
cmd.show(); print(cmd.toolpath_visible())  # True
cmd.cancel()                   # Esc: clears selection, hides path and tool
```

## Where do I find it?

| Item | Observed NX 2606 (English UI, 1832×1026) |
|---|---|
| Ribbon | Manufacturing → **Home** → **Display** group → **Display Tool Path** (eye-on-path icon at x≈957, y≈98; caption `Display Tool Path` at (934,100) / (929,118)) |
| Hover tooltip | Title `Display Tool Path`, description `Displays tool paths.` |
| Command search | `Ctrl+Space` → type `Display Tool Path` → group `Commands` → single result `Display Tool Path` at (1486,77,132,28); clicking it runs the same toggle |
| Dialog | **None** — the command works directly on the Operation Navigator selection and the graphics window |
| Prerequisite (Help) | "Select an operation in the Operation Navigator" |

The adjacent **Select Tool Path** button (hand-on-path icon, x≈1003, y≈98) is
a separate command and is not part of this wrapper.

## Launch geometry

* Display group caption `Display` at (934,100,46,21); icon centre resolves to
  (957,98) (OCR varies by ±2 px, `button_center()` returns the live value).
* Selection filter combo at top-left of the graphics window: x 91–194,
  y 161–178 → either `No Selection Filter` or `Tool Path`.
* Status line at y≈958 (x 887…1379): `total 1`,
  `Block(0) selected - total 2`, or the feed/coordinate readout.
* `Work in Progress` box: title `Work in Progress`, rect (364,843,244,111),
  text `Click Stop to interrupt this operation.` with a `Stop` button.
* Viewport probe region: (380,200,1320,700).

## Observed behaviour

### 1. Nothing selected

Clicking **Display Tool Path** with no Operation Navigator selection shows no
tool path (cyan pixel count 0) and no dialog.  With an operation selected the
command is a plain on/off toggle.

### 2. Selecting a generated operation

Clicking `FACE_MILL_MIDPASS` in the Operation Navigator (row at
(128,335,119,17) → centre (187,343); the truncated OCR row is
`FACE_MILL_MID...`):

1. A `Work in Progress` box appears at (364,843,244,111) for ~1–2 s.
2. The tool path is drawn in the graphics window: **cyan** cutting moves
   (e.g. a line crossing the block top from (534,366) to (1202,520) and down to
   (1164,660) on the 1832×1026 desktop) plus pale pink rapid moves around the
   block; the sampled cyan count is 391 at 2-px sampling.
3. The selection filter changes from `No Selection Filter` to **`Tool Path`**.
4. The status line shows `total 1`.
5. The operation row shows its inline tooltip `FACE_MILL_MIDPASS: Regenerate`
   (standard Operation Navigator tooltip, not a dialog of this command).

Selecting **PROGRAM** (row (105,314,87,20) → centre (148,324)) sets the filter
to `Tool Path` and shows `total 1` and the inline tooltip `PROGRAM: Regenerate`,
but **does not draw the child tool path** (cyan count 0).  Clicking the
**Display Tool Path** toggle while `PROGRAM` is selected does not change that —
the command acts on operations, not program groups.

### 3. Toggling the display

With a generated operation selected and its tool path displayed:

* Clicking **Display Tool Path** hides the tool path immediately (no Work in
  Progress box); the selection filter returns to `No Selection Filter`.
* Clicking it again displays the tool path again; the filter becomes
  `Tool Path` and the status bar returns to no readout.
* `hide()` / `show()` are idempotent in the wrapper (they probe the rendered
  pixels first).  `set_visible(True/False)` is a convenience.
* Re-selecting an operation row that is already selected while its path is
  hidden does not rebuild the display (`filter` stays `No Selection Filter`);
  `select_operation()` detects this case and clicks the toggle once more.

### 4. Picking a point on the displayed tool path (machining analysis)

When the filter is `Tool Path` and the path is displayed, a left click on any
point of the cyan line moves the tool there — a semi-transparent **yellow tool
cylinder** is drawn at the picked point — and the status bar shows:

```
Feed Rate= 250.000, XM= 27.860, YM= 27.860, ZM= 30.000, i= 0.000, j= 0.000, k= 1.000
```

Measured points (same fixture, 1832×1026):

| Picked screen point | Feed Rate | XM | YM | ZM | i / j / k |
|---|---|---|---|---|---|
| (920,380) | 250.000 | 27.860 | 27.860 | 30.000 | 0 / 0 / 1 |
| (1094,448) | 250.000 | 52.261 | 30.000 | 30.000 | 0 / 0 / 1 |
| second pick (sample) | 250.000 | 14.065 | 14.065 | 30.000 | 0 / 0 / 1 |
| pick (35.107 example) | 250.000 | 35.107 | 30.000 | 30.000 | 0 / 0 / 1 |

* The readout is rendered at y≈959 with a very small font.  Full-screen OCR
  often garbles it, so `readout()` OCRs the bottom strip
  `(600, 940, 1232, 40)` and retries up to 3 times.
* The tool cylinder is yellow over the viewport; sampled yellow pixels
  (2 px sampling) are ~2300–4400 after a pick versus ≤1300 before any tool
  (the pink selected-part tint contributes nothing to this colour).
* Picking another point moves the tool and changes the readout coordinates.

### 5. Command search (`Ctrl+Space`)

`Ctrl+Space` → `Display Tool Path` → popup (1489,27,218,204) shows `Commands`
→ single result `Display Tool Path` (1486,77,132,28).  Clicking the result
executes the same toggle: with the operation selected and its path displayed
the path is hidden and the filter becomes `No Selection Filter`;
`activate_via_search()` wraps this sequence and waits for any Work in
Progress box.

### 6. Cancel / Esc

`Esc` clears the Operation Navigator selection, hides the tool path and the
tool cylinder and clears the readout.  With a Work in Progress box visible the
box disappears after the cancelled operation.  The wrapper `cancel()` presses
Esc up to 3 times until `selection_count() == 0` and the path is hidden, then
waits for Work in Progress to end.

## API

| Member | Meaning |
|---|---|
| `DisplayToolPathCommand(op)` / `open_display_tool_path(op, row=..., name=...)` / `op.open_display_tool_path(...)` | create handle; `row` or `name` selects the operation row first |
| `button_center()` | screen centre of the ribbon icon from OCR of `Display` |
| `tooltip()` | hover; returns `{'caption': 'Display Tool Path', 'description': 'Displays tool paths.'}` |
| `filter()` | `Tool Path`, `No Selection Filter`, or raw OCR text |
| `selection_count()` | integer after `total` in the status line (0 when none) |
| `operation_row(name, region=...)` | screen centre of an Operation Navigator row; matches truncated OCR names such as `FACE_MILL_MID...` |
| `select_operation(name='FACE_MILL_MIDPASS', row=None, timeout=30)` | click the row, wait for Work in Progress, re-show if the row was already selected while hidden |
| `wait_for_work_in_progress(timeout=30)` | `True` when the `Work in Progress` box is gone |
| `wait_for_toolpath(visible=True, timeout=30)` | poll the viewport cyan probe |
| `toggle()` / `show()` / `hide()` / `set_visible(bool)` | click the ribbon button / set the display state |
| `find_point(strategy='start'|'middle'|'end')` | one cyan pixel of the displayed path |
| `pick_point(x=None, y=None, strategy='middle')` | click a path point and return `ToolPathPoint` |
| `readout()` | latest `ToolPathPoint` (Feed Rate, XM/YM/ZM, i/j/k) or `None` |
| `toolpath_visible()` / `tool_model_visible()` | cyan pixel count ≥ 20 / yellow pixel count ≥ 1800 |
| `activate_via_search(query='Display Tool Path')` | run the toggle from `Ctrl+Space` |
| `cancel()` | Esc until deselected/hidden |
| `state()` | dict: filter, selection_count, toolpath_visible, cyan_pixels, tool_visible, yellow_pixels, readout, work_in_progress |
| `parse_tool_path_readout(text)` / `ToolPathPoint` | pure parser and dataclass (`xyz`, `axis` properties) |

## Constants

`DISPLAY_TOOL_PATH_TITLE = 'Display Tool Path'`,
`DISPLAY_TOOL_PATH_DESCRIPTION = 'Displays tool paths.'`,
`TOOL_PATH_CYAN_MIN = 20`, `TOOL_MODEL_YELLOW_MIN = 1800`,
`DISPLAY_TOOL_PATH_FILTER_ON = 'Tool Path'`,
`DISPLAY_TOOL_PATH_FILTER_OFF = 'No Selection Filter'`.

## Tests

`tests/test_display_tool_path.py`: 25 offline tests with a fake NX window
covering the readout parser (including OCR variants), ribbon geometry,
tooltip, filter/count parsing, truncated row matching, Work-in-Progress
waiting, RGB pixel probes, toggle hide/show/idempotence, re-showing an already
selected hidden operation, point picking (auto and explicit), PROGRAM group
behaviour, `Ctrl+Space` activation, cancel and state.  Live smoke: 31/31
checks passed on NX 2606 with `cam_probe_fixture.prt`.
