# NX 2606 viewport mouse operations

This page documents the mouse behaviour measured on the real Siemens
Designcenter / NX 2606 viewport (1832×1026 desktop) in **Modeling, Sketch,
PMI, Assembly and Drafting**. The same catalogue is available in code as
`NXOperator.nxoperator.mouse.NX_MOUSE_ACTIONS` / `op.mouse.actions`.

The screenshots named below, the raw captures and the NX part used for the
probe are packaged in the `nx-mouse-evidence.zip` and `nx-mouse-manual.zip`
assets of the [nx release](https://github.com/Cangjier/ai-cad/releases/tag/nx).
The AI-CAD comparison is in the `ai-cad-mouse-*.zip` assets of the
[ai-cad release](https://github.com/Cangjier/ai-cad/releases/tag/ai-cad).

## The NX 2606 mouse map

| Operation | NX 2606 effect | Observed in |
| --- | --- | --- |
| Hover | Pre-highlight + object name tooltip (e.g. `Revolve(3)`) | Modeling, Sketch |
| MB1 click | Select face / feature / sketch curve / component / PMI / drawing object | all modules |
| Ctrl + MB1 click | Add to selection | Modeling, PMI, Assembly |
| Shift + MB1 click | Toggle object out of the selection | Modeling, Assembly |
| MB1 drag | Red rubber-band box select (also when the drag starts on a face) | all modules |
| Shift / Ctrl + MB1 drag | Still rubber-band box select | Modeling |
| Alt + MB1 drag | No view navigation change observed | Modeling |
| MB1 double-click | Default action: opens the feature edit dialog (e.g. Revolve) | Modeling |
| MB1 drag on a sketch curve | Moves the curve and re-solves constraints | Sketch |
| MB3 click on empty | `View Shortcut Menu` (Refresh, Fit, Zoom, Pan, Rotate, Display Style, Orient View, Repeat Command, …) | all modules |
| MB3 click on an object | Object context menu + compact quick toolbar | all modules |
| MB3 hold + drag | Small icon popup palette; no view change | Modeling |
| MB3 double-click | `View Shortcut Menu` | Modeling |
| MB2 drag | Rotate about the view centre | modeling / sketch / PMI / assembly |
| Shift + MB2 drag | Pan | modeling / sketch / PMI / assembly |
| Ctrl + MB2 drag | Dynamic zoom | modeling / sketch / PMI / assembly |
| Alt + MB2 drag | Rotate (Alt does not change the middle-button orbit) | Modeling |
| MB2 + MB3 drag | Pan | Modeling |
| MB1 + MB2 drag | Zoom | Modeling |
| Wheel | Zoom about the cursor | all modules |
| Shift / Ctrl / Alt + Wheel | No view change observed | Modeling |
| MB2 click (idle) | No visible action | Modeling |
| MB3 in Sketch during a command | Opens the command/view context menu (`s06-rmb-during-line.png`) | Sketch |
| PMI label MB1 click / drag | Selects the annotation (green attached geometry); drag moves its placement | PMI |
| PMI label MB3 | Annotation-specific context menu (e.g. `Annotations.PmiDiameterDimension`) | PMI |
| Assembly component MB1 / MB3 | Selects the whole component / component context menu | Assembly |
| Drafting MB2 drag | Pans the drawing sheet (not a 3D rotation) | Drafting |
| Drafting MB1 drag / MB3 | Box select / view shortcut menu on the sheet | Drafting |

Notes:

* In Modeling/Sketch/PMI/Assembly, **left drag never orbits and right drag never
  pans**; the middle button owns rotation. This is the opposite of the current
  AI-CAD 3D viewport and is the main discrepancy tracked by the AI-CAD issue.
* The **Drafting** viewport is a 2D sheet: MB2 drag pans instead of rotating.
* `Shift`/`Ctrl`/`Alt` + wheel and `Alt`+MB1 were exercised and produced no
  camera change; they are recorded as no-ops rather than navigation chords.

## Python objects

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
mouse = op.mouse

mouse.hover(900, 390)                    # pre-highlight
mouse.select(900, 390)                   # MB1
mouse.add_select(1080, 720)              # Ctrl + MB1
mouse.box_select(600, 250, 1000, 800)    # MB1 drag
mouse.edit(900, 390)                     # MB1 double-click
mouse.context_menu(400, 300)             # MB3
mouse.rotate(900, 500, dx=150, dy=60)    # MB2 drag
mouse.pan(900, 500, dx=150, dy=60)       # Shift + MB2
mouse.zoom_drag(900, 500, dx=150, dy=60) # Ctrl + MB2
mouse.zoom(3, at=(900, 500))             # wheel
mouse.pan_chord(900, 500, dx=120, dy=60) # MB2 + MB3
mouse.zoom_chord(900, 500, dx=120, dy=60)# MB1 + MB2

# Executing a catalogued operation by name:
mouse.perform("rotate", 900, 500, dx=150, dy=60)

for action in mouse.actions_for("Sketch"):
    print(action.name, action.chord, action.nx_effect)
```

`MouseAction` fields:

* `name`, `label`, `gesture` (`hover` / `click` / `double-click` / `drag` /
  `chord-drag` / `wheel`);
* `buttons` (`LEFT`, `MIDDLE`, `RIGHT`, `WHEEL`) and `modifiers`
  (`CTRL`, `SHIFT`, `ALT`);
* `nx_effect`, `modules`, `evidence` and `to_dict()`.

`ViewportMouse` also exposes the raw primitives `move`, `hover`, `click`,
`double_click`, `drag`, `chord_drag` and `wheel`; `NXOperator.drag` and
`NXOperator.scroll` accept `modifiers`, and `NXOperator.chord_drag` holds
several mouse buttons at once.

## Evidence

The probe was captured as full-desktop PNGs. The most useful frames are:

* `nx-evidence/c01-hover-top-face.png` – hover pre-highlight + `Revolve(3)` tooltip
* `c02/c03/c04` – click, Ctrl add, Shift toggle
* `c06a/c06b` – MB1 rubber-band box detail and result
* `c07a` / `m08` – MB1 double-click opens the feature edit dialog
* `d-rmb-empty.png`, `d-rmb-face.png`, `c09/c10` – MB3 menu on empty / object
* `e-rmb-drag-mid.png` – MB3 hold-drag icon palette
* `e-mmb-rotate-*`, `e-shift-mmb-pan-*`, `e-ctrl-mmb-zoom-*` – MB2 navigation
* `e-mmb-rmb-*`, `e-lmb-mmb-*` – button chords
* `s-*`, `s13-rmb-line.png`, `s14/s15` – Sketch marquee, line context menu,
  entity drag
* `p11`–`p16`, `pmi03`–`pmi05` – PMI select / drag / context
* `as01`–`as08` – Assembly selection, box select, component context, rotate
* `dr11`–`dr18` – Drafting point select, box select, view menu, MB2 pan
