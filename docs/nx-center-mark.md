# NX 2606 PMI Center Mark walkthrough

Reusable UI automation for the NX 2606 **PMI Center Mark** command.  The
library drives the real user interface (OCR + mouse + keyboard) and never
imports an NX SDK.

This document was refreshed by the work-3 Center Mark manual round on
2026-12-25.  The dialog was docked on the **right** edge in this run; earlier
evidence found it on the left.  The helpers now locate the titled window and
use its real rectangle, so both dock positions work.

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Application | Title-bar chevron → `PMI` (or click the visible `PMI` ribbon tab) |
| Ribbon | PMI tab → Supplemental Geometry group → Center Mark (top icon of the three-icon stack; below it are Centerline and Bolt Circle Centerline) |
| Dialog | `Center Mark`, 322 px wide, docked left or right. This run: right, x=1493, initial height ≈ 266 px (grows with expanded groups) |
| Title bar | gear (Dialog Options), Help `?`, Close `×` |
| Groups | `Location`, `Orientation`, `Associated Objects`, `Settings` → `Legend`, `Dimensions`, `Angle`, `Style` |
| Footer | `OK` / `Apply` / `Cancel`; OK reads `OK` while disabled and `< OK >` (sometimes OCR `OK »`) when valid |

## Dialog contents

### Location

- `Select Object (n)`: a **circular edge / arc**.  Picking an edge updates the
  count and shows a preview attachment.
- After the first pick NX asks to `Define position for center mark`; click the
  circle centre (or a point in its plane).  Only then do OK / Apply enable.
- `Create Multiple Center Marks`: with it checked, additional circular edges
  can be selected before the position click; a single OK creates one mark on
  each selected circle.
- Shift-click an already selected circle removes it from the selection.

### Orientation

Expanded on this part: **Lock Plane** (checkbox), **Alternate Plane**
(disabled/greyed) and **Specify Plane** (with a small plane picker icon).
The former `Project onto Plane` / `Section Plane` entries described by the NX
help were not visible for this part/fixture.

### Associated Objects

A second `Select Object (n)` row with its own picker.  For the fixture used
here it was greyed out while no associated object was available.

### Settings

| Subgroup | Controls (NX 2606) |
| --- | --- |
| `Legend` | Diagram of the mark with A / B / C dimension letters |
| `Dimensions` | `(A) Gap` default **1.5000**, `(B) Center Cross` default **3.0000**, `(C) Extension` default **5.0000**; `Set Extension Individually`; `Display as Center Point` |
| `Angle` | `Value` (default 0, degree unit dropdown) and `Associative` |
| `Style` | `Color` (black swatch → **Object Color** palette), `Width` (0.35 mm default) |

`Set Extension Individually` lets the four legs be dragged individually and
disables the single `(C) Extension` field.  `Display as Center Point` disables
the three dimension fields and Set Extension Individually, drawing only the
centre point.

Width dropdown values observed: **0.13, 0.18, 0.25, 0.35, 0.50, 0.70, 1.00,
1.40, 2.00 mm**.

`Color` opens the **Object Color** dialog: `Find`, `Subsets` (All By Color),
an 11-column swatch palette, `Inherit → Select Object`, `OK` / `Cancel`.  The
palette grid starts 26 px from the panel's left edge and 97 px from its top;
swatches are 24×27 px.  Row 1 is the grayscale row, row 2 column 2 is pure
red.

### Title-bar gear menu

Observed items: **Dialog Options** (submenu), **Save Favorite** (disabled
until a favorite exists), **Save Favorite As...**, **Collapse Dialog**,
**Reset**, **Help (F1)**.  `Reset` restores the default dimensions / angle /
style and clears `Create Multiple Center Marks`; it does not remove marks
already applied.

### Dialog memory

NX remembers the last-used selection and settings between invocations.  After
creating marks and reopening the command, the previous circle can still be in
`Select Object (1)` and the previous dimensions/angle/color/width are
restored.  Use Shift-click to deselect an old circle, or `Reset` in the gear
menu to restore defaults.  The object API's `footer.cancel()` closes the
command without applying a pending preview; an `Apply` already committed
stays in the model.

## Python usage

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
cm = op.open_center_mark()                 # returns CenterMarkDialog

cm.location.select((876, 780))             # circular edge / arc in the viewport
cm.location.define_position((876, 793))    # center position; OK now enabled
cm.settings.dimensions.set_gap(2.0)
cm.settings.dimensions.set_center_cross(4.0)
cm.settings.dimensions.set_extension(7.0)
cm.settings.dimensions.toggle_set_extension_individually()
cm.settings.dimensions.toggle_display_as_center_point()
cm.settings.angle.set_value(30)
cm.settings.angle.toggle_associative()
cm.settings.style.choose_width("0.70 mm")

color = cm.settings.style.open_color_dialog()
color.click_swatch(2, 2)                   # row 2 / column 2 = pure red
color.ok()

cm.footer.apply()                          # keeps the dialog open
cm.footer.cancel()                         # closes the command; marks stay
```

Other objects: `cm.orientation.expand()` / `.items()` / `.choose(name)`,
`cm.associated.expand()` / `.select(point)`, `cm.settings.legend.expand()`,
`cm.settings.style.open_width_menu()`, `cm.dialog_options.open_menu()` /
`.reset()` / `.collapse()` / `.help()` / `.close()`.

The original function helpers remain available:

```python
from nxoperator.centermark import add_center_mark

op = NXOperator("Designcenter")
add_center_mark(op, [(876, 780)], position_point=(876, 793))

# multiple circular edges at once
add_center_mark(op, [(505, 608), (1330, 640)], multiple=True)
```

## Implementation notes

- The dialog rectangle is found by the window title `Center Mark`.  The OCR
  scan uses that window's horizontal bounds but scans the full vertical
  extent below the title bar, because Windows' reported window height can lag
  behind a group that was just expanded.
- The panel may be docked left or right.  When it is on the right, the old
  viewport-dismiss click at `x+1650` lands inside the panel; the code now
  clicks a blank viewport point at `x+600, y+250`.
- Numeric cells are edited by double-click, `Home`, `Shift+End`, `Delete`,
  typing and `Tab`.  OCR occasionally appends a cursor/stray digit
  (`4.00001`); verification uses a 1e-3 tolerance.  The Angle `Value` is a
  wide combo whose digit OCR can drop, so the fallback click point is derived
  from the `Value` label rather than the right panel edge.
- `Create Multiple Center Marks` and the other checkboxes are toggles in the
  object API (`toggle_*`), not state-aware setters: NX does not expose the
  checked state through OCR.  The manual captures establish the starting
  state before toggling.
- The `CenterMarkLocation.ok_enabled()` / `footer.ok_enabled()` helpers accept
  OCR's `< OK >`, `OK >` and `OK »` spellings.
- The color dialog can be visible while the Center Mark panel is still behind
  it; `CenterMarkColorDialog` chooses the bottom-most OK / Cancel match so it
  does not press the parent dialog's buttons.

## Offline tests

`tests/test_centermark.py` drives the legacy helpers against a state machine
that mimics the title menu, ribbon icon, dialog and OK button.  The object API
is covered by `tests/test_centermark_objects.py` against a right-docked dialog
state machine with real geometry for the numeric rows.

No NX instance is needed for either test file.
