# NX 2606 Mass Analysis (Mass using Curves and Sheets) dialog objects

`op.open_mass_analysis()` returns a `MassAnalysisDialog` for the NX 2606
**Mass using Curves and Sheets** command. The command is in the Analysis
tab's **Mass Properties** group: click the group's **More** menu and choose
`Mass using Curves and Sheets` (or Ctrl+Space search of the same name).
The Mass Properties menu also lists `Mass Properties` and `Area using Curves`.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
ma = op.open_mass_analysis()
ma.choose_type("Rotate About XC")   # rotate a closed curve about the XC axis
ma.density.set(7830.64)             # Density [kg/mm³] (default 7830.640)
ma.next()                           # -> Tolerance
ma.next()                           # -> Permanent / Temporary
ma.choose_boundary_method("Temporary")
boundary = ma.boundary()            # "3D Analysis" window
boundary.rows()                     # Name, Chaining, Existing Boundary, ...
```

All automation is real UI input (OCR + pointer/keyboard); no NX SDK is used.

## Objects

| Object / method | Purpose |
| --- | --- |
| `ma.exists()` / `ma.focus()` | presence and focus of the `Mass Analysis` window |
| `ma.solid_types()` | solid-type names currently visible in the first step |
| `ma.choose_type(name)` | select one of `Rotate About XC`, `Rotate About YC`, `Project Along ZC`, `Bounded by Sheets`, `Thin Shell` |
| `ma.step()` | current wizard step: `solid-type`, `density`, `project-planes`, `tolerance`, `accuracy`, `boundary-method` |
| `ma.density` | `Density [kg/mm³]` value (`.value()` / `.set(n)`) |
| `ma.start_zc` / `ma.end_zc` | projection planes for `Project Along ZC` (defaults 0.0000 / 1.0000) |
| `ma.tolerance` | boundary approximation tolerance for the rotate/project types (default 0.0100) |
| `ma.accuracy` | accuracy field of the `Tolerances` step (Bounded by Sheets / Thin Shell) |
| `ma.choose_boundary_method(name)` | `Permanent` or `Temporary` |
| `ma.next()` / `ma.back()` / `ma.cancel()` | footer OK / Back / Cancel |
| `ma.boundary()` | the `3D Analysis` boundary window after the boundary method |

`MassAnalysisBoundaryDialog` (`boundary`):

| Method | Purpose |
| --- | --- |
| `name()` / `set_name(text)` | boundary name field |
| `rows()` | visible rows in screen order |
| `permanent_rows()` | rows of the Permanent boundary builder that are visible |
| `choose(row)` | click `Chaining`, `Existing Boundary`, `Face`, `New Boundary`, `Face - XC-YC`, `Boundary Type - Closed`, `Intol/Outtol`, `Tool Position` or `Delete` |
| `prompt()` | the status-bar selection prompt, e.g. `Select object 1` |
| `next()` / `back()` / `cancel()` | footer OK / Back / Cancel |

## Observed wizard steps (NX 2606, English UI)

1. **Choose solid type** — `Rotate About XC`, `Rotate About YC`,
   `Project Along ZC`, `Bounded by Sheets`, `Thin Shell`; footer OK disabled
   until a type is chosen.
2. `Rotate About XC` / `Rotate About YC` — **Density [kg/mm³]**
   (7830.640 default).
3. `Project Along ZC` — **Density [kg/mm³]**, then **Start ZC** / **End ZC**
   (0.0000 / 1.0000).
4. All three — **Tolerance** (0.0100 default).
5. `Bounded by Sheets` / `Thin Shell` — **Tolerances** group with **Accuracy**.
6. **Choose boundary creation method** — `Permanent` or `Temporary`.
7. **3D Analysis** — `Name`, `Chaining`, `Existing Boundary`, `Face`,
   `New Boundary` (Temporary); the Permanent path additionally shows
   `Face - XC-YC`, `Boundary Type - Closed`, `Intol/Outtol`,
   `Tool Position` and `Delete`. The status bar asks for a boundary object
   (`Select object 1`), then the analysis is computed when the boundary is
   closed and OK is pressed.

## Notes

- The command uses the current selection as the figure; define a closed
  boundary first (curves for rotate/project, sheet bodies for Bounded by
  Sheets / Thin Shell).
- The command resets the main toolbar selection filter to
  `No Selection Filter`; set it to `Edge`/`Curve`/`Face` while the prompt is
  active if the boundary must be picked from the viewport.
- Boundary rows and prompts were observed on Designcenter 2606, English UI,
  1832x1026.
