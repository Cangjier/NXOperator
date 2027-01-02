# NX 2606 CAM — Tool Path Animation ribbon group

`nxoperator.tool_path_animation` wraps the **Manufacturing → Home → Tool Path
Animation** group of Siemens Designcenter / NX 2606 as objects.  The feature is
not a dialog: it lives at the right of the Manufacturing Home ribbon and drives
the animated cutter along the selected operation's generated tool path.

Tested on NX 2606, English UI, maximised window on a 1832×1026 desktop, with a
100×60×30 block containing one generated `FACE_MILL_MIDPASS` operation (the
fixture is published in the `nx-cam-tool-path-animation-manual.zip` asset of the
`nx` release).  All interaction uses NXOperator's real mouse / keyboard input,
OCR and GDI screen capture; there is no NXOpen or journal use.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
anim = op.open_tool_path_animation(row=(190, 335))  # select the generated op
anim.state()                    # present / running / direction / speed / status / items
anim.rewind()                   # Play to Start of Motion ▾ → Rewind
anim.play()                     # Play button; glyph becomes Pause while running
anim.pause()                    # freezes the cutter at the current point
anim.play()                     # resumes from that point
anim.wait_until_idle()
anim.step_forward(); anim.step_backward()
anim.fast_forward(); anim.play_backward(); anim.wait_until_idle()
anim.speed.set(0.45)            # 0 = slowest, 1 = fastest
anim.more.use_single_blank.click()
anim.more.pause_at_each_level.click()
anim.more.pause_at_each_operation.click()
anim.cancel()                   # Esc: leave the preview
```

## 1. Ribbon layout and anchors

```
 x=1337      x=1383          x≈1420…1514        x≈1553
 (Play Backward) (Play)      Speed slider       (More gear)
 (Play to Start)▾ (Play to End)▾
