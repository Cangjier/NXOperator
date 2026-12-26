# NX 2606 Groove dialog objects

`op.open_groove(type="Rectangular")` returns a `GrooveDialog` for the NX 2606
**Groove** command. The entry observed on this build is
**Home → Base → More → Detail Feature → Groove** (command search: `Groove`).
The command is a four-stage, legacy-style wizard; every stage is its own
docked window on the right edge of the 1832×1026 desktop. The wrapper finds
the current window by title (strip trailing spaces) and refreshes it on every
call.

```python
from nxoperator import NXOperator

op = NXOperator()
groove = op.open_groove("Rectangular")   # type chooser -> placement stage
outcome = groove.select_face(900, 520)   # -> parameters stage
print(outcome["values"])                 # {"Groove Diameter": 37.5, "Width": 13.0}
groove.parameters().set("Groove Diameter", 40)
groove.parameters().set("Width", 14)
groove.footer().ok()                     # -> Position Groove
print(groove.underspecified())           # True until a position is chosen
result = groove.accept_initial_position()  # OK -> created, back to placement
groove.footer().cancel()                 # leave the command
```

## Stages and objects

| Stage | Window title | Objects |
| --- | --- | --- |
| Type chooser | `Groove` | `chooser()` with `items`, `choose(type)`; `footer()` (OK / Back / Cancel); status `Choose Groove type` |
| Placement | `Rectangular Groove`, `Ball End Groove`, `U Groove` | `name()` (`value()`, `set(text)`), `select_face(x, y)`, `footer()`; status `Select placement face`; OK disabled until a face is picked |
| Parameters | same as placement | `parameters()`: `diameter`, `width`, `ball_diameter`, `corner_radius` (`TrimValue`: `value()`, `set(v)`), `labels()`, `values()`, `set(label, v)`; status `Enter Groove parameters` |
| Position | `Position Groove` | `position()`: `name`, `identify_solid_face.open()` -> the separate `Identify Solid Face` window (`select_identify_face(x, y)`), `select_target_edge(x, y)`, `click_point(x, y)`, `underspecified()`, `footer`; status `Select target edge or OK to accept initial position` |
| Identify Solid Face | `Identify Solid Face` | `stage() == "identify"`; `Name`, `OK` / `Back` / `Cancel`, status `Select cylindrical or conical face`; `select_identify_face(x, y)` returns to the Position stage |

Shared helpers on `GrooveDialog`: `stage()`, `type()`, `prompt()`, `status()`,
`underspecified()`, `message()` (returns and dismisses a modal Message / Error /
Alert window), `select_type(type)`, `select_face(x, y)`,
`accept_initial_position()`, `footer()` (`buttons()`, `ok()`, `back()`,
`cancel()`), `help()` and `close_titlebar()`.

## Parameter fields per type

| Type | Numeric fields (screen order) |
| --- | --- |
| Rectangular | Groove Diameter, Width |
| Ball End | Groove Diameter, Ball Diameter |
| U Groove | Groove Diameter, Width, Corner Radius |

The numeric fields are plain NX legacy text fields: double-click the value,
Home / Shift+End / Delete, type the new value and press Enter (implemented by
`TrimValue.set`). Each value row has an `mm` unit selector at its right edge.
The placement and Position stages carry a `Name` text field; the parameters
stage does not.  The Name field in this legacy wizard did not accept typed
text in some runs (it stayed blank while the command itself worked), so
`GrooveName.set` is best effort.

## Observed behaviour (NX 2606)

* The type chooser defaults to the last used type. Clicking a type row
  selects it and advances to the placement window (pressing OK during the
  transition also works).
* Only a cylinder or conical placement face of a non-Groove feature is
  accepted. Clicking any other face raises the modal `Error` window
  `Face must be cylinder or conical`; `select_face()` returns
  `{"error": "Face must be cylinder or conical"}` and dismisses it.
* The parameters stage shows the picked face in the status area
  (for example `Face of Cylinder(1)`), and the groove preview is displayed as
  a disc/ring on that face.
* After OK on the parameters stage the disc is positioned at the pick point.
  The Position window shows `Feature position is underspecified` until the
  position is resolved. `OK` accepts the initial position and creates the
  groove, then the wizard returns to the placement stage for the next groove.
* `Identify Solid Face` is a command row, not a check box: it opens a separate
  `Identify Solid Face` window (`Name`, `OK` / `Back` / `Cancel`, status
  `Select cylindrical or conical face`) and zooms the view to the groove tool
  disc.  Picking a non-cylindrical face returns to the Position stage with the
  status `Face selected was not cylindrical or conical`; picking a cylinder
  face returns with the prompt `Select tool edge` (the next step of the
  edge-based positioning flow).
* Selecting a target edge on the Position stage clears
  `Feature position is underspecified`; pressing `OK` then creates the groove
  positioned at that edge.  Accepting an invalid target-edge position raises
  the modal `Message` window `Original face cannot be replaced.` and the
  groove is not created.
* After OK on the Position stage the wizard returns to the placement stage.
  `Back` or `Cancel` on the Position stage closes the command without
  creating the pending groove (observed on this build), as does `Cancel` on
  the placement stage.
* There is no gear menu, Reset or favourite in this legacy wizard: the title
  bar only carries `?` (help) and `X` (close).

Live validation (NX 2606, English UI, 1832×1026) created all three types on a
Ø60 × 80 mm cylinder (`nx_groove_manual.prt` in the work-3 evidence release).
