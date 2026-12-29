# NX 2606 Measure dialog objects

`op.open_measure()` returns a `MeasureDialog` for the NX 2606 **Measure**
command. The command lives on the **Analysis** tab (its **Measure** group
holds `Measure` and `More`), and is also reachable through Ctrl+Space search.
Documentation desktop: 1832x1026, the dialog is the 322 px wide docked window
titled `Measure` at the top-right of the graphics window.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dlg = op.open_measure()
dlg.object_type.set("Object")          # Object / Point / Vector / Object Set / Point Set / CSYS
dlg.method.set("Free")                 # Free / Pairs of Objects / Chain of Objects / From Reference Object
dlg.selection.pick(760, 560)           # pick geometry in the viewport
dlg.list.rows()                        # [{'name': 'Object 1', 'rule': '(1) Single Face:', ...}]
dlg.results.counter()                  # (displayed, total), e.g. (1, 2) for a face
dlg.filter.enabled_types()             # the Result Filter buttons currently switched on
dlg.settings.expand()                  # reveal Associative / Display Annotation / ...
dlg.footer.ok()                        # or footer.apply() / footer.cancel()
```

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

## Objects

| Object / method | Purpose |
| --- | --- |
| `dlg.object_type` | The six **Object to Measure** radios (`Object`, `Point`, `Vector`, `Object Set`, `Point Set`, `CSYS`): `value()` reads the teal selected radio, `set(name)` clicks it, `point(name)` returns the radio's screen point. |
| `dlg.method` | The four **Measurement Method** radios (`Free`, `Pairs of Objects`, `Chain of Objects`, `From Reference Object`), with `value()` / `set()` / `point()`. |
| `dlg.selection` | The pick slot and its prompt: `label()` (for example `Select Object (1)`), `count()` (the larger of the slot count and the List rows, so solid-body picks report correctly), `prompt()` (`Select an object`, `Select a point`, `Select a vector`, `Select a set`, `Select a point set`, `Select a CSYS`), `activate()`, `pick(x, y)`, `clear()`. |
| `dlg.list` | The picked-object List: `rows()` returns `{"name", "rule", "y", "x"}` per row (`rule` carries `(1) Single Face:` / `(1) Single Curve` / `(1) Single Body:` / `(2) Objects` / `Point(...)` / `Vector(...)`), `count()`, `button(action)` for `remove` / `up` / `up-all` / `down`, and `remove()`, `move_up()`, `move_down()`, `select(i)`. The placeholder row (`Select an object` / `Select a point` ...) is skipped. |
| `dlg.results` | The Result Filter counter: `counter()` / `displayed()` / `total()` parse `Displaying n of m measurements`; `rows()` reads the floating result box rows (Length, Area, Volume, Distance, Point, ...) through screen OCR. |
| `dlg.filter` | The seven Result Filter buttons: `point(name)`, `enabled(name)` (light-orange on-background), `toggle(name)`, `set(name, bool)`, `enabled_types()`. Types: `Distance`, `Curve/Edge`, `Angle`, `Face`, `Body`, `Extreme`, `Others`. |
| `dlg.settings` | `Hints` / `Settings` groups: `header(name)`, `expanded()`, `expand()`, `collapse()`, `items()` (Associative, Display Annotation, Create Geometry, Fix at Current Timestamp, Reference CSYS, Send Results to Console, Show Results in the Information Window, Present Hints, Value Only Scene Dialog, Preferences), `row(name)`, `toggle(name)`, `reference_csys()`. |
| `dlg.footer` | `ok()`, `apply()`, `cancel()`. |
| `dlg.options` | Title-bar gear menu (Dialog Options): `open_menu()` (returns the visible items), `choose(name)` (Measure (Less) / Measure (More) / Hide Collapsed Groups / Save Favorite / Save Favorite As... / Collapse Dialog / Reset / Help), `close_menu()`, `collapse_dialog()`, `reset()`, `help()`. |
| `dlg.read_lines()`, `dlg.capture(path)`, `dlg.exists()`, `dlg.focus()` | OCR lines inside the dialog (with a screen fallback when the expanded dialog outgrows the window capture), a screenshot, presence and focus. |

## Observed NX 2606 behaviour

* **Object to Measure** - picking `Object` shows `Select Object (n)` /
  `Select an object`; `Point` gives `Select a point`; `Vector` gives
  `Select a vector`; `Object Set` gives `Select a set`; `Point Set` gives
  `Select a point set` and adds an `Add New Set` row plus the create /
  complete icons; `CSYS` gives `Select a CSYS`.
* **Selection rules HUD** (in the graphics window above the geometry):
  * Face rule: `Single Face`, `Tangent Faces`, `Adjacent Faces`,
    `Feature Faces`, `Body Faces`, `Region Faces`, `Tangent Region Faces`.
  * Curve rule: `Single Curve`, `Connected Curves`, `Tangent Curves`,
    `Feature Curves`, `Face Edges`, `Sheet Edges`, `Body Edges`,
    `Vertex Edges`.
  * Body rule: `Single Body`, `Feature Bodies`.
  * The right-hand `...` button opens an **Options** window with
    `Chain Between` and `Tangent Angle (Degrees)` (default `0.5000`) and
    `Close`.
* **Selection Filter** (main toolbar, left of the graphics area):
  `No Selection Filter`, `Component`, `Curve`, `Datums`, `Edge`, `Face`,
  `Facet Body`, `Plane`, `Point`, `Sheet Body`, `Solid Body`. Solid bodies are
  picked with the `Solid Body` filter; the pick slot keeps showing
  `Select Object (0)` while the List rows carry the bodies.
* **Results** are drawn in a floating box near the picked geometry, not in
  the dialog. A face gives Area / Perimeter / Centroid, an edge gives Length /
  Curve Start Point / Curve End Point (and direction), a body with Free gives
  Volume / Area, and two bodies give Minimum Distance. `Displaying n of m
  measurements` in the dialog counts the rows in that box.
* **Measurement Method** - `Free` measures each object and all pairs;
  `Pairs of Objects` measures (1,2), (3,4), ...; `Chain of Objects` measures
  neighbours along the list; `From Reference Object` measures the first object
  against each of the rest. The tooltip on the selected method reads
  `Chain of Objects - Measures a series of objects.`
* **Hints** shows method-aware tips while a method is active, for example
  `For Projected Distance, select a datum axis or define a vector using the
  Vector option.`, `For Thickness, select the body where the point on face is
  located.`, `For Relative Point measurement, select or define a CSYS using
  the CSYS option.` and `For Circle measurement, select or define two points
  using the Point option.`
* **Settings** (expanded): `Associative`, `Display Annotation`, `Create
  Geometry`, `Fix at Current Timestamp`, `Reference CSYS` (combo, default
  `Absolute - Work Part`), `Send Results to Console`, `Show Results in the
  Information Window`, `Present Hints`, `Value Only Scene Dialog`,
  `Preferences`. Hovering `Display Annotation` reads `Displays all measurement
  results as annotations in the graphics window on OK or Apply.` and hovering
  `Create Geometry` reads `Creates geometry from the measurement results.`
* **Footer** - `OK` applies and closes, `Apply` keeps the dialog open and
  clears the current results, `Cancel` closes without keeping the measurement.
  `Reset` clears the picked objects.
* **Gear menu** - `Measure (Less)` / `Measure (More)` (check-mark on the
  active style), `Hide Collapsed Groups`, `Save Favorite` (disabled until a
  favorite exists), `Save Favorite As...`, `Collapse Dialog` (the dialog
  collapses to its title bar), `Reset`, `Help` (F1).

## Tests

`tests/test_measure_dialog.py` covers the catalogues, radio/selection/
result/list/filter/settings parsing and the click points of the wrapper.