```

| Object | Attribute on `ToolPathAnimation` | Screen point (1832×1026) | Caption | Observed tooltip / description |
|---|---|---|---|---|
| Play Backward | `backward_button` (`play_backward_button`) | (1337, 82) | Play Backward | Animates the tool along the path backward. |
| Play / Pause | `play_button` | (1383, 82) | Play (Pause while running) | Animates the tool along the path. |
| Play to Start of Motion | `start_button` (`play_to_start_of_motion_button`) | (1337, 122) | Play to Start of Motion | Animates the tool to the start of the current motion. |
| Play to End of Motion | `end_button` (`play_to_end_of_motion_button`) | (1383, 122) | Play to End of Motion | Animates the tool to the end of the current motion. |
| More | `more_button` | (1537, 112) | More | More |
| Start drop-down arrow | `start_menu.arrow` | (1360, 117) | — | opens the Play to Start of Motion menu |
| End drop-down arrow | `end_menu.arrow` | (1407, 117) | — | opens the Play to End of Motion menu |
| Speed slider | `speed` / `speed_slider` | track y=80, x=1420…1514 | Speed | no numeric readout |

The group is present as soon as Manufacturing is active (even with nothing
selected), but the transport actions do nothing until an operation with a
generated tool path is selected.  `ToolPathAnimation.open(op, row=(190, 335))`
clicks the operation row and waits for NX's `Work in Progress` window to close
and the preview (translucent pink blank + tool path + `total 1` status bar) to
appear.  `open_tool_path_animation(op, row=...)` is the function form and
`op.open_tool_path_animation(row=...)` is the convenience method.

## 2. Buttons

Every ribbon button is a `ToolPathAnimationButton`:

* `caption` — the visible name (for Play this is `"Play"`; its glyph changes to
  Pause while it is running).
* `description` — the observed tooltip text.
* `point` / `screen` — screen coordinates.
* `tooltip(settle=1.8)` — hovers the button and returns the tooltip OCR text
  (`"Play Animates the tool along the path."`, etc.).
* `click(settle=0.2)` — real left click.
* `is_running()` / `is_active()` — for Play and Play Backward only: True while
  that button shows the pause glyph.

Playback state is read from the glyph pixels in the two button circles.  A Play
or Play Backward triangle has ≈82 dark pixels in a 30×32 crop; the pause glyph
has ≈104.  `direction()` returns `"forward"` (Play is active), `"backward"`
(Play Backward is active) or `None`; `is_running()` is True for either.  Using
the pixels rather than OCR makes the state check independent of tooltip noise.

### Observed behaviour

* **Play** starts forward animation from the current position (or from the
  start of the path after Rewind).  The glyph becomes two bars, the status bar
  updates continuously (`Feed Rate=…, XM=…, YM=…, ZM=…, i=…, j=…, k=…`), a
  translucent yellow cutter is drawn at the moving point and the path is
  traced.  At the end of the path the cutter disappears and the glyph returns
  to Play.
* **Pause** is the same Play button while running.  Clicking it freezes the
  cutter at the current point; the glyph returns to the Play triangle and the
  screen is completely static.  Two screen captures 1.5 s apart were
  byte-identical, and the status-bar coordinates were unchanged.  Clicking
  Play resumes from that exact point.  `pause()` returns `False` when idle.
* **Play Backward** uses the same pause glyph on the *Play Backward* button.
  It animates from the current position back along the path; after Fast
  Forward the fixture returned from `XM=131.820 ZM=40.030` (end) to
  `XM=-31.820 ZM=40.030` (start).  `pause()` sends the click to Play Backward
  when that direction is active.
* **Play to Start of Motion / Play to End of Motion** (the main parts of the
  two lower split buttons) animate the cutter to the start/end of the *current
  motion*.  On the fixture, after two Step Forward clicks from Rewind, clicking
  Play to End of Motion then Play to Start of Motion moved the status-bar
  position back to `XM=-31.820 YM=0.000 ZM=40.030`.
* **cancel()** sends Esc.  NX leaves the animation preview, clears the
  translucent blank / tool path overlay and drops the operation selection;
  select the operation again to re-enter the preview.

## 3. Transport drop-downs

`start_menu` and `end_menu` are `ToolPathAnimationMenu` objects.  Each has
`arrow`, `caption`, `items` / `names`, `find_popup()`, `is_open()`, `open()`,
`close()`, `item_point(popup, index)`, `click(name)` and convenient methods.
The popup is a 37×96 icon-only window 16 px below the arrow; rows are 32 px
apart.  Item objects are `ToolPathAnimationMenuItem` with `name`, `description`,
`point`, `hover()`, `tooltip(settle=1.9)` and `click(settle=0.5)`; they can be
looked up through `menu.by_name["stepforward"]`, `menu.by_name["rewind"]`, etc.

| Menu | Object | Item | Observed tooltip |
|---|---|---|---|
| start | `start_menu.items[0]` | Play to Start of Motion | Animates the tool to the start of the current motion. |
| start | `start_menu.items[1]` | Step Backward | Moves the tool one step backward. |
| start | `start_menu.items[2]` | Rewind | Rewinds the tool to the start of the path. |
| end | `end_menu.items[0]` | Play to End of Motion | Animates the tool to the end of the current motion. |
| end | `end_menu.items[1]` | Step Forward | Moves the tool one step forward. |
| end | `end_menu.items[2]` | Fast Forward | Moves the tool forward to the end of the path. |

Convenience wrappers on `ToolPathAnimation`: `step_forward()`,
`step_backward()`, `rewind()`, `fast_forward()`,
`play_to_start_of_motion()` and `play_to_end_of_motion()` (the last two use the
main button, not the drop-down).

Measured on the fixture (status bar read back with `status_text()`):

| Action | Status after the action |
|---|---|
| Rewind | `XM=-31.820 YM=-0.000 ZM=40.030` |
| Step Forward ×2 | `ZM=35.030` (cutter at the next motion endpoint) |
| Step Backward ×1 | `ZM=40.030` |
| Fast Forward | `XM=131.820 YM=-0.000 ZM=40.030` |
| Play Backward → idle | `XM=-31.820 YM=-0.000 ZM=40.030` |

`status_text()` OCRs the bottom status strip.  NX occasionally redraws that
strip in a highlighted state that RapidOCR reads as garbled digits (`000 …`);
this is an OCR limitation, not an API failure.  A short retry loop in the smoke
test handles it; the status is fully readable once the highlight clears.

## 4. Speed slider

`anim.speed` (alias `anim.speed_slider`) is a `SpeedSlider`:

* `knob()` → `(center_x, center_y)` of the teal knob (float pixels), or `None`.
  The knob is found by its teal colour (r<70, g>90, b>110, b>g) inside the
  ribbon strip.
* `center_x()`, `position()` / `fraction()` → knob position as a fraction
  0…1 (0 = slowest, 1 = fastest).
* `set(fraction)`, `set_center(x)`, `minimum()`, `maximum()`, `reset()` — drag
  the knob with real mouse input and return the measured fraction.  Input is
  clamped to 0…1.
* `state()` → `{knob_x, fraction, min_center, max_center, default_center}`.
* `range` = (1422.5, 1510.5), `default_center` = 1461.5 (≈0.443).

The slider has no numeric label.  Dragging from the knob centre to screen X
places the knob centre at X−9 px on this build, so `set()` compensates by +9 px.
Measured on the fixture: the forward run took **≈9.2 s at the default**,
**≈2.5 s at the maximum** and was still running after **120 s at the minimum**
(it was interrupted with the Work in Progress *Stop* button, after which the
cutter stayed at the interrupted point).  These timings are evidence that the
slider changes the real animation speed, not just its appearance.

## 5. More popover

`anim.more` is a `ToolPathAnimationMoreMenu` (`ToolPathAnimationMenu`
subclass); `anim.more_button` is its ribbon gear.  The popover is titled
`Animation` and has three rows with icons:

| Attribute | Item | Description (official NX help / observed) |
|---|---|---|
| `more.use_single_blank` | Use Single Blank | Uses a single blank during tool path animation. |
| `more.pause_at_each_level` | Pause at Each Level | Pauses the tool path animation after each level. |
| `more.pause_at_each_operation` | Pause at Each Operation | Pauses the tool path animation after each operation. |

Each row is a `ToolPathAnimationMenuItem` (`tooltip()`, `click()`); `click` opens
the popover if necessary, clicks the row and waits.  The item attributes are
also in `more.by_name` (`usesingleblank`, `pauseateachlevel`,
`pauseateachoperation`) and `more.items`.  The popover closes after a row is
invoked.  NX sometimes needs a second click on the gear to reopen it right
after an option was used; `open()` retries up to five times and raises
`LookupError` (with the caption and arrow point) if it still does not appear.

The explored fixture has one operation with a single cut level, so it cannot
show a pause after a level/operation; the three commands were invoked and
returned the preview to the selected state.  `Use Single Blank` switched the
animation blank handling for the preview (the status readout changed from
`total 1` after the option was invoked).  The options match the official NX
help: “Animating tool paths” and “Pausing animation” (NX 2412 What's New —
Pause at Each Level / Pause at Each Operation).

## 6. Readback

`anim.state()` returns:

```python
{
  "present": True,
  "running": False,
  "direction": None,            # "forward" | "backward" | None
  "play_dark": 82,              # Play glyph dark-pixel count
  "backward_dark": 82,
  "speed": {"knob_x": 1461.5, "fraction": 0.443, "min_center": 1422.5,
            "max_center": 1510.5, "default_center": 1461.5},
  "status": "total 1",
  "start_menu_open": False,
  "end_menu_open": False,
  "more_menu_open": False,
  "buttons": {"backward": "Play Backward", "play": "Play", ...},
  "start_items": ["Play to Start of Motion", "Step Backward", "Rewind"],
  "end_items": ["Play to End of Motion", "Step Forward", "Fast Forward"],
  "more_items": ["Use Single Blank", "Pause at Each Level", "Pause at Each Operation"],
}
```

`wait_until_idle(timeout=120, poll=0.25)` polls the glyph state and returns the
elapsed seconds; it raises `TimeoutError` if the animation is still active.
`button(name)` accepts `Play`, `Play Backward`, `Play to Start of Motion`,
`Play to End of Motion`, `More`, or the short keys `play`, `backward`, `start`,
`end`, `more`.

## 7. Tests and evidence

* Offline: `python -m unittest tests.test_tool_path_animation` — **19 tests**
  covering metadata, object wiring, forward/backward direction probes,
  play/pause/resume, transport menu clicks, More items, slider range and drag
  compensation, status text, `open(row=...)` and cancel.
* Live: `toolpath-animation-manual/tools/30_wrapper_smoke.py` against the
  fixture part — **27/28 checks pass**; the only miss is OCR reading the status
  bar as garbled digits right after Play to End of Motion (the screenshot
  shows `XM=… ZM=40.030`, and the immediately following Start of Motion check
  returns the start coordinates correctly).
* The full UI walkthrough, screenshots and the fixture are in the
  `nx-cam-tool-path-animation-manual.zip` asset on the `nx` release of
  `Cangjier/ai-cad`; raw evidence is on a separate `evidence-…` tag.

## 8. Notes / limits

* The coordinate anchors are for the maximised NX 2606 English UI at
  1832×1026, like the other CAM wrappers in this repository.  A different
  ribbon layout/DPI would need the constants in `_BUTTON_POINTS`,
  `_DROPDOWN_POINTS` and `_SPEED_REGION` updated.
* If NX is paused/blocked in another dialog, close that dialog or press Esc
  before calling the transport methods.
* NX occasionally shows `Work in Progress` with a Stop button on very slow
  animation; the wrapper does not click Stop automatically.  Use
  `anim.speed.reset()` or the UI Stop button if a run is too slow.
