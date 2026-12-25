# NX 2606 Thread dialog objects

`op.open_thread()` returns a `ThreadDialog` wrapping the NX 2606 **Thread**
command (Home → Base → More → Thread, or `Ctrl+Space` search `Thread`).  Every
operation is real UI input through `NXOperator`; no NXOpen is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
thread = op.open_thread()                     # opens the command if needed
thread.face.select_at(1330, 540)              # cylindrical face
thread.type.set_type("Symbolic")              # Symbolic / Detailed
thread.input.set_mode("Thread Table")         # Thread Table / Manual
thread.standard.set_mode("Metric Coarse")     # 31 standards
thread.size.set_mode("M48 x 5")               # valid sizes for the face
thread.limit.set_mode("Value")
thread.limit.length.set(20)
thread.details.method.set_mode("Cut")
thread.footer.ok()                            # or apply() / cancel()
```

The dialog is a 322 px wide docked window at the right edge of an 1832x1026
screen, titled `Thread`.  NX also titles its validation messages `Thread`; the
wrapper distinguishes the docked dialog (width ≥ 280 px) from those small
modals, so `refresh()` and `exists()` never bind to a message box.

## Type

`thread.type` is the top dropdown:

- `Symbolic`
- `Detailed`

`value()`, `set_type(name)` / `set` / `set_mode`, and `open_menu()` are
available.  `Detailed` adds the `Extend Start` checkbox in Settings; the other
rows keep the same layout.

## Face

`thread.face` is the `Select Cylinder (n)` row (`TrimSelection`):

- `count()`, `activate()`, `select_at(x, y)`, `clear()`.
- `select_cylinder(x, y)` is an alias of `select_at`.
- Clicking a planar face while the picker is active is ignored by NX; the
  selection count stays unchanged.

## Start

`thread.start` is the Start group:

- `thread.start.object` — `Select Start Object (n)` (`TrimSelection`, with
  `count()`, `activate()`, `select_at()`, `clear()`).
- `thread.start.reverse` / `thread.start.reverse_direction()` — the
  `Reverse Direction` button.
- `thread.start.count()` and `thread.start.select_at(x, y)` forward to the
  selection row.

Selecting a cylinder auto-selects one start object (count 1).

## Form

`thread.input` is the `Input` dropdown (`Thread Table` / `Manual`).  NX renders
the `Input` label in a font OCR often reads as `Inpdu`/`Indut`, so the object
locates the row from its value cell instead of the label text.

`thread.standard` is the `Thread Standard` dropdown.  The complete observed
list (31 entries, in order):

`Metric Coarse`, `Metric Fine`, `Metric Trapezoidal`, `Metric Lowenherz`,
`Metric Spark Plug`, `Inch UNC`, `Inch UNF`, `Inch UN`, `Inch NSC`,
`Inch NSF`, `Inch UNEF`, `Inch ACME`, `Inch Stub ACME`, `Inch Buttress`,
`Inch NPT`, `Inch NPS`, `Inch UNJF`, `Inch UNJC`, `Inch UNJEF`, `Inch UNJ`,
`Inch BSP`, `Inch BSPT`, `GB193`, `GJB3.4`, `GJB3.2`, `GJB3.3`, `GB5796`,
`HB243`, `GB1415`, `HB247`, `GJB119.3`.

The list has a scrollbar; `ThreadMenu.scroll()` re-reads the popup rows and
`choose_scrolling(name)` scrolls up and down until the entry is visible, so
all 31 standards are reachable.

The remaining rows are individual objects:

- `thread.cylinder_diameter` — `Cylinder Diameter` (read-only display of the
  selected face diameter).
- `thread.match` — `Match Thread Size to Cylinder` checkbox.
- `thread.size` — `Thread Size` dropdown.  The valid sizes depend on the face
  and standard: for a Ø50 cylinder with Metric Coarse the list is
  `M48 x 5`, `M56 x 5.5`.  With Match checked NX picks the closest size.
- `thread.shaft_diameter` — `Shaft Diameter` (computed, for example 47.399 for
  M48 x 5 on Ø50).
- `thread.tap_drill_diameter` — `Tap Drill Diameter`.

`Input = Manual` replaces the standard/size/match rows with editable
`Major Diameter`, `Minor Diameter`, `Pitch` and `Angle`, exposed as:

- `thread.major_diameter`
- `thread.minor_diameter`
- `thread.pitch`
- `thread.angle`

Manual input validation observed: with `Major Diameter = 16`,
`Minor Diameter = 13.5` and the computed `Shaft Diameter = 19.623`, OK shows
`Invalid shaft size. Must be between major and minor diameters.`; setting
`Shaft Diameter = 14.5` completes the feature.

## Details

`thread.details` wraps the collapsible Details group:

- `expand()` / `collapse()` / `expanded()`
- `handedness` — `Right Hand` / `Left Hand`
- `starts` — `Number of Starts` numeric field
- `method` — `Cut` / `Rolled` / `Ground` / `Milled`
- `taper` — `Taper` checkbox (present only with Manual input)
- `values()` returns a dict of the current values.

## Limit

`thread.limit` wraps the Limit group:

- `limit` — `Thread Limit` dropdown: `Value`, `Full`, `Short of Full`
  (the popup also offers `Show Shortcuts`).
- `length` — `Thread Length` numeric field.
- `mode()`, `set_mode(name)`, `values()`.

`Thread Length` exists only for `Value`; choosing `Full` or `Short of Full`
hides the row.  A zero length shows the toast `Invalid thread length.` and OK
opens the modal `Invalid thread length.` while the command stays open.

The viewport on-screen value HUD (`Thread Length 10` beside the dialog) is
exposed as `thread.hud`: `visible()`, `current()`, `value()`, `set(value)` and
`show()` (click the Thread Length field to reveal it).

## Settings

`thread.settings` wraps the collapsible Settings group:

- `hole_preference` — `Hole Size Preference`: `Tap Drill Diameter` /
  `Major Diameter`
- `shaft_preference` — `Shaft Size Preference`: `Major Diameter` /
  `Shaft Diameter`
- `extend_start` — `Extend Start` (Detailed type only; default checked)
- `preview` — `Preview` checkbox (default checked)
- `show_result` — `Show Result` button
- `expand()` / `collapse()` / `expanded()` / `values()`.

Changing a preference clears the face selection; reselect the face afterwards.

## Footer and title bar

`thread.footer` is a `TrimFooter`: `ok()`, `apply()`, `cancel()` and
`preview_enabled()` / `toggle_preview()`.  With no face selected the OK and
Apply buttons are disabled and clicking OK has no effect.

`thread.dialog_options` opens the title-bar gear menu:

- `Dialog Options`
- `Hide Collapsed Groups` / `Show Collapsed Groups` (depending on the
  current collapsed state)
- `Save Favorite`
- `Save Favorite As...` (opens the `Save Favorite As` window)
- `Collapse Dialog`
- `Reset`
- `Help (F1)`

`save_favorite_as()` returns a `ThreadFavoriteDialog`; `collapse()` /
`expand()` handle the collapsed title bar; `reset()` restores the defaults.
Note that Reset clears the face selection.

## Observed defaults and alerts

- Opening Thread on a Ø50 cylinder: Type `Symbolic`, Input `Thread Table`,
  Match checked, Standard `Metric Coarse`, Thread Size `M48 x 5`,
  Shaft Diameter `47.399`, Tap Drill Diameter `0`, Thread Limit `Value`,
  Thread Length `10`, Preview checked, Details/Settings collapsed.
- Selecting a Ø50 cylinder shows
  `Thread size to match exactly the diameter of the face selected was not
  found in the thread table. Thread size found is the closest match.` when no
  exact table entry exists.
- `Apply` creates the thread and keeps the dialog open; `OK` creates it and
  closes; `Cancel` creates nothing.
- Switching Input to Manual (or back) clears the face selection.

## Manual capture

The manual screenshots were captured through the object API with the scripts
under
`C:\Users\moodlee_106895394698\.dsh\workspaces\work-3\thread-manual\tools\`:

- `capture_a.py` — entry, dialog default, Type, Face, Reverse Direction,
  Input, Thread Standard (top and bottom), Thread Size, Match.
- `capture_b.py` — Details, Handedness, Method, Number of Starts, Settings,
  Limit modes, Thread Length/HUD, Manual/Taper, Detailed/Extend Start.
- `capture_c.py` / `capture_c2.py` — Preview, Show Result, gear menu, Save
  Favorite As, Collapse, Reset, zero-length validation, no-face OK, planar
  face rejection.
- `create_result_thread1.py`, `create_result_thread2.py`,
  `create_result_thread3b.py` — Symbolic, Detailed and Manual result threads.

The clean result part is `nx_thread_result.prt` (Block 320×140×40 with three
Ø50 / Ø30 / Ø20 cylinders and three Thread features: Symbolic M48×5,
Detailed M30×3.5 and Manual major 16 / minor 13.5 / pitch 2 / angle 60).
