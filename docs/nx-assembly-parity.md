# NX 2606 Assemblies application walkthrough

The `nxoperator.assembly` helpers capture the UI sequence used to build the
AI-CAD Assembly parity fixture on **Designcenter / NX 2606** (1832×1026 desktop).

## Clean-session sequence

1. Start NX and create a Model part with `new_part("base.prt", folder)`; create
   a 100 × 60 × 20 **Block** through `invoke_search_command("Block")`.
2. Repeat for `post.prt` (40 × 40 × 80 Block).
3. Create an **Assembly**-template part; the Add Component panel opens on first
   entry. Cancel it, create the two component parts, then switch to the
   **Assemblies** application:
   ```python
   from nxoperator import NXOperator
   from nxoperator.assembly import (
       set_application, open_navigator, open_add_component, load_loaded_part,
       set_assembly_location, confirm_add_component, answer_fix_constraint,
   )

   op = NXOperator("Designcenter")
   op.focus()
   set_application(op, "Assemblies")
   open_navigator(op, "Assembly Navigator")
   dialog = open_add_component(op)
   load_loaded_part(op, "base.prt", dialog=dialog)
   set_assembly_location(op, "WCS", dialog=dialog)
   confirm_add_component(op, dialog=dialog)
   answer_fix_constraint(op, yes=True)      # first component → Fix constraint
   # post.prt: open Add Component again, Loaded Parts, post.prt, WCS, OK (no prompt)
   ```
   `add_component_from_loaded(op, "base.prt", location="WCS", fix=True)` wraps
   the repeated steps for a single part.

## Observed NX 2606 behaviour

* The title-bar application dropdown lists Modeling / Sheet Metal / Drafting /
  Line Designer as radio choices and **Assemblies, PMI, Advanced Assemblies as
  checkboxes**. The Assemblies ribbon tab, Assembly Navigator rail icon and Add
  Component command appear only after the Assemblies checkbox is ticked.
* The **Assembly Navigator** columns are `Descriptive Part Name`, `Info`, `R.`,
  `N.`; the tree shows `Sections`, the root assembly (order), a `Constraints`
  folder and the components. A component fixed from the first-component prompt
  is listed under `Constraints`.
* **Add Component** is a 322 px docked panel: `Part to Place` (Select Part N,
  Loaded Parts fold with Search / View Style / File Name / Description, Open,
  Keep Selected, Count), `Location` (Component Anchor, Assembly Location,
  Select Object, Cycle Orientation), `Placement` (Specify Orientation, Move
  Handles Only), `Settings`, and OK / Apply / Cancel. Choosing `WCS` as the
  Assembly Location hides the Select Object row and places the component at the
  work coordinate system origin.
* After the first component, NX asks **Create Fix Constraint**
  ("You just added the first component to the assembly. / Do you want to
  create a Fix constraint?") with a *Don't display this message again*
  checkbox and Yes / No buttons.

## Calibrated positions (1832×1026, relative to the main window)

| Target | Offset |
| --- | --- |
| Title-bar application dropdown | (1136, 22) |
| Assemblies ribbon tab | (353, 50) |
| Assembly Navigator rail icon | (32, 228) |
| Part Navigator rail icon | (32, 353) |
| MBD Navigator rail icon | (32, 478) |
| Loaded Parts fold header | (56, 102) |

The helpers locate labels and rows with OCR, so the panel may grow (Loaded
Parts expanded) without hard-coded panel coordinates. The title-bar, ribbon
and resource-bar offsets above remain layout-specific; they were calibrated on
the machine described at the top.

## Reference screenshots

The matching NX 2606 / AI-CAD comparison images (Assemblies application switch,
Assembly Navigator, Add Component panel, Create Fix Constraint prompt and the
final assembled model) are published with the AI-CAD parity release
`20261222-0315-work-5`. The NX reference parts (`base.prt`, `post.prt`,
`assembly1.prt`) are attached to the same release.
