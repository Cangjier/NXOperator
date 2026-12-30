# NX 2606 Slot (Legacy) dialog objects

`op.open_slot(type)` returns a `SlotDialog` for the NX 2606
**Slot (Legacy)** command.  Slot cuts a rectangular, ball-end, U, T or
dovetail shaped slot into a solid body from a planar placement face; the
`Through Slot` option turns it into a slot that runs between a starting and
an ending through face.  On NX 2606 it is a *legacy* command: it is not on
the Home ribbon; the Ctrl+Space command search query `Slot` returns it
under *Commands* as `Slot (Legacy)`.

Every action is real pointer / keyboard input located through OCR; no NX SDK
is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
slot = op.open_slot("Rectangular")          # type chooser -> Rectangular Slot
slot.select_face(1400, 440)                 # planar placement face -> Horizontal Reference
ref = slot.reference()
ref.choose("End Point")                     # -> Select Object (Select end point)
slot.select_object().pick(1055, 222)        # -> Enter Slot parameters
p = slot.parameters()
p.length.set(40); p.width.set(14); p.depth.set(10)
slot.footer().ok()                          # -> Positioning
pos = slot.positioning()
pos.point_onto_point()                      # -> Point onto Point window
m = slot.method()
m.ok()                                      # -> Select target object
m.pick(290, 410)                            # pick the target -> feature created
slot.footer().ok()                          # created; back at placement
```

A `Through Slot` is opened with `through=True` and needs three viewport
picks (placement face, starting through face, ending through face); the
parameter stage then no longer offers `Length`:

```python
slot = op.open_slot("Rectangular", through=True)
slot.select_face(1400, 440)                 # placement face -> Select starting through face
slot.select_face(800, 750)                  # starting through face -> Select ending through face
slot.select_face(1000, 580)                 # ending through face -> parameters (Width / Depth)
p = slot.parameters()
p.width.set(20); p.depth.set(10)
slot.footer().ok()                          # Positioning
slot.footer().ok()                          # created at the initial position
```

## Dialog stages

| Stage window | Contents |
| --- | --- |
| `Slot` | Type chooser: `Rectangular` / `Ball-End` / `U-Slot` / `T-Slot` / `Dove-Tail`; `Through Slot` check box; `OK` / `Back` / `Cancel`; status `Choose Slot type`. Clicking a type row advances straight to that type's placement panel; `OK` is only a fallback. |
| `Rectangular Slot` / `Ball Slot` / `U Slot` / `T Slot` / `Dove Tail Slot` (placement) | `Name`; rows `Solid Face` and `Datum Plane`; `OK` / `Back` / `Cancel`; status `Select planar placement face`. `Datum Plane` opens `Select Object` with the prompt `Select Datum Plane`. A non-planar pick raises the modal `Placement Face Must Be Planar`. |
| Through Slot placement | With `Through Slot` ticked the same panel asks in turn: `Select planar placement face`, `Select starting through face`, `Select ending through face`. A face parallel to the horizontal direction raises `Selected face parallel with horizontal direction`. |
| `Rectangular Slot` (parameters) | `Length` (default 1), `Width` (0.5), `Depth` (0.5); status `Enter Slot parameters`, hint `Arrow shows Length orientation`. Through Slot: only `Width` / `Depth` (Length comes from the through faces). |
| `Ball Slot` (parameters) | `Ball Diameter` (0.5), `Depth` (0.5), `Length` (1). |
| `U Slot` (parameters) | `Width` (0.5), `Depth` (0.5), `Corner Radius` (0.1), `Length` (1). |
| `T Slot` (parameters) | `Top Width` (0.25), `Top Depth` (0.25), `Bottom Width` (0.5), `Bottom Depth` (0.25), `Length` (1). |
| `Dove Tail Slot` (parameters) | `Width` (0.25), `Depth` (0.5), `Angle` (45°), `Length` (1). |
| `Horizontal Reference` | Horizontal direction chooser: `Name`, rows `End Point`, `Solid Face`, `Datum Axis`, `Datum Plane`, `Vertical Reference`; `OK` / `Back` / `Cancel`; status `Select horizontal reference`. |
| `Vertical Reference` | The opposite chooser: same rows plus `Horizontal Reference`; status `Select vertical reference`. |
| `Select Object` | Opened by the reference / datum rows: `Name`, `OK` / `Back` / `Cancel`, prompt such as `Select end point`, `Select solid face`, `Select Datum Axis` or `Select Datum Plane`. |
| `Positioning` | Nine method icons (six in the first row, three in the second), `Reverse Normal`, `OK` / `Back` / `Cancel`; status `Choose Positioning method`; warning `Feature position is underspecified` until the position is complete. |
| `Horizontal`, `Vertical`, `Parallel`, `Perpendicular`, `Parallel at Distance`, `Angular`, `Point onto Point`, `Point onto Line`, `Line onto Line` | Method windows: `Name`, `Identify Solid Face` only on `Horizontal`, `Vertical`, `Parallel` and `Point onto Point`; `OK` / `Back` / `Cancel`. After `OK` the status asks for `Select target object` (Horizontal, Vertical, Parallel, Point onto Point) or `Select target edge/datum` (the other five). |
| `Identify Solid Face` | Opened by the `Identify Solid Face` row of the method windows: `Name`, `OK` / `Back` / `Cancel`. |

There is no gear menu / Reset / favourite in the legacy `Slot` panel: the
title bar only carries `?` and `X`.

## Objects

| Object | Access | Purpose |
| --- | --- | --- |
| `SlotDialog` | `op.open_slot(type, through=False)` | `stage()`, `type()`, `through`, `title()`, `prompt()`, `warning()`, `underspecified()`, `message()`, `snapshot`-free `lines()` / `find()`. |
| `SlotTypeChooser` | `slot.chooser()` | `items`, `row(type)`, `through` (read), `through_slot` (`TrimCheck`), `set_through(state)`, `choose(type)`, `ok/back/cancel`. |
| `SlotPlacement` | `slot.placement()` | `solid_face` / `datum_plane` (`TrimRowButton`), `select_at(x, y)`, `choose_solid_face()`, `choose_datum_plane()`, `prompt()`. |
| `SlotParameters` | `slot.parameters()` | `length`, `width`, `depth`, `ball_diameter`, `corner_radius`, `top_width`, `top_depth`, `bottom_width`, `bottom_depth`, `angle` (`TrimValue`), `field(label)`, `labels()`, `values()`, `set(label, value)`. |
| `SlotReference` | `slot.reference()` | `end_point`, `solid_face`, `datum_axis`, `datum_plane`, `vertical_reference`, `horizontal_reference` rows, `rows()`, `choose(row)`, `end_point_at(x, y)`. |
| `SlotSelectObject` | `slot.select_object()` | `prompt()`, `pick(x, y)`, `ok/back/cancel`. |
| `SlotPositioning` | `slot.positioning()` | `choose(method)` and the nine shortcuts `horizontal()` … `line_onto_line()`, `reverse_normal`, `method()`, `menu()`, `ok/back/cancel`. |
| `SlotMethod` | `slot.method()` | `name()`, `has_identify_solid_face()`, `identify_solid_face()`, `ok()`, `pick(x, y)`, `back()`, `cancel()`, `prompt()`, `name_field()`. |
| `SlotFooter` | `slot.footer()` | `buttons()`, `ok()`, `back()`, `cancel()`. |
| `SlotName` | `slot.name()` | `value()`, `set(text)` for the `Name` field (shown by the placement and method windows; the NX 2606 parameter panels have no `Name` row). |
| `SlotDialog.open_chooser(op)` | classmethod | Opens Slot (Legacy) and stops at the type chooser (for screenshots / inspecting `chooser()`); `op.open_slot(type)` = `open_chooser` + `select_type(type)`. |

## Constants

| Constant | Value |
| --- | --- |
| `SLOT_ENTRY` | `Ctrl+Space command search > Slot (Legacy)` |
| `SLOT_TYPES` | `Rectangular`, `Ball-End`, `U-Slot`, `T-Slot`, `Dove-Tail` |
| `SLOT_FIELDS` | field tuple per type (see the stage table above) |
| `SLOT_THROUGH_FIELDS` | per-type field tuple without `Length` (verified for Rectangular: `Width`, `Depth`) |
| `SLOT_POSITIONING_METHODS` / `SLOT_POSITIONING_ICONS` | the nine methods and their icon centres inside the 322×183 `Positioning` window |
| `SLOT_METHOD_PROMPTS` | status prompt after `OK` per method |
| `SLOT_REFERENCE_TYPES` / `SLOT_REFERENCE_PROMPTS` | reference rows and their `Select Object` prompts |
| `SLOT_STATUS` | status prompt text per stage |
| `SLOT_UNDERSPECIFIED` | `Feature position is underspecified` |
| `SLOT_ERRORS` | `Placement Face Must Be Planar`, `Selected face parallel with horizontal direction` |

## Notes

- The chooser rows are radio buttons; OCR reads them as `OU-Slot`,
  `OT-Slot`, `O Dove-Tail`.  `_match_type()` / `SlotTypeChooser.row()`
  match the type key as a substring, so the stray radio glyph is tolerated.
- The `Horizontal Reference` / `Vertical Reference` window title equals the
  opposite-reference row label; `SlotReference` ignores lines on the title
  bar when locating rows.
- `Set Arc Position` / `General` do not exist for Slot; the nine
  positioning methods above are the complete method set observed on NX 2606.
- **Through Slot quirk:** `through=True` / `chooser.set_through(True)` ticks
  the check box (verified visually).  On NX 2606 the Through flow was
  observed (`Select starting through face` → `Select ending through face` →
  `Width`/`Depth` parameters without `Length`) after the first tick in a
  session, but repeated re-opens of the chooser with the box visibly ticked
  fell back to the blind flow (`Horizontal Reference`).  Treat `prompt()`
  after the placement-face pick as the authority: `Select starting through
  face` means the Through flow is active; otherwise cancel and reopen the
  command.
