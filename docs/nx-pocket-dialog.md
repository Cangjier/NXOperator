# NX 2606 Pocket (Legacy) dialog objects

`op.open_pocket(type)` returns a `PocketDialog` for the NX 2606
**Pocket (Legacy)** command.  Pocket cuts a cylindrical, rectangular or
general-shaped pocket into a solid body from a planar placement face.  On NX
2606 it is a *legacy* command: it is not on the Home ribbon and not in
Home > Base > More; the Ctrl+Space command search query `Pocket (Legacy)`
returns it.  (The plain query `Pocket` lists it under *Other Commands* together
with point and polygon commands.)

Every action is real pointer / keyboard input located through OCR; no NX SDK
is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
pocket = op.open_pocket("Cylindrical")      # type chooser -> placement
pocket.select_face(900, 450)                # -> Enter Pocket parameters
p = pocket.parameters()
p.diameter.set(20)                          # Pocket Diameter
p.depth.set(12)
p.floor_radius.set(3)
p.taper_angle.set(5)
pocket.footer().ok()                        # -> Positioning
pos = pocket.positioning()
pos.point_onto_point()                      # -> Point onto Point window
pos.ok()                                    # -> Select target object
pos.select_target_at(834, 220)              # -> Select tool edge
pos.select_tool_edge_at(1002, 377)          # -> Set Arc Position
pos.choose_arc_position("Arc Center")       # created; back at placement
```

Rectangular pockets need a **Horizontal Reference** between the placement
face and the parameters:

```python
pocket = op.open_pocket("Rectangular")
pocket.select_face(900, 450)                # -> Horizontal Reference
m = pocket.method()
m.choose_reference("End Point")             # -> Select Object
m.select_at(358, 365)                       # -> Enter Pocket parameters
p = pocket.parameters()
p.length.set(40); p.width.set(25); p.depth.set(12)
p.corner_radius.set(4); p.floor_radius.set(2); p.taper_angle.set(0)
pocket.footer().ok()                        # -> Positioning
pocket.footer().ok()                        # created at the initial position
```

## Dialog stages

| Stage window | Contents |
| --- | --- |
| `Pocket` | Type chooser: `Cylindrical` / `Rectangular` / `General`; `OK` / `Back` / `Cancel`; status `Choose Pocket type`. `Cylindrical` and `Rectangular` stay at the chooser until `OK`; `General` launches the separate `General Pocket` command. |
| `Cylindrical Pocket` / `Rectangular Pocket` (placement) | `Name`; rows `Solid Face` and `Datum Plane`; `OK` / `Back` / `Cancel`; status `Select planar placement face`.  Pressing `Datum Plane` opens a `Select Object` window with the prompt `Select Datum Plane`. |
| `Cylindrical Pocket` (parameters) | `Pocket Diameter` (default 20), `Depth` (default 0.5), `Floor Radius` (default 0), `Taper Angle` (default 0); status `Enter Pocket parameters`. |
| `Rectangular Pocket` (parameters) | `Length`, `Width`, `Depth`, `Corner Radius`, `Floor Radius`, `Taper Angle` (defaults 1 / 1 / 1 / 0 / 0 / 0). |
| `Positioning` | Nine method icons (six in the first row, three in the second), `Reverse Normal`, `OK` / `Back` / `Cancel`; status `Choose Positioning method`; warning `Feature position is underspecified` until the position is fully constrained. |
| `Horizontal Reference` | Reference chooser for the Horizontal *and* Vertical methods: `Name`, rows `End Point`, `Solid Face`, `Datum Axis`, `Datum Plane`, `Vertical Reference`; `OK` / `Back` / `Cancel`; status `Select horizontal reference`. |
| `Parallel`, `Perpendicular`, `Parallel at Distance`, `Angular`, `Point onto Point`, `Point onto Line`, `Line onto Line` | Method windows: `Name`; `Identify Solid Face` only on `Parallel` and `Point onto Point`; `OK` / `Back` / `Cancel`.  After `OK` the status asks for `Select target object` (Parallel, Point onto Point) or `Select target edge/datum` (the other methods). |
| `Select Object` | End Point / Datum Plane / reference picker: `Name`, `OK` / `Back` / `Cancel`, prompt such as `Select end point` or `Select Datum Plane`. |
| `Set Arc Position` | `End Point` / `Arc Center` / `Tangent Point`, `OK` / `Back` / `Cancel`; shown after the tool edge of a circular pocket is picked.  Choosing a row commits the positioning. |
| `Identify Solid Face` | Opened by the `Identify Solid Face` row of the `Parallel` / `Point onto Point` method windows: `Name`, `OK` / `Back` / `Cancel`; status `Select cylindrical or conical face`. |
| `General Pocket` | `Selection Steps` icon grid; `Filter` (`Collector`); `Outline Alignment Method` (`Align Ends`); `Placement Radius`, `Floor Radius`, `Corner Radius` (each followed by a `Constant` method row); `Reverse Pocket Region`; `Attach Pocket` (checked); `Confirm Upon Apply`; `OK` / `Apply` / `Cancel`. |

There is no gear menu / Reset / favourite in the legacy `Pocket` panel: the
title bar only carries `?` and `X`.

## Objects

| Object | Methods |
| --- | --- |
| `pocket.chooser()` | `items` (Cylindrical / Rectangular / General); `choose(name)`, `ok()`, `back()`, `cancel()`. |
| `pocket.select_type(name)` | Choose a type and wait for the next stage. |
| `pocket.name()` | `PocketName`: `value()`, `set(text)` for the `Name` field. |
| `pocket.placement()` | `solid_face` / `datum_plane` (`TrimRowButton`: `click()`, `exists()`); `select_at(x, y)`; `prompt()`. |
| `pocket.select_face(x, y)` | Pick the planar placement face; returns `{"stage": ..., "values": ...}`. |
| `pocket.parameters()` | `PocketParameters`: `diameter`, `depth`, `floor_radius`, `taper_angle`, `length`, `width`, `corner_radius` (`TrimValue`: `set(v)`, `value()`); `field(label)`, `labels()`, `values()`, `set(label, v)`, `footer`. |
| `pocket.positioning()` | `PocketPositioning`: `choose(name)` and aliases `horizontal()`, `vertical()`, `parallel()`, `perpendicular()`, `parallel_at_distance()`, `angular()`, `point_onto_point()`, `point_onto_line()`, `line_onto_line()`; `reverse_normal` (`TrimRowButton`); `method()`; `ok()` / `back()` / `cancel()`; `menu()`. |
| `pocket.method()` | `PocketMethod`: `title()`, `prompt()`, `name()`, `has_identify_solid_face()`, `identify_solid_face()`, `references()`, `choose_reference(name)`, `arc_positions()`, `choose_arc_position(name)`, `select_at(x, y)`, `ok()` / `back()` / `cancel()`. |
| `pocket.general()` | `PocketGeneral`: `filter`, `outline_alignment_method` (`PocketDropdown`: `value()`, `open_menu()`, `items()`); `placement_radius`, `floor_radius`, `corner_radius` (`TrimValue`); `reverse_pocket_region`, `attach_pocket`, `confirm_upon_apply` (`TrimCheck`: `checked()`, `toggle()`, `set_checked()`); `radii()`; `ok()` / `apply()` / `cancel()`. |
| `pocket.footer()` | `PocketFooter`: `buttons()`, `ok()`, `apply()` (General Pocket), `back()`, `cancel()`. |
| `pocket.prompt()` / `pocket.warning()` | Status-bar prompt (bottom left) and the warning line (bottom centre). |
| `pocket.stage()` / `pocket.type()` / `pocket.method_name()` | Current stage, selected type and active positioning method. |
| `pocket.exists()` / `pocket.refresh()` / `pocket.focus()` / `pocket.message()` | Lifecycle and the modal Message / Error / Alert reader. |
| `pocket.help()` / `pocket.close_titlebar()` | The title-bar `?` and `X`. |

`stage()` returns `type`, `placement`, `parameters`, `positioning`, `method`,
`reference`, `select_object`, `arc_position`, `identify`, `general` or
`unknown`.

## Observed option lists

* Types: `Cylindrical`, `Rectangular`, `General`
* Cylindrical parameters: `Pocket Diameter`, `Depth`, `Floor Radius`, `Taper Angle`
* Rectangular parameters: `Length`, `Width`, `Depth`, `Corner Radius`, `Floor Radius`, `Taper Angle`
* Positioning methods (icon order): `Horizontal`, `Vertical`, `Parallel`, `Perpendicular`, `Parallel at Distance`, `Angular`, `Point onto Point`, `Point onto Line`, `Line onto Line`
* Horizontal / Vertical Reference rows: `End Point`, `Solid Face`, `Datum Axis`, `Datum Plane`, `Vertical Reference` / `Horizontal Reference`
* Set Arc Position rows: `End Point`, `Arc Center`, `Tangent Point`
* General Pocket radii: `Placement Radius`, `Floor Radius`, `Corner Radius` (method row `Constant`)
* General Pocket check boxes: `Reverse Pocket Region`, `Attach Pocket` (default checked), `Confirm Upon Apply`
* General Pocket footer: `OK`, `Apply`, `Cancel`
* Method windows with `Identify Solid Face`: `Parallel`, `Point onto Point`

## Behaviour observed on NX 2606

* **Face pick timing** – after the placement face is clicked the panel briefly
  disappears (about 0.5–1.5 s) and then returns with the parameter fields or
  the Horizontal Reference chooser.  `select_face` waits for the stage change
  instead of assuming the window stayed open.
* **Cylindrical** – placement face -> parameters -> Positioning.  Any of the
  nine methods can be used; `OK` in the method window asks for the target
  pick; the method window stays open while the target is selected.
* **Rectangular** – placement face -> `Horizontal Reference` (orientation)
  -> `Select Object` endpoint pick -> parameters -> Positioning.  Picking the
  endpoint advances straight to the parameters stage (no extra `OK` needed).
  Pressing `OK` in `Positioning` while the position is still underspecified
  creates the pocket at the initial placement point and orientation, and the
  wizard returns to the placement stage.
* **Point onto Point (cylindrical)** – a target object is requested first
  (for example a block vertex), then `Select tool edge` (the circular tool
  edge of the pocket preview), then `Set Arc Position` (`End Point` / `Arc
  Center` / `Tangent Point`).  Choosing the arc position commits the pocket
  and the wizard returns to the placement stage.
* **Point onto Point (rectangular)** – target object, then the rectangular
  tool edge, then back to `Positioning` (the constraint is added; the warning
  stays until the position is fully constrained, or `OK` creates the pocket).
* **Method prompts** – after `OK`: `Parallel` / `Point onto Point` prompt
  `Select target object`; `Perpendicular` / `Parallel at Distance` /
  `Angular` / `Point onto Line` / `Line onto Line` prompt `Select target
  edge/datum`; `Horizontal` / `Vertical` open the `Horizontal Reference`
  chooser and its rows open `Select Object` with `Select end point` and
  friends.
* **General** – choosing `General` in the type chooser launches the separate
  `General Pocket` command (taller panel, `OK` / `Apply` / `Cancel`).

The default parameter values persist between invocations of the command in the
same NX session (the second Cylindrical run already showed 20 / 12 / 3 / 5).
