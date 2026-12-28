# NX 2606 Assign Material dialog objects

`op.open_assign_material()` returns an `AssignMaterialDialog` for the NX 2606
**Tools > Assign Materials** command. Every control is a real UI action: OCR
finds the label, the pointer clicks it and the keyboard types values. No NX
SDK is used.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_assign_material()

dlg.set_material_mode("Library Materials")
dlg.show_shortcuts(False)
dlg.expand_libraries()
dlg.set_library("Site MatML Library", True)
dlg.select_material("ABS")
dlg.select_body_at(510, 560)          # viewport pick; Select Body (1)
dlg.footer.apply()                    # keeps the dialog open
dlg.footer.ok()                       # closes it

# create an isotropic material and assign it to every body
dlg = op.open_assign_material()
mat = dlg.new_material("Isotropic")
mat.set_name("NX_WORK3_ALLOY")
mat.set_label("101")
mat.set_description("Documentation fixture material")
mat.set_mass_density("7.85e-6")
mat.ok()                              # back to Assign Material
dlg.select_all_bodies()
dlg.select_material("NX_WORK3_ALLOY")
dlg.footer.apply()
```

## Entry points

* **Tools** ribbon tab → **Utilities** group → **Assign Materials** (the label
  is drawn on two lines: `Assign` / `Materials`).
* Ctrl+Space command search → `Assign Materials` (the command list also has
  `Assign Feature Color`, `Assign Feature Group Color` and `Assign Visual
  Materials`; select the exact `Assign Materials` row).

The floating dialog is titled **Assign Material** (singular, unlike the
command label). On the 1832x1026 desktop it is 999 px wide; NX remembered a
right-edge position at x=1070, which put its right 237 px off-screen. The
wrapper's `open()` calls `ensure_on_screen()` and drags the title bar left.

## Objects

| Object | Methods |
| --- | --- |
| `dlg.bodies` | `TrimSelection`: `row()`, `count()`, `activate()`, `select_at(x, y)`, `clear()` |
| `dlg.select_body_at(x, y)` | pick a body; returns the new `Select Body (n)` count |
| `dlg.select_all_bodies()` | the **All Bodies** bulk button |
| `dlg.select_bodies_without_material()` | the **Bodies Without Assigned Material** button |
| `dlg.clear_bodies()` | empty-viewport click on the active row |
| `dlg.advanced_selection_expanded()` / `toggle_advanced_selection()` | the **Advanced Selection** group |
| `dlg.material_mode()` | `Library Materials`, `Local Materials`, or `None` while Show Shortcuts hides the combo |
| `dlg.set_material_mode(mode)` | Material List menu: Library Materials / Local Materials |
| `dlg.show_shortcuts(True|False)` | Material List menu: Show / Hide Shortcuts |
| `dlg.libraries()` | `[(name, checked), ...]` after expanding **Libraries** |
| `dlg.expand_libraries()` / `collapse_libraries()` | the **Libraries** tree |
| `dlg.library_checked(name)` / `set_library(name, checked)` | Default / Site / User MatML Library check boxes |
| `dlg.material_rows()` | `MaterialRow(name, used, category, library, y, name_line)` |
| `dlg.material_names()` | names of the visible rows |
| `dlg.select_material(name)` | find a row (scrolling the list when needed) and click it |
| `dlg.material_context_menu(name, close=False)` | right-click a row; returns the menu items |
| `dlg.material_action(name, action)` | choose a row context action; returns a new window if one opens |
| `dlg.open_find()` | open the material Find window through the row's `Find...` action |
| `dlg.type_name()` / `set_type(name)` | the **New Material > Type** combo |
| `dlg.create_material(type)` | the **Create** tile; waits for `<Type> Material` and returns a `MaterialDialog` |
| `dlg.assign(bodies="all" | "unassigned" | picks, material=...)` | convenience select + Apply |
| `dlg.footer` | `TrimFooter`: `ok()`, `apply()`, `cancel()` |
| `dlg.dialog_options` | `TrimDialogOptions`: gear menu, Collapse Dialog / Reset / Help / Close |

`MaterialDialog` (the type-specific editor, e.g. **Isotropic Material**):

| Object | Methods |
| --- | --- |
| `mat.name()` / `set_name(text)` | Name field |
| `mat.label()` / `set_label(text)` | Label field |
| `mat.description()` / `set_description(text)` | the expandable Description box |
| `mat.expand_description()` / `collapse_description()` / `description_expanded()` | Description fold |
| `mat.environment()` / `set_environment(name)` | Environment combo |
| `mat.view()` / `set_view(name)` | View combo: Design / All Properties |
| `mat.expand_environment_view()` / `collapse_environment_view()` | Environment - View group |
| `mat.option_checked(name)` / `set_option(name, checked)` | Coatings / Formability / Performance Predictor / Visualization / Pedestrian |
| `mat.category_names()` / `select_category(name)` | All Properties category tree |
| `mat.wait_properties(label)` | trigger and wait for the lazy property load |
| `mat.property(label)` | `MaterialProperty` with `set(value)`, `value()`, `unit()`, `row_text()` |
| `mat.set_property(label, value)` | set a numeric property (commits by moving focus) |
| `mat.set_mass_density(value)` / `set_youngs_modulus(value)` / `set_poissons_ratio(value)` | shortcuts |
| `mat.set_unit(label, unit)` | the unit selector on a property row |
| `mat.scroll_properties(notches)` | wheel the property panes |
| `mat.dismiss_alerts()` | close the NX Alerts popup raised by property validation |
| `mat.ok()` / `cancel()` | footer buttons; return to Assign Material |

## Observed NX 2606 option lists

* **Bodies**: `Select Body (n)` (`n` bodies picked); **Advanced Selection** has
  `Bodies Without Assigned Material` and `All Bodies`. The `Select Body` row is
  orange when active, white when another row takes focus, red `*` when empty and
  a green check when satisfied.
* **Material List** modes: `Library Materials`, `Local Materials`,
  `Show Shortcuts` / `Hide Shortcuts` (the last is a toggle; showing shortcuts
  replaces the mode combo with two icon buttons and a chevron).
* **Libraries** (expanded): `Default Material Library`, `Site MatML Library`,
  `User MatML Library`; all three are checked on this installation. The User
  library exposes two empty MatML path rows with browse buttons.
* **Materials** columns: `Name`, `Used`, `Category`, `Library`. The `Used`
  column shows `Assigned` (assigned in this part), `Loaded` (loaded, not
  assigned) or blank. Material names are truncated with `...` in the row.
* **Material row context menu** (state-dependent): `Find... (Ctrl+F)`,
  `Fit Row Height`, `Information`, `Inspect...`, `Show Usages`,
  `Show Body(s) Without an Assigned Material`, `Refresh List`,
  `Reset All Filters`.
* **New Material > Type** (18 rows observed, scrollable): Isotropic,
  Orthotropic, Anisotropic, Fluid, Hyperelastic - general, Mooney-Rivlin,
  Mooney-Rivlin Test Data, Polynomial, Reduced Polynomial, Ogden,
  Ogden Test Data, Foam, Foam Test Data, Blatz, Arruda-Boyce,
  Arruda-Boyce Test Data, Neo Hooke, Neo Hooke Test Data.
* **Material editor Environment** (general environment): General, Simcenter
  Nastran, Simcenter Samcef, Simcenter 3D Thermal/Flow, Simcenter 3D Space
  Systems Thermal, Simcenter 3D Electronic Systems Cooling, Simcenter 3D
  Multiphysics, Simcenter 3D Acoustics BEM, Simcenter 3D Acoustics Transient
  BEM, Simcenter 3D Ray Acoustics, Simcenter 3D Noise and Vibration,
  Simcenter 3D Smart Virtual Sensing, Simcenter MAGNET, Design Simulation,
  MSC Nastran, ANSYS, Abaqus, LS-DYNA.
* **Material editor View**: `Design` (Mass Density only, environment options
  visible) and `All Properties` (the Environment - View option check boxes are
  hidden, and the category tree + all property groups are shown).
* **Environment - View check boxes**: Coatings, Formability, Performance
  Predictor, Visualization, Pedestrian; tooltip text e.g. “Displays properties
  used by the Coatings application”.
* **All Properties categories**: Mechanical, Strength, Durability,
  Formability, Thermal, Electromagnetic, Creep, Viscoelasticity,
  Viscoplasticity, Damage, Stress-Strain Related Properties, Other Physical
  Properties, Pedestrian Protection, Miscellaneous. The right pane groups the
  properties (Elastic Constants, Stress-Strain Related Properties, ...).
* **Footer**: `OK`, `Apply`, `Cancel`. OK/Apply are disabled until a body and
  a material are both selected. Apply keeps the dialog open and reports e.g.
  `Material NX_WORK3_ALLOY assigned to objects`; OK closes it. Cancel keeps any
  earlier Apply and closes. Clicking a body after assignment reports `Selected
  object has the material <name>` in the status bar.
* **Gear (Dialog Options)**: Collapse Dialog, Reset, Help (F1). The same title
  bar also has a reset icon, Help and Close.

## Notes and quirks observed on this build

* **Create latency**: clicking the Create tile hides Assign Material and then
  raises `<Type> Material` after roughly 6–30 seconds. The wrapper polls for up
  to 90 s.
* **Enter/Tab and label clicks**: Enter or Tab in the material editor activates
  its default OK and closes the window; clicking a label outside an edit field
  also closed it on this build. The wrapper commits text by clicking another
  edit field (the adjacent Name/Label field, or the Name field for properties).
* **Lazy Properties**: after switching View to All Properties the property
  list is empty until a click in the category tree (or a property row). The
  wrapper's `wait_properties()` performs that click. NX may raise the Alerts
  popup “The stress-strain curve should have (0, 0) as it's first point for
  this input data type.” while the default empty stress-strain data is loaded;
  `dismiss_alerts()` closes it.
* **Groups collapse**: Material List, Libraries, Environment - View and the
  Material table each collapse independently; the dialog height changes from
  ~277 px (everything collapsed) to 811/923/978 px. `material_rows()` and
  `_mode_menu()` expand the necessary groups before reading.
* **Floating dialog position**: the dialog reopens at its last position; it can
  be off-screen on the right. `ensure_on_screen()` corrects this.
* **New material**: OK in the editor adds the material to the **Local
  Materials** list (not the library tree) and selects it. The row name is
  truncated in the table; select it by prefix.
