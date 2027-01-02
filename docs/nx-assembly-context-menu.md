# NX 2606 assembly viewport component context menu (MB3)

Researched on **Siemens Designcenter / NX 2606** (1832x1026, English UI) for
ai-cad nx-must **#1145 item 1** (assembly-mode viewport component right-click
menu). Fixture: `asm_click_manual.prt` (top assembly: `asm_click_base`,
`asm_click_post`, subassembly `asm_click_sub` -> `asm_click_cap`,
`asm_click_pin`), Selection Scope `Entire Assembly`.

## Opening

Right-click (MB3) a component in the assembly viewport. The right-click
pre-selects the component (orange), opens the Selection Quick Toolbar
(`No Selection Filter` / `Entire Assembly`) and two owner-drawn windows:

| window | size on this desktop | role |
|---|---|---|
| `CONTEXT_MENU::Assemblies.Component` | 223x450 (part) / 190x450 (leaf), +24 px when Paste is present | command popup |
| `CONTEXT_TOOLBAR::Assemblies.Component` | 225x38, 5 px below the popup | 7 icon buttons |

Right-clicking empty viewport space instead opens `View Shortcut Menu`
(234x408) with the same items as the component menu's `View` submenu.
Right-clicking the Assembly Navigator row opens `CONTEXT_MENU@@::NO_NAME`,
a different, longer navigator menu (see the assembly-navigator manual).

## Component menu rows (NX 2606, top to bottom)

1. `Select from List...` - hover help: *Lists all selectable objects under the cursor.*
   Clicking enters a list-browse mode (status bar `Scroll to browse objects and MB1 to select object`); a floating list of the objects under the picked point (occurrence / Face / Face / Solid Body) is offered and MB1 selects one.
2. `Replace Component...`
3. `Make Unique...` - opens the `Make Unique` dialog (see below).
4. `Suppression...` - opens the `Suppression` dialog (see below).
5. `Override Position` - **leaf-inside-subassembly variant only** (`asm_click_cap` / `asm_click_pin`); absent for top-level parts.
6. `Replace Reference Set` > - `MODEL` / `Entire Part` / `Empty`.
7. `Make Work Part` - the part tab changes to `<part>.prt in Assembly <assembly>.prt`.
8. `Open by Proximity...` - opens the `Open by Proximity` dialog.
9. `Show Exact` - switches a lightweight component to exact; the row then reads `Show Lightweight` (toggle).
10. `Show Only` - hides every other component (navigator rows greyed).
11. `Isolate in New Window`
12. `Show Constraints of Component` - top-level variant only; for the unconstrained fixture no panel/dialog appeared.
13. `Find in Navigator` - selects and highlights the component row in the Assembly Navigator.
14. `Cut` (Ctrl+X) - greyed until the NX clipboard holds a component.
15. `Copy` (Ctrl+C) - copies the component; after it the menu also offers `Paste` and Cut becomes enabled.
16. `Paste` (Ctrl+V) - only while the clipboard holds a component; pasting shows an `Update Assembly Structure` warning box (`Some warnings were generated while building the assembly. Select 'Details' for more information.` OK / Details).
17. `Show Degrees of Freedom` - draws the red DOF arrows at the component origin; Esc hides them again.
18. `Properties`
19. `View` > - the View Shortcut Menu as a submenu.

Observed with the fixture: `Replace Component...` and `Properties` closed the
menu without showing a dialog window in this installation (subsequent
right-clicks were ignored until Escape / reopening the part). The wrapper
still dispatches them; treat their UI result as environment-dependent.

### View submenu (dynamic)

`Refresh` F5, `Fit`, `Zoom` F6, `Pan`, `Rotate` F7, `Update Display`,
`Restore`, `Lock Rotations`, `Display Style`, `Shaded Type`, `Background`,
`Work View`, `Orient View`, `Snap View` F8, `Set Rotation Reference`
Ctrl+F2, `Repeat Command`, and when applicable `Paste` Ctrl+V,
`Paste Special...` Ctrl+Alt+V, `Undo`.

## Context toolbar (7 icon buttons, left to right)

| # | tooltip | observed description | shortcut |
|---|---|---|---|
| 1 | Add Component | Adds the selected part as component to the work part. | |
| 2 | Make Work Part | Defines the selected part as the work part. | |
| 3 | Open in Window | Opens the selected part in a window. | |
| 4 | Move | Moves the selected component in the assembly. | |
| 5 | Hide | Makes the selected objects invisible in the display. | Ctrl+B |
| 6 | Edit Display | Modifies the layer, color, style, width, grid count, translucency, shading, and analysis display status of the selected objects. | Ctrl+J |
| 7 | Delete | Deletes the selected objects. | |

