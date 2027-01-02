# NX 2606 CAM — Tool Path Graph

`nxoperator/tool_path_graph.py` wraps the NX 2606 **Tool Path Graph** window
(Manufacturing -> Home -> Operations -> **Tool Path Graph**, also reachable
from the Ctrl+Space command search).

```python
from nxoperator import NXOperator, open_tool_path_graph

op = NXOperator("Designcenter")
graph = op.open_tool_path_graph(row=(190, 334))     # select FACE_MILL_MIDPASS first
print(graph.data_source.value())                    # 'Feed'
print(graph.plot.axis_title())                      # 'Feed [mm/min]'
print(graph.plot.y_ticks())                         # [250.0, 200.0, 150.0, 100.0, 50.0, 0.0]
print(graph.plot.x_ticks())                         # [0, 10, ..., 100]
graph.data_source.set("Material Removal Rate")
print(graph.plot.axis_title())                      # 'Material Removal Rate [mm3/min]'
print(graph.toolbar.tooltips())                     # Shift Left / Shift Right / Zoom In / Zoom Out
graph.group.collapse(); graph.group.expand()
print(graph.gear.open_menu())                       # ['Show Menu', 'Close']
graph.footer_close()
```

## Layout observed on NX 2606 (1832x1026 desktop, English UI)

* The command opens a floating window **Tool Path Graph**, default position
  x=1160, y=209, size **672x575**.  Dragging the title bar moves it; dragging
  the right border resizes the width (the dialog was resized to 592 px and the
  plot shrank with it).  Window geometry and the chosen Data Source persist
  for the rest of the NX session.
* **Title bar**: gear (right corner: `Show Menu` -> submenu `Help` / `Close`,
  then a second `Close` row), `?` (Help) and `X` (Close).  Both Help entries
  open the NX documentation (`docs.sw.siemens.com/.../mfg_general/...`) in
  the default browser.
* **Graph** group: the only collapsible group.  Collapsed, the window is
  102 px high and keeps only the title bar, the `Graph` header and `Close`.
* **Data Source** drop-down: `Feed` (default), `Removed Volume`,
  `Material Removal Rate`.  The Y-axis caption follows the selection:
  `Feed [mm/min]`, `Removed Volume [mm3]`, `Material Removal Rate [mm3/min]`.
  On the FACE_MILL_MIDPASS fixture Feed reads 0..250 mm/min with a 250 mm/min
  cutting band over events ~8..23 and a rapid/lead mark in red; Removed Volume
  and Material Removal Rate are all 0.0000 because no material-removal
  simulation was run.
* **Toolbar**: four icon-only buttons with hover tooltips — `Shift Left`,
  `Shift Right`, `Zoom In`, `Zoom Out`.  On the single generated operation
  clicking them produced **no observable plot change** (byte-identical plot
  pixels after Zoom In, Zoom Out, Shift Left and Shift Right); the wrapper
  still drives and verifies them.
* **Plot**: a read-only chart, X axis `Event Index` 0..100 (ticks every 10),
  blue series with a red mark.  Hovering, left-clicking, right-clicking,
  dragging and wheeling inside the plot produce no tooltip, context menu,
  selection, pan or zoom.  With no Operation Navigator selection the window
  opens with an empty plot (no axes); selecting the generated operation draws
  the graph immediately (before opening: preselected; after opening: Work in
  Progress then the graph).  Closing the window clears the selection.
* **Footer**: a single `Close` button at the bottom right.  `Esc` with the
  window focused also closes it.
* Exactly one series is shown: the currently selected operation (or the
  operations under a selected program folder).  There is no legend, no
  per-operation bar, no event readout, no step/time statistics and no
  export/save of the graph inside the window.

## Objects

| Member | Purpose |
|---|---|
| `open_tool_path_graph(op, row=..., via_search=...)` / `ToolPathGraphDialog.open(...)` | open (or return) the window; `open_via_search` picks the command-search result |
| `graph.data_source.value()` / `values()` / `open()` / `items()` / `set(name)` / `select(name)` / `row_point(name)` | Data Source drop-down: current value, visible list of the opened list, selection |
| `graph.toolbar.shift_left` / `.shift_right` / `.zoom_in` / `.zoom_out` | `ToolPathGraphButton`: `center()`, `tooltip()`, `click()` |
| `graph.toolbar.items()` / `.button(label)` / `.tooltips()` | the four button labels / one button / hover all |
| `graph.plot.axis_title()` / `.axis_unit()` / `.x_label()` / `.x_ticks()` / `.y_ticks()` | read the chart captions and ticks |
| `graph.plot.has_plot()` / `.is_empty()` / `.series()` | empty / populated; `ToolPathGraphSeries(data_source, axis_title, y_ticks, x_label, x_ticks)` with `empty`, `y_min`, `y_max` |
| `graph.plot.frame()` / `.point(fx, fy)` / `.hover(...)` / `.click(...)` / `.right_click(...)` / `.drag(...)` / `.wheel(...)` | plot geometry and pointer probes (no-ops observed in NX) |
| `graph.group.header()` / `.is_expanded()` / `.collapse()` / `.expand()` / `.toggle()` | the `Graph` group |
| `graph.gear.center()` / `.open_menu()` / `.items()` / `.show_menu_center()` / `.hover_show_menu()` / `.submenu_items()` / `.click_help()` / `.close()` / `.close_menu()` | title-bar gear menu and its `Show Menu` submenu |
| `graph.help()` | title-bar `?` (opens NX documentation in the browser) |
| `graph.close_button()` / `.footer_close()` | footer `Close`; returns whether the window closed |
| `graph.close()` | title-bar `X`; returns whether the window closed |
| `graph.dismiss()` | `Esc` with the window focused; returns whether it closed |
| `graph.rect()` / `.move_to(x=..., y=..., dx=..., dy=...)` / `.resize_width(width=..., delta=...)` / `.resize_height(...)` | window geometry |
| `graph.state()` | `{title, rect, group_expanded, data_source, axis_title, axis_unit, x_label, x_ticks, y_ticks, has_plot}` |

## Notes

* All controls are located by OCR + window geometry; coordinates assume the
  1832x1026 English NX 2606 desktop used for the manual capture.
* `set(value)` is a no-op when the value is already selected; the opened
  list's OCR-visible rows are used first and the fixed row point is the
  fallback (the highlighted row can be OCR-invisible).
* The offline tests are `tests/test_tool_path_graph.py` (19 tests; full suite
  1232 tests).