Icon centres are `menu.x + {16,48,76,105,135,165,198}` and
`menu.y + menu.height + 23` on the researched layout.

## Dialogs

### Make Unique (322x191)
`Component to Make Unique`, pick row `Select Component (1)`, checkbox
`Name Unique Parts`, OK / Apply / Cancel.

### Suppression (322x248)
State radios `Always Suppressed` / `Never Suppressed` / `Controlled by
Expression`; `Editing Component: asm_click_base`; `Currently Controlled by:
asm_click_manual`; OK / Apply / Cancel. Choosing `Always Suppressed` + OK
removes the component from the viewport and changes its navigator icon to
the blue suppressed glyph; choosing `Never Suppressed` + OK restores it.

### Open by Proximity (322x336)
`Components in Proximity`, `Select Component (1)`, `Range` (mm),
`Calculation Method`: `Bounding Box` / `True Shape`, `Exclude Small
Components`, `Size` (mm), `Preview`, OK / Apply / Cancel.

### Replace Reference Set (107x78)
`MODEL` / `Entire Part` / `Empty`. `MODEL` and `Entire Part` keep the solid
block visible on this fixture; `Empty` removes the base geometry from the
display while the navigator row stays (restore through the same submenu,
also reachable from the navigator row menu).

## NXOperator objects

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
kit = op.assembly_context_menu                  # AssemblyContextMenuKit
menu = kit.open(900, 740)                       # AssemblyContextMenu
menu.item_texts()                               # OCR-noise-normalised row texts
menu.has("Replace Reference Set"), menu.has_paste(), menu.is_leaf_menu()
menu.show_state()                               # "exact" | "lightweight"

sub = menu.view()                               # ContextSubmenu
sub.item_texts(); sub.fit(); sub.zoom(); sub.paste()
menu.replace_reference_set("Entire Part")       # chooses a submenu entry

dlg = menu.suppression()                        # SuppressionDialog
dlg.editing_component, dlg.controlled_by, dlg.options
dlg.choose("Never Suppressed"); dlg.ok()

dlg = menu.make_unique()                        # MakeUniqueDialog
dlg.selected_count; dlg.has_name_unique_parts_option
dlg.set_name_unique_parts(True); dlg.cancel()

dlg = menu.open_by_proximity()                  # OpenByProximityDialog
dlg.choose_calculation_method("True Shape"); dlg.preview(); dlg.cancel()

menu.make_work_part(); menu.show_only(); menu.show_exact()
menu.copy(); menu.paste(); menu.cut(); menu.find_in_navigator()
menu.show_degrees_of_freedom(); menu.properties(); menu.close()

button = menu.toolbar_button("Delete")          # ContextMenuToolbarButton
button.tooltip, button.description, button.position(); button.click()
menu.toolbar.click("Hide")
```

Constants: `COMPONENT_MENU_ITEMS`, `LEAF_MENU_ONLY_ITEMS`,
`CLIPBOARD_MENU_ITEMS`, `REFERENCE_SET_ITEMS`, `VIEW_SUBMENU_ITEMS`,
`VIEW_SUBMENU_CLIPBOARD_ITEMS`, `TOOLBAR_BUTTONS`, `MENU_DESCRIPTIONS`.
`normalize_key` folds the characteristic OCR noise (`Make Unįque...`,
`Propertjes`, `Seļect from List...`).

## Tests

`python -m unittest tests.test_assembly_context_menu` - 20 offline tests
(menu variants, OCR-noise item clicks, submenu hover/choose, toolbar
geometry, the three dialog objects, timeout paths). No NX process is needed.

## Live observations recorded during research

- Right-click on base/post gave the short menu; right-click on cap/pin (leaf in `asm_click_sub`) gave the variant with `Override Position` and without `Show Constraints of Component`.
- `Copy` puts the component on the NX clipboard, clears the viewport highlight and adds `Paste` to the next menu; `Paste` opens `Update Assembly Structure`.
- `Show Exact` switches the toggle to `Show Lightweight`.
- `Find in Navigator` highlights the component row; `Show Degrees of Freedom` draws arrows at the component origin.
- `Suppression` Always Suppressed -> OK removes the base; Never Suppressed -> OK brings it back.
- `Replace Reference Set` MODEL / Entire Part keep the base; Empty hides it; restoring `Entire Part` from the navigator row menu brings it back.
- NX 2606 remembers component display/suppression state per part path for the life of the process; reopening the same path re-applies it. Use a fresh NX process (or a new copy/path) for a pristine fixture.
